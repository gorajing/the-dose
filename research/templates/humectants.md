---
class: humectants
canonical_class_label: Humectants
inci_class_examples: [GLYCERIN, SORBITOL, BUTYLENE GLYCOL, PROPANEDIOL, PROPYLENE GLYCOL, PENTYLENE GLYCOL, SODIUM HYALURONATE, PANTHENOL, UREA, SODIUM PCA]
typical_ingredient_class_field: humectant
covers_approximate_pct_of_corpus: 12%
---

## Class definition + boundaries

Humectants are hygroscopic substances that attract and retain water molecules, primarily from ambient air and from deeper skin layers, into the stratum corneum. Chemically they include polyols (multiple hydroxyl groups: glycerin, sorbitol, butylene glycol, propanediol, propylene glycol, pentylene glycol), sugar alcohols (sorbitol, xylitol, mannitol), polysaccharide derivatives (sodium hyaluronate, sodium PCA), amino acid derivatives (sodium PCA, amino acids), vitamins and provitamins (panthenol, niacinamide in part), and small organics with high water affinity (urea, lactic acid at low concentrations). The defining trait is the capacity to bind water molecules through hydrogen bonding with multiple OH, NH, or carbonyl groups. `ingredient_class` value: `humectant`.

Typical cosmetic functions: skin conditioning, moisture retention, barrier support, solvent co-function (many polyols dissolve both water-soluble and moderately lipophilic actives), viscosity modulation.

Boundaries and overlap: Several glycols (propylene glycol, pentylene glycol, caprylyl glycol) serve dual function as humectants AND preservative boosters or antimicrobials. If the INCI name appears primarily in preservative-heavy formulations and has antimicrobial evidence, classify by primary function — usually still `humectant` unless the ingredient exists solely for preservation (e.g., caprylyl glycol is often `humectant` in most contexts). Glycols with short chains (butylene glycol, propylene glycol) blur into solvents; classify as `humectant` when the primary formulation rationale is moisture attraction. Occlusives (petrolatum, mineral oil) also retain moisture but by creating a physical barrier — they are `emollient`, not `humectant`. When an ingredient serves both humectant and emollient roles (e.g., glyceryl stearate), classify by dominant function.

Common misclassifications: Aloe vera extract (often classified active or botanical, not humectant even though it contains humectant polyols). Lactic acid at high concentration (keratolytic/exfoliant, classify active; at trace for pH adjustment, classify by dominant formulation role). Honey (complex botanical, not simply humectant).

---

## Common source targets

#### CIR
- **URL pattern:** `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf`
- **What to expect:** The QRT is the primary source. Most humectants are assessed either (a) individually (glycerin has its own standalone final report, cited in QRT); or (b) as part of a group assessment covering a chemical subclass (1,2-glycols → IJT 31(S2):147-168, 2012; alkane diols → aldiol032018FR.pdf; propylene glycol + PPGs → IJT 31(2):245-260, 2012; butylene/hexylene glycols → JACT 4(5):223-48, 1985; sugar alcohols have their own assessment). Finding is usually `S` (approved, no conditions) for most humectants. `SQ` exceptions exist (propylene glycol caps at 50%).
- **Typical page range in QRT:** QRT is alphabetical by ingredient name. B (butylene glycol) ~p. 14; G (glycerin) ~p. 51; P (panthenol, propanediol, propylene glycol, pentylene glycol) ~p. 96-115; S (sorbitol, sodium hyaluronate, sodium PCA) ~p. 120-130.
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` (QRT row names the ingredient explicitly)
- **Group assessment note:** Many humectants share a group assessment PDF (e.g., all 1,2-glycols cite IJT 31(S2):147-168). The QRT ROW is still `ingredient_specific` because the row names the specific ingredient. A direct citation of the group assessment PDF without an ingredient-specific section is `class_specific`. See §5 gotchas.

#### CosIng
- **Annex-listed?** No — standard humectants (polyols, sugar alcohols, hyaluronate) are not restricted in EU Annexes II/III/IV/VI.
- **Practical guidance:** CosIng ingredient-specific URLs are JS SPAs; WebFetch returns loader boilerplate, not data. Drop `cosing` from `coverage_scope` for general-inventory humectants. Exception: if the ingredient has a known EU Annex restriction (rare for this class), attempt the Annex list URL but expect failure.
- **Result:** Humectant packets typically carry `coverage_scope: ["cir", "pubmed"]` or `["cir"]` only. CosIng absence is correct behavior, not a gap.

#### SCCS
- **Likely to have an opinion?** Rare. SCCS opinions exist mainly for restricted substances (UV filters, preservatives, colorants). Clean humectants (glycerin, sorbitol, hyaluronate) have no SCCS opinion because they are not restriction-candidates.
- **Search path:** `https://health.ec.europa.eu/publications/` + "SCCS opinion [ingredient]". Worth a 30-second check for any ingredient that might have had EU controversy; expect to drop this scope.
- **Drop if not found:** Do not force `not_assessed` for SCCS on humectants.

#### PubMed
- **Typical yield:** 3–10 safety-relevant studies per ingredient for well-studied members (glycerin, propylene glycol, sodium hyaluronate); 1–3 for newer or niche members (propanediol, caprylyl glycol).
- **Useful search terms:** `[ingredient INCI name] cosmetics safety`, `[ingredient] humectant skin barrier`, `[ingredient] dermal absorption`, `[ingredient] contact dermatitis`
- **Known high-value PMIDs for this class:**
  - Glycerin: 31840548 (Becker 2019 CIR review), 18510666 (Fluhr 2008 glycerol+skin), 18498456 (Loden 2001 20% glycerin)
  - Propylene glycol: 23064775 (Fiume 2012 CIR review)
  - Pentylene glycol / 1,2-glycols: 23064773 (Johnson 2012 CIR 1,2-glycols)
  - Sodium hyaluronate: search PMID range for IJT 28(1):5-67, 2009 group

---

## Typical regulatory verdict patterns

```
- CIR: approved (Finding=S, no conditions) — ~90% of class
- CIR: approved with conditions (Finding=SQ) — ~10% of class; typically concentration caps (propylene glycol 50%, urea varies)
- SCCS: opinion exists — <5% of class (rarely triggers EU review)
- CosIng: not verified (JS SPA barrier) — effectively 100% of class
- Known jurisdiction conflicts: rare; most humectants are universally unrestricted or carry only the same CIR-derived cap in other systems
- Sugar alcohols (sorbitol, xylitol, mannitol): CIR group assessment exists; QRT row is `S`; Finding=S with no conditions is the expected outcome
```

This is a prior, not a conclusion. Verify each ingredient against the QRT row directly.

---

## Class-specific admissibility gotchas

**Group assessment citations.** Many humectants share a single CIR group assessment PDF (1,2-glycols, alkane diols, sugar alcohols). When classifying:
- The QRT row → `ingredient_specific` (the row names the specific ingredient by name)
- A direct citation of the group assessment PDF (e.g., IJT 31(S2):147-168 cited without finding an ingredient-specific section) → `class_specific`, inadmissible for regulatory claims for the specific ingredient unless the assessment has an ingredient-specific section named after the ingredient

**Propanediol QRT absence.** The 1,3-propanediol alkane diols assessment (aldiol032018FR.pdf, June 2018) was published after the QRT revision date (07/2018 reprint of the 12/2017 edition). Propanediol may not appear as a standalone QRT row. Use the alkane diols FR PDF directly; source_specificity remains `ingredient_specific` because the PDF's scope list names propanediol explicitly and the conclusion separates 7 safe + 3 insufficient.

**SQ conditions field discipline.** For propylene glycol (SQ, 50%) and any other SQ humectant, `conditions` is the restriction text verbatim from the Detail column (e.g., `"50%"`). Do NOT populate `conditions` with methodology commentary or the rationale for the cap. Null for all S-finding humectants.

**Humectant vs. solvent dual role.** Butylene glycol, propanediol, propylene glycol are routinely described as both humectants and solvents. The CIR assessments use both terms. The `ingredient_class` field holds a single value; use `humectant` for these ingredients unless the ingredient is in the corpus primarily as a solvent in a pharmaceutical context.

**Preservative booster dual role (pentylene glycol, caprylyl glycol).** The ingredient may appear in formulations labeled as a "preservative booster." The CIR assessment still evaluates it as a cosmetic ingredient; the QRT row is the primary source. The `ingredient_class` is `humectant` (or occasionally `preservative` for caprylyl glycol which is assessed primarily for its antimicrobial function — check what the CIR assessment emphasizes).

**Sugar alcohol sources.** Sorbitol, xylitol, mannitol are sugar alcohols assessed by CIR as a group (CIR Sugar Alcohols assessment). The QRT row for sorbitol should appear under 'S'. Do not use food-safety databases (FDA GRAS notices) as the primary CIR source; use the QRT row and the CIR sugar alcohols assessment PDF.

**Sodium hyaluronate group assessment.** Hyaluronic acid, sodium hyaluronate, and potassium hyaluronate are assessed together (IJT 28(1):5-67, 2009). The group finding is S. There is no `conditions` text. The QRT row for sodium hyaluronate is `ingredient_specific` because it names the sodium salt specifically.

**PubMed review papers vs. primary studies.** Many PubMed papers on humectants are review articles (e.g., "glycerol and the skin — holistic approach," Fluhr 2008). These are `ingredient_specific` when the title or paper focuses on one ingredient, but their regulatory claims cite the CIR; classify any regulatory finding derived from a review as `secondary_reference`, not `directly_stated`. Only the CIR QRT row and CIR final reports yield `directly_stated` admissible regulatory claims.

---

## Known class edge cases

**PROPYLENE GLYCOL (CAS 57-55-6)** — The only common humectant in the corpus with an SQ finding. The 50% concentration cap is directly stated in the Detail column of the QRT. Contact dermatitis risk at leave-on use is a well-documented clinical concern even within the approved concentration range; document in `known_concerns`. Propylene glycol and propanediol (1,3-propanediol) are regioisomers with different safety profiles — keep them completely separate in the corpus; do not cross-cite.

**PROPANEDIOL (CAS 504-63-2)** — Plant-derived 1,3-propanediol is frequently positioned in marketing as a "clean" alternative to propylene glycol. The CIR alkane diols 2018 assessment is the authoritative source but may not appear in the QRT. Verify the scope list in the FR PDF names propanediol specifically before claiming `ingredient_specific`.

**PENTYLENE GLYCOL (CAS 5343-92-0)** — Preservative booster + humectant dual function creates classification edge cases. The 1,2-glycols CIR assessment (IJT 31(S2):147-168, 2012) covers pentylene glycol but also covers caprylyl glycol (a more distinctly antimicrobial ingredient). Keep classifications separate. The QRT row for pentylene glycol is `S` with no conditions despite the antimicrobial-booster use.

**UREA** — If encountered: urea is a humectant at low concentrations (<10%) and a keratolytic at high concentrations (>10-20%). The CIR may have issued an opinion that spans both functions. Classify `humectant` at typical cosmetic use concentrations. Do not conflate with pharmaceutical-grade urea keratolytic data.

**SODIUM HYALURONATE vs. HYALURONIC ACID** — The CIR group assessment covers both but they are different INCI names. Sodium hyaluronate is the salt form used in cosmetics; hyaluronic acid is the acid form (rarely seen in finished products at scale). Produce separate packets if both appear in the corpus.

---

## Class-specific glossary

- **Hygroscopic** — absorbs water from the environment; the defining property of a humectant; not a regulatory term
- **Occlusivity** — forming a physical barrier to reduce transepidermal water loss; this is an EMOLLIENT property, not humectant; glycerin has minimal occlusivity despite being an excellent humectant
- **Transepidermal water loss (TEWL)** — rate of water vapor diffusion through the skin; humectants may reduce TEWL indirectly by improving barrier function, but this is different from their direct water-binding mechanism; not a regulatory measure
- **Aquaporin-3 (AQP3)** — transmembrane water channel in keratinocytes; glycerol is a substrate; referenced in mechanistic skin biology papers (Fluhr 2008) but not a regulatory claim criterion
- **Sugar alcohol** — reduced-form monosaccharide (sorbitol = reduced glucose; xylitol = reduced xylose; mannitol = reduced mannose); all are polyols, all are humectants; do not confuse with glycols (which are diols with only 2 carbons bearing OH groups)
- **"1,2-glycol" / "1,3-glycol"** — positional isomers referring to which carbon atoms bear the hydroxyl groups; determines solubility and biological properties; relevant when reading group assessments that cover a specific regioisomer series
- **"Safe as used" (CIR conclusion language)** — the standard CIR phrase meaning safety is established for concentrations and uses described in the VCRP database at time of assessment; it is NOT a blanket approval for any concentration; the QRT row maps this to `approved` (or `approved` + conditions for SQ)
- **VCRP** — Voluntary Cosmetic Registration Program (FDA); the usage frequency database the CIR uses to bound its scope; a high VCRP count (e.g., glycerin as #3 most used ingredient) increases confidence in the breadth of the safety conclusion

---

## Example packet skeleton

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "SORBITOL",
    "cas_number": "50-70-4",
    "common_names": ["D-Sorbitol", "D-Glucitol", "Sorbol"],
    "chemical_formula": "C6H14O6",
    "ingredient_class": "humectant"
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
      "title": "CIR Quick Reference Table (12/2017, revised 07/2018) — SORBITOL row: Finding=S, Citation=<IJT ref>",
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
      "title": "<Full citation including PMID>",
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
      "assessment_date": "<YYYY-MM-DD from Citation column>",
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Sorbitol | S | [no detail column entry] | <Citation text>",
        "page_reference": "QRT-122017revised072018.pdf, p. <N>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["<PMID1>", "<PMID2>"],
    "evidence_summary": "<1-3 sentence plain-English summary>",
    "evidence_quality": "moderate",
    "known_concerns": [],
    "known_benefits": []
  }
}
```
