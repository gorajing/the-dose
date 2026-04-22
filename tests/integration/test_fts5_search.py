"""Integration tests for FTS5 full-text search (Tranche 2 item 4).

Exercises the search module against in-memory SQLite with FTS5
virtual tables and sync triggers. Verifies:

- FTS5 tables are populated on insert
- FTS5 tables update on row changes
- Keyword search returns matches across entity types
- Prefix and multi-word queries work
- Empty results handled gracefully
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.ingredient import (
    IngredientModel,
)
from thedose.infrastructure.persistence.models.research_queue import (
    ResearchQueueModel,
)
from thedose.infrastructure.persistence.models.source import SourceModel
from thedose.infrastructure.search import (
    search_all,
    search_ingredients,
    search_queue,
    search_sources,
)


# --------------------------------------------------------------------------- #
# FTS5 schema setup (mirrors the migration but runs in-memory)
# --------------------------------------------------------------------------- #
# Each statement is a separate string to avoid semicolon-splitting issues
# inside BEGIN...END trigger blocks.
_FTS5_STATEMENTS: list[str] = [
    # --- ingredients ---
    """CREATE VIRTUAL TABLE IF NOT EXISTS ingredients_fts
       USING fts5(ingredient_id UNINDEXED, inci_name, cas_number, common_names)""",

    """CREATE TRIGGER IF NOT EXISTS ingredients_fts_insert
       AFTER INSERT ON ingredients
       BEGIN
           INSERT INTO ingredients_fts(ingredient_id, inci_name, cas_number, common_names)
           VALUES (
               NEW.id, NEW.inci_name, COALESCE(NEW.cas_number, ''),
               COALESCE(
                   (SELECT GROUP_CONCAT(value, ' ') FROM json_each(NEW.common_names)),
                   ''
               )
           );
       END""",

    """CREATE TRIGGER IF NOT EXISTS ingredients_fts_update
       AFTER UPDATE ON ingredients
       BEGIN
           DELETE FROM ingredients_fts WHERE ingredient_id = OLD.id;
           INSERT INTO ingredients_fts(ingredient_id, inci_name, cas_number, common_names)
           VALUES (
               NEW.id, NEW.inci_name, COALESCE(NEW.cas_number, ''),
               COALESCE(
                   (SELECT GROUP_CONCAT(value, ' ') FROM json_each(NEW.common_names)),
                   ''
               )
           );
       END""",

    # --- sources ---
    """CREATE VIRTUAL TABLE IF NOT EXISTS sources_fts
       USING fts5(source_id UNINDEXED, title, url)""",

    """CREATE TRIGGER IF NOT EXISTS sources_fts_insert
       AFTER INSERT ON sources
       BEGIN
           INSERT INTO sources_fts(source_id, title, url)
           VALUES (NEW.id, NEW.title, NEW.url);
       END""",

    """CREATE TRIGGER IF NOT EXISTS sources_fts_update
       AFTER UPDATE ON sources
       BEGIN
           DELETE FROM sources_fts WHERE source_id = OLD.id;
           INSERT INTO sources_fts(source_id, title, url)
           VALUES (NEW.id, NEW.title, NEW.url);
       END""",

    # --- research queue ---
    """CREATE VIRTUAL TABLE IF NOT EXISTS research_queue_fts
       USING fts5(queue_id UNINDEXED, ingredient_id UNINDEXED, blocked_on, failure_reason)""",

    """CREATE TRIGGER IF NOT EXISTS research_queue_fts_insert
       AFTER INSERT ON research_queue
       BEGIN
           INSERT INTO research_queue_fts(queue_id, ingredient_id, blocked_on, failure_reason)
           VALUES (NEW.id, NEW.ingredient_id, COALESCE(NEW.blocked_on, ''), COALESCE(NEW.failure_reason, ''));
       END""",

    """CREATE TRIGGER IF NOT EXISTS research_queue_fts_update
       AFTER UPDATE ON research_queue
       BEGIN
           DELETE FROM research_queue_fts WHERE queue_id = OLD.id;
           INSERT INTO research_queue_fts(queue_id, ingredient_id, blocked_on, failure_reason)
           VALUES (NEW.id, NEW.ingredient_id, COALESCE(NEW.blocked_on, ''), COALESCE(NEW.failure_reason, ''));
       END""",
]


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    # Create FTS5 virtual tables + triggers (not part of ORM metadata).
    with engine.connect() as conn:
        for stmt in _FTS5_STATEMENTS:
            conn.execute(text(stmt))
        conn.commit()
    with Session(engine) as s:
        yield s


def _add_ingredient(
    session: Session,
    ingredient_id: str = "ing-001",
    inci_name: str = "GLYCERIN",
    cas_number: str | None = "56-81-5",
    common_names: list[str] | None = None,
) -> None:
    session.add(IngredientModel(
        id=ingredient_id,
        cas_number=cas_number,
        inci_name=inci_name,
        common_names=common_names or ["Glycerin", "Glycerol"],
        chemical_formula=None,
        ingredient_class=None,
        last_researched_at=None,
        imported_at=None,
        coverage_scope=[],
        pubmed_pmids=[],
        evidence_summary=None,
        evidence_quality="none",
        known_concerns=[],
        known_benefits=[],
    ))
    session.flush()


def _add_source(
    session: Session,
    source_id: str = "src-001",
    title: str = "CosIng Ingredient Database",
    url: str = "https://ec.europa.eu/growth/tools-databases/cosing/",
) -> None:
    session.add(SourceModel(
        id=source_id,
        source_type="cosing_entry",
        title=title,
        url=url,
        publication_date=None,
        last_verified_at=None,
        authority_level="regulatory",
        retrieval_method="manual_read",
        date_retrieved=datetime.now(UTC),
    ))
    session.flush()


def _add_queue_entry(
    session: Session,
    queue_id: str = "q-001",
    ingredient_id: str = "ing-001",
    blocked_on: str | None = "cosing_js_spa",
    failure_reason: str | None = "general_reference source cannot support ingredient-specific regulatory claims",
) -> None:
    session.add(ResearchQueueModel(
        id=queue_id,
        ingredient_id=ingredient_id,
        required_scopes=["cosing"],
        missing_scopes=["cosing"],
        priority=0,
        status="blocked",
        blocked_on=blocked_on,
        failure_reason=failure_reason,
        attempt_count=1,
        last_attempted_at=datetime.now(UTC),
        product_frequency_score=0,
    ))
    session.flush()


# --------------------------------------------------------------------------- #
# Ingredient search
# --------------------------------------------------------------------------- #
class TestIngredientSearch:
    def test_search_by_inci_name(self, session: Session) -> None:
        _add_ingredient(session, inci_name="GLYCERIN")
        results = search_ingredients(session, "glycerin")
        assert len(results) == 1
        assert results[0].inci_name == "GLYCERIN"

    def test_search_by_cas_number(self, session: Session) -> None:
        _add_ingredient(session, cas_number="56-81-5")
        results = search_ingredients(session, '"56-81-5"')
        assert len(results) == 1

    def test_search_by_common_name(self, session: Session) -> None:
        _add_ingredient(session, common_names=["Glycerol", "Vegetable Glycerin"])
        results = search_ingredients(session, "glycerol")
        assert len(results) == 1

    def test_no_match_returns_empty(self, session: Session) -> None:
        _add_ingredient(session)
        results = search_ingredients(session, "nonexistent_chemical")
        assert len(results) == 0

    def test_prefix_search(self, session: Session) -> None:
        _add_ingredient(session, inci_name="GLYCERIN")
        results = search_ingredients(session, "glyc*")
        assert len(results) == 1


# --------------------------------------------------------------------------- #
# Source search
# --------------------------------------------------------------------------- #
class TestSourceSearch:
    def test_search_by_title(self, session: Session) -> None:
        _add_source(session, title="CIR Expert Panel Report")
        results = search_sources(session, "expert panel")
        assert len(results) == 1
        assert "CIR" in results[0].title

    def test_search_by_url(self, session: Session) -> None:
        _add_source(session, url="https://ec.europa.eu/growth/cosing/")
        results = search_sources(session, "cosing")
        assert len(results) == 1


# --------------------------------------------------------------------------- #
# Queue search
# --------------------------------------------------------------------------- #
class TestQueueSearch:
    def test_search_by_blocked_on(self, session: Session) -> None:
        _add_ingredient(session)
        _add_queue_entry(session, blocked_on="cosing_js_spa")
        results = search_queue(session, "cosing_js_spa")
        assert len(results) == 1

    def test_search_by_failure_reason(self, session: Session) -> None:
        _add_ingredient(session)
        _add_queue_entry(
            session,
            failure_reason="general_reference source cannot support claims",
        )
        results = search_queue(session, "general_reference")
        assert len(results) == 1


# --------------------------------------------------------------------------- #
# Cross-entity search
# --------------------------------------------------------------------------- #
class TestSearchAll:
    def test_fan_out_across_all_types(self, session: Session) -> None:
        _add_ingredient(session, inci_name="GLYCERIN")
        _add_source(session, title="Glycerin Safety Assessment")
        results = search_all(session, "glycerin")
        assert results.total >= 2
        assert len(results.ingredients) >= 1
        assert len(results.sources) >= 1


# --------------------------------------------------------------------------- #
# Trigger sync (raw connection, bypassing ORM session caching)
# --------------------------------------------------------------------------- #
class TestFTSTriggerSync:
    def test_ingredient_update_syncs_fts(self, session: Session) -> None:
        """UPDATE trigger re-indexes when inci_name changes.

        Uses a unique name with no overlap with common_names to prove
        the FTS5 index reflects the update. Raw connection avoids
        ORM session caching.
        """
        _add_ingredient(
            session, inci_name="XYLITOL", common_names=["Sugar Alcohol"],
        )
        session.commit()

        bind = session.get_bind()
        with bind.connect() as raw:
            # Verify the original name is indexed.
            before = raw.execute(
                text("SELECT * FROM ingredients_fts WHERE ingredients_fts MATCH 'xylitol'")
            ).fetchall()
            assert len(before) == 1

            # Update the name to something entirely different.
            raw.execute(
                text("UPDATE ingredients SET inci_name = 'SORBITOL' WHERE id = 'ing-001'")
            )
            raw.commit()

            old = raw.execute(
                text("SELECT * FROM ingredients_fts WHERE ingredients_fts MATCH 'xylitol'")
            ).fetchall()
            new = raw.execute(
                text("SELECT * FROM ingredients_fts WHERE ingredients_fts MATCH 'sorbitol'")
            ).fetchall()

        assert len(old) == 0, "Old name should no longer match"
        assert len(new) == 1, "New name should now match"
