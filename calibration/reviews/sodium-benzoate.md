---
ingredient: sodium-benzoate
sonnet_packet: calibration/sonnet/sodium-benzoate.json
original_packet: research/sodium-benzoate.json
reviewer: opus-4-7
reviewed_at: 2026-04-17T06:41:04Z
---

## Summary
- Total claims in Sonnet packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Total claims in original packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Classification disagreements: 0
- Admissibility-outcome disagreements: 0
- Missed sources: 1 authoritative (original's `src-johnson-2017`, PMID 29243541 — the 2017 CIR re-review paper that the QRT row cites directly)
- Overall verdict: concordant — both packets admit the same CIR claim with identical matrix coordinates; the divergence is on ancillary evidence sources and narrative framing, not on classification

## Classification table

| Claim | Sonnet (origin/specificity) | Original (origin/specificity) | Disagreement? |
|---|---|---|---|
| regulatory_entry: cir / approved (source `src-cir-qrt`, no max_conc, no conditions) | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No |

Both resolve to `_ADMISSIBLE` under `_RULE_MATRIX` at `src/thedose/application/admissibility.py:150`. Both correctly encode a CIR Finding=S row with `max_concentration: null` and `conditions: null` — no 5% cap, no detail-column conditions. This matches the QRT discipline: Finding=S with an empty detail column produces an unqualified `approved` status. No drift.

## Source-level comparison

### Shared sources

| Source ID | Field | Sonnet | Original | Disagreement? |
|---|---|---|---|---|
| src-cir-qrt | source_type | cir_report | cir_report | No |
| src-cir-qrt | authority_level | peer_reviewed | peer_reviewed | No |
| src-cir-qrt | retrieval_method | pdf_text | pdf_text | No |
| src-cir-qrt | verification_method | pdf_text | pdf_text | No |
| src-cir-qrt | source_specificity | ingredient_specific | ingredient_specific | No |

One shared source. All classification fields identical. Minor cosmetic differences: title formatting (em-dash vs hyphen; Sonnet quotes both citation halves, original quotes the inner block), page reference (`p. 119` vs `p. 118` — a one-page drift on the same PDF, worth spot-checking but not load-bearing for admissibility), and `excerpt_hash` (`3f8a1c2d9b4e0756` vs `qrtp118nabz17` — Sonnet's is a plausible hex digest, original's is a mnemonic slug). The `excerpt_text` itself is byte-identical.

### Sonnet-only sources

| Source ID | PMID | Type | Specificity | Notes |
|---|---|---|---|---|
| src-nair-2001 | 11766131 | pubmed_study | ingredient_specific | The original 2001 CIR Final Report (Nair B, IJT 20(Suppl 3):23-50). Covers benzyl alcohol + benzoic acid + sodium benzoate as a group. Sonnet classified as `ingredient_specific` — defensible, see Finding 2. |
| src-panico-2019 | 31041411 | pubmed_study | general_reference | Market-survey paper on preservatives in cosmetics. Correctly classified as `general_reference`. Not wired to any regulatory claim. |
| src-yazar-2011 | 21138445 | pubmed_study | general_reference | Another preservatives/fragrances market survey. Correctly classified as `general_reference`. Not wired to any regulatory claim. |

### Original-only sources

| Source ID | PMID | Type | Specificity | Notes |
|---|---|---|---|---|
| src-johnson-2017 | 29243541 | pubmed_study | ingredient_specific | The 2017 CIR amended re-review — Johnson, Bergfeld, Belsito et al., Safety Assessment of Benzyl Alcohol, Benzoic Acid and its Salts, and Benzyl Benzoate, IJT 36(Suppl 3):5S-30S. This is the primary paper that the QRT row's "IJT 36(Suppl. 3):5-30, 2017" citation points at. See Finding 1. |
| src-cir-2001 | 11766131 | pubmed_study | ingredient_specific | The same 2001 Nair assessment that Sonnet captured as `src-nair-2001`. Shared PMID, different source id. This is substantively the same source under two different ids. |

PMID 11766131 is effectively shared — both packets cite the 2001 Nair/CIR report, just with different local source ids (`src-nair-2001` vs `src-cir-2001`). So the only genuinely missed authoritative source is the 2017 Johnson re-review (PMID 29243541).

## Detailed findings

### Finding 1 — Missed source: PMID 29243541 (Johnson et al. 2017 CIR re-review)

The original carries `src-johnson-2017` (PMID 29243541, IJT 36(Suppl 3):5S-30S, 2017). Sonnet does not include this source at all. This is the 2017 amended CIR re-review that the QRT row's "IJT 36(Suppl. 3):5-30, 2017" citation explicitly names; it is the paper whose conclusion the Finding=S reflects. Sonnet's `evidence_summary` quotes the 2017 citation but only cites the 2001 Nair paper — the 2017 re-review is referenced by title-date in the narrative but not captured as a `sources[]` entry.

Admissibility impact: none. The QRT is the admissible support for the regulatory_entry in both packets, and `(directly_stated, ingredient_specific)` holds on the QRT alone. The 2017 re-review is corroborative, not load-bearing for the single existing claim.

Evidence-tier impact: moderate. The 2017 paper is the more current and authoritative CIR document; its absence means Sonnet's pubmed coverage is anchored entirely on the 2001 assessment and two general-reference market surveys. The original's evidence roster is narrower but more authoritative (both the 2001 and 2017 CIR documents, no market surveys).

This is a real gap on Sonnet's side and the strongest argument for edits before gold-standarding.

### Finding 2 — Multi-ingredient CIR report classified as `ingredient_specific` (concordant)

PMID 11766131 covers benzyl alcohol + benzoic acid + sodium benzoate as a group. Both packets classify it as `source_specificity: ingredient_specific`:
- Sonnet: `src-nair-2001`, specificity `ingredient_specific`
- Original: `src-cir-2001`, specificity `ingredient_specific`

Both packets made the same call. This matches the QRT Quick Reference Table discipline noted in project memory (`reference_cir_quick_reference_table.md`) — the QRT row names sodium benzoate specifically as a distinct line item with its own Finding=S, and the referenced safety assessment dedicates sodium-benzoate-specific sections (toxicokinetics, NOAELs, clinical data on the sodium salt). A multi-ingredient report that names the ingredient as a distinct row with ingredient-specific findings remains `ingredient_specific` per the runbook; it does not get demoted to `class_specific` just because other related compounds share the document.

If either packet had demoted this to `class_specific`, the matrix at `admissibility.py:151` would flip `(directly_stated, class_specific) → _INADMISSIBLE_CLASS_SPECIFIC`. Since neither packet attempted to wire PMID 11766131 directly as a regulatory_entry's `source_id` (both anchor the CIR claim to the QRT, not to the underlying report), this classification choice does not currently flip any admissibility outcome — but it is the right choice for when/if a future packet upgrades the regulatory_entry to cite the full assessment directly.

Concordant call. No disagreement.

### Finding 3 — CIR Finding=S handled correctly in both packets

Both packets set `max_concentration: null` and `conditions: null` on the regulatory_entry. This is correct. The QRT row for sodium benzoate shows `Finding=S | [no detail column entry]`, and runbook discipline (`feedback_conditions_field_discipline.md`) says `regulatory_entries.conditions` is for restriction rules only — null otherwise. Both packets comply.

Notably, the original's `evidence_summary` explicitly flags the historical ambiguity: "The 2001 original CIR assessment had a 5% concentration cap; the 2017 amended re-review concluded safe without that cap, which the QRT 'S' finding reflects." This is a useful narrative piece the directory's "Show Your Work" view can surface. Sonnet's `evidence_summary` mentions the 2001 "concentrations up to 5%" finding but does not make explicit the 2017 lifting of the cap. Neither misencodes the regulatory_entry itself; both correctly leave it unqualified. The original's reasoning chain is more transparent; Sonnet's is slightly under-documented. Low-stakes.

### Finding 4 — Coverage scope concordant

Both packets declare `coverage_scope: ["cir", "pubmed"]`. Identical. Both correctly drop `cosing` and `sccs` — see EU Annex V section below for the key discussion of why that matters here.

### Finding 5 — Evidence quality concordant; narrative framing differs

Both set `evidence_quality: moderate`. Defensible in both cases — both have CIR authoritative support plus at least one PubMed citation.

Narrative emphasis:
- Sonnet leans on the 2001 Nair finding ("safe up to 5%") + market-prevalence context (35% of preserved cosmetics, Panico 2019) + contact-urticaria/benzene-formation/Southampton-hyperactivity concerns.
- Original leans on the pH-dependent mechanism (active only below pH ~5.5), the 2001→2017 cap-removal narrative, GRAS/E211 food-use context, WHO ADI (5 mg/kg), and the potassium-sorbate pairing pattern.

Both are factually defensible. Original is more formulation-technical (useful for readers asking "why does this work in clean-beauty products but only at low pH?"); Sonnet is more consumer-facing (market prevalence and benzene-in-beverages concerns). Neither wires any of this into admissible claims, so no admissibility impact; this is pure evidence-tier narrative. No disagreement in any measurable sense.

### Finding 6 — Known concerns differ in emphasis (not a disagreement)

- Sonnet: benzene formation with ascorbic acid; nonimmunologic contact urticaria; Southampton hyperactivity study (clearly flagged as food-ingestion, not topical).
- Original: pH-dependent inactivation above ~5.5; benzene formation with vitamin C + UV; the 2001→2017 cap-removal history.

Both are accurate. Neither is contradicted by any packet source. Different editorial choices; both defensible.

## EU Annex V handling

This is the central calibration question for sodium benzoate. Sodium benzoate is entry no. 28 in Annex V of Regulation 1223/2009, restricted to max 2.5% in leave-on products (and 1.7% when used as the acid form, with other subsidiary rules). How each packet handles that restriction:

**Sonnet packet:**
- `coverage_scope`: `["cir", "pubmed"]` — `cosing` and `sccs` intentionally dropped.
- `regulatory_entries`: contains only the CIR entry. No `jurisdiction: cosing` entry.
- `evidence_summary` explicitly acknowledges the EU restriction: "It is also listed as a permitted preservative in the EU Cosmetics Regulation (Annex V, entry no. 28) at a maximum concentration of 2.5% (leave-on products, general use), though this Annex listing could not be directly verified via web retrieval this session."

Sonnet's handling is **correct under runbook discipline**. Per `feedback_coverage_scope_discipline.md` ("drop a scope entirely if you couldn't directly verify it; don't use not_assessed to paper over blocked retrieval; let readiness fail honestly"), dropping `cosing` from coverage_scope because EU-Lex retrieval was blocked is the right call. Sonnet did not fabricate a `jurisdiction: cosing` regulatory_entry with the 2.5% cap as a way to claim coverage it didn't actually verify. The 2.5% reference lives only in prose with an explicit "could not be directly verified" hedge — it is a `general_knowledge`-tier piece of context, not a `directly_stated` claim, and Sonnet correctly kept it out of the admissible-claim surface. If Sonnet had wired a cosing entry with `(directly_stated, ingredient_specific)` using a general-knowledge excerpt, that would be a falsified classification; Sonnet did not do this.

**Original packet:**
- `coverage_scope`: `["cir", "pubmed"]` — also drops `cosing` and `sccs`.
- `regulatory_entries`: contains only the CIR entry. No `jurisdiction: cosing` entry.
- `evidence_summary`: does **not mention** the EU Annex V listing or the 2.5% cap at all. Makes no reference to Regulation 1223/2009.

The original packet is also admissibility-defensible — it does not fabricate a cosing claim either — but it is quieter about the EU restriction, which is arguably a more aggressive elision. The 2.5% leave-on cap is one of the most frequently cited facts about sodium benzoate in formulator reference material; a research packet that never mentions it (even as a known-but-unverified note) is under-serving the downstream "Show Your Work" narrative.

**Verdict on the EU handling:** Both packets take the same matrix-correct action (drop cosing from coverage_scope, do not fabricate a regulatory_entry). Sonnet's additional acknowledgment of the 2.5% cap as "known-but-unverified" in evidence_summary is the stronger pattern — it preserves the reader's ability to see that the restriction exists and flag it for later verification, without inflating the admissible-claim surface. The original's complete silence on the restriction is technically within the rules but informationally thinner.

Neither packet has a cosing or SCCS claim that would capture the 2.5% cap. Both are correct to omit it from `regulatory_entries` given the verification state. If a future tranche of cosing-scope research adds direct retrieval of Annex V, both packets would need a re-import to add the `jurisdiction: cosing, status: approved, max_concentration: 2.5, conditions: {use_case: leave_on}` entry with `support_origin: directly_stated, support_specificity: ingredient_specific` — that entry would resolve to `_ADMISSIBLE` and carry the product-level dose-check signal. Until that retrieval is actually done, neither packet is wrong to omit it.

Support-discipline note: a hypothetical cosing entry pinned to a general-knowledge source (e.g., "widely known to be Annex V entry 28 at 2.5%") with no EUR-Lex URL and no excerpt would need to be classified `support_origin: general_knowledge`, which resolves via `admissibility.py:159` to `_INADMISSIBLE_GENERAL_KNOWLEDGE`. So even the "write it down anyway" temptation is rule-blocked: an unverifiable cosing claim cannot leak into accepted truth. Sonnet's decision to keep the 2.5% in prose-hedge form respects exactly this invariant.

## Gold-standard disposition

**Acceptable with edits.**

The two packets agree on the single admissible claim and its classification (`directly_stated / ingredient_specific → _ADMISSIBLE`). Coverage scope agrees. Source classifications on the shared source agree. Evidence-quality tiers agree. The multi-ingredient CIR assessment is classified `ingredient_specific` in both — the correct call for a report that names sodium benzoate as a distinct line item. EU Annex V is handled matrix-correctly by both (neither fabricates a cosing claim); Sonnet additionally surfaces the 2.5% cap as "known-but-unverified" in evidence_summary, which is the stronger consumer-facing pattern.

Recommended edits before promoting Sonnet as gold-standard:

1. **Add `src-johnson-2017` (PMID 29243541) — the 2017 CIR amended re-review.** This is the paper the QRT row explicitly cites as "IJT 36(Suppl. 3):5-30, 2017." Sonnet's evidence_summary mentions it by date but the sources array doesn't carry it. Add it as a `pubmed_study` with `source_specificity: ingredient_specific`. This closes the only material missed-source gap between the two packets.

2. **Verify the QRT page reference.** Sonnet says p. 119; original says p. 118. Same PDF, same row, same excerpt text — one of them is off by a page. Spot-check and pick the accurate one. (This is a verification-gate hygiene issue; it does not affect admissibility.)

3. **Optional: strengthen the 2001→2017 cap-removal narrative.** The original's explicit statement that "the QRT 'S' finding reflects" the 2017 lifting of the 5% cap is a useful piece of reasoning that belongs in the evidence_summary. Sonnet references both assessments but does not connect the dots. Not required.

4. **Optional: drop or reclassify `src-panico-2019` and `src-yazar-2011`.** Both are correctly classified as `general_reference` and neither is wired to a regulatory claim, so they only contribute to evidence-tier narrative (market prevalence). The Panico entry justifies the "35% of preserved cosmetics" fact; Yazar is thinner. Either keep both for market-context depth or drop Yazar as marginal. Not required.

With edit 1 applied, the Sonnet packet would match the original's authoritative-source coverage while preserving Sonnet's superior EU Annex V handling (the explicit "known-but-unverified" note) and its market-prevalence context. Either packet is admissibility-concordant as-is; Sonnet with edit 1 is the recommended gold-standard basis.
