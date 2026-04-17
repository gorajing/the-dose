---
class: antioxidants
canonical_class_label: Antioxidants
inci_class_examples: [TOCOPHEROL, TOCOPHERYL ACETATE, ASCORBIC ACID, BHA, BHT, ASCORBYL PALMITATE, ASCORBYL GLUCOSIDE, FERULIC ACID, RESVERATROL, NIACINAMIDE]
typical_ingredient_class_field: active
covers_approximate_pct_of_corpus: 6%
---

## Class definition + boundaries

Cosmetic antioxidants are ingredients that inhibit oxidative damage either in the formulation (as antioxidant preservatives protecting labile actives during shelf life) or on/in the skin (as topical actives scavenging reactive oxygen species). The unifying mechanism is electron or hydrogen-atom donation to radical species — lipid peroxyl radicals, superoxide, hydroxyl radicals, and singlet oxygen. The `ingredient_class` field for members of this class is `active`; do not use `preservative` even for ingredients like BHA/BHT that also function as antioxidant preservatives at low concentrations, because the cosmetic label and CIR assessment frame these as actives at typical use levels.

**In scope:** Free-form phenolic antioxidants (tocopherols, BHA, BHT, ferulic acid, resveratrol, caffeic acid), ascorbic acid and its inorganic salts (sodium ascorbate, calcium ascorbate), ascorbyl esters (ascorbyl palmitate, ascorbyl glucoside, ascorbyl tetraisopalmitate), and other small-molecule radical scavengers assessed primarily for their antioxidant function (ubiquinone/coenzyme Q10, idebenone, ergothioneine). Niacinamide is a multi-functional active that has antioxidant properties but is classified as `active` and researched under the broader vitamins/actives pattern.

**Out of scope:** Plant extracts whose antioxidant activity is incidental to their primary function (botanical extracts like green tea extract, rosehip oil); these are their own ingredient class. UV filters (avobenzone, octinoxate) quench singlet oxygen but are classified as `uv_filter`. Chelating agents (EDTA, EDDS) prevent metal-catalyzed oxidation but are `chelators`. Preservatives that happen to have antioxidant capacity (phenoxyethanol, caprylyl glycol) stay in `preservatives`.

**Genuine ambiguity:** Ascorbyl esters (ascorbyl palmitate, sodium ascorbyl phosphate, ascorbyl glucoside, tetrahexyldecyl ascorbate, etc.) are distinct CIR-assessed ingredients from ascorbic acid — each gets its own packet. The free acid (ascorbic acid) and its salts (sodium ascorbate, calcium ascorbate, magnesium ascorbate) were assessed together in the 2005 CIR report (IJT 24(S2):51-111) and share a group finding, but each is a separate INCI and requires its own packet. Ascorbyl esters were assessed in a separate 2022 CIR report (IJT 41(S2):57S-75S). Do not merge these into one packet.

---

## Common source targets

#### CIR

CIR assessment patterns vary significantly within this class — this is the most important class-specific nuance:

- **Tocopherols/tocotrienols:** Have a QRT row in both the 2017/2018 and 2024 QRTs (Finding=S). The underlying assessment is the 2014 Final Report (IJT 37(2 Suppl), PMID 30235959). Each tocopherol form (TOCOPHEROL, TOCOPHERYL ACETATE, TOCOPHERYL SUCCINATE, etc.) has its own QRT row.
  - **`verification_method`:** `pdf_text` for the QRT row
  - **`source_specificity`:** `ingredient_specific` (QRT row names the specific ingredient)

- **Ascorbic acid (free acid) and ascorbate salts:** NOT listed as separate rows in the 2017/2018 or 2024 QRT. The CIR Final Report (IJT 24(S2):51-111, 2005, PMID 16154915) assessed L-Ascorbic Acid, Calcium Ascorbate, Magnesium Ascorbate, Magnesium Ascorbyl Phosphate, Sodium Ascorbate, and Sodium Ascorbyl Phosphate together. Conclusion: safe as used. Source is the final report directly, not a QRT row.
  - **URL:** `https://www.cir-safety.org/sites/default/files/Ascorbic%20Acid.pdf` (re-review safety assessment) or the IJT publication.
  - **`verification_method`:** `manual_read` (PDF content, not fetched in-session)
  - **`source_specificity`:** `ingredient_specific` (report explicitly names ascorbic acid)

- **Ascorbyl esters (ascorbyl palmitate, ascorbyl glucoside, sodium ascorbyl phosphate, etc.):** Two CIR reports cover this sub-class. Ascorbyl Palmitate and Ascorbyl Dipalmitate: IJT 18(S3):1-26, 1999. All ethers/esters: IJT 41(S2):57S-75S, 2022 (PMID 35549580). Both groups have QRT rows (Finding=S in Oct 2024 QRT). Use the QRT row + the relevant final report.

- **BHA/BHT:** Have QRT rows (Finding=S). BHA: JACT 3(5):83-146, 1984. BHT: IJT 21(S2):19-94, 2002.

- **Ferulic acid, resveratrol, idebenone:** May not have QRT rows — verify by searching. If no QRT row exists, the CIR individual report PDF is the source. Drop CIR from scope if the report is not directly verifiable.

**QRT URL (2017/2018):** `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf`
**QRT URL (Oct 2024, current):** `https://www.cir-safety.org/sites/default/files/QRT-Update-100824_0.pdf`

#### CosIng

Most antioxidant actives (tocopherols, ascorbic acid, ascorbyl esters) are NOT Annex-listed restricted substances — they are general inventory ingredients. The CosIng ingredient-specific `/details/` URLs are JS-rendered SPAs; WebFetch returns boilerplate only. Drop `cosing` from `coverage_scope` for all general-inventory antioxidants. Do not use `not_assessed` as a placeholder — that is for "checked and not listed," not "URL was unreachable."

**Exception:** If a class member appears in CosIng Annex III (restricted) or Annex V (preservatives list), attempt the Annex URL — still likely to fail, but worth trying for preservative-dual-function ingredients like BHA at concentrations over threshold.

#### SCCS

SCCS opinions exist for a small subset of antioxidant actives where EU regulatory review was triggered (e.g., some ascorbic acid derivative concentrations, some phenolic antioxidants in hair dyes). Search `https://health.ec.europa.eu/publications/` with `SCCS opinion <ingredient-name>`. Most standard antioxidants (tocopherol, BHA, BHT, ascorbic acid) do not have dedicated SCCS opinions — do not add `sccs` to scope unless you find one.

#### PubMed

Antioxidants are among the most studied cosmetic ingredient classes. Typical yield: 5-20 safety-relevant studies per major ingredient (tocopherol, ascorbic acid) and 1-5 for minor class members (idebenone, ergothioneine).

**Useful search terms:**
- `"ascorbic acid" skin safety topical`
- `"tocopherol" OR "vitamin E" cosmetic skin safety dermal`
- `"BHA" OR "butylated hydroxyanisole" safety cosmetic`
- For efficacy evidence: `"ascorbic acid" photoaging collagen skin double-blind`

**Known high-value PMIDs for this class:**
- 16154915 — CIR Final Report: L-Ascorbic Acid, ascorbate salts (IJT 2005)
- 30235959 — CIR Final Report: Tocopherols and Tocotrienols (IJT 2018)
- 35549580 — CIR Safety Assessment: Ethers and Esters of Ascorbic Acid (IJT 2022)
- 12823436 — Humbert et al., topical 5% ascorbic acid on photoaged skin, double-blind RCT (Exp Dermatol 2003)
- 36200216 — Vasques et al., review of topical ascorbic acid and derivatives, clinical trials (Curr Med Chem 2023)

---

## Typical regulatory verdict patterns

```
- CIR: approved (Finding=S, no conditions) — ~80% of class
  Covers: tocopherol, tocopheryl acetate, BHA, BHT, ascorbyl palmitate, ascorbic acid (from group report)
- CIR: approved with conditions (Finding=SQ) — ~15% of class
  Usually formulation-type restrictions ("when formulated to be non-irritating") rather than hard concentration caps
- CIR: no QRT row, assessed only via group report — ~5% of class
  Ascorbic acid free acid falls here; use the individual report as source
- SCCS opinion: rare — <5% of class; mostly ascorbic acid derivatives used at high concentration in specific product types
- Known jurisdictional conflicts: uncommon; BHA has some EU/US divergence in use restrictions for rinse-off vs. leave-on
```

This is a prior, not a conclusion. Verify each ingredient directly.

---

## Class-specific admissibility gotchas

**Group assessment scope confusion.** The 2005 CIR report (IJT 24(S2):51-111) covers L-Ascorbic Acid, Calcium Ascorbate, Magnesium Ascorbate, Magnesium Ascorbyl Phosphate, Sodium Ascorbate, and Sodium Ascorbyl Phosphate. This is a single document assessing six named ingredients. For each member of this group:
- The CIR report → `ingredient_specific` (each ingredient is named explicitly in the assessment)
- A citation to this report in a review paper discussing only the vitamin C class broadly → `class_specific`, inadmissible for regulatory claims
- The QRT row (if one exists) → `ingredient_specific`

**No QRT row does NOT mean "not assessed."** Ascorbic acid was assessed and found safe; the CIR simply chose not to give it a standalone QRT row in some QRT versions. The correct source is the final report itself. Do not write `status: "not_assessed"` for ascorbic acid in a CIR regulatory entry.

**Stability literature leaking into regulatory claims.** Antioxidant literature is saturated with formulation stability studies (optimal pH windows, oxidation kinetics, L- vs. D-ascorbic acid activity, concentration thresholds for measurable radical scavenging). This is consumer/R&D literature, not regulatory safety data. Classification:
- A formulation stability study showing optimal pH range for ascorbic acid → `secondary_reference` + `ingredient_specific`, inadmissible for regulatory entries, suitable for evidence section only
- A clinical RCT with 5% ascorbic acid showing efficacy with no adverse events → `secondary_reference` + `ingredient_specific`, inadmissible for regulatory, but appropriate for `known_benefits` in evidence section
- The CIR final report explicitly stating the Panel found ascorbic acid safe → `directly_stated` + `ingredient_specific`, admissible

**Concentration-range literature is consumer-tier, not regulatory.** The cosmetic science literature extensively discusses "effective" concentrations (5-20% for ascorbic acid, 0.1-1% for tocopherol). This is not a CIR or SCCS finding. Do not populate `max_concentration` from consumer-tier literature — `max_concentration` is for regulatory concentration limits only. If the CIR found an ingredient safe without a concentration cap, `max_concentration` must be null.

**Ascorbic acid vs. ascorbyl derivatives scope discipline.** If researching ASCORBIC ACID (free acid), the derivatives (sodium ascorbyl phosphate, magnesium ascorbyl phosphate, ascorbyl glucoside, tetrahexyldecyl ascorbate, ascorbyl palmitate) are separate ingredients. Their CIR assessments and QRT rows do NOT apply to ascorbic acid itself, even if they share a chemical parent. Each requires its own packet.

---

## Known class edge cases

**ASCORBIC ACID — missing QRT row in both 2017/2018 and 2024 QRTs.** The free acid appears in the 2005 CIR group report (IJT 24(S2):51-111) as the lead ingredient but has no standalone QRT row in either version. The correct source is the final report directly. Use `manual_read` verification method since the PDF is not reliably WebFetch-able; acknowledge this honestly in the source entry.

**BHA (Butylated Hydroxyanisole) — EU/US divergence.** CIR finding is S (JACT 3(5):83-146, 1984). EU restricts BHA in certain product types (lip products, products applied to mucous membranes) at specific concentrations under SCCS opinions. If researching BHA for a product intended for EU markets, the EU regulatory picture differs from CIR-only. The packet's CIR entry stays `approved` (reflecting CIR's conclusion); note the EU restriction in `known_concerns` rather than changing the regulatory status.

**TOCOPHEROL / TOCOPHERYL ACETATE — shared CIR assessment.** Both share the IJT 37(2 Suppl) 2018 report (PMID 30235959) and both have individual QRT rows. Do not conflate them into one packet — they are distinct INCI entries with distinct CAS numbers. The group report is `ingredient_specific` for each because each is explicitly named in the assessment.

**NIACINAMIDE — antioxidant but classified as active.** Niacinamide has antioxidant properties (NAD+/NADP+ precursor), but its primary cosmetic function is multi-mechanism active (pigmentation, barrier, sebum). It is not a "simple radical scavenger" and should not be tagged with the antioxidants template pattern. Researched under the vitamins/actives pattern.

---

## Class-specific glossary

- **L-ascorbic acid vs. ascorbic acid** — In cosmetic contexts these are synonymous; the INCI is "ASCORBIC ACID" and the naturally occurring form is the L-enantiomer. D-ascorbic acid has no antioxidant activity. Always use the full INCI "ASCORBIC ACID" for the packet, not "L-Ascorbic Acid" (which appears in the CIR report title but not as INCI nomenclature).
- **Ascorbyl ester** — An ester derivative of ascorbic acid (e.g., ascorbyl palmitate) that is lipid-soluble. Different INCI, different CIR assessment, different packet. Do not use ascorbic acid safety data for ascorbyl esters or vice versa.
- **Reducing potential / ORAC** — Oxygen Radical Absorbance Capacity and other in vitro antioxidant potency metrics. Not safety data. Irrelevant to admissibility matrix.
- **Prooxidant effect** — At very high concentrations in the presence of transition metals, ascorbic acid can act as a prooxidant. This is noted in the CIR 2005 report; the Panel concluded safe as used because cosmetic concentrations are within the safe range. This nuance goes in `known_concerns`, not as a regulatory restriction.
- **Photoprotection** — Ascorbic acid and tocopherol synergize with sunscreen actives to reduce UV-induced oxidative damage. This is a claimed benefit, not a UV filter classification. Do not change `ingredient_class` to `uv_filter`.
- **"Vitamin C"** — Common consumer name; goes in `common_names[]`. Not an INCI; do not use in regulatory entries or the `inci_name` field.
- **Ferulic acid synergy** — The vitamin C + vitamin E + ferulic acid combination (e.g., SkinCeuticals C E Ferulic) is a well-known formulation pattern. Ferulic acid stabilizes L-ascorbic acid in aqueous solution. This is formulation chemistry, not a regulatory claim.

---

## Example packet skeleton

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "ASCORBYL PALMITATE",
    "cas_number": "137-66-6",
    "common_names": ["Vitamin C palmitate", "Ascorbic acid 6-palmitate"],
    "chemical_formula": "C22H38O7",
    "ingredient_class": "active"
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
      "title": "CIR Quick Reference Table (Oct 2024) — Ascorbyl Palmitate row: Finding=S, Citation=IJT 41(S2):57S-75S, 2022; IJT 18(S3):1-26, 1999",
      "url": "https://www.cir-safety.org/sites/default/files/QRT-Update-100824_0.pdf",
      "publication_date": "2024-10-01",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "peer_reviewed",
      "retrieval_method": "pdf_text",
      "verification_method": "pdf_text",
      "source_specificity": "ingredient_specific"
    },
    {
      "id": "src-pubmed-1",
      "source_type": "pubmed_study",
      "title": "<Study title — ingredient-specific>",
      "url": "https://pubmed.ncbi.nlm.nih.gov/<PMID>/",
      "publication_date": "<YYYY-MM-DD>",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "peer_reviewed",
      "retrieval_method": "web_text",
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
      "assessment_date": "2022-01-01",
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Ascorbyl Palmitate | S | | IJT 41(S2):57S-75S, 2022; IJT 18(S3):1-26, 1999",
        "page_reference": "QRT-Update-100824_0.pdf, p. <N>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["35549580"],
    "evidence_summary": "<1-3 sentence summary of antioxidant activity, stability, and safety evidence>",
    "evidence_quality": "moderate",
    "known_concerns": [],
    "known_benefits": [
      "Lipid-soluble form of vitamin C — penetrates lipid-rich skin layers where water-soluble ascorbic acid cannot",
      "CIR Expert Panel concluded safe as used in cosmetics"
    ]
  }
}
```

**Notes on which fields are typically populated vs. null for this class:**
- `chemical_formula`: always populated — antioxidants are discrete small molecules with known structures
- `cas_number`: always populated — well-characterized ingredients with single canonical CAS numbers
- `safety_thresholds`: typically empty — CIR findings are usually unconditional (S without a concentration cap)
- `byproducts`: typically empty — antioxidants are generally pure synthetic or semi-synthetic compounds
- `max_concentration`: null unless the CIR finding is SQ with an explicit concentration limit
- `conditions`: null unless SQ; do NOT populate with formulation stability guidance or consumer concentration ranges
