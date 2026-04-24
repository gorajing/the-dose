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
