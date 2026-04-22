# 1000-Ingredient Operational Readiness

This document defines what "ready for 1000+ ingredients" means in
concrete pass/fail terms. It exists so the answer to "can we operate
at scale?" is a checklist, not a judgment call.

## Measured SLOs (2026-04-12)

Baseline captured on a fresh SQLite database with synthetic packets
(one regulatory claim per jurisdiction, one threshold, no byproducts).
Real packets with richer evidence will scale similarly.

| Operation | 500 items | 1000 items | Per-item |
|-----------|----------:|-----------:|---------:|
| `batch-import-research` (isolated sessions) | ~8.5s | 17.11s | **17ms** |
| `batch-import-research` (shared session, via `benchmark`) | 1.65s | ~3.3s | **3.3ms** |
| Re-import (hash short-circuit no-op) | ~4.7s | 9.39s | **9.4ms** |
| `verify-projection` (all ingredients) | 0.36s | 0.68s | **0.7ms** |
| `audit` | 0.05s | 0.11s | **0.1ms** |
| `queue reprioritize` | ~0s | ~0s | trivial |
| `search` (FTS5) | 2ms | 2ms | trivial |

## SLO Thresholds (pass/fail)

A run is **PASS** if all of these hold:

| Metric | Threshold |
|--------|-----------|
| `batch-import-research` per-item | ≤ 50ms |
| `batch-import-research` (1000 items) | ≤ 60s |
| `verify-projection` per-item | ≤ 5ms |
| `verify-projection` (1000 items) | ≤ 10s |
| `audit` (1000 items) | ≤ 5s |
| `dry-run` total (1000 items) | ≤ 90s |
| Batch failure rate on clean corpus | 0% |
| Projection drift on clean corpus | 0 |
| Audit errors on clean corpus | 0 |
| Audit warnings on clean corpus | ≤ 0.1% of ingredients |

Current baseline passes all of these by a comfortable margin.

## Dry-run command

```sh
thedose dry-run <packet-dir> --artifact-path <output.json>
```

Runs the full operational cycle as one command:
1. batch import (with failure isolation)
2. queue reprioritize
3. verify-projection
4. corpus audit

Returns exit code 0 if all phases pass SLO + integrity checks, 1 otherwise.
The artifact is machine-readable JSON suitable for regression comparison.

## Self-test procedure

To verify the system against these SLOs on a fresh database:

```sh
# 1. Fresh DB
export DATABASE_URL=sqlite:////tmp/thedose-test/test.db
mkdir -p /tmp/thedose-test
rm -f /tmp/thedose-test/test.db
uv run alembic upgrade head

# 2. Generate synthetic corpus
uv run thedose generate-test-corpus /tmp/thedose-test/corpus --count 1000

# 3. Run dry-run with artifact
uv run thedose dry-run /tmp/thedose-test/corpus \
  --artifact-path /tmp/thedose-test/dryrun.json

# 4. Inspect artifact
python3 -c "import json; d=json.load(open('/tmp/thedose-test/dryrun.json')); \
  print(f\"passed={d['passed']}, total={d['total_seconds']:.1f}s\")"
```

Expected output: `passed=True, total=17-60s` for 1000 synthetic packets.

## Failure triage

When a dry-run fails, consult the artifact's `phases` section:

### `batch_import.failed > 0`
Check `phases.batch_import.errors[]` for the top error patterns:
- `CAS number ... has invalid checksum` — malformed packet generation
- `INCI_NAME violates UNIQUE constraint` — duplicate ingredients (acceptable for retry packets; unacceptable otherwise)
- `IdentityConflictError` — same ingredient matched by both CAS and INCI → different ingredients
- Other validation errors → fix the packet, rerun

### `batch_import.rejected > 0`
Rejected imports persisted as `status=rejected` snapshots. This is not
necessarily a failure — it's the §8.3 fully-inadmissible path doing its
job. Triage via:
```sh
uv run thedose queue blockers
```
If `missing_ingredient_specific_evidence` dominates, the research needs
better source metadata, not better infrastructure.

### `verify_projection.drifted_count > 0`
Indicates stored accepted truth diverged from what the projection
function would produce. Root causes:
- Manual SQL edits outside `promote_accepted_state`
- Migration left stale data
- Older data from before the projection function landed

Fix with:
```sh
uv run thedose rebuild-accepted <ingredient-id>
```

### `audit.error_count > 0`
Each finding has a `category` field:
- `duplicate_cas` / `duplicate_inci` — data integrity violation; investigate via raw SQL
- `malformed_url` — source URLs need cleanup (not blocking, but fix before scale)
- `orphaned_queue_entry` — delete the orphan via SQL
- `active_snapshot_empty_truth` — `rebuild-accepted` on the affected ingredient

## Scale headroom (extrapolated)

Current baseline, extrapolated linearly (per-item times hold up as
measured because there are no N² operations in the hot paths):

| Corpus size | Batch import | Dry-run total |
|------------:|-------------:|--------------:|
| 1,000       | 17s          | 18s           |
| 5,000       | 85s          | 90s           |
| 10,000      | ~170s        | ~180s         |

Beyond ~10k ingredients the Postgres migration becomes worthwhile
(SQLite FTS5 joins start to dominate). At that point revisit:
- Bulk insert batching in `batch_import_research`
- Connection pooling on a real PG instance
- FTS5 → Postgres `tsvector`

## What "ready" does NOT include

- Production packet-generation pipeline (still ad-hoc)
- Real corpus validation — this doc measures synthetic ingredients
- Blocker taxonomy coverage of retrieval-layer errors (HTTP/PDF/CAPTCHA)
- Queue consumption loop (currently "claim and display", not "claim and process")
- Postgres migration path
