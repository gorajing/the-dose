"""Database connection management.

Provides engine and session factory creation with SQLite as default,
portable to Postgres via DATABASE_URL environment variable.
"""

from __future__ import annotations

import os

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
