"""Projection invariant verification (Tranche 2 item 7).

Compares stored accepted truth against re-projected truth from the
active snapshot. Catches drift between the ledger and the projection
over time — e.g., if accepted truth was mutated outside the
promote_accepted_state path.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from thedose.application.admissibility import project_accepted_from_snapshot
from thedose.application.ports.repositories import (
    IngredientRepository,
    ResearchSnapshotRepository,
)
from thedose.domain.ingredients.entities import Ingredient


# --------------------------------------------------------------------------- #
# Result types
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class DriftDetail:
    """A specific difference between stored and projected truth."""

    field: str
    stored: str
    projected: str


@dataclass
class IngredientVerification:
    """Verification result for a single ingredient."""

    ingredient_id: str
    has_active_snapshot: bool
    consistent: bool
    drifts: list[DriftDetail] = field(default_factory=list)


@dataclass
class VerificationReport:
    """Aggregated verification report across ingredients."""

    total_checked: int
    consistent_count: int
    drifted_count: int
    skipped_count: int  # no active snapshot
    results: list[IngredientVerification]

    @property
    def all_consistent(self) -> bool:
        return self.drifted_count == 0


# --------------------------------------------------------------------------- #
# Core verification
# --------------------------------------------------------------------------- #
def verify_ingredient_projection(
    ingredient: Ingredient,
    snapshot_repo: ResearchSnapshotRepository,
) -> IngredientVerification:
    """Compare stored accepted truth against re-projected truth."""
    snapshot = snapshot_repo.find_active_by_ingredient(ingredient.id)
    if snapshot is None:
        return IngredientVerification(
            ingredient_id=ingredient.id,
            has_active_snapshot=False,
            consistent=True,
        )

    projection = project_accepted_from_snapshot(snapshot, ingredient.id)
    drifts: list[DriftDetail] = []

    # Compare coverage scope.
    stored_scope = sorted(s.value for s in ingredient.coverage_scope)
    projected_scope = sorted(s.value for s in projection.coverage_scope)
    if stored_scope != projected_scope:
        drifts.append(DriftDetail(
            field="coverage_scope",
            stored=str(stored_scope),
            projected=str(projected_scope),
        ))

    # Compare regulatory entries — full tuple, not just key fields.
    stored_reg = sorted(
        (
            e.jurisdiction.value, e.status.value, e.max_concentration,
            e.conditions, str(e.assessment_date), e.source_id,
        )
        for e in ingredient.regulatory_entries
    )
    projected_reg = sorted(
        (
            e.jurisdiction.value, e.status.value, e.max_concentration,
            e.conditions, str(e.assessment_date), e.source_id,
        )
        for e in projection.regulatory_entries
    )
    if stored_reg != projected_reg:
        drifts.append(DriftDetail(
            field="regulatory_entries",
            stored=str(stored_reg),
            projected=str(projected_reg),
        ))

    # Compare safety thresholds — full tuple.
    stored_thresh = sorted(
        (
            t.product_type.value, t.safe_concentration,
            t.threshold_source, str(t.threshold_date), t.source_id,
        )
        for t in ingredient.safety_thresholds
    )
    projected_thresh = sorted(
        (
            t.product_type.value, t.safe_concentration,
            t.threshold_source, str(t.threshold_date), t.source_id,
        )
        for t in projection.safety_thresholds
    )
    if stored_thresh != projected_thresh:
        drifts.append(DriftDetail(
            field="safety_thresholds",
            stored=str(stored_thresh),
            projected=str(projected_thresh),
        ))

    # Compare byproducts — full tuple.
    stored_byp = sorted(
        (
            b.byproduct_name, b.byproduct_cas, b.formation_process,
            b.typical_contamination_level, b.safety_threshold,
            b.detectable_on_label, b.source_id,
        )
        for b in ingredient.byproducts
    )
    projected_byp = sorted(
        (
            b.byproduct_name, b.byproduct_cas, b.formation_process,
            b.typical_contamination_level, b.safety_threshold,
            b.detectable_on_label, b.source_id,
        )
        for b in projection.byproducts
    )
    if stored_byp != projected_byp:
        drifts.append(DriftDetail(
            field="byproducts",
            stored=str(stored_byp),
            projected=str(projected_byp),
        ))

    return IngredientVerification(
        ingredient_id=ingredient.id,
        has_active_snapshot=True,
        consistent=len(drifts) == 0,
        drifts=drifts,
    )
