"""SafetyAssessment domain entity and sub-entities.

Pure Python -- ZERO framework imports (no SQLAlchemy, no Pydantic).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


# --------------------------------------------------------------------------- #
# AssessmentTier
# --------------------------------------------------------------------------- #
class AssessmentTier(Enum):
    """Overall safety tier assigned to a product."""

    verified_safe = "verified_safe"
    generally_safe = "generally_safe"
    insufficient_data = "insufficient_data"
    concerns_identified = "concerns_identified"


# --------------------------------------------------------------------------- #
# ConfidenceLevel
# --------------------------------------------------------------------------- #
class ConfidenceLevel(Enum):
    """How confident the system is in its assessment."""

    high = "high"
    moderate = "moderate"
    low = "low"


# --------------------------------------------------------------------------- #
# FlagType
# --------------------------------------------------------------------------- #
class FlagType(Enum):
    """Type of flag raised during safety assessment."""

    no_data = "no_data"
    no_threshold = "no_threshold"
    exceeds_threshold = "exceeds_threshold"
    banned_somewhere = "banned_somewhere"
    regulatory_discrepancy = "regulatory_discrepancy"
    limited_jurisdiction_coverage = "limited_jurisdiction_coverage"
    byproduct_risk = "byproduct_risk"
    contamination_process = "contamination_process"
    aging_data = "aging_data"
    stale_data = "stale_data"
    no_assessment = "no_assessment"
    wide_concentration_range = "wide_concentration_range"
    allergen_risk = "allergen_risk"
    stale_snapshot = "stale_snapshot"
    high_inferred_ratio = "high_inferred_ratio"


# --------------------------------------------------------------------------- #
# AssessmentStatus
# --------------------------------------------------------------------------- #
class AssessmentStatus(Enum):
    """Lifecycle status of a safety assessment."""

    draft = "draft"
    approved = "approved"
    published = "published"
    archived = "archived"


# --------------------------------------------------------------------------- #
# PreservationAssessment
# --------------------------------------------------------------------------- #
class PreservationAssessment(Enum):
    """Assessment of the product's preservation system."""

    adequate = "adequate"
    inadequate = "inadequate"
    unknown = "unknown"


# --------------------------------------------------------------------------- #
# IngredientFlag (sub-entity)
# --------------------------------------------------------------------------- #
@dataclass
class IngredientFlag:
    """A flag raised for a specific ingredient in an assessment."""

    ingredient_id: str
    flag_type: FlagType
    explanation: str


# --------------------------------------------------------------------------- #
# ProductFlag (sub-entity)
# --------------------------------------------------------------------------- #
@dataclass
class ProductFlag:
    """A flag raised at the product level in an assessment."""

    flag_type: FlagType
    explanation: str


# --------------------------------------------------------------------------- #
# TrustMetadata (sub-entity)
# --------------------------------------------------------------------------- #
@dataclass
class TrustMetadata:
    """Metadata about data coverage and quality backing an assessment."""

    data_coverage_percent: float
    jurisdictions_checked: int
    jurisdictions_total: int
    source_count: int
    authoritative_source_count: int | None
    freshness_status: str
    assessment_scope_note: str


# --------------------------------------------------------------------------- #
# SafetyAssessment
# --------------------------------------------------------------------------- #
@dataclass
class SafetyAssessment:
    """A safety assessment for a product."""

    id: str
    product_id: str
    assessment_date: datetime
    algorithm_version: str
    composite_tier: AssessmentTier
    confidence_level: ConfidenceLevel
    trust_metadata: TrustMetadata
    ingredient_flags: list[IngredientFlag] = field(default_factory=list)
    product_flags: list[ProductFlag] = field(default_factory=list)
    preservation_assessment: PreservationAssessment = PreservationAssessment.unknown
    editorial_notes: str | None = None
    status: AssessmentStatus = AssessmentStatus.draft
    source_ids: list[str] = field(default_factory=list)
    # Per-ingredient research-version pinning (spec §5.7).
    # Maps ingredient_id -> snapshot_id so assessments remain
    # reproducible even after ingredients are re-researched.
    ingredient_research_versions: dict[str, str] | None = None
