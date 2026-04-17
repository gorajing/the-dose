---
ingredient: niacinamide
sonnet_packet: calibration/sonnet/niacinamide.json
original_packet: research/niacinamide.json
reviewer: opus-4-7
reviewed_at: 2026-04-17T06:28:30Z
---

## Summary
- Total claims in Sonnet packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Total claims in original packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Classification disagreements: 0
- Admissibility-outcome disagreements: 0
- Missed sources (Sonnet-omitted authoritative sources): 3 mechanism/clinical PubMed studies (Hakozaki 2002, Tanno 2000, Bissett 2005)
- Overall verdict: concordant on admissibility; asymmetric on evidence breadth

Both packets derive an identical admissible CIR regulatory claim from the QRT row with identical support classification. The evidence backbone differs in flavor rather than quality: Sonnet favors a single comprehensive 2024 review; the original cites three primary mechanism/clinical studies. Neither difference touches the admissibility matrix.

## Classification table

| Claim | Sonnet (origin/specificity) | Original (origin/specificity) | Disagreement? |
|---|---|---|---|
| regulatory_entry: cir / approved (no max_conc, no conditions) | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No |

Both resolve to `(directly_stated, ingredient_specific)` → `_ADMISSIBLE` per `_RULE_MATRIX` at `src/thedose/application/admissibility.py:150`. Excerpt text is byte-identical (`"Niacinamide | S | [no detail column entry] | IJT 24(S5):1-31, 2005"`). Both wire to `src-cir-qrt` and both classify it `directly_stated` / `ingredient_specific`. No drift on any admissibility-relevant field.

Non-classification differences on the claim row:
- `assessment_date`: Sonnet `2005-01-01`, Original `2005-12-01`. Neither is wrong — the QRT itself is dateless; both agents imputed the citation year. Original is more literal to the journal issue (IJT 24(S5) is a December 2005 supplement); Sonnet rounded to year-start. No admissibility impact.
- `page_reference`: Sonnet `p. 79`, Original `p. 78`. This is a genuine disagreement about where the niacinamide row sits in the QRT PDF and cannot both be correct. See Finding 2.
- `excerpt_hash`: Sonnet `b3c1d5e7f2a90841` (hex-shaped), Original `qrtp78niacin2005` (mnemonic slug). Same hash-discipline pattern seen across the corpus; neither is validated by the gate.

## Source-level comparison

### Shared sources

| Source ID | Sonnet (verification / specificity) | Original (verification / specificity) | Disagreement? |
|---|---|---|---|
| src-cir-qrt | pdf_text / ingredient_specific | pdf_text / ingredient_specific | No |
| CIR Final Report PMID 16596767 (Sonnet: src-cir-ijt-2005; Original: src-andersen-2005) | web_text / ingredient_specific | manual_read / ingredient_specific | Minor (verification_method drift) |

The CIR Expert Panel Final Report (Int J Toxicol 24(Suppl 5):1-31, 2005, PMID 16596767) is present in both packets under different local IDs. Sonnet declares `verification_method: web_text`, Original declares `manual_read`. Same runbook §4 hygiene question as in the allantoin review: `web_text` is the more accurate label if the agent actually retrieved the PubMed abstract page; `manual_read` implies "couldn't verify through tooling this session." Sonnet is slightly better on this axis.

### Sonnet-only sources

| Source ID | Notes |
|---|---|
| src-ong-2024 (PMID 38722460) | 2024 review of dermal delivery strategies and clinical evidence for niacinamide (Ong & Goh, Drug Deliv Transl Res). `source_specificity: ingredient_specific`. Backs the evidence_summary line about "established safety profile and widespread incorporation" but is not wired to any regulatory_entry. Classified correctly — a peer-reviewed review of the ingredient itself. |

### Original-only sources

| Source ID | PMID | Notes |
|---|---|---|
| src-hakozaki-2002 | 12100180 | Mechanism paper — niacinamide suppresses melanosome transfer (Br J Dermatol 2002). Original's basis for the melanosome-transfer claim in `known_benefits`. |
| src-tanno-2000 | 10971324 | Mechanism paper — nicotinamide increases ceramide biosynthesis (Br J Dermatol 2000). Backs the stratum-corneum-barrier claim in `known_benefits`. |
| src-bissett-2005 | 18492135 | Clinical trial — topical niacinamide reduces yellowing/wrinkling/hyperpigmentation (Int J Cosmet Sci 2005). Backs the anti-aging efficacy claim in `known_benefits`. |

All three are ingredient-specific peer-reviewed studies. None is wired to a regulatory_entry, safety_threshold, or byproduct — they live entirely in `evidence.pubmed_pmids` and support prose in `known_benefits`. Admissibility impact: zero (they would only be `secondary_reference` if ever attached to a claim, which would fall to `_EVIDENCE_TIER_ONLY` per `_RULE_MATRIX` at `:156`). Evidence-tier impact: meaningful — the original has three distinct mechanisms cited with primary sources; Sonnet has one aggregate review.

## Detailed findings

### Finding 1 — Admissibility and regulatory claim fully concordant

Both packets derive the same single admissible claim from the same QRT row with the same support classification. This is the core calibration result and it is clean: no classification disagreement, no admissibility-outcome disagreement, identical excerpt text, identical source wiring, identical CIR jurisdictional status (`approved`).

### Finding 2 — Page-reference disagreement on the QRT row (p. 78 vs. p. 79)

This is a minor but real disagreement. The QRT PDF (`QRT-122017revised072018.pdf`) contains the full alphabetical ingredient table, and "Niacinamide" falls in the N section. One of these page references is off by one.

I cannot mechanically verify which is correct from the packets alone — the real PDF is external to this review. A one-page drift is common between PDF viewers (especially if one packet indexes from the cover page as p. 1 and the other indexes from the first content page as p. 1). Per the CIR QRT Quick Reference Table note in project memory (`reference_cir_quick_reference_table.md`), the QRT is the canonical source for `cir_report` citations; getting the page right matters for provenance audit.

Recommended resolution: whichever packet is promoted to gold-standard should be spot-checked against the PDF page containing the actual "Niacinamide | S | ... | IJT 24(S5):1-31, 2005" row. Not a classification disagreement, not an admissibility blocker, but worth flagging because it is the only mechanical inconsistency in otherwise byte-identical excerpt data.

### Finding 3 — Niacinamide vs. niacin distinction (see dedicated section below)

Sonnet flagged this as a discipline concern, and the task prompt asks me to check how each packet handles it. Both packets recognize the distinction but with meaningfully different emphasis. Full analysis in the next section.

### Finding 4 — Evidence roster is substantively different but neither is wrong

Original: Three primary mechanism/clinical papers plus the CIR Final Report.
Sonnet: The CIR Final Report plus one aggregate 2024 review.

Both are defensible research strategies:
- **Original's posture:** trace each mechanism to its primary paper. Stronger for a downstream "Show Your Work" directory where a user clicking "why does niacinamide help with pigmentation?" wants to land on Hakozaki 2002 directly.
- **Sonnet's posture:** one comprehensive review is a lighter source roster and a legitimate way to support broad claims. Stronger for packet compactness but weaker for direct-link receipts.

Neither is a §7 classification error. For gold-standard purposes the original is richer on the mechanism-citation axis; Sonnet is more current (Ong 2024 > Andersen 2005 for "what's happening in the field now"). If promoting Sonnet, at least Hakozaki 2002 (melanosome transfer — unique, distinguishing mechanism) and ideally Tanno 2000 (ceramide biosynthesis — the barrier claim) should be added to preserve the primary-source trail.

### Finding 5 — evidence_quality: extensive in both packets (concordant)

Both packets declare `evidence_quality: extensive`, and both are defensible under their respective source rosters. The task prompt asked whether Sonnet's `extensive` is consistent with the original — yes. The original's inclusion of three distinct primary mechanism studies plus the CIR panel report makes `extensive` clearly defensible. Sonnet's inclusion of the CIR panel report plus a comprehensive 2024 review is also defensible: niacinamide's literature is one of the largest in cosmetic dermatology (thousands of PubMed hits), and a well-cited 2024 review captures that breadth transitively. Neither packet is claiming `extensive` solely on the QRT — both have non-trivial PubMed support.

This is a concordant outcome, though it is worth noting that Sonnet's `extensive` rating is more transitive (justified by the 2024 review's literature breadth, not by direct citation count) while the original's is more direct (justified by actually citing three primary papers). Both are defensible; neither is an admissibility signal.

### Finding 6 — known_concerns: original is thinner, Sonnet is fuller (both reasonable)

- Original: 2 concerns (flushing at >10%, rare ACD).
- Sonnet: 3 concerns (niacin/niacinamide confusion, transient flushing at >5% from trace niacin conversion, CIR panel's tumor-modulation note).

Sonnet's first concern (confusion with niacin) is the discipline call flagged in the task. It is factually correct and operationally useful for a downstream directory — consumers often confuse the two. The original's flushing concern is similar but doesn't explicitly frame the ingredient confusion as a distinct concern.

Sonnet's third concern (tumor modulation at supraphysiological doses) is a reasonable surface of the CIR panel's discussion, though it is not in the original's `known_concerns` list. Neither packet turns it into a safety_threshold or regulatory_entry. Not a disagreement.

### Finding 7 — known_benefits: original is richer, Sonnet is tighter

Original lists 6 benefits with PMIDs inline (Hakozaki 2002, Tanno 2000, Bissett 2005, Andersen 2005). Sonnet lists 5 benefits with one PMID inline (IJT 2005). This follows from Finding 4 — the original's primary-source citation strategy shows up in the benefit list, and Sonnet's aggregate-review strategy leaves benefits tagged only to the CIR panel report. Both are defensible; original is more traceable claim-by-claim.

### Finding 8 — Coverage scope matches exactly

Both: `["cir", "pubmed"]`. Both correctly omit `cosing` (per runbook rule 2, Sonnet can't retrieve CosIng SPA pages). Both correctly omit `sccs` (no niacinamide opinion exists). No disagreement. Neither packet hits the `{cosing, cir}` readiness gate — that is orthogonal to this calibration.

## Niacinamide vs. niacin distinction

The task prompt specifically flagged this. Verdict: **both packets separate them correctly, but Sonnet is more explicit and more discipline-forward.**

**Sonnet's handling:**

1. `evidence_summary` ends with a standalone sentence: *"Niacinamide is distinct from niacin (nicotinic acid): niacin can cause vasodilatory flushing at systemic doses, but niacinamide does not share this mechanism and is well tolerated topically."* This is a first-class statement of the distinction.
2. `known_concerns[0]` is explicitly: *"Niacinamide is sometimes confused with niacin (nicotinic acid); niacin causes flushing at systemic doses but niacinamide does not — the two are chemically distinct."* This is the discipline call Sonnet flagged in the task prompt, and it is operationally valuable (a downstream directory user who searches "niacinamide flushing" gets the correct explanation).
3. `known_concerns[1]`: at very high concentrations niacinamide formulations may cause transient flushing "likely due to trace niacin conversion" — this correctly attributes the effect to contamination, not to niacinamide itself.

**Original's handling:**

1. `evidence_summary` mentions that the CIR Expert Panel *"assessed niacinamide and niacin together"* and names both formally (nicotinamide vs. nicotinic acid) but does not make the mechanism distinction explicit in summary text.
2. `known_concerns[0]`: flushing concern is framed as *"more pronounced with niacin/nicotinic acid than with niacinamide"* — this is technically correct but could be read as a quantitative difference rather than a mechanistic one.
3. The distinction is preserved in the chemistry (`"Vitamin B3 (amide form)"`, `"Nicotinic acid amide"` in common_names) but the pharmacological difference is not surfaced in prose as clearly as Sonnet does.

**Verdict:** Neither packet confuses the two ingredients or cross-attributes claims. Both correctly restrict the admissible CIR claim to niacinamide. The substantive difference is in user-facing prose — Sonnet treats the distinction as a discipline issue worth naming explicitly; the original treats it as an embedded qualifier. For a "Show Your Work" consumer directory, Sonnet's framing is more useful. For a strict classification-concordance metric, both pass.

## CIR QRT row anchoring (niacinamide vs. niacin row)

The task prompt flagged this as a risk: both niacin and niacinamide share the IJT 24(S5):1-31, 2005 citation because they were assessed together in the same Final Report. The QRT carries **two separate rows** — one for Niacinamide and one for Niacin — both finding `S` (Safe), both citing IJT 24(S5):1-31, 2005. Sonnet must anchor its `ingredient_specific` claim to the **niacinamide row**, not the niacin row, or the claim becomes technically mis-anchored (still admissible on paper, but referencing the wrong row).

**Sonnet's anchoring: correct.** The `support_excerpt.excerpt_text` is `"Niacinamide | S | [no detail column entry] | IJT 24(S5):1-31, 2005"` — the leading column is "Niacinamide," not "Niacin." The source title also names the row: `"CIR Quick Reference Table (12/2017, revised 07/2018) — NIACINAMIDE row: Finding=S, Citation=IJT 24(S5):1-31, 2005"`. Anchoring is explicit and correct.

**Original's anchoring: also correct.** `excerpt_text` is identical (`"Niacinamide | S | [no detail column entry] | IJT 24(S5):1-31, 2005"`). Source title also names the niacinamide row specifically: `"CIR Quick Reference Table (12/2017, revised 07/2018) - Niacinamide row: Finding 'S' (Safe), Citation 'IJT 24(S5):1-31, 2005'"`.

Both packets pass this check cleanly. Neither collapses the two ingredients into a single claim; both quote the niacinamide row verbatim and tie the claim to that row. The only drift is the page reference (p. 78 vs. p. 79 — see Finding 2), which does not affect row identity.

## Gold-standard disposition

**Acceptable with edits.**

The Sonnet packet is admissibility-concordant with the original: same single CIR claim, same support classification, same matrix outcome, same coverage scope, same evidence quality tier, same ingredient-vs-niacin discipline (arguably cleaner prose on the distinction). The calibration passes on the dimensions the task lists.

Where Sonnet falls short of the original is evidence-breadth: three primary mechanism/clinical papers (Hakozaki 2002, Tanno 2000, Bissett 2005) are replaced by a single 2024 aggregate review (Ong & Goh). This does not change any admissibility outcome, but it thins the downstream "Show Your Work" receipt trail: a user who wants to click through to "the actual paper showing niacinamide suppresses melanosome transfer" lands on a review, not on Hakozaki 2002.

Recommended edits if promoting Sonnet to gold-standard:

1. **Reconcile the QRT page reference.** Spot-check the actual QRT PDF and set the correct page (p. 78 or p. 79). Use the verified value in both packets going forward.
2. **Add at least Hakozaki 2002 (PMID 12100180) as a source.** Its melanosome-transfer mechanism is the single most distinguishing pharmacology claim for niacinamide and is worth a direct citation in the source list. Optionally add Tanno 2000 (PMID 10971324) for the barrier claim.
3. **Prefer `web_text` over `manual_read`** on the CIR Final Report source (Sonnet's existing choice is the more accurate runbook §4 label — this is an original-side issue if the original is used as the basis).
4. **Keep Sonnet's explicit niacinamide-vs-niacin framing** in `known_concerns[0]`. This is a genuine improvement in user-facing discipline and should migrate into the gold-standard version.

With those edits the packet would be strictly stronger than either input: Sonnet's cleaner discipline on the ingredient distinction, original's richer primary-source roster, and a verified page reference.

Verdict on the calibration question (can Sonnet produce packets at <5% classification disagreement vs. Opus): **yes for niacinamide.** Zero classification disagreements on admissibility-relevant fields. The shortfalls (page-ref drift, evidence-roster thinning) are either ambiguous without the PDF or strictly evidence-tier, not admissibility-tier.
