"""ORM model for slug_alias and cas_to_slug tables.

Implements URL governance per docs/ops/slug_policy.md. Historical
slugs redirect to current slugs (301); CAS numbers route to slugs.
Phase 0 workstream [W4.2]. Migration:
``migrations/versions/a1b2c3d4e5f7_add_slug_alias_table.py``.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin


class SlugAliasModel(Base, TimestampMixin):
    """A historical_slug that 301-redirects to current_slug."""

    __tablename__ = "slug_alias"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    historical_slug: Mapped[str] = mapped_column(
        String(200), unique=True, nullable=False
    )
    current_slug: Mapped[str] = mapped_column(String(200), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    effective_date: Mapped[date] = mapped_column(Date(), nullable=False)


class CasToSlugModel(Base, TimestampMixin):
    """A CAS number that resolves to an ingredient slug."""

    __tablename__ = "cas_to_slug"

    cas_number: Mapped[str] = mapped_column(String(20), primary_key=True)
    slug: Mapped[str] = mapped_column(String(200), nullable=False)
