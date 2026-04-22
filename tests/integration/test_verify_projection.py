"""Integration tests for projection invariant verification (Tranche 2 item 7).

Verifies that the invariant check detects drift between stored
accepted truth and re-projected truth from the active snapshot.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from thedose.application.import_ingredient_research import (
    ImportIngredientResearchUseCase,
)
from thedose.application.verify_projection import (
    verify_ingredient_projection,
)
from thedose.domain.ingredients.value_objects import INCIName
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.research_snapshot_repo import (
    SQLAlchemyResearchSnapshotRepository,
)
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
)
from thedose.infrastructure.validation.ingredient_research_packet import (
    validate_packet,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests/fixtures/packets"


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def _import_admissible(session: Session) -> str:
    uc = ImportIngredientResearchUseCase(
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        source_repo=SQLAlchemySourceRepository(session),
        research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
    )
    report = uc.execute(validate_packet(_load("glycerin_research_v2.json")))
    session.flush()
    return report.ingredient_id


class TestVerifyProjectionConsistent:
    def test_clean_import_is_consistent(self, session: Session) -> None:
        """A freshly imported ingredient should have zero drift."""
        ingredient_id = _import_admissible(session)

        ing_repo = SQLAlchemyIngredientRepository(session)
        snap_repo = SQLAlchemyResearchSnapshotRepository(session)

        ingredient = ing_repo.get_by_id(ingredient_id)
        assert ingredient is not None

        result = verify_ingredient_projection(ingredient, snap_repo)
        assert result.consistent is True
        assert result.has_active_snapshot is True
        assert result.drifts == []


class TestVerifyProjectionDrift:
    def test_mutated_coverage_scope_detected(self, session: Session) -> None:
        """Manually changing coverage_scope should be flagged as drift."""
        ingredient_id = _import_admissible(session)

        # Directly mutate the stored coverage_scope via raw SQL.
        session.execute(
            text(
                "UPDATE ingredients SET coverage_scope = '[]' "
                "WHERE id = :id"
            ),
            {"id": ingredient_id},
        )
        session.flush()
        session.expire_all()

        ing_repo = SQLAlchemyIngredientRepository(session)
        snap_repo = SQLAlchemyResearchSnapshotRepository(session)

        ingredient = ing_repo.get_by_id(ingredient_id)
        result = verify_ingredient_projection(ingredient, snap_repo)

        assert result.consistent is False
        assert any(d.field == "coverage_scope" for d in result.drifts)

    def test_deleted_regulatory_entry_detected(self, session: Session) -> None:
        """Deleting a regulatory entry outside promote should be flagged."""
        ingredient_id = _import_admissible(session)

        session.execute(
            text(
                "DELETE FROM ingredient_regulatory_entries "
                "WHERE ingredient_id = :id"
            ),
            {"id": ingredient_id},
        )
        session.flush()
        session.expire_all()

        ing_repo = SQLAlchemyIngredientRepository(session)
        snap_repo = SQLAlchemyResearchSnapshotRepository(session)

        ingredient = ing_repo.get_by_id(ingredient_id)
        result = verify_ingredient_projection(ingredient, snap_repo)

        assert result.consistent is False
        assert any(d.field == "regulatory_entries" for d in result.drifts)


class TestVerifyProjectionNoSnapshot:
    def test_ingredient_without_snapshot_is_skipped(
        self, session: Session
    ) -> None:
        """An ingredient with no active snapshot is marked as skipped."""
        from thedose.infrastructure.persistence.models.ingredient import (
            IngredientModel,
        )

        session.add(IngredientModel(
            id="ing-no-snap",
            inci_name="WATER",
            common_names=[],
            coverage_scope=[],
            pubmed_pmids=[],
            evidence_quality="none",
            known_concerns=[],
            known_benefits=[],
        ))
        session.flush()

        ing_repo = SQLAlchemyIngredientRepository(session)
        snap_repo = SQLAlchemyResearchSnapshotRepository(session)

        ingredient = ing_repo.get_by_id("ing-no-snap")
        result = verify_ingredient_projection(ingredient, snap_repo)

        assert result.has_active_snapshot is False
        assert result.consistent is True
