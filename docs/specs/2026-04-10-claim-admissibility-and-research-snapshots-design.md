---
title: Claim admissibility, research snapshots, and source catalog
date: 2026-04-10
status: proposed
branch: phase1-foundation
complements:
  - docs/specs/2026-04-09-packet-based-research-pipeline-design.md
---

# Claim admissibility, research snapshots, and source catalog

## 1. Summary

The current packet-based design correctly separates research from deterministic scoring, but it still assumes that a validated packet can write directly to the app's current ingredient truth. That assumption is too weak. Recent packet review exposed a repeat failure mode:

- the packet cited a real source URL
- the source itself was genuinely fetched
- but the source did not actually support the ingredient-specific claim the packet encoded

This is not a source-existence failure. It is a **claim admissibility** failure.

This spec adds the missing layer between `source` and `current truth`:

1. **Immutable research snapshots** record every import attempt exactly as it arrived.
2. **Canonical source catalog** separates stable document identity from per-snapshot retrieval metadata.
3. **Snapshot claim tables** record structured claims together with support metadata and importer admissibility decisions.
4. **Accepted current truth** is derived only from admissible claims.
5. **Assessments pin ingredient research versions** so scores are reproducible even after later re-research.
6. **Research queue** makes solo-founder throughput, retries, and platform blockers explicit system state.

The scoring engine remains mostly unchanged. The importer and persistence model become more rigorous.

The load-bearing reframe is:

> A credible data platform is not defined by having sources. It is defined by having rules for what counts as a fact.

## 2. Why this spec exists

The packet-based pivot in `2026-04-09-packet-based-research-pipeline-design.md` solved the "runtime HTTP client" problem, but it intentionally stayed narrow. It assumed:

- source-level provenance was sufficient
- packet validation plus human discipline was enough to prevent semantic over-claims
- replacing current ingredient truth on every import was acceptable

Those assumptions break down once the corpus grows and the same sources are reused across many ingredients. The immediate symptoms are:

1. **Source truth and claim truth are conflated.** A generic landing page can be a real source, but still be inadmissible support for an ingredient-specific regulatory claim.
2. **Historical reproducibility is weak.** Imports use REPLACE semantics, so assessments cannot be re-derived from the exact research state that originally produced them.
3. **Source duplication will explode at scale.** The importer currently creates fresh source rows on every import, even when the underlying document is the same.
4. **Research operations are implicit.** Missing scopes, failed retrieval paths, and stale research live in founder memory instead of a queue.

This spec addresses those four weaknesses without rewriting the deterministic scoring path.

## 3. Design principles

### 3.1 Sources are not claims

A fetched source proves only that a document exists and was retrieved. It does **not** automatically prove that the document supports a particular ingredient-level fact.

### 3.2 Facts must be admitted, not merely asserted

Packets may declare claims. The importer decides which claims are admissible for readiness and scoring.

### 3.3 Historical truth and current truth are different objects

The system must preserve:

- what the packet declared
- what the importer admitted
- what the current ingredient truth is now
- which research versions a product assessment used

### 3.4 Hard blocks still matter

This spec does not weaken the integrity model. Missing or inadmissible research remains a hard block at the readiness layer. Soft signals still belong in confidence and freshness.

### 3.5 Borrow operations instincts, not knowledge-graph ambition

TheDose should borrow queue/search/corpus-management ideas from Zuhn-like systems, but not add graph complexity unless a concrete product need appears.

### 3.6 Ledger first, projection second

This spec commits TheDose to the following architectural direction:

- research snapshots and snapshot claims are the durable ledger
- accepted ingredient truth is a projection derived from that ledger
- accepted-truth tables are never written except via the importer's promote step

Tranche 1 implements this projection implicitly inside the importer. Tranche 2 extracts it into a first-class pure projection function. The commitment exists now even if the full machinery lands later.

## 4. Operating model after this spec

```text
Claude Code packet
    ->
Pydantic validate packet shape
    ->
Create immutable research snapshot
    ->
Resolve canonical sources + snapshot retrieval records
    ->
Write snapshot claims with support metadata
    ->
Run admissibility rules (versioned)
    ->
Promote admissible claims into accepted current ingredient truth
    ->
Readiness gate uses accepted coverage only
    ->
Scoring engine consumes accepted ingredient truth only
    ->
Assessment stores per-ingredient research snapshot ids
```

## 5. Data model changes

Throughout this spec, "snapshot" refers to "research snapshot." The table is named `research_snapshots` and the repository is `ResearchSnapshotRepository`.

## 5.1 New table: `research_snapshots`

Purpose: immutable audit record of every persisted import attempt — successful, superseded, or rejected. Both promoted imports (§8 steps 1–11) and fully inadmissible imports (§8.3) create snapshot rows; the `status` field distinguishes them.

Fields:

- `id`
- `ingredient_id`
- `packet_schema_version`
- `admissibility_rules_version`
- `packet_hash`
- `raw_packet_json`
- `declared_coverage_scope` JSON
- `accepted_coverage_scope` JSON
- `last_researched_at`
- `imported_at`
- `claude_model`
- `claude_session_id`
- `prompt_version`
- `status` (`active`, `superseded`, `rejected`)

Notes:

- `declared_coverage_scope` is what the packet said it covered.
- `accepted_coverage_scope` is what the importer admitted as valid coverage for readiness/scoring.
- This distinction preserves the "attempted but not admitted" case cleanly.
- `packet_hash` must be computed as `sha256(json.dumps(packet, sort_keys=True, separators=(",", ":")))` so whitespace and key-order changes do not alter identity.
- `accepted_coverage_scope` should be read as "admissible coverage for gate/scoring purposes," not as a full account of research effort. A later `research_effort_scope` may be added if the product needs to show attempted-but-inadmissible work.

### 5.1.1 Snapshot status lifecycle

The `status` field on `research_snapshots` follows a small state machine:

- A new successful import creates a snapshot with `status=active`.
- At most one snapshot per `ingredient_id` has `status=active` at a time.
- On a new successful import for the same ingredient, the prior active snapshot is marked `status=superseded` inside the same transaction as the promote step.
- `status=rejected` is reserved for imports where admissibility rejects every claim (see §8.3) or for explicit manual rollback via a human override.
- `superseded` and `rejected` snapshots are immutable audit records. They are never written to after their terminal state is set.

A rejected snapshot never supersedes an existing active snapshot. Rejection is a terminal state on the snapshot itself; it leaves the ingredient's prior active snapshot untouched.

## 5.2 Change `sources` from per-import rows to canonical catalog

Purpose: represent stable document identity once, then reference it from many snapshots.

New fields on canonical `sources`:

- `canonical_source_key` unique
- `normalized_url`
- `title_fingerprint`
- `last_verified_at`
- `drift_check_method` nullable

Recommended canonical key inputs:

- normalized URL
- publication date when available, else title fingerprint

Notes:

- URL uniqueness alone is not sufficient because some URLs can change over time.
- The existing `last_verified_date` column on `sources` will be renamed and widened to `last_verified_at` (`DateTime(timezone=True)`) via a dedicated follow-up migration that lands with PR 2 (see §14). The rename is deliberately NOT in the PR 1 additive-DDL migration because it requires coordinated updates across the domain `Source` entity, ORM model, mappers, importer use case, and tests — a cross-layer rename that doesn't fit a "migration only" PR.
- Content hashes are observational retrieval metadata, not canonical document identity. They belong on `snapshot_sources`, not in the unique source key.

## 5.3 New join table: `snapshot_sources`

Purpose: capture how a particular snapshot accessed a source.

Fields:

- `snapshot_id`
- `source_id`
- `retrieved_at`
- `verification_method`
- `source_specificity`
- `retrieval_notes` nullable
- `content_hash` nullable

Example `verification_method` values:

- `web_text`
- `pdf_text`
- `api_structured`
- `manual_read`
- `generic_page`

Example `source_specificity` values:

- `ingredient_specific`
- `document_specific`
- `general_reference`

This table separates stable source identity from per-snapshot access facts.

`content_hash` is used for drift detection and audit comparisons between retrievals of the same canonical source. It is not part of canonical source identity.

## 5.4 New table: `snapshot_regulatory_entries`

Purpose: store raw structured regulatory claims from a snapshot together with support metadata and admissibility decisions.

Fields:

- `id`
- `snapshot_id`
- `ingredient_id`
- `jurisdiction`
- `status`
- `max_concentration`
- `restriction_text`
- `assessment_date`
- `source_id`
- `support_origin`
- `support_specificity`
- `support_excerpt_json` nullable
- `admissible_for_scoring`
- `rejection_reason` nullable
- `human_override_admitted` nullable
- `human_override_reason_code` nullable
- `human_override_reason_notes` nullable
- `human_override_approved_by` nullable
- `human_override_approved_at` nullable

`support_origin` values:

- `directly_stated`
- `regulatory_inference`
- `secondary_reference`
- `general_knowledge`

`support_specificity` values:

- `ingredient_specific`
- `class_specific`
- `general_reference`

`human_override_reason_code` values:

- `source_unreachable_but_independently_verified`
- `conflicting_authoritative_sources`
- `domain_expert_judgment`
- `migration_backfill`
- `test_fixture`

`support_excerpt_json` shape:

```json
{
  "excerpt_text": "...",
  "page_reference": "...",
  "extraction_method": "pdf_text",
  "excerpt_hash": "..."
}
```

Notes:

- `restriction_text` replaces the current overloaded `conditions` semantics at the snapshot layer.
- Methodology commentary belongs in structured support/excerpt metadata, not in restriction text.
- `migration_backfill` and `test_fixture` are reserved override reasons and must be rejected during normal runtime imports.

### 5.4.1 Claim natural keys

Snapshot claims need stable cross-snapshot identity so the system can answer "what changed?" later.

Natural keys:

- regulatory entries: `(ingredient_id, jurisdiction)`
- safety thresholds: `(ingredient_id, product_type)`
- byproducts: `(ingredient_id, byproduct_cas || normalized_byproduct_name)`

For byproducts, Tranche 1 should add a `natural_key` string column rather than immediately replacing the existing integer primary key. Enforcement can remain deferred while the corpus is small.

## 5.5 Snapshot tables for thresholds and byproducts

Add:

- `snapshot_safety_thresholds`
- `snapshot_byproducts`

These follow the same pattern as `snapshot_regulatory_entries`, but can start with a simpler admissibility model if needed. The important thing is that raw claims are written to snapshot tables first and only later promoted.

For byproducts specifically:

- keep the existing integer primary key on accepted/current rows for now
- add `natural_key` on snapshot and accepted rows for cross-snapshot identity
- defer uniqueness enforcement until the first migration tranche is stable

## 5.6 Accepted current truth stays in place

Keep existing ingredient-level accepted truth tables:

- `ingredients`
- `ingredient_regulatory_entries`
- `ingredient_safety_thresholds`
- `ingredient_byproducts`

Add `research_snapshot_id` to each accepted claim table so every promoted fact points back to the snapshot that admitted it.

This preserves fast reads for readiness and scoring without losing traceability.

Accepted truth is a materialized projection, not an independent source of truth. In Tranche 1 this is implemented as importer policy. In Tranche 2 it becomes an explicit projection function.

## 5.7 Add assessment version pinning

Add to `safety_assessments`:

- `ingredient_research_versions` JSON

Shape:

```json
{
  "ingredient-id-1": "snapshot-id-a",
  "ingredient-id-2": "snapshot-id-b"
}
```

This is more precise than a flat source list and is required for reproducibility after re-research.

`source_ids` should remain on assessments in Tranche 1. It answers "which sources support this assessment for display/audit." `ingredient_research_versions` answers "which exact ingredient research snapshots produced this assessment." They coexist. `source_ids` may be derivable and therefore deprecatable later, but not in this tranche.

## 5.8 New table: `research_queue`

Purpose: make research operations explicit system state.

Fields:

- `ingredient_id`
- `required_scopes`
- `missing_scopes`
- `priority`
- `status`
- `blocked_on`
- `suggested_retrieval_method`
- `failure_reason`
- `attempt_count`
- `last_attempted_at`
- `product_frequency_score`
- `upstream_version_at_research_time`

Examples:

- `blocked_on = cosing_js_spa`
- `suggested_retrieval_method = dataset_import`
- `product_frequency_score = 184`

This queue should answer:

- what should be researched next
- why it is blocked
- which platform fix would unblock many ingredients at once

## 6. Packet schema v2.0

This spec introduces a breaking contract expansion. The packet schema must bump from `1.0` to `2.0`.

### 6.1 New source fields

Each source adds:

- `verification_method`
- `source_specificity`

### 6.2 New regulatory-entry fields

Each regulatory entry adds:

- `support_origin`
- `support_specificity`
- `support_excerpt`

### 6.3 Backward compatibility

The importer must continue accepting `1.0` packets during a deprecation window.

Conservative defaults for `1.0`:

- missing support metadata is treated as unknown
- regulatory claims are not auto-admitted unless rule-safe
- evidence-tier data may still be imported where appropriate

This avoids a flag day while protecting trust semantics.

Version-handling strategy:

- keep two explicit Pydantic validators/models, one for `1.0` and one for `2.0`
- choose validator by `schema_version` before DTO conversion
- do not silently "upgrade" raw JSON in place before validation

### 6.4 Fixture strategy

Keep the existing `glycerin_research.json` fixture as `1.0` during the deprecation window and add a separate `glycerin_research_v2.json` fixture for the new schema. This keeps both compatibility and v2-specific admissibility tests explicit.

## 7. Admissibility rules

Admissibility decisions happen at import time and are frozen on the snapshot claims.

Initial rule matrix:

- `directly_stated + ingredient_specific` -> admissible
- `regulatory_inference + ingredient_specific` -> admissible for readiness and accepted truth, but marked inferred-authoritative
- `directly_stated + general_reference` -> inadmissible for ingredient-specific regulatory claims
- `secondary_reference + any` -> evidence-tier only, not admissible for regulatory status/threshold
- `general_knowledge + any` -> inadmissible

Human override can overrule any automated decision, but the override itself must be explicit and auditable.

In Tranche 1, the `inferred_authoritative` marker is stored and surfaced in audit/import reporting but does not yet change scoring math. That preserves the signal without forcing confidence-model changes before the ledger layer is stable.

## 7.1 Version the rules

Add `admissibility_rules_version` to `research_snapshots`.

Reason:

- the rule engine will evolve
- old snapshots must not be silently reinterpreted under new rules
- reproducibility requires both raw packet state and the exact rules version used to admit claims

Lifecycle rule:

- changing admissibility rules never mutates stored admissibility decisions on existing snapshots
- snapshots are frozen at their own `admissibility_rules_version`
- projecting a snapshot under a newer rules version is a debug/preview operation only unless a new import creates a new snapshot

## 7.2 Placement in the architecture

`AdmissibilityDecision` is a domain concept and should live in the domain layer as a value object or enum-backed structure.

The rule evaluation logic itself should live in `src/thedose/application/admissibility.py` as pure application policy:

- domain defines the decision type
- application evaluates support metadata into a decision
- infrastructure calls application policy during import

This keeps domain semantics explicit without introducing framework concerns into the domain layer.

## 8. Importer algorithm

`ImportIngredientResearchUseCase` changes from "validate + replace ingredient truth" to:

1. Validate packet shape.
2. Resolve ingredient identity.
3. Compute `packet_hash` for the incoming packet. If the resolved ingredient already has an active snapshot with an identical `packet_hash`, short-circuit: return an `ImportReport` marked as a no-op that echoes the existing snapshot's state, and skip all remaining steps. Otherwise, create a new immutable `research_snapshot`.
4. Resolve or create canonical `sources`.
5. Create `snapshot_sources`.
6. Write snapshot claim rows.
7. Run admissibility rules.
8. Compute `accepted_coverage_scope`. **Branch**: if admissibility rejected every claim in step 7 (zero admissible regulatory entries, thresholds, and byproducts remaining), follow the fully inadmissible import path in §8.3 and do NOT execute steps 9 or 10. Otherwise, continue.
9. Atomically promote admissible claims into accepted current ingredient truth only.
10. Mark the prior active snapshot for this ingredient (if any) as `superseded` inside the same transaction as step 9.
11. Return import report with declared scope, accepted scope, and rejected-claim counts.

Step 9 must happen in one transaction. The promotion is `delete old accepted claims -> insert new accepted claims`, not piecemeal upsert. In practice this is achievable via the existing SQLAlchemy `cascade="all, delete-orphan"` on `IngredientModel.regulatory_entries`, `safety_thresholds`, and `byproducts` relationships: assigning a new list to the attribute within the transaction triggers the delete-then-insert automatically — no raw SQL required.

The promote step is the only allowed write path to accepted-truth tables. This promote step is the first implicit implementation of ledger -> projection. Backfill uses the same promote path, not special direct inserts.

## 8.1 Repository port changes

The application layer needs new persistence ports or port methods:

- `ResearchSnapshotRepository.save_snapshot(...)`
- `ResearchSnapshotRepository.get_by_id(...)`
- `ResearchSnapshotRepository.find_active_by_ingredient(...)`
- `ResearchSnapshotRepository.find_active_by_hash(ingredient_id, packet_hash)` — required for the idempotency short-circuit in §8 step 3
- `ResearchSnapshotRepository.mark_superseded(snapshot_id)` — required for §8 step 10
- `SourceRepository.find_by_canonical_key(...)`
- `SourceRepository.resolve_or_create_canonical_source(...)`
- `IngredientRepository.replace_accepted_research_state(...)` or equivalent promote-path method

Exact method names can vary, but the ports must make snapshot persistence, canonical-source resolution, and accepted-state promotion explicit rather than implicit side effects.

## 8.2 Import report contract

`ImportReport` should add at least:

- `snapshot_id`
- `declared_coverage_scope`
- `accepted_coverage_scope`
- `rejected_claims_count`
- `admissibility_rules_version`
- `no_op` boolean — set `true` when the importer short-circuited on an identical `packet_hash` (see §8 step 3)

The CLI formatter should display declared vs accepted scope so the admissibility layer is operationally visible to Jin at import time. When `no_op` is true, the formatter should explicitly say "no-op (packet identical to existing snapshot)" rather than reporting the same-scope import as a successful new import.

## 8.3 Fully inadmissible imports

If admissibility rejects every claim in a packet, the importer does not silently error out. Instead:

1. The snapshot is still persisted, with `status=rejected`.
2. Snapshot claim rows are still written, with `admissible_for_scoring=false` and appropriate `rejection_reason` values.
3. Accepted ingredient truth is untouched — no delete, no insert.
4. The `ImportReport` indicates total rejection: `rejected_claims_count` equals the number of declared claims, `accepted_coverage_scope` is empty, and `snapshot_id` points to the rejected snapshot.
5. Once the `research_queue` lands (Tranche 2), the ingredient's queue entry gains a `failure_reason` so the next research attempt knows what needs to be redone. In Tranche 1, this information lives on the rejected snapshot's claim-row `rejection_reason` fields, and the Tranche 2 queue-population step will read those fields to backfill the queue.

This preserves the audit trail of the research attempt without polluting accepted truth. A fully inadmissible import is valuable information — it records that Jin tried to research the ingredient, what sources were consulted, and why the importer refused to trust them. That record is lost if the importer silently errors out.

A rejected snapshot does **not** mark the prior active snapshot as superseded. The prior active snapshot (if any) remains active, and readiness continues to read from it.

## 9. Readiness and scoring behavior

Readiness uses accepted ingredient truth only:

- accepted `coverage_scope`
- accepted regulatory entries / thresholds / byproducts

Scoring remains unchanged in concept:

- deterministic domain scoring code continues to consume ingredient entities
- those ingredient entities now reflect only admissible accepted claims

This keeps the trustworthy part of the current design while moving rigor into the import layer.

In Tranche 1, accepted truth is a materialized projection maintained implicitly by the importer.

In Tranche 2, extract a pure function:

- `project_accepted_from_ledger(ingredient_id)`

and a CLI/debug path:

- `thedose rebuild-accepted <ingredient-id>`

Projection must be idempotent.

## 10. Backfill strategy

Do not leave existing ingredients in a pre-snapshot legacy state.

Migration sequence (assumes Tranche 1 steps 0–4 are complete: DDL, models/ports, admissibility module and shared promote routine, packet schema 2.0 wiring, and importer rewrite):

1. For each existing ingredient, canonicalize every source referenced by its accepted claims (`ingredient_regulatory_entries.source_id`, `ingredient_safety_thresholds.source_id`, `ingredient_byproducts.source_id`) into the new canonical source catalog via the same `resolve_or_create_canonical_source(...)` path the live importer uses. Pre-existing duplicate source rows collapse into one canonical row as a side effect.
2. Create one synthetic `initial_import` snapshot per existing ingredient, with `packet_schema_version = "1.0-legacy"`, `raw_packet_json` and `packet_hash` populated per §10.1. The `1.0-legacy` marker is an **internal-only** backfill sentinel written by the migration; it is NOT a valid `schema_version` for user-supplied packets. The live packet validator (§6.3) continues to recognize only `1.0` and `2.0` as accepted external input.
3. Create `snapshot_sources` rows linking each synthetic snapshot to the canonicalized sources its ingredient references, with conservative retrieval metadata: `verification_method = manual_read`, `source_specificity = general_reference`, `content_hash = null`, and a `retrieval_notes` value explaining the row is a legacy-backfill reconstruction. These conservative defaults intentionally make the underlying claims inadmissible under the §7 rule matrix; the `migration_backfill` override in step 4 is what admits them.
4. Copy current accepted truth into snapshot claim rows (`snapshot_regulatory_entries`, `snapshot_safety_thresholds`, `snapshot_byproducts`), with: conservative support metadata (`support_origin = general_knowledge`, `support_specificity = general_reference`) that would normally fail admissibility; `source_id` references pointing at the canonicalized sources from step 1; and `human_override_admitted = true` with `human_override_reason_code = migration_backfill` to admit the claims despite the conservative support metadata.
5. Run the same promote path used by live imports; this repopulates accepted truth from those synthetic snapshots and sets `research_snapshot_id` foreign keys automatically — no separate linking step is needed, since the promote path writes the FKs as a side effect of its normal operation.
6. Backfill `safety_assessments.ingredient_research_versions` where possible.

This ensures every ingredient has a snapshot lineage from day one.

Backfill must not use one-off direct inserts into accepted-truth tables. Even migration code should respect the ledger/projection commitment by calling the same shared promote routine the importer uses, even if that routine is extracted only minimally in Tranche 1 and becomes a first-class pure projection function later.

### 10.1 Synthetic snapshot payload and hash policy

Backfill snapshots must populate the `raw_packet_json` and `packet_hash` fields required by §5.1. The policy:

**`raw_packet_json`** is a deterministic synthesis derived from the ingredient's accepted state at migration time, with shape:

```json
{
  "_synthetic_backfill": true,
  "schema_version": "1.0-legacy",
  "ingredient_id": "<ingredient uuid>",
  "accepted_state_at_migration": {
    "inci_name": "...",
    "cas_number": "...",
    "coverage_scope": [...],
    "regulatory_entries": [...],
    "safety_thresholds": [...],
    "byproducts": [...],
    "evidence": {...}
  }
}
```

The `accepted_state_at_migration` subtree must use canonical serialization (sorted keys, stable list ordering) so the hash is stable across repeated migration runs. The synthesis does NOT include a timestamp inside the payload — `imported_at` lives on the snapshot row itself, keeping the payload free of values that would make the hash non-deterministic.

**`packet_hash`** is computed via the same algorithm as live packets per §5.1: `sha256(json.dumps(raw_packet_json, sort_keys=True, separators=(",", ":")))`.

**Idempotency.** Because `raw_packet_json` is derived deterministically from accepted state, re-running the migration on an unchanged database produces identical snapshot hashes. Backfill must reuse the same snapshot-existence check as §8 step 3 before creating a synthetic snapshot — either by calling the importer entrypoint directly, or via an equivalent shared helper that performs the same `ResearchSnapshotRepository.find_active_by_hash(ingredient_id, packet_hash)` lookup from §8.1. A second backfill run therefore short-circuits through that same check and creates no duplicate synthetic snapshots. This is the same idempotency guarantee §15 test 11 makes for live imports, extended to the backfill path.

**No collision with live imports.** Real user-supplied packets never contain `_synthetic_backfill: true` and never use `schema_version: "1.0-legacy"`, so a backfill hash cannot collide with a live-import hash. A subsequent live re-research of a backfilled ingredient always creates a new, distinct snapshot that supersedes the backfill via the normal §8 step 10 mechanism.

## 11. Search and operations layer

Before the corpus grows meaningfully, add search over:

- ingredients
- sources
- queue failure reasons

SQLite FTS5 is sufficient for the first iteration. The goal is operational visibility:

- ingredients missing `cir`
- ingredients blocked on `cosing_js_spa`
- stale snapshots
- highest-frequency uncovered ingredients

This is the Zuhn-inspired part that compounds early without distorting the product into a generic knowledge system.

## 12. Drift detection

Tranche 1 adds the supporting fields (`last_verified_at` and `drift_check_method` on canonical sources; `content_hash` on snapshot sources). Drift detection itself — the jobs and policies that use those fields — is deferred to later tranches.

Later implementation work adds:

- source re-verification jobs that update `last_verified_at`
- comparison against upstream publication/version/hash where available
- queue integration for drift-triggered re-research

Goal:

- distinguish "research is old" from "upstream source changed"

This becomes valuable once the corpus reaches hundreds of packets.

## 13. Out of scope for this tranche

- coverage-tier policy in readiness code
- product-type-aware readiness
- Postgres migration
- search embeddings / vector search
- graph relationships between ingredients
- frontend trust surfaces
- migrating existing legacy EWG fields into the snapshot model

Those are later concerns. This tranche is about facts, not features.

The existing `ewg_score`, `ewg_score_date`, and `ewg_data_gaps` fields remain untouched in this tranche and should not be conflated with the new claim-admissibility path.

## 14. Implementation order

Tranche 1 is delivered as four small PRs on a dedicated `claim-admissibility-tranche-1` branch:

- **PR 1** (migration only) = step 0
- **PR 2** (models + repos + rename follow-up) = step 1
- **PR 3** (admissibility + promote routine) = step 2
- **PR 4** (schema 2.0 + importer + backfill) = steps 3–5 (may split into PR 4a importer + PR 4b backfill if coupling becomes awkward in implementation)

Tranche 1:

0. **Alembic DDL** for all new tables and foreign-key columns: `research_snapshots`, `snapshot_sources`, `snapshot_regulatory_entries`, `snapshot_safety_thresholds`, `snapshot_byproducts`, canonical-source additions (`canonical_source_key`, `normalized_url`, `title_fingerprint`, `drift_check_method`), `research_snapshot_id` FK columns on accepted-truth tables, and `ingredient_research_versions` JSON column on `safety_assessments`. Strictly additive — no existing columns are renamed, retyped, or dropped. The `last_verified_date -> last_verified_at` rename/widen is deferred to step 1 because it requires cross-layer coordination with the ORM model and mappers (see §5.2).
1. **SQLAlchemy models, repositories, and port interfaces** for the new tables (snapshots, canonical source catalog, snapshot sources, snapshot claim tables, assessment version pinning column). Also includes the `last_verified_date -> last_verified_at` rename/widen: a dedicated follow-up Alembic migration plus coordinated updates to `SourceModel`, the domain `Source` entity, source mappers, the import use case, and affected tests. No behavior changes for scoring/readiness yet — just enough ORM and ports to write to the new shapes and the renamed sources column.
2. **`application/admissibility.py`** with the versioned rule evaluation function plus a shared promote routine. The promote routine is a standalone helper that takes "an ingredient's admissible claims" and replaces accepted truth atomically. It is called by both the live importer and the backfill migration.
3. **Packet schema 2.0 wiring**: new fixture `glycerin_research_v2.json` and dual-validator selection by `schema_version` (§6.3 and §6.4). Keep `glycerin_research.json` at 1.0 for deprecation-window tests. This must land before the importer rewrite so the rewrite can exercise the admissibility rules on 2.0 packets.
4. **Importer rewrite** to snapshot-first + admissibility + atomic promotion via the shared promote routine. Includes the `packet_hash` short-circuit (§8 step 3), the updated `ImportReport` contract (§8.2), the fully-inadmissible path (§8.3), and the updated CLI output.
5. **Backfill** existing ingredients via synthetic snapshots + the shared promote path (the same routine the live importer calls). This is the first production-level exercise of the promote routine — backfill is deliberately ordered after the routine exists so it can call the canonical path instead of reinventing direct inserts.

Tranche 2 (concrete sequence, post-Tranche-1 review):

1. **Assessment-version backfill** -- close the one deliberate Tranche 1 gap. Backfill `safety_assessments.ingredient_research_versions` via an infrastructure-layer migration or a dedicated `AssessmentRepository` port method. Deferred from Tranche 1 because direct ORM imports in the application layer violated clean-architecture rules (see `DEFERRED FROM SPEC` comment in `application/backfill.py`). Currently zero assessments exist, so the gap has no practical impact, but it should be closed before new assessments are created.

2. **`research_queue` table + repo/port** -- schema, ORM model, repository with basic CRUD. Populate from: (a) fully-rejected imports (§8.3 path), (b) ingredients with missing required scopes, (c) stale ingredients (later). Goal is operational visibility, not workflow automation. Fields per spec §5.8: `ingredient_id`, `required_scopes`, `missing_scopes`, `priority`, `status`, `blocked_on`, `suggested_retrieval_method`, `failure_reason`, `attempt_count`, `last_attempted_at`, `product_frequency_score`, `upstream_version_at_research_time`.

3. **Queue population from importer** -- thread queue writes into the importer's rejected path and missing-scope detection. Add typed `blocked_on` / `failure_reason` handling so the queue doubles as an infrastructure-fix roadmap (e.g., `blocked_on=cosing_js_spa` surfaces which platform fix unblocks many ingredients at once).

4. **FTS over ingredients, sources, and queue blockers** -- SQLite FTS5, ~100 lines, pure operational leverage. Answers: "which ingredients are missing CIR?", "which packets are stale?", "what's the highest-frequency uncovered ingredient?", "which blocked_on reason appears most?"

5. **Runtime human override** -- make the override fields operational. Add a narrow CLI or application-layer path for explicit override application with audit (reason code, approved_by, approved_at). Keep overrides rare and typed.

6. **Extract pure projection function** -- move from implicit projection in `promote_accepted_state` to explicit `project_accepted_from_snapshot(ingredient_id)`. Add `thedose rebuild-accepted <ingredient-id>` CLI command. Projection must be idempotent (spec §9). This is the biggest architectural payoff in Tranche 2.

7. **Projection invariant checks** -- test and optionally a debug command that reprojects a sample of ingredients and verifies the result matches stored accepted truth. Catches drift between the ledger and the projection over time.

If only two items are done next, do 1 and 2 -- they close the deferred audit gap and provide the next highest operational leverage.

Note: packet schema 2.0 (Pydantic validators, DTO updates, new fixture, dual-validator selection) landed in Tranche 1. Tranche 2 does not re-touch schema 2.0.

Tranche 3:

1. coverage-tier policy
2. drift detection
3. assessment outdatedness signals
4. confidence-model use of inferred-authoritative markers

## 15. Test plan

New tests should prove:

1. A real but generic source cannot support an ingredient-specific regulatory claim.
2. A claim can exist in a snapshot but be inadmissible for scoring.
3. Declared coverage can differ from accepted coverage.
4. Accepted current ingredient truth is derived only from admissible claims.
5. Assessment records pin per-ingredient research versions.
6. Backfilled legacy ingredients gain synthetic snapshots that (a) point at canonicalized sources via `snapshot_sources` rows with the conservative retrieval metadata from §10 step 3, (b) populate snapshot claim rows with the `migration_backfill` human override, and (c) produce a deterministic `packet_hash` per §10.1 — so a second backfill run on the same database short-circuits via §8 step 3 and creates no new snapshot rows.
7. Atomic promotion leaves no mixed snapshot/current state after importer failure.
8. Human override is explicit and auditable.
9. `1.0` packet imports still work under conservative defaults.
10. The `1.0` deprecation path preserves conservative defaults exactly as specified.
11. Re-importing an identical packet produces zero net change to accepted truth.
12. A fully inadmissible import persists a snapshot with `status=rejected`, writes claim rows with `admissible_for_scoring=false`, leaves accepted truth untouched, and does NOT mark the prior active snapshot as superseded.
13. The importer short-circuits when given a packet whose `packet_hash` matches an existing active snapshot for the same ingredient: returns the existing `snapshot_id`, sets `no_op=true` on the `ImportReport`, and does not create a duplicate snapshot row.
14. The `inferred_authoritative` marker is stored on accepted-truth claims that came from `regulatory_inference + ingredient_specific` support and is visible in the `ImportReport`, but does not yet change scoring math in Tranche 1.
15. An **unexpected exception** injected between step 6 (write snapshot claim rows) and step 9 (promote) rolls back both sides of the transaction, leaving neither a stranded snapshot nor mutated accepted truth. This test covers failure rollback only; it is distinct from the intentional `status=rejected` path in §8.3, where a fully inadmissible import deliberately persists a rejected snapshot without promoting accepted truth and without rolling back.

## 16. Immediate decision

The next implementation work should begin with:

- the ledger/projection commitment written into code comments and migration notes
- source catalog
- research snapshots
- snapshot regulatory claims
- admissibility decisions

Those four pieces form one structural move. Implementing only one of them would harden the wrong abstraction.
