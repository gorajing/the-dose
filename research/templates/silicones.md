---
class: silicones
canonical_class_label: Silicones
inci_class_examples: [DIMETHICONE, CYCLOPENTASILOXANE, CYCLOMETHICONE, CYCLOHEXASILOXANE, DIMETHICONE CROSSPOLYMER, DIMETHICONOL, PHENYL TRIMETHICONE, TRIMETHYLSILOXYSILICATE]
typical_ingredient_class_field: emollient
covers_approximate_pct_of_corpus: 6%
---

## Class definition + boundaries

Silicones are synthetic polymers based on a silicon-oxygen (Si-O) backbone — the polysiloxane chain — with organic side-groups (typically methyl) attached to silicon. In cosmetic formulations they subdivide into two broad structural families: **linear/branched silicones** (dimethicones, dimethiconols, phenyl trimethicones, and their PEG-modified or crosslinked variants) and **cyclic volatile methyl siloxanes** (cVMS: cyclotetrasiloxane D4, cyclopentasiloxane D5, cyclohexasiloxane D6, cyclomethicone, cycloheptasiloxane). The `ingredient_class` field for the vast majority is `emollient`. Silicones function as emollients, skin conditioning agents, film formers, slip agents, anti-foaming agents, and texture modifiers. The Si-O backbone is chemically inert; silicones do not react with skin components and exhibit minimal dermal penetration.

Definitely IN: all INCI entries ending in "-icone" or "-icone Crosspolymer", all cyclomethicone and cyclo*siloxane entries, dimethiconol, trimethylsiloxysilicate. Definitely OUT: silica (SiO₂ mineral — not a polysiloxane), organosilane coupling agents (industrial chemistry, not cosmetic silicones), silicates and silicic acid (mineral-origin inorganic salts). Genuinely ambiguous: silsesquioxane resins (e.g., POLYMETHYLSILSESQUIOXANE) have a different Si:O ratio but are assessed in the same CIR silicone group — treat as silicone for research purposes. PEG-modified dimethicones (e.g., DIMETHICONE PEG-10 PHOSPHATE) are still silicones but have an additional surfactant character; classify as emollient unless the primary function is clearly emulsification.

Common misclassification: DIMETHICONE COPOLYOL is the older INCI name for PEG-modified dimethicone; some databases still use it. Map to the current INCI ("DIMETHICONE/PEG-XXX" variant) and classify as emollient. Do not confuse CYCLOMETHICONE (a blend of D4/D5/D6 cyclic siloxanes, now largely phased out of formulations) with any single cyclic siloxane INCI entry.

## Common source targets

#### CIR

- **URL pattern:** `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf`
- **What to expect:** Silicones are a very heavily assessed class. Nearly all have Finding=S, no Detail column entry. The principal group assessment for cyclic siloxanes is IJT 30(S3):149-227, 2011, covering cyclomethicone, cyclotetrasiloxane (D4), cyclopentasiloxane (D5), cyclohexasiloxane (D6), and cycloheptasiloxane. Linear dimethicones share a different group assessment: IJT 22(S2):11-35, 2003. Crosspolymer and PEG-dimethicone variants share yet another: IJT 33(S2):65-115, 2014.
- **Typical page range in QRT:** "C" section (~pages 28-30) for cyclo-variants; "D" section (~pages 38-42) for dimethicones and their derivatives.
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` — the QRT row names the specific INCI. The underlying IJT group assessment covers the broader class; if cited directly it is `document_specific` and yields a `class_specific` claim.
- **Group assessment note:** All cyclic siloxanes (D4, D5, D6, D7, cyclomethicone) share the same QRT Citation: IJT 30(S3):149-227, 2011. This is an ingredient-by-name QRT row for each, so each QRT row remains `ingredient_specific`. The IJT article itself, if fetched directly, is `document_specific`.

#### CosIng

- **Annex-listed?** YES — for D4 and D5 (and D6) specifically, due to EU restriction. D4 appears in Annex II (prohibited substances) for rinse-off products above 0.1%. D5 and D6 are subject to Article 14(1)(a) restriction extended by Commission Regulation 2024. The restriction applies at ≥0.1% w/w.
- **Retrieval:** CosIng ingredient-specific detail pages are JS-rendered SPAs and **cannot be directly verified by WebFetch**. For D5 specifically, the restriction derives from REACH and EU Cosmetics Regulation amendments — the source of truth for regulatory status is the SCCS opinion and Commission Regulation text, not the CosIng detail page.
- **Practical rule:** Drop `cosing` from coverage_scope for general-inventory silicones. For D4/D5/D6 where an EU restriction is the central concern, add `sccs` instead — that is the directly verifiable regulatory source.

#### SCCS

- **Likely to have an opinion?** YES for cyclic volatile methyl siloxanes (D4, D5, D6). **NO for linear silicones** (dimethicone, dimethiconol, phenyl trimethicone) in normal cosmetic use.
- **D5 opinion:** SCCS/1241/10 — originally adopted 2010. The committee assessed D5 (decamethylcyclopentasiloxane) and concluded it is safe in cosmetics except: body lotion, hair styling products, and products giving rise to inhalation exposure (aerosols, pressurized sprays, powders). Purity requirement: ≥99% D5 (due to D4 impurity concern). This opinion preceded the EU restriction but informed it.
- **Search path:** `https://health.ec.europa.eu/publications/` → search "SCCS cyclopentasiloxane" or "SCCS cyclosiloxane". The opinion PDF is directly fetchable and should return readable text. Source type: `sccs_opinion`, authority_level: `regulatory`.
- **Restriction lineage:** REACH restriction → EU Commission Regulation (EU) 2018/35 (rinse-off, effective 2020-01-31 for D4/D5 ≥0.1%); extended restriction adopted 2024 for leave-on products effective 2026-06-06.

#### PubMed

- **Typical yield:** 3-8 studies per ingredient for D5/D4/D6 (high attention class). 1-3 for obscure linear derivatives.
- **Useful search terms:** `"cyclopentasiloxane" safety skin`, `"D5" siloxane dermal exposure`, `"cyclic siloxane" toxicology cosmetics`, `"decamethylcyclopentasiloxane" exposure`
- **Known high-value PMIDs for this class:**
  - PMID 22247236 — Johnson W Jr et al. (2011), IJT 30(S3):149-227 — the CIR group assessment itself, covers D4/D5/D6/D7/cyclomethicone, ingredient-specific safety conclusions for each (ingredient_specific for D5)
  - PMID 27845160 — "Final version of the opinion on decamethylcyclopentasiloxane (D5) in cosmetic products" (SCCS), Regul Toxicol Pharmacol 83:117-118, 2017 — note metadata only, no abstract
  - PMID 18443842 — Horii Y, Kannan K (2008) — environmental survey of D5 in personal-care products (class-level environmental concern, not safety assessment per se)
- **Classification discipline:** The CIR group assessment (IJT 30(S3)) is a peer-reviewed article whose primary subject IS cyclopentasiloxane (among others with named sections) — treat as `ingredient_specific` for D5 if the article has a section specifically on D5. Environmental persistence papers that discuss D5 as one of several cVMS compounds → `class_specific`.

## Typical regulatory verdict patterns

- CIR: approved (Finding=S, no conditions) — ~95% of class. Linear dimethicones are uniformly S. Cyclic siloxanes are S in the QRT under the 2011 group assessment.
- CIR: approved with conditions (Finding=SQ) — rare; primarily crosspolymer and emulsified variants where "non-irritating when formulated" is stated.
- SCCS: opinion exists — ~10% of class (essentially only D4, D5, D6). These opinions are driven by environmental-persistence concern, not dermal toxicity.
- EU Restriction: D4 and D5 are effectively **restricted** for commercial formulation purposes as of 2020 (rinse-off) and 2026 (leave-on) at ≥0.1%. This is a hard regulatory signal. In TheDose terms: a D5 entry carries `jurisdiction: "cir"` → `status: "approved"` (CIR finding is S) AND requires a separate `jurisdiction: "sccs"` or `jurisdiction: "eu_reach"` entry reflecting the restriction. These are not contradictory — CIR and EU REACH address different dimensions (ingredient safety vs. environmental persistence).
- Known conflicts between jurisdictions: This is the central class-specific conflict. CIR says safe; EU restricts on environmental grounds (persistence, bioaccumulation in aquatic organisms), not human safety grounds. The SCCS itself concluded D5 is safe for human dermal use — the restriction is environmental, not toxicological.

## Class-specific admissibility gotchas

- **CIR "safe" vs. EU restriction — not a contradiction, but document both.** The CIR 2011 group assessment found cyclic siloxanes safe in current cosmetic practice. The EU restriction under REACH (2018/35 for rinse-off; extended 2024) is based on environmental persistence/bioaccumulation (PBT/vPvB criteria), not human toxicity. When building a packet for D5, both claims are simultaneously true and both are admissible — if sourced correctly. The CIR QRT row → `jurisdiction: "cir"`, `status: "approved"`, `support_origin: "directly_stated"`, `support_specificity: "ingredient_specific"`. The SCCS opinion or REACH restriction → `jurisdiction: "sccs"`, `status: "restricted"`, same support fields. Do NOT flatten these into one verdict.

- **Environmental-persistence claims.** Bioaccumulation and persistence data for D5 are well-documented in environmental literature (Horii & Kannan 2008 etc.). These belong in `known_concerns` but do NOT constitute a regulatory claim in the TheDose model — they inform confidence, not verdict. Only SCCS or REACH-cited restriction text yields an admissible `regulatory_entry`. Do not use an environmental persistence paper as the source for a `status: "restricted"` entry.

- **Group assessment QRT row specificity.** The QRT row for CYCLOPENTASILOXANE listing "IJT 30(S3):149-227, 2011" is `ingredient_specific` because the QRT row names cyclopentasiloxane explicitly. The underlying IJT article covers five cyclic siloxanes (D4, D5, D6, D7, cyclomethicone). If you fetch the IJT article directly and cite it for D5 without reading the D5-specific section, classify as `document_specific` + `class_specific` → inadmissible for regulatory status.

- **CYCLOMETHICONE — blend vs. single ingredient.** Cyclomethicone is a commercial blend of D4, D5, and D6. It has a QRT entry (Finding=S, same 2011 citation). If the product ingredient list says "CYCLOMETHICONE", the TheDose packet should be for CYCLOMETHICONE, not D5. Do not conflate the blend with its components.

- **D4 impurity in D5.** The SCCS flagged that commercial D5 may contain trace D4 (cyclotetrasiloxane), which is classified as toxic to reproduction (CMR cat. 2). This is a byproduct/impurity concern, not a D5 safety finding per se. Populate `byproducts` if you can cite a specific threshold from SCCS text; otherwise flag in `known_concerns` only.

- **`conditions` field discipline.** For S-rated silicones the Detail column is blank. Leave `conditions: null`. SCCS-restricted ingredients (D5 with inhalation/product-type conditions) should carry the restriction text verbatim from the SCCS opinion in `conditions`. Do not populate conditions with commentary about environmental persistence.

## Known class edge cases

- **CYCLOPENTASILOXANE (D5) — dual jurisdiction.** CIR: S (approved). SCCS/EU: restricted for rinse-off ≥0.1% (since 2020) and leave-on ≥0.1% (from 2026). Coverage scope should include both `cir` and `sccs`. This is the canonical dual-jurisdiction silicone case. The evidence_summary must explain the regulatory split or users will be confused.

- **CYCLOMETHICONE — phasing out.** Many formulators have replaced cyclomethicone with single-component D5 or D6. Historical packets citing cyclomethicone may predate the cVMS restriction. If a product ingredient list still shows CYCLOMETHICONE, note that D4 and D5 restrictions apply to the blend's components.

- **DIMETHICONE — polymer grade ambiguity.** CAS 9006-65-9 covers a family of polydimethylsiloxanes of varying molecular weight. The CIR assessment (IJT 22(S2):11-35, 2003) covers "dimethicone" as a class. Individual viscosity grades (dimethicone 5 cSt, 350 cSt, 1000 cSt) are all subsumed. The QRT row uses the INCI "DIMETHICONE" without viscosity qualifier — acceptable as-is.

- **TRIMETHYLSILOXYSILICATE — film former, not emollient.** This silicone resin functions primarily as a film former and fixative rather than emollient. Classify `ingredient_class: "active"` if the product context is sunscreen or long-wear makeup; otherwise `emollient` for general skin conditioning.

## Class-specific glossary

- **D4 / D5 / D6.** Shorthand for cyclotetrasiloxane (4 Si atoms), cyclopentasiloxane (5 Si atoms), cyclohexasiloxane (6 Si atoms). "D" = difunctional siloxane unit.
- **cVMS.** Cyclic volatile methyl siloxanes — the D4/D5/D6 family. Volatile at room temperature, used as evaporating carriers in hair and skin products. The volatility is why they reach aquatic environments when rinsed off.
- **PBT/vPvB.** Persistent, Bioaccumulative and Toxic / very Persistent, very Bioaccumulative — the REACH hazard criteria driving the EU restriction on D4/D5. Applies to environmental fate, not to dermal safety.
- **PDMS.** Polydimethylsiloxane — the chemical backbone name for dimethicone. Used interchangeably with "dimethicone" in scientific literature.
- **Cyclomethicone.** A commercial blend name, not a single INCI. Previously listed as an INCI for the D4/D5/D6 blend. Now generally formulated around because of the D4/D5 restriction.
- **Finding=S (CIR).** Maps to `status: "approved"`, `conditions: null`. Do not write anything in conditions when the Detail column is blank.
- **SCCS restricted.** Maps to `status: "restricted"`, conditions populated with the specific product-category or concentration restriction text from the SCCS opinion or Commission Regulation.

## Example packet skeleton

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "CYCLOPENTASILOXANE",
    "cas_number": "541-02-6",
    "common_names": ["D5", "Decamethylcyclopentasiloxane", "Pentacyclomethicone"],
    "chemical_formula": "C10H30O5Si5",
    "ingredient_class": "emollient"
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
      "id": "src-cir-qrt",
      "source_type": "cir_report",
      "title": "CIR Quick Reference Table (12/2017, revised 07/2018) — Cyclopentasiloxane row: Finding=S, Citation=IJT 30(S3):149-227, 2011",
      "url": "https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf",
      "publication_date": "2018-07-01",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "peer_reviewed",
      "retrieval_method": "pdf_text",
      "verification_method": "pdf_text",
      "source_specificity": "ingredient_specific"
    },
    {
      "id": "src-sccs-1241",
      "source_type": "sccs_opinion",
      "title": "SCCS/1241/10 — Opinion on Decamethylcyclopentasiloxane (D5) in cosmetic products",
      "url": "https://ec.europa.eu/health/scientific_committees/consumer_safety/docs/sccs_o_029.pdf",
      "publication_date": "2010-06-22",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "regulatory",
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
      "conditions": null,
      "assessment_date": "2011-01-01",
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Cyclopentasiloxane | S | [no detail column entry] | IJT 30(S3):149-227, 2011",
        "page_reference": "QRT-122017revised072018.pdf, p. <N>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    },
    {
      "jurisdiction": "sccs",
      "status": "restricted",
      "max_concentration": null,
      "conditions": "<verbatim restriction text from SCCS/1241/10 conclusion>",
      "assessment_date": "2010-06-22",
      "source_id": "src-sccs-1241",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "<verbatim conclusion paragraph from opinion>",
        "page_reference": "SCCS/1241/10, p. <N>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [
    {
      "name": "Cyclotetrasiloxane (D4)",
      "cas_number": "556-67-2",
      "concern": "Classified as toxic to reproduction (CMR cat. 2) in EU; present as trace impurity in commercial D5; SCCS required D5 purity ≥99%",
      "source_id": "src-sccs-1241",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific"
    }
  ],
  "evidence": {
    "pubmed_pmids": ["22247236", "27845160"],
    "evidence_summary": "<1-3 sentence summary>",
    "evidence_quality": "moderate",
    "known_concerns": [
      "Environmental persistence and bioaccumulation in aquatic organisms (PBT/vPvB criteria under REACH) — primary driver of EU restriction, not human toxicity",
      "Trace D4 (cyclotetrasiloxane) impurity in commercial D5; D4 classified as CMR cat. 2 (reproductive toxin) in EU; SCCS required ≥99% purity",
      "EU REACH restriction effective 2020-01-31 for rinse-off cosmetics ≥0.1%; extended restriction for leave-on products effective 2026-06-06"
    ],
    "known_benefits": [
      "Lightweight volatile emollient with excellent slip and spread; evaporates without leaving residue",
      "CIR Expert Panel found safe as used in cosmetics (IJT 30(S3):149-227, 2011)",
      "Minimal dermal penetration; not systemically absorbed at meaningful levels through intact skin"
    ]
  }
}
```
