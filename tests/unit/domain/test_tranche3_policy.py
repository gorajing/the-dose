"""Unit tests for Tranche 3 policy changes.

Tests: inferred-authoritative confidence downgrade, snapshot-age
staleness flag, coverage-tier readiness behavior.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from thedose.domain.assessments.entities import (
    ConfidenceLevel,
    FlagType,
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
from thedose.domain.scoring.confidence import calculate_confidence
from thedose.domain.scoring.engine import assess_product


def _make_ingredient(
    *,
    regulatory_entries: list[RegulatoryEntry] | None = None,
    last_researched_at: datetime | None = None,
    **overrides,
) -> Ingredient:
    defaults = dict(
        id="ing-001",
        cas_number=CASNumber("56-81-5"),
        inci_name=INCIName("GLYCERIN"),
        common_names=["Glycerin"],
        chemical_formula="C3H8O3",
        ingredient_class=IngredientClass.humectant,
        last_researched_at=last_researched_at or datetime.now(UTC),
        imported_at=datetime.now(UTC),
        coverage_scope=[ResearchScope.cosing, ResearchScope.cir],
        regulatory_entries=regulatory_entries or [],
        safety_thresholds=[
            SafetyThreshold(
                ingredient_id="ing-001",
                product_type=ProductType.leave_on,
                safe_concentration=10.0,
                threshold_source="CIR",
                threshold_date=None,
                source_id="src-001",
            ),
        ],
        byproducts=[],
        pubmed_pmids=[],
        evidence_summary="Well studied",
        evidence_quality=EvidenceQuality.extensive,
        known_concerns=[],
        known_benefits=[],
        ewg_score=None,
        ewg_score_date=None,
        ewg_data_gaps=None,
    )
    defaults.update(overrides)
    return Ingredient(**defaults)


def _make_reg_entry(
    jurisdiction: str = "cosing",
    inferred: bool = False,
) -> RegulatoryEntry:
    return RegulatoryEntry(
        ingredient_id="ing-001",
        jurisdiction=Jurisdiction(jurisdiction),
        status=RegulatoryStatus.approved,
        max_concentration=None,
        conditions=None,
        assessment_date=date(2024, 1, 1),
        source_id="src-001",
        inferred_authoritative=inferred,
    )


def _make_product(ingredient_ids: list[str] | None = None) -> Product:
    ids = ingredient_ids or ["ing-001"]
    return Product(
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
        ingredients=[
            ProductIngredient(
                product_id="prod-001",
                ingredient_id=iid,
                inci_position=i + 1,
                concentration=ConcentrationRange(min_pct=0.1, max_pct=0.5),
                concentration_method=ConcentrationMethod.brand_disclosure,
                exceeds_threshold=False,
                threshold_applied=None,
            )
            for i, iid in enumerate(ids)
        ],
        inci_source_url=None,
        inci_verified_date=None,
        formulation_version=1,
        brand_claims=[],
    )


# --------------------------------------------------------------------------- #
# Inferred-authoritative confidence downgrade
# --------------------------------------------------------------------------- #
class TestInferredAuthoritativeConfidence:
    def test_high_inferred_ratio_caps_confidence_at_moderate(self) -> None:
        """If >50% of regulatory claims are inferred, HIGH is unreachable."""
        result = calculate_confidence(
            weight_with_adequate_data=0.9,
            concentration_methods=[ConcentrationMethod.brand_disclosure] * 3,
            inferred_authoritative_ratio=0.6,
        )
        assert result == ConfidenceLevel.moderate

    def test_low_inferred_ratio_allows_high_confidence(self) -> None:
        result = calculate_confidence(
            weight_with_adequate_data=0.9,
            concentration_methods=[ConcentrationMethod.brand_disclosure] * 3,
            inferred_authoritative_ratio=0.3,
        )
        assert result == ConfidenceLevel.high

    def test_zero_inferred_ratio_allows_high_confidence(self) -> None:
        result = calculate_confidence(
            weight_with_adequate_data=0.9,
            concentration_methods=[ConcentrationMethod.brand_disclosure] * 3,
            inferred_authoritative_ratio=0.0,
        )
        assert result == ConfidenceLevel.high

    def test_scoring_engine_emits_high_inferred_ratio_flag(self) -> None:
        """When >50% of regulatory claims are inferred, a product-level flag is emitted."""
        ingredient = _make_ingredient(
            regulatory_entries=[
                _make_reg_entry("cosing", inferred=True),
                _make_reg_entry("cir", inferred=True),
            ],
        )
        product = _make_product()
        assessment = assess_product(product, [ingredient])

        inferred_flags = [
            f for f in assessment.product_flags
            if f.flag_type == FlagType.high_inferred_ratio
        ]
        assert len(inferred_flags) == 1


# --------------------------------------------------------------------------- #
# Snapshot-age staleness flag
# --------------------------------------------------------------------------- #
class TestSnapshotAgeStaleness:
    def test_stale_research_emits_stale_snapshot_flag(self) -> None:
        """Research older than 540 days emits stale_snapshot flag."""
        old_date = datetime.now(UTC) - timedelta(days=600)
        ingredient = _make_ingredient(
            last_researched_at=old_date,
            regulatory_entries=[_make_reg_entry("cosing"), _make_reg_entry("cir")],
        )
        product = _make_product()
        assessment = assess_product(product, [ingredient])

        stale_flags = [
            f for f in assessment.ingredient_flags
            if f.flag_type == FlagType.stale_snapshot
        ]
        assert len(stale_flags) == 1
        assert "600" in stale_flags[0].explanation or "days" in stale_flags[0].explanation

    def test_fresh_research_no_stale_snapshot_flag(self) -> None:
        ingredient = _make_ingredient(
            last_researched_at=datetime.now(UTC),
            regulatory_entries=[_make_reg_entry("cosing"), _make_reg_entry("cir")],
        )
        product = _make_product()
        assessment = assess_product(product, [ingredient])

        stale_flags = [
            f for f in assessment.ingredient_flags
            if f.flag_type == FlagType.stale_snapshot
        ]
        assert len(stale_flags) == 0


# --------------------------------------------------------------------------- #
# Inferred flag on projection
# --------------------------------------------------------------------------- #
class TestProjectionCarriesInferredFlag:
    def test_projection_sets_inferred_from_support_metadata(self) -> None:
        """project_accepted_from_snapshot sets inferred_authoritative
        when support_origin=regulatory_inference + ingredient_specific."""
        from thedose.application.admissibility import project_accepted_from_snapshot
        from thedose.domain.research.entities import (
            ResearchSnapshot,
            SnapshotRegulatoryEntry,
        )

        snapshot = ResearchSnapshot(
            id="snap-001",
            ingredient_id="ing-001",
            packet_schema_version="2.0",
            admissibility_rules_version="1.0",
            packet_hash="abc",
            raw_packet_json={},
            declared_coverage_scope=["cosing"],
            accepted_coverage_scope=[],
            last_researched_at=datetime.now(UTC),
            imported_at=datetime.now(UTC),
            claude_model="test",
            claude_session_id=None,
            prompt_version="test/1.0",
            status="active",
            snapshot_sources=[],
            snapshot_regulatory_entries=[
                SnapshotRegulatoryEntry(
                    id="claim-001",
                    snapshot_id="snap-001",
                    ingredient_id="ing-001",
                    jurisdiction="cosing",
                    status="approved",
                    max_concentration=None,
                    restriction_text=None,
                    assessment_date=None,
                    source_id="src-001",
                    support_origin="regulatory_inference",
                    support_specificity="ingredient_specific",
                    support_excerpt_json=None,
                    admissible_for_scoring=True,
                    rejection_reason=None,
                    human_override_admitted=None,
                    human_override_reason_code=None,
                    human_override_reason_notes=None,
                    human_override_approved_by=None,
                    human_override_approved_at=None,
                ),
            ],
            snapshot_safety_thresholds=[],
            snapshot_byproducts=[],
        )

        proj = project_accepted_from_snapshot(snapshot, "ing-001")
        assert len(proj.regulatory_entries) == 1
        assert proj.regulatory_entries[0].inferred_authoritative is True
