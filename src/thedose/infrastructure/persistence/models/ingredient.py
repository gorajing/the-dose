"""ORM models for the Ingredient entity and its sub-entities.

Models:
- IngredientModel
- RegulatoryEntryModel
- SafetyThresholdModel
- ByproductModel
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import (
    Base,
    TimestampMixin,
    VersionMixin,
)


class IngredientModel(Base, TimestampMixin, VersionMixin):
    """Persistence model for ingredients."""

    __tablename__ = "ingredients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    cas_number: Mapped[str | None] = mapped_column(
        String(20), unique=True, nullable=True
    )
    inci_name: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    common_names: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    chemical_formula: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ingredient_class: Mapped[str | None] = mapped_column(String(50), nullable=True)
    last_researched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    imported_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    coverage_scope: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )

    # Evidence fields
    pubmed_pmids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    evidence_summary: Mapped[str | None] = mapped_column(String(5000), nullable=True)
    evidence_quality: Mapped[str] = mapped_column(
        String(20), default="none", nullable=False
    )
    known_concerns: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    known_benefits: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    # EWG fields
    ewg_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ewg_score_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    ewg_data_gaps: Mapped[str | None] = mapped_column(String(2000), nullable=True)

    # Relationships
    regulatory_entries: Mapped[list[RegulatoryEntryModel]] = relationship(
        "RegulatoryEntryModel",
        back_populates="ingredient",
        cascade="all, delete-orphan",
    )
    safety_thresholds: Mapped[list[SafetyThresholdModel]] = relationship(
        "SafetyThresholdModel",
        back_populates="ingredient",
        cascade="all, delete-orphan",
    )
    byproducts: Mapped[list[ByproductModel]] = relationship(
        "ByproductModel",
        back_populates="ingredient",
        cascade="all, delete-orphan",
    )


class RegulatoryEntryModel(Base, TimestampMixin):
    """Persistence model for ingredient regulatory entries."""

    __tablename__ = "ingredient_regulatory_entries"

    ingredient_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("ingredients.id", ondelete="CASCADE"),
        primary_key=True,
    )
    jurisdiction: Mapped[str] = mapped_column(String(20), primary_key=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    max_concentration: Mapped[float | None] = mapped_column(Float, nullable=True)
    conditions: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    assessment_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sources.id"), nullable=False
    )
    # Traces every promoted fact back to the snapshot that admitted it.
    # Nullable in Tranche 1 because the importer hasn't been rewritten
    # yet to populate it (PR 4). Tightens to NOT NULL in a later tranche
    # once backfill + importer rewrite have landed.
    research_snapshot_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("research_snapshots.id"), nullable=True
    )
    # Tranche 3: marks claims admitted via regulatory_inference +
    # ingredient_specific. Affects confidence scoring.
    inferred_authoritative: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, server_default="0"
    )

    ingredient: Mapped[IngredientModel] = relationship(
        "IngredientModel", back_populates="regulatory_entries"
    )


class SafetyThresholdModel(Base, TimestampMixin):
    """Persistence model for ingredient safety thresholds."""

    __tablename__ = "ingredient_safety_thresholds"

    ingredient_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("ingredients.id", ondelete="CASCADE"),
        primary_key=True,
    )
    product_type: Mapped[str] = mapped_column(String(30), primary_key=True)
    safe_concentration: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_source: Mapped[str] = mapped_column(String(500), nullable=False)
    threshold_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sources.id"), nullable=False
    )
    research_snapshot_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("research_snapshots.id"), nullable=True
    )

    ingredient: Mapped[IngredientModel] = relationship(
        "IngredientModel", back_populates="safety_thresholds"
    )


class ByproductModel(Base, TimestampMixin):
    """Persistence model for ingredient byproducts."""

    __tablename__ = "ingredient_byproducts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ingredient_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("ingredients.id", ondelete="CASCADE"),
        nullable=False,
    )
    byproduct_name: Mapped[str] = mapped_column(String(500), nullable=False)
    byproduct_cas: Mapped[str | None] = mapped_column(String(20), nullable=True)
    formation_process: Mapped[str] = mapped_column(String(1000), nullable=False)
    typical_contamination_level: Mapped[str | None] = mapped_column(
        String(200), nullable=True
    )
    safety_threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    detectable_on_label: Mapped[bool] = mapped_column(Boolean, nullable=False)
    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sources.id"), nullable=False
    )
    research_snapshot_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("research_snapshots.id"), nullable=True
    )
    # Cross-snapshot identity for byproducts (see spec sec. 5.4.1).
    # Nullable and uniqueness deferred while the corpus is small.
    natural_key: Mapped[str | None] = mapped_column(String(500), nullable=True)

    ingredient: Mapped[IngredientModel] = relationship(
        "IngredientModel", back_populates="byproducts"
    )
