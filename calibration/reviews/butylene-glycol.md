---
ingredient: butylene-glycol
sonnet_packet: calibration/sonnet/butylene-glycol.json
original_packet: research/butylene-glycol.json
reviewer: opus-4-7
reviewed_at: 2026-04-17T06:28:54Z
---

## Summary
- Total claims in Sonnet packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Total claims in original packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Classification disagreements: 0
- Admissibility-outcome disagreements: 0
- Missed sources: 1 (original's `src-cir-1985` primary Final Report is not present in the Sonnet packet)
- Overall verdict: concordant

## Classification table

| Claim | Sonnet (origin/specificity) | Original (origin/specificity) | Disagreement? |
|---|---|---|---|
| regulatory_entry: cir / approved (source `src-cir-qrt`) | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No — both resolve to `_ADMISSIBLE` per the §7 matrix |

Shared-source classification comparison:

| Source id | Sonnet (verification_method / source_specificity) | Original (verification_method / source_specificity) | Disagreement? |
|---|---|---|---|
| `src-cir-qrt` | `pdf_text` / `ingredient_specific` | `pdf_text` / `ingredient_specific` | No |

## Detailed findings

### Finding 1 — Sole admissible claim is classified identically (concordant)
Both packets expose exactly one regulatory claim: the CIR QRT row for Butylene Glycol with Finding `S` (Safe), citing JACT 4(5):223-48, 1985 confirmed 02/04 IJT 25(S2):1-26, 2006. Both packets tie it to the same source (`src-cir-qrt`, same URL, same QRT PDF, same page 14 reference), and both classify it as `(directly_stated, ingredient_specific)`. Under `_RULE_MATRIX` (`src/thedose/application/admissibility.py:150`) this resolves to `_ADMISSIBLE` in both cases. No drift.

Minor non-classification differences on this claim:
- Original sets `assessment_date: "2006-01-01"`; Sonnet sets `assessment_date: null`. Neither is wrong on its face — the QRT row itself is dateless; 2006 is the reaffirmation/republication year Opus imputed from the citation. The Sonnet choice is the more literal "directly stated" reading of the QRT row. Neither affects admissibility.
- `excerpt_hash` differs (`b8ea5f88ffb2357d` vs `qrtp15butgly1003`) but the field is a free string in the validator, so this is not a correctness issue.
- `page_reference` string differs slightly (`"QRT-122017revised072018.pdf, p. 14 (Bu section)"` vs `"QRT-122017revised072018.pdf, p. 14"`). Both point to the same page.

### Finding 2 — Missed source: the CIR 1985/2006 Final Report itself
Original includes `src-cir-1985` (CIR Final Report on Butylene Glycol et al., JACT 4(5):223-48, 1985; reaffirmed 2004; republished Int J Toxicol 25(Suppl 2):1-26, 2006; SagePub URL). Sonnet does not include this source.

This is the authoritative primary-assessment document that the QRT row cites. Its absence does not change admissibility for the single regulatory entry (both packets legitimately anchor that entry to the QRT); however, it is the "receipt for the receipt" — the underlying full assessment that backs the QRT finding — and it is genuinely authoritative (CIR peer-reviewed safety panel). Honest assessment: this is a real omission, not a classification disagreement, and it matters for provenance depth even though the regulatory claim itself is already admissible on the QRT alone.

Sonnet's `verification_method` for the QRT claim is `pdf_text` — the QRT row by itself is sufficient to sustain a `directly_stated` / `ingredient_specific` classification under the matrix, so the CIR 1985 report is not required to make the existing claim admissible. It would become load-bearing only if someone challenged the QRT mapping and needed to read the underlying conclusion, or if a safety_threshold claim were later added that needed an ingredient-level NOAEL or concentration finding (which only the full Final Report carries).

### Finding 3 — Sonnet adds three PubMed sources the original did not attempt
Sonnet includes:
- `src-pubmed-38174390` — 2024 CIR review of alkane diols (Scott et al., Int J Toxicol) — `source_specificity: document_specific` (the review covers the alkane-diol class and discusses butylene glycol among others)
- `src-pubmed-25182293` — 2014 allergic contact dermatitis case report on 1,3-butylene glycol — `source_specificity: ingredient_specific`
- `src-pubmed-9285172` — 1997 contact dermatitis case report on 1,3-butylene glycol — `source_specificity: ingredient_specific`

These are not shared with the original, so there is no "disagreement" to score — these are additive. Observations:

- Sonnet correctly does not elevate these to regulatory claims. They sit purely in `sources` + `evidence.pubmed_pmids` + `evidence.known_concerns`. This is the right discipline: PubMed case reports cannot override a CIR "Safe" classification and Sonnet did not try to.
- The `document_specific` specificity on `src-pubmed-38174390` is a novel value. Looking at `_RULE_MATRIX`, only `ingredient_specific`, `class_specific`, and `general_reference` are enumerated. A claim keyed to `document_specific` would fall through to `_UNKNOWN_COMBINATION` and be inadmissible. Sonnet does not in fact use this source as the `source_id` of any regulatory_entry/safety_threshold/byproduct, so no admissibility fallthrough is triggered. Still worth flagging: if future work wires claims to this source, that value needs to resolve to one of the three enumerated specificities, otherwise the claim will silently drop to inadmissible.
- The 2024 CIR re-review is itself an authoritative update to the 1985 assessment and arguably belongs as a `cir_report` rather than a `pubmed_study` (even though it is indexed on PubMed as a journal article). Sonnet classified it as `pubmed_study` with `authority_level: peer_reviewed`. This is defensible (the article is indeed in IJT), but treating it as `cir_report` would make it eligible to support a second CIR-based regulatory entry or to update the assessment_date on the existing one. Minor taxonomic choice, not a classification error against the matrix.

### Finding 4 — Coverage scope differs (Sonnet broader, original narrower)
- Original: `["cir"]`
- Sonnet: `["cir", "pubmed"]`

Both omit `cosing`, so neither passes `DEFAULT_REQUIRED_SCOPE = {cosing, cir}` in `application/readiness.py` — but that is an orthogonal readiness concern, not a calibration disagreement.

Sonnet's broader scope is consistent with its packet: three PubMed sources are included and the `evidence.pubmed_pmids` list is populated. Declaring `pubmed` coverage is honest given the work done. Original's narrower scope is consistent with its packet: zero PMIDs, evidence_quality `limited`, no PubMed sources. Neither packet lies about its scope.

Per the project memory (`feedback_coverage_scope_discipline.md`) — "drop a scope entirely if you couldn't directly verify it; don't use not_assessed to paper over blocked retrieval" — both packets are compliant. The Sonnet packet does more work and declares more scope; the original did less work and declared less scope. Not a disagreement, a difference in depth.

### Finding 5 — Evidence quality and known_concerns (informational)
Sonnet: `evidence_quality: moderate`, cites rare ACD cases.
Original: `evidence_quality: limited`, mentions rabbit irritation from CIR 1985 but no PubMed case reports.

Sonnet's "moderate" is defensible because it actually has PubMed literature behind it; original's "limited" is defensible because zero PMIDs were retrieved. Neither feeds the admissibility matrix, but it is worth noting that Sonnet's evidence block is richer and more current (2024 alkane-diol re-review, human patch-test case series) while original's is more tied to the 1985 animal-study findings in the Final Report.

This does not affect any claim's admissibility classification, but it is the kind of non-classification quality signal the calibration review is supposed to capture honestly. Sonnet is better here.

## Gold-standard disposition

Acceptable with edits.

The Sonnet packet is mechanically sound: the sole regulatory claim matches the original's classification exactly, resolves to the same admissibility outcome, and is properly excerpted from the same CIR QRT page. Where Sonnet adds value (three PubMed citations, a 2024 CIR re-review, richer `known_concerns`, honest `pubmed` coverage declaration), it does so without breaking the support discipline — none of those sources are used to fabricate new regulatory claims. Where Sonnet falls short (missing the underlying CIR 1985/2006 Final Report as an archived source) it is an omission, not an error.

Recommended edits before gold-standard acceptance:
1. Add `src-cir-1985` (the JACT 4(5):223-48, 1985 / IJT 25(S2):1-26, 2006 Final Report) as a second `cir_report` source. Even if the existing regulatory_entry stays anchored to the QRT, the Final Report belongs in the provenance chain.
2. Either reclassify `src-pubmed-38174390` as a `cir_report` (it is the 2024 CIR re-review of the alkane-diol class, co-authored by CIR staff and published in IJT), or leave it as `pubmed_study` but change `source_specificity` from `document_specific` to `class_specific` — the former is not an enumerated matrix value and any future claim wired to it would fall through to inadmissible.
3. Optionally set `assessment_date: "2006-01-01"` on the regulatory_entry to match the republished IJT date (consistent with how other CIR entries across the corpus are dated). This is a stylistic alignment with the existing corpus, not a correctness fix.

With those edits the Sonnet packet would meet or exceed the original's standard across every dimension the admissibility matrix measures, and would also bring in the human-patch-test literature that the original missed.
