# Phase 1 Design: TheDose Foundation

> **SUPERSEDED IN PART (2026-04-09).** The sections of this document covering external data source clients (CosIng, CIR, PubMed) and the agent orchestration layer (ingredient lookup agent, product intake agent, assessment agent) are superseded by [`docs/specs/2026-04-09-packet-based-research-pipeline-design.md`](2026-04-09-packet-based-research-pipeline-design.md). The packet-based design replaces all runtime HTTP lookups with an import workflow where Claude Code produces validated research packets and TheDose imports, validates, and scores them. Sections of this document covering domain entities, value objects, scoring engine, persistence schema, and application use cases for `assess_product` / `intake_product` remain current.

## Overview

TheDose is a science-based consumer product safety platform that rates products by dose-contextualized safety. Phase 1 builds the foundational data layer, scoring engine, and first agent pipelines.

**Phase 1 scope:** Database schema, domain entities, scoring engine, three external data source clients (CosIng, CIR, PubMed), ingredient lookup agent, product intake agent, assessment agent, CLI entry points, tests.

**Out of scope:** Astro site, newsletter, REST API, monitoring agents, admin UI, premium features. All Phase 2+.

---

## Tech Stack

- **Python 3.12+**, managed with **uv**
- **SQLAlchemy 2.0** (ORM, async-ready) + **Alembic** (migrations)
- **Pydantic v2** (validation of external data at ingestion boundary)
- **httpx** (async HTTP client for external API calls)
- **pytest** (testing framework)
- **SQLite** (initial database, migrates to Postgres via connection string change)

---

## Architecture: Clean Architecture with Domain Isolation

Three-layer separation, enforced by import rules:

### Domain Layer (`domain/`)
Pure Python. Zero framework imports. Contains:
- **Entities** — Business objects (Ingredient, Product, Brand, Source, SafetyAssessment, Content)
- **Value objects** — Self-validating types (CASNumber, INCIName, ConcentrationRange, ProductType, Jurisdiction)
- **Scoring engine** — The algorithm that produces safety assessments
- **Business rules** — Ingredient safety rules, product assessment rules

**Import rule:** `domain/` may not import from `application/`, `infrastructure/`, or `agents/`.

### Application Layer (`application/`)
Use cases that orchestrate domain logic. Contains:
- **Use cases** — `assess_product`, `lookup_ingredient`, `intake_product`, `audit_brand`, `check_affiliate_integrity`
- **Ports** — Abstract interfaces (repositories, data sources, services) that define what the system needs without specifying how

**Import rule:** `application/` may import from `domain/` only. Infrastructure is injected via ports.

### Infrastructure Layer (`infrastructure/`)
Concrete implementations. Contains:
- **Persistence** — SQLAlchemy ORM models, repository implementations, database connection management
- **External clients** — CosIng, CIR, PubMed API clients
- **Validation** — Pydantic schemas for external data ingestion
- **Mappers** — Domain entity <-> ORM model conversion

**Import rule:** `infrastructure/` may import from `domain/` and `application/`.

### Agents Layer (`agents/`)
Pipeline orchestration. Composes application use cases into automated workflows.

**Import rule:** `agents/` may import from `application/` (and transitively, `domain/`). Never directly from `infrastructure/` — uses injected ports.

---

## Data Model: Six Core Entities

### Entity 1: Ingredient

The most valuable long-term asset.

**Domain entity fields:**
- `id` — internal UUID
- `cas_number` — CASNumber value object (validated format)
- `inci_name` — INCIName value object (normalized)
- `common_names` — list of common names
- `chemical_formula` — optional
- `ingredient_class` — functional category (preservative, surfactant, emollient, humectant, UV filter, fragrance, colorant, active, etc.)
- `lookup_completed_at` — timestamp, null if ingredient is a stub (created by product intake but never researched). Non-null means the ingredient lookup agent has run, regardless of how much data it found. This drives the assessment readiness gate.

**Regulatory data** (separate entity: `RegulatoryEntry`):
Per jurisdiction (CosIng, CIR, SCCS, FDA, Prop 65):
- `jurisdiction` — Jurisdiction value object
- `status` — approved / restricted / banned / not_assessed
- `max_concentration` — if restricted
- `conditions` — conditions on use
- `assessment_date`
- `source` — reference to Source entity

**Safety thresholds** (separate entity: `SafetyThreshold`):
Per product type (leave_on, rinse_off, lip, eye, baby, spray_inhalation):
- `product_type` — ProductType value object
- `safe_concentration` — maximum safe use level
- `threshold_source` — which authority
- `threshold_date`

**Byproduct data** (separate entity: `Byproduct`):
- `byproduct_name`, `byproduct_cas`
- `formation_process` (e.g., "ethoxylation")
- `typical_contamination_level`
- `safety_threshold`
- `detectable_on_label` — boolean (almost always false)

**Research data:**
- `pubmed_citation_pmids` — list
- `evidence_summary` — human-reviewed summary
- `evidence_quality` — extensive / moderate / limited / none
- `known_concerns` — list, each with dose context
- `known_benefits` — list

**EWG comparison:**
- `ewg_score`, `ewg_score_date`, `ewg_data_gaps`

### Entity 2: Product

- `id` — UUID
- `brand_id` — reference to Brand
- `product_name`, `upc_barcode`
- `category` — normalized top-level category (skincare / supplement / baby / cleaning). Required for category rankings.
- `subcategory` — normalized subcategory (moisturizer / sunscreen / serum / cleanser / etc.). Required for comparison queries.
- `product_type` — ProductType (leave_on / rinse_off / lip / eye / body_spray / baby). Determines which safety thresholds apply.
- `format` — optional, normalized product form (cream / gel / serum / spray / balm / foam / toner_pad / oil / lotion). Enables finer comparison within subcategories.
- `price`, `size`, `price_per_oz`
- `purchase_urls` — list with affiliate info

**Comparison key:** A product's comparison identity is `(category, subcategory, product_type)`. "Safer alternatives" = products with same comparison key and higher tier or confidence. Future: add `format` and price band to the comparison key. This is formalized as a `ProductComparisonKey` value object.

**Structured INCI list** (association entity: `ProductIngredient`):
- `ingredient_id` — reference to Ingredient
- `inci_position` — order on label
- `estimated_concentration_min` — percentage
- `estimated_concentration_max` — percentage
- `concentration_estimation_method` — brand_disclosure / regulatory_max / inci_position / one_percent_rule
- `exceeds_threshold` — boolean
- `threshold_applied` — which threshold was used

**Formulation tracking:**
- `inci_source_url`, `inci_verified_date`
- `formulation_version` — increments on reformulation, old versions archived

**Brand claims:**
- `brand_claims` — list (e.g., "paraben-free", "EWG Verified", "clean")
- Each with: `verified` boolean, `discrepancy_note` if analysis contradicts claim

### Entity 3: Brand

- `id`, `brand_name`
- `parent_company` — many "indie clean" brands owned by conglomerates
- `transparency_score` — disclosure level
- `ewg_partnership` — boolean (conflict of interest tracking)
- `fda_caers_event_count`
- `affiliate_programs` — list with commission_rate, cookie_duration, link_template

### Entity 4: Source

Normalized citation table. Every claim traces here.
- `id`
- `source_type` — cir_report / sccs_opinion / pubmed_study / prop65_listing / cosing_entry / fda_caers / ewg_page / brand_website / retailer_page / lab_report
- `title`, `url`
- `publication_date`
- `last_verified_date`
- `authority_level` — regulatory / peer_reviewed / industry / brand_self_reported

### Entity 5: SafetyAssessment (versioned)

**Core:**
- `id`
- `product_id`
- `assessment_date`
- `algorithm_version` — which version of the scoring methodology
- `composite_tier` — VERIFIED_SAFE / GENERALLY_SAFE / INSUFFICIENT_DATA / CONCERNS_IDENTIFIED
- `confidence_level` — high / moderate / low
- `status` — draft / approved / published / archived

**Trust metadata (first-class, not derived ad hoc):**
These fields power trust surfaces on product pages, category rankings, and comparison tables. The scoring engine computes them and stores them explicitly.
- `data_coverage_percent` — fraction (0-100) of ingredient weight with adequate evidence (extensive/moderate)
- `jurisdictions_checked` — number of jurisdictions with data for this product's ingredients (0-5)
- `jurisdictions_total` — constant: 5 (stored for forward compatibility if new jurisdictions added)
- `source_count` — total unique Source records informing this assessment
- `authoritative_source_count` — count of sources with authority_level = regulatory or peer_reviewed
- `freshness_status` — overall evidence freshness: current / aging / stale (worst-case across ingredients)
- `assessment_scope_note` — optional disclaimer, e.g. "Based on 2/5 jurisdictions (CosIng, CIR). SCCS, FDA, Prop 65 data not yet available."

**Flags and explanations (structured for reuse across UIs):**
- `ingredient_flags` — list, each with: ingredient_id, flag_type, explanation. Powers per-ingredient detail views.
- `product_flags` — list of product-level flags (e.g., preservation issues, overall data gaps). Separate from ingredient-level flags for cleaner UI composition.
- `preservation_assessment` — evaluation of the product's preservative system. Rates whether preservation is adequate/inadequate/unknown. TheDose does NOT penalize products for containing preservatives (unlike EWG). Inadequate preservation is a safety concern; effective preservation is a positive.

**Editorial:**
- `editorial_notes` — Jin's human-authored notes
- `source_ids` — list of all Source record IDs that informed this assessment (collected from ingredient regulatory entries, thresholds, and citations)

### Entity 6: Content

- `id`
- `content_type` — ingredient_deep_dive / product_roundup / brand_audit / methodology / glossary
- `title`, `slug`
- `publish_date`, `last_updated`
- `referenced_ingredients`, `referenced_products`, `referenced_brands` — lists of IDs
- `data_freshness_status` — current / stale_data_detected / needs_review
- `affiliate_links_present` — boolean
- `ftc_disclosure_included` — boolean

---

## Persistence Design

### Mixins

**TimestampMixin** (applied to all ORM models):
- `created_at`, `updated_at`

**VersionMixin** (applied to models that need optimistic locking):
- `version` — integer, auto-incremented on update. This is ORM-level concurrency control, distinct from business versioning (e.g., `formulation_version` on Product, or versioned SafetyAssessment records).

### Provenance Model

Provenance is NOT a mixin. Composite entities (Ingredient, Product) are assembled from multiple sources — a single `source_url` is meaningless.

**Provenance strategy:**
- **Leaf-level records** (RegulatoryEntry, SafetyThreshold, Byproduct, research citations) each link to a Source entity via foreign key. This is where provenance lives.
- **Composite entities** (Ingredient, Product) derive their provenance from their child records. "What sources support this ingredient?" = the union of Sources linked to its RegulatoryEntries, SafetyThresholds, Byproducts, and research citations.
- **SafetyAssessment** links to the Source records that informed it (via a join table `assessment_sources`).
- **Content** links to referenced ingredients/products/brands, which transitively link to sources.

Every Source record carries: `source_url`, `publication_date`, `last_verified_date`, `authority_level`, `retrieval_method` (manual / automated_agent / api), `date_retrieved`.

### Key table relationships

- `ingredient_regulatory_entries` — composite key: `(ingredient_id, jurisdiction)`
- `ingredient_safety_thresholds` — composite key: `(ingredient_id, product_type)`
- `ingredient_byproducts` — foreign key to ingredient
- `product_ingredients` — association table with extra fields (position, concentration, threshold comparison)
- `safety_assessments` — foreign key to product, versioned (multiple assessments per product over time)
- `assessment_ingredient_flags` — foreign key to assessment and ingredient
- `assessment_sources` — join table linking SafetyAssessment to the Source records that informed it

### SQLite/Postgres Portability Constraints

To ensure the SQLite → Postgres migration is a connection string change (not a schema rewrite), the following constraints apply to all ORM models:

- **Enums:** Use string enums (stored as VARCHAR), not native database enum types. SQLAlchemy `Enum(value, native_enum=False)`.
- **JSON columns:** Use SQLAlchemy's dialect-agnostic `JSON` type. Works on both SQLite (stored as TEXT) and Postgres (native JSONB).
- **Arrays:** Do NOT use Postgres `ARRAY` type. Store lists as JSON columns or use association tables.
- **UUIDs:** Store as `String(36)` for SQLite compatibility. Postgres migration can optionally switch to native UUID.
- **Timestamps:** Use SQLAlchemy `DateTime(timezone=True)`. Store as UTC always.
- **Text search:** No full-text search features in Phase 1. When needed (Phase 2+), add Postgres-specific search behind a port interface.
- **Alembic migrations:** Test migrations against SQLite in CI. When Postgres is adopted, maintain dialect-aware migration branches if needed.

### Domain <-> ORM Mapping

Domain entities and SQLAlchemy models are separate classes. `infrastructure/persistence/mappers/` contains explicit conversion functions:
- `to_domain(orm_model) -> domain_entity`
- `to_orm(domain_entity) -> orm_model`

This prevents SQLAlchemy from leaking into the domain layer.

---

## Scoring Algorithm

### Input
Product entity with:
- Linked ingredients (each with populated regulatory data, safety thresholds, research data)
- Concentration estimates per ingredient
- Product type (determines which thresholds apply)

### Per-Ingredient Assessment (5 Dimensions)

**1. Data Sufficiency**
- extensive (50+ citations, multiple regulatory assessments) → score: 1.0
- moderate (10-50 citations, at least one regulatory assessment) → score: 0.7
- limited (1-10 citations, no regulatory assessment) → score: 0.3
- none → score: 0.0, flag: `no_data`

**2. Dose Safety (Margin of Safety)**
- Compare estimated concentration to safety threshold for this product type
- **Uses the upper bound** (`estimated_concentration_max`) for the margin calculation. Conservative: if worst-case concentration is still safe, the product is safe. If worst case is concerning, flag it.
- margin = threshold / estimated_concentration_max
- \>10x below → safe
- 2-10x below → safely_below
- <2x below → caution
- at/above threshold → concern, flag: `exceeds_threshold`
- no threshold available → unassessable, flag: `no_threshold`
- **Range width affects confidence:** If `estimated_concentration_max / estimated_concentration_min > 5`, flag: `wide_concentration_range` (contributes to lower assessment confidence)

**3. Regulatory Consensus**
- Evaluates across all jurisdictions **with available data**. Phase 1 populates CosIng and CIR only; SCCS, FDA, and Prop 65 clients are Phase 2.
- The dimension tracks `jurisdictions_checked` vs `jurisdictions_total` (5). Conclusions are scoped to available data:
- All checked jurisdictions: approved, AND ≥3 jurisdictions checked → consensus_safe
- All checked jurisdictions: approved, BUT <3 jurisdictions checked → partial_consensus, flag: `limited_jurisdiction_coverage`
- Mixed (some approved, some restricted) → flag: `regulatory_discrepancy`
- Any jurisdiction: banned → flag: `banned_somewhere`
- No jurisdiction has assessed → unassessed
- **Phase 1 implication:** With only 2 jurisdiction sources, no ingredient can achieve `consensus_safe`. This is intentional — it keeps confidence honest until more data sources are connected.

**4. Byproduct Risk**
- No known byproducts → clear
- Known byproducts with established safety thresholds → monitored
- Known byproducts without safety data → flag: `byproduct_risk`
- Ingredient produced via process known for contamination (e.g., ethoxylation → 1,4-dioxane) → flag: `contamination_process`

**5. Evidence Recency**
- Most recent authoritative assessment <5 years → current
- 5-10 years → aging, flag: `aging_data`
- \>10 years → stale, flag: `stale_data`
- No assessment → flag: `no_assessment`

### Product-Level Synthesis

**Tier assignment (worst-case driven):**
- **CONCERNS_IDENTIFIED** — Any ingredient flagged `exceeds_threshold` OR `banned_somewhere` OR multiple `byproduct_risk` flags
- **INSUFFICIENT_DATA** — >30% of ingredients by estimated weight have `no_data` OR `no_threshold`, AND no concerns identified
- **GENERALLY_SAFE** — All ingredients have at least moderate data, all within thresholds, but minor flags (aging_data, single byproduct_risk, regulatory_discrepancy)
- **VERIFIED_SAFE** — All ingredients well-studied (extensive/moderate), all safely below thresholds (margin >10x), no byproduct flags, data current, no regulatory discrepancies, AND no `limited_jurisdiction_coverage` flags (requires ≥3 jurisdictions checked per ingredient). **Phase 1 implication:** With only 2 jurisdiction sources, VERIFIED_SAFE is unreachable. The highest achievable tier in Phase 1 is GENERALLY_SAFE. This is intentional — "verified" means verified across sufficient jurisdictions.

**Confidence level:**
- **high** — >80% of ingredients (by estimated weight) have extensive/moderate data, concentration estimates from brand disclosure or regulatory max
- **moderate** — 50-80% of ingredients have adequate data, or concentration estimates primarily from INCI position heuristics
- **low** — <50% of ingredients have adequate data, or significant concentration uncertainty

### Trust Metadata Assembly

The scoring engine computes trust metadata as a side effect of dimension evaluation and persists it on the assessment. The engine MUST NOT discard intermediate values:

- `data_coverage_percent` — computed from weight of ingredients with adequate evidence / total weight
- `jurisdictions_checked` — max jurisdiction count across all ingredients' regulatory entries
- `source_count` — count of unique Source IDs collected from all ingredient regulatory entries, thresholds, byproducts, and citations
- `authoritative_source_count` — subset where authority_level = regulatory or peer_reviewed
- `freshness_status` — worst-case across all ingredient evidence recency results (current/aging/stale)
- `assessment_scope_note` — auto-generated: "Based on {N}/{total} jurisdictions ({names}). {missing} data not yet available."

### Source Aggregation

When producing an assessment, the engine collects all Source IDs that informed it:
- From each ingredient's regulatory_entries → source_id
- From each ingredient's safety_thresholds → source_id
- From each ingredient's byproducts → source_id
- Deduplicated into `source_ids` on the assessment

This enables "X sources, Y authoritative" trust surfaces and full audit trails.

### Algorithm Versioning
- Version string format: `MAJOR.MINOR` (e.g., "1.0")
- MAJOR increments when tier assignment logic changes
- MINOR increments when dimension scoring adjustments are made
- Every SafetyAssessment records the algorithm version that produced it

---

## Concentration Estimation

### The Problem
INCI lists are ordered by concentration (highest first in EU/US), but exact percentages aren't disclosed. Estimation is required for dose safety scoring.

### Four-Method Approach (in priority order)

**Method 1: Brand Disclosure**
- Some brands publish exact concentrations (e.g., "10% niacinamide")
- Highest confidence. Use when available.
- `concentration_estimation_method = "brand_disclosure"`

**Method 2: Regulatory Maximum**
- If an ingredient has a legal maximum concentration for this product type, that's an upper bound.
- Example: Salicylic acid max 2% in leave-on products (EU).
- `concentration_estimation_method = "regulatory_max"`

**Method 3: INCI Position + Ingredient Class Heuristics**
- Industry norms by functional category and position.
- Preservatives (typically 0.1-2%), surfactants (5-30%), emollients (3-20%), humectants (2-10%), UV filters (2-10%), fragrances (0.1-2%), colorants (0.01-1%), actives (varies widely).
- Position in INCI list narrows the range within category norms.
- `concentration_estimation_method = "inci_position"`

**Method 4: The 1% Rule**
- In EU/US, ingredients at or below 1% can be listed in any order.
- Identify the "1% line" by spotting known low-concentration ingredients (preservatives, fragrances) that mark the transition.
- Ingredients after this line get a 0-1% estimate.
- `concentration_estimation_method = "one_percent_rule"`

### Confidence Propagation
Each method has an inherent confidence:
- Brand disclosure → high
- Regulatory max → moderate (it's an upper bound, not actual)
- INCI position → low
- 1% rule → low

This feeds into the assessment confidence level. A product where most ingredients are estimated via INCI position gets lower confidence than one with brand-disclosed concentrations.

---

## Phase 1 Agent Pipelines

### Integrity Principle
Automate research, never automate judgment. Agents propose; Jin approves.

### Agent Base Class
All agents inherit from `BaseAgent` which provides:
- Structured logging (every action logged with timestamp)
- Retry with exponential backoff for external API calls
- Rate limiting per external source
- Source record creation: when ingesting data from an external source, agents auto-create a Source record with `retrieval_method=automated_agent`, `date_retrieved=now()`, and the source URL. This Source record is then linked to the leaf-level records (RegulatoryEntry, SafetyThreshold, etc.) that were populated from it.
- Error handling: if source unreachable, flag as `no_data`, never infer

### Ingredient Lookup Agent (Layer 1 — Fully Automated)

**Input:** CAS number or INCI name
**Process:**
1. Normalize input (CAS format validation, INCI name normalization)
2. Query CosIng, CIR, PubMed in parallel via httpx async
3. Validate each response through source-specific Pydantic schemas
4. Map validated data to domain entities
5. Store via repository ports with full provenance
6. Flag any data gaps

**Output:** Research dossier — structured ingredient record with all populated fields and data gap flags.

**CosIng Client:**
- Source: EU Cosmetic Ingredients database
- Data: regulatory status, restrictions, conditions of use
- Access: REST API / structured data download
- Rate limit: respectful (1 req/sec)

**CIR Client:**
- Source: Cosmetic Ingredient Review
- Data: safety assessments, concentration of use data, toxicological summaries
- Access: web scraping (no public API) — requires careful parsing
- Rate limit: conservative (0.5 req/sec)

**PubMed Client:**
- Source: NCBI PubMed / PubMed Central
- Data: research citations, abstracts, publication dates
- Access: E-utilities API (free, requires API key for higher rate limits)
- Rate limit: 3 req/sec without API key, 10 req/sec with

### Product Intake Agent (Layer 1 — Fully Automated)

**Input:** Manual INCI list string + product metadata (name, brand, product type, category). Phase 1 does NOT include retailer/brand URL scraping — INCI lists are entered manually or pasted. URL-based extraction is Phase 2.
**Process:**
1. Parse INCI list into ordered ingredients (split on commas, normalize names)
2. For each ingredient: match to existing ingredient records by INCI name/CAS, or create stub flagged for lookup
3. Estimate concentrations using the 4-method approach
4. Compare estimated concentrations to safety thresholds for this product type
5. Return a readiness report: which ingredients are fully populated vs. stubs needing lookup

**Output:** Structured product record with linked ingredients, concentration estimates, threshold comparisons, and a list of ingredients requiring data via the ingredient lookup agent.

### Assessment Agent (Layer 2 — Automated, Mandatory Review)

**Input:** Product ID

**Structured ReadinessReport:** Before scoring, the agent produces a detailed readiness report that distinguishes operational blockers from scientific insufficiency:

```
ReadinessReport:
  ready: bool                              # Can we score right now?
  blocking_reasons: list[BlockingReason]    # Stubs that prevent scoring entirely
    - ingredient_id, ingredient_name, reason: "lookup_not_attempted"
  warning_reasons: list[WarningReason]      # Data gaps that scoring will handle as flags
    - ingredient_id, ingredient_name, reason: "no_regulatory_data" | "no_threshold" | "limited_evidence"
  estimated_outcome: str | None             # If scored now, likely tier (e.g., "likely INSUFFICIENT_DATA")
  message: str                              # Human-readable summary
```

**Readiness rules:**
1. Query all ProductIngredient records for the product
2. For each linked ingredient, check: has the ingredient lookup agent been run? (tracked via `lookup_completed_at` on the Ingredient entity)
3. **Blockers** (prevent scoring): Any ingredient where `lookup_completed_at` is null (stub — lookup never attempted)
4. **Warnings** (scoring proceeds, but flags will fire): Ingredients where lookup ran but returned limited/no data, no thresholds available, or no regulatory entries. These flow through scoring normally and may produce INSUFFICIENT_DATA.
5. If blockers exist → agent refuses to score, returns report with blocking_reasons and CLI guidance
6. If only warnings exist → agent scores, but surfaces warnings so Jin knows to expect data gaps

**Process (when ready):**
1. Run scoring engine (5 dimensions per ingredient, product-level synthesis)
2. Generate per-ingredient flag explanations
3. Draft assessment text
4. Set assessment status to `draft`

**Output:** Draft SafetyAssessment. NOT published until Jin reviews and sets status to `approved`.

---

## Repository Contracts for Future Discovery

Phase 1 does not implement rankings or recommendations, but the repository interfaces must support the queries they'll need. This prevents ad hoc query sprawl later.

**ProductRepository additional contracts:**
- `list_by_category(category, subcategory?, product_type?) -> list[Product]` — Base query for category pages
- `list_comparable(comparison_key: ProductComparisonKey) -> list[Product]` — Products matching a comparison key. Foundation for "safer alternatives."
- `count_by_category(category) -> int` — For category overview pages

**AssessmentRepository additional contracts:**
- `get_latest_approved_for_product(product_id) -> SafetyAssessment | None` — Latest assessment with status=approved. The default query for product pages.
- `list_latest_approved_by_category(category, subcategory?, limit?) -> list[SafetyAssessment]` — Powers category rankings. Returns one assessment per product, most recent approved, filterable by category.

**ProductComparisonKey value object:**
```
ProductComparisonKey:
  category: str
  subcategory: str | None
  product_type: ProductType
```

A product's comparison identity. "Safer alternatives" = products with same key but higher tier or confidence. Future extensions: add `format`, price band, intended use area.

**Application use cases (Phase 1 stubs, Phase 2+ implementation):**
- `list_comparable_products(product_id) -> list[Product]` — Stub in Phase 1
- `list_products_by_category(category, filters) -> list[Product]` — Stub in Phase 1
- `find_safer_alternatives(product_id) -> list[Product]` — Stub in Phase 1

These use cases exist as interface definitions now. Implementation deferred to Phase 2 but contracts are locked.

---

## Composition Root

Dependency injection wiring lives in `cli/__main__.py`. This is where concrete implementations are created and injected into use cases and agents:

```
CLI entry point
  → creates SQLAlchemy engine + session factory
  → creates concrete repositories (SQLAlchemyIngredientRepo, etc.)
  → creates concrete data source clients (CosIngClient, CIRClient, PubMedClient)
  → injects these into use cases (LookupIngredient, IntakeProduct, AssessProduct)
  → injects use cases into agents (IngredientAgent, ProductAgent, AssessmentAgent)
```

No global singletons. No service locator. Explicit construction at the top, used everywhere below.

---

## CLI Entry Points

```
thedose ingest ingredient <cas_or_name>     # Run ingredient lookup agent
thedose ingest product --inci "water, ..." --name "..." --brand "..." --type leave_on
                                            # Run product intake agent (manual INCI input)
thedose assess <product_id>                 # Run assessment agent (checks readiness first)
thedose readiness <product_id>              # Show which ingredients need data before assessment
thedose approve <assessment_id>             # Jin approves a draft assessment
thedose status <product_id>                 # Show current assessment status
```

---

## Architectural Boundary: Scientific Scoring vs Community Signals

**If TheDose ever adds user reviews, tolerability feedback, or repurchase signals, they MUST live in a separate bounded context.** This is a design constraint, not a Phase 2 decision.

**Rules:**
- No review/rating fields on SafetyAssessment
- No popularity or community data inputs to the scoring algorithm
- No user-generated data affects composite_tier or confidence_level
- Community signals (if added) get their own entity, namespace (`domain/community/`), and repository
- Product pages may display both scientific assessment and community feedback, but they are clearly separated in the UI and always sourced from different domain objects

**Reason:** TheDose's credibility depends on the scoring being purely evidence-based. If user reviews ever leak into safety tiers, the entire value proposition collapses. This boundary is as important as the domain isolation import rules.

---

## Testing Strategy

### Unit Tests (`tests/unit/`)
- **Domain scoring engine** — Test each dimension, tier synthesis, confidence calculation. Pure functions, no DB.
- **Value objects** — CASNumber validation, ConcentrationRange invariants, ProductType behavior.
- **Business rules** — Ingredient safety rules, product assessment rules.
- **Use cases** — With mock repositories injected via ports.

### Integration Tests (`tests/integration/`)
- **Persistence** — Repository implementations against real SQLite. CRUD operations, relationship navigation.
- **External clients** — Against recorded fixtures (VCR-style). Not live API calls in CI.
- **Agent pipelines** — End-to-end with test database and recorded API responses.

### Fixtures (`tests/fixtures/`)
- Sample ingredients with known safety profiles (for scoring validation)
- Sample INCI lists (for parsing validation)
- Recorded API responses from CosIng, CIR, PubMed

---

## Project Structure

```
thedose/
├── pyproject.toml
├── CLAUDE.md
├── .env.example
├── .gitignore
│
├── src/
│   └── thedose/
│       ├── __init__.py
│       ├── domain/
│       │   ├── __init__.py
│       │   ├── ingredients/
│       │   │   ├── __init__.py
│       │   │   ├── entities.py
│       │   │   ├── value_objects.py
│       │   │   └── rules.py
│       │   ├── products/
│       │   │   ├── __init__.py
│       │   │   ├── entities.py
│       │   │   ├── value_objects.py
│       │   │   └── rules.py
│       │   ├── scoring/
│       │   │   ├── __init__.py
│       │   │   ├── engine.py
│       │   │   ├── dimensions.py
│       │   │   ├── tiers.py
│       │   │   └── confidence.py
│       │   ├── brands/
│       │   │   ├── __init__.py
│       │   │   └── entities.py
│       │   ├── sources/
│       │   │   ├── __init__.py
│       │   │   └── entities.py
│       │   ├── assessments/
│       │   │   ├── __init__.py
│       │   │   └── entities.py
│       │   └── content/
│       │       ├── __init__.py
│       │       └── entities.py
│       │
│       ├── application/
│       │   ├── __init__.py
│       │   ├── assess_product.py
│       │   ├── lookup_ingredient.py
│       │   ├── intake_product.py
│       │   ├── audit_brand.py
│       │   ├── check_affiliate_integrity.py
│       │   └── ports/
│       │       ├── __init__.py
│       │       ├── repositories.py
│       │       ├── data_sources.py
│       │       └── services.py
│       │
│       ├── infrastructure/
│       │   ├── __init__.py
│       │   ├── persistence/
│       │   │   ├── __init__.py
│       │   │   ├── database.py
│       │   │   ├── models/
│       │   │   │   ├── __init__.py
│       │   │   │   ├── base.py
│       │   │   │   ├── ingredient.py
│       │   │   │   ├── product.py
│       │   │   │   ├── brand.py
│       │   │   │   ├── source.py
│       │   │   │   ├── assessment.py
│       │   │   │   └── content.py
│       │   │   ├── repositories/
│       │   │   │   ├── __init__.py
│       │   │   │   ├── ingredient_repo.py
│       │   │   │   ├── product_repo.py
│       │   │   │   ├── brand_repo.py
│       │   │   │   ├── source_repo.py
│       │   │   │   ├── assessment_repo.py
│       │   │   │   └── content_repo.py
│       │   │   └── mappers/
│       │   │       ├── __init__.py
│       │   │       ├── ingredient_mapper.py
│       │   │       └── product_mapper.py
│       │   ├── external/
│       │   │   ├── __init__.py
│       │   │   ├── cosing_client.py
│       │   │   ├── cir_client.py
│       │   │   └── pubmed_client.py
│       │   └── validation/
│       │       ├── __init__.py
│       │       ├── cosing_schemas.py
│       │       ├── cir_schemas.py
│       │       └── pubmed_schemas.py
│       │
│       ├── agents/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── retrieval/
│       │   │   ├── __init__.py
│       │   │   ├── ingredient_agent.py
│       │   │   └── product_agent.py
│       │   ├── analysis/
│       │   │   ├── __init__.py
│       │   │   └── assessment_agent.py
│       │   └── scheduler.py
│       │
│       └── cli/
│           ├── __init__.py
│           └── __main__.py
│
├── migrations/
│   ├── alembic.ini
│   ├── env.py
│   └── versions/
│
├── tests/
│   ├── __init__.py
│   ├── unit/
│   │   ├── __init__.py
│   │   ├── domain/
│   │   │   ├── __init__.py
│   │   │   ├── test_scoring_engine.py
│   │   │   ├── test_tiers.py
│   │   │   ├── test_dimensions.py
│   │   │   ├── test_value_objects.py
│   │   │   └── test_concentration_rules.py
│   │   └── application/
│   │       ├── __init__.py
│   │       └── test_assess_product.py
│   ├── integration/
│   │   ├── __init__.py
│   │   ├── persistence/
│   │   │   └── __init__.py
│   │   └── external/
│   │       └── __init__.py
│   └── fixtures/
│
├── data/
├── docs/
│   ├── specs/
│   ├── solutions/
│   └── methodology/
│
└── site/
