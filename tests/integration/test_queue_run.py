"""Integration tests for queue-run command and queue policy classifier."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.application.queue_policy import (
    BlockerReason,
    calculate_priority,
    classify_admissibility_rejection,
    classify_batch_blocker,
    populate_product_frequency_scores,
)
from thedose.domain.research.entities import (
    ResearchQueueEntry,
    SnapshotRegulatoryEntry,
)
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.ingredient import IngredientModel
from thedose.infrastructure.persistence.models.product import (
    ProductIngredientModel,
    ProductModel,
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


def _make_reg_entry(
    origin: str = "directly_stated",
    specificity: str = "ingredient_specific",
    admissible: bool = True,
) -> SnapshotRegulatoryEntry:
    return SnapshotRegulatoryEntry(
        id=str(uuid.uuid4()),
        snapshot_id="snap-001",
        ingredient_id="ing-001",
        jurisdiction="cosing",
        status="approved",
        max_concentration=None,
        restriction_text=None,
        assessment_date=None,
        source_id="src-001",
        support_origin=origin,
        support_specificity=specificity,
        support_excerpt_json=None,
        admissible_for_scoring=admissible,
        rejection_reason=None if admissible else "test",
        human_override_admitted=None,
        human_override_reason_code=None,
        human_override_reason_notes=None,
        human_override_approved_by=None,
        human_override_approved_at=None,
    )


# --------------------------------------------------------------------------- #
# Blocker classification
# --------------------------------------------------------------------------- #
class TestClassifyAdmissibilityRejection:
    def test_admissible_returns_none(self) -> None:
        assert classify_admissibility_rejection(
            "directly_stated", "ingredient_specific"
        ) is None
        assert classify_admissibility_rejection(
            "regulatory_inference", "ingredient_specific"
        ) is None

    def test_general_reference_returns_missing_specific(self) -> None:
        assert classify_admissibility_rejection(
            "directly_stated", "general_reference"
        ) == BlockerReason.MISSING_INGREDIENT_SPECIFIC

    def test_class_specific_returns_missing_specific(self) -> None:
        assert classify_admissibility_rejection(
            "directly_stated", "class_specific"
        ) == BlockerReason.MISSING_INGREDIENT_SPECIFIC

    def test_secondary_reference_returns_missing_specific(self) -> None:
        assert classify_admissibility_rejection(
            "secondary_reference", "ingredient_specific"
        ) == BlockerReason.MISSING_INGREDIENT_SPECIFIC

    def test_general_knowledge_returns_missing_specific(self) -> None:
        assert classify_admissibility_rejection(
            "general_knowledge", "general_reference"
        ) == BlockerReason.MISSING_INGREDIENT_SPECIFIC


class TestClassifyBatchBlocker:
    def test_all_admissible_returns_none(self) -> None:
        assert classify_batch_blocker(
            [_make_reg_entry(admissible=True)], [], []
        ) is None

    def test_single_blocker_class_returns_it(self) -> None:
        assert classify_batch_blocker(
            [_make_reg_entry(
                origin="general_knowledge",
                specificity="general_reference",
                admissible=False,
            )],
            [], [],
        ) == BlockerReason.MISSING_INGREDIENT_SPECIFIC

    def test_all_inadmissible_same_reason_returns_that_reason(self) -> None:
        entries = [
            _make_reg_entry(
                origin="secondary_reference",
                specificity="ingredient_specific",
                admissible=False,
            ),
            _make_reg_entry(
                origin="general_knowledge",
                specificity="general_reference",
                admissible=False,
            ),
        ]
        # Both map to MISSING_INGREDIENT_SPECIFIC.
        assert classify_batch_blocker(entries, [], []) == (
            BlockerReason.MISSING_INGREDIENT_SPECIFIC
        )


# --------------------------------------------------------------------------- #
# Priority calculation
# --------------------------------------------------------------------------- #
class TestCalculatePriority:
    def test_higher_frequency_higher_priority(self) -> None:
        low = calculate_priority(
            product_frequency_score=1, attempt_count=0, has_missing_scopes=False,
        )
        high = calculate_priority(
            product_frequency_score=10, attempt_count=0, has_missing_scopes=False,
        )
        assert high > low

    def test_more_attempts_lower_priority(self) -> None:
        fresh = calculate_priority(
            product_frequency_score=10, attempt_count=0, has_missing_scopes=False,
        )
        tried = calculate_priority(
            product_frequency_score=10, attempt_count=5, has_missing_scopes=False,
        )
        assert fresh > tried

    def test_missing_scopes_bumps_priority(self) -> None:
        without = calculate_priority(
            product_frequency_score=10, attempt_count=0, has_missing_scopes=False,
        )
        with_missing = calculate_priority(
            product_frequency_score=10, attempt_count=0, has_missing_scopes=True,
        )
        assert with_missing > without

    def test_priority_never_negative(self) -> None:
        p = calculate_priority(
            product_frequency_score=0, attempt_count=100, has_missing_scopes=False,
        )
        assert p >= 0


# --------------------------------------------------------------------------- #
# populate_product_frequency_scores
# --------------------------------------------------------------------------- #
class TestPopulateFrequencyScores:
    def test_frequency_reflects_product_count(self, session: Session) -> None:
        # Ingredient in 3 products.
        session.add(IngredientModel(
            id="ing-001",
            inci_name="GLYCERIN",
            common_names=[],
            coverage_scope=[],
            pubmed_pmids=[],
            evidence_quality="none",
            known_concerns=[],
            known_benefits=[],
        ))
        for i in range(3):
            session.add(ProductModel(
                id=f"prod-{i}",
                brand_id=None,
                product_name=f"Product {i}",
                category="test",
                product_type="leave_on",
                formulation_version=1,
                purchase_urls=[],
                brand_claims=[],
            ))
            session.flush()
            session.add(ProductIngredientModel(
                product_id=f"prod-{i}",
                ingredient_id="ing-001",
                inci_position=1,
                estimated_concentration_min=0.1,
                estimated_concentration_max=0.5,
                concentration_estimation_method="inci_position",
                exceeds_threshold=False,
            ))
        session.flush()

        # Queue entry with frequency=0 initially.
        repo = SQLAlchemyResearchQueueRepository(session)
        repo.save(ResearchQueueEntry(
            id="q-001",
            ingredient_id="ing-001",
            required_scopes=["cosing"],
            missing_scopes=[],
            priority=0,
            status="pending",
            blocked_on=None,
            suggested_retrieval_method=None,
            failure_reason=None,
            attempt_count=0,
            last_attempted_at=None,
            product_frequency_score=0,
            upstream_version_at_research_time=None,
        ))
        session.flush()

        updated = populate_product_frequency_scores(session)
        assert updated == 1

        entry = repo.get_by_id("q-001")
        assert entry is not None
        assert entry.product_frequency_score == 3
        assert entry.priority > 0  # frequency * 10 boost


# --------------------------------------------------------------------------- #
# queue-run CLI semantics
# --------------------------------------------------------------------------- #
class TestQueueRunCLI:
    def test_queue_run_picks_highest_priority_first(
        self, session: Session,
    ) -> None:
        # Seed three entries with different priorities.
        for i, (ing_id, priority) in enumerate([
            ("ing-low", 1),
            ("ing-high", 100),
            ("ing-mid", 50),
        ]):
            session.add(IngredientModel(
                id=ing_id,
                inci_name=f"NAME_{ing_id}",
                common_names=[],
                coverage_scope=[],
                pubmed_pmids=[],
                evidence_quality="none",
                known_concerns=[],
                known_benefits=[],
            ))
        session.flush()

        repo = SQLAlchemyResearchQueueRepository(session)
        for ing_id, priority in [("ing-low", 1), ("ing-high", 100), ("ing-mid", 50)]:
            repo.save(ResearchQueueEntry(
                id=f"q-{ing_id}",
                ingredient_id=ing_id,
                required_scopes=["cosing"],
                missing_scopes=[],
                priority=priority,
                status="pending",
                blocked_on=None,
                suggested_retrieval_method=None,
                failure_reason=None,
                attempt_count=0,
                last_attempted_at=None,
                product_frequency_score=0,
                upstream_version_at_research_time=None,
            ))
        session.flush()

        entries = repo.list_by_priority(limit=10)
        assert len(entries) == 3
        assert entries[0].ingredient_id == "ing-high"
        assert entries[1].ingredient_id == "ing-mid"
        assert entries[2].ingredient_id == "ing-low"
