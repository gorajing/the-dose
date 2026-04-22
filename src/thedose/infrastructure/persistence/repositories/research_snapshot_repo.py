"""SQLAlchemy implementation of ResearchSnapshotRepository.

Added in claim-admissibility tranche 1, PR 2. Provides the low-level
persistence primitives the PR 4 importer rewrite needs:

- ``save_snapshot`` -- write a new snapshot aggregate in one session
- ``get_by_id`` -- single-snapshot lookup
- ``find_active_by_ingredient`` -- supports readiness / latest-version queries
- ``find_active_by_hash`` -- supports the §8 step 3 idempotency short-circuit
- ``mark_superseded`` -- supports the §8 step 10 status lifecycle transition

No write path uses this repository yet. Exercised in isolation by
PR 2 unit/integration tests; wired into the importer in PR 4.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from thedose.application.ports.repositories import ResearchSnapshotRepository
from thedose.domain.research.entities import ResearchSnapshot
from thedose.infrastructure.persistence.mappers import research_snapshot_mapper
from thedose.infrastructure.persistence.models.research_snapshot import (
    ResearchSnapshotModel,
    SnapshotByproductModel,
    SnapshotRegulatoryEntryModel,
    SnapshotSafetyThresholdModel,
)


SNAPSHOT_STATUS_ACTIVE = "active"
SNAPSHOT_STATUS_SUPERSEDED = "superseded"


class SQLAlchemyResearchSnapshotRepository(ResearchSnapshotRepository):
    """Persists ResearchSnapshot aggregates via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def save_snapshot(self, snapshot: ResearchSnapshot) -> None:
        """Persist a new snapshot aggregate with its child claim rows.

        Uses ``session.add`` on the root; the mapper attaches all child
        collections via SQLAlchemy relationships, so a single flush
        writes the full aggregate. Snapshots are immutable, so this is
        insert-only -- callers should never pass an ID that already
        exists in the DB.
        """
        model = research_snapshot_mapper.to_model(snapshot)
        self._session.add(model)

    def get_by_id(self, snapshot_id: str) -> ResearchSnapshot | None:
        model = self._session.get(ResearchSnapshotModel, snapshot_id)
        if model is None:
            return None
        return research_snapshot_mapper.to_domain(model)

    def find_active_by_ingredient(
        self, ingredient_id: str
    ) -> ResearchSnapshot | None:
        """Return the one active snapshot for this ingredient, or None.

        Per spec §5.1.1, at most one snapshot per ingredient has
        ``status=active`` at a time, so ``one_or_none`` is the right
        cardinality assertion.
        """
        model = (
            self._session.query(ResearchSnapshotModel)
            .filter(
                ResearchSnapshotModel.ingredient_id == ingredient_id,
                ResearchSnapshotModel.status == SNAPSHOT_STATUS_ACTIVE,
            )
            .one_or_none()
        )
        if model is None:
            return None
        return research_snapshot_mapper.to_domain(model)

    def find_active_by_hash(
        self, ingredient_id: str, packet_hash: str
    ) -> ResearchSnapshot | None:
        """Return the active snapshot with this exact packet hash, or None.

        Supports the §8 step 3 idempotency short-circuit: if a
        re-import produces the same hash, the importer returns this
        snapshot and skips the rest of the algorithm.
        """
        model = (
            self._session.query(ResearchSnapshotModel)
            .filter(
                ResearchSnapshotModel.ingredient_id == ingredient_id,
                ResearchSnapshotModel.packet_hash == packet_hash,
                ResearchSnapshotModel.status == SNAPSHOT_STATUS_ACTIVE,
            )
            .first()
        )
        if model is None:
            return None
        return research_snapshot_mapper.to_domain(model)

    def mark_superseded(self, snapshot_id: str) -> None:
        """Transition a snapshot from ``active`` to ``superseded``.

        Per spec §5.1.1, ``superseded`` is a terminal state -- this
        method should only be called on currently-active snapshots.
        Violating that invariant is a caller-side bug; the method does
        not defensively check.
        """
        model = self._session.get(ResearchSnapshotModel, snapshot_id)
        if model is None:
            raise ValueError(
                f"mark_superseded: snapshot '{snapshot_id}' does not exist"
            )
        model.status = SNAPSHOT_STATUS_SUPERSEDED

    def set_status(self, snapshot_id: str, status: str) -> None:
        model = self._session.get(ResearchSnapshotModel, snapshot_id)
        if model is None:
            raise ValueError(
                f"set_status: snapshot '{snapshot_id}' does not exist"
            )
        model.status = status

    # ------------------------------------------------------------------ #
    # Claim-level operations (Tranche 2 item 5: runtime override)
    # ------------------------------------------------------------------ #
    _CLAIM_TABLE_MAP: dict[str, type] = {
        "regulatory": SnapshotRegulatoryEntryModel,
        "threshold": SnapshotSafetyThresholdModel,
        "byproduct": SnapshotByproductModel,
    }

    def find_claim_by_id(self, claim_id: str) -> tuple[str, str, dict] | None:
        for claim_type, model_cls in self._CLAIM_TABLE_MAP.items():
            row = self._session.get(model_cls, claim_id)
            if row is not None:
                return (
                    claim_type,
                    row.snapshot_id,
                    {
                        "ingredient_id": row.ingredient_id,
                        "support_origin": row.support_origin,
                        "support_specificity": row.support_specificity,
                        "admissible_for_scoring": row.admissible_for_scoring,
                        "rejection_reason": row.rejection_reason,
                        "human_override_admitted": row.human_override_admitted,
                        "human_override_reason_code": row.human_override_reason_code,
                    },
                )
        return None

    def apply_override(
        self,
        claim_id: str,
        claim_type: str,
        override_fields: dict,
    ) -> None:
        model_cls = self._CLAIM_TABLE_MAP[claim_type]
        row = self._session.get(model_cls, claim_id)
        if row is None:
            raise ValueError(
                f"apply_override: {claim_type} claim '{claim_id}' not found"
            )
        for field, value in override_fields.items():
            setattr(row, field, value)
