"""ORM model for the ResearchQueueEntry entity (spec §5.8).

Makes research operations explicit system state. Tracks what needs
researching next, why it's blocked, and which platform fix would
unblock the most ingredients at once.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin


class ResearchQueueModel(Base, TimestampMixin):
    """Persistence model for research queue entries."""

    __tablename__ = "research_queue"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    ingredient_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ingredients.id"), unique=True, nullable=False
    )
    required_scopes: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )
    missing_scopes: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )
    priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="pending", nullable=False
    )
    blocked_on: Mapped[str | None] = mapped_column(String(200), nullable=True)
    suggested_retrieval_method: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    failure_reason: Mapped[str | None] = mapped_column(
        String(2000), nullable=True
    )
    attempt_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    last_attempted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    product_frequency_score: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    upstream_version_at_research_time: Mapped[str | None] = mapped_column(
        String(200), nullable=True
    )
