# Packet-Based Research Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pivot Phase 1's second half from runtime HTTP clients to a packet-based import pipeline where Claude Code produces validated `IngredientResearchPacket` JSON files and TheDose imports, validates, and scores them deterministically.

**Architecture:** Four-layer clean architecture preserved. Claude Code is the research worker (outside the app); the app is deterministic storage + validation + scoring from the packet boundary down. New application use case `ImportIngredientResearchUseCase` takes an application-layer DTO; Pydantic validation stays in infrastructure; transactions are owned by a `session_scope` context manager at the CLI boundary; the readiness gate uses a new `coverage_scope` field to distinguish "covered but incomplete" from "fully ready".

**Tech Stack:** Python 3.14, uv, SQLAlchemy 2.0, Alembic, Pydantic v2, click, pytest, SQLite (portable to Postgres).

**Spec:** `docs/specs/2026-04-09-packet-based-research-pipeline-design.md`

**Branch:** `phase1-foundation` (continues the work already in progress)

**Starting state:** 197 tests passing as of commit `264be90`. Three commits on the branch that will be affected:
- `441eae4` fix: lookup_ingredient — **fully reverted** by Task 2 (file + tests deleted)
- `055cbf7` feat: CLI entrypoint stub — preserved (stub stays, extended by Task 12)
- `49a5947` refactor: remove dead assessment_sources — preserved (unrelated to pivot)

---

## Task 1: Audit and fix eager commits; add `session_scope` context manager

**Context:** All five existing SQLAlchemy repository implementations call `self._session.commit()` eagerly inside their `save()` method. This violates the atomicity requirement that the import use case depends on: "all repo writes during an import run in one shared transaction that commits exactly once at the CLI boundary". This task fixes all five and introduces the context manager that owns the transaction.

**Files:**
- Modify: `src/thedose/infrastructure/persistence/database.py`
- Modify: `src/thedose/infrastructure/persistence/repositories/ingredient_repo.py:66`
- Modify: `src/thedose/infrastructure/persistence/repositories/source_repo.py:38`
- Modify: `src/thedose/infrastructure/persistence/repositories/brand_repo.py:92`
- Modify: `src/thedose/infrastructure/persistence/repositories/assessment_repo.py:109`
- Modify: `src/thedose/infrastructure/persistence/repositories/product_repo.py:40`
- Create: `tests/integration/persistence/test_session_scope.py`

**Why this is task #1:** Every later task that touches persistence depends on `session_scope` being the single transaction boundary. If this lands later, integration tests for new functionality will pass for the wrong reasons (eager commits hiding the real session discipline), and the import atomicity invariant will be silently broken.

### Steps

- [ ] **Step 1: Write failing test for `session_scope` rollback behavior**

Create `tests/integration/persistence/test_session_scope.py`:

```python
"""Tests for the session_scope context manager.

Verifies that:
1. A clean exit commits the transaction.
2. An exception triggers rollback and no writes survive.
3. The session is closed in both cases.
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from thedose.infrastructure.persistence.database import session_scope
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.source import SourceModel


@pytest.fixture()
def in_memory_factory():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


def test_session_scope_commits_on_clean_exit(in_memory_factory) -> None:
    from datetime import UTC, datetime

    with session_scope(factory=in_memory_factory) as session:
        session.add(
            SourceModel(
                id="src-commit-test",
                source_type="cosing_entry",
                title="test",
                url="https://example.com",
                publication_date=None,
                last_verified_date=None,
                authority_level="regulatory",
                retrieval_method="web_search",
                date_retrieved=datetime.now(UTC),
            )
        )

    # New session — should see the committed row.
    with in_memory_factory() as verify:
        assert verify.get(SourceModel, "src-commit-test") is not None


def test_session_scope_rolls_back_on_exception(in_memory_factory) -> None:
    from datetime import UTC, datetime

    with pytest.raises(RuntimeError, match="boom"):
        with session_scope(factory=in_memory_factory) as session:
            session.add(
                SourceModel(
                    id="src-rollback-test",
                    source_type="cosing_entry",
                    title="test",
                    url="https://example.com",
                    publication_date=None,
                    last_verified_date=None,
                    authority_level="regulatory",
                    retrieval_method="web_search",
                    date_retrieved=datetime.now(UTC),
                )
            )
            raise RuntimeError("boom")

    # New session — should NOT see the rolled-back row.
    with in_memory_factory() as verify:
        assert verify.get(SourceModel, "src-rollback-test") is None
```

- [ ] **Step 2: Run the test, verify it fails**

```bash
uv run pytest tests/integration/persistence/test_session_scope.py -v
```

Expected: `ImportError: cannot import name 'session_scope' from 'thedose.infrastructure.persistence.database'`

- [ ] **Step 3: Add `session_scope` to `database.py`**

Modify `src/thedose/infrastructure/persistence/database.py` to add the context manager (append to the end of the file, after `get_session_factory`):

```python
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def session_scope(
    database_url: str | None = None,
    factory: sessionmaker[Session] | None = None,
) -> Iterator[Session]:
    """Open a session, commit on clean exit, rollback on exception.

    This is the **single transaction boundary** for CLI commands and any
    other caller that needs a short-lived unit of work. Repositories
    constructed against the yielded session must not call
    ``session.commit()`` themselves — this context manager owns the
    transaction.

    ``factory`` is accepted for test injection. Production callers pass
    ``database_url`` (or rely on the default).
    """
    if factory is None:
        factory = get_session_factory(database_url)

    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
```

Also add `from collections.abc import Iterator` and `from contextlib import contextmanager` to the imports at the top of the file.

- [ ] **Step 4: Run the test, verify it passes**

```bash
uv run pytest tests/integration/persistence/test_session_scope.py -v
```

Expected: both tests PASS.

- [ ] **Step 5: Remove eager `session.commit()` from `ingredient_repo.py`**

Modify `src/thedose/infrastructure/persistence/repositories/ingredient_repo.py`. Replace:

```python
    def save(self, ingredient: Ingredient) -> None:
        model = ingredient_mapper.to_model(ingredient)
        self._session.merge(model)
        self._session.commit()
```

with:

```python
    def save(self, ingredient: Ingredient) -> None:
        model = ingredient_mapper.to_model(ingredient)
        self._session.merge(model)
```

- [ ] **Step 6: Remove eager commit from the other four repositories**

Apply the same pattern to:
- `src/thedose/infrastructure/persistence/repositories/source_repo.py` (line ~38)
- `src/thedose/infrastructure/persistence/repositories/brand_repo.py` (line ~92)
- `src/thedose/infrastructure/persistence/repositories/assessment_repo.py` (line ~109)
- `src/thedose/infrastructure/persistence/repositories/product_repo.py` (line ~40)

In each file, delete the `self._session.commit()` line from `save()`. Leave the `merge()` call.

- [ ] **Step 7: Run the full test suite to verify nothing broke**

```bash
uv run pytest tests/ -q
```

Expected: 197 + 2 = **199 passing**. SQLAlchemy's default autoflush flushes pending writes before queries, so read-after-write within the same session still works; existing integration tests that do `repo.save(x); repo.get_by_id(x.id)` continue to pass without commits.

If any test fails, it's because that test depends on cross-session visibility (one repo writes, a separate session reads). Fix such tests by explicitly committing or by doing reads through the same session.

- [ ] **Step 8: Commit**

```bash
git add src/thedose/infrastructure/persistence/database.py \
        src/thedose/infrastructure/persistence/repositories/*.py \
        tests/integration/persistence/test_session_scope.py
git commit -m "$(cat <<'EOF'
refactor: move transaction boundary to session_scope context manager

All five SQLAlchemy repos previously called session.commit() eagerly
inside save(), which made it impossible for the CLI to run multiple
repo operations atomically. Removed the eager commits; added a
session_scope() context manager in infrastructure/persistence/database.py
that is the single transaction boundary for CLI commands.

Autoflush continues to handle read-after-write within a session, so
existing integration tests pass without modification.

This is a precondition for the packet-based import pipeline pivot:
ImportIngredientResearchUseCase must be able to write an ingredient
and multiple sources atomically.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 2: Delete the query-shaped architecture (lookup use case, ports, scaffolds)

**Context:** The packet-based pivot deletes the query-shaped abstraction entirely. The `LookupIngredientUseCase`, its 17 tests, the `data_sources.py` port interfaces, the empty `external/` and `agents/` scaffold directories, and the dead `tests/integration/external/` directory all go. This task makes space for the new architecture before any new code is written.

**Files to delete:**
- `src/thedose/application/lookup_ingredient.py`
- `src/thedose/application/ports/data_sources.py`
- `tests/unit/application/test_lookup_ingredient.py`
- `src/thedose/infrastructure/external/` (whole directory, contains `__init__.py`)
- `src/thedose/agents/` (whole directory tree: `__init__.py`, `retrieval/__init__.py`, `analysis/__init__.py`)
- `tests/integration/external/` (whole directory, contains `__init__.py`)

**Files to modify:**
- `src/thedose/application/ports/__init__.py` (audit for `data_sources` exports)

### Steps

- [ ] **Step 1: Verify no in-repo imports depend on the files being deleted**

```bash
grep -rn "from thedose.application.lookup_ingredient" src/ tests/
grep -rn "from thedose.application.ports.data_sources" src/ tests/
grep -rn "from thedose.infrastructure.external" src/ tests/
grep -rn "from thedose.agents" src/ tests/
```

Expected: no matches outside the files about to be deleted. If any external module imports these, that import must be removed first.

- [ ] **Step 2: Read `src/thedose/application/ports/__init__.py` to see what it exports**

```bash
cat src/thedose/application/ports/__init__.py
```

Note any `data_sources`-related exports — they must be removed after the port file is deleted.

- [ ] **Step 3: Delete the files and directories**

```bash
rm src/thedose/application/lookup_ingredient.py
rm src/thedose/application/ports/data_sources.py
rm tests/unit/application/test_lookup_ingredient.py
rm -rf src/thedose/infrastructure/external/
rm -rf src/thedose/agents/
rm -rf tests/integration/external/
```

- [ ] **Step 4: Update `src/thedose/application/ports/__init__.py` if needed**

If Step 2 found `data_sources` exports, remove them from `__init__.py`. Leave only the repository-related imports (`IngredientRepository`, `SourceRepository`, etc.).

- [ ] **Step 5: Run the full test suite to verify nothing broke**

```bash
uv run pytest tests/ -q
```

Expected: **182 passing** (199 − 17 deleted lookup tests). If anything else fails, it means a file outside the deletion set depended on one of the deleted modules; find and fix it.

- [ ] **Step 6: Commit**

```bash
git add -u src/thedose/application/ src/thedose/infrastructure/ src/thedose/agents/ tests/
git add src/thedose/application/ports/__init__.py 2>/dev/null || true
git commit -m "$(cat <<'EOF'
refactor: delete query-shaped architecture for packet-based pivot

Removes the LookupIngredientUseCase and its query-shaped port
interfaces (CosIngSource, CIRSource, PubMedSource). Also removes the
empty external/ and agents/ scaffold directories and their stale
tests/integration/external/ counterpart.

The packet-based architecture replacing this is specified in
docs/specs/2026-04-09-packet-based-research-pipeline-design.md. The
ImportIngredientResearchUseCase and IngredientResearchPacket Pydantic
model will land in subsequent commits on this branch.

Fully reverts the lookup_ingredient fix commit from 2026-04-08.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 3: Add `ResearchScope` enum to the domain value objects

**Context:** `ResearchScope` is the enum that `coverage_scope` uses. It is intentionally distinct from `Jurisdiction` because `pubmed` is not a jurisdiction — it's a research dimension (literature evidence). Both enums live in `value_objects.py` side by side.

**Files:**
- Modify: `src/thedose/domain/ingredients/value_objects.py`
- Modify: `tests/unit/domain/test_value_objects.py`

### Steps

- [ ] **Step 1: Write failing test for `ResearchScope`**

Append to `tests/unit/domain/test_value_objects.py`:

```python
class TestResearchScope:
    """ResearchScope enum — declares which research dimensions a packet covered."""

    def test_has_all_six_members(self) -> None:
        from thedose.domain.ingredients.value_objects import ResearchScope

        expected = {"cosing", "cir", "pubmed", "sccs", "fda", "prop65"}
        actual = {member.value for member in ResearchScope}
        assert actual == expected

    def test_is_distinct_from_jurisdiction(self) -> None:
        """ResearchScope.pubmed must exist; Jurisdiction.pubmed must not."""
        from thedose.domain.ingredients.value_objects import Jurisdiction, ResearchScope

        assert ResearchScope.pubmed.value == "pubmed"
        assert not hasattr(Jurisdiction, "pubmed")
```

- [ ] **Step 2: Run the test, verify it fails**

```bash
uv run pytest tests/unit/domain/test_value_objects.py::TestResearchScope -v
```

Expected: `ImportError: cannot import name 'ResearchScope'`.

- [ ] **Step 3: Add `ResearchScope` enum**

Append to `src/thedose/domain/ingredients/value_objects.py`:

```python
# --------------------------------------------------------------------------- #
# ResearchScope
# --------------------------------------------------------------------------- #
class ResearchScope(Enum):
    """Research dimensions a packet can claim to cover.

    Distinct from :class:`Jurisdiction`: ``pubmed`` is a research
    dimension (literature evidence) that sits outside the regulatory
    model. An ingredient's ``coverage_scope`` is a list of these
    values; the readiness gate checks it against a configured required
    scope (see ``application/readiness.py``).
    """

    cosing = "cosing"
    cir = "cir"
    pubmed = "pubmed"
    sccs = "sccs"
    fda = "fda"
    prop65 = "prop65"
```

- [ ] **Step 4: Run the test, verify it passes**

```bash
uv run pytest tests/unit/domain/test_value_objects.py::TestResearchScope -v
```

Expected: both tests PASS.

- [ ] **Step 5: Run the full suite**

```bash
uv run pytest tests/ -q
```

Expected: **184 passing** (182 + 2 new).

- [ ] **Step 6: Commit**

```bash
git add src/thedose/domain/ingredients/value_objects.py \
        tests/unit/domain/test_value_objects.py
git commit -m "$(cat <<'EOF'
feat: add ResearchScope domain enum for packet coverage_scope

ResearchScope is distinct from Jurisdiction because pubmed is not a
jurisdiction — it's a research dimension (literature evidence).
Packets use coverage_scope: list[ResearchScope] to declare what was
researched, as opposed to regulatory_entries which declares what was
found.

Members: cosing, cir, pubmed, sccs, fda, prop65.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 4: Rename `lookup_completed_at`, add `imported_at` and `coverage_scope` across all layers

**Context:** This is a multi-layer atomic change. The domain entity, ORM model, mapper, migration, and a repository query method all reference the old field name; they must all change in the same commit to keep the tree consistent. Renaming is mechanical; the two new fields are additive.

**Files:**
- Modify: `src/thedose/domain/ingredients/entities.py`
- Modify: `src/thedose/infrastructure/persistence/models/ingredient.py`
- Modify: `src/thedose/infrastructure/persistence/mappers/ingredient_mapper.py`
- Modify: `src/thedose/infrastructure/persistence/repositories/ingredient_repo.py` (the `list_stubs_for_product` query at line ~80)
- Modify: `migrations/versions/6e78159ecbd4_initial_schema.py` (ingredients table definition)
- Modify: `tests/unit/domain/test_entities.py`
- Modify: `tests/unit/application/test_assess_product.py` (the `_make_ingredient` helper)
- Modify: `tests/integration/persistence/test_ingredient_repo.py` (test fixtures using old field name)

### Steps

- [ ] **Step 1: Write failing test for the new stub definition**

Append to `tests/unit/domain/test_entities.py`:

```python
class TestIngredientStubSemantics:
    """Stub = empty coverage_scope. Covers both new fields and is_stub rewrite."""

    def test_ingredient_with_empty_coverage_is_stub(self) -> None:
        from datetime import UTC, datetime

        from thedose.domain.ingredients.entities import Ingredient
        from thedose.domain.ingredients.value_objects import INCIName

        ing = Ingredient(
            id="ing-stub",
            cas_number=None,
            inci_name=INCIName("NEW INGREDIENT"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )

        assert ing.is_stub is True

    def test_ingredient_with_nonempty_coverage_is_not_stub(self) -> None:
        from datetime import UTC, datetime

        from thedose.domain.ingredients.entities import Ingredient
        from thedose.domain.ingredients.value_objects import (
            INCIName,
            ResearchScope,
        )

        ing = Ingredient(
            id="ing-real",
            cas_number=None,
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=datetime(2026, 1, 1, tzinfo=UTC),
            imported_at=datetime(2026, 4, 9, tzinfo=UTC),
            coverage_scope=[ResearchScope.cosing, ResearchScope.cir],
        )

        assert ing.is_stub is False
```

- [ ] **Step 2: Run the test, verify it fails**

```bash
uv run pytest tests/unit/domain/test_entities.py::TestIngredientStubSemantics -v
```

Expected: `TypeError: Ingredient.__init__() got an unexpected keyword argument 'last_researched_at'` (or similar).

- [ ] **Step 3: Update `Ingredient` entity**

In `src/thedose/domain/ingredients/entities.py`:

1. Add `ResearchScope` to imports:
   ```python
   from thedose.domain.ingredients.value_objects import (
       CASNumber,
       INCIName,
       IngredientClass,
       Jurisdiction,
       ResearchScope,
   )
   ```

2. Rename the field and add the two new ones. Replace `lookup_completed_at: datetime | None` with:
   ```python
       last_researched_at: datetime | None
       imported_at: datetime | None = None
       coverage_scope: list[ResearchScope] = field(default_factory=list)
   ```

3. Rewrite `is_stub`:
   ```python
       @property
       def is_stub(self) -> bool:
           """True when the ingredient has no research coverage.

           Stubs are a normal intermediate state created by product
           intake for ingredients that have not had a research packet
           imported yet. The readiness gate blocks assessment on
           products whose ingredients are still stubs.
           """
           return not self.coverage_scope
   ```

- [ ] **Step 4: Update test helpers in `test_entities.py`**

In every `Ingredient(...)` construction in `tests/unit/domain/test_entities.py`, rename `lookup_completed_at=...` to `last_researched_at=...`. Add `coverage_scope=[]` for stub cases and `coverage_scope=[ResearchScope.cosing]` for non-stub cases (where `lookup_completed_at=datetime(...)` was previously used to signal non-stub).

- [ ] **Step 5: Run entity tests**

```bash
uv run pytest tests/unit/domain/test_entities.py -v
```

Expected: all pass, including the two new stub-semantics tests.

- [ ] **Step 6: Update `IngredientModel` ORM**

In `src/thedose/infrastructure/persistence/models/ingredient.py`, rename the `lookup_completed_at` column to `last_researched_at` and add two new columns:

```python
    last_researched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    imported_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    coverage_scope: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )
```

If `JSON` isn't already imported from `sqlalchemy.types`, add the import.

- [ ] **Step 7: Update `ingredient_mapper.py`**

In `src/thedose/infrastructure/persistence/mappers/ingredient_mapper.py`:

1. Add `ResearchScope` to imports.
2. In `to_domain`, replace `lookup_completed_at=model.lookup_completed_at` with:
   ```python
   last_researched_at=model.last_researched_at,
   imported_at=model.imported_at,
   coverage_scope=[ResearchScope(s) for s in (model.coverage_scope or [])],
   ```
3. In `to_model`, replace `lookup_completed_at=entity.lookup_completed_at` with:
   ```python
   last_researched_at=entity.last_researched_at,
   imported_at=entity.imported_at,
   coverage_scope=[s.value for s in entity.coverage_scope],
   ```

- [ ] **Step 8: Update the `list_stubs_for_product` query**

In `src/thedose/infrastructure/persistence/repositories/ingredient_repo.py`, find the query at ~line 80 that uses `.filter(IngredientModel.lookup_completed_at.is_(None))`. Replace with:

```python
from sqlalchemy import or_

        models = (
            self._base_query()
            .join(
                ProductIngredientModel,
                ProductIngredientModel.ingredient_id == IngredientModel.id,
            )
            .filter(ProductIngredientModel.product_id == product_id)
            .filter(
                or_(
                    IngredientModel.coverage_scope == "[]",
                    IngredientModel.coverage_scope.is_(None),
                )
            )
            .all()
        )
```

SQLAlchemy's `JSON` type serializes empty lists to `"[]"` on SQLite, so the string comparison works. If this proves flaky under load or on Postgres, fall back to loading candidates and filtering by `ingredient.is_stub` in Python.

- [ ] **Step 9: Edit the initial migration in place**

In `migrations/versions/6e78159ecbd4_initial_schema.py`, find the `create_table('ingredients', ...)` block. Replace the `lookup_completed_at` column with:

```python
    sa.Column('last_researched_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('imported_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('coverage_scope', sa.JSON(), nullable=False),
```

- [ ] **Step 10: Verify migration round-trip on a fresh temp DB**

```bash
rm -f /tmp/thedose-task4-smoke.db && \
DATABASE_URL=sqlite:////tmp/thedose-task4-smoke.db uv run alembic upgrade head && \
sqlite3 /tmp/thedose-task4-smoke.db "PRAGMA table_info(ingredients);" | grep -E "last_researched_at|imported_at|coverage_scope" && \
DATABASE_URL=sqlite:////tmp/thedose-task4-smoke.db uv run alembic downgrade base && \
rm /tmp/thedose-task4-smoke.db
```

Expected: three lines showing the three new/renamed columns, followed by clean downgrade.

- [ ] **Step 11: Update `_make_ingredient` helper in `test_assess_product.py`**

In `tests/unit/application/test_assess_product.py`, replace the default dict's `lookup_completed_at` with:

```python
    defaults: dict = dict(
        id="ing-001",
        cas_number=CASNumber("7732-18-5"),
        inci_name=INCIName("Aqua"),
        common_names=["Water"],
        chemical_formula="H2O",
        ingredient_class=IngredientClass.humectant,
        last_researched_at=datetime(2025, 1, 1, 0, 0, tzinfo=UTC),
        imported_at=datetime(2025, 1, 1, 0, 0, tzinfo=UTC),
        coverage_scope=[ResearchScope.cosing, ResearchScope.cir],
        # ... rest unchanged
    )
```

Add `from thedose.domain.ingredients.value_objects import ResearchScope` to imports. The stub test (`test_blocking_reasons_for_stubs`) that previously passed `lookup_completed_at=None`: change to `coverage_scope=[], last_researched_at=None, imported_at=None`.

- [ ] **Step 12: Update `test_ingredient_repo.py`**

Every `Ingredient(...)` construction in `tests/integration/persistence/test_ingredient_repo.py` uses `lookup_completed_at`. Rename to `last_researched_at` and add `coverage_scope=[]` (stub) or `coverage_scope=[ResearchScope.cosing, ResearchScope.cir]` (non-stub).

- [ ] **Step 13: Run the full suite and grep for stragglers**

```bash
uv run pytest tests/ -q
grep -rn "lookup_completed_at" src/ tests/
```

Expected: tests pass (~186 + 2 = 188); grep returns zero matches.

- [ ] **Step 14: Commit**

```bash
git add -u src/thedose/domain/ingredients/ \
           src/thedose/infrastructure/persistence/ \
           migrations/ \
           tests/
git commit -m "$(cat <<'EOF'
feat: add coverage_scope and imported_at; rename lookup_completed_at

Rewires the Ingredient entity to support the packet-based research
model:

- lookup_completed_at -> last_researched_at (source of truth is the
  packet, not the query pipeline)
- add imported_at: when the DB row was written (audit)
- add coverage_scope: list[ResearchScope] declaring what was
  researched (distinct from regulatory_entries which declares what
  was found)
- Ingredient.is_stub is now `not self.coverage_scope`

Touches domain entity, ORM model, mapper, migration, the
list_stubs_for_product query, and all test helpers that used the
old field name. Fresh alembic upgrade/downgrade cycle verified clean.

Scoring engine freshness dimension is unchanged — it reads
regulatory_entries[*].assessment_date, not lookup_completed_at.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 5: Rewrite `AssessProductUseCase` with new readiness rules and enforcement

**Context:** The readiness gate changes to a 5-step rule set using `coverage_scope`, plus the critical enforcement rule: `execute()` must refuse to score when blocking readiness issues exist. The rule matrix lives in one place (`_evaluate_readiness`) and is called by both `check_readiness()` (for reports) and `execute()` (for enforcement).

**Files:**
- Create: `src/thedose/application/readiness.py`
- Modify: `src/thedose/application/assess_product.py`
- Create: `tests/unit/application/test_readiness_policy.py`
- Modify: `tests/unit/application/test_assess_product.py`

### Steps

- [ ] **Step 1: Create `src/thedose/application/readiness.py`**

```python
"""Readiness policy constants for AssessProductUseCase.

These are the configurable knobs that govern when a product is
considered ready for safety assessment. Isolated from assess_product.py
so tests can import them cleanly.
"""

from __future__ import annotations

from datetime import timedelta

from thedose.domain.ingredients.value_objects import ResearchScope

# The research dimensions an ingredient must cover before it is
# eligible to be scored. Phase 1 default: CosIng and CIR. PubMed
# improves evidence quality scoring but is not required for readiness.
DEFAULT_REQUIRED_SCOPE: frozenset[ResearchScope] = frozenset(
    {
        ResearchScope.cosing,
        ResearchScope.cir,
    }
)

# How old research is allowed to be before the readiness gate emits
# a staleness warning. Warning only, never blocking — see
# docs/specs/2026-04-09-packet-based-research-pipeline-design.md §8.3.
STALE_THRESHOLD: timedelta = timedelta(days=540)  # ~18 months
```

- [ ] **Step 2: Write the readiness policy test file**

Create `tests/unit/application/test_readiness_policy.py`. This is the single source of truth for the readiness rule matrix.

```python
"""Single source of truth for the readiness rule matrix.

test_assess_product.py deliberately does NOT duplicate these tests —
it is focused on orchestration and execute()-enforcement.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from unittest.mock import MagicMock

import pytest

from thedose.domain.ingredients.entities import (
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.entities import Product, ProductIngredient
from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductFormat,
    ProductType,
)


def _make_ingredient(
    ingredient_id: str = "ing-001",
    coverage_scope: list[ResearchScope] | None = None,
    last_researched_at: datetime | None = None,
    regulatory_entries: list[RegulatoryEntry] | None = None,
) -> Ingredient:
    return Ingredient(
        id=ingredient_id,
        cas_number=CASNumber("7732-18-5"),
        inci_name=INCIName("AQUA"),
        common_names=["water"],
        chemical_formula="H2O",
        ingredient_class=IngredientClass.humectant,
        last_researched_at=last_researched_at or datetime.now(UTC),
        imported_at=datetime.now(UTC),
        coverage_scope=(
            coverage_scope
            if coverage_scope is not None
            else [ResearchScope.cosing, ResearchScope.cir]
        ),
        regulatory_entries=regulatory_entries
        or [
            RegulatoryEntry(
                ingredient_id=ingredient_id,
                jurisdiction=Jurisdiction.cosing,
                status=RegulatoryStatus.approved,
                max_concentration=None,
                conditions=None,
                assessment_date=date(2024, 1, 1),
                source_id="src-1",
            ),
        ],
    )


def _make_product_with_one_ingredient() -> Product:
    return Product(
        id="prod-001",
        brand_id="brand-001",
        product_name="Test Product",
        upc_barcode=None,
        category="moisturizer",
        subcategory=None,
        product_type=ProductType.leave_on,
        format=ProductFormat.cream,
        price=None,
        size=None,
        price_per_oz=None,
        purchase_urls=[],
        ingredients=[
            ProductIngredient(
                product_id="prod-001",
                ingredient_id="ing-001",
                inci_position=1,
                concentration=ConcentrationRange(min_pct=50.0, max_pct=80.0),
                concentration_method=ConcentrationMethod.inci_position,
                exceeds_threshold=False,
                threshold_applied=None,
            ),
        ],
        inci_source_url=None,
        inci_verified_date=None,
        formulation_version=1,
        brand_claims=[],
    )


def _build_use_case():
    from thedose.application.assess_product import AssessProductUseCase

    product_repo = MagicMock()
    ingredient_repo = MagicMock()
    assessment_repo = MagicMock()
    source_repo = MagicMock()
    uc = AssessProductUseCase(
        product_repo=product_repo,
        ingredient_repo=ingredient_repo,
        assessment_repo=assessment_repo,
        source_repo=source_repo,
    )
    return uc, product_repo, ingredient_repo, assessment_repo, source_repo


class TestBlockingReasons:
    def test_ingredient_unknown_when_not_in_repo(self) -> None:
        uc, prod, ing, _, _ = _build_use_case()
        prod.get_by_id.return_value = _make_product_with_one_ingredient()
        ing.get_by_id.return_value = None

        report = uc.check_readiness("prod-001")

        assert report.ready is False
        assert any("ingredient_unknown" in br.reason for br in report.blocking_reasons)

    def test_no_research_imported_when_coverage_scope_empty(self) -> None:
        uc, prod, ing, _, _ = _build_use_case()
        prod.get_by_id.return_value = _make_product_with_one_ingredient()
        ing.get_by_id.return_value = _make_ingredient(coverage_scope=[])

        report = uc.check_readiness("prod-001")

        assert report.ready is False
        assert any("no_research_imported" in br.reason for br in report.blocking_reasons)

    def test_coverage_incomplete_when_missing_required_scope(self) -> None:
        uc, prod, ing, _, _ = _build_use_case()
        prod.get_by_id.return_value = _make_product_with_one_ingredient()
        ing.get_by_id.return_value = _make_ingredient(
            coverage_scope=[ResearchScope.cosing]  # missing cir
        )

        report = uc.check_readiness("prod-001")

        assert report.ready is False
        incomplete = [
            br for br in report.blocking_reasons if "coverage_incomplete" in br.reason
        ]
        assert len(incomplete) == 1
        assert "cir" in incomplete[0].reason


class TestWarningReasons:
    def test_research_stale_when_older_than_threshold(self) -> None:
        uc, prod, ing, _, _ = _build_use_case()
        prod.get_by_id.return_value = _make_product_with_one_ingredient()
        ing.get_by_id.return_value = _make_ingredient(
            last_researched_at=datetime.now(UTC) - timedelta(days=600),
        )

        report = uc.check_readiness("prod-001")

        assert report.ready is True  # stale is warning, not blocking
        assert any("research_stale" in wr.reason for wr in report.warning_reasons)

    def test_no_regulatory_data_defensive_warning(self) -> None:
        uc, prod, ing, _, _ = _build_use_case()
        prod.get_by_id.return_value = _make_product_with_one_ingredient()
        ing.get_by_id.return_value = _make_ingredient(regulatory_entries=[])

        report = uc.check_readiness("prod-001")

        assert any("no_regulatory_data" in wr.reason for wr in report.warning_reasons)


class TestReadyCase:
    def test_fully_covered_fresh_ingredient_is_ready(self) -> None:
        uc, prod, ing, _, _ = _build_use_case()
        prod.get_by_id.return_value = _make_product_with_one_ingredient()
        ing.get_by_id.return_value = _make_ingredient()

        report = uc.check_readiness("prod-001")

        assert report.ready is True
        assert report.blocking_reasons == []


class TestPerCallOverrides:
    def test_required_scope_override_relaxes_the_check(self) -> None:
        uc, prod, ing, _, _ = _build_use_case()
        prod.get_by_id.return_value = _make_product_with_one_ingredient()
        ing.get_by_id.return_value = _make_ingredient(
            coverage_scope=[ResearchScope.cosing]
        )

        report = uc.check_readiness(
            "prod-001",
            required_scope=frozenset({ResearchScope.cosing}),
        )

        assert report.ready is True

    def test_stale_threshold_override(self) -> None:
        uc, prod, ing, _, _ = _build_use_case()
        prod.get_by_id.return_value = _make_product_with_one_ingredient()
        ing.get_by_id.return_value = _make_ingredient(
            last_researched_at=datetime.now(UTC) - timedelta(days=100),
        )

        # With a 30-day threshold, 100-day-old research should warn.
        report = uc.check_readiness(
            "prod-001",
            stale_threshold=timedelta(days=30),
        )

        assert any("research_stale" in wr.reason for wr in report.warning_reasons)
```

- [ ] **Step 3: Run the readiness tests, verify they fail**

```bash
uv run pytest tests/unit/application/test_readiness_policy.py -v
```

Expected: most fail because the new reason strings and `required_scope` parameter don't exist yet.

- [ ] **Step 4: Rewrite `AssessProductUseCase`**

In `src/thedose/application/assess_product.py`:

1. Add imports at the top:
   ```python
   from datetime import UTC, datetime, timedelta

   from thedose.application.readiness import (
       DEFAULT_REQUIRED_SCOPE,
       STALE_THRESHOLD,
   )
   from thedose.domain.ingredients.value_objects import ResearchScope
   ```

2. Add `NotReadyError` at module level (after imports, before the class):
   ```python
   class NotReadyError(Exception):
       """Raised by AssessProductUseCase.execute when blocking readiness issues exist.

       Carries the full ReadinessReport so callers (CLI) can display
       blocking reasons without issuing a second query.
       """

       def __init__(self, product_id: str, report: "ReadinessReport") -> None:
           self.product_id = product_id
           self.report = report
           super().__init__(
               f"Product {product_id} is not ready for assessment: "
               f"{len(report.blocking_reasons)} blocking issues"
           )
   ```

3. Rewrite `check_readiness`. The new signature accepts `required_scope` and `stale_threshold` overrides. The body loads data then delegates to `_evaluate_readiness`:

   ```python
       def check_readiness(
           self,
           product_id: str,
           required_scope: frozenset[ResearchScope] | None = None,
           stale_threshold: timedelta | None = None,
       ) -> ReadinessReport:
           product = self._product_repo.get_by_id(product_id)
           if product is None:
               raise ValueError(f"Product {product_id} not found")

           ingredients_by_id = {
               pi.ingredient_id: self._ingredient_repo.get_by_id(pi.ingredient_id)
               for pi in product.ingredients
           }

           return self._evaluate_readiness(
               product=product,
               ingredients_by_id=ingredients_by_id,
               required_scope=required_scope or DEFAULT_REQUIRED_SCOPE,
               stale_threshold=stale_threshold or STALE_THRESHOLD,
           )
   ```

4. Add `_evaluate_readiness` as a private method:

   ```python
       def _evaluate_readiness(
           self,
           product: Product,
           ingredients_by_id: dict[str, Ingredient | None],
           required_scope: frozenset[ResearchScope],
           stale_threshold: timedelta,
       ) -> ReadinessReport:
           now = datetime.now(UTC)
           blocking: list[BlockingReason] = []
           warnings: list[WarningReason] = []

           for pi in product.ingredients:
               ingredient = ingredients_by_id.get(pi.ingredient_id)

               if ingredient is None:
                   blocking.append(
                       BlockingReason(
                           ingredient_id=pi.ingredient_id,
                           ingredient_name="<unknown>",
                           reason="ingredient_unknown",
                       )
                   )
                   continue

               if not ingredient.coverage_scope:
                   blocking.append(
                       BlockingReason(
                           ingredient_id=ingredient.id,
                           ingredient_name=str(ingredient.inci_name),
                           reason="no_research_imported",
                       )
                   )
                   continue

               covered = set(ingredient.coverage_scope)
               missing = required_scope - covered
               if missing:
                   missing_names = sorted(s.value for s in missing)
                   blocking.append(
                       BlockingReason(
                           ingredient_id=ingredient.id,
                           ingredient_name=str(ingredient.inci_name),
                           reason=f"coverage_incomplete: missing {missing_names}",
                       )
                   )
                   continue

               if (
                   ingredient.last_researched_at is not None
                   and now - ingredient.last_researched_at > stale_threshold
               ):
                   warnings.append(
                       WarningReason(
                           ingredient_id=ingredient.id,
                           ingredient_name=str(ingredient.inci_name),
                           reason="research_stale",
                       )
                   )

               if not ingredient.regulatory_entries:
                   warnings.append(
                       WarningReason(
                           ingredient_id=ingredient.id,
                           ingredient_name=str(ingredient.inci_name),
                           reason="no_regulatory_data",
                       )
                   )

           ready = len(blocking) == 0
           return ReadinessReport(
               product_id=product.id,
               ready=ready,
               blocking_reasons=blocking,
               warning_reasons=warnings,
               estimated_outcome=self._estimate_outcome(
                   warnings=warnings,
                   total_ingredients=len(product.ingredients),
                   blocking_count=len(blocking),
               ),
           )
   ```

   Preserve whatever `_estimate_outcome` helper already exists or inline a small version. The outcome text is not rule-matrix-critical — it's a human-readable hint.

5. Update `execute()` to enforce readiness. Before the scoring engine invocation, add:

   ```python
       def execute(self, product_id: str) -> SafetyAssessment:
           product = self._product_repo.get_by_id(product_id)
           if product is None:
               raise ValueError(f"Product {product_id} not found")

           ingredients_by_id = {
               pi.ingredient_id: self._ingredient_repo.get_by_id(pi.ingredient_id)
               for pi in product.ingredients
           }

           # Enforcement: refuse to assess if blocking readiness issues exist.
           readiness_report = self._evaluate_readiness(
               product=product,
               ingredients_by_id=ingredients_by_id,
               required_scope=DEFAULT_REQUIRED_SCOPE,
               stale_threshold=STALE_THRESHOLD,
           )
           if not readiness_report.ready:
               raise NotReadyError(product_id, readiness_report)

           # ... existing scoring engine invocation continues here, using
           # product and ingredients_by_id which are already loaded ...
   ```

   Adapt the existing code to reuse `ingredients_by_id` rather than re-loading from the repo, so we don't double-query.

- [ ] **Step 5: Run the readiness policy tests**

```bash
uv run pytest tests/unit/application/test_readiness_policy.py -v
```

Expected: all pass (10 tests).

- [ ] **Step 6: Update `test_assess_product.py` for new reason strings and enforcement**

In `tests/unit/application/test_assess_product.py`:

1. Replace any use of `"lookup_not_attempted"` with `"no_research_imported"`.
2. Delete tests that duplicate the readiness policy matrix — specifically, `test_blocking_reasons_for_stubs`, `test_blocking_reasons_for_missing_ingredient`, `test_ready_with_complete_ingredients`, `test_warning_no_regulatory_data`, `test_estimated_outcome_likely_insufficient_when_many_warnings` (if these exist). Their coverage is now in `test_readiness_policy.py`.
3. Keep orchestration tests: `test_successful_assessment_saves_and_returns_draft`, `test_raises_value_error_for_missing_product`, `test_resolves_authoritative_source_count`, `test_check_readiness_raises_for_missing_product`.
4. Add one new enforcement test:

```python
    def test_execute_raises_not_ready_error_when_blocking(self) -> None:
        """execute() must refuse to assess if readiness is blocked."""
        from thedose.application.assess_product import (
            AssessProductUseCase,
            NotReadyError,
        )

        product_repo, ingredient_repo, assessment_repo, source_repo = _build_mock_repos()

        stub_ingredient = _make_ingredient(
            id="ing-stub",
            coverage_scope=[],
            last_researched_at=None,
            imported_at=None,
        )

        product = _make_product(
            ingredients=[_product_ingredient(ingredient_id="ing-stub")],
        )

        product_repo.get_by_id.return_value = product
        ingredient_repo.get_by_id.return_value = stub_ingredient

        uc = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
            source_repo=source_repo,
        )

        with pytest.raises(NotReadyError) as excinfo:
            uc.execute("prod-001")

        assert excinfo.value.product_id == "prod-001"
        assert len(excinfo.value.report.blocking_reasons) >= 1
        # Scoring engine must not have been called.
        assessment_repo.save.assert_not_called()
```

- [ ] **Step 7: Run the full suite**

```bash
uv run pytest tests/ -q
```

Expected: ~195 passing (exact count depends on how many assess_product duplicates were deleted). No failures.

- [ ] **Step 8: Commit**

```bash
git add src/thedose/application/readiness.py \
        src/thedose/application/assess_product.py \
        tests/unit/application/test_readiness_policy.py \
        tests/unit/application/test_assess_product.py
git commit -m "$(cat <<'EOF'
feat: rewrite readiness gate for coverage_scope; enforce in execute()

Five-step readiness rule set:
1. ingredient_unknown (blocking)
2. no_research_imported (blocking, coverage_scope empty)
3. coverage_incomplete (blocking, names missing scopes)
4. research_stale (warning, 18-month default threshold)
5. no_regulatory_data (defensive warning)

Policy matrix lives in tests/unit/application/test_readiness_policy.py
as the single source of truth. test_assess_product.py is focused on
orchestration and execute()-enforcement, with duplicate policy tests
removed.

Critical: AssessProductUseCase.execute() now calls _evaluate_readiness
and raises NotReadyError before invoking the scoring engine. Closes
the "CLI bypasses the gate" hole — any path to scoring must pass
through readiness.

DEFAULT_REQUIRED_SCOPE = {cosing, cir}; STALE_THRESHOLD = 540 days.
Both overridable per-call on check_readiness() for testability.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 6: Create `ImportIngredientResearchUseCase` with application-layer DTOs

**Context:** The new use case takes an application-layer DTO (plain dataclasses, no Pydantic) and atomically REPLACEs an ingredient's research payload. Identity resolution is CAS-preferred with INCI fallback; dual-match conflicts are rejected. Sources are orphan-but-keep on re-import.

**Files:**
- Create: `src/thedose/application/import_ingredient_research.py`
- Create: `tests/unit/application/test_import_ingredient_research.py`

### Steps

- [ ] **Step 1: Scaffold the use case module with DTOs**

Create `src/thedose/application/import_ingredient_research.py`:

```python
"""ImportIngredientResearchUseCase — atomic REPLACE of an ingredient's research payload.

Accepts an application-layer DTO (not a Pydantic model) so the
application layer stays free of framework imports. The Pydantic
validation model lives in infrastructure/validation/ and produces
this DTO via a .to_dto() method.

Error behavior is reject-wholesale: any validation or integrity
failure raises before writing anything to the DB.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from thedose.application.ports.repositories import (
    IngredientRepository,
    SourceRepository,
)
from thedose.domain.ingredients.entities import (
    Byproduct,
    EvidenceQuality,
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.value_objects import ProductType
from thedose.domain.sources.entities import AuthorityLevel, Source, SourceType


# --------------------------------------------------------------------------- #
# Errors
# --------------------------------------------------------------------------- #
class IdentityConflictError(Exception):
    """Raised when a packet's CAS and INCI both resolve to different ingredients."""


# --------------------------------------------------------------------------- #
# Application-layer DTOs (plain dataclasses, no Pydantic)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class IngredientIdentityDTO:
    inci_name: str
    cas_number: str | None
    common_names: list[str]
    chemical_formula: str | None
    ingredient_class: IngredientClass | None


@dataclass(frozen=True)
class SourceDTO:
    id: str  # packet-local ID
    source_type: SourceType
    title: str
    url: str
    publication_date: date | None
    retrieved_at: datetime
    authority_level: AuthorityLevel
    retrieval_method: str


@dataclass(frozen=True)
class RegulatoryEntryDTO:
    jurisdiction: Jurisdiction
    status: RegulatoryStatus
    max_concentration: float | None
    conditions: str | None
    assessment_date: date | None
    source_id: str  # refers to a SourceDTO.id


@dataclass(frozen=True)
class SafetyThresholdDTO:
    product_type: ProductType
    safe_concentration: float
    threshold_source: str
    threshold_date: date | None
    source_id: str


@dataclass(frozen=True)
class ByproductDTO:
    byproduct_name: str
    byproduct_cas: str | None
    formation_process: str
    typical_contamination_level: str | None
    safety_threshold: float | None
    detectable_on_label: bool
    source_id: str


@dataclass(frozen=True)
class EvidenceDTO:
    pubmed_pmids: list[str]
    evidence_summary: str | None
    evidence_quality: EvidenceQuality
    known_concerns: list[str]
    known_benefits: list[str]


@dataclass(frozen=True)
class ClaudeRunDTO:
    model: str
    session_id: str | None
    prompt_version: str


@dataclass(frozen=True)
class ResearchMetadataDTO:
    last_researched_at: datetime
    claude_run: ClaudeRunDTO


@dataclass(frozen=True)
class IngredientResearchPacketDTO:
    schema_version: str
    ingredient: IngredientIdentityDTO
    coverage_scope: list[ResearchScope]
    research_metadata: ResearchMetadataDTO
    sources: list[SourceDTO]
    regulatory_entries: list[RegulatoryEntryDTO]
    safety_thresholds: list[SafetyThresholdDTO]
    byproducts: list[ByproductDTO]
    evidence: EvidenceDTO


# --------------------------------------------------------------------------- #
# ImportReport
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ImportReport:
    ingredient_id: str
    inci_name: str
    was_new: bool
    replaced: bool
    new_coverage_scope: list[ResearchScope]
    previous_coverage_scope: list[ResearchScope] | None
    sources_written: int
    regulatory_entries_written: int
    safety_thresholds_written: int
    byproducts_written: int
    last_researched_at: datetime
    previous_last_researched_at: datetime | None
    imported_at: datetime


# --------------------------------------------------------------------------- #
# Use case
# --------------------------------------------------------------------------- #
class ImportIngredientResearchUseCase:
    """Atomic REPLACE of an ingredient's research payload from a validated packet."""

    def __init__(
        self,
        ingredient_repo: IngredientRepository,
        source_repo: SourceRepository,
    ) -> None:
        self._ingredient_repo = ingredient_repo
        self._source_repo = source_repo

    def execute(self, packet: IngredientResearchPacketDTO) -> ImportReport:
        now = datetime.now(UTC)

        # Identity resolution
        existing = self._resolve_identity(packet.ingredient)

        # Build or update the Ingredient
        if existing is None:
            ingredient = self._new_ingredient(packet.ingredient)
            was_new = True
            previous_coverage = None
            previous_last_researched = None
        else:
            ingredient = existing
            was_new = False
            previous_coverage = list(ingredient.coverage_scope)
            previous_last_researched = ingredient.last_researched_at
            # Update identity fields (new packet wins)
            ingredient.inci_name = INCIName(packet.ingredient.inci_name)
            if packet.ingredient.cas_number:
                ingredient.cas_number = CASNumber(packet.ingredient.cas_number)
            ingredient.common_names = list(packet.ingredient.common_names)
            ingredient.chemical_formula = packet.ingredient.chemical_formula
            ingredient.ingredient_class = packet.ingredient.ingredient_class

        # REPLACE research payload
        source_id_map = self._write_sources(packet.sources)
        ingredient.regulatory_entries = [
            self._map_regulatory_entry(entry, ingredient.id, source_id_map)
            for entry in packet.regulatory_entries
        ]
        ingredient.safety_thresholds = [
            self._map_safety_threshold(t, ingredient.id, source_id_map)
            for t in packet.safety_thresholds
        ]
        ingredient.byproducts = [
            self._map_byproduct(b, ingredient.id, source_id_map)
            for b in packet.byproducts
        ]
        ingredient.pubmed_pmids = list(packet.evidence.pubmed_pmids)
        ingredient.evidence_summary = packet.evidence.evidence_summary
        ingredient.evidence_quality = packet.evidence.evidence_quality
        ingredient.known_concerns = list(packet.evidence.known_concerns)
        ingredient.known_benefits = list(packet.evidence.known_benefits)
        ingredient.coverage_scope = list(packet.coverage_scope)
        ingredient.last_researched_at = packet.research_metadata.last_researched_at
        ingredient.imported_at = now

        self._ingredient_repo.save(ingredient)

        return ImportReport(
            ingredient_id=ingredient.id,
            inci_name=str(ingredient.inci_name),
            was_new=was_new,
            replaced=not was_new,
            new_coverage_scope=list(packet.coverage_scope),
            previous_coverage_scope=previous_coverage,
            sources_written=len(packet.sources),
            regulatory_entries_written=len(packet.regulatory_entries),
            safety_thresholds_written=len(packet.safety_thresholds),
            byproducts_written=len(packet.byproducts),
            last_researched_at=packet.research_metadata.last_researched_at,
            previous_last_researched_at=previous_last_researched,
            imported_at=now,
        )

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #
    def _resolve_identity(
        self, identity: IngredientIdentityDTO
    ) -> Ingredient | None:
        match_by_cas: Ingredient | None = None
        if identity.cas_number:
            match_by_cas = self._ingredient_repo.find_by_cas(
                CASNumber(identity.cas_number)
            )

        match_by_inci = self._ingredient_repo.find_by_inci_name(
            INCIName(identity.inci_name)
        )

        if (
            match_by_cas is not None
            and match_by_inci is not None
            and match_by_cas.id != match_by_inci.id
        ):
            raise IdentityConflictError(
                f"CAS {identity.cas_number} matches ingredient "
                f"{match_by_cas.id}, but INCI {identity.inci_name} matches "
                f"different ingredient {match_by_inci.id}. Rejecting — "
                f"resolve the conflict upstream."
            )

        return match_by_cas or match_by_inci

    def _new_ingredient(self, identity: IngredientIdentityDTO) -> Ingredient:
        return Ingredient(
            id=str(uuid.uuid4()),
            cas_number=(
                CASNumber(identity.cas_number) if identity.cas_number else None
            ),
            inci_name=INCIName(identity.inci_name),
            common_names=list(identity.common_names),
            chemical_formula=identity.chemical_formula,
            ingredient_class=identity.ingredient_class,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )

    def _write_sources(self, source_dtos: list[SourceDTO]) -> dict[str, str]:
        """Persist each source with a fresh UUID. Returns packet_id -> db_id map."""
        id_map: dict[str, str] = {}
        for dto in source_dtos:
            db_id = str(uuid.uuid4())
            id_map[dto.id] = db_id
            source = Source(
                id=db_id,
                source_type=dto.source_type,
                title=dto.title,
                url=dto.url,
                publication_date=dto.publication_date,
                last_verified_date=None,
                authority_level=dto.authority_level,
                retrieval_method=dto.retrieval_method,
                date_retrieved=dto.retrieved_at,
            )
            self._source_repo.save(source)
        return id_map

    def _map_regulatory_entry(
        self,
        dto: RegulatoryEntryDTO,
        ingredient_id: str,
        source_id_map: dict[str, str],
    ) -> RegulatoryEntry:
        return RegulatoryEntry(
            ingredient_id=ingredient_id,
            jurisdiction=dto.jurisdiction,
            status=dto.status,
            max_concentration=dto.max_concentration,
            conditions=dto.conditions,
            assessment_date=dto.assessment_date,
            source_id=source_id_map[dto.source_id],
        )

    def _map_safety_threshold(
        self,
        dto: SafetyThresholdDTO,
        ingredient_id: str,
        source_id_map: dict[str, str],
    ) -> SafetyThreshold:
        return SafetyThreshold(
            ingredient_id=ingredient_id,
            product_type=dto.product_type,
            safe_concentration=dto.safe_concentration,
            threshold_source=dto.threshold_source,
            threshold_date=dto.threshold_date,
            source_id=source_id_map[dto.source_id],
        )

    def _map_byproduct(
        self,
        dto: ByproductDTO,
        ingredient_id: str,
        source_id_map: dict[str, str],
    ) -> Byproduct:
        return Byproduct(
            ingredient_id=ingredient_id,
            byproduct_name=dto.byproduct_name,
            byproduct_cas=dto.byproduct_cas,
            formation_process=dto.formation_process,
            typical_contamination_level=dto.typical_contamination_level,
            safety_threshold=dto.safety_threshold,
            detectable_on_label=dto.detectable_on_label,
            source_id=source_id_map[dto.source_id],
        )
```

- [ ] **Step 2: Write failing tests for the import use case**

Create `tests/unit/application/test_import_ingredient_research.py`:

```python
"""Tests for ImportIngredientResearchUseCase."""

from __future__ import annotations

from datetime import UTC, date, datetime
from unittest.mock import MagicMock

import pytest

from thedose.application.import_ingredient_research import (
    ByproductDTO,
    ClaudeRunDTO,
    EvidenceDTO,
    IdentityConflictError,
    ImportIngredientResearchUseCase,
    IngredientIdentityDTO,
    IngredientResearchPacketDTO,
    RegulatoryEntryDTO,
    ResearchMetadataDTO,
    SafetyThresholdDTO,
    SourceDTO,
)
from thedose.domain.ingredients.entities import (
    EvidenceQuality,
    Ingredient,
    RegulatoryStatus,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.sources.entities import AuthorityLevel, SourceType


# --------------------------------------------------------------------------- #
# DTO factory
# --------------------------------------------------------------------------- #
def _make_packet(
    inci_name: str = "GLYCERIN",
    cas_number: str | None = "56-81-5",
    coverage_scope: list[ResearchScope] | None = None,
) -> IngredientResearchPacketDTO:
    return IngredientResearchPacketDTO(
        schema_version="1.0",
        ingredient=IngredientIdentityDTO(
            inci_name=inci_name,
            cas_number=cas_number,
            common_names=["Glycerin", "Glycerol"],
            chemical_formula="C3H8O3",
            ingredient_class=IngredientClass.humectant,
        ),
        coverage_scope=(
            coverage_scope
            if coverage_scope is not None
            else [ResearchScope.cosing, ResearchScope.cir]
        ),
        research_metadata=ResearchMetadataDTO(
            last_researched_at=datetime(2026, 4, 8, 14, 32, tzinfo=UTC),
            claude_run=ClaudeRunDTO(
                model="claude-opus-4-6",
                session_id=None,
                prompt_version="research-ingredient/1.0",
            ),
        ),
        sources=[
            SourceDTO(
                id="src-1",
                source_type=SourceType.cosing_entry,
                title="CosIng entry: GLYCERIN",
                url="https://ec.europa.eu/growth/tools-databases/cosing/details/34669",
                publication_date=date(2024, 1, 15),
                retrieved_at=datetime(2026, 4, 8, 14, 32, tzinfo=UTC),
                authority_level=AuthorityLevel.regulatory,
                retrieval_method="web_search",
            ),
        ],
        regulatory_entries=[
            RegulatoryEntryDTO(
                jurisdiction=Jurisdiction.cosing,
                status=RegulatoryStatus.approved,
                max_concentration=None,
                conditions=None,
                assessment_date=None,
                source_id="src-1",
            ),
        ],
        safety_thresholds=[],
        byproducts=[],
        evidence=EvidenceDTO(
            pubmed_pmids=[],
            evidence_summary="Well studied.",
            evidence_quality=EvidenceQuality.extensive,
            known_concerns=[],
            known_benefits=["hydration"],
        ),
    )


def _build_use_case():
    ingredient_repo = MagicMock()
    source_repo = MagicMock()
    ingredient_repo.find_by_cas.return_value = None
    ingredient_repo.find_by_inci_name.return_value = None
    return ImportIngredientResearchUseCase(
        ingredient_repo=ingredient_repo,
        source_repo=source_repo,
    ), ingredient_repo, source_repo


# =========================================================================== #
# New-ingredient path
# =========================================================================== #
class TestNewIngredient:
    def test_creates_new_ingredient_when_not_in_repo(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()

        report = uc.execute(_make_packet())

        assert report.was_new is True
        assert report.replaced is False
        assert report.previous_coverage_scope is None
        ing_repo.save.assert_called_once()

    def test_new_ingredient_has_packet_data(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()

        uc.execute(_make_packet())

        saved = ing_repo.save.call_args[0][0]
        assert isinstance(saved, Ingredient)
        assert saved.cas_number == CASNumber("56-81-5")
        assert str(saved.inci_name) == "GLYCERIN"
        assert saved.coverage_scope == [ResearchScope.cosing, ResearchScope.cir]
        assert saved.imported_at is not None
        assert len(saved.regulatory_entries) == 1
        assert saved.regulatory_entries[0].jurisdiction == Jurisdiction.cosing


# =========================================================================== #
# Identity resolution
# =========================================================================== #
class TestIdentityResolution:
    def test_cas_match_reuses_existing_ingredient(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()
        existing = Ingredient(
            id="ing-existing",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        ing_repo.find_by_cas.return_value = existing
        ing_repo.find_by_inci_name.return_value = existing

        report = uc.execute(_make_packet())

        assert report.was_new is False
        assert report.replaced is True
        assert report.ingredient_id == "ing-existing"

    def test_inci_fallback_when_no_cas_in_packet(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()
        existing = Ingredient(
            id="ing-by-inci",
            cas_number=None,
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        ing_repo.find_by_inci_name.return_value = existing

        report = uc.execute(_make_packet(cas_number=None))

        assert report.was_new is False
        assert report.ingredient_id == "ing-by-inci"
        ing_repo.find_by_cas.assert_not_called()

    def test_dual_match_conflict_raises(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()
        cas_match = Ingredient(
            id="ing-by-cas",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("DIFFERENT"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        inci_match = Ingredient(
            id="ing-by-inci",
            cas_number=None,
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        ing_repo.find_by_cas.return_value = cas_match
        ing_repo.find_by_inci_name.return_value = inci_match

        with pytest.raises(IdentityConflictError, match="different ingredient"):
            uc.execute(_make_packet())

        # Neither ingredient should have been saved.
        ing_repo.save.assert_not_called()


# =========================================================================== #
# REPLACE semantics
# =========================================================================== #
class TestReplaceSemantics:
    def test_preserves_existing_id_and_updates_identity_fields(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()
        existing = Ingredient(
            id="ing-xyz",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("OLD NAME"),
            common_names=["old"],
            chemical_formula="old",
            ingredient_class=None,
            last_researched_at=datetime(2025, 1, 1, tzinfo=UTC),
            imported_at=datetime(2025, 1, 1, tzinfo=UTC),
            coverage_scope=[ResearchScope.cosing],
        )
        ing_repo.find_by_cas.return_value = existing

        uc.execute(_make_packet(inci_name="GLYCERIN"))

        saved = ing_repo.save.call_args[0][0]
        assert saved.id == "ing-xyz"  # id preserved
        assert str(saved.inci_name) == "GLYCERIN"  # identity updated
        assert saved.common_names == ["Glycerin", "Glycerol"]
        assert saved.chemical_formula == "C3H8O3"
        assert saved.coverage_scope == [ResearchScope.cosing, ResearchScope.cir]

    def test_replace_report_includes_previous_state(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()
        existing = Ingredient(
            id="ing-xyz",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=datetime(2025, 1, 1, tzinfo=UTC),
            imported_at=datetime(2025, 1, 1, tzinfo=UTC),
            coverage_scope=[ResearchScope.cosing],
        )
        ing_repo.find_by_cas.return_value = existing

        report = uc.execute(_make_packet())

        assert report.was_new is False
        assert report.replaced is True
        assert report.previous_coverage_scope == [ResearchScope.cosing]
        assert report.new_coverage_scope == [
            ResearchScope.cosing,
            ResearchScope.cir,
        ]
        assert report.previous_last_researched_at == datetime(
            2025, 1, 1, tzinfo=UTC
        )


# =========================================================================== #
# Source writing
# =========================================================================== #
class TestSourceWriting:
    def test_every_source_in_packet_is_written(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()

        uc.execute(_make_packet())

        assert src_repo.save.call_count == 1  # one source in the fixture packet

    def test_source_id_references_are_remapped_to_fresh_uuids(self) -> None:
        """Packet-local 'src-1' should be replaced with a fresh UUID in the
        persisted regulatory_entry, so two imports citing the same packet-local
        ID don't collide in the DB."""
        uc, ing_repo, src_repo = _build_use_case()

        uc.execute(_make_packet())

        saved = ing_repo.save.call_args[0][0]
        saved_source = src_repo.save.call_args[0][0]
        # regulatory_entry's source_id should match the fresh UUID, not 'src-1'
        assert saved.regulatory_entries[0].source_id == saved_source.id
        assert saved.regulatory_entries[0].source_id != "src-1"
```

- [ ] **Step 3: Run the tests, verify the scaffolding is correct**

```bash
uv run pytest tests/unit/application/test_import_ingredient_research.py -v
```

Expected: most tests pass. If any fail, the failure points at a bug in the use case implementation — fix inline.

- [ ] **Step 4: Run the full suite**

```bash
uv run pytest tests/ -q
```

Expected: all previous tests still pass plus ~10 new import tests.

- [ ] **Step 5: Commit**

```bash
git add src/thedose/application/import_ingredient_research.py \
        tests/unit/application/test_import_ingredient_research.py
git commit -m "$(cat <<'EOF'
feat: add ImportIngredientResearchUseCase and application-layer DTOs

New use case that atomically REPLACEs an ingredient's research
payload from a validated packet DTO. Identity resolution is
CAS-preferred with INCI fallback; dual-match conflicts raise
IdentityConflictError.

DTOs are plain dataclasses (no Pydantic) so the application layer
stays free of framework imports. The Pydantic model in
infrastructure/validation/ will produce these DTOs via a .to_dto()
method (added in the next task).

Source writing is orphan-but-keep: every packet source is written
with a fresh UUID; old sources tied to the previous research payload
remain in the DB as historical audit records.

ImportReport carries was_new + replaced booleans plus previous-state
fields for CLI feedback and test assertions.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 7: Create Pydantic `IngredientResearchPacketModel` with integrity rules and `.to_dto()`

**Context:** The Pydantic model is the product contract. It validates packets at the infrastructure boundary, enforces all nine integrity rules from §6.3 of the spec, and produces the application DTO via `.to_dto()`. All validation lives here — the use case trusts the DTO completely.

**Files:**
- Create: `src/thedose/infrastructure/validation/ingredient_research_packet.py`
- Create: `tests/unit/infrastructure/validation/__init__.py`
- Create: `tests/unit/infrastructure/__init__.py`
- Create: `tests/unit/infrastructure/validation/test_packet_schemas.py`

### Steps

- [ ] **Step 1: Create test package directories**

```bash
mkdir -p tests/unit/infrastructure/validation
touch tests/unit/infrastructure/__init__.py
touch tests/unit/infrastructure/validation/__init__.py
```

- [ ] **Step 2: Write failing test — valid packet is accepted**

Create `tests/unit/infrastructure/validation/test_packet_schemas.py`:

```python
"""Tests for the IngredientResearchPacket Pydantic schema.

Covers every integrity rule from
docs/specs/2026-04-09-packet-based-research-pipeline-design.md §6.3.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from thedose.infrastructure.validation.ingredient_research_packet import (
    IngredientResearchPacketModel,
)


# --------------------------------------------------------------------------- #
# A valid packet factory (modify to produce invalid variants in tests)
# --------------------------------------------------------------------------- #
def _valid_packet_dict() -> dict:
    return {
        "schema_version": "1.0",
        "ingredient": {
            "inci_name": "GLYCERIN",
            "cas_number": "56-81-5",
            "common_names": ["Glycerin", "Glycerol"],
            "chemical_formula": "C3H8O3",
            "ingredient_class": "humectant",
        },
        "coverage_scope": ["cosing", "cir", "pubmed"],
        "research_metadata": {
            "last_researched_at": "2026-04-08T14:32:00Z",
            "claude_run": {
                "model": "claude-opus-4-6",
                "session_id": None,
                "prompt_version": "research-ingredient/1.0",
            },
        },
        "sources": [
            {
                "id": "src-1",
                "source_type": "cosing_entry",
                "title": "CosIng entry: GLYCERIN",
                "url": "https://ec.europa.eu/growth/tools-databases/cosing/details/34669",
                "publication_date": "2024-01-15",
                "retrieved_at": "2026-04-08T14:32:00Z",
                "authority_level": "regulatory",
                "retrieval_method": "web_search",
            },
            {
                "id": "src-2",
                "source_type": "cir_report",
                "title": "CIR Safety Assessment: Glycerin",
                "url": "https://cir-safety.org/glycerin",
                "publication_date": "2019-05-01",
                "retrieved_at": "2026-04-08T14:32:00Z",
                "authority_level": "peer_reviewed",
                "retrieval_method": "web_search",
            },
        ],
        "regulatory_entries": [
            {
                "jurisdiction": "cosing",
                "status": "approved",
                "max_concentration": None,
                "conditions": None,
                "assessment_date": None,
                "source_id": "src-1",
            },
            {
                "jurisdiction": "cir",
                "status": "approved",
                "max_concentration": None,
                "conditions": "Safe as used",
                "assessment_date": "2019-05-01",
                "source_id": "src-2",
            },
        ],
        "safety_thresholds": [],
        "byproducts": [],
        "evidence": {
            "pubmed_pmids": ["12345678"],
            "evidence_summary": "Extensively studied.",
            "evidence_quality": "extensive",
            "known_concerns": [],
            "known_benefits": ["hydration"],
        },
    }


# =========================================================================== #
# Happy path
# =========================================================================== #
class TestValidPacket:
    def test_valid_packet_parses(self) -> None:
        IngredientResearchPacketModel.model_validate(_valid_packet_dict())

    def test_to_dto_produces_application_dto(self) -> None:
        from thedose.application.import_ingredient_research import (
            IngredientResearchPacketDTO,
        )

        model = IngredientResearchPacketModel.model_validate(_valid_packet_dict())
        dto = model.to_dto()

        assert isinstance(dto, IngredientResearchPacketDTO)
        assert dto.schema_version == "1.0"
        assert dto.ingredient.inci_name == "GLYCERIN"
        assert len(dto.sources) == 2
        assert len(dto.regulatory_entries) == 2


# =========================================================================== #
# Integrity rule 1: schema_version
# =========================================================================== #
class TestSchemaVersion:
    def test_rejects_v0_9(self) -> None:
        raw = _valid_packet_dict()
        raw["schema_version"] = "0.9"

        with pytest.raises(ValidationError) as excinfo:
            IngredientResearchPacketModel.model_validate(raw)

        assert "schema_version" in str(excinfo.value)
        assert "1.0" in str(excinfo.value)

    def test_rejects_v2_0(self) -> None:
        raw = _valid_packet_dict()
        raw["schema_version"] = "2.0"

        with pytest.raises(ValidationError):
            IngredientResearchPacketModel.model_validate(raw)

    def test_rejects_missing(self) -> None:
        raw = _valid_packet_dict()
        del raw["schema_version"]

        with pytest.raises(ValidationError):
            IngredientResearchPacketModel.model_validate(raw)


# =========================================================================== #
# Integrity rule 2: coverage_scope must be non-empty
# =========================================================================== #
class TestCoverageScope:
    def test_rejects_empty_list(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = []

        with pytest.raises(ValidationError) as excinfo:
            IngredientResearchPacketModel.model_validate(raw)

        assert "coverage_scope" in str(excinfo.value)

    def test_rejects_unknown_scope_value(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "nonexistent"]

        with pytest.raises(ValidationError):
            IngredientResearchPacketModel.model_validate(raw)


# =========================================================================== #
# Integrity rules 3-4: source id uniqueness and reference resolution
# =========================================================================== #
class TestSourceIds:
    def test_rejects_duplicate_source_ids(self) -> None:
        raw = _valid_packet_dict()
        raw["sources"][1]["id"] = "src-1"  # collide with src-1

        with pytest.raises(ValidationError, match="source.*id.*unique"):
            IngredientResearchPacketModel.model_validate(raw)

    def test_rejects_dangling_source_reference(self) -> None:
        raw = _valid_packet_dict()
        raw["regulatory_entries"][0]["source_id"] = "src-ghost"

        with pytest.raises(ValidationError, match="source_id.*ghost"):
            IngredientResearchPacketModel.model_validate(raw)


# =========================================================================== #
# Integrity rule 5: pubmed in scope -> evidence required
# =========================================================================== #
class TestPubmedEvidenceRequirement:
    def test_pubmed_in_scope_requires_evidence(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "cir", "pubmed"]
        raw["evidence"]["pubmed_pmids"] = []
        raw["evidence"]["evidence_summary"] = None

        with pytest.raises(ValidationError, match="pubmed.*evidence"):
            IngredientResearchPacketModel.model_validate(raw)

    def test_pubmed_not_in_scope_allows_empty_evidence(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "cir"]  # no pubmed
        raw["evidence"]["pubmed_pmids"] = []
        raw["evidence"]["evidence_summary"] = None

        # Should not raise
        IngredientResearchPacketModel.model_validate(raw)


# =========================================================================== #
# Integrity rules 6-7: cosing/cir in scope -> matching regulatory_entry
# =========================================================================== #
class TestJurisdictionRegulatoryEntry:
    def test_cosing_in_scope_requires_cosing_regulatory_entry(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "cir"]
        # Remove the cosing regulatory entry but keep the source
        raw["regulatory_entries"] = [
            e for e in raw["regulatory_entries"] if e["jurisdiction"] != "cosing"
        ]

        with pytest.raises(ValidationError, match="cosing.*regulatory_entry"):
            IngredientResearchPacketModel.model_validate(raw)

    def test_cir_in_scope_requires_cir_regulatory_entry(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "cir"]
        raw["regulatory_entries"] = [
            e for e in raw["regulatory_entries"] if e["jurisdiction"] != "cir"
        ]

        with pytest.raises(ValidationError, match="cir.*regulatory_entry"):
            IngredientResearchPacketModel.model_validate(raw)

    def test_not_assessed_status_satisfies_the_rule(self) -> None:
        """A 'checked but no listing' entry (status=not_assessed) counts."""
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "cir"]
        raw["regulatory_entries"][0]["status"] = "not_assessed"
        raw["regulatory_entries"][1]["status"] = "not_assessed"

        # Should not raise
        IngredientResearchPacketModel.model_validate(raw)


# =========================================================================== #
# Integrity rule 8: CAS checksum
# =========================================================================== #
class TestCasValidation:
    def test_invalid_cas_checksum_rejected(self) -> None:
        raw = _valid_packet_dict()
        raw["ingredient"]["cas_number"] = "56-81-9"  # bad checksum

        with pytest.raises(ValidationError, match="checksum"):
            IngredientResearchPacketModel.model_validate(raw)

    def test_cas_can_be_null(self) -> None:
        raw = _valid_packet_dict()
        raw["ingredient"]["cas_number"] = None

        # Should not raise
        IngredientResearchPacketModel.model_validate(raw)


# =========================================================================== #
# Integrity rule 9: INCI name non-empty
# =========================================================================== #
class TestInciNameValidation:
    def test_empty_inci_rejected(self) -> None:
        raw = _valid_packet_dict()
        raw["ingredient"]["inci_name"] = ""

        with pytest.raises(ValidationError):
            IngredientResearchPacketModel.model_validate(raw)

    def test_whitespace_only_inci_rejected(self) -> None:
        raw = _valid_packet_dict()
        raw["ingredient"]["inci_name"] = "   "

        with pytest.raises(ValidationError):
            IngredientResearchPacketModel.model_validate(raw)
```

- [ ] **Step 3: Run the tests, verify they fail**

```bash
uv run pytest tests/unit/infrastructure/validation/test_packet_schemas.py -v
```

Expected: `ImportError: cannot import name 'IngredientResearchPacketModel'`.

- [ ] **Step 4: Create the Pydantic model file**

Create `src/thedose/infrastructure/validation/ingredient_research_packet.py`:

```python
"""Pydantic v2 model for the IngredientResearchPacket product contract.

Enforces all integrity rules from
docs/specs/2026-04-09-packet-based-research-pipeline-design.md §6.3
at the infrastructure boundary, then produces an application-layer DTO
via .to_dto() so the use case stays free of Pydantic imports.

Pydantic lives in infrastructure/validation/ per the clean-architecture
rule: framework imports only in the outermost layer.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from thedose.application.import_ingredient_research import (
    ByproductDTO,
    ClaudeRunDTO,
    EvidenceDTO,
    IngredientIdentityDTO,
    IngredientResearchPacketDTO,
    RegulatoryEntryDTO,
    ResearchMetadataDTO,
    SafetyThresholdDTO,
    SourceDTO,
)
from thedose.domain.ingredients.entities import EvidenceQuality, RegulatoryStatus
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    IngredientClass,
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.value_objects import ProductType
from thedose.domain.sources.entities import AuthorityLevel, SourceType


# --------------------------------------------------------------------------- #
# Sub-models
# --------------------------------------------------------------------------- #
class IngredientIdentityModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inci_name: str
    cas_number: str | None = None
    common_names: list[str] = Field(default_factory=list)
    chemical_formula: str | None = None
    ingredient_class: IngredientClass | None = None

    @field_validator("inci_name")
    @classmethod
    def _inci_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("inci_name must not be empty or whitespace-only")
        return v

    @field_validator("cas_number")
    @classmethod
    def _cas_checksum(cls, v: str | None) -> str | None:
        if v is None:
            return None
        # Delegate to the domain value object's validation.
        CASNumber(v)  # raises ValueError on bad format or checksum
        return v


class ClaudeRunModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    session_id: str | None = None
    prompt_version: str


class ResearchMetadataModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    last_researched_at: datetime
    claude_run: ClaudeRunModel


class SourceModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str  # packet-local ID
    source_type: SourceType
    title: str
    url: str
    publication_date: date | None = None
    retrieved_at: datetime
    authority_level: AuthorityLevel
    retrieval_method: str


class RegulatoryEntryModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jurisdiction: Jurisdiction
    status: RegulatoryStatus
    max_concentration: float | None = None
    conditions: str | None = None
    assessment_date: date | None = None
    source_id: str


class SafetyThresholdModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_type: ProductType
    safe_concentration: float
    threshold_source: str
    threshold_date: date | None = None
    source_id: str


class ByproductModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    byproduct_name: str
    byproduct_cas: str | None = None
    formation_process: str
    typical_contamination_level: str | None = None
    safety_threshold: float | None = None
    detectable_on_label: bool
    source_id: str


class EvidenceModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pubmed_pmids: list[str] = Field(default_factory=list)
    evidence_summary: str | None = None
    evidence_quality: EvidenceQuality = EvidenceQuality.none
    known_concerns: list[str] = Field(default_factory=list)
    known_benefits: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Root model
# --------------------------------------------------------------------------- #
class IngredientResearchPacketModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"]
    ingredient: IngredientIdentityModel
    coverage_scope: list[ResearchScope] = Field(min_length=1)
    research_metadata: ResearchMetadataModel
    sources: list[SourceModel] = Field(default_factory=list)
    regulatory_entries: list[RegulatoryEntryModel] = Field(default_factory=list)
    safety_thresholds: list[SafetyThresholdModel] = Field(default_factory=list)
    byproducts: list[ByproductModel] = Field(default_factory=list)
    evidence: EvidenceModel

    @model_validator(mode="after")
    def _validate_source_ids_unique(self) -> "IngredientResearchPacketModel":
        ids = [s.id for s in self.sources]
        if len(ids) != len(set(ids)):
            raise ValueError("source ids must be unique within the packet")
        return self

    @model_validator(mode="after")
    def _validate_source_references_resolve(self) -> "IngredientResearchPacketModel":
        valid_ids = {s.id for s in self.sources}

        for entry in self.regulatory_entries:
            if entry.source_id not in valid_ids:
                raise ValueError(
                    f"regulatory_entry.source_id {entry.source_id!r} does not "
                    f"match any declared source"
                )

        for threshold in self.safety_thresholds:
            if threshold.source_id not in valid_ids:
                raise ValueError(
                    f"safety_threshold.source_id {threshold.source_id!r} does not "
                    f"match any declared source"
                )

        for byproduct in self.byproducts:
            if byproduct.source_id not in valid_ids:
                raise ValueError(
                    f"byproduct.source_id {byproduct.source_id!r} does not "
                    f"match any declared source"
                )

        return self

    @model_validator(mode="after")
    def _validate_pubmed_requires_evidence(self) -> "IngredientResearchPacketModel":
        if ResearchScope.pubmed in self.coverage_scope:
            has_evidence = (
                bool(self.evidence.pubmed_pmids)
                or self.evidence.evidence_summary is not None
            )
            if not has_evidence:
                raise ValueError(
                    "pubmed in coverage_scope requires evidence "
                    "(non-empty pubmed_pmids or non-null evidence_summary)"
                )
        return self

    @model_validator(mode="after")
    def _validate_jurisdiction_scopes_have_regulatory_entries(
        self,
    ) -> "IngredientResearchPacketModel":
        jurisdictional_scopes = {
            ResearchScope.cosing: Jurisdiction.cosing,
            ResearchScope.cir: Jurisdiction.cir,
            ResearchScope.sccs: Jurisdiction.sccs,
            ResearchScope.fda: Jurisdiction.fda,
            ResearchScope.prop65: Jurisdiction.prop65,
        }

        jurisdictions_with_entries = {
            e.jurisdiction for e in self.regulatory_entries
        }

        for scope, jurisdiction in jurisdictional_scopes.items():
            if (
                scope in self.coverage_scope
                and jurisdiction not in jurisdictions_with_entries
            ):
                raise ValueError(
                    f"{scope.value} in coverage_scope requires at least one "
                    f"regulatory_entry with jurisdiction={jurisdiction.value} "
                    f"(use status='not_assessed' for 'checked but no listing')"
                )

        return self

    # ------------------------------------------------------------------ #
    # Conversion to application-layer DTO
    # ------------------------------------------------------------------ #
    def to_dto(self) -> IngredientResearchPacketDTO:
        return IngredientResearchPacketDTO(
            schema_version=self.schema_version,
            ingredient=IngredientIdentityDTO(
                inci_name=self.ingredient.inci_name,
                cas_number=self.ingredient.cas_number,
                common_names=list(self.ingredient.common_names),
                chemical_formula=self.ingredient.chemical_formula,
                ingredient_class=self.ingredient.ingredient_class,
            ),
            coverage_scope=list(self.coverage_scope),
            research_metadata=ResearchMetadataDTO(
                last_researched_at=self.research_metadata.last_researched_at,
                claude_run=ClaudeRunDTO(
                    model=self.research_metadata.claude_run.model,
                    session_id=self.research_metadata.claude_run.session_id,
                    prompt_version=self.research_metadata.claude_run.prompt_version,
                ),
            ),
            sources=[
                SourceDTO(
                    id=s.id,
                    source_type=s.source_type,
                    title=s.title,
                    url=s.url,
                    publication_date=s.publication_date,
                    retrieved_at=s.retrieved_at,
                    authority_level=s.authority_level,
                    retrieval_method=s.retrieval_method,
                )
                for s in self.sources
            ],
            regulatory_entries=[
                RegulatoryEntryDTO(
                    jurisdiction=e.jurisdiction,
                    status=e.status,
                    max_concentration=e.max_concentration,
                    conditions=e.conditions,
                    assessment_date=e.assessment_date,
                    source_id=e.source_id,
                )
                for e in self.regulatory_entries
            ],
            safety_thresholds=[
                SafetyThresholdDTO(
                    product_type=t.product_type,
                    safe_concentration=t.safe_concentration,
                    threshold_source=t.threshold_source,
                    threshold_date=t.threshold_date,
                    source_id=t.source_id,
                )
                for t in self.safety_thresholds
            ],
            byproducts=[
                ByproductDTO(
                    byproduct_name=b.byproduct_name,
                    byproduct_cas=b.byproduct_cas,
                    formation_process=b.formation_process,
                    typical_contamination_level=b.typical_contamination_level,
                    safety_threshold=b.safety_threshold,
                    detectable_on_label=b.detectable_on_label,
                    source_id=b.source_id,
                )
                for b in self.byproducts
            ],
            evidence=EvidenceDTO(
                pubmed_pmids=list(self.evidence.pubmed_pmids),
                evidence_summary=self.evidence.evidence_summary,
                evidence_quality=self.evidence.evidence_quality,
                known_concerns=list(self.evidence.known_concerns),
                known_benefits=list(self.evidence.known_benefits),
            ),
        )
```

- [ ] **Step 5: Run the packet schema tests**

```bash
uv run pytest tests/unit/infrastructure/validation/test_packet_schemas.py -v
```

Expected: all ~18 tests pass. If any fail, the error message will identify which integrity rule is broken; fix the model's validator.

- [ ] **Step 6: Run the full suite**

```bash
uv run pytest tests/ -q
```

Expected: all previous tests plus ~18 new packet-schema tests.

- [ ] **Step 7: Commit**

```bash
git add src/thedose/infrastructure/validation/ingredient_research_packet.py \
        tests/unit/infrastructure/ \
        tests/unit/infrastructure/validation/
git commit -m "$(cat <<'EOF'
feat: add Pydantic IngredientResearchPacketModel with integrity rules

Pydantic v2 model that validates research packets at the
infrastructure boundary. Enforces all nine integrity rules from the
spec:

1. schema_version == "1.0" (Literal type)
2. coverage_scope non-empty (min_length=1)
3. source ids unique within packet
4. every source_id reference resolves to a declared source
5. pubmed in scope -> evidence required
6. cosing in scope -> cosing regulatory_entry required
7. cir in scope -> cir regulatory_entry required
8. CAS checksum validation (delegates to domain CASNumber)
9. INCI name non-empty

Produces IngredientResearchPacketDTO via .to_dto() so the use case
stays free of Pydantic imports. This preserves the clean-architecture
layering: Pydantic lives in infrastructure/validation/, application
layer sees only plain dataclass DTOs.

Tests in tests/unit/infrastructure/validation/test_packet_schemas.py
cover every integrity rule as a separate failing case, plus the happy
path and the to_dto() conversion.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 8: Create Pydantic `ProductIntakePacketModel`

**Context:** Product intake is the fourth CLI command. It takes a file-based product packet — brand info, product metadata, INCI list with positions — and wraps the existing `IntakeProductUseCase`. This task adds the Pydantic validation layer. The use case itself is untouched.

**Files:**
- Create: `src/thedose/infrastructure/validation/product_intake_packet.py`
- Create: `tests/unit/infrastructure/validation/test_product_intake_packet.py`

**Important:** This task depends on `IntakeProductUseCase`'s existing signature. Read `src/thedose/application/intake_product.py` first to understand what it expects. The Pydantic model's `.to_dto()` must produce whatever the existing use case takes.

### Steps

- [ ] **Step 1: Read `IntakeProductUseCase` to understand its expected input**

```bash
cat src/thedose/application/intake_product.py
```

Note the `execute()` method signature. The Pydantic model's `.to_dto()` must produce a compatible input — either direct parameters or a DTO the use case already accepts.

- [ ] **Step 2: Write failing test for a valid product packet**

Create `tests/unit/infrastructure/validation/test_product_intake_packet.py`:

```python
"""Tests for the ProductIntakePacket Pydantic schema."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from thedose.infrastructure.validation.product_intake_packet import (
    ProductIntakePacketModel,
)


def _valid_product_packet() -> dict:
    return {
        "schema_version": "1.0",
        "brand": {
            "name": "Cerave",
            "website": "https://www.cerave.com",
        },
        "product": {
            "product_name": "Moisturizing Cream",
            "product_type": "leave_on",
            "format": "cream",
            "category": "moisturizer",
            "subcategory": None,
            "upc_barcode": None,
            "price": 19.99,
            "size": "16 oz",
        },
        "inci_string": "Water, Glycerin, Cetearyl Alcohol, Caprylic/Capric Triglyceride, Hyaluronic Acid, Ceramide NP, Phytosphingosine, Cholesterol, Sodium Lauroyl Lactylate, Carbomer, Dimethicone, Behentrimonium Methosulfate, Ethylhexylglycerin, Sodium Hyaluronate, Phenoxyethanol",
    }


class TestValidProductPacket:
    def test_parses(self) -> None:
        ProductIntakePacketModel.model_validate(_valid_product_packet())


class TestSchemaVersion:
    def test_rejects_v2(self) -> None:
        raw = _valid_product_packet()
        raw["schema_version"] = "2.0"

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)


class TestInciString:
    def test_rejects_empty_inci(self) -> None:
        raw = _valid_product_packet()
        raw["inci_string"] = ""

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)


class TestProductType:
    def test_rejects_unknown_product_type(self) -> None:
        raw = _valid_product_packet()
        raw["product"]["product_type"] = "not_a_type"

        with pytest.raises(ValidationError):
            ProductIntakePacketModel.model_validate(raw)
```

- [ ] **Step 3: Run the tests, verify they fail**

```bash
uv run pytest tests/unit/infrastructure/validation/test_product_intake_packet.py -v
```

Expected: `ImportError: cannot import name 'ProductIntakePacketModel'`.

- [ ] **Step 4: Create the Pydantic model**

Create `src/thedose/infrastructure/validation/product_intake_packet.py`. The exact `to_dto()` body depends on what `IntakeProductUseCase.execute()` expects — adapt accordingly. Skeleton:

```python
"""Pydantic v2 model for the ProductIntakePacket — file-based product intake."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from thedose.domain.products.value_objects import ProductFormat, ProductType


class BrandInfoModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    website: str | None = None


class ProductInfoModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_name: str
    product_type: ProductType
    format: ProductFormat | None = None
    category: str
    subcategory: str | None = None
    upc_barcode: str | None = None
    price: float | None = None
    size: str | None = None

    @field_validator("product_name")
    @classmethod
    def _non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("product_name must not be empty")
        return v


class ProductIntakePacketModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"]
    brand: BrandInfoModel
    product: ProductInfoModel
    inci_string: str = Field(min_length=1)

    @field_validator("inci_string")
    @classmethod
    def _inci_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("inci_string must not be empty or whitespace-only")
        return v

    def to_dto(self):
        """Convert to whatever IntakeProductUseCase.execute() accepts.

        IMPORTANT: this body must match the existing use case signature.
        Read src/thedose/application/intake_product.py to determine the
        exact shape — it may accept keyword arguments directly, or a
        dedicated ProductIntakeRequest dataclass. Adapt this method
        accordingly.
        """
        # EXAMPLE — ADAPT TO REAL USE CASE SIGNATURE:
        return {
            "brand_name": self.brand.name,
            "brand_website": self.brand.website,
            "product_name": self.product.product_name,
            "product_type": self.product.product_type,
            "format": self.product.format,
            "category": self.product.category,
            "subcategory": self.product.subcategory,
            "upc_barcode": self.product.upc_barcode,
            "price": self.product.price,
            "size": self.product.size,
            "inci_string": self.inci_string,
        }
```

**Adaptation note:** if `IntakeProductUseCase.execute` takes positional parameters like `execute(inci_string, name, brand, product_type)`, the `to_dto` method should return something the CLI can `**unpack` or pass directly. The plan assumes a dict is acceptable; if the use case signature differs, adjust the return type and the CLI wiring in Task 12 to match.

- [ ] **Step 5: Run the tests, verify they pass**

```bash
uv run pytest tests/unit/infrastructure/validation/test_product_intake_packet.py -v
```

Expected: all pass.

- [ ] **Step 6: Run the full suite**

```bash
uv run pytest tests/ -q
```

Expected: all pass.

- [ ] **Step 7: Commit**

```bash
git add src/thedose/infrastructure/validation/product_intake_packet.py \
        tests/unit/infrastructure/validation/test_product_intake_packet.py
git commit -m "$(cat <<'EOF'
feat: add Pydantic ProductIntakePacketModel for intake-product CLI

Symmetric with IngredientResearchPacketModel: file-based product
intake through a validated packet. Wraps the existing
IntakeProductUseCase without changing its signature.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 9: Generate and commit JSON schemas + sync test

**Context:** Claude Code needs to reference the Pydantic-generated JSON schema when producing packets. The schema file lives at `docs/schemas/ingredient_research_packet.schema.json` and is regenerated from the Pydantic model. A test enforces that the committed file matches the current model — if they diverge, CI fails.

**Files:**
- Create: `docs/schemas/ingredient_research_packet.schema.json`
- Create: `docs/schemas/product_intake_packet.schema.json`
- Create: `tests/unit/infrastructure/validation/test_schema_export_sync.py`

### Steps

- [ ] **Step 1: Create the docs/schemas directory**

```bash
mkdir -p docs/schemas
```

- [ ] **Step 2: Generate and commit the IngredientResearchPacket schema**

```bash
uv run python -c "
import json
from thedose.infrastructure.validation.ingredient_research_packet import IngredientResearchPacketModel
schema = IngredientResearchPacketModel.model_json_schema()
with open('docs/schemas/ingredient_research_packet.schema.json', 'w') as f:
    json.dump(schema, f, indent=2, sort_keys=True)
    f.write('\n')
print('wrote docs/schemas/ingredient_research_packet.schema.json')
"
```

- [ ] **Step 3: Generate and commit the ProductIntakePacket schema**

```bash
uv run python -c "
import json
from thedose.infrastructure.validation.product_intake_packet import ProductIntakePacketModel
schema = ProductIntakePacketModel.model_json_schema()
with open('docs/schemas/product_intake_packet.schema.json', 'w') as f:
    json.dump(schema, f, indent=2, sort_keys=True)
    f.write('\n')
print('wrote docs/schemas/product_intake_packet.schema.json')
"
```

- [ ] **Step 4: Write failing sync test**

Create `tests/unit/infrastructure/validation/test_schema_export_sync.py`:

```python
"""Enforces that committed JSON schemas stay in sync with the Pydantic models.

Run this test after modifying any Pydantic model — if it fails, regenerate
the schema file with:

    uv run python -c "
    import json
    from thedose.infrastructure.validation.ingredient_research_packet import (
        IngredientResearchPacketModel,
    )
    schema = IngredientResearchPacketModel.model_json_schema()
    with open('docs/schemas/ingredient_research_packet.schema.json', 'w') as f:
        json.dump(schema, f, indent=2, sort_keys=True)
        f.write('\\n')
    "
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from thedose.infrastructure.validation.ingredient_research_packet import (
    IngredientResearchPacketModel,
)
from thedose.infrastructure.validation.product_intake_packet import (
    ProductIntakePacketModel,
)


REPO_ROOT = Path(__file__).resolve().parents[4]


@pytest.mark.parametrize(
    ("model", "schema_path"),
    [
        (
            IngredientResearchPacketModel,
            REPO_ROOT / "docs/schemas/ingredient_research_packet.schema.json",
        ),
        (
            ProductIntakePacketModel,
            REPO_ROOT / "docs/schemas/product_intake_packet.schema.json",
        ),
    ],
)
def test_committed_schema_matches_pydantic_model(model, schema_path) -> None:
    """The committed JSON schema file must match the live Pydantic model.

    If this fails: the model has been changed but the schema file has
    not been regenerated. Run the regeneration one-liner in this file's
    docstring to fix.
    """
    assert schema_path.exists(), (
        f"{schema_path} is missing — generate it with the one-liner in "
        f"this file's docstring"
    )

    committed = json.loads(schema_path.read_text())
    current = model.model_json_schema()

    # Normalize both sides by round-tripping through json.dumps with the
    # same sort_keys setting, so irrelevant key-order differences don't
    # cause false failures.
    committed_normalized = json.dumps(committed, sort_keys=True)
    current_normalized = json.dumps(current, sort_keys=True)

    assert committed_normalized == current_normalized, (
        f"Committed schema at {schema_path} does not match the live "
        f"Pydantic model. Regenerate the schema file."
    )
```

- [ ] **Step 5: Run the sync test**

```bash
uv run pytest tests/unit/infrastructure/validation/test_schema_export_sync.py -v
```

Expected: both tests pass (schemas were just regenerated in Steps 2-3 and should match).

- [ ] **Step 6: Run the full suite**

```bash
uv run pytest tests/ -q
```

Expected: all pass.

- [ ] **Step 7: Commit**

```bash
git add docs/schemas/ \
        tests/unit/infrastructure/validation/test_schema_export_sync.py
git commit -m "$(cat <<'EOF'
feat: commit generated JSON schemas with sync enforcement

Commits the Pydantic-generated JSON schemas for both packet types
at docs/schemas/. A pytest test (test_schema_export_sync.py)
regenerates the schemas at runtime and diffs them against the
committed files — if they diverge, the test fails, preventing the
committed schemas from going stale.

Claude Code can read the committed schema files directly when
producing packets, ensuring output matches the contract.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 10: Create fixture packets

**Context:** Integration tests and CLI smoke tests need fixture packets on disk. Five fixtures cover the main scenarios. Stale-research scenarios are fabricated in-memory during individual tests rather than maintained as a separate fixture file.

**Files:**
- Create: `tests/fixtures/packets/glycerin_research.json`
- Create: `tests/fixtures/packets/partial_coverage_research.json`
- Create: `tests/fixtures/packets/invalid_version.json`
- Create: `tests/fixtures/packets/dangling_source_reference.json`
- Create: `tests/fixtures/packets/test_moisturizer_product.json`
- Create: `tests/unit/infrastructure/validation/test_fixture_packets.py`

### Steps

- [ ] **Step 1: Create the fixtures directory**

```bash
mkdir -p tests/fixtures/packets
```

- [ ] **Step 2: Write failing test that loads each fixture and expects the right outcome**

Create `tests/unit/infrastructure/validation/test_fixture_packets.py`:

```python
"""Smoke tests that load every committed fixture packet.

Valid fixtures must parse. Invalid fixtures must raise ValidationError
for the reason the filename suggests. This is the safety net that
catches fixture drift from schema changes.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from thedose.infrastructure.validation.ingredient_research_packet import (
    IngredientResearchPacketModel,
)
from thedose.infrastructure.validation.product_intake_packet import (
    ProductIntakePacketModel,
)


REPO_ROOT = Path(__file__).resolve().parents[4]
FIXTURES = REPO_ROOT / "tests/fixtures/packets"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


class TestValidFixtures:
    def test_glycerin_research_parses(self) -> None:
        IngredientResearchPacketModel.model_validate(_load("glycerin_research.json"))

    def test_partial_coverage_research_parses(self) -> None:
        """Partial coverage is valid at the schema level — the readiness gate
        is what blocks products with partial-coverage ingredients."""
        IngredientResearchPacketModel.model_validate(
            _load("partial_coverage_research.json")
        )

    def test_test_moisturizer_product_parses(self) -> None:
        ProductIntakePacketModel.model_validate(_load("test_moisturizer_product.json"))


class TestInvalidFixtures:
    def test_invalid_version_rejected(self) -> None:
        with pytest.raises(ValidationError, match="schema_version"):
            IngredientResearchPacketModel.model_validate(_load("invalid_version.json"))

    def test_dangling_source_reference_rejected(self) -> None:
        with pytest.raises(ValidationError, match="source_id"):
            IngredientResearchPacketModel.model_validate(
                _load("dangling_source_reference.json")
            )
```

- [ ] **Step 3: Run the test, verify it fails**

```bash
uv run pytest tests/unit/infrastructure/validation/test_fixture_packets.py -v
```

Expected: `FileNotFoundError` for each fixture.

- [ ] **Step 4: Create `glycerin_research.json`**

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
    "last_researched_at": "2026-04-09T14:32:00Z",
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
      "retrieved_at": "2026-04-09T14:32:00Z",
      "authority_level": "regulatory",
      "retrieval_method": "web_search"
    },
    {
      "id": "src-2",
      "source_type": "cir_report",
      "title": "CIR Safety Assessment: Glycerin (2019 re-review)",
      "url": "https://online.personalcarecouncil.org/ctfa-static/online/lists/cir-pdfs/FR659.pdf",
      "publication_date": "2019-05-01",
      "retrieved_at": "2026-04-09T14:32:00Z",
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
      "conditions": "Safe as used in cosmetics",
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

- [ ] **Step 5: Create `partial_coverage_research.json`**

Same as glycerin but with `coverage_scope: ["cosing"]` only and with the cir regulatory entry and src-2 removed. Also remove pubmed-specific evidence (because pubmed is no longer in coverage).

```json
{
  "schema_version": "1.0",
  "ingredient": {
    "inci_name": "PARTIAL INGREDIENT",
    "cas_number": "7732-18-5",
    "common_names": [],
    "chemical_formula": null,
    "ingredient_class": null
  },
  "coverage_scope": ["cosing"],
  "research_metadata": {
    "last_researched_at": "2026-04-09T14:32:00Z",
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
      "title": "CosIng partial entry",
      "url": "https://ec.europa.eu/growth/tools-databases/cosing/example",
      "publication_date": "2024-01-15",
      "retrieved_at": "2026-04-09T14:32:00Z",
      "authority_level": "regulatory",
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
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": [],
    "evidence_summary": null,
    "evidence_quality": "none",
    "known_concerns": [],
    "known_benefits": []
  }
}
```

- [ ] **Step 6: Create `invalid_version.json`**

```json
{
  "schema_version": "2.0",
  "ingredient": {
    "inci_name": "GLYCERIN",
    "cas_number": "56-81-5",
    "common_names": [],
    "chemical_formula": null,
    "ingredient_class": null
  },
  "coverage_scope": ["cosing"],
  "research_metadata": {
    "last_researched_at": "2026-04-09T14:32:00Z",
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
      "title": "x",
      "url": "https://example.com",
      "publication_date": null,
      "retrieved_at": "2026-04-09T14:32:00Z",
      "authority_level": "regulatory",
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
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": [],
    "evidence_summary": null,
    "evidence_quality": "none",
    "known_concerns": [],
    "known_benefits": []
  }
}
```

- [ ] **Step 7: Create `dangling_source_reference.json`**

Same shape as glycerin but the `regulatory_entries[0].source_id` is `src-ghost` which isn't declared in `sources`.

```json
{
  "schema_version": "1.0",
  "ingredient": {
    "inci_name": "DANGLING",
    "cas_number": "56-81-5",
    "common_names": [],
    "chemical_formula": null,
    "ingredient_class": null
  },
  "coverage_scope": ["cosing"],
  "research_metadata": {
    "last_researched_at": "2026-04-09T14:32:00Z",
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
      "title": "x",
      "url": "https://example.com",
      "publication_date": null,
      "retrieved_at": "2026-04-09T14:32:00Z",
      "authority_level": "regulatory",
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
      "source_id": "src-ghost"
    }
  ],
  "safety_thresholds": [],
  "byproducts": [],
  "evidence": {
    "pubmed_pmids": [],
    "evidence_summary": null,
    "evidence_quality": "none",
    "known_concerns": [],
    "known_benefits": []
  }
}
```

- [ ] **Step 8: Create `test_moisturizer_product.json`**

```json
{
  "schema_version": "1.0",
  "brand": {
    "name": "Test Brand",
    "website": null
  },
  "product": {
    "product_name": "Test Moisturizer",
    "product_type": "leave_on",
    "format": "cream",
    "category": "moisturizer",
    "subcategory": null,
    "upc_barcode": null,
    "price": 19.99,
    "size": "2 oz"
  },
  "inci_string": "Water, Glycerin, Cetearyl Alcohol"
}
```

- [ ] **Step 9: Run the fixture tests**

```bash
uv run pytest tests/unit/infrastructure/validation/test_fixture_packets.py -v
```

Expected: all 5 tests pass.

- [ ] **Step 10: Run the full suite**

```bash
uv run pytest tests/ -q
```

Expected: all pass.

- [ ] **Step 11: Commit**

```bash
git add tests/fixtures/packets/ \
        tests/unit/infrastructure/validation/test_fixture_packets.py
git commit -m "$(cat <<'EOF'
test: add fixture packets covering valid and invalid scenarios

Five fixture files exercise the packet validation surface:
- glycerin_research.json: canonical valid packet (cosing+cir+pubmed)
- partial_coverage_research.json: valid but scope=[cosing] only
- invalid_version.json: schema_version=2.0 (rejected)
- dangling_source_reference.json: source_id not in sources (rejected)
- test_moisturizer_product.json: valid product intake packet

Each fixture has a dedicated test that either asserts it parses or
asserts it raises with the right error pattern. This is the safety
net that catches fixture drift when the schema changes.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 11: Create `cli/output.py` formatters with golden-string tests

**Context:** The CLI needs human-readable output for `ImportReport`, `ReadinessReport`, `SafetyAssessment`, and `ValidationError`. These formatters are pure functions operating on dataclasses — no click, no sys.exit, no I/O. That makes them trivially testable with golden-string assertions.

**Files:**
- Create: `src/thedose/cli/output.py`
- Create: `tests/unit/cli/test_output_formatters.py`

### Steps

- [ ] **Step 1: Write failing tests for the formatters**

Create `tests/unit/cli/test_output_formatters.py`:

```python
"""Golden-string tests for CLI output formatters.

Formatters are pure functions that accept dataclasses and return
human-readable strings. No I/O, no click, no sys.exit. This makes
them cheap to test and means the CLI command handlers are thin
wrappers that just compute strings and print them.
"""

from __future__ import annotations

from datetime import UTC, datetime

from thedose.application.assess_product import (
    BlockingReason,
    ReadinessReport,
    WarningReason,
)
from thedose.application.import_ingredient_research import ImportReport
from thedose.cli.output import (
    format_import_report,
    format_readiness_report,
    format_validation_errors,
)
from thedose.domain.ingredients.value_objects import ResearchScope


class TestFormatImportReport:
    def test_new_ingredient_report(self) -> None:
        report = ImportReport(
            ingredient_id="ing-abc",
            inci_name="GLYCERIN",
            was_new=True,
            replaced=False,
            new_coverage_scope=[ResearchScope.cosing, ResearchScope.cir],
            previous_coverage_scope=None,
            sources_written=2,
            regulatory_entries_written=2,
            safety_thresholds_written=0,
            byproducts_written=0,
            last_researched_at=datetime(2026, 4, 9, 14, 32, tzinfo=UTC),
            previous_last_researched_at=None,
            imported_at=datetime(2026, 4, 9, 14, 33, tzinfo=UTC),
        )

        output = format_import_report(report)

        assert "GLYCERIN" in output
        assert "new" in output.lower()
        assert "cosing" in output
        assert "cir" in output
        assert "2" in output  # sources_written

    def test_replaced_ingredient_shows_previous_state(self) -> None:
        report = ImportReport(
            ingredient_id="ing-abc",
            inci_name="GLYCERIN",
            was_new=False,
            replaced=True,
            new_coverage_scope=[ResearchScope.cosing, ResearchScope.cir],
            previous_coverage_scope=[ResearchScope.cosing],
            sources_written=2,
            regulatory_entries_written=2,
            safety_thresholds_written=0,
            byproducts_written=0,
            last_researched_at=datetime(2026, 4, 9, 14, 32, tzinfo=UTC),
            previous_last_researched_at=datetime(2026, 1, 15, tzinfo=UTC),
            imported_at=datetime(2026, 4, 9, 14, 33, tzinfo=UTC),
        )

        output = format_import_report(report)

        assert "replaced" in output.lower()
        assert "2026-01-15" in output
        assert "previously" in output.lower()


class TestFormatReadinessReport:
    def test_ready_with_no_issues(self) -> None:
        report = ReadinessReport(
            product_id="prod-001",
            ready=True,
            blocking_reasons=[],
            warning_reasons=[],
            estimated_outcome=None,
        )

        output = format_readiness_report(report)

        assert "READY" in output
        assert "prod-001" in output

    def test_not_ready_with_blocking(self) -> None:
        report = ReadinessReport(
            product_id="prod-001",
            ready=False,
            blocking_reasons=[
                BlockingReason(
                    ingredient_id="ing-1",
                    ingredient_name="CETEARYL ALCOHOL",
                    reason="coverage_incomplete: missing ['cir']",
                ),
                BlockingReason(
                    ingredient_id="ing-2",
                    ingredient_name="CERAMIDE NP",
                    reason="no_research_imported",
                ),
            ],
            warning_reasons=[],
            estimated_outcome="blocked until 2 ingredients are researched",
        )

        output = format_readiness_report(report)

        assert "NOT READY" in output
        assert "CETEARYL ALCOHOL" in output
        assert "CERAMIDE NP" in output
        assert "coverage_incomplete" in output
        assert "no_research_imported" in output
        assert "missing" in output

    def test_ready_with_warnings(self) -> None:
        report = ReadinessReport(
            product_id="prod-001",
            ready=True,
            blocking_reasons=[],
            warning_reasons=[
                WarningReason(
                    ingredient_id="ing-1",
                    ingredient_name="GLYCERIN",
                    reason="research_stale",
                ),
            ],
            estimated_outcome=None,
        )

        output = format_readiness_report(report)

        assert "READY" in output
        assert "GLYCERIN" in output
        assert "research_stale" in output


class TestFormatValidationErrors:
    def test_validation_errors_show_field_paths(self) -> None:
        from pydantic import ValidationError

        from thedose.infrastructure.validation.ingredient_research_packet import (
            IngredientResearchPacketModel,
        )

        try:
            IngredientResearchPacketModel.model_validate({"schema_version": "2.0"})
        except ValidationError as e:
            output = format_validation_errors(e)
            assert "schema_version" in output.lower() or "1.0" in output
```

- [ ] **Step 2: Run the test, verify it fails**

```bash
uv run pytest tests/unit/cli/test_output_formatters.py -v
```

Expected: `ImportError: cannot import name 'format_import_report' from 'thedose.cli.output'`.

- [ ] **Step 3: Create the formatters module**

Create `src/thedose/cli/output.py`:

```python
"""CLI output formatters.

Pure functions that convert application-layer dataclasses to
human-readable strings. No I/O, no click, no sys.exit — the CLI
command handlers wrap these with click.echo() and exit-code logic.
"""

from __future__ import annotations

from pydantic import ValidationError

from thedose.application.assess_product import (
    BlockingReason,
    ReadinessReport,
    WarningReason,
)
from thedose.application.import_ingredient_research import ImportReport
from thedose.domain.assessments.entities import SafetyAssessment
from thedose.domain.ingredients.value_objects import ResearchScope


def format_import_report(report: ImportReport) -> str:
    """Format an ImportReport as a multi-line confirmation message."""
    lines: list[str] = []

    status = "New ingredient" if report.was_new else "Replaced research"
    lines.append(f"[OK] {status}: {report.inci_name} ({report.ingredient_id})")

    new_scope = ", ".join(s.value for s in report.new_coverage_scope)
    if report.replaced and report.previous_coverage_scope is not None:
        prev_scope = ", ".join(s.value for s in report.previous_coverage_scope)
        lines.append(f"  Coverage: {new_scope}  (previously: {prev_scope})")
    else:
        lines.append(f"  Coverage: {new_scope}")

    lines.append(
        f"  Sources: {report.sources_written} new  |  "
        f"Regulatory entries: {report.regulatory_entries_written}  |  "
        f"Thresholds: {report.safety_thresholds_written}  |  "
        f"Byproducts: {report.byproducts_written}"
    )

    lines.append(
        f"  Last researched: {report.last_researched_at.isoformat()}"
    )

    if report.replaced and report.previous_last_researched_at is not None:
        lines.append(
            f"  Previously researched: "
            f"{report.previous_last_researched_at.date().isoformat()}"
        )

    return "\n".join(lines)


def format_readiness_report(report: ReadinessReport) -> str:
    """Format a ReadinessReport with per-ingredient blocking/warning detail."""
    lines: list[str] = []

    status = "READY" if report.ready else "NOT READY"
    summary = (
        f"({len(report.blocking_reasons)} blocking, "
        f"{len(report.warning_reasons)} warning)"
    )
    lines.append(f"Product {report.product_id}: {status} {summary}")

    if report.blocking_reasons:
        lines.append("")
        lines.append("  Blocking:")
        for br in report.blocking_reasons:
            lines.append(f"    [X] {br.ingredient_name} ({br.ingredient_id})")
            lines.append(f"        reason: {br.reason}")

    if report.warning_reasons:
        lines.append("")
        lines.append("  Warnings:")
        for wr in report.warning_reasons:
            lines.append(f"    [!] {wr.ingredient_name} ({wr.ingredient_id})")
            lines.append(f"        reason: {wr.reason}")

    if report.estimated_outcome is not None:
        lines.append("")
        lines.append(f"  Estimated outcome: {report.estimated_outcome}")

    return "\n".join(lines)


def format_assessment_summary(assessment: SafetyAssessment) -> str:
    """Format a SafetyAssessment draft as a human-readable summary."""
    lines: list[str] = []
    lines.append(
        f"[OK] Assessment created (ID: {assessment.id})"
    )
    lines.append(f"  Composite tier:    {assessment.composite_tier.value}")
    lines.append(f"  Confidence:        {assessment.confidence_level.value}")
    lines.append(
        f"  Coverage:          "
        f"{assessment.trust_metadata.jurisdictions_checked}/"
        f"{assessment.trust_metadata.jurisdictions_total} jurisdictions"
    )
    lines.append(f"  Source count:      {assessment.trust_metadata.source_count}")
    lines.append(f"  Status:            {assessment.status.value}")
    if assessment.trust_metadata.assessment_scope_note:
        lines.append(
            f"  Scope note:        {assessment.trust_metadata.assessment_scope_note}"
        )
    return "\n".join(lines)


def format_validation_errors(error: ValidationError) -> str:
    """Format a Pydantic ValidationError as a multi-line error message."""
    lines: list[str] = ["[X] Invalid packet:"]
    for err in error.errors():
        loc = ".".join(str(p) for p in err["loc"])
        msg = err["msg"]
        lines.append(f"    {loc}: {msg}")
    return "\n".join(lines)
```

- [ ] **Step 4: Run the formatter tests**

```bash
uv run pytest tests/unit/cli/test_output_formatters.py -v
```

Expected: all pass.

- [ ] **Step 5: Run the full suite**

```bash
uv run pytest tests/ -q
```

Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add src/thedose/cli/output.py \
        tests/unit/cli/test_output_formatters.py
git commit -m "$(cat <<'EOF'
feat: add CLI output formatters with golden-string tests

Four pure-function formatters in src/thedose/cli/output.py:
- format_import_report: ImportReport -> human-readable confirmation
- format_readiness_report: ReadinessReport with per-ingredient detail
- format_assessment_summary: SafetyAssessment draft summary
- format_validation_errors: Pydantic ValidationError -> multi-line

These are deliberately decoupled from click and sys — the CLI
command handlers in __main__.py wrap them with click.echo and
exit-code logic. Separation makes the formatters trivially testable
with golden-string assertions.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 12: Wire the four CLI commands in `__main__.py`

**Context:** The composition root lives in `__main__.py`. Each command opens a session via `session_scope`, wires repos and use cases against that session, executes, formats the result, and exits with the right code. The stub already exists from an earlier commit; this task fills in the commands.

**Files:**
- Modify: `src/thedose/cli/__main__.py`

### Steps

- [ ] **Step 1: Rewrite `__main__.py` with all four commands**

Replace the existing stub content with:

```python
"""TheDose CLI entry point.

Four user-facing commands:
- intake-product <file>: create a product record from a packet
- import-research <file>: import an ingredient research packet
- readiness <product-id>: check whether a product is ready for assessment
- assess <product-id>: run a safety assessment (refuses if not ready)

The composition root wires repos and use cases against a session
opened via session_scope(), which is the single transaction boundary.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from pydantic import ValidationError

from thedose.application.assess_product import (
    AssessProductUseCase,
    NotReadyError,
)
from thedose.application.import_ingredient_research import (
    IdentityConflictError,
    ImportIngredientResearchUseCase,
)
from thedose.application.intake_product import IntakeProductUseCase
from thedose.cli.output import (
    format_assessment_summary,
    format_import_report,
    format_readiness_report,
    format_validation_errors,
)
from thedose.infrastructure.persistence.database import session_scope
from thedose.infrastructure.persistence.repositories.assessment_repo import (
    SQLAlchemyAssessmentRepository,
)
from thedose.infrastructure.persistence.repositories.brand_repo import (
    SQLAlchemyBrandRepository,
)
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.product_repo import (
    SQLAlchemyProductRepository,
)
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
)
from thedose.infrastructure.validation.ingredient_research_packet import (
    IngredientResearchPacketModel,
)
from thedose.infrastructure.validation.product_intake_packet import (
    ProductIntakePacketModel,
)


@click.group()
@click.version_option(package_name="thedose")
def cli() -> None:
    """TheDose — dose-contextualized consumer product safety CLI."""


# --------------------------------------------------------------------------- #
# intake-product
# --------------------------------------------------------------------------- #
@cli.command("intake-product")
@click.argument(
    "file",
    type=click.Path(exists=True, path_type=Path, dir_okay=False),
)
def intake_product(file: Path) -> None:
    """Intake a product from a JSON packet file.

    Validates the packet, wires the IntakeProductUseCase, and creates
    a product record. Prints the resulting product id on success.
    """
    try:
        raw = json.loads(file.read_text())
        packet = ProductIntakePacketModel.model_validate(raw)
    except (json.JSONDecodeError, ValidationError) as exc:
        if isinstance(exc, ValidationError):
            click.echo(format_validation_errors(exc), err=True)
        else:
            click.echo(f"[X] Cannot read packet: {exc}", err=True)
        sys.exit(1)

    dto = packet.to_dto()

    with session_scope() as session:
        use_case = IntakeProductUseCase(
            product_repo=SQLAlchemyProductRepository(session),
            brand_repo=SQLAlchemyBrandRepository(session),
            ingredient_repo=SQLAlchemyIngredientRepository(session),
        )
        # IMPORTANT: adapt the call signature to whatever
        # IntakeProductUseCase.execute() actually accepts. If it takes
        # kwargs, use **dto. If it takes a request object, construct it
        # here. If it takes positional args, unpack accordingly.
        result = use_case.execute(**dto)

    click.echo(f"[OK] Product created: {result.id}  ({result.product_name})")


# --------------------------------------------------------------------------- #
# import-research
# --------------------------------------------------------------------------- #
@cli.command("import-research")
@click.argument(
    "file",
    type=click.Path(exists=True, path_type=Path, dir_okay=False),
)
def import_research(file: Path) -> None:
    """Import an ingredient research packet produced by Claude Code."""
    try:
        raw = json.loads(file.read_text())
        packet = IngredientResearchPacketModel.model_validate(raw)
    except (json.JSONDecodeError, ValidationError) as exc:
        if isinstance(exc, ValidationError):
            click.echo(format_validation_errors(exc), err=True)
        else:
            click.echo(f"[X] Cannot read packet: {exc}", err=True)
        sys.exit(1)

    dto = packet.to_dto()

    with session_scope() as session:
        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
        )
        try:
            report = use_case.execute(dto)
        except IdentityConflictError as exc:
            click.echo(f"[X] Identity conflict: {exc}", err=True)
            sys.exit(3)

    click.echo(format_import_report(report))


# --------------------------------------------------------------------------- #
# readiness
# --------------------------------------------------------------------------- #
@cli.command()
@click.argument("product_id")
def readiness(product_id: str) -> None:
    """Check whether a product is ready for assessment."""
    with session_scope() as session:
        use_case = AssessProductUseCase(
            product_repo=SQLAlchemyProductRepository(session),
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            assessment_repo=SQLAlchemyAssessmentRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
        )
        try:
            report = use_case.check_readiness(product_id)
        except ValueError as exc:
            click.echo(f"[X] {exc}", err=True)
            sys.exit(1)

    click.echo(format_readiness_report(report))
    sys.exit(0 if report.ready else 2)


# --------------------------------------------------------------------------- #
# assess
# --------------------------------------------------------------------------- #
@cli.command()
@click.argument("product_id")
def assess(product_id: str) -> None:
    """Run a safety assessment for a product. Refuses if readiness is blocked."""
    with session_scope() as session:
        use_case = AssessProductUseCase(
            product_repo=SQLAlchemyProductRepository(session),
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            assessment_repo=SQLAlchemyAssessmentRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
        )
        try:
            assessment = use_case.execute(product_id)
        except NotReadyError as exc:
            click.echo(format_readiness_report(exc.report), err=True)
            click.echo(
                f"\n[X] Refusing to assess: "
                f"{len(exc.report.blocking_reasons)} blocking issues",
                err=True,
            )
            sys.exit(2)
        except ValueError as exc:
            click.echo(f"[X] {exc}", err=True)
            sys.exit(1)

    click.echo(format_assessment_summary(assessment))


if __name__ == "__main__":
    cli()
```

- [ ] **Step 2: Verify the CLI structure is valid**

```bash
uv run thedose --help
```

Expected output: usage line plus the four commands listed.

```bash
uv run thedose intake-product --help
uv run thedose import-research --help
uv run thedose readiness --help
uv run thedose assess --help
```

Each should show its own help without errors.

- [ ] **Step 3: Run the full test suite**

```bash
uv run pytest tests/ -q
```

Expected: all previous tests still pass. The existing `test_cli_smoke.py` tests for `--help` should still pass against the new structure.

- [ ] **Step 4: Commit**

```bash
git add src/thedose/cli/__main__.py
git commit -m "$(cat <<'EOF'
feat: wire four CLI commands via session_scope composition root

Fills in the CLI stub with four commands:
- intake-product <file>
- import-research <file>
- readiness <product-id>
- assess <product-id>

Each command opens a session via session_scope() (the single
transaction boundary), wires the relevant repos and use case,
executes, formats the result with cli/output helpers, and exits
with the right code:

- 0: success
- 1: user-fixable validation or input error
- 2: readiness blocked
- 3: identity conflict

The assess command catches NotReadyError and prints the full
readiness report so Jin sees exactly what needs more research.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 13: CLI end-to-end smoke test against a real temp DB

**Context:** The existing `test_cli_smoke.py` only verifies `--help` exits 0. This task adds a real end-to-end test that exercises each command against a fresh Alembic-migrated temp SQLite, proving the composition root wires up correctly and commands actually work. Per Jin's Section 5 review: "at least one CLI test should exercise the real command path on a temp DB".

**Files:**
- Modify: `tests/unit/cli/test_cli_smoke.py`

### Steps

- [ ] **Step 1: Write the end-to-end test**

Append to `tests/unit/cli/test_cli_smoke.py`:

```python
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner


REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURES = REPO_ROOT / "tests/fixtures/packets"


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    """Create a fresh Alembic-migrated temp SQLite and set DATABASE_URL."""
    db_path = tmp_path / "smoke.db"
    db_url = f"sqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", db_url)

    # Run alembic upgrade against the temp DB.
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    result = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"alembic upgrade failed:\nstdout: {result.stdout}\nstderr: {result.stderr}"
    )

    yield db_path


def _run_cli(args: list[str]) -> subprocess.CompletedProcess:
    """Run the thedose CLI in a subprocess and return the result.

    We use subprocess rather than CliRunner here because the CLI opens
    its own session via session_scope, and CliRunner's in-process
    invocation can leave state bleed between commands. Subprocess gives
    full isolation per command.
    """
    return subprocess.run(
        ["uv", "run", "thedose", *args],
        cwd=REPO_ROOT,
        env={**os.environ, "DATABASE_URL": os.environ["DATABASE_URL"]},
        capture_output=True,
        text=True,
    )


class TestEndToEndCli:
    def test_intake_import_readiness_assess_sequence(self, temp_db) -> None:
        """Full happy path: intake a product, import research for its
        ingredient, check readiness, run assess."""

        # Step 1: intake-product
        # The test_moisturizer_product.json fixture has a 3-ingredient INCI
        # (Water, Glycerin, Cetearyl Alcohol). We'll only import research
        # for Glycerin, so this will test the blocked case for the other two.
        result = _run_cli(
            ["intake-product", str(FIXTURES / "test_moisturizer_product.json")]
        )
        assert result.returncode == 0, (
            f"intake-product failed:\nstdout: {result.stdout}\nstderr: {result.stderr}"
        )
        assert "Product created" in result.stdout
        # Extract product id from stdout (format: "Product created: <id>  (Name)")
        product_id = result.stdout.split("Product created:")[1].split()[0].strip()

        # Step 2: import-research for Glycerin
        result = _run_cli(
            ["import-research", str(FIXTURES / "glycerin_research.json")]
        )
        assert result.returncode == 0
        assert "GLYCERIN" in result.stdout
        assert "New ingredient" in result.stdout or "Replaced" in result.stdout

        # Step 3: readiness — should be NOT READY because Water and
        # Cetearyl Alcohol have no research imported
        result = _run_cli(["readiness", product_id])
        assert result.returncode == 2, (
            f"readiness should exit 2 when blocked, got {result.returncode}:\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )
        assert "NOT READY" in result.stdout
        assert "no_research_imported" in result.stdout

        # Step 4: assess — should also refuse with exit 2
        result = _run_cli(["assess", product_id])
        assert result.returncode == 2
        assert "Refusing to assess" in result.stderr or "NOT READY" in result.stderr


class TestInvalidPacketExits1:
    def test_import_invalid_version_exits_1(self, temp_db) -> None:
        result = _run_cli(
            ["import-research", str(FIXTURES / "invalid_version.json")]
        )
        assert result.returncode == 1
        assert "schema_version" in result.stderr.lower() or "1.0" in result.stderr


class TestHelp:
    def test_each_command_help(self) -> None:
        runner = CliRunner()

        from thedose.cli.__main__ import cli

        for command in ["intake-product", "import-research", "readiness", "assess"]:
            result = runner.invoke(cli, [command, "--help"])
            assert result.exit_code == 0, (
                f"{command} --help failed: {result.output}"
            )
            assert "Usage:" in result.output
```

- [ ] **Step 2: Run the CLI smoke tests**

```bash
uv run pytest tests/unit/cli/ -v
```

Expected: all existing smoke tests plus the new end-to-end tests pass. If the subprocess invocation is flaky (e.g., temp DB race), debug by inspecting captured stdout/stderr — they're included in every assertion message.

- [ ] **Step 3: Run the full suite**

```bash
uv run pytest tests/ -q
```

Expected: all pass.

- [ ] **Step 4: Commit**

```bash
git add tests/unit/cli/test_cli_smoke.py
git commit -m "$(cat <<'EOF'
test: add CLI end-to-end smoke tests on real temp DB

Extends test_cli_smoke.py with real command-path tests that exercise
the CLI against a fresh Alembic-migrated temp SQLite:

- test_intake_import_readiness_assess_sequence: full happy path
  proving intake-product -> import-research -> readiness -> assess
  wires up correctly, and that the blocked-readiness path exits 2
- test_import_invalid_version_exits_1: invalid packet exits 1
- test_each_command_help: every command responds to --help

Uses subprocess for the end-to-end tests (rather than CliRunner) to
get full session isolation between commands. The temp_db fixture
runs alembic upgrade against a per-test temp SQLite file.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 14: Integration tests for the full import-and-assess flow and session atomicity

**Context:** Four integration tests exercising the full pipeline with a real SQLite and fixture packets. The session atomicity test is the most important one — it proves the session_scope + no-eager-commit invariant actually holds under failure.

**Files:**
- Create: `tests/integration/test_import_and_assess_flow.py`
- Create: `tests/integration/test_session_atomicity.py`

### Steps

- [ ] **Step 1: Write `test_import_and_assess_flow.py`**

Create `tests/integration/test_import_and_assess_flow.py`:

```python
"""End-to-end integration tests for the packet-based pipeline.

Uses a real in-memory SQLite with the Alembic schema applied via
Base.metadata.create_all (faster than running migrations per test).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.application.assess_product import (
    AssessProductUseCase,
    NotReadyError,
)
from thedose.application.import_ingredient_research import (
    ImportIngredientResearchUseCase,
)
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.repositories.assessment_repo import (
    SQLAlchemyAssessmentRepository,
)
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.product_repo import (
    SQLAlchemyProductRepository,
)
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
)
from thedose.infrastructure.validation.ingredient_research_packet import (
    IngredientResearchPacketModel,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests/fixtures/packets"


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def _load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def _import(session: Session, fixture_name: str) -> None:
    packet = IngredientResearchPacketModel.model_validate(
        _load_fixture(fixture_name)
    )
    use_case = ImportIngredientResearchUseCase(
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        source_repo=SQLAlchemySourceRepository(session),
    )
    use_case.execute(packet.to_dto())
    session.commit()


class TestFullFlow:
    def test_import_creates_ingredient_with_full_payload(
        self, session: Session
    ) -> None:
        _import(session, "glycerin_research.json")

        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(
            _make_inci_name("GLYCERIN")
        )

        assert ingredient is not None
        assert str(ingredient.inci_name) == "GLYCERIN"
        assert ingredient.coverage_scope != []
        assert len(ingredient.regulatory_entries) == 2
        assert ingredient.last_researched_at is not None
        assert ingredient.imported_at is not None


class TestReplaceCycle:
    def test_reimport_replaces_research_payload(self, session: Session) -> None:
        """Import glycerin twice with different content, verify REPLACE."""
        _import(session, "glycerin_research.json")

        ing_repo = SQLAlchemyIngredientRepository(session)
        first = ing_repo.find_by_inci_name(_make_inci_name("GLYCERIN"))
        assert first is not None
        original_id = first.id

        # Import again with partial coverage — this will reset the payload
        # to just cosing and keep the id.
        packet_dict = _load_fixture("partial_coverage_research.json")
        # Rewrite inci_name so it matches the existing ingredient
        packet_dict["ingredient"]["inci_name"] = "GLYCERIN"
        packet = IngredientResearchPacketModel.model_validate(packet_dict)

        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
        )
        report = use_case.execute(packet.to_dto())
        session.commit()

        assert report.was_new is False
        assert report.replaced is True
        assert report.ingredient_id == original_id

        reloaded = ing_repo.get_by_id(original_id)
        assert reloaded is not None
        assert len(reloaded.coverage_scope) == 1  # only cosing now
        assert len(reloaded.regulatory_entries) == 1  # replaced, not appended


class TestBlockedAssessment:
    def test_execute_raises_not_ready_for_stub_ingredients(
        self, session: Session
    ) -> None:
        """A product with no imported research for its ingredients blocks assess."""
        # This test needs a product with at least one ingredient that
        # doesn't have imported research. The simplest way: create a
        # stub ingredient and a product linking to it directly, without
        # going through import-research.
        from datetime import UTC, datetime

        from thedose.domain.ingredients.entities import Ingredient
        from thedose.domain.ingredients.value_objects import (
            CASNumber,
            INCIName,
        )
        from thedose.domain.products.entities import Product, ProductIngredient
        from thedose.domain.products.value_objects import (
            ConcentrationMethod,
            ConcentrationRange,
            ProductFormat,
            ProductType,
        )

        ing_repo = SQLAlchemyIngredientRepository(session)
        prod_repo = SQLAlchemyProductRepository(session)

        stub = Ingredient(
            id="ing-stub",
            cas_number=CASNumber("7732-18-5"),
            inci_name=INCIName("TEST STUB"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        ing_repo.save(stub)

        product = Product(
            id="prod-blocked",
            brand_id=None,
            product_name="Blocked Product",
            upc_barcode=None,
            category="test",
            subcategory=None,
            product_type=ProductType.leave_on,
            format=ProductFormat.cream,
            price=None,
            size=None,
            price_per_oz=None,
            purchase_urls=[],
            ingredients=[
                ProductIngredient(
                    product_id="prod-blocked",
                    ingredient_id="ing-stub",
                    inci_position=1,
                    concentration=ConcentrationRange(min_pct=50.0, max_pct=80.0),
                    concentration_method=ConcentrationMethod.inci_position,
                    exceeds_threshold=False,
                    threshold_applied=None,
                ),
            ],
            inci_source_url=None,
            inci_verified_date=None,
            formulation_version=1,
            brand_claims=[],
        )
        prod_repo.save(product)
        session.commit()

        assess_uc = AssessProductUseCase(
            product_repo=prod_repo,
            ingredient_repo=ing_repo,
            assessment_repo=SQLAlchemyAssessmentRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
        )

        with pytest.raises(NotReadyError) as excinfo:
            assess_uc.execute("prod-blocked")

        assert "prod-blocked" in str(excinfo.value) or excinfo.value.product_id == "prod-blocked"
        assert any(
            "no_research_imported" in br.reason
            for br in excinfo.value.report.blocking_reasons
        )


def _make_inci_name(name: str):
    from thedose.domain.ingredients.value_objects import INCIName
    return INCIName(name)
```

- [ ] **Step 2: Write `test_session_atomicity.py`**

Create `tests/integration/test_session_atomicity.py`:

```python
"""Integration test: partial imports must not survive a rollback.

This is the test that proves the session_scope + no-eager-commit
discipline actually holds. It works by artificially making the
import use case raise midway through, then verifying that zero
writes are visible in a new session.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from thedose.application.import_ingredient_research import (
    ImportIngredientResearchUseCase,
)
from thedose.infrastructure.persistence.database import session_scope
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.ingredient import IngredientModel
from thedose.infrastructure.persistence.models.source import SourceModel
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
)
from thedose.infrastructure.validation.ingredient_research_packet import (
    IngredientResearchPacketModel,
)

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests/fixtures/packets"


@pytest.fixture()
def factory():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


def test_failed_import_leaves_no_partial_writes(factory) -> None:
    """If the use case raises midway through writing, the session_scope
    must roll back the transaction and leave zero rows.

    We inject a failure by patching the mapper's to_model to raise on
    the second call, simulating an error after some sources have been
    written but before the ingredient's save() completes.
    """
    packet = IngredientResearchPacketModel.model_validate(
        json.loads((FIXTURES / "glycerin_research.json").read_text())
    )
    dto = packet.to_dto()

    # Attempt the import inside a session_scope that should rollback.
    with pytest.raises(RuntimeError, match="injected failure"):
        with session_scope(factory=factory) as session:
            source_repo = SQLAlchemySourceRepository(session)
            ingredient_repo = SQLAlchemyIngredientRepository(session)

            # Patch the ingredient mapper to raise on the save() call.
            import thedose.infrastructure.persistence.mappers.ingredient_mapper as mapper

            original_to_model = mapper.to_model
            call_count = {"n": 0}

            def flaky_to_model(entity):
                call_count["n"] += 1
                if call_count["n"] >= 1:
                    raise RuntimeError("injected failure")
                return original_to_model(entity)

            with patch.object(mapper, "to_model", flaky_to_model):
                use_case = ImportIngredientResearchUseCase(
                    ingredient_repo=ingredient_repo,
                    source_repo=source_repo,
                )
                use_case.execute(dto)

    # Verify zero rows in a fresh session.
    with factory() as verify:
        ingredient_count = verify.query(IngredientModel).count()
        source_count = verify.query(SourceModel).count()
        assert ingredient_count == 0, (
            f"Expected 0 ingredients after rollback, found {ingredient_count}"
        )
        assert source_count == 0, (
            f"Expected 0 sources after rollback, found {source_count}"
        )
```

- [ ] **Step 3: Run the integration tests**

```bash
uv run pytest tests/integration/test_import_and_assess_flow.py tests/integration/test_session_atomicity.py -v
```

Expected: all four integration tests pass. If `test_session_atomicity` fails (rows survive the rollback), it means some repo is still committing eagerly — go back to Task 1's grep and find the straggler.

- [ ] **Step 4: Run the full suite**

```bash
uv run pytest tests/ -q
```

Expected: complete green run. Total tests should be approximately **240-250** passing.

- [ ] **Step 5: Commit**

```bash
git add tests/integration/test_import_and_assess_flow.py \
        tests/integration/test_session_atomicity.py
git commit -m "$(cat <<'EOF'
test: add integration tests for import flow and session atomicity

Four integration tests exercising the packet-based pipeline against
a real in-memory SQLite:

- test_import_creates_ingredient_with_full_payload: happy path,
  verifies an imported packet lands in the DB with all sub-entities
- test_reimport_replaces_research_payload: import twice with
  different content, verifies REPLACE atomicity (id preserved,
  sub-entities swapped, not appended)
- test_execute_raises_not_ready_for_stub_ingredients: product with
  stub ingredients raises NotReadyError before reaching the scoring
  engine
- test_failed_import_leaves_no_partial_writes: injected mid-write
  failure causes session_scope rollback; zero rows visible in a
  fresh session afterwards

The atomicity test is the load-bearing one — if any repo calls
session.commit() eagerly, this test will surface the bug as
surviving partial writes.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

---

## Task 15: Update project CLAUDE.md with design principles and refresh memory

**Context:** Two design principles emerged during this pivot that deserve codification in the project CLAUDE.md so future contributors (and future Jin) don't have to re-derive them. The project progress memory also needs a final update reflecting the pivot.

**Files:**
- Modify: `CLAUDE.md`
- Modify: `<claude-project-memory>/memory/project_phase1_progress.md`

### Steps

- [ ] **Step 1: Add the two principles to CLAUDE.md**

Open `CLAUDE.md` and find the `## Integrity` section. Replace it with an expanded version:

```markdown
## Integrity
- Agents propose; Jin approves. Never automate judgment.
- No data -> flag as "insufficient data", never infer safety.
- Every data point traces to a Source record (URL-level provenance).
- **Never accept partial truth at a system boundary.** The readiness gate refuses to score incomplete products; the importer refuses to write incomplete packets. Same rule, two layers. If data is not in a state the app can trust, the app refuses to make a partial claim.
- **Soft signals affect confidence, hard signals block.** Missing coverage, identity conflicts, and invalid packets are hard — they block the relevant operation. Stale research, sparse evidence, and data quality concerns are soft — they feed the confidence dimension but don't block.
```

- [ ] **Step 2: Add packet-based workflow notes to CLAUDE.md**

Add a new section after `## Integrity`:

```markdown
## Research workflow
- Research is produced by Claude Code (outside the app) as `IngredientResearchPacket` JSON files.
- The app validates packets via Pydantic in infrastructure/validation/, converts to application-layer DTOs (plain dataclasses), and imports atomically via `ImportIngredientResearchUseCase`.
- Importing is REPLACE semantics: a new packet overwrites the prior research payload for that ingredient. Ingredient id and product linkages are preserved; research sub-entities and sources are rewritten.
- Old sources from prior imports are kept as historical audit records (orphan-but-keep). True import history is a Phase 2 concern.
- Pydantic is NOT allowed in the application or domain layer. Validation lives at the infrastructure boundary only.
- Transactions are owned by `session_scope()` at the CLI boundary. Repositories must NOT call `session.commit()` internally.
```

- [ ] **Step 3: Refresh the project memory file**

Rewrite `<claude-project-memory>/memory/project_phase1_progress.md` to reflect the pivot completion. Set the content to:

```markdown
---
name: Phase 1 Implementation Progress
description: TheDose Phase 1 foundation — packet-based pipeline pivot complete (2026-04-09). Branch phase1-foundation, ~240 tests passing, ready for research-loop operation.
type: project
---

Phase 1 build on branch `phase1-foundation`.

**Completed (Tasks 1-9 from original plan):**
- Domain entities, value objects, scoring engine, scoring dimensions
- Application ports, assess_product + intake_product use cases
- Infrastructure ORM + Alembic + mappers + 5 repositories
- Integration tests for persistence round-trips

**Pivoted on 2026-04-09:** Tasks 10-16 of the original plan (runtime HTTP clients, in-process agents) were superseded by a packet-based research pipeline. Claude Code is now the research worker; the app is deterministic storage + validation + scoring.

**Packet-based pipeline (Tasks 1-15 of new plan):**
- Repo eager-commits fixed; session_scope context manager owns transactions
- Query-shaped architecture deleted (lookup_ingredient, data_sources ports, external/ and agents/ scaffolds)
- ResearchScope enum + Ingredient.{last_researched_at, imported_at, coverage_scope}
- ImportIngredientResearchUseCase with REPLACE semantics and IdentityConflictError
- Pydantic IngredientResearchPacketModel + ProductIntakePacketModel in infrastructure/validation/
- JSON schemas committed to docs/schemas/ with sync-enforcement test
- Five fixture packets
- AssessProductUseCase rewritten: new 5-step readiness rule set, DEFAULT_REQUIRED_SCOPE={cosing, cir}, STALE_THRESHOLD=540d
- execute() enforces readiness (raises NotReadyError) — closes the "CLI bypasses the gate" hole
- Four CLI commands: intake-product, import-research, readiness, assess
- cli/output formatters as pure functions with golden-string tests
- Integration tests: full flow, REPLACE cycle, blocked assessment, session atomicity

**Design decisions locked in:**
- Source-level provenance (URLs, not Claude). Claude run = audit metadata only.
- Orphan-but-keep for historical source retention. Not full audit history.
- Pydantic stays in infrastructure; application uses plain DTOs.
- Single transaction boundary at session_scope; repos never commit internally.
- Freshness: warning-only, never blocking. Scoring engine untouched (reads regulatory_entries[*].assessment_date, not lookup_completed_at).

**Key files:**
- Spec: `docs/specs/2026-04-09-packet-based-research-pipeline-design.md`
- Plan: `docs/superpowers/plans/2026-04-09-packet-based-research-pipeline.md`
- Old spec with SUPERSEDED notice: `docs/specs/2026-04-05-phase1-foundation-design.md`
- Old plan with SUPERSEDED notice: `docs/superpowers/plans/2026-04-05-phase1-foundation.md`

**Stale dev DB note:** `data/thedose.db` on disk was created before the pivot. Delete it and re-migrate before using the CLI against it:
```
rm data/thedose.db && uv run alembic upgrade head
```

**How to apply:** Phase 1 is functionally complete. The research loop is:
1. Research ingredient in Claude Code -> produce packet JSON
2. `thedose import-research packet.json`
3. `thedose intake-product product.json` (for new products)
4. `thedose readiness <product-id>`
5. `thedose assess <product-id>`

Phase 2 concerns parked for later: CosIng/CIR/PubMed HTTP clients (reconsidered), true import history, per-scope freshness thresholds, Postgres migration, web UI.
```

- [ ] **Step 4: Commit the docs and memory update**

```bash
git add CLAUDE.md
git commit -m "$(cat <<'EOF'
docs: add integrity principles and research workflow to CLAUDE.md

Codifies two principles that emerged from the packet-based pipeline
pivot:

1. Never accept partial truth at a system boundary. Readiness gate
   and import validator apply the same rule at two layers.
2. Soft signals affect confidence, hard signals block. Missing
   coverage blocks; stale research warns.

Also documents the research workflow: Claude Code produces packets,
TheDose validates and imports deterministically, transactions owned
by session_scope at the CLI boundary, Pydantic stays in the
infrastructure layer.

Co-Authored-By: Claude Opus 4.6 (1M context) <noreply@anthropic.com>
EOF
)"
```

- [ ] **Step 5: Run the full test suite one final time**

```bash
uv run pytest tests/ -q
```

Expected: all tests passing. This is the final green check before declaring Phase 1 complete.

- [ ] **Step 6: Print the final git log for the branch**

```bash
git log --oneline main..phase1-foundation
```

This shows every commit that makes up Phase 1's packet-based pivot.

---

## Self-Review

### Spec coverage check

Walking each section of `docs/specs/2026-04-09-packet-based-research-pipeline-design.md`:

- **§5.1 Rename `lookup_completed_at` → `last_researched_at`** — Task 4 ✓
- **§5.2 Add `imported_at`** — Task 4 ✓
- **§5.3 Add `coverage_scope`** — Task 4 ✓
- **§5.4 Redefine `is_stub`** — Task 4 ✓
- **§5.5 New `ResearchScope` enum** — Task 3 ✓
- **§5.6 Unchanged entities** — N/A (no task needed)
- **§6.1 Packet shape** — Tasks 7 (Pydantic model) and 10 (fixtures) ✓
- **§6.2 Design rationale** — documented in the Pydantic model's docstring (Task 7) ✓
- **§6.3 Integrity rules (1-9)** — Task 7 (Pydantic validators) ✓
- **§6.4 Schema versioning** — Task 7 (`Literal["1.0"]`) ✓
- **§6.5 JSON schema export** — Task 9 ✓
- **§7.1 Use case signature** — Task 6 ✓
- **§7.2 Atomicity** — Task 1 (session_scope) + Task 6 (use case) ✓
- **§7.3 Identity resolution** — Task 6 ✓
- **§7.4 REPLACE semantics** — Task 6 ✓
- **§7.5 Source lifecycle (orphan-but-keep)** — Task 6 (no delete in import) ✓
- **§7.6 Error taxonomy** — Task 6 (IdentityConflictError) + Task 7 (ValidationError) ✓
- **§7.7 ImportReport** — Task 6 ✓
- **§7.8 Known uncertainty** — Task 1 (eager commits) + Task 4 (mapper) ✓
- **§8.1 Readiness rule set** — Task 5 ✓
- **§8.2 Required scope module** — Task 5 ✓
- **§8.3 Freshness as warning** — Task 5 ✓
- **§8.4 Enforcement in execute()** — Task 5 ✓
- **§8.5 ReadinessReport shape** — Task 5 (reason strings updated) ✓
- **§8.6 Scoring engine untouched** — N/A (no change needed, verified in Task 5 commit message) ✓
- **§9.1 CLI commands** — Task 12 ✓
- **§9.2 Composition root** — Task 12 ✓
- **§9.3 Session management** — Task 1 ✓
- **§9.4 Error output format** — Task 11 ✓
- **§9.5 Exit codes** — Task 12 ✓
- **§10.1 Files to delete** — Task 2 ✓
- **§10.2 Files to modify** — distributed across Tasks 1, 4, 5 ✓
- **§10.3 Files to create** — distributed across Tasks 3, 5, 6, 7, 8, 9, 10, 11, 12 ✓
- **§10.4 Migration strategy** — Task 4 ✓
- **§10.5 Repo eager-commit fix** — Task 1 ✓
- **§10.6 Reverted commits** — Task 2 reverts 441eae4; documented in plan header ✓
- **§11.1 Unit tests** — Tasks 3, 4, 5, 6, 7, 8, 11 ✓
- **§11.2 Integration tests** — Task 14 ✓
- **§11.3 CLI smoke tests** — Task 13 ✓
- **§11.4 Fixture packets** — Task 10 ✓
- **§11.5 Test count projection** — verified in Task 14 final suite run ✓

All spec sections covered.

### Placeholder scan

Searched the plan for "TBD", "TODO", "FIXME", "XXX", "implement later", "fill in details", "add appropriate error handling", "Similar to Task". One intentional placeholder remains in Task 8 (`# IMPORTANT: adapt to real use case signature`) and Task 12 (`# adapt the call signature`). Both are not plan failures — they flag a specific uncertainty about the existing `IntakeProductUseCase.execute()` signature that the engineer must resolve by reading that file at implementation time. The step that requires reading it is Step 1 of Task 8.

### Type consistency check

- `IngredientResearchPacketDTO` (Task 6) matches what `IngredientResearchPacketModel.to_dto()` produces (Task 7) ✓
- `ImportReport.new_coverage_scope` is `list[ResearchScope]` (Task 6), matched by `format_import_report` (Task 11) ✓
- `ReadinessReport.blocking_reasons: list[BlockingReason]` — `BlockingReason` referenced in Task 5 and Task 11 formatters ✓
- `NotReadyError(product_id, report)` constructor (Task 5) matches CLI catch-block usage (Task 12) ✓
- `session_scope(factory=...)` signature (Task 1) matches test_session_atomicity usage (Task 14) ✓
- `DEFAULT_REQUIRED_SCOPE: frozenset[ResearchScope]` (Task 5) matches `_evaluate_readiness` parameter type (Task 5) ✓
- `check_readiness(product_id, required_scope=None, stale_threshold=None)` signature (Task 5) matches test overrides (Task 5) ✓

No inconsistencies found.

### Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-04-09-packet-based-research-pipeline.md`. Two execution options:**

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration. Best for a 15-task plan of this scope because each task can be implemented in isolation and the review pass catches regressions immediately.

**2. Inline Execution** — Execute tasks in this session using executing-plans, batch execution with checkpoints.

**Which approach?**
