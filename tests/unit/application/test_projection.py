"""Unit tests for project_accepted_from_snapshot (Tranche 2 item 6).

Pure function tests — no database, no repos. Verifies the projection
logic that converts snapshot claims into accepted-truth entities
and computes coverage scope.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from thedose.application.admissibility import (
    AcceptedProjection,
    project_accepted_from_snapshot,
)
from thedose.domain.ingredients.value_objects import ResearchScope
from thedose.domain.research.entities import (
    ResearchSnapshot,
    SnapshotByproduct,
    SnapshotRegulatoryEntry,
    SnapshotSafetyThreshold,
)


def _make_snapshot(
    *,
    regulatory: list[SnapshotRegulatoryEntry] | None = None,
    thresholds: list[SnapshotSafetyThreshold] | None = None,
    byproducts: list[SnapshotByproduct] | None = None,
    declared_scope: list[str] | None = None,
) -> ResearchSnapshot:
    return ResearchSnapshot(
        id="snap-001",
        ingredient_id="ing-001",
        packet_schema_version="2.0",
        admissibility_rules_version="1.0",
        packet_hash="abc123",
        raw_packet_json={},
        declared_coverage_scope=declared_scope or ["cosing", "cir"],
        accepted_coverage_scope=[],
        last_researched_at=datetime.now(UTC),
        imported_at=datetime.now(UTC),
        claude_model="test",
        claude_session_id=None,
        prompt_version="test/1.0",
        status="active",
        snapshot_sources=[],
        snapshot_regulatory_entries=regulatory or [],
        snapshot_safety_thresholds=thresholds or [],
        snapshot_byproducts=byproducts or [],
    )


def _reg_entry(
    jurisdiction: str = "cosing",
    admissible: bool = True,
) -> SnapshotRegulatoryEntry:
    return SnapshotRegulatoryEntry(
        id="claim-001",
        snapshot_id="snap-001",
        ingredient_id="ing-001",
        jurisdiction=jurisdiction,
        status="approved",
        max_concentration=None,
        restriction_text=None,
        assessment_date=date(2024, 1, 1),
        source_id="src-001",
        support_origin="directly_stated",
        support_specificity="ingredient_specific",
        support_excerpt_json=None,
        admissible_for_scoring=admissible,
        rejection_reason=None if admissible else "test rejection",
        human_override_admitted=None,
        human_override_reason_code=None,
        human_override_reason_notes=None,
        human_override_approved_by=None,
        human_override_approved_at=None,
    )


def _threshold_entry(admissible: bool = True) -> SnapshotSafetyThreshold:
    return SnapshotSafetyThreshold(
        id="thresh-001",
        snapshot_id="snap-001",
        ingredient_id="ing-001",
        product_type="leave_on",
        safe_concentration=10.0,
        threshold_source="CIR",
        threshold_date=None,
        source_id="src-001",
        support_origin="directly_stated",
        support_specificity="ingredient_specific",
        support_excerpt_json=None,
        admissible_for_scoring=admissible,
        rejection_reason=None if admissible else "test rejection",
        human_override_admitted=None,
        human_override_reason_code=None,
        human_override_reason_notes=None,
        human_override_approved_by=None,
        human_override_approved_at=None,
    )


class TestProjectAcceptedFromSnapshot:
    def test_admissible_regulatory_entries_converted(self) -> None:
        snapshot = _make_snapshot(
            regulatory=[_reg_entry("cosing"), _reg_entry("cir")],
            declared_scope=["cosing", "cir"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")

        assert len(proj.regulatory_entries) == 2
        jurisdictions = {e.jurisdiction.value for e in proj.regulatory_entries}
        assert jurisdictions == {"cosing", "cir"}

    def test_inadmissible_claims_filtered_out(self) -> None:
        snapshot = _make_snapshot(
            regulatory=[
                _reg_entry("cosing", admissible=True),
                _reg_entry("cir", admissible=False),
            ],
            declared_scope=["cosing", "cir"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")

        assert len(proj.regulatory_entries) == 1
        assert proj.regulatory_entries[0].jurisdiction.value == "cosing"

    def test_accepted_scope_matches_admissible_jurisdictions(self) -> None:
        snapshot = _make_snapshot(
            regulatory=[_reg_entry("cosing")],
            declared_scope=["cosing", "cir"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")

        scope_values = {s.value for s in proj.coverage_scope}
        assert "cosing" in scope_values
        assert "cir" not in scope_values

    def test_pubmed_scope_accepted_unconditionally(self) -> None:
        snapshot = _make_snapshot(
            regulatory=[_reg_entry("cosing")],
            declared_scope=["cosing", "pubmed"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")

        scope_values = {s.value for s in proj.coverage_scope}
        assert "pubmed" in scope_values

    def test_fallback_when_only_non_regulatory_claims(self) -> None:
        """If no regulatory claims are admissible but thresholds are,
        all declared scopes are accepted as fallback."""
        snapshot = _make_snapshot(
            thresholds=[_threshold_entry(admissible=True)],
            declared_scope=["cosing", "cir"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")

        scope_values = {s.value for s in proj.coverage_scope}
        assert scope_values == {"cosing", "cir"}

    def test_empty_snapshot_produces_empty_projection(self) -> None:
        snapshot = _make_snapshot(declared_scope=["cosing", "cir"])
        proj = project_accepted_from_snapshot(snapshot, "ing-001")

        assert proj.regulatory_entries == []
        assert proj.safety_thresholds == []
        assert proj.byproducts == []
        assert proj.coverage_scope == []

    def test_restriction_text_maps_to_conditions(self) -> None:
        """restriction_text on snapshot → conditions on accepted truth."""
        entry = _reg_entry("cosing")
        entry.restriction_text = "Max 10% in leave-on"
        snapshot = _make_snapshot(
            regulatory=[entry], declared_scope=["cosing"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")

        assert proj.regulatory_entries[0].conditions == "Max 10% in leave-on"


# =========================================================================== #
# Multi-entry-per-jurisdiction aggregation (added 2026-04-23)
#
# Snapshot may contain multiple regulatory entries per (ingredient,
# jurisdiction) since the UNIQUE constraint was dropped (migration
# 6b89edce0875). The projection layer enforces ONE entry per
# (ingredient, jurisdiction), so _aggregate_regulatory_entries
# collapses multiples using the most-restrictive aggregation rule.
# =========================================================================== #
class TestMultiEntryAggregation:
    """Aggregation rules per docs/specs/2026-04-22-schema-fix-decision-doc.md."""

    def _reg(
        self,
        *,
        id_: str,
        jurisdiction: str = "cosing",
        status: str = "approved",
        max_concentration: float | None = None,
        restriction_text: str | None = None,
        admissible: bool = True,
    ) -> SnapshotRegulatoryEntry:
        e = _reg_entry(jurisdiction=jurisdiction, admissible=admissible)
        e.id = id_
        e.status = status
        e.max_concentration = max_concentration
        e.restriction_text = restriction_text
        return e

    def test_single_entry_passes_through_unchanged(self) -> None:
        """The 1-entry-per-jurisdiction case (most ingredients) is unchanged."""
        entry = self._reg(id_="r1", status="approved", max_concentration=10.0)
        snapshot = _make_snapshot(
            regulatory=[entry], declared_scope=["cosing"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")
        assert len(proj.regulatory_entries) == 1
        result = proj.regulatory_entries[0]
        assert result.status.value == "approved"
        assert result.max_concentration == 10.0

    def test_two_entries_same_jurisdiction_collapse_to_one(self) -> None:
        """Benzyl alcohol case: 2 cosing entries (preservative + allergen)."""
        e1 = self._reg(
            id_="r1", status="restricted", max_concentration=1.0,
            restriction_text="Annex V Entry 34: max 1.0% as preservative.",
        )
        e2 = self._reg(
            id_="r2", status="restricted", max_concentration=None,
            restriction_text="Annex III Entry 45: fragrance allergen disclosure required.",
        )
        snapshot = _make_snapshot(
            regulatory=[e1, e2], declared_scope=["cosing"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")
        assert len(proj.regulatory_entries) == 1
        result = proj.regulatory_entries[0]
        assert result.status.value == "restricted"
        assert result.max_concentration == 1.0  # min of {1.0, None}
        # Both restriction_text values join into conditions.
        assert "Annex V" in result.conditions
        assert "Annex III" in result.conditions

    def test_three_entries_min_cap_wins(self) -> None:
        """Benzoic acid case: 3 cosing entries (per-product-type caps)."""
        e1 = self._reg(
            id_="r1", status="restricted", max_concentration=2.5,
            restriction_text="Rinse-off cap.",
        )
        e2 = self._reg(
            id_="r2", status="restricted", max_concentration=1.7,
            restriction_text="Oral cap.",
        )
        e3 = self._reg(
            id_="r3", status="restricted", max_concentration=0.5,
            restriction_text="Leave-on cap.",
        )
        snapshot = _make_snapshot(
            regulatory=[e1, e2, e3], declared_scope=["cosing"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")
        assert len(proj.regulatory_entries) == 1
        result = proj.regulatory_entries[0]
        assert result.status.value == "restricted"
        assert result.max_concentration == 0.5  # min of all three

    def test_most_restrictive_status_wins(self) -> None:
        """Mixed statuses: banned > restricted > approved > not_assessed."""
        e_approved = self._reg(id_="r1", status="approved", max_concentration=5.0)
        e_restricted = self._reg(id_="r2", status="restricted", max_concentration=2.0)
        snapshot = _make_snapshot(
            regulatory=[e_approved, e_restricted], declared_scope=["cosing"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")
        assert len(proj.regulatory_entries) == 1
        # restricted wins over approved.
        assert proj.regulatory_entries[0].status.value == "restricted"
        # min cap from non-null values.
        assert proj.regulatory_entries[0].max_concentration == 2.0

    def test_banned_beats_restricted(self) -> None:
        e_restricted = self._reg(id_="r1", status="restricted", max_concentration=1.0)
        e_banned = self._reg(id_="r2", status="banned", max_concentration=None)
        snapshot = _make_snapshot(
            regulatory=[e_restricted, e_banned], declared_scope=["cosing"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")
        assert proj.regulatory_entries[0].status.value == "banned"

    def test_separate_jurisdictions_stay_separate(self) -> None:
        """Aggregation is within-jurisdiction; cross-jurisdiction stays separate."""
        e_cir = self._reg(id_="r1", jurisdiction="cir", status="approved")
        e_cos = self._reg(id_="r2", jurisdiction="cosing", status="restricted",
                          max_concentration=1.0)
        snapshot = _make_snapshot(
            regulatory=[e_cir, e_cos], declared_scope=["cir", "cosing"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")
        assert len(proj.regulatory_entries) == 2
        by_jur = {e.jurisdiction.value: e for e in proj.regulatory_entries}
        assert by_jur["cir"].status.value == "approved"
        assert by_jur["cosing"].status.value == "restricted"

    def test_all_null_caps_yields_null_aggregate(self) -> None:
        e1 = self._reg(id_="r1", status="restricted", max_concentration=None)
        e2 = self._reg(id_="r2", status="restricted", max_concentration=None)
        snapshot = _make_snapshot(
            regulatory=[e1, e2], declared_scope=["cosing"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")
        assert proj.regulatory_entries[0].max_concentration is None

    def test_inadmissible_entries_excluded_before_aggregation(self) -> None:
        """Inadmissible entries don't contribute to the aggregate."""
        e_admissible = self._reg(
            id_="r1", status="restricted", max_concentration=2.0,
        )
        e_inadmissible = self._reg(
            id_="r2", status="restricted", max_concentration=0.1,
            admissible=False,  # gets filtered out before aggregation
        )
        snapshot = _make_snapshot(
            regulatory=[e_admissible, e_inadmissible], declared_scope=["cosing"],
        )
        proj = project_accepted_from_snapshot(snapshot, "ing-001")
        # Only the admissible entry contributes; the 0.1 cap was filtered.
        assert proj.regulatory_entries[0].max_concentration == 2.0

    def test_tiebreak_is_deterministic_on_source_id(self) -> None:
        """Codex P2 (PR #4): when entries tie on status + cap, winner must
        be deterministic. Tiebreak is source_id alphabetical. Snapshot
        child ordering from the DB is not guaranteed stable, so the same
        input data must produce the same projection lineage regardless
        of which entry happens to be loaded first.
        """
        # Two cosing entries with identical status (restricted) AND identical
        # max_concentration (1.0). The only structural difference is source_id.
        # Whichever entry is "first" in the snapshot input, the winner picked
        # for source_id/assessment_date should be the alphabetically-smaller
        # source_id ("src-aaaa" < "src-bbbb").
        e_b = self._reg(
            id_="r1", status="restricted", max_concentration=1.0,
            restriction_text="entry B",
        )
        e_b.source_id = "src-bbbb"
        e_b.assessment_date = date(2020, 1, 1)

        e_a = self._reg(
            id_="r2", status="restricted", max_concentration=1.0,
            restriction_text="entry A",
        )
        e_a.source_id = "src-aaaa"
        e_a.assessment_date = date(2010, 1, 1)

        # Order #1: A first, then B.
        snap1 = _make_snapshot(
            regulatory=[e_a, e_b], declared_scope=["cosing"],
        )
        proj1 = project_accepted_from_snapshot(snap1, "ing-001")

        # Order #2: B first, then A (simulates DB returning rows in different
        # order on a different run).
        snap2 = _make_snapshot(
            regulatory=[e_b, e_a], declared_scope=["cosing"],
        )
        proj2 = project_accepted_from_snapshot(snap2, "ing-001")

        # Both runs should pick the SAME winner: src-aaaa (alphabetically first).
        assert proj1.regulatory_entries[0].source_id == "src-aaaa"
        assert proj2.regulatory_entries[0].source_id == "src-aaaa"

        # And the assessment_date that comes with src-aaaa, not src-bbbb.
        assert proj1.regulatory_entries[0].assessment_date == date(2010, 1, 1)
        assert proj2.regulatory_entries[0].assessment_date == date(2010, 1, 1)

    def test_tiebreak_prefers_entry_with_cap_over_no_cap(self) -> None:
        """When two entries tie on status (e.g., both `restricted`), but one
        has a max_concentration and the other doesn't, the one WITH a cap
        is more informative — should win the tiebreak before falling through
        to source_id. Models the benzyl-alcohol case: Annex V (1.0% cap) +
        Annex III (no cap, allergen disclosure) — Annex V should drive the
        winner since it's the binding numeric constraint.
        """
        e_with_cap = self._reg(
            id_="r1", status="restricted", max_concentration=1.0,
        )
        e_with_cap.source_id = "src-zzzz"  # alphabetically LAST

        e_no_cap = self._reg(
            id_="r2", status="restricted", max_concentration=None,
        )
        e_no_cap.source_id = "src-aaaa"  # alphabetically FIRST

        snap = _make_snapshot(
            regulatory=[e_with_cap, e_no_cap], declared_scope=["cosing"],
        )
        proj = project_accepted_from_snapshot(snap, "ing-001")

        # The entry WITH the cap should win even though its source_id sorts
        # last — cap-presence is a stronger signal than alphabetical order.
        assert proj.regulatory_entries[0].source_id == "src-zzzz"
