# Deferred Judgment Log

Edge cases discovered during the Grind Phase that feel like the admissibility matrix produced the wrong outcome.

## The discipline

**Logged, not re-classified.** The matrix is frozen during the grind by design — see `docs/ops/matrix_revision_policy.md` and `docs/ops/freeze_list.md`. When a claim's classification feels wrong, the entry goes here as an observation. The matrix is not changed in the moment.

Entries accumulate until the next scheduled review checkpoint (every 50 packets for the first 500, every 250 to packet 5,000, every 1,000 thereafter). At each checkpoint:

- **Patterns across entries** → real matrix gap → matrix amended → mandatory full re-verification of all affected prior packets
- **No pattern, true edge cases** → acknowledge in log, continue grinding
- **Ambiguous** → defer to next checkpoint

The forcing function is the re-verification cost. Rule changes are expensive enough to stay rare. This asymmetry deliberately favors leaving the matrix alone unless change is clearly worth the cost.

## How to add an entry

```bash
cp deferred_judgment/TEMPLATE.md deferred_judgment/{packet_id}-{claim_index}.md
# Then fill in the fields.
```

Use the packet ID and claim index from the rejected/admitted claim. If the same packet has multiple deferred judgments, suffix each with `-0`, `-1`, etc.

## What does NOT belong here

- Validation errors (those go to the importer's normal error path)
- Source verification failures (those go to the verification gate output)
- Schema bugs (those are real bugs, file an issue)
- Style preferences ("I'd word this differently") — only true classification disagreements

## Related references

- `docs/ops/matrix_revision_policy.md` — full policy and review cadence
- `docs/ops/freeze_list.md` — what's frozen during the grind
- `src/thedose/application/admissibility.py` — the matrix itself (lines 149–162)
