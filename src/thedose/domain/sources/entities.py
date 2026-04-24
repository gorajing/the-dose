"""Source domain entity.

Pure Python -- ZERO framework imports (no SQLAlchemy, no Pydantic).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum


# --------------------------------------------------------------------------- #
# SourceType
# --------------------------------------------------------------------------- #
class SourceType(Enum):
    """Classification of the data source."""

    cir_report = "cir_report"
    sccs_opinion = "sccs_opinion"
    pubmed_study = "pubmed_study"
    prop65_listing = "prop65_listing"
    cosing_entry = "cosing_entry"
    # Added 2026-04-23: FDA color-additive listings (21 CFR Part 73/74), OTC
    # drug monographs (21 CFR Part 347), GRAS notices, and similar regulatory
    # documents. Distinct from fda_caers (adverse-event reports). Surfaced by
    # Mica (color additive 21 CFR § 73.2496) and Petrolatum (skin protectant
    # 21 CFR § 347.10) in Tranche 2 sub-batch 5.
    fda_listing = "fda_listing"
    fda_caers = "fda_caers"
    ewg_page = "ewg_page"
    brand_website = "brand_website"
    retailer_page = "retailer_page"
    lab_report = "lab_report"


# --------------------------------------------------------------------------- #
# AuthorityLevel
# --------------------------------------------------------------------------- #
class AuthorityLevel(Enum):
    """How authoritative the source is for safety claims."""

    regulatory = "regulatory"
    peer_reviewed = "peer_reviewed"
    industry = "industry"
    brand_self_reported = "brand_self_reported"


# --------------------------------------------------------------------------- #
# Source
# --------------------------------------------------------------------------- #
@dataclass
class Source:
    """A data source referenced by the system for ingredient/product safety."""

    id: str
    source_type: SourceType
    title: str
    url: str
    publication_date: date | None
    last_verified_at: datetime | None
    authority_level: AuthorityLevel
    retrieval_method: str
    date_retrieved: datetime
