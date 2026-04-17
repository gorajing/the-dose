"""ORM model for source_archive table.

Tracks content-addressed source archives stored in Cloudflare R2.
One row per unique SHA-256 (the archive bytes). `source_url` is
backfilled after migration once `verify_sources.py` has been updated
to write it at archive-creation time.

Phase 0 workstream [W1.6]. Migration:
``migrations/versions/a1b2c3d4e5f6_add_source_archive_table.py``.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from thedose.infrastructure.persistence.models.base import Base, TimestampMixin


class SourceArchiveModel(Base, TimestampMixin):
    """Persistence model for R2-backed source archives."""

    __tablename__ = "source_archive"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    sha256: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    content_type: Mapped[str | None] = mapped_column(String(200), nullable=True)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    archived_by: Mapped[str] = mapped_column(String(100), nullable=False)
