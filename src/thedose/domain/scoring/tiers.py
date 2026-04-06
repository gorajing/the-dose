"""Tier synthesis logic for safety assessments.

Pure function -- ZERO framework imports (no SQLAlchemy, no Pydantic).
"""

from __future__ import annotations

from thedose.domain.assessments.entities import (
    AssessmentTier,
    FlagType,
    IngredientFlag,
)

# Flag types considered "minor" -- they do NOT block VERIFIED_SAFE
_MINOR_FLAG_TYPES: frozenset[FlagType] = frozenset(
    {
        FlagType.aging_data,
        FlagType.regulatory_discrepancy,
        FlagType.limited_jurisdiction_coverage,
        FlagType.wide_concentration_range,
    }
)


def synthesize_tier(
    flags: list[IngredientFlag],
    ingredient_weight_data_coverage: float,
    has_limited_jurisdiction: bool = True,
) -> AssessmentTier:
    """Synthesize the overall assessment tier from flags and coverage data.

    Rules are checked in priority order:

    1. **CONCERNS_IDENTIFIED** -- any EXCEEDS_THRESHOLD or BANNED_SOMEWHERE
       flag, OR 2+ BYPRODUCT_RISK flags.
    2. **INSUFFICIENT_DATA** -- ``ingredient_weight_data_coverage < 0.7``.
    3. **VERIFIED_SAFE** -- no non-minor flags AND
       ``has_limited_jurisdiction`` is False.
    4. **GENERALLY_SAFE** -- everything else.
    """
    flag_types = [f.flag_type for f in flags]

    # Rule 1: concerns
    if FlagType.exceeds_threshold in flag_types:
        return AssessmentTier.concerns_identified
    if FlagType.banned_somewhere in flag_types:
        return AssessmentTier.concerns_identified
    if flag_types.count(FlagType.byproduct_risk) >= 2:
        return AssessmentTier.concerns_identified

    # Rule 2: insufficient data
    if ingredient_weight_data_coverage < 0.7:
        return AssessmentTier.insufficient_data

    # Rule 3: verified safe
    non_minor = [ft for ft in flag_types if ft not in _MINOR_FLAG_TYPES]
    if not non_minor and not has_limited_jurisdiction:
        return AssessmentTier.verified_safe

    # Rule 4: fallback
    return AssessmentTier.generally_safe
