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
    """Format an ImportReport as a multi-line confirmation message.

    Surfaces declared vs accepted coverage scope so the admissibility
    layer is visible at import time (spec §8.2). Handles three cases:
    the §8 step 3 no-op short-circuit, the §8.3 fully inadmissible
    rejected path, and the normal success path.
    """
    lines: list[str] = []

    # Header line varies by outcome: no-op / rejected / new / replaced.
    if report.no_op:
        status = "No-op (packet identical to existing snapshot)"
    elif report.snapshot_status == "rejected":
        status = "Rejected (all claims inadmissible)"
    elif report.was_new:
        status = "New ingredient"
    else:
        status = "Replaced research"
    lines.append(f"[OK] {status}: {report.inci_name} ({report.ingredient_id})")

    # Always show declared vs accepted scope so admissibility outcomes
    # are explicit in the output (not inferred from other fields).
    declared_scope = ", ".join(
        s.value for s in report.declared_coverage_scope
    ) or "(none)"
    accepted_scope = ", ".join(
        s.value for s in report.accepted_coverage_scope
    ) or "(none)"

    if report.replaced and report.previous_coverage_scope is not None:
        prev_scope = ", ".join(
            s.value for s in report.previous_coverage_scope
        ) or "(none)"
        lines.append(
            f"  Coverage: declared=[{declared_scope}]  "
            f"accepted=[{accepted_scope}]  (previously: {prev_scope})"
        )
    else:
        lines.append(
            f"  Coverage: declared=[{declared_scope}]  "
            f"accepted=[{accepted_scope}]"
        )

    lines.append(f"  Snapshot: {report.snapshot_id} ({report.snapshot_status})")

    if report.no_op:
        # Short-circuit path: no writes happened; skip the sources/claims
        # counters because they're all zero.
        return "\n".join(lines)

    lines.append(
        f"  Sources: {report.sources_written}  |  "
        f"Regulatory entries: {report.regulatory_entries_written}  |  "
        f"Thresholds: {report.safety_thresholds_written}  |  "
        f"Byproducts: {report.byproducts_written}"
    )

    if report.rejected_claims_count > 0:
        lines.append(
            f"  Rejected claims: {report.rejected_claims_count}  "
            f"(admissibility rules {report.admissibility_rules_version})"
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


def format_search_results(results: "SearchResults") -> str:
    """Format FTS5 search results grouped by entity type."""
    from thedose.infrastructure.search import SearchResults

    lines: list[str] = [f'Search: "{results.query}" ({results.total} results)']

    if results.ingredients:
        lines.append("")
        lines.append(f"  Ingredients ({len(results.ingredients)}):")
        for r in results.ingredients:
            cas = f" [{r.cas_number}]" if r.cas_number else ""
            lines.append(f"    {r.inci_name}{cas}  ({r.ingredient_id})")

    if results.sources:
        lines.append("")
        lines.append(f"  Sources ({len(results.sources)}):")
        for r in results.sources:
            lines.append(f"    {r.title}")
            lines.append(f"      {r.url}")

    if results.queue_entries:
        lines.append("")
        lines.append(f"  Queue entries ({len(results.queue_entries)}):")
        for r in results.queue_entries:
            blocked = f"blocked_on={r.blocked_on}" if r.blocked_on else ""
            reason = r.failure_reason[:80] if r.failure_reason else ""
            detail = blocked or reason or "(no detail)"
            lines.append(f"    ingredient={r.ingredient_id}  {detail}")

    if results.total == 0:
        lines.append("  No results.")

    return "\n".join(lines)


def format_override_result(result: "OverrideResult") -> str:
    """Format an override result showing before/after admissibility."""
    from thedose.application.override_claim import OverrideResult

    before = "admissible" if result.was_admissible else "inadmissible"
    after = "admissible" if result.now_admissible else "inadmissible"
    changed = before != after

    lines: list[str] = [
        f"[OK] Override applied to {result.claim_type} claim {result.claim_id}"
    ]
    lines.append(f"  Ingredient: {result.ingredient_id}")
    lines.append(f"  Snapshot:   {result.snapshot_id}")
    lines.append(f"  Reason:     {result.reason_code}")
    lines.append(f"  Approved by: {result.approved_by}")

    if changed:
        lines.append(f"  Admissibility: {before} -> {after}")
    else:
        lines.append(f"  Admissibility: {after} (unchanged)")

    if result.snapshot_status_changed:
        lines.append(f"  Snapshot status: {result.snapshot_status_changed}")

    if result.repromoted:
        lines.append("  Accepted truth re-promoted.")
    else:
        lines.append("  Snapshot is superseded; accepted truth unchanged.")

    return "\n".join(lines)


def format_validation_errors(error: ValidationError) -> str:
    """Format a Pydantic ValidationError as a multi-line error message."""
    lines: list[str] = ["[X] Invalid packet:"]
    for err in error.errors():
        loc = ".".join(str(p) for p in err["loc"])
        msg = err["msg"]
        lines.append(f"    {loc}: {msg}")
    return "\n".join(lines)
