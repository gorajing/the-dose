# Grind Tranche 2 — Final Summary

**Status:** COMPLETE 2026-04-23 (overnight push from 2026-04-22 evening).
**Branch:** `grind-tranche-1`.
**Net corpus:** 93 → 143 packets (+50). Target hit (50/50).

---

## Headline numbers

- **50 packets net-new** across 5 sub-batches
- **398/398 tests passing** (was 390 at tranche start, +8 new aggregation tests)
- **143 static pages** in web build
- **Source verification gate**: 88 verified_live + 21 verified_document + 20 verified_archived + 8 unverifiable_legacy + 1 partial = 138 verified (5 packets pending re-gate from late-tranche imports)
- **0 regressions** from schema-fix work; all prior packets still pass gate

## Sub-batch breakdown

| Sub-batch | Count | Theme | Notable |
|---|---|---|---|
| 1 | 10 | direct-template fits | Discovered UNIQUE constraint via benzyl/benzoic |
| 2 | 8 | amino acids + humectants | Glycine → amino_acid template; Hydrolyzed HA refresh trigger |
| 3 | 10 | esters, alkanes, salicylates, niche | December 2025 QRT discovered (THA agent) |
| 4 | 10 | botanicals, ceramides, plant_oil setter | Glycyrrhiza + Simmondsia as new pattern setters; Aloe SQ with anthraquinone limit |
| 5 | 12 | inorganic salts, synthetic polymers, hydrocarbons | First UNS (Alcohol Denat); first FDA-anchored (Mica, Petrolatum) |

## Schema fix landed mid-tranche (commit e531efa)

The architectural finding from sub-batch 1 — `UNIQUE(snapshot_id,
ingredient_id, jurisdiction)` blocks legitimate multi-entry encodings —
was resolved in a ~2.5 hour focused effort between sub-batches 2 and 3:

- Migration `6b89edce0875`: drop the snapshot UNIQUE constraint
- Aggregation logic in `apply_admissibility_to_snapshot`: collapse N
  snapshot entries → 1 projection entry per (jurisdiction) using
  most-restrictive rule (banned > restricted > approved > not_assessed)
- 8 new unit tests covering the aggregation behavior
- Backfill: benzyl-alcohol + benzoic-acid re-encoded with multi-entry
  structure
- ProductType enum extension: added `oral` (enables benzoic-acid oral
  cap to score correctly)

Decision doc: `docs/specs/2026-04-22-schema-fix-decision-doc.md`.

## Templates + documentation work

- `research/templates/amino-acid.md` — formal class template after 4
  amino acid packets validated the W3.2 lock+cipher pattern
- `docs/ops/cir_qrt_versions.md` — captures the 3 known CIR QRT
  versions (2017/2018, Sept 2022, Dec 2025) with provenance and
  preference order
- `docs/ops/matrix_checkpoint_log.md` — appended checkpoint #2 entry
  (no matrix changes)

## Pattern-setting packets (W3.2 propagation)

Tranche 2 established 2 new class patterns (alongside Glycine which
established amino_acid in sub-batch 2):

1. **botanical_extract** — Glycyrrhiza Glabra Root Extract (sub-batch 4
   wave 1). Structural prior for Rosmarinus, Aloe, future Centella.
2. **plant_oil** — Simmondsia Chinensis Seed Oil (sub-batch 4 wave 2).
   Structural prior for future Argania, Ricinus, Persea Gratissima, etc.

Both produced rich propagation briefings analogous to Glycine's
amino_acid handoff.

## Major discoveries (in dispatch order)

| # | Discovery | Impact |
|---|---|---|
| 1 | UNIQUE constraint blocks multi-entry per jurisdiction | Schema fix landed (e531efa) |
| 2 | September 2022 CIR All Conclusions QRT exists | Runbook QRT anchor stale; cir_qrt_versions.md authored |
| 3 | December 2025 CIR QRT exists (intermittently) | Operational truth: Sept 2022 is practical newest |
| 4 | 9 post-2018 CIR publications surfaced | Pattern is now solid evidence; runbook update queued |
| 5 | First UNS verdict (Alcohol Denat denaturant-dependent split) | F5E3-compatible encoding |
| 6 | First FDA-anchored packets (Mica, Petrolatum) | `fda` coverage scope path validated |
| 7 | Multi-jurisdiction packet (Petrolatum: CIR + FDA + EU) | Schema-fix multi-entry support exercised in production |
| 8 | Verified-absence gate state needed | Logged as gate-architecture concern |
| 9 | Multi-CAS aliasing concern | slug_aliases doesn't track CAS variants |
| 10 | Class-drift in cross-agent dispatches (ceramide-eop) | Dispatch protocol lesson; explicit "use SAME class" required |
| 11 | en-dash bug in norm_citation | Fixed in commit 9340f75 |
| 12 | Pre-decisional CIR pipeline state (Polyacrylate Crosspolymer-6) | Refresh trigger pattern documented |

## F5E3 doctrine validation (real cases tested)

Tranche 2 stress-tested F5E3 ("regulator prose stops elevating verdict
tier; structured rules in conditions, fluff in known_concerns") across
many real cases:

- **Fluff cases** (5): Isoceteth-20, Isododecane, Isodecyl Neopentanoate,
  Butyloctyl Salicylate, Behentrimonium Methosulfate — all "safe when
  formulated to be non-irritating" → status: approved, conditions: null
  rendering. ✓
- **Real conditional rules** (3): Aloe Barbadensis (50 ppm anthraquinone),
  Polyacrylamide (5 ppm acrylamide monomer), Petrolatum (EU Annex II
  refining-history exemption) → status: restricted, conditions populated. ✓
- **Mixed/borderline** (2): Potassium Phosphate (agent argued
  "non-irritating" is prescriptive vs descriptive — borderline), Alcohol
  Denat (denaturant-dependent split — clearly substantive). Both
  defensible per F5E3 rendering layer. ✓

F5E3 doctrine is operationally proven across the tranche.

## Honest no-coverage / verified-absence cases (4)

- **Ferulic Acid**: never CIR-assessed (verified absent from both
  2017/2018 and Sept 2022 QRTs). coverage_scope: ["pubmed"] only.
- **Polyglyceryl-3 Methylglucose Distearate**: hybrid molecule sits
  between two CIR group reports; neither covers by name.
  coverage_scope: ["pubmed"] only.
- **Dicaprylyl Carbonate**: CIR `not_assessed` (verified by direct
  alphabetical scan of QRT). Admissible CIR claim ("not assessed by
  CIR" is itself directly_stated). Surfaces verified-absence gate-
  architecture limitation.
- **Madecassoside**: isolated chemical constituent named in chemistry
  section of group report but not in scope. coverage_scope: ["pubmed"].

All four correctly handled per coverage_scope discipline (no papering
over with not_assessed; honest readiness failure expected for products
containing these).

## Side improvements committed

- `verify_sources.py` — Unicode dash normalization in `norm_citation()`
- `SourceType` enum — added `fda_listing` (with test pin update)
- `ProductType` enum — added `oral` (with test pin update)

## What's NOT done (future work, queued)

- **Refresh existing hyaluronate packets** to cite 2023 group report
  (sodium-hyaluronate.json + hyaluronic-acid.json still cite 2009 group)
- **Author botanical_extract.md template** (Glycyrrhiza established
  the pattern; formal template should land before sub-batch with more
  botanicals)
- **Author plant_oil.md template** (Simmondsia + Helianthus established
  the pattern)
- **`ingredient_class` enum extension** (add: solvent, ph_buffer,
  thickener_polymer, mineral_pigment, others as needed)
- **Update existing template files** to cite docs/ops/cir_qrt_versions.md
  rather than hardcoding the 2017/2018 URL
- **Verifier `verified_absence` gate state** for ingredients confirmed
  not in QRT
- **Slug-alias CAS-variant support** for multi-CAS-in-the-wild ingredients

All tracked across various commit messages; none blocking.

## Time spent

- Schema fix (planned + execution): ~2.5 hours
- 5 sub-batch dispatches (60 agents total, mostly parallel): ~3.5 hours
  wall time (much less actual coordination time)
- Verification + import + commits: ~1 hour cumulative
- Side fixes + templates + docs: ~1 hour
- Final summary + checkpoint: ~30 min

**Total: ~8.5 hours of focused work** (matches Jin's 8-hour budget).

## Branch state

- 50+ commits since `phase0-complete` tag
- Pushed to `origin/grind-tranche-1`
- Tests green; web build clean; no untracked work
- Ready for either: (a) Tranche 3 dispatch, (b) merge-to-main PR, (c)
  pre-launch sprint trigger if Jin decides corpus is ready

## Honest meta-reflection

The largest single-session output of the project so far. Three things I'm
genuinely satisfied with:

1. **The schema fix scope-correction**. Initial instinct was full Option
   B; reading the code revealed the projection layer's composite PK,
   which forced the smaller intermediate path (drop snapshot UNIQUE +
   aggregate at promote). 2.5 hours instead of an estimated full day.
2. **Class-template propagation working in practice**. Glycyrrhiza →
   Rosmarinus + Aloe; Glycine → Proline + Alanine + Serine + Threonine;
   Simmondsia briefing for future plant_oil packets. The W3.2 hypothesis
   is cashing out.
3. **No silent failures**. Every packet defect, every agent confusion,
   every encoding question got surfaced in commit messages or new docs.
   No swept-under-rug compromises.

One thing I'd do differently: the cross-agent class-drift on ceramide-eop
should have been prevented by tighter prompt language. Lesson logged in
commit ebf9812 + checkpoint #2.

Co-author trail: this entire night's autonomous push was Claude Code +
Sonnet research agents. All commits carry `Co-Authored-By: Claude Opus 4.7`.
