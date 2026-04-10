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


class TestFormatImportReport:
    def test_new_ingredient_report(self) -> None:
        report = ImportReport(
            ingredient_id="ing-abc",
            inci_name="GLYCERIN",
            was_new=True,
            replaced=False,
            new_coverage_scope=[ResearchScope.cosing, ResearchScope.cir],
            previous_coverage_scope=None,
            sources_written=2,
            regulatory_entries_written=2,
            safety_thresholds_written=0,
            byproducts_written=0,
            last_researched_at=datetime(2026, 4, 9, 14, 32, tzinfo=UTC),
            previous_last_researched_at=None,
            imported_at=datetime(2026, 4, 9, 14, 33, tzinfo=UTC),
        )

        output = format_import_report(report)

        assert "GLYCERIN" in output
        assert "new" in output.lower()
        assert "cosing" in output
        assert "cir" in output
        assert "2" in output  # sources_written

    def test_replaced_ingredient_shows_previous_state(self) -> None:
        report = ImportReport(
            ingredient_id="ing-abc",
            inci_name="GLYCERIN",
            was_new=False,
            replaced=True,
            new_coverage_scope=[ResearchScope.cosing, ResearchScope.cir],
            previous_coverage_scope=[ResearchScope.cosing],
            sources_written=2,
            regulatory_entries_written=2,
            safety_thresholds_written=0,
            byproducts_written=0,
            last_researched_at=datetime(2026, 4, 9, 14, 32, tzinfo=UTC),
            previous_last_researched_at=datetime(2026, 1, 15, tzinfo=UTC),
            imported_at=datetime(2026, 4, 9, 14, 33, tzinfo=UTC),
        )

        output = format_import_report(report)

        assert "replaced" in output.lower()
        assert "2026-01-15" in output
        assert "previously" in output.lower()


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
