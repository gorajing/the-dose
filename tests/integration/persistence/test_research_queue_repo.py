"""Integration tests for ResearchQueueRepository.

Exercises CRUD, query-by-status, priority ordering, and the
count_by_blocked_on operational query against in-memory SQLite.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.domain.research.entities import ResearchQueueEntry
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.ingredient import (
    IngredientModel,
)
from thedose.infrastructure.persistence.repositories.research_queue_repo import (
    SQLAlchemyResearchQueueRepository,
)


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def _seed_ingredient(session: Session, ingredient_id: str = "ing-001") -> None:
    session.add(
        IngredientModel(
            id=ingredient_id,
            cas_number=None,
            inci_name=f"INGREDIENT_{ingredient_id}",
            common_names=[],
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
        )
    )
    session.flush()


def _make_queue_entry(
    ingredient_id: str = "ing-001",
    **overrides,
) -> ResearchQueueEntry:
    defaults = dict(
        id=str(uuid.uuid4()),
        ingredient_id=ingredient_id,
        required_scopes=["cosing", "cir"],
        missing_scopes=["cir"],
        priority=10,
        status="pending",
        blocked_on=None,
        suggested_retrieval_method=None,
        failure_reason=None,
        attempt_count=0,
        last_attempted_at=None,
        product_frequency_score=5,
        upstream_version_at_research_time=None,
    )
    defaults.update(overrides)
    return ResearchQueueEntry(**defaults)


class TestResearchQueueCRUD:
    def test_save_and_get_by_id(self, session: Session) -> None:
        _seed_ingredient(session)
        repo = SQLAlchemyResearchQueueRepository(session)
        entry = _make_queue_entry(id="q-001")

        repo.save(entry)
        session.flush()

        result = repo.get_by_id("q-001")
        assert result is not None
        assert result.ingredient_id == "ing-001"
        assert result.required_scopes == ["cosing", "cir"]
        assert result.missing_scopes == ["cir"]
        assert result.priority == 10
        assert result.status == "pending"
        assert result.product_frequency_score == 5

    def test_find_by_ingredient(self, session: Session) -> None:
        _seed_ingredient(session)
        repo = SQLAlchemyResearchQueueRepository(session)
        entry = _make_queue_entry()
        repo.save(entry)
        session.flush()

        result = repo.find_by_ingredient("ing-001")
        assert result is not None
        assert result.ingredient_id == "ing-001"

    def test_find_by_ingredient_returns_none_when_absent(
        self, session: Session
    ) -> None:
        repo = SQLAlchemyResearchQueueRepository(session)
        assert repo.find_by_ingredient("nonexistent") is None

    def test_save_updates_existing_entry(self, session: Session) -> None:
        _seed_ingredient(session)
        repo = SQLAlchemyResearchQueueRepository(session)
        entry = _make_queue_entry(id="q-001")
        repo.save(entry)
        session.flush()

        updated = _make_queue_entry(
            id="q-001",
            status="blocked",
            blocked_on="cosing_js_spa",
            attempt_count=1,
            last_attempted_at=datetime.now(UTC),
        )
        repo.save(updated)
        session.flush()

        result = repo.get_by_id("q-001")
        assert result is not None
        assert result.status == "blocked"
        assert result.blocked_on == "cosing_js_spa"
        assert result.attempt_count == 1


class TestResearchQueueQueries:
    def test_list_by_status(self, session: Session) -> None:
        _seed_ingredient(session, "ing-001")
        _seed_ingredient(session, "ing-002")
        repo = SQLAlchemyResearchQueueRepository(session)

        repo.save(_make_queue_entry(id="q-1", ingredient_id="ing-001", status="pending"))
        repo.save(_make_queue_entry(id="q-2", ingredient_id="ing-002", status="blocked"))
        session.flush()

        pending = repo.list_by_status("pending")
        assert len(pending) == 1
        assert pending[0].ingredient_id == "ing-001"

        blocked = repo.list_by_status("blocked")
        assert len(blocked) == 1
        assert blocked[0].ingredient_id == "ing-002"

    def test_list_by_priority_orders_descending(self, session: Session) -> None:
        _seed_ingredient(session, "ing-001")
        _seed_ingredient(session, "ing-002")
        _seed_ingredient(session, "ing-003")
        repo = SQLAlchemyResearchQueueRepository(session)

        repo.save(_make_queue_entry(id="q-low", ingredient_id="ing-001", priority=1, status="pending"))
        repo.save(_make_queue_entry(id="q-high", ingredient_id="ing-002", priority=100, status="pending"))
        repo.save(_make_queue_entry(id="q-mid", ingredient_id="ing-003", priority=50, status="blocked"))
        session.flush()

        results = repo.list_by_priority(limit=10)
        assert len(results) == 3
        assert results[0].priority == 100
        assert results[1].priority == 50
        assert results[2].priority == 1

    def test_list_by_priority_excludes_completed(self, session: Session) -> None:
        _seed_ingredient(session, "ing-001")
        _seed_ingredient(session, "ing-002")
        repo = SQLAlchemyResearchQueueRepository(session)

        repo.save(_make_queue_entry(id="q-1", ingredient_id="ing-001", status="pending"))
        repo.save(_make_queue_entry(id="q-2", ingredient_id="ing-002", status="completed"))
        session.flush()

        results = repo.list_by_priority()
        assert len(results) == 1
        assert results[0].status == "pending"

    def test_count_by_blocked_on(self, session: Session) -> None:
        _seed_ingredient(session, "ing-001")
        _seed_ingredient(session, "ing-002")
        _seed_ingredient(session, "ing-003")
        repo = SQLAlchemyResearchQueueRepository(session)

        repo.save(_make_queue_entry(
            id="q-1", ingredient_id="ing-001",
            status="blocked", blocked_on="cosing_js_spa",
        ))
        repo.save(_make_queue_entry(
            id="q-2", ingredient_id="ing-002",
            status="blocked", blocked_on="cosing_js_spa",
        ))
        repo.save(_make_queue_entry(
            id="q-3", ingredient_id="ing-003",
            status="blocked", blocked_on="pdf_download_timeout",
        ))
        session.flush()

        counts = repo.count_by_blocked_on()
        assert counts == {
            "cosing_js_spa": 2,
            "pdf_download_timeout": 1,
        }

    def test_count_by_blocked_on_excludes_null_blocked_on(
        self, session: Session
    ) -> None:
        _seed_ingredient(session, "ing-001")
        repo = SQLAlchemyResearchQueueRepository(session)

        repo.save(_make_queue_entry(
            id="q-1", ingredient_id="ing-001",
            status="pending", blocked_on=None,
        ))
        session.flush()

        counts = repo.count_by_blocked_on()
        assert counts == {}
