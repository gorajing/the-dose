"""Ingredient domain entity and sub-entities.

Pure Python -- ZERO framework imports (no SQLAlchemy, no Pydantic).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum

from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.value_objects import ProductType


# --------------------------------------------------------------------------- #
# RegulatoryStatus
# --------------------------------------------------------------------------- #
class RegulatoryStatus(Enum):
    """Regulatory approval status of an ingredient in a jurisdiction."""

    approved = "approved"
    restricted = "restricted"
    banned = "banned"
    not_assessed = "not_assessed"


# --------------------------------------------------------------------------- #
# EvidenceQuality
# --------------------------------------------------------------------------- #
class EvidenceQuality(Enum):
    """Quality / breadth of safety evidence for an ingredient."""

    extensive = "extensive"
    moderate = "moderate"
    limited = "limited"
    none = "none"


# --------------------------------------------------------------------------- #
# RegulatoryEntry (sub-entity)
# --------------------------------------------------------------------------- #
@dataclass
class RegulatoryEntry:
    """A single regulatory record for an ingredient in a jurisdiction.

    ``research_snapshot_id`` traces this accepted claim back to the
    research snapshot whose admissibility evaluation produced it. It
    is populated by the promote routine in ``application/admissibility.py``;
    defaults to None for entries constructed outside that path (pre-PR 4
    importer, test fixtures, etc.).
    """

    ingredient_id: str
    jurisdiction: Jurisdiction
    status: RegulatoryStatus
    max_concentration: float | None
    conditions: str | None
    assessment_date: date | None
    source_id: str
    research_snapshot_id: str | None = None
    # Tranche 3: marks claims admitted via regulatory_inference +
    # ingredient_specific support. Affects confidence scoring.
    inferred_authoritative: bool = False


# --------------------------------------------------------------------------- #
# SafetyThreshold (sub-entity)
# --------------------------------------------------------------------------- #
@dataclass
class SafetyThreshold:
    """A safe concentration threshold for an ingredient in a product type."""

    ingredient_id: str
    product_type: ProductType
    safe_concentration: float
    threshold_source: str
    threshold_date: date | None
    source_id: str
    research_snapshot_id: str | None = None


# --------------------------------------------------------------------------- #
# Byproduct (sub-entity)
# --------------------------------------------------------------------------- #
@dataclass
class Byproduct:
    """A contaminant or byproduct associated with an ingredient."""

    ingredient_id: str
    byproduct_name: str
    byproduct_cas: str | None
    formation_process: str
    typical_contamination_level: str | None
    safety_threshold: float | None
    detectable_on_label: bool
    source_id: str
    research_snapshot_id: str | None = None


# --------------------------------------------------------------------------- #
# Ingredient
# --------------------------------------------------------------------------- #
@dataclass
class Ingredient:
    """Core ingredient entity with regulatory, safety, and evidence data."""

    id: str
    cas_number: CASNumber | None
    inci_name: INCIName
    common_names: list[str]
    chemical_formula: str | None
    ingredient_class: IngredientClass | None
    last_researched_at: datetime | None
    imported_at: datetime | None = None
    coverage_scope: list[ResearchScope] = field(default_factory=list)
    regulatory_entries: list[RegulatoryEntry] = field(default_factory=list)
    safety_thresholds: list[SafetyThreshold] = field(default_factory=list)
    byproducts: list[Byproduct] = field(default_factory=list)
    pubmed_pmids: list[str] = field(default_factory=list)
    evidence_summary: str | None = None
    evidence_quality: EvidenceQuality = EvidenceQuality.none
    known_concerns: list[str] = field(default_factory=list)
    known_benefits: list[str] = field(default_factory=list)
    ewg_score: int | None = None
    ewg_score_date: date | None = None
    ewg_data_gaps: str | None = None

    @property
    def is_stub(self) -> bool:
        """True when the ingredient has no research coverage.

        Stubs are a normal intermediate state created by product
        intake for ingredients that have not had a research packet
        imported yet. The readiness gate blocks assessment on
        products whose ingredients are still stubs.
        """
        return not self.coverage_scope

    def get_threshold_for(self, product_type: ProductType) -> SafetyThreshold | None:
        """Return the safety threshold for a given product type, or None."""
        for t in self.safety_thresholds:
            if t.product_type is product_type:
                return t
        return None

    def get_regulatory_entry_for(self, jurisdiction: Jurisdiction) -> RegulatoryEntry | None:
        """Return the regulatory entry for a given jurisdiction, or None."""
        for e in self.regulatory_entries:
            if e.jurisdiction is jurisdiction:
                return e
        return None
