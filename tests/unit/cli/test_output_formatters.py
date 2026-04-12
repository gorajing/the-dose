"""Golden-string tests for CLI output formatters.

Formatters are pure functions that accept dataclasses and return
human-readable strings. No I/O, no click, no sys.exit. This makes
them cheap to test and means the CLI command handlers are thin
wrappers that just compute strings and print them.
"""

from __future__ import annotations

from datetime import UTC, datetime

from thedose.application.assess_product import (
    BlockingReason,
    ReadinessReport,
    WarningReason,
)
from thedose.application.import_ingredient_research import ImportReport
from thedose.cli.output import (
    format_assessment_summary,
    format_import_report,
    format_readiness_report,
    format_validation_errors,
)
from thedose.domain.ingredients.value_objects import ResearchScope


def _make_report(
    *,
    was_new: bool = True,
    replaced: bool = False,
    snapshot_status: str = "active",
    declared: list[ResearchScope] | None = None,
    accepted: list[ResearchScope] | None = None,
    previous: list[ResearchScope] | None = None,
    previous_last_researched_at: datetime | None = None,
    rejected_count: int = 0,
    no_op: bool = False,
) -> ImportReport:
    # Use "is not None" guards so an explicit empty list is preserved
    # rather than collapsing to the default via Python's truthiness rules.
    default_scope = [ResearchScope.cosing, ResearchScope.cir]
    declared_scope = default_scope if declared is None else declared
    accepted_scope = default_scope if accepted is None else accepted
    return ImportReport(
        ingredient_id="ing-abc",
        inci_name="GLYCERIN",
        was_new=was_new,
        snapshot_id="snap-001",
        snapshot_status=snapshot_status,
        declared_coverage_scope=declared_scope,
        accepted_coverage_scope=accepted_scope,
        rejected_claims_count=rejected_count,
        admissibility_rules_version="1.0",
        replaced=replaced,
        previous_coverage_scope=previous,
        sources_written=2,
        regulatory_entries_written=2,
        safety_thresholds_written=0,
        byproducts_written=0,
        last_researched_at=datetime(2026, 4, 9, 14, 32, tzinfo=UTC),
        previous_last_researched_at=previous_last_researched_at,
        imported_at=datetime(2026, 4, 9, 14, 33, tzinfo=UTC),
        no_op=no_op,
    )


class TestFormatImportReport:
    def test_new_ingredient_report(self) -> None:
        report = _make_report(was_new=True, replaced=False)
        output = format_import_report(report)

        assert "GLYCERIN" in output
        assert "new" in output.lower()
        assert "cosing" in output
        assert "cir" in output
        assert "snap-001" in output

    def test_replaced_ingredient_shows_previous_state(self) -> None:
        report = _make_report(
            was_new=False,
            replaced=True,
            previous=[ResearchScope.cosing],
            previous_last_researched_at=datetime(2026, 1, 15, tzinfo=UTC),
        )
        output = format_import_report(report)

        assert "replaced" in output.lower()
        assert "2026-01-15" in output
        assert "previously" in output.lower()

    def test_rejected_snapshot_shows_rejection_summary(self) -> None:
        """§8.3 fully inadmissible path: CLI must surface the rejection."""
        report = _make_report(
            was_new=True,
            snapshot_status="rejected",
            declared=[ResearchScope.cosing],
            accepted=[],
            rejected_count=1,
        )
        output = format_import_report(report)

        assert "rejected" in output.lower()
        assert "declared=[cosing]" in output
        assert "accepted=[(none)]" in output
        assert "Rejected claims: 1" in output

    def test_no_op_short_circuit_is_explicit(self) -> None:
        """§8 step 3 short-circuit: CLI says no-op, skips counters."""
        report = _make_report(no_op=True, snapshot_status="active")
        output = format_import_report(report)

        assert "no-op" in output.lower()
        assert "snap-001" in output


class TestFormatReadinessReport:
    def test_ready_with_no_issues(self) -> None:
        report = ReadinessReport(
            product_id="prod-001",
            ready=True,
            blocking_reasons=[],
            warning_reasons=[],
            estimated_outcome=None,
        )

        output = format_readiness_report(report)

        assert "READY" in output
        assert "prod-001" in output

    def test_not_ready_with_blocking_consumes_structured_detail(self) -> None:
        """CRITICAL: verifies formatter reads BlockingReason.missing_scopes
        as structured data, not by regex-parsing the reason string."""
        report = ReadinessReport(
            product_id="prod-001",
            ready=False,
            blocking_reasons=[
                BlockingReason(
                    ingredient_id="ing-1",
                    ingredient_name="CETEARYL ALCOHOL",
                    reason="coverage_incomplete",
                    missing_scopes=["cir"],  # structured field
                ),
                BlockingReason(
                    ingredient_id="ing-2",
                    ingredient_name="CERAMIDE NP",
                    reason="no_research_imported",
                    # no missing_scopes -- this reason type doesn't have them
                ),
            ],
            warning_reasons=[],
            estimated_outcome="blocked until 2 ingredients are researched",
        )

        output = format_readiness_report(report)

        assert "NOT READY" in output
        assert "CETEARYL ALCOHOL" in output
        assert "CERAMIDE NP" in output
        assert "coverage_incomplete" in output
        assert "no_research_imported" in output
        # The missing scopes should appear in the output, pulled from the
        # structured field -- not from the reason string
        assert "cir" in output
        # Make sure the formatter is not just echoing the raw reason:
        # it should render the missing_scopes as a clean list
        assert "missing" in output.lower()

    def test_coverage_incomplete_with_multiple_missing_scopes(self) -> None:
        """When multiple scopes are missing, all of them should appear."""
        report = ReadinessReport(
            product_id="prod-001",
            ready=False,
            blocking_reasons=[
                BlockingReason(
                    ingredient_id="ing-1",
                    ingredient_name="TEST",
                    reason="coverage_incomplete",
                    missing_scopes=["cir", "pubmed"],
                ),
            ],
            warning_reasons=[],
            estimated_outcome=None,
        )

        output = format_readiness_report(report)

        assert "cir" in output
        assert "pubmed" in output

    def test_ready_with_warnings(self) -> None:
        report = ReadinessReport(
            product_id="prod-001",
            ready=True,
            blocking_reasons=[],
            warning_reasons=[
                WarningReason(
                    ingredient_id="ing-1",
                    ingredient_name="GLYCERIN",
                    reason="research_stale",
                ),
            ],
            estimated_outcome=None,
        )

        output = format_readiness_report(report)

        assert "READY" in output
        assert "GLYCERIN" in output
        assert "research_stale" in output


class TestFormatValidationErrors:
    def test_validation_errors_show_field_paths(self) -> None:
        from pydantic import ValidationError

        from thedose.infrastructure.validation.ingredient_research_packet import (
            IngredientResearchPacketModel,
        )

        try:
            IngredientResearchPacketModel.model_validate({"schema_version": "2.0"})
        except ValidationError as e:
            output = format_validation_errors(e)
            assert "schema_version" in output.lower() or "1.0" in output
