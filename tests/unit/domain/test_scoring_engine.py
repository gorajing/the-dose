"""Comprehensive tests for tier synthesis, confidence calculation, and scoring engine.

Written TDD-first: these tests define the expected behaviour
before the implementation exists.
"""

from __future__ import annotations

from datetime import date, datetime

import pytest

from thedose.domain.assessments.entities import (
    AssessmentStatus,
    AssessmentTier,
    ConfidenceLevel,
    FlagType,
    IngredientFlag,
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
from thedose.domain.products.entities import Product, ProductIngredient
from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductFormat,
    ProductType,
)
from thedose.domain.scoring.confidence import calculate_confidence
from thedose.domain.scoring.engine import ALGORITHM_VERSION, assess_product
from thedose.domain.scoring.tiers import synthesize_tier


# --------------------------------------------------------------------------- #
# Helper: build an Ingredient with sensible defaults
# --------------------------------------------------------------------------- #
def _make_ingredient(**overrides) -> Ingredient:
    defaults: dict = dict(
        id="ing-001",
        cas_number=CASNumber("7732-18-5"),
        inci_name=INCIName("Aqua"),
        common_names=["Water"],
        chemical_formula="H2O",
        ingredient_class=IngredientClass.humectant,
        last_researched_at=datetime(2025, 1, 1, 0, 0),
        imported_at=datetime(2025, 1, 1, 0, 0),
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


def _reg(
    jurisdiction: Jurisdiction,
    status: RegulatoryStatus = RegulatoryStatus.approved,
    assessment_date: date | None = None,
    source_id: str = "src-001",
) -> RegulatoryEntry:
    return RegulatoryEntry(
        ingredient_id="ing-001",
        jurisdiction=jurisdiction,
        status=status,
        max_concentration=None,
        conditions=None,
        assessment_date=assessment_date,
        source_id=source_id,
    )


def _threshold(
    product_type: ProductType = ProductType.leave_on,
    safe_concentration: float = 1.0,
    source_id: str = "src-002",
) -> SafetyThreshold:
    return SafetyThreshold(
        ingredient_id="ing-001",
        product_type=product_type,
        safe_concentration=safe_concentration,
        threshold_source="CIR",
        threshold_date=None,
        source_id=source_id,
    )


def _byproduct(
    name: str = "1,4-Dioxane",
    safety_threshold: float | None = 10.0,
    source_id: str = "src-010",
) -> Byproduct:
    return Byproduct(
        ingredient_id="ing-001",
        byproduct_name=name,
        byproduct_cas=None,
        formation_process="ethoxylation",
        typical_contamination_level=None,
        safety_threshold=safety_threshold,
        detectable_on_label=False,
        source_id=source_id,
    )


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


# =========================================================================== #
# Tier Synthesis
# =========================================================================== #
class TestSynthesizeTier:
    def test_concerns_identified_exceeds_threshold(self) -> None:
        """CONCERNS_IDENTIFIED when exceeds_threshold flag present."""
        flags = [
            IngredientFlag(
                ingredient_id="ing-001",
                flag_type=FlagType.exceeds_threshold,
                explanation="Exceeds threshold",
            ),
        ]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=0.9)
        assert tier is AssessmentTier.concerns_identified

    def test_concerns_identified_banned(self) -> None:
        """CONCERNS_IDENTIFIED when banned_somewhere flag present."""
        flags = [
            IngredientFlag(
                ingredient_id="ing-001",
                flag_type=FlagType.banned_somewhere,
                explanation="Banned in a jurisdiction",
            ),
        ]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=0.9)
        assert tier is AssessmentTier.concerns_identified

    def test_concerns_identified_two_byproduct_risk_flags(self) -> None:
        """CONCERNS_IDENTIFIED when 2+ byproduct_risk flags present."""
        flags = [
            IngredientFlag(
                ingredient_id="ing-001",
                flag_type=FlagType.byproduct_risk,
                explanation="Byproduct risk #1",
            ),
            IngredientFlag(
                ingredient_id="ing-002",
                flag_type=FlagType.byproduct_risk,
                explanation="Byproduct risk #2",
            ),
        ]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=0.9)
        assert tier is AssessmentTier.concerns_identified

    def test_insufficient_data_low_coverage(self) -> None:
        """INSUFFICIENT_DATA when coverage < 0.7."""
        flags: list[IngredientFlag] = []
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=0.5)
        assert tier is AssessmentTier.insufficient_data

    def test_generally_safe_with_minor_flags(self) -> None:
        """GENERALLY_SAFE with minor flags (aging_data, etc.)."""
        flags = [
            IngredientFlag(
                ingredient_id="ing-001",
                flag_type=FlagType.aging_data,
                explanation="Data is 7 years old",
            ),
            IngredientFlag(
                ingredient_id="ing-001",
                flag_type=FlagType.limited_jurisdiction_coverage,
                explanation="Only 2/5 jurisdictions",
            ),
        ]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=0.9)
        assert tier is AssessmentTier.generally_safe

    def test_verified_safe_no_flags_no_limited_jurisdiction(self) -> None:
        """VERIFIED_SAFE when no flags AND has_limited_jurisdiction=False."""
        flags: list[IngredientFlag] = []
        tier = synthesize_tier(
            flags,
            ingredient_weight_data_coverage=0.9,
            has_limited_jurisdiction=False,
        )
        assert tier is AssessmentTier.verified_safe

    def test_verified_safe_blocked_by_limited_jurisdiction(self) -> None:
        """VERIFIED_SAFE blocked when has_limited_jurisdiction=True -> GENERALLY_SAFE."""
        flags: list[IngredientFlag] = []
        tier = synthesize_tier(
            flags,
            ingredient_weight_data_coverage=0.9,
            has_limited_jurisdiction=True,
        )
        assert tier is AssessmentTier.generally_safe

    def test_concerns_take_priority_over_insufficient_data(self) -> None:
        """CONCERNS_IDENTIFIED takes priority even if coverage < 0.7."""
        flags = [
            IngredientFlag(
                ingredient_id="ing-001",
                flag_type=FlagType.exceeds_threshold,
                explanation="Exceeds threshold",
            ),
        ]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=0.3)
        assert tier is AssessmentTier.concerns_identified

    def test_one_byproduct_risk_flag_not_enough_for_concerns(self) -> None:
        """Single byproduct_risk flag does NOT trigger CONCERNS_IDENTIFIED."""
        flags = [
            IngredientFlag(
                ingredient_id="ing-001",
                flag_type=FlagType.byproduct_risk,
                explanation="Byproduct risk",
            ),
        ]
        tier = synthesize_tier(flags, ingredient_weight_data_coverage=0.9)
        assert tier is AssessmentTier.generally_safe


# =========================================================================== #
# Confidence Calculation
# =========================================================================== #
class TestCalculateConfidence:
    def test_high_confidence(self) -> None:
        """HIGH: >0.8 coverage + >50% high-confidence methods."""
        level = calculate_confidence(
            weight_with_adequate_data=0.85,
            concentration_methods=[
                ConcentrationMethod.brand_disclosure,
                ConcentrationMethod.regulatory_max,
                ConcentrationMethod.inci_position,
            ],
        )
        assert level is ConfidenceLevel.high

    def test_moderate_confidence(self) -> None:
        """MODERATE: 0.5-0.8 coverage."""
        level = calculate_confidence(
            weight_with_adequate_data=0.6,
            concentration_methods=[
                ConcentrationMethod.brand_disclosure,
            ],
        )
        assert level is ConfidenceLevel.moderate

    def test_low_confidence(self) -> None:
        """LOW: <0.5 coverage."""
        level = calculate_confidence(
            weight_with_adequate_data=0.3,
            concentration_methods=[
                ConcentrationMethod.inci_position,
            ],
        )
        assert level is ConfidenceLevel.low

    def test_high_coverage_but_low_confidence_methods(self) -> None:
        """HIGH coverage but <=50% high-confidence methods -> MODERATE."""
        level = calculate_confidence(
            weight_with_adequate_data=0.9,
            concentration_methods=[
                ConcentrationMethod.inci_position,
                ConcentrationMethod.one_percent_rule,
                ConcentrationMethod.brand_disclosure,
            ],
        )
        # Only 1/3 are high-confidence => not >50% => MODERATE
        assert level is ConfidenceLevel.moderate

    def test_empty_methods_with_high_coverage(self) -> None:
        """No methods at all with high coverage -> MODERATE (can't have >50%)."""
        level = calculate_confidence(
            weight_with_adequate_data=0.9,
            concentration_methods=[],
        )
        assert level is ConfidenceLevel.moderate

    def test_boundary_0_5_coverage(self) -> None:
        """Exactly 0.5 coverage is MODERATE."""
        level = calculate_confidence(
            weight_with_adequate_data=0.5,
            concentration_methods=[ConcentrationMethod.brand_disclosure],
        )
        assert level is ConfidenceLevel.moderate

    def test_boundary_0_8_coverage_with_good_methods(self) -> None:
        """Exactly 0.8 coverage is NOT >0.8 -> MODERATE."""
        level = calculate_confidence(
            weight_with_adequate_data=0.8,
            concentration_methods=[ConcentrationMethod.brand_disclosure],
        )
        assert level is ConfidenceLevel.moderate


# =========================================================================== #
# Full Engine
# =========================================================================== #
class TestAssessProduct:
    def test_successful_assessment_generally_safe(self) -> None:
        """Researched ingredient produces GENERALLY_SAFE (Phase 1, only 2 jurisdictions)."""
        ref = date(2026, 1, 1)
        ingredient = _make_ingredient(
            id="ing-001",
            evidence_quality=EvidenceQuality.extensive,
            pubmed_pmids=[f"pmid-{i}" for i in range(55)],
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date(2023, 6, 1), source_id="src-cosing"),
                _reg(Jurisdiction.cir, assessment_date=date(2024, 1, 1), source_id="src-cir"),
            ],
            safety_thresholds=[_threshold(safe_concentration=10.0, source_id="src-thresh")],
            byproducts=[],
        )
        product = _make_product(
            ingredients=[
                _product_ingredient(
                    ingredient_id="ing-001",
                    min_pct=0.1,
                    max_pct=0.5,
                    method=ConcentrationMethod.brand_disclosure,
                ),
            ],
        )

        result = assess_product(
            product=product,
            ingredients=[ingredient],
            reference_date=ref,
        )

        assert result.composite_tier is AssessmentTier.generally_safe
        assert result.status is AssessmentStatus.draft
        assert result.algorithm_version == ALGORITHM_VERSION
        assert result.product_id == "prod-001"

    def test_refuses_stub_ingredients(self) -> None:
        """Raises ValueError when any ingredient is a stub."""
        stub = _make_ingredient(
            coverage_scope=[], last_researched_at=None, imported_at=None
        )
        product = _make_product(
            ingredients=[
                _product_ingredient(ingredient_id="ing-001"),
            ],
        )

        with pytest.raises(ValueError, match="stub"):
            assess_product(product=product, ingredients=[stub])

    def test_trust_metadata_populated(self) -> None:
        """TrustMetadata is populated with non-None/empty fields."""
        ref = date(2026, 1, 1)
        ingredient = _make_ingredient(
            id="ing-001",
            evidence_quality=EvidenceQuality.extensive,
            pubmed_pmids=[f"pmid-{i}" for i in range(55)],
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date(2023, 6, 1), source_id="src-cosing"),
                _reg(Jurisdiction.cir, assessment_date=date(2024, 1, 1), source_id="src-cir"),
            ],
            safety_thresholds=[_threshold(safe_concentration=10.0, source_id="src-thresh")],
        )
        product = _make_product(
            ingredients=[
                _product_ingredient(ingredient_id="ing-001"),
            ],
        )

        result = assess_product(
            product=product,
            ingredients=[ingredient],
            reference_date=ref,
        )

        tm = result.trust_metadata
        assert tm.data_coverage_percent > 0
        assert tm.jurisdictions_checked > 0
        assert tm.jurisdictions_total == 5
        assert tm.source_count > 0
        assert tm.authoritative_source_count is None  # resolved later
        assert tm.freshness_status in ("current", "aging", "stale")
        assert tm.assessment_scope_note  # non-empty

    def test_source_ids_collected(self) -> None:
        """source_ids collected from regulatory entries, thresholds, and byproducts."""
        ref = date(2026, 1, 1)
        ingredient = _make_ingredient(
            id="ing-001",
            evidence_quality=EvidenceQuality.extensive,
            pubmed_pmids=[f"pmid-{i}" for i in range(55)],
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date(2023, 6, 1), source_id="src-cosing"),
                _reg(Jurisdiction.cir, assessment_date=date(2024, 1, 1), source_id="src-cir"),
            ],
            safety_thresholds=[_threshold(safe_concentration=10.0, source_id="src-thresh")],
            byproducts=[_byproduct(source_id="src-byp")],
        )
        product = _make_product(
            ingredients=[
                _product_ingredient(ingredient_id="ing-001"),
            ],
        )

        result = assess_product(
            product=product,
            ingredients=[ingredient],
            reference_date=ref,
        )

        assert "src-cosing" in result.source_ids
        assert "src-cir" in result.source_ids
        assert "src-thresh" in result.source_ids
        assert "src-byp" in result.source_ids
        # source_ids should be sorted
        assert result.source_ids == sorted(result.source_ids)

    def test_multiple_ingredients(self) -> None:
        """Engine handles multiple ingredients correctly."""
        ref = date(2026, 1, 1)
        ing1 = _make_ingredient(
            id="ing-001",
            evidence_quality=EvidenceQuality.extensive,
            pubmed_pmids=[f"pmid-{i}" for i in range(55)],
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date(2023, 6, 1), source_id="src-r1"),
            ],
            safety_thresholds=[_threshold(safe_concentration=10.0, source_id="src-t1")],
        )
        ing2 = _make_ingredient(
            id="ing-002",
            cas_number=CASNumber("56-81-5"),  # glycerin
            inci_name=INCIName("Glycerin"),
            evidence_quality=EvidenceQuality.moderate,
            pubmed_pmids=[f"pmid-{i}" for i in range(25)],
            regulatory_entries=[
                _reg(Jurisdiction.cir, assessment_date=date(2022, 3, 1), source_id="src-r2"),
            ],
            safety_thresholds=[
                SafetyThreshold(
                    ingredient_id="ing-002",
                    product_type=ProductType.leave_on,
                    safe_concentration=5.0,
                    threshold_source="CIR",
                    threshold_date=None,
                    source_id="src-t2",
                ),
            ],
        )
        product = _make_product(
            ingredients=[
                _product_ingredient(ingredient_id="ing-001", inci_position=1),
                _product_ingredient(
                    ingredient_id="ing-002",
                    inci_position=2,
                    min_pct=0.5,
                    max_pct=1.0,
                ),
            ],
        )

        result = assess_product(
            product=product,
            ingredients=[ing1, ing2],
            reference_date=ref,
        )

        assert result.composite_tier in (
            AssessmentTier.generally_safe,
            AssessmentTier.insufficient_data,
        )
        assert len(result.source_ids) >= 2
        assert result.source_ids == sorted(result.source_ids)

    def test_assessment_has_id_and_date(self) -> None:
        """Assessment is populated with id and assessment_date."""
        ref = date(2026, 1, 1)
        ingredient = _make_ingredient(
            id="ing-001",
            evidence_quality=EvidenceQuality.extensive,
            pubmed_pmids=[f"pmid-{i}" for i in range(55)],
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date(2023, 6, 1)),
            ],
            safety_thresholds=[_threshold(safe_concentration=10.0)],
        )
        product = _make_product(
            ingredients=[_product_ingredient(ingredient_id="ing-001")],
        )

        result = assess_product(
            product=product,
            ingredients=[ingredient],
            reference_date=ref,
        )

        assert result.id  # non-empty
        assert result.assessment_date is not None

    def test_raises_when_ingredient_missing_from_map(self) -> None:
        """Raises ValueError if product references ingredient not in supplied list."""
        product = _make_product(
            ingredients=[
                _product_ingredient(ingredient_id="ing-missing"),
            ],
        )
        # Supply no ingredients at all
        with pytest.raises(ValueError, match="not supplied"):
            assess_product(product=product, ingredients=[], reference_date=date(2026, 1, 1))

    def test_scope_note_names_missing_jurisdictions(self) -> None:
        """Scope note lists which jurisdictions are missing, not a generic message."""
        ref = date(2026, 1, 1)
        ingredient = _make_ingredient(
            id="ing-001",
            evidence_quality=EvidenceQuality.extensive,
            pubmed_pmids=[f"pmid-{i}" for i in range(55)],
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date(2023, 6, 1), source_id="src-cosing"),
                _reg(Jurisdiction.cir, assessment_date=date(2024, 1, 1), source_id="src-cir"),
            ],
            safety_thresholds=[_threshold(safe_concentration=10.0, source_id="src-thresh")],
        )
        product = _make_product(
            ingredients=[_product_ingredient(ingredient_id="ing-001")],
        )

        result = assess_product(product=product, ingredients=[ingredient], reference_date=ref)

        note = result.trust_metadata.assessment_scope_note
        assert "2/5" in note
        assert "cosing" in note
        assert "cir" in note
        # Missing jurisdictions should be named
        assert "fda" in note
        assert "prop65" in note
        assert "sccs" in note
