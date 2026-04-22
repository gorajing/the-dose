"""Brand domain entity.

Pure Python -- ZERO framework imports (no SQLAlchemy, no Pydantic).
"""

from __future__ import annotations

from dataclasses import dataclass, field


# --------------------------------------------------------------------------- #
# AffiliateProgram (sub-entity)
# --------------------------------------------------------------------------- #
@dataclass
class AffiliateProgram:
    """An affiliate program associated with a brand."""

    program_name: str
    commission_rate: float | None
    cookie_duration: int | None
    link_template: str | None


# --------------------------------------------------------------------------- #
# Brand
# --------------------------------------------------------------------------- #
@dataclass
class Brand:
    """A cosmetic / personal-care brand."""

    id: str
    brand_name: str
    parent_company: str | None
    transparency_score: str | None
    ewg_partnership: bool
    fda_caers_event_count: int | None
    affiliate_programs: list[AffiliateProgram] = field(default_factory=list)
