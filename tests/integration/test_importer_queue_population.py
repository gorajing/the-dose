"""Integration tests for research queue population from the importer.

Tranche 2 item 3: verifies queue state changes when the importer
encounters rejected packets, partial-scope imports, or full success.

Queue writes are side effects of the importer's §8 algorithm:
- §8.3 fully-inadmissible → queue entry with failure_reason
- success with missing scopes → queue entry with missing_scopes
- full success → existing queue entry marked completed
- no-op short-circuit → queue untouched
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.application.import_ingredient_research import (
    ImportIngredientResearchUseCase,
)
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.research_queue import (
    ResearchQueueModel,
)
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.research_queue_repo import (
    SQLAlchemyResearchQueueRepository,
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
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def _build_use_case(session: Session) -> ImportIngredientResearchUseCase:
    return ImportIngredientResearchUseCase(
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        source_repo=SQLAlchemySourceRepository(session),
        research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        research_queue_repo=SQLAlchemyResearchQueueRepository(session),
    )


def _load(fixture_name: str) -> dict:
    return json.loads((FIXTURES / fixture_name).read_text())


def _queue_entry(session: Session, ingredient_id: str) -> ResearchQueueModel | None:
    return (
        session.query(ResearchQueueModel)
        .filter(ResearchQueueModel.ingredient_id == ingredient_id)
        .first()
    )


def _queue_count(session: Session) -> int:
    return session.query(ResearchQueueModel).count()


# --------------------------------------------------------------------------- #
# Rejected import → queue entry with failure_reason
# --------------------------------------------------------------------------- #
class TestQueuePopulationRejectedPath:
    def test_rejected_import_creates_queue_entry(
        self, session: Session
    ) -> None:
        use_case = _build_use_case(session)
        validated = validate_packet(
            _load("glycerin_research_v2_inadmissible.json")
        )
        report = use_case.execute(validated)
        session.commit()

        assert report.snapshot_status == "rejected"

        entry = _queue_entry(session, report.ingredient_id)
        assert entry is not None
        assert entry.status in ("pending", "blocked")
        assert entry.attempt_count == 1
        assert entry.failure_reason is not None
        assert entry.last_attempted_at is not None

    def test_rejected_import_sets_missing_scopes_to_declared(
        self, session: Session
    ) -> None:
        """All declared scopes are missing when every claim is rejected."""
        use_case = _build_use_case(session)
        validated = validate_packet(
            _load("glycerin_research_v2_inadmissible.json")
        )
        report = use_case.execute(validated)
        session.commit()

        entry = _queue_entry(session, report.ingredient_id)
        assert entry is not None
        declared = sorted(s.value for s in report.declared_coverage_scope)
        assert sorted(entry.missing_scopes) == declared

    def test_repeated_rejected_imports_increment_attempt_count(
        self, session: Session
    ) -> None:
        use_case = _build_use_case(session)
        raw = _load("glycerin_research_v2_inadmissible.json")

        # First attempt
        report1 = use_case.execute(validate_packet(raw))
        session.commit()

        # Modify fixture slightly so packet_hash differs (avoids no-op).
        raw2 = copy.deepcopy(raw)
        raw2["research_metadata"]["claude_run"]["session_id"] = "attempt-2"
        report2 = use_case.execute(validate_packet(raw2))
        session.commit()

        entry = _queue_entry(session, report1.ingredient_id)
        assert entry is not None
        assert entry.attempt_count == 2


# --------------------------------------------------------------------------- #
# Success with missing scopes → queue entry tracking what's still needed
# --------------------------------------------------------------------------- #
def _make_partial_admissible_raw() -> dict:
    """V2 packet with cosing admissible but cir inadmissible.

    Takes the full glycerin v2 fixture and downgrades the CIR entry's
    support metadata to general_knowledge/general_reference so the
    admissibility rules reject it. The cosing entry stays admissible.
    Result: accepted_coverage_scope = ["cosing", "pubmed"] but
    declared includes "cir" → missing_scopes = ["cir"].
    """
    raw = json.loads(
        (FIXTURES / "glycerin_research_v2.json").read_text()
    )
    for entry in raw["regulatory_entries"]:
        if entry["jurisdiction"] == "cir":
            entry["support_origin"] = "general_knowledge"
            entry["support_specificity"] = "general_reference"
    return raw


class TestQueuePopulationMissingScopes:
    def test_partial_scope_import_creates_queue_entry(
        self, session: Session
    ) -> None:
        """Declared ["cosing", "cir", "pubmed"] but cir claim is inadmissible."""
        use_case = _build_use_case(session)
        raw = _make_partial_admissible_raw()
        validated = validate_packet(raw)

        report = use_case.execute(validated)
        session.commit()

        assert report.snapshot_status == "active"
        assert report.rejected_claims_count == 1
        entry = _queue_entry(session, report.ingredient_id)
        assert entry is not None
        assert entry.status == "pending"
        assert "cir" in entry.missing_scopes
        assert "cosing" not in entry.missing_scopes


# --------------------------------------------------------------------------- #
# Full success → existing queue entry marked completed
# --------------------------------------------------------------------------- #
class TestQueuePopulationFullSuccess:
    def test_full_scope_import_completes_existing_queue_entry(
        self, session: Session
    ) -> None:
        """A prior queue entry is marked completed when all scopes are covered."""
        use_case = _build_use_case(session)

        # First: partial-admissible import creates a queue entry (cir rejected).
        raw_partial = _make_partial_admissible_raw()
        report_partial = use_case.execute(validate_packet(raw_partial))
        session.commit()

        entry = _queue_entry(session, report_partial.ingredient_id)
        assert entry is not None
        assert entry.status == "pending"

        # Second: full-coverage import (all claims admissible) → completed.
        report_full = use_case.execute(
            validate_packet(_load("glycerin_research_v2.json"))
        )
        session.commit()

        entry = _queue_entry(session, report_full.ingredient_id)
        assert entry is not None
        assert entry.status == "completed"
        assert entry.missing_scopes == []


# --------------------------------------------------------------------------- #
# No-op short-circuit → queue untouched
# --------------------------------------------------------------------------- #
class TestQueuePopulationNoOp:
    def test_no_op_short_circuit_does_not_touch_queue(
        self, session: Session
    ) -> None:
        use_case = _build_use_case(session)
        validated = validate_packet(_load("glycerin_research_v2.json"))

        # First import → active snapshot, queue completed (all scopes covered).
        use_case.execute(validated)
        session.commit()

        queue_count_before = _queue_count(session)

        # Second import → no-op.
        report = use_case.execute(validated)
        session.commit()

        assert report.no_op is True
        assert _queue_count(session) == queue_count_before
