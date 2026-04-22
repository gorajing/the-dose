---
ingredient: 1-2-hexanediol
sonnet_packet: calibration/sonnet/1-2-hexanediol.json
original_packet: research/1-2-hexanediol.json
reviewer: opus-4-7
reviewed_at: 2026-04-17T06:28:06Z
---

## Summary
- Total claims in Sonnet packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Total claims in original packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Classification disagreements: 0
- Admissibility-outcome disagreements: 0
- Missed sources: 1 (primary CIR assessment publication, PMID 23064773 / Johnson et al. 2012); 1 additional supporting source (the 2011 CIR final report PDF) also absent
- Overall verdict: minor-drift

## Classification table

| Claim | Sonnet (origin/specificity) | Original (origin/specificity) | Disagreement? |
|---|---|---|---|
| regulatory_entries[0] — CIR approved, support from `src-cir-qrt` | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No |

No safety_thresholds or byproducts in either packet, so nothing else to tabulate.

Both claim rows resolve to `_ADMISSIBLE` under the §7 rule matrix at `src/thedose/application/admissibility.py:150`. Admissibility outcomes are identical.

## Detailed findings

### 1. Ingredient classification — concordant
Both packets classify 1,2-hexanediol as `ingredient_class: "preservative"`. Defensible in context — CIR 2012 frames it as a preservative booster rather than a standalone preservative, but "preservative" is a reasonable rollup for the directory's class taxonomy and both packets agree. No SCCS coverage is declared in either packet (neither includes `sccs` in `coverage_scope`), so there is no SCCS-opinion handling to reconcile. Given `ingredient_class == "preservative"`, the downstream SCCS-preservative readiness hook (if any applies) would fire identically for both packets, so this is neutral between them.

### 2. Missed source — PMID 23064773 (Johnson et al., Int J Toxicol 2012)
The original packet carries `src-johnson-2012` (PMID 23064773), which is the actual CIR Expert Panel safety assessment paper that the QRT row cites (IJT 31(S2):147-168, 2012). Sonnet does not include this source at all. Sonnet's `evidence.pubmed_pmids` lists `19514921` (a repeat-insult patch test) and `25631558` (an antimicrobial potentiation study); the original lists `23064773`.

Impact on admissibility: **none for the declared regulatory_entry**. Both packets tie the CIR regulatory_entry to `src-cir-qrt` (the QRT PDF), which is already sufficient under `(directly_stated, ingredient_specific)`. The QRT is the admissible support source in both cases.

Impact on evidence quality: **moderate**. The original's cited PMID is the primary CIR assessment — i.e., the authoritative peer-reviewed document behind the QRT verdict. Sonnet's two PMIDs are tangential: a 200-subject RIPT (relevant to sensitization narrative but not to the CIR finding) and an antimicrobial potentiation study (relevant to the "preservative booster" functional claim but not to safety classification). Sonnet's evidence summary is still accurate, and the QRT alone clears the admissibility gate, so this does not degrade scoring. It does reduce the density of ingredient-specific authoritative support from two CIR documents (QRT + IJT paper + final report PDF) down to one (QRT).

### 3. Missed source — CIR Final Report 2011 PDF (`src-cir-12glc-final`)
The original also carries the 2011 CIR final report PDF (`119_final_12glc.pdf`). Sonnet omits this. Same impact analysis as (2): the QRT row is the binding support for the regulatory_entry, so the final-report PDF is corroborative rather than load-bearing. Sonnet is not wrong to omit it, but it's a reduction in audit depth.

### 4. `assessment_date` drift on regulatory_entry
Sonnet: `"assessment_date": null`. Original: `"assessment_date": "2012-09-01"`. The original's date corresponds to the IJT 2012 publication date of the Johnson et al. assessment. This is a minor factual miss in Sonnet. It doesn't affect admissibility (the matrix doesn't consult assessment_date). It does affect the "staleness" soft signal if the pipeline uses assessment_date for recency-of-review heuristics — a null value is functionally older/unknown than a 2012 date. Low-stakes drift worth an edit.

### 5. Source classification on shared source — concordant
The shared `src-cir-qrt` source has identical classification in both packets:
- `source_type`: `cir_report`
- `authority_level`: `peer_reviewed`
- `verification_method`: `pdf_text`
- `source_specificity`: `ingredient_specific`

No disagreement. Sonnet's extra PubMed sources and the original's extra CIR/PubMed sources are not shared, so no classification comparison applies.

### 6. Excerpt hash drift
Sonnet: `excerpt_hash: "1446b5fd0ee1e108"` (hex, 16 chars). Original: `excerpt_hash: "qrtp1hexaned12g"` (alphanumeric, 15 chars). Not a classification disagreement but a hash-format discrepancy. The underlying excerpt text differs trivially (pipe-separator vs. bracketed "[no detail column entry]"), so the hashes legitimately should differ. Either is acceptable as a content fingerprint; Sonnet's looks like a real hash while the original's looks hand-generated. Neither is load-bearing for admissibility.

### 7. Coverage scope — concordant
Both packets declare `coverage_scope: ["cir", "pubmed"]`. Identical. No EU/SCCS scope claimed in either, consistent with 1,2-hexanediol not being a Regulation 1223/2009 Annex V listed preservative.

### 8. Evidence narrative — both defensible
Sonnet's summary emphasizes RIPT (no hypersensitivity) and broad-spectrum MIC data. Original's summary emphasizes the CIR series context (four glycols reviewed together), the dermal absorption trend, and the adjacency to caprylyl glycol / pentylene glycol / C15-18 glycol. Both are accurate. The original's framing is more useful for the directory's "why the CIR panel cleared it" narrative; Sonnet's framing is more consumer-facing (sensitization and functional efficacy). Both defensible.

## Gold-standard disposition

**Acceptable with edits.**

Specific edits recommended before promoting the Sonnet packet as gold-standard:
1. Add `src-johnson-2012` (PMID 23064773) as a source and include `23064773` in `evidence.pubmed_pmids`. This is the primary CIR assessment publication and should anchor the evidence pmids list even if the regulatory_entry continues to point at the QRT.
2. Populate `regulatory_entries[0].assessment_date` with `"2012-09-01"` (IJT publication date) — trivial factual fix.
3. Optional: add the 2011 CIR final report PDF (`src-cir-12glc-final`) for corroborative depth. Not required.

The Sonnet packet's admissibility outcomes are identical to the original's, its ingredient classification and coverage scope match, and its source classifications on the shared CIR QRT source are concordant. The drift is confined to (a) swapping the authoritative IJT citation for two tangential PubMed entries and (b) a null assessment_date. Neither blocks scoring; both degrade audit depth. After the two edits above, the packet is gold-standard.
