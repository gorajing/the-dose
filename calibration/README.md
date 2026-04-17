# Calibration — Sonnet vs. Opus benchmark

Phase 0 task [W2] artifacts. Tests whether Sonnet 4.6 can produce research packets at <5% classification disagreement vs. Opus 4.7.

## Layout

```
calibration/
├── README.md             — this file
├── sample.json           — stratified random sample of 25 packets (W2.1)
├── sonnet/               — Sonnet-produced packets (W2.2)
├── reviews/              — Opus reviews of Sonnet packets (W2.3)
└── gold-standard/        — dual-verified reference packets (W2.5, after gate passes)
```

## Workflow

For each ingredient in `sample.json`:

1. **Sonnet run (W2.2):** Open a fresh Claude Code session using **Sonnet 4.6**. Run `/research-ingredient {ingredient}` without referencing the existing packet. Save output to `calibration/sonnet/{ingredient}.json`.

2. **Opus review (W2.3):** Open a fresh Claude Code session using **Opus 4.7**. Provide both the Sonnet packet and the original `research/{ingredient}.json`. Ask for: classification disagreements (admissibility, support_origin, support_specificity), missed sources, quality concerns. Save review to `calibration/reviews/{ingredient}.md`.

3. **Metrics tabulation (W2.4):** Run `python scripts/calibration_metrics.py` (to be authored) to compute disagreement rates and produce `docs/ops/calibration_results.md`.

4. **Decision (W2.5):** If overall classification disagreement < 5%, Sonnet-primary is approved. Copy the 25 sample packets to `calibration/gold-standard/` as the permanent reference.

## Why these 25

Stratified random across 5 ingredient classes (5 each) to surface class-specific weaknesses rather than averaging them out. See `sample.json` for the seeded selection method (deterministic and reproducible).

Sodium-hydroxide is intentionally in the sample — it has a known split CIR finding that's a useful stress test for any model's classification consistency.
