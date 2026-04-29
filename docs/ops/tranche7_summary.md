# Grind Tranche 7 — Final Summary

**Status:** COMPLETE 2026-04-28 (mixed tranche; ~5 hr push including frontend agent in parallel).
**Branch:** `grind-tranche-7` (off clean `main` at `c072632`; PR #7 + #8 merged in prior session).
**Net corpus:** 267 → 273 packets (+6 net new; 1 critical refresh; 1 file deleted).

---

## Headline numbers

- **6 net-new packets** + 1 critical REFRESH (Rosmarinus 0.2% leave-on cap correction) + 1 deletion (canonical-slug consolidation)
- **Architectural deliverable: post-import verify hook** — resolves the 5-PR-recurring Codex P2 finding (PRs #5/#6/#7/#8). Default-on `--auto-verify` flag on both `import-research` and `batch-import-research`.
- **Frontend Round 1 shipped in parallel** via background agent: 3 user-facing UI improvements making honest-insufficiency visible
- **NEW failure mode discovered**: CIR QRT cap-omission (distinct from Scutellaria's column-swap)
- **Botanical-extract template extended** with 6 plant-part patterns observed across the corpus
- **409/409 tests pass; 0 audit errors; 0 projection drift; 273/273/273/273 alignment**
- **0 matrix changes** — 7th consecutive "no change" checkpoint

## Why this tranche has only 6 new packets

This was a **mixed tranche** by design (per Tranche 6 summary's recommendation): integrity infrastructure + UI improvements + research dispatches in parallel. Volume was not the goal — the post-import hook eliminated a recurring failure mode, the frontend updates made the corpus's architectural commitments visible to users, and the Rosmarinus refresh fixed a 6-day-old encoding error.

## The post-import hook — the big architectural deliverable

**Problem** (Codex flagged 5 times across PRs #5/#6/#7/#8): packets are added/refreshed via `import-research` or `batch-import-research`, but `web/verification.json` is not regenerated, so per-source verification entries drift out of sync. Symptom: ingredient pages render without verification badges OR with stale per-source IDs.

**Fix** (commit b7915f0): added `--auto-verify/--no-auto-verify` flag to both commands, default-on. After every successful import (skipping no-op and rejected snapshots), invokes `verify_sources.py` for that packet's stem to regenerate `web/verification.json`.

**Implementation**:
- `_run_verify_for_packet(stem, quiet)` invokes `docs/ops/scripts/verify_sources.py --packet <stem>` via subprocess with 120s timeout. Best-effort — never blocks import.
- `_packet_stem_from_inci(inci, packet_path)` derives the verify_sources `--packet` stem from path (preferred) or INCI slug (fallback). 4 unit tests cover the derivation logic.
- import-research command: `--auto-verify/--no-auto-verify` flag, default enabled. Skips on no-op and rejected snapshots.
- batch-import-research command: same flag, same skip logic. Tracks verify_run / verify_skipped counts in the summary.

**Validated end-to-end during sub-batch 15**: every packet had its verification entry auto-generated:
- aloe-barbadensis-flower-extract: `verified_archived`
- arctium-lappa-root-extract: `unverifiable_legacy` (correct — pubmed only)
- houttuynia-cordata-extract: `unverifiable_legacy` (correct — pubmed only)
- oryza-sativa-bran-extract: `verified_live`
- passiflora-edulis-seed-oil: `verified_archived`
- rosa-canina-fruit-oil: `verified_archived`
- rosmarinus-officinalis-rosemary-leaf-extract: `verified_archived`

**The recurring per-PR Codex P2 pattern is structurally eliminated.** Future PRs shouldn't see this finding again.

## Frontend Round 1 — shipped in parallel

Three user-facing UI improvements landed via background agent (commit bb1b703):

1. **InsufficientHeadline reframe + evidence_summary fix**. When `regulatory_entries` is empty, the headline is no longer apologetic ("no regulatory assessment found" → suggests defect). New copy: **"No regulator has issued a verdict on this ingredient."** Plus the packet's `evidence_summary` now renders below the headline (was lost in the old empty-regulatory-entries path). Test cases: Aqua, Parfum, Alcohol, Bakuchiol, Hedera Helix.

2. **Length-based variant rendering for `known_concerns`**. Long marketing-vs-evidence claim-checks (≥200 chars) render as full editorial paragraph blocks with left-rule treatment; short soft-signal entries (<200 chars) as compact bullets. Test cases: Bakuchiol (5 long entries), Cellulose Gum (1 short), Saccharum Officinarum (mixed).

3. **Per-source `VerificationBadge` on `SourceCard`**. Surfaces verification status (`verified_live`, `verified_archived`, etc.) per source, derived from `excerpt_checks[].verification.status`. Reuses the existing `getVerificationLabel` color branches for consistency. Test cases: Methylparaben (Live + Archived), Limonene (Live + Document match), Aqua (no badges — has zero excerpt_checks, correct).

**Three excellent design-polish calls by the agent** (worth highlighting):
- **Threshold defense (200 chars)**: rather than tuning to retroactively justify the brief's wrong assumption about Cellulose Gum being "short" (it's 345 chars), honored the spec.
- **Aqua restraint**: didn't fabricate a per-source badge when verification entry has zero excerpt_checks. F5E3 doctrine applied to UI.
- **Reused getVerificationLabel color branches**: per-source pill and aggregate-sentence color always agree. Single source of truth.

## Sub-batch 15 detail

### Critical refresh (1)

- **Rosmarinus Officinalis (Rosemary) Leaf Extract** REFRESH (canonical-slug rename + critical correction). The original sub-batch 1 packet (deleted in this commit) encoded `status: approved` with generic "non-sensitizing" qualifier — **MISSING the 0.2% leave-on cap that the Final Report (Fiume et al. 2018) explicitly imposes**. New packet correctly encodes `restricted` + `max_concentration: 0.2` + `safety_thresholds` for `leave_on@0.2%`. The QRT abbreviation hides the cap; the FR cross-check catches it. **Architectural surface area**: this is the SECOND class of CIR QRT data-quality issue, distinct from Scutellaria's column-swap.

### Botanicals (4)

- **Aloe Barbadensis Flower Extract** (CIR SQ; same 50 ppm anthraquinone cap as Leaf Extract — CIR applies leaf-derived condition to flower too despite anthraquinones being concentrated in leaf rind/latex. **NEW pattern: "conservative-cross-preparation"**)
- **Houttuynia Cordata Extract** (CIR Scientific Literature Review Dec 2025 — assessment in flight, no Tentative/Final Report yet; encoded as `not_assessed` with refresh-watch trigger. Aristolactam concern flagged but distinguished from oral aristolochic acid I; embryotoxicity in vitro signals; SFDA injectable suspensions disambiguated from topical use)
- **Arctium Lappa Root Extract** (CIR not assessed — burdock seed oil IS covered by 2017 fatty oils group, but root extract is NOT. **NEW pattern: "plant-part split-COVERAGE"**)
- **Oryza Sativa (Rice) Bran Extract** (CIR S unconditional, 2006 amended group; CAS=null because 3 sources conflict — honest discipline; brightening claim qualified to purple-glutinous cultivars + fermented preparations only)

### Plant oils (2)

- **Rosa Canina Fruit Oil** (CIR S 2017 plant-oils mega-report; "natural retinoid" claim quantified as ~0.4 ppm vs pharmaceutical tretinoin 250-1000 ppm — 600-2500x more concentrated. **NEW pattern: "cross-group-citation drift"** — Fruit Oil → 2017 mega-report; sibling preparations → 2022 Rosa group SQ)
- **Passiflora Edulis Seed Oil** (CIR S 2017 plant-oils mega-report; ~70% linoleic acid — highest LA oil in corpus. Refresh-watch: active CIR Edible Oils Draft Report scheduled March 2026)

## Architectural finding: NEW failure mode — CIR QRT cap-omission

Distinct from Scutellaria's column-swap (Tranche 5):

| Pattern | Failure mode | Detection signal |
|---|---|---|
| **Scutellaria** | QRT row attributes Finding to wrong ingredient | QRT findings contradict FR for the same ingredient |
| **Rosmarinus (NEW)** | QRT row drops numerical cap into generic SQ qualifier | QRT shows SQ + qualifier-only condition; FR has numerical cap |

**Both motivate the same operational rule** (QRT-vs-FR cross-check) but require different audit detection.

**Logged**: `deferred_judgment/2026-04-28-cir-qrt-cap-omission-rosmarinus.md` with proposed audit script architecture (parallel to `audit_phase0_pmids.py`). Estimated scope: 30-60 candidate packets matching the structural signal (status + qualifier-only condition + null max_concentration + empty safety_thresholds).

## Botanical-extract template: 6 plant-part patterns documented

The corpus has now generated enough botanical examples to formalize six observed patterns:

| Pattern | Examples |
|---|---|
| **1. Within-species split-verdict** | Calendula, Pyrus Malus, Scutellaria, Rosmarinus |
| **2. All-parts-safe** | Vitis vinifera, Cucumis sativus |
| **3. Across-species split-verdict** | Aloe (A. barbadensis SQ vs others UNS in same group) |
| **4. Conservative-cross-preparation** | Aloe Barbadensis (leaf-derived 50 ppm cap on FLOWER) |
| **5. Plant-part split-COVERAGE** | Arctium lappa (Seed Oil S; Root Extract NO coverage) |
| **6. Cross-group-citation drift** | Rosa canina (different preps in different group reports) |

Template now warns: **"Don't assume sibling preparations share the same verdict just because they're the same species."**

## Architectural meta-finding update: bounded-audit-script pattern is REPEATABLE

Tranche 6 demonstrated the cycle (PMID-fabrication discovery → audit script → targeted refresh). Tranche 7 reuses the cycle for a NEW failure mode (QRT cap-omission). Two audit scripts share the same template:

```
1. Filter packets matching a structural signal
2. For each, fetch authoritative source
3. Compare claimed vs actual
4. Bucket findings (pass / mismatch / drift / non-applicable)
5. Identify actionable refresh candidates
```

This is becoming the standard **"detect a research-quality bug class → audit script → targeted refresh"** loop. Should be part of standard pre-launch sprint deliverables.

## Watch list status (post-Tranche-7)

| Item | Status |
|---|---|
| **verify_sources.py post-import hook** | 🟢 RESOLVED in Tranche 7 (5-PR-recurring P2 eliminated) |
| **Phase-0 PMID-audit pass** | Resolved Tranche 6 |
| **Methylparaben SCCS miscitation** | Resolved Tranche 5 |
| **TiO2 nano-form sub-scope** | Closed at checkpoint #5 |
| **Captcha-class fetcher hardening** | Still queued for pre-launch sprint |
| **Verifier substring-match limitation** | Substantive fix landed PR #5+#6 |
| **🟡 SCCS PDF URL drift** | Still queued; resolve in Tranche 8 |
| **🟡 EU Reg 2023/1545 source-availability gap** | Pre-launch sprint |
| **🔴 NEW: Phase-0 QRT cap-omission audit pass** | Tranche 8 candidate (high priority per aging policy) |
| **🟡 NEW: Houttuynia refresh trigger** | CIR SLR Dec 2025 → Tentative/Final 2026-2027 |
| **🟡 NEW: Plant-Derived Edible Oils CIR Draft Report** | March 2026 panel; affects ~10 packet refresh-watch |
| **🟢 OBSERVED: Anti-cellulite botanical CIR-coverage gap** | Arctium Root joins Hedera Helix; firmly established research-prioritization signal |
| **🟢 OBSERVED: "Famous-paper hallucination tell" pattern** | Operational signal for future audits |

## Templates state (8 formalized; 1 updated this tranche)

| Template | Samples | Status |
|---|---|---|
| `amino-acid.md` | 5+ | Formalized (Tranche 2) |
| `botanical-extract.md` | 22+ | Formalized (T2); UPDATED this tranche with 6 plant-part patterns + new QRT cap-omission failure mode |
| `plant-oil.md` | 10+ | Formalized (T2) |
| `ferments.md` | 4 | Formalized (T3) |
| `fragrance-allergens.md` | 8+ | Formalized (T3) |
| `mineral-pigments.md` | 3 | Formalized (T4) |
| `peptides.md` | 3 | Formalized (T4) |
| `hydrolyzed-protein.md` | 2 | Formalized (T5) |
| `preservatives.md` | many | Formalized (Phase 0); QRT-versions registry pointer (T3) |

## F5E3 doctrine validation

Tranche 7 stress-tested F5E3 across 6 new packets + 1 refresh:

- **Rosmarinus (load-bearing test)**: F5E3 says "structured signals only — status + max_concentration drive tier; conditions text is descriptive prose." When the FR has a 0.2% leave-on cap, that's a structured signal → `status: restricted, max_concentration: 0.2`. The "non-sensitizing" qualifier in the QRT is descriptive prose (correctly placed in conditions text). The original packet got this exactly wrong by treating the qualifier as the only signal. New packet gets it right.
- **Aloe Flower (conservative-cross-preparation)**: 50 ppm anthraquinone cap is a structured signal → `status: restricted, max_concentration: ... (in conditions text since the cap is per-anthraquinone-impurity, not per-ingredient concentration)`. Correctly encoded.
- **Rosa Canina ("natural retinoid" framing)**: marketing claim → known_concerns. Quantified the dose disparity (~0.4 ppm vs 250-1000 ppm pharmaceutical) so the claim isn't dismissed but is calibrated.
- **Passiflora (refresh-watch)**: notes the active CIR Edible Oils Draft Report (March 2026) without changing current encoding. Method-freeze discipline.

F5E3 doctrine continues to hold operationally.

## Honest no-coverage / verified-absence cases (3 in Tranche 7)

- **Houttuynia Cordata Extract** (CIR SLR Dec 2025; encoded as `not_assessed` with refresh-watch trigger)
- **Arctium Lappa Root Extract** (CIR not assessed — root extract uncovered while seed oil IS covered; coverage_scope `["pubmed"]` only)
- (Aloe Flower, Rosa Canina, Passiflora, Oryza, Rosmarinus all have CIR coverage)

## Side improvements committed

- Removed orphan `rosmarinus-officinalis-leaf-extract` entry from `web/verification.json`
- Deleted `web/data/rosmarinus-officinalis-leaf-extract.json` (canonical-slug supersedes)

## What's NOT done (future work, queued)

- **Phase-0 QRT cap-omission audit pass** (NEW from Tranche 7)
- **SCCS PDF URL drift in fragrance-allergens template** (still queued)
- **EU Reg 2023/1545 source-availability gap** (verifier needs archive.org fallback)
- **Methodology page expansion** (Frontend Round 1b — surface watch-list aging policy + audit infrastructure + deferred_judgment archive in user-facing methodology)
- **Plant-part siblings UI** (Frontend Round 2)
- **Class-template surface route** (Frontend Round 2)

## Time spent

- Post-import hook implementation + tests + smoke: ~30 min
- Frontend agent dispatch (parallel) + review: ~5 min orchestration; ~30 min agent wall time
- Sub-batch 15 dispatches (parallel) + landings: ~6 min wall time (7 agents)
- Sub-batch 15 close-out (cleanup + import + alignment): ~15 min
- Botanical template update + deferred_judgment entry: ~20 min
- Matrix checkpoint #7 + this summary: ~30 min
- **Total: ~3 hr** (mixed tranche; integrity infrastructure took 30 min for outsized impact)

## Branch state

- 3 commits since `c072632` (Tranche 6 wrap to main):
  - `b7915f0` (post-import hook)
  - `bb1b703` (frontend Round 1)
  - `3e1c210` (sub-batch 15 + Rosmarinus refresh + template + deferred_judgment + cleanup)
- Tests green; web build clean; corpus integrity verified
- Ready for: open PR #9 against main from `grind-tranche-7`

## Honest meta-reflection

**Three architectural lessons compounded this tranche:**

1. **Mixed-tranche sequencing works.** Doing the post-import hook FIRST eliminated a 5-PR-recurring failure mode that would have shown up immediately on sub-batch 15's PR. The hook validated end-to-end with ZERO Codex P2 risk on this PR. Sequencing matters: integrity infrastructure → research → wrap, in that order.

2. **The bounded-audit-script pattern is now a project standard.** Two scripts (PMID-fabrication, proposed QRT cap-omission) follow the same template. This pattern will likely repeat — anytime the watch-list aging policy surfaces a class-level finding, the response is to write a script, not a one-off manual fix.

3. **Frontend agent worked beautifully in parallel.** No coordination issues. The agent's design discipline (threshold defense, F5E3 applied to UI, single-source-of-truth color mapping) matched the project's architectural commitments. Backend-and-frontend in parallel is the right pattern when the work surfaces don't overlap.

**Strategic question for Tranche 8**: with the post-import hook eliminating the 5-PR Codex finding pattern, the next priorities are:
- Run the QRT cap-omission audit (the next bounded audit script)
- Frontend Round 1b: methodology page expansion (link to deferred_judgment, surface audit infrastructure)
- More research dispatches (the corpus backlog still has 200+ ingredients)

I'd recommend Tranche 8 do the QRT cap-omission audit FIRST (per aging-policy discipline — items survived 0 checkpoints, but the finding is fresh and audit-then-grow worked well in T6).

Co-author trail: 1 frontend agent + 7 sub-batch-15 research agents + audit script (no LLM); orchestration by Claude Opus 4.7. All commits carry `Co-Authored-By: Claude Opus 4.7`.
