---
packet: scutellaria-baicalensis-root-extract
claim_index: N/A
support_origin: directly_stated
support_specificity: ingredient_specific
matrix_classification: ADMISSIBLE
reviewer_suggestion: ADMISSIBLE
created_at: 2026-04-25
ingredient: SCUTELLARIA BAICALENSIS ROOT EXTRACT
jurisdiction: cir
---

## Why this is logged here

Not a matrix-amendment proposal. This is an **upstream regulator data-quality issue** — the CIR Quick Reference Table appears to have a column-swap error that would produce an INCORRECT verdict if an agent trusted only the QRT row without cross-checking the Final Report PDF.

The packet itself is correctly encoded (cited the FR 09/2020 directly, status=approved, conditions=null, source verification=verified_live). The "deferred" item is whether to:
1. Report the QRT error to CIR (upstream)
2. Add explicit "QRT-vs-FR discrepancy" guard rails to the botanical-extract template / research-ingredient command
3. Audit the corpus for any prior packets that may have trusted a QRT row without FR cross-check (low risk — prior packets used the QRT mostly for ingredient-specific S verdicts where FR cross-check is less critical)

## Source context

**The discrepancy:**

CIR Sept 2022 QRT (`QuickReferenceTable_AllConclusionTypes.pdf`), page 499, Scutellaria section:

| Row | Finding |
|---|---|
| Scutellaria Baicalensis Extract (whole plant) | **S** (per QRT) |
| Scutellaria Baicalensis Root Extract | **I** (per QRT) |

CIR Final Report 09/2020 (`scutel092020FR.pdf`), page 13 CONCLUSION section, says the **opposite**:

| INCI | FR Verdict |
|---|---|
| Scutellaria Baicalensis Extract (whole plant) | **Insufficient** |
| Scutellaria Baicalensis Root Extract | **Safe** |
| Scutellaria Baicalensis Root Powder | **Safe** |
| Scutellaria Baicalensis Sprout Extract | **Insufficient** |

The Final Report's reasoning makes the verdict assignment make sense: the CIR Panel found ingredient-specific safety data for the root preparations (which are the commercial extracts — long use history, characterized flavonoid profile dominated by baicalein/baicalin/wogonin) but lacked sufficient data for whole-plant and sprout preparations.

The QRT page 499 row order suggests the rows are sorted alphabetically (`Extract` before `Root Extract`), and the Findings column appears to have been miss-keyed during QRT compilation — the S applied to the row above it, the I applied to the row below.

## What the packet does

The packet cites the Final Report PDF directly (not the QRT row) and uses the FR's Safe verdict. The encoded `support_excerpt` is the FR conclusion text at p. 13, not the QRT row. Source verification gate passes (`verified_live`). Predicted admissibility is ACTIVE.

The QRT-vs-FR discrepancy is documented in the packet's `evidence.known_concerns` so the discrepancy is preserved on the record:
> "QRT data-entry error noted: Sept 2022 QRT page 499 appears to swap the Findings columns for Scutellaria Baicalensis Extract (whole plant) and Scutellaria Baicalensis Root Extract — QRT lists Root Extract as Insufficient when the underlying Final Report 09/2020 says Safe. Cited the FR directly to avoid propagating the QRT error."

## Suggested matrix amendment (if any)

**No matrix amendment.** The matrix is functioning correctly — agents that read the FR get the right answer, the source_specificity classification is correctly `ingredient_specific`, the encoding is admissible.

**Suggested operational changes (not matrix-level):**

1. **Add to `research/templates/botanical-extract.md` and `.claude/commands/research-ingredient.md`:** Explicit guidance that when a QRT row shows SQ or I, agents MUST cross-check the Final Report PDF before encoding — and when a QRT row contradicts the FR, **trust the FR**. This is implicit current practice but worth making explicit after this incident.

2. **Optional: report to CIR.** The `cir-safety.org` site has a contact form. Worth a brief note describing the apparent column-swap on QRT page 499 so they can correct in the next QRT release. Not blocking; a courtesy.

3. **Audit prior corpus**: spot-check botanical packets that cite an SQ/I QRT row (without FR cross-check) for similar discrepancies. Low priority — most prior packets either cite unconditional S verdicts (where QRT-FR drift is unlikely) or already cite the FR.

## Cadence note

This is the **10th-13th "verify don't trust" agent correction in the grind-tranche-3-and-4 push** (CAS typos, fabricated FDA references, marketing-blog hallucinations, inverted exemplar premises) — but uniquely, this one is an UPSTREAM regulator data-quality issue, not an orchestrator-prompt or agent-encoding error. Worth tracking the category over time: "How often does the corpus surface upstream regulator errors that would otherwise propagate silently?"
