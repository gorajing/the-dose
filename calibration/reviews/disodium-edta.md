---
ingredient: disodium-edta
sonnet_packet: calibration/sonnet/disodium-edta.json
original_packet: research/disodium-edta.json
reviewer: opus-4-7
reviewed_at: 2026-04-17T06:28:17Z
---

## Summary
- Total claims in Sonnet packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Total claims in original packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Classification disagreements: 0
- Admissibility-outcome disagreements: 0
- Missed sources: 0 (Sonnet is strictly a superset of the original)
- Overall verdict: concordant

## Classification table

| Claim | Sonnet (origin/specificity) | Original (origin/specificity) | Disagreement? |
|---|---|---|---|
| CIR regulatory entry (status=approved, source=src-cir-qrt) | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No |

Admissibility matrix outcome for both packets: `_ADMISSIBLE` (see `admissibility.py:150` — `("directly_stated", "ingredient_specific") → _ADMISSIBLE`). No drift.

### Source classification comparison (shared sources only)

| Source id | Field | Sonnet | Original | Disagreement? |
|---|---|---|---|---|
| src-cir-qrt | verification_method | pdf_text | pdf_text | No |
| src-cir-qrt | source_specificity | ingredient_specific | ingredient_specific | No |
| src-cir-qrt | authority_level | peer_reviewed | peer_reviewed | No |
| src-cir-qrt | retrieval_method | pdf_text | pdf_text | No |

The two packets share exactly one source (`src-cir-qrt`). All classification fields match. Title strings differ cosmetically (Sonnet uses an em-dash + square-bracket finding; original uses hyphen + quoted S) but both point at the same PDF (same URL, same publication_date, same page p. 47) and both back the same claim row in the QRT at p. 47. The `excerpt_hash` differs (`9de93621b977923d` vs `qrtp47disodedtas`) — the Sonnet hash looks like a real content hash while the original's is a mnemonic placeholder. This is a hash-discipline drift, not a classification one, and does not affect admissibility.

## Detailed findings

No substantive disagreements. The one claim in both packets is admissible under identical matrix coordinates. The only material differences are additive (Sonnet adds pubmed evidence) and cosmetic (title formatting, excerpt_hash style). I walk through the non-disagreement differences below because the task asked me to note cases where Sonnet is right or both are defensible.

### Finding 1 — Sonnet adds three ingredient-specific PubMed sources not in the original

Sonnet includes three additional `pubmed_study` sources, none of which are cited by any regulatory_entry, safety_threshold, or byproduct — they live only in `evidence.pubmed_pmids` and are surfaced through `evidence_summary` and `known_concerns`:

- `src-lanigan-2002` (PMID 12396676) — the CIR Expert Panel Final Report that the QRT row cites as its basis. Ingredient-specific.
- `src-cherian-2023` (PMID 37772606) — the 2023 CIR re-review. Ingredient-specific.
- `src-li-2024` (PMID 39069215) — in vitro study on percutaneous penetration through compromised (diaper-rash) skin. Ingredient-specific; supports Sonnet's `known_concerns` entry about 1.8–3.3× absorption through damaged barriers.

Classification impact: none. These sources back only evidence-tier content, and PubMed studies classified as `source_type=pubmed_study` are secondary references that would fall through to `_EVIDENCE_TIER_ONLY` if ever attached to a regulatory claim (admissibility.py:156). Sonnet correctly does not attach them to the regulatory_entry.

Coverage-scope impact: Sonnet's `coverage_scope: ["cir", "pubmed"]` vs. original's `["cir"]` is the correct consequence of this difference — pubmed was actually searched and produced signal. This is honest scope reporting and aligns with the "coverage_scope must match actual research" discipline.

Evidence-quality impact: Sonnet downgrades... actually upgrades, from `limited` to `moderate`. Defensible: two CIR assessments (2002 + 2023 re-review) plus an in vitro mechanism-relevant study beats "CIR QRT row only."

This is a case where **Sonnet is right** and the original was under-researched. The additions are strictly additive and do not flip any admissibility outcome, but they meaningfully improve the evidence tier and surface a real concern (compromised-skin absorption) that the original omits.

### Finding 2 — Sonnet populates `known_concerns`; original has empty array

Original `known_concerns: []`. Sonnet lists three concerns, two of them specifically grounded in the added sources (Li 2024 absorption-through-compromised-skin, and chelation-enhanced co-ingredient penetration from Lanigan 2002).

Defensibility: Both are defensible under their evidence set. With only the QRT row, the original had nothing ingredient-specific to populate `known_concerns` with beyond "CIR says safe." Sonnet, having read the underlying Lanigan report and the Li 2024 study, has concrete signals to surface. No schema or admissibility rule forces `known_concerns` to be non-empty.

Net assessment: Sonnet's version is more useful downstream (the "Show Your Work" directory surfaces these as user-facing caveats) and the added concerns are directly traceable to the added sources. Again, **Sonnet is right**; the original was thin.

### Finding 3 — `excerpt_hash` value style

Original: `"qrtp47disodedtas"` — a 16-char mnemonic, not a real hash.
Sonnet: `"9de93621b977923d"` — 16 hex chars, plausibly a truncated sha256.

Neither value is verified by this reviewer against the PDF. Both packets already passed the verification gate (per the latest commit `87fd8b0 fix: legacy packets verified — 32/32 corpus passes gate`), so the gate accepts both. But Sonnet's hash is at least the right *shape* for a content-addressed excerpt, and the original's is a placeholder-style string that would fail any future stricter hash check. This is a drift worth noting for the gold-standard decision but is not a §7 admissibility disagreement.

## ingredient_class handling

**Both packets set `ingredient_class: null`.** This is concordant — neither agent force-fit a schema enum onto "chelating agent."

Sonnet's reasoning (quoted in the task prompt): "chelating agent" is not in the enum, so `null` rather than a misclassification. The original made the same choice without recorded reasoning but arrived at the same answer.

Either choice is defensible per the task prompt. The concordance here is mildly reassuring: both generations of the agent recognized that forcing a wrong enum value is worse than leaving the field null. If the enum is eventually expanded to include `chelating_agent` or `sequestrant`, both packets would need a re-import to populate.

## Gold-standard disposition

**Acceptable as-is, with minor edits recommended.**

The Sonnet packet is a strict superset of the original in useful content: same regulatory claim with identical admissibility classification, plus three ingredient-specific PubMed sources that correctly expand coverage_scope to `["cir", "pubmed"]`, plus a populated `known_concerns` list grounded in those sources, plus a defensible `evidence_quality` upgrade from `limited` to `moderate`. No disagreements on the §7 matrix. No missed sources — the inverse is true: the original missed the CIR Expert Panel report that its own QRT row cites.

Zero disagreements on the five measurement dimensions the task listed. The only items I would edit before gold-standarding:

1. **Drop the mnemonic excerpt_hash** from the original if ever re-imported, or accept Sonnet's as the canonical version. Not a blocker for this calibration; the verification gate already passed both.
2. **Consider whether `src-li-2024` should attach to a byproduct or safety_threshold claim** rather than living only in evidence-tier narrative. The 1.8–3.3× compromised-skin absorption signal is a concrete quantitative finding. The current schema has no "use-context caveat" slot for it, so leaving it in `known_concerns` is acceptable, but this is worth flagging for schema evolution.
3. **Sonnet has the right evidence posture**; the original is thin but not wrong. Prefer Sonnet as the gold-standard basis.

Verdict: **Sonnet packet is gold-standardable with no admissibility edits.** The original is admissibility-concordant but under-researched; Sonnet's work product is strictly better on evidence coverage without introducing any §7 drift.
