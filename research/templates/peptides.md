# Synthetic Peptides — Class Template

**Status:** Formalized after 3 exemplars landed cleanly across Tranches 3–4:
- `palmitoyl-tetrapeptide-7.json` (Pal-GQPR; CIR S unconditional, FR 2014)
- `palmitoyl-pentapeptide-4.json` (Pal-KTTKS / Matrixyl; CIR S unconditional, FR 2024)
- `acetyl-hexapeptide-8.json` (Argireline; CIR SQ;I with 0.005% cap, FR 2021)

**Class definition:** Synthetic peptides (3-8 amino acids) used as cosmetic actives. Includes palmitoyl-conjugated lipopeptides (matrikines like Pal-KTTKS, IL-6 inhibitors like Pal-GQPR) and acetyl-capped free peptides (SNAP-25 mimetics like Acetyl Hexapeptide-8).

**Class boundaries — what this template does NOT cover:**
- Hydrolyzed proteins (Hydrolyzed Soy Protein, Hydrolyzed Wheat Protein) — these are heterogeneous mixtures, separate class
- Proteinogenic amino acids (Glycine, Arginine, etc.) — covered by `amino-acid.md`
- Large-protein actives like growth factors (EGF, FGF) — separate class with biologic-drug regulatory complexity
- **Ambiguous**: Copper peptides (GHK-Cu, Acetyl Tetrapeptide-2) — treat under separate CIR copper-tripeptide assessments; some encoding overlap

---

## 1. Identity rules

**Three discipline points:**

1. **Trade name vs INCI sprawl.** Synthetic peptides have notoriously messy synonyms:
   - Argireline = Acetyl Hexapeptide-8 = Acetyl Hexapeptide-3 = Acetyl Hexapeptide-8 Amide = Acetyl Hexapeptide-24 = Acetyl Hexapeptide-24 Amide (5-to-1 synonym sprawl)
   - Matrixyl = Palmitoyl Pentapeptide-4 = Palmitoyl Pentapeptide-3 (legacy)
   - Pal-KTTKS = Palmitoyl Pentapeptide-4 (sequence shorthand)

   **Always use the current INCI as `inci_name`. Pile every synonym into `common_names`.** The product-matcher needs synonyms to match real labels (Argireline appears on labels; Acetyl Hexapeptide-8 also appears on labels — both must resolve to the same packet).

2. **Sequence shorthand belongs in `common_names`.**
   - Pal-KTTKS, Pal-GQPR, Pal-GHK, Ac-EEMQRR-NH2 — these aid product-deck matching
   - Single-letter amino acid codes (KTTKS = Lys-Thr-Thr-Lys-Ser) appear in research literature
   - Include both INCI form and sequence shorthand

3. **CAS specificity matters.** Many peptides have an amidated C-terminus (the form actually used in cosmetics) that carries a different CAS than the un-amidated form:
   - Acetyl Hexapeptide-8 Amide (cosmetic-grade): CAS 616204-22-9
   - Verify in the CIR Final Report — FRs always disambiguate via the Table 1 chemistry section

---

## 2. CIR coverage triage — three patterns

| Pattern | Example | QRT verdict | Encoding |
|---|---|---|---|
| Individual ingredient FR | Acetyl Hexapeptide-8 (FR 2021) | SQ or SQ;I | concentration cap → `max_concentration` + `conditions`, status=`approved` |
| Group FR with ingredient explicitly named | Pentapeptides (FR 2024) | S | unconditional, status=`approved`, conditions=null |
| Single-line QRT entry citing standalone FR | Palmitoyl Tetrapeptide-7 (FR 2014) | S | unconditional, status=`approved`, conditions=null |

**QRT page locations to expect:**
- Acetyl* peptides cluster on p. ~7-8 (Sept 2022 QRT)
- Palmitoyl* peptides cluster on p. ~187-188 (Oct 2024 QRT)

**CRITICAL: Always read the FR PDF directly when the QRT shows SQ or SQ;I.** The QRT Conclusion column is truncated; the full conclusion paragraph in the FR is what must go into `support_excerpt.excerpt_text`. (See also: `scutellaria-baicalensis-root-extract.json` discovered an apparent QRT data-entry error — the QRT row contradicted the Final Report. Cross-check the FR.)

---

## 3. Concentration caps and `safety_thresholds`

When CIR sets a concentration cap (Acetyl Hexapeptide-8 case at 0.005%):

```json
"regulatory_entries": [
  {
    "jurisdiction": "cir",
    "status": "approved",
    "max_concentration": 0.005,
    "conditions": "Safe in cosmetics in the present practices of use and concentration described in the safety assessment when formulated to be non-irritating; insufficient data to support safety at concentrations above 0.005% leave-on / 0.005% rinse-off (CIR Final Report April 2021).",
    ...
  }
]
```

The conditions field captures **both halves** of the SQ;I split — safe-below + insufficient-above. Keep tight (F5E3): the regulatory rule is what goes in conditions, not narrative about the mechanism.

For unconditional-S peptides, `max_concentration: null` and `conditions: null`. Don't pad.

`safety_thresholds[]` populate when CIR set a cap; leave empty otherwise. Encode leave_on and rinse_off separately if the FR distinguishes them; encode a single product-type-agnostic threshold if the FR gives one number.

---

## 4. Coverage scope

Standard for synthetic peptides: `["cir", "pubmed"]`
- `cir`: directly verified via QRT row + FR PDF cross-check
- `pubmed`: 2-4 ingredient-specific studies (mechanism, efficacy RCT, penetration)
- `cosing`: drop (JS SPA blocked for non-Annex peptides)
- `sccs`: drop (no SCCS opinions on cosmetic peptides as of 2026-04)
- `fda`: drop (peptides are cosmetics, not OTC drug actives — though Argireline-style products marketed as "Botox alternative" may attract FDA OTC-drug-claim scrutiny in extreme cases; document only if there's a documented FDA Warning Letter)

---

## 5. PubMed source pattern

Aim for 2-4 sources covering:
1. **Mechanism** — the biological rationale (e.g., Blanes-Mira 2002 for SNAP-25 mimetic; Lintner 2002 for matrikine pathway)
2. **Penetration** — does the peptide actually cross the stratum corneum at cosmetic doses? (e.g., Kraeling 2015 for Acetyl Hexapeptide-8)
3. **Efficacy clinical trial** — wrinkle reduction, barrier improvement, etc. (often industry-sponsored; flag this)
4. **Safety review** if available (CIR FR's PMID republication in IJT)

If only review papers (`source_specificity: class_specific`), call that out: `evidence_quality: limited`.

---

## 6. F5E3-specific gotchas for peptides

1. **Marketing claims belong in `known_benefits`/`known_concerns`, NEVER in `conditions`.** "Botox alternative" is a marketing framing → known_benefit. The Kraeling penetration tension is a known_concern. `conditions` is for the regulatory restriction text ONLY (e.g., the 0.005% cap and insufficient-data-above qualifier).

2. **Encode the mechanism-vs-evidence tension symmetrically.** When efficacy and penetration evidence point in opposite directions (Argireline pattern), the SAME study can appear in both arrays:
   - Kraeling 2015 → known_benefit (low systemic exposure is a safety positive)
   - Kraeling 2015 → known_concern (undermines the SNARE-mimetic claim at cosmetic doses)

   Both framings honestly trace to the same source.

3. **Don't flatten "N names = 1 chemical" into the INCI field.** The CIR FR cover memo explicitly states synonym sprawl; the readiness gate / importer / product-matcher need synonyms in `common_names` to match real product decks.

4. **Efficacy studies often use concentrations above the CIR-safe ceiling.** Blanes-Mira 2002 used 10%; typical research-grade RCTs use 5-10%; CIR-safe is 0.005%. Note this gap in `evidence_summary` — it's a real interpretive limitation that belongs in the receipt, not a packet-killing defect.

5. **Use `pubmed_study` source_type, never `journal_article` or `peer_reviewed_study`.** Recurring agent invention; will fail Pydantic.

6. **`byproducts[]` is empty for peptides.** Synthesis is GMP-grade SPPS (solid-phase peptide synthesis); no characterized byproducts of cosmetic concern in the CIR FRs. (If a future packet finds documented impurity concerns — e.g., trifluoroacetic acid residues from peptide cleavage — encode then; for now, expect empty.)

---

## 7. Evidence quality

- `limited` — palmitoyl peptides with 1-3 small RCTs and a single CIR FR (Tetrapeptide-7, Pentapeptide-4 baseline)
- `moderate` — when there's a dedicated CIR FR + multiple penetration/efficacy studies + significant published attention (Acetyl Hexapeptide-8 baseline)
- `extensive` — would require multiple independent clinical trials AND industry-independent safety assessments. None of the 3 exemplars hit this; rare for synthetic peptides

---

## 8. Source-record reuse pattern

**Unlike amino acids** (which share a single CIR group report and reuse source records), peptide packets do NOT share a single source record. Each peptide has its own FR (or its own QRT row citing its own FR). Reuse target: the **structural pattern** (FR PDF + QRT row + 2-4 PubMed studies), not the source records themselves.

When dispatching multiple peptides in a sub-batch, do NOT include "reuse source records from prior peptide" in the prompt — the source records are different by ingredient.

---

## 9. Schema gotchas

- All `regulatory_entries`, `safety_thresholds`, `byproducts` REQUIRE `support_origin` + `support_specificity` fields. Missing these is the #1 Pydantic validation failure.
- `ingredient_class`: always `active` for synthetic cosmetic peptides
- `chemical_formula`: optional; populate if the peptide has a defined formula (Acetyl Hexapeptide-8: C34H60N14O12S — yes, populate)
- `cas_number`: pick the cosmetic-grade form (usually amidated C-terminus); include un-amidated form in common_names if widely cited

---

## 10. Validation packet

Use `research/acetyl-hexapeptide-8.json` as the validation packet for this template. It exercises every non-trivial pattern:
- Concentration cap (0.005%)
- Populated conditions field
- Multi-source verification (FR + QRT + IJT republication)
- Mechanism-vs-evidence tension in known_benefits/known_concerns
- 5-to-1 synonym handling

---

## 11. When to STOP and ask

- If the peptide is a **growth factor or large-protein active** (EGF, FGF, IGF), this template doesn't apply — those have biologic-drug regulatory complexity (FDA biologic-vs-cosmetic line)
- If the peptide is a **copper peptide** (GHK-Cu, Acetyl Tetrapeptide-2 with copper), the regulatory profile crosses with copper-tripeptide assessments — verify both
- If you can't find the specific CIR FR PDF (cir-safety.org occasionally restructures URLs), use the QRT row only AND document the FR-fetch failure honestly in `evidence_summary` — don't fabricate the FR-level excerpt
- If the peptide is on the FDA's OTC drug list rather than cosmetic ingredient list, this template doesn't apply (e.g., scabicide peptides — none current)
