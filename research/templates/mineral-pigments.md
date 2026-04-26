# Mineral Pigments — Class Template

**Status:** Formalized after 3 exemplars landed cleanly across Tranches 2–3:
- `mica.json` (CI 77019; pure colorant, FDA-anchored)
- `iron-oxides.json` (CI 77489/77491/77492/77499 umbrella; pure colorant, FDA-anchored, heavy-metal byproducts encoded)
- `zinc-oxide.json` (UV filter + colorant; FDA Part 352 + EU Annex VI dual-jurisdiction)

**Class definition:** Inorganic mineral substances used in cosmetics primarily for color or UV-protection function. Distinct from organic colorants (which use FDA Part 74 certified colors) and from synthetic pigments. Mineral pigments are **categorically exempt from FDA batch certification** under 21 CFR Part 73 Subpart C.

---

## 1. Identity rules

- `ingredient_class`: `mineral_pigment` for pure colorants (Mica, Iron Oxides). Use `uv_filter` for ingredients whose primary function is UV protection (Zinc Oxide, Titanium Dioxide), even when they also have colorant function.
- `cas_number`: usually well-defined (most mineral pigments are single inorganic compounds or well-characterized mineral phases). For umbrella INCIs that span multiple oxidation states or crystal forms (Iron Oxides), use the most-canonical CAS from the 21 CFR listing.
- `chemical_formula`: include if the mineral has a single stoichiometry (ZnO); leave `null` for variable-composition naturals (Mica is a complex aluminosilicate; the formula varies by deposit).
- `common_names`: include
  1. The INCI name
  2. The CI (Color Index) number where applicable (CI 77019 for Mica; CI 77891 for Titanium Dioxide; CI 77491/77492/77499 for Iron Oxides red/yellow/black)
  3. The chemical name (e.g., "Potassium aluminum silicate" for Mica)
  4. Common synonyms ("Flowers of Zinc")

---

## 2. CIR coverage triage — DEFAULT IS DROP

**Default action: drop `cir` from `coverage_scope`.**

CIR formally defers safety assessment of inorganic pigments and UV filters to FDA (which regulates them under 21 CFR as color additives or OTC drug actives). All 3 exemplars confirm CIR absence:

- Mica: not in any reviewed QRT (Sept 2020, Sept 2022) — defers to 21 CFR § 73.2496
- Iron Oxides: not in Sept 2022 QRT — defers to 21 CFR § 73.2250
- Zinc Oxide: not in 2017 or Oct 2024 QRT — defers to 21 CFR § 352.10(r)

**Verification rule:** Before dropping `cir`, do an alphabetical traversal of the QRT (newest version) to confirm absence. The negative finding is honest information worth documenting in `evidence_summary` ("CIR has not issued a safety assessment for [ingredient]; the ingredient is absent from the [date] QRT, as CIR formally defers to FDA for color additives / OTC drug-active ingredients").

**Exceptions — none identified yet.** If a mineral pigment IS found in a CIR QRT, that's worth flagging as a class-level discovery (might indicate the ingredient has additional non-pigment functions that pulled it into CIR scope).

---

## 3. FDA encoding (the load-bearing entry)

For pure colorants, use **21 CFR Part 73 Subpart C** — "Color Additives Exempt from Certification, Subpart C: Cosmetics":
- `jurisdiction: "fda"`
- `status: "approved"` (exempt from certification)
- Source URL: `https://www.law.cornell.edu/cfr/text/21/73.NNNN` or eCFR (`https://www.ecfr.gov/current/title-21/chapter-I/subchapter-A/part-73`)
- `source_type: "fda_listing"`
- `authority_level: "regulatory"`
- `support_origin: directly_stated`
- `support_specificity: ingredient_specific`
- `conditions`: usually `null` (Part 73 listings are typically unconditional "safe in cosmetics in accordance with good manufacturing practice"); BUT include any specific restrictions (e.g., Mica's eye-area approval is explicit; some Part 73 colorants are limited to non-eye-area use)

For UV filter mineral pigments, ALSO use **21 CFR Part 352 — OTC Sunscreen Drug Products**:
- `jurisdiction: "fda"`
- `status: "approved"` with concentration cap (e.g., Zinc Oxide § 352.10(r) up to 25%)
- Source URL: `https://www.govinfo.gov/content/pkg/CFR-2023-title21-vol5/xml/CFR-2023-title21-vol5-part352.xml`

**Heavy metal impurity specifications**: 21 CFR Part 73 listings include explicit numerical limits (lead, arsenic, mercury). Encode these as `byproducts` entries (see §6) when the spec is explicit, OR document in `known_concerns` when the spec is generic.

---

## 4. EU Annex IV (cosmetic colorants) — encode if directly verifiable, drop honestly otherwise

**EU Regulation 1223/2009 Annex IV** lists permitted colorants by CI number. The list is verifiable via `https://www.legislation.gov.uk/eur/2009/1223/annex/IV` (avoids CosIng JS-SPA limitation).

**Verifier substring-match gotcha** (Iron Oxides finding from Tranche 3): `verify_sources.py` requires the INCI name to substring-match in the source haystack. Legislation.gov.uk uses singular forms ("Iron oxide", "Iron Oxide Red") for what cosmetic INCI calls "IRON OXIDES" (plural). The verifier returns mismatch. **The honest response is to drop `cosing` from `coverage_scope`** rather than fake the verification, EVEN THOUGH the regulatory content is real. Document the EU coverage in `evidence_summary` so the information isn't lost.

This affects:
- Plural umbrella INCIs ("IRON OXIDES")
- Multi-CI INCIs where the regulation enumerates per-CI rows
- Any case where the regulation uses chemical names but the INCI uses a different format

When the verifier limitation is fixable (e.g., extending verifier to accept any `common_names` entry as alternative substring match — proposed in Iron Oxides agent report), this scope can be re-encoded honestly.

For UV filter mineral pigments, EU Annex VI is the relevant list:
- `jurisdiction: "cosing"`
- Source URL: `https://www.legislation.gov.uk/eur/2009/1223/annex/VI`
- Annex VI uses ingredient-specific entries (no umbrella issue) so verification typically succeeds
- Multi-entry encoding for non-nano vs nano forms (Zinc Oxide entries 30 and 30a; Titanium Dioxide entries 27 and 27a)

---

## 5. Coverage scope patterns

| Ingredient type | Standard scope |
|---|---|
| Pure colorant, single CI | `["fda", "pubmed"]` (Mica pattern — EU Annex IV would be there but verifier issue) |
| Multi-CI umbrella colorant | `["fda", "pubmed"]` (Iron Oxides pattern — verifier substring issue at umbrella level) |
| UV filter mineral pigment | `["cosing", "fda", "pubmed"]` (Zinc Oxide pattern — Annex VI verification works for ingredient-specific entries) |

**Predicted readiness gate behavior:** Will FAIL because the gate requires `{cosing, cir}` and most mineral pigments lack both. **This is correct, honest information** — products containing these ingredients can't get CIR-backed reassurance because no CIR review exists, and EU coverage drops when the verifier hits the substring issue. Don't paper over with `not_assessed`.

---

## 6. Heavy metal impurities — `byproducts` encoding

When the FDA 21 CFR listing carries explicit numerical heavy-metal limits, encode each as a separate `byproducts` entry:

```json
{
  "byproduct_name": "Lead",
  "byproduct_cas": "7439-92-1",
  "formation_process": "Raw material impurity from [iron ore / mica / mineral source] feedstocks",
  "detectable_on_label": false,
  "safety_threshold": "≤10 ppm",
  "typical_contamination_level": "Below FDA specification limit when sourced from compliant suppliers",
  "source_id": "src-fda-cfr-73-NNNN",
  "support_origin": "directly_stated",
  "support_specificity": "ingredient_specific"
}
```

Standard heavy metal limits for FDA Part 73 mineral pigments:
- **Lead**: ≤10 ppm (Iron Oxides) to ≤20 ppm (Mica)
- **Arsenic**: ≤3 ppm
- **Mercury**: ≤1 ppm to ≤3 ppm

These are NOT label-disclosed (`detectable_on_label: false`) — they're below ppm-level INCI declaration thresholds.

When the FDA spec is generic (Mica's spec lives in 21 CFR 73.1496(b) but applies to the drug-grade vs cosmetic-grade distinction), document in `known_concerns` rather than `byproducts`.

---

## 7. Known concerns — class-shared themes

Always consider:

1. **CIR has issued no safety assessment**:
   "CIR has not issued a safety assessment for [ingredient]; the ingredient is absent from all reviewed CIR Quick Reference Tables. CIR formally defers to FDA for color additives [or OTC drug-active ingredients]."

2. **Inhalation risk for spray formulations** (essential for UV filter mineral pigments; relevant for any powder-form colorant):
   - EU Annex VI Zinc Oxide entries 30 and 30a explicitly prohibit "use in applications that may lead to exposure of the end-user's lungs by inhalation"
   - Same for Titanium Dioxide entries 27 and 27a
   - Mica dust occupational exposure can cause pneumoconiosis

3. **Heavy metal impurities** — controlled by FDA Part 73 specifications; document the specific spec values

4. **Nano-form distinction** (UV filter mineral pigments): EU Annex VI treats non-nano and nano as separate entries with distinct physicochemical specifications (purity, crystalline structure, particle size, water solubility, permitted coatings). The 21 CFR 73 listings don't make this distinction — that's an EU-vs-US regulatory delta worth surfacing.

5. **Ethical sourcing concerns** (Mica from India/Madagascar — child labor) are a SUPPLY CHAIN issue, not a safety concern. Document as a separate concern category if at all; do NOT confuse with regulatory restrictions.

---

## 8. Known benefits

Common buckets:
- **Optical**: pearlescent shimmer, sparkle, brightening (Mica, Bismuth Oxychloride)
- **Color**: long-history pigment use across all cosmetic categories
- **UV protection**: broad-spectrum UVA + UVB (Zinc Oxide, Titanium Dioxide); higher concentration ceilings (25% ZnO; 25% TiO2) than any organic UV filter
- **Inert/non-absorbing**: minimal systemic absorption due to particle size
- **Multifunctional**: many double as anticaking agents, bulking agents, opacifiers
- **Eye-area safe**: Mica and Iron Oxides are explicitly approved for use in eye-area products under 21 CFR Part 73 (rare among colorants — most certified Part 74 colors have eye-area restrictions)

---

## 9. Source type discipline

- `fda_listing` for any FDA 21 CFR citation (Part 73 colorants, Part 352 sunscreens)
- `cosing_entry` for EU Annex citations via legislation.gov.uk
- `pubmed_study` for journal articles
- `cir_report` for any CIR document (rarely applicable for this class — but if you do find one, use this enum)

**NEVER use:** `journal_article`, `peer_reviewed_study`, `published_study`, `regulatory_document`, `industry_safety_assessment`. These are recurring agent inventions that fail Pydantic validation.

---

## 10. Multi-CI umbrella INCI handling

When the INCI name is plural or covers multiple Color Index entries (Iron Oxides covers CI 77489/77491/77492/77499):

**Recommended: KEEP the umbrella INCI as a single packet.** Do NOT split into per-CI packets. Reasoning:
- The umbrella INCI is the standard label form — splitting creates 4 packets that no product label actually references
- All four CIs typically share identical regulatory profiles
- Splitting 4x the maintenance cost without adding signal
- Per-CI detail can be rendered by the UI when product decks specify a single CI

Document the per-CI breakdown in `common_names` and `evidence_summary` so downstream rendering can recover specificity.

---

## 11. Schema gotchas

- All `byproducts`, `safety_thresholds`, `regulatory_entries` REQUIRE `support_origin` + `support_specificity` fields. Missing these is the #1 Pydantic validation failure for this class.
- `ingredient_class` enum check: `mineral_pigment`, `uv_filter`, `colorant` all exist; pick the closest match for the primary function.
- `byproducts` entries must include `formation_process` (use "Raw material impurity from [source]" for heavy metals).
- The `chemical_formula` field accepts `null` for variable-composition naturals — don't invent a formula for Mica.

---

## 12. When to STOP and ask

- If the ingredient appears in CIR QRT (rare for this class — flag as a class-level discovery)
- If the FDA Part 73 listing has been REVOKED or moved to Part 74 (certified) — that's a regulatory shift worth manual review
- If multiple CI numbers map to chemically different substances that should arguably be separate packets, surface the question rather than splitting silently
