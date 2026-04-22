"""Full-text search over ingredients, sources, and the research queue.

Uses SQLite FTS5 virtual tables created by migration
``c7d9e3f5a8b2``. This is a read-only query surface at the
infrastructure layer — no domain entities, no ports. The CLI
calls it directly against a session.

Spec §11: "SQLite FTS5 is sufficient for the first iteration.
The goal is operational visibility."
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session


# --------------------------------------------------------------------------- #
# Result types
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class IngredientSearchResult:
    ingredient_id: str
    inci_name: str
    cas_number: str
    rank: float


@dataclass(frozen=True)
class SourceSearchResult:
    source_id: str
    title: str
    url: str
    rank: float


@dataclass(frozen=True)
class QueueSearchResult:
    queue_id: str
    ingredient_id: str
    blocked_on: str
    failure_reason: str
    rank: float


@dataclass(frozen=True)
class SearchResults:
    query: str
    ingredients: list[IngredientSearchResult]
    sources: list[SourceSearchResult]
    queue_entries: list[QueueSearchResult]

    @property
    def total(self) -> int:
        return len(self.ingredients) + len(self.sources) + len(self.queue_entries)


# --------------------------------------------------------------------------- #
# FTS5 helper
# --------------------------------------------------------------------------- #
def _fts5_available(session: Session) -> bool:
    """Check whether FTS5 tables exist (migration may not have run)."""
    try:
        row = session.execute(text(
            "SELECT 1 FROM sqlite_master "
            "WHERE type='table' AND name='ingredients_fts'"
        )).fetchone()
        return row is not None
    except Exception:
        return False


# --------------------------------------------------------------------------- #
# Search functions
# --------------------------------------------------------------------------- #
def search_ingredients(
    session: Session, query: str, limit: int = 20
) -> list[IngredientSearchResult]:
    """FTS5 MATCH search over ingredient names and CAS numbers."""
    rows = session.execute(
        text(
            "SELECT ingredient_id, inci_name, cas_number, rank "
            "FROM ingredients_fts "
            "WHERE ingredients_fts MATCH :query "
            "ORDER BY rank "
            "LIMIT :limit"
        ),
        {"query": query, "limit": limit},
    ).fetchall()
    return [
        IngredientSearchResult(
            ingredient_id=r[0], inci_name=r[1],
            cas_number=r[2], rank=r[3],
        )
        for r in rows
    ]


def search_sources(
    session: Session, query: str, limit: int = 20
) -> list[SourceSearchResult]:
    """FTS5 MATCH search over source titles and URLs."""
    rows = session.execute(
        text(
            "SELECT source_id, title, url, rank "
            "FROM sources_fts "
            "WHERE sources_fts MATCH :query "
            "ORDER BY rank "
            "LIMIT :limit"
        ),
        {"query": query, "limit": limit},
    ).fetchall()
    return [
        SourceSearchResult(
            source_id=r[0], title=r[1], url=r[2], rank=r[3],
        )
        for r in rows
    ]


def search_queue(
    session: Session, query: str, limit: int = 20
) -> list[QueueSearchResult]:
    """FTS5 MATCH search over queue blocked_on and failure_reason."""
    rows = session.execute(
        text(
            "SELECT queue_id, ingredient_id, blocked_on, failure_reason, rank "
            "FROM research_queue_fts "
            "WHERE research_queue_fts MATCH :query "
            "ORDER BY rank "
            "LIMIT :limit"
        ),
        {"query": query, "limit": limit},
    ).fetchall()
    return [
        QueueSearchResult(
            queue_id=r[0], ingredient_id=r[1],
            blocked_on=r[2], failure_reason=r[3], rank=r[4],
        )
        for r in rows
    ]


def search_all(
    session: Session, query: str, limit: int = 20
) -> SearchResults:
    """Fan-out search across all three FTS5 indexes."""
    return SearchResults(
        query=query,
        ingredients=search_ingredients(session, query, limit),
        sources=search_sources(session, query, limit),
        queue_entries=search_queue(session, query, limit),
    )
