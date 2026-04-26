# Grind Tranche 4 — Final Summary

**Status:** COMPLETE 2026-04-25 (mini-tranche; ~3 hr push extending Tranche 3's 9-hr session).
**Branch:** `grind-tranche-4` (off `grind-tranche-3` at `7c38b44`; PR #5 stays reviewable).
**Net corpus:** 241 → 258 packets (+17 net; 30 packets imported across 2 sub-batches but 13 net-zero due to CAS-collision resolution + WATER phantom delete + Ceramide synonymy consolidation).

---

## Headline numbers

- **17 net-new packets** across sub-batches 11+12 (30 imports gross, 13 deleted/merged via integrity audit)
- **402/402 tests passing** (was 400 at tranche start; +2 regression tests for CAS-collision guard)
- **2 NEW class templates formalized** (`peptides.md`, `mineral-pigments.md`) — bringing total to 7
- **1 critical integrity bug fixed in production code** (`_resolve_identity` CAS-collision guard)
- **3 live data corruption cases resolved** (Glycyrrhiza Glabra orphan, WATER phantom, Ceramide 3↔NP synonymy)
- **0 schema validation failures on full corpus re-validation** (proves the import gate works)
- **0 projection drift** across 258 ingredients (proves the projection layer is consistent)
- **0 matrix changes** — 4th consecutive "no change" checkpoint; matrix continues stable across the Grind Phase

## Sub-batch breakdown

| Sub-batch | Count | Theme | Notable |
|---|---|---|---|
| 11 | 10 | template completion + hyaluronate refresh + botanicals | 2 NEW templates formalized; 5 "verify don't trust" agent corrections in this sub-batch alone (3 CAS typos, 1 marketing-blog hallucination, 1 upstream CIR QRT data error) |
| 12 | 10 | high-interest actives + completeness | Bakuchiol + Hydroxypinacolone Retinoate as high-leverage Show-Your-Work moats; Hydrolyzed Wheat Protein as first multi-jurisdiction CIR+SCCS lockstep |

## NEW class templates (2 — bringing total to 7)

1. **`research/templates/peptides.md`** — 3 exemplars validate (Palmitoyl Tetrapeptide-7, Palmitoyl Pentapeptide-4, Acetyl Hexapeptide-8). Covers: synonym sprawl, mechanism-vs-evidence tension, three CIR coverage patterns, F5E3 gotchas for marketing claims, validation packet (Acetyl Hexapeptide-8) with concentration cap encoding.

2. **`research/templates/mineral-pigments.md`** — 3 exemplars (Iron Oxides, Zinc Oxide, Mica). Covers: CIR-defers-to-FDA pattern, 21 CFR Part 73 encoding, heavy-metal byproduct discipline, multi-CI umbrella INCI handling, EU Annex IV vs verifier substring-match limitation.

**Pending**: `hydrolyzed-protein.md` (1 sample exists — HWP; need 1 more to formalize).

## Class boundary establishers (1)

- **Hydrolyzed Wheat Protein** — establishes the `hydrolyzed_protein` class boundary vs peptides:
  - 4 valid CAS numbers (heterogeneous mixture) vs 1 CAS for peptides (defined sequence)
  - `chemical_formula: null` mandatory vs populated for peptides
  - `conditions` encodes MW-distribution formulation rule (≤3500 Da) vs concentration cap
  - Allergy-mechanism safety vs dose-response safety
  - Load-bearing case-series via Cha no Shizuku epidemic
  - Status: `restricted` because high-MW HWP is non-compliant
  - **First multi-jurisdiction lockstep convergence**: CIR (June 2014) and SCCS/1534/14 (June 2014) independently arrived at SAME 3500 Da threshold

## High-leverage Show-Your-Work moats (2)

The packets that earn trust on high-interest actives by honestly examining marketing claims:

### Bakuchiol
- **CIR not assessed** (verified across 3 QRT versions); coverage_scope `["pubmed"]` only
- **5 marketing-vs-evidence caveats surfaced**:
  - "Hypoallergenic" claim challenged by 2 patch-test-confirmed contact dermatitis case reports (Malinauskiene 2019, Raison-Peyron 2020)
  - Retinol-equivalence claim qualified by Fanning 2024 systematic review finding "lacks methodologic rigor / high risk of bias"
  - Pregnancy-safety claim rests on absence of data, not positive evidence
  - Residual psoralen contamination QC concern from Psoralea corylifolia source plant
- Predicted UNKNOWN — correct (no regulator has issued a verdict)

### Hydroxypinacolone Retinoate (HPR / Granactive Retinoid)
- **CIR not assessed**; coverage_scope `["cir", "pubmed"]` (CIR not_assessed encoded)
- **5 caveats surfaced**:
  - "No irritation" marketing claim challenged by Veraldi 2015 showing 15.3% local side effects at 0.1% HPR (commercial products are 2-5x that)
  - FDA cosmetic/drug boundary risk (structure/function language has triggered Warning Letters across retinoid category)
  - **FDA Philippines Public Health Warning** (2024-1195) against The Ordinary Granactive Retinoid 2% Emulsion — international scrutiny signal
  - EU Reg 2024/996 vitamin A cumulative cap with no published HPR Retinol Equivalent factor (compliance gap)
  - Industry-sponsored evidence concentration (Estee Lauder, Grant Industries, Chinese R&D)

## Integrity audit (the big one)

Triggered by Jin's question after sub-batch 12: *"Data integrity is the moat of our business — how do we improve this overall process?"*

**The audit found real bugs:**

1. **🔴 CAS-based deduplication conflated genus-level extracts** — `_resolve_identity` in `import_ingredient_research.py` silently overwrote existing record's INCI when CAS matched but new INCI was unknown to DB. Confirmed cases:
   - Glycyrrhiza Glabra (id `bd20843e`) overwritten by Glycyrrhiza Inflata import (shared genus CAS 84775-66-6)
   - Ceramide 3 / Ceramide NP (true synonyms at CAS 178436-06-1) — orphan file on disk

2. **🔴 Phantom WATER record** in DB (no CAS, no last_researched_at, no research file). Likely Phase 0 fixture artifact. Products listing "Water" silently routed to no-research record.

3. **🟡 Audit treats honest-insufficiency as warnings** — 26 active_snapshot_empty_truth warnings, all by-design (Aqua, Parfum, etc.). Drown out actual bugs.

4. **🟡 Web build copies orphan packets** — `sync-packets.sh` is DB-unaware.

**Fixes landed (commit e04a147):**

- **CAS-collision guard added** to `_resolve_identity` with explicit IdentityConflictError + actionable resolution message (genus-CAS sharing → remove CAS; true synonymy → add to common_names)
- **2 regression tests** in `test_import_and_assess_flow.py::TestCASCollisionGuard`
- **WATER phantom deleted** + slug-alias `water` → `aqua` added
- **Glycyrrhiza Glabra re-imported** as new separate record (Inflata kept, Glabra has its own record now)
- **Ceramide 3 → Ceramide NP** consolidated (modern naming canonical; obsolete file deleted)

**Post-fix integrity state:**
- 0 CAS collisions on disk
- 0 orphan files (was 2)
- 0 phantom DB records (was 1)
- 25 audit warnings (was 26 — all remaining are honest-insufficiency by design)
- 258 packets / 258 DB records / 258 web/data files — full alignment

**Also discovered**: latent bug where importer doesn't NULL OUT existing CAS when packet's CAS is null. Worked around manually for Inflata. **Not fixed in this commit** — single-line follow-up for next code-touching commit.

## Process retro — agents are doing safety work the orchestrator should do

**Pattern across Tranche 4**: 11+ "verify don't trust" agent corrections caught in 30 dispatches:
- 4 CAS values in dispatch prompts were wrong (Portulaca, Ocimum, Corallina, Honey)
- 3 stale regulatory references (EU Annex V "Entry 8" → "Reference 4"; SCCS/1538/14 doesn't exist; 21 CFR 310.526 was tannic acid not benzyl benzoate)
- 2 marketing-blog hallucinations caught ("2019 CIR Final Report on Melia Azadirachta" — disconfirmed)
- 1 inverted exemplar premise (Glabra is the prior; actually Inflata was the gap)
- 2 assumed CIR coverage ("Royal Jelly likely has 2008-2014 CIR" — verified absent; "Curcuma Longa likely has CIR" — actually only Priority List 2024)

**The agents are catching them** — 0 silent corruption made it into committed corpus. But each correction is ~5-10 min of agent time. **Orchestrator-quality degraded at end-of-session.**

**Process changes adopted**:
- Stop pre-supplying CAS values in dispatch prompts (started in sub-batch 12; codify as policy)
- Stop pre-supplying specific regulatory entry numbers (EU Annex entries get renumbered; SCCS opinion numbers are often misremembered)
- Stop asserting ingredient class-coverage absent verification
- Inline schema-shape examples in `research-ingredient` command for safety_thresholds, byproducts (still pending)

## Templates state

| Template | Samples | Status |
|---|---|---|
| `amino-acid.md` | 5+ | Formalized (Tranche 2) |
| `botanical-extract.md` | 15+ | Formalized (Tranche 2); UPDATED this tranche (QRT-vs-FR cross-check + plant-part split-verdict patterns documented) |
| `plant-oil.md` | 8+ | Formalized (Tranche 2) |
| `ferments.md` | 4 | Formalized (Tranche 3 sub-batch 11 retroactively, 4 exemplars) |
| `fragrance-allergens.md` | 5+ | Formalized (Tranche 3 sub-batch 9) |
| **`mineral-pigments.md`** | 3 | **Formalized this tranche** |
| **`peptides.md`** | 3 | **Formalized this tranche** |
| `hydrolyzed-protein.md` | 1 | Pending — need 2nd sample (Hydrolyzed Soy Protein or Hydrolyzed Collagen) |
| `preservatives.md` | many | Formalized (Phase 0); UPDATED in Tranche 3 with QRT-versions registry pointer |

## Watch list aging — items >2 checkpoints

Per the new aging policy from integrity audit:

- **Methylparaben SCCS miscitation** — STILL queued (4 checkpoints). **Action: must resolve in Tranche 5 sub-batch 1 OR formally defer to pre-launch sprint with explicit sign-off.**
- **TiO2 nano-form sub-scope** — STILL open (4 checkpoints). **Action: defer to checkpoint #5; if no new cases by then, formally close as "not enough motivating evidence."**
- **Captcha-class fetcher hardening** — STILL queued for pre-launch sprint.
- **Verifier substring-match limitation** — 2 confirmed cases now (Iron Oxides + Beta-Carotene). **Action: implement common_names alternative substring match in pre-launch sprint OR Tranche 5 side commit.**

## Time spent

- Sub-batch 11 dispatches + landings: ~1 hr
- Sub-batch 12 dispatches + landings: ~1 hr
- Botanical-extract template update + Scutellaria deferred_judgment entry: ~20 min
- **Integrity audit + bug fix + Tier 1 data resolution + matrix checkpoint #4 + summary**: ~2 hr
- **Total: ~4 hr** (most valuable per-hour was the integrity audit work)

## Branch state

- 7 commits since `7c38b44` (Tranche 3 wrap)
- Pushed to `origin/grind-tranche-4`
- Tests green; web build clean; corpus integrity audited and verified
- Ready for: open PR #6 against main from `grind-tranche-4`

## Honest meta-reflection

**The most valuable work in Tranche 4 wasn't the 17 new packets. It was the integrity audit and bug fix.**

Three things worth highlighting:

1. **The CAS-collision bug was silently corrupting the corpus for at least 2 tranches.** The orphan Glabra packet (file on disk + web/data, but DB record stolen by Inflata) was visible to anyone who looked at git diff but invisible to the standard test/build pipeline. The corpus's primary integrity claim — "every ingredient maps to a verified research packet" — was broken at the boundary between two species. **Catching it required an explicit "look beyond the surface signals" audit.**

2. **The agents have been doing safety work that the orchestrator should have done.** 16+ "verify don't trust" agent corrections across Tranches 3+4 — CAS typos, fabricated SCCS opinion references, marketing-blog hallucinations, stale Annex numbering, assumed CIR coverage. The agent integrity discipline is doing the work, but the volume reflects degraded orchestrator-quality at end-of-session. The fix isn't to make agents catch more; it's to stop putting wrong values in the dispatch prompts.

3. **Watch-list discipline is cheap to log, expensive to action.** The Methylparaben SCCS miscitation has been queued for 4 checkpoints (3 weeks). The discipline of LOGGING is excellent (we surface findings). The discipline of EXECUTION is weak. Items accumulate without resolution. The new aging policy (>2 checkpoints → must resolve or formally defer) is the corrective.

**The moat isn't perfect data. It's a detectable error budget with operational discipline to close findings before they accumulate.** Tranche 4 was the first session where we audited our own integrity at this depth and acted on the findings. **That's the pattern that should compound.**

Co-author trail: 20+ Sonnet research agent dispatches; orchestration by Claude Opus 4.7. All commits carry `Co-Authored-By: Claude Opus 4.7`.
