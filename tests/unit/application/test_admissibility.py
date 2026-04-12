"""Unit tests for the admissibility rule evaluation function.

Covers every cell of the §7 rule matrix plus human override behavior
and the default for unknown combinations. These tests are pure -- no
database, no session, no ORM.
"""

from __future__ import annotations

from datetime import UTC, datetime

from thedose.application.admissibility import (
    ADMISSIBILITY_RULES_VERSION,
    evaluate_claim,
)
from thedose.domain.research.admissibility import (
    AdmissibilityResult,
    HumanOverride,
)


class TestAdmissibilityRulesVersion:
    def test_rules_version_is_pinned_to_1_0(self) -> None:
        assert ADMISSIBILITY_RULES_VERSION == "1.0"


class TestDirectlyStated:
    def test_ingredient_specific_is_admissible(self) -> None:
        result = evaluate_claim("directly_stated", "ingredient_specific")
        assert result.admissible_for_scoring is True
        assert result.rejection_reason is None
        assert result.inferred_authoritative is False

    def test_class_specific_is_inadmissible(self) -> None:
        result = evaluate_claim("directly_stated", "class_specific")
        assert result.admissible_for_scoring is False
        assert result.rejection_reason is not None
        assert "class-specific" in result.rejection_reason.lower()
        assert result.inferred_authoritative is False

    def test_general_reference_is_inadmissible(self) -> None:
        result = evaluate_claim("directly_stated", "general_reference")
        assert result.admissible_for_scoring is False
        assert result.rejection_reason is not None
        assert "general-reference" in result.rejection_reason.lower()
        assert result.inferred_authoritative is False


class TestRegulatoryInference:
    def test_ingredient_specific_is_admitted_as_inferred_authoritative(self) -> None:
        result = evaluate_claim("regulatory_inference", "ingredient_specific")
        assert result.admissible_for_scoring is True
        assert result.rejection_reason is None
        assert result.inferred_authoritative is True

    def test_class_specific_is_inadmissible(self) -> None:
        result = evaluate_claim("regulatory_inference", "class_specific")
        assert result.admissible_for_scoring is False
        assert result.inferred_authoritative is False

    def test_general_reference_is_inadmissible(self) -> None:
        result = evaluate_claim("regulatory_inference", "general_reference")
        assert result.admissible_for_scoring is False
        assert result.inferred_authoritative is False


class TestSecondaryReference:
    def test_any_specificity_is_evidence_tier_only(self) -> None:
        for specificity in (
            "ingredient_specific",
            "class_specific",
            "general_reference",
        ):
            result = evaluate_claim("secondary_reference", specificity)
            assert result.admissible_for_scoring is False, specificity
            assert "evidence-tier" in result.rejection_reason.lower(), specificity
            assert result.inferred_authoritative is False, specificity


class TestGeneralKnowledge:
    def test_any_specificity_is_inadmissible(self) -> None:
        for specificity in (
            "ingredient_specific",
            "class_specific",
            "general_reference",
        ):
            result = evaluate_claim("general_knowledge", specificity)
            assert result.admissible_for_scoring is False, specificity
            assert "general knowledge" in result.rejection_reason.lower(), specificity


class TestUnknownCombination:
    def test_unknown_origin_defaults_to_inadmissible(self) -> None:
        result = evaluate_claim("alien_origin", "ingredient_specific")
        assert result.admissible_for_scoring is False
        assert "unknown" in result.rejection_reason.lower()

    def test_unknown_specificity_defaults_to_inadmissible(self) -> None:
        result = evaluate_claim("directly_stated", "unknown_specificity")
        assert result.admissible_for_scoring is False
        assert "unknown" in result.rejection_reason.lower()


class TestHumanOverride:
    def test_override_admits_an_inadmissible_claim(self) -> None:
        override = HumanOverride(
            admitted=True,
            reason_code="source_unreachable_but_independently_verified",
            approved_by="jin",
            approved_at=datetime(2026, 4, 11, tzinfo=UTC),
        )
        result = evaluate_claim(
            "general_knowledge", "general_reference", human_override=override
        )
        assert result.admissible_for_scoring is True
        assert result.rejection_reason is None

    def test_override_rejects_an_admissible_claim(self) -> None:
        override = HumanOverride(
            admitted=False,
            reason_code="conflicting_authoritative_sources",
        )
        result = evaluate_claim(
            "directly_stated", "ingredient_specific", human_override=override
        )
        assert result.admissible_for_scoring is False
        assert "conflicting_authoritative_sources" in result.rejection_reason

    def test_override_preserves_inferred_authoritative_flag(self) -> None:
        """Override controls admission, not the classification of the support.

        ``regulatory_inference + ingredient_specific`` yields an
        inferred-authoritative result. Human override can flip the
        admission flag but must not erase the inferred-authoritative
        marker -- that's a property of the evidence itself, not of the
        admission decision.
        """
        override = HumanOverride(
            admitted=True, reason_code="domain_expert_judgment"
        )
        result = evaluate_claim(
            "regulatory_inference", "ingredient_specific", human_override=override
        )
        assert result.admissible_for_scoring is True
        assert result.inferred_authoritative is True

        # And the reverse: rejecting a regulatory_inference + ingredient_specific
        # claim still preserves the marker.
        override_reject = HumanOverride(
            admitted=False, reason_code="conflicting_authoritative_sources"
        )
        result_reject = evaluate_claim(
            "regulatory_inference",
            "ingredient_specific",
            human_override=override_reject,
        )
        assert result_reject.admissible_for_scoring is False
        assert result_reject.inferred_authoritative is True


class TestAdmissibilityResultIsFrozenDataclass:
    def test_cannot_mutate_result_fields(self) -> None:
        result = evaluate_claim("directly_stated", "ingredient_specific")
        import dataclasses

        assert isinstance(result, AdmissibilityResult)
        # Frozen dataclasses raise on attribute assignment.
        try:
            result.admissible_for_scoring = False  # type: ignore[misc]
        except dataclasses.FrozenInstanceError:
            pass
        else:
            raise AssertionError(
                "AdmissibilityResult should be a frozen dataclass"
            )
