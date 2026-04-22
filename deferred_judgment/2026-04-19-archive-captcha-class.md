---
packet: sorbitol
claim_index: 0
support_origin: directly_stated
support_specificity: ingredient_specific
matrix_classification: ADMISSIBLE
reviewer_suggestion: audit archive capture for captcha/gate pages
created_at: 2026-04-19
acknowledged_at: 2026-04-20
ingredient: sorbitol
jurisdiction: cir
smoke_test: false
---

> **Checkpoint #1 (2026-04-20):** Acknowledged as edge case, not a matrix
> gap. Both bundled issues (captcha-class fetcher hardening + methylparaben
> SCCS miscitation) are research-quality / fetch-pipeline concerns, not
> admissibility-rule problems. Captcha detection is queued for the
> pre-launch sprint; methylparaben re-source action remains open and
> should be tracked in the research backlog.

## The observation

While auditing the verification gate (2026-04-19), the archived HTML for
`src-cir-2025-msx` (sorbitol, PubMed abstract URL) was a 170-byte reCAPTCHA
challenge page, not the actual abstract content. The verifier correctly
flagged this as a mismatch when HTML document-scope verification was wired in.

A subsequent live-refetch during verification succeeded and produced a
valid archive, so this specific packet is currently in `verified_document`
state. The underlying issue — that the archive-time fetcher can capture a
bot-challenge page as if it were real content — remains latent.

## New failure class (e): archive is a gate page

Distinct from the (a)-(d) taxonomy documented in this audit. Characterized by:
- small archive size (< ~2KB for HTML from a known publisher)
- content contains strings like "captcha", "verify", "checking your browser"
- SHA-256 stable across retries (same gate page every time)

## Why not fix now

Scope discipline: this is one packet, not a pattern. The fix (detect
challenge-page signatures at archive-write time and fail loudly) is a
Phase-0-style fetcher hardening, not a verifier-layer fix. Logging here
so it's not forgotten. The verifier's new HTML verification will continue
to catch this class when re-runs occur, so the risk is bounded.

## For the pre-launch sprint

When the verification cron + drift_flagged lifecycle lands, add a
challenge-page detector to the fetch path. Any archive ≤ 2KB + containing
challenge-like strings fails fetch and triggers a re-queue to an
alternative retrieval path (Europe PMC mirror, PMID-based).

---

## Separate issue found during same audit (2026-04-19): methylparaben SCCS miscitation

**Packet:** `methylparaben.json`
**Source:** `src-sccs-1514` — URL `https://health.ec.europa.eu/publications/revised-opinion-parabens_en`

**What was found:**
1. The URL returns HTTP 404 (gate reports `live_unavailable`).
2. The correct URL is
   `https://health.ec.europa.eu/publications/opinion-parabens-updated-request-scientific-opinion-propyl-and-butylparaben-colipa-p82-preservatives_en`.
3. **However**, SCCS/1514/13 is titled "Opinion on Parabens — Updated request
   for a scientific opinion on propyl- and butylparaben." WebFetch confirms
   the document does not discuss methylparaben specifically. The packet's
   claim — "SCCS/1514/13 explicitly concluded methylparaben safe at 0.4%" —
   appears to be a miscitation. The original methylparaben safety
   conclusion traces to SCCP/0874/05 (2005), not SCCS/1514/13 (2013).

**Why this is research-quality, not tooling:**
The regulatory_entry asserts `max_concentration=0.4` on SCCS authority.
If SCCS/1514/13 doesn't actually make that claim, the entry's
`support_origin=directly_stated, support_specificity=ingredient_specific`
classification is also wrong. Correcting this requires either:
(a) re-sourcing to the correct SCCP/SCCS opinion that does cover methylparaben
(b) dropping the SCCS coverage for methylparaben and relying on CIR alone

Both options change what claims the packet makes. That is outside the
bounded "mechanical repair" scope of the 2026-04-19 verifier fix.

**Current state:** Packet is `partial` in the verification gate (CIR verifies;
SCCS is live_unavailable). Gate honestly reflects the issue. Web UI will
render "Partially verified — one or more sources unreachable."

**Action queued for sprint:** Re-source methylparaben's SCCS coverage, or drop
it and note the coverage reduction in the packet's `coverage_scope`.
