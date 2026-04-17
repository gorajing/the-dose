"""Migrate 442 archives from web/archives/ to Cloudflare R2 primary bucket.

[W1.8] — TheDose Phase 0. PREREQUISITE: [W1.5] pre-migration backup
must have completed successfully. If it hasn't, stop and run that first.

Procedure:
1. Walk web/archives/ recursively
2. For each file: compute SHA-256, determine content type from extension
3. Upload to primary bucket as archives/{sha256}.{ext}
4. Insert row into source_archive table: (source_url=NULL initially,
   sha256, fetched_at=now(), content_type, byte_size, archived_by='migration')
5. Re-download from R2, hash-verify
6. Log progress every 25 files; full results in
   docs/ops/r2_migration_log.md

Usage:
    export $(grep -v '^#' .env | xargs)
    uv run python scripts/r2_migrate_archives.py

This script does NOT delete web/archives/. That's the 90-day retention
cron (separate). This script only ADDS content to R2.
"""

from __future__ import annotations

import hashlib
import mimetypes
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

from thedose.infrastructure.persistence.database import session_scope
from thedose.infrastructure.r2_storage import R2Storage


ARCHIVES_DIR = Path("web/archives")
LOG_PATH = Path("docs/ops/r2_migration_log.md")


def main() -> int:
    if not ARCHIVES_DIR.exists():
        print(f"ERROR: {ARCHIVES_DIR} does not exist", file=sys.stderr)
        return 1

    files = [p for p in ARCHIVES_DIR.rglob("*") if p.is_file()]
    file_count = len(files)
    print(f"Found {file_count} files to migrate.")

    # Sanity check: don't migrate an empty dir
    if file_count == 0:
        print("ERROR: nothing to migrate", file=sys.stderr)
        return 1

    # Warn loudly if pre-migration backup wasn't done
    if not LOG_PATH.exists() or "Pre-migration backup" not in LOG_PATH.read_text():
        print(
            "ERROR: No pre-migration backup log entry found. "
            "Run scripts/r2_pre_migration_backup.py first.",
            file=sys.stderr,
        )
        return 1

    storage = R2Storage()
    bucket = storage.config.primary_bucket
    print(f"Target bucket: {bucket}")

    migrated = 0
    skipped = 0
    failed = 0
    failures: list[tuple[Path, str]] = []
    size_total = 0

    now = datetime.now(UTC)

    with session_scope() as session:
        from thedose.infrastructure.persistence.models.source_archive import (
            SourceArchiveModel,
        )

        # Index existing source_archive rows by sha256 to avoid duplicate inserts
        existing_hashes = {
            row.sha256 for row in session.query(SourceArchiveModel.sha256).all()
        }

        for i, file_path in enumerate(files, start=1):
            try:
                content = file_path.read_bytes()
                digest = hashlib.sha256(content).hexdigest()
                ext = file_path.suffix.lstrip(".") or "bin"
                key = f"archives/{digest}.{ext}"
                content_type, _ = mimetypes.guess_type(file_path.name)

                # Skip if already migrated
                if digest in existing_hashes:
                    skipped += 1
                else:
                    # Upload with hash-verify
                    storage.put_object(
                        bucket=bucket,
                        key=key,
                        content=content,
                        content_type=content_type,
                        expected_sha256=digest,
                    )

                    # Insert DB row
                    session.add(
                        SourceArchiveModel(
                            id=str(uuid.uuid4()),
                            source_url=None,  # backfilled in W1.10
                            sha256=digest,
                            fetched_at=now,
                            content_type=content_type,
                            byte_size=len(content),
                            archived_by="migration",
                        )
                    )
                    existing_hashes.add(digest)
                    migrated += 1
                    size_total += len(content)

                if i % 25 == 0:
                    print(
                        f"  [{i}/{file_count}] migrated={migrated} "
                        f"skipped={skipped} failed={failed}"
                    )

            except Exception as exc:
                failed += 1
                failures.append((file_path, str(exc)[:200]))
                print(
                    f"  [X] {file_path.relative_to(ARCHIVES_DIR)}: {exc}",
                    file=sys.stderr,
                )

    # --- Log ---------------------------------------------------------
    ts = now.strftime("%Y%m%d-%H%M%S")
    log_entry = f"""

## Archive migration — {ts}

- Files scanned: {file_count}
- Migrated (new to R2): {migrated}
- Skipped (already in source_archive): {skipped}
- Failed: {failed}
- Bytes uploaded: {size_total:,} ({size_total/1_048_576:.1f} MB)
- Bucket: `{bucket}`
"""
    if failures:
        log_entry += "\n### Failures\n"
        for path, err in failures:
            log_entry += f"- `{path.relative_to(ARCHIVES_DIR)}`: {err}\n"
    with open(LOG_PATH, "a") as log:
        log.write(log_entry)
    print(f"Log entry appended to {LOG_PATH}")

    print()
    print(f"✓ Migration complete.")
    print(f"  Scanned: {file_count}")
    print(f"  Migrated: {migrated}")
    print(f"  Skipped: {skipped}")
    print(f"  Failed: {failed}")
    if failed > 0:
        print(f"\n⚠  {failed} failures logged. Review before considering migration complete.")
        return 2

    print()
    print("Next: run verification (re-verify corpus against R2-stored archives).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
