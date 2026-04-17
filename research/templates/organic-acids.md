---
class: organic-acids
canonical_class_label: Organic Acids
inci_class_examples: [CITRIC ACID, LACTIC ACID, GLYCOLIC ACID, MALIC ACID, TARTARIC ACID, MANDELIC ACID, STEARIC ACID, LAURIC ACID, AZELAIC ACID]
typical_ingredient_class_field: active
covers_approximate_pct_of_corpus: 6%
---

## Class definition + boundaries

Organic acids are carbon-containing compounds with one or more carboxylic acid groups (-COOH). In cosmetic formulations they serve two distinct functional roles that drive separate regulatory tracks: (1) **pH adjustment / buffering** — weak acids used at low concentrations (0.01–2%) to neutralise alkaline bases; and (2) **exfoliant / active use** — alpha-hydroxy acids (AHAs) and beta-hydroxy acids (BHAs) applied at cosmetically active concentrations (2–30%) for keratolytic, brightening, or moisturising effects. The `ingredient_class` field assignment depends on formulation intent and concentration: pH adjusters map to `null` or their secondary function (e.g., `emollient` for fatty acids); AHA exfoliants map to `active`. This distinction affects which regulatory sources are relevant and what conditions apply.

Definitely IN: citric acid, lactic acid, glycolic acid, malic acid, mandelic acid, tartaric acid, gluconolactone (polyhydroxy acid), azelaic acid, benzoic acid (also a preservative — see below), stearic acid, lauric acid, palmitic acid (saturated fatty acids function as emollients but are structurally carboxylic acids). Definitely OUT: amino acids (structural class is distinct — INCI names typically end in "-ine" or "-ate"), sulphonic acids, phosphoric acid (inorganic). Genuinely ambiguous: **benzoic acid** straddles organic-acids and preservatives — it has a separate CIR assessment as a preservative/antimicrobial and EU Annex listing restrictions; classify as preservative rather than organic acid for TheDose purposes. **Citric acid** is frequently described as an AHA in consumer marketing, but the CIR Expert Panel explicitly distinguishes it from the AHA class (glycolic/lactic). Citric acid does not share the AHA sun-sensitivity concern; classify as pH adjuster / chelator, not active.

Common misclassification: stearic acid (and other long-chain fatty acids) are sometimes called emollients in formulator literature. For TheDose they map to `emollient`, not `active`, but their source research path follows the same CIR QRT approach as other organic acids. Do not conflate the `ingredient_class` field value with the structural class.

## Common source targets

#### CIR

- **URL pattern:** `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf` (2017/2018 version) and the updated October 2024 version: `https://www.cir-safety.org/sites/default/files/QRT-Update-100824_0.pdf`
- **What to expect for AHAs (glycolic/lactic/malic acid class):** These are covered by a single CIR group assessment (IJT 36(Suppl 2):14-58, 2017, updated from the 1998 original IJT 17(S1):1-241). The QRT does NOT list "Lactic Acid" or "Glycolic Acid" as standalone rows in the 2017/2018 QRT. Instead, the group assessment conclusion appears as the Detail column on each ester member (e.g., "Cetyl Lactate", "Isopropyl Lactate", "Lauryl Lactate"). The standalone acid entries were absorbed into the group report. To establish the CIR position on LACTIC ACID or GLYCOLIC ACID, cite the group assessment via a lactate-ester QRT row (which renders the full conclusion verbatim) **or** cite the group report PDF directly, acknowledging it as `document_specific` at the source level.
  - **Finding for AHA group:** SQ (Safe Qualified). Conditions: safe at ≤10%, pH ≥ 3.5, with sun-sensitivity labelling for leave-on products; safe at ≤30%, pH ≥ 3.0 for salon/professional brief-contact use.
  - **`verification_method`:** `pdf_text` (QRT) or `manual_read` (report PDF)
  - **`source_specificity`:** `ingredient_specific` if citing a QRT row that names the ingredient; `document_specific` if citing the group assessment PDF where the ingredient is named in the title/scope.
- **What to expect for fatty acids (stearic, lauric, palmitic):** These have their own group assessment (JACT 6(3):321-401, 1987, confirmed 06/05 IJT 25(S2), 2006). Finding=S, no conditions. The QRT has standalone named rows for each.
- **What to expect for citric acid:** Separate assessment (IJT 33(S2):16-46, 2014). Finding=S, no conditions. Named QRT row.
- **What to expect for malic acid:** QRT shows SQ — "safe for use as pH adjusters; insufficient data to support safety for other uses" (IJT 20(S1):47-55, 2001). Critical: the "other uses" restriction blocks approval as an exfoliant active unless new data establishes it.
- **Typical page range in 2017/2018 QRT:** "L" section (~pages 68-73) for lactic acid esters, "C" section (~pages 24-28) for citric acid, "M" section for malic/mandelic/malonic acid.

#### CosIng

- **Annex-listed?** Depends on specific acid.
  - **AHAs (glycolic, lactic, mandelic):** As of 2025, AHAs are not in EU Cosmetics Regulation Annex III (restricted substances) — the SCCNFP/0370/00 and SCCNFP/0799/04 opinions recommended limits but these were precautionary positions, not formal Annex listings. Verify current status; if not Annex-listed, drop `cosing` from coverage_scope.
  - **Benzoic acid:** IS Annex-listed (Annex V preservative). Worth attempting CosIng retrieval.
  - **General inventory acids (citric, stearic):** Not Annex-listed. Drop `cosing`.
- **CosIng JS SPA limitation:** Ingredient-specific pages at `/details/` are not fetchable via WebFetch. Only Annex-list pages may yield structured data. Do not use `not_assessed` as a fig leaf for failed retrieval; drop the scope.

#### SCCS

- **Likely to have an opinion?** Yes, specifically for AHA exfoliants.
  - **SCCNFP/0370/00** (June 2000): Original AHA position paper. Precautionary recommendation: lactic acid ≤2.5%, pH ≥ 5.0; glycolic acid ≤4%, pH ≥ 3.8. Consumer warnings recommended.
  - **SCCNFP/0799/04** (May 2004): Updated AHA position paper. Reaffirmed the 2000 precautionary limits. The 2004 document is the operative SCCS position.
  - **Search path:** `https://health.ec.europa.eu/publications/` — search "alpha hydroxy acids" or "SCCNFP/0370" or "SCCNFP/0799"
  - **Authority level:** `regulatory` (EU Commission scientific committee)
  - **Source specificity:** `class_specific` — the SCCS opinions address "alpha-hydroxy acids" as a class, with lactic acid mentioned by name as an example. However, lactic acid is named explicitly with its own limit (2.5% / pH 5.0), which makes the claim admissible as `ingredient_specific` for the named limit itself.
  - **Important framing note:** The SCCNFP opinions are precautionary position papers adopted on the precautionary principle — not a formal safety opinion of the form "SCCS/XXXX/YY on INGREDIENT X." Use `support_origin: directly_stated` only for the specific numerical limits stated; use `regulatory_inference` for broader approval/restriction conclusions derived from the precautionary framing.
- **Non-AHA acids (citric, fatty acids):** No SCCS opinion expected. Do not include `sccs` in coverage_scope.

#### PubMed

- **Typical yield:** 5-20 safety-relevant or efficacy studies per AHA ingredient; 1-5 for pH-adjuster acids; 0-3 for commodity fatty acids.
- **Useful search terms:**
  - AHAs: `"lactic acid" cosmetic skin safety`, `"glycolic acid" dermatology exfoliant safety`, `"alpha hydroxy acid" photocarcinogenesis`
  - pH adjusters: `"citric acid" topical cosmetic irritation`
  - Fatty acids: `"stearic acid" cosmetic emollient safety`
- **Known high-value PMIDs for this class:**
  - PMID 24861367 — Fiume et al. 2014, IJT, CIR safety assessment of citric acid (ingredient_specific)
  - PMID 11268769 (PMC) — Evaluating efficacy and safety of AHAs in dermatological practice, 2024 review (class_specific for AHA)
  - PMID 8304543 — Stiller et al. 1996, topical 8% glycolic acid vs. 8% lactic acid in photoaged skin (class_specific for AHA class, ingredient_specific for each acid named)

## Typical regulatory verdict patterns

- CIR: approved (Finding=S, no conditions) — ~60% of class. Covers pH-adjuster acids (citric), fatty acids (stearic, lauric, palmitic), and simple dicarboxylic acids with no exfoliant function. These are the majority of volume in formulators' hands.
- CIR: approved with conditions (Finding=SQ) — ~35% of class. All AHA exfoliants land here. Conditions specify ≤10% leave-on at pH ≥ 3.5 with sun-sensitivity labelling; ≤30% salon use at pH ≥ 3.0 for brief-contact rinse-off. The conditions are extensive and must be transcribed in full from the QRT/report.
- CIR: SQ with use-restriction (Finding=SQ for other uses) — ~5%. Malic acid is the notable example: safe as pH adjuster, insufficient data for exfoliant use. The "restricted" status for the exfoliant use case is real and must be reflected.
- SCCS: opinion exists — ~20% of class (AHAs only). The SCCNFP precautionary opinions (2000/2004) apply to lactic acid, glycolic acid, and by extension the AHA class. The SCCS/SCCNFP limits are stricter than CIR: lactic acid ≤2.5%/pH ≥ 5.0 vs. CIR ≤10%/pH ≥ 3.5. These are the most conservative applicable limits and should be noted as a known jurisdiction difference.
- Known conflicts between jurisdictions: The CIR/FDA and SCCS/EU positions on AHAs diverge significantly. CIR permits 10% with pH ≥ 3.5; SCCS recommends max 2.5% for lactic acid at pH ≥ 5.0 on the precautionary principle. This is the key inter-jurisdictional tension for the class and must be flagged in `known_concerns`.

## Class-specific admissibility gotchas

- **AHA group assessment — no standalone QRT row for the free acid.** The 2017/2018 CIR QRT does not have a row named "Lactic Acid" or "Glycolic Acid." The group assessment conclusion (IJT 17(S1):1-241, 1998; updated IJT 36(Suppl 2):14-58, 2017) appears in full in the Detail column of each ester member (e.g., Cetyl Lactate, Lauryl Lactate). To establish the CIR position on lactic acid as a standalone ingredient, you must either: (a) cite the ester QRT row and note it encodes the AHA group conclusion — still `ingredient_specific` because lactic acid is named explicitly in the conclusion text; or (b) cite the group report PDF directly as `document_specific`. Option (a) is preferred for admissibility.

- **SCCS position paper vs. formal safety opinion.** SCCNFP/0370/00 and SCCNFP/0799/04 are position papers, not formal individual opinions. Their conclusions are precautionary and framed with uncertainty language ("it is reasonable to suggest that..."). For `support_origin`, the specific numerical limits ("lactic acid up to a maximum level of 2.5% and a pH ≥ 5") are `directly_stated` — the text literally says this. The broader safety conclusion ("lactic acid is safe in cosmetics") is NOT stated; do not infer it. Use `regulatory_inference` only if explicitly supported by the text.

- **Malic acid restricted-use gotcha.** The QRT entry for Malic Acid reads: SQ — "safe for use as pH adjusters; insufficient data to support safety for other uses" (IJT 20(S1):47-55, 2001). The second clause is effectively a `restricted` finding for exfoliant use. A packet for malic acid as an exfoliant active must reflect status `restricted` for that use case; a packet for malic acid as a pH adjuster may show `approved` with conditions limited to that function. Do not flatten to a single `approved` verdict.

- **Citric acid is NOT an AHA for regulatory purposes.** Consumer-facing literature and some review papers call citric acid an AHA. The CIR Expert Panel explicitly distinguishes citric acid (tricarboxylic, assessed in IJT 33(S2):16-46, 2014) from the glycolic/lactic AHA group. The AHA group assessment does NOT cover citric acid. The SCCS AHA position papers do note citric acid as one of the AHAs used in some salon products, but the operative CIR assessment is the 2014 citric acid group report, not the AHA group report. If a claim that "citric acid shares AHA sun-sensitivity concerns" appears in a source, classify it as `class_specific` (discussing the AHA class) and inadmissible for a citric-acid-specific regulatory entry.

- **`conditions` field — copy restriction text verbatim, nothing else.** For SQ-rated AHAs, the conditions text is long. Copy it faithfully from the QRT Detail column or the report conclusion. Do not truncate ("see AHA assessment"), do not add methodology commentary ("CIR assessed together with..."), and do not add the sun-protection warning unless it appears verbatim in the Detail column. Methodology text belongs in `evidence_summary`, not `conditions`.

- **SCCS concentration cap is ingredient-specific within the opinion.** The SCCNFP/0370/00 opinion states different caps for glycolic acid (≤4%, pH ≥ 3.8) and lactic acid (≤2.5%, pH ≥ 5.0). These are ingredient-specific limits within a class-level opinion. Classify: source `source_specificity: document_specific` (the opinion covers the AHA class), claim `support_specificity: ingredient_specific` (the limit is stated for lactic acid by name). This is the correct combination, not `class_specific` on the claim.

## Known class edge cases

- **LACTIC ACID — dual function and inter-jurisdictional conflict.** Lactic acid is simultaneously an AHA exfoliant (when used at ≥2–10% in pH-active form) and a humectant/skin conditioner (at low concentrations or as sodium lactate). The CIR AHA group assessment (IJT 36(Suppl 2):14-58, 2017) covers its exfoliant use with the SQ conditions (≤10%, pH ≥ 3.5). The SCCNFP takes a stricter precautionary position (≤2.5%, pH ≥ 5.0). A packet must note both positions and the conflict. Do not resolve the conflict in the packet; surface it as a known concern.

- **GLYCOLIC ACID — most studied AHA.** Nearly all of the AHA safety evidence base uses glycolic acid as the model compound; studies may then extrapolate to lactic acid. When classifying support: a glycolic acid study that explicitly includes a lactic acid arm → `ingredient_specific` for lactic acid. A glycolic acid study cited to establish AHA class safety → `class_specific` for a lactic acid claim.

- **MALIC ACID — exfoliant use not cleared.** The CIR explicitly said "insufficient data to support safety for other uses" beyond pH adjustment. A product using malic acid as a marketed exfoliant active carries an uncleared safety finding for that use. Surface as a hard block, not a soft concern.

- **SODIUM LACTATE vs. LACTIC ACID.** Sodium lactate (CAS 72-17-3) is the sodium salt of lactic acid. It has separate CIR coverage (included in the AHA group assessment IJT 17(S1):1-241, 1998 / IJT 36(Suppl 2):14-58, 2017 as a "common salt"). Do not conflate the QRT entries; each salt has its own named row in the ester-section rows of the 2024 QRT. Research lactic acid and sodium lactate as separate ingredients with separate packets.

## Class-specific glossary

- **AHA (alpha-hydroxy acid):** Carboxylic acids with a hydroxyl group on the alpha carbon (adjacent to the -COOH). The primary cosmetic AHAs are glycolic acid (C2 backbone) and lactic acid (C3 backbone). Citric acid has an alpha-hydroxy group but is excluded from the CIR AHA group by explicit panel decision.
- **Free acid vs. salt vs. ester:** The CIR AHA group assessment covers the free acids, their "common salts" (sodium, ammonium, calcium), and "simple esters" (isopropyl, cetyl, lauryl lactate, etc.) as a unit. The regulatory verdict (SQ, ≤10%, pH ≥ 3.5) applies to all. Distinguish which form is on the label — sodium lactate behaves differently in formulation than free lactic acid.
- **pH-active fraction:** AHA exfoliant activity depends on the concentration of undissociated (free) acid, which is pH-dependent. At pH 3.5, ~50% of lactic acid is undissociated. At pH 5.0, only ~5% is undissociated. This is why the SCCS pH ≥ 5.0 limit effectively neutralises the exfoliant activity — it is a biologically conservative constraint, not just a formulation note.
- **SQ (CIR Finding = Safe Qualified):** Safe under specified conditions. For AHAs, the conditions are multi-part (concentration cap, pH floor, sun-sensitivity labelling). All conditions must be met simultaneously; the ingredient is not simply "approved." Map to `status: "approved"` in the packet with the full conditions text in `conditions`.
- **Precautionary principle (SCCS):** The SCCNFP/0370/00 and 0799/04 position papers are explicitly stated to be adopted on the precautionary principle due to insufficient data at the time. This means the limits are conservative upper bounds, not established safety thresholds from dose-response studies. Note this framing when surfacing the SCCS position.
- **Salon / professional use vs. consumer use (CIR AHA):** The CIR creates two concentration tiers: consumer leave-on (≤10%, pH ≥ 3.5) and salon professional brief-contact rinse-off (≤30%, pH ≥ 3.0). Only the consumer tier is relevant for TheDose retail product assessments. Do not use the salon-tier limit as the threshold in a consumer product packet.

## Example packet skeleton

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "LACTIC ACID",
    "cas_number": "50-21-5",
    "common_names": ["L-Lactic acid", "2-Hydroxypropanoic acid", "Alpha-hydroxypropionic acid"],
    "chemical_formula": "C3H6O3",
    "ingredient_class": "active"
  },
  "coverage_scope": ["cir", "sccs", "pubmed"],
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
      "id": "src-cir-qrt-cetyl-lactate",
      "source_type": "cir_report",
      "title": "CIR QRT (October 2024) — Cetyl Lactate row encoding AHA group assessment conclusion for Glycolic and Lactic Acid: Finding=SQ, Citation=JACT 1(2):97-107, 1982; IJT 17(S1):1-241, 1998; IJT 36(Suppl 2):14-58, 2017",
      "url": "https://www.cir-safety.org/sites/default/files/QRT-Update-100824_0.pdf",
      "publication_date": "2024-10-01",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "peer_reviewed",
      "retrieval_method": "pdf_text",
      "verification_method": "pdf_text",
      "source_specificity": "ingredient_specific"
    },
    {
      "id": "src-sccnfp-0799-04",
      "source_type": "sccs_opinion",
      "title": "SCCNFP Updated Position Paper Concerning Consumer Safety of Alpha-Hydroxy Acids (SCCNFP/0799/04, 25 May 2004)",
      "url": "https://ec.europa.eu/health/ph_risk/committees/sccp/documents/out284_en.pdf",
      "publication_date": "2004-05-25",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "regulatory",
      "retrieval_method": "pdf_text",
      "verification_method": "pdf_text",
      "source_specificity": "document_specific"
    },
    {
      "id": "src-pubmed-1",
      "source_type": "pubmed_study",
      "title": "<Study naming lactic acid specifically>",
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
      "max_concentration": 10.0,
      "conditions": "safe for use in cosmetic products at concentrations less than or equal to 10%, at final formulation pH greater than or equal to 3.5, when formulated to avoid increasing sun sensitivity or when directions for use include the daily use of sun protection. Safe for use in salon products at concentrations less than or equal to 30%, at final formulation pH greater than or equal to 3.0, in products designed for brief, discontinuous use followed by thorough rinsing from the skin, when applied by trained professionals, and when application is accompanied by directions for the daily use of sun protection.",
      "assessment_date": "2017-01-01",
      "source_id": "src-cir-qrt-cetyl-lactate",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Based on the available information included in this report, the CIR Expert Panel concludes that Glycolic and Lactic Acid, their common salts and their simple esters, are safe for use in cosmetic products at concentrations less than or equal to 10%, at final formulation pH greater than or equal to 3.5...",
        "page_reference": "QRT-Update-100824_0.pdf, Cetyl Lactate row",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    },
    {
      "jurisdiction": "sccs",
      "status": "approved",
      "max_concentration": 2.5,
      "conditions": "lactic acid up to a maximum level of 2.5% and a pH >= 5; avoid contact with eyes; avoid or afford protection from UV whilst using products containing AHA",
      "assessment_date": "2004-05-25",
      "source_id": "src-sccnfp-0799-04",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "The SCCNFP maintains its previous opinion (SCCNFP/0370/00, 28 June 2000) because of the inadequate nature of the data submitted for evaluation. [Prior opinion stated:] lactic acid up to a maximum level of 2.5 % and a pH >= 5.0",
        "page_reference": "SCCNFP/0799/04, Section 5 (Conclusion) and Section 2 (Previous position)",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["<PMID1>", "<PMID2>"],
    "evidence_summary": "<1-3 sentences: what lactic acid is, its AHA exfoliant function, CIR SQ verdict, SCCS stricter limit, UV sensitivity note>",
    "evidence_quality": "moderate",
    "known_concerns": [
      "Increases skin UV sensitivity — both CIR and SCCS require sun-protection labelling for leave-on AHA products",
      "SCCS precautionary limit (2.5%, pH >= 5.0) is substantially more conservative than CIR consumer limit (10%, pH >= 3.5); inter-jurisdictional conflict is unresolved",
      "Stinging and irritation at concentrations >8% and low pH, especially in sensitive skin (per CIR AHA assessment)"
    ],
    "known_benefits": [
      "Keratolytic exfoliant — reduces corneocyte cohesion via intercellular ionic bond disruption",
      "Humectant at lower concentrations (sodium lactate form) — naturally present in NMF",
      "CIR Expert Panel found safe as used (IJT 36(Suppl 2):14-58, 2017) at <=10%, pH >= 3.5 with sun-protection labelling"
    ]
  }
}
```
