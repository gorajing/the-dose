"""ORM model for the SafetyAssessment entity.

Also defines the ``assessment_sources`` many-to-many join table.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Table
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin

# --------------------------------------------------------------------------- #
# assessment_sources join table
# --------------------------------------------------------------------------- #
assessment_sources = Table(
    "assessment_sources",
    Base.metadata,
    Column(
        "assessment_id",
        String(36),
        ForeignKey("safety_assessments.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "source_id",
        String(36),
        ForeignKey("sources.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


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
