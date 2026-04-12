"""Integration tests for the runtime human override (Tranche 2 item 5).

Covers the three lifecycle consequences identified in review:
1. Override admits claim on rejected snapshot → snapshot activated,
   accepted truth promoted, queue updated.
2. Override rejects last claim on active snapshot → snapshot rejected,
   accepted truth cleared, queue updated.
3. Override on active snapshot with remaining claims → accepted truth
   re-promoted, queue updated.

Plus validation: reserved codes rejected, unknown codes rejected,
nonexistent claim errors, audit fields stamped.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.application.import_ingredient_research import (
    ImportIngredientResearchUseCase,
)
from thedose.application.override_claim import (
    ClaimNotFoundError,
    InvalidReasonCodeError,
    OverrideClaimUseCase,
    ReservedReasonCodeError,
)
from thedose.domain.ingredients.value_objects import INCIName
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.research_snapshot import (
    ResearchSnapshotModel,
    SnapshotRegulatoryEntryModel,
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


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def _import_admissible(session: Session) -> str:
    uc = ImportIngredientResearchUseCase(
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        source_repo=SQLAlchemySourceRepository(session),
        research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        research_queue_repo=SQLAlchemyResearchQueueRepository(session),
    )
    report = uc.execute(validate_packet(_load("glycerin_research_v2.json")))
    session.flush()
    return report.ingredient_id


def _import_inadmissible(session: Session) -> str:
    uc = ImportIngredientResearchUseCase(
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        source_repo=SQLAlchemySourceRepository(session),
        research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        research_queue_repo=SQLAlchemyResearchQueueRepository(session),
    )
    report = uc.execute(validate_packet(_load("glycerin_research_v2_inadmissible.json")))
    session.flush()
    return report.ingredient_id


def _build_override_uc(session: Session) -> OverrideClaimUseCase:
    return OverrideClaimUseCase(
        research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        research_queue_repo=SQLAlchemyResearchQueueRepository(session),
    )


def _get_rejected_claim_id(session: Session) -> str:
    claim = (
        session.query(SnapshotRegulatoryEntryModel)
        .filter(SnapshotRegulatoryEntryModel.admissible_for_scoring.is_(False))
        .first()
    )
    assert claim is not None, "Expected a rejected claim in the DB"
    return claim.id


def _get_admitted_claim_id(session: Session) -> str:
    claim = (
        session.query(SnapshotRegulatoryEntryModel)
        .filter(SnapshotRegulatoryEntryModel.admissible_for_scoring.is_(True))
        .first()
    )
    assert claim is not None, "Expected an admitted claim in the DB"
    return claim.id


def _get_all_admitted_claim_ids(session: Session) -> list[str]:
    claims = (
        session.query(SnapshotRegulatoryEntryModel)
        .filter(SnapshotRegulatoryEntryModel.admissible_for_scoring.is_(True))
        .all()
    )
    return [c.id for c in claims]


# --------------------------------------------------------------------------- #
# 1. Override admits claim on rejected snapshot → snapshot activated
# --------------------------------------------------------------------------- #
class TestOverrideRescuesRejectedSnapshot:
    def test_override_activates_rejected_snapshot(self, session: Session) -> None:
        _import_inadmissible(session)
        claim_id = _get_rejected_claim_id(session)

        # Snapshot starts as rejected.
        claim = session.get(SnapshotRegulatoryEntryModel, claim_id)
        snap = session.get(ResearchSnapshotModel, claim.snapshot_id)
        assert snap.status == "rejected"

        uc = _build_override_uc(session)
        result = uc.execute(
            claim_id,
            admit=True,
            reason_code="domain_expert_judgment",
            approved_by="jin",
        )
        session.flush()

        assert result.now_admissible is True
        assert result.snapshot_status_changed == "rejected -> active"
        assert result.repromoted is True

        # Snapshot is now active.
        session.expire_all()
        snap = session.get(ResearchSnapshotModel, claim.snapshot_id)
        assert snap.status == "active"

    def test_override_admit_populates_accepted_truth(self, session: Session) -> None:
        _import_inadmissible(session)
        claim_id = _get_rejected_claim_id(session)

        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert ingredient is not None
        assert len(ingredient.regulatory_entries) == 0

        uc = _build_override_uc(session)
        uc.execute(
            claim_id,
            admit=True,
            reason_code="domain_expert_judgment",
            approved_by="jin",
        )
        session.flush()

        session.expire_all()
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert ingredient is not None
        assert len(ingredient.regulatory_entries) == 1


# --------------------------------------------------------------------------- #
# 2. Override rejects last claim on active snapshot → snapshot rejected
# --------------------------------------------------------------------------- #
class TestOverrideRejectsLastClaim:
    def test_override_rejects_all_claims_transitions_to_rejected(
        self, session: Session
    ) -> None:
        _import_admissible(session)
        claim_ids = _get_all_admitted_claim_ids(session)
        assert len(claim_ids) == 2  # cosing + cir

        uc = _build_override_uc(session)

        # Reject first claim — snapshot still active (one remains).
        result1 = uc.execute(
            claim_ids[0],
            admit=False,
            reason_code="conflicting_authoritative_sources",
            approved_by="jin",
        )
        session.flush()
        assert result1.snapshot_status_changed is None  # still active

        # Reject second claim — snapshot becomes rejected.
        result2 = uc.execute(
            claim_ids[1],
            admit=False,
            reason_code="conflicting_authoritative_sources",
            approved_by="jin",
        )
        session.flush()
        assert result2.snapshot_status_changed == "active -> rejected"

    def test_override_reject_all_clears_accepted_truth(
        self, session: Session
    ) -> None:
        _import_admissible(session)
        claim_ids = _get_all_admitted_claim_ids(session)
        uc = _build_override_uc(session)

        for cid in claim_ids:
            uc.execute(
                cid,
                admit=False,
                reason_code="conflicting_authoritative_sources",
                approved_by="jin",
            )
        session.flush()

        session.expire_all()
        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert ingredient is not None
        assert len(ingredient.regulatory_entries) == 0
        assert ingredient.coverage_scope == []


# --------------------------------------------------------------------------- #
# 3. Override on active snapshot with remaining claims → re-promotion
# --------------------------------------------------------------------------- #
class TestOverrideRejectsOneClaim:
    def test_override_reject_one_repromotes_remaining(
        self, session: Session
    ) -> None:
        _import_admissible(session)

        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert len(ingredient.regulatory_entries) == 2

        claim_id = _get_admitted_claim_id(session)
        uc = _build_override_uc(session)
        result = uc.execute(
            claim_id,
            admit=False,
            reason_code="conflicting_authoritative_sources",
            approved_by="jin",
        )
        session.flush()

        assert result.repromoted is True
        assert result.snapshot_status_changed is None  # still active

        session.expire_all()
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert len(ingredient.regulatory_entries) == 1


# --------------------------------------------------------------------------- #
# Audit trail
# --------------------------------------------------------------------------- #
class TestOverrideAudit:
    def test_override_stamps_audit_fields(self, session: Session) -> None:
        _import_inadmissible(session)
        claim_id = _get_rejected_claim_id(session)

        uc = _build_override_uc(session)
        uc.execute(
            claim_id,
            admit=True,
            reason_code="domain_expert_judgment",
            approved_by="jin",
            reason_notes="Verified via expert consultation",
        )
        session.flush()

        claim = session.get(SnapshotRegulatoryEntryModel, claim_id)
        assert claim.human_override_admitted is True
        assert claim.human_override_reason_code == "domain_expert_judgment"
        assert claim.human_override_approved_by == "jin"
        assert claim.human_override_approved_at is not None
        assert claim.human_override_reason_notes == "Verified via expert consultation"


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #
class TestOverrideValidation:
    def test_reserved_reason_code_rejected(self, session: Session) -> None:
        _import_admissible(session)
        claim_id = _get_admitted_claim_id(session)
        uc = _build_override_uc(session)

        with pytest.raises(ReservedReasonCodeError, match="migration_backfill"):
            uc.execute(
                claim_id, admit=True,
                reason_code="migration_backfill", approved_by="jin",
            )

    def test_unknown_reason_code_rejected(self, session: Session) -> None:
        _import_admissible(session)
        claim_id = _get_admitted_claim_id(session)
        uc = _build_override_uc(session)

        with pytest.raises(InvalidReasonCodeError, match="made_up_code"):
            uc.execute(
                claim_id, admit=True,
                reason_code="made_up_code", approved_by="jin",
            )

    def test_nonexistent_claim_errors(self, session: Session) -> None:
        uc = _build_override_uc(session)
        with pytest.raises(ClaimNotFoundError, match="nonexistent-id"):
            uc.execute(
                "nonexistent-id", admit=True,
                reason_code="domain_expert_judgment", approved_by="jin",
            )
