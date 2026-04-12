"""Integration tests for the SourceRepository canonical-catalog methods.

Covers find_by_canonical_key and resolve_or_create_canonical_source
added in claim-admissibility tranche 1 PR 2. Uses a real in-memory
SQLite database.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.domain.sources.entities import AuthorityLevel, Source, SourceType
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.source import SourceModel
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
    _compute_canonical_key,
    _normalize_url,
    _title_fingerprint,
)


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def _candidate_source(
    *,
    source_id: str = "cand-001",
    url: str = "https://example.com/doc",
    title: str = "Example Document",
    publication_date: date | None = date(2024, 6, 1),
) -> Source:
    return Source(
        id=source_id,
        source_type=SourceType.cosing_entry,
        title=title,
        url=url,
        publication_date=publication_date,
        last_verified_at=None,
        authority_level=AuthorityLevel.regulatory,
        retrieval_method="manual_read",
        date_retrieved=datetime.now(UTC),
    )


# --------------------------------------------------------------------------- #
# Canonicalization helper tests
# --------------------------------------------------------------------------- #
class TestCanonicalizationHelpers:
    def test_normalize_url_lowercases_and_strips(self) -> None:
        assert (
            _normalize_url("HTTPS://Example.COM/path/?q=1#frag")
            == "https://example.com/path?q=1"
        )

    def test_title_fingerprint_is_deterministic(self) -> None:
        a = _title_fingerprint("  Example Title  ")
        b = _title_fingerprint("example title")
        assert a == b
        assert len(a) == 32

    def test_canonical_key_uses_date_when_available(self) -> None:
        key = _compute_canonical_key(
            "https://example.com/a", date(2024, 1, 15), "Title"
        )
        assert key.endswith("|2024-01-15")

    def test_canonical_key_falls_back_to_title_fingerprint(self) -> None:
        key = _compute_canonical_key("https://example.com/a", None, "Title")
        # Not a date suffix -- must be a fingerprint
        assert "|2024-" not in key
        assert len(key.rsplit("|", 1)[1]) == 32


# --------------------------------------------------------------------------- #
# Repository tests
# --------------------------------------------------------------------------- #
class TestSourceRepositoryCanonicalCatalog:
    def test_find_by_canonical_key_returns_none_when_absent(
        self, session: Session
    ) -> None:
        repo = SQLAlchemySourceRepository(session)
        assert repo.find_by_canonical_key("nonexistent-key") is None

    def test_resolve_or_create_inserts_new_source_with_canonical_fields(
        self, session: Session
    ) -> None:
        repo = SQLAlchemySourceRepository(session)
        candidate = _candidate_source()

        result = repo.resolve_or_create_canonical_source(candidate)
        session.commit()

        # Returned domain entity preserves the candidate's id for new rows.
        assert result.id == candidate.id

        # The underlying row has canonical_source_key populated.
        model = session.get(SourceModel, candidate.id)
        assert model is not None
        assert model.canonical_source_key is not None
        assert model.normalized_url == "https://example.com/doc"
        assert model.title_fingerprint is not None
        assert len(model.title_fingerprint) == 32

    def test_resolve_or_create_returns_existing_on_canonical_key_match(
        self, session: Session
    ) -> None:
        repo = SQLAlchemySourceRepository(session)

        # First call inserts.
        first = repo.resolve_or_create_canonical_source(
            _candidate_source(source_id="first-id", url="https://example.com/doc")
        )
        session.commit()
        assert first.id == "first-id"

        # Second call with the SAME canonical inputs but a different
        # candidate id should return the first row, not insert a new one.
        second = repo.resolve_or_create_canonical_source(
            _candidate_source(source_id="second-id", url="https://example.com/doc")
        )
        session.commit()
        assert second.id == "first-id"  # reused, not freshly inserted

        # Verify only one row exists in the DB.
        all_rows = session.query(SourceModel).all()
        assert len(all_rows) == 1

    def test_resolve_or_create_treats_trailing_slash_as_same_source(
        self, session: Session
    ) -> None:
        repo = SQLAlchemySourceRepository(session)

        first = repo.resolve_or_create_canonical_source(
            _candidate_source(source_id="first-id", url="https://example.com/doc/")
        )
        session.commit()

        # URL without trailing slash should collapse into the same canonical row.
        second = repo.resolve_or_create_canonical_source(
            _candidate_source(source_id="second-id", url="https://example.com/doc")
        )
        session.commit()

        assert second.id == first.id
        assert len(session.query(SourceModel).all()) == 1

    def test_find_by_canonical_key_returns_source_after_resolve(
        self, session: Session
    ) -> None:
        repo = SQLAlchemySourceRepository(session)
        repo.resolve_or_create_canonical_source(_candidate_source())
        session.commit()

        key = _compute_canonical_key(
            "https://example.com/doc", date(2024, 6, 1), "Example Document"
        )
        found = repo.find_by_canonical_key(key)
        assert found is not None
        assert found.url == "https://example.com/doc"
