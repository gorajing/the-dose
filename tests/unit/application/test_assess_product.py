"""Tests for AssessProductUseCase.

Written TDD-first: these tests define the expected behaviour
before the implementation exists.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from unittest.mock import MagicMock

import pytest

from thedose.domain.assessments.entities import (
    AssessmentStatus,
    AssessmentTier,
    ConfidenceLevel,
    SafetyAssessment,
    TrustMetadata,
)
from thedose.domain.ingredients.entities import (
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
from thedose.domain.products.entities import Product, ProductIngredient
from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductFormat,
    ProductType,
)
from thedose.domain.sources.entities import AuthorityLevel, Source, SourceType


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _make_ingredient(**overrides) -> Ingredient:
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
        regulatory_entries=[],
        safety_thresholds=[],
        byproducts=[],
        pubmed_pmids=[],
        evidence_summary="Well studied",
        evidence_quality=EvidenceQuality.extensive,
        known_concerns=[],
        known_benefits=["hydration"],
        ewg_score=1,
        ewg_score_date=date(2024, 1, 1),
        ewg_data_gaps=None,
    )
    defaults.update(overrides)
    return Ingredient(**defaults)


def _make_product(**overrides) -> Product:
    defaults: dict = dict(
        id="prod-001",
        brand_id="brand-001",
        product_name="Test Moisturizer",
        upc_barcode=None,
        category="moisturizer",
        subcategory=None,
        product_type=ProductType.leave_on,
        format=ProductFormat.cream,
        price=None,
        size=None,
        price_per_oz=None,
        purchase_urls=[],
        ingredients=[],
        inci_source_url=None,
        inci_verified_date=None,
        formulation_version=1,
        brand_claims=[],
    )
    defaults.update(overrides)
    return Product(**defaults)


def _product_ingredient(
    ingredient_id: str = "ing-001",
    inci_position: int = 1,
    min_pct: float = 0.1,
    max_pct: float = 0.5,
    method: ConcentrationMethod = ConcentrationMethod.brand_disclosure,
) -> ProductIngredient:
    return ProductIngredient(
        product_id="prod-001",
        ingredient_id=ingredient_id,
        inci_position=inci_position,
        concentration=ConcentrationRange(min_pct=min_pct, max_pct=max_pct),
        concentration_method=method,
        exceeds_threshold=False,
        threshold_applied=None,
    )


def _make_source(
    source_id: str = "src-001",
    authority: AuthorityLevel = AuthorityLevel.regulatory,
) -> Source:
    return Source(
        id=source_id,
        source_type=SourceType.cosing_entry,
        title="CosIng Entry",
        url="https://example.com",
        publication_date=date(2024, 1, 1),
        last_verified_date=date(2024, 6, 1),
        authority_level=authority,
        retrieval_method="api",
        date_retrieved=datetime(2024, 6, 1, tzinfo=UTC),
    )


def _make_assessment(
    product_id: str = "prod-001",
    source_ids: list[str] | None = None,
) -> SafetyAssessment:
    return SafetyAssessment(
        id="assess-001",
        product_id=product_id,
        assessment_date=datetime.now(UTC),
        algorithm_version="1.0",
        composite_tier=AssessmentTier.generally_safe,
        confidence_level=ConfidenceLevel.moderate,
        trust_metadata=TrustMetadata(
            data_coverage_percent=80.0,
            jurisdictions_checked=2,
            jurisdictions_total=5,
            source_count=3,
            authoritative_source_count=None,
            freshness_status="current",
            assessment_scope_note="Based on 2/5 jurisdictions.",
        ),
        ingredient_flags=[],
        product_flags=[],
        status=AssessmentStatus.draft,
        source_ids=source_ids or ["src-cosing", "src-cir"],
    )


def _build_mock_repos():
    """Return (product_repo, ingredient_repo, assessment_repo, source_repo) as MagicMocks."""
    product_repo = MagicMock()
    ingredient_repo = MagicMock()
    assessment_repo = MagicMock()
    source_repo = MagicMock()
    return product_repo, ingredient_repo, assessment_repo, source_repo


# =========================================================================== #
# AssessProductUseCase Tests
# =========================================================================== #
class TestAssessProductExecute:
    """Tests for AssessProductUseCase.execute()."""

    def test_successful_assessment_saves_and_returns_draft(self) -> None:
        """A successful assessment is saved to the repo and returned with status=DRAFT."""
        from thedose.application.assess_product import AssessProductUseCase

        product_repo, ingredient_repo, assessment_repo, source_repo = _build_mock_repos()

        ingredient = _make_ingredient(
            id="ing-001",
            regulatory_entries=[
                RegulatoryEntry(
                    ingredient_id="ing-001",
                    jurisdiction=Jurisdiction.cosing,
                    status=RegulatoryStatus.approved,
                    max_concentration=None,
                    conditions=None,
                    assessment_date=date(2023, 6, 1),
                    source_id="src-cosing",
                ),
                RegulatoryEntry(
                    ingredient_id="ing-001",
                    jurisdiction=Jurisdiction.cir,
                    status=RegulatoryStatus.approved,
                    max_concentration=None,
                    conditions=None,
                    assessment_date=date(2024, 1, 1),
                    source_id="src-cir",
                ),
            ],
            safety_thresholds=[
                SafetyThreshold(
                    ingredient_id="ing-001",
                    product_type=ProductType.leave_on,
                    safe_concentration=10.0,
                    threshold_source="CIR",
                    threshold_date=None,
                    source_id="src-thresh",
                ),
            ],
        )

        product = _make_product(
            ingredients=[_product_ingredient(ingredient_id="ing-001")],
        )

        # Wire up mock returns
        product_repo.get_by_id.return_value = product
        ingredient_repo.get_by_id.return_value = ingredient
        source_repo.get_by_id.return_value = _make_source(
            source_id="src-cosing", authority=AuthorityLevel.regulatory
        )

        uc = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
            source_repo=source_repo,
        )

        result = uc.execute("prod-001")

        assert result.status is AssessmentStatus.draft
        assert result.product_id == "prod-001"
        assessment_repo.save.assert_called_once_with(result)

    def test_raises_value_error_for_missing_product(self) -> None:
        """Raises ValueError when the product is not found."""
        from thedose.application.assess_product import AssessProductUseCase

        product_repo, ingredient_repo, assessment_repo, source_repo = _build_mock_repos()
        product_repo.get_by_id.return_value = None

        uc = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
            source_repo=source_repo,
        )

        with pytest.raises(ValueError, match="not found"):
            uc.execute("prod-missing")

    def test_resolves_authoritative_source_count(self) -> None:
        """authoritative_source_count is resolved by counting REGULATORY + PEER_REVIEWED sources."""
        from thedose.application.assess_product import AssessProductUseCase

        product_repo, ingredient_repo, assessment_repo, source_repo = _build_mock_repos()

        ingredient = _make_ingredient(
            id="ing-001",
            regulatory_entries=[
                RegulatoryEntry(
                    ingredient_id="ing-001",
                    jurisdiction=Jurisdiction.cosing,
                    status=RegulatoryStatus.approved,
                    max_concentration=None,
                    conditions=None,
                    assessment_date=date(2023, 6, 1),
                    source_id="src-cosing",
                ),
                RegulatoryEntry(
                    ingredient_id="ing-001",
                    jurisdiction=Jurisdiction.cir,
                    status=RegulatoryStatus.approved,
                    max_concentration=None,
                    conditions=None,
                    assessment_date=date(2024, 1, 1),
                    source_id="src-cir",
                ),
            ],
            safety_thresholds=[
                SafetyThreshold(
                    ingredient_id="ing-001",
                    product_type=ProductType.leave_on,
                    safe_concentration=10.0,
                    threshold_source="CIR",
                    threshold_date=None,
                    source_id="src-thresh",
                ),
            ],
        )

        product = _make_product(
            ingredients=[_product_ingredient(ingredient_id="ing-001")],
        )

        product_repo.get_by_id.return_value = product
        ingredient_repo.get_by_id.return_value = ingredient

        # Two regulatory sources, one industry source
        def source_side_effect(source_id: str) -> Source:
            authority_map = {
                "src-cosing": AuthorityLevel.regulatory,
                "src-cir": AuthorityLevel.peer_reviewed,
                "src-thresh": AuthorityLevel.industry,
            }
            return _make_source(source_id=source_id, authority=authority_map[source_id])

        source_repo.get_by_id.side_effect = source_side_effect

        uc = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
            source_repo=source_repo,
        )

        result = uc.execute("prod-001")

        # src-cosing (regulatory) + src-cir (peer_reviewed) = 2 authoritative
        assert result.trust_metadata.authoritative_source_count == 2


class TestAssessProductCheckReadiness:
    """Tests for AssessProductUseCase.check_readiness()."""

    def test_blocking_reasons_for_stubs(self) -> None:
        """Stub ingredients produce blocking_reasons and ready=False."""
        from thedose.application.assess_product import AssessProductUseCase

        product_repo, ingredient_repo, assessment_repo, source_repo = _build_mock_repos()

        stub_ingredient = _make_ingredient(
            id="ing-stub",
            inci_name=INCIName("CETEARYL ALCOHOL"),
            coverage_scope=[],
            last_researched_at=None,
            imported_at=None,
        )

        product = _make_product(
            ingredients=[
                _product_ingredient(ingredient_id="ing-stub"),
            ],
        )

        product_repo.get_by_id.return_value = product
        ingredient_repo.get_by_id.return_value = stub_ingredient

        uc = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
            source_repo=source_repo,
        )

        report = uc.check_readiness("prod-001")

        assert report.ready is False
        assert len(report.blocking_reasons) >= 1
        assert any("CETEARYL ALCOHOL" in br.ingredient_name for br in report.blocking_reasons)

    def test_blocking_reasons_for_missing_ingredient(self) -> None:
        """Ingredient not found in repo produces a blocking reason."""
        from thedose.application.assess_product import AssessProductUseCase

        product_repo, ingredient_repo, assessment_repo, source_repo = _build_mock_repos()

        product = _make_product(
            ingredients=[
                _product_ingredient(ingredient_id="ing-missing"),
            ],
        )

        product_repo.get_by_id.return_value = product
        ingredient_repo.get_by_id.return_value = None

        uc = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
            source_repo=source_repo,
        )

        report = uc.check_readiness("prod-001")

        assert report.ready is False
        assert len(report.blocking_reasons) >= 1
        assert any("lookup_not_attempted" in br.reason for br in report.blocking_reasons)

    def test_ready_with_complete_ingredients(self) -> None:
        """Fully researched ingredients -> ready=True."""
        from thedose.application.assess_product import AssessProductUseCase

        product_repo, ingredient_repo, assessment_repo, source_repo = _build_mock_repos()

        ingredient = _make_ingredient(
            id="ing-001",
            regulatory_entries=[
                RegulatoryEntry(
                    ingredient_id="ing-001",
                    jurisdiction=Jurisdiction.cosing,
                    status=RegulatoryStatus.approved,
                    max_concentration=None,
                    conditions=None,
                    assessment_date=date(2023, 6, 1),
                    source_id="src-cosing",
                ),
            ],
            safety_thresholds=[
                SafetyThreshold(
                    ingredient_id="ing-001",
                    product_type=ProductType.leave_on,
                    safe_concentration=10.0,
                    threshold_source="CIR",
                    threshold_date=None,
                    source_id="src-thresh",
                ),
            ],
        )

        product = _make_product(
            ingredients=[_product_ingredient(ingredient_id="ing-001")],
        )

        product_repo.get_by_id.return_value = product
        ingredient_repo.get_by_id.return_value = ingredient

        uc = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
            source_repo=source_repo,
        )

        report = uc.check_readiness("prod-001")

        assert report.ready is True
        assert len(report.blocking_reasons) == 0

    def test_warning_no_regulatory_data(self) -> None:
        """Ingredient with no regulatory entries produces a warning."""
        from thedose.application.assess_product import AssessProductUseCase

        product_repo, ingredient_repo, assessment_repo, source_repo = _build_mock_repos()

        ingredient = _make_ingredient(
            id="ing-001",
            regulatory_entries=[],  # No regulatory data
            safety_thresholds=[
                SafetyThreshold(
                    ingredient_id="ing-001",
                    product_type=ProductType.leave_on,
                    safe_concentration=10.0,
                    threshold_source="CIR",
                    threshold_date=None,
                    source_id="src-thresh",
                ),
            ],
        )

        product = _make_product(
            ingredients=[_product_ingredient(ingredient_id="ing-001")],
        )

        product_repo.get_by_id.return_value = product
        ingredient_repo.get_by_id.return_value = ingredient

        uc = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
            source_repo=source_repo,
        )

        report = uc.check_readiness("prod-001")

        assert report.ready is True
        assert any("no_regulatory_data" in w.reason for w in report.warning_reasons)

    def test_check_readiness_raises_for_missing_product(self) -> None:
        """Raises ValueError when product not found."""
        from thedose.application.assess_product import AssessProductUseCase

        product_repo, ingredient_repo, assessment_repo, source_repo = _build_mock_repos()
        product_repo.get_by_id.return_value = None

        uc = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
            source_repo=source_repo,
        )

        with pytest.raises(ValueError, match="not found"):
            uc.check_readiness("prod-missing")

    def test_estimated_outcome_likely_insufficient_when_many_warnings(self) -> None:
        """When >30% of ingredients have warnings, estimated_outcome says likely INSUFFICIENT_DATA."""
        from thedose.application.assess_product import AssessProductUseCase

        product_repo, ingredient_repo, assessment_repo, source_repo = _build_mock_repos()

        # Create an ingredient with no regulatory data (will warn)
        ingredient = _make_ingredient(
            id="ing-001",
            regulatory_entries=[],
            safety_thresholds=[],
            evidence_quality=EvidenceQuality.none,
        )

        product = _make_product(
            ingredients=[_product_ingredient(ingredient_id="ing-001")],
        )

        product_repo.get_by_id.return_value = product
        ingredient_repo.get_by_id.return_value = ingredient

        uc = AssessProductUseCase(
            product_repo=product_repo,
            ingredient_repo=ingredient_repo,
            assessment_repo=assessment_repo,
            source_repo=source_repo,
        )

        report = uc.check_readiness("prod-001")

        # 1/1 = 100% > 30%, so estimated outcome should indicate insufficient data
        assert report.ready is True
        assert report.estimated_outcome is not None
        assert "INSUFFICIENT_DATA" in report.estimated_outcome
