"""Database connection management.

Provides engine and session factory creation with SQLite as default,
portable to Postgres via DATABASE_URL environment variable.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

DEFAULT_DATABASE_URL = "sqlite:///data/thedose.db"


def get_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy engine.

    Resolution order for the connection string:
    1. Explicit ``database_url`` parameter.
    2. ``DATABASE_URL`` environment variable.
    3. ``DEFAULT_DATABASE_URL`` (SQLite file).
    """
    url = database_url or os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)

    connect_args: dict = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    return create_engine(url, connect_args=connect_args, echo=False)


def get_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    """Create a session factory bound to an engine.

    Uses the same URL-resolution logic as :func:`get_engine`.
    """
    engine = get_engine(database_url)
    return sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def session_scope(
    database_url: str | None = None,
    factory: sessionmaker[Session] | None = None,
) -> Iterator[Session]:
    """Open a session, commit on clean exit, rollback on exception.

    This is the **single transaction boundary** for CLI commands and any
    other caller that needs a short-lived unit of work. Repositories
    constructed against the yielded session must not call
    ``session.commit()`` themselves — this context manager owns the
    transaction.

    ``factory`` is accepted for test injection. Production callers pass
    ``database_url`` (or rely on the default).
    """
    if factory is None:
        factory = get_session_factory(database_url)

    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
