---
class: amino_acids
canonical_class_label: Proteinogenic α-Amino Acids
inci_class_examples: [GLYCINE, ALANINE, PROLINE, SERINE, THREONINE, ARGININE, ASPARTIC ACID, GLUTAMIC ACID, HISTIDINE, ISOLEUCINE, LEUCINE, LYSINE, METHIONINE, PHENYLALANINE, TRYPTOPHAN, TYROSINE, VALINE]
typical_ingredient_class_field: humectant
covers_approximate_pct_of_corpus: 4-6%
---

## 2. Class definition + boundaries

Proteinogenic α-amino acids are the 21 amino acids that serve as building blocks of proteins in living organisms (the standard 20 plus selenocysteine, though selenocysteine is rarely used in cosmetics). In cosmetic formulations, they function primarily as natural moisturizing factor (NMF) components and low-molecular-weight humectants. Some carry distinct secondary functions (e.g., proline as a collagen synthesis precursor, serine as a phospholipid precursor) that are marketing-relevant but rarely affect regulatory framing. `ingredient_class` = `humectant` for all members of this class in cosmetic context.

**In:** Free-form proteinogenic α-amino acids (Glycine, Alanine, Proline, Serine, Threonine, etc.) and their simple salts (Sodium/Calcium/Magnesium Glycinate, Arginine HCl, Lysine HCl). The CIR group assessment "Safety Assessment of α-Amino Acids as Used in Cosmetics" (IJT 32(S4):41-64, 2013) covers all 21 plus their simple salts.

**Out:** Amino-acid-derived surfactants (e.g., Sodium Cocoyl Glutamate — Glutamic Acid acylated with coconut fatty acids) are NOT covered by the amino acids assessment; they fall under separate surfactant assessments. Hydrolyzed proteins (Hydrolyzed Wheat Protein, Hydrolyzed Collagen) are protein hydrolysates, not free amino acids — separate class.

**Ambiguous:** Carnitine, Taurine, Theanine — these are amino acids but NOT proteinogenic. They are NOT in the 2013 group assessment. Treat each as its own ingredient with its own coverage scope.

---

## 3. Common source targets

### CIR

- **URL pattern:** `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf` (the QRT row) and `https://www.cir-safety.org/sites/default/files/amacid092012rep.pdf` (the underlying group report)
- **What to expect:** All 21 proteinogenic amino acids appear in the QRT, scattered alphabetically. Each row carries Finding=S (Safe, unconditional) with the same citation: IJT 32(S4):41-64, 2013 (PMID 24335967). The conclusion section of the group report explicitly names each individual amino acid → `support_specificity = ingredient_specific` is justified for all of them.
- **Group-vs-individual:** This is a group assessment by structure (one report covers 21 ingredients), but each ingredient is named in the conclusion — so the QRT row carries an `ingredient_specific` claim. Prefer citing the QRT row over the group report PDF directly.
- **Typical QRT page locations (verified):**
  - ALANINE ≈ p. 3 (sits between Agarose and Alcaligenes Polysaccharides)
  - ARGININE / ASPARAGINE / ASPARTIC ACID ≈ p. 8-10
  - GLYCINE ≈ p. 60s
  - PROLINE ≈ p. 112
  - SERINE ≈ p. 116
  - THREONINE ≈ p. 130s (T section)
  - LYSINE ≈ p. 80s, METHIONINE ≈ p. 85, etc.
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` (the QRT row names the ingredient)

### CosIng

- **Annex-listed?** No. Amino acids are general-inventory ingredients with no Annex II/III/V restrictions.
- **Retrieval reality:** CosIng ingredient-specific `/details/` URLs are JS-rendered SPAs. WebFetch returns loader boilerplate. **Drop `cosing` from coverage_scope per the standing JS-SPA limitation.** Do NOT include `cosing` even though amino acids are typically listed — the listing is not Annex-relevant and direct verification is blocked.

### SCCS

- **Likely to have an opinion?** No. SCCS opinions are typically issued for ingredients under EU regulatory concern or with reformulation pressure. Amino acids have neither — they're considered safe and uncontroversial. Drop `sccs` from coverage scope.

### PubMed

- **Typical yield:** Enormous. Amino acids have decades of biochemistry, nutrition, and dermatology literature. Most papers are not safety-relevant in the cosmetic-formulation sense.
- **Best target:** PMID 24335967 (Beauchamp et al., the CIR group assessment authors' summary in IJT). This is the SAME source as the CIR group report, just the PubMed-indexed publication of it. It's directly relevant for every amino-acid packet — copy the source record verbatim across class members.
- **Quality > quantity:** Don't pad the packet with additional PubMed studies. The CIR group assessment covers the safety case adequately. Add 1 ingredient-specific PubMed study only if there's a genuinely cosmetics-relevant finding for the specific amino acid (e.g., a clinical study of topical proline + collagen synthesis).
- **`verification_method`:** `web_text` (the PubMed abstract page)
- **`source_specificity`:** `ingredient_specific` (the abstract names the amino acid in question if it's covered as a class member; the conclusion of the underlying paper does name each)

### Brand pages / EWG

- Skip. Amino acids are uncontroversial; brand framing and EWG ratings add no signal beyond the CIR assessment.

---

## 4. Class-specific source-record reuse pattern

This is the W3.2 "lock + cipher" cipher: subsequent amino acid packets after the first one (Glycine) reuse identical source records and only re-research the per-ingredient details.

**Reuse verbatim across all amino-acid packets:**
- `src-cir-qrt`: same URL, same publication_date, same authority_level/retrieval_method. Only update `title` to reflect the ingredient's specific QRT row text.
- `src-pubmed-24335967`: identical across all amino-acid packets — same PMID, same title, same dates.

**Re-research per ingredient:**
- QRT row page number (each ingredient is on a different page; verify by opening the PDF — DON'T speculate)
- CAS number (different per ingredient — Alanine 56-41-7, Proline 147-85-3, Serine 56-45-1, Threonine 72-19-5, Glycine 56-40-6, Lysine 56-87-1, etc.)
- `chemical_formula` (unique per ingredient)
- `known_benefits` / `evidence_summary`: tailor with the ingredient's distinct biochemistry (e.g., Proline = secondary amine, collagen precursor; Serine = hydroxyl side chain, phospholipid precursor; Threonine = hydroxyl + threonine→glycine conversion in skin)
- Table 4 usage data from the CIR report (per-ingredient counts and concentration ranges; see report Table 4)

---

## 5. Validation packet — Threonine

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "THREONINE",
    "cas_number": "72-19-5",
    "common_names": ["L-Threonine"],
    "chemical_formula": "C4H9NO3",
    "ingredient_class": "humectant"
  },
  "coverage_scope": ["cir", "pubmed"],
  "research_metadata": {
    "last_researched_at": "<UTC ISO timestamp>",
    "claude_run": {
      "model": "claude-sonnet-4-6",
      "prompt_version": "amino-acid/1.0",
      "session_id": null
    }
  },
  "sources": [
    {
      "id": "src-cir-qrt",
      "source_type": "cir_report",
      "title": "CIR Quick Reference Table — THREONINE row",
      "url": "https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf",
      "publication_date": "2018-07-01",
      "retrieved_at": "<UTC ISO timestamp>",
      "authority_level": "regulatory",
      "retrieval_method": "pdf_text",
      "verification_method": "pdf_text",
      "source_specificity": "ingredient_specific"
    },
    {
      "id": "src-pubmed-24335967",
      "source_type": "pubmed_study",
      "title": "Beauchamp GA et al. Safety Assessment of α-Amino Acids as Used in Cosmetics. IJT 32(6 Suppl):41S-64S, 2013. PMID 24335967",
      "url": "https://pubmed.ncbi.nlm.nih.gov/24335967/",
      "publication_date": "2013-11-01",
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
      "assessment_date": "2013-11-01",
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Threonine | S | | IJT 32(S4):41-64, 2013",
        "page_reference": "QRT-122017revised072018.pdf, p. <verify>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["24335967"],
    "evidence_summary": "Threonine is a proteinogenic α-amino acid with a hydroxyl side chain, used as an NMF component / low-MW humectant. CIR group assessment (IJT 32(S4):41-64, 2013) named Threonine in the conclusion alongside the other 20 proteinogenic amino acids; finding = safe in cosmetics in the present practices of use and concentration. Per Table 4 of the CIR report: 170 reported uses at concentrations up to 0.05%.",
    "evidence_quality": "moderate",
    "known_concerns": [],
    "known_benefits": [
      "NMF (natural moisturizing factor) component — endogenous to skin",
      "Hydroxyl side chain enables hydrogen-bonding hydration",
      "CIR-assessed safe with no concentration cap or conditions"
    ]
  }
}
```

---

## 6. Notes for future class members

- **L-form vs DL-form:** Most cosmetic amino acids are L-form (matches biological synthesis). DL-form mixtures exist and are typically covered under the same INCI name. The 2013 CIR assessment treated stereoisomers together; no separate regulatory framing needed.
- **Salts:** When the INCI is a simple salt (Sodium Glycinate, Calcium Glycinate, Magnesium Glycinate), the CIR assessment names the salt forms in scope. Treat as `ingredient_specific` if the salt is named in the conclusion list.
- **Modified amino acids:** N-acetyl forms (N-Acetyl Cysteine, N-Acetyl Glutamine), pyroglutamic acid, etc. are NOT proteinogenic forms — they're separate ingredients with their own assessment status. Don't reuse the 2013 group report citation for these.
- **Refresh trigger:** The 2013 CIR report has not been re-reviewed as of 2026-04. No refresh trigger expected before 2028-2030 (typical CIR re-review cadence is 10-15 years).
