---
class: glycols
canonical_class_label: Glycols (Cosmetic Humectant/Solvent Diols)
inci_class_examples: [BUTYLENE GLYCOL, HEXYLENE GLYCOL, PENTYLENE GLYCOL, PROPANEDIOL, PROPYLENE GLYCOL, CAPRYLYL GLYCOL, 1,2-HEXANEDIOL]
typical_ingredient_class_field: humectant
covers_approximate_pct_of_corpus: "12%"
---

## 2. Class definition + boundaries

Glycols are low-molecular-weight organic diols — molecules carrying exactly two hydroxyl (–OH) groups on an aliphatic carbon backbone. In cosmetic formulations they serve primarily as humectants (binding water in the stratum corneum), solvents (dissolving actives and fragrance components), and viscosity-modifying agents. Several members of the class — especially the 1,2-positioned diols (caprylyl glycol, 1,2-hexanediol, pentylene glycol) — also function as preservative boosters, inhibiting microbial growth at sub-preservative concentrations and enabling lower total preservative loads when combined with phenoxyethanol or organic acids.

The class splits into two regulatory sub-families with different CIR assessment histories. The **alpha-glycols (1,2-diols)** — pentylene glycol, caprylyl glycol, 1,2-hexanediol, C15-18 glycol — were co-assessed in Johnson et al., IJT 31(S2):147-168, 2012 (the "1,2-glycols group report"). The **longer-chain aliphatic diols** include propylene glycol (1,2-propanediol, assessed 1994; reaffirmed 2012 with a 50% concentration cap), butylene glycol / hexylene glycol / ethoxydiglycol / dipropylene glycol (co-assessed 1985; reaffirmed 2004; republished 2006), and propanediol (1,3-propanediol, assessed in the 2018 Alkane Diols group report). Knowing which sub-family an ingredient belongs to determines which CIR source to cite.

**Definitely IN the class:** Any INCI ingredient with "-glycol" or "diol" in the name that carries exactly two –OH groups on an aliphatic chain (no aromatic ring, no ester, no ether linkage between the two –OH groups). Examples: BUTYLENE GLYCOL, HEXYLENE GLYCOL, PENTYLENE GLYCOL, PROPYLENE GLYCOL, PROPANEDIOL, 1,2-HEXANEDIOL, CAPRYLYL GLYCOL, DIPROPYLENE GLYCOL.

**Definitely OUT:** Polyethylene glycols (PEGs) — they are polyether chains with many ether linkages, not simple diols. Glycerol (GLYCERIN) — three –OH groups, so a triol, not a diol. Ethoxydiglycol — an ether glycol (glycol ether), assessed in the same 1985 CIR report as butylene glycol but chemically distinct; classify under glycol ethers if that class template exists.

**Ambiguous edge cases:** Caprylyl glycol and 1,2-hexanediol function primarily as preservatives in practice but are chemically 1,2-diols. Classify under `preservative` when the formulation role is predominantly antimicrobial; use `humectant` when the role is moisture-retention/solvent. Both are acceptable — the template uses `preservative` for caprylyl glycol and 1,2-hexanediol (matching the corpus), and `humectant` for butylene glycol, hexylene glycol, pentylene glycol, propylene glycol, and propanediol.

---

## 3. Common source targets

### CIR

Four separate CIR assessments cover the glycols class. Determine which applies before searching:

| CIR Assessment | Covers | Key Citation |
|---|---|---|
| JACT 4(5):223-48, 1985; reaffirmed 2004; IJT 25(S2):1-26, 2006 | Butylene Glycol, **Hexylene Glycol**, Ethoxydiglycol, Dipropylene Glycol | URL: `https://journals.sagepub.com/doi/10.3109/10915818509078692` |
| JACT 13(6):437-91, 1994; IJT 31(2):245-260, 2012 | Propylene Glycol, Tripropylene Glycol, PPGs | URL: `https://pubmed.ncbi.nlm.nih.gov/23064775/` |
| IJT 31(S2):147-168, 2012 | 1,2-Glycols group (Pentylene Glycol, Caprylyl Glycol, 1,2-Hexanediol, C15-18 Glycol) | URL: `https://pubmed.ncbi.nlm.nih.gov/23064773/` |
| aldiol032018FR.pdf, 2018 | Alkane Diols (Propanediol, Pentanediol, etc.) | URL: `https://www.cir-safety.org/sites/default/files/aldiol032018FR.pdf` |

**QRT as primary source:** The CIR Quick Reference Table (QRT) PDF at `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf` is the first stop for any glycol. It gives a one-row summary per ingredient with Finding (S=Safe, SQ=Safe Qualified, U=Unsafe, I=Insufficient Data) and Citation. The QRT row names the ingredient directly → `source_specificity: ingredient_specific`.

- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` (QRT row names the ingredient)
- **Typical page range in QRT:** Alphabetical; glycols starting with B are around pp. 14-20; H around pp. 60-70; P around pp. 100-115
- **Propanediol exception:** NOT in the QRT (alkane diols 2018 assessment post-dates the QRT revision). Use the final report PDF directly.

**Finding → RegulatoryStatus mapping:**
- `S` → `approved`, conditions: null
- `SQ` + Detail column populated → `approved`, copy Detail text into `conditions` (e.g., "50%" for propylene glycol)
- `U` → `restricted`
- `I` → `restricted` (insufficient data — conservative default)

### CosIng

Glycols are general inventory ingredients, NOT Annex-listed. The CosIng ingredient database is a JS-rendered SPA; individual `/details/` URLs are not directly fetchable. **Do NOT include `cosing` in `coverage_scope` for any glycol** unless an Annex entry (II, III, IV, V, VI) is independently confirmed through a non-SPA path (e.g., a published Annex PDF or EU Official Journal). The standard glycols are not restricted/prohibited in the EU, but they are also not in a positive-list Annex — they fall under the general cosmetic ingredient permission. Drop `cosing` from `coverage_scope` and do NOT use `not_assessed` as a fig leaf for blocked retrieval.

### SCCS

The Scientific Committee on Consumer Safety rarely issues individual opinions on common glycols. No SCCS opinions exist for butylene glycol, hexylene glycol, pentylene glycol, propanediol, or propylene glycol as standalone ingredients. Drop `sccs` from `coverage_scope` unless you find a dated SCCS opinion.

**Exception:** If a glycol is used at high concentrations in products applied near mucous membranes (oral care, eye products), an SCCS opinion may exist. Verify via `https://health.ec.europa.eu/scientific-committees/scientific-committee-consumer-safety-sccs_en`.

### PubMed

- **Typical yield:** 2–8 safety-relevant studies per common glycol
- **Useful search terms:** `"<INCI name>" cosmetic safety`, `"<INCI name>" skin irritation`, `"<INCI name>" humectant toxicology`
- **Known high-value PMIDs for glycols:**
  - PMID 23064773 — Johnson et al., IJT 2012 (1,2-glycols group): Pentylene Glycol, Caprylyl Glycol, 1,2-Hexanediol, C15-18 Glycol
  - PMID 23064775 — Fiume et al., IJT 2012 (Propylene Glycol): Propylene Glycol, Tripropylene Glycol, PPGs
  - The 1985 CIR assessment (JACT) covers Butylene Glycol, Hexylene Glycol, Ethoxydiglycol, Dipropylene Glycol — no standalone PMID for the 1985 report; cite via Sagepub DOI
- **Include `pubmed` in coverage_scope only** when you can confirm a PMID resolves to a real abstract with ingredient-specific data. For glycols with only the group assessment as evidence, `pubmed` is optional — the packet is valid with `cir` alone.

---

## 4. Typical regulatory verdict patterns

```
- CIR: approved (Finding=S, no conditions) — ~75% of class members
  (butylene glycol, hexylene glycol, pentylene glycol, caprylyl glycol,
   1,2-hexanediol, propanediol)
- CIR: approved with conditions (Finding=SQ, concentration cap) — ~15% of class
  (propylene glycol: SQ / 50%; check Detail column carefully)
- CIR: insufficient data (Finding=I) — ~10% of class
  (1,4-butanediol, 2,3-butanediol, octanediol — from the 2018 alkane diols assessment)
  → maps to RegulatoryStatus="restricted" per conservative rule
- SCCS: opinion exists — <5% of class (unusual; check only if high-concentration use case)
- CosIng: never a positive or negative listing for common aliphatic glycols
  → always drop cosing from coverage_scope
- Known inter-jurisdiction conflicts: none documented for this class
  (EU and US regulatory bodies reach consistent conclusions on aliphatic glycols)
```

---

## 5. Class-specific admissibility gotchas

**Group assessment citations — QRT row vs. underlying assessment PDF.**
Most glycol QRT rows cite a group assessment that covers 2–4 ingredients simultaneously (e.g., the 1985 CIR report covers butylene glycol, hexylene glycol, ethoxydiglycol, and dipropylene glycol together). The QRT ROW is still `ingredient_specific` because it lists the specific ingredient by name in the left column. The underlying group assessment PDF, if cited directly without an ingredient-specific section, is `class_specific` and therefore inadmissible for a specific ingredient claim. When classifying:
- The QRT row → `support_specificity: ingredient_specific` (admissible)
- A direct citation of the group assessment where the ingredient appears only in a list, not in its own section → `support_specificity: class_specific` (inadmissible for a specific ingredient claim)
- A direct citation of the group assessment where the ingredient has its own data table or section → `support_specificity: ingredient_specific` (admissible)

For hexylene glycol specifically: the 1985 assessment (JACT 4(5):223-48) covers all four glycols but includes ingredient-specific toxicity data sections for each. The QRT row citing this assessment is `ingredient_specific`.

**Propylene glycol SQ/50% handling.**
The QRT Detail column shows "50%" for propylene glycol. This is a use-concentration safety conclusion, not a hard regulatory cap equivalent to an EU Annex III limit. Map as: `status: "approved"`, `max_concentration: 50.0`, `conditions: "50%"`. Do not map to `restricted` — "SQ" means "safe qualified" (safe within stated conditions), not "unsafe above limit".

**The 1,2-diol vs. alpha-glycol naming confusion.**
Caprylyl glycol (1,2-octanediol) and 1,2-hexanediol (hexane-1,2-diol) share the 1,2-glycols group assessment (PMID 23064773). Pentylene glycol (1,2-pentanediol) is in the same group. Hexylene glycol (2-methyl-2,4-pentanediol) is NOT in this 1,2-glycols group — it is assessed in the 1985 group report alongside butylene glycol. The "hexyl" naming of 1,2-hexanediol vs. hexylene glycol creates researcher confusion; they are different molecules with different CIR assessments.

**Propanediol QRT coverage gap.**
Propanediol (1,3-propanediol) was assessed in the 2018 Alkane Diols final report (post-QRT revision). There is no QRT row for propanediol. The source for propanediol's CIR finding is the full report PDF (`aldiol032018FR.pdf`), not the QRT. Use `pdf_text` verification and note the lack of a QRT entry in the evidence summary.

**Ingredient_class assignment for dual-function glycols.**
1,2-hexanediol, caprylyl glycol, and pentylene glycol all serve as preservative boosters in practice. Assign `ingredient_class: "preservative"` when the primary function in the target product is antimicrobial; assign `"humectant"` when the primary function is moisture retention. The corpus convention: caprylyl glycol → `preservative`; 1,2-hexanediol → `preservative`; pentylene glycol → `humectant`; butylene glycol → `humectant`; hexylene glycol → `humectant`.

---

## 6. Known class edge cases

**HEXYLENE GLYCOL (2-methyl-2,4-pentanediol)**
- Chemically distinct from 1,2-hexanediol (hexane-1,2-diol, caprylyl glycol's shorter sister). Hexylene glycol has a branched chain and a secondary + tertiary hydroxyl arrangement. The INCI name and common trade name create persistent confusion with 1,2-hexanediol.
- CIR assessment is the 1985 group report (JACT 4(5):223-48, 1985; reaffirmed 2004; IJT 25(S2):1-26, 2006), shared with butylene glycol, ethoxydiglycol, and dipropylene glycol — NOT the 1,2-glycols group report (PMID 23064773).
- The QRT row carries Finding=S with no conditions. The ingredient_class is `humectant` (primary function is solvent/humectant; lower antimicrobial activity than 1,2-diols).
- Hexylene glycol has industrial uses as a coupling agent and solvent; these are irrelevant to cosmetic safety research.

**PROPYLENE GLYCOL (1,2-propanediol)**
- The only common glycol with a QRT SQ finding (Safe Qualified, 50% concentration cap). `max_concentration: 50.0` must be set. Formulations above 50% PG are not within the CIR safety conclusion.
- Contact dermatitis is documented in patch-test populations; propylene glycol is a known sensitizer at high concentrations in sensitive individuals. Note in `known_concerns`.
- Do not confuse with PROPANEDIOL (1,3-propanediol / Zemea). Same molecular formula (C3H8O2), different regioisomer, different CIR assessment, different profile.

**PROPANEDIOL (1,3-propanediol)**
- No QRT row (assessed after QRT freeze). Cite the 2018 Alkane Diols final report PDF directly.
- Often marketed as plant-derived / "clean beauty" — relevant to `known_benefits` but not to safety status.
- 1,4-butanediol, 2,3-butanediol, and octanediol were excluded from the safe conclusion in the same 2018 report (insufficient data). Do not conflate with propanediol's positive finding.

---

## 7. Class-specific glossary

- **1,2-diol / alpha-glycol** — a diol with both –OH groups on adjacent (alpha) carbons. The 1,2-position confers stronger antimicrobial (preservative-boosting) activity than the 1,3- or 1,4-position. The "1,2-glycols group" assessed in IJT 2012 (PMID 23064773) covers only this regiochemistry.
- **SQ (CIR Safe Qualified)** — "safe as used, within the stated conditions." A QRT Finding=SQ means the ingredient is approved but with a condition (usually a concentration cap). The Detail column holds the condition text. Map to `status: "approved"` + `conditions: <detail text>` + `max_concentration: <value>`.
- **S (CIR Safe)** — "safe as used in present practices." No conditions. Map to `status: "approved"`, `max_concentration: null`, `conditions: null`.
- **I (CIR Insufficient Data)** — "available data insufficient to support safety." Map to `status: "restricted"` per conservative default. Not the same as "unsafe."
- **U (CIR Unsafe)** — "not safe as used." Map to `status: "restricted"`. Rare for aliphatic glycols.
- **Group assessment** — a single CIR safety assessment that covers multiple structurally related ingredients. The QRT cites the group assessment's citation string. The QRT row for each individual ingredient is `ingredient_specific`; the underlying assessment PDF is `class_specific` unless it contains ingredient-specific data sections.
- **Preservative booster** — an ingredient that enhances the antimicrobial efficacy of a primary preservative (typically phenoxyethanol or organic acids) without being classified as a preservative itself under EU Annex V. 1,2-diols are the most common class of preservative boosters. Important: a preservative booster does NOT appear in Annex V (it is not self-regulated as a preservative); its safety comes from the general cosmetic ingredient permission plus the CIR assessment.
- **Coupling agent / coalescing agent** — industrial use terms for some glycols (notably hexylene glycol). Irrelevant to cosmetic safety research; do not mistake for regulatory terms.
- **Humectant** — an ingredient that draws moisture from the environment or deeper skin layers into the stratum corneum. Most glycols serve this function at the concentrations used in cosmetics (0.5–10%).

---

## 8. Example packet skeleton

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "BUTYLENE GLYCOL",
    "cas_number": "107-88-0",
    "common_names": ["1,3-Butanediol", "1,3-Butylene glycol"],
    "chemical_formula": "C4H10O2",
    "ingredient_class": "humectant"
  },
  "coverage_scope": ["cir"],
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
      "title": "CIR Quick Reference Table (12/2017, revised 07/2018) - <INCI> row: Finding '<S|SQ>', Citation '<citation>'",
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
      "conditions": null,
      "assessment_date": "<YYYY-MM-DD of the cited assessment>",
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "<INCI> | S | [no detail] | <citation>",
        "page_reference": "QRT-122017revised072018.pdf, p. <N>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<short unique slug>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": [],
    "evidence_summary": "<2-3 sentences covering chemical identity, CIR assessment scope, and key safety conclusion>",
    "evidence_quality": "limited",
    "known_concerns": [],
    "known_benefits": []
  }
}
```

**Notes on typical field population for glycols:**
- `safety_thresholds`: empty for almost all glycols (CIR does not set per-product-type thresholds for this class; propylene glycol's 50% goes in `max_concentration`, not here)
- `byproducts`: empty (no known synthesis byproducts of safety concern for aliphatic glycols)
- `evidence_quality`: `limited` when only the QRT/group assessment is available; `moderate` when a standalone PubMed article with ingredient-specific toxicity data is cited
- `cosing` is NOT in `coverage_scope` for any standard glycol (JS-SPA blocker; no Annex listing to verify)
