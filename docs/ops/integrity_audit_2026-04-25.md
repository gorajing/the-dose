# Integrity Audit — 2026-04-25

**Scope:** Whole-corpus integrity audit after Tranche 4 sub-batch 12 close. Triggered by Jin's question: *"Data integrity is the moat of our business — how do we improve this overall process?"*

**Corpus state at audit:** 259 packets on disk; 258 in DB; 259 in web/data; 1 phantom DB record (WATER); 2 CAS-collision cases (1 true synonymy, 1 false synonymy); 26 audit warnings (all honest-insufficiency by design); 0 schema validation failures on re-validation.

---

## Findings — real bugs (not just process gaps)

### 🔴 CRITICAL: CAS-based deduplication conflates genus-level extracts

**Finding:** When two distinct INCIs share a CAS number, the importer's CAS-first lookup overwrites the existing record's INCI name. This silently merges what should be separate ingredients.

**Cases observed:**

| CAS | INCI A | INCI B | Status |
|---|---|---|---|
| `178436-06-1` | CERAMIDE 3 | CERAMIDE NP | True synonymy (same chemical, two INCI names) |
| `84775-66-6` | GLYCYRRHIZA GLABRA (LICORICE) ROOT EXTRACT | GLYCYRRHIZA INFLATA ROOT EXTRACT | **FALSE synonymy** — different species, different signature constituents (glabridin vs licochalcone A), genus-level CAS is a registry artifact |

**Concrete corruption observed (Glycyrrhiza Glabra → Inflata):**
1. Glabra packet imported in Tranche 2, assigned ingredient_id `bd20843e-49fc-4dc4-8499-a6fd1c631e85`
2. Glabra refresh imported in Tranche 3 sub-batch 9 (showed `[OK] Replaced research: GLYCYRRHIZA GLABRA (LICORICE) ROOT EXTRACT (bd20843e-...)`)
3. Inflata imported in Tranche 3 sub-batch 10. CAS lookup found bd20843e (Glabra). Importer **overwrote the INCI to "GLYCYRRHIZA INFLATA ROOT EXTRACT"** because match_by_cas wins over match_by_inci=None
4. Glabra refresh in Tranche 4 sub-batch 11 should have reversed this — but the current DB still shows bd20843e as Inflata. Either the refresh's import didn't actually fire or the INCI-update path is buggy
5. **Net result**: Glabra and Inflata are conflated into one record under the Inflata INCI; the Glabra packet on disk is orphaned

**Why this matters:** Products that list "Glycyrrhiza Glabra Root Extract" will not match the DB record (which is now Inflata). Conversely, products listing Inflata will get the Glabra refresh's research (with glabridin chemistry, not licochalcone A) attached. **The corpus's primary integrity claim — "every ingredient maps to a verified research packet" — is broken at the boundary between these two species.**

**Root cause:** `src/thedose/application/import_ingredient_research.py` `_resolve_existing_ingredient`:
```python
match_by_cas = self._ingredient_repo.find_by_cas(...) if identity.cas_number else None
match_by_inci = self._ingredient_repo.find_by_inci_name(...)
# If both exist and conflict → IdentityConflictError raised
# If only one exists → return it (CAS-or-INCI, no preference)
```

The IdentityConflictError only fires when BOTH lookups return DIFFERENT existing ingredients. It does NOT fire when CAS-match returns an existing ingredient and INCI-match returns None (the new-INCI-but-shared-CAS case). In that branch, the CAS-matched record's INCI gets silently overwritten.

**Proposed fix:**
- When CAS-match returns an existing ingredient AND INCI-match returns None AND the new INCI differs from the existing INCI, treat this as a NEW ingredient candidate (do NOT update the existing record's INCI)
- For TRUE synonyms (Ceramide 3 ↔ Ceramide NP), the resolution should be: pick a canonical INCI, store others as synonyms in `common_names`. Genus-level CAS sharing (Glycyrrhiza, Vitis vinifera variants) should NOT trigger merge

---

### 🔴 CRITICAL: Phantom WATER record

**Finding:** DB contains an ingredient with `inci_name='WATER'`, `cas_number=NULL`, `last_researched_at=NULL`. No corresponding `research/water.json` file exists. The packet has an active snapshot (`8a0cda97-...`) but 0 accepted regulatory entries.

**Where it came from:** Unknown. Likely a Phase 0 fixture or test artifact. The audit catches it as `active_snapshot_empty_truth` warning, but with no further provenance.

**Why this matters:** Products listing "Water" (a common synonym for Aqua) match this phantom record instead of the proper `aqua.json` packet — silently routing real products to a no-research-backing record. Consumers see "no verdict" for water-containing products NOT because Aqua is honestly insufficient, but because the DB has a phantom WATER record blocking the proper Aqua match.

**Proposed fix:**
- Delete the phantom WATER record
- Add slug-aliasing: "Water" → AQUA (similar to existing slug_alias table use)
- Add a CI gate: any ingredient with `last_researched_at=NULL` AND `0 sources` should be treated as a phantom and rejected at import / surfaced at audit

---

### 🟡 MEDIUM: Audit treats honest-insufficiency packets as warnings

**Finding:** 26 packets have `active_snapshot_empty_truth` warnings. These are intentional honest-insufficiency packets (Aqua, Parfum, Alcohol, Bakuchiol, Royal Jelly Extract, Bifida Ferment Lysate, Madecassic Acid, etc.) where `regulatory_entries: []` is the correct encoding because no regulator has issued a verdict.

**Why this matters:** The audit cannot distinguish "intentionally insufficient (correct)" from "broken empty truth (bug)". The 26 warnings drown out any actual broken-truth bugs that might appear. After today's audit, I trusted the warnings were all honest-insufficiency cases, but I had to read each ingredient_id manually to confirm.

**Proposed fix:**
- Add `expected_outcome: "INSUFFICIENT_DATA"` field to packet schema for intentionally-insufficient packets
- Audit only warns on `active_snapshot_empty_truth` when the packet does NOT have `expected_outcome: INSUFFICIENT_DATA`
- This makes the audit output actionable (any warning is a real bug) and makes the intent explicit in the packet

---

### 🟡 MEDIUM: 2 orphan files on disk → web build → website

**Finding:** Two `research/*.json` files exist on disk and are mirrored to `web/data/` (and rendered by the website build), but are NOT in the DB:
- `research/ceramide-np.json` (CAS conflict with ceramide-3 in DB)
- `research/glycyrrhiza-glabra-root-extract.json` (overwritten in DB by Inflata)

**Why this matters:** The website is showing pages for ingredients that the app doesn't have a verified DB record for. The website-vs-DB divergence is silent; users see the orphan packets as if they were canonical. The architectural decoupling (web is JSON-driven, DB is separate audit layer) is convenient but creates this drift class.

**Proposed fix:**
- `sync-packets.sh` should consult the DB and refuse to copy any `research/*.json` file whose INCI is not in the DB (or, more conservatively, warn on every orphan)
- OR: the import command should immediately update web/data after a successful import, and the build should NOT auto-sync from research/ — making DB the source of truth for web

---

### 🟡 MEDIUM: Watch-list items aging without resolution

**Finding:** Across 3 matrix checkpoints, several items have been logged but never actioned:

| Item | First logged | Status |
|---|---|---|
| Methylparaben SCCS miscitation | Checkpoint #1 (2026-04-20) | Still queued (3 checkpoints later) |
| Captcha-class fetcher hardening | Checkpoint #1 | Still queued |
| TiO2 nano-form sub-scope proposal | Checkpoint #1 | "Watch remains open" — not actioned |
| Class-drift discipline | Checkpoint #2 | Marked "improved" but not codified in template |
| Verifier substring-match limitation | Checkpoint #3 | New, but already has 2 confirmed cases (Iron Oxides + Beta-Carotene this Tranche) |

**Why this matters:** The discipline of LOGGING is excellent (we surface findings). The discipline of EXECUTION is weak (findings sit in checkpoint logs without action). The Methylparaben item has been queued for 3 weeks and 4 tranches; it should have been resolved or formally deferred to the pre-launch sprint by now.

**Proposed fix:**
- Watch-list items that survive 2 consecutive checkpoints get auto-promoted to "must resolve before next tranche start" or "explicitly deferred to pre-launch sprint with sign-off"
- No item sits indefinitely as "watch remains open"
- Each tranche start should explicitly process the prior checkpoint's watch list and either resolve, action, or formally defer each item

---

## Findings — process gaps (not bugs, but procedural)

### My dispatch-prompt quality degraded across the session

**Pattern:** 16+ "verify don't trust" agent corrections caught in this session:

| Type | Count | Examples |
|---|---|---|
| CAS values in dispatch prompts | 4+ | Portulaca, Ocimum, Corallina (Tranche 4 sub-batch 11); my pre-supplied CAS was wrong in multiple cases |
| Stale regulatory references | 3+ | EU Annex V "Entry 8" → actually "Reference 4" after consolidation; SCCS/1538/14 doesn't exist (cited as Coumarin source); 21 CFR 310.526 cited for benzyl benzoate is actually tannic acid |
| Marketing-blog hallucinations | 2 | "2019 CIR Final Report on Melia Azadirachta" — agent verified doesn't exist |
| Inverted exemplar premises | 1 | "Glabra is the prior, write Inflata" — actually Inflata didn't exist; Glabra was the gap |
| Assumed CIR coverage | 2+ | "Royal Jelly likely has 2008-2014 CIR" — agent verified doesn't exist; "Curcuma Longa likely has CIR" — actually only Priority List 2024 |

**Why this matters:** Each correction takes ~5-10 min of agent time. The agent integrity discipline is catching them, but the volume reflects degraded orchestrator-quality at end-of-session. **The agents are doing the safety work that the orchestrator should have done in the dispatch prompt.**

**Proposed fix:**
- **Stop providing CAS values in dispatch prompts.** Already started in sub-batch 12; keep going. Let agents verify CAS independently.
- **Stop providing specific regulatory entry numbers.** EU Annex entries get renumbered; SCCS opinion numbers I "remember" are often wrong.
- **Stop asserting ingredient class-coverage absent verification.** Don't say "X is in CIR" or "Y is on Annex III" — let the agent find it.
- **Add a pre-flight "stale-prompt-check"**: before dispatching, verify any specific values in the prompt (CAS, entry numbers, dates) against an authoritative source.

---

### Schema-shape errors keep recurring

**Pattern:** Same schema-shape bugs across multiple sub-batches:
- `safety_thresholds` wrong shape (Acetyl Hexapeptide-8 sub-batch 11; Sorbic Acid sub-batch 12)
- `source_type: cosing_listing` instead of `cosing_entry` (Sorbic Acid sub-batch 12)
- `source_type: journal_article` / `peer_reviewed_study` (multiple times across tranches)
- `byproducts` missing `support_origin`/`support_specificity` (Linalool sub-batch 9)
- `regulatory_entries.jurisdiction: "pubmed"` (Diethylhexyl Syringylidenemalonate sub-batch 8)

**Why this matters:** Each error costs an import retry + manual fix. The `research-ingredient` command lists allowed enum values but doesn't show schema SHAPE examples for safety_thresholds/byproducts. Agents reinvent shapes that don't validate.

**Proposed fix:**
- Inline `safety_thresholds` and `byproducts` example shapes in the `research-ingredient` command directly (not just enum lists)
- Add a `validate-packet` CLI that runs Pydantic before import and gives clean error messages
- Templates should include FULL example JSON snippets for each non-trivial array field (already done for fragrance-allergens.md hydroperoxide encoding; do for safety_thresholds and others)

---

### The dispatch-prompt → import → web build pipeline has no end-to-end validation

**Pattern:** Today's audit revealed orphan files in `web/data/` because:
1. Agent writes packet → `research/foo.json`
2. I import → may fail silently or have unexpected ID assignment
3. `sync-packets.sh` copies ALL `research/*.json` to `web/data/` regardless of import outcome
4. Web build renders the orphan as a public page

**Why this matters:** Pipeline boundaries don't talk to each other. The web build trusts disk; the DB import is a separate concern. **There's no single pipeline that says "this ingredient is fully integrated end-to-end".**

**Proposed fix:**
- Add a `pipeline-status` CLI that for each ingredient reports: file exists / DB record exists / web/data file exists / verifier gate passed / sources fetched / matrix admissibility predicted
- Tranche close should verify all sub-batch ingredients are GREEN across the pipeline before commit/push
- Web sync should be a write that IMPORT triggers, not a copy that BUILD triggers

---

## Process improvements — prioritized

### Tier 1 — fix the data corruption (this week)

1. **Fix the CAS-collision bug in import_ingredient_research.py.** When CAS-match exists but INCI doesn't, treat as new ingredient candidate, not as INCI-overwrite of existing.
2. **Resolve the WATER phantom.** Delete the record, add slug-alias for "Water" → AQUA.
3. **Resolve the Glycyrrhiza Glabra orphan.** Re-import the Glabra packet now that the bug is fixed; verify both Glabra and Inflata exist as separate records.
4. **Resolve the Ceramide 3 / NP synonymy.** Pick canonical INCI (probably Ceramide NP per modern naming convention); merge synonym into common_names; delete orphan file or mark as superseded.

### Tier 2 — make the audit actionable (next tranche)

5. **Add `expected_outcome: INSUFFICIENT_DATA` field** to packet schema; audit treats this as expected (no warning).
6. **Make sync-packets.sh DB-aware**: warn on orphan files; optionally fail-build on orphans.
7. **Add `pipeline-status` CLI** for end-to-end ingredient state visibility.

### Tier 3 — improve the dispatch loop (ongoing)

8. **Stop pre-supplying CAS / regulatory entry numbers in dispatch prompts.** Already started in sub-batch 12; codify this in dispatch protocol.
9. **Inline schema-shape examples** in `research-ingredient` command for non-trivial array fields (safety_thresholds, byproducts).
10. **Add `validate-packet` pre-import CLI** that runs Pydantic with clear error messages.

### Tier 4 — close the watch-list backlog (matrix checkpoint #4)

11. **Methylparaben SCCS miscitation**: refresh the packet OR formally defer to pre-launch sprint with explicit sign-off. No more "still queued."
12. **Verifier substring-match limitation**: implement common_names alternative substring match. 2 confirmed cases (Iron Oxides + Beta-Carotene); not blocking now but compounds with each multi-CI / Greek-letter / plural-INCI ingredient.
13. **Watch-list aging policy**: items surviving >2 checkpoints get auto-promoted to "resolve or formally defer."

---

## Where the moat actually is

**Data integrity isn't just "the data is correct." It's "the corruption that DOES happen is detectable and fixable."**

Today's audit found:
- 1 phantom record (WATER) — surfaced via empty-truth warning
- 2 CAS collisions — surfaced via on-disk INCI vs DB-INCI diff
- 0 schema-shape failures on re-validation — proves the import gate works
- 0 projection drift — proves the project layer is consistent

**The discipline is good — the audit caught real things. What's missing is the operational habit of running the audit and acting on its findings.** This integrity audit should run at each sub-batch close, not at end-of-tranche after I'm tired and the orchestrator quality is degraded.

The moat isn't perfect data. It's a **detectable error budget with operational discipline to close findings before they accumulate.**

---

## Recommended next actions (in order)

1. **STOP — don't open PR #6 until the CAS-collision bug is fixed.** PR #5 (Tranche 3) is fine to merge as-is. PR #6 should include the fix, the orphan resolutions, and the audit-improvement work.
2. **Patch import_ingredient_research.py** to prevent silent INCI-overwrite via CAS lookup (Tier 1, item 1).
3. **Re-import Glycyrrhiza Glabra** with the fixed importer; verify both Glabra and Inflata exist.
4. **Resolve WATER phantom + Ceramide synonymy.**
5. **Run integrity audit again** to confirm clean state.
6. **Then** write matrix checkpoint #4 (which now has substantive findings to integrate, not just "no change").
7. **Then** write Tranche 4 summary.
8. **Then** open PR #6.

This is more work than the original "wrap Tranche 4" plan. But it's the right work — it's the moat work.
