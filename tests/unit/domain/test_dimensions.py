"""Comprehensive tests for the 5 scoring dimensions.

Written TDD-first: these tests define the expected behaviour
before the implementation exists.
"""

from __future__ import annotations

import math
from datetime import date, datetime

import pytest

from thedose.domain.assessments.entities import FlagType, IngredientFlag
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
from thedose.domain.products.value_objects import ConcentrationRange, ProductType
from thedose.domain.scoring.dimensions import (
    DimensionResult,
    assess_byproduct_risk,
    assess_data_sufficiency,
    assess_dose_safety,
    assess_evidence_recency,
    assess_regulatory_consensus,
)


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


# --------------------------------------------------------------------------- #
# Helpers: build regulatory entries and thresholds quickly
# --------------------------------------------------------------------------- #
def _reg(
    jurisdiction: Jurisdiction,
    status: RegulatoryStatus = RegulatoryStatus.approved,
    assessment_date: date | None = None,
) -> RegulatoryEntry:
    return RegulatoryEntry(
        ingredient_id="ing-001",
        jurisdiction=jurisdiction,
        status=status,
        max_concentration=None,
        conditions=None,
        assessment_date=assessment_date,
        source_id="src-001",
    )


def _threshold(
    product_type: ProductType = ProductType.leave_on,
    safe_concentration: float = 1.0,
) -> SafetyThreshold:
    return SafetyThreshold(
        ingredient_id="ing-001",
        product_type=product_type,
        safe_concentration=safe_concentration,
        threshold_source="CIR",
        threshold_date=None,
        source_id="src-001",
    )


def _byproduct(
    name: str = "1,4-Dioxane",
    safety_threshold: float | None = 10.0,
) -> Byproduct:
    return Byproduct(
        ingredient_id="ing-001",
        byproduct_name=name,
        byproduct_cas=None,
        formation_process="ethoxylation",
        typical_contamination_level=None,
        safety_threshold=safety_threshold,
        detectable_on_label=False,
        source_id="src-010",
    )


# =========================================================================== #
# DimensionResult dataclass
# =========================================================================== #
class TestDimensionResult:
    def test_creation(self) -> None:
        result = DimensionResult(
            dimension="data_sufficiency",
            score=1.0,
            label="extensive",
            margin=None,
            flags=[],
        )
        assert result.dimension == "data_sufficiency"
        assert result.score == 1.0
        assert result.label == "extensive"
        assert result.margin is None
        assert result.flags == []


# =========================================================================== #
# Dimension 1: Data Sufficiency
# =========================================================================== #
class TestDataSufficiency:
    def test_extensive(self) -> None:
        """50+ citations AND multiple regulatory assessments -> 1.0."""
        ing = _make_ingredient(
            evidence_quality=EvidenceQuality.extensive,
            pubmed_pmids=[f"pmid-{i}" for i in range(55)],
            regulatory_entries=[
                _reg(Jurisdiction.cosing),
                _reg(Jurisdiction.cir),
            ],
        )
        result = assess_data_sufficiency(ing)
        assert result.dimension == "data_sufficiency"
        assert result.score == 1.0
        assert result.label == "extensive"
        assert result.margin is None
        assert not result.flags

    def test_moderate(self) -> None:
        """10-50 citations AND at least 1 regulatory assessment -> 0.7."""
        ing = _make_ingredient(
            evidence_quality=EvidenceQuality.moderate,
            pubmed_pmids=[f"pmid-{i}" for i in range(25)],
            regulatory_entries=[_reg(Jurisdiction.cosing)],
        )
        result = assess_data_sufficiency(ing)
        assert result.score == 0.7
        assert result.label == "moderate"
        assert not result.flags

    def test_limited(self) -> None:
        """1-10 citations, no regulatory assessment -> 0.3."""
        ing = _make_ingredient(
            evidence_quality=EvidenceQuality.limited,
            pubmed_pmids=[f"pmid-{i}" for i in range(5)],
            regulatory_entries=[],
        )
        result = assess_data_sufficiency(ing)
        assert result.score == 0.3
        assert result.label == "limited"
        assert not result.flags

    def test_none(self) -> None:
        """No data -> 0.0, flag NO_DATA."""
        ing = _make_ingredient(
            evidence_quality=EvidenceQuality.none,
            pubmed_pmids=[],
            regulatory_entries=[],
        )
        result = assess_data_sufficiency(ing)
        assert result.score == 0.0
        assert result.label == "none"
        assert len(result.flags) == 1
        assert result.flags[0].flag_type is FlagType.no_data


# =========================================================================== #
# Dimension 2: Dose Safety
# =========================================================================== #
class TestDoseSafety:
    def test_safe_above_10x(self) -> None:
        """>10x margin -> 'safe', score 1.0."""
        ing = _make_ingredient(
            safety_thresholds=[_threshold(safe_concentration=10.0)],
        )
        # range_ratio = 0.5 / 0.2 = 2.5  (not wide)
        conc = ConcentrationRange(min_pct=0.2, max_pct=0.5)
        result = assess_dose_safety(ing, conc, ProductType.leave_on)
        # margin = 10.0 / 0.5 = 20.0
        assert result.score == 1.0
        assert result.label == "safe"
        assert result.margin == pytest.approx(20.0)
        assert not result.flags

    def test_safely_below_2_10x(self) -> None:
        """2-10x margin -> 'safely_below', score 0.7."""
        ing = _make_ingredient(
            safety_thresholds=[_threshold(safe_concentration=5.0)],
        )
        conc = ConcentrationRange(min_pct=0.5, max_pct=1.0)
        result = assess_dose_safety(ing, conc, ProductType.leave_on)
        # margin = 5.0 / 1.0 = 5.0
        assert result.score == 0.7
        assert result.label == "safely_below"
        assert result.margin == pytest.approx(5.0)
        assert not result.flags

    def test_caution_1_2x(self) -> None:
        """1-2x margin -> 'caution', score 0.3."""
        ing = _make_ingredient(
            safety_thresholds=[_threshold(safe_concentration=1.5)],
        )
        conc = ConcentrationRange(min_pct=0.5, max_pct=1.0)
        result = assess_dose_safety(ing, conc, ProductType.leave_on)
        # margin = 1.5 / 1.0 = 1.5
        assert result.score == 0.3
        assert result.label == "caution"
        assert result.margin == pytest.approx(1.5)
        assert not result.flags

    def test_concern_below_1x(self) -> None:
        """<1x margin -> 'concern', score 0.0, flag EXCEEDS_THRESHOLD."""
        ing = _make_ingredient(
            safety_thresholds=[_threshold(safe_concentration=0.5)],
        )
        conc = ConcentrationRange(min_pct=0.5, max_pct=1.0)
        result = assess_dose_safety(ing, conc, ProductType.leave_on)
        # margin = 0.5 / 1.0 = 0.5
        assert result.score == 0.0
        assert result.label == "concern"
        assert result.margin == pytest.approx(0.5)
        assert len(result.flags) == 1
        assert result.flags[0].flag_type is FlagType.exceeds_threshold

    def test_no_threshold(self) -> None:
        """No threshold -> 'unassessable', score 0.0, flag NO_THRESHOLD."""
        ing = _make_ingredient(safety_thresholds=[])
        conc = ConcentrationRange(min_pct=0.1, max_pct=0.5)
        result = assess_dose_safety(ing, conc, ProductType.leave_on)
        assert result.score == 0.0
        assert result.label == "unassessable"
        assert result.margin is None
        assert len(result.flags) == 1
        assert result.flags[0].flag_type is FlagType.no_threshold

    def test_wide_range_flagged(self) -> None:
        """Wide concentration range adds WIDE_CONCENTRATION_RANGE flag."""
        ing = _make_ingredient(
            safety_thresholds=[_threshold(safe_concentration=10.0)],
        )
        # range_ratio = 10.0 / 0.1 = 100 > 5.0 => is_wide
        conc = ConcentrationRange(min_pct=0.1, max_pct=10.0)
        result = assess_dose_safety(ing, conc, ProductType.leave_on)
        # margin = 10.0 / 10.0 = 1.0  => <1x but == 1.0 ... exactly 1.0
        # 1.0 is >=1 and < 2 => caution
        flag_types = {f.flag_type for f in result.flags}
        assert FlagType.wide_concentration_range in flag_types

    def test_zero_max_pct_gives_inf_margin(self) -> None:
        """If max_pct is 0, margin should be inf."""
        ing = _make_ingredient(
            safety_thresholds=[_threshold(safe_concentration=1.0)],
        )
        conc = ConcentrationRange(min_pct=0.0, max_pct=0.0)
        result = assess_dose_safety(ing, conc, ProductType.leave_on)
        assert result.margin == math.inf
        assert result.score == 1.0
        assert result.label == "safe"


# =========================================================================== #
# Dimension 3: Regulatory Consensus
# =========================================================================== #
class TestRegulatoryConsensus:
    def test_unassessed(self) -> None:
        """No regulatory entries -> 'unassessed'."""
        ing = _make_ingredient(regulatory_entries=[])
        result = assess_regulatory_consensus(ing)
        assert result.label == "unassessed"
        assert result.dimension == "regulatory_consensus"

    def test_banned_somewhere(self) -> None:
        """Any banned entry -> 'banned_somewhere', flag BANNED_SOMEWHERE."""
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, RegulatoryStatus.approved),
                _reg(Jurisdiction.fda, RegulatoryStatus.banned),
            ],
        )
        result = assess_regulatory_consensus(ing)
        assert result.label == "banned_somewhere"
        flag_types = {f.flag_type for f in result.flags}
        assert FlagType.banned_somewhere in flag_types

    def test_discrepancy(self) -> None:
        """Mixed approved + restricted -> 'discrepancy', flag REGULATORY_DISCREPANCY."""
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, RegulatoryStatus.approved),
                _reg(Jurisdiction.cir, RegulatoryStatus.restricted),
            ],
        )
        result = assess_regulatory_consensus(ing)
        assert result.label == "discrepancy"
        flag_types = {f.flag_type for f in result.flags}
        assert FlagType.regulatory_discrepancy in flag_types

    def test_consensus_safe_3_plus(self) -> None:
        """All approved AND >=3 checked -> 'consensus_safe', score 1.0."""
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, RegulatoryStatus.approved),
                _reg(Jurisdiction.cir, RegulatoryStatus.approved),
                _reg(Jurisdiction.sccs, RegulatoryStatus.approved),
            ],
        )
        result = assess_regulatory_consensus(ing)
        assert result.score == 1.0
        assert result.label == "consensus_safe"
        assert not result.flags

    def test_partial_consensus_fewer_than_3(self) -> None:
        """All approved BUT <3 checked -> 'partial_consensus', score 0.7, flag LIMITED_JURISDICTION_COVERAGE."""
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, RegulatoryStatus.approved),
                _reg(Jurisdiction.cir, RegulatoryStatus.approved),
            ],
        )
        result = assess_regulatory_consensus(ing)
        assert result.score == 0.7
        assert result.label == "partial_consensus"
        flag_types = {f.flag_type for f in result.flags}
        assert FlagType.limited_jurisdiction_coverage in flag_types

    def test_not_assessed_entries_ignored_for_consensus(self) -> None:
        """Entries with not_assessed status should not count toward consensus checks."""
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, RegulatoryStatus.approved),
                _reg(Jurisdiction.cir, RegulatoryStatus.approved),
                _reg(Jurisdiction.fda, RegulatoryStatus.not_assessed),
            ],
        )
        result = assess_regulatory_consensus(ing)
        # Only 2 real statuses (both approved), <3 => partial_consensus
        assert result.label == "partial_consensus"
        assert result.score == 0.7

    def test_prose_conditions_do_not_elevate_or_flag(self) -> None:
        """F5E3 (2026-04-20): regulator copy in `conditions` is descriptive
        prose, not a structural restriction. An approved entry with a
        free-text `conditions` value MUST score the same as one without --
        no flag, no score change. Tier elevation is gated on STRUCTURED
        signals only (status != approved, max_concentration set, banned
        somewhere). This regression test pins the rule so a future tweak
        to assess_regulatory_consensus that starts reading `conditions`
        will fail loudly here.
        """
        approved_clean = RegulatoryEntry(
            ingredient_id="ing-001",
            jurisdiction=Jurisdiction.cir,
            status=RegulatoryStatus.approved,
            max_concentration=None,
            conditions=None,
            assessment_date=None,
            source_id="src-001",
        )
        approved_with_fluff = RegulatoryEntry(
            ingredient_id="ing-001",
            jurisdiction=Jurisdiction.cir,
            status=RegulatoryStatus.approved,
            max_concentration=None,
            # The exact phrase Jin flagged in glycerin_research.json on
            # 2026-04-20 -- regulator boilerplate masquerading as a constraint.
            conditions="Safe as used in cosmetics",
            assessment_date=None,
            source_id="src-001",
        )

        ing_clean = _make_ingredient(regulatory_entries=[approved_clean])
        ing_fluff = _make_ingredient(regulatory_entries=[approved_with_fluff])

        result_clean = assess_regulatory_consensus(ing_clean)
        result_fluff = assess_regulatory_consensus(ing_fluff)

        # Same dimension outcome regardless of prose conditions
        assert result_clean.label == result_fluff.label
        assert result_clean.score == result_fluff.score
        # No new flag class is emitted for the prose case
        assert {f.flag_type for f in result_clean.flags} == {
            f.flag_type for f in result_fluff.flags
        }


# =========================================================================== #
# Dimension 4: Byproduct Risk
# =========================================================================== #
class TestByproductRisk:
    def test_clear(self) -> None:
        """No byproducts -> 'clear', score 1.0."""
        ing = _make_ingredient(byproducts=[])
        result = assess_byproduct_risk(ing)
        assert result.score == 1.0
        assert result.label == "clear"
        assert not result.flags

    def test_monitored_all_have_threshold(self) -> None:
        """All byproducts have safety_threshold -> 'monitored', score 0.7."""
        ing = _make_ingredient(
            byproducts=[
                _byproduct("1,4-Dioxane", safety_threshold=10.0),
                _byproduct("Formaldehyde", safety_threshold=75.0),
            ],
        )
        result = assess_byproduct_risk(ing)
        assert result.score == 0.7
        assert result.label == "monitored"
        # Each byproduct should produce a CONTAMINATION_PROCESS flag
        flag_types = [f.flag_type for f in result.flags]
        assert flag_types.count(FlagType.contamination_process) == 2

    def test_flagged_any_without_threshold(self) -> None:
        """Any byproduct without safety_threshold -> 'flagged', score 0.3."""
        ing = _make_ingredient(
            byproducts=[
                _byproduct("1,4-Dioxane", safety_threshold=10.0),
                _byproduct("Unknown Contaminant", safety_threshold=None),
            ],
        )
        result = assess_byproduct_risk(ing)
        assert result.score == 0.3
        assert result.label == "flagged"
        flag_types = {f.flag_type for f in result.flags}
        assert FlagType.byproduct_risk in flag_types
        assert FlagType.contamination_process in flag_types


# =========================================================================== #
# Dimension 5: Evidence Recency
# =========================================================================== #
class TestEvidenceRecency:
    def test_current_under_5_years(self) -> None:
        """Most recent assessment <5 years -> 'current', score 1.0."""
        ref = date(2026, 1, 1)
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date(2023, 6, 1)),
            ],
        )
        result = assess_evidence_recency(ing, reference_date=ref)
        assert result.score == 1.0
        assert result.label == "current"
        assert not result.flags

    def test_aging_5_to_10_years(self) -> None:
        """Most recent 5-10 years old -> 'aging', score 0.5, flag AGING_DATA."""
        ref = date(2026, 1, 1)
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date(2019, 6, 1)),
            ],
        )
        result = assess_evidence_recency(ing, reference_date=ref)
        assert result.score == 0.5
        assert result.label == "aging"
        flag_types = {f.flag_type for f in result.flags}
        assert FlagType.aging_data in flag_types

    def test_stale_over_10_years(self) -> None:
        """Most recent >10 years old -> 'stale', score 0.2, flag STALE_DATA."""
        ref = date(2026, 1, 1)
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date(2010, 1, 1)),
            ],
        )
        result = assess_evidence_recency(ing, reference_date=ref)
        assert result.score == 0.2
        assert result.label == "stale"
        flag_types = {f.flag_type for f in result.flags}
        assert FlagType.stale_data in flag_types

    def test_no_assessment_dates(self) -> None:
        """No dates at all -> 'no_assessment', flag NO_ASSESSMENT."""
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=None),
            ],
        )
        result = assess_evidence_recency(ing, reference_date=date(2026, 1, 1))
        assert result.label == "no_assessment"
        flag_types = {f.flag_type for f in result.flags}
        assert FlagType.no_assessment in flag_types

    def test_no_regulatory_entries(self) -> None:
        """No regulatory entries at all -> 'no_assessment'."""
        ing = _make_ingredient(regulatory_entries=[])
        result = assess_evidence_recency(ing, reference_date=date(2026, 1, 1))
        assert result.label == "no_assessment"

    def test_picks_most_recent_date(self) -> None:
        """Should use the most recent assessment_date across all entries."""
        ref = date(2026, 1, 1)
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date(2010, 1, 1)),
                _reg(Jurisdiction.cir, assessment_date=date(2024, 6, 1)),
                _reg(Jurisdiction.fda, assessment_date=None),
            ],
        )
        result = assess_evidence_recency(ing, reference_date=ref)
        # Most recent is 2024-06-01, < 5 years from 2026-01-01
        assert result.score == 1.0
        assert result.label == "current"

    def test_default_reference_date(self) -> None:
        """When reference_date is None, should default to today."""
        # Use a very recent assessment so it's "current" regardless of when test runs
        ing = _make_ingredient(
            regulatory_entries=[
                _reg(Jurisdiction.cosing, assessment_date=date.today()),
            ],
        )
        result = assess_evidence_recency(ing)
        assert result.label == "current"
        assert result.score == 1.0
