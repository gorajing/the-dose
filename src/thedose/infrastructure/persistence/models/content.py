"""ORM model for the Content entity."""

from __future__ import annotations

from datetime import date

from sqlalchemy import Boolean, Date, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin


class ContentModel(Base, TimestampMixin):
    """Persistence model for editorial / informational content."""

    __tablename__ = "content"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    content_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    slug: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    publish_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_updated: Mapped[date | None] = mapped_column(Date, nullable=True)
    referenced_ingredient_ids: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )
    referenced_product_ids: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )
    referenced_brand_ids: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )
    data_freshness_status: Mapped[str] = mapped_column(
        String(50), default="current", nullable=False
    )
    affiliate_links_present: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    ftc_disclosure_included: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
