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
