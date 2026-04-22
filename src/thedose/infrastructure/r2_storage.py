"""Cloudflare R2 storage wrapper.

Content-addressed archive storage for TheDose source verification.
S3-compatible API via boto3; Cloudflare R2 has zero egress cost,
which makes it the right home for verification-receipt bytes that
may be served to readers.

Infrastructure layer. Reads configuration from environment variables
(R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY,
R2_PRIMARY_BUCKET, R2_BACKUP_BUCKET, R2_ENDPOINT_URL). Assumes env
is already set — does not load .env itself. Scripts that use this
module are responsible for sourcing .env or exporting vars.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from typing import BinaryIO, Iterable

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError


# --------------------------------------------------------------------------- #
# Config
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class R2Config:
    account_id: str
    access_key_id: str
    secret_access_key: str
    primary_bucket: str
    backup_bucket: str
    endpoint_url: str

    @classmethod
    def from_env(cls) -> R2Config:
        """Load from environment. Raises if any required var missing."""
        account_id = _require_env("R2_ACCOUNT_ID")
        access_key_id = _require_env("R2_ACCESS_KEY_ID")
        secret_access_key = _require_env("R2_SECRET_ACCESS_KEY")
        primary_bucket = _require_env("R2_PRIMARY_BUCKET")
        backup_bucket = _require_env("R2_BACKUP_BUCKET")

        endpoint_url = os.environ.get("R2_ENDPOINT_URL") or (
            f"https://{account_id}.r2.cloudflarestorage.com"
        )

        return cls(
            account_id=account_id,
            access_key_id=access_key_id,
            secret_access_key=secret_access_key,
            primary_bucket=primary_bucket,
            backup_bucket=backup_bucket,
            endpoint_url=endpoint_url,
        )


def _require_env(key: str) -> str:
    value = os.environ.get(key)
    if not value:
        raise RuntimeError(
            f"Required environment variable {key!r} is not set. "
            "Copy .env.example to .env, fill in R2 credentials, then "
            "`export $(grep -v '^#' .env | xargs)` or source it in your shell."
        )
    return value


# --------------------------------------------------------------------------- #
# Object summary
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ObjectSummary:
    key: str
    sha256: str
    byte_size: int
    content_type: str | None


# --------------------------------------------------------------------------- #
# R2 storage
# --------------------------------------------------------------------------- #
class R2Storage:
    """Thin wrapper around boto3 S3 client pointed at Cloudflare R2.

    Two buckets by convention:
    - primary: content-addressed archive storage (keys like archives/{sha256}.{ext})
    - backup: pre-migration tarball + future snapshots

    Hash verification is done on put and available on read. Callers are
    responsible for providing the SHA-256 on put; the wrapper verifies
    it against the computed hash of the uploaded bytes before returning.
    """

    def __init__(self, config: R2Config | None = None):
        self.config = config or R2Config.from_env()
        self._client = boto3.client(
            "s3",
            endpoint_url=self.config.endpoint_url,
            aws_access_key_id=self.config.access_key_id,
            aws_secret_access_key=self.config.secret_access_key,
            config=Config(signature_version="s3v4"),
            region_name="auto",  # R2 ignores this; "auto" is idiomatic
        )

    # ----------------------------------------------------------------- #
    # put / get
    # ----------------------------------------------------------------- #
    def put_object(
        self,
        *,
        bucket: str,
        key: str,
        content: bytes,
        content_type: str | None = None,
        expected_sha256: str | None = None,
    ) -> str:
        """Upload bytes to R2, hash-verify, return the SHA-256 of the uploaded content.

        If ``expected_sha256`` is provided, raises if the computed hash
        of ``content`` does not match. This catches corruption between
        the caller's intent and the uploaded bytes.
        """
        computed = hashlib.sha256(content).hexdigest()
        if expected_sha256 is not None and computed != expected_sha256:
            raise ValueError(
                f"SHA-256 mismatch: expected {expected_sha256}, got {computed}"
            )

        put_args: dict = {
            "Bucket": bucket,
            "Key": key,
            "Body": content,
            "ChecksumSHA256": _hex_to_b64(computed),
        }
        if content_type:
            put_args["ContentType"] = content_type

        self._client.put_object(**put_args)
        return computed

    def get_object(self, *, bucket: str, key: str) -> bytes:
        """Download and return the raw bytes."""
        resp = self._client.get_object(Bucket=bucket, Key=key)
        return resp["Body"].read()

    def head_object(self, *, bucket: str, key: str) -> ObjectSummary | None:
        """Return metadata about a stored object, or None if absent."""
        try:
            resp = self._client.head_object(Bucket=bucket, Key=key)
        except ClientError as exc:
            if exc.response["Error"]["Code"] in ("404", "NoSuchKey"):
                return None
            raise

        # Reverse-engineer sha256 from the key when possible, else from
        # the ChecksumSHA256 response header if R2 returned one.
        sha256 = _sha256_from_key(key) or _sha256_from_response(resp)
        return ObjectSummary(
            key=key,
            sha256=sha256 or "",
            byte_size=int(resp.get("ContentLength", 0)),
            content_type=resp.get("ContentType"),
        )

    def list_objects(self, *, bucket: str, prefix: str = "") -> Iterable[str]:
        """Yield object keys under the given prefix."""
        paginator = self._client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
            for obj in page.get("Contents", []):
                yield obj["Key"]

    # ----------------------------------------------------------------- #
    # Integrity helpers
    # ----------------------------------------------------------------- #
    def verify_round_trip(
        self,
        *,
        bucket: str,
        key: str,
        content: bytes,
        content_type: str | None = None,
    ) -> str:
        """Upload, re-download, hash-verify the result matches the input.

        Used by the pre-migration backup and archive migration scripts
        to confirm uploads are consistent. Returns the SHA-256.
        """
        computed = hashlib.sha256(content).hexdigest()
        self.put_object(
            bucket=bucket,
            key=key,
            content=content,
            content_type=content_type,
            expected_sha256=computed,
        )
        downloaded = self.get_object(bucket=bucket, key=key)
        downloaded_hash = hashlib.sha256(downloaded).hexdigest()
        if downloaded_hash != computed:
            raise RuntimeError(
                f"Round-trip hash mismatch for {bucket}/{key}: "
                f"put {computed}, got {downloaded_hash}"
            )
        return computed


# --------------------------------------------------------------------------- #
# Utilities
# --------------------------------------------------------------------------- #
def _hex_to_b64(hex_digest: str) -> str:
    """Convert a hex digest to base64 for the boto3 ChecksumSHA256 param."""
    import base64
    return base64.b64encode(bytes.fromhex(hex_digest)).decode("ascii")


def _sha256_from_key(key: str) -> str | None:
    """Extract SHA-256 from a content-addressed key like archives/{sha256}.{ext}."""
    import re
    m = re.match(r"^archives/([0-9a-f]{64})(?:\.[a-zA-Z0-9]+)?$", key)
    return m.group(1) if m else None


def _sha256_from_response(resp: dict) -> str | None:
    """Extract sha256 from a HeadObject/GetObject response if R2 returned it."""
    import base64
    checksum = resp.get("ChecksumSHA256")
    if not checksum:
        return None
    try:
        return base64.b64decode(checksum).hex()
    except Exception:
        return None


__all__ = ["R2Config", "R2Storage", "ObjectSummary"]
