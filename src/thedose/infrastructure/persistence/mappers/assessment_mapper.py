"""Mapper: SafetyAssessment domain entity <-> SafetyAssessmentModel ORM model.

Also maps sub-entities: IngredientFlag, ProductFlag, TrustMetadata.
"""

from __future__ import annotations

from thedose.domain.assessments.entities import (
    AssessmentStatus,
    AssessmentTier,
    ConfidenceLevel,
    FlagType,
    IngredientFlag,
    PreservationAssessment,
    ProductFlag,
    SafetyAssessment,
    TrustMetadata,
)
from thedose.infrastructure.persistence.mappers import ensure_utc
from thedose.infrastructure.persistence.models.assessment import (
    SafetyAssessmentModel,
)


# --------------------------------------------------------------------------- #
# IngredientFlag <-> JSON dict
# --------------------------------------------------------------------------- #
def _ingredient_flag_to_dict(flag: IngredientFlag) -> dict:
    return {
        "ingredient_id": flag.ingredient_id,
        "flag_type": flag.flag_type.value,
        "explanation": flag.explanation,
    }


def _ingredient_flag_from_dict(d: dict) -> IngredientFlag:
    return IngredientFlag(
        ingredient_id=d["ingredient_id"],
        flag_type=FlagType(d["flag_type"]),
        explanation=d["explanation"],
    )


# --------------------------------------------------------------------------- #
# ProductFlag <-> JSON dict
# --------------------------------------------------------------------------- #
def _product_flag_to_dict(flag: ProductFlag) -> dict:
    return {
        "flag_type": flag.flag_type.value,
        "explanation": flag.explanation,
    }


def _product_flag_from_dict(d: dict) -> ProductFlag:
    return ProductFlag(
        flag_type=FlagType(d["flag_type"]),
        explanation=d["explanation"],
    )


# --------------------------------------------------------------------------- #
# TrustMetadata <-> individual columns on SafetyAssessmentModel
# --------------------------------------------------------------------------- #
def _trust_metadata_from_model(model: SafetyAssessmentModel) -> TrustMetadata:
    return TrustMetadata(
        data_coverage_percent=model.data_coverage_percent,
        jurisdictions_checked=model.jurisdictions_checked,
        jurisdictions_total=model.jurisdictions_total,
        source_count=model.source_count,
        authoritative_source_count=model.authoritative_source_count,
        freshness_status=model.freshness_status,
        assessment_scope_note=model.assessment_scope_note or "",
    )


# --------------------------------------------------------------------------- #
# SafetyAssessment
# --------------------------------------------------------------------------- #
def to_domain(model: SafetyAssessmentModel) -> SafetyAssessment:
    """Convert a SafetyAssessmentModel ORM instance to a SafetyAssessment domain entity."""
    return SafetyAssessment(
        id=model.id,
        product_id=model.product_id,
        assessment_date=ensure_utc(model.assessment_date),
        algorithm_version=model.algorithm_version,
        composite_tier=AssessmentTier(model.composite_tier),
        confidence_level=ConfidenceLevel(model.confidence_level),
        trust_metadata=_trust_metadata_from_model(model),
        ingredient_flags=[
            _ingredient_flag_from_dict(f) for f in (model.ingredient_flags or [])
        ],
        product_flags=[
            _product_flag_from_dict(f) for f in (model.product_flags or [])
        ],
        preservation_assessment=PreservationAssessment(
            model.preservation_assessment
        ),
        editorial_notes=model.editorial_notes,
        status=AssessmentStatus(model.status),
        source_ids=list(model.source_ids or []),
        ingredient_research_versions=dict(model.ingredient_research_versions)
        if model.ingredient_research_versions
        else None,
    )


def to_model(entity: SafetyAssessment) -> SafetyAssessmentModel:
    """Convert a SafetyAssessment domain entity to a SafetyAssessmentModel ORM instance."""
    return SafetyAssessmentModel(
        id=entity.id,
        product_id=entity.product_id,
        assessment_date=entity.assessment_date,
        algorithm_version=entity.algorithm_version,
        composite_tier=entity.composite_tier.value,
        confidence_level=entity.confidence_level.value,
        # TrustMetadata -> individual columns
        data_coverage_percent=entity.trust_metadata.data_coverage_percent,
        jurisdictions_checked=entity.trust_metadata.jurisdictions_checked,
        jurisdictions_total=entity.trust_metadata.jurisdictions_total,
        source_count=entity.trust_metadata.source_count,
        authoritative_source_count=entity.trust_metadata.authoritative_source_count,
        freshness_status=entity.trust_metadata.freshness_status,
        assessment_scope_note=entity.trust_metadata.assessment_scope_note or None,
        # Flags -> JSON
        ingredient_flags=[
            _ingredient_flag_to_dict(f) for f in entity.ingredient_flags
        ],
        product_flags=[_product_flag_to_dict(f) for f in entity.product_flags],
        preservation_assessment=entity.preservation_assessment.value,
        editorial_notes=entity.editorial_notes,
        status=entity.status.value,
        source_ids=entity.source_ids,
        ingredient_research_versions=entity.ingredient_research_versions,
    )
