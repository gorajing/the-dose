# Calibration Results — Sonnet vs. Opus

**Gate threshold:** <5% classification or admissibility-outcome disagreement
**Verdict:** **PASS** — Sonnet-primary approved

## Headline metrics

- Packets reviewed: 10
- Total claims across Sonnet packets: 12
- Classification disagreements: 0 (0.00%)
- Admissibility-outcome disagreements: 0 (0.00%)
- Missed authoritative sources (cumulative): 10

## Verdict breakdown

- concordant: 7
- minor-drift: 3

## Per-packet detail

| Ingredient | Sonnet claims | Original claims | Class disagreements | Outcome disagreements | Missed sources | Verdict |
|---|---|---|---|---|---|---|
| 1-2-hexanediol | 1 | 1 | 0 | 0 | 1 | minor-drift |
| allantoin | 1 | 1 | 0 | 0 | 0 | concordant |
| butylene-glycol | 1 | 1 | 0 | 0 | 1 | concordant |
| caprylic-capric-triglyceride | 1 | 1 | 0 | 0 | 1 | concordant |
| disodium-edta | 1 | 1 | 0 | 0 | 0 | concordant |
| niacinamide | 1 | 1 | 0 | 0 | 3 | concordant |
| phenoxyethanol | 3 | 2 | 0 | 0 | 0 | concordant |
| sodium-benzoate | 1 | 1 | 0 | 0 | 1 | concordant |
| sodium-hydroxide | 1 | 1 | 0 | 0 | 2 | minor-drift |
| tocopherol | 1 | 1 | 0 | 0 | 1 | minor-drift |

## Gate decision

Classification disagreement rate is **0.00%**, below the 5% threshold. **Sonnet-primary is approved** for the Grind Phase research workflow.

Next steps:
- Copy calibration/sonnet/*.json to calibration/gold-standard/ as the permanent dual-verified reference
- Update the research runbook's `research_metadata.claude_run.model` default to `claude-sonnet-4-6`
- Proceed to [W3.2] class template authoring with Sonnet as the production runtime for validation packets

## Caveats

- This is a sample of 10 packets, not the full corpus. The disagreement rate estimate has a confidence interval that narrows as more packets are evaluated.
- "Missed sources" counts Sonnet-omitted sources the Opus reviewer considered authoritative. Not all missed sources are disagreements — some are defensible differences in source roster.
- Hallucinated process narration (Sonnet describing actions it didn't take) is a separate concern from data-integrity disagreement. This metric does not capture it.
