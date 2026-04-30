# Tranche 8 — QRT cap-omission triage log

Started: 2026-04-30
Status: Calibration phase (no refreshes initiated)

## Context

PR #12 shipped the QRT cap-omission audit script + initial report. Of 273 packets, 43 hit the predicate; 31 were classified `needs_fr_check` (FR-like cross-check material in the packet's source list) and 12 as `qrt_only` (QRT abbreviation only, no FR cited).

Jin proposed beginning refresh-PR work with batch 1 (high-impact formulation workhorses), then stratified sampling across distinct ingredient classes before deciding whether to charge through the remaining candidates manually or build Phase 2 (FR PDF parsing).

## Methodology

For each candidate:
1. Locate primary FR source (CIR PDF in `web/archives/` or PubMed/IJT abstract via NCBI efetch).
2. Read the conclusion section / abstract.
3. Search for percentage patterns near the INCI in the FR body.
4. Compare against packet's encoded `status` / `max_concentration` / `conditions`.
5. Bucket the result.

Bucket definitions (per Jin, 2026-04-30):
- **`true_cap_omission`** — FR contains a numerical concentration cap; the packet's encoding is missing it. The Rosmarinus pattern.
- **`false_positive_as_used`** — FR's conclusion is qualifier-only ("safe in present practices of use and concentration when formulated to be [non-X]"); no numerical cap exists in the FR. The packet's encoding is faithful.
- **`already_encoded_non_percent_cap`** — FR has a non-percentage cap (e.g., MW limit, product-type-specific guidance) that the packet's `conditions` field already captures.
- **`needs_full_fr`** — Abstract / accessible content insufficient to bucket; full FR text needed.

## Per-candidate findings

### Batch 1: high-impact formulation workhorses (6 candidates, all checked)

| Slug | FR source | Bucket | Notes |
|---|---|---|---|
| `polysorbate-20` | CIR PDF (PSorba_062015_FR_0.pdf, p.11) | `false_positive_as_used` | Conclusion: "products containing these ingredients should be formulated to be non-irritating." % patterns in body are study test concentrations. |
| `polysorbate-60` | Same FR as Polysorbate 20 | `false_positive_as_used` | Same conclusion. |
| `acetyl-glucosamine` | CIR PDF (FR_Glucosamine_062022.pdf, p.18) | `false_positive_as_used` | Conclusion: "safe in the present practices of use and concentration described in this safety assessment when formulated to be non-irritating." % patterns are reported-use survey data, not regulatory limits. |
| `cocamidopropyl-betaine` | PubMed/IJT (PMID 22869896) | `false_positive_as_used` | Conclusion: "when formulated to be nonsensitizing (which may be based on a quantitative risk assessment), these ingredients are safe." Qualifier targets DMAPA/amidoamine impurities, not concentration. |
| `peg-40-hydrogenated-castor-oil` | CIR PDF (pegoil122012final.pdf, p.10) | `false_positive_as_used` | Conclusion covers 130 PEGylated oils with same as-used qualifier. |
| `hydrolyzed-wheat-protein` | CIR PDF (wheatp062014final.pdf, p.11) | `already_encoded_non_percent_cap` | FR cap is MW (≤3500 Da weight-average); packet's `conditions` already encodes this verbatim. Predicate fired because qualifier text ("when formulated to") matched, but the cap isn't missing. |

Batch 1 totals: **0 `true_cap_omission`, 5 `false_positive_as_used`, 1 `already_encoded_non_percent_cap`.**

### Stratified sample: 10 candidates across distinct ingredient classes

Sampled to test whether the surfactant/emulsifier batch 1 false-positive rate generalizes or whether other classes (especially botanicals — Rosmarinus's class) behave differently.

| Slug | Class | FR source | Bucket | Notes |
|---|---|---|---|---|
| `centella-asiatica-extract` | active (botanical) | PubMed (PMID 36812692) | `false_positive_as_used` | "safe ... when formulated to be non-sensitizing." |
| `chamomilla-recutita-matricaria-flower-extract` | active (botanical) | CIR PDF (chamomilla recutita.pdf) | `false_positive_as_used` | Conclusion qualifier-only. % patterns in body are reported-use survey data (10%, 0.5%, 0.3%, 0.2%) — NOT regulatory caps. |
| `camellia-sinensis-leaf-extract` | active (botanical) | PubMed (PMID 31840549) | `false_positive_as_used` | "safe ... when formulated to be nonsensitizing." Conclusion adds non-CIR-binding constituent-awareness guidance. |
| `butyrospermum-parkii-butter` | emollient (botanical butter) | PubMed (PMID 38166445) | `false_positive_as_used` | "safe in the present practices of use and concentration when formulated to be non-sensitizing." |
| `tridecyl-trimellitate` | emollient (ester) | PubMed (PMID 38158838) | `false_positive_as_used` | "safe in the current practices of use and concentration when formulated to be non-irritating." |
| `potassium-hydroxide` | ph_buffer (alkali) | PubMed (PMID 34514896) | `already_encoded_non_percent_cap` | Conclusion has TWO clauses: hair-straighteners/depilatories with use-condition rule + "all other practices when formulated to be nonirritating." Packet's `conditions` already captures the hair-straightener clause. |
| `benzyl-salicylate` | fragrance allergen | CIR PDF (bensal042019FR.pdf, p.4) | `false_positive_as_used` | CIR conclusion is qualifier-only ("formulated to be non-irritating and non-sensitizing, may be based on QRA"). % patterns in body include EU Annex III 0.001% labeling threshold (CosIng coverage, not CIR), 0.5% light-stabilizer use, 12.8% lip-product reported use. None are CIR caps. |
| `leuconostoc-radish-root-ferment-filtrate` | preservative | CIR PDF (TR_RadishRoot_122021.pdf) | `false_positive_as_used` | "safe ... when formulated to be non-sensitizing." % patterns are reported-use survey (1.1% leave-on, 0.03% spray). |
| `decyl-glucoside` | surfactant | PubMed (PMID 24174472) | `false_positive_as_used` | "safe ... when formulated to be nonirritating." Confirms surfactant class consistency (this was the surfactant control in the strata). |
| `linoleic-acid` | fatty acid | CIR PDF (facids042019finalrep.pdf) | `false_positive_as_used` | "safe ... when formulated to be non-irritating and non-sensitizing." |

Stratified sample totals: **0 `true_cap_omission`, 9 `false_positive_as_used`, 1 `already_encoded_non_percent_cap`.**

## Aggregate

| Bucket | Count |
|---|---|
| `true_cap_omission` | **0** |
| `false_positive_as_used` | 14 |
| `already_encoded_non_percent_cap` | 2 |
| `needs_full_fr` | 0 |
| **Total triaged** | **16 / 31** |

## Calibration update on the predicate

**The qualifier-text predicate is high-recall but near-zero precision for the Rosmarinus failure mode.** Across 16 triaged candidates spanning 7 ingredient classes (botanical extracts, emollient butters/esters, alkali salts, fragrance allergens, preservatives, surfactants, fatty acids), zero contained an FR-level numerical concentration cap that the packet's encoding had dropped.

Why the predicate misfires this way: the phrase "when formulated to" / "non-sensitizing" / "non-irritating" is *the standard CIR conclusion language* across the entire CIR safety-assessment corpus. It is the SOP wording for an "as-used safe" verdict where the Panel does NOT impose a numerical cap. Treating that wording as a signal of cap omission was a category error.

The Rosmarinus pattern was an outlier:
- The FR contained an explicit additional numerical clause: "safe at ≤0.2% in leave-on products."
- The QRT abbreviation collapsed both clauses into the qualifier alone, dropping the numerical clause.
- This bidirectional structure (qualifier + numerical, where the QRT keeps only the qualifier) is what made it a true cap-omission.

A better predicate would search the FR for a percentage-bearing safety statement (e.g., "safe at ≤X%", "when used at no more than X%") and compare against the QRT row's text. That's Phase 2 PDF parsing — a much narrower and more targeted analysis than the current Phase 1 catches.

## Refined hypothesis about Rosmarinus

Rosmarinus appears to be a genuinely rare specific case rather than the leading edge of a corpus-wide failure mode. The original deferred-judgment doc estimated "30-60 candidates" based on the Phase 1 predicate; the actual base rate of true cap-omissions in the triaged 16 is **0**, which is consistent with Rosmarinus being a ~1-in-273 outlier rather than a class pattern.

This doesn't invalidate the audit. It validates a different hypothesis than the one it set out to test: **CIR's QRT abbreviation is, on the corpus we have, mostly faithful to the underlying FR conclusion**. That's a publishable calibration finding — quantifying the rate of QRT-vs-FR drift, not just reacting to a single discovered case.

## Recommendation

1. **No refresh action on the 16 triaged candidates.** Their packets faithfully reflect their FRs.
2. **Pause Phase 1 manual triage** of the remaining 15 candidates. The strata covered so far span the major functional classes; sampling deeper is unlikely to find a true cap-omission given the consistency of the false-positive pattern.
3. **Phase 2 (PDF parsing) becomes optional, not urgent.** If shipped, it should target a narrower predicate: "FR contains a sentence matching `safe.{0,200}\d+(\.\d+)?\s*%[^.]{0,80}(leave-on|rinse-off|in lip|maximum)` for the INCI, and the corresponding QRT row does NOT carry that percentage." That'd find the next Rosmarinus if one exists.
4. **Update the deferred-judgment doc** with the calibration result so the Rosmarinus finding is contextualized as "rare specific case" rather than "leading edge of a class."
5. **Tranche 8 closes here as a calibration tranche.** No corpus refreshes; the deliverables are the audit script (PR #12), the triage log (this doc), and the refined hypothesis about QRT abbreviation drift rates.

## Method-freeze notes

This finding does not propose a matrix amendment. Per CLAUDE.md "Method freeze (Grind Phase)," the admissibility matrix is frozen — the SQ verdict was always admissible regardless of cap encoding. The audit and triage are encoding-completeness work, not classification work, and neither the audit's predicate nor the triage's bucketing affects the matrix.
