# TheDose — Project Conventions

## Architecture
Clean architecture with domain isolation. Three layers with strict import rules:
- `domain/` — Pure Python. ZERO framework imports. No SQLAlchemy, no Pydantic, no click.
- `application/` — Use cases + abstract port interfaces + plain dataclass DTOs. Imports only from `domain/`.
- `infrastructure/` — SQLAlchemy ORM, Pydantic validation, concrete repositories. Implements ports. Pydantic is allowed ONLY here.
- `cli/` — click commands, composition root, output formatters. Imports from `application/` and `infrastructure/`.

Research is produced outside the app by Claude Code; the app never makes HTTP calls. See the Research workflow section below.

## Tech Stack
- Python ≥3.12, managed with uv (per pyproject.toml)
- SQLAlchemy 2.0 + Alembic for persistence
- Pydantic v2 for packet validation at the infrastructure boundary (NOT in domain or application layer)
- pytest for testing
- click for CLI
- SQLite (Postgres migration scheduled in pre-launch sprint at packet ~800)
- Web: Next.js 16 + React 19 (see `docs/ops/nextjs_16_notes.md` — middleware is now `proxy`, params/cookies are async)

## Testing
- TDD: write failing test first, then implement
- Unit tests in `tests/unit/` — pure logic, no DB, no network
- Integration tests in `tests/integration/` — real SQLite, recorded API fixtures
- Run: `uv run pytest tests/ -v`

## Database Portability (SQLite -> Postgres)
- String enums (`native_enum=False`), not native DB enums
- SQLAlchemy `JSON` type for lists, not Postgres `ARRAY`
- UUIDs as `String(36)`, not native UUID
- `DateTime(timezone=True)`, always UTC

## Scoring
- 4-tier system: VERIFIED_SAFE / GENERALLY_SAFE / INSUFFICIENT_DATA / CONCERNS_IDENTIFIED
- No numerical scores exposed. Tiers + confidence levels only.
- Dose safety uses upper bound (concentration_max) — conservative approach.
- VERIFIED_SAFE requires >=3 jurisdictions. Unreachable in Phase 1 (only 2 sources).

## Integrity
- Agents propose; Jin approves. Never automate judgment on research claims (admissibility, evidence tiers, safety verdicts). Operational triage (drift categorization, queue priority scoring, source metadata extraction) may be bucketed by model; classifications log to a review queue; **no triage state is terminal without human acknowledgment.**
- No data -> flag as "insufficient data", never infer safety.
- Every data point traces to a Source record (URL-level provenance).
- **Never accept partial truth at a system boundary.** The readiness gate refuses to score incomplete products; the importer refuses to write incomplete packets. Same rule, two layers. If data is not in a state the app can trust, the app refuses to make a partial claim.
- **Soft signals affect confidence, hard signals block.** Missing coverage, identity conflicts, and invalid packets are hard — they block the relevant operation. Stale research, sparse evidence, and data quality concerns are soft — they feed the confidence dimension but don't block.

## Method freeze (Grind Phase)
- The admissibility matrix and other load-bearing interfaces are frozen during the Grind Phase (mid-May 2026 → ~Q4 2026 launch). See `docs/ops/freeze_list.md` for the full list.
- Edge cases discovered in research are **logged to `deferred_judgment/`, not re-classified in the moment**. See `docs/ops/matrix_revision_policy.md` for the review cadence and revision process.
- The forcing function: any matrix change requires full re-verification of all affected prior packets. This makes rule changes deliberately expensive — cheap to defer, costly to enact.

## Research workflow
- Research is produced by Claude Code (outside the app) as `IngredientResearchPacket` JSON files matching `docs/schemas/ingredient_research_packet.schema.json`.
- The app validates packets via Pydantic in `infrastructure/validation/`, converts to application-layer DTOs (plain dataclasses), and imports atomically via `ImportIngredientResearchUseCase`.
- Importing is REPLACE semantics: a new packet overwrites the prior research payload for that ingredient. Ingredient id and product linkages are preserved; research sub-entities and sources are rewritten.
- Old sources from prior imports are kept as historical audit records (orphan-but-keep). True import history is a Phase 2 concern.
- Pydantic is NOT allowed in the application or domain layer. Validation lives at the infrastructure boundary only.
- Transactions are owned by `session_scope()` at the CLI boundary. Repositories must NOT call `session.commit()` internally.
- CLI commands: `intake-product <file>`, `import-research <file>`, `readiness <product-id>`, `assess <product-id>`. Exit codes: 0 success, 1 validation error, 2 readiness blocked, 3 identity conflict.

## CI invariants (`.github/workflows/ci.yml`)
Every PR must pass these gates. They exist because PR #9 surfaced the same review-loop tax 5 times in a row; the gates turn that tax into a permanent floor.

- **Pytest passes** (`uv run pytest tests/ -q`).
- **Tests must not mutate or add to `web/verification.json` or `web/data/`.** The auto-verify hook in `_run_verify_for_packet` short-circuits when `PYTEST_CURRENT_TEST` is set — without that guard, integration tests using fixtures with placeholder source IDs (`src-1`, `src-2`) overwrite canonical entries. CI asserts a clean `git status --porcelain` over those paths after pytest (catches both modifications and untracked additions). If you ever need to disable the guard for a test, override behavior at the test level, never by removing the guard.
- **DB bootstrap from canonical research/.** Before integrity checks run, CI builds a fresh corpus DB: `mkdir -p data && uv run alembic upgrade head && uv run thedose batch-import-research research/ --no-auto-verify` (~5s total). This means the next two checks validate the import pipeline as part of CI, not just operator-local DB state.
- **`verify-projection`: zero drifted packets** (`uv run thedose verify-projection --json-output`). Runs against the freshly-bootstrapped DB, so a regression in the import use case producing inconsistent state is caught.
- **`audit`: zero errors.** Warnings are tolerated for now (the 27 active warnings are by-design honest-insufficiency for ingredients like Aqua/Parfum/Alcohol). When the honest-insufficiency whitelist lands, this will tighten.
- **`research/` and `web/data/` stay in sync.** `npm run build` runs `prebuild → sync-packets.sh`, which mirrors `research/*.json → web/data/*.json`. CI asserts a clean `git status --porcelain` after build — the mirror script is idempotent on synchronized state, so any dirty status means "research was updated without committing the web/data/ mirror change."
- **Frontend lint + build pass** (`npm run lint`, `npm run build`).
