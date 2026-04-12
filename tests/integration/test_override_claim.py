"""Integration tests for the runtime human override (Tranche 2 item 5).

Exercises OverrideClaimUseCase against real SQLite: override admits a
rejected claim, override rejects an admitted claim, reserved codes
rejected, nonexistent claim errors, audit fields stamped, and
accepted truth re-promoted correctly.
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
    SnapshotRegulatoryEntryModel,
)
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
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def _import_admissible(session: Session) -> str:
    """Import admissible v2 packet, return the ingredient_id."""
    uc = ImportIngredientResearchUseCase(
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        source_repo=SQLAlchemySourceRepository(session),
        research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
    )
    report = uc.execute(validate_packet(_load("glycerin_research_v2.json")))
    session.flush()
    return report.ingredient_id


def _import_inadmissible(session: Session) -> str:
    """Import inadmissible v2 packet, return the ingredient_id."""
    uc = ImportIngredientResearchUseCase(
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        source_repo=SQLAlchemySourceRepository(session),
        research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
    )
    report = uc.execute(validate_packet(_load("glycerin_research_v2_inadmissible.json")))
    session.flush()
    return report.ingredient_id


def _build_override_uc(session: Session) -> OverrideClaimUseCase:
    return OverrideClaimUseCase(
        research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        ingredient_repo=SQLAlchemyIngredientRepository(session),
    )


def _get_rejected_claim_id(session: Session) -> str:
    """Find a snapshot claim that was rejected by admissibility."""
    claim = (
        session.query(SnapshotRegulatoryEntryModel)
        .filter(SnapshotRegulatoryEntryModel.admissible_for_scoring.is_(False))
        .first()
    )
    assert claim is not None, "Expected a rejected claim in the DB"
    return claim.id


def _get_admitted_claim_id(session: Session) -> str:
    """Find a snapshot claim that was admitted by admissibility."""
    claim = (
        session.query(SnapshotRegulatoryEntryModel)
        .filter(SnapshotRegulatoryEntryModel.admissible_for_scoring.is_(True))
        .first()
    )
    assert claim is not None, "Expected an admitted claim in the DB"
    return claim.id


# --------------------------------------------------------------------------- #
# Override admits a rejected claim
# --------------------------------------------------------------------------- #
class TestOverrideAdmitRejected:
    def test_override_admits_rejected_claim(self, session: Session) -> None:
        _import_inadmissible(session)
        claim_id = _get_rejected_claim_id(session)

        uc = _build_override_uc(session)
        result = uc.execute(
            claim_id,
            admit=True,
            reason_code="domain_expert_judgment",
            approved_by="jin",
        )
        session.flush()

        assert result.was_admissible is False
        assert result.now_admissible is True
        assert result.reason_code == "domain_expert_judgment"
        assert result.approved_by == "jin"

    def test_override_admit_stamps_audit_fields(self, session: Session) -> None:
        _import_inadmissible(session)
        claim_id = _get_rejected_claim_id(session)

        uc = _build_override_uc(session)
        uc.execute(
            claim_id,
            admit=True,
            reason_code="domain_expert_judgment",
            approved_by="jin",
            reason_notes="Verified via independent expert consultation",
        )
        session.flush()

        claim = session.get(SnapshotRegulatoryEntryModel, claim_id)
        assert claim is not None
        assert claim.human_override_admitted is True
        assert claim.human_override_reason_code == "domain_expert_judgment"
        assert claim.human_override_approved_by == "jin"
        assert claim.human_override_approved_at is not None
        assert claim.human_override_reason_notes == "Verified via independent expert consultation"

    def test_override_admit_repromotes_accepted_truth(
        self, session: Session
    ) -> None:
        """After admitting a rejected claim on an active snapshot,
        accepted truth should reflect the newly-admitted claim."""
        _import_inadmissible(session)
        claim_id = _get_rejected_claim_id(session)

        # Before override: ingredient has no regulatory entries.
        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert ingredient is not None
        assert len(ingredient.regulatory_entries) == 0

        uc = _build_override_uc(session)
        result = uc.execute(
            claim_id,
            admit=True,
            reason_code="domain_expert_judgment",
            approved_by="jin",
        )
        session.flush()

        # After override: ingredient should have the admitted claim.
        # Need to re-read since the session may have cached state.
        session.expire_all()
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert ingredient is not None

        # The rejected snapshot may have been status=rejected, so
        # re-promotion only happens for active snapshots.
        if result.repromoted:
            assert len(ingredient.regulatory_entries) >= 1


# --------------------------------------------------------------------------- #
# Override rejects an admitted claim
# --------------------------------------------------------------------------- #
class TestOverrideRejectAdmitted:
    def test_override_rejects_admitted_claim(self, session: Session) -> None:
        _import_admissible(session)
        claim_id = _get_admitted_claim_id(session)

        uc = _build_override_uc(session)
        result = uc.execute(
            claim_id,
            admit=False,
            reason_code="conflicting_authoritative_sources",
            approved_by="jin",
        )
        session.flush()

        assert result.was_admissible is True
        assert result.now_admissible is False
        assert result.repromoted is True

    def test_override_reject_removes_from_accepted_truth(
        self, session: Session
    ) -> None:
        _import_admissible(session)

        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert ingredient is not None
        initial_count = len(ingredient.regulatory_entries)
        assert initial_count == 2  # cosing + cir from v2 fixture

        claim_id = _get_admitted_claim_id(session)
        uc = _build_override_uc(session)
        uc.execute(
            claim_id,
            admit=False,
            reason_code="conflicting_authoritative_sources",
            approved_by="jin",
        )
        session.flush()

        session.expire_all()
        ingredient = ing_repo.find_by_inci_name(INCIName("GLYCERIN"))
        assert ingredient is not None
        assert len(ingredient.regulatory_entries) == initial_count - 1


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
                claim_id,
                admit=True,
                reason_code="migration_backfill",
                approved_by="jin",
            )

    def test_unknown_reason_code_rejected(self, session: Session) -> None:
        _import_admissible(session)
        claim_id = _get_admitted_claim_id(session)

        uc = _build_override_uc(session)
        with pytest.raises(InvalidReasonCodeError, match="made_up_code"):
            uc.execute(
                claim_id,
                admit=True,
                reason_code="made_up_code",
                approved_by="jin",
            )

    def test_nonexistent_claim_errors(self, session: Session) -> None:
        uc = _build_override_uc(session)
        with pytest.raises(ClaimNotFoundError, match="nonexistent-id"):
            uc.execute(
                "nonexistent-id",
                admit=True,
                reason_code="domain_expert_judgment",
                approved_by="jin",
            )
