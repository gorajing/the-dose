# Grind Tranche 6 — Final Summary

**Status:** COMPLETE 2026-04-26 (integrity-pass tranche; ~2.5 hr push).
**Branch:** `grind-tranche-6` (off `grind-tranche-5` at `ae7182e`; PR #7 still open).
**Net corpus:** 267 → 267 packets (0 net new; 2 REPLACE refreshes for PMID fabrications).

---

## Headline numbers

- **0 new packets, 2 critical REFRESHES** (both Phase-0-era PMID fabrications)
- **NEW operational tooling**: `docs/ops/scripts/audit_phase0_pmids.py` — automated PubMed PMID verification
- **Audit pass executed** against 90 Phase-0-era packets (128 PubMed sources): **4 fabrications confirmed across 2 packets** (3% corpus-wide rate)
- **Failure-mode characterization sharpened**: "famous-paper hallucination tell" — Phase-0 agent could name correct authors+topics but confabulated PMIDs that hit unrelated real papers
- **PR #7 Codex P2 fix landed** (HSP verification entry — same pattern as PRs #5/#6)
- **405/405 tests pass; 0 audit errors; 0 projection drift; 267/267/267 alignment**
- **0 matrix changes** — 6th consecutive "no change" checkpoint

## Why this tranche has 0 new packets

Per the Tranche 5 summary's strategic recommendation, Tranche 6 followed the **"audit-then-grow"** discipline:

> The PMID cluster is now one of those canaries; running the audit while it's fresh, before more packets land that might also need review, is the disciplined call.

This was an **integrity-pass tranche**. Building the audit infrastructure, running it, and acting on findings is more valuable than adding more packets that might need similar audits later.

## The Phase-0 PMID audit

### Motivation

Methylparaben refresh in Tranche 5 sub-batch 13 surfaced a multi-layered hallucination: the original Phase-0 packet had 3 of 4 PMIDs pointing at completely unrelated papers (PMID 34921565 = phenoxyethanol contact dermatitis, claimed methylparaben patch test). 75% fabrication rate on a single packet was alarming.

Logged to `deferred_judgment/2026-04-26-phase0-pmid-fabrication-cluster.md` with proposed audit scope: ~50-80 Phase-0 packets, automatable, ~1-2 hr agent time.

### Implementation: `docs/ops/scripts/audit_phase0_pmids.py`

The script:
1. Iterates all packets with `last_researched_at < 2026-04-18` (Phase-0 cutoff)
2. For each PubMed source, extracts PMID from URL (with `is_legitimate_non_pubmed_source()` filter for PMC/journal-DOI/preprint URLs)
3. Fetches paper metadata via NCBI esummary E-utilities (0.4s rate-limit delay)
4. Compares actual paper title vs packet's claimed `source.title`
5. Buckets findings: **pass** / **drift** (heuristic uncertain) / **mismatch** (confirmed fabrication) / **dead** / **non_pmid_legitimate**
6. Writes report to `docs/ops/phase0_pmid_audit_report.json`

Wall time: ~50s for 128 sources.

### Audit results

| Status | Count | Interpretation |
|---|---|---|
| **pass** | 79 (62%) | Ingredient name verified in actual PubMed paper title |
| **drift** | 42 (33%) | Heuristic false positive (paper IS about ingredient but title uses common name, not INCI). NOT actionable. |
| **mismatch** | 4 (3%) | **Confirmed fabrications across 2 packets** |
| **non_pmid_legitimate** | 3 (2%) | PMC URLs + SAGE Pub DOI URLs (valid published sources, just not PMID-formatted). NOT actionable. |

**Only 2 packets actually needed refresh**: retinol.json (3 fabrications) and myristyl-alcohol.json (1 fabrication).

### Failure-mode characterization (sharpened by Tranche 6)

**The Methylparaben/Retinol/Myristyl-Alcohol pattern**: The original Phase-0 research agent had **correct domain knowledge** (knew which authors study what, knew canonical foundational papers) but couldn't actually retrieve PubMed entries. So it generated plausible-looking citations:
- Correct author name
- Correct ingredient + topic combination
- Correct era / journal
- **Confabulated PMID** that happens to be a valid 7-digit integer pointing at a real but unrelated paper

**"Famous-paper hallucination tell"** (Retinol agent insight): the bad citations all named real, well-known dermatology authors (Griffiths, Kligman, Blaner) writing on the topics they're actually known for — but with PMIDs pointing nowhere near. This is the classic LLM citation failure where the agent reconstructs canonical-sounding bibliographic stubs from training data and invents identifiers.

**Why URL-fetch verifiers don't catch this**: PMID URLs return HTTP 200 (the paper exists, just isn't the right one). The verifier's URL-fetch check passes silently.

**Why the audit catches it**: NCBI esummary returns the actual paper title, which can be compared against the packet's claimed title. Mismatches are unambiguous.

## Refreshes

### retinol.json — 3 fabrications + compounding errors

| Bad PMID | Verified Replacement |
|---|---|
| 9699111 (claimed Griffiths 1993 melasma) | 8217756 (Griffiths CE et al. 1993, Br J Dermatol 129(4):415-421 — same paper, correct PMID) |
| 10072990 (claimed Kligman retinol fine lines) | 17515510 (Kafi R et al. 2007, Arch Dermatol 143(5):606-612 — actual canonical RCT) |
| 16910140 (claimed Blaner J Lipid Res 1989) | 23625372 (O'Byrne SM, Blaner WS 2013, J Lipid Res 54(7):1731-1743 — author count + year were ALSO wrong, not just PMID) |

**Plus compounding errors fixed**:
- "Blaner 1989" was DOUBLE-WRONG (24-year discrepancy + author count off)
- evidence_summary attributed Kafi-style findings to non-existent "Kligman et al. 1998" citation
- CIR QRT page reference vague ("R section") → fixed to p. 115
- SCCS/1639/21 excerpt verbose framing dropped, matched to PDF verbatim
- EU Reg 2024/996 Annex III entry 376 confirmed correct (0.05% RE body lotion / 0.3% RE other leave-on)

### myristyl-alcohol.json — 1 fabrication

| Bad PMID | Verified Replacement |
|---|---|
| 3358168 (claimed contact allergy → actual neurosyphilis) | 3180775 (de Groot AC et al. 1988, Contact Dermatitis 19(1):76-7 — IS the right paper) |

**Sharp insight from this refresh**: The de Groot paper IS about myristyl alcohol cosmetic allergy. The original Phase-0 agent identified de Groot as the relevant author **correctly**, then hallucinated the PMID rather than retrieving it. This validates the "correct domain knowledge + fabricated identifier" hypothesis.

## Calibration of the failure-mode hypothesis

**Methylparaben's 75% fabrication rate (Tranche 5) was an OUTLIER, not the corpus norm.**

The corpus-wide rate is ~3% mismatch. But specific packets DO have very high rates:
- Methylparaben: 75% (3/4)
- Retinol: 60% (3/5)

The pattern isn't "Phase-0 was sloppy uniformly"; it's **"specific Phase-0 dispatches with hard-to-find PubMed evidence got hallucinated PMIDs"**. Famous-paper packets are the highest-risk class.

The targeted refresh approach (audit → refresh just the high-fab cases) is more efficient than re-researching all 90 packets. The audit script is reusable for future periodic checks.

## PR #7 Codex P2 fix (cross-branch)

While Tranche 6 was running, Codex reviewed PR #7 (Tranche 5) and flagged:

> Hydrolyzed Soy Protein packet missing matching `web/verification.json` entry → `getPacketVerification` returns null, ingredient page renders without verification status banner.

Same pattern as PRs #5 and #6. Cherry-picked the verify_sources.py output back to grind-tranche-5 as commit 082f519. PR #7 should now ship clean.

**Watch list addition**: `verify_sources.py post-import hook` — automate this so it stops being a per-PR Codex finding. Pre-launch sprint scope.

## Templates state (8 formalized; no changes this tranche)

Tranche 6 was integrity-focused; no new templates formalized.

## Watch list status (post-Tranche-6)

| Item | Status |
|---|---|
| **Phase-0 PMID-audit pass** | 🟢 RESOLVED in Tranche 6 (audit ran, 2 packets refreshed) |
| **TiO2 nano-form sub-scope** | Closed at checkpoint #5 |
| **Methylparaben SCCS miscitation** | Resolved Tranche 5 |
| **Captcha-class fetcher hardening** | Still queued for pre-launch sprint |
| **Verifier substring-match limitation** | Substantive fix landed PR #5+#6; integration testing for pre-launch |
| **🟡 SCCS PDF URL drift** | Still queued; resolve in Tranche 7 |
| **🟡 EU Reg 2023/1545 source-availability gap** | Pre-launch sprint |
| **🟡 NEW: verify_sources.py post-import hook** | 3rd time this pattern (PRs #5/#6/#7); automate in pre-launch sprint |
| **🟢 OBSERVED: Anti-cellulite botanical CIR-coverage gap** | Research-prioritization signal |
| **🟢 OBSERVED: "Famous-paper hallucination tell" pattern** | Operational signal for future audits |

## Time spent

- Audit script authoring: ~30 min
- Audit script execution: ~1 min wall time
- Audit script refinement (PMC URL handling) + re-run: ~10 min
- Refresh agent dispatch + completion: ~6 min wall time (parallel)
- Refresh review + import + sanity: ~15 min
- Cross-branch HSP fix (PR #7): ~10 min
- Matrix checkpoint #6 + this summary: ~30 min
- **Total: ~2 hr** (the audit was the work)

## Branch state

- 2 commits since `ae7182e` (Tranche 5 wrap):
  - `31ec7b8` (Phase-0 PMID audit + 2 refreshes + deferred_judgment update)
  - (this commit: matrix checkpoint #6 + tranche 6 summary)
- Tests green; web build clean; corpus integrity verified
- Ready for: open PR #8 against main from `grind-tranche-6`

## Honest meta-reflection

**Three architectural lessons compounded this tranche:**

1. **The "audit-then-grow" discipline paid off.** Building the audit infrastructure before more research lets us:
   - Catch the failure mode at scale (4 fabrications across 90 packets, not 1 lucky catch)
   - Calibrate the hypothesis (3% corpus-wide, not panic-mode)
   - Build reusable tooling (the audit can rerun anytime)

2. **The watch-list aging policy + bounded audit is the new standard pattern.** When a class-level finding emerges from an aging item, the response is: write a programmatic check, run it, bucket findings, refresh actionable cases. Tranche 6 demonstrated this cycle end-to-end.

3. **Integrity work beats volume work in the right tranches.** This tranche has 0 new packets but resolved 4 fabrications, built reusable audit tooling, sharpened the failure-mode characterization, and addressed a Codex P2 finding. The corpus is healthier than after a 10-packet research push that ignored the audit.

**Strategic question for Tranche 7**: with the Phase-0 PMID audit complete, the corpus is in good integrity shape. Reasonable next priorities:
- Resume research dispatches (high-frequency botanical/active backlog still substantial)
- Address the verify_sources.py post-import hook (now 3 PRs flagged it)
- Implement the verifier full-text PMID-content check (currently only checks URL fetches)

I'd recommend a **mixed Tranche 7**: 5-7 new research packets + the post-import hook as a side commit. Resume growth without losing integrity discipline.

Co-author trail: 2 Sonnet refresh agents + audit script (no LLM); orchestration by Claude Opus 4.7. All commits carry `Co-Authored-By: Claude Opus 4.7`.
