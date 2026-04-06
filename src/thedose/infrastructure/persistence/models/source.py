"""ORM model for the Source entity."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin


class SourceModel(Base, TimestampMixin):
    """Persistence model for data sources."""

    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    url: Mapped[str] = mapped_column(String(2000), nullable=False)
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_verified_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    authority_level: Mapped[str] = mapped_column(String(50), nullable=False)
    retrieval_method: Mapped[str] = mapped_column(String(50), nullable=False)
    date_retrieved: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
