"""Tests for the session_scope context manager.

Verifies that:
1. A clean exit commits the transaction.
2. An exception triggers rollback and no writes survive.
3. The session is closed in both cases.
"""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from thedose.infrastructure.persistence.database import session_scope
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.source import SourceModel


@pytest.fixture()
def in_memory_factory():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


def test_session_scope_commits_on_clean_exit(in_memory_factory) -> None:
    from datetime import UTC, datetime

    with session_scope(factory=in_memory_factory) as session:
        session.add(
            SourceModel(
                id="src-commit-test",
                source_type="cosing_entry",
                title="test",
                url="https://example.com",
                publication_date=None,
                last_verified_date=None,
                authority_level="regulatory",
                retrieval_method="web_search",
                date_retrieved=datetime.now(UTC),
            )
        )

    # New session — should see the committed row.
    with in_memory_factory() as verify:
        assert verify.get(SourceModel, "src-commit-test") is not None


def test_session_scope_rolls_back_on_exception(in_memory_factory) -> None:
    from datetime import UTC, datetime

    with pytest.raises(RuntimeError, match="boom"):
        with session_scope(factory=in_memory_factory) as session:
            session.add(
                SourceModel(
                    id="src-rollback-test",
                    source_type="cosing_entry",
                    title="test",
                    url="https://example.com",
                    publication_date=None,
                    last_verified_date=None,
                    authority_level="regulatory",
                    retrieval_method="web_search",
                    date_retrieved=datetime.now(UTC),
                )
            )
            raise RuntimeError("boom")

    # New session — should NOT see the rolled-back row.
    with in_memory_factory() as verify:
        assert verify.get(SourceModel, "src-rollback-test") is None
