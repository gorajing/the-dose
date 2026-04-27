# Hydrolyzed Proteins — Class Template

**Status:** Formalized after 2 exemplars landed cleanly across Tranches 4–5:
- `hydrolyzed-wheat-protein.json` (HWP; multi-jurisdiction CIR + SCCS, 3500 Da MW cap, Cha no Shizuku epidemic)
- `hydrolyzed-soy-protein.json` (HSP; CIR-only, S unconditional, Yagami 2015 single case report)

**Class definition:** Heterogeneous mixtures of small peptides + free amino acids produced by partial enzymatic or acid hydrolysis of a source protein (wheat gluten, soy protein, collagen, oat protein, rice protein, etc.). Used in cosmetics for film-forming, hair conditioning, and moisturization claims. **NOT defined-sequence synthetic peptides** (use `peptides.md`); **NOT proteinogenic amino acids** (use `amino-acid.md`); **NOT hydrolyzed polysaccharides** like hydrolyzed hyaluronic acid or hydrolyzed starch (those are different chemistry, different class).

---

## 1. Identity rules

- **`ingredient_class: active`** — there is no `hydrolyzed_protein` enum value; use `active` per HWP+HSP precedent. (Both packets validate cleanly with this.)
- **`chemical_formula: null` is mandatory** — heterogeneous mixtures by definition lack a single formula. Do not invent one. Peptide template's "populate when defined" rule does NOT apply.
- **CAS handling**: hydrolyzed proteins typically have ONE primary CAS but may also have ECHA-grouped alternatives. Pick the most-cited primary; document alternates in source titles or `common_names`.
  - HWP: 70084-87-6 primary (4 valid CAS in ECHA)
  - HSP: 68607-88-5 primary (single CAS)
- **2-letter common-name acronym is useful matching aid**: HWP, HSP, HCP (collagen). Include in `common_names` to match real product labels.

---

## 2. CIR coverage triage — DEFAULT IS PRESENT

Unlike fragrance allergens (where CIR defers to RIFM), hydrolyzed proteins typically DO have CIR coverage. CIR's working pattern is to assess each protein source with its own Final Report:

- **Wheat**: CIR Final Report 6/2014 (`wheatp062014final.pdf`); 3500 Da MW cap; PMID 29761728 IJT 2018 republication
- **Soy**: CIR Final Report 9/2015 (`soypep092015final.pdf`); S unconditional; PMID 37269084 IJT 2023 republication

For new hydrolyzed-protein packets, the first lookup is always:
1. CIR QRT for `Hydrolyzed [Protein] Protein` row — find the FR PDF
2. Cross-check the FR PDF for the conclusion (especially if QRT shows SQ — see botanical-extract template's QRT-vs-FR cross-check rule)
3. Verify whether the FR is part of a class-aggregated assessment (multiple proteins per FR) or a single-protein FR

**The `support_excerpt` for class-grouped CIR FRs uses the BULLETED CONCLUSION list.** Both HWP (p. 11 of `wheatp062014final.pdf`) and HSP (p. 8 of `soypep092015final.pdf`) present the conclusion as a multi-ingredient list. Capture the full bulleted list in the excerpt so the verifier can match the exact ingredient name in context — paralleling the amino-acid template's group-FR pattern.

---

## 3. SCCS coverage triage — DEFAULT IS DROP (event-driven)

**The biggest architectural finding from comparing HWP and HSP**: SCCS coverage of hydrolyzed proteins is NOT class-driven. It is **event-driven** — triggered by epidemic-scale clinical events:

- **HWP got SCCS/1534/14** because of the Cha no Shizuku epidemic in Japan: >2000 cases of cosmetic-induced wheat allergy from a high-MW HWP-containing facial soap. SCCS/1534/14 imposed the 3500 Da mean MW cap (with no peptides >3500 Da).
- **HSP has NO SCCS opinion** because there's only ONE documented cosmetic-induced soy allergy case (Yagami 2015, PMID 26332460) — no epidemic, no SCCS review.

**Default for new hydrolyzed-protein packets**: drop SCCS scope. Only add `sccs` if a regulatory event has triggered review. Future hydrolyzed-protein packets (rice, oat, wheat-pea, almond, collagen, etc.) should default to `coverage_scope: ["cir", "pubmed"]`.

This also explains why the multi-jurisdiction CIR+SCCS lockstep convergence on the 3500 Da threshold (HWP, June 2014, both regulators independently) is special — it required the underlying clinical event to provoke parallel attention from both bodies. Do not expect the lockstep to be a class invariant.

---

## 4. Coverage scope patterns

| Ingredient | Standard scope |
|---|---|
| Hydrolyzed [Protein] with CIR coverage and no SCCS event | `["cir", "pubmed"]` (HSP pattern — typical) |
| Hydrolyzed [Protein] with CIR + SCCS regulatory event | `["cir", "sccs", "pubmed"]` (HWP pattern — exceptional) |

**`cosing` should ALWAYS be dropped** — hydrolyzed proteins are general-inventory ingredients, not Annex-listed. CosIng URLs are JS-rendered SPAs, can't be verified directly.

---

## 5. Status decision: `restricted` vs `approved`

**Decision rule**:
- **`restricted`** when the regulator imposes a hard formulation gate (HWP: ≤3500 Da MW cap is non-negotiable for compliance — high-MW HWP is non-compliant)
- **`approved`** when the regulator's verdict is unconditional (HSP: S unconditional, no MW restriction)

**Conditions field** encodes the formulation rule, NOT a concentration cap. HWP's conditions text encodes "Safe when peptides restricted to weight-average MW ≤3500 Da..." — `max_concentration: null`, the gate is *MW-distribution* not *concentration*.

`safety_thresholds[]` is **empty** for both exemplars. The MW-distribution rule lives in `conditions`, not as a `safety_thresholds` row. Hydrolyzed proteins don't typically have leave-on/rinse-off concentration caps — the safety question is allergenicity-by-MW, not dose-response.

`byproducts[]` is **empty** for both exemplars. Heterogeneous mixtures by definition, but no characterized contaminants of cosmetic concern documented in either CIR FR.

---

## 6. Heterogeneous-mixture concern as class invariant

**Always document in `known_concerns`**, even when CIR did not impose an MW restriction:

```
"Hydrolyzed [Protein] is a heterogeneous peptide mixture, not a defined chemical
substance. The label name conveys nothing about MW distribution, peptide-fraction
content, or hydrolysis method. Consumers cannot read MW from labels regardless
of whether CIR mandates a cap on the source ingredient."
```

This is a class-level transparency obligation. The HSP packet includes this concern even though CIR did not impose an MW cap (because HSP has no documented epidemic). This protects consumers who may extrapolate from HWP's cosmetic-allergy literature to other hydrolyzed proteins.

---

## 7. PubMed source pattern

Aim for 2-4 sources covering:
1. **Cosmetic-induced food-allergy case report or case series** — even when CIR says "no occurrences in literature." The HSP+Yagami 2015 case shows that case reports may post-date or be missed by formal CIR assessments. Include them in `known_concerns` proportional to scale (one case = caveat; thousands of cases = headline).
2. **Mechanism / MW-allergenicity literature** — the Chinuki / Hashimoto-Hill / Fukutomi cluster for HWP is the load-bearing case-series literature.
3. **CIR FR's IJT republication** (when available) — provides PMID anchor for the FR itself.
4. **Class-level review papers** (e.g., Verhulst 2016 on cosmetic protein contact urticaria) — use `support_specificity: class_specific` since these don't name the specific ingredient.

---

## 8. F5E3-specific gotchas for hydrolyzed proteins

1. **MW restriction belongs in `conditions`, not `safety_thresholds`.** HWP's 3500 Da cap is a formulation rule (qualitative — "use only ≤3500 Da peptides"), not a concentration threshold (quantitative — "use ≤X%").

2. **Allergenicity-mechanism narrative belongs in `known_concerns`.** The IgE-crosslinking mechanism, the photo-deamidation chemistry that creates the crosslinking epitopes, the MW-allergenicity correlation — all of this is consumer-facing context, not regulatory rule.

3. **Source-protein boundary**: each hydrolyzed protein has its own CIR FR (Wheat, Soy, Collagen, Rice, etc.) — DO NOT reuse source records across protein sources. The structural pattern reuses; the records don't.

4. **Marketing claims** ("hair-strengthening peptides," "skin film-forming amino acids") belong in `known_benefits` with calibration. The specific clinical evidence for these claims is usually thin; don't inflate.

5. **Use `pubmed_study` source_type, never `journal_article`.** Recurring agent invention; will fail Pydantic.

---

## 9. Schema gotchas

- All `regulatory_entries`, `safety_thresholds`, `byproducts` REQUIRE `support_origin` + `support_specificity` fields (universal Pydantic requirement).
- `chemical_formula: null` is the right value for the class — do NOT populate.
- For `safety_thresholds`: schema is `product_type/safe_concentration/threshold_source/threshold_date/source_id/support_origin/support_specificity` (NOT `threshold_type/value/unit/jurisdiction/rationale` — common Tranche 4 mistake).

---

## 10. Validation packets

- `research/hydrolyzed-wheat-protein.json` — exercises the multi-jurisdiction (CIR+SCCS) + restricted + MW-cap-in-conditions pattern
- `research/hydrolyzed-soy-protein.json` — exercises the CIR-only + approved + unconditional pattern + heterogeneous-mixture concern as class invariant

Together these define the encoding spectrum for the class.

---

## 11. Watchlist for future hydrolyzed-protein packets

- **Hydrolyzed Collagen** (HCP): expected CIR coverage; check for SCCS opinion (animal-source allergenicity = potential epidemic territory but no documented event)
- **Hydrolyzed Rice Protein**: gluten-free alternative; expected CIR-only
- **Hydrolyzed Oat Protein**: increasing in clean-beauty formulations; expected CIR-only
- **Hydrolyzed Almond Protein**: tree-nut allergy concern is real; check whether case reports trigger SCCS pattern like HWP

When 3+ samples accumulate, this template should be revisited to confirm/refine the patterns established here.

---

## 12. When to STOP and ask

- If the hydrolyzed protein has **multiple CIR FRs** (e.g., one for "Hydrolyzed [X] Protein" and a separate one for the parent "[X] Protein"), surface the question — which FR is binding for the cosmetic INCI?
- If the hydrolyzed protein appears in a **class-aggregated FR with substantively different verdicts per ingredient** (some Safe, some Insufficient), the QRT-vs-FR cross-check from botanical-extract template applies — don't trust the QRT row alone.
- If the underlying source protein is on the **FDA major food allergens list** (wheat, milk, egg, soy, peanut, tree nuts, fish, shellfish, sesame), document the food-allergy cross-route concern in `known_concerns` even if no cosmetic-allergy case has been reported — the precautionary signal is appropriate per FDA's broader allergen framework.
