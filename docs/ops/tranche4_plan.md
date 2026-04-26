# Grind Tranche 4 — Dispatch Plan

**Branch:** `grind-tranche-4` (off `grind-tranche-3` at `7c38b44`; PR #5 still open and reviewable as-is)
**Start corpus:** 241 packets
**Target:** Continue forward momentum from Tranche 3. Soft target: 50-80 packets across 5-8 sub-batches. Hard floor: 30 (matches "tactical mini-tranche" cadence).
**Strategy:** Template-completion + coverage refresh + high-frequency botanical fills. Less new-pattern emphasis than Tranche 3 (most major patterns now established); more depth-completion.

## Strategic priorities (ordered)

1. **Complete pending templates** (peptide.md, mineral_pigment.md) — need 1+ more sample each
2. **Coverage refresh** for stale citations (hyaluronate group, methylparaben SCCS — both queued from Tranche 2)
3. **High-frequency botanical fills** (Scutellaria, Melia, Ocimum, Corallina at freq 5+ still pending)
4. **Honest-insufficiency expansion** — surface 1-2 more "no verdict" cases to round out the foundational triad
5. **Methodology page exemplars** — public-site work using Aqua/Parfum/Alcohol as teaching cases (deferred to web sub-batch)

## Sub-batch design

### Sub-batch 11 — template completion + hyaluronate refresh + botanical fills (10)

| INCI | Pattern | Notes |
|---|---|---|
| **Acetyl Hexapeptide-8** | **peptide template completion (3rd sample)** | Argireline; super-common; enables `research/templates/peptides.md` formalization |
| Sodium Hyaluronate | REFRESH | cite 2023 CIR Hyaluronates group (FR_Hyaluronates_062023.pdf); previously cited 2009 |
| Hyaluronic Acid | REFRESH | same group report |
| Hydrolyzed Hyaluronic Acid | REFRESH | same group report (this packet originally lacked CIR coverage; 2023 report adds it) |
| Scutellaria Baicalensis Root Extract | botanical_extract | rank 89, freq 8 — highest-frequency pending botanical |
| Melia Azadirachta Leaf Extract | botanical_extract | rank 159, freq 5 — neem leaf |
| Melia Azadirachta Flower Extract | botanical_extract | rank 158, freq 5 — neem flower |
| Ocimum Sanctum Leaf Extract | botanical_extract | rank 160, freq 5 — holy basil/tulsi |
| Corallina Officinalis Extract | botanical_extract | rank 161, freq 5 — coralline algae (sister to Chondrus) |
| Vitis Vinifera (Grape) Seed Extract | botanical_extract | rank 653, freq 1 — common antioxidant; resveratrol-adjacent |

**Dispatch strategy:** Acetyl Hexapeptide-8 gets the full peptide-template-validation prompt. Hyaluronate refreshes get coordinated prompts emphasizing the 2023 group report. Botanicals get the standard botanical-extract.md template flow with explicit plant-part QRT row gotcha guidance.

### Beyond sub-batch 11 — depending on time/quality

- **Sub-batch 12** — more peptides (Caprooyl Tetrapeptide-3, Acetyl Tetrapeptide-2) + more fragrance allergens from expanded 2023 list (Farnesol, Isoeugenol)
- **Sub-batch 13** — methylparaben SCCS refresh + more high-frequency cleanup
- **Sub-batch 14+** — methodology page exemplars (web work, separate from packet research)

## Templates to formalize this tranche

- **peptides.md** (after Acetyl Hexapeptide-8 lands; will have 3 samples: Tetrapeptide-7, Pentapeptide-4, Hexapeptide-8)
- **mineral_pigment.md** (Iron Oxides + Zinc Oxide + Mica already give 3 samples; can formalize standalone without dispatching new — defer to mid-tranche)

## Dispatch protocol

Same as Tranche 3:
1. Sequential sub-batch landings
2. Use prior packets as structural priors
3. F5E3 + coverage_scope honesty + multi-entry permission in every prompt
4. After each sub-batch lands: pytest, web build, commit + push
5. Don't formalize new templates until 3+ class samples validate

## What I'm watching

- **PR #5 reviewability**: any tranche 4 work stays on `grind-tranche-4`; #5 stays as-is
- **Verifier substring-match limitation** (Iron Oxides finding from Tranche 3): if another multi-CI/plural-INCI packet hits this in Tranche 4, escalate to gate-fix
- **Cross-agent class-drift**: same discipline as Tranche 3 — explicit "use SAME class as prior" in propagation prompts
