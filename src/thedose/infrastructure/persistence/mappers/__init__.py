"""SQLAlchemy-to-domain mapper helpers."""

from __future__ import annotations

from datetime import UTC, datetime


def ensure_utc(dt: datetime | None) -> datetime | None:
    """Attach UTC tzinfo to a datetime if it's missing.

    SQLite silently strips tzinfo on DateTime(timezone=True) round-trips
    (it has no native timezone support). Every mapper reading such a
    column must normalize the result back to tz-aware UTC. Per
    CLAUDE.md, TheDose stores and operates exclusively in UTC, so
    attaching UTC to a naive value from the DB is correct — the write
    path already sent it as UTC, SQLite just discarded the annotation.

    Postgres (target for Phase 2) preserves tzinfo correctly, so this
    helper is a no-op on Postgres. Worth keeping it in the mapper
    regardless to make the invariant explicit.
    """
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt
