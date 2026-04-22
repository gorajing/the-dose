"""Integration tests for promote_accepted_state.

The promote routine is the sole write path to accepted-truth tables
under the ledger -> projection commitment (spec §3.6). These tests
verify it against a real in-memory SQLite database so the cascade
delete-orphan semantics are exercised end-to-end.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.application.admissibility import promote_accepted_state
from thedose.domain.ingredients.entities import (
    Byproduct,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
)
from thedose.domain.ingredients.value_objects import Jurisdiction, ResearchScope
from thedose.domain.products.value_objects import ProductType
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.ingredient import IngredientModel
from thedose.infrastructure.persistence.models.research_snapshot import (
    ResearchSnapshotModel,
)
from thedose.infrastructure.persistence.models.source import SourceModel
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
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
def seeded(session: Session) -> tuple[str, str, str]:
    """Seed an ingredient, a source, and a research snapshot; return their ids."""
    ingredient_id = "ing-001"
    source_id = "src-001"
    snapshot_id = "snap-001"
    now = datetime.now(UTC)

    session.add(
        IngredientModel(
            id=ingredient_id,
            cas_number=None,
            inci_name="GLYCERIN",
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
            date_retrieved=now,
        )
    )
    session.add(
        ResearchSnapshotModel(
            id=snapshot_id,
            ingredient_id=ingredient_id,
            packet_schema_version="1.0",
            admissibility_rules_version="1.0",
            packet_hash="a" * 64,
            raw_packet_json={},
            declared_coverage_scope=["cir"],
            accepted_coverage_scope=["cir"],
            last_researched_at=now,
            imported_at=now,
            claude_model="claude-opus-4-6",
            claude_session_id=None,
            prompt_version="research-ingredient/1.0",
            status="active",
        )
    )
    session.commit()
    return ingredient_id, source_id, snapshot_id


def _regulatory_entry(
    ingredient_id: str,
    source_id: str,
    jurisdiction: Jurisdiction = Jurisdiction.cir,
    max_concentration: float | None = None,
) -> RegulatoryEntry:
    return RegulatoryEntry(
        ingredient_id=ingredient_id,
        jurisdiction=jurisdiction,
        status=RegulatoryStatus.approved,
        max_concentration=max_concentration,
        conditions=None,
        assessment_date=date(2026, 4, 1),
        source_id=source_id,
    )


# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #
class TestPromoteAcceptedState:
    def test_writes_accepted_claims_to_empty_ingredient(
        self, session: Session, seeded: tuple[str, str, str]
    ) -> None:
        ingredient_id, source_id, snapshot_id = seeded
        repo = SQLAlchemyIngredientRepository(session)

        entry = _regulatory_entry(ingredient_id, source_id)
        ingredient = repo.get_by_id(ingredient_id)
        assert ingredient is not None
        result = promote_accepted_state(
            ingredient_repo=repo,
            ingredient=ingredient,
            research_snapshot_id=snapshot_id,
            accepted_coverage_scope=[ResearchScope.cir],
            accepted_regulatory_entries=[entry],
            accepted_safety_thresholds=[],
            accepted_byproducts=[],
        )
        session.commit()

        # The returned entity already reflects the new state.
        assert result.coverage_scope == [ResearchScope.cir]
        assert len(result.regulatory_entries) == 1

        # Reload from DB to verify persistence round-trip.
        loaded = repo.get_by_id(ingredient_id)
        assert loaded is not None
        assert loaded.coverage_scope == [ResearchScope.cir]
        assert len(loaded.regulatory_entries) == 1
        loaded_entry = loaded.regulatory_entries[0]
        assert loaded_entry.jurisdiction is Jurisdiction.cir
        assert loaded_entry.status is RegulatoryStatus.approved
        assert loaded_entry.research_snapshot_id == snapshot_id

    def test_replaces_prior_accepted_claims_via_cascade(
        self, session: Session, seeded: tuple[str, str, str]
    ) -> None:
        ingredient_id, source_id, snapshot_id = seeded
        repo = SQLAlchemyIngredientRepository(session)

        # First promote: one CIR entry.
        promote_accepted_state(
            ingredient_repo=repo,
            ingredient=repo.get_by_id(ingredient_id),
            research_snapshot_id=snapshot_id,
            accepted_coverage_scope=[ResearchScope.cir],
            accepted_regulatory_entries=[
                _regulatory_entry(ingredient_id, source_id)
            ],
            accepted_safety_thresholds=[],
            accepted_byproducts=[],
        )
        session.commit()

        # Second promote: single different entry. The cascade should
        # delete the CIR row and insert the SCCS row in the same
        # transaction -- no stale CIR entry should remain.
        promote_accepted_state(
            ingredient_repo=repo,
            ingredient=repo.get_by_id(ingredient_id),
            research_snapshot_id=snapshot_id,
            accepted_coverage_scope=[ResearchScope.sccs],
            accepted_regulatory_entries=[
                _regulatory_entry(
                    ingredient_id,
                    source_id,
                    jurisdiction=Jurisdiction.sccs,
                    max_concentration=1.0,
                )
            ],
            accepted_safety_thresholds=[],
            accepted_byproducts=[],
        )
        session.commit()

        loaded = repo.get_by_id(ingredient_id)
        assert loaded is not None
        assert loaded.coverage_scope == [ResearchScope.sccs]
        assert len(loaded.regulatory_entries) == 1
        assert loaded.regulatory_entries[0].jurisdiction is Jurisdiction.sccs
        assert loaded.regulatory_entries[0].max_concentration == 1.0

    def test_stamps_research_snapshot_id_even_if_caller_left_it_none(
        self, session: Session, seeded: tuple[str, str, str]
    ) -> None:
        """The promote routine is authoritative about the ledger linkage.

        Callers can construct claims without setting ``research_snapshot_id``
        (the default is None), and the routine fills it in from the
        explicit ``research_snapshot_id`` argument. This prevents a
        whole class of bugs where a caller forgets to stamp every row.
        """
        ingredient_id, source_id, snapshot_id = seeded
        repo = SQLAlchemyIngredientRepository(session)

        entry = _regulatory_entry(ingredient_id, source_id)
        assert entry.research_snapshot_id is None

        promote_accepted_state(
            ingredient_repo=repo,
            ingredient=repo.get_by_id(ingredient_id),
            research_snapshot_id=snapshot_id,
            accepted_coverage_scope=[ResearchScope.cir],
            accepted_regulatory_entries=[entry],
            accepted_safety_thresholds=[],
            accepted_byproducts=[],
        )
        session.commit()

        loaded = repo.get_by_id(ingredient_id)
        assert loaded is not None
        assert loaded.regulatory_entries[0].research_snapshot_id == snapshot_id

    def test_promote_writes_all_three_claim_types(
        self, session: Session, seeded: tuple[str, str, str]
    ) -> None:
        """Exercise the full shape: regulatory + threshold + byproduct."""
        ingredient_id, source_id, snapshot_id = seeded
        repo = SQLAlchemyIngredientRepository(session)

        reg = _regulatory_entry(ingredient_id, source_id)
        threshold = SafetyThreshold(
            ingredient_id=ingredient_id,
            product_type=ProductType.leave_on,
            safe_concentration=2.5,
            threshold_source="SCCS/1575/16",
            threshold_date=None,
            source_id=source_id,
        )
        byproduct = Byproduct(
            ingredient_id=ingredient_id,
            byproduct_name="test byproduct",
            byproduct_cas=None,
            formation_process="oxidation",
            typical_contamination_level=None,
            safety_threshold=None,
            detectable_on_label=False,
            source_id=source_id,
        )

        promote_accepted_state(
            ingredient_repo=repo,
            ingredient=repo.get_by_id(ingredient_id),
            research_snapshot_id=snapshot_id,
            accepted_coverage_scope=[ResearchScope.cir],
            accepted_regulatory_entries=[reg],
            accepted_safety_thresholds=[threshold],
            accepted_byproducts=[byproduct],
        )
        session.commit()

        loaded = repo.get_by_id(ingredient_id)
        assert loaded is not None
        assert len(loaded.regulatory_entries) == 1
        assert len(loaded.safety_thresholds) == 1
        assert len(loaded.byproducts) == 1
        # All three claim types carry the snapshot linkage.
        assert loaded.regulatory_entries[0].research_snapshot_id == snapshot_id
        assert loaded.safety_thresholds[0].research_snapshot_id == snapshot_id
        assert loaded.byproducts[0].research_snapshot_id == snapshot_id

    def test_empty_inputs_clear_all_accepted_claims(
        self, session: Session, seeded: tuple[str, str, str]
    ) -> None:
        """Promoting empty lists clears any prior accepted state.

        Note: the live importer's §8.3 fully-inadmissible path does
        NOT call promote_accepted_state at all (it returns early,
        leaving prior accepted state untouched). This test exercises
        a different valid scenario: a caller that explicitly promotes
        an empty claim set to clear accepted truth, which is useful
        for administrative resets or rollback tooling.
        """
        ingredient_id, source_id, snapshot_id = seeded
        repo = SQLAlchemyIngredientRepository(session)

        # Seed prior state.
        promote_accepted_state(
            ingredient_repo=repo,
            ingredient=repo.get_by_id(ingredient_id),
            research_snapshot_id=snapshot_id,
            accepted_coverage_scope=[ResearchScope.cir],
            accepted_regulatory_entries=[
                _regulatory_entry(ingredient_id, source_id)
            ],
            accepted_safety_thresholds=[],
            accepted_byproducts=[],
        )
        session.commit()

        # Then clear.
        promote_accepted_state(
            ingredient_repo=repo,
            ingredient=repo.get_by_id(ingredient_id),
            research_snapshot_id=snapshot_id,
            accepted_coverage_scope=[],
            accepted_regulatory_entries=[],
            accepted_safety_thresholds=[],
            accepted_byproducts=[],
        )
        session.commit()

        loaded = repo.get_by_id(ingredient_id)
        assert loaded is not None
        assert loaded.coverage_scope == []
        assert loaded.regulatory_entries == []

    def test_caller_is_responsible_for_fetching_the_ingredient(
        self, session: Session
    ) -> None:
        """Promote takes a pre-loaded Ingredient, not an id.

        The caller is responsible for handling the None case from
        ``repo.get_by_id``. This pattern lets the importer mutate the
        same Ingredient instance (evidence fields, timestamps) before
        calling promote so everything lands in one save.
        """
        repo = SQLAlchemyIngredientRepository(session)
        missing = repo.get_by_id("nonexistent-ingredient")
        assert missing is None  # caller would branch here, not call promote
