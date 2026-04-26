---
class: preservatives
canonical_class_label: Cosmetic Preservatives
inci_class_examples: [PHENOXYETHANOL, METHYLPARABEN, ETHYLPARABEN, PROPYLPARABEN, CHLORPHENESIN, SODIUM BENZOATE, ETHYLHEXYLGLYCERIN, CAPRYLYL GLYCOL, 1,2-HEXANEDIOL, PENTYLENE GLYCOL, POTASSIUM SORBATE, BENZYL ALCOHOL]
typical_ingredient_class_field: preservative
covers_approximate_pct_of_corpus: 12%
---

## 2. Class definition + boundaries

Cosmetic preservatives are ingredients added primarily to prevent microbial growth (bacteria, yeasts, molds) in cosmetic formulations. They are defined functionally, not chemically: the class spans aromatic ethers (phenoxyethanol), esters of para-hydroxybenzoic acid (parabens), chlorinated phenol derivatives (chlorphenesin), benzoate salts (sodium benzoate, potassium sorbate), aliphatic diols (1,2-hexanediol, caprylyl glycol, pentylene glycol), and glyceryl ether boosters (ethylhexylglycerin). `ingredient_class` = `preservative` for all of these.

**In:** Any ingredient whose primary marketed function is antimicrobial preservation or preservative boosting. This includes "booster" or "enhancer" ingredients like ethylhexylglycerin and caprylyl glycol even when they contribute humectancy, because their regulatory purpose is antimicrobial.

**Out:** Antioxidants such as tocopherol and ascorbic acid palmitate prevent oxidative rancidity but not microbial growth — these are `active` or their own antioxidant class, not `preservative`. pH-lowering ingredients (citric acid at formulation-level concentrations) are `active` or `organic_acid`, not `preservative`, even if low pH incidentally inhibits microbial growth.

**Ambiguous:** Short-chain polyols (butylene glycol, propylene glycol) have preservative-boosting activity at higher concentrations but are primarily classified as `humectant` in cosmetic practice and in CIR assessments. Classify them as `humectant` unless the ingredient appears in a formulation explicitly as a preservative booster with no humectant rationale. 1,2-hexanediol and caprylyl glycol are classified `preservative` because their CIR assessments explicitly discuss antimicrobial activity as their primary cosmetic use.

A single formulation ingredient can serve as both preservative and humectant. When the primary function is ambiguous, check: (1) does the CIR assessment title reference it as a preservative or antimicrobial? (2) does the supplier data sheet list antimicrobial activity first? If yes to either, classify `preservative`.

---

## 3. Common source targets

### CIR

- **URL pattern:** Use the most recent verifiable QRT version. Canonical registry: `docs/ops/cir_qrt_versions.md`. Default fallback: `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf`. Newer versions (Sept 2022, Oct 2024, Dec 2025) carry more rows — prefer those when they fetch cleanly.
- **What to expect:** Most preservatives in regular use appear in the QRT. The QRT row names the specific ingredient, so it is always `ingredient_specific`. The Citation column will reference a JACT or IJT assessment; the assessment may be ingredient-specific (single ingredient) or group-level (multiple class members in one report).
- **Paraben subgroup:** Parabens (methyl-, ethyl-, propyl-, butyl-, isobutyl-) are assessed both individually and as a group. The individual QRT rows are `ingredient_specific`. The underlying group assessment (IJT 27(5):1-82, 2008 for the full paraben re-review; JACT 3(5):147-209, 1984 for the original) is `class_specific` when used as a standalone citation. Prefer citing the QRT row (ingredient_specific) over the group assessment PDF directly.
- **Split CIR findings (SQ rows):** Preservatives restricted by CIR are rare but exist. PROPYLPARABEN and BUTYLPARABEN carry SQ findings with pediatric-use conditions. METHYLPARABEN has an SQ finding linked to the paraben group re-review. When a QRT row is SQ, the Detail column text goes into `conditions`; `max_concentration` is set if a numeric limit appears in the Detail or the cited assessment.
- **Typical page range in QRT:** Preservatives span the full alphabet. BENZYL ALCOHOL ≈ p.14; CAPRYLYL GLYCOL ≈ p.21; CHLORPHENESIN ≈ p.26; ETHYLHEXYLGLYCERIN ≈ p.50; 1,2-HEXANEDIOL ≈ p.1 (numeric sort before A); METHYLPARABEN ≈ p.84; PHENOXYETHANOL ≈ p.100; SODIUM BENZOATE ≈ p.118.
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` (the QRT row names the ingredient)

### CosIng (Annex V — preservatives)

- **Annex-listed?** Yes for parabens, phenoxyethanol, chlorphenesin, benzyl alcohol, sodium benzoate, potassium sorbate, and most traditional preservatives. NOT listed for diol boosters (ethylhexylglycerin, caprylyl glycol, 1,2-hexanediol, pentylene glycol) — these are general inventory ingredients.
- **Retrieval reality:** CosIng ingredient-specific `/details/` URLs are JS-rendered SPAs. WebFetch returns loader boilerplate, not data. **Do NOT include `cosing` in coverage_scope for any ingredient where you cannot directly verify Annex V text.**
- **If Annex-listed:** Worth attempting `https://ec.europa.eu/growth/tools-databases/cosing/` search paths. If the Annex PDF is accessible, include it. If not, drop `cosing` from scope and let the readiness gate fail honestly.
- **Concentration caps:** EU Annex V lists preservatives with maximum concentrations and product-type conditions. For parabens: methylparaben ≤ 0.4% (as acid) in individual-paraben products; for paraben mixtures, sum of concentrations capped at 0.8%. Phenoxyethanol ≤ 1.0% (confirmed by SCCS/1575/16). These cap values come from Annex V directly — only include them if directly verified.

### SCCS

- **Likely to have an opinion?** Yes for traditional preservatives (parabens, phenoxyethanol, benzyl alcohol) and for any ingredient subject to EU concern or reformulation pressure. Unlikely for newer diol boosters (ethylhexylglycerin, caprylyl glycol, 1,2-hexanediol) unless they were referred for safety assessment.
- **SCCS opinion format:** SCCS/XXXX/YY naming pattern. Search `https://health.ec.europa.eu/publications/` for `SCCS opinion <INCI name>`.
- **Paraben-specific opinions:**
  - Methylparaben: SCCS/1514/13 (revised opinion on parabens, 2013-12-10). The opinion covers multiple parabens but has an ingredient-specific section on methylparaben.
  - Phenoxyethanol: SCCS/1575/16 (2016-10-06). Ingredient-specific.
  - Propylparaben: SCCS/1514/13 section on propylparaben. SQ with pediatric restriction.
- **`verification_method`:** `pdf_text` if you fetched the PDF, `web_text` if HTML version was accessible, `manual_read` if neither worked but content is known.
- **`source_specificity`:** `ingredient_specific` when the opinion title or the opinion's specific sections address only this ingredient. For group opinions (SCCS/1514/13 covers all five short-chain parabens), classify the source as `ingredient_specific` if the opinion has a dedicated section for the specific ingredient; classify as `class_specific` if the opinion only discusses the paraben group without a named section on the specific member.

### PubMed

- **Typical yield:** 5–20 safety-relevant studies per traditional preservative; 2–5 for newer boosters.
- **Useful search terms:** `"<INCI name>" AND (safety OR toxicology OR cosmetic OR preservative)` — be specific. For parabens: `methylparaben safety cosmetic` and `paraben endocrine disruptor` (the controversy papers). For phenoxyethanol: `phenoxyethanol preservative safety`.
- **Known high-value PMIDs for paraben class:**
  - 34921565 (Broniowska 2021, methylparaben patch test)
  - 31588615 (Dreno 2019, phenoxyethanol systematic review — class context)
  - 15208741 (Darbre 2004, parabens and breast tissue — controversy origin paper)
  - 23867215 (Boberg 2010, SCCS paraben review context)
  - 25857369 (Nohynek 2015, paraben endocrine effects review, systematic)
- **Endocrine disruption controversy:** Parabens generate significant consumer press concern about estrogenicity. PubMed yields many studies on this. The scientific consensus (CIR 2008 re-review, SCCS/1514/13) is that methylparaben and ethylparaben have negligible estrogenic activity at cosmetic-use concentrations, while longer-chain parabens (propyl, butyl) have slightly higher (but still low) estrogenic potency. Document the controversy in `known_concerns` but do not allow it to inflate regulatory status — the regulatory entries reflect what regulators concluded, not what advocacy groups claim.

---

## 4. Typical regulatory verdict patterns

```
Traditional preservatives (parabens, phenoxyethanol, chlorphenesin, benzyl alcohol):
- CIR: approved (Finding=S)  — ~60% of traditional preservatives
- CIR: approved with conditions (Finding=SQ) — ~25%, usually concentration caps or pediatric exclusions
- SCCS: opinion exists for most traditional preservatives; often with max concentration
- CosIng Annex V listed: ~80% of traditional preservatives; drops scope if unverifiable

Preservative boosters (ethylhexylglycerin, caprylyl glycol, 1,2-hexanediol, pentylene glycol):
- CIR: approved (Finding=S) — ~95% of boosters
- SCCS: opinion typically absent — boosters are not EU Annex V listed
- CosIng: not Annex-listed — drop cosing from scope entirely for boosters

Known jurisdiction conflicts:
- Propylparaben: CIR S (plain safe) vs SCCS SQ (restricted for children <3 and recommendations to avoid in lotions/creams for infant/toddler diaper area). Flag this conflict explicitly if both are verified.
- Butylparaben: similar pattern — CIR S, but SCCS has restrictions.
- The conflict arises because CIR and SCCS use different risk assessment frameworks (US industry self-regulatory vs EU precautionary principle).
```

---

## 5. Class-specific admissibility gotchas

**Paraben group assessment vs. individual ingredient row.** CIR reviewed parabens both individually (original JACT 1984 assessments) and as a group (IJT 27(5):1-82, 2008 re-review). The QRT row for methylparaben cites the 2008 group re-review. The QRT row itself is `ingredient_specific` because it names METHYLPARABEN. If you additionally cite the group assessment PDF directly (not through the QRT row), that citation is `class_specific` — admissible only for `class_specific` claims, not for the ingredient-specific regulatory entry.

**SCCS group opinions with ingredient-specific sections.** SCCS/1514/13 is titled "Revised opinion on parabens" and covers five parabens. If the opinion has a dedicated section naming methylparaben specifically (it does, with its own NOAEL and safety margin calculations), the source is `ingredient_specific`. If you can only verify that the opinion covers "parabens" in general without reading the ingredient-specific section, classify as `class_specific`. Do not claim `ingredient_specific` unless you read the section naming the ingredient.

**Conditions field discipline.** `conditions` is for restriction rules only — e.g., "maximum 0.4% as acid; not to be used in products for children under 3 years intended to be applied on the nappy/diaper area." Do NOT put methodology text ("NOAEL derived from rat study at...") or commentary ("consumer concern about estrogenicity") in `conditions`. The conditions field drives the readiness gate and product-level scoring; non-restriction text in it is a data integrity violation.

**SQ vs. S for parabens: the CIR split finding.** The 2008 CIR paraben re-review concluded:
- Methylparaben: S (safe as used in cosmetics)
- Ethylparaben: S
- Propylparaben: S (but with a separate advisory discussion on long-chain parabens in products used on infant diaper areas — expressed as a "note" not a formal SQ condition in the QRT)
- Butylparaben: S in QRT, but re-reviewed with a more cautious framing

Cross-check the QRT row carefully. If the QRT row says `S` and the Detail column is blank, the finding is unconditional safe. If the QRT says `SQ`, the Detail column has the qualifying text — that text goes verbatim in `conditions`, and `max_concentration` is set from it. Do not interpret a research note in the PDF as a QRT condition if the QRT Detail column is blank.

**Pediatric-use clauses.** SCCS/1514/13 and EU Annex V include pediatric restrictions for propylparaben and butylparaben (not methylparaben). If you are researching methylparaben specifically: (1) SCCS/1514/13 does NOT restrict methylparaben for pediatric use — document this explicitly in the evidence, as consumer concern often conflates all parabens; (2) if researching propylparaben or butylparaben, the pediatric restriction is a hard condition that must appear in `conditions` and `max_concentration` if specified.

**Endocrine disruption: not a regulatory block for methylparaben.** Both CIR (2008) and SCCS (2013) explicitly evaluated estrogenic activity. For methylparaben specifically, both concluded the estrogenic potency is too low to pose a safety concern at cosmetic-use concentrations. The Darbre 2004 paper (PMID 15208741) reporting parabens in breast tissue is frequently cited in advocacy contexts — include it in PubMed evidence if relevant, but do NOT allow it to affect `support_origin` classification of regulatory entries. Regulatory agencies addressed and discounted the endocrine concern; the regulatory entries reflect those conclusions.

**Contact allergy classification.** Contact allergy reports are `known_concerns`, not regulatory entries. A patch-test study showing methylparaben allergy in 1% of tested patients does not create a regulatory restriction — include it in PubMed evidence and mention in `known_concerns`, but do not create a `restricted` regulatory entry from it.

---

## 6. Known class edge cases

**METHYLPARABEN — split CIR/SCCS paraben-group context**
The packet for methylparaben requires careful disambiguation:
- CIR 2008 re-review (IJT 27(5):1-82, 2008) assessed all five short-chain parabens together. The QRT row for methylparaben maps to this group assessment. The Finding is `S` (not SQ) — methylparaben is unconditionally safe per CIR.
- SCCS/1514/13 (2013) revisited the paraben family. The opinion concluded methylparaben and ethylparaben are safe at the permitted concentrations (up to 0.4% as acid); propylparaben and butylparaben have additional restrictions. Methylparaben specifically does NOT carry the pediatric restriction in SCCS/1514/13 — that restriction applies to propyl and butyl parabens.
- EU Annex V (Regulation (EC) No 1223/2009, Annex V, entry 12 and entry 14 for methylparaben): maximum concentration 0.4% as acid for methylparaben alone; for mixtures of parabens, sum ≤ 0.8%.
- For the TheDose packet: if CosIng is unverifiable (SPA limitation), drop `cosing` from scope. Include `sccs` if SCCS/1514/13 PDF is accessible. Include `cir` always.
- The "paraben controversy" (breast tissue accumulation, estrogenicity) is well-documented in the literature but does not produce a restricted status in either CIR or SCCS for methylparaben.

**PROPYLPARABEN and BUTYLPARABEN — pediatric restriction split**
These two parabens have different regulatory status than methylparaben:
- SCCS/1514/13 restricts propylparaben from products intended for children under 3 in the diaper area.
- CIR QRT does not reflect this restriction (Finding=S, no SQ).
- This is a genuine CIR vs. SCCS conflict — both entries must appear in the packet with their respective statuses.
- Handling: add a CIR regulatory entry (approved, no conditions), add an SCCS regulatory entry (approved with `conditions` = "Not to be used in products intended for application to the nappy/diaper area of children under 3 years"). The conditions field carries the restriction text; the status for SCCS remains `approved` because the ingredient is not banned — it is approved with conditions.

**PHENOXYETHANOL — SCCS cap applies to all product types including rinse-off**
SCCS/1575/16 caps phenoxyethanol at 1.0% for all consumers including children under 3. The 1.0% limit is the same cap as phenoxyethanol's typical maximum-use concentration — it is not a meaningful restriction on well-formulated products, but it should be recorded in `max_concentration = 1.0` and `conditions` should reference SCCS/1575/16.

**CHLORPHENESIN — no EU Annex listing**
Chlorphenesin is NOT listed in EU Cosmetics Regulation Annex V as an approved preservative. It is used in the EU under the general cosmetics safety obligation (not by explicit Annex V listing). This means: (1) do not attempt `cosing` scope for chlorphenesin; (2) the ingredient is EU-legal under general safety provisions, not under Annex V.

**SODIUM BENZOATE — pH-dependent activity, benzoate-benzene concern**
The benzene formation concern (benzoate + vitamin C + UV → trace benzene) is a formulation concern primarily relevant to acidic beverages. In cosmetics this is a documented but low-probability concern — mention in `known_concerns`, do not create a byproduct entry unless a cosmetic-specific study demonstrates measurable benzene formation.

**ETHYLHEXYLGLYCERIN — contact allergen in "hypo-allergenic" products**
Post-market surveillance (Linsen and Goossens, Contact Dermatitis 2016, PMID 26876063) identified ethylhexylglycerin as a sensitizer appearing in products marketed as gentle or fragrance-free. This is a known_concerns item. It does not affect CIR approved status.

---

## 7. Class-specific glossary

- **Paraben** — Ester of para-hydroxybenzoic acid. The common cosmetic parabens are methyl- (C1), ethyl- (C2), propyl- (C3), butyl- (C4), and isobutyl- (C4 branched). Longer-chain parabens have higher antimicrobial potency but also higher estrogenic potency and lower water solubility.
- **Annex V (EU)** — Annex V of EU Cosmetics Regulation (EC) No 1223/2009 is the positive list of preservatives permitted in EU cosmetic products. Being on Annex V is NOT the same as being unrestricted — Annex V entries include maximum concentrations and product-type conditions.
- **SQ (Safe Qualified)** — CIR QRT Finding code meaning "safe with qualifications." The Detail column in the QRT contains the qualifying text. Always read the Detail column for SQ entries; do not assume from context what the qualification is.
- **S (Safe)** — CIR QRT Finding code meaning "safe as used" without conditions. The Detail column is blank for S entries.
- **SCCS/1514/13** — The 2013 SCCS opinion that revised the assessment of parabens. It covers methylparaben, ethylparaben, propylparaben, butylparaben, and isopropylparaben/isobutylparaben. Distinct from the 2010 opinion SCCS/1348/10.
- **Estrogenicity / Endocrine disruption** — Parabens, particularly longer-chain members, have weak estrogenic activity measurable in vitro. The regulatory consensus (CIR 2008, SCCS 2013) is that cosmetic-use concentrations do not produce systemic estrogenic effects. This concern is documented but does not produce restricted status for methylparaben or ethylparaben.
- **Preservative booster** — An ingredient that enhances the efficacy of another preservative (reduces the minimum inhibitory concentration needed) without being a standalone preservative. Ethylhexylglycerin, caprylyl glycol, 1,2-hexanediol, and pentylene glycol are canonical boosters.
- **Broad-spectrum** — Effective against both Gram-positive and Gram-negative bacteria, as well as yeasts and molds. Phenoxyethanol is effective primarily against Gram-negative; parabens cover both. Combination systems achieve broad-spectrum coverage with lower individual-ingredient concentrations.
- **MIC (Minimum Inhibitory Concentration)** — The lowest concentration of a preservative that inhibits visible growth of a microorganism. A lower MIC = more potent preservative. MIC values are in vitro and do not directly map to safe-use concentrations in formulations.
- **Challenge test** — A formulation-level microbial challenge test (e.g., ISO 11930) that verifies preservative efficacy in the finished product. A passing challenge test does not override CIR or SCCS concentration limits.

---

## 8. Example packet skeleton

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "METHYLPARABEN",
    "cas_number": "99-76-3",
    "common_names": ["Methyl parahydroxybenzoate", "Methyl p-hydroxybenzoate", "Nipagin M"],
    "chemical_formula": "C8H8O3",
    "ingredient_class": "preservative"
  },
  "coverage_scope": ["cir", "sccs", "pubmed"],
  "research_metadata": {
    "last_researched_at": "2026-04-16T00:00:00Z",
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
      "title": "CIR Quick Reference Table (12/2017, revised 07/2018) — METHYLPARABEN row: Finding=SQ, Citation=IJT 27(5):1-82, 2008",
      "url": "https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf",
      "publication_date": "2018-07-01",
      "retrieved_at": "2026-04-16T00:00:00Z",
      "authority_level": "peer_reviewed",
      "retrieval_method": "pdf_text",
      "verification_method": "pdf_text",
      "source_specificity": "ingredient_specific"
    },
    {
      "id": "src-sccs-1514",
      "source_type": "sccs_opinion",
      "title": "SCCS/1514/13 — Revised Opinion on Parabens (10 December 2013), methylparaben-specific sections",
      "url": "https://health.ec.europa.eu/publications/revised-opinion-parabens_en",
      "publication_date": "2013-12-10",
      "retrieved_at": "2026-04-16T00:00:00Z",
      "authority_level": "regulatory",
      "retrieval_method": "web_search",
      "verification_method": "pdf_text",
      "source_specificity": "ingredient_specific"
    },
    {
      "id": "src-pubmed-cir-2008",
      "source_type": "pubmed_study",
      "title": "Safety Assessment of Methylparaben, Ethylparaben, Propylparaben, Isopropylparaben, Butylparaben, Isobutylparaben and Benzylparaben as Used in Cosmetics (IJT 27(5):1-82, 2008)",
      "url": "https://pubmed.ncbi.nlm.nih.gov/<PMID>",
      "publication_date": "2008-09-01",
      "retrieved_at": "2026-04-16T00:00:00Z",
      "authority_level": "peer_reviewed",
      "retrieval_method": "web_search",
      "verification_method": "manual_read",
      "source_specificity": "ingredient_specific"
    }
  ],
  "regulatory_entries": [
    {
      "jurisdiction": "cir",
      "status": "approved",
      "max_concentration": 0.4,
      "conditions": "<Detail column text from QRT if SQ, else null>",
      "assessment_date": "2008-09-01",
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "METHYLPARABEN | SQ | <detail text> | IJT 27(5):1-82, 2008",
        "page_reference": "QRT-122017revised072018.pdf, p. 84",
        "extraction_method": "pdf_text",
        "excerpt_hash": "qrtp84methylpar8"
      }
    },
    {
      "jurisdiction": "sccs",
      "status": "approved",
      "max_concentration": 0.4,
      "conditions": "Maximum 0.4% as acid; safe for all age groups including children under 3 years for methylparaben specifically (SCCS/1514/13).",
      "assessment_date": "2013-12-10",
      "source_id": "src-sccs-1514",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "<literal excerpt from SCCS/1514/13 on methylparaben conclusion>",
        "page_reference": "SCCS/1514/13, methylparaben conclusions section",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["<PMID for CIR 2008 group assessment>", "<2-3 additional PMIDs>"],
    "evidence_summary": "<1-3 sentence summary covering regulatory status, controversy context, and key finding>",
    "evidence_quality": "extensive",
    "known_concerns": [
      "Endocrine disruption concern: weak estrogenic activity measurable in vitro; regulatory consensus (CIR 2008, SCCS 2013) is that cosmetic-use concentrations are safe",
      "Darbre 2004 paper reported paraben detection in breast tissue — not evidence of causation; regulatory bodies evaluated and did not find this sufficient to restrict methylparaben",
      "Occasional contact allergy: patch-test prevalence low but documented"
    ],
    "known_benefits": [
      "Broad-spectrum antimicrobial particularly effective against molds and yeasts",
      "Long safety record in cosmetic use; one of the most-studied preservatives",
      "CIR and SCCS both concluded safe at permitted concentrations",
      "Water soluble; compatible with wide pH range"
    ]
  }
}
```
