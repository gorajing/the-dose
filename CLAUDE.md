# TheDose — Project Conventions

## Architecture
Clean architecture with domain isolation. Four layers with strict import rules:
- `domain/` — Pure Python. ZERO framework imports. No SQLAlchemy, no Pydantic, no httpx.
- `application/` — Use cases + abstract port interfaces. Imports only from `domain/`.
- `infrastructure/` — SQLAlchemy ORM, external API clients, Pydantic schemas. Implements ports.
- `agents/` — Pipeline orchestration. Imports from `application/` only, never `infrastructure/`.

## Tech Stack
- Python 3.14, managed with uv
- SQLAlchemy 2.0 + Alembic for persistence
- Pydantic v2 for external data validation (NOT in domain layer)
- httpx for async HTTP
- pytest for testing
- click for CLI
- SQLite (migrating to Postgres later)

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
- Agents propose; Jin approves. Never automate judgment.
- No data -> flag as "insufficient data", never infer safety.
- Every data point traces to a Source record.
