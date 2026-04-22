---
ingredient: sodium-hydroxide
sonnet_packet: calibration/sonnet/sodium-hydroxide.json
original_packet: research/sodium-hydroxide.json
reviewer: opus-4-7
reviewed_at: 2026-04-17T06:40:14Z
---

## Summary
- Total claims in Sonnet packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Total claims in original packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Classification disagreements: 0
- Admissibility-outcome disagreements: 0
- Missed sources: 2 Sonnet omissions (CIR 2015 Final Report `src-cir-inorganic-hydroxides-2015`; Burnett et al. 2021 amended re-review) plus 1 original omission (2 PubMed clinical studies: Sishi 2019 / Tackey 2013). Net: original carries 2 ingredient-specific CIR assessment documents Sonnet lacks; Sonnet carries 2 peer-reviewed primary-literature studies the original lacks.
- Overall verdict: minor-drift

## Classification table

| Claim | Sonnet (origin/specificity) | Original (origin/specificity) | Disagreement? |
|---|---|---|---|
| regulatory_entries[0] — CIR `approved` + conditions (SQ finding), support from `src-cir-qrt` | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No |

Both packets resolve to `_ADMISSIBLE` under the §7 rule matrix at `src/thedose/application/admissibility.py:150`. No safety_thresholds or byproducts in either packet, so nothing else to tabulate. Admissibility outcomes are identical.

## Source-level comparison

### Shared sources

| Source ID | Sonnet (verification / specificity) | Original (verification / specificity) | Disagreement? |
|---|---|---|---|
| `src-cir-qrt` | pdf_text / ingredient_specific | pdf_text / ingredient_specific | No |

### Sonnet-only sources
- `src-sishi-2019` — Sishi VNB et al., S Afr Med J 2019 (PMID 31865956). Peer-reviewed clinical study of lye vs. no-lye relaxer pH.
- `src-tackey-2013` — Tackey RN et al., J Cosmet Sci 2013 (PMID 23578834). Cytokine / PGE2 response comparison lye vs. no-lye.

### Original-only sources
- `src-cir-inorganic-hydroxides-2015` — the actual CIR Final Safety Assessment PDF (Sept 2015). Source anchoring the QRT row.
- `src-burnett-2021` — Burnett, Bergfeld, Belsito et al., Int J Toxicol 2021; amended re-review of the 2015 final report.

## Detailed findings

### 1. SQ conditions text — substantively faithful in both, with minor punctuation drift
Both packets populate `regulatory_entries[0].conditions` with the Detail-column text from the CIR QRT SQ row, and both preserve the two-clause structure distinguishing (a) hair straighteners / depilatories under conditions of recommended use with skin-contact caveat from (b) all other uses safe when formulated to be non-irritating. Neither truncates nor summarizes the Detail column. The only differences in the conditions string:

- Sonnet: `"...recommended use: users should minimize..."` (colon separator before the skin-contact caveat).
- Original: `"...recommended use; users should minimize..."` (semicolon).

The original's `excerpt_text` actually uses a colon even though its `conditions` field uses a semicolon — i.e., the original is internally inconsistent. Sonnet is internally consistent (colon in both). The semantic content is identical. Neither variant materially misrepresents the QRT row. This is sub-threshold drift.

### 2. Citation date and page reference — factual divergence (cannot adjudicate without the PDF)
- Sonnet: `"Final report 12/2015 available from CIR"`; page reference `p. 121`; `assessment_date: "2015-12-01"`.
- Original: `"Final report 09/2015 available from CIR"`; page reference `p. 120`; `assessment_date: "2015-09-01"`.

Both claim to be reading the same document (`QRT-122017revised072018.pdf`). The citation date should be verbatim from the QRT Citation column. Sonnet and Original cannot both be right. The original's `src-cir-inorganic-hydroxides-2015` supporting source is independently dated September 2015 and titled "Final Safety Assessment on Inorganic Hydroxides as Used in Cosmetics (Final Report, September 2015)" — this is corroborating evidence for the `09/2015` date. Sonnet's `12/2015` is not independently supported by any other source in its packet. Probability leans toward the original being correct on the citation date.

Impact on admissibility: **none**. The rule matrix doesn't consult assessment_date.
Impact on audit fidelity: **moderate**. The excerpt_text is supposed to be the literal PDF row text; a 3-month drift in a verbatim field is a red flag, especially as a benchmark packet.

### 3. Missed source — CIR 2015 Final Safety Assessment (`src-cir-inorganic-hydroxides-2015`)
The original carries the underlying CIR Final Safety Assessment PDF (2015) as a separate source. Sonnet folds the QRT row into a single `src-cir-qrt` entry and does not separately cite the final-report document that the QRT row's "Citation" column points at. Same pattern seen in the 1,2-hexanediol calibration review: Sonnet tends to anchor everything on the QRT and skip the linked underlying CIR assessment publication.

Impact on admissibility: **none**. The QRT alone is admissible ingredient-specific support; the final-report PDF is corroborative.
Impact on audit depth: **moderate**. The QRT is a summary table; the final report is the primary document. A reviewer auditing "where does this claim come from?" should land on both. Sonnet's omission reduces audit depth to one document.

### 4. Missed source — Burnett et al. 2021 amended re-review
The 2021 amended re-review (Int J Toxicol 2021) revisits the 2015 assessment. Sonnet does not cite it. This is a material omission for a recency signal: the QRT (12/2017, revised 07/2018) predates the 2021 re-review, so a current-state reader should know that the Panel re-examined the ingredient post-QRT and did not change the finding. Sonnet lacks this signal.

Impact on admissibility: **none**. The QRT's admissibility is unaffected.
Impact on evidence quality: **notable**. For an ingredient where reg-status recency is a soft confidence input, missing a 2021 re-review is a meaningful drift relative to the original.

### 5. Sonnet-added sources — primary literature strengthens product-level narrative
Sonnet adds two PubMed clinical studies that the original lacks:
- Sishi 2019 (PMID 31865956): relaxer pH is corrosive (median 12.36).
- Tackey 2013 (PMID 23578834): cytokine / PGE2 response elevated in lye vs. no-lye.

These are not load-bearing for admissibility of the single CIR regulatory_entry. They are load-bearing for the `evidence.known_concerns` narrative and for any future product-level adjudicator that wants to trace "why does the SQ qualifier exist" back to primary clinical literature. In the context of the NaOH benchmark specifically (see §7 below), these studies directly document the use-case where the SQ caveat bites — high-pH relaxers causing skin corrosion and inflammation. Sonnet's evidence scaffolding is stronger on the product-level use-case front than the original's.

### 6. Evidence quality — mixed direction
- Sonnet: `evidence_quality: "moderate"`, `pubmed_pmids: ["31865956", "23578834"]`.
- Original: `evidence_quality: "limited"`, `pubmed_pmids: []`.

Sonnet's `"moderate"` rating is defensible given the two PubMed studies it cites. The original self-rates `"limited"` because it carries zero PubMed PMIDs despite having `pubmed` in `coverage_scope`. Under the coverage-scope-must-match-actual-research discipline, the original arguably should not have declared `pubmed` in coverage_scope at all — it did the CIR work but did not do PubMed work. Sonnet's `pubmed` scope declaration is actually supported by two PMIDs; the original's `pubmed` scope declaration is not directly backed by any PubMed retrievals. Advantage: Sonnet.

### 7. Product-level adjudication — Sonnet flags the split-applicability concern; original does not
The user's prompt calls out that the Sonnet agent flagged unprompted "a consumer seeing this on a moisturizer gets a misleading 'qualified' signal." That concern is embedded in the Sonnet packet's `evidence.known_concerns` as:
> "pH-dependent safety profile: fully neutralized trace quantities in leave-on products differ substantially from rinse-off alkaline formulations"
and
> "At high pH (above 11.5, as in hair relaxers) sodium hydroxide is corrosive to skin; the CIR SQ qualification requires non-irritating formulation"

The original packet makes a **similar** observation but frames it differently:
> "In leave-on skin care formulations, sodium hydroxide is used at trace concentrations (0.01-0.5%) purely for pH adjustment; at these levels it is fully neutralized in the finished product and does not pose a caustic risk"
and its summary contains:
> "The QRT Finding 'SQ' and the specific hair-straightener/depilatory language reflect the dual-use nature of sodium hydroxide: it is safe as a trace pH adjuster in leave-on products, but in high-concentration professional applications (relaxers, depilatories) the caustic nature requires the recommended-use restrictions."

So both packets recognize the split-applicability issue. The difference is directional framing:
- Sonnet framing is adversarial: "the SQ qualifier applied to a leave-on moisturizer is misleading because the qualifier is about relaxer use." This is the product-level-adjudicator stance.
- Original framing is exculpatory: "the SQ qualifier is only relevant to relaxers, so for trace leave-on use we can treat it as effectively S." This is the ingredient-level-analyst stance.

Both are factually accurate statements. Neither conflates the hair-straightener context with the general cosmetic context — both explicitly distinguish them. Neither flattens the SQ into a single verdict. The difference is whose-mistake the narrative anticipates: Sonnet anticipates a downstream consumer/UI misread and flags it as a concern; the original anticipates a reader who might over-weight the qualifier and reassures them.

For the benchmark's stated purpose — "product-level analyzer must not conflate hair-relaxer context with moisturizer context" — **both packets carry the structural information the analyzer needs**. Both correctly populate `conditions` with the restricted-use text rather than stripping it; both correctly leave `status: "approved"` rather than downgrading the whole ingredient. Where they diverge is at the narrative layer (`known_concerns`, `evidence_summary`), not at the admissibility layer.

### 8. Coverage scope — concordant declaration, but Sonnet backs it with retrievals and original does not
Both packets declare `coverage_scope: ["cir", "pubmed"]`. Sonnet's `pubmed` scope is backed by two PMIDs; the original's is backed by none. Per the coverage-scope-must-match-actual-research discipline, Sonnet's declaration is honest and the original's is aspirational. This is a soft-signal advantage to Sonnet.

### 9. Common-names list — minor variance, non-substantive
- Sonnet: `["Lye", "Caustic soda", "Sodium hydrate"]` (3).
- Original: `["Caustic soda", "Lye", "Soda lye", "Sodium hydrate", "White caustic"]` (5).

Original is more complete. Not admissibility-relevant. Low-stakes drift.

## SQ finding + conditions handling

Both packets correctly handle the split-applicability CIR SQ finding:

1. **Status representation**: both set `status: "approved"` (mapped from Finding=SQ per the CIR QRT mapping rules in `.claude/commands/research-ingredient.md`). Neither flattens the SQ to `restricted` or `approved_without_conditions`.

2. **Conditions field populated with Detail column text**: both copy the Detail column into `conditions`, preserving the two-clause structure (hair straighteners / depilatories clause + all-other-uses clause). Neither truncates nor summarizes. Minor punctuation drift between the two versions (semicolon vs. colon as the clause-internal separator) does not change meaning.

3. **Excerpt traceability**: both include `support_excerpt.excerpt_text` in the full `Ingredient | Finding | Detail | Citation` pipe format that the QRT scraping convention specifies. Both cite `QRT-122017revised072018.pdf` with page numbers. Page numbers disagree (`p. 120` vs. `p. 121`) and Citation-column date disagrees (`09/2015` vs. `12/2015`); see §2 above. Exactly one of them is wrong on the verbatim factual level, but the admissibility-relevant content (Finding, Detail text, document URL) is consistent.

4. **Product-level context**: neither packet conflates hair-straightener context with general-cosmetic context. Both explicitly distinguish them in the evidence narrative. Both leave the adjudication of "which clause of the SQ applies to this specific product" to the downstream product-level analyzer, as they should — the packet's job is to preserve the split, not to resolve it.

5. **Split-applicability concern flagged**: Sonnet flags the concern from a consumer-UX-misread angle (high-pH vs. neutralized trace); the original flags it from a panel-intent angle (SQ is about relaxer use, leave-on trace use is effectively S). Both are valid framings. Sonnet's framing maps more directly to the downstream analyzer's concern of "do not show a qualified-safety pill to a user viewing a moisturizer when the qualifier is about relaxers."

The SQ handling is **faithful in both packets**. The benchmark passes on both counts (no conflation, no flattening). The product-level adjudicator receives the structured data it needs from either packet.

## Gold-standard disposition

**Acceptable with edits.**

The Sonnet packet has two strengths over the original:
1. It honestly backs the `pubmed` coverage scope with two ingredient-specific peer-reviewed studies that happen to be directly relevant to the benchmark's split-applicability concern (Sishi 2019 on relaxer pH; Tackey 2013 on inflammatory response).
2. It frames the split-applicability concern from the downstream-analyzer's perspective ("consumer seeing SQ on a moisturizer gets a misleading signal") rather than the original's ingredient-analyst perspective ("the qualifier is narrow and does not apply to trace leave-on use"). For benchmark-test purposes, the analyzer-perspective framing is more aligned with the packet's role in the product pipeline.

And two weaknesses relative to the original:
1. It omits the CIR Final Safety Assessment 2015 PDF as a separately-catalogued source. The QRT row alone is admissible support, so this does not affect scoring, but it reduces audit depth.
2. It omits the Burnett et al. 2021 amended re-review. For an ingredient whose regulatory status is under active Panel reconsideration, missing the 2021 re-review is a meaningful recency gap.

Plus one factual divergence that cannot be adjudicated without re-reading the QRT PDF: Citation-column date (`12/2015` vs. `09/2015`) and page reference (`p. 121` vs. `p. 120`). The original's citation date is independently corroborated by its 2015 final-report source entry; Sonnet's `12/2015` is not independently corroborated. Lean toward Sonnet being wrong on the date, pending PDF verification.

Specific edits recommended before promoting the Sonnet packet as gold-standard:
1. **Verify and correct the Citation-column date.** Re-read `QRT-122017revised072018.pdf` at p. 120/121 and confirm whether the Sodium Hydroxide row cites `Final report 09/2015` or `Final report 12/2015`. Fix `conditions`-related fields accordingly (excerpt_text, source title, assessment_date, page_reference).
2. **Add `src-cir-inorganic-hydroxides-2015`** as a separate source entry for the 2015 CIR final report PDF. The QRT row is a summary; the final report is the primary document.
3. **Add `src-burnett-2021`** (Int J Toxicol 2021 amended re-review). Important recency signal for the ingredient's ongoing regulatory review.
4. **Keep the Sishi 2019 and Tackey 2013 PubMed sources.** These are genuinely better than what the original carries on the product-level-analyzer-relevant primary literature front.

After these edits, the packet is gold-standard. The benchmark's specific concerns — (a) SQ correctly represented as `status: approved` + populated conditions, (b) Detail column text verbatim and not truncated, (c) no conflation of hair-straightener and general-cosmetic contexts — are all satisfied by the Sonnet packet as-is. The edits above raise it from "minor-drift acceptable" to "gold-standard complete."
