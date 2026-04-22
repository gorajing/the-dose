"""Integration tests for SQLAlchemyResearchSnapshotRepository.

Covers the five port methods added in claim-admissibility tranche 1
PR 2: save_snapshot, get_by_id, find_active_by_ingredient,
find_active_by_hash, mark_superseded.

Uses a real in-memory SQLite database to exercise the ORM relationships
and round-trip the full snapshot aggregate (root + claim children).
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.domain.research.entities import (
    ResearchSnapshot,
    SnapshotRegulatoryEntry,
    SnapshotSource,
)
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.ingredient import IngredientModel
from thedose.infrastructure.persistence.models.source import SourceModel
from thedose.infrastructure.persistence.repositories.research_snapshot_repo import (
    SQLAlchemyResearchSnapshotRepository,
)


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


@pytest.fixture()
def seeded_ingredient_and_source(session: Session) -> tuple[str, str]:
    """Insert one ingredient + one source; return their ids."""
    ingredient_id = "ing-001"
    source_id = "src-001"

    session.add(
        IngredientModel(
            id=ingredient_id,
            cas_number=None,
            inci_name="TEST INGREDIENT",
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
    session.add(
        SourceModel(
            id=source_id,
            source_type="cosing_entry",
            title="Test Source",
            url="https://example.com/source",
            publication_date=None,
            last_verified_at=None,
            authority_level="regulatory",
            retrieval_method="manual_read",
            date_retrieved=datetime.now(UTC),
        )
    )
    session.commit()
    return ingredient_id, source_id


def _build_snapshot(
    *,
    snapshot_id: str,
    ingredient_id: str,
    source_id: str,
    packet_hash: str = "a" * 64,
    status: str = "active",
) -> ResearchSnapshot:
    """Construct a ResearchSnapshot with one regulatory claim + one source link.

    Keeps fields minimal but valid -- enough to exercise the mapper's
    round-trip of both the aggregate root and one child per collection.
    """
    now = datetime.now(UTC)
    return ResearchSnapshot(
        id=snapshot_id,
        ingredient_id=ingredient_id,
        packet_schema_version="1.0",
        admissibility_rules_version="1.0",
        packet_hash=packet_hash,
        raw_packet_json={"schema_version": "1.0"},
        declared_coverage_scope=["cosing"],
        accepted_coverage_scope=["cosing"],
        last_researched_at=now,
        imported_at=now,
        claude_model="claude-opus-4-6",
        claude_session_id=None,
        prompt_version="research-ingredient/1.0",
        status=status,
        snapshot_sources=[
            SnapshotSource(
                snapshot_id=snapshot_id,
                source_id=source_id,
                retrieved_at=now,
                verification_method="manual_read",
                source_specificity="ingredient_specific",
                retrieval_notes=None,
                content_hash=None,
            )
        ],
        snapshot_regulatory_entries=[
            SnapshotRegulatoryEntry(
                id=f"{snapshot_id}-reg-1",
                snapshot_id=snapshot_id,
                ingredient_id=ingredient_id,
                jurisdiction="cosing",
                status="approved",
                max_concentration=None,
                restriction_text=None,
                assessment_date=date(2026, 4, 1),
                source_id=source_id,
                support_origin="directly_stated",
                support_specificity="ingredient_specific",
                support_excerpt_json=None,
                admissible_for_scoring=True,
                rejection_reason=None,
                human_override_admitted=None,
                human_override_reason_code=None,
                human_override_reason_notes=None,
                human_override_approved_by=None,
                human_override_approved_at=None,
            )
        ],
    )


# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #
class TestResearchSnapshotRepository:
    def test_save_and_get_by_id_round_trip(
        self, session: Session, seeded_ingredient_and_source: tuple[str, str]
    ) -> None:
        ingredient_id, source_id = seeded_ingredient_and_source
        repo = SQLAlchemyResearchSnapshotRepository(session)

        snapshot = _build_snapshot(
            snapshot_id="snap-001",
            ingredient_id=ingredient_id,
            source_id=source_id,
        )
        repo.save_snapshot(snapshot)
        session.commit()

        loaded = repo.get_by_id("snap-001")
        assert loaded is not None
        assert loaded.id == "snap-001"
        assert loaded.ingredient_id == ingredient_id
        assert loaded.packet_schema_version == "1.0"
        assert loaded.status == "active"
        assert loaded.raw_packet_json == {"schema_version": "1.0"}
        assert loaded.declared_coverage_scope == ["cosing"]
        # Children round-trip too.
        assert len(loaded.snapshot_sources) == 1
        assert loaded.snapshot_sources[0].source_id == source_id
        assert loaded.snapshot_sources[0].verification_method == "manual_read"
        assert len(loaded.snapshot_regulatory_entries) == 1
        entry = loaded.snapshot_regulatory_entries[0]
        assert entry.jurisdiction == "cosing"
        assert entry.admissible_for_scoring is True
        assert entry.support_origin == "directly_stated"

    def test_find_active_by_ingredient_filters_by_status(
        self, session: Session, seeded_ingredient_and_source: tuple[str, str]
    ) -> None:
        ingredient_id, source_id = seeded_ingredient_and_source
        repo = SQLAlchemyResearchSnapshotRepository(session)

        # One superseded snapshot (should not be returned).
        repo.save_snapshot(
            _build_snapshot(
                snapshot_id="snap-old",
                ingredient_id=ingredient_id,
                source_id=source_id,
                packet_hash="0" * 64,
                status="superseded",
            )
        )
        # One active snapshot (should be returned).
        repo.save_snapshot(
            _build_snapshot(
                snapshot_id="snap-new",
                ingredient_id=ingredient_id,
                source_id=source_id,
                packet_hash="1" * 64,
                status="active",
            )
        )
        session.commit()

        found = repo.find_active_by_ingredient(ingredient_id)
        assert found is not None
        assert found.id == "snap-new"

    def test_find_active_by_hash_matches_hash_and_status(
        self, session: Session, seeded_ingredient_and_source: tuple[str, str]
    ) -> None:
        ingredient_id, source_id = seeded_ingredient_and_source
        repo = SQLAlchemyResearchSnapshotRepository(session)
        target_hash = "c" * 64

        repo.save_snapshot(
            _build_snapshot(
                snapshot_id="snap-target",
                ingredient_id=ingredient_id,
                source_id=source_id,
                packet_hash=target_hash,
                status="active",
            )
        )
        session.commit()

        found = repo.find_active_by_hash(ingredient_id, target_hash)
        assert found is not None
        assert found.id == "snap-target"

        # A hash that does not match returns None.
        assert repo.find_active_by_hash(ingredient_id, "z" * 64) is None

    def test_mark_superseded_transitions_status(
        self, session: Session, seeded_ingredient_and_source: tuple[str, str]
    ) -> None:
        ingredient_id, source_id = seeded_ingredient_and_source
        repo = SQLAlchemyResearchSnapshotRepository(session)

        repo.save_snapshot(
            _build_snapshot(
                snapshot_id="snap-to-supersede",
                ingredient_id=ingredient_id,
                source_id=source_id,
            )
        )
        session.commit()

        repo.mark_superseded("snap-to-supersede")
        session.commit()

        loaded = repo.get_by_id("snap-to-supersede")
        assert loaded is not None
        assert loaded.status == "superseded"
        # And it no longer appears as "active" for the ingredient.
        assert repo.find_active_by_ingredient(ingredient_id) is None

    def test_mark_superseded_raises_for_missing_snapshot(
        self, session: Session
    ) -> None:
        repo = SQLAlchemyResearchSnapshotRepository(session)
        with pytest.raises(ValueError, match="does not exist"):
            repo.mark_superseded("snap-nonexistent")
