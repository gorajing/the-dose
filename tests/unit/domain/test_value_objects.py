"""Comprehensive tests for domain value objects.

Tests cover all value objects from both ingredients and products domains.
Written TDD-first: these tests define the expected behavior before implementation.
"""

from __future__ import annotations

import math

import pytest

# --------------------------------------------------------------------------- #
# Ingredient value objects
# --------------------------------------------------------------------------- #
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
)

# --------------------------------------------------------------------------- #
# Product value objects
# --------------------------------------------------------------------------- #
from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductComparisonKey,
    ProductFormat,
    ProductType,
)


# =========================================================================== #
# CASNumber
# =========================================================================== #
class TestCASNumber:
    r"""CAS Registry Number: format ^\d{2,7}-\d{2}-\d$ with Luhn-variant checksum."""

    def test_valid_water(self) -> None:
        cas = CASNumber("7732-18-5")
        assert cas.value == "7732-18-5"

    def test_valid_glycerin(self) -> None:
        cas = CASNumber("56-81-5")
        assert cas.value == "56-81-5"

    def test_valid_ethanol(self) -> None:
        cas = CASNumber("64-17-5")
        assert cas.value == "64-17-5"

    def test_invalid_format_no_dashes(self) -> None:
        with pytest.raises(ValueError, match="format"):
            CASNumber("7732185")

    def test_invalid_format_extra_segment(self) -> None:
        with pytest.raises(ValueError, match="format"):
            CASNumber("77-32-18-5")

    def test_invalid_format_letters(self) -> None:
        with pytest.raises(ValueError, match="format"):
            CASNumber("ABCD-18-5")

    def test_invalid_format_empty(self) -> None:
        with pytest.raises(ValueError):
            CASNumber("")

    def test_invalid_checksum(self) -> None:
        # "7732-18-4" has the wrong check digit (should be 5)
        with pytest.raises(ValueError, match="checksum"):
            CASNumber("7732-18-4")

    def test_equality_same_value(self) -> None:
        assert CASNumber("7732-18-5") == CASNumber("7732-18-5")

    def test_inequality_different_value(self) -> None:
        assert CASNumber("7732-18-5") != CASNumber("56-81-5")

    def test_immutability(self) -> None:
        cas = CASNumber("7732-18-5")
        with pytest.raises(AttributeError):
            cas.value = "56-81-5"  # type: ignore[misc]

    def test_hash_consistency(self) -> None:
        a = CASNumber("7732-18-5")
        b = CASNumber("7732-18-5")
        assert hash(a) == hash(b)
        assert len({a, b}) == 1

    def test_str_representation(self) -> None:
        cas = CASNumber("56-81-5")
        assert str(cas) == "56-81-5"


# =========================================================================== #
# INCIName
# =========================================================================== #
class TestINCIName:
    """INCI name: uppercase-normalized, whitespace-stripped, case-insensitive eq."""

    def test_normalization_to_uppercase(self) -> None:
        name = INCIName("aqua")
        assert name.value == "AQUA"

    def test_whitespace_stripping(self) -> None:
        name = INCIName("  Glycerin  ")
        assert name.value == "GLYCERIN"

    def test_inner_whitespace_preserved(self) -> None:
        name = INCIName("sodium lauryl sulfate")
        assert name.value == "SODIUM LAURYL SULFATE"

    def test_empty_rejected(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            INCIName("")

    def test_whitespace_only_rejected(self) -> None:
        with pytest.raises(ValueError, match="empty"):
            INCIName("   ")

    def test_case_insensitive_equality(self) -> None:
        assert INCIName("Aqua") == INCIName("AQUA")
        assert INCIName("aqua") == INCIName("AQUA")

    def test_inequality(self) -> None:
        assert INCIName("Aqua") != INCIName("Glycerin")

    def test_immutability(self) -> None:
        name = INCIName("Aqua")
        with pytest.raises(AttributeError):
            name.value = "Water"  # type: ignore[misc]

    def test_hash_case_insensitive(self) -> None:
        a = INCIName("aqua")
        b = INCIName("AQUA")
        assert hash(a) == hash(b)
        assert len({a, b}) == 1

    def test_str_representation(self) -> None:
        name = INCIName("glycerin")
        assert str(name) == "GLYCERIN"


# =========================================================================== #
# IngredientClass
# =========================================================================== #
class TestIngredientClass:
    """Enum with exactly 12 members.

    Extended 2026-04-23 with solvent / ph_buffer / thickener_polymer /
    mineral_pigment after Tranche 2 surfaced packets where none of the
    original 8 enum values fit cleanly (Dimethyl Isosorbide, Magnesium
    Sulfate, Sodium Polyacrylate, Mica respectively).
    """

    EXPECTED_MEMBERS = {
        "preservative",
        "surfactant",
        "emollient",
        "humectant",
        "uv_filter",
        "fragrance",
        "colorant",
        "active",
        "solvent",
        "ph_buffer",
        "thickener_polymer",
        "mineral_pigment",
    }

    def test_all_members_exist(self) -> None:
        actual = {m.name for m in IngredientClass}
        assert actual == self.EXPECTED_MEMBERS

    def test_member_count(self) -> None:
        assert len(IngredientClass) == 12

    def test_access_by_name(self) -> None:
        assert IngredientClass["preservative"] is IngredientClass.preservative

    def test_access_by_value(self) -> None:
        # Enum values should be usable (string or auto)
        assert IngredientClass.preservative is not None


# =========================================================================== #
# Jurisdiction
# =========================================================================== #
class TestJurisdiction:
    """Enum with exactly 5 members (drives scoring engine jurisdiction count)."""

    EXPECTED_MEMBERS = {"cosing", "cir", "sccs", "fda", "prop65"}

    def test_all_members_exist(self) -> None:
        actual = {m.name for m in Jurisdiction}
        assert actual == self.EXPECTED_MEMBERS

    def test_count_is_exactly_five(self) -> None:
        assert len(Jurisdiction) == 5

    def test_access_by_name(self) -> None:
        assert Jurisdiction["prop65"] is Jurisdiction.prop65


# =========================================================================== #
# ConcentrationRange
# =========================================================================== #
class TestConcentrationRange:
    """Frozen dataclass: min_pct, max_pct in [0, 100], min <= max."""

    def test_valid_construction(self) -> None:
        cr = ConcentrationRange(min_pct=0.5, max_pct=2.0)
        assert cr.min_pct == 0.5
        assert cr.max_pct == 2.0

    def test_equal_min_max(self) -> None:
        cr = ConcentrationRange(min_pct=1.0, max_pct=1.0)
        assert cr.min_pct == cr.max_pct

    def test_min_greater_than_max_rejected(self) -> None:
        with pytest.raises(ValueError, match="min.*max"):
            ConcentrationRange(min_pct=5.0, max_pct=2.0)

    def test_negative_min_rejected(self) -> None:
        with pytest.raises(ValueError):
            ConcentrationRange(min_pct=-1.0, max_pct=2.0)

    def test_negative_max_rejected(self) -> None:
        with pytest.raises(ValueError):
            ConcentrationRange(min_pct=0.0, max_pct=-1.0)

    def test_over_100_min_rejected(self) -> None:
        with pytest.raises(ValueError):
            ConcentrationRange(min_pct=101.0, max_pct=101.0)

    def test_over_100_max_rejected(self) -> None:
        with pytest.raises(ValueError):
            ConcentrationRange(min_pct=0.0, max_pct=100.1)

    def test_boundary_zero_and_hundred(self) -> None:
        cr = ConcentrationRange(min_pct=0.0, max_pct=100.0)
        assert cr.min_pct == 0.0
        assert cr.max_pct == 100.0

    def test_midpoint(self) -> None:
        cr = ConcentrationRange(min_pct=1.0, max_pct=3.0)
        assert cr.midpoint == 2.0

    def test_midpoint_equal(self) -> None:
        cr = ConcentrationRange(min_pct=5.0, max_pct=5.0)
        assert cr.midpoint == 5.0

    def test_range_ratio(self) -> None:
        cr = ConcentrationRange(min_pct=1.0, max_pct=3.0)
        assert cr.range_ratio == 3.0

    def test_range_ratio_zero_min(self) -> None:
        cr = ConcentrationRange(min_pct=0.0, max_pct=5.0)
        assert cr.range_ratio == math.inf

    def test_range_ratio_both_zero(self) -> None:
        cr = ConcentrationRange(min_pct=0.0, max_pct=0.0)
        # 0/0 is NaN, but since max is also 0 the ratio should be inf or NaN.
        # Per spec: max/min, inf if min=0
        assert cr.range_ratio == math.inf

    def test_is_wide_true(self) -> None:
        # ratio = 10/1 = 10 > 5
        cr = ConcentrationRange(min_pct=1.0, max_pct=10.0)
        assert cr.is_wide is True

    def test_is_wide_false(self) -> None:
        # ratio = 2/1 = 2 < 5
        cr = ConcentrationRange(min_pct=1.0, max_pct=2.0)
        assert cr.is_wide is False

    def test_is_wide_exactly_five(self) -> None:
        # ratio = 5/1 = 5, not > 5 so False
        cr = ConcentrationRange(min_pct=1.0, max_pct=5.0)
        assert cr.is_wide is False

    def test_is_wide_zero_min(self) -> None:
        # ratio = inf > 5
        cr = ConcentrationRange(min_pct=0.0, max_pct=1.0)
        assert cr.is_wide is True

    def test_immutability(self) -> None:
        cr = ConcentrationRange(min_pct=1.0, max_pct=2.0)
        with pytest.raises(AttributeError):
            cr.min_pct = 5.0  # type: ignore[misc]


# =========================================================================== #
# ProductType
# =========================================================================== #
class TestProductType:
    """Enum with exactly 7 members.

    `oral` was added 2026-04-23 to support EU Annex V's distinct cap
    for oral products (toothpaste, mouthwash) — relevant for benzoic
    acid (1.7% oral vs 0.5% leave-on vs 2.5% rinse-off). See
    docs/specs/2026-04-22-schema-fix-decision-doc.md.
    """

    EXPECTED_MEMBERS = {
        "leave_on",
        "rinse_off",
        "lip",
        "eye",
        "baby",
        "spray_inhalation",
        "oral",
    }

    def test_all_members_exist(self) -> None:
        actual = {m.name for m in ProductType}
        assert actual == self.EXPECTED_MEMBERS

    def test_member_count(self) -> None:
        assert len(ProductType) == 7


# =========================================================================== #
# ConcentrationMethod
# =========================================================================== #
class TestConcentrationMethod:
    """Enum with 4 members and a `.confidence` property."""

    EXPECTED_MEMBERS = {
        "brand_disclosure",
        "regulatory_max",
        "inci_position",
        "one_percent_rule",
    }

    def test_all_members_exist(self) -> None:
        actual = {m.name for m in ConcentrationMethod}
        assert actual == self.EXPECTED_MEMBERS

    def test_member_count(self) -> None:
        assert len(ConcentrationMethod) == 4

    def test_confidence_brand_disclosure(self) -> None:
        assert ConcentrationMethod.brand_disclosure.confidence == "high"

    def test_confidence_regulatory_max(self) -> None:
        assert ConcentrationMethod.regulatory_max.confidence == "moderate"

    def test_confidence_inci_position(self) -> None:
        assert ConcentrationMethod.inci_position.confidence == "low"

    def test_confidence_one_percent_rule(self) -> None:
        assert ConcentrationMethod.one_percent_rule.confidence == "low"


# =========================================================================== #
# ProductFormat
# =========================================================================== #
class TestProductFormat:
    """Enum with exactly 9 members."""

    EXPECTED_MEMBERS = {
        "cream",
        "gel",
        "serum",
        "spray",
        "balm",
        "foam",
        "toner_pad",
        "oil",
        "lotion",
    }

    def test_all_members_exist(self) -> None:
        actual = {m.name for m in ProductFormat}
        assert actual == self.EXPECTED_MEMBERS

    def test_member_count(self) -> None:
        assert len(ProductFormat) == 9


# =========================================================================== #
# ProductComparisonKey
# =========================================================================== #
class TestProductComparisonKey:
    """Frozen dataclass for safer-alternatives queries."""

    def test_construction_with_subcategory(self) -> None:
        key = ProductComparisonKey(
            category="skincare",
            subcategory="moisturizer",
            product_type=ProductType.leave_on,
        )
        assert key.category == "skincare"
        assert key.subcategory == "moisturizer"
        assert key.product_type is ProductType.leave_on

    def test_construction_without_subcategory(self) -> None:
        key = ProductComparisonKey(
            category="sunscreen",
            subcategory=None,
            product_type=ProductType.leave_on,
        )
        assert key.subcategory is None

    def test_equality(self) -> None:
        a = ProductComparisonKey("skincare", "moisturizer", ProductType.leave_on)
        b = ProductComparisonKey("skincare", "moisturizer", ProductType.leave_on)
        assert a == b

    def test_inequality_different_category(self) -> None:
        a = ProductComparisonKey("skincare", "moisturizer", ProductType.leave_on)
        b = ProductComparisonKey("haircare", "moisturizer", ProductType.leave_on)
        assert a != b

    def test_inequality_different_type(self) -> None:
        a = ProductComparisonKey("skincare", None, ProductType.leave_on)
        b = ProductComparisonKey("skincare", None, ProductType.rinse_off)
        assert a != b

    def test_immutability(self) -> None:
        key = ProductComparisonKey("skincare", None, ProductType.leave_on)
        with pytest.raises(AttributeError):
            key.category = "haircare"  # type: ignore[misc]

    def test_hash_consistency(self) -> None:
        a = ProductComparisonKey("skincare", "moisturizer", ProductType.leave_on)
        b = ProductComparisonKey("skincare", "moisturizer", ProductType.leave_on)
        assert hash(a) == hash(b)
        assert len({a, b}) == 1


# =========================================================================== #
# ResearchScope
# =========================================================================== #
class TestResearchScope:
    """ResearchScope enum — declares which research dimensions a packet covered."""

    def test_has_all_six_members(self) -> None:
        from thedose.domain.ingredients.value_objects import ResearchScope

        expected = {"cosing", "cir", "pubmed", "sccs", "fda", "prop65"}
        actual = {member.value for member in ResearchScope}
        assert actual == expected

    def test_is_distinct_from_jurisdiction(self) -> None:
        """ResearchScope.pubmed must exist; Jurisdiction.pubmed must not."""
        from thedose.domain.ingredients.value_objects import Jurisdiction, ResearchScope

        assert ResearchScope.pubmed.value == "pubmed"
        assert not hasattr(Jurisdiction, "pubmed")
