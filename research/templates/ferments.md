# Ferment / Lysate / Ferment Filtrate — Class Template

**Status:** Formalized after 3 exemplars landed cleanly (Tranche 3, sub-batches 2 & 6).

**Exemplars:**
- `leuconostoc-radish-root-ferment-filtrate.json` (preservative; class-share CIR via radish-root group)
- `bifida-ferment-lysate.json` (active; PubMed-only, no CIR)
- `saccharomyces-camellia-sinensis-leaf-cladosiphon-okamuranus-rice-ferment-filtrate.json` (active composite; substrate-CIR as `document_specific`)

A 4th sample (`lactobacillus-pumpkin-ferment-extract`) is in flight at template-formalization time. Re-validate this template after that lands.

---

## Identity rules

Ferment INCI names follow patterns like:
- `<MICROBE>/<SUBSTRATE> FERMENT FILTRATE` (e.g., LEUCONOSTOC/RADISH ROOT FERMENT FILTRATE)
- `<MICROBE> FERMENT LYSATE` (e.g., BIFIDA FERMENT LYSATE)
- Multi-substrate composites: `<MICROBE>/<SUBSTRATE-1>/<SUBSTRATE-2>/.../<SUBSTRATE-N> FERMENT FILTRATE`

**`cas_number`: null** — ferments are mixtures, not defined small molecules. Do not invent one.

**`chemical_formula`: null** — same reason.

**`ingredient_class`** is NOT uniform. Decide by use claim:
- `preservative` if marketed primarily as a natural preservative (Leucidal-style)
- `active` if marketed as a skin-conditioning / barrier / anti-aging ingredient
- `humectant` only if there's strong evidence for water-binding as the primary function
- Default to `active` if uncertain — most modern ferments are positioned as actives.

**`common_names`**: include
1. The trademarked product name when known (Leucidal Liquid, Hadasei-3, etc.)
2. The descriptive INCI name with normal title-case
3. Any well-known synonym

---

## CIR coverage triage

Three patterns to expect — pick one based on what the QRT actually says:

### Pattern A: Class-share CIR group exists for the substrate
Example: Leuconostoc/Radish Root Ferment Filtrate is one of 7 radish-root-derived ingredients in `TR_RadishRoot_122021.pdf` (finalized 06/2022).

When this exists:
- `coverage_scope`: `["cir", "pubmed"]`
- Source `source_specificity`: `ingredient_specific` (the composite IS explicitly listed in the assessment)
- Regulatory entry `support_specificity`: `ingredient_specific`
- `support_origin`: `directly_stated`
- Conditions: ONLY restriction rules (e.g., "safe when formulated to be non-sensitizing"), NOT prose like "safe as used"

### Pattern B: CIR covers an individual substrate but not the composite ferment
Example: Camellia sinensis-derived ingredients have a 2019 IJT CIR assessment, but the Saccharomyces/Camellia/Cladosiphon/Rice composite does not.

When this is the case:
- `coverage_scope`: `["pubmed"]` only — DO NOT include `cir` because we cannot verify CIR for THIS composite INCI
- Cite the substrate CIR as a PubMed source with `source_specificity`: `document_specific`
- `regulatory_entries`: empty list `[]` — the substrate CIR does not directly assess THIS composite

### Pattern C: No CIR coverage at all
Example: Bifida Ferment Lysate is not in any CIR QRT.

When this is the case:
- `coverage_scope`: `["pubmed"]`
- `regulatory_entries`: `[]`
- Note in `known_concerns`: "No CIR safety assessment on file as of [QRT date]"

### Pattern C-2: Parent CIR exists but explicitly excludes the substrate variant — TRAP
Example: `LACTOBACILLUS/PUMPKIN FERMENT EXTRACT` — the CIR Lactobacillus Ferment Ingredients TR (June 2025) covers exactly 4 standard-substrate ingredients (Lactobacillus Ferment, Lactobacillus Ferment Filtrate, Lactobacillus Ferment Lysate, Lactobacillus Ferment Lysate Filtrate) and explicitly states that atypical fermentation substrates produce their own distinctly-named INCI ingredients **outside the assessment's scope**.

When this is the case:
- DO NOT cite the parent CIR as covering the composite INCI
- `coverage_scope`: `["pubmed"]` (no `cir` — the parent CIR doesn't cover this INCI)
- `regulatory_entries`: `[]`
- Note in `known_concerns`: "CIR Lactobacillus Ferment Ingredients assessment ([date]) explicitly excludes atypical-substrate variants such as this one"
- This rule generalizes: if the substrate appears in the INCI name (e.g., `LEUCONOSTOC/RADISH ROOT`, `LACTOBACILLUS/PUMPKIN`, `SACCHAROMYCES/RICE`), check whether the substrate is in the parent CIR's explicit scope. If not, treat as Pattern C with the explicit exclusion note.

---

## PubMed source pattern

Aim for 2–3 PubMed sources covering:
1. **Mechanism / efficacy** — what does the ferment do biologically? (gene expression, antioxidant, antimicrobial)
2. **Clinical or in vivo** — RCT or human-skin study if available
3. **Composition / manufacturing** — what's actually in the filtrate? (Leuconostoc had a particularly important one identifying the ACTUAL antimicrobials as salicylic acid + DDA salts, not bacterial peptides — this is the kind of myth-busting evidence that elevates a ferment packet)

If only review papers are available (`source_specificity: class_specific`), call that out in `evidence_quality`: `limited`.

---

## Known concerns — class-shared themes

Always include at least these where applicable (use exact wording where appropriate):

1. **No CIR coverage flag** (when applicable):
   "No CIR safety assessment on file as of [QRT version date]"

2. **Mixture variability**:
   "Ferment-derived complex mixture — exact composition may vary by manufacturer and fermentation conditions"

3. **In vitro dominance** (when applicable):
   "In vitro evidence predominates; long-term in vivo safety data are limited in public literature"

4. **Sensitization risk** (when applicable):
   - For radish/plant-substrate ferments: "Sensitization potential flagged in CIR review — requires formulation-level verification"
   - For yeast/bacterial-substrate ferments: "Residual [yeast/bacterial] proteins could pose sensitization risk in individuals with [allergy] (theoretical, not documented in literature)"

5. **Marketing-vs-mechanism gap** (case-by-case): If the marketing positioning is "fermentation-derived peptides" but actual analysis shows the active is something else (Leuconostoc case), flag this honestly.

---

## Known benefits — patterns

Keep claims tied to the cited PubMed evidence. Common buckets:

- **Antimicrobial / preservative** activity (preservative-type ferments)
- **Barrier-gene upregulation** (FLG, LOR, IVL, TGM1, AQP3 — active-type ferments)
- **Antioxidant** (often dose-dependent against multiple radical types)
- **Anti-inflammatory** (cytokine reduction: IL-8, TNF-α)
- **Glycation-end-product reduction** (newer ferments, e.g., Saccharomyces/Rice)
- **Clinical** (only when there's an actual RCT — name it with n=)

Do not pad the benefits list with marketing prose. Only what's grounded in cited sources.

---

## Evidence quality tiers

- `moderate` if there's at least 1 ingredient-specific CIR + 1 PubMed study, OR an RCT
- `limited` if only PubMed reviews / class-specific evidence
- `low` if only marketing material (avoid — use insufficient_data instead)

---

## Schema gotchas

- `byproducts: []` — ferments don't typically have manufacturing byproducts in the 1,4-dioxane sense. Leave empty.
- `safety_thresholds: []` — typical ferments don't have explicit dose-ceiling thresholds; if CIR cites a max-use concentration, encode it in `regulatory_entries.max_concentration` not `safety_thresholds`.
- `pubmed_pmids` should match the PMIDs in the actual `sources` list — don't drift.
- `source_type: pubmed_study` for journal articles. Never `journal_article`, `peer_reviewed_study`, or `published_study`.

---

## CIR QRT URL discipline

Use the most recent verifiable QRT version. As of 2026-04-25 the canonical references are documented in `docs/ops/cir_qrt_versions.md`. Do NOT invent a new URL. If your fetch returns 404, fall back to one of the documented versions and note the version date in the source title.

---

## When to STOP and ask

- If the INCI doesn't appear in ANY QRT version AND PubMed has fewer than 2 ingredient-specific results, this is `INSUFFICIENT_DATA`. Do not pad with class-level reviews to fake coverage.
- If the marketing material claims "ingredient X is safe" but you cannot find a CIR or peer-reviewed source supporting it, write the packet honestly with empty `regulatory_entries` and a `known_concerns` note about the lack of independent assessment.
