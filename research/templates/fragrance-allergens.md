# Fragrance Allergens — Class Template

**Status:** Formalized after 5 exemplars landed cleanly (Tranche 3, sub-batch 9): Limonene, Linalool, Geraniol, Citral, Citronellol — plus Benzyl Salicylate (sub-batch 6) which is a partial outlier.

**Class definition:** Pure fragrance ingredients listed in **EU Annex III of Regulation (EC) 1223/2009** with mandatory disclosure thresholds (0.001% leave-on / 0.01% rinse-off). The original 26-allergen list was expanded to ~80 substances by Regulation (EU) 2023/1545 (transition through July 2028 for new products).

---

## 1. Identity rules

- `ingredient_class`: `fragrance` (NOT a separate enum value — use the existing `fragrance` class)
- `cas_number`: usually well-defined (most fragrance allergens are single small molecules), but watch for racemic/enantiomer ambiguity (Limonene = 5989-27-5 d-/138-86-3 dl-/5989-54-8 l-)
- `common_names`: include INCI form, IUPAC where the ingredient is named in regulations that way, and any common non-INCI names

**Boundaries — what this template does NOT cover:**
- Fragrance ingredients NOT on Annex III (use `fragrance` class but no labeling threshold; drop cosing scope)
- RIFM-only assessed fragrance ingredients (no binding regulatory restriction; just industry safety opinion)
- Botanical extracts that contain fragrance allergens as constituents (those are botanical_extract class)

---

## 2. CIR coverage triage — DEFAULT IS DROP

**Default action: drop `cir` from `coverage_scope`.**

CIR explicitly defers fragrance-only ingredients to RIFM Expert Panel (REXPAN) and IFRA Standards. Most Annex III fragrance allergens have NO CIR row in any QRT version. Verified empirically across 5 exemplars (Limonene, Linalool, Geraniol, Citral, Citronellol — all absent in Sept 2022 + Oct 2024 + Dec 2025 QRTs).

**Exceptions — multi-functional fragrance allergens that DO have CIR:**
- **BENZYL SALICYLATE** — has a CIR FR778 (2019) standalone final report
- **BENZYL ALCOHOL** — has a CIR row (multifunctional preservative + fragrance)
- These are ingredients whose use extends beyond pure fragrance into preservation, solvency, etc., which triggers CIR review

**Verification rule:** Before dropping `cir`, do an alphabetical traversal of the QRT (newest version) to confirm absence. If you can demonstrate "ingredient X sits between A and B with no row," that's an honest negative finding worth noting in `evidence_summary`.

---

## 3. Standard regulatory encoding (2 entries)

For most fragrance allergens, encode 2 regulatory entries:

### Entry 1: SCCS (the umbrella opinion)
- `jurisdiction: "sccs"`
- `status: "restricted"` (the SCCS opinion classifies as a sensitizer requiring labeling)
- `source`: SCCS/1459/11 — "Opinion on Fragrance allergens in cosmetic products" (adopted 13-14 December 2011)
  - PDF URL: `https://health.ec.europa.eu/system/files/2021-08/sccs_o_073.pdf` (or look up via search if URL drifts)
  - Page reference: Table 13-1 starts page 106 — the table lists each allergen with its sensitization rating (++ to ++++)
  - All 26 original allergens are in this single PDF
  - `source_specificity: ingredient_specific` (the table row literally names the ingredient with CAS)
- Some ingredients (Citral SCCS/1666/24 in 2024) have *additional* per-ingredient SCCS opinions — encode those as separate sources or use the more recent one as the primary
- `support_origin: directly_stated`
- `support_specificity: ingredient_specific`

### Entry 2: EU Annex III (cosing — the regulation)
- `jurisdiction: "cosing"`
- `status: "restricted"`
- `source`: legislation.gov.uk mirror at `https://www.legislation.gov.uk/eur/2009/1223/annex/III` (avoids CosIng JS-SPA limitation — eats the JS rendering eats the data problem)
- `support_origin: directly_stated`
- `support_specificity: ingredient_specific`
- `conditions`: "Annex III Entry [N]: fragrance-allergen disclosure required (>0.001% leave-on / >0.01% rinse-off)" plus any peroxide quality spec for prehaptens
- The conditions field is for the RULE, not for evidence prose — keep tight (F5E3)

**Annex III entry numbers (verified — but always re-verify per ingredient):**
| Ingredient | Annex III Entry # |
|---|---|
| Citral | 70 |
| Citronellol | 72 |
| Geraniol | 78 |
| Linalool | 83 |
| Limonene (d-) | 88 (separate entries 167/168 for l-/dl- with peroxide cap only) |
| Benzyl Salicylate | 75 |

---

## 4. Safety thresholds (2 entries — labeling thresholds)

For each Annex III entry, encode TWO `safety_thresholds`:
1. `threshold_type: "leave_on"`, `value: 0.001` (preserve EU comma-decimal "0,001 %" verbatim in support_excerpt)
2. `threshold_type: "rinse_off"`, `value: 0.01`

Both are LABELING DISCLOSURE thresholds — not max-use caps. Above these, the ingredient name MUST appear on the product label even if part of "fragrance/parfum".

`support_origin: directly_stated`, `support_specificity: ingredient_specific`, source = the same EU Annex III source as the cosing regulatory entry.

---

## 5. Byproducts — hydroperoxide encoding for prehaptens

**Prehapten subset** (ingredients whose autoxidation products are the actual sensitizers, per SCCS Section 13.3 / Table 13-6):
- LIMONENE → limonene hydroperoxides
- LINALOOL → linalool hydroperoxides
- GERANIOL → geraniol hydroperoxides (also a *prohapten* — bioactivated by skin enzymes)
- LINALYL ACETATE
- ALPHA-TERPINENE

**Encode as a `byproducts` entry:**
```json
{
  "byproduct_name": "[Ingredient] hydroperoxides",
  "byproduct_cas": null,
  "formation_process": "Autoxidation: [ingredient] reacts with atmospheric oxygen on prolonged air exposure (opened formulations, partially used products), forming primary and secondary hydroperoxides. Pure (unoxidized) [ingredient] is non- or low-allergenic; the hydroperoxide oxidation products are the major skin sensitizers.",
  "detectable_on_label": false,
  "safety_threshold": null,
  "typical_contamination_level": "Variable; depends on age of formulation, packaging (air exposure), antioxidant content, and storage conditions.",
  "source_id": "src-pubmed-XXXXXXXX",
  "support_origin": "directly_stated",
  "support_specificity": "ingredient_specific"
}
```

**SCCS recommends a 10 ppm peroxide cap** for hydroperoxide-prone ingredients (Section 13.3) — note in `evidence_summary` if applicable.

**Non-prehaptens** (Citral, Citronellol per SCCS Table 13-6 classification): no hydroperoxide byproduct entry needed. EXCEPTION: if you find direct PubMed evidence that autoxidation products of the ingredient are the actual sensitizers (e.g., PMID 24673435 for Citronellol), the encoding is defensible — both Limonene-school and direct-PMID-school encodings are honest research calls. Document the basis.

**Critical schema gotcha:** byproducts entries REQUIRE `support_origin` and `support_specificity` fields just like regulatory_entries and safety_thresholds. The Pydantic validator will reject the packet if these are missing.

---

## 6. Authority levels

- SCCS opinions: `peer_reviewed` (regulatory body)
- EU Annex III: `peer_reviewed` (regulation; you can call it `regulatory` if that's an enum value, but `peer_reviewed` works)
- RIFM safety assessments (e.g., PMID 35940332 Geraniol 2022): `industry` (RIFM is industry-funded — be honest about this)
- Independent academic patch-test studies (e.g., Hagvall papers): `peer_reviewed`

---

## 7. Source type discipline

Use these enum values exactly:
- `cir_report` for any CIR document (assessment, QRT, tentative report)
- `cosing_entry` for legislation.gov.uk EU regulation pages OR direct CosIng entries
- `sccs_opinion` for SCCS opinions
- `pubmed_study` for PubMed-indexed journal articles

**NEVER use:** `journal_article`, `peer_reviewed_study`, `published_study`, `industry_safety_assessment`. These are recurring agent inventions that will fail Pydantic validation.

---

## 8. Coverage scope

Standard for prehapten allergens: `["sccs", "cosing", "pubmed"]`
- `sccs`: verified via SCCS/1459/11 (or per-ingredient opinion if newer)
- `cosing`: verified via legislation.gov.uk EU Annex III mirror
- `pubmed`: verified via patch-test or RIFM literature
- `cir`: dropped (verified absent) — exception for Benzyl Salicylate / Benzyl Alcohol etc.

**Predicted readiness gate behavior:** Will FAIL because the gate requires `{cosing, cir}` and CIR is missing. **This is correct, honest information** — products containing these ingredients cannot get CIR-backed reassurance because no CIR review exists. Don't paper over this with `not_assessed`.

---

## 9. Evidence quality

- `moderate` if at least 1 ingredient-specific patch-test study + RIFM assessment
- `extensive` only if multiple independent clinical studies AND RIFM AND SCCS standalone opinion
- Default to `moderate` for the 26 originally-listed allergens with full SCCS/1459/11 coverage

---

## 10. Known concerns — class-shared themes

Always consider including:
1. "Established sensitizer per SCCS/1459/11 (rating ++/+++/++++)"
2. "Mandatory ingredient declaration above 0.001% leave-on / 0.01% rinse-off per EU Annex III Entry [N]"
3. "Pre-oxidized [ingredient] is significantly more sensitizing than fresh material" (for prehaptens)
4. "Cross-reactivity with related fragrance allergens: [list]" (Geraniol ↔ Citral; Limonene ↔ Linalool through shared hydroperoxide chemistry)
5. "Reg (EU) 2023/1545 expanded the allergen list to >80 substances; transition period for new products through July 2028"

---

## 11. Known benefits

Keep tight — fragrance allergens have functional benefits but those are tied to their fragrance role, not safety. Examples:
- "Provides characteristic [citrus/floral/herbal] fragrance note"
- "Functions as flavor in addition to fragrance" (some allergens like Benzyl Alcohol are multifunctional)

---

## 12. When to STOP and ask

- If the ingredient appears in MULTIPLE Annex III entries (Limonene with d-/l-/dl- split; Citronellol with multiple CAS), encode the entry that matches the INCI naming convention. d-Limonene is the typical "Limonene" cosmetic INCI; flag the racemic/enantiomer ambiguity in `known_concerns`.
- If you cannot fetch SCCS/1459/11 (the URL drifts; the EU sometimes restructures the document repository), document the fetch failure rather than fabricating an excerpt.
- If the ingredient is on the expanded 2023/1545 list but NOT in the original 26, the SCCS/1459/11 won't cover it — look for newer SCCS opinions or RIFM-only sources.
