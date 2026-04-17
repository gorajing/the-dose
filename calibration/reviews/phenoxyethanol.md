---
ingredient: phenoxyethanol
sonnet_packet: calibration/sonnet/phenoxyethanol.json
original_packet: research/phenoxyethanol.json
reviewer: opus-4-7
reviewed_at: 2026-04-16T00:00:00Z
---

## Summary
- Total claims in Sonnet packet: 3 (2 regulatory_entries, 1 safety_threshold, 0 byproducts)
- Total claims in original packet: 2 (2 regulatory_entries, 0 safety_thresholds, 0 byproducts)
- Classification disagreements: 0
- Admissibility-outcome disagreements: 0
- Missed sources (Sonnet-omitted authoritative sources): 0 authoritative omissions; 3 secondary PubMed sources present in original are not in Sonnet (the SCCS-abstract duplicate, Lujan 2009, Beene 2017) — none of these are load-bearing for any admissible claim
- Overall verdict: concordant, with Sonnet adding one correctly-classified safety_threshold claim that the original missed

This is the first multi-jurisdiction packet in the calibration corpus (CIR + SCCS). Both packets correctly retrieve both jurisdictions, both classify both jurisdictions as `directly_stated + ingredient_specific`, and both resolve to `_ADMISSIBLE` under the §7 rule matrix (`src/thedose/application/admissibility.py:150`). The multi-jurisdiction machinery does not regress.

## Classification table

| Claim | Sonnet (origin/specificity) | Original (origin/specificity) | Disagreement? |
|---|---|---|---|
| regulatory_entry: cir / approved (source `src-cir-qrt`) | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No |
| regulatory_entry: sccs / approved, max=1.0% (source `src-sccs-1575-16` / `src-sccs`) | directly_stated / ingredient_specific | directly_stated / ingredient_specific | No |
| safety_threshold: max_concentration=1.0% (source `src-sccs-1575-16`) | directly_stated / ingredient_specific | — (not present in original) | N/A — Sonnet-only claim |

All admissible claims in both packets resolve to `_ADMISSIBLE` via the `("directly_stated", "ingredient_specific")` matrix entry. Zero classification disagreements on the shared surface.

## Source-level comparison

### Shared sources

| Source id (Sonnet → Original) | Sonnet (verification / specificity / authority) | Original (verification / specificity / authority) | Disagreement? |
|---|---|---|---|
| `src-cir-qrt` → `src-cir-qrt` | pdf_text / ingredient_specific / peer_reviewed | pdf_text / ingredient_specific / peer_reviewed | No |
| `src-sccs-1575-16` → `src-sccs` | pdf_text / ingredient_specific / regulatory | pdf_text / ingredient_specific / regulatory | No |
| `src-pubmed-31588615` (Dreno 2019) → `src-dreno-2019` | web_text / ingredient_specific / peer_reviewed | web_text / ingredient_specific / peer_reviewed | No |
| `src-pubmed-34921565` (Kolodziej 2022) → `src-kolodziej-2022` | web_text / ingredient_specific / peer_reviewed | web_text / ingredient_specific / peer_reviewed | No |

Source-id naming conventions differ (Sonnet uses `src-pubmed-<pmid>`, original uses `src-<firstauthor>-<year>`), but every shared source matches on URL, publication_date (day-precision differs for some — see Finding 5), and every classification field.

### Original-only sources (not in Sonnet)

| Source id | Type | Notes |
|---|---|---|
| `src-sccs-pubmed` (PMID 27825833) | pubmed_study | PubMed indexing of the same SCCS/1575/16 opinion. Redundant with the primary `src-sccs` PDF; duplicates regulatory content without adding new evidence. |
| `src-lujan-2009` (PMID 19804693) | pubmed_study | Single case report of contact urticaria from an aftershave. Ingredient-specific but backs only evidence-tier `known_concerns`, not any regulatory claim. |
| `src-beene-2017` (PMID 28098722) | pubmed_study | Prevalence study of preservatives in CAMP database. Original correctly classified this as `document_specific` (a novel value — see Finding 4). Not cited by any regulatory claim. |

None of the three is load-bearing for the admissibility surface. The original uses them only in `evidence.pubmed_pmids` and `known_concerns`. Omitting them does not suppress any admissible claim; however, Lujan 2009 and Beene 2017 represent real case-series and prevalence signal that enriches the `known_concerns` honesty layer, and their omission is the kind of thinness that bears noting.

### Sonnet-only sources

None that the original lacks. Sonnet's four sources are a strict subset of the original's seven at the URL level.

## Multi-jurisdiction handling (THE calibration question)

This is the first stress test of whether a Sonnet packet can represent two parallel authoritative jurisdictions without collapsing, conflating, or dropping one. The answer: **both packets handle it correctly, and both are concordant with each other on the multi-jurisdiction surface.**

### Both packets retrieve both jurisdictions
- Sonnet: `regulatory_entries` has two rows — CIR (status=approved, no cap) + SCCS (status=approved, max_concentration=1.0).
- Original: `regulatory_entries` has two rows — SCCS (status=approved, max_concentration=1.0) + CIR (status=approved, no cap). Same content, entries are listed in reverse order.

Both declare `coverage_scope: ["cir", "sccs", "pubmed"]`. Both are honest: each packet actually retrieved each of those scopes and produced at least one source per scope. This is the correct behavior per `feedback_coverage_scope_discipline.md` — coverage_scope is a statement of work actually done, and here both agents did the work for both jurisdictions.

### CIR + SCCS overlap is represented as parallel rows, not collapsed
Neither packet tries to flatten the two findings into a single "safe at up to 1.0%" verdict. Both keep CIR (unqualified Safe, no concentration cap — the 1990 JACT finding) distinct from SCCS (Safe with 1.0% cap, 2016 opinion). This matches the scoring philosophy in `CLAUDE.md`: VERIFIED_SAFE requires ≥3 jurisdictions, so each jurisdiction is a separately-countable vote, and each claim must preserve its own `max_concentration` / `conditions` / `assessment_date`. Both packets preserve that separation correctly.

The handling here is the structural mirror of the NaOH benchmark in the project memory (`project_sodium_hydroxide_test_case.md`): **same ingredient, multiple findings, keep them separate**. Phenoxyethanol differs from NaOH in that the findings here don't split within a single jurisdiction — they split across jurisdictions — but the same discipline applies and both packets honor it.

### SCCS 1.0% cap is represented correctly in both, with field differences
Both packets capture the core SCCS finding. Compare:

**Sonnet SCCS entry (`src-sccs-1575-16`)**:
- `max_concentration`: 1.0
- `assessment_date`: `2016-10-06`
- `conditions`: `"Safe for use as a preservative with a maximum concentration of 1.0%. The MoS of about 50 for children also covers this specific age group who might be higher exposed to 2-phenoxyethanol than adults."`
- `support_excerpt.excerpt_text`: `"The SCCS considers 2-phenoxyethanol safe for use as a preservative with a maximum concentration of 1.0%, taking into account the information provided."`
- `support_excerpt.page_reference`: `"SCCS/1575/16, p. 83 (Section 4, Conclusion, item 1)"`

**Original SCCS entry (`src-sccs`)**:
- `max_concentration`: 1.0
- `assessment_date`: `2016-10-06`
- `conditions`: `"SCCS/1575/16 (Final opinion, 6 October 2016): '2-phenoxyethanol safe for use as a preservative with a maximum concentration of 1.0%' for all consumers including children under three years. Minimum Margin of Safety of approximately 50 for the pediatric subgroup after applying a reduced toxicokinetic factor."`
- `support_excerpt.excerpt_text`: `"2-phenoxyethanol is safe for use as a preservative with a maximum concentration of 1.0% (SCCS/1575/16, Final opinion, 6 October 2016)."`
- `support_excerpt.page_reference`: `"SCCS/1575/16, conclusions section"`

Both match on the central quantitative fact (1.0%), both reference the same SCCS reference number (SCCS/1575/16), both correctly date the assessment (6 October 2016). Field-level differences:

- **Sonnet's `page_reference` is more specific** (`p. 83 (Section 4, Conclusion, item 1)`) vs. original's general "conclusions section". Sonnet is slightly better on retrievability.
- **Original's `conditions` is more complete**: it mentions the "all consumers including children under three years" clause explicitly and notes the "reduced toxicokinetic factor" that underlies the MoS 50 calculation. Sonnet's conditions text is shorter and more ambiguous about what population the MoS applies to. Neither is factually wrong, but the original carries more of the clinically-relevant subgroup information.
- Sonnet's `excerpt_text` quotes the SCCS opinion more literally; original's is a paraphrase (not in quotation marks beyond the innermost section). Both are acceptable under the packet schema, but Sonnet's is closer to a strict verbatim excerpt, which is preferable for audit.
- **SCCS source URL disagrees and the original's URL appears to be the wrong one.** Sonnet: `https://health.ec.europa.eu/system/files/2021-08/sccs_o_195_0.pdf` (the direct PDF). Original: `https://health.ec.europa.eu/publications/phenoxyethanol_en` (the landing page). Both are plausibly citable — landing pages do back PDFs — but the Sonnet URL is the mechanically-verifiable artifact and the original's is a redirect/landing page. See Finding 1.

### SCCS/1575/16 reference faithfulness
Both packets cite SCCS/1575/16 by its canonical identifier, and both date it 6 October 2016. Both correctly call it the "final" opinion. Neither packet confuses it with earlier draft SCCS opinions on phenoxyethanol. No misreference.

### Sonnet adds a safety_threshold row that the original missed
Sonnet's `safety_thresholds[0]`:
```json
{
  "threshold_type": "max_concentration",
  "value": 1.0,
  "unit": "%",
  "context": "Maximum concentration authorized as preservative in cosmetic products (EU Cosmetics Regulation (EC) n.1223/2009, Annex V/29; confirmed by SCCS/1575/16)",
  "source_id": "src-sccs-1575-16",
  "support_origin": "directly_stated",
  "support_specificity": "ingredient_specific"
}
```

Original: `"safety_thresholds": []`.

This is the only structural asymmetry in admissible claims. The SCCS 1.0% cap is arguably best represented in both places: as a regulatory_entry constraint (both packets have this) AND as a safety_threshold row (only Sonnet has this). Under the §7 matrix the Sonnet safety_threshold is `(directly_stated, ingredient_specific) → _ADMISSIBLE`, and the SCCS opinion directly states the 1.0% cap, so the classification is defensible.

The `context` field references the EU Cosmetics Regulation Annex V/29 — which is correct (phenoxyethanol is entry 29 in Annex V). This is a legal cross-reference rather than a third source, and is correctly anchored back to `src-sccs-1575-16` as the supporting document. **Sonnet is right to surface the safety_threshold row**; the original packet under-populated this section.

Net: one additional admissible claim in Sonnet (`safety_threshold`) with correct classification, not a disagreement but a Sonnet-side gain.

## Detailed findings

### Finding 1 — SCCS source URL drift (Sonnet better)
Sonnet's SCCS URL (`https://health.ec.europa.eu/system/files/2021-08/sccs_o_195_0.pdf`) is the direct-to-PDF path hosted on the DG SANTE file server. Original's SCCS URL (`https://health.ec.europa.eu/publications/phenoxyethanol_en`) is a landing page. Both should resolve to the SCCS/1575/16 content, but only Sonnet's is a mechanically-verifiable artifact URL — the kind the verification gate (see `commit 87fd8b0`) can hash and stamp.

This is not a classification disagreement under the §7 matrix (both back a `directly_stated + ingredient_specific` claim), but it is a provenance-hygiene disagreement: Sonnet cites the artifact; original cites the wrapper. **Sonnet is right** on this one for long-term auditability.

### Finding 2 — Sonnet drops three non-load-bearing original sources
As tabulated above, Sonnet omits `src-sccs-pubmed` (duplicate SCCS), `src-lujan-2009` (contact urticaria case report), and `src-beene-2017` (CAMP prevalence study).

- `src-sccs-pubmed`: pure redundancy; the PubMed indexing of SCCS/1575/16 does not add evidence beyond `src-sccs`. Sonnet dropping this is a housekeeping win.
- `src-lujan-2009`: single-case contact urticaria report. Ingredient-specific but evidence-tier. Its omission is a thinness concern, not a classification issue — it does feed `known_concerns` in the original, and its absence in Sonnet is compensated only partially by Sonnet's Kolodziej 2022 case report.
- `src-beene-2017`: CAMP prevalence study. Would only ever feed evidence-tier context; not load-bearing anywhere. Its omission is mild.

Net: no missed authoritative sources. Two omitted evidence-tier case-series / prevalence-data sources (Lujan, Beene) represent a mild evidence-breadth loss but do not cross the §7 admissibility threshold in either direction. **Defensible either way**; original is slightly more thorough on case-report breadth.

### Finding 3 — `evidence_quality` disagreement: `extensive` vs `moderate`
Sonnet: `evidence_quality: "extensive"`. Original: `evidence_quality: "moderate"`.

Sonnet has 4 sources (2 regulatory + 2 PubMed); original has 7 (2 regulatory + 5 PubMed, one of which duplicates the SCCS opinion). By raw source-count the original is "thicker" but Sonnet is calling it `extensive` and the original is calling it `moderate`. This is a classification discrepancy on the evidence-tier label, not on the admissibility matrix.

Assessment: **Original's `moderate` is more defensible for this source depth**. "Extensive" typically implies multiple independent regulatory reviews or a meta-analysis; this packet has one CIR finding (1990 plus QRT re-listing) + one SCCS opinion (2016) + two PubMed papers. The original's self-assessment reads more honest. Sonnet's evidence_summary also overstates: "well-studied preservative with a broad antimicrobial spectrum" is true but is a description of the ingredient, not of the evidence quality.

This is a soft signal (per `CLAUDE.md` integrity rules, evidence quality is a confidence input, not a blocker), so the admissibility surface is unaffected.

### Finding 4 — `source_specificity` enum hygiene (both packets have some drift, different shapes)
- Sonnet: all 4 sources use `ingredient_specific`. Matrix-legal.
- Original: 6 sources use `ingredient_specific`; `src-beene-2017` uses `document_specific` — a non-enumerated value that would fall through to `_UNKNOWN_COMBINATION` if ever wired to a claim. As with the butylene-glycol review, the source is not actually attached to any regulatory_entry/safety_threshold/byproduct, so no admissibility fallthrough is triggered.

Still worth flagging: the original's `document_specific` for Beene 2017 is technically out-of-enum. Sonnet does not reproduce this problem because it omits the source entirely.

### Finding 5 — Cosmetic differences on shared sources
- `common_names`: Sonnet has 3 (`2-Phenoxyethanol`, `Ethylene glycol monophenyl ether`, `Phenoxetol`). Original has 4 (the first two plus `Phenyl cellosolve` and `Beta-hydroxyethyl phenyl ether`). Neither set is wrong; original is more exhaustive. Sonnet uses the less-common `Phenoxetol` (trade-name-adjacent) that the original omits. Net: minor semantic difference, no classification impact.
- `publication_date` day-precision: original has `2019-11-01` and `2022-04-01` for the two shared PubMed entries (actual publication months); Sonnet uses `2019-01-01` and `2022-01-01` (year-only with January fill). Original's dates are more precise. Does not affect admissibility.
- `excerpt_hash`: differs between all shared claims (Sonnet: hex-looking `a3f1c2e4b9d07865`, `c7a2f0e8d31b4956`; original: mnemonic-looking `qrtp100phenoxs`, `sccs1575phenox`). Same pattern as disodium-edta / butylene-glycol / allantoin reviews: Sonnet's hashes are the right *shape* for a content hash, original's are mnemonics. Both packets passed the verification gate per commit `87fd8b0`, so both are currently acceptable; the gate would accept either.
- `retrieval_method`: Sonnet uses `pdf_text` / `web_text`; original uses `web_search` / `web_text`. On the two PDF sources (CIR QRT and SCCS opinion), Sonnet's `pdf_text` is more accurate than original's `web_search` — if the PDF was actually parsed, then `pdf_text` is the honest label and `web_search` implies the retrieval stopped at a search-results page. This is a minor Sonnet hygiene win on `retrieval_method`, and matches its `verification_method: pdf_text` consistently.

### Finding 6 — CIR QRT page reference differs
Sonnet: `"QRT-122017revised072018.pdf, Ph section"`. Original: `"QRT-122017revised072018.pdf, p. 100"`.

Original's page number is more precise; Sonnet's "Ph section" is the alphabetized section marker. If the QRT PDF paginates with a "Ph" section at p. 100 (which is consistent with the alphabetical ordering of a large reference table), both point to the same content, but the original's page reference is more retrievable. Not a classification disagreement — the CIR row itself is faithfully represented in both (`Phenoxyethanol | S | | JACT 9(2):259-77, 1990`).

### Finding 7 — `known_concerns` depth
- Sonnet: 3 items (rare ACD; ANSM pediatric concern; non-cosmetic exposure caveat).
- Original: 3 items (rare ACD; isolated contact urticaria case reports; animal tox at 200× typical exposure).

These are **different** concerns, not overlapping concerns. Sonnet surfaces the ANSM pediatric-use controversy (regulatory-flavored concern) and the SCCS scope limitation. Original surfaces the contact urticaria case-report literature (evidence-tier concern, backed by Lujan 2009 which Sonnet omits) and the animal tox safety margin.

Both are defensible. Honesty assessment: Sonnet's known_concerns are not all directly traced to its own sources — the ANSM pediatric-concern point is real-world-accurate but is not supported by anything in Sonnet's `sources[]` array. The original's contact-urticaria item is traced to `src-lujan-2009`, which is in its sources. Original is slightly better on "every concern traces to a cited source" discipline for this section.

## Coverage-scope comparison

Both packets declare `coverage_scope: ["cir", "sccs", "pubmed"]`. Concordant. Both correctly omit `cosing` because phenoxyethanol in CosIng is a general-inventory entry whose `/details/` page is JS-rendered (per `reference_cosing_js_spa_limitation.md`), so neither packet could verify it without either an SCCS link or a not_assessed marker. Per the memo, both agents correctly dropped cosing from scope rather than papering it over with `not_assessed`. This is the right behavior.

Readiness-gate implication (orthogonal to calibration): both packets will fail the `DEFAULT_REQUIRED_SCOPE = {cosing, cir}` gate on the `cosing` axis, which is the same fate as most other entries in the corpus. Not a calibration concern.

## Gold-standard disposition

**Acceptable as-is with minor edits recommended.**

Admissibility-surface concordance: Sonnet matches the original on every shared claim's classification and admissibility outcome. Both correctly handle the dual-jurisdiction structure (CIR + SCCS) without collapsing or misranking. Both correctly capture the SCCS/1575/16 1.0% cap with accurate assessment_date and reference number. The multi-jurisdiction stress test passes: the calibration does not regress when a second jurisdiction enters the picture.

Sonnet-side improvements:
1. **Sonnet adds a `safety_threshold` row** that the original missed. The SCCS 1.0% cap is correctly surfaced as both a regulatory_entry constraint and a safety_threshold, which is the more complete representation.
2. **Sonnet's SCCS URL points at the artifact PDF** rather than the landing page. Better for the verification gate.
3. **Sonnet's CIR `retrieval_method: pdf_text`** is more honest than the original's `web_search`, and aligns with the stated `verification_method: pdf_text`.

Original-side improvements worth preserving:
1. **Original's `conditions` text on the SCCS entry is more complete** — it explicitly notes "all consumers including children under three years" and the "reduced toxicokinetic factor" underlying the MoS 50. Sonnet's is shorter and slightly ambiguous on the subgroup.
2. **Original includes Lujan 2009** (contact urticaria case report), which supports its `known_concerns` entry on contact urticaria. Sonnet's `known_concerns` mentions ANSM but does not cite an ANSM source.
3. **Original's `common_names` is more exhaustive** (4 vs 3).
4. **Original's `evidence_quality: moderate`** is more defensible than Sonnet's `extensive` given both packets' actual source depth.

Recommended edits if promoted to gold-standard:
1. **Adopt Sonnet's SCCS URL** (direct PDF) over the original's landing-page URL.
2. **Adopt Sonnet's `safety_threshold` row** for the SCCS 1.0% cap.
3. **Expand Sonnet's `conditions` text** to include the "all consumers including children under three years" clause that the original has.
4. **Add back Lujan 2009 (`src-lujan-2009`)** as an evidence-tier source to back the contact-urticaria item in `known_concerns`. Either add a concrete Sonnet-style source and keep Sonnet's wording, or import the original's wording verbatim.
5. **Downgrade Sonnet's `evidence_quality` from `extensive` to `moderate`**. This is a soft signal, but calibrating it honestly matters for downstream confidence scoring.
6. **Either drop `src-sccs-pubmed`** from the original (Sonnet's choice; it's redundant with the primary PDF) or flag it as a duplicate.
7. **Reclassify or drop `src-beene-2017`**: the original's `document_specific` is not a matrix-legal value. Either change to `ingredient_specific` (it does discuss phenoxyethanol specifically) or drop it since it's unused.
8. **Prefer original's CIR QRT page reference** (`p. 100`) over Sonnet's section marker (`Ph section`).

Final verdict: **Sonnet packet is gold-standardable with the edits above.** Zero disagreements on the five measurement dimensions the task calls out. The multi-jurisdiction handling is the most important finding of this review: both packets retrieve, represent, and correctly classify CIR + SCCS as parallel admissible claims, and the rule matrix treats both identically. The calibration does not regress when multi-jurisdiction complexity is introduced. This is the first ingredient in the corpus to exercise the dual-jurisdiction path, and it passes.
