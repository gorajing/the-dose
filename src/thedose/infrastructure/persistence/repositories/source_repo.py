"""SQLAlchemy implementation of SourceRepository."""

from __future__ import annotations

import hashlib
from datetime import date
from urllib.parse import urlparse, urlunparse

from sqlalchemy.orm import Session

from thedose.application.ports.repositories import SourceRepository
from thedose.domain.sources.entities import Source
from thedose.infrastructure.persistence.mappers import source_mapper
from thedose.infrastructure.persistence.models.source import SourceModel


# --------------------------------------------------------------------------- #
# Canonicalization helpers (see spec sec. 5.2).
# --------------------------------------------------------------------------- #
def _normalize_url(url: str) -> str:
    """Return a normalized form of ``url`` suitable for canonical identity.

    Lowercases scheme and host, strips trailing slash from path, drops
    URL fragments, preserves query string. Empty scheme defaults to
    ``https``. The goal is not to be RFC-perfect but to catch the most
    common drift (case, trailing slash, fragment) so the same document
    at two slightly different URLs collapses into one canonical row.
    """
    parsed = urlparse(url.strip())
    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    path = parsed.path.rstrip("/") or "/"
    return urlunparse((scheme, netloc, path, parsed.params, parsed.query, ""))


def _title_fingerprint(title: str) -> str:
    """Return a short, deterministic fingerprint of ``title``.

    Used as the canonical-key suffix when ``publication_date`` is
    unavailable. Truncated SHA-256 of the lowercased, stripped title.
    """
    digest = hashlib.sha256(title.strip().lower().encode("utf-8")).hexdigest()
    return digest[:32]


def _compute_canonical_key(
    url: str, publication_date: date | None, title: str
) -> str:
    """Compose the canonical source key from normalized URL + date/title.

    Per spec sec. 5.2: normalized URL plus publication date when
    available, else the title fingerprint. The pipe separator makes
    the two components visually distinct when debugging.
    """
    normalized = _normalize_url(url)
    if publication_date is not None:
        return f"{normalized}|{publication_date.isoformat()}"
    return f"{normalized}|{_title_fingerprint(title)}"


# --------------------------------------------------------------------------- #
# Repository
# --------------------------------------------------------------------------- #
class SQLAlchemySourceRepository(SourceRepository):
    """Persists Source aggregates via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, source_id: str) -> Source | None:
        model = self._session.get(SourceModel, source_id)
        if model is None:
            return None
        return source_mapper.to_domain(model)

    def find_by_url(self, url: str) -> Source | None:
        model = (
            self._session.query(SourceModel)
            .filter(SourceModel.url == url)
            .first()
        )
        if model is None:
            return None
        return source_mapper.to_domain(model)

    def save(self, source: Source) -> None:
        model = source_mapper.to_model(source)
        self._session.merge(model)

    # ------------------------------------------------------------------ #
    # Canonical source catalog (PR 2 scaffolding; not yet wired into the
    # importer -- that lands in PR 4).
    # ------------------------------------------------------------------ #
    def find_by_canonical_key(self, canonical_key: str) -> Source | None:
        model = (
            self._session.query(SourceModel)
            .filter(SourceModel.canonical_source_key == canonical_key)
            .first()
        )
        if model is None:
            return None
        return source_mapper.to_domain(model)

    def resolve_or_create_canonical_source(self, candidate: Source) -> Source:
        """Return an existing canonical source or create one from ``candidate``.

        Computes the canonical key from the candidate's URL, publication
        date, and title; looks up an existing row; returns it if found
        (reusing the existing row's id). Otherwise inserts a new row
        with the canonical columns populated and returns the candidate's
        identity.

        Domain ``Source`` does not carry the canonical catalog fields;
        they live on the ORM model only and are managed here.
        """
        canonical_key = _compute_canonical_key(
            candidate.url, candidate.publication_date, candidate.title
        )

        existing_by_key = (
            self._session.query(SourceModel)
            .filter(SourceModel.canonical_source_key == canonical_key)
            .first()
        )
        if existing_by_key is not None:
            return source_mapper.to_domain(existing_by_key)

        # The backfill path passes existing source entities whose rows
        # are already in the DB but have NULL canonical_source_key. A
        # naive session.add would collide on the PK. Check for that case
        # and update the existing row with canonical columns instead.
        existing_by_id = self._session.get(SourceModel, candidate.id)
        if existing_by_id is not None:
            existing_by_id.canonical_source_key = canonical_key
            existing_by_id.normalized_url = _normalize_url(candidate.url)
            existing_by_id.title_fingerprint = _title_fingerprint(candidate.title)
            return source_mapper.to_domain(existing_by_id)

        # Truly new source: insert.
        model = source_mapper.to_model(candidate)
        model.canonical_source_key = canonical_key
        model.normalized_url = _normalize_url(candidate.url)
        model.title_fingerprint = _title_fingerprint(candidate.title)
        self._session.add(model)
        return source_mapper.to_domain(model)
