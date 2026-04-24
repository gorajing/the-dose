"""Product domain value objects.

Pure Python -- ZERO framework imports (no SQLAlchemy, no Pydantic).
These are self-validating, immutable value objects used throughout the domain layer.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum


# --------------------------------------------------------------------------- #
# ConcentrationRange
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ConcentrationRange:
    """A min/max concentration range expressed as percentages.

    Both ``min_pct`` and ``max_pct`` must be in [0, 100] and min <= max.
    """

    min_pct: float
    max_pct: float

    def __post_init__(self) -> None:
        if self.min_pct < 0:
            raise ValueError(f"min_pct must be >= 0, got {self.min_pct}")
        if self.max_pct < 0:
            raise ValueError(f"max_pct must be >= 0, got {self.max_pct}")
        if self.min_pct > 100:
            raise ValueError(f"min_pct must be <= 100, got {self.min_pct}")
        if self.max_pct > 100:
            raise ValueError(f"max_pct must be <= 100, got {self.max_pct}")
        if self.min_pct > self.max_pct:
            raise ValueError(
                f"min_pct ({self.min_pct}) must not exceed max_pct ({self.max_pct})"
            )

    @property
    def midpoint(self) -> float:
        """Arithmetic mean of min and max."""
        return (self.min_pct + self.max_pct) / 2.0

    @property
    def range_ratio(self) -> float:
        """max / min. Returns ``math.inf`` when min is zero."""
        if self.min_pct == 0:
            return math.inf
        return self.max_pct / self.min_pct

    @property
    def is_wide(self) -> bool:
        """True when ``range_ratio`` is strictly greater than 5.0."""
        return self.range_ratio > 5.0


# --------------------------------------------------------------------------- #
# ProductType
# --------------------------------------------------------------------------- #
class ProductType(Enum):
    """Product exposure category (affects dose calculation)."""

    leave_on = "leave_on"
    rinse_off = "rinse_off"
    lip = "lip"
    eye = "eye"
    baby = "baby"
    spray_inhalation = "spray_inhalation"
    # Added 2026-04-23: oral hygiene products (toothpaste, mouthwash). EU Annex V
    # gives benzoic acid a distinct 1.7% cap for oral products vs. 0.5% leave-on
    # and 2.5% rinse-off. Without an `oral` enum value, oral products containing
    # such ingredients score as "unassessable" rather than against the proper cap.
    oral = "oral"


# --------------------------------------------------------------------------- #
# ConcentrationMethod
# --------------------------------------------------------------------------- #
class ConcentrationMethod(Enum):
    """How a concentration value was determined.

    Each method carries a ``confidence`` level used downstream in scoring.
    """

    brand_disclosure = "brand_disclosure"
    regulatory_max = "regulatory_max"
    inci_position = "inci_position"
    one_percent_rule = "one_percent_rule"

    @property
    def confidence(self) -> str:
        """Return the confidence tier for this estimation method."""
        return _CONFIDENCE_MAP[self]


_CONFIDENCE_MAP: dict[ConcentrationMethod, str] = {
    ConcentrationMethod.brand_disclosure: "high",
    ConcentrationMethod.regulatory_max: "moderate",
    ConcentrationMethod.inci_position: "low",
    ConcentrationMethod.one_percent_rule: "low",
}


# --------------------------------------------------------------------------- #
# ProductFormat
# --------------------------------------------------------------------------- #
class ProductFormat(Enum):
    """Physical form of the product."""

    cream = "cream"
    gel = "gel"
    serum = "serum"
    spray = "spray"
    balm = "balm"
    foam = "foam"
    toner_pad = "toner_pad"
    oil = "oil"
    lotion = "lotion"


# --------------------------------------------------------------------------- #
# ProductComparisonKey
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ProductComparisonKey:
    """Key used for "safer alternatives" queries.

    Groups products by category, optional subcategory, and exposure type
    so that alternatives are truly comparable.
    """

    category: str
    subcategory: str | None
    product_type: ProductType
