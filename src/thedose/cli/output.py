"""CLI output formatters.

Pure functions that convert application-layer dataclasses to
human-readable strings. No I/O, no click, no sys.exit -- the CLI
command handlers wrap these with click.echo() and exit-code logic.
"""

from __future__ import annotations

from pydantic import ValidationError

from thedose.application.assess_product import (
    BlockingReason,
    ReadinessReport,
    WarningReason,
)
from thedose.application.import_ingredient_research import ImportReport
from thedose.domain.assessments.entities import SafetyAssessment


def format_import_report(report: ImportReport) -> str:
    """Format an ImportReport as a multi-line confirmation message."""
    lines: list[str] = []

    status = "New ingredient" if report.was_new else "Replaced research"
    lines.append(f"[OK] {status}: {report.inci_name} ({report.ingredient_id})")

    new_scope = ", ".join(s.value for s in report.new_coverage_scope)
    if report.replaced and report.previous_coverage_scope is not None:
        prev_scope = ", ".join(s.value for s in report.previous_coverage_scope)
        lines.append(f"  Coverage: {new_scope}  (previously: {prev_scope})")
    else:
        lines.append(f"  Coverage: {new_scope}")

    lines.append(
        f"  Sources: {report.sources_written} new  |  "
        f"Regulatory entries: {report.regulatory_entries_written}  |  "
        f"Thresholds: {report.safety_thresholds_written}  |  "
        f"Byproducts: {report.byproducts_written}"
    )

    lines.append(f"  Last researched: {report.last_researched_at.isoformat()}")

    if report.replaced and report.previous_last_researched_at is not None:
        lines.append(
            f"  Previously researched: "
            f"{report.previous_last_researched_at.date().isoformat()}"
        )

    return "\n".join(lines)


def _format_blocking_reason(br: BlockingReason) -> list[str]:
    """Render a single BlockingReason as 2 lines: identifier + detail.

    Consumes BlockingReason.missing_scopes as structured data for the
    coverage_incomplete case -- does NOT parse br.reason as text.
    """
    lines = [f"    [X] {br.ingredient_name} ({br.ingredient_id})"]

    if br.reason == "coverage_incomplete" and br.missing_scopes:
        missing = ", ".join(br.missing_scopes)
        lines.append(f"        reason: coverage_incomplete (missing: {missing})")
    else:
        lines.append(f"        reason: {br.reason}")

    return lines


def _format_warning_reason(wr: WarningReason) -> list[str]:
    return [
        f"    [!] {wr.ingredient_name} ({wr.ingredient_id})",
        f"        reason: {wr.reason}",
    ]


def format_readiness_report(report: ReadinessReport) -> str:
    """Format a ReadinessReport with per-ingredient blocking/warning detail."""
    lines: list[str] = []

    status = "READY" if report.ready else "NOT READY"
    summary = (
        f"({len(report.blocking_reasons)} blocking, "
        f"{len(report.warning_reasons)} warning)"
    )
    lines.append(f"Product {report.product_id}: {status} {summary}")

    if report.blocking_reasons:
        lines.append("")
        lines.append("  Blocking:")
        for br in report.blocking_reasons:
            lines.extend(_format_blocking_reason(br))

    if report.warning_reasons:
        lines.append("")
        lines.append("  Warnings:")
        for wr in report.warning_reasons:
            lines.extend(_format_warning_reason(wr))

    if report.estimated_outcome is not None:
        lines.append("")
        lines.append(f"  Estimated outcome: {report.estimated_outcome}")

    return "\n".join(lines)


def format_assessment_summary(assessment: SafetyAssessment) -> str:
    """Format a SafetyAssessment draft as a human-readable summary."""
    lines: list[str] = [f"[OK] Assessment created (ID: {assessment.id})"]
    lines.append(f"  Composite tier:    {assessment.composite_tier.value}")
    lines.append(f"  Confidence:        {assessment.confidence_level.value}")
    lines.append(
        f"  Coverage:          "
        f"{assessment.trust_metadata.jurisdictions_checked}/"
        f"{assessment.trust_metadata.jurisdictions_total} jurisdictions"
    )
    lines.append(f"  Source count:      {assessment.trust_metadata.source_count}")
    lines.append(f"  Status:            {assessment.status.value}")
    if assessment.trust_metadata.assessment_scope_note:
        lines.append(
            f"  Scope note:        {assessment.trust_metadata.assessment_scope_note}"
        )
    return "\n".join(lines)


def format_validation_errors(error: ValidationError) -> str:
    """Format a Pydantic ValidationError as a multi-line error message."""
    lines: list[str] = ["[X] Invalid packet:"]
    for err in error.errors():
        loc = ".".join(str(p) for p in err["loc"])
        msg = err["msg"]
        lines.append(f"    {loc}: {msg}")
    return "\n".join(lines)
