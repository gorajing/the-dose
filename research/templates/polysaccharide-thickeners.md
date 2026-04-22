---
class: polysaccharide-thickeners
canonical_class_label: Polysaccharide & Cellulose-Derivative Thickeners
inci_class_examples: [XANTHAN GUM, HYDROXYETHYLCELLULOSE, HYDROXYPROPYLCELLULOSE, HYDROXYPROPYL METHYLCELLULOSE, HYDROXYBUTYL METHYLCELLULOSE, HYDROXYPROPYLCELLULOSE, CELLULOSE GUM, GUAR HYDROXYPROPYLTRIMONIUM CHLORIDE, INULIN, HYDROLYZED SCLEROTIUM GUM]
typical_ingredient_class_field: null
covers_approximate_pct_of_corpus: "6%"
---

## 2. Class definition + boundaries

Polysaccharide and cellulose-derivative thickeners are high-molecular-weight water-soluble polymers derived from natural polysaccharide backbones — either microbial fermentation (xanthan gum, sclerotium gum), plant cellulose modified with hydroxyalkyl or carboxymethyl substituents (HEC, HPMC, cellulose gum), or plant fructan chains (inulin). Their shared function is rheology modification: dissolved in the aqueous phase, they dramatically increase solution viscosity at low concentrations (0.1–2%) through chain entanglement and, for some members, weak gel networks.

The `ingredient_class` field for this class is typically `null` — polysaccharide thickeners are processing/rheology aids that do not map cleanly to any of the active|emollient|humectant|preservative|surfactant|uv_filter|fragrance|colorant enum values. Some members (e.g., hyaluronic acid / sodium hyaluronate) function primarily as humectants and should be classified `humectant`; those are listed under the humectants template, not here. If a corpus ingredient is both a thickener and a well-established humectant, let function drive the classification and note the dual role in the evidence summary.

**Definitely IN this class:** Xanthan Gum, Hydroxyethylcellulose (HEC), Hydroxypropylcellulose (HPC), Hydroxypropyl Methylcellulose (HPMC), Methylcellulose, Cellulose Gum (carboxymethylcellulose, CMC), Hydroxybutyl Methylcellulose, Sclerotium Gum, Hydrolyzed Sclerotium Gum, Guar, Hydroxypropyl Guar, Inulin, Hydrolyzed Barley Protein (as film-former/thickener), and most "Hydrolyzed _____ Gum" entries.

**Definitely OUT:** Sodium Hyaluronate / Hyaluronic Acid (use humectants template). Carbomer / Acrylates crosspolymers (acrylic-acid synthetic polymers — use acrylic-polymer-thickeners template, they share thickening function but differ fundamentally in chemistry and regulatory history). Pectin and plant-extract-based thickeners where the thickening is incidental to another primary function.

**Genuinely ambiguous:** Lecithin (emulsifier/stabilizer with some thickening effect — classify under emulsifiers). Gelatin (protein, not polysaccharide — classify separately). Modified starches can be polysaccharide thickeners if modified; unmodified starches are often classified differently.

---

## 3. Common source targets

#### CIR

- **URL pattern:** `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf`
- **What to expect:** Most polysaccharide thickeners appear in one of two CIR assessment groups:
  - **Cellulose derivatives group (1986/amended 2009):** HEC, HPMC, HPC, Methylcellulose, Cellulose Gum. Original report JACT 5(3):1-59, 1986; amended safety assessment available from CIR (03/09). All members of this group earn Finding=S in the QRT with the identical citation pattern: "Amended safety assessment 03/09 - Available from CIR JACT 5(3):1-59, 1986 (original report)."
  - **Microbial polysaccharide gums group (2012/2016):** Xanthan Gum, Sclerotium Gum, and related gums. Citation: IJT 35(Suppl. 1):5-49, 2016. Finding=S.
  - **Plant gums assessed individually or in smaller groups:** e.g., Hydroxypropyl Guar (IJT 34(S1):35-65, 2015).
- **Typical page range in QRT:** Cellulose derivatives are alphabetically around pages 62-65 (H section). Xanthan Gum is near page 139. Inulin is near page 71.
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` — QRT rows name the specific ingredient. However, when the underlying group assessment PDF is cited directly (not the QRT row), classify it as `class_specific` unless it contains an ingredient-specific section.

#### CosIng

- **Annex-listed?** No — polysaccharide thickeners are general inventory ingredients, not restricted in EU Annexes.
- **If No:** Drop `cosing` from `coverage_scope`. The CosIng ingredient-specific detail pages are JS-rendered SPAs; WebFetch returns only navigation boilerplate. Do NOT use `not_assessed` as a fig leaf. Accept that readiness will fail without CosIng; that failure is honest information.
- **Exception:** If a specific variant is Annex II (prohibited) or Annex III (restricted), attempt the Annex list URL. No known polysaccharide thickeners are Annex-restricted as of 2018.

#### SCCS

- **Likely to have an opinion?** No — the SCCS rarely issues opinions on well-established polymer thickeners. Do not add `sccs` to coverage_scope unless a specific ingredient has been flagged (none in this class as of 2018).
- **Search path:** If checking, use `https://health.ec.europa.eu/publications/` and search "SCCS opinion [ingredient name]".

#### PubMed

- **Typical yield:** 0–3 safety-relevant studies per ingredient. Evidence base is sparse for regulatory purposes because the cellulose-derivative group assessment is comprehensive and widely cited. Microbial gums have somewhat richer literature due to food use (GRAS status for xanthan gum).
- **Useful search terms:** `[INCI name] safety cosmetic skin`, `cellulose derivatives cosmetic safety toxicology`, `xanthan gum cosmetic toxicology`
- **Known high-value PMIDs for this class:**
  - PMID 27383198 — Fiume et al., Int J Toxicol 35(1 Suppl):5S-49S, 2016 (microbial polysaccharide gums group assessment; covers Xanthan Gum)
  - The 1986 CIR cellulose derivatives report (JACT 5(3):1-59, 1986) was published before PubMed indexing was comprehensive; look up by DOI 10.3109/10915818609141925 if a PMID is needed.

---

## 4. Typical regulatory verdict patterns

- **CIR: approved (Finding=S, no conditions) — ~95% of class.** Polysaccharide thickeners are among the most consistently approved ingredient classes in the QRT. High molecular weight prevents skin penetration; systemic bioavailability is negligible at topical use concentrations; no mutagenicity; no significant irritation at use levels.
- **CIR: approved with conditions (Finding=SQ) — rare for this class.** No cellulose derivatives or common microbial gums have SQ findings in the QRT as of 2018. Some modified guar variants with quaternary ammonium substitution (e.g., Guar Hydroxypropyltrimonium Chloride) are in adjacent rows — check each individually.
- **SCCS: opinion exists — essentially never for this class.** No known SCCS opinions on polysaccharide thickeners.
- **Known conflicts between jurisdictions:** None. The CIR finding is clean for all assessed members; no EU regulatory restriction.
- **Coverage scope for most packets: `["cir"]` or `["cir", "pubmed"]`.** CosIng is unreachable; SCCS is inapplicable. PubMed is worth including if a substantive study exists; omit it if the only yield is methodology papers that incidentally use the ingredient as a vehicle.

---

## 5. Class-specific admissibility gotchas

**Group assessment citations.** The cellulose derivatives QRT rows (HEC, HPMC, HPC, Methylcellulose, Cellulose Gum) all cite the same underlying group assessment: JACT 5(3):1-59, 1986, amended 2009. Classification discipline:
- The QRT row itself → `ingredient_specific` (the row lists the specific ingredient by INCI name)
- A citation of the JACT 5(3) paper or the 2009 amended report directly, without also pointing to the QRT row for that ingredient → `class_specific` (the paper covers all five cellulose derivatives as a group); this combination is inadmissible for regulatory status claims under the matrix

**Same pattern applies to Microbial Polysaccharide Gums group (IJT 35:5-49, 2016).** If citing Fiume et al. 2016 directly as a regulatory source for Xanthan Gum, it is `class_specific` → inadmissible for the `regulatory_entries` block. Use the QRT row as the primary source, with the Fiume 2016 study in the `evidence` block (PubMed).

**"Amended safety assessment" wording.** The QRT citation for cellulose derivatives reads "Amended safety assessment 03/09 - Available from CIR JACT 5(3):1-59, 1986 (original report)." This means the CIR Expert Panel issued an amended (updated) assessment in March 2009, but the original 1986 report in JACT is still the indexed publication. Use `assessment_date: null` (the amendment date is administrative, not a published date) and cite the QRT row as your source, not the unpublished amendment.

**Ingredient_class field is null for most members.** The CIR QRT and CosIng do not assign a cosmetic function enum to polysaccharide thickeners. Leave `ingredient_class` as `null` unless the ingredient has a well-established dual role (e.g., humectant).

**Hydroxyalkyl prefix variants are separate INCI names.** HYDROXYETHYLCELLULOSE, HYDROXYPROPYLCELLULOSE, HYDROXYPROPYL METHYLCELLULOSE, and HYDROXYBUTYL METHYLCELLULOSE are distinct INCI entries with separate QRT rows. Do not combine them in a single packet.

**Trade names are common in this class.** Natrosol (HEC), Klucel (HPC), Methocel (HPMC), Blanose (CMC/Cellulose Gum). Always use the INCI name; list trade names in `common_names[]`.

---

## 6. Known class edge cases

**Hydroxybutyl Methylcellulose** — appears in the QRT with Finding=S and an amended safety assessment citation identical to the other cellulose derivatives. However, it is far less commonly used than HEC or HPMC. PubMed evidence base is sparse; the group assessment covers it but the ingredient-specific literature is minimal. Packet should have `evidence_quality: "limited"`.

**Sclerotium Gum vs. Hydrolyzed Sclerotium Gum** — two separate QRT rows; both S, both citing IJT 35(Suppl. 1):5-49, 2016. Do not conflate them in a single packet. The hydrolyzed form may have different penetration characteristics at lower molecular weight — note this in the evidence summary.

**Inulin** — assessed separately (IJT 35(Suppl. 1):5-49, 2016 for the Sclerotium Gum group? — no. Inulin has its own QRT row with its own citation: Final report 09/2015 available from CIR). Confirm individually; do not assume it's in the microbial gums group.

**Xanthan Gum Crosspolymer** — appears in the QRT as a separate row immediately after Xanthan Gum, also Finding=S, also citing IJT 35(Suppl. 1):5-49, 2016. It is a distinct INCI name and requires its own packet even though the same assessment covers it.

---

## 7. Class-specific glossary

- **DS (Degree of Substitution)** — the average number of hydroxyethyl/hydroxypropyl/methyl groups per glucose monomer in a cellulose derivative. Not a safety metric; appears in supplier specs and the 1986 CIR report. Irrelevant to `regulatory_entries`.
- **MS (Molar Substitution)** — average number of moles of substituent per mole of anhydroglucose unit. Also not a safety metric.
- **HEC** — trade/abbreviation for Hydroxyethylcellulose; INCI is all-caps HYDROXYETHYLCELLULOSE.
- **CMC** — carboxymethylcellulose; INCI name is CELLULOSE GUM. Common confusion: CMC is a different INCI entry from the hydroxyalkyl variants.
- **Rheology modifier** — function descriptor meaning the ingredient changes flow behavior of a formulation; not an ingredient_class enum value.
- **Nonionic** — describes electrostatic character of polysaccharide thickeners (no charge at typical pH); they are compatible with anionic, cationic, and nonionic surfactants. Relevant to formulation context but not to regulatory classification.
- **GRAS** — FDA Generally Recognized As Safe status (food use). Xanthan Gum is GRAS; this supports safety plausibility but is NOT equivalent to a CIR cosmetic safety approval. Do not substitute GRAS for a CIR QRT finding in `regulatory_entries`.
- **Amended safety assessment** — CIR Expert Panel can issue amendments to prior assessments without a full republication in JACT/IJT. The amended 03/09 document is available from CIR directly; it does not have its own PMID. The QRT citation acknowledges both the amendment and the original report.

---

## 8. Example packet skeleton

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "HYDROXYETHYLCELLULOSE",
    "cas_number": "9004-62-0",
    "common_names": ["HEC", "Natrosol", "Hydroxyethyl cellulose"],
    "chemical_formula": null,
    "ingredient_class": null
  },
  "coverage_scope": ["cir"],
  "research_metadata": {
    "last_researched_at": "<current UTC ISO timestamp>",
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
      "title": "CIR Quick Reference Table (12/2017, revised 07/2018) — HYDROXYETHYLCELLULOSE row: Finding=S, Citation='Amended safety assessment 03/09 - Available from CIR JACT 5(3):1-59, 1986 (original report)'",
      "url": "https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf",
      "publication_date": "2018-07-01",
      "retrieved_at": "<current UTC ISO timestamp>",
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
      "assessment_date": null,
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Hydroxyethylcellulose | S | [no detail column entry] | Amended safety assessment 03/09 - Available from CIR JACT 5(3):1-59, 1986 (original report)",
        "page_reference": "QRT-122017revised072018.pdf, p. <N>",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char hex>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": [],
    "evidence_summary": "<1-3 sentence summary of high-MW polymer safety rationale>",
    "evidence_quality": "limited",
    "known_concerns": [],
    "known_benefits": [
      "Rheology modifier and viscosity-increasing agent",
      "High molecular weight prevents skin penetration",
      "CIR Expert Panel concluded safe as used in cosmetics"
    ]
  }
}
```
