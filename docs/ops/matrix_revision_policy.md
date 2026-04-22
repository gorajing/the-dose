# Admissibility Matrix Revision Policy

**Status:** In force from end of Phase 0 (~mid-May 2026) through soft launch (~late November 2026, ~packet 1,000).
**Authoritative reference:** `src/thedose/application/admissibility.py` lines 149–162 contain the matrix.

## The matrix is frozen

Six rule outcomes plus a conservative INADMISSIBLE default for unknown `(support_origin, support_specificity)` combinations. **Frozen for the duration of the Grind Phase.** No edits to the matrix without going through the explicit revision process below.

This is deliberate. The throughput bottleneck during Phase 1 was not capacity, complexity, tools, or sources — it was constant re-entry into design mode. The freeze exists to break that loop so the corpus can grow.

## How edge cases are handled in-flight

When a researcher (Jin or any agent acting under his direction) encounters a claim where the matrix outcome feels wrong:

1. **Do not re-classify.** The classification stands.
2. **Log to `deferred_judgment/{packet_id}-{claim_index}.md`** using the template at `deferred_judgment/TEMPLATE.md`.
3. **Continue the grind.** No pause, no escalation in the moment.

The accumulating log is the signal. One entry is an edge case. A pattern across several entries is a real matrix gap.

## Review checkpoints

Reviews happen at scheduled corpus-size milestones, not on demand:

| Corpus size | Review every |
|---|---|
| 0 – 500 packets | 50 packets |
| 500 – 5,000 | 250 packets |
| 5,000+ | 1,000 packets |

At each checkpoint, ~30 minutes:

1. Read the new entries in `deferred_judgment/` since last review.
2. Look for clusters by `support_origin × support_specificity` combination, by ingredient class, or by jurisdiction.
3. Categorize:
   - **Pattern → real matrix gap** — proceed to revision process below
   - **No pattern → true edge cases** — annotate the log entries with `acknowledged_at: YYYY-MM-DD`, continue
   - **Ambiguous** — defer to next checkpoint (annotate with `deferred_again: YYYY-MM-DD`)

## Revision process (when a checkpoint identifies a real gap)

Triggered only by checkpoint review, never in-flight. Steps:

1. **Pause the grind.** No new research production until the revision is complete.
2. **Draft the matrix change.** Edit `src/thedose/application/admissibility.py`. Update the rule version constant (`ADMISSIBILITY_RULES_VERSION`) — bump the minor version (e.g., `"1.0"` → `"1.1"`).
3. **Re-evaluate all affected prior packets.** Run a script that walks the corpus, identifies snapshots whose claims would now classify differently, and re-runs `evaluate_claim()` on each. Update affected snapshots and any downstream accepted-truth projections.
4. **Re-verify affected packets.** Run the source verification gate (`docs/ops/scripts/verify_sources.py`) on all changed packets to confirm nothing structural broke.
5. **Update tests.** New rule outcomes must be covered by unit tests in `tests/unit/test_admissibility.py`.
6. **Document the change.** Append to `docs/ops/matrix_revision_log.md` (append-only):
   - Date
   - Rule version transition
   - What changed
   - Number of packets affected
   - Number of packets re-verified
7. **Resume the grind.**

## The forcing function

The mandatory full re-verification cost makes rule changes deliberately expensive. At packet 100, re-verification is maybe a few hours. At packet 1,000, it's 1–2 days. At packet 10,000, it's a real project of its own.

**This asymmetry is the point.** It favors leaving the matrix alone unless the change is clearly worth the cost. "I think this rule could be slightly better" doesn't survive the cost test. "We've found 23 packets where the matrix is producing systematically wrong outcomes" does.

## What happens at soft launch

This policy continues into the post-launch period unchanged. The freeze isn't tied to the Grind Phase — it's tied to having a stable enough rule set that public claims can rely on it. The first major review of the matrix as a whole happens after launch with operational data, not before.

## Exceptions

There are no exceptions to this policy during the Grind Phase. Discovering a true bug in the matrix code (e.g., an off-by-one in a string comparison) is a bug fix, not a rule change — fix it, but do not call it a matrix revision and do not invoke the re-verification process unless a rule outcome actually changes.

## Related references

- `src/thedose/application/admissibility.py` — the matrix
- `deferred_judgment/README.md` — how to log edge cases
- `docs/ops/freeze_list.md` — what else is frozen during the Grind Phase
- Phase 0 design spec at `docs/superpowers/specs/2026-04-16-thedose-phase-0-design.md` (sections "Frozen during grind" and "Policy: matrix revision")
