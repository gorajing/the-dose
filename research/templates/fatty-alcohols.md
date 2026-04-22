---
class: fatty-alcohols
canonical_class_label: Fatty Alcohols
inci_class_examples: [CETYL ALCOHOL, STEARYL ALCOHOL, CETEARYL ALCOHOL, MYRISTYL ALCOHOL, BEHENYL ALCOHOL, LAURYL ALCOHOL]
typical_ingredient_class_field: emollient
covers_approximate_pct_of_corpus: 4%
---

## Class definition + boundaries

Fatty alcohols are long-chain primary aliphatic alcohols derived from natural fats and oils (or by synthetic reduction of the corresponding fatty acid), with carbon chain lengths typically ranging from C12 (lauryl) to C22 (behenyl). The defining chemistry is a single terminal hydroxyl group (-OH) on a saturated or occasionally unsaturated straight carbon chain. In cosmetic formulations they function as emollients (providing skin feel and occlusivity), co-emulsifiers and emulsion stabilisers, opacifiers, viscosity builders, and wax-phase contributors. The `ingredient_class` field for this class is `emollient`.

Definitely IN: cetyl alcohol (C16), stearyl alcohol (C18), cetearyl alcohol (C16/C18 blend), myristyl alcohol (C14), behenyl alcohol (C22), lauryl alcohol (C12), arachidyl alcohol (C20). These are the backbone of the cream and lotion emollient space. Definitely OUT: fatty acids (e.g., stearic acid, lauric acid — same chain lengths but carboxylic acid terminus, not alcohol), fatty acid esters (e.g., cetyl palmitate — two-component ester), propylene glycol and other short-chain or branched glycols (completely different structural class). Genuinely ambiguous: oleyl alcohol (C18:1 unsaturated) is included — the QRT lists it as a separate entry but the CIR group assessment (JACT 4(5):1-29, 1985) covers it alongside saturated fatty alcohols; classify as fatty-alcohol emollient.

Common misclassification: cetearyl alcohol is sometimes described as a "wax" or "emulsifier" in formulator literature. For TheDose purposes, classify as `emollient` — its regulatory and safety profile is identical to the individual fatty alcohols, and the CIR assessment groups it with cetyl/stearyl/myristyl/behenyl alcohol. Do not confuse cetearyl alcohol (fatty alcohol blend) with ceteareth-20 (ethoxylated fatty alcohol — entirely different structure and assessment).

## Common source targets

#### CIR

- **URL pattern:** `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf`
- **What to expect:** Most fatty alcohols have a QRT row with Finding=S and no Detail column entry (plain approved, no conditions). The canonical group assessment is JACT 7(3):359-413, 1988, confirmed 12/05, which covers: Cetearyl Alcohol, Cetyl Alcohol, Isostearyl Alcohol, Myristyl Alcohol, and Behenyl Alcohol. Oleyl Alcohol has a separate assessment (JACT 4(5):1-29, 1985, confirmed 03/04). Lauryl Alcohol and others may have their own assessments — check the QRT row Citation column.
- **Typical page range in QRT:** "C" section (~pages 20-25 for cetyl/cetearyl), "M" section (~pages 77-78 for myristyl), "B" section (~pages 9-10 for behenyl). Alphabetical lookup is reliable.
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` — the QRT row names the specific ingredient. The underlying assessment PDF (JACT 7(3):359-413) covers multiple ingredients and is `document_specific` if used directly.
- **Group assessment note:** The QRT row citation "JACT 7(3):359-413, 1988 confirmed 12/05" appears identically for all members of the 1988 group. The QRT row itself is still `ingredient_specific` because it lists the ingredient by name. If you fetch and cite the underlying JACT PDF directly (not via QRT), classify that source as `document_specific` and the claim as `class_specific` — inadmissible for regulatory status of a specific ingredient unless the assessment has a named section for it.
- **Supplemental PDF:** The supplemental for CIR meeting 115 (`115_buff3a_suppl.pdf`) contains the reprint of the 1988 group assessment. Use if you need an ingredient-specific excerpt from within the group report; verify the ingredient is named explicitly.

#### CosIng

- **Annex-listed?** No — fatty alcohols are not restricted, not preservatives, not UV filters, not colorants. They appear in the general CosIng inventory but not in an Annex.
- **Drop `cosing` from coverage_scope.** The CosIng ingredient-specific detail pages are JS-rendered SPAs and cannot be directly verified. Do NOT use `not_assessed` as a placeholder. Accept that readiness will fail without CosIng; that is correct behavior for this class.

#### SCCS

- **Likely to have an opinion?** No. SCCS focuses on restricted substances, preservatives, UV filters, and novel actives. Fatty alcohols in ordinary cosmetic use are not SCCS targets. Do not include `sccs` in coverage_scope unless a specific ingredient has a documented restriction inquiry.

#### PubMed

- **Typical yield:** 2-6 safety-relevant studies per ingredient. The most productive searches combine the INCI name with "contact dermatitis", "sensitization", "patch test", or "cosmetic safety".
- **Useful search terms:** `"cetyl alcohol" sensitization`, `"stearyl alcohol" contact dermatitis`, `"myristyl alcohol" safety`
- **Known high-value PMIDs for this class:**
  - PMID 9431722 — Rademaker et al. 1997, contact dermatitis from cetostearyl alcohol (ingredient_specific, relevant to cetearyl/stearyl)
  - PMID 35174533 — Nishioka et al. 2022, seven cases of contact dermatitis due to stearyl alcohol in topical medications (document_specific, covers stearyl)
  - PMID 19456905 — Hannuksela 1988, skin contact allergy to emulsifiers including cetylstearyl alcohol (document_specific)
- **Classification discipline:** A PubMed study whose title and primary focus name the specific ingredient → `ingredient_specific`. A review of "emollient allergies" or "fatty alcohol contact dermatitis" that mentions the ingredient in passing → `class_specific`.

## Typical regulatory verdict patterns

- CIR: approved (Finding=S, no conditions) — ~95% of class. The plain S verdict with no Detail column is the strong majority pattern.
- CIR: approved with conditions (Finding=SQ) — rare for pure fatty alcohols; more common for fatty alcohol esters and ethoxylated derivatives. If you see SQ, copy the Detail column verbatim into `conditions`.
- SCCS: opinion exists — essentially 0% of class in normal cosmetic use context.
- Known conflicts between jurisdictions: None observed. Fatty alcohols are one of the most uniformly approved ingredient classes across all major regulatory systems.
- The 1988 group assessment (confirmed 12/05) is stable; no reopen since the 2005 confirmation. Treat as current.

## Class-specific admissibility gotchas

- **Group assessment — QRT row vs. assessment PDF.** The single most common classification error for this class. The QRT row for "Myristyl Alcohol" listing "JACT 7(3):359-413, 1988" is `ingredient_specific` because the QRT table names Myristyl Alcohol explicitly. But if a researcher fetches the underlying JACT PDF and cites it without confirming a named section for the specific ingredient, that source becomes `document_specific` and the claim becomes `class_specific` → inadmissible for a regulatory entry. Always anchor the QRT row as the primary regulatory source; use the JACT PDF only if you can directly read a named section for the specific ingredient.

- **Impurity-driven sensitization vs. ingredient sensitization.** The CIR 1988 assessment and subsequent patch-test literature consistently suggest that observed contact sensitization to cetyl/stearyl/cetearyl alcohol may be driven by impurities (odd-chain alcohols, hydrocarbons, branched primary alcohols) rather than the pure fatty alcohols. When populating `known_concerns`, note this nuance. Do NOT use it to suppress the concern — report it as noted in the literature.

- **Cetearyl alcohol identity.** Cetearyl alcohol is a blend (typically ~65-80% stearyl / ~20-35% cetyl by technical-grade convention), not a single molecular entity. Its CAS number (8005-44-5) reflects this. When researching cetearyl alcohol, note the mixture identity in `evidence_summary`. Do not assign a molecular formula.

- **"Fatty alcohol" vs. "fatty alcohol ester" vs. "ethoxylated fatty alcohol."** These three are distinct classes with distinct QRT entries and distinct assessments. Cetyl alcohol ≠ cetyl palmitate ≠ ceteth-20. Confirm the INCI name before looking up the QRT row.

- **`conditions` field discipline.** For S-rated fatty alcohols the Detail column is blank. Leave `conditions: null`. Do not populate conditions with assessment methodology text (e.g., "assessed together with cetyl and stearyl alcohol in JACT 7(3)"). That is a source annotation, not a regulatory restriction.

## Known class edge cases

- **CETEARYL ALCOHOL — mixture identity.** Not a single compound but a regulated blend. The CIR treats it as a single ingredient entry (CAS 8005-44-5). Two separate product labels listing "Cetearyl Alcohol" may contain different cetyl:stearyl ratios. Note in evidence_summary; it does not change the regulatory verdict.

- **OLEYL ALCOHOL — separate assessment.** Unlike the C14/C16/C18/C22 saturated alcohols which share the 1988 group assessment, oleyl alcohol (C18:1 unsaturated) has its own CIR assessment (JACT 4(5):1-29, 1985, confirmed 03/04 per QRT). Finding=S. Do not cite JACT 7(3):359-413 for oleyl alcohol; cite JACT 4(5):1-29.

- **ISOSTEARYL ALCOHOL — branched chain.** Also covered in the 1988 group assessment (JACT 7(3):359-413). The QRT shows Finding=S. Note it is branched (not straight-chain C18) — relevant for the skin-feel and penetration character, not for the regulatory verdict.

- **LAURYL ALCOHOL — lower chain length.** C12 fatty alcohol. The QRT row may cite a different assessment than the main C14-C22 group assessment. Verify the Citation column directly.

## Class-specific glossary

- **Cetyl / stearyl / cetearyl naming.** "Cetyl" = C16; "stearyl" = C18; "cetearyl" = C16/C18 blend. These are INCI-approved designations. Trade literature may use "cetostearyl" (same as cetearyl) or "C16-18 fatty alcohol" — all map to cetearyl alcohol in the INCI context.
- **Emulsifying wax (E-wax).** A formulated blend of cetearyl alcohol plus an emulsifier (typically ceteareth-20 or polysorbate 60). E-wax is NOT the same as cetearyl alcohol alone. When a label says "emulsifying wax," the cetearyl alcohol component is subsumed; do not treat E-wax as equivalent to the INCI "CETEARYL ALCOHOL" entry.
- **Finding=S (CIR).** Maps to `status: "approved"`, `conditions: null`. Do not write anything in conditions when the Detail column is blank.
- **"Confirmed MM/YY" in Citation column.** Means the CIR Expert Panel reviewed and reaffirmed the original finding without reopening the assessment. The assessment_date in the packet can be left null (the QRT does not list the confirmation as a separate dated document).
- **Group assessment.** A single CIR safety assessment covering multiple named ingredients. The group assessment PDF is `document_specific` at the source level; the QRT row is `ingredient_specific`. Use the QRT row as the primary source for regulatory_entries.
- **JACT / IJT.** JACT = Journal of the American College of Toxicology (pre-1993). IJT = International Journal of Toxicology (post-1993, same journal renamed). Both are CIR's primary publication vehicle. Authority level: `peer_reviewed`.

## Example packet skeleton

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "CETYL ALCOHOL",
    "cas_number": "36653-82-4",
    "common_names": ["1-Hexadecanol", "Palmityl alcohol", "C16 fatty alcohol"],
    "chemical_formula": "C16H34O",
    "ingredient_class": "emollient"
  },
  "coverage_scope": ["cir", "pubmed"],
  "research_metadata": {
    "last_researched_at": "<UTC ISO timestamp>",
    "claude_run": {
      "model": "claude-sonnet-4-6",
      "session_id": null,
      "prompt_version": "research-ingredient/1.0"
    }
  },
  "sources": [
    {
      "id": "src-cir-qrt",
      "source_type": "cir_report",
      "title": "CIR Quick Reference Table (12/2017, revised 07/2018) — Cetyl Alcohol row: Finding=S, Citation=JACT 7(3):359-413, 1988 confirmed 12/05",
      "url": "https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf",
      "publication_date": "2018-07-01",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "peer_reviewed",
      "retrieval_method": "pdf_text",
      "verification_method": "pdf_text",
      "source_specificity": "ingredient_specific"
    },
    {
      "id": "src-pubmed-1",
      "source_type": "pubmed_study",
      "title": "<Study title that specifically names cetyl alcohol>",
      "url": "https://pubmed.ncbi.nlm.nih.gov/<PMID>/",
      "publication_date": "<YYYY-MM-DD>",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "peer_reviewed",
      "retrieval_method": "web_search",
      "verification_method": "web_text",
      "source_specificity": "ingredient_specific"
    }
  ],
  "regulatory_entries": [
    {
      "jurisdiction": "cir",
      "status": "approved",
      "max_concentration": null,
      "conditions": null,
      "assessment_date": null,
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Cetyl Alcohol | S | [no detail column entry] | JACT 7(3):359-413, 1988 confirmed 12/05",
        "page_reference": "QRT-122017revised072018.pdf, p. <N>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char deterministic hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["<PMID1>", "<PMID2>"],
    "evidence_summary": "<1-3 sentence summary: chain length, primary function, CIR verdict, any patch-test sensitization context>",
    "evidence_quality": "limited",
    "known_concerns": [
      "Allergic contact dermatitis in sensitised individuals, particularly those with stasis eczema or heavy topical-medicament exposure — low overall incidence in the general population",
      "Sensitization may be driven by impurities in commercial-grade material rather than pure fatty alcohol (CIR 1988)"
    ],
    "known_benefits": [
      "Primary emollient and emulsion stabiliser in creams and lotions",
      "CIR Expert Panel found safe as used in cosmetics (JACT 7(3):359-413, 1988; confirmed 12/05)",
      "Long history of safe cosmetic use; practical non-toxicity on oral exposure"
    ]
  }
}
```
