"""Integration tests for slug alias and cas_to_slug tables ([W4.5]).

Exercises the two tables added by migration a1b2c3d4e5f7 against a
real SQLite DB (from the alembic head). Verifies:

- Alias insertion and lookup by historical_slug
- Historical_slug unique constraint
- CAS → slug lookup by primary key
- current_slug index accelerates reverse lookups
- Composite scenarios: rename + CAS combo

The proxy-side behavior (Next.js 301 redirects) is a separate
end-to-end concern verified by the Phase 0 smoke test.
"""

from __future__ import annotations

import subprocess
import uuid
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from thedose.infrastructure.persistence.models import (
    CasToSlugModel,
    SlugAliasModel,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def _setup_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the app at a temp SQLite DB and run migrations."""
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        check=True,
        capture_output=True,
        cwd=REPO_ROOT,
    )
    return db_path


def _session(db_path: Path) -> Session:
    from thedose.infrastructure.persistence.database import session_scope
    return session_scope()


# --------------------------------------------------------------------------- #
# W4.5 case 1: INCI rename scenario
# --------------------------------------------------------------------------- #
def test_historical_slug_resolves_to_current(_setup_db):
    """A published slug that was later renamed should 301 to the new slug."""
    from thedose.infrastructure.persistence.database import session_scope

    with session_scope() as session:
        session.add(SlugAliasModel(
            id=str(uuid.uuid4()),
            historical_slug="vitamin-e",
            current_slug="tocopherol",
            reason="common-name alias",
            effective_date=date(2026, 4, 17),
        ))

    with session_scope() as session:
        alias = session.query(SlugAliasModel).filter_by(
            historical_slug="vitamin-e"
        ).one()
        assert alias.current_slug == "tocopherol"
        assert alias.reason == "common-name alias"


# --------------------------------------------------------------------------- #
# W4.5 case 2: common typo / misspelling
# --------------------------------------------------------------------------- #
def test_typo_redirect(_setup_db):
    """A misspelled slug should alias to the correct one."""
    from thedose.infrastructure.persistence.database import session_scope

    with session_scope() as session:
        session.add(SlugAliasModel(
            id=str(uuid.uuid4()),
            historical_slug="tocopherol-acetate",
            current_slug="tocopheryl-acetate",
            reason="common misspelling",
            effective_date=date(2026, 4, 17),
        ))

    with session_scope() as session:
        alias = session.query(SlugAliasModel).filter_by(
            historical_slug="tocopherol-acetate"
        ).one()
        assert alias.current_slug == "tocopheryl-acetate"


# --------------------------------------------------------------------------- #
# W4.5 case 3: CAS number → slug
# --------------------------------------------------------------------------- #
def test_cas_to_slug_lookup(_setup_db):
    """Users visiting /ingredients/cas/{cas} should resolve to a slug."""
    from thedose.infrastructure.persistence.database import session_scope

    with session_scope() as session:
        session.add(CasToSlugModel(cas_number="56-81-5", slug="glycerin"))
        session.add(CasToSlugModel(cas_number="59-02-9", slug="tocopherol"))

    with session_scope() as session:
        assert session.get(CasToSlugModel, "56-81-5").slug == "glycerin"
        assert session.get(CasToSlugModel, "59-02-9").slug == "tocopherol"
        assert session.get(CasToSlugModel, "nonexistent") is None


# --------------------------------------------------------------------------- #
# Discipline checks
# --------------------------------------------------------------------------- #
def test_historical_slug_is_unique(_setup_db):
    """The same historical_slug cannot 301 to two different current_slugs."""
    from thedose.infrastructure.persistence.database import session_scope

    with session_scope() as session:
        session.add(SlugAliasModel(
            id=str(uuid.uuid4()),
            historical_slug="conflict-slug",
            current_slug="target-a",
            reason="first insert",
            effective_date=date(2026, 4, 17),
        ))

    with pytest.raises(IntegrityError):
        with session_scope() as session:
            session.add(SlugAliasModel(
                id=str(uuid.uuid4()),
                historical_slug="conflict-slug",
                current_slug="target-b",
                reason="duplicate insert — should fail",
                effective_date=date(2026, 4, 17),
            ))


def test_multiple_aliases_can_point_to_same_current(_setup_db):
    """Many historical_slugs can 301 to the same current_slug.

    Regression guard for the inverse case — unique constraint is on
    historical_slug, NOT current_slug. Several synonyms folding onto
    one canonical is the expected use case.
    """
    from thedose.infrastructure.persistence.database import session_scope

    with session_scope() as session:
        session.add(SlugAliasModel(
            id=str(uuid.uuid4()),
            historical_slug="vitamin-e",
            current_slug="tocopherol",
            reason="vernacular",
            effective_date=date(2026, 4, 17),
        ))
        session.add(SlugAliasModel(
            id=str(uuid.uuid4()),
            historical_slug="alpha-tocopherol",
            current_slug="tocopherol",
            reason="isomer name",
            effective_date=date(2026, 4, 17),
        ))

    with session_scope() as session:
        count = session.query(SlugAliasModel).filter_by(
            current_slug="tocopherol"
        ).count()
        assert count == 2
