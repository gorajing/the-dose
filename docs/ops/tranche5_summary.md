# Grind Tranche 5 — Final Summary

**Status:** COMPLETE 2026-04-26 (strategic mini-tranche; ~3 hr push).
**Branch:** `grind-tranche-5` (off clean `main` at `e32edc8`; PR #5 + #6 merged).
**Net corpus:** 258 → 267 packets (+9 net; 10 imports gross with 1 REPLACE).

---

## Headline numbers

- **9 net-new packets** + 1 critical REPLACE refresh in sub-batch 13
- **405/405 tests passing** (was 405 at tranche start; no test-count delta = no regression)
- **267 static pages** in web build (up from 258)
- **ZERO validation failures during import** (vs 1 in T4 sub-batch 11 + 2 in T4 sub-batch 12) — new dispatch discipline is working
- **8 class templates formalized** (was 7 — added `hydrolyzed-protein.md`)
- **1 critical 4-checkpoint-overdue refresh resolved** (Methylparaben SCCS miscitation)
- **NEW failure-mode class discovered** (Phase-0 PMID-fabrication; logged to deferred_judgment for systematic audit)
- **0 matrix changes** — 5th consecutive "no change" checkpoint

## Sub-batch breakdown

| Sub-batch | Count | Theme | Notable |
|---|---|---|---|
| 13 | 10 | overdue refresh + template completion + propagation | ZERO validation failures; Methylparaben unblocked; 8th template formalized; PMID-fabrication failure mode discovered |

## NEW class template (1 — bringing total to 8)

**`research/templates/hydrolyzed-protein.md`** — formalized after 2 exemplars:
- `hydrolyzed-wheat-protein.json` (HWP; multi-jurisdiction CIR + SCCS, 3500 Da MW cap, Cha no Shizuku epidemic)
- `hydrolyzed-soy-protein.json` (HSP; CIR-only, S unconditional, single Yagami 2015 case)

**Critical architectural finding embedded in the template:**

> **SCCS coverage of hydrolyzed proteins is NOT class-driven. It is event-driven — triggered by epidemic-scale clinical events.**

Default coverage_scope for new hydrolyzed-protein packets: `["cir", "pubmed"]`. Add `sccs` only when a regulatory-event trigger is documented. The HWP+SCCS lockstep convergence on the 3500 Da threshold required the underlying Cha no Shizuku epidemic — do NOT expect this lockstep as a class invariant.

**This is the kind of class-level rule that's only visible after the second sample.** HWP alone would have suggested "multi-jurisdiction is the default"; HSP corrects that to "multi-jurisdiction is the exceptional event-triggered case." The W3.2 lock+cipher pattern requires the second sample for exactly this reason.

## The Methylparaben refresh — the strategic centerpiece

The Methylparaben SCCS miscitation was flagged in matrix checkpoint #1 (2026-04-20) and survived through checkpoints #2, #3, and #4. The watch-list aging policy from checkpoint #4 forced its resolution in Tranche 5 sub-batch 1.

**The refresh exposed a multi-layered hallucination cascade in the original Phase-0-era packet:**

1. **SCCS/1514/13 was a fabrication-by-misattribution.** That opinion is the 2013 propylparaben/butylparaben opinion — it does NOT address methylparaben. The original packet author appears to have generalized "SCCS/1514/13 is the parabens opinion" to "covers methylparaben" without verifying. The cited URL returned HTTP 404 — which is what tripped the original verifier flag.

2. **Three of four PubMed PMIDs were wrong papers entirely**:
   - PMID 34921565 = 2022 phenoxyethanol contact dermatitis paper (claimed: Broniowska 2021 methylparaben patch test)
   - PMID 15208741 = 2003 airway gene expression paper (claimed: Darbre 2004 — correct PMID is 14745841)
   - PMID 25857369 = 2015 piglet brain edema paper (claimed: Nohynek 2015 parabens review)

3. **CIR QRT page reference wrong** (p. 84 vs actual p. 75).

4. **CIR QRT excerpt incomplete** (missing JACT 1984 original-report citation).

**The agent found the CORRECT methylparaben-specific SCCS opinion: SCCS/1652/23** (December 2023 Final Opinion + February 2024 corrigendum) — the FIRST methylparaben-specific SCCS opinion ever. Evaluated endocrine concerns and concluded methylparaben safe at Annex V Entry 12 limits (0.4% as acid solo / 0.4% in mixture totaling ≤0.8%).

**Two architectural lessons for the project**:

1. **The watch-list aging policy worked exactly as designed.** Without the policy, this packet would have continued asserting fabricated SCCS coverage indefinitely. The policy is making findings expensive to defer — that's its job.

2. **The PMID-fabrication cluster is a NEW failure mode.** Different from Tranche 4's CAS typos, different from the SCCS-opinion fabrications — this is the **Phase-0 research agent likely hallucinating PubMed citations** rather than retrieving them. **Strong signal that Phase-0-era packets need a systematic PMID-verification audit pass.** Logged to `deferred_judgment/2026-04-26-phase0-pmid-fabrication-cluster.md` with proposed scope (~50-80 packets, ~1-2 hr agent time).

## Sub-batch 13 detail

### Fragrance allergens (3 — all using formalized template)

- **Farnesol** (Annex III Entry 82; SCCS Table 13-1 +++ rating; one of 12 "Special concern" allergens in Table 13-5; **NOT a prehapten** despite 3-double-bond chemistry — SCCS classifies as intrinsic-molecule sensitizer. Surfaced **SCCS PDF URL drift**: canonical `health.ec.europa.eu/system/files/2021-08/sccs_o_073.pdf` returns 404; legacy `ec.europa.eu/health/scientific_committees/consumer_safety/docs/` pattern is live. Watchlist item.)

- **Isoeugenol** (Annex III Entry 73; SCCS Table 13-1 +++ rating; **PROHAPTEN like Eugenol but with HARD 0.02% maximum-use cap** — stricter than Eugenol's labeling-only rule). Encoded the prohapten quinone-methide metabolite as byproducts. **Method-freeze discipline applied** to recent Ahn/Avonto/Chittiboyina prehapten-character papers — encoded SCCS classification as primary, flagged emerging research in soft signals.

- **Lavandula Angustifolia (Lavender) Oil** (Annex III Entry 360 — grouped across L. hybrida + L. intermedia + L. angustifolia, **NOT L. stoechas**). Major constituents linalool 30-40% + linalyl acetate 30-50% = **60-90% prehapten chemistry by weight**. Hagvall 2016: 2.8% positive patch test to oxidized lavender oil but only 56% cross-react to constituents — **unidentified allergenic oxidation products beyond named constituents**. Surfaced **EU Reg 2023/1545 source-availability gap**: legislation.gov.uk Annex III mirror stops around Entry 203, missing the post-2023 expanded fragrance allergens (Entries 327-380). Used Wayback Machine snapshot. Watchlist item.

### Botanicals (4)

- **Cucumis Sativus (Cucumber) Fruit Extract** (CIR S; **ALL 7 cucumber INCI rows are S** — joins Vitis vinifera as "always-safe-across-parts" species; counter-pattern to Calendula/Pyrus/Scutellaria split-verdict)
- **Chamomilla Recutita (Matricaria) Flower Extract** (CIR SQ "non-sensitizing"; **QRT-vs-FR cross-check performed** per botanical-extract template rule from Scutellaria — verified clean, no data-entry error this time. Asteraceae cross-reactivity in known_concerns.)
- **Hedera Helix (Ivy) Extract** (CIR not assessed in 4 QRT versions; 7.9% contact-allergen prevalence per Paulsen 2010; falcarinol + didehydrofalcarinol identified mechanism. **Class signal observed**: anti-cellulite botanicals consistently under-covered by CIR despite heavy use)
- **Saccharum Officinarum (Sugarcane) Extract** (CIR S Dec 2021 group; "natural AHA" marketing claim **honestly framed as dose-misleading** in known_concerns — trace glycolic acid in extract is orders of magnitude below clinical-AHA dose)

### Other (1)

- **Cellulose Gum / Sodium Carboxymethyl Cellulose** (CIR S 1986 + 2009 amendment; ingredient_class: thickener_polymer; **IgE hypersensitivity in INJECTABLE medical products** noted in known_concerns with route-of-exposure caveat — not relevant to topical leave-on cosmetics)

## Watch list status (post-Tranche-5)

Per the aging policy from checkpoint #4:

| Item | Status |
|---|---|
| **Methylparaben SCCS miscitation** | 🟢 RESOLVED in Tranche 5 sub-batch 13 (4 checkpoints overdue, aging policy worked) |
| **TiO2 nano-form sub-scope** | 🟡 CLOSED at checkpoint #5 (no new motivating evidence after 4 checkpoints) |
| **Captcha-class fetcher hardening** | Still queued for pre-launch sprint |
| **Verifier substring-match limitation** | 🟡 Substantive fix landed in PR #5+#6 (`accepted_aliases` parameter); broader integration testing deferred to pre-launch sprint |
| **🔴 NEW: Phase-0 PMID-audit pass** | Targeted pre-launch (~50-80 packets, ~1-2 hr agent time). Auto-promote if survives checkpoint #6. |
| **🟡 NEW: SCCS PDF URL drift** | Update fragrance-allergens.md template default; low-priority operational |
| **🟡 NEW: EU Reg 2023/1545 source-availability gap** | Verifier should add archive.org as fallback URL pattern; pre-launch sprint |
| **🟢 OBSERVED: Anti-cellulite botanical CIR-coverage gap** | Research-prioritization signal; not actionable as single fix |

## Templates state (8 formalized)

| Template | Samples | Status |
|---|---|---|
| `amino-acid.md` | 5+ | Formalized (Tranche 2) |
| `botanical-extract.md` | 17+ | Formalized (T2); updated T4 with QRT-vs-FR rule |
| `plant-oil.md` | 8+ | Formalized (T2) |
| `ferments.md` | 4 | Formalized (T3) |
| `fragrance-allergens.md` | 8+ | Formalized (T3) |
| `mineral-pigments.md` | 3 | Formalized (T4) |
| `peptides.md` | 3 | Formalized (T4) |
| **`hydrolyzed-protein.md`** | 2 | **Formalized this tranche** |
| `preservatives.md` | many | Formalized (Phase 0); QRT-versions registry pointer (T3) |

## F5E3 doctrine validation

Tranche 5 stress-tested F5E3 across 9 new packets + 1 refresh:

- **Methylparaben**: SCCS Annex V Entry 12 (0.4% solo, 0.4%/0.8% mix) goes in conditions (real restriction rule). The endocrine-concern analysis from SCCS/1652/23 goes in known_concerns (consumer-facing context).
- **Saccharum**: "Natural AHA" marketing positioning goes in known_concerns (dose-vs-isolated-AHA reality). Conditions=null per CIR's unconditional S.
- **Hedera**: Falcarinol contact-allergen mechanism goes in known_concerns. No regulatory restriction → no conditions.
- **Cellulose Gum**: IgE-in-injectables concern goes in known_concerns with route-of-exposure caveat. No regulatory restriction.
- **Cucumber**: "Modest pharmacological profile" framing goes in known_concerns (marketing-vs-evidence calibration). No regulatory restriction.
- **Lavandula**: Linalool/linalyl acetate constituent allergens documented in known_concerns; NOT encoded as separate regulatory entries (correct F5E3 — Annex III applies to those constituents as labeled ingredients, not to the whole oil).

F5E3 doctrine continues to hold operationally across diverse encoding cases.

## Honest no-coverage / verified-absence cases (4 in Tranche 5)

- **Hedera Helix Extract** (CIR not assessed across 4 QRT versions; coverage_scope `["pubmed"]` only; predicted UNKNOWN — but with rich contact-allergen documentation that justifies surfacing the gap)
- **Farnesol** (CIR not assessed — fragrance allergens generally aren't in CIR; coverage_scope `["sccs", "cosing", "pubmed"]`)
- **Isoeugenol** (same)
- **Lavandula Angustifolia Oil** (CIR not assessed in 2 QRT versions; coverage_scope `["cosing", "pubmed"]`)

The "drop scope rather than fake it" rule continues to be the corpus's default behavior under research pressure.

## Side improvements committed

- `deferred_judgment/2026-04-26-phase0-pmid-fabrication-cluster.md` — NEW failure-mode class documented; targeted audit proposed
- `research/templates/hydrolyzed-protein.md` — 8th class template

## What's NOT done (future work, queued)

- **Phase-0 PMID-audit pass** (NEW from Tranche 5 — proposed scope ~50-80 packets, pre-launch sprint)
- **SCCS PDF URL drift in fragrance-allergens template** (operational fix; low priority)
- **EU Reg 2023/1545 source-availability gap** (verifier needs archive.org fallback; pre-launch sprint)
- Methodology page exemplars for honest-insufficiency (still queued from T4)
- Refresh remaining hyaluronate packets (still queued)
- Slug-alias CAS-variant support (still queued from T2)
- Verifier `verified_absence` gate state (still queued from T2)

## Time spent

- Sub-batch 13 dispatches + landings: ~2 hr (10 agents, parallel)
- Verification + import + 8th template authoring: ~1 hr
- Matrix checkpoint #5 + this summary: ~30 min
- **Total: ~3.5 hr** (most valuable per-hour was the Methylparaben refresh + 8th template + PMID-fabrication discovery)

## Branch state

- 2 commits since `e32edc8` (Tranche 4 wrap to main):
  - `3f0cff4` (tranche 5 plan + queue pre-stage)
  - `8f8093f` (sub-batch 13 + 8th template + Phase-0 PMID audit deferred entry)
- Tests green; web build clean; 0 audit errors; 0 projection drift
- Ready for: open PR #7 against main from `grind-tranche-5`

## Honest meta-reflection

**The most valuable work in Tranche 5 wasn't the 9 new packets. It was the Methylparaben refresh.**

Three things genuinely satisfying about this tranche:

1. **The watch-list aging policy proved its design.** A 4-checkpoint-overdue item didn't just get resolved — its resolution surfaced a NEW class of failure mode (PMID-fabrication) that the corpus didn't know to look for. Without the aging policy, this would have continued asserting fabricated SCCS coverage indefinitely. The policy is making findings *expensive to defer*, which is its job.

2. **The new dispatch discipline (no pre-supplied CAS, no pre-supplied Annex entries, inline schema reminders) eliminated import-time errors entirely.** Sub-batch 13 had ZERO validation failures — vs 1 + 2 in Tranche 4 sub-batches 11+12. Lessons compounded.

3. **The 8th template formalization landed a non-obvious class rule.** "SCCS coverage of hydrolyzed proteins is event-driven, not class-driven" required the second sample (HSP) to surface; HWP alone would have suggested the wrong default. **The W3.2 lock+cipher pattern is paying off** — patient template-completion at sample-3 produces sharper rules than rushing to formalize at sample-1.

**The strategic question for Tranche 6**: do we run the Phase-0 PMID-audit pass *before* Tranche 6's research push, or *after*? Arguments both ways:
- **Before**: cleans the corpus integrity before adding more packets. Audit-then-grow.
- **After**: lets one more research cycle surface additional Phase-0 issues that the audit would catch in parallel. Grow-then-audit.

I lean **before** — per the aging policy meta-finding, items that survive multiple cycles tend to be canaries for systemic problems. The PMID cluster is now one of those canaries; running the audit while it's fresh, before more packets land that might also need review, is the disciplined call.

Co-author trail: 10 Sonnet research agent dispatches; orchestration by Claude Opus 4.7. All commits carry `Co-Authored-By: Claude Opus 4.7`.
