# R2 Migration Log


## Pre-migration backup — 20260417-070654

- Tarball: `pre-migration-20260417-070654.tar.gz` in bucket `thedose-archives-backup`
- Local files backed up: 442
- Tarball size: 62,420,809 bytes (59.5 MB)
- SHA-256: `d97c49803b8d40a42292a0eebe62e6c680d3a22e3e528c4dc3431b594f6703bd`
- Round-trip verified: yes

Source: `web/archives` (local-only, gitignored)
Retention: 90 days post-migration per `docs/ops/r2_retention_policy.md`


## Archive migration — 20260417-070957

- Files scanned: 442
- Migrated (new to R2): 440
- Skipped (already in source_archive): 2
- Failed: 0
- Bytes uploaded: 92,054,004 (87.8 MB)
- Bucket: `thedose-archives-primary`
