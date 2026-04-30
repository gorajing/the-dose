# Admissibility Matrix Checkpoint Log

Append-only log of every matrix-revision checkpoint review and its
outcome. Distinct from `matrix_revision_log.md`, which records only
the rare events when the matrix is actually changed. **This log
records every checkpoint, including the (expected) "no change"
outcomes, so the cadence itself is auditable.**

Cadence: every 50 packets through corpus size 500, then every 250 to
5,000, then every 1,000.

Reference: `docs/ops/matrix_revision_policy.md`.

---

## Checkpoint #1 — 2026-04-20

**Corpus state:** ~50 packets in (Grind Tranche 1 just hit target).
Total disk corpus 95 packets including Phase 0 work; Tranche 1
contributed 50 net-new ingredients on branch `grind-tranche-1`.

**Reviewer:** Jin (with Claude Code, session continuing F5E3 work).

**Deferred entries since last review:** 2 (both pre-dating tranche
end; created during the verification gate audit and a TiO2 source
review).

| File | Ingredient | Type | Pattern? |
|------|------------|------|----------|
| `2026-04-19-archive-captcha-class.md` | sorbitol (also methylparaben) | fetcher hardening + research-quality miscitation | no — single instance, both clearly outside the matrix's domain |
| `2026-04-19-titanium-dioxide-nano-form-class.md` | titanium dioxide | proposed `grade_specific` / `nano_form` sub-scope | no — single instance, but structurally interesting |

**Outcome:** No matrix changes. Both entries annotated
`acknowledged_at: 2026-04-20`.

**Watch list for future checkpoints:**
- TiO2 nano-form: if 2-3 more grade-distinction cases accumulate (zinc
  oxide, iron oxides, silica, other UV filters with nano forms) by
  checkpoint #4 (~packet 200), promote the `grade_specific` sub-scope
  proposal to a matrix revision draft at that checkpoint.
- Captcha-class fetcher hardening: tracked for pre-launch sprint, not
  matrix-related.
- Methylparaben SCCS miscitation: research backlog item, not
  matrix-related. Action queued: re-source SCCS coverage or drop it
  and update `coverage_scope`.

**Cadence note:** This was the first scheduled review under the
post-Phase-0 policy. The deferred-judgment directory had two entries
created during Phase 0 cleanup (pre-dating the policy formalization);
both were processed under the new cadence. Subsequent checkpoints
should ideally process only entries created since the prior checkpoint
to keep review scope bounded.

**Time to review:** ~15 min (under the policy's ~30-min budget).

**Next checkpoint:** ~packet 100 (end of Grind Tranche 2).

---

## Checkpoint #2 — 2026-04-23

**Corpus state:** 143 packets on disk (up from 95 at checkpoint #1). Grind
Tranche 2 just hit target — 50 packets net-new across 5 sub-batches plus
schema/infrastructure work.

**Reviewer:** Claude Code (autonomous overnight push, with audit traces
from earlier in the session).

**Deferred entries since last review:** 0 new files in `deferred_judgment/`.
The Tranche 2 work surfaced multiple architectural / operational patterns,
but none touched the admissibility matrix itself — they were captured in
commit messages and dedicated docs instead.

**Findings reviewed (not matrix-relevant, listed for cadence audit):**

| Finding | Type | Captured in | Matrix? |
|---------|------|-------------|---------|
| Sept 2022 + Dec 2025 CIR QRT versions discovered | runbook reference | `docs/ops/cir_qrt_versions.md` (commit 48a8049) | no |
| UNIQUE constraint on snapshot_regulatory_entries blocks multi-regime | DB schema | `docs/specs/2026-04-22-schema-fix-decision-doc.md` + commit e531efa | no |
| `oral` missing from ProductType enum | domain enum | commit e531efa | no |
| `fda_listing` missing from SourceType enum | domain enum | commit 43b742d | no |
| Verifier en-dash normalization gap | gate behavior | commit 9340f75 | no |
| Verified-absence gate state (Dicaprylyl Carbonate) | gate architecture | commit afd1813 commit message | no |
| Multi-CAS-in-the-wild concern | identity matching | multiple commit messages | no |
| Class-drift in cross-agent dispatches (ceramide-eop) | dispatch protocol | commit ebf9812 | no |
| First UNS verdict (Alcohol Denat, denaturant-dependent split) | encoding pattern | commit 43b742d | no — encoding handled by F5E3 + restricted status |
| Pre-decisional CIR pipeline state (Polyacrylate Crosspolymer-6) | refresh trigger | commit 43b742d | no — handled by no-coverage discipline + future refresh |
| `ingredient_class` enum gap (Dimethyl Isosorbide null) | domain enum | commit 43b742d | no |

**Outcome:** **No matrix changes.** All findings are operational,
schema-shape, or process-discipline — outside the admissibility matrix's
domain (which governs which evidence support_origin × support_specificity
combinations are admissible). The matrix has been stable since Phase 1
introduction and has not required a revision through 143 packets.

**Watch list updates from checkpoint #1:**
- **TiO2 nano-form**: no new grade-distinction cases in Tranche 2. Watch
  remains open. Sub-batch 5 included Mica (mineral), but FDA color
  additive listing handled cleanly without raising grade-distinction.
- **Captcha-class fetcher hardening**: still tracked for pre-launch sprint.
- **Methylparaben SCCS miscitation**: still queued.

**New watch list items (not matrix-relevant; flagged here for cadence audit):**
- **Class-drift discipline**: when dispatching N class members in parallel,
  prompts must explicitly say "use SAME ingredient_class as the prior",
  not "copy from prior unless evidence differs." Documented in commit
  ebf9812. Not matrix; just dispatch protocol.
- **Dec 2025 QRT availability**: 3 of 4 agents got 404; one earlier agent
  succeeded. Possible URL churn at cir-safety.org. Sept 2022 QRT is the
  practical newest-available. Not matrix; documented in cir_qrt_versions.md.

**Cadence note:** Two consecutive "no change" checkpoints (#1 and #2). The
matrix was designed for stability across the Grind Phase; this is the
expected outcome, not a sign that the cadence is unnecessary. The
discipline of looking — even when finding nothing — is the value.

**Time to review:** ~10 min (well under policy's ~30-min budget).

**Next checkpoint:** ~packet 200 (end of Grind Tranche 4, projected ~6
weeks at current cadence).

---

## Checkpoint #3 — 2026-04-25

**Corpus state:** 241 packets on disk (up from 143 at checkpoint #2 — Grind Tranche
3 contributed +98 net-new in a single-day push, far above the prior 50-packet
floor). 10 sub-batches over ~9 hours including rate-limit recovery.

**Reviewer:** Claude Code (autonomous tranche close-out, with audit traces from
all 10 sub-batch dispatches).

**Deferred entries since last review:** 0 new files in `deferred_judgment/`. As
in checkpoint #2, the Tranche 3 work surfaced multiple structural patterns and
agent-discovered nuances, but none touched the admissibility matrix's domain
(support_origin × support_specificity × source_type → admissibility outcome).

**Findings reviewed (not matrix-relevant; listed for cadence audit):**

| Finding | Type | Captured in | Matrix? |
|---------|------|-------------|---------|
| Iron Oxides verifier substring-match limitation (umbrella INCI plural form not in source haystack singular forms) | gate behavior | Iron Oxides agent report; commit ec8cc50 | no — verifier tooling, not matrix |
| Prehapten vs Prohapten distinction in fragrance allergens (autoxidation hydroperoxides vs enzymatic skin metabolites) | encoding pattern | `research/templates/fragrance-allergens.md` §5; Eugenol packet | no — F5E3 byproduct discipline handles via `formation_process` field |
| Cross-agent divergence: Citronellol encoded hydroperoxide byproduct (per direct PMID 24673435 evidence) but Limonene exemplar classified Citronellol as non-prehapten (per SCCS Table 13-6) | encoding judgment | sub-batch 9 commit ec8cc50 | no — both encodings honest; SCCS authority vs PubMed evidence is a research call, not a matrix call |
| Botanical extract plant-part QRT row gotcha (Calendula whole-plant=I vs Flower Extract=S; Pyrus Malus 21 SQ + 5 Insufficient in same group) | research discipline | Calendula + Pyrus Malus agent reports | no — agents correctly matched the right QRT row; encoding handled by ingredient_specific support_specificity |
| CIR-defers-to-FDA pattern for mineral pigments (Iron Oxides + Zinc Oxide both lack CIR rows; FDA 21 CFR is the anchor) | encoding pattern | Iron Oxides agent report; Zinc Oxide prior | no — class signal worth a future mineral_pigment template, but coverage_scope honesty handles the encoding correctly |
| Honest-insufficiency category: Aqua + Parfum + Alcohol all land at UNKNOWN admissibility with empty regulatory_entries | encoding category | sub-batch 9 + 10 commits | no — F3 coverage_scope honesty + UNKNOWN admissibility outcome handles correctly; this is the intended behavior |
| Multi-jurisdiction encoding for Coumarin (FDA 21 CFR 189.130 food ban encoded in known_concerns rather than as separate FDA regulatory_entry) | encoding judgment | Coumarin agent report | no — judgment call between "regulatory entry with food vs cosmetic context" vs "narrative in concerns"; both honest |
| 9 "verify don't trust" agent corrections caught in tranche 3 (CAS typos, fabricated FDA refs, inverted exemplar premises, schema field mistakes) | research discipline | individual sub-batch commits | no — agent verification discipline is working as designed |

**Outcome:** **No matrix changes.** Three consecutive "no change" checkpoints
(#1, #2, #3). The matrix continues to perform as designed across the Grind Phase
— stable, predictable, and not requiring revision under increasing corpus
pressure.

**Watch list updates from prior checkpoints:**
- **TiO2 nano-form** (from #1): Tranche 3 added Iron Oxides as a 2nd
  mineral_pigment exemplar. Iron Oxides agent recommended KEEP umbrella INCI
  rather than splitting per-CI — the grade_specific sub-scope proposal still
  has only 1 strongly-motivating case (TiO2). Watch remains open through
  checkpoint #4 as planned.
- **Captcha-class fetcher hardening** (from #1): still tracked for pre-launch.
- **Methylparaben SCCS miscitation** (from #1): still queued.
- **Class-drift discipline** (from #2): Tranche 3 sub-batches followed
  improved discipline — no class-drift incidents detected across 100 dispatches.

**New watch list items from Tranche 3 (not matrix-relevant; flagged for future
checkpoints):**

- **Verifier `ingredient_name` substring-match limitation for plural/umbrella
  INCIs** (Iron Oxides finding): the verify_sources.py gate requires the INCI
  string to appear verbatim in the source haystack, but legislation.gov.uk uses
  singular forms ("Iron oxide" / "Iron Oxide Red") for what cosmetic INCI calls
  "IRON OXIDES" (plural). Affects multi-CI umbrella INCIs and any
  plural-INCI-named ingredient. **Proposed fix**: extend verifier to accept any
  `common_names` entry as alternative substring match. Not matrix-relevant; this
  is verifier tooling. Tracked for next pre-launch sprint or whenever a third
  multi-CI ingredient hits the corpus (CI 77019 mica? CI 77891 TiO2?).

- **Prehapten vs Prohapten encoding patterns** (Eugenol finding): SCCS Table
  13-6 distinguishes "Activation by air oxidation" (prehaptens like Limonene,
  Linalool, Geraniol) from "Bioactivation (oxidation)" (prohaptens like
  Eugenol, Isoeugenol). Both end up encoded as `byproducts` but with
  fundamentally different `formation_process` semantics — one is bottle-stage
  contamination (peroxide cap applies), the other is in-skin enzymatic
  metabolism (peroxide cap doesn't apply; the molecule itself is the source of
  the reactive metabolite). Captured in fragrance-allergens.md template §5.
  Not matrix-relevant; F5E3 + byproducts schema already handles. Worth flagging
  for analyzer-layer dose-response interpretation in Phase 2.

- **Honest-insufficiency category emergence**: 3 packets in tranche 3 (Aqua,
  Parfum, Alcohol) land at UNKNOWN admissibility BY DESIGN. Each illustrates a
  different "why no verdict" reason: universal solvent (Aqua), undefined
  trade-secret mixture (Parfum), regulator structurally deferred (Alcohol).
  This is the corpus actually USING the F3 "drop scope rather than fake it"
  rule at scale. Worth a methodology-page exemplar for the public site.
  Not matrix-relevant.

**Cadence note:** Three consecutive "no change" checkpoints. The matrix is now
demonstrably stable across 241 packets and ~10 dispatch waves. The discipline
of looking — and finding only operational/discipline patterns, never matrix
deltas — continues to be the value. The matrix was designed for stability
across the Grind Phase; this is exactly what we'd expect.

**Time to review:** ~25 min (slightly over the prior checkpoint times due to
the larger corpus delta and richer findings list, but still under the policy's
~30-min budget).

**Next checkpoint:** ~packet 300 (end of Grind Tranche 4, projected ~3-4 weeks
at current cadence — Tranche 3's accelerated push reset the projection).

---

## Checkpoint #4 — 2026-04-25

**Corpus state:** 258 packets in DB / 258 files on disk / 258 web/data files
(perfect alignment after Tier 1 integrity fixes — see below). Up from 241 at
checkpoint #3 = +17 net packets in Tranche 4 (sub-batches 11+12). Smaller
delta than Tranche 3's +98 because Tranche 4 was a tactical mini-tranche
focused on template completion + integrity audit + bug fixes.

**Reviewer:** Claude Code (autonomous tranche close-out, with deep integrity
audit triggered by Jin's question "data integrity is the moat of our business —
how do we improve this overall process?").

**Deferred entries since last review:** 1 new file —
`deferred_judgment/2026-04-25-cir-qrt-data-entry-error-scutellaria.md` —
documenting an upstream CIR QRT page-499 column-swap error (NOT matrix-relevant;
operational).

**MATRIX-RELEVANT FINDINGS (first time across 4 checkpoints):**

This is the first checkpoint where the audit surfaced bugs that plausibly
intersect the matrix's identity layer. Specifically:

| Finding | Type | Impact on matrix? |
|---------|------|-------------------|
| **CAS-based deduplication conflated genus-level extracts** | identity layer (`_resolve_identity` in import_ingredient_research.py) | **NO** — the matrix's domain is `support_origin × support_specificity → admissibility`. The identity-resolution layer feeds the matrix, but the matrix itself doesn't make identity decisions. **However**: the bug would have caused `support_specificity: ingredient_specific` claims to be silently attached to the WRONG ingredient (Inflata's claim attached to Glabra's record after the bug-induced overwrite). This means the matrix was making correct admissibility decisions on incorrect identity assertions. **Fix landed in commit e04a147**: import-time IdentityConflictError now blocks the silent merge, requiring explicit resolution. |
| **Phantom WATER record** | identity layer | NO — same as above, but specific case of a record with no provenance |
| **Verifier substring-match limitation (Iron Oxides + Beta-Carotene)** | gate behavior | NO — matrix doesn't run the verifier; verifier outputs feed `support_specificity` decisions but the matrix consumes the decision, not the gate |
| **Schema-shape errors (safety_thresholds, source_type)** | DTO validation | NO — pre-matrix validation layer |
| **Audit treats honest-insufficiency as warnings** | audit ergonomics | NO — audit is downstream of matrix; warning policy is separate |

**Outcome: NO matrix changes.** Four consecutive "no change" checkpoints (#1,
#2, #3, #4). The matrix continues to perform as designed across the Grind
Phase. The Tranche 4 integrity audit revealed real bugs but they were all in
**adjacent layers** (identity resolution, verifier substring-match, audit
ergonomics) — not in the matrix's `support_origin × support_specificity`
admissibility decision space.

**Watch list updates from prior checkpoints:**

- **TiO2 nano-form** (from #1): **STILL OPEN.** Tranche 4 added no new
  grade-distinction cases. Iron Oxides agent recommended KEEP umbrella INCI.
  The grade_specific sub-scope proposal still has only 1 strongly-motivating
  case (TiO2). **Action: defer to checkpoint #5; if no new cases by then,
  formally close the proposal as "not enough motivating evidence."**

- **Captcha-class fetcher hardening** (from #1): **STILL QUEUED for
  pre-launch sprint.** No tranche action.

- **Methylparaben SCCS miscitation** (from #1): **STILL QUEUED — 4
  checkpoints unaddressed.** Per the integrity audit's watch-list aging
  policy (items surviving >2 checkpoints should auto-promote), this is now
  formally flagged. **Action: must resolve in next dispatch cycle (Tranche 5
  sub-batch 1) OR formally defer to pre-launch sprint with explicit
  sign-off. No more "still queued."**

- **Class-drift discipline** (from #2): **NO INCIDENTS in Tranche 4.**
  Discipline holding across now ~120 dispatches across Tranche 3+4.
  **Action: close this watch item.**

- **Verifier substring-match limitation** (from #3): **2 NEW CONFIRMED
  CASES in Tranche 4** (Iron Oxides plural-vs-singular AND Beta-Carotene
  Greek β vs Latin "beta"). Pattern is now well-motivated. **Action: implement
  the proposed fix — extend verifier to accept any `common_names` entry as
  alternative substring match — in pre-launch sprint or as a side commit
  during Tranche 5.**

- **Honest-insufficiency category** (new from #3): **EXPANDED in Tranche 4.**
  Now ~25 packets (Aqua, Parfum, Alcohol, Bakuchiol, Royal Jelly, Bifida
  Ferment Lysate, etc.). **Action: per integrity audit's recommendation,
  add `expected_outcome: INSUFFICIENT_DATA` packet field so audit can
  distinguish "intentionally insufficient" from "broken empty truth."**
  Tranche 5 schema change.

**New watch list items from Tranche 4 (matrix-adjacent operational):**

- **CAS-collision identity guard NOW IN PLACE** (commit e04a147). Watch
  for: any future CAS-collision IdentityConflictError raised at import.
  Each one is a forced explicit-resolution moment; the orchestrator must
  decide (a) genus-CAS sharing (remove CAS from one packet) or (b) true
  synonymy (add to common_names). **No automated resolution.**

- **Latent bug: importer doesn't NULL OUT existing CAS when new packet's
  CAS is null.** Worked around manually via SQL during the Glabra resolution.
  Single-line fix in `import_ingredient_research.py` line 392-393. **Action:
  fix in next code-touching commit.**

- **Web build copies orphan packets**: `sync-packets.sh` is DB-unaware.
  After today's fixes there are 0 orphans, but the architectural decoupling
  remains a drift class. **Action: make sync-packets.sh refuse (or warn loudly)
  on any research/*.json file whose INCI is not in the DB. Tranche 5 work.**

- **Watch-list aging policy now in force**: items surviving >2 checkpoints
  get auto-promoted to "must resolve before next tranche start" or "explicitly
  deferred to pre-launch sprint with sign-off." Methylparaben (4 checkpoints)
  is the test case.

**Cadence note:** Four consecutive "no change" checkpoints. The matrix is
demonstrably stable across 258 packets and ~12 dispatch waves. **What this
checkpoint actually proved**: the matrix is stable, but the *layers around
it* (identity, verifier, audit) had real bugs. The matrix isn't the only
integrity surface — and that's an important framing for the pre-launch
sprint, which should audit the adjacent layers with the same rigor the matrix
itself has had.

**Time to review:** ~90 min (significantly longer than prior checkpoints due
to the integrity audit work, including patching the import bug and resolving
3 live data corruption cases). **The audit was the value, not the time
budget.** Future checkpoints should follow this depth pattern when the
corpus has grown enough to warrant fresh examination.

**Next checkpoint:** ~packet 320 (end of Grind Tranche 5, projected ~2 weeks).

---

## Checkpoint #5 — 2026-04-26

**Corpus state:** 267 packets in DB / 267 files on disk / 267 web/data files (perfect
alignment). Up from 258 at checkpoint #4 = +9 net packets in Tranche 5 (sub-batch 13).
Smaller delta than the +30 of Tranche 4 because Tranche 5 was a **strategic
mini-tranche focused on resolving overdue watch-list items + formalizing the 8th
class template + surfacing a new failure-mode discovery**. Volume was not the goal.

**Reviewer:** Claude Code (autonomous tranche close-out).

**Deferred entries since last review:** 1 new file —
`deferred_judgment/2026-04-26-phase0-pmid-fabrication-cluster.md` —
documenting a **NEW failure-mode class** discovered during the Methylparaben
refresh: PubMed PMID-fabrication in Phase-0-era packets.

**Findings reviewed (categorized by matrix relevance):**

| Finding | Type | Captured in | Matrix? |
|---------|------|-------------|---------|
| **Methylparaben SCCS miscitation resolved** | research-quality refresh | Tranche 5 sub-batch 13 commit 8f8093f | NO — research data quality, not matrix |
| **PMID-fabrication cluster discovered** (3 of 4 PMIDs in Methylparaben were wrong papers) | NEW failure-mode class | `deferred_judgment/2026-04-26-phase0-pmid-fabrication-cluster.md` | NO — but motivates verifier extension to check PMID-claim alignment |
| **8th class template formalized** (`hydrolyzed-protein.md`) | encoding pattern documentation | `research/templates/hydrolyzed-protein.md` | NO — encoding handled by F5E3 + ingredient_class enum |
| **SCCS coverage of hydrolyzed proteins is event-driven, not class-driven** (HWP+HSP comparison) | architectural insight | hydrolyzed-protein.md template §3 | NO — class-rule documentation |
| **SCCS PDF URL drift** (canonical pattern returns 404; legacy pattern works) | source-availability operational | Farnesol agent finding; deferred follow-up | NO — operational tooling |
| **EU Reg 2023/1545 source-availability gap** (legislation.gov.uk missing Entries 327-380) | source-availability operational | Lavandula agent finding; deferred follow-up | NO — operational tooling |
| **"Always-safe-across-parts" botanical pattern reconfirmed** (Cucumber adds to Vitis vinifera) | encoding pattern observation | Cucumis Sativus packet | NO — already in botanical-extract template |
| **Anti-cellulite botanical class CIR-coverage gap** (Hedera Helix, Aesculus, Ruscus all uncovered) | corpus-pattern observation | Hedera Helix agent finding | NO — research-prioritization signal |
| **Method-freeze discipline applied correctly** (Isoeugenol prehapten science vs SCCS classification) | doctrine validation | Isoeugenol packet | NO — but confirms method-freeze policy is calibrated correctly |

**Outcome: NO matrix changes.** Five consecutive "no change" checkpoints (#1–#5).
The matrix continues to perform as designed across the Grind Phase. **What
this checkpoint actually surfaces** is a meta-pattern about the watch-list
aging policy itself.

### Meta-finding: The watch-list aging policy is a structural-issue-discovery mechanism

Three checkpoints in a row, items that survived multiple cycles revealed
**architectural failure modes**, not isolated bugs:

| Tranche | Surfaced finding |
|---|---|
| 4 | CAS-collision identity bug (silent INCI overwrites in importer) |
| 4 | Verifier substring-match limitation (Iron Oxides + Beta-Carotene + DESM) |
| **5** | **PMID-fabrication cluster (Methylparaben surface; likely 50-80 Phase-0 packets affected)** |

The aging policy isn't just calendar discipline — it's an **emergent
structural-failure-mode-discovery mechanism**. Items that resist quick
resolution turn out to be canaries for systemic problems, not isolated bugs.
**This validates the policy's design AND suggests it should remain a
permanent part of the operational loop**, even past the Grind Phase.

**Watch list updates from prior checkpoints:**

- **🟢 RESOLVED — Methylparaben SCCS miscitation** (4 checkpoints overdue,
  resolved in Tranche 5 sub-batch 13): the original SCCS/1514/13 citation
  was a fabrication-by-misattribution; agent found the correct
  ingredient-specific opinion **SCCS/1652/23** (December 2023). Aging policy
  worked exactly as designed.

- **🟡 CLOSE — TiO2 nano-form sub-scope** (4 checkpoints, no new
  motivating evidence accumulated through Tranche 5): per checkpoint #4's
  "close at next checkpoint if no new evidence" disposition, **closing this
  watch item now**. The original proposal rested on a single packet (TiO2);
  4 tranches haven't produced 2-3 more grade-distinction cases. If a real
  case appears later, re-open from the deferred_judgment entry.

- **STILL QUEUED for pre-launch sprint — Captcha-class fetcher hardening**.

- **🟡 ACTION DEFERRED — Verifier substring-match limitation** (3 confirmed
  cases: Iron Oxides + Beta-Carotene + DESM; 5 surrogate fixes implemented
  via `accepted_aliases` parameter in PR #5+#6). The fundamental fix landed;
  what remains is broader integration testing. Move to pre-launch sprint
  scope.

**New watch list items from Tranche 5:**

- **🔴 NEW — Phase-0 PMID-audit pass** (motivated by Methylparaben finding;
  ~50-80 packets; ~1-2 hr agent time; should run BEFORE pre-launch sprint).
  Trigger condition: as the next major operational task. Auto-promote if
  it survives checkpoint #6 unaddressed.

- **🟡 NEW — SCCS PDF URL drift** (canonical
  `health.ec.europa.eu/system/files/2021-08/sccs_o_NNN.pdf` returns 404;
  legacy `ec.europa.eu/health/scientific_committees/consumer_safety/docs/`
  pattern still works). Update fragrance-allergens.md template default.
  Low-priority operational fix.

- **🟡 NEW — EU Reg 2023/1545 source-availability gap**
  (legislation.gov.uk Annex III mirror stops around Entry 203; expanded
  fragrance allergens at Entries 327-380 unverifiable through standard
  source). Wayback Machine is the current workaround. Verifier should add
  archive.org as fallback URL pattern. Pre-launch sprint scope.

- **🟢 OBSERVED — Anti-cellulite botanical class CIR-coverage gap**
  (Hedera, Aesculus, Ruscus, possibly Centella). Not actionable as a single
  fix; this is research-prioritization signal for future tranches — these
  are heavily-marketed actives that consumers face without CIR backing.
  Track but no action item.

**Cadence note:** Five consecutive "no change" checkpoints. The matrix is
demonstrably stable across 267 packets and ~13 dispatch waves. Critically,
**the matrix's stability does NOT mean the project is bug-free** — Tranches
4+5 surfaced 3 architectural-class failure modes in adjacent layers
(identity, verifier tooling, evidence-data integrity). The matrix is doing
its narrow job (admissibility classification) correctly; the layers around
it have surfaced real issues that the watch-list aging policy is bringing
forward at a sustainable pace.

**Time to review:** ~30 min (focused; the audit-depth pattern from
checkpoint #4 wasn't repeated because no new live-data corruption cases
were uncovered).

**Next checkpoint:** ~packet 320 (depending on Tranche 6 scope and
trigger; likely 2-3 weeks).

---

## Checkpoint #6 — 2026-04-26

**Corpus state:** 267 packets in DB (unchanged net count). Tranche 6 was
an **integrity-pass tranche** rather than a research-volume tranche:
2 packet REFRESHES (Retinol, Myristyl Alcohol — both Phase-0-era PMID
fabrications discovered by audit), 0 new packets. The work was
audit-and-cleanup, not corpus expansion.

**Reviewer:** Claude Code (autonomous tranche close-out following
"audit-then-grow" recommendation from Tranche 5 summary).

**Deferred entries since last review:** 0 NEW files. Updated
`deferred_judgment/2026-04-26-phase0-pmid-fabrication-cluster.md` with
executed-audit results section (was created in Tranche 5 with proposed
audit; Tranche 6 added the actual findings).

### What Tranche 6 actually did (per the "audit-then-grow" recommendation)

1. **Built the audit script** (`docs/ops/scripts/audit_phase0_pmids.py`):
   - Iterates all packets with `last_researched_at < 2026-04-18`
   - For each PubMed source, extracts PMID from URL
   - Fetches paper metadata via NCBI esummary E-utilities
   - Compares actual paper title vs packet's claimed source.title
   - Buckets findings (pass / drift / mismatch / dead / non_pmid_legitimate)
   - 0.4s NCBI rate-limit delay = ~50s wall time for 128 sources

2. **Ran the audit** against 90 Phase-0 packets / 128 PubMed sources:
   - 79 pass (62%)
   - 42 drift (33%) — heuristic false positives
   - 4 mismatch (3%) — confirmed fabrications across 2 packets
   - 3 non_pmid_legitimate (2%) — PMC URLs + SAGE Pub DOI URLs

3. **Refreshed the 2 affected packets**:
   - **retinol.json**: 3 PMIDs replaced (Griffiths 1993, Kafi 2007, O'Byrne+Blaner 2013) plus compounding errors fixed (CIR page reference, SCCS excerpt, fabricated "Kligman 1998" citation in evidence_summary)
   - **myristyl-alcohol.json**: 1 PMID replaced (de Groot 1988 — the paper the original packet HALF-cited correctly with wrong PMID)

4. **Refined the failure-mode characterization**: Phase-0 agent had correct DOMAIN KNOWLEDGE (who studies what) but couldn't actually retrieve PubMed entries — generated plausible citations with confabulated PMIDs that happen to be valid 7-digit integers pointing at real but unrelated papers. **"Famous-paper hallucination tell"**: bad citations all named real, well-known dermatology authors writing on the topics they're known for, but with PMIDs pointing nowhere near.

### Calibration: corpus-wide fabrication rate is ~3%, NOT widespread

Methylparaben's 75% fabrication rate (Tranche 5 discovery) was an
**OUTLIER**, not the corpus norm. The audit conclusively shows:
- 79 of 128 PMIDs (62%) are pass — verified
- Only 4 of 128 (3%) are confirmed fabrications
- All concentrated in just 2 packets

But specific packets DO have very high rates: **Methylparaben 75%
(3/4), Retinol 60% (3/5)**. The pattern isn't "Phase-0 was sloppy uniformly";
it's **"specific Phase-0 dispatches with hard-to-find PubMed evidence got
hallucinated PMIDs"**. The targeted refresh approach (audit → refresh
high-fab cases) is more efficient than re-researching all 90 packets.

**Findings reviewed (categorized by matrix relevance):**

| Finding | Type | Captured in | Matrix? |
|---------|------|-------------|---------|
| Retinol fabrication cluster (3 PMIDs) refreshed | research-quality refresh | Tranche 6 commit 31ec7b8 | NO — research data quality |
| Myristyl Alcohol fabrication refreshed | research-quality refresh | Tranche 6 commit 31ec7b8 | NO |
| Phase-0 PMID audit infrastructure delivered | operational tooling | `docs/ops/scripts/audit_phase0_pmids.py` | NO |
| Failure-mode characterization refined | doctrine documentation | Updated deferred_judgment entry | NO |
| PR #7 HSP verification gap (Codex P2) | operational fix | grind-tranche-5 commit 082f519 | NO |

**Outcome: NO matrix changes.** SIX consecutive "no change" checkpoints
(#1–#6). The matrix continues to perform as designed across the Grind
Phase. The audit work in Tranche 6 surfaced no admissibility-decision
issues — it was data-quality cleanup at the evidence-source layer.

### Meta-finding update: the audit pass IS the next-step pattern

Checkpoint #5 surfaced the watch-list aging policy as an **emergent
structural-failure-mode-discovery mechanism**. Checkpoint #6 demonstrates
the **next phase**: when the aging policy surfaces a class-level finding,
the response is a **bounded, scriptable audit pass** that confirms or
disconfirms the prevalence of the issue.

Tranche 6's audit script is the template:
- Programmatic check of all packets in a defined cohort
- Pass/mismatch/drift bucketing for actionable triage
- Targeted refresh for confirmed problems (not re-research everything)
- Rerunnable as integrity smoke test

This pattern should generalize to other failure modes the watch-list
aging policy might surface in future tranches.

### Watch list updates from prior checkpoints

- **🟢 RESOLVED (this checkpoint) — Phase-0 PMID-audit pass**: implemented
  in Tranche 6, ran against 90 packets, 2 packets refreshed. Audit script
  is rerunnable for future periodic checks.

- **STILL QUEUED for pre-launch sprint — Captcha-class fetcher hardening**.

- **🟡 STILL QUEUED — SCCS PDF URL drift** (canonical 404, legacy works).
  Update fragrance-allergens.md template default. Low-priority; should
  resolve in Tranche 7.

- **🟡 STILL QUEUED — EU Reg 2023/1545 source-availability gap**
  (legislation.gov.uk Annex III mirror missing post-2023 entries).
  Verifier should add archive.org as fallback URL pattern. Pre-launch sprint.

- **🟢 OBSERVED — Anti-cellulite botanical class CIR-coverage gap**
  (Hedera, Aesculus, Ruscus). Research-prioritization signal; not actionable
  as single fix. Track but no action item.

### New watch list items from Tranche 6

- **🟡 NEW — verify_sources.py post-import hook**: Codex flagged HSP missing
  verification.json entry on PR #7 (3rd time this pattern across PRs #5/#6/#7).
  The fix is automatic-running of verify_sources.py after batch import. Add
  to pre-launch sprint scope.

- **🟢 OBSERVED — "Famous-paper hallucination tell" pattern**: Phase-0 packets
  citing canonical foundational papers (Kligman, Griffiths, Blaner, de Groot
  type author/topic stubs) deserve extra scrutiny in any future audit pass.
  Already captured in deferred_judgment. Operational signal for future
  audit-script refinements.

**Cadence note:** Six consecutive "no change" checkpoints. The matrix
continues to be stable AND the meta-pattern (aging policy surfaces
structural issues; bounded audits confirm/disconfirm prevalence; targeted
refreshes resolve the actionable cases) is becoming the standard
operational loop.

**Time to review:** ~25 min.

**Next checkpoint:** Triggered by next tranche close-out OR after Phase-0
PMID audit becomes part of the periodic integrity-smoke routine.

---

## Checkpoint #7 — 2026-04-28

**Corpus state:** 273 packets in DB / 273 files / 273 web/data / 273
verification entries — full 4-way alignment. Up from 267 at checkpoint #6
= +6 net packets in Tranche 7 (sub-batch 15).

**Reviewer:** Claude Code (autonomous tranche close-out following the
"mixed Tranche 7" recommendation from Tranche 6 summary: side commit for
verify_sources hook + research dispatches + frontend updates in parallel).

**Deferred entries since last review:** 1 NEW file —
`deferred_judgment/2026-04-28-cir-qrt-cap-omission-rosmarinus.md` —
documenting a NEW class of CIR QRT data-quality issue distinct from
Scutellaria's column-swap pattern.

### What Tranche 7 actually did

1. **Side commit: post-import hook landed.** `--auto-verify` flag default-on
   for both `import-research` and `batch-import-research`. Resolves the
   recurring "verification.json missing entries" Codex P2 pattern that
   surfaced 5 times across PRs #5/#6/#7/#8. Validated end-to-end during
   sub-batch 15 — every packet got its verification entry auto-generated.

2. **Frontend Round 1 shipped in parallel.** 3 UI changes via background
   subagent:
   - InsufficientHeadline reframed (positive framing — "No regulator has
     issued a verdict on this ingredient" + evidence_summary rendering for
     empty-regulatory-entries packets)
   - known_concerns variant rendering by length (≥200 chars → editorial
     paragraph blocks; <200 → compact bullets)
   - Per-source VerificationBadge on SourceCard

3. **Sub-batch 15 research: 7 packets.** Botanical extracts + plant oils.
   Notable: 1 critical REFRESH (Rosmarinus Officinalis Leaf Extract) that
   corrected a 6-day-old encoding error.

4. **NEW failure mode discovered: CIR QRT cap-omission.** Different from
   Scutellaria's column-swap (Tranche 5). The QRT abbreviation drops
   numerical caps into qualifier-only conditions. Documented in deferred
   entry; proposed audit script architecture.

5. **Botanical-extract template extended with 6 plant-part patterns.**
   The corpus has now generated enough botanical examples to formalize
   six observed patterns: within-species split-verdict, all-parts-safe,
   across-species split-verdict, conservative-cross-preparation,
   plant-part split-coverage, cross-group-citation drift.

### Findings reviewed (categorized by matrix relevance)

| Finding | Type | Captured in | Matrix? |
|---------|------|-------------|---------|
| Post-import hook landed; default-on | architecture | Tranche 7 commit b7915f0 | NO — operational tooling |
| Frontend Round 1: 3 UI updates | architecture | Tranche 7 commit bb1b703 | NO — UX |
| Sub-batch 15: 7 packets imported (zero validation failures) | research output | Tranche 7 commit 3e1c210 | NO |
| Rosmarinus refresh: 0.2% leave-on cap encoding correction | research-quality refresh | Tranche 7 commit 3e1c210 | NO |
| **NEW failure mode: CIR QRT cap-omission** | NEW failure-mode class | `deferred_judgment/2026-04-28-cir-qrt-cap-omission-rosmarinus.md` | NO — but motivates new audit script |
| 6 plant-part patterns documented in botanical-extract template | encoding pattern documentation | `research/templates/botanical-extract.md` | NO — class-rule docs |
| **Aloe Barbadensis Flower Extract finding**: leaf-derived 50 ppm anthraquinone cap applied to Flower too | encoding observation | Aloe Flower packet | NO — F5E3 byproducts handles correctly |
| Anti-cellulite botanical CIR-coverage gap (Hedera + Arctium Root joins the pattern) | corpus-pattern observation | Arctium agent finding | NO — research-prioritization signal |
| Old `rosmarinus-officinalis-leaf-extract` orphan removed from verification.json | cleanup | Tranche 7 commit 3e1c210 | NO |

**Outcome: NO matrix changes.** SEVEN consecutive "no change" checkpoints
(#1–#7). The matrix continues to perform as designed.

### Meta-finding update: the bounded-audit-script pattern is REPEATABLE

Tranche 6 demonstrated the cycle: aging-policy surfaces a class-level
finding → bounded scriptable audit confirms/disconfirms prevalence →
targeted refresh resolves actionable cases.

**Tranche 7 reuses the same cycle for a NEW failure mode:**
- Methylparaben PMID-fabrication discovered → audit_phase0_pmids.py written → 4 fabrications across 2 packets confirmed → refreshed
- Rosmarinus QRT cap-omission discovered → `audit_qrt_cap_omission.py` proposed (same architecture) → would identify ~30-60 candidate packets → refresh actionable cases

**The pattern has now generalized**: a class-level finding drives one
audit script. Two scripts already (PMID-fabrication, proposed QRT
cap-omission) — both follow the same template:

```
1. Filter packets matching a structural signal
2. For each, fetch authoritative source
3. Compare claimed vs actual
4. Bucket findings (pass / mismatch / drift / non-applicable)
5. Identify actionable refresh candidates
```

This is becoming the standard **"detect a research-quality bug class →
audit script → targeted refresh"** loop. Should be part of the standard
pre-launch sprint deliverables.

### Watch list updates from prior checkpoints

- **🟢 RESOLVED — verify_sources.py post-import hook** (5-PR-recurring P2,
  committed in this tranche as b7915f0). Validated end-to-end in
  sub-batch 15.
- **STILL QUEUED for pre-launch sprint — Captcha-class fetcher hardening**.
- **🟡 STILL QUEUED — SCCS PDF URL drift** (canonical 404, legacy works).
  Update fragrance-allergens.md template default. Low-priority operational.
- **🟡 STILL QUEUED — EU Reg 2023/1545 source-availability gap**
  (legislation.gov.uk Annex III mirror missing post-2023 entries).
  Pre-launch sprint scope.
- **🟢 RESOLVED — Phase-0 PMID-audit pass** (Tranche 6).
- **🟢 OBSERVED — Anti-cellulite botanical class CIR-coverage gap**:
  Arctium Lappa Root joins Hedera Helix in the "popular cosmetic active
  uncovered by CIR" category. Pattern is now firmly established —
  research-prioritization signal for Phase 2.

### New watch list items from Tranche 7

- **🔴 NEW — Phase-0 QRT cap-omission audit pass** (motivated by Rosmarinus
  refresh discovery; ~30-60 candidate packets; tractable scriptable). Should
  run BEFORE pre-launch sprint per aging policy. Architectural template
  already proven by audit_phase0_pmids.py.

- **🟡 NEW — Houttuynia refresh trigger**: CIR Scientific Literature
  Review (Dec 2025) is in flight; Tentative or Final Report likely in
  2026-2027. Refresh-watch when CIR publishes.

- **🟡 NEW — Plant-Derived Edible Oils CIR Draft Report (March 2026)**:
  may add new conclusions for the ~10 plant-oil packets currently citing
  the 2017 mega-report. Refresh-watch when finalized.

**Cadence note:** Seven consecutive "no change" checkpoints. The matrix
is demonstrably stable across 273 packets and ~15 dispatch waves. The
operational discipline (aging policy + bounded audits + targeted
refreshes + post-import auto-verify) has emerged as the project's
"integrity infrastructure" — distinct from the matrix itself but
complementary to it.

**Time to review:** ~30 min (focused; included template documentation
update).

**Next checkpoint:** Triggered by Tranche 8 close-out, OR after the
QRT cap-omission audit script lands (whichever comes first).

---

## Checkpoint #8 — 2026-04-30

**Corpus state:** 273 packets in DB / 273 files / 273 web/data / 273
verification entries — full 4-way alignment, **unchanged from
checkpoint #7**. This is the first checkpoint where the corpus did not
grow between checkpoints. Tranche 8 was a calibration tranche, not a
research-throughput tranche.

**Reviewer:** Claude Code (autonomous tranche close-out following the
hybrid-cadence call from this checkpoint's planning discussion:
tranche-aligned for documentation continuity, packet-count-aligned
substantive review deferred to checkpoint #9 at corpus=300).

**Deferred entries since last review:** 0 NEW files. The existing
Rosmarinus entry (`2026-04-28-cir-qrt-cap-omission-rosmarinus.md`)
was UPDATED with a calibration section reflecting the Tranche 8 audit
outcome, but no new entries were created.

### What Tranche 8 actually did

Tranche 8 was the watch-list aging policy in action: checkpoint #7
named the QRT cap-omission audit pass as the next bounded-audit-script
deliverable. Tranche 8 wrote it, ran it, and triaged the output.

1. **PR #12 (commit 5ff8307): QRT cap-omission audit script + initial
   triage report.** New script
   `docs/ops/scripts/audit_qrt_cap_omission.py` modeled on
   `audit_phase0_pmids.py` (pattern reuse — third script following the
   "bounded audit + bucket findings + actionable triage" template).
   Output: 273 packets scanned, 43 candidates against the predicate
   (status approved/restricted + null max_concentration + empty
   safety_thresholds + qualifier text in conditions), bucketed
   31 `needs_fr_check` / 12 `qrt_only` / 0 `no_cir_source`. Codex
   review during the PR refined the source classifier to recognize
   CIR-style PubMed/IJT safety assessments as FR-like cross-check
   material — a meaningful classifier improvement that nearly doubled
   the actionable count without changing total candidates.

2. **PR #13 (commit dcca82f): triage log + calibration update.**
   Stratified manual triage of 16 candidates (batch 1: 6 high-impact
   formulation workhorses + stratified sample of 10 across 7 ingredient
   classes — botanicals, emollients, salts, fragrance allergens,
   preservatives, surfactants, fatty acids). Triage outcome: **0
   `true_cap_omission`, 14 `false_positive_as_used`, 2
   `already_encoded_non_percent_cap`**. New artifact
   `docs/ops/tranche_8_triage_log.md` documents per-candidate findings,
   methodology, calibration insight, and refined hypothesis.

### Findings reviewed

| Finding | Type | Captured in | Matrix? |
|---------|------|-------------|---------|
| QRT cap-omission audit script written | architectural | PR #12 | NO — operational tooling |
| 43 candidates surfaced by Phase-1 predicate | audit output | `qrt_cap_omission_audit_report.json` | NO |
| Codex P1 classifier refinement (PubMed/IJT as FR-like) | audit precision improvement | PR #12 commit d172fd3 | NO |
| Stratified triage of 16 candidates → 0 true cap-omissions | calibration outcome | `tranche_8_triage_log.md` | NO — calibration, not classification |
| **Rosmarinus reframed: rare specific case, not corpus-wide class** | hypothesis revision | Rosmarinus deferred-judgment doc updated | NO — encoding-completeness, not admissibility |
| Phase-2 PDF-parsing audit deferred (no urgency given calibration) | scope decision | This checkpoint | NO |

**Outcome: NO matrix changes.** EIGHT consecutive "no change"
checkpoints (#1–#8). The matrix continues to perform as designed.

### Meta-finding: calibration as a valid tranche outcome

Checkpoint #7 noted that the bounded-audit-script pattern had
generalized into a standard "detect a research-quality bug class →
audit script → targeted refresh" loop. **Tranche 8 demonstrates the
loop's other terminal state**: the audit confirms the bug class
exists at low prevalence (or doesn't generalize beyond the original
discovery), and the right outcome is calibration + log + close, NOT
refresh.

This matters for trust architecture. A directory that publishes only
confirmed findings looks less trustworthy than one that publishes
*disconfirmed* hypotheses too. The Tranche 8 triage log explicitly
documents that the original "30-60 candidates" estimate was
disconfirmed by stratified manual triage — that's a calibration
artifact future research sessions can cite.

The bounded-audit-script pattern now has both terminal states
demonstrated:
- **Audit confirms class** → Tranche 6 (PMID fabrication, 4 confirmed
  across 2 packets, refresh shipped)
- **Audit disconfirms class** → Tranche 8 (QRT cap-omission, 0/16
  confirmed, calibration logged, no refresh)

### Watch list updates from prior checkpoints

- **🟢 RESOLVED — Phase-0 QRT cap-omission audit pass** (was the top
  new item from checkpoint #7). Audit ran. 0 true cap-omissions in
  triaged stratified sample. Phase-2 PDF-parsing audit deferred.
- **STILL QUEUED for pre-launch sprint — Captcha-class fetcher
  hardening**. Unchanged.
- **🟡 STILL QUEUED — SCCS PDF URL drift**. Unchanged.
- **🟡 STILL QUEUED — EU Reg 2023/1545 source-availability gap**.
  Unchanged.
- **🟡 STILL QUEUED — Houttuynia refresh trigger** (CIR Tentative or
  Final Report still in flight). Unchanged.
- **🟡 STILL QUEUED — Plant-Derived Edible Oils CIR Draft Report
  refresh trigger**. Unchanged.

### New watch list items from Tranche 8

- **🟡 CONDITIONAL — Phase-2 narrower-predicate audit**: only build
  if a future packet refresh surfaces another genuine cap-omission
  case. The narrower predicate would target FR sentences matching
  `safe.{0,200}\d+(\.\d+)?\s*%[^.]{0,80}(leave-on|rinse-off|in
  lip|maximum)` for the INCI where the QRT row does NOT carry the
  percentage. Trigger: 1 more confirmed Rosmarinus-pattern case
  found in normal research. Otherwise leave deferred — the calibrated
  base rate doesn't justify the parser-build cost.

### Cadence note

Eight consecutive "no change" checkpoints. The matrix is demonstrably
stable across 273 packets, ~15 dispatch waves, and the full
"integrity infrastructure" rollout (post-import hook, CI gate, two
audit scripts, two terminal states demonstrated for the audit-loop
pattern).

This checkpoint is the **first lightweight one** in the log — Tranche
8 was a calibration tranche that did not grow the corpus, so the
checkpoint is intentionally short. The convention being established
here: tranche-aligned checkpoints stay in the log for cadence
continuity even when substantively empty, but their length tracks the
substantive content of the tranche, not the period since the prior
checkpoint.

**Time to review:** ~15 min (lightweight; calibration content
already documented in PR #12 + #13).

**Next checkpoint:** Triggered by corpus reaching 300 packets at the
close of Tranche 9 (research-throughput tranche). At that point the
checkpoint becomes substantive again — new deferred-judgment entries
expected from Tranche 9's research output, plus matrix-relevance
review of any new failure modes surfaced.
