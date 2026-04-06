"""ORM model for the Brand entity."""

from __future__ import annotations

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import (
    Base,
    TimestampMixin,
    VersionMixin,
)


class BrandModel(Base, TimestampMixin, VersionMixin):
    """Persistence model for brands."""

    __tablename__ = "brands"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    brand_name: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    parent_company: Mapped[str | None] = mapped_column(String(500), nullable=True)
    transparency_score: Mapped[str | None] = mapped_column(String(50), nullable=True)
    ewg_partnership: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    fda_caers_event_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    affiliate_programs: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
