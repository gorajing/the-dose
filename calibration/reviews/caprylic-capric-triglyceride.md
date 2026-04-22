---
ingredient: caprylic-capric-triglyceride
sonnet_packet: calibration/sonnet/caprylic-capric-triglyceride.json
original_packet: research/caprylic-capric-triglyceride.json
reviewer: opus-4-7
reviewed_at: 2026-04-17T06:28:00Z
---

## Summary
- Total claims in Sonnet packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Total claims in original packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Classification disagreements: 0
- Admissibility-outcome disagreements: 0
- Missed sources: 1 on each side (asymmetric: Sonnet omits CIR 2017 amended triglycerides FAR; Original omits PMID 10685018)
- Overall verdict: concordant

Both packets arrive at an identical regulatory claim (CIR / approved / no concentration limit) backed by the same QRT row with the same excerpt text and page reference. Support classification is identical. The only non-trivial differences are in the supporting source roster (one PubMed review vs. one additional CIR document that backs no claim) and in declared coverage_scope (which follows directly from that source choice).

## Classification table

| Claim | Sonnet (origin/specificity) | Original (origin/specificity) | Disagreement? |
|---|---|---|---|
| regulatory_entry: cir / approved (no max_conc, no conditions) | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No |

Both resolve to the `(directly_stated, ingredient_specific)` cell of `_RULE_MATRIX`, i.e. `_ADMISSIBLE`. No human override. Same excerpt text is quoted verbatim in both (byte-identical after normalizing the hash field). Same page reference ("QRT-122017revised072018.pdf, p. 20"). Same `source_id` wiring to `src-cir-qrt`. The `excerpt_hash` values differ (`4c7da0945483e5e8` vs. `qrtp20cctrigly17`) — this is expected since one is a real hex digest and the other is a descriptive slug; neither is currently validated against content, so it's not a disagreement about the claim itself.

## Detailed findings

### Finding 1 — Source roster differs (asymmetric omission, not a classification drift)

Both packets share `src-cir-qrt` with identical `verification_method: pdf_text` and `source_specificity: ingredient_specific`. For the second source:

- **Sonnet** adds `src-pmid-10685018`: Traul et al. 2000 MCT toxicology review (Food Chem Toxicol 38(1):79-98). `verification_method: web_text`, `source_specificity: ingredient_specific`, cited in `pubmed_pmids` and the evidence summary. Unused by any regulatory_entry (correctly — PubMed reviews are evidence signals, not regulatory claims).
- **Original** adds `src-cir-2017-triglycerides`: CIR Amended Safety Assessment of Triglycerides as Used in Cosmetics (December 2017 FAR). `verification_method: manual_read`, `source_specificity: ingredient_specific`. Not referenced by any regulatory_entry — it sits orphaned in the source list.

Neither additional source is used to back a claim, so neither affects admissibility outcomes. Practical consequences:

- Sonnet's PubMed source is legitimately declared in `coverage_scope` ("pubmed") and genuinely cited in `evidence.pubmed_pmids` and `evidence_summary`. It earns its presence.
- Original's second CIR source is orphaned — it is not cited in any claim and its presence in `sources` doesn't affect `coverage_scope` (which stays at `["cir"]` since the QRT already covers the CIR scope). In a strict sense, this is dead inventory: the original packet would look identical to the importer if this source were removed.

This is a wash on scoring impact, but Sonnet's choice is tighter: the extra source is load-bearing for evidence narrative and coverage_scope declaration. Original's extra source is purely decorative.

### Finding 2 — Verification method on the non-QRT source

When compared on the sources they don't share, Sonnet's PubMed entry uses `verification_method: web_text` (a direct PubMed abstract page read), while Original's CIR FAR entry uses `verification_method: manual_read` + `retrieval_method: web_search`. Both are valid for their source types, but Sonnet's is more mechanically traceable. Not a disagreement on a shared source — a difference in evidentiary hygiene on distinct sources.

### Finding 3 — Coverage scope difference (follows from Finding 1)

- Sonnet: `["cir", "pubmed"]`
- Original: `["cir"]`

Sonnet's `pubmed` declaration matches its cited PMID and feeds the `pubmed` branch in `project_accepted_from_snapshot`. Original has no PubMed citations and correctly omits the scope. Both are internally consistent. Sonnet covers strictly more ground. Neither satisfies the readiness gate's `{cosing, cir}` requirement noted in project memory, but that is out of scope for this review.

### Finding 4 — Evidence summary depth

- Sonnet: `evidence_quality: moderate`, `pubmed_pmids: ["10685018"]`, summary cites Traul et al. 2000 specifically (non-toxic in acute tests, no ocular/dermal irritation, no sensitization, no carcinogenicity in 2-year rat study).
- Original: `evidence_quality: limited`, `pubmed_pmids: []`, summary is more expository about manufacturing and use-case framing, no PubMed citation.

Both summaries are factually consistent with each other (no contradictions about what the CIR found or how MCT behaves). Sonnet's `moderate` rating is defensible because it is backed by an ingredient-specific peer-reviewed toxicology review; Original's `limited` is defensible too because the assessment rests on the QRT row alone. Both acceptable under the schema — this is a downstream signal, not a claim classification.

### Finding 5 — Ingredient metadata trivia (non-claim)

Common-names lists differ slightly — Sonnet includes `"GTCC"`, Original includes `"Myritol 318"`. Both are real trade/common names. No schema or admissibility impact.

## CAS-number analysis

**Both packets use CAS 65381-09-1.** There is no discrepancy between them on this field.

The Sonnet packet did not surface the ambiguity it flagged in any user-visible packet field — the packet simply commits to `65381-09-1`, identical to the original. The ambiguity the Sonnet agent raised is real, though:

- **65381-09-1** — the CAS most commonly associated with the INCI name "CAPRYLIC/CAPRIC TRIGLYCERIDE" in cosmetic ingredient databases. CIR uses this CAS in its triglycerides safety assessment and the QRT. This is the correct choice for a cosmetics-industry packet keyed off INCI.
- **73398-61-5** — the CAS for "Triglycerides, medium-chain" in more general chemical catalogs (e.g., ChemIDplus, some pharmacopeial listings). It refers to the broader MCT category and appears in pharmaceutical excipient contexts (Miglyol, Neobee, pharmacopeial MCT monographs).

For a cosmetic INCI packet traced through CIR, **65381-09-1 is correct and matches the QRT row.** Both packets got this right. A defensive packet could optionally record 73398-61-5 in `common_names` or a future `alternate_cas` field as disambiguation, but nothing in the current schema or admissibility rules depends on it. The Sonnet agent deserves credit for noticing the ambiguity even though it did not propagate into a packet difference.

## Gold-standard disposition

**Acceptable as-is**, with one optional edit.

The Sonnet packet is at least as strong as the original on every axis that matters for admissibility and scoring:
- Identical regulatory claim, identical support classification, identical admissibility outcome.
- Stronger evidence narrative (a real PubMed citation vs. none).
- Stronger coverage_scope (includes `pubmed`, backed by actual cited evidence).
- Tighter source hygiene (no orphaned sources — both sources are load-bearing).

Optional edit if this were to be promoted to gold-standard: consider adding the CIR 2017 Triglycerides FAR (`trygly122017FAR.pdf`) as a third source with `source_specificity: ingredient_specific`, since it is the full report the QRT row points to and would let a future regulatory_entry upgrade to cite it directly if the QRT shorthand is ever insufficient. But its absence does not weaken any current claim because the QRT already suffices for a `directly_stated + ingredient_specific` admission. Original's inclusion of this source was not wrong; it just wasn't wired to any claim.

No classification errors. No inflated admissibility. No missed authoritative source that would change any outcome. The Sonnet packet is the preferred of the two; promoting it as-is is defensible.
