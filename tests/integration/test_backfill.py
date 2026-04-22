"""Integration tests for the backfill migration (PR 4b).

Exercises ``backfill_legacy_ingredients`` against an in-memory SQLite
with pre-seeded ingredient + source rows, verifying:

- synthetic snapshots are created for every ingredient
- snapshot_sources link to canonicalized sources
- snapshot claim rows carry the migration_backfill override
- promote_accepted_state populates research_snapshot_id on accepted truth
- a second run is a no-op (deterministic packet_hash idempotency)
- stub ingredients (no claims) get empty snapshots without error
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.application.backfill import backfill_legacy_ingredients
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.ingredient import (
    IngredientModel,
    RegulatoryEntryModel,
)
from thedose.infrastructure.persistence.models.research_snapshot import (
    ResearchSnapshotModel,
    SnapshotRegulatoryEntryModel,
    SnapshotSourceModel,
)
from thedose.infrastructure.persistence.models.assessment import (
    SafetyAssessmentModel,
)
from thedose.infrastructure.persistence.models.product import (
    ProductIngredientModel,
    ProductModel,
)
from thedose.infrastructure.persistence.models.source import SourceModel


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def _seed_ingredient_with_research(
    session: Session,
    ingredient_id: str = "ing-001",
    source_id: str = "src-001",
) -> None:
    """Seed one ingredient with one source and one regulatory entry."""
    now = datetime.now(UTC)
    session.add(
        SourceModel(
            id=source_id,
            source_type="cosing_entry",
            title="Test Source",
            url="https://example.com/source",
            publication_date=date(2024, 1, 1),
            last_verified_at=None,
            authority_level="regulatory",
            retrieval_method="manual_read",
            date_retrieved=now,
        )
    )
    session.add(
        IngredientModel(
            id=ingredient_id,
            cas_number="56-81-5",
            inci_name="GLYCERIN",
            common_names=["Glycerin"],
            chemical_formula="C3H8O3",
            ingredient_class="humectant",
            last_researched_at=now,
            imported_at=now,
            coverage_scope=["cosing"],
            pubmed_pmids=[],
            evidence_summary=None,
            evidence_quality="none",
            known_concerns=[],
            known_benefits=[],
        )
    )
    session.flush()
    session.add(
        RegulatoryEntryModel(
            ingredient_id=ingredient_id,
            jurisdiction="cosing",
            status="approved",
            max_concentration=None,
            conditions=None,
            assessment_date=None,
            source_id=source_id,
        )
    )
    session.commit()


def _seed_stub_ingredient(
    session: Session, ingredient_id: str = "ing-stub"
) -> None:
    """Seed a stub ingredient with no sources or claims."""
    session.add(
        IngredientModel(
            id=ingredient_id,
            cas_number=None,
            inci_name="WATER",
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
    session.commit()


class TestBackfillLegacyIngredients:
    def test_creates_snapshot_for_ingredient_with_claims(
        self, session: Session
    ) -> None:
        _seed_ingredient_with_research(session)
        result = backfill_legacy_ingredients(session)
        session.commit()

        assert "ing-001" in result
        snapshots = session.query(ResearchSnapshotModel).all()
        assert len(snapshots) == 1
        snap = snapshots[0]
        assert snap.ingredient_id == "ing-001"
        assert snap.status == "active"
        assert snap.packet_schema_version == "1.0-legacy"

    def test_snapshot_sources_link_to_canonicalized_sources(
        self, session: Session
    ) -> None:
        _seed_ingredient_with_research(session)
        backfill_legacy_ingredients(session)
        session.commit()

        ss_rows = session.query(SnapshotSourceModel).all()
        assert len(ss_rows) == 1
        assert ss_rows[0].verification_method == "manual_read"
        assert ss_rows[0].source_specificity == "general_reference"
        # The canonical source should have canonical_source_key populated.
        source = session.get(SourceModel, ss_rows[0].source_id)
        assert source is not None
        assert source.canonical_source_key is not None

    def test_claim_rows_carry_migration_backfill_override(
        self, session: Session
    ) -> None:
        _seed_ingredient_with_research(session)
        backfill_legacy_ingredients(session)
        session.commit()

        claims = session.query(SnapshotRegulatoryEntryModel).all()
        assert len(claims) == 1
        claim = claims[0]
        assert claim.admissible_for_scoring is True
        assert claim.human_override_admitted is True
        assert claim.human_override_reason_code == "migration_backfill"
        assert claim.support_origin == "general_knowledge"

    def test_promote_stamps_research_snapshot_id_on_accepted_truth(
        self, session: Session
    ) -> None:
        _seed_ingredient_with_research(session)
        result = backfill_legacy_ingredients(session)
        session.commit()

        reg = (
            session.query(RegulatoryEntryModel)
            .filter(RegulatoryEntryModel.ingredient_id == "ing-001")
            .first()
        )
        assert reg is not None
        assert reg.research_snapshot_id == result["ing-001"]

    def test_second_run_is_no_op_via_hash_idempotency(
        self, session: Session
    ) -> None:
        _seed_ingredient_with_research(session)

        first_result = backfill_legacy_ingredients(session)
        session.commit()
        count_after_first = session.query(ResearchSnapshotModel).count()

        second_result = backfill_legacy_ingredients(session)
        session.commit()
        count_after_second = session.query(ResearchSnapshotModel).count()

        assert count_after_first == count_after_second
        assert first_result["ing-001"] == second_result["ing-001"]

    def test_stub_ingredient_gets_empty_snapshot_without_error(
        self, session: Session
    ) -> None:
        _seed_stub_ingredient(session)
        result = backfill_legacy_ingredients(session)
        session.commit()

        assert "ing-stub" in result
        snap = session.query(ResearchSnapshotModel).first()
        assert snap is not None
        assert snap.ingredient_id == "ing-stub"
        assert snap.status == "active"
        # No claim rows for a stub.
        claims = session.query(SnapshotRegulatoryEntryModel).count()
        assert claims == 0

    def test_backfill_populates_assessment_ingredient_research_versions(
        self, session: Session
    ) -> None:
        """Spec §10 step 6: existing assessments gain ingredient_research_versions."""
        _seed_ingredient_with_research(session)
        # Create a product that uses the ingredient.
        session.add(
            ProductModel(
                id="prod-001",
                brand_id=None,
                product_name="Test Product",
                category="moisturizer",
                product_type="leave_on",
                formulation_version=1,
                purchase_urls=[],
                brand_claims=[],
            )
        )
        session.flush()
        session.add(
            ProductIngredientModel(
                product_id="prod-001",
                ingredient_id="ing-001",
                inci_position=1,
                estimated_concentration_min=0.1,
                estimated_concentration_max=0.5,
                concentration_estimation_method="inci_position",
                exceeds_threshold=False,
            )
        )
        # Create an assessment for the product (no versions yet).
        session.add(
            SafetyAssessmentModel(
                id="assess-001",
                product_id="prod-001",
                assessment_date=datetime.now(UTC),
                algorithm_version="1.0",
                composite_tier="generally_safe",
                confidence_level="moderate",
                data_coverage_percent=80.0,
                jurisdictions_checked=1,
                jurisdictions_total=5,
                source_count=1,
                freshness_status="current",
                ingredient_flags=[],
                product_flags=[],
                source_ids=[],
                ingredient_research_versions=None,
            )
        )
        session.commit()

        result = backfill_legacy_ingredients(session)
        session.commit()

        assessment = session.get(SafetyAssessmentModel, "assess-001")
        assert assessment is not None
        assert assessment.ingredient_research_versions is not None
        assert assessment.ingredient_research_versions["ing-001"] == result["ing-001"]

    def test_backfill_skips_assessments_with_existing_versions(
        self, session: Session
    ) -> None:
        """Idempotency: assessments that already have versions are not overwritten."""
        _seed_ingredient_with_research(session)
        session.add(
            ProductModel(
                id="prod-001",
                brand_id=None,
                product_name="Test Product",
                category="moisturizer",
                product_type="leave_on",
                formulation_version=1,
                purchase_urls=[],
                brand_claims=[],
            )
        )
        session.flush()
        session.add(
            ProductIngredientModel(
                product_id="prod-001",
                ingredient_id="ing-001",
                inci_position=1,
                estimated_concentration_min=0.1,
                estimated_concentration_max=0.5,
                concentration_estimation_method="inci_position",
                exceeds_threshold=False,
            )
        )
        existing_versions = {"ing-001": "old-snapshot-id"}
        session.add(
            SafetyAssessmentModel(
                id="assess-001",
                product_id="prod-001",
                assessment_date=datetime.now(UTC),
                algorithm_version="1.0",
                composite_tier="generally_safe",
                confidence_level="moderate",
                data_coverage_percent=80.0,
                jurisdictions_checked=1,
                jurisdictions_total=5,
                source_count=1,
                freshness_status="current",
                ingredient_flags=[],
                product_flags=[],
                source_ids=[],
                ingredient_research_versions=existing_versions,
            )
        )
        session.commit()

        backfill_legacy_ingredients(session)
        session.commit()

        assessment = session.get(SafetyAssessmentModel, "assess-001")
        assert assessment is not None
        # Should still have the old value, not overwritten.
        assert assessment.ingredient_research_versions == existing_versions
