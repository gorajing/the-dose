---
ingredient: tocopherol
sonnet_packet: calibration/sonnet/tocopherol.json
original_packet: research/tocopherol.json
reviewer: opus-4-7
reviewed_at: 2026-04-17T06:30:00Z
---

## Summary
- Total claims in Sonnet packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Total claims in original packet: 1 (1 regulatory_entry, 0 safety_thresholds, 0 byproducts)
- Classification disagreements: 0
- Admissibility-outcome disagreements: 0
- Missed sources: 1 (the 2014 CIR Final Report PDF, `src-cir-2014-fr`); 2 added by Sonnet (PMID 12537931 original CIR IJT 2002, and two extra PMIDs surfaced in `evidence.pubmed_pmids` only)
- Overall verdict: minor-drift

## Classification table

| Claim | Sonnet (origin/specificity) | Original (origin/specificity) | Disagreement? |
|---|---|---|---|
| regulatory_entries[0] — CIR approved, source=src-cir-qrt | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No |

No safety_thresholds or byproducts in either packet. Both claims resolve to `_ADMISSIBLE` under the §7 rule matrix at `src/thedose/application/admissibility.py:150` (`("directly_stated", "ingredient_specific") → _ADMISSIBLE`). Admissibility outcomes identical.

## Source-level comparison

### Shared sources

| Source ID | Sonnet (verification / specificity) | Original (verification / specificity) | Disagreement? |
|---|---|---|---|
| src-cir-qrt | pdf_text / ingredient_specific | pdf_text / ingredient_specific | No |
| src-pmid-30235959 (Fiume 2018) | web_text / ingredient_specific | manual_read / ingredient_specific | Minor — verification_method drift |

Both packets carry the QRT with identical `source_type=cir_report`, `authority_level=peer_reviewed`, `retrieval_method=pdf_text`, `verification_method=pdf_text`, and `source_specificity=ingredient_specific`. The excerpt text is functionally identical (Sonnet: `"Tocopherol | S | | IJT 21 (S3):51-116, 2002; Final report 03/2014 available from CIR"`; original: `"Tocopherol | S | [no detail column entry] | IJT 21 (S3):51-116, 2002; Final report 03/2014 available from CIR"`). Same page reference (`p. 133`). The Fiume 2018 paper is shared by PMID (30235959) but the original IDs it as `src-fiume-2018` while Sonnet IDs it as `src-pmid-30235959`; its verification_method drifts (see Finding 1).

### Sonnet-only sources

| Source ID | Notes |
|---|---|
| src-pmid-12537931 | PMID 12537931 — original 2002 CIR Expert Panel IJT assessment (the exact paper the QRT row cites as "IJT 21(S3):51-116, 2002"). Classified by Sonnet as `pubmed_study` / `ingredient_specific` / `web_text`. Appropriate. Not attached to any regulatory claim. |

### Original-only sources

| Source ID | Notes |
|---|---|
| src-cir-2014-fr | PDF `tocoph032014FR.pdf` — the 2014 CIR Final Report that the QRT cites ("Final report 03/2014 available from CIR"). Classified as `cir_report` / `ingredient_specific` / `web_search` retrieval, `manual_read` verification. Not attached to the regulatory_entry (the QRT is the admissible support). This is corroborative depth that Sonnet did not fetch. |

### PubMed evidence-only drift

Sonnet's `evidence.pubmed_pmids`: `[12537931, 30235959, 35150043, 23600381]` — two beyond its own sources list (35150043 and 23600381 appear only in the pmids array, no corresponding source rows). The original lists only `[30235959]`. Sonnet's broader PMID list is not admissibility-material (no claims depend on these), but two of the four pmids lack source-row backing — a minor provenance-discipline issue (see Finding 4).

## Detailed findings

### Finding 1 — `verification_method` drift on Fiume 2018 (Sonnet arguably better)

- Sonnet: `retrieval_method: web_text`, `verification_method: web_text`
- Original: `retrieval_method: web_search`, `verification_method: manual_read`

Per the runbook §4 ("classify honestly"), `manual_read` is defined as "you can describe the content but couldn't verify it through tooling this session." If the original Opus agent genuinely loaded the PubMed abstract page, `web_text` is the more accurate label; if the agent only summarized from memory, `manual_read` is honest but weakens the audit trail. Sonnet's `web_text` is the runbook-consistent label assuming actual retrieval. This is a minor Sonnet win on classification hygiene, with no admissibility impact (the Fiume 2018 paper is a `pubmed_study` secondary reference and would fall through to `_EVIDENCE_TIER_ONLY` if ever attached to a regulatory claim — `admissibility.py:156`). This mirrors the same drift pattern noted in the allantoin review on src-becker-2010.

### Finding 2 — Missed source: 2014 CIR Final Report PDF

The original carries `src-cir-2014-fr` pointing at `tocoph032014FR.pdf`. Sonnet does not. This is the exact document the QRT row cites as "Final report 03/2014 available from CIR." The QRT alone clears the admissibility gate, so omission does not block scoring, but it reduces corroborative audit depth from "QRT + 2014 FR PDF + 2002 IJT + 2018 IJT" (original: 2 CIR docs + 1 PubMed) to "QRT + 2002 IJT + 2018 IJT" (Sonnet: 1 CIR doc + 2 PubMed). Both sets are ingredient-specific; Sonnet's swap loses one direct CIR primary-document attachment and gains the original 2002 IJT PubMed entry.

Net on authoritative-source count for the claim: neutral (both packets have one directly-attached ingredient-specific source, `src-cir-qrt`, backing the regulatory_entry). Net on audit depth: Sonnet is one CIR final-report PDF short.

### Finding 3 — Sonnet added the 2002 CIR IJT paper (PMID 12537931); original did not

Conversely, Sonnet adds `src-pmid-12537931` — the 2002 CIR Expert Panel assessment published as IJT 21(S3):51-116, 2002 (the exact paper named in the QRT row). The original does not include this as a source (it references the 2002 citation only inside the QRT excerpt text and in prose). Classification: `pubmed_study` / `ingredient_specific` / `web_text` — correct. Not attached to any regulatory_entry.

This is the direct counterpart to Finding 2: each packet surfaces one of the two CIR primary documents but not the other. Sonnet captures the original 2002 IJT paper; the original captures the 2014 final-report PDF. For a gold-standard packet both should be present.

### Finding 4 — Two PMIDs in Sonnet's evidence list lack source rows

`evidence.pubmed_pmids` in Sonnet: `[12537931, 30235959, 35150043, 23600381]`. Only the first two correspond to entries in `sources[]`. PMIDs 35150043 and 23600381 appear nowhere else in the packet — no source row, no classification, no excerpt. Per runbook discipline, every PMID in `evidence.pubmed_pmids` should trace to a `sources[]` row (otherwise we've surfaced a study identifier without classifying whether it's ingredient-specific, class-specific, or a general reference).

This is a minor provenance-hygiene issue. It does not affect admissibility (PMIDs in the evidence list do not generate claims by themselves), but it means two studies are being credited as "evidence" without the classification audit the runbook requires. The allantoin review flagged a structurally similar issue (FDA OTC claim in prose without source-row backing); this is the numerical/identifier version.

### Finding 5 — `assessment_date` drift on regulatory_entry

- Sonnet: `"assessment_date": null`
- Original: `"assessment_date": "2014-03-01"` (the 2014 CIR Final Report date)

Same null-vs-dated drift as observed in the 1-2-hexanediol review. Not an admissibility disagreement (the matrix does not consult assessment_date), but the date is knowable — the QRT row cites the March 2014 final report, which dates the authoritative CIR verdict. Low-stakes staleness-heuristic input; worth an edit to populate from the QRT citation.

### Finding 6 — Coverage scope matches exactly

Both packets declare `coverage_scope: ["cir", "pubmed"]`. No `cosing` (CosIng is a JS SPA for ingredient details, per memory — and tocopherol is not on the general restricted inventory). No `sccs` (no SCCS opinion on tocopherol). Concordant.

### Finding 7 — `conditions: null` is correct (no concentration guidance)

Per the task prompt: CIR Finding=S (unqualified safe); no conditions should be present. Both packets correctly set `conditions: null` and `max_concentration: null`. The `regulatory_entries.conditions` field is reserved for restriction rules (per memory: "conditions field discipline — null otherwise"). Concordant, and correct.

### Finding 8 — Common-names and formula metadata

- Original: common_names include `"d-alpha-Tocopherol"`, `"(+)-alpha-Tocopherol"`, `"5,7,8-Trimethyltocol"`; chemical_formula: `"C29H50O2"`.
- Sonnet: common_names are `["Vitamin E", "alpha-Tocopherol", "mixed tocopherols"]`; chemical_formula: `null`.

The common_names divergence reflects the CAS-number disagreement (see the dedicated section below). The original treats the ingredient as d-alpha-tocopherol (natural isomer); Sonnet treats it as a mixed-isomer preparation. `C29H50O2` is the correct formula for any tocopherol structural isomer (the formula is identical across alpha/beta/gamma/delta-tocopherols); Sonnet's `null` is over-cautious but not wrong. For INCI TOCOPHEROL specifically, either framing is defensible — see the CAS analysis.

### Finding 9 — Evidence narrative: both defensible

The original's `evidence_summary` is chemistry-forward (chromanol ring structure, phytyl side chain, the tocopherol/tocotrienol family scope of the 2014 assessment, SkinCeuticals C E Ferulic synergy rationale). Sonnet's is use-forward (0.1–5% concentration range, sensitive-skin tolerance, antioxidant/conditioning/photoprotective functional claims). The original explicitly namechecks Fiume et al. with PMID; Sonnet references the 2018 assessment by year. Both are accurate; styles differ.

One narrative item that stands out in Sonnet's favor: the `known_concerns` entry "Tocopherol (free alcohol form) is biologically active and distinct from tocopheryl acetate (ester form) — the two should not be conflated in safety assessments." This is the correct pharmacological posture and matches the project's NaOH-analyzer test-case principle (the directory's value proposition is precisely that it does not flatten chemically distinct ingredients into one verdict). The original does not make this distinction explicit in its concerns/benefits lists — a point for Sonnet on subject-matter care. See the CAS analysis for why this matters.

### Finding 10 — Evidence quality

Sonnet: `"extensive"`. Original: `"moderate"`. Borderline — both have defensible grounds. "Extensive" in a Sonnet-normative sense would expect more PubMed surface than four PMIDs, but the underlying CIR assessment corpus (2002 IJT + 2014 final report + 2018 re-review covering 13 related tocopherols/tocotrienols) is genuinely extensive. "Moderate" is a more conservative read given the original has only one PubMed source attached.

Not a disagreement. A gold-standard edit would likely split the difference and write `"moderate"` or tighten Sonnet's evidence footprint to match the claim.

## CAS-number analysis

**Concern from the task:** Sonnet used CAS 1406-66-2 (mixed isomers); original used 59-02-9 (d-alpha-tocopherol). Which is more defensible for INCI TOCOPHEROL?

**Short answer:** **1406-66-2 is the more defensible CAS for INCI TOCOPHEROL.** Sonnet is right here; the original is technically narrower than the INCI definition.

**Details:**

INCI TOCOPHEROL is defined to cover tocopherol as a class. The Personal Care Products Council's INCI Dictionary entry and the CosIng `TOCOPHEROL` record both include multiple CAS numbers precisely because commercial "tocopherol" in cosmetics is typically:

- CAS 1406-66-2 — the mixed-tocopherols / general-tocopherol CAS (covers natural mixed-isomer preparations and the broader class)
- CAS 59-02-9 — d-alpha-tocopherol specifically (the most bioactive isomer, natural source)
- CAS 10191-41-0 — dl-alpha-tocopherol (synthetic all-rac)
- CAS 2074-53-5 — d-beta-tocopherol (less common)
- CAS 54-28-4 — dl-beta-tocopherol

CosIng's TOCOPHEROL record in the database lists 1406-66-2 as the primary identifier alongside 59-02-9. The CIR QRT row simply says "Tocopherol | S" without specifying an isomer or CAS, which is consistent with the INCI class-definition reading.

**Why 1406-66-2 is the better choice for this packet:**

1. INCI TOCOPHEROL is not isomer-specific. A product label listing "Tocopherol" can legally contain any of the d-/dl-/mixed preparations. Pinning the packet to 59-02-9 implies the directory can distinguish d-alpha from other isomers on a product's label, which it cannot.
2. The CIR 2018 Fiume et al. re-review (PMID 30235959) is explicitly scoped to "tocopherols and tocotrienols" plural — 13 ingredients covered by the class assessment. Mapping INCI TOCOPHEROL to the class-level CAS 1406-66-2 matches the scope of the authoritative safety document.
3. Per the directory's NaOH test-case principle, the directory should not flatten chemically distinct species into one verdict — but that cuts the opposite direction for CAS selection: the *INCI name* TOCOPHEROL is already a class label; the *CAS* should reflect that class honestly rather than imply false specificity.

**Why 59-02-9 is not wrong, just narrower:**

- It's a valid CAS for d-alpha-tocopherol, the natural isomer with the highest bioactivity.
- The original packet's `common_names` (`"d-alpha-Tocopherol"`, `"(+)-alpha-Tocopherol"`, `"5,7,8-Trimethyltocol"`) and `chemical_formula: "C29H50O2"` are all consistent with its d-alpha framing.
- If a brand explicitly declares "d-alpha-Tocopherol" on a deck (rather than just "Tocopherol"), 59-02-9 would be the right CAS — but then the INCI name should arguably be "TOCOPHEROL" (still the same INCI) with the d-alpha designation clarified in common_names.

**Tocopherol vs. Tocopheryl Acetate check (task-requested):**

Sonnet's packet is about tocopherol only, not conflated with the acetate form. Confirmed by:

1. INCI name: `"TOCOPHEROL"` (not `"TOCOPHERYL ACETATE"`). The separate `research/tocopheryl-acetate.json` packet exists and carries `inci_name: "TOCOPHERYL ACETATE"`, CAS 7695-91-2, formula C31H52O3 (the acetate-ester variant).
2. QRT excerpt: Sonnet's excerpt reads `"Tocopherol | S | | IJT 21 (S3):51-116, 2002; Final report 03/2014 available from CIR"` — this is the Tocopherol row, not the Tocopheryl Acetate row. The tocopheryl-acetate packet's excerpt reads `"Tocopheryl Acetate | S | [no detail column entry] | ..."` — distinct QRT row on the same page (p. 133).
3. Sonnet's `known_concerns` list explicitly notes the distinction: "Tocopherol (free alcohol form) is biologically active and distinct from tocopheryl acetate (ester form) — the two should not be conflated in safety assessments." This is a Sonnet strength — the agent flagged the conflation risk rather than falling into it.
4. Both CIR-QRT rows share the same citation (`IJT 21(S3):51-116, 2002; Final report 03/2014`) because the 2002 IJT paper and the 2014 final report both cover the tocopherol family jointly. Same citation does not mean same ingredient — the QRT has separate rows (separate verdicts, separate findings columns) for Tocopherol and Tocopheryl Acetate, and both packets correctly map each to its own row.

No conflation detected. Sonnet's packet is about free-alcohol tocopherol; the acetate form lives in its own packet with its own CAS, formula, and QRT row.

**Recommendation for gold-standard:** Adopt Sonnet's CAS 1406-66-2. Optionally add a secondary CAS field or include 59-02-9 in common_names to preserve the d-alpha disambiguation.

## Concentration guidance sanity check

Task-requested: CIR Finding=S (unqualified). No conditions should be present.

- Sonnet: `max_concentration: null`, `conditions: null`. Correct.
- Original: `max_concentration: null`, `conditions: null`. Correct.

Both packets honor the "Finding=S means no concentration restriction" discipline. No drift. Neither packet fabricated a threshold from narrative use-range language (Sonnet's evidence_summary mentions "0.1–5%" and the original mentions "0.1–1.0%", but neither smuggles those numbers into the structured `max_concentration` or `safety_thresholds` fields).

## Gold-standard disposition

**Acceptable with minor edits.**

Rationale:
- Zero classification disagreements on the single regulatory claim
- Zero admissibility-outcome disagreements (both → `_ADMISSIBLE`)
- Coverage scope, conditions, and max_concentration are all concordant
- The Sonnet packet correctly distinguishes tocopherol from tocopheryl acetate (a genuine failure mode the task asked us to screen for — and Sonnet passed it with an explicit `known_concerns` note)
- Sonnet's CAS 1406-66-2 is more defensible than the original's 59-02-9 for the INCI TOCOPHEROL class definition

Recommended edits before promoting the Sonnet packet as gold-standard:

1. **Add `src-cir-2014-fr`** (the `tocoph032014FR.pdf` 2014 CIR Final Report) as a `cir_report` source. Classify as `ingredient_specific`, `web_search` + `manual_read` (or whatever matches actual retrieval). This restores the corroborative CIR PDF the original carried but Sonnet dropped. Not required for admissibility, needed for audit depth.
2. **Populate `regulatory_entries[0].assessment_date` = `"2014-03-01"`** (the 2014 final-report date that the QRT row cites). Trivial factual fix.
3. **Prune `evidence.pubmed_pmids` to only PMIDs that have matching source rows**, or add source rows for PMIDs 35150043 and 23600381 with proper classification. Right now two PMIDs are floating without provenance.
4. **Downgrade `evidence_quality` from `"extensive"` to `"moderate"`**, or expand the source footprint to match. Four PMIDs with only two in `sources[]` is closer to moderate than extensive.
5. **Optional:** Populate `chemical_formula: "C29H50O2"` (true for any tocopherol isomer, including the mixed-isomers interpretation of CAS 1406-66-2). The original had this; Sonnet left it null.
6. **Retain Sonnet's CAS 1406-66-2** as the primary. Optionally add a secondary CAS field or mention 59-02-9 / 10191-41-0 in `common_names` for disambiguation.

With these edits, the Sonnet packet becomes a strict superset of the original on evidence coverage (adds the 2002 IJT paper PubMed entry) plus carries the original's strongest corroborative source (the 2014 final-report PDF). Zero §7 disagreements. Gold-standardable.
