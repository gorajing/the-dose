"""Single source of truth for the readiness rule matrix.

test_assess_product.py deliberately does NOT duplicate these tests --
it is focused on orchestration and execute()-enforcement.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from unittest.mock import MagicMock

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
        last_researched_at=(
            last_researched_at if last_researched_at is not None else datetime.now(UTC)
        ),
        imported_at=datetime.now(UTC),
        coverage_scope=(
            coverage_scope
            if coverage_scope is not None
            else [ResearchScope.cosing, ResearchScope.cir]
        ),
        regulatory_entries=regulatory_entries
        if regulatory_entries is not None
        else [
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

    def test_coverage_incomplete_is_warning_not_blocker(self) -> None:
        """Tranche 3 coverage-tier policy: partial coverage is a warning,
        not a blocker. Assessment proceeds with reduced confidence."""
        uc, prod, ing, _, _ = _build_use_case()
        prod.get_by_id.return_value = _make_product_with_one_ingredient()
        ing.get_by_id.return_value = _make_ingredient(
            coverage_scope=[ResearchScope.cosing]  # missing cir
        )

        report = uc.check_readiness("prod-001")

        assert report.ready is True  # No longer blocking
        incomplete = [
            wr for wr in report.warning_reasons if wr.reason == "coverage_incomplete"
        ]
        assert len(incomplete) == 1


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
