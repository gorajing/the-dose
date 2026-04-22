"""ORM model for the SafetyAssessment entity.

Source references are persisted as a JSON list in the ``source_ids``
column, not via a join table. An earlier revision defined an
``assessment_sources`` many-to-many join table alongside the JSON
column; the join table was never written to or queried, so it was
removed to eliminate the split-brain persistence path.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin


class SafetyAssessmentModel(Base, TimestampMixin):
    """Persistence model for safety assessments."""

    __tablename__ = "safety_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    product_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("products.id"), nullable=False
    )
    assessment_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    algorithm_version: Mapped[str] = mapped_column(String(10), nullable=False)
    composite_tier: Mapped[str] = mapped_column(String(30), nullable=False)
    confidence_level: Mapped[str] = mapped_column(String(20), nullable=False)

    # Trust metadata columns
    data_coverage_percent: Mapped[float] = mapped_column(
        Float, default=0, nullable=False
    )
    jurisdictions_checked: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    jurisdictions_total: Mapped[int] = mapped_column(
        Integer, default=5, nullable=False
    )
    source_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    authoritative_source_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    freshness_status: Mapped[str] = mapped_column(
        String(20), default="stale", nullable=False
    )
    assessment_scope_note: Mapped[str | None] = mapped_column(
        String(1000), nullable=True
    )

    # Flags (stored as JSON lists)
    ingredient_flags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    product_flags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    preservation_assessment: Mapped[str] = mapped_column(
        String(20), default="unknown", nullable=False
    )

    # Editorial fields
    editorial_notes: Mapped[str | None] = mapped_column(String(5000), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)
    source_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    # Per-ingredient research-version pinning (spec sec. 5.7). Maps
    # ingredient_id -> snapshot_id so assessments remain reproducible
    # even after ingredients are re-researched. Populated by PR 4
    # importer rewrite; nullable in Tranche 1.
    ingredient_research_versions: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )
