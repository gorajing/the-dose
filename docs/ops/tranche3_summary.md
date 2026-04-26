# Grind Tranche 3 — Final Summary

**Status:** COMPLETE 2026-04-25 (single-day push, ~9 hours including rate-limit recovery).
**Branch:** `grind-tranche-3` (off `main` at `ffd078b`).
**Net corpus:** 143 → 241 packets (+98). Soft target hit (100-120); ~2x prior 50-packet floor.

---

## Headline numbers

- **98 packets net-new** across 10 sub-batches (5 NEW PATTERNS + 5 propagation)
- **400/400 tests passing** (was 400 at tranche start; no test-count delta = no regression)
- **241 static pages** in web build (up from 153)
- **9 "verify don't trust" agent corrections** caught (CAS typos, fabricated FDA refs, inverted exemplar premises, schema field mistakes — agent integrity discipline holding)
- **3 new class templates formalized**: ferments.md, fragrance-allergens.md (this tranche); plus refinements to preservatives.md (QRT-versions registry pointer)
- **3 honest-insufficiency exemplars** seated (Aqua, Parfum, Alcohol — foundational triad illustrating "absence of evidence is honest information")
- **0 matrix changes** (3rd consecutive "no change" checkpoint — matrix continues to perform as designed)

## Sub-batch breakdown

| Sub-batch | Count | Theme | Notable |
|---|---|---|---|
| 1 | 10 | pure propagation, fastest momentum | 5 amino acids + 4 plant oils + Panax ginseng |
| 2 | 10 | ceramides + ferments NEW PATTERN + inorganic | Leuconostoc as ferment exemplar; Bifida + Saccharomyces composite |
| 3 | 10 | schema-fix stress test | 10 packets exercise multi-entry encoding hard (IPBC: 5 entries) |
| 4 | 10 | peptides NEW PATTERN + propagation | Palmitoyl Tetrapeptide-7 sets peptide pattern |
| 5 | 10 | mixed cleanup | 10 packets — TRANCHE 3 PRIOR-FLOOR HIT (50/50) |
| 6 | 10 | mid-tranche schema-fix re-test | Avocado + Olive oils, 2 sugar polyols, methylpropanediol |
| 7 | 10 | momentum push | Myristyl Myristate + 8 + Styrene/Acrylates (rate-limit recovery) |
| 8 | 10 | broader corpus cleanup | Sorbitan Stearate, Decyl Glucoside, Madecassic Acid, ferment 4 |
| 9 | 10 | fragrance_allergen NEW PATTERN + Iron Oxides + honest-insufficiency | Limonene exemplar + 4 propagation; Iron Oxides; **Aqua** |
| 10 | 10 | final fragrance allergens + botanicals + completeness | Inflata gap-fill; Eugenol/Coumarin/Benzyl Benzoate/Hexyl Cinnamal; **Parfum + Alcohol** |

## NEW PATTERNS established (5)

1. **ferment** (sub-batch 2 → formalized after sub-batch 8) —
   `research/templates/ferments.md` covers Patterns A/B/C/C-2: class-share CIR,
   substrate-specific CIR, no CIR coverage, parent-CIR-explicitly-excludes-substrate
   trap (Lactobacillus + Pumpkin atypical-substrate case)
2. **peptide** (sub-batch 4) — Palmitoyl Tetrapeptide-7 + Palmitoyl Pentapeptide-4
   exemplars; template formalization deferred until 3+ samples (have 2; need 1
   more in next tranche)
3. **fragrance_allergen** (sub-batch 9 → formalized mid-tranche) —
   `research/templates/fragrance-allergens.md` covers EU Annex III + SCCS/1459/11
   umbrella encoding; prehapten vs prohapten distinction; 8 verified entry
   numbers; multi-functional exception list (Benzyl Salicylate/Alcohol/Benzoate)
4. **mineral_pigment refinement** (Iron Oxides as exemplar #2 alongside Zinc Oxide)
   — confirms "CIR defers to FDA" pattern for inorganic pigments; multi-CI
   umbrella INCI keeps single packet rather than splitting; heavy-metal
   impurities in `byproducts` per 21 CFR 73.2250 spec
5. **honest-insufficiency category** (Aqua + Parfum + Alcohol) — first packets
   to land at UNKNOWN admissibility with empty `regulatory_entries` BY DESIGN.
   Each illustrates a different "why no verdict" reason: universal solvent (Aqua),
   undefined trade-secret mixture (Parfum), regulator structurally deferred
   (Alcohol). Useful as methodology-page exemplars for the public site.

## Templates formalized (3)

- `research/templates/ferments.md` — 4 exemplars validate the class
  (Leuconostoc/Bifida/Saccharomyces composite/Lactobacillus + Pumpkin)
- `research/templates/fragrance-allergens.md` — 5 exemplars validate
  (Limonene/Linalool/Geraniol/Citral/Citronellol) + Limonene's draft template
  content
- `research/templates/preservatives.md` — updated to point at canonical
  `docs/ops/cir_qrt_versions.md` registry instead of hardcoding 2017/2018 URL

## Major discoveries (in dispatch order)

| # | Discovery | Impact |
|---|---|---|
| 1 | Lactobacillus/Pumpkin "atypical substrate" CIR exclusion | Pattern C-2 added to ferments.md |
| 2 | CIR Apple-Derived split verdict (21 SQ + 5 Insufficient in same group) | Plant-part QRT row gotcha; agents must match the right row |
| 3 | Calendula whole-plant=I vs Flower=S in same species | Same plant-part gotcha |
| 4 | Iron Oxides verifier substring-match limitation (umbrella INCI) | Watch list item; affects multi-CI umbrella INCIs |
| 5 | Prehapten vs Prohapten distinction (Eugenol enzymatic vs Limonene bottle-stage) | Encoding split documented in fragrance-allergens.md §5 |
| 6 | Citronellol cross-agent divergence (hydroperoxide encoded per direct PMID vs SCCS Table 13-6 non-prehapten classification) | Both encodings honest; documented as judgment call |
| 7 | CIR-defers-to-FDA pattern (Iron Oxides + Zinc Oxide) | Encoding pattern; class signal for future mineral_pigment template |
| 8 | Inverted exemplar premise (Glabra existed; Inflata was the gap) | Plan correction; Inflata moved to sub-batch 10 |
| 9 | CIR's structural ethanol punt (deferred to denaturant safety in 2008) | Honest-insufficiency case study |
| 10 | Coumarin SCCS/1538/14 doesn't exist (agent caught the prompt error) | Fragrance allergen template guidance updated |

## F5E3 doctrine validation (real cases tested)

Tranche 3 stress-tested F5E3 across 98 new packets:

- **Fluff cases** (~30): all "safe when formulated to be non-irritating" type
  cases correctly rendered as `status: approved, conditions: null`
- **Real conditional rules** (~25): IPBC's 5 cosing per-product-type entries,
  EU Annex III labeling thresholds, FDA 21 CFR 73.2250 heavy-metal impurities,
  paraben pediatric-use restrictions — all `status: restricted` with structured
  conditions
- **Edge case**: Citronellol agent encoded hydroperoxide byproducts based on
  direct PubMed evidence even though SCCS Table 13-6 doesn't classify it as a
  prehapten. Both encodings defensible — the matrix doesn't choose between
  them; both are honest research calls

F5E3 doctrine continues to hold operationally.

## Honest no-coverage / verified-absence cases (15+)

Sub-batch 9 + 10 alone added the foundational triad:
- **Aqua** (CIR has not assessed; not a defect — water doesn't trigger CIR review)
- **Parfum** (undefined trade-secret mixture; no chemistry to verdict)
- **Alcohol/Ethanol** (CIR explicitly DEFERRED to denaturant safety in 2008)

Plus all 5 fragrance allergens dropped CIR (verified absent across multiple QRT
versions); Algae Extract umbrella dropped CIR; multiple ferment packets without
CIR coverage; Madecassic Acid mirroring Madecassoside; Diethylhexyl
Syringylidenemalonate; Inulin Lauryl Carbamate; Polyvinyl Alcohol; Glyceryl
Polyacrylate (CIR Tentative Report); etc.

The "drop scope rather than fake it" rule is now demonstrably the corpus's
default behavior under research pressure.

## Side improvements committed

- `.gitignore`: added `web/data/*.db` (build artifact, not for tracking)
- `docs/ops/tranche3_plan.md`: pre-staged sub-batch 9-10 candidates mid-tranche
- `docs/ops/matrix_checkpoint_log.md`: appended checkpoint #3 entry (no matrix
  changes; 3rd consecutive)

## What's NOT done (future work, queued)

- **peptide.md template** (Palmitoyl Tetrapeptide-7 + Pentapeptide-4 established
  the pattern; need 3+ samples; add 1 more in tranche 4)
- **mineral_pigment.md template** (Iron Oxides + Zinc Oxide established the
  CIR-defers-to-FDA pattern; need 1 more — possibly Mica or CI-numbered pigment)
- **Refresh existing hyaluronate packets** (still queued from tranche 2)
- **Verifier `verified_absence` gate state** (still queued from tranche 2)
- **Verifier `common_names` substring-match alternative** (new from tranche 3 —
  Iron Oxides finding)
- **Slug-alias CAS-variant support** (still queued from tranche 2)
- **Update remaining 10 template files** to point to cir_qrt_versions.md
  (only preservatives.md done this tranche)
- **Methodology page exemplars** for honest-insufficiency category (Aqua/Parfum/
  Alcohol) — would teach users WHY some ingredients have no verdict

All tracked across commit messages; none blocking.

## Time spent

- 10 sub-batch dispatches (100 agents total, mostly parallel): ~6 hours wall
  time including rate-limit recovery
- Verification + import + commits: ~1.5 hours cumulative (some sub-batches
  required schema-fix re-imports for agent encoding errors)
- Templates + docs: ~1 hour (ferments.md + fragrance-allergens.md + checkpoint)
- Final summary: ~30 min

**Total: ~9 hours of focused work** (~1 hour over Tranche 2's 8-hour budget;
98 packets vs 50 = ~95% more output for ~12% more time → meaningful efficiency
gain, mostly from template-driven propagation working at scale).

## Branch state

- 11 commits since `e5a5fe2` (the sub-batch 8 pre-stage from Tranche 3 start)
- Pushed to `origin/grind-tranche-3`
- Tests green; web build clean; no untracked work outside expected snapshot
  artifacts
- Ready for: open PR for grind-tranche-3 → main

## Honest meta-reflection

Three things genuinely satisfying about this tranche:

1. **Convergent encoding through prompt constraints alone**. The fragrance
   allergen sub-batch (9) demonstrated that 5 independent agents can arrive at
   structurally identical encoding without seeing each other's output, when
   the prompts share enough constraints (F5E3 + class hint + reference exemplars).
   The lock+cipher pattern was overkill for well-regulated classes — useful
   learning.

2. **Honest insufficiency as a first-class category**. Aqua, Parfum, and Alcohol
   are arguably the MOST important packets in this tranche. They demonstrate
   that the directory's architecture refuses to fake coverage. A corpus that
   could't admit "we don't know" wouldn't earn trust on the things it does
   know.

3. **9 agent corrections caught in flight**. Each one was a moment where the
   research integrity discipline could have failed silently — CAS typos,
   fabricated regulatory references, inverted exemplar premises, schema field
   mistakes. The agents caught all of them and surfaced them honestly. The
   "research is produced outside the app; the app validates at the boundary"
   architecture is doing exactly what it was designed to do.

One thing I'd do differently: the Coumarin agent prompt cited SCCS/1538/14 as a
standalone Coumarin opinion. The agent verified no such opinion exists. Should
have spot-checked SCCS reference numbers in dispatch prompts — but the agent
caught it, which is the point of the architecture.

Co-author trail: 100+ Sonnet research agent dispatches; orchestration by Claude
Opus 4.7. All commits carry `Co-Authored-By: Claude Opus 4.7`.
