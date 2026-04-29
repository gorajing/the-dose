---
packet: rosmarinus-officinalis-rosemary-leaf-extract
claim_index: N/A
support_origin: directly_stated
support_specificity: ingredient_specific
matrix_classification: ADMISSIBLE
reviewer_suggestion: ADMISSIBLE
created_at: 2026-04-28
ingredient: ROSMARINUS OFFICINALIS (ROSEMARY) LEAF EXTRACT
jurisdiction: cir
---

## Why this is logged here

Not a matrix-amendment proposal. This is a **NEW class of CIR QRT
data-quality issue** distinct from (but architecturally related to) the
Scutellaria column-swap finding from 2026-04-25.

Tranche 7 sub-batch 15's Rosmarinus refresh discovered that the CIR Sept
2022 QRT **abbreviates the SQ verdict for Rosmarinus Officinalis Leaf
Extract by collapsing the 0.2% leave-on numerical cap into the generic
"non-sensitizing" qualifier**. The Final Report (Draft Final Report
5/16/2014; Panel meeting 6/9-10/2014; Fiume et al., Int J Toxicol
37(3_suppl):12S-50S, 2018) says explicitly:

> "Leaf Extract and Flower Extract specifically are safe at ≤0.2% in
> leave-on products and safe as used in rinse-off products, when
> formulated to be non-sensitizing."

The QRT row at p. 494 carries only:

> "...safe in the present practices of use and concentration in cosmetics
> described in this safety assessment when formulated to be non-sensitizing..."

The numerical cap is **omitted from the QRT abbreviation**. An agent
reading only the QRT row would encode `status: approved, conditions:
"non-sensitizing"` — losing the cap entirely.

## Distinguishing this from the Scutellaria pattern

| Pattern | Failure mode | Detection signal |
|---|---|---|
| **Scutellaria (Tranche 5)** | Column-swap: QRT row attributes Finding to wrong ingredient | QRT findings contradict FR for the same ingredient |
| **Rosmarinus (this)** | Cap-omission: QRT row drops numerical cap into generic SQ qualifier | QRT shows SQ + qualifier-only condition; FR has numerical cap not in QRT |

Both motivate the SAME operational rule (the QRT-vs-FR cross-check in
the botanical-extract template), but they're different failure modes
that an audit script would need to catch differently.

## Source context

The original `rosmarinus-officinalis-leaf-extract.json` packet (sub-batch
1, 2026-04-22) encoded ROSMARINUS OFFICINALIS (ROSEMARY) LEAF EXTRACT
as `status: approved` with `conditions: "Safe when formulated to be
non-sensitizing"` — **MISSING the 0.2% leave-on cap entirely**. That
packet was built using only the QRT abbreviation; no FR cross-check was
performed.

The Tranche 7 refresh (canonical-slug rename to
`rosmarinus-officinalis-rosemary-leaf-extract.json`) corrects to:
- `status: restricted`
- `max_concentration: 0.2`
- `safety_thresholds[]` populated with `product_type: leave_on, safe_concentration: 0.2`
- Conditions text encoding the FR's actual rule

The old packet has been deleted from disk; the DB record was REPLACED by
the new packet during sub-batch 15 import.

## Why this matters at corpus level

The Phase-0 PMID-fabrication audit (Tranche 6) showed that one type of
research-quality bug — fabricated PMIDs — affected 4 PMIDs across 2
packets in Phase 0. The Rosmarinus discovery raises the question: **how
many other Phase-0 / early-tranche packets encoded SQ-verdict ingredients
without checking the FR for caps?**

The detection signal: any packet with `status: approved` (or
`restricted`) and `conditions` containing "non-sensitizing",
"non-irritating", or similar qualifier text — but with `max_concentration:
null` AND no `safety_thresholds[]` entries. Could be legitimate (the FR
truly has no cap) OR could be the Rosmarinus pattern (the cap is in the
FR but didn't make it into the packet because only the QRT was read).

Audit pass would need to:
1. Identify candidate packets matching the signal (above)
2. For each, fetch the FR PDF cited in the source records
3. Search the FR PDF for numerical concentration limits applied to the
   specific INCI
4. If found and not encoded in the packet → flag for refresh

Estimated scope: probably 30-60 candidates (any SQ-verdict botanical or
preservative). Tractable, scriptable. Same architectural pattern as the
Phase-0 PMID audit script.

## Suggested operational changes (not matrix-level)

**Phase-0 QRT-cap-omission Audit Pass** — proposed scope and trigger:

- **Scope**: all packets where (status in {approved, restricted}) AND
  (conditions text mentions "non-sensitizing"/"non-irritating"-type
  qualifier) AND (max_concentration is null) AND (safety_thresholds is
  empty). Filter to Phase-0 / pre-template-update packets first.
- **Implementation**: `docs/ops/scripts/audit_qrt_cap_omission.py`,
  similar architecture to `audit_phase0_pmids.py` (programmatic check +
  bucket findings + identify packets needing refresh).
- **Trigger**: should run BEFORE pre-launch sprint per the watch-list
  aging policy.

## Suggested matrix amendment (if any)

**No matrix amendment.** The matrix is functioning correctly — the SQ
verdict is admissible regardless of whether the cap is encoded. The
encoding-completeness issue is research-quality, not admissibility.

But the verifier OR the import pipeline could add a heuristic check:
when a packet's source.title contains an FR PDF reference AND the
packet's conditions text contains qualifier language AND
max_concentration is null, surface a warning ("Did you check the FR for
a numerical cap?"). That would be a soft signal at import time, not
a blocking gate.

## Cadence note

This is the **2nd architectural-class finding from the watch-list aging
policy in 2026-04** (after Phase-0 PMID-fabrication). The pattern continues:
items that survive multiple checkpoints reveal not just the surface issue
but a deeper class of issues that single-instance review wouldn't have
surfaced. **Both findings now have proposed audit scripts; Tranche 7's
post-import hook + the two audit scripts together form a "structural-bug
prevention" trio that should be part of the standard pre-launch sprint
deliverables.**
