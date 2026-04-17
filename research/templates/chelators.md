---
class: chelators
canonical_class_label: Chelating Agents
inci_class_examples: [DISODIUM EDTA, TETRASODIUM EDTA, TRISODIUM EDTA, DIPOTASSIUM EDTA, TEA-EDTA, TRIPOTASSIUM EDTA, TRISODIUM ETHYLENEDIAMINE DISUCCINATE, PENTETIC ACID, TETRASODIUM GLUTAMATE DIACETATE]
typical_ingredient_class_field: null
covers_approximate_pct_of_corpus: "3%"
---

## Class definition + boundaries

Chelating agents (also called sequestrants) are molecules that bind divalent and trivalent metal ions (Ca²⁺, Mg²⁺, Fe²⁺/³⁺, Cu²⁺, Zn²⁺) through multiple coordination bonds, forming stable, soluble complexes (chelates). In cosmetic formulations they serve two primary functions: (1) preventing metal-catalyzed oxidation that degrades actives, fragrances, and oils; and (2) enhancing the activity of antimicrobial preservatives by stripping metal ions that gram-negative bacteria (especially Pseudomonas) require for outer-membrane stability. Common use concentrations are 0.01–0.5%.

The `ingredient_class` field is `null` for chelators — CIR and other regulatory sources do not map them to any of the seven enumerated classes (active, emollient, humectant, preservative, surfactant, uv_filter, fragrance, colorant). Do not assign `preservative` even though chelators boost preservative efficacy; they are not themselves antimicrobial at cosmetic use concentrations.

Chelators are definitively in-class: EDTA salts (disodium, trisodium, tetrasodium, dipotassium, tripotassium, TEA-EDTA), EDDS-based compounds (trisodium ethylenediamine disuccinate), aminopolycarboxylate salts (pentetic acid/DTPA, citric acid can act as a chelator but is classified as an organic acid for TheDose purposes), phosphonate chelators (etidronic acid). Out of class: citric acid (organic acid), lactic acid (organic acid), tocopherol (antioxidant, not a metal chelator), polyphosphates used as thickeners. Ambiguous: sodium phytate acts as both a chelator and an antioxidant — classify by primary function in the specific formulation context.

## Common source targets

#### CIR

- **URL pattern:** `https://www.cir-safety.org/sites/default/files/QRT-122017revised072018.pdf`
- **What to expect:** The CIR 2002 group assessment (IJT 21(S2):95-142, 2002) covers EDTA and all its cosmetically-used salts. Every EDTA salt has its OWN row in the QRT (Disodium EDTA, Tetrasodium EDTA, Trisodium EDTA, Dipotassium EDTA, Tripotassium EDTA, TEA-EDTA, and EDTA itself). All rows show Finding=S with no conditions, citing IJT 21(S2):95-142, 2002. Each row is `ingredient_specific` because it names the specific salt.
- **Typical page range in QRT:** EDTA salts are alphabetically distributed: D-salts (Dipotassium EDTA ~p.46, Disodium EDTA ~p.47), EDTA itself ~p.52, T-salts (TEA-EDTA ~p.131, Tetrasodium EDTA ~p.133, Trisodium EDTA ~p.136, Tripotassium EDTA ~p.136)
- **`verification_method`:** `pdf_text`
- **`source_specificity`:** `ingredient_specific` (each QRT row names the specific salt)
- **Citation to use:** `IJT 21(S2):95-142, 2002`

For newer chelators NOT in the 2002 group assessment, CIR may have a separate final report PDF (e.g., Trisodium Ethylenediamine Disuccinate has its own 2023 CIR final report). In that case, use the final report PDF as the source, not the QRT.

#### CosIng

- **Annex-listed?** No — EDTA salts and most aminopolycarboxylate chelators are general-inventory ingredients in the EU, not Annex-restricted.
- **SPA limitation:** CosIng ingredient-specific URLs are JS-rendered SPAs. General-inventory ingredients (not Annex-listed) are unreachable by WebFetch.
- **Correct action:** Drop `cosing` from `coverage_scope`. Do NOT use `not_assessed` as a fig leaf for retrieval failure. This means chelator packets typically fail the readiness gate for the cosing scope — that is correct behavior.

#### SCCS

- **Likely to have an opinion?** Rarely. SCCS opinions exist for restricted or newly-evaluated ingredients. Standard EDTA salts at cosmetic concentrations have no SCCS opinion.
- **Search path:** `https://health.ec.europa.eu/publications/` — search for `SCCS opinion <ingredient-name>`. If no opinion exists, do not add `sccs` to `coverage_scope`.

#### PubMed

- **Typical yield:** 2–6 safety-relevant studies per EDTA salt. The 2002 CIR group assessment is sometimes cited in PubMed literature. Dermal absorption studies exist for EDTA but most show poor absorption through intact skin due to the high ionic polarity of the fully-dissociated molecule.
- **Useful search terms:** `"tetrasodium EDTA" cosmetic safety`, `"disodium EDTA" dermal absorption`, `EDTA chelator skin toxicity`
- **Known high-value PMIDs for this class:** The underlying 2002 CIR assessment is accessible as IJT 21(Suppl. 2):95-142 — useful as a secondary reference but it covers the class, not a single salt specifically.

## Typical regulatory verdict patterns

```
- CIR: approved (Finding=S, no conditions) — ~100% of EDTA salts covered by the 2002 group assessment
- CIR: approved (Finding=S, no conditions) — newer aminopolycarboxylate chelators (EDDS-based) tend to get similar outcomes in dedicated final reports
- SCCS: no opinion — typical for standard EDTA salts
- Known conflicts between jurisdictions: None typical. EU CosIng general inventory listing is consistent with CIR approval but unreachable via WebFetch.
```

Chelators in this class almost universally receive a clean CIR approval without conditions. The 2002 group assessment did not impose concentration caps or use restrictions for any of the EDTA salts. This is a strong prior, not a conclusion — verify the specific QRT row.

## Class-specific admissibility gotchas

**The EDTA-salt group assessment pattern.** The CIR QRT row for each EDTA salt (e.g., "Tetrasodium EDTA | S | [blank] | IJT 21(S2):95-142, 2002") is `ingredient_specific` because the row names the specific salt by its INCI name. The underlying group assessment PDF (IJT 21(S2):95-142, 2002) covers the whole class. When classifying claims:

- The QRT row for "Tetrasodium EDTA" → source `source_specificity: ingredient_specific` (the row is specific to this salt)
- Claim derived from that QRT row → `support_origin: directly_stated`, `support_specificity: ingredient_specific`
- A direct citation of the group assessment PDF (without a named QRT row) → `support_specificity: class_specific`, inadmissible for the specific salt's regulatory entry unless the PDF has a salt-specific section

In practice: use the QRT row as the primary source, not the assessment PDF directly. The QRT row gives you admissibility; the group PDF alone does not.

**Newer chelators without QRT rows.** Ingredients assessed after the QRT was compiled (e.g., Trisodium Ethylenediamine Disuccinate — CIR 2023 final report) will not appear in the QRT. Use the final report PDF directly; the CIR research command documents this pattern. These final reports are `ingredient_specific` if they name the ingredient in the title and throughout.

**`ingredient_class: null` is correct.** Do not assign `preservative` to chelators. The matrix does not have a `chelator` value and null is the correct answer.

**INCI salt name precision.** "EDTA" (the free acid) and "Disodium EDTA" are different QRT entries with different CAS numbers. Always use the exact INCI from the product deck or INCI database. Common mix-ups: some suppliers label "Tetrasodium EDTA" as "EDTA-4Na" or "Na4EDTA" — the INCI is "TETRASODIUM EDTA". Trade names go in `common_names[]`.

**Conditions field discipline.** The QRT rows for EDTA salts have blank Detail columns — no conditions. `conditions` must be `null` for these entries. Do not populate conditions with methodology commentary from the assessment.

## Known class edge cases

**EDTA (free acid, INCI: EDTA).** Also appears in the QRT with Finding=S, same citation. Distinct from its salts; CAS 60-00-4. Not a common cosmetic ingredient because the free acid form is poorly soluble at neutral pH — the salts are preferred. If encountered, the QRT row is `ingredient_specific`.

**TEA-EDTA (triethanolamine EDTA salt).** Alphabetized under "T" in QRT but the "T" stands for TEA (triethanolamine), not "Tetra-". Same group assessment citation. CAS 67401-50-7. Appears before Tetrasodium EDTA in the QRT (~p.131 vs ~p.133). Researchers sometimes confuse TEA-EDTA and Tetrasodium EDTA — they are distinct INCI entries.

**Trisodium Ethylenediamine Disuccinate (Trisodium EDDS).** A "green chemistry" alternative to EDTA salts, biodegradable due to the S,S-stereoisomer configuration. It is NOT covered by the 2002 EDTA group assessment — it has its own 2023 CIR final report. The source for this ingredient is the 2023 final report PDF, not the QRT. This is the prototypical example of a newer chelator requiring a dedicated CIR final report lookup.

**Pentetic Acid (DTPA, diethylenetriaminepentaacetic acid).** Structurally distinct from EDTA but functionally similar. Has its own QRT row (alphabetized under P — "Pentetic Acid | S | [blank] | IJT 27(S2):71-92, 2008"). Different citation from the EDTA salts. Sourced from a different group assessment.

## Class-specific glossary

- **Chelation constant (stability constant, log K)** — measures binding affinity for metal ions in solution; not a safety metric and not relevant to regulatory status. Do not cite chelation constants in safety claims.
- **Sequestration ratio** — marketing term for chelation efficacy; same as above, not a safety metric.
- **Trace heavy-metal scavenging** — describes the use-case function; not a regulatory claim.
- **"Cosmetic grade" EDTA** — supplier purity specification indicating absence of heavy-metal contaminants; not a regulatory status and not equivalent to CIR approval.
- **EDDS** — ethylenediamine-N,N'-disuccinic acid; the parent acid of Trisodium Ethylenediamine Disuccinate. The S,S-stereoisomer is biodegradable; the R,S and R,R isomers are not. CIR 2023 covers the S,S-isomer specifically.
- **Aminopolycarboxylate** — the chemical class that includes EDTA, EDDS, DTPA/Pentetic Acid, and their salts. Used in CIR group assessment titles.
- **Etidronic acid / HEDP** — a phosphonate chelator, not an aminopolycarboxylate. Distinct CIR assessment (Final report 3/2017). Not covered by IJT 21(S2):95-142.

## Example packet skeleton

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "TETRASODIUM EDTA",
    "cas_number": "64-02-8",
    "common_names": ["Tetrasodium edetate", "EDTA tetrasodium salt", "Na4EDTA"],
    "chemical_formula": "C10H12N2Na4O8",
    "ingredient_class": null
  },
  "coverage_scope": ["cir", "pubmed"],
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
      "title": "CIR Quick Reference Table (12/2017, revised 07/2018) — TETRASODIUM EDTA row: Finding=S, Citation=IJT 21(S2):95-142, 2002",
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
      "assessment_date": "2002-01-01",
      "source_id": "src-cir-qrt",
      "support_origin": "directly_stated",
      "support_specificity": "ingredient_specific",
      "support_excerpt": {
        "excerpt_text": "Tetrasodium EDTA | S | [blank] | IJT 21(S2):95-142, 2002",
        "page_reference": "QRT-122017revised072018.pdf, p. 133",
        "extraction_method": "pdf_text",
        "excerpt_hash": "<16-char deterministic hex hash of excerpt_text>"
      }
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": [],
    "evidence_summary": "<1-3 sentence summary of chelator function and CIR safety outcome>",
    "evidence_quality": "limited",
    "known_concerns": [],
    "known_benefits": [
      "Chelates divalent metal ions (Ca2+, Mg2+, Fe2+, Cu2+) to improve formulation stability and preserve actives",
      "Enhances preservative efficacy by sequestering metal ions required by gram-negative bacteria",
      "CIR Expert Panel concluded safe as used in cosmetics (IJT 21(Suppl. 2):95-142, 2002)"
    ]
  }
}
```
