---
class: botanical_extracts
canonical_class_label: Botanical Extracts (Plant-Derived Whole-Extract Ingredients)
inci_class_examples: [GLYCYRRHIZA GLABRA (LICORICE) ROOT EXTRACT, ROSMARINUS OFFICINALIS (ROSEMARY) LEAF EXTRACT, ALOE BARBADENSIS LEAF EXTRACT, ALOE BARBADENSIS LEAF JUICE, CAMELLIA SINENSIS (GREEN TEA) LEAF EXTRACT, CHAMOMILLA RECUTITA (MATRICARIA) FLOWER EXTRACT, GLYCYRRHIZA URALENSIS ROOT EXTRACT, CENTELLA ASIATICA EXTRACT, GINKGO BILOBA LEAF EXTRACT, CAMELLIA SINENSIS LEAF EXTRACT]
typical_ingredient_class_field: active
covers_approximate_pct_of_corpus: 8-12%
---

## 2. Class definition + boundaries

Botanical extracts are whole-extract preparations of named plant species (or specific plant parts: root, leaf, flower, seed, etc.) used in cosmetic formulations primarily for marketed functional claims (anti-inflammatory, brightening, antioxidant, soothing). They are CHEMICAL MIXTURES — extracts contain dozens to hundreds of compounds, not single defined molecules. The CIR assesses each plant-genus complex as a group, naming the specific INCI preparation (Root Extract vs Leaf Juice vs Flower Powder, etc.) within the same report.

`ingredient_class` = `active` for botanical extracts marketed for functional skin effects. Even when a botanical also serves a humectant or emollient role secondarily, the primary cosmetic-formulation rationale is its bioactive content.

**In:** Whole-plant extract preparations of named species (e.g., "Glycyrrhiza Glabra (Licorice) Root Extract", "Rosmarinus Officinalis (Rosemary) Leaf Extract", "Aloe Barbadensis Leaf Extract"). The CIR assessment scope typically covers multiple preparation forms within one species (Root, Root Extract, Root Powder, Leaf Extract, Leaf Juice, Flower Extract, etc.) — each named in the conclusion list.

**Out:** Isolated chemical constituents extracted from plants (e.g., glycyrrhizin and its salts, carnosic acid, asiaticoside, madecassoside) are NOT covered by the whole-extract assessments — they have their own separate CIR assessments (or none at all). When the INCI is the constituent, not the extract, treat it as its own ingredient. See `dipotassium-glycyrrhizate.json` (constituent salt of glycyrrhizin, distinct 2007 CIR assessment IJT 26(S2):79-112) vs `glycyrrhiza-glabra-root-extract.json` (whole-root extract, 09/08 group assessment) for the canonical example.

**Ambiguous:** Hydrolyzed protein extracts (Hydrolyzed Wheat Protein, Hydrolyzed Collagen) — these are protein-derived but not whole-plant-extract. Treat as their own class. Essential oils (e.g., Lavandula Angustifolia Oil) — typically assessed separately as fragrances; check whether the CIR assessment is a botanical or fragrance scope.

---

## 3. Common source targets

### CIR

- **URL pattern (preferred):** `https://www.cir-safety.org/sites/default/files/QuickReferenceTable_AllConclusionTypes.pdf` (September 2022 QRT — fuller Conclusion column text than the 2017/2018 QRT, which is necessary to capture SQ conditions verbatim). See `docs/ops/cir_qrt_versions.md` for the QRT version preference order.
- **What to expect:** Each whole-extract INCI typically has its own QRT row, named explicitly (e.g., "Aloe Barbadensis Leaf Extract" and "Aloe Barbadensis Leaf Juice" appear as distinct rows on the same page). Citation column references a single Final Report covering the whole genus complex. Finding is usually `S` for non-controversial extracts (Glycyrrhiza, Rosmarinus, Camellia Sinensis) or `SQ` for extracts with a specific safety condition (Aloe = anthraquinone ≤ 50 ppm).
- **Group-vs-individual scope:** CIR's whole-extract reports group multiple preparation forms of one species (Glycyrrhiza Glabra Root + Root Extract + Root Juice + Root Powder + Root Water + Leaf Extract under one 09/08 report). Each preparation is named individually in the conclusion. Use the QRT row's title for `support_excerpt.excerpt_text` — it carries the named preparation form and is directly_stated/ingredient_specific.
- **SQ verdicts in this class:** ALOE BARBADENSIS extracts have a real conditional approval (anthraquinone ≤ 50 ppm). ROSMARINUS OFFICINALIS extracts have "Safe when formulated to be non-sensitizing" (more prose-y but conditionally meaningful for sensitization-prone formulators). When SQ, populate `conditions` with the exact text from the QRT Conclusion column.
- **CRITICAL: cross-check the Final Report when QRT shows SQ or I.** The QRT is a finding-table SUMMARY; the Final Report PDF is the SOURCE OF TRUTH. Two distinct CIR QRT data-quality failure modes are documented:
  1. **Column-swap** (Sept 2022 QRT page 499): `Scutellaria Baicalensis Extract` (whole plant — QRT lists S, FR says Insufficient) and `Scutellaria Baicalensis Root Extract` (QRT lists I, FR says Safe) — the Findings columns are swapped. See `deferred_judgment/2026-04-25-cir-qrt-data-entry-error-scutellaria.md`.
  2. **Cap-omission** (Sept 2022 QRT page 494): `Rosmarinus Officinalis Leaf Extract` is shown as SQ with the generic "non-sensitizing" qualifier only — but the Final Report (Fiume et al. 2018, IJT 37(3_suppl):12S-50S) explicitly imposes a 0.2% leave-on cap. The QRT abbreviation drops the numerical cap. See `deferred_judgment/2026-04-28-cir-qrt-cap-omission-rosmarinus.md`.
  When the QRT row shows SQ or I, **always read the FR PDF directly** and trust the FR.
- **Plant-part patterns documented across the corpus** (six variants observed):
  1. **Within-species split-verdict**: different plant-part INCIs of the same species get different verdicts in one group report.
     - Calendula Officinalis: whole-plant=Insufficient; Flower Extract/Extract/Flower/Flower Oil/Seed Oil=Safe
     - Pyrus Malus: 21 of 26 plant-part INCIs are SQ; Root Extract and Stem Extract are Insufficient
     - Scutellaria Baicalensis: Root Extract + Root Powder=Safe; whole-plant Extract + Sprout Extract=Insufficient
     - Rosmarinus Officinalis: Leaf Extract + Flower Extract get the 0.2% leave-on cap; 8 other plant-part preps (Leaf Powder, Leaf Water, etc.) get the qualifier-only verdict (more headroom)
  2. **All-parts-safe** (counter-pattern): every plant-part INCI of the species gets unconditional S in one group.
     - Vitis vinifera: all 24 plant-part INCIs = S
     - Cucumis sativus: all 7 plant-part INCIs = S
  3. **Across-species split-verdict**: same plant-part across different species get different verdicts in one group report.
     - Aloe (2007 group): A. barbadensis preparations = SQ; A. andongensis / A. arborescens / A. ferox preparations = UNS / Insufficient
  4. **Conservative-cross-preparation**: CIR applies a leaf-derived condition to non-leaf preparations of the same species.
     - Aloe Barbadensis: leaf-derived 50 ppm anthraquinone cap is applied to FLOWER too, despite anthraquinones being concentrated in leaf rind/latex
  5. **Plant-part split-COVERAGE**: some plant parts of a species are CIR-covered, others are completely uncovered.
     - Arctium lappa: Seed Oil = S (covered by 2017 plant-oils mega-report); Root Extract = NOT ASSESSED (no CIR coverage at all)
  6. **Cross-group-citation drift**: same species's plant-part INCIs are scattered across different CIR group reports with different verdicts.
     - Rosa canina: Fruit Oil cited in 2017 plant-oils mega-report (unconditional S); Bud/Flower/Leaf/Seed all cited in 2022 Rosa group (SQ "non-sensitizing"). Same species, different group reports.

  **Verify your packet matches the SPECIFIC plant-part row, not the genus row, AND confirm which group report covers it.** Don't assume sibling preparations share the same verdict just because they're the same species.
- **Typical page locations in QRT:** A-section (Aloe ~p. 22), C-section (Camellia, Centella, Chamomilla ~pp. 25-30), G-section (Glycyrrhiza ~pp. 60-65), R-section (Rosmarinus, Rosa ~pp. 110-120). Verify by opening the PDF — don't speculate.
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` (the QRT row names the specific preparation form)

### CosIng

- **Annex-listed?** No. Botanical extracts are general-inventory ingredients with no Annex II/III/V restrictions. The exception is when a botanical contains regulated constituents above thresholds (e.g., Methyl Eugenol is on Annex III; pure botanical extracts containing it would need to comply); but the extract itself isn't Annex-listed.
- **Retrieval reality:** CosIng ingredient-specific `/details/` URLs are JS-rendered SPAs. WebFetch returns loader boilerplate. **Drop `cosing` from coverage_scope per the standing JS-SPA limitation** unless the botanical is genuinely Annex-listed (rare).

### SCCS

- **Likely to have an opinion?** No, for typical botanical extracts. SCCS opinions are issued for ingredients under EU regulatory scrutiny — botanical extracts almost never trigger this unless a constituent is implicated. Drop `sccs` from coverage scope.

### PubMed

- **Typical yield:** Highly variable by species. Glycyrrhiza glabra has thousands of biomedical papers (anti-inflammatory, hepatic, melanin-synthesis, glycyrrhizin/glabridin pharmacology). Rosmarinus has hundreds (carnosic acid antioxidant). Aloe has thousands but with a controversy thread (anthraquinone carcinogenicity in oral whole-leaf, distinct from cosmetic-grade extract). Lesser-known species may yield only 1-3 cosmetic-relevant studies.
- **Useful search terms:** `"<species>" AND (cosmetic OR topical OR safety OR sensitization)`. For controversial extracts, include the specific safety concern: `Aloe AND anthraquinone`, `Glycyrrhiza AND glabridin AND skin`.
- **Quality > quantity:** 2-3 authoritative papers per packet is enough. The CIR group assessment is usually the load-bearing safety source; PubMed adds context on mechanism, marketing claims, or specific safety nuances.
- **`verification_method`:** `web_text` (PubMed abstract)
- **`source_specificity`:** depends — `ingredient_specific` if the abstract names the species; `class_specific` if it discusses the genus broadly.

### Brand pages / EWG

- Skip. Botanical extracts have wildly variable brand/EWG framing (often inflated marketing claims about "natural = safe"). The CIR + 1-3 PubMed papers cover the safety case; brand pages add no signal.

---

## 4. Class-specific source-record reuse pattern

This is the W3.2 lock+cipher: subsequent botanical extracts within the SAME species reuse identical source records. Across species, source records are unique per species (each genus has its own CIR group report).

**Within one species** (e.g., authoring Aloe Barbadensis Leaf Juice after Aloe Barbadensis Leaf Extract is done):

- **Reuse `src-cir-qrt` and the underlying CIR group report source verbatim** — both INCIs are in the same group assessment. Update only the QRT excerpt text to reflect the new INCI's row title.
- The 50 ppm anthraquinone condition for Aloe applies to ALL Aloe Barbadensis preparations — the conditions text is the same across Leaf Extract, Leaf Juice, Leaf Powder, etc.
- CAS numbers may differ between preparations OR may be null for both.

**Across species** (e.g., authoring Camellia Sinensis Leaf Extract after Glycyrrhiza is done):

- DO NOT reuse Glycyrrhiza's source records — different species, different CIR report.
- Reuse the STRUCTURAL pattern (ingredient_class: "active", coverage_scope: ["cir", "pubmed"], CosIng dropped per JS-SPA, SCCS not applicable) but find the new species's own CIR report.

**Re-research per ingredient:**
- QRT row text + page number (each species is on a different alphabetical page)
- CIR Final Report citation (each species has its own; verify the year and IJT/JACT volume)
- CAS number (varies by species AND preparation — often null for whole-extract INCIs)
- `chemical_formula`: typically null for extracts (mixtures, no single formula)
- `known_benefits` / `evidence_summary`: tailor to the species's marketed claims and the CIR assessment's findings
- `known_concerns`: include any species-specific safety nuance (anthraquinone for Aloe; rare contact dermatitis for Centella; sensitization potential for Rosmarinus)

---

## 5. Validation packet — Camellia Sinensis (Green Tea) Leaf Extract

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "CAMELLIA SINENSIS (GREEN TEA) LEAF EXTRACT",
    "cas_number": null,
    "common_names": ["Green tea leaf extract", "Camellia sinensis extract"],
    "chemical_formula": null,
    "ingredient_class": "active"
  },
  "coverage_scope": ["cir", "pubmed"],
  "research_metadata": {
    "last_researched_at": "<UTC ISO timestamp>",
    "claude_run": {
      "model": "claude-sonnet-4-6",
      "prompt_version": "botanical-extract/1.0",
      "session_id": null
    }
  },
  "sources": [
    {
      "id": "src-cir-qrt",
      "source_type": "cir_report",
      "title": "CIR Quick Reference Table (September 2022) — CAMELLIA SINENSIS (GREEN TEA) LEAF EXTRACT row: Finding=<S or SQ>, Citation=<verify>",
      "url": "https://www.cir-safety.org/sites/default/files/QuickReferenceTable_AllConclusionTypes.pdf",
      "publication_date": "2022-09-01",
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
      "assessment_date": "<verify>",
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Camellia Sinensis (Green Tea) Leaf Extract | <S/SQ> | <conclusion text if SQ> | <citation>",
        "page_reference": "QuickReferenceTable_AllConclusionTypes.pdf, p. <verify>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["<verify, ingredient-specific only>"],
    "evidence_summary": "Camellia sinensis (green tea) leaf extract is a polyphenol-rich whole-extract preparation used in cosmetic formulations for antioxidant, anti-inflammatory, and skin-conditioning claims. Active constituents include EGCG, EGC, ECG, and EC (catechins) plus caffeine. CIR Expert Panel <S/SQ> assessment.",
    "evidence_quality": "moderate",
    "known_concerns": [],
    "known_benefits": [
      "Polyphenol antioxidant content (EGCG and related catechins) — supports antioxidant cosmetic claims",
      "CIR-assessed safe in cosmetic use",
      "Anti-inflammatory activity documented in topical applications"
    ]
  }
}
```

---

## 6. Notes for future class members

- **Naming variance**: INCI names for botanicals often include the parenthetical common name (e.g., "Glycyrrhiza Glabra (Licorice) Root Extract"). The QRT uses the full parenthetical form. Slug filenames strip the parenthetical (e.g., `glycyrrhiza-glabra-root-extract.json`). When fetching the QRT row, search for the full INCI name including the parenthetical — the verifier matches on excerpt text, so the parenthetical must be present.
- **Multi-form species**: When a species has multiple INCI preparation forms in the corpus (Aloe Leaf Extract + Aloe Leaf Juice; Camellia Leaf Extract + Camellia Seed Oil), each gets its own packet. Cite the same group CIR report. Conditions text (e.g., the 50 ppm anthraquinone cap) is identical across forms.
- **Extract vs constituent**: The cleanest test is the CIR report's named scope. If "Glycyrrhiza Glabra Root Extract" is in the report's title or conclusion list → use that report. If the INCI is "Glycyrrhetinic Acid" or "Dipotassium Glycyrrhizate" → look for a SEPARATE assessment (typically a "salts of <constituent>" report). When in doubt, the support_specificity falls to `class_specific` rather than `ingredient_specific`.
- **The 2007 Aloe assessment (IJT 26(Suppl. 2):1-50)** uses en-dashes in citations (`1‐50` with U+2010, not ASCII `-`). The verifier's `norm_citation` normalizes this as of commit `9340f75` (2026-04-23). Earlier packets carried en-dashes literally; new packets can use either form.
- **Refresh trigger**: CIR group reports for botanicals tend to span 10-20 years between revisions. Watch for Tentative Amended Reports (TARs) on cir-safety.org — the Acacia Senegal Gum 2025 TAR is the canonical example (sub-batch 1, 2026-04-22). When a TAR drops, the existing packet should be refreshed once the final amended report publishes.
