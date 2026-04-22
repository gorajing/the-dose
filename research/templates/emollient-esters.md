---
class: emollient-esters
canonical_class_label: Emollient Esters
inci_class_examples: [ISOPROPYL MYRISTATE, ISOPROPYL PALMITATE, CETYL PALMITATE, ETHYLHEXYL PALMITATE, GLYCERYL STEARATE, CAPRYLIC/CAPRIC TRIGLYCERIDE, ISOBUTYL MYRISTATE, ISOCETYL MYRISTATE, HEXYLDECYL STEARATE]
typical_ingredient_class_field: emollient
covers_approximate_pct_of_corpus: 12%
---

## 2. Class definition + boundaries

Emollient esters are synthetic or semi-synthetic esters formed by the condensation of a fatty acid (typically C8–C22, saturated or lightly unsaturated) with an alcohol (short-chain alkyl such as isopropyl, ethylhexyl, or cetyl; or a polyol such as glycerol or propylene glycol). The defining structure is the ester linkage (–COO–) connecting the acid and alcohol moieties. In cosmetic formulations they function primarily as skin-conditioning emollients (reducing transepidermal water loss, imparting slip and spreadability), occasionally as co-emulsifiers (glyceryl esters) or solubilizers for lipophilic actives.

Use `ingredient_class: "emollient"` for pure emollient esters (isopropyl myristate, ethylhexyl palmitate, cetyl palmitate, most isodecyl/isooctyl/hexyldecyl esters). Use `ingredient_class: "surfactant"` for glyceryl esters that function principally as emulsifiers (e.g., GLYCERYL STEARATE, GLYCERYL OLEATE) — the ester chemistry is identical but the functional role in formulations shifts to emulsification. Triglycerides (CAPRYLIC/CAPRIC TRIGLYCERIDE) are often co-classed as emollient; use `emollient` unless the formulation role is predominantly emulsification.

What's definitely IN: monoesters and diesters of fatty acids with short-chain or branched alcohols (isopropyl, isobutyl, ethylhexyl, cetyl, stearyl, hexyldecyl, isodecyl, isocetyl); mono- and diglycerides of fatty acids; triglycerides derived from C8–C22 fatty acids.

What's definitely OUT: wax esters with both very long chains on both sides (these are usually filed under waxes — e.g., CARNAUBA WAY, BEESWAX); fatty alcohols alone (no ester linkage); fatty acids alone; propylene glycol diesters (border case — classify as emollient unless primary function is something else).

Genuine ambiguity: PEG esters (e.g., PEG-100 STEARATE) have an ester linkage but the PEG chain makes them surfactants/emulsifiers — classify as `surfactant`. Jojoba oil (SIMMONDSIA CHINENSIS SEED OIL) is technically a wax ester but filed under plant oils/emollients.

## 3. Common source targets

#### CIR

- **URL pattern:** `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf`
- **What to expect:** Most emollient esters appear in the QRT. The isopropyl ester series (isopropyl myristate, isopropyl palmitate, isopropyl stearate, isopropyl isostearate) were assessed in a single 1982 group report (JACT 1(4)) and re-reviewed in 2005 (IJT 24(S1)) and again as part of the broader fatty esters amended review in 2015 (IJT 34(Suppl.2):5-69). The QRT row will typically carry Finding=**SQ** with Detail="safe for use in cosmetics when formulated to be non-irritating." This is the dominant pattern for the isopropyl/ethylhexyl/cetyl ester sub-series. A minority (e.g., ISOPROPYL LANOLATE) carry Finding=S with no conditions.
- **Typical page range in QRT:** Alphabetically, "Is-" entries fall around pages 63–66 of the QRT; "Ce-" and "Et-" entries fall earlier (pages 25–35).
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` (QRT row names the ingredient by INCI)

**Citation pattern for the isopropyl ester group:** The 2015 amended assessment IJT 34(Suppl.2):5-69 covers most isopropyl/isobutyl/isodecyl/ethylhexyl esters. The 2005 re-review IJT 24(S1):63-67 specifically re-reviewed the isopropyl esters. Original 1982 assessments in JACT 1(4) for isopropyl myristate/palmitate; JACT 4(5) for isopropyl stearate.

#### CosIng

- **Annex-listed?** No — emollient esters are general inventory ingredients, not Annex-restricted.
- **If No:** Drop `cosing` from coverage_scope entirely. Do NOT use `not_assessed` as a placeholder. CosIng ingredient-specific pages are JS-rendered SPAs; WebFetch returns CSS boilerplate, not data. There is no workaround for general-inventory ingredients.
- **Exception:** None known for this class.

#### SCCS

- **Likely to have an opinion?** Rarely. SCCS opinions exist for ingredients with specific safety concerns (UV filters, CMR substances, suspected sensitizers). Plain emollient esters are not typically SCCS-opined.
- **Search path:** `https://health.ec.europa.eu/publications/` → search `SCCS opinion <ingredient name>`. Expect no results for most class members.
- **If no opinion found:** Drop `sccs` from coverage_scope.

#### PubMed

- **Typical yield:** 3–15 safety-relevant studies per ingredient. Isopropyl myristate in particular has a substantial literature due to its role as a skin penetration enhancer.
- **Useful search terms:** `"isopropyl myristate" skin safety`, `"<inci name>" penetration enhancer cosmetic`, `"<inci name>" comedogenic`
- **Known high-value PMIDs for this class:**
  - 6229554 — Fulton et al. (1984) JAAD: Comedogenicity rabbit ear assay — defines IPM as highly comedogenic. Benchmark paper for comedogenicity concern.
  - 22614257 — Engelbrecht et al. (2012) Skin Pharmacol Physiol: IPM mechanism in stratum corneum lipid disruption (neutron diffraction).
  - For other class members, search `"<ingredient>" skin penetration` — esters in this class are heavily studied as penetration enhancers.

## 4. Typical regulatory verdict patterns

```
CIR for isopropyl/isobutyl/ethylhexyl/cetyl esters:
  - SQ (safe when formulated to be non-irritating) — ~75% of class
  - S (safe, no conditions) — ~20% of class (e.g., isopropyl lanolate, some plant-oil esters)
  - I (insufficient data) — ~5% (novel or rarely-used esters not yet assessed)

SCCS: opinion exists — <5% of class (very rare; none expected for common emollient esters)
CosIng: not directly verifiable for any general-inventory emollient ester; drop scope

Known SQ condition text for this class:
  Most isopropyl/ethylhexyl/hexyldecyl ester SQ rows use the identical condition string:
  "safe for use in cosmetics when formulated to be non-irritating"
  This is a class-level quality-of-formulation caveat, not a concentration cap.
  Do NOT populate max_concentration from this — there is no numerical limit.

Known intra-class conflicts: none. CIR has been consistent across re-reviews for this class.
```

## 5. Class-specific admissibility gotchas

**SQ "non-irritating" condition vs. max_concentration.** The dominant SQ condition for emollient esters is "safe for use in cosmetics when formulated to be non-irritating." This is a formulation quality caveat, not a concentration limit. Do NOT set `max_concentration` to any value based on this text. Leave `max_concentration: null`. Populate `conditions` with the literal text from the QRT Detail column.

**Group assessment citations — the 2015 IJT 34(Suppl.2):5-69 amended report.** This single CIR amended report covers ~60+ ester ingredients. The QRT row for each individual ingredient is still `ingredient_specific` because the row names the specific INCI. A direct citation of the group assessment PDF itself (without a QRT row) is `class_specific` — inadmissible for a specific ingredient unless the assessment has an ingredient-specific section. Prefer the QRT row as the primary source, then use the group assessment as corroboration only.

**Comedogenicity — consumer concern vs. regulatory claim.** Isopropyl myristate and several class members have well-documented comedogenic potential (Fulton 1984, PMID 6229554). This is a legitimate consumer concern that belongs in `evidence.known_concerns[]`. However:
- Comedogenicity is NOT a regulatory classification. CIR does not encode it in Finding or conditions.
- The SQ condition "when formulated to be non-irritating" does NOT refer to comedogenicity — it refers to irritation potential at high concentrations.
- Do NOT create a `regulatory_entry` for comedogenicity. Do NOT set status to `restricted` based on comedogenicity literature alone.
- Correct placement: `evidence.known_concerns: ["Classified as highly comedogenic in rabbit ear assay (Fulton 1984); may worsen acne in susceptible individuals"]`
- support_origin for this concern if sourced from Fulton 1984: `directly_stated` + `ingredient_specific`. This is admissible as evidence-tier but does not constitute a regulatory restriction.

**Penetration enhancement as a dual-edged function.** Many emollient esters (especially isopropyl myristate) enhance percutaneous absorption of co-formulated ingredients. This is mechanistically relevant (can increase exposure to co-formulated actives) but is not itself a safety hazard per CIR or SCCS. Mention in `evidence_summary` if well-documented; do not fabricate a regulatory concern from it.

**INCI name precision for the isopropyl ester series.** There are many closely related esters: ISOPROPYL MYRISTATE, ISOPROPYL PALMITATE, ISOPROPYL STEARATE, ISOPROPYL ISOSTEARATE, ISOPROPYL LINOLEATE, ISOPROPYL LANOLATE. Each has its own QRT row and possibly its own citation. Never conflate rows. The ingredient slug must match the INCI exactly (hyphens between words, all lowercase).

## 6. Known class edge cases

**ISOPROPYL MYRISTATE** — Comedogenicity flag. IPM is the most-cited comedogenic ester in the class. Fulton 1984 (PMID 6229554) rated it "highly comedogenic" in the rabbit ear model. Consumer-facing claims about non-comedogenicity for a product must account for IPM. The CIR verdict is SQ (not restricted), so the regulatory status is `approved` with conditions. Comedogenicity goes in `known_concerns`. The researcher must not promote the Fulton finding to a regulatory entry.

**GLYCERYL STEARATE** — Dual class ambiguity. GLYCERYL STEARATE is a monoglyceride ester but functions primarily as an emulsifier/co-emulsifier in O/W creams. Use `ingredient_class: "surfactant"`, not `"emollient"`, even though the ester chemistry is identical to pure emollient esters. The CIR QRT row for GLYCERYL STEARATE (JACT 1(4):169-92, 1982; re-reviewed 2015) carries Finding=S, no conditions — different from the typical SQ pattern for isopropyl esters.

**CAPRYLIC/CAPRIC TRIGLYCERIDE** — Triglyceride, not monoester. QRT Finding=S (no conditions), assessed as a group with other triglycerides (IJT 22(S1):1-35, 2003; Final report 12/2017). Use `ingredient_class: "emollient"`. No comedogenicity concern — saturated C8/C10 chains are non-comedogenic.

**ETHYLHEXYL PALMITATE** — Common trade name confusion. Often sold as "octyl palmitate" or "2-ethylhexyl palmitate." The INCI is ETHYLHEXYL PALMITATE. CAS 29806-73-3. QRT carries SQ with "non-irritating" condition, IJT 34(Suppl.2):5-69, 2015. Moderate comedogenic potential (less than IPM).

## 7. Class-specific glossary

- **Emollient** — an ingredient that softens or smooths the skin by forming a thin film that reduces transepidermal water loss. Not a regulatory term; a formulation-function descriptor.
- **Penetration enhancer** — an ingredient that increases percutaneous absorption of co-formulated actives. IPM and several class members function this way. Not a safety hazard classification; a mechanistic descriptor.
- **Comedogenic** — tending to promote formation of comedones (clogged pores/blackheads/whiteheads). A consumer concern category, not a regulatory classification. CIR does not assess or encode comedogenicity. The rabbit ear model (Fulton 1984) is the canonical comedogenicity assay; results do not translate directly to human skin but are widely cited.
- **Non-irritating (SQ condition)** — the CIR SQ condition "when formulated to be non-irritating" means the ingredient is safe at concentrations where it does not cause skin irritation, not that it must be diluted to a specific percentage. No numerical limit is implied.
- **Ester hydrolysis** — esters can hydrolyze to their component alcohol and fatty acid under acidic or alkaline conditions or enzymatic action. For safety assessment purposes, CIR evaluates the ester as a distinct entity, not just as the sum of its components.
- **C8/C10/C12/C14/C16/C18** — shorthand for fatty acid chain lengths (caprylic/capric/lauric/myristic/palmitic/stearic). Myristic = C14. Understanding the fatty acid component helps predict whether a given ester will appear in the IJT 34(Suppl.2) group assessment.
- **"Confirmed MM/YY"** in the CIR Citation column — indicates a scheduled re-review that reaffirmed the prior finding without condition changes. Does not create a new finding.

## 8. Example packet skeleton

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "ISOPROPYL PALMITATE",
    "cas_number": "142-91-6",
    "common_names": ["IPP", "isopropyl hexadecanoate"],
    "chemical_formula": "C19H38O2",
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
      "title": "CIR Quick Reference Table (12/2017, revised 07/2018) — ISOPROPYL PALMITATE row: Finding=SQ, Citation=JACT 1(2):13-35, 1982 confirmed 09/01 IJT 24(S1):28-32, 2005; IJT 34(Suppl.2):5-69, 2015",
      "url": "https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf",
      "publication_date": "2018-07-01",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "peer_reviewed",
      "retrieval_method": "pdf_text",
      "verification_method": "pdf_text",
      "source_specificity": "ingredient_specific"
    }
  ],
  "regulatory_entries": [
    {
      "jurisdiction": "cir",
      "status": "approved",
      "max_concentration": null,
      "conditions": "safe for use in cosmetics when formulated to be non-irritating",
      "assessment_date": "2015-01-01",
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Isopropyl Palmitate | SQ | safe for use in cosmetics when formulated to be non-irritating | JACT 1(2):13-35, 1982 ...",
        "page_reference": "QRT-122017revised072018.pdf, p. <N>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["6229554"],
    "evidence_summary": "Emollient esters in this class are generally well-tolerated at typical cosmetic use concentrations. Comedogenicity is a documented concern for several members (especially isopropyl myristate and isopropyl palmitate); Fulton et al. 1984 classified these as highly comedogenic in the rabbit ear model. CIR finds them safe when formulated to be non-irritating.",
    "evidence_quality": "moderate",
    "known_concerns": ["Moderate-to-high comedogenic potential in rabbit ear assay (Fulton 1984, PMID 6229554); use with caution in acne-prone formulations"],
    "known_benefits": [
      "Lightweight emollient with excellent skin feel and spreadability",
      "Enhances percutaneous absorption of co-formulated lipophilic actives"
    ]
  }
}
```
