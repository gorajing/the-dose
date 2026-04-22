---
title: Packet-based research pipeline — Phase 1 pivot
date: 2026-04-09
status: approved
branch: phase1-foundation
supersedes:
  - docs/specs/2026-04-05-phase1-foundation-design.md (Tasks 10-15 of the original plan)
  - docs/superpowers/plans/2026-04-05-phase1-foundation.md (Tasks 10-16)
---

# Packet-based research pipeline — Phase 1 pivot

## 1. Summary

The original Phase 1 plan called for TheDose to run its own HTTP clients against CosIng, CIR, and PubMed at assessment time, with an in-process agent layer orchestrating the lookups. This spec pivots away from that architecture. Under the new design:

- **Claude Code is the research worker.** Jin interactively researches ingredients in Claude Code, which synthesizes sources and produces a structured `IngredientResearchPacket` as JSON.
- **TheDose is the deterministic storage and scoring layer.** It validates packets, atomically imports them, enforces readiness, and runs the existing scoring engine on vetted data.
- **The app never calls external APIs at runtime.** No CosIng/CIR/PubMed HTTP clients. No Pydantic outside the infrastructure boundary. No in-process agent orchestration.
- **Packet provenance is source-level.** Every factual claim maps to a URL/document, not to "Claude said so". The Claude run is audit metadata, not provenance.

This pivot is narrow. The CLI stays small (four commands). The scoring engine, domain entities, persistence layer, and product intake use case are mostly untouched. Only the "how does research get into the ingredient table" half of the app changes.

## 2. Why this spec exists

The original Phase 1 plan assumed HTTP clients as the normal lookup mechanism. Three categories of problem made that assumption costly for a solo-founder consumer-safety product:

1. **Maintenance burden.** CosIng has no documented API; CIR is HTML scraping against a site that changes without warning; PubMed is well-behaved but duplicative of what Claude Code already returns via web search. Writing and maintaining three parsers is significant solo-founder overhead for a lookup frequency that's realistically measured in dozens per week, not thousands per second.

2. **Integrity mismatch.** The original plan framed CosIng/CIR as "sources" for provenance. Under scrutiny, this conflates *the publisher of the data* (the EU, CIR's expert panel) with *the mechanism for retrieving it* (HTTP scraping). A more honest model: the URLs and documents published by those bodies are the sources; Claude Code is one retrieval mechanism among several; the app just stores vetted snapshots.

3. **Workflow mismatch.** Jin's actual research workflow is already centered on Claude Code — reading regulatory sites, synthesizing across jurisdictions, producing structured summaries. Building an in-app pipeline to duplicate that workflow would be inverted priority: the human is already the pipeline, and making the app the source of truth for research means maintaining two parallel systems.

The pivot puts the flexible/creative half of the workflow (research, synthesis, judgment) in Claude Code where it belongs, and the strict/deterministic half (validation, storage, scoring, audit) in the app where it belongs.

## 3. Operating model

```
                     ┌────────────────────────┐
                     │     Claude Code        │
                     │    (research worker)   │
                     └───────────┬────────────┘
                                 │  produces
                                 ▼
                        ┌─────────────────┐
                        │  Packet (JSON)  │
                        │  schema 1.0     │
                        └────────┬────────┘
                                 │
                                 │  thedose import-research
                                 ▼
      ┌────────────────────────────────────────────────────┐
      │   ImportIngredientResearchUseCase                  │
      │   (Pydantic validate → DTO → atomic REPLACE)       │
      └────────────────────┬───────────────────────────────┘
                           │
                           ▼
            Ingredient + Sources + Sub-entities
                    (SQLite, Phase 2: Postgres)
                           │
                           ▼
           ┌───────────────┴────────────────┐
           ▼                                ▼
   IntakeProductUseCase          AssessProductUseCase
     (thedose intake-product)      (thedose readiness / assess)
                                  │
                                  │  enforces readiness gate
                                  │  runs scoring engine
                                  ▼
                           SafetyAssessment (draft)
```

Three use cases, four CLI commands, no agents, no HTTP clients. Claude Code is the flexible layer upstream; the app is deterministic from the packet boundary down.

## 4. Design principles

Three principles govern every decision in this spec. They're worth stating explicitly because they recur throughout the design.

### 4.1 Source-level provenance, not tool-level

Every factual claim in a packet maps to a URL or document, not to "Claude researched this". The Claude run is *audit metadata* — who/when/how the research was produced — but is not itself a source of truth. If Jin needs to verify a claim, he clicks the URL, not the claude_run timestamp.

### 4.2 Never accept partial truth at a system boundary

The readiness gate refuses to score incomplete products. The importer refuses to write incomplete packets. Both are the same rule applied at different layers: if data is not in a state the app can trust, the app refuses to make a partial claim. This is the load-bearing principle for the "agents propose, Jin approves" integrity model — the whole point of the system is to *not* infer safety from missing data.

### 4.3 Soft signals affect confidence, hard signals block

Missing data, identity conflicts, and invalid packets are **hard signals** — they block the relevant operation. Stale research, sparse evidence, and quality concerns are **soft signals** — they affect the assessment's confidence dimension but don't block the operation. This separation is what distinguishes the readiness gate (hard) from the scoring engine (soft).

## 5. Domain model deltas

Three changes to `src/thedose/domain/ingredients/entities.py`:

### 5.1 Rename `lookup_completed_at` → `last_researched_at`

The field's semantic shifts from "we queried external sources" (query verb) to "the packet tells us when the research was done" (snapshot verb). The name follows the new semantic. Source of truth is the packet's `research_metadata.last_researched_at`, not an app-generated timestamp.

### 5.2 Add `imported_at: datetime | None`

`last_researched_at` comes from the packet (when Claude ran). `imported_at` is set by the import use case (when the DB row was written). They can diverge — a packet researched weeks ago might only be imported today — and "when did the research happen upstream" is a distinct question from "when did the data land in our DB". Both are useful: `last_researched_at` feeds the readiness gate's freshness warning and is preserved as audit metadata; `imported_at` is audit metadata only.

**Neither of these fields is read by the scoring engine's freshness dimension.** The scoring engine continues to read `regulatory_entries[*].assessment_date` (see §8.6 for details). If per-source freshness is ever wanted in the scoring engine, that is a deliberate Phase 2 redesign, not a side-effect of the `lookup_completed_at` rename.

### 5.3 Add `coverage_scope: list[ResearchScope]`

This is the key new field. It declares which research dimensions the packet covered — e.g., `[cosing, cir, pubmed]` or `[cosing]` for a partial packet. Empty list means "no research imported" (stub). The readiness gate uses this field directly to decide whether an ingredient has enough research for assessment.

**Critically, `coverage_scope` is distinct from `regulatory_entries`**: the former declares *what was researched*, the latter declares *what was found*. A packet might cover `cosing` (Claude checked the EU database) but produce a single `not_assessed` regulatory entry (nothing was listed). That's legitimate and represents a complete research pass.

### 5.4 Redefine `Ingredient.is_stub`

Old: `lookup_completed_at is None`. New: `not self.coverage_scope`. An ingredient is a stub when its `coverage_scope` is empty.

Stubs are a **normal intermediate state**, not a pathological one. The `intake-product` use case legitimately creates new `Ingredient` rows with empty `coverage_scope` when it encounters an INCI name it has never seen before — those ingredients are stubs until research is imported for them. The readiness gate blocks assessment on any product whose ingredients are still stubs, which is exactly the signal Jin needs to know what to research next.

What **is** rejected is an empty-scope *research packet* — the import validator refuses to accept a packet that claims to have researched nothing (see §6.3 rule 2). The distinction is:

- Empty `coverage_scope` on an existing `Ingredient` row → legitimate stub awaiting research
- Empty `coverage_scope` inside an incoming research packet → invalid input, rejected at validation

### 5.5 New value object: `ResearchScope`

Lives in `src/thedose/domain/ingredients/value_objects.py` alongside the existing `Jurisdiction` enum. Members: `cosing`, `cir`, `pubmed`, `sccs`, `fda`, `prop65`.

`ResearchScope` is deliberately distinct from `Jurisdiction` because `pubmed` is not a jurisdiction — it's a research dimension (literature evidence) that sits outside the regulatory/jurisdictional model. Keeping them in separate enums prevents future code from conflating "what did we check" with "what regulatory body published it".

### 5.6 Unchanged entities

`RegulatoryEntry`, `SafetyThreshold`, `Byproduct`, `Source`, `Product`, `SafetyAssessment`, and all scoring-layer entities are unchanged. The packet-based model writes to the same persistence shapes; only the *route* through which data arrives has changed.

## 6. IngredientResearchPacket — the product contract

The packet is a JSON file produced by Claude Code, validated by the importer, and converted to an application DTO before entering the use case. It is a **full snapshot of an ingredient's research state at a point in time**.

### 6.1 Top-level shape

```json
{
  "schema_version": "1.0",
  "ingredient": {
    "inci_name": "GLYCERIN",
    "cas_number": "56-81-5",
    "common_names": ["Glycerin", "Glycerol", "1,2,3-Propanetriol"],
    "chemical_formula": "C3H8O3",
    "ingredient_class": "humectant"
  },
  "coverage_scope": ["cosing", "cir", "pubmed"],
  "research_metadata": {
    "last_researched_at": "2026-04-08T14:32:00Z",
    "claude_run": {
      "model": "claude-opus-4-6",
      "session_id": null,
      "prompt_version": "research-ingredient/1.0"
    }
  },
  "sources": [
    {
      "id": "src-1",
      "source_type": "cosing_entry",
      "title": "CosIng entry: GLYCERIN (INCI)",
      "url": "https://ec.europa.eu/growth/tools-databases/cosing/details/34669",
      "publication_date": "2024-01-15",
      "retrieved_at": "2026-04-08T14:32:00Z",
      "authority_level": "regulatory",
      "retrieval_method": "web_search"
    },
    {
      "id": "src-2",
      "source_type": "cir_report",
      "title": "CIR Safety Assessment: Glycerin (2019 re-review)",
      "url": "https://online.personalcarecouncil.org/ctfa-static/online/lists/cir-pdfs/FR659.pdf",
      "publication_date": "2019-05-01",
      "retrieved_at": "2026-04-08T14:32:00Z",
      "authority_level": "peer_reviewed",
      "retrieval_method": "web_search"
    }
  ],
  "regulatory_entries": [
    {
      "jurisdiction": "cosing",
      "status": "approved",
      "max_concentration": null,
      "conditions": null,
      "assessment_date": null,
      "source_id": "src-1"
    },
    {
      "jurisdiction": "cir",
      "status": "approved",
      "max_concentration": null,
      "conditions": "Safe as used in cosmetics when formulation is designed to avoid irritation",
      "assessment_date": "2019-05-01",
      "source_id": "src-2"
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": ["12345678", "87654321"],
    "evidence_summary": "Extensively studied; well-established humectant with no chronic toxicity concerns at cosmetic-use concentrations.",
    "evidence_quality": "extensive",
    "known_concerns": [],
    "known_benefits": ["skin hydration", "emollient"]
  }
}
```

### 6.2 Design rationale for key choices

| Choice | Rationale |
|---|---|
| Top-level `sources` array with string IDs, claims reference by `source_id` | Normalized: a single CIR report can be cited by both a regulatory_entry and a safety_threshold without duplication. Matches the existing domain `Source` entity. |
| `schema_version: "1.0"` as a string, not an int | Leaves room for 1.1 (backward-compat additions) vs 2.0 (breaking changes). Version check is the **first** thing the importer does. |
| `publication_date` + `retrieved_at` per source | Distinguishes "the EU published this entry in 2024" from "Claude visited the URL yesterday". Scoring engine freshness dimensions care about publication_date primarily. |
| `research_metadata.claude_run` is **audit only** | Never used as provenance. The URLs are provenance. `prompt_version` lets future debugging trace inconsistencies back to a specific research template. |
| `status` values are the raw domain enum | Claude Code does text→enum mapping upstream ("safe as used" → `approved`). The importer never does text parsing. This eliminates the entire `_map_cir_status` substring-bug category permanently. |
| `coverage_scope` uses `ResearchScope` enum, not `Jurisdiction` | `pubmed` is not a jurisdiction. Distinct enum prevents conflation. |
| `common_names` is a list | Glycerin/Glycerol/glycerine — multiple common names are the norm. |
| No `id` on the packet's ingredient | Identity is resolved by CAS or INCI; the DB id is either the existing ingredient's or a freshly generated UUID. |
| `evidence` groups PubMed + concerns + benefits | These are narrative-derived-from-research as a unit, distinct from regulatory facts. |
| `sources[].retrieval_method` is an open string | v1 does not constrain this field to an enum, but producers should align with the existing domain `Source.retrieval_method` vocabulary (`"web_search"`, `"api"`, `"direct_fetch"`, and similar values already in use). A Phase 2 tightening to a closed enum is possible once the observed vocabulary stabilizes. |

### 6.3 Integrity rules

The Pydantic validator enforces these rules before the packet reaches the use case:

1. **`schema_version` must equal `"1.0"`.** Any other value is rejected as a Pydantic validation error with a clear message naming both the supported version and the version found. Version rejection is a single Pydantic field validator — there is no separate exception class and no pre-validation upgrade step in v1.
2. **`coverage_scope` must be non-empty.** A scope-less packet is not useful input.
3. **All `sources[].id` values must be unique within the packet.**
4. **Every `source_id` reference in `regulatory_entries`, `safety_thresholds`, `byproducts` must resolve to a declared `source`.**
5. **If `coverage_scope` contains `pubmed`, then `evidence` must be present** (non-null `evidence_summary` or non-empty `pubmed_pmids`).
6. **If `coverage_scope` contains `cosing`, at least one `regulatory_entries` item must have `jurisdiction == "cosing"`.** The entry may have `status: "not_assessed"` to represent "checked but no listing" — that's a complete research pass with a negative finding.
7. **If `coverage_scope` contains `cir`, at least one `regulatory_entries` item must have `jurisdiction == "cir"`** (same semantics as 6).
8. **CAS number (if present) must pass the checksum validation** in the existing `CASNumber` value object.
9. **INCI name (if present) must not be empty/whitespace-only.**

Any violation rejects the whole packet — no partial imports.

### 6.4 Schema versioning

v1 accepts exactly `"1.0"` via Pydantic field validation (see rule 1 above). There is no pre-validation upgrade hook in v1. If v1.1 is ever introduced with backward-compatible field additions, a normalization step can be inserted at the CLI layer *before* Pydantic validation — at that point the hook becomes a small function that reads the `schema_version` from the raw JSON and rewrites the payload into the current shape. Until there is a v1.1 to migrate *from*, the hook would be YAGNI.

The string-based version field (`"1.0"` not `1` or `1.0` as a float) leaves room for both backward-compatible (1.1, 1.2) and breaking (2.0) successors without the field type itself being a breaking change.

### 6.5 JSON schema export

The Pydantic model at `src/thedose/infrastructure/validation/ingredient_research_packet.py` has a `.model_json_schema()` method that emits a JSON schema. The generated schema is committed to `docs/schemas/ingredient_research_packet.schema.json` so Claude Code can read it directly when producing packets.

A pytest test (`test_schema_export_sync.py`) regenerates the schema from the Pydantic model and compares it to the committed file. If they diverge, the test fails — this enforces "the committed schema file is never stale relative to the model".

No CLI command for schema export; it's a dev-time artifact.

## 7. ImportIngredientResearchUseCase

### 7.1 Signature

```python
class ImportIngredientResearchUseCase:
    def __init__(
        self,
        ingredient_repo: IngredientRepository,
        source_repo: SourceRepository,
    ) -> None: ...

    def execute(self, packet: IngredientResearchPacketDTO) -> ImportReport: ...
```

**Not async.** The old `LookupIngredientUseCase` was async because it fanned out to HTTP clients. The new one reads a dict, does a DB write, returns. No reason for async.

**Input is the application-layer DTO**, not the Pydantic model. The CLI validates raw JSON with Pydantic in the infrastructure layer, then calls `.to_dto()` to convert to a plain dataclass in the application layer. The use case has zero awareness of Pydantic. This preserves the clean-architecture rule that application layer imports only from domain.

The DTO itself (`IngredientResearchPacketDTO` and its sub-types) lives in `src/thedose/application/import_ingredient_research.py` alongside the use case. DTOs use domain enums directly (`Jurisdiction`, `RegulatoryStatus`, `IngredientClass`, `ResearchScope`).

### 7.2 Atomicity

**The whole import is a single unit of work.** Either the packet lands completely or nothing changes. The use case is transaction-oblivious: it calls repo methods, and the caller (CLI via `session_scope`) manages the SQLAlchemy session and commits exactly once on successful return.

**Precondition: no repo may call `session.commit()` internally.** This is a hard requirement, enforced by cleanup scope. Any repo that currently commits eagerly must be fixed before this use case lands.

### 7.3 Identity resolution

```
match_by_cas  = ingredient_repo.find_by_cas(packet.cas_number)  if cas present, else None
match_by_inci = ingredient_repo.find_by_inci_name(packet.inci_name)

if match_by_cas and match_by_inci and match_by_cas.id != match_by_inci.id:
    raise IdentityConflictError(
        f"CAS {packet.cas_number} matches ingredient {match_by_cas.id}, "
        f"but INCI {packet.inci_name} matches different ingredient {match_by_inci.id}. "
        f"Rejecting — resolve the conflict upstream."
    )

existing = match_by_cas or match_by_inci
```

If `existing is None`, create a new `Ingredient` with a fresh UUID. Otherwise, reuse `existing.id` and REPLACE its research payload.

### 7.4 REPLACE semantics

**Overwritten from the packet:**
- `inci_name` (normalized to uppercase via `INCIName` value object)
- `cas_number` (possibly corrected from prior value)
- `common_names`
- `chemical_formula`
- `ingredient_class`
- `regulatory_entries` (whole list — old entries deleted, new entries inserted)
- `safety_thresholds` (same)
- `byproducts` (same)
- `pubmed_pmids`
- `evidence_summary`
- `evidence_quality`
- `known_concerns`
- `known_benefits`
- `last_researched_at` (from packet)
- `imported_at` (set by the use case to `datetime.now(UTC)`)
- `coverage_scope` (from packet)

**Preserved from the existing row:**
- `id`
- `product_ingredients` rows (product↔ingredient links — the use case never touches that table)

### 7.5 Source lifecycle: orphan-but-keep

When a packet is re-imported, the old `Source` rows cited by the previous research payload are **preserved as unreferenced rows** — they are not deleted, not updated, and not deduplicated against URLs from the new packet. New sources are inserted fresh for every import with new UUIDs.

**Honest framing**: this is **historical source retention**, not full audit history. Orphaned rows preserve the URLs that were cited at some point, but they do not reconstruct the full prior packet state (no link back to which import batch they belonged to, no way to reconstruct "the March glycerin packet" from the DB alone). If true history is needed later, Phase 2 can add an `import_batches` table that records each import event with a reference to all sources it wrote — not a v1 concern.

Rationale for this approach over alternatives:

- **Delete-cascade** (delete old sources when replacing): destroys the URL audit trail entirely. Violates the provenance principle.
- **Dedupe-by-URL** (reuse existing source rows for matching URLs, update `date_retrieved`): creates shared mutable state across ingredients, muddles per-ingredient provenance, and makes `date_retrieved` a lie ("when was this URL last verified by *any* import").
- **Orphan-but-keep**: preserves evidence rows as immutable audit records, makes REPLACE trivially atomic, and accepts a small DB growth rate as the cost of honest history.

Orphan accumulation at Phase 1 scale (dozens of ingredients, handfuls of re-research cycles per year) is negligible — low hundreds of rows per year. A Phase 2 `thedose cleanup-orphan-sources` command can always prune later if it becomes a problem.

### 7.6 Error taxonomy

All errors reject the whole import. No partial writes.

| Category | Trigger | Exception | Exit code |
|---|---|---|---|
| Schema validation | Pydantic fails for any reason — shape, types, `schema_version != "1.0"`, integrity rules, CAS checksum, empty INCI, etc. | `ValidationError` | 1 |
| Identity conflict | CAS↔INCI resolve to different existing ingredients | `IdentityConflictError` | 3 |
| DB error during write | SQLAlchemy exception | propagated | nonzero |

**No partial imports, ever.** The CLI catches these, formats them, exits with the right code. The user fixes the packet and retries.

### 7.7 ImportReport return value

```python
@dataclass(frozen=True)
class ImportReport:
    ingredient_id: str
    inci_name: str                             # CLI convenience
    was_new: bool                              # True if created
    replaced: bool                             # True if a previous research payload was overwritten
    new_coverage_scope: list[ResearchScope]
    previous_coverage_scope: list[ResearchScope] | None
    sources_written: int
    regulatory_entries_written: int
    safety_thresholds_written: int
    byproducts_written: int
    last_researched_at: datetime               # from the packet
    previous_last_researched_at: datetime | None
    imported_at: datetime                      # set by the use case
```

`was_new` and `replaced` are both present for clarity (`replaced == not was_new` for a valid import, but explicit is better than derived). These fields are also the primary observability signal for the research workflow: the ratio of new-vs-replaced imports over time is a proxy for "am I still expanding coverage, or am I in maintenance mode?"

### 7.8 Known uncertainty to resolve during implementation

Two items from Section 5 cleanup scope that are confirmed during implementation by reading the existing repo code:

1. **Does `ingredient_repo.save()` correctly REPLACE sub-entities** (regulatory_entries, safety_thresholds, byproducts) when passed an ingredient with a different child list? If yes, `save()` is the atomic unit. If no, the use case needs an explicit delete-then-save pattern or a new `replace_research_payload` repo method.

2. **Do any current repos call `session.commit()` eagerly inside `save()`?** If yes, they must be fixed before this use case can be atomic. This is cleanup scope, not an optional audit.

Both are resolved during implementation by reading `src/thedose/infrastructure/persistence/repositories/*.py` and `src/thedose/infrastructure/persistence/mappers/ingredient_mapper.py`.

## 8. Readiness gate

### 8.1 Rule set

The existing `AssessProductUseCase.check_readiness()` is rewritten to use the new field set. For each ingredient linked to the product:

```
1. Load ingredient from repo
   → missing                                   → BLOCK "ingredient_unknown"
2. Check coverage_scope is non-empty
   → empty                                     → BLOCK "no_research_imported"
3. Check coverage_scope ⊇ required_scope
   → missing any required scope                → BLOCK "coverage_incomplete"
4. Check last_researched_at freshness
   → older than STALE_THRESHOLD                → WARN  "research_stale"
5. Check regulatory_entries non-empty
   → empty                                     → WARN  "no_regulatory_data"  (defensive)
```

Step 3 is entirely new — it's the check that makes `coverage_scope` load-bearing. An ingredient with `coverage_scope = [cosing]` when `required_scope = [cosing, cir]` is **blocking**, not data-poor-but-scorable.

Step 4 is new as a warning. Step 5 is preserved as defensive coding against future schema rule gaps.

### 8.2 Required scope

Default lives in a new module `src/thedose/application/readiness.py`:

```python
from datetime import timedelta
from thedose.domain.ingredients.value_objects import ResearchScope

DEFAULT_REQUIRED_SCOPE: frozenset[ResearchScope] = frozenset({
    ResearchScope.cosing,
    ResearchScope.cir,
})

STALE_THRESHOLD: timedelta = timedelta(days=540)  # 18 months
```

`check_readiness` accepts per-call overrides for both:

```python
def check_readiness(
    self,
    product_id: str,
    required_scope: frozenset[ResearchScope] | None = None,
    stale_threshold: timedelta | None = None,
) -> ReadinessReport:
    scope = required_scope or DEFAULT_REQUIRED_SCOPE
    staleness = stale_threshold or STALE_THRESHOLD
    ...
```

Production callers never pass the overrides; tests use them to exercise specific scenarios without monkey-patching constants. Future `thedose readiness --require cosing,cir,sccs` is a one-line CLI addition away.

### 8.3 Freshness as warning, never blocking

Stale research is a **soft signal**. The warning appears in the readiness report and influences `estimated_outcome`, but it does not prevent assessment. Blocking on staleness would force Jin to re-research everything every 18 months just to keep the system unblocked — the opposite of what the packet model is trying to enable.

The 18-month threshold is a Phase 1 placeholder, tunable as a module constant. A more sophisticated v2 could apply per-scope thresholds (CIR re-reviews on a decadal cycle, SCCS opinions refresh in response to new evidence) but that's future work.

### 8.4 Enforcement in execute()

**`AssessProductUseCase.execute()` must refuse to run when blocking readiness issues exist.** This is non-negotiable — without it, the CLI `assess` command could silently bypass the readiness gate.

Implementation: extract a private `_evaluate_readiness(product, ingredients, required_scope, stale_threshold)` helper. Both `check_readiness()` and `execute()` call it:

```python
def check_readiness(self, product_id, required_scope=None, stale_threshold=None):
    product = self._load_product(product_id)
    ingredients = [self._ingredient_repo.get_by_id(pi.ingredient_id) for pi in product.ingredients]
    return self._evaluate_readiness(
        product, ingredients,
        required_scope or DEFAULT_REQUIRED_SCOPE,
        stale_threshold or STALE_THRESHOLD,
    )

def execute(self, product_id):
    product = self._load_product(product_id)
    ingredients = [...]
    report = self._evaluate_readiness(
        product, ingredients,
        DEFAULT_REQUIRED_SCOPE, STALE_THRESHOLD,
    )
    if not report.ready:
        raise NotReadyError(product_id, report)
    # ... continue with scoring
```

Single source of truth for readiness rules; no double DB walks when the data is already loaded.

`NotReadyError` carries the full `ReadinessReport` so the CLI can display blocking reasons without a second query.

### 8.5 ReadinessReport shape

The existing `ReadinessReport` shape is preserved. The `blocking_reasons` and `warning_reasons` lists get new reason strings (`no_research_imported`, `coverage_incomplete`, `research_stale`) and enriched detail fields so formatters can produce:

```
✗ CETEARYL ALCOHOL (ing-xyz)
    reason: coverage_incomplete
    missing: cir
```

instead of:

```
✗ CETEARYL ALCOHOL: lookup_not_attempted
```

### 8.6 Scoring engine — untouched

The existing `domain/scoring/dimensions.py` freshness dimension reads `regulatory_entries[*].assessment_date`, not `lookup_completed_at`. The rename of `lookup_completed_at` → `last_researched_at` has **zero impact** on the scoring engine. Source-level freshness (weighting `Source.publication_date` and `Source.date_retrieved`) remains a deliberate Phase 2 conversation, not a rename side-effect.

## 9. CLI surface

### 9.1 Commands

Four user-facing commands plus the two meta commands already in the stub:

```
thedose --help
thedose --version
thedose intake-product <file>           # file-based product intake (NEW)
thedose import-research <file>          # ingredient research packet import
thedose readiness <product-id>          # readiness check, exits 0 or 2
thedose assess <product-id>             # enforces readiness, runs scoring
```

**`intake-product`** was not in the original narrow CLI list but is required for the system to reach a coherent end state — without it, there's no way to get products into the DB to be assessed. It uses a packet-based format (separate Pydantic model, `ProductIntakePacketModel`, also committed as a JSON schema) symmetric with `import-research`.

`intake-product` wraps the existing `IntakeProductUseCase`; the command name matches the existing use case name rather than the "import" verb used for research, to avoid confusion between "create a product from packeted INCI" and "import an already-normalized DB snapshot".

### 9.2 Composition root

Lives in `src/thedose/cli/__main__.py`. Each command opens a session via `session_scope()`, wires the relevant repos and use case against the session, executes, and formats the result. The composition root stays thin — formatting helpers live in `cli/output.py`, packet loading helpers may live in `cli/packets.py` if that logic grows.

Sketch of `import-research`:

```python
@cli.command("import-research")
@click.argument("file", type=click.Path(exists=True, path_type=Path, dir_okay=False))
def import_research(file: Path) -> None:
    try:
        raw_json = file.read_text()
        pydantic_model = IngredientResearchPacketModel.model_validate_json(raw_json)
        dto = pydantic_model.to_dto()
    except ValidationError as e:
        _print_validation_errors(file, e)
        sys.exit(1)

    with session_scope() as session:
        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SqlAlchemyIngredientRepository(session),
            source_repo=SqlAlchemySourceRepository(session),
        )
        try:
            report = use_case.execute(dto)
        except IdentityConflictError as e:
            click.echo(f"Identity conflict: {e}", err=True)
            sys.exit(3)
    _print_import_report(report)
```

### 9.3 Session management

A new `session_scope()` context manager lives in `src/thedose/infrastructure/persistence/database.py`:

```python
from contextlib import contextmanager
from collections.abc import Iterator

from sqlalchemy.orm import Session

@contextmanager
def session_scope() -> Iterator[Session]:
    """Open a DB session, commit on clean exit, rollback on exception."""
    session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
```

This enforces Section 7's atomicity requirement: all repo operations inside a command run in one shared transaction that commits exactly once at the end. **Any repo that calls `session.commit()` inside its `save()` method breaks this discipline and must be fixed as part of cleanup scope.**

### 9.4 Error output

The `_print_readiness_report` formatter produces actionable per-ingredient detail:

```
Readiness check for prod-abc-123 — Cerave Moisturizing Cream
  Status: NOT READY (3 blocking, 1 warning)

  Blocking:
    ✗ CETEARYL ALCOHOL (ing-xyz)
        reason: coverage_incomplete
        missing: cir
    ✗ CERAMIDE NP (ing-uvw)
        reason: no_research_imported
    ✗ PHYTOSPHINGOSINE (ing-rst)
        reason: no_research_imported

  Warnings:
    ⚠ GLYCERIN (ing-abc)
        reason: research_stale
        last_researched: 2024-08-15 (20 months ago)

  Estimated outcome: blocked until 3 ingredients are researched.
```

Each entry points Jin at exactly what to research next. `missing: cir` is directly actionable; `lookup_not_attempted` was not.

### 9.5 Exit codes

| Code | Meaning |
|---|---|
| 0 | Success |
| 1 | User-fixable input/validation error |
| 2 | Readiness blocked |
| 3 | Identity conflict (CAS↔INCI mismatch) |
| other | Unhandled exception (bug or DB failure) |

Disciplined exit codes enable Unix composability. `thedose readiness $PROD && thedose assess $PROD` naturally short-circuits on block. Worth documenting in the CLI help text.

## 10. Cleanup scope

### 10.1 Files to delete

| Path | Reason |
|---|---|
| `src/thedose/application/lookup_ingredient.py` | Use case replaced by `ImportIngredientResearchUseCase` |
| `src/thedose/application/ports/data_sources.py` | Query-shaped ports don't fit packet semantics |
| `tests/unit/application/test_lookup_ingredient.py` | 17 tests die with the use case (sunk cost) |
| `src/thedose/infrastructure/external/` (whole dir) | HTTP client scaffold; no HTTP clients |
| `src/thedose/infrastructure/external/__init__.py` | Removed with the directory |
| `src/thedose/agents/` (whole dir) | Agents concept dies; Claude Code is the agent |
| `src/thedose/agents/__init__.py` | Removed with the directory |
| `src/thedose/agents/retrieval/__init__.py` | Removed with the directory |
| `src/thedose/agents/analysis/__init__.py` | Removed with the directory |
| `tests/integration/external/__init__.py` | Dead test area |

After deletion, the `src/thedose/agents/` path ceases to exist entirely.

### 10.2 Files to modify

| File | Changes |
|---|---|
| `src/thedose/domain/ingredients/entities.py` | Rename `lookup_completed_at` → `last_researched_at`; add `imported_at`, `coverage_scope`; redefine `is_stub` |
| `src/thedose/domain/ingredients/value_objects.py` | Add `ResearchScope` enum |
| `src/thedose/application/assess_product.py` | Rewrite `check_readiness` with new rules; extract `_evaluate_readiness` helper; add `NotReadyError`; make `execute()` enforce readiness |
| `src/thedose/application/ports/__init__.py` | Remove any export of `data_sources`; audit for other dead exports |
| `src/thedose/infrastructure/persistence/models/ingredient.py` | Rename column; add `imported_at` and `coverage_scope` columns |
| `src/thedose/infrastructure/persistence/mappers/ingredient_mapper.py` | Update to/from domain mapping for the three field changes |
| `src/thedose/infrastructure/persistence/repositories/*.py` | **Fix any eager `session.commit()` calls inside `save()` methods.** This is required cleanup scope, not an optional audit. |
| `src/thedose/infrastructure/persistence/database.py` | Add `session_scope()` context manager |
| `migrations/versions/6e78159ecbd4_initial_schema.py` | Edit in place: rename column, add two columns in the `ingredients` table |
| `tests/unit/application/test_assess_product.py` | Update for new field names, new reason strings, new enforcement tests |
| `tests/unit/cli/test_cli_smoke.py` | Extend with per-command smoke tests |
| `docs/specs/2026-04-05-phase1-foundation-design.md` | Add SUPERSEDED notice pointing to this spec |
| `docs/superpowers/plans/2026-04-05-phase1-foundation.md` | Add SUPERSEDED notice pointing to this spec |

### 10.3 Files to create

| File | Purpose |
|---|---|
| `src/thedose/application/readiness.py` | `DEFAULT_REQUIRED_SCOPE`, `STALE_THRESHOLD` constants |
| `src/thedose/application/import_ingredient_research.py` | `ImportIngredientResearchUseCase`, `IngredientResearchPacketDTO` and sub-types, `ImportReport`, `IdentityConflictError` |
| `src/thedose/infrastructure/validation/ingredient_research_packet.py` | Pydantic `IngredientResearchPacketModel` with `.to_dto()` method |
| `src/thedose/infrastructure/validation/product_intake_packet.py` | Pydantic `ProductIntakePacketModel` with `.to_dto()` method |
| `src/thedose/cli/output.py` | Print helpers: `_print_import_report`, `_print_readiness_report`, `_print_assessment_summary`, `_print_validation_errors` |
| `src/thedose/cli/packets.py` (optional) | Packet loading helpers, only if loading logic grows |
| `docs/schemas/ingredient_research_packet.schema.json` | Generated JSON schema, committed |
| `docs/schemas/product_intake_packet.schema.json` | Generated JSON schema, committed |
| `tests/unit/application/test_import_ingredient_research.py` | Unit tests for the import use case |
| `tests/unit/application/test_readiness_policy.py` | Unit tests for `_evaluate_readiness` |
| `tests/unit/infrastructure/validation/test_packet_schemas.py` | Pydantic validation + integrity rule tests |
| `tests/unit/infrastructure/validation/test_schema_export_sync.py` | Regenerates schema file and compares to committed copy |
| `tests/unit/cli/test_output_formatters.py` | Golden-string tests for print helpers |
| `tests/integration/test_import_and_assess_flow.py` | End-to-end: intake product, import research, readiness, assess |
| `tests/integration/test_session_atomicity.py` | Failed-import rollback test |
| `tests/fixtures/packets/glycerin_research.json` | Canonical valid research packet |
| `tests/fixtures/packets/partial_coverage_research.json` | Packet with `coverage_scope: ["cosing"]` only |
| `tests/fixtures/packets/invalid_version.json` | `schema_version: "2.0"` for rejection test |
| `tests/fixtures/packets/dangling_source_reference.json` | Broken `source_id` reference |
| `tests/fixtures/packets/test_moisturizer_product.json` | Valid product intake packet |

### 10.4 Migration strategy

The initial migration at `migrations/versions/6e78159ecbd4_initial_schema.py` is edited in place rather than adding a new migration. Precedent: the `assessment_sources` removal from earlier this session (commit `49a5947`) was done the same way. The branch is pre-merge and local-only, so rewriting the initial schema is a contained edit.

Verified the same way: after the edit, run `DATABASE_URL=sqlite:////tmp/smoke.db uv run alembic upgrade head` against a fresh temp DB, inspect the `ingredients` table columns with `sqlite3 .schema ingredients`, then `alembic downgrade base` to verify the downgrade path is clean, and delete the temp file.

### 10.5 Repo eager-commit fix

This is an explicit cleanup scope item, not an implementation footnote. Before the `ImportIngredientResearchUseCase` can be atomic, the implementation step must:

1. Read all files under `src/thedose/infrastructure/persistence/repositories/`.
2. Identify any `session.commit()` calls inside `save()` or equivalent methods.
3. Remove them. Commits happen only via `session_scope()` at the CLI boundary.
4. Verify with `test_session_atomicity.py`: import a packet, artificially raise inside the use case, assert zero rows were written.

If this step reveals that the current repo design depends on eager commits for some reason (e.g., mid-session identity generation), the fix may require a small session discipline refactor. The cleanup scope accommodates this.

### 10.6 Reverted from earlier commits

Of the three foundation-hardening commits landed earlier on 2026-04-08:
- `441eae4` fix: lookup_ingredient — **fully reverted** (file and tests deleted as part of cleanup)
- `055cbf7` feat: CLI entrypoint stub — **preserved** (stub stays, gets filled in)
- `49a5947` refactor: remove dead assessment_sources — **preserved** (unrelated to the pivot)

One of three commits becomes dead code. Acknowledged sunk cost of pivoting mid-branch.

## 11. Test strategy

### 11.1 Unit tests

| Test file | What it covers | Approx count |
|---|---|---|
| `test_packet_schemas.py` | Every integrity rule from §6.3; schema version rejection; CAS/INCI validation; source uniqueness and resolution | ~18 |
| `test_import_ingredient_research.py` | Identity resolution (by CAS, by INCI, dual-match rejection, new creation); REPLACE semantics (fields overwritten, `id` preserved); `ImportReport` shape; error paths | ~15 |
| `test_readiness_policy.py` | Each blocking reason in isolation; each warning reason; ready case; estimated outcome thresholds. **This is the single source of truth for the readiness rule matrix.** | ~12 |
| `test_assess_product.py` (updated) | Focused on **orchestration and enforcement**: `execute()` raises `NotReadyError` on blocking; existing tests adapted for field renames. No duplication of the policy matrix in `test_readiness_policy.py`. | ~8 updated + ~3 new |
| `test_output_formatters.py` | Golden-string tests for each `_print_*` helper | ~8 |

**Deliberate test boundary**: the readiness policy matrix lives in **exactly one place** (`test_readiness_policy.py`). `test_assess_product.py` only verifies that `execute()` and `check_readiness()` both consult the policy helper; it doesn't re-run the matrix itself. This avoids the duplicate-coverage drift Jin flagged.

### 11.2 Integration tests

| Test | Scope |
|---|---|
| `test_import_and_assess_flow.py::test_full_flow` | Intake product → import research for each ingredient → `check_readiness` (ready) → `execute` → verify assessment in DB |
| `test_import_and_assess_flow.py::test_replace_cycle` | Import glycerin v1 → import glycerin v2 with different content → verify old regulatory entries gone, new ones written, `id` preserved, product linkages intact |
| `test_import_and_assess_flow.py::test_blocked_assessment` | Intake a product with partial-coverage ingredient → call `execute` → assert `NotReadyError` with expected blocking reasons |
| `test_session_atomicity.py` | Artificially raise inside the use case mid-write → verify zero partial writes (the test that proves session discipline holds) |

### 11.3 CLI smoke tests

| Test | Scope |
|---|---|
| `test_cli_smoke.py::test_*_help` | Each command invoked with `--help` exits 0 (existing pattern extended) |
| `test_cli_smoke.py::test_end_to_end_cli` | **Real command path on a temp DB**: `CliRunner` invokes `intake-product`, `import-research`, `readiness`, `assess` in sequence against a fresh Alembic-migrated temp SQLite, verifies each exits with the expected code and output contains the expected landmarks. This is the thin end-to-end CLI proof. |
| `test_cli_smoke.py::test_invalid_packet_exits_1` | Run `import-research` against an invalid fixture → exit code 1 |
| `test_cli_smoke.py::test_blocked_product_exits_2` | Run `assess` against a not-ready product → exit code 2 |

### 11.4 Fixture packets

Five fixtures, listed in §10.3. Stale timestamps are fabricated in-memory during tests rather than maintained as a separate fixture file.

### 11.5 Test count projection

```
-  Delete:  17 tests   (test_lookup_ingredient.py)
~  Modify:  ~6 tests   (test_assess_product.py — field renames)
+  Add:    ~15 tests   (packet schema)
+  Add:    ~15 tests   (import use case)
+  Add:    ~12 tests   (readiness policy)
+  Add:     ~3 tests   (assess_product enforcement)
+  Add:     ~8 tests   (output formatters)
+  Add:     ~4 tests   (integration)
+  Add:     ~4 tests   (CLI smoke)
+  Add:      1 test    (schema export sync)
   ────────
   Net: ~+49 tests
   Total: 197 → ~246
```

The new tests cover the new system's real risks: schema validation (product contract), identity resolution (data corruption), REPLACE atomicity (data loss), readiness enforcement (integrity rule), session discipline (partial writes).

## 12. Open questions resolved during design

All design decisions were reached through direct conversation with Jin on 2026-04-08 and 2026-04-09. The resolved questions:

1. **Operating model**: A-narrow — Claude Code as permanent research loop, packet as durable contract, narrow CLI.
2. **Re-import semantics**: REPLACE (full snapshot, atomic, stable id, preserved product linkages). MERGE and VERSION rejected.
3. **coverage_scope**: new field distinct from `regulatory_entries`; declares *what was researched* vs *what was found*.
4. **Identity resolution**: CAS preferred, INCI fallback. Dual-match where CAS and INCI point to different ingredients → reject.
5. **Schema version**: exact match on `"1.0"` in v1, with a no-op upgrade hook for extension.
6. **`ResearchScope` enum**: new enum distinct from `Jurisdiction` (because `pubmed` is not a jurisdiction).
7. **Source lifecycle**: orphan-but-keep, framed honestly as retention not audit.
8. **Pydantic boundary**: stays in infrastructure; application layer uses plain DTOs.
9. **Transaction discipline**: single shared session; repos must not eagerly commit; fix is cleanup scope, not optional.
10. **Identity fields on re-import**: new packet wins for `ingredient_class`, `common_names`, `chemical_formula`, `inci_name`, `cas_number`.
11. **Error policy**: reject wholesale, always. No partial imports.
12. **`ImportReport`**: includes `replaced: bool` explicitly; `inci_name` as CLI convenience.
13. **Readiness enforcement**: must be in `execute()`, not just `check_readiness()`.
14. **Default required_scope**: `{cosing, cir}` for v1.
15. **`check_readiness` overrides**: per-call `required_scope` and `stale_threshold` parameters for testability.
16. **Freshness**: warning-only, 18-month default threshold.
17. **`no_regulatory_data` warning**: preserved as defensive coding.
18. **Scoring engine**: untouched; freshness dimension already reads `regulatory_entries[*].assessment_date`.
19. **`intake-product`** added as a fourth CLI command (file-based, symmetric with `import-research`).
20. **No `export-schema` CLI command**: committed static JSON schema file + test-enforced sync.
21. **`session_scope()` context manager**: at `infrastructure/persistence/database.py`, the CLI boundary for transactions.
22. **Exit codes**: 0 success / 1 validation / 2 not-ready / 3 identity conflict.
23. **`cli/output.py`**: separate module for formatters; `__main__.py` stays thin.
24. **Cleanup scope**: includes agent package deletion, `external/` removal, `ports/__init__.py` audit, and SUPERSEDED notices on old spec/plan.
