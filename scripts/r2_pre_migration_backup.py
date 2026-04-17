"""Pre-migration durability backup for web/archives/.

[W1.5] — TheDose Phase 0. MUST run before any other R2 work that
touches the local archive directory.

Procedure:
1. Tar web/archives/ to a temp file
2. Compute SHA-256 of the tarball
3. Upload to the R2 backup bucket as pre-migration-{timestamp}.tar.gz
4. Re-download from R2 and verify hash matches
5. Append a log entry to docs/ops/r2_migration_log.md

Usage:
    # From the project root, after sourcing .env:
    export $(grep -v '^#' .env | xargs)
    uv run python scripts/r2_pre_migration_backup.py

This script does not modify web/archives/. It only adds a backup
copy to R2. The main archive migration (W1.8) is a separate script.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tarfile
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from thedose.infrastructure.r2_storage import R2Storage


ARCHIVES_DIR = Path("web/archives")
LOG_PATH = Path("docs/ops/r2_migration_log.md")


def main() -> int:
    if not ARCHIVES_DIR.exists():
        print(f"ERROR: {ARCHIVES_DIR} does not exist", file=sys.stderr)
        return 1

    file_count = sum(1 for _ in ARCHIVES_DIR.rglob("*") if _.is_file())
    print(f"Found {file_count} files in {ARCHIVES_DIR}")

    if file_count == 0:
        print("ERROR: archive directory is empty — refusing to back up nothing", file=sys.stderr)
        return 1

    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    backup_key = f"pre-migration-{timestamp}.tar.gz"

    # --- Step 1: tar ---------------------------------------------------
    with tempfile.NamedTemporaryFile(
        suffix=".tar.gz", delete=False, mode="wb"
    ) as tmp:
        tmp_path = Path(tmp.name)

    print(f"Creating tarball at {tmp_path}...")
    with tarfile.open(tmp_path, "w:gz") as tf:
        tf.add(ARCHIVES_DIR, arcname="archives")
    tarball_size = tmp_path.stat().st_size
    print(f"Tarball size: {tarball_size:,} bytes ({tarball_size/1_048_576:.1f} MB)")

    # --- Step 2: hash --------------------------------------------------
    print("Computing SHA-256...")
    sha = hashlib.sha256()
    with open(tmp_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            sha.update(chunk)
    digest = sha.hexdigest()
    print(f"SHA-256: {digest}")

    # --- Step 3: upload to backup bucket ------------------------------
    print("Uploading to R2 backup bucket...")
    storage = R2Storage()
    with open(tmp_path, "rb") as f:
        content = f.read()
    storage.put_object(
        bucket=storage.config.backup_bucket,
        key=backup_key,
        content=content,
        content_type="application/gzip",
        expected_sha256=digest,
    )
    print(f"Uploaded to {storage.config.backup_bucket}/{backup_key}")

    # --- Step 4: round-trip verify -------------------------------------
    print("Downloading from R2 to verify integrity...")
    downloaded = storage.get_object(
        bucket=storage.config.backup_bucket, key=backup_key
    )
    downloaded_sha = hashlib.sha256(downloaded).hexdigest()
    if downloaded_sha != digest:
        print(
            f"ERROR: hash mismatch on round-trip!\n"
            f"  expected: {digest}\n"
            f"  got:      {downloaded_sha}",
            file=sys.stderr,
        )
        print("DO NOT PROCEED TO ARCHIVE MIGRATION. Investigate.", file=sys.stderr)
        return 2
    print("Round-trip hash verified.")

    # --- Step 5: log ---------------------------------------------------
    log_entry = f"""

## Pre-migration backup — {timestamp}

- Tarball: `{backup_key}` in bucket `{storage.config.backup_bucket}`
- Local files backed up: {file_count}
- Tarball size: {tarball_size:,} bytes ({tarball_size/1_048_576:.1f} MB)
- SHA-256: `{digest}`
- Round-trip verified: yes

Source: `{ARCHIVES_DIR}` (local-only, gitignored)
Retention: 90 days post-migration per `docs/ops/r2_retention_policy.md`
"""
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not LOG_PATH.exists():
        LOG_PATH.write_text("# R2 Migration Log\n")
    with open(LOG_PATH, "a") as log:
        log.write(log_entry)
    print(f"Log entry appended to {LOG_PATH}")

    # --- Cleanup -------------------------------------------------------
    tmp_path.unlink()
    print()
    print(f"✓ Pre-migration backup complete.")
    print(f"  Tarball: {storage.config.backup_bucket}/{backup_key}")
    print(f"  SHA-256: {digest}")
    print()
    print("Next: run scripts/r2_migrate_archives.py (W1.8).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
