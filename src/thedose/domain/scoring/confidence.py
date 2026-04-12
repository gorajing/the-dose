"""Confidence level calculation for safety assessments.

Pure function -- ZERO framework imports (no SQLAlchemy, no Pydantic).
"""

from __future__ import annotations

from thedose.domain.assessments.entities import ConfidenceLevel
from thedose.domain.products.value_objects import ConcentrationMethod

# Concentration methods considered "high-confidence"
_HIGH_CONFIDENCE_METHODS: frozenset[ConcentrationMethod] = frozenset(
    {
        ConcentrationMethod.brand_disclosure,
        ConcentrationMethod.regulatory_max,
    }
)


def calculate_confidence(
    weight_with_adequate_data: float,
    concentration_methods: list[ConcentrationMethod],
    inferred_authoritative_ratio: float = 0.0,
) -> ConfidenceLevel:
    """Calculate the confidence level for an assessment.

    - **HIGH**: ``weight_with_adequate_data > 0.8`` AND more than 50% of
      ``concentration_methods`` are ``brand_disclosure`` or ``regulatory_max``
      AND ``inferred_authoritative_ratio <= 0.5`` (Tranche 3: more than
      half of regulatory claims being inferred caps confidence).
    - **MODERATE**: ``weight_with_adequate_data >= 0.5``.
    - **LOW**: everything else.
    """
    if weight_with_adequate_data > 0.8 and inferred_authoritative_ratio <= 0.5:
        total = len(concentration_methods)
        if total > 0:
            high_count = sum(
                1 for m in concentration_methods if m in _HIGH_CONFIDENCE_METHODS
            )
            if high_count / total > 0.5:
                return ConfidenceLevel.high

    if weight_with_adequate_data >= 0.5:
        return ConfidenceLevel.moderate

    return ConfidenceLevel.low
