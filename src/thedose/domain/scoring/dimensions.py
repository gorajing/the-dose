"""Five per-ingredient scoring dimensions.

Pure functions -- ZERO framework imports (no SQLAlchemy, no Pydantic).
Each function takes domain entities and returns a ``DimensionResult``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date

from thedose.domain.assessments.entities import FlagType, IngredientFlag
from thedose.domain.ingredients.entities import (
    EvidenceQuality,
    Ingredient,
    RegulatoryStatus,
)
from thedose.domain.products.value_objects import ConcentrationRange, ProductType

# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #
JURISDICTIONS_TOTAL: int = 5
JURISDICTIONS_FOR_CONSENSUS: int = 3


# --------------------------------------------------------------------------- #
# DimensionResult
# --------------------------------------------------------------------------- #
@dataclass
class DimensionResult:
    """Structured result from a single scoring dimension."""

    dimension: str
    score: float
    label: str
    margin: float | None
    flags: list[IngredientFlag] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _flag(ingredient_id: str, flag_type: FlagType, explanation: str) -> IngredientFlag:
    return IngredientFlag(
        ingredient_id=ingredient_id,
        flag_type=flag_type,
        explanation=explanation,
    )


# --------------------------------------------------------------------------- #
# Dimension 1: Data Sufficiency
# --------------------------------------------------------------------------- #
def assess_data_sufficiency(ingredient: Ingredient) -> DimensionResult:
    """Score how much safety data exists for *ingredient*.

    Uses ``evidence_quality`` as the primary signal, with ``pubmed_pmids``
    count and ``regulatory_entries`` count as secondary confirmation.
    """
    eq = ingredient.evidence_quality
    pmid_count = len(ingredient.pubmed_pmids)
    reg_count = len(ingredient.regulatory_entries)

    if eq is EvidenceQuality.extensive and pmid_count >= 50 and reg_count >= 2:
        return DimensionResult(
            dimension="data_sufficiency",
            score=1.0,
            label="extensive",
            margin=None,
        )

    if eq is EvidenceQuality.moderate and 10 <= pmid_count <= 50 and reg_count >= 1:
        return DimensionResult(
            dimension="data_sufficiency",
            score=0.7,
            label="moderate",
            margin=None,
        )

    if eq is EvidenceQuality.limited and 1 <= pmid_count <= 10 and reg_count == 0:
        return DimensionResult(
            dimension="data_sufficiency",
            score=0.3,
            label="limited",
            margin=None,
        )

    # Fallback / none
    if eq is EvidenceQuality.none:
        return DimensionResult(
            dimension="data_sufficiency",
            score=0.0,
            label="none",
            margin=None,
            flags=[
                _flag(ingredient.id, FlagType.no_data, "No safety data available"),
            ],
        )

    # Edge cases: evidence_quality doesn't match secondary signals cleanly.
    # Fall back to evidence_quality as the primary signal.
    _QUALITY_MAP: dict[EvidenceQuality, tuple[float, str]] = {
        EvidenceQuality.extensive: (1.0, "extensive"),
        EvidenceQuality.moderate: (0.7, "moderate"),
        EvidenceQuality.limited: (0.3, "limited"),
        EvidenceQuality.none: (0.0, "none"),
    }
    score, label = _QUALITY_MAP[eq]
    flags: list[IngredientFlag] = []
    if eq is EvidenceQuality.none:
        flags.append(
            _flag(ingredient.id, FlagType.no_data, "No safety data available"),
        )
    return DimensionResult(
        dimension="data_sufficiency",
        score=score,
        label=label,
        margin=None,
        flags=flags,
    )


# --------------------------------------------------------------------------- #
# Dimension 2: Dose Safety
# --------------------------------------------------------------------------- #
def assess_dose_safety(
    ingredient: Ingredient,
    concentration: ConcentrationRange,
    product_type: ProductType,
) -> DimensionResult:
    """Score the dose safety of *ingredient* at *concentration* for *product_type*.

    Uses the **upper bound** (``concentration.max_pct``) for conservative
    margin calculation.
    """
    threshold = ingredient.get_threshold_for(product_type)
    flags: list[IngredientFlag] = []

    # Wide concentration range flag (always checked, independent of threshold)
    if concentration.is_wide:
        flags.append(
            _flag(
                ingredient.id,
                FlagType.wide_concentration_range,
                "Concentration range is wide (ratio > 5x)",
            ),
        )

    if threshold is None:
        return DimensionResult(
            dimension="dose_safety",
            score=0.0,
            label="unassessable",
            margin=None,
            flags=flags
            + [
                _flag(
                    ingredient.id,
                    FlagType.no_threshold,
                    f"No safety threshold for product type {product_type.value}",
                ),
            ],
        )

    # Calculate margin
    if concentration.max_pct > 0:
        margin = threshold.safe_concentration / concentration.max_pct
    else:
        margin = math.inf

    # Classify
    if margin > 10:
        score, label = 1.0, "safe"
    elif margin >= 2:
        score, label = 0.7, "safely_below"
    elif margin >= 1:
        score, label = 0.3, "caution"
    else:
        score, label = 0.0, "concern"
        flags.append(
            _flag(
                ingredient.id,
                FlagType.exceeds_threshold,
                f"Concentration exceeds safety threshold (margin={margin:.2f}x)",
            ),
        )

    return DimensionResult(
        dimension="dose_safety",
        score=score,
        label=label,
        margin=margin,
        flags=flags,
    )


# --------------------------------------------------------------------------- #
# Dimension 3: Regulatory Consensus
# --------------------------------------------------------------------------- #
def assess_regulatory_consensus(ingredient: Ingredient) -> DimensionResult:
    """Score the regulatory consensus across jurisdictions for *ingredient*."""
    entries = ingredient.regulatory_entries

    if not entries:
        return DimensionResult(
            dimension="regulatory_consensus",
            score=0.0,
            label="unassessed",
            margin=None,
        )

    # Separate out real statuses (exclude not_assessed)
    assessed = [e for e in entries if e.status is not RegulatoryStatus.not_assessed]
    statuses = {e.status for e in assessed}

    # Any banned?
    if RegulatoryStatus.banned in statuses:
        return DimensionResult(
            dimension="regulatory_consensus",
            score=0.0,
            label="banned_somewhere",
            margin=None,
            flags=[
                _flag(
                    ingredient.id,
                    FlagType.banned_somewhere,
                    "Ingredient is banned in at least one jurisdiction",
                ),
            ],
        )

    # Mixed statuses (approved + restricted)?
    if len(statuses) > 1:
        return DimensionResult(
            dimension="regulatory_consensus",
            score=0.3,
            label="discrepancy",
            margin=None,
            flags=[
                _flag(
                    ingredient.id,
                    FlagType.regulatory_discrepancy,
                    "Mixed regulatory statuses across jurisdictions",
                ),
            ],
        )

    # All assessed entries share one status -- must be approved at this point
    # (banned handled above; restricted-only would be single status, not a
    # discrepancy -- but let's be precise)
    checked_count = len(assessed)

    if (
        statuses == {RegulatoryStatus.approved}
        and checked_count >= JURISDICTIONS_FOR_CONSENSUS
    ):
        return DimensionResult(
            dimension="regulatory_consensus",
            score=1.0,
            label="consensus_safe",
            margin=None,
        )

    if statuses == {RegulatoryStatus.approved} and checked_count < JURISDICTIONS_FOR_CONSENSUS:
        return DimensionResult(
            dimension="regulatory_consensus",
            score=0.7,
            label="partial_consensus",
            margin=None,
            flags=[
                _flag(
                    ingredient.id,
                    FlagType.limited_jurisdiction_coverage,
                    f"Only {checked_count}/{JURISDICTIONS_TOTAL} jurisdictions assessed",
                ),
            ],
        )

    # Fallback (e.g., all restricted -- not a discrepancy, not banned)
    return DimensionResult(
        dimension="regulatory_consensus",
        score=0.3,
        label="discrepancy",
        margin=None,
        flags=[
            _flag(
                ingredient.id,
                FlagType.regulatory_discrepancy,
                "Non-approved consensus across jurisdictions",
            ),
        ],
    )


# --------------------------------------------------------------------------- #
# Dimension 4: Byproduct Risk
# --------------------------------------------------------------------------- #
def assess_byproduct_risk(ingredient: Ingredient) -> DimensionResult:
    """Score the byproduct / contamination risk for *ingredient*."""
    byproducts = ingredient.byproducts

    if not byproducts:
        return DimensionResult(
            dimension="byproduct_risk",
            score=1.0,
            label="clear",
            margin=None,
        )

    flags: list[IngredientFlag] = []
    any_without_threshold = False

    for bp in byproducts:
        flags.append(
            _flag(
                ingredient.id,
                FlagType.contamination_process,
                f"Byproduct '{bp.byproduct_name}' via {bp.formation_process}",
            ),
        )
        if bp.safety_threshold is None:
            any_without_threshold = True

    if any_without_threshold:
        flags.append(
            _flag(
                ingredient.id,
                FlagType.byproduct_risk,
                "One or more byproducts lack a safety threshold",
            ),
        )
        return DimensionResult(
            dimension="byproduct_risk",
            score=0.3,
            label="flagged",
            margin=None,
            flags=flags,
        )

    return DimensionResult(
        dimension="byproduct_risk",
        score=0.7,
        label="monitored",
        margin=None,
        flags=flags,
    )


# --------------------------------------------------------------------------- #
# Dimension 5: Evidence Recency
# --------------------------------------------------------------------------- #
def assess_evidence_recency(
    ingredient: Ingredient,
    reference_date: date | None = None,
) -> DimensionResult:
    """Score how recent the safety evidence is for *ingredient*.

    Finds the most recent ``assessment_date`` across all ``regulatory_entries``
    and measures its age relative to *reference_date* (defaults to today).
    """
    if reference_date is None:
        reference_date = date.today()

    dates = [
        e.assessment_date
        for e in ingredient.regulatory_entries
        if e.assessment_date is not None
    ]

    if not dates:
        return DimensionResult(
            dimension="evidence_recency",
            score=0.0,
            label="no_assessment",
            margin=None,
            flags=[
                _flag(
                    ingredient.id,
                    FlagType.no_assessment,
                    "No assessment dates available",
                ),
            ],
        )

    most_recent = max(dates)
    age_days = (reference_date - most_recent).days
    age_years = age_days / 365.25

    if age_years < 5:
        return DimensionResult(
            dimension="evidence_recency",
            score=1.0,
            label="current",
            margin=None,
        )

    if age_years <= 10:
        return DimensionResult(
            dimension="evidence_recency",
            score=0.5,
            label="aging",
            margin=None,
            flags=[
                _flag(
                    ingredient.id,
                    FlagType.aging_data,
                    f"Most recent assessment is {age_years:.1f} years old",
                ),
            ],
        )

    return DimensionResult(
        dimension="evidence_recency",
        score=0.2,
        label="stale",
        margin=None,
        flags=[
            _flag(
                ingredient.id,
                FlagType.stale_data,
                f"Most recent assessment is {age_years:.1f} years old",
            ),
        ],
    )
