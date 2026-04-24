"""Ingredient domain value objects.

Pure Python -- ZERO framework imports (no SQLAlchemy, no Pydantic).
These are self-validating, immutable value objects used throughout the domain layer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

# --------------------------------------------------------------------------- #
# CASNumber
# --------------------------------------------------------------------------- #
_CAS_PATTERN = re.compile(r"^\d{2,7}-\d{2}-\d$")


@dataclass(frozen=True)
class CASNumber:
    """Chemical Abstracts Service registry number.

    Format: ``\\d{2,7}-\\d{2}-\\d`` with a Luhn-variant check digit.
    The last digit equals (sum of each digit * its 1-based position from
    the right, excluding the check digit itself) mod 10.

    Examples:
        >>> CASNumber("7732-18-5")   # water
        >>> CASNumber("56-81-5")     # glycerin
    """

    value: str

    def __post_init__(self) -> None:
        if not _CAS_PATTERN.match(self.value):
            raise ValueError(
                f"CAS number '{self.value}' does not match required format "
                r"(expected \d{2,7}-\d{2}-\d)"
            )
        self._validate_checksum()

    def _validate_checksum(self) -> None:
        digits_str = self.value.replace("-", "")
        check_digit = int(digits_str[-1])
        body_digits = digits_str[:-1]

        total = 0
        position = 1
        for ch in reversed(body_digits):
            total += int(ch) * position
            position += 1

        if total % 10 != check_digit:
            raise ValueError(
                f"CAS number '{self.value}' has invalid checksum "
                f"(expected {total % 10}, got {check_digit})"
            )

    def __str__(self) -> str:
        return self.value


# --------------------------------------------------------------------------- #
# INCIName
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class INCIName:
    """International Nomenclature of Cosmetic Ingredients name.

    Normalizes to uppercase and strips surrounding whitespace.
    Rejects empty or whitespace-only strings.
    Equality is case-insensitive (achieved via normalization).
    """

    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip().upper()
        if not normalized:
            raise ValueError("INCI name must not be empty or whitespace-only")
        # Bypass frozen restriction to store the normalized value.
        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value


# --------------------------------------------------------------------------- #
# IngredientClass
# --------------------------------------------------------------------------- #
class IngredientClass(Enum):
    """Functional classification of a cosmetic ingredient.

    Extended 2026-04-23 with 4 new members (solvent, ph_buffer,
    thickener_polymer, mineral_pigment) after Tranche 2 surfaced packets
    where none of the original 8 enum values fit cleanly:

    - solvent: Dimethyl Isosorbide, Alcohol Denat, propylene glycol
      (penetration enhancer / solubilizer functions)
    - ph_buffer: Magnesium Sulfate, Potassium Phosphate, Citric Acid,
      Sodium Hydroxide (pH-adjustment ingredients with no other
      functional class)
    - thickener_polymer: Sodium Polyacrylate, Polyacrylamide, Carbomer,
      Xanthan Gum (rheology modifiers / synthetic + natural polymers)
    - mineral_pigment: Mica, Titanium Dioxide (when used as colorant),
      Iron Oxides (mineral colorants distinct from organic dyes; the
      `colorant` class is general enough but mineral_pigment is more
      precise for inorganic pigments)
    """

    preservative = "preservative"
    surfactant = "surfactant"
    emollient = "emollient"
    humectant = "humectant"
    uv_filter = "uv_filter"
    fragrance = "fragrance"
    colorant = "colorant"
    active = "active"
    solvent = "solvent"
    ph_buffer = "ph_buffer"
    thickener_polymer = "thickener_polymer"
    mineral_pigment = "mineral_pigment"


# --------------------------------------------------------------------------- #
# Jurisdiction
# --------------------------------------------------------------------------- #
class Jurisdiction(Enum):
    """Regulatory jurisdiction/source for ingredient safety data.

    Exactly 5 members -- this count drives the ``authoritative_source_count``
    dimension in the scoring engine.
    """

    cosing = "cosing"
    cir = "cir"
    sccs = "sccs"
    fda = "fda"
    prop65 = "prop65"


# --------------------------------------------------------------------------- #
# ResearchScope
# --------------------------------------------------------------------------- #
class ResearchScope(Enum):
    """Research dimensions a packet can claim to cover.

    Distinct from :class:`Jurisdiction`: ``pubmed`` is a research
    dimension (literature evidence) that sits outside the regulatory
    model. An ingredient's ``coverage_scope`` is a list of these
    values; the readiness gate checks it against a configured required
    scope (see ``application/readiness.py``).
    """

    cosing = "cosing"
    cir = "cir"
    pubmed = "pubmed"
    sccs = "sccs"
    fda = "fda"
    prop65 = "prop65"
