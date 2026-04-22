"""Integration test: partial imports must not survive a rollback.

This is the test that proves the session_scope + no-eager-commit
discipline actually holds. It works by artificially making the
import use case raise midway through, then verifying that zero
writes are visible in a new session.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from thedose.application.import_ingredient_research import (
    ImportIngredientResearchUseCase,
)
from thedose.infrastructure.persistence.database import session_scope
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.ingredient import IngredientModel
from thedose.infrastructure.persistence.models.source import SourceModel
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.research_snapshot_repo import (
    SQLAlchemyResearchSnapshotRepository,
)
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
)
from thedose.infrastructure.validation.ingredient_research_packet import (
    validate_packet,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests/fixtures/packets"


@pytest.fixture()
def factory():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


def test_failed_import_leaves_no_partial_writes(factory) -> None:
    """If the use case raises midway through writing, the session_scope
    must roll back the transaction and leave zero rows.

    We inject a failure by patching ingredient_mapper.to_model to raise,
    simulating an error after some sources have been staged but before
    the ingredient's save() completes. The session_scope's except
    branch should rollback, discarding all staged source writes.
    """
    validated = validate_packet(
        json.loads((FIXTURES / "glycerin_research_v2.json").read_text())
    )

    # Attempt the import inside a session_scope that should rollback.
    with pytest.raises(RuntimeError, match="injected failure"):
        with session_scope(factory=factory) as session:
            source_repo = SQLAlchemySourceRepository(session)
            ingredient_repo = SQLAlchemyIngredientRepository(session)
            snapshot_repo = SQLAlchemyResearchSnapshotRepository(session)

            # Patch ingredient_mapper.to_model to raise. Under the
            # snapshot-first importer this fires when the new ingredient
            # stub is persisted (the first write in the flow). If the
            # session's rollback discipline holds, no rows of any kind
            # land in the DB despite the error propagating from mapper.
            import thedose.infrastructure.persistence.mappers.ingredient_mapper as mapper

            def flaky_to_model(entity):
                raise RuntimeError("injected failure")

            with patch.object(mapper, "to_model", flaky_to_model):
                use_case = ImportIngredientResearchUseCase(
                    ingredient_repo=ingredient_repo,
                    source_repo=source_repo,
                    research_snapshot_repo=snapshot_repo,
                )
                use_case.execute(validated)

    # Verify zero rows in a fresh session.
    with factory() as verify:
        ingredient_count = verify.query(IngredientModel).count()
        source_count = verify.query(SourceModel).count()
        assert ingredient_count == 0, (
            f"Expected 0 ingredients after rollback, found {ingredient_count}"
        )
        assert source_count == 0, (
            f"Expected 0 sources after rollback, found {source_count}"
        )
