"""Base classes and mixins for all ORM models.

Provides:
- ``Base`` -- SQLAlchemy DeclarativeBase
- ``TimestampMixin`` -- created_at / updated_at columns (UTC)
- ``VersionMixin`` -- optimistic-lock version column
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utc_now() -> datetime:
    """Return the current time in UTC."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class TimestampMixin:
    """Adds ``created_at`` and ``updated_at`` columns (always UTC)."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        onupdate=_utc_now,
        nullable=False,
    )


class VersionMixin:
    """Adds an ``version`` column for optimistic locking."""

    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
