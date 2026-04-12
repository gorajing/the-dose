"""OverrideClaimUseCase -- apply a human override to a snapshot claim.

One explicit write path for overrides. The override changes a claim's
admissibility on its snapshot row, then manages the full lifecycle
consequences: snapshot status transitions, accepted-truth re-promotion,
and research queue updates.

Lifecycle semantics:
- Override admits claim on rejected snapshot → snapshot becomes active
  (any prior active snapshot is superseded), accepted truth promoted,
  queue updated.
- Override rejects last claim on active snapshot → snapshot becomes
  rejected, accepted truth cleared, queue updated.
- Override on active snapshot with remaining claims → accepted truth
  re-promoted, queue updated.
- Override on superseded snapshot → claim row updated for audit only,
  no accepted-truth or status change.

Per spec §5.4: ``migration_backfill`` and ``test_fixture`` are reserved
and must be rejected during normal runtime imports/overrides.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from thedose.application.admissibility import (
    evaluate_claim,
    promote_accepted_state,
)
from thedose.application.ports.repositories import (
    IngredientRepository,
    ResearchQueueRepository,
    ResearchSnapshotRepository,
)
from thedose.domain.ingredients.entities import (
    Byproduct,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
)
from thedose.domain.ingredients.value_objects import (
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.value_objects import ProductType
from thedose.domain.research.admissibility import HumanOverride
from thedose.domain.research.entities import ResearchQueueEntry


# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #
RESERVED_REASON_CODES = frozenset({"migration_backfill", "test_fixture"})

VALID_REASON_CODES = frozenset({
    "source_unreachable_but_independently_verified",
    "conflicting_authoritative_sources",
    "domain_expert_judgment",
})


# --------------------------------------------------------------------------- #
# Result
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class OverrideResult:
    claim_id: str
    claim_type: str
    ingredient_id: str
    snapshot_id: str
    was_admissible: bool
    now_admissible: bool
    reason_code: str
    approved_by: str
    repromoted: bool
    snapshot_status_changed: str | None  # e.g. "rejected -> active"


# --------------------------------------------------------------------------- #
# Errors
# --------------------------------------------------------------------------- #
class ClaimNotFoundError(Exception):
    pass


class ReservedReasonCodeError(Exception):
    pass


class InvalidReasonCodeError(Exception):
    pass


# --------------------------------------------------------------------------- #
# Use case
# --------------------------------------------------------------------------- #
class OverrideClaimUseCase:
    """Apply a human override to a snapshot claim and manage consequences."""

    def __init__(
        self,
        research_snapshot_repo: ResearchSnapshotRepository,
        ingredient_repo: IngredientRepository,
        research_queue_repo: ResearchQueueRepository | None = None,
    ) -> None:
        self._snapshot_repo = research_snapshot_repo
        self._ingredient_repo = ingredient_repo
        self._queue_repo = research_queue_repo

    def execute(
        self,
        claim_id: str,
        *,
        admit: bool,
        reason_code: str,
        approved_by: str,
        reason_notes: str | None = None,
    ) -> OverrideResult:
        now = datetime.now(UTC)

        # --- Validate reason code ---
        if reason_code in RESERVED_REASON_CODES:
            raise ReservedReasonCodeError(
                f"Reason code '{reason_code}' is reserved and cannot be "
                f"used at runtime."
            )
        if reason_code not in VALID_REASON_CODES:
            raise InvalidReasonCodeError(
                f"Unknown reason code '{reason_code}'. "
                f"Valid codes: {', '.join(sorted(VALID_REASON_CODES))}"
            )

        # --- Find the claim ---
        found = self._snapshot_repo.find_claim_by_id(claim_id)
        if found is None:
            raise ClaimNotFoundError(
                f"No snapshot claim found with id '{claim_id}'."
            )
        claim_type, snapshot_id, claim_fields = found
        ingredient_id = claim_fields["ingredient_id"]
        was_admissible = claim_fields["admissible_for_scoring"]

        # --- Re-evaluate with override ---
        override = HumanOverride(
            admitted=admit,
            reason_code=reason_code,
            reason_notes=reason_notes,
            approved_by=approved_by,
            approved_at=now,
        )
        result = evaluate_claim(
            claim_fields["support_origin"],
            claim_fields["support_specificity"],
            human_override=override,
        )

        # --- Write override fields onto the claim row ---
        self._snapshot_repo.apply_override(
            claim_id=claim_id,
            claim_type=claim_type,
            override_fields={
                "human_override_admitted": admit,
                "human_override_reason_code": reason_code,
                "human_override_reason_notes": reason_notes,
                "human_override_approved_by": approved_by,
                "human_override_approved_at": now,
                "admissible_for_scoring": result.admissible_for_scoring,
                "rejection_reason": result.rejection_reason,
            },
        )

        # --- Manage lifecycle consequences ---
        snapshot = self._snapshot_repo.get_by_id(snapshot_id)
        status_changed = None
        repromoted = False

        if snapshot is not None and snapshot.status != "superseded":
            admissible_count = self._count_admissible(snapshot)

            if snapshot.status == "rejected" and admissible_count > 0:
                # Override rescued a rejected snapshot → activate it.
                # Supersede any existing active snapshot first.
                active = self._snapshot_repo.find_active_by_ingredient(
                    ingredient_id
                )
                if active is not None:
                    self._snapshot_repo.mark_superseded(active.id)
                # Activate and re-read so re-promotion sees the new status.
                self._snapshot_repo.apply_override(
                    claim_id=claim_id,
                    claim_type=claim_type,
                    override_fields={},  # no-op; we just need the flush
                )
                # Set status directly via the repo's internal model access.
                self._set_snapshot_status(snapshot_id, "active")
                status_changed = "rejected -> active"
                repromoted = self._repromote(snapshot_id, ingredient_id, now)

            elif snapshot.status == "active" and admissible_count == 0:
                # Override rejected the last claim → snapshot becomes rejected.
                self._set_snapshot_status(snapshot_id, "rejected")
                status_changed = "active -> rejected"
                # Clear accepted truth: promote with empty lists.
                ingredient = self._ingredient_repo.get_by_id(ingredient_id)
                if ingredient is not None:
                    promote_accepted_state(
                        ingredient_repo=self._ingredient_repo,
                        ingredient=ingredient,
                        research_snapshot_id=snapshot_id,
                        accepted_coverage_scope=[],
                        accepted_regulatory_entries=[],
                        accepted_safety_thresholds=[],
                        accepted_byproducts=[],
                    )
                repromoted = True

            elif snapshot.status == "active":
                # Active with remaining claims → re-promote.
                repromoted = self._repromote(snapshot_id, ingredient_id, now)

            # --- Update research queue ---
            if repromoted:
                self._update_queue(snapshot_id, ingredient_id, now)

        return OverrideResult(
            claim_id=claim_id,
            claim_type=claim_type,
            ingredient_id=ingredient_id,
            snapshot_id=snapshot_id,
            was_admissible=was_admissible,
            now_admissible=result.admissible_for_scoring,
            reason_code=reason_code,
            approved_by=approved_by,
            repromoted=repromoted,
            snapshot_status_changed=status_changed,
        )

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _count_admissible(self, snapshot) -> int:
        count = sum(
            1 for r in snapshot.snapshot_regulatory_entries
            if r.admissible_for_scoring
        )
        count += sum(
            1 for t in snapshot.snapshot_safety_thresholds
            if t.admissible_for_scoring
        )
        count += sum(
            1 for b in snapshot.snapshot_byproducts
            if b.admissible_for_scoring
        )
        return count

    def _set_snapshot_status(self, snapshot_id: str, status: str) -> None:
        """Change snapshot status via the port's set_status method."""
        self._snapshot_repo.set_status(snapshot_id, status)

    def _repromote(
        self, snapshot_id: str, ingredient_id: str, now: datetime
    ) -> bool:
        """Re-derive accepted truth from the snapshot's admissible claims."""
        snapshot = self._snapshot_repo.get_by_id(snapshot_id)
        if snapshot is None:
            return False

        ingredient = self._ingredient_repo.get_by_id(ingredient_id)
        if ingredient is None:
            return False

        admissible_reg = [
            r for r in snapshot.snapshot_regulatory_entries
            if r.admissible_for_scoring
        ]
        admissible_thresh = [
            t for t in snapshot.snapshot_safety_thresholds
            if t.admissible_for_scoring
        ]
        admissible_byp = [
            b for b in snapshot.snapshot_byproducts
            if b.admissible_for_scoring
        ]

        accepted_reg = [
            RegulatoryEntry(
                ingredient_id=ingredient_id,
                jurisdiction=Jurisdiction(r.jurisdiction),
                status=RegulatoryStatus(r.status),
                max_concentration=r.max_concentration,
                conditions=r.restriction_text,
                assessment_date=r.assessment_date,
                source_id=r.source_id,
            )
            for r in admissible_reg
        ]
        accepted_thresh = [
            SafetyThreshold(
                ingredient_id=ingredient_id,
                product_type=ProductType(t.product_type),
                safe_concentration=t.safe_concentration,
                threshold_source=t.threshold_source,
                threshold_date=t.threshold_date,
                source_id=t.source_id,
            )
            for t in admissible_thresh
        ]
        accepted_byp = [
            Byproduct(
                ingredient_id=ingredient_id,
                byproduct_name=b.byproduct_name,
                byproduct_cas=b.byproduct_cas,
                formation_process=b.formation_process,
                typical_contamination_level=b.typical_contamination_level,
                safety_threshold=b.safety_threshold,
                detectable_on_label=b.detectable_on_label,
                source_id=b.source_id,
            )
            for b in admissible_byp
        ]

        accepted_jurisdictions = {r.jurisdiction for r in admissible_reg}
        declared_scope = snapshot.declared_coverage_scope
        accepted_scope = [
            ResearchScope(s) for s in declared_scope
            if s in accepted_jurisdictions or s == "pubmed"
        ]
        if not accepted_scope and (admissible_thresh or admissible_byp):
            accepted_scope = [ResearchScope(s) for s in declared_scope]

        promote_accepted_state(
            ingredient_repo=self._ingredient_repo,
            ingredient=ingredient,
            research_snapshot_id=snapshot_id,
            accepted_coverage_scope=accepted_scope,
            accepted_regulatory_entries=accepted_reg,
            accepted_safety_thresholds=accepted_thresh,
            accepted_byproducts=accepted_byp,
        )
        return True

    def _update_queue(
        self, snapshot_id: str, ingredient_id: str, now: datetime
    ) -> None:
        """Update research queue to reflect post-override accepted truth."""
        if self._queue_repo is None:
            return

        snapshot = self._snapshot_repo.get_by_id(snapshot_id)
        if snapshot is None:
            return

        # Recompute missing scopes from the ingredient's current state.
        ingredient = self._ingredient_repo.get_by_id(ingredient_id)
        if ingredient is None:
            return

        declared_set = set(snapshot.declared_coverage_scope)
        accepted_set = {s.value for s in ingredient.coverage_scope}
        missing = sorted(declared_set - accepted_set)

        existing = self._queue_repo.find_by_ingredient(ingredient_id)

        if not missing and not ingredient.coverage_scope:
            # Fully rejected — no accepted truth at all.
            if existing is not None:
                existing.status = "pending"
                existing.missing_scopes = sorted(declared_set)
                existing.last_attempted_at = now
                self._queue_repo.save(existing)
            else:
                entry = ResearchQueueEntry(
                    id=str(uuid.uuid4()),
                    ingredient_id=ingredient_id,
                    required_scopes=sorted(declared_set),
                    missing_scopes=sorted(declared_set),
                    priority=0,
                    status="pending",
                    blocked_on=None,
                    suggested_retrieval_method=None,
                    failure_reason=None,
                    attempt_count=0,
                    last_attempted_at=now,
                    product_frequency_score=0,
                    upstream_version_at_research_time=None,
                )
                self._queue_repo.save(entry)
        elif missing:
            if existing is not None:
                existing.missing_scopes = missing
                if existing.status == "completed":
                    existing.status = "pending"
                self._queue_repo.save(existing)
            else:
                entry = ResearchQueueEntry(
                    id=str(uuid.uuid4()),
                    ingredient_id=ingredient_id,
                    required_scopes=sorted(declared_set),
                    missing_scopes=missing,
                    priority=0,
                    status="pending",
                    blocked_on=None,
                    suggested_retrieval_method=None,
                    failure_reason=None,
                    attempt_count=0,
                    last_attempted_at=now,
                    product_frequency_score=0,
                    upstream_version_at_research_time=None,
                )
                self._queue_repo.save(entry)
        else:
            # All scopes covered → complete the queue entry.
            if existing is not None and existing.status != "completed":
                existing.status = "completed"
                existing.missing_scopes = []
                self._queue_repo.save(existing)
