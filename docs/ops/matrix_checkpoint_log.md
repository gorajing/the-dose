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
