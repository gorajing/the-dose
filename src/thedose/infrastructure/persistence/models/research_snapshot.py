"""ORM models for the research-snapshot ledger.

Models:
- ``ResearchSnapshotModel`` -- immutable per-import ledger row
- ``SnapshotSourceModel`` -- retrieval metadata linking a snapshot to a canonical source
- ``SnapshotRegulatoryEntryModel`` -- regulatory claim with support + admissibility metadata
- ``SnapshotSafetyThresholdModel`` -- threshold claim with support + admissibility metadata
- ``SnapshotByproductModel`` -- byproduct claim with support + admissibility metadata

Schema established in PR 1 migration ``e4a9c6b2f8d1``. These ORM models
are the Python-side binding; they expose the new tables to SQLAlchemy
and let ``Base.metadata.create_all`` work correctly in test contexts.

No write path uses these models yet. PR 3 (admissibility + promote
routine) and PR 4 (importer rewrite) wire them up.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin


# --------------------------------------------------------------------------- #
# ResearchSnapshotModel -- immutable ledger root
# --------------------------------------------------------------------------- #
class ResearchSnapshotModel(Base, TimestampMixin):
    """Immutable audit record of a single import attempt."""

    __tablename__ = "research_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    ingredient_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("ingredients.id", ondelete="CASCADE"),
        nullable=False,
    )
    packet_schema_version: Mapped[str] = mapped_column(String(20), nullable=False)
    admissibility_rules_version: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    packet_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_packet_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    declared_coverage_scope: Mapped[list] = mapped_column(JSON, nullable=False)
    accepted_coverage_scope: Mapped[list] = mapped_column(JSON, nullable=False)
    last_researched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    claude_model: Mapped[str] = mapped_column(String(100), nullable=False)
    claude_session_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    prompt_version: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)

    # Relationships. Delete-orphan cascades match the IngredientModel
    # pattern elsewhere in the codebase; snapshots are immutable at the
    # application level, so detaching children should never happen in
    # normal flow.
    snapshot_sources: Mapped[list[SnapshotSourceModel]] = relationship(
        "SnapshotSourceModel",
        back_populates="snapshot",
        cascade="all, delete-orphan",
    )
    snapshot_regulatory_entries: Mapped[list[SnapshotRegulatoryEntryModel]] = (
        relationship(
            "SnapshotRegulatoryEntryModel",
            back_populates="snapshot",
            cascade="all, delete-orphan",
        )
    )
    snapshot_safety_thresholds: Mapped[list[SnapshotSafetyThresholdModel]] = (
        relationship(
            "SnapshotSafetyThresholdModel",
            back_populates="snapshot",
            cascade="all, delete-orphan",
        )
    )
    snapshot_byproducts: Mapped[list[SnapshotByproductModel]] = relationship(
        "SnapshotByproductModel",
        back_populates="snapshot",
        cascade="all, delete-orphan",
    )


# --------------------------------------------------------------------------- #
# SnapshotSourceModel -- per-snapshot retrieval metadata
# --------------------------------------------------------------------------- #
class SnapshotSourceModel(Base, TimestampMixin):
    """Links a snapshot to a canonical source with retrieval metadata."""

    __tablename__ = "snapshot_sources"

    snapshot_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("research_snapshots.id", ondelete="CASCADE"),
        primary_key=True,
    )
    source_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("sources.id"),
        primary_key=True,
    )
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    verification_method: Mapped[str] = mapped_column(String(50), nullable=False)
    source_specificity: Mapped[str] = mapped_column(String(50), nullable=False)
    retrieval_notes: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    snapshot: Mapped[ResearchSnapshotModel] = relationship(
        "ResearchSnapshotModel", back_populates="snapshot_sources"
    )


# --------------------------------------------------------------------------- #
# SnapshotRegulatoryEntryModel
# --------------------------------------------------------------------------- #
class SnapshotRegulatoryEntryModel(Base, TimestampMixin):
    """Structured regulatory claim + support metadata + admissibility decision.

    Note (2026-04-23): the natural-key UNIQUE constraint on
    (snapshot_id, ingredient_id, jurisdiction) was DROPPED to support
    multi-entry-per-jurisdiction cases like benzyl alcohol (preservative
    cap + allergen disclosure both on `cosing`) and benzoic acid (per-
    product-type caps). The promote-to-projection step in
    ``application/admissibility.py`` now aggregates these multi-entries
    into a single projection row using the most-restrictive aggregation
    rule, preserving the projection-layer one-per-jurisdiction contract.
    See docs/specs/2026-04-22-schema-fix-decision-doc.md for rationale.
    """

    __tablename__ = "snapshot_regulatory_entries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    snapshot_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("research_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    ingredient_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ingredients.id"), nullable=False
    )
    jurisdiction: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    max_concentration: Mapped[float | None] = mapped_column(Float, nullable=True)
    restriction_text: Mapped[str | None] = mapped_column(
        String(2000), nullable=True
    )
    assessment_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sources.id"), nullable=False
    )

    support_origin: Mapped[str] = mapped_column(String(50), nullable=False)
    support_specificity: Mapped[str] = mapped_column(String(50), nullable=False)
    support_excerpt_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    admissible_for_scoring: Mapped[bool] = mapped_column(Boolean, nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    human_override_admitted: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    human_override_reason_code: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    human_override_reason_notes: Mapped[str | None] = mapped_column(
        String(2000), nullable=True
    )
    human_override_approved_by: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    human_override_approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    snapshot: Mapped[ResearchSnapshotModel] = relationship(
        "ResearchSnapshotModel", back_populates="snapshot_regulatory_entries"
    )


# --------------------------------------------------------------------------- #
# SnapshotSafetyThresholdModel
# --------------------------------------------------------------------------- #
class SnapshotSafetyThresholdModel(Base, TimestampMixin):
    """Structured threshold claim + support metadata + admissibility decision."""

    __tablename__ = "snapshot_safety_thresholds"
    __table_args__ = (
        UniqueConstraint(
            "snapshot_id",
            "ingredient_id",
            "product_type",
            name="uq_snapshot_safety_thresholds_natural",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    snapshot_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("research_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    ingredient_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ingredients.id"), nullable=False
    )
    product_type: Mapped[str] = mapped_column(String(30), nullable=False)
    safe_concentration: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_source: Mapped[str] = mapped_column(String(500), nullable=False)
    threshold_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sources.id"), nullable=False
    )

    support_origin: Mapped[str] = mapped_column(String(50), nullable=False)
    support_specificity: Mapped[str] = mapped_column(String(50), nullable=False)
    support_excerpt_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    admissible_for_scoring: Mapped[bool] = mapped_column(Boolean, nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    human_override_admitted: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    human_override_reason_code: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    human_override_reason_notes: Mapped[str | None] = mapped_column(
        String(2000), nullable=True
    )
    human_override_approved_by: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    human_override_approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    snapshot: Mapped[ResearchSnapshotModel] = relationship(
        "ResearchSnapshotModel", back_populates="snapshot_safety_thresholds"
    )


# --------------------------------------------------------------------------- #
# SnapshotByproductModel
# --------------------------------------------------------------------------- #
class SnapshotByproductModel(Base, TimestampMixin):
    """Structured byproduct claim + support metadata + admissibility decision.

    ``natural_key`` provides cross-snapshot identity: byproducts have no
    natural composite key like the regulatory/threshold claim types, so
    a dedicated string column (typically ``{ingredient_id}:{cas_or_name}``)
    is used to compare the same byproduct across snapshots.
    """

    __tablename__ = "snapshot_byproducts"
    __table_args__ = (
        UniqueConstraint(
            "snapshot_id",
            "natural_key",
            name="uq_snapshot_byproducts_natural",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    snapshot_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("research_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    ingredient_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ingredients.id"), nullable=False
    )
    natural_key: Mapped[str] = mapped_column(String(500), nullable=False)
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

    support_origin: Mapped[str] = mapped_column(String(50), nullable=False)
    support_specificity: Mapped[str] = mapped_column(String(50), nullable=False)
    support_excerpt_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    admissible_for_scoring: Mapped[bool] = mapped_column(Boolean, nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    human_override_admitted: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    human_override_reason_code: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    human_override_reason_notes: Mapped[str | None] = mapped_column(
        String(2000), nullable=True
    )
    human_override_approved_by: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    human_override_approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    snapshot: Mapped[ResearchSnapshotModel] = relationship(
        "ResearchSnapshotModel", back_populates="snapshot_byproducts"
    )
