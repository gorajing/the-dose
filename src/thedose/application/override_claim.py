"""OverrideClaimUseCase -- apply a human override to a snapshot claim.

One explicit write path for overrides. The override changes a claim's
admissibility on its snapshot row, then re-promotes accepted truth from
the active snapshot. The override is auditable (reason_code, approved_by,
approved_at) and the spec's reserved reason codes are rejected at runtime.

Per spec §5.4: ``migration_backfill`` and ``test_fixture`` are reserved
and must be rejected during normal runtime imports/overrides.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from thedose.application.admissibility import (
    evaluate_claim,
    promote_accepted_state,
)
from thedose.application.ports.repositories import (
    IngredientRepository,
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
    """Apply a human override to a snapshot claim and re-promote."""

    def __init__(
        self,
        research_snapshot_repo: ResearchSnapshotRepository,
        ingredient_repo: IngredientRepository,
    ) -> None:
        self._snapshot_repo = research_snapshot_repo
        self._ingredient_repo = ingredient_repo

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

        # --- Re-promote from the active snapshot ---
        # The override might have changed which claims are admissible,
        # so we re-derive accepted truth from the snapshot.
        repromoted = self._repromote_from_snapshot(
            snapshot_id, ingredient_id
        )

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
        )

    def _repromote_from_snapshot(
        self, snapshot_id: str, ingredient_id: str
    ) -> bool:
        """Re-derive accepted truth from the snapshot's admissible claims.

        Only re-promotes if the snapshot is active. Rejected or
        superseded snapshots don't own the ingredient's accepted truth.
        """
        snapshot = self._snapshot_repo.get_by_id(snapshot_id)
        if snapshot is None or snapshot.status != "active":
            return False

        ingredient = self._ingredient_repo.get_by_id(ingredient_id)
        if ingredient is None:
            return False

        # Filter to admissible claims (the override may have changed one).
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

        # Build accepted-truth entities from admissible snapshot claims.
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

        # Derive accepted coverage scope from admissible regulatory claims.
        accepted_jurisdictions = {r.jurisdiction for r in admissible_reg}
        declared_scope = snapshot.declared_coverage_scope
        accepted_scope = [
            ResearchScope(s) for s in declared_scope
            if s in accepted_jurisdictions or s == "pubmed"
        ]
        # Fallback: if non-regulatory claims are the only admissible
        # signals, accept all declared scopes (same policy as importer).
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
