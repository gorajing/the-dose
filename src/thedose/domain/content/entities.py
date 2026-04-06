"""Content domain entity.

Pure Python -- ZERO framework imports (no SQLAlchemy, no Pydantic).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum


# --------------------------------------------------------------------------- #
# ContentType
# --------------------------------------------------------------------------- #
class ContentType(Enum):
    """Classification of editorial content."""

    ingredient_deep_dive = "ingredient_deep_dive"
    product_roundup = "product_roundup"
    brand_audit = "brand_audit"
    methodology = "methodology"
    glossary = "glossary"


# --------------------------------------------------------------------------- #
# FreshnessStatus
# --------------------------------------------------------------------------- #
class FreshnessStatus(Enum):
    """Whether the underlying data for the content is still fresh."""

    current = "current"
    stale_data_detected = "stale_data_detected"
    needs_review = "needs_review"


# --------------------------------------------------------------------------- #
# Content
# --------------------------------------------------------------------------- #
@dataclass
class Content:
    """A piece of editorial / informational content on the site."""

    id: str
    content_type: ContentType
    title: str
    slug: str
    publish_date: date | None
    last_updated: date | None
    referenced_ingredient_ids: list[str] = field(default_factory=list)
    referenced_product_ids: list[str] = field(default_factory=list)
    referenced_brand_ids: list[str] = field(default_factory=list)
    data_freshness_status: FreshnessStatus = FreshnessStatus.current
    affiliate_links_present: bool = False
    ftc_disclosure_included: bool = False
