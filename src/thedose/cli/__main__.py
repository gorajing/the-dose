"""TheDose CLI entry point.

Four user-facing commands:
- intake-product <file>: create a product record from a packet
- import-research <file>: import an ingredient research packet
- readiness <product-id>: check whether a product is ready for assessment
- assess <product-id>: run a safety assessment (refuses if not ready)

The composition root wires repos and use cases against a session
opened via session_scope(), which is the single transaction boundary.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import click
from pydantic import ValidationError

from thedose.application.assess_product import (
    AssessProductUseCase,
    NotReadyError,
)
from thedose.application.import_ingredient_research import (
    IdentityConflictError,
    ImportIngredientResearchUseCase,
)
from thedose.application.intake_product import IntakeProductUseCase
from thedose.cli.output import (
    format_assessment_summary,
    format_import_report,
    format_override_result,
    format_readiness_report,
    format_search_results,
    format_validation_errors,
)
from thedose.infrastructure.persistence.database import session_scope
from thedose.infrastructure.persistence.repositories.assessment_repo import (
    SQLAlchemyAssessmentRepository,
)
from thedose.infrastructure.persistence.repositories.brand_repo import (
    SQLAlchemyBrandRepository,
)
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.product_repo import (
    SQLAlchemyProductRepository,
)
from thedose.infrastructure.persistence.repositories.research_queue_repo import (
    SQLAlchemyResearchQueueRepository,
)
from thedose.infrastructure.persistence.repositories.research_snapshot_repo import (
    SQLAlchemyResearchSnapshotRepository,
)
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
)
from thedose.infrastructure.validation.ingredient_research_packet import (
    validate_packet,
)
from thedose.infrastructure.validation.product_intake_packet import (
    ProductIntakePacketModel,
)


# --------------------------------------------------------------------------- #
# Post-import verify hook (added 2026-04-28)
# --------------------------------------------------------------------------- #
# Codex flagged the same class of finding 5 times across PRs #5/#6/#7/#8:
# packets are added or refreshed via import-research / batch-import-research,
# but web/verification.json is not regenerated, so the verifier's hash/
# provenance/excerpt-status records drift out of sync with the corpus.
# Resulting symptom is always the same: ingredient pages render without
# verification badges OR with stale per-source IDs.
#
# The hook below invokes the importable verifier for any successfully
# imported (or replaced) packet. Default-on so the failure mode disappears
# without user opt-in. Disable with --no-auto-verify when you explicitly
# want fast batch imports without the per-packet verification cost (~5-10s
# per packet, dominated by NCBI / source-PDF fetches).
def _run_verify_for_packet(
    packet_path: Path | None = None,
    packet_stem: str | None = None,
    quiet: bool = False,
) -> str | None:
    """Invoke the importable source verifier for a single packet.

    Codex P2 (PR #9): the original implementation passed only --packet
    <stem>, which the verifier resolves against ``REPO_ROOT/research/<stem>.json``.
    But import-research / batch-import-research accept arbitrary file/dir
    paths, so imports from staging folders (e.g. ``/tmp/sub-batch/*.json``)
    were silently failing verification with "Packet not found", reintroducing
    the drift the hook was meant to prevent.

    Fix: prefer ``packet_path`` (passed via --file) when available so the
    verifier reads the actual imported file regardless of where it lives.
    Fall back to ``packet_stem`` (--packet, research/-relative) only when
    no path is available — this is the historical behavior, kept for
    backward compatibility.

    Returns a one-word packet status string ("verified_live", "partial",
    "live_unavailable", "mismatch", etc.) parsed from the verifier's stdout,
    or None if the verifier could not be invoked.
    Does not raise: the verify hook is best-effort, never blocks import.

    Test isolation: when running under pytest (PYTEST_CURRENT_TEST is set
    automatically by pytest for every test), the hook short-circuits and
    returns None. Without this guard, integration tests that exercise
    import-research / batch-import-research with placeholder-source fixtures
    (e.g. tests/fixtures/packets/glycerin_research_v2.json with src-1, src-2)
    would invoke verify_sources.py, which writes to the hardcoded production
    path web/verification.json — overwriting the canonical glycerin entry
    with test-fixture data. This was the root cause of the glycerin
    verification corruption surfaced in commit ba6d6c2's Codex review.
    """
    import os
    import re
    import subprocess

    def workspace_root_for_verify(packet_file: Path | None = None) -> Path:
        """Find the workspace that owns research/ and web/verification.json."""
        candidates: list[Path] = []
        if packet_file is not None:
            resolved_packet = packet_file.expanduser().resolve()
            candidates.extend([resolved_packet.parent, *resolved_packet.parents])

        cwd = Path.cwd().resolve()
        candidates.extend([cwd, *cwd.parents])

        # Source-tree fallback for the local authoring workflow.
        module_path = Path(__file__).resolve()
        candidates.extend(module_path.parents)

        for root in candidates:
            if (root / "research").is_dir() and (root / "web").is_dir():
                return root
        return cwd

    # Test-isolation guard. pytest sets PYTEST_CURRENT_TEST for every test;
    # if it's set, we are inside a test run and must not touch production
    # verification state. Returning None matches the "hook unavailable"
    # path so callers behave identically (they never assume verification
    # actually ran).
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None

    if packet_path is not None:
        # Resolve before subprocess.run(cwd=repo_root). click.Path preserves
        # relative inputs, and without this a valid relative path from a
        # non-repo cwd would be reinterpreted relative to the repo root.
        packet_file = packet_path.expanduser().resolve()
        repo_root = workspace_root_for_verify(packet_file)
        cmd = [
            sys.executable,
            "-m",
            "thedose.ops.verify_sources",
            "--file",
            str(packet_file),
        ]
    elif packet_stem is not None:
        repo_root = workspace_root_for_verify()
        cmd = [
            sys.executable,
            "-m",
            "thedose.ops.verify_sources",
            "--packet",
            packet_stem,
        ]
    else:
        return None

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
            cwd=repo_root,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
        if not quiet:
            click.echo(f"      verify: SKIPPED ({type(exc).__name__})", err=True)
        return None

    if result.returncode != 0:
        if not quiet:
            detail = (result.stderr or result.stdout).strip().splitlines()
            message = detail[-1] if detail else f"exit {result.returncode}"
            click.echo(f"      verify: FAILED ({message})", err=True)
        return None

    # Parse status from stdout. The verifier emits summary lines like:
    #   "  verified_live: 1"
    #   "  verified_archived: 1"
    #   "  unverifiable_legacy: 1"
    #   "  partial: 1"
    #   "  live_unavailable: 1"
    for line in result.stdout.splitlines():
        m = re.match(r"\s+([a-z_]+):\s+\d+", line)
        if m:
            return m.group(1)
    return None


def _packet_stem_from_inci(inci_name: str, packet_path: Path | None = None) -> str:
    """Derive verify_sources --packet stem from a packet path or INCI.

    Prefer the packet path's stem (matches research/<stem>.json filename
    convention) when available. Fall back to a slug from the INCI name.
    """
    if packet_path is not None:
        return packet_path.stem
    return (
        inci_name.lower()
        .replace("(", "")
        .replace(")", "")
        .replace("/", "-")
        .replace(" ", "-")
        .replace("--", "-")
        .strip("-")
    )


@click.group()
@click.version_option(package_name="thedose")
def cli() -> None:
    """TheDose -- dose-contextualized consumer product safety CLI."""


# --------------------------------------------------------------------------- #
# intake-product
# --------------------------------------------------------------------------- #
@cli.command("intake-product")
@click.argument(
    "file",
    type=click.Path(exists=True, path_type=Path, dir_okay=False),
)
def intake_product(file: Path) -> None:
    """Intake a product from a JSON packet file.

    Validates the packet, wires the IntakeProductUseCase, and creates
    a product record. Prints the resulting product id on success.
    """
    try:
        raw = json.loads(file.read_text())
        packet = ProductIntakePacketModel.model_validate(raw)
    except json.JSONDecodeError as exc:
        click.echo(f"[X] Cannot parse JSON: {exc}", err=True)
        sys.exit(1)
    except ValidationError as exc:
        click.echo(format_validation_errors(exc), err=True)
        sys.exit(1)

    kwargs = packet.to_dto()

    with session_scope() as session:
        use_case = IntakeProductUseCase(
            product_repo=SQLAlchemyProductRepository(session),
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            brand_repo=SQLAlchemyBrandRepository(session),
        )
        try:
            report = use_case.execute(**kwargs)
        except ValueError as exc:
            click.echo(f"[X] {exc}", err=True)
            sys.exit(1)

    product = report.product
    click.echo(
        f"[OK] Product intake complete: {product.id} ({product.product_name})"
    )
    if report.stubs_needing_lookup:
        click.echo(
            f"  {len(report.stubs_needing_lookup)} ingredient(s) need research:"
        )
        for name in report.stubs_needing_lookup:
            click.echo(f"    - {name}")


# --------------------------------------------------------------------------- #
# import-research
# --------------------------------------------------------------------------- #
@cli.command("import-research")
@click.argument(
    "file",
    type=click.Path(exists=True, path_type=Path, dir_okay=False),
)
@click.option(
    "--auto-verify/--no-auto-verify",
    default=True,
    help=(
        "Run verify_sources.py for the packet after a successful import "
        "(default: enabled). This keeps web/verification.json in sync with "
        "the corpus and prevents the recurring Codex P2 finding pattern. "
        "Disable for fast imports when you'll re-verify later."
    ),
)
def import_research(file: Path, auto_verify: bool = True) -> None:
    """Import an ingredient research packet produced by Claude Code."""
    try:
        raw = json.loads(file.read_text())
        validated = validate_packet(raw)
    except json.JSONDecodeError as exc:
        click.echo(f"[X] Cannot parse JSON: {exc}", err=True)
        sys.exit(1)
    except ValidationError as exc:
        click.echo(format_validation_errors(exc), err=True)
        sys.exit(1)
    except ValueError as exc:
        # Unknown schema_version from validate_packet dispatch
        click.echo(f"[X] {exc}", err=True)
        sys.exit(1)

    with session_scope() as session:
        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
            research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
            research_queue_repo=SQLAlchemyResearchQueueRepository(session),
        )
        try:
            report = use_case.execute(validated)
        except IdentityConflictError as exc:
            click.echo(f"[X] Identity conflict: {exc}", err=True)
            sys.exit(3)

    click.echo(format_import_report(report))

    # Post-import verify hook: regenerate web/verification.json entry for
    # this packet so the verifier's per-source records match the imported
    # state. Skip on no-op (nothing changed) and on rejected (the snapshot
    # didn't supersede prior accepted state, so verification.json shouldn't
    # update either).
    #
    # Codex P2 (PR #9): pass the actual imported file path so verify_sources.py
    # can read the packet from wherever it was imported from (e.g., a staging
    # dir like /tmp/sub-batch/), not just from research/<stem>.json. Otherwise
    # imports from staging folders silently fail verification.
    if auto_verify and not report.no_op and report.snapshot_status != "rejected":
        status = _run_verify_for_packet(packet_path=file, quiet=False)
        if status:
            click.echo(f"  verify: {status}")
        else:
            click.echo("  verify: SKIPPED (verify_sources.py not invoked)")


# --------------------------------------------------------------------------- #
# readiness
# --------------------------------------------------------------------------- #
@cli.command()
@click.argument("product_id")
def readiness(product_id: str) -> None:
    """Check whether a product is ready for assessment."""
    with session_scope() as session:
        use_case = AssessProductUseCase(
            product_repo=SQLAlchemyProductRepository(session),
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            assessment_repo=SQLAlchemyAssessmentRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
            research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        )
        try:
            report = use_case.check_readiness(product_id)
        except ValueError as exc:
            click.echo(f"[X] {exc}", err=True)
            sys.exit(1)

    click.echo(format_readiness_report(report))
    sys.exit(0 if report.ready else 2)


# --------------------------------------------------------------------------- #
# assess
# --------------------------------------------------------------------------- #
@cli.command()
@click.argument("product_id")
def assess(product_id: str) -> None:
    """Run a safety assessment for a product. Refuses if readiness is blocked."""
    with session_scope() as session:
        use_case = AssessProductUseCase(
            product_repo=SQLAlchemyProductRepository(session),
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            assessment_repo=SQLAlchemyAssessmentRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
            research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        )
        try:
            assessment = use_case.execute(product_id)
        except NotReadyError as exc:
            click.echo(format_readiness_report(exc.report), err=True)
            click.echo(
                f"\n[X] Refusing to assess: "
                f"{len(exc.report.blocking_reasons)} blocking issues",
                err=True,
            )
            sys.exit(2)
        except ValueError as exc:
            click.echo(f"[X] {exc}", err=True)
            sys.exit(1)

    click.echo(format_assessment_summary(assessment))


# --------------------------------------------------------------------------- #
# override-claim
# --------------------------------------------------------------------------- #
@cli.command("override-claim")
@click.argument("claim_id")
@click.option(
    "--reason-code",
    required=True,
    help="Override reason code (e.g. domain_expert_judgment).",
)
@click.option(
    "--approved-by",
    required=True,
    help="Name of the person approving the override.",
)
@click.option("--admit/--reject", default=True, help="Admit or reject the claim.")
@click.option("--notes", default=None, help="Optional free-text reason notes.")
def override_claim(
    claim_id: str,
    reason_code: str,
    approved_by: str,
    admit: bool,
    notes: str | None,
) -> None:
    """Apply a human override to a snapshot claim's admissibility."""
    from thedose.application.override_claim import (
        ClaimNotFoundError,
        InvalidReasonCodeError,
        OverrideClaimUseCase,
        ReservedReasonCodeError,
    )

    with session_scope() as session:
        use_case = OverrideClaimUseCase(
            research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            research_queue_repo=SQLAlchemyResearchQueueRepository(session),
        )
        try:
            result = use_case.execute(
                claim_id,
                admit=admit,
                reason_code=reason_code,
                approved_by=approved_by,
                reason_notes=notes,
            )
        except ClaimNotFoundError as exc:
            click.echo(f"[X] {exc}", err=True)
            sys.exit(1)
        except (ReservedReasonCodeError, InvalidReasonCodeError) as exc:
            click.echo(f"[X] {exc}", err=True)
            sys.exit(1)

    click.echo(format_override_result(result))


# --------------------------------------------------------------------------- #
# rebuild-accepted
# --------------------------------------------------------------------------- #
@cli.command("rebuild-accepted")
@click.argument("ingredient_id")
def rebuild_accepted(ingredient_id: str) -> None:
    """Re-project accepted truth from the active snapshot for an ingredient.

    Useful for debugging drift: re-runs the pure projection function and
    replaces accepted truth with the result. If accepted truth already
    matches, this is a no-op in practice (the promote overwrites with
    identical data).
    """
    from thedose.application.admissibility import (
        project_accepted_from_snapshot,
        promote_accepted_state,
    )

    with session_scope() as session:
        snapshot_repo = SQLAlchemyResearchSnapshotRepository(session)
        ingredient_repo = SQLAlchemyIngredientRepository(session)

        snapshot = snapshot_repo.find_active_by_ingredient(ingredient_id)
        if snapshot is None:
            click.echo(
                f"[X] No active snapshot for ingredient '{ingredient_id}'.",
                err=True,
            )
            sys.exit(1)

        ingredient = ingredient_repo.get_by_id(ingredient_id)
        if ingredient is None:
            click.echo(
                f"[X] Ingredient '{ingredient_id}' not found.", err=True,
            )
            sys.exit(1)

        projection = project_accepted_from_snapshot(snapshot, ingredient_id)

        promote_accepted_state(
            ingredient_repo=ingredient_repo,
            ingredient=ingredient,
            research_snapshot_id=snapshot.id,
            accepted_coverage_scope=projection.coverage_scope,
            accepted_regulatory_entries=projection.regulatory_entries,
            accepted_safety_thresholds=projection.safety_thresholds,
            accepted_byproducts=projection.byproducts,
        )

    scope_str = ", ".join(s.value for s in projection.coverage_scope) or "(none)"
    click.echo(
        f"[OK] Rebuilt accepted truth for {ingredient_id}\n"
        f"  Snapshot: {snapshot.id}\n"
        f"  Regulatory entries: {len(projection.regulatory_entries)}\n"
        f"  Safety thresholds: {len(projection.safety_thresholds)}\n"
        f"  Byproducts: {len(projection.byproducts)}\n"
        f"  Coverage scope: [{scope_str}]"
    )


# --------------------------------------------------------------------------- #
# verify-projection
# --------------------------------------------------------------------------- #
@cli.command("verify-projection")
@click.option(
    "--sample-size", default=0,
    help="Check a random sample of N ingredients (0 = all).",
)
@click.option("--json-output", "json_mode", is_flag=True, help="Output as JSON.")
def verify_projection(sample_size: int, json_mode: bool = False) -> None:
    """Verify that stored accepted truth matches re-projected truth."""
    import random

    from thedose.application.verify_projection import (
        VerificationReport,
        verify_ingredient_projection,
    )

    with session_scope() as session:
        ingredient_repo = SQLAlchemyIngredientRepository(session)
        snapshot_repo = SQLAlchemyResearchSnapshotRepository(session)

        # Load all ingredient stubs (lightweight — no child collections
        # until we call get_by_id in the verification function).
        from thedose.infrastructure.persistence.models.ingredient import (
            IngredientModel,
        )

        all_ids = [
            row.id for row in session.query(IngredientModel.id).all()
        ]

        if sample_size > 0 and sample_size < len(all_ids):
            check_ids = random.sample(all_ids, sample_size)
        else:
            check_ids = all_ids

        results = []
        for ing_id in check_ids:
            ingredient = ingredient_repo.get_by_id(ing_id)
            if ingredient is None:
                continue
            result = verify_ingredient_projection(ingredient, snapshot_repo)
            results.append(result)

    consistent = sum(1 for r in results if r.consistent)
    drifted = sum(
        1 for r in results if r.has_active_snapshot and not r.consistent
    )
    skipped = sum(1 for r in results if not r.has_active_snapshot)

    report = VerificationReport(
        total_checked=len(results),
        consistent_count=consistent,
        drifted_count=drifted,
        skipped_count=skipped,
        results=results,
    )

    if json_mode:
        click.echo(json.dumps({
            "total_checked": report.total_checked,
            "consistent": report.consistent_count,
            "drifted": report.drifted_count,
            "skipped": report.skipped_count,
            "drifted_ingredients": [
                {
                    "ingredient_id": r.ingredient_id,
                    "drifts": [
                        {"field": d.field, "stored": d.stored, "projected": d.projected}
                        for d in r.drifts
                    ],
                }
                for r in results if not r.consistent and r.has_active_snapshot
            ],
        }))
        sys.exit(1 if report.drifted_count > 0 else 0)

    click.echo(
        f"Projection verification: {report.total_checked} checked, "
        f"{report.consistent_count} consistent, "
        f"{report.drifted_count} drifted, "
        f"{report.skipped_count} skipped (no snapshot)"
    )

    if report.drifted_count > 0:
        click.echo("")
        for r in results:
            if not r.consistent and r.has_active_snapshot:
                click.echo(f"  [DRIFT] {r.ingredient_id}:")
                for d in r.drifts:
                    click.echo(f"    {d.field}:")
                    click.echo(f"      stored:    {d.stored}")
                    click.echo(f"      projected: {d.projected}")
        sys.exit(1)


# --------------------------------------------------------------------------- #
# batch-import-research
# --------------------------------------------------------------------------- #
def _run_batch_import(
    directory: Path,
    quiet: bool = False,
    allow_v1: bool = False,
    auto_verify: bool = False,
) -> dict:
    """Core batch import logic. Returns a summary dict.

    Shared between the `batch-import-research` CLI command and the
    `dry-run` command so both can consume the same structured result.

    When ``allow_v1`` is False (default), packets with schema_version
    "1.0" are skipped before validation and counted under ``skipped_v1``
    instead of being fed through the conservative-defaults rejection
    path. This prevents obsolete packets from silently consuming
    operator time while keeping the v1.0 code path available for
    deliberate deprecation-window testing.

    When ``auto_verify`` is True, each successfully imported or replaced
    packet triggers verify_sources.py for that packet's path. The helper
    defaults to False because it is also used by `dry-run`, which must stay
    fast and side-effect-free with respect to web/verification.json. The
    `batch-import-research` CLI opts in explicitly via its default-enabled
    --auto-verify flag.
    """
    files = sorted(directory.glob("*.json"))

    summary = {
        "total_files": len(files),
        "imported": 0,
        "no_op": 0,
        "rejected": 0,
        "failed": 0,
        "skipped_v1": 0,
        "verify_run": 0,
        "verify_skipped": 0,
        "errors": [],
    }

    for f in files:
        try:
            raw = json.loads(f.read_text())
        except json.JSONDecodeError as exc:
            summary["failed"] += 1
            summary["errors"].append({"file": f.name, "error": str(exc)[:120]})
            if not quiet:
                click.echo(f"  [X] {f.name}: cannot parse JSON")
            continue

        # Fail-fast on v1.0 packets unless explicitly allowed. The
        # check reads raw.schema_version, not the validated DTO, so
        # this runs before Pydantic gets to complain about anything.
        if not allow_v1 and raw.get("schema_version") == "1.0":
            summary["skipped_v1"] += 1
            if not quiet:
                click.echo(
                    f"  [-] {f.name}: skipped (schema 1.0, use --allow-v1)"
                )
            continue

        try:
            validated = validate_packet(raw)
        except (ValidationError, ValueError) as exc:
            summary["failed"] += 1
            summary["errors"].append({"file": f.name, "error": str(exc)[:120]})
            if not quiet:
                click.echo(f"  [X] {f.name}: validation failed")
            continue

        try:
            with session_scope() as session:
                use_case = ImportIngredientResearchUseCase(
                    ingredient_repo=SQLAlchemyIngredientRepository(session),
                    source_repo=SQLAlchemySourceRepository(session),
                    research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
                    research_queue_repo=SQLAlchemyResearchQueueRepository(session),
                )
                report = use_case.execute(validated)

            if report.no_op:
                summary["no_op"] += 1
                if not quiet:
                    click.echo(f"  [=] {f.name}: no-op ({report.inci_name})")
            elif report.snapshot_status == "rejected":
                summary["rejected"] += 1
                if not quiet:
                    click.echo(f"  [!] {f.name}: rejected ({report.inci_name})")
            else:
                summary["imported"] += 1
                if not quiet:
                    click.echo(f"  [+] {f.name}: imported ({report.inci_name})")
                # Post-import verify hook: skipped on no-op (nothing
                # changed) and rejected (truth wasn't promoted). For
                # imported / replaced packets, regenerate the
                # web/verification.json entry so per-source records
                # stay aligned with the imported state.
                #
                # Codex P2 (PR #9): pass the actual file path (`f`) — not
                # just `f.stem` — so verify_sources.py reads from the
                # staging dir, not from research/<stem>.json which may
                # not exist when batch-importing from /tmp/.
                if auto_verify:
                    status = _run_verify_for_packet(packet_path=f, quiet=quiet)
                    if status:
                        summary["verify_run"] += 1
                        if not quiet:
                            click.echo(f"      verify: {status}")
                    else:
                        summary["verify_skipped"] += 1
                        if not quiet:
                            click.echo("      verify: SKIPPED")
        except Exception as exc:
            summary["failed"] += 1
            summary["errors"].append({"file": f.name, "error": str(exc)[:120]})
            if not quiet:
                click.echo(f"  [X] {f.name}: {exc}")

    return summary


@cli.command("batch-import-research")
@click.argument(
    "directory",
    type=click.Path(exists=True, path_type=Path, file_okay=False),
)
@click.option("--json-output", "json_mode", is_flag=True, help="Output as JSON.")
@click.option(
    "--allow-v1/--no-allow-v1", default=False,
    help="Allow schema v1.0 packets (default: skip them).",
)
@click.option(
    "--auto-verify/--no-auto-verify",
    default=True,
    help=(
        "Run verify_sources.py for each successfully imported packet "
        "(default: enabled). Adds ~5-10s per packet but keeps "
        "web/verification.json in sync with the corpus and prevents "
        "the recurring Codex P2 finding pattern across PRs."
    ),
)
def batch_import_research(
    directory: Path,
    json_mode: bool = False,
    allow_v1: bool = False,
    auto_verify: bool = True,
) -> None:
    """Import all .json research packets in a directory.

    Each packet is processed independently with its own transaction.
    Failures in one packet do not abort the batch. Prints a summary
    at the end.

    By default, v1.0 packets are skipped with a notice (they route
    through conservative defaults to the §8.3 rejected path under
    current rules and are operationally dead weight). Pass
    ``--allow-v1`` to opt into the v1.0 code path.

    By default, web/verification.json is regenerated for each successfully
    imported packet (--auto-verify). Pass ``--no-auto-verify`` for fast
    bulk imports when you'll re-verify later.
    """
    files = sorted(directory.glob("*.json"))
    if not files:
        if json_mode:
            click.echo(json.dumps({"error": f"No .json files in {directory}"}))
        else:
            click.echo(f"[X] No .json files found in {directory}", err=True)
        sys.exit(1)

    summary = _run_batch_import(
        directory, quiet=json_mode, allow_v1=allow_v1, auto_verify=auto_verify,
    )

    if json_mode:
        click.echo(json.dumps(summary))
        sys.exit(1 if summary["failed"] > 0 else 0)

    click.echo(
        f"\nBatch complete: {summary['total_files']} files, "
        f"{summary['imported']} imported, {summary['no_op']} no-op, "
        f"{summary['rejected']} rejected, {summary['failed']} failed"
        + (f", {summary['skipped_v1']} skipped_v1" if summary['skipped_v1'] else "")
    )
    if summary["errors"]:
        click.echo("\nErrors:")
        for err in summary["errors"]:
            click.echo(f"  {err['file']}: {err['error']}")
    sys.exit(1 if summary["failed"] > 0 else 0)


# --------------------------------------------------------------------------- #
# queue
# --------------------------------------------------------------------------- #
@cli.group()
def queue() -> None:
    """Research queue operations."""


@queue.command("list")
@click.option("--status", default="pending", help="Filter by status.")
@click.option("--limit", default=50, help="Max entries to show.")
def queue_list(status: str, limit: int) -> None:
    """List research queue entries by status."""
    with session_scope() as session:
        repo = SQLAlchemyResearchQueueRepository(session)
        entries = repo.list_by_status(status, limit)

    if not entries:
        click.echo(f"No queue entries with status '{status}'.")
        return

    click.echo(f"Queue entries ({status}): {len(entries)}")
    for e in entries:
        blocked = f"  blocked_on={e.blocked_on}" if e.blocked_on else ""
        missing = f"  missing=[{', '.join(e.missing_scopes)}]" if e.missing_scopes else ""
        click.echo(
            f"  [{e.priority:3d}] {e.ingredient_id}"
            f"  attempts={e.attempt_count}{blocked}{missing}"
        )


@queue.command("priority")
@click.option("--limit", default=20, help="Max entries to show.")
def queue_priority(limit: int) -> None:
    """Show top-priority pending/blocked queue entries."""
    with session_scope() as session:
        repo = SQLAlchemyResearchQueueRepository(session)
        entries = repo.list_by_priority(limit)

    if not entries:
        click.echo("No pending/blocked queue entries.")
        return

    click.echo(f"Top {len(entries)} queue entries by priority:")
    for e in entries:
        blocked = f"  blocked_on={e.blocked_on}" if e.blocked_on else ""
        missing = f"  missing=[{', '.join(e.missing_scopes)}]" if e.missing_scopes else ""
        click.echo(
            f"  [{e.priority:3d}] {e.ingredient_id} ({e.status})"
            f"  attempts={e.attempt_count}{blocked}{missing}"
        )


@queue.command("blockers")
@click.option("--json-output", "json_mode", is_flag=True, help="Output as JSON.")
def queue_blockers(json_mode: bool = False) -> None:
    """Show blocked_on reason counts (infrastructure roadmap)."""
    with session_scope() as session:
        repo = SQLAlchemyResearchQueueRepository(session)
        counts = repo.count_by_blocked_on()

    if json_mode:
        click.echo(json.dumps(counts))
        return

    if not counts:
        click.echo("No blocked queue entries.")
        return

    click.echo("Queue blocker counts:")
    for reason, count in sorted(counts.items(), key=lambda x: -x[1]):
        click.echo(f"  {count:4d}  {reason}")


@queue.command("stats")
@click.option("--json-output", "json_mode", is_flag=True, help="Output as JSON.")
def queue_stats(json_mode: bool = False) -> None:
    """Show queue summary statistics."""
    with session_scope() as session:
        repo = SQLAlchemyResearchQueueRepository(session)
        pending = repo.list_by_status("pending", limit=10000)
        blocked = repo.list_by_status("blocked", limit=10000)
        completed = repo.list_by_status("completed", limit=10000)
        in_progress = repo.list_by_status("in_progress", limit=10000)

    stats = {
        "pending": len(pending),
        "blocked": len(blocked),
        "in_progress": len(in_progress),
        "completed": len(completed),
        "total": len(pending) + len(blocked) + len(in_progress) + len(completed),
    }

    if json_mode:
        click.echo(json.dumps(stats))
        return

    click.echo("Research queue stats:")
    for key, val in stats.items():
        click.echo(f"  {key:<14} {val}")


@queue.command("run")
@click.option("--limit", default=10, help="Max entries to process.")
@click.option("--mark-in-progress/--dry-run", default=False,
              help="Mark entries as in_progress (default: dry run).")
@click.option("--json-output", "json_mode", is_flag=True, help="Output as JSON.")
def queue_run(
    limit: int, mark_in_progress: bool, json_mode: bool = False,
) -> None:
    """Show (or claim) the next N items to research.

    By default, dry-run mode: shows what would be processed without
    changing queue state. With --mark-in-progress, transitions entries
    to in_progress so other operators know they're claimed.
    """
    claimed = 0
    entries_dict: list[dict] = []

    with session_scope() as session:
        repo = SQLAlchemyResearchQueueRepository(session)
        entries = repo.list_by_priority(limit)

        for e in entries:
            entries_dict.append({
                "ingredient_id": e.ingredient_id,
                "priority": e.priority,
                "status": e.status,
                "attempt_count": e.attempt_count,
                "blocked_on": e.blocked_on,
                "missing_scopes": e.missing_scopes,
                "failure_reason": e.failure_reason,
            })
            if mark_in_progress and e.status == "pending":
                e.status = "in_progress"
                e.last_attempted_at = datetime.now(UTC)
                repo.save(e)
                claimed += 1

    if json_mode:
        click.echo(json.dumps({
            "mode": "claiming" if mark_in_progress else "dry_run",
            "entries": entries_dict,
            "claimed": claimed,
        }))
        return

    if not entries_dict:
        click.echo("Queue is empty (no pending/blocked entries).")
        return

    mode = "CLAIMING" if mark_in_progress else "DRY RUN"
    click.echo(f"Queue run ({mode}): {len(entries_dict)} entries\n")

    for e_dict in entries_dict:
        blocked = f"  blocked_on={e_dict['blocked_on']}" if e_dict['blocked_on'] else ""
        missing = f"  missing=[{', '.join(e_dict['missing_scopes'])}]" if e_dict['missing_scopes'] else ""
        reason = f"\n    reason: {e_dict['failure_reason'][:80]}" if e_dict['failure_reason'] else ""
        click.echo(
            f"  [{e_dict['priority']:3d}] {e_dict['ingredient_id']} ({e_dict['status']})"
            f"  attempts={e_dict['attempt_count']}{blocked}{missing}{reason}"
        )

    if mark_in_progress:
        click.echo(f"\n{claimed} entries marked as in_progress.")


@queue.command("reprioritize")
def queue_reprioritize() -> None:
    """Recalculate priority for all queue entries based on product frequency."""
    from thedose.application.queue_policy import populate_product_frequency_scores

    with session_scope() as session:
        updated = populate_product_frequency_scores(session)

    click.echo(f"[OK] Reprioritized {updated} queue entries.")


@queue.command("refresh-stale")
@click.option("--threshold-days", default=540, help="Days before research is stale.")
def queue_refresh_stale(threshold_days: int) -> None:
    """Create/update queue entries for ingredients with stale research."""
    import uuid
    from datetime import UTC, datetime, timedelta

    from thedose.domain.research.entities import ResearchQueueEntry
    from thedose.infrastructure.persistence.models.ingredient import (
        IngredientModel,
    )

    cutoff = datetime.now(UTC) - timedelta(days=threshold_days)
    created = 0
    updated = 0

    with session_scope() as session:
        repo = SQLAlchemyResearchQueueRepository(session)

        stale = (
            session.query(IngredientModel)
            .filter(IngredientModel.last_researched_at < cutoff)
            .all()
        )

        for ing in stale:
            existing = repo.find_by_ingredient(ing.id)
            if existing is not None:
                if existing.status == "completed":
                    existing.status = "pending"
                    updated += 1
            else:
                entry = ResearchQueueEntry(
                    id=str(uuid.uuid4()),
                    ingredient_id=ing.id,
                    required_scopes=list(ing.coverage_scope or []),
                    missing_scopes=[],
                    priority=0,
                    status="pending",
                    blocked_on=None,
                    suggested_retrieval_method=None,
                    failure_reason="stale research",
                    attempt_count=0,
                    last_attempted_at=None,
                    product_frequency_score=0,
                    upstream_version_at_research_time=None,
                )
                repo.save(entry)
                created += 1

    click.echo(
        f"[OK] Stale refresh: {len(stale)} stale ingredients, "
        f"{created} new queue entries, {updated} reopened."
    )


# --------------------------------------------------------------------------- #
# search
# --------------------------------------------------------------------------- #
@cli.command()
@click.argument("query")
@click.option(
    "--type",
    "search_type",
    type=click.Choice(["all", "ingredients", "sources", "queue"]),
    default="all",
    help="Limit search to a specific entity type.",
)
@click.option("--limit", default=20, help="Max results per entity type.")
def search(query: str, search_type: str, limit: int) -> None:
    """Full-text search over ingredients, sources, and the research queue."""
    from thedose.infrastructure.search import (
        SearchResults,
        search_all,
        search_ingredients,
        search_queue,
        search_sources,
    )

    with session_scope() as session:
        if search_type == "all":
            results = search_all(session, query, limit)
        elif search_type == "ingredients":
            results = SearchResults(
                query=query,
                ingredients=search_ingredients(session, query, limit),
                sources=[],
                queue_entries=[],
            )
        elif search_type == "sources":
            results = SearchResults(
                query=query,
                ingredients=[],
                sources=search_sources(session, query, limit),
                queue_entries=[],
            )
        else:
            results = SearchResults(
                query=query,
                ingredients=[],
                sources=[],
                queue_entries=search_queue(session, query, limit),
            )

    click.echo(format_search_results(results))


# --------------------------------------------------------------------------- #
# generate-test-corpus
# --------------------------------------------------------------------------- #
@cli.command("generate-test-corpus")
@click.argument(
    "directory",
    type=click.Path(path_type=Path),
)
@click.option("--count", default=100, help="Number of packets to generate.")
def generate_test_corpus(directory: Path, count: int) -> None:
    """Generate synthetic research packets for benchmarking."""
    from thedose.application.benchmark import generate_corpus

    written = generate_corpus(directory, count)
    click.echo(f"[OK] Generated {written} packets in {directory}")


# --------------------------------------------------------------------------- #
# benchmark
# --------------------------------------------------------------------------- #
@cli.command()
@click.option("--corpus-size", default=100, help="Number of synthetic ingredients.")
@click.option("--json-output", "json_mode", is_flag=True, help="Output as JSON.")
@click.option(
    "--artifact-path", type=click.Path(path_type=Path), default=None,
    help="Persist benchmark summary to this file.",
)
def benchmark(
    corpus_size: int,
    json_mode: bool = False,
    artifact_path: Path | None = None,
) -> None:
    """Run performance benchmark with synthetic corpus."""
    import tempfile
    import time

    from thedose.application.benchmark import (
        BenchmarkReport,
        BenchmarkResult,
        generate_corpus,
    )

    report = BenchmarkReport(corpus_size=corpus_size)

    with tempfile.TemporaryDirectory() as tmpdir:
        corpus_dir = Path(tmpdir) / "corpus"

        # 1. Generate corpus.
        click.echo(f"Generating {corpus_size} synthetic packets...")
        t0 = time.monotonic()
        generate_corpus(corpus_dir, corpus_size)
        gen_time = time.monotonic() - t0
        report.results.append(BenchmarkResult("generate_corpus", gen_time, corpus_size))
        click.echo(f"  Generated in {gen_time:.2f}s")

        # 2. Batch import.
        click.echo("Batch importing...")
        t0 = time.monotonic()
        files = sorted(corpus_dir.glob("*.json"))
        imported = 0
        with session_scope() as session:
            for f in files:
                raw = json.loads(f.read_text())
                validated = validate_packet(raw)
                uc = ImportIngredientResearchUseCase(
                    ingredient_repo=SQLAlchemyIngredientRepository(session),
                    source_repo=SQLAlchemySourceRepository(session),
                    research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
                    research_queue_repo=SQLAlchemyResearchQueueRepository(session),
                )
                uc.execute(validated)
                imported += 1
        import_time = time.monotonic() - t0
        report.results.append(BenchmarkResult("batch_import", import_time, imported))
        click.echo(f"  Imported {imported} in {import_time:.2f}s ({import_time/imported*1000:.1f}ms/item)")

        # 3. Verify projection.
        click.echo("Verifying projections...")
        from thedose.application.verify_projection import verify_ingredient_projection

        t0 = time.monotonic()
        verified = 0
        with session_scope() as session:
            ing_repo = SQLAlchemyIngredientRepository(session)
            snap_repo = SQLAlchemyResearchSnapshotRepository(session)
            from thedose.infrastructure.persistence.models.ingredient import IngredientModel
            for row in session.query(IngredientModel.id).all():
                ing = ing_repo.get_by_id(row.id)
                if ing:
                    verify_ingredient_projection(ing, snap_repo)
                    verified += 1
        verify_time = time.monotonic() - t0
        report.results.append(BenchmarkResult("verify_projection", verify_time, verified))
        click.echo(f"  Verified {verified} in {verify_time:.2f}s ({verify_time/max(verified,1)*1000:.1f}ms/item)")

        # 4. Queue reprioritize.
        click.echo("Reprioritizing queue...")
        from thedose.application.queue_policy import populate_product_frequency_scores

        t0 = time.monotonic()
        with session_scope() as session:
            reprioritized = populate_product_frequency_scores(session)
        repri_time = time.monotonic() - t0
        report.results.append(BenchmarkResult("queue_reprioritize", repri_time, reprioritized))
        click.echo(f"  Reprioritized {reprioritized} in {repri_time:.2f}s")

        # 5. Search.
        click.echo("Running search...")
        from thedose.infrastructure.search import _fts5_available, search_all

        t0 = time.monotonic()
        with session_scope() as session:
            if _fts5_available(session):
                search_all(session, "SYNTHETIC")
        search_time = time.monotonic() - t0
        report.results.append(BenchmarkResult("search", search_time, 1))
        click.echo(f"  Search in {search_time:.2f}s")

    # Summary.
    report.total_seconds = sum(r.elapsed_seconds for r in report.results)

    summary_dict = {
        "corpus_size": corpus_size,
        "total_seconds": report.total_seconds,
        "operations": [
            {
                "operation": r.operation,
                "elapsed_seconds": r.elapsed_seconds,
                "items_processed": r.items_processed,
                "per_item_ms": r.per_item_ms,
            }
            for r in report.results
        ],
        "timestamp": datetime.now(UTC).isoformat(),
    }

    if artifact_path is not None:
        artifact_path.write_text(json.dumps(summary_dict, indent=2))

    if json_mode:
        click.echo(json.dumps(summary_dict))
        return

    click.echo(f"\nBenchmark complete ({corpus_size} ingredients):")
    click.echo(f"  {'Operation':<25} {'Time':>8} {'Per-item':>10}")
    click.echo(f"  {'-'*25} {'-'*8} {'-'*10}")
    for r in report.results:
        click.echo(
            f"  {r.operation:<25} {r.elapsed_seconds:>7.2f}s "
            f"{r.per_item_ms:>8.1f}ms"
        )
    click.echo(f"  {'TOTAL':<25} {report.total_seconds:>7.2f}s")
    if artifact_path is not None:
        click.echo(f"\nArtifact written to: {artifact_path}")


# --------------------------------------------------------------------------- #
# compare-artifacts
# --------------------------------------------------------------------------- #
@cli.command("compare-artifacts")
@click.argument(
    "baseline",
    type=click.Path(exists=True, path_type=Path, dir_okay=False),
)
@click.argument(
    "current",
    type=click.Path(exists=True, path_type=Path, dir_okay=False),
)
@click.option("--max-regression", default=0.20, type=float,
              help="Max acceptable throughput regression (default 20%).")
def compare_artifacts(
    baseline: Path, current: Path, max_regression: float = 0.20,
) -> None:
    """Diff two dry-run artifacts and flag regressions.

    Compares throughput, drift, audit errors, and blocker categories
    between a baseline run and the current run. Exits non-zero if
    throughput regresses beyond --max-regression or new errors appear.
    """
    base = json.loads(baseline.read_text())
    curr = json.loads(current.read_text())

    click.echo(f"Baseline: {baseline}")
    click.echo(f"Current:  {current}")
    click.echo()

    # --- Throughput comparison ---
    regressions: list[str] = []

    base_total = base.get("total_seconds", 0.0)
    curr_total = curr.get("total_seconds", 0.0)
    if base_total > 0:
        delta = (curr_total - base_total) / base_total
        marker = "[+]" if delta <= max_regression else "[!]"
        click.echo(f"  {marker} Total: {base_total:.2f}s → {curr_total:.2f}s ({delta:+.0%})")
        if delta > max_regression:
            regressions.append(f"total regressed by {delta:+.0%}")

    # --- Phase-level comparison ---
    base_phases = base.get("phases", {})
    curr_phases = curr.get("phases", {})
    for phase in ["batch_import", "verify_projection", "audit"]:
        b = base_phases.get(phase, {}).get("elapsed_seconds", 0.0)
        c = curr_phases.get(phase, {}).get("elapsed_seconds", 0.0)
        if b > 0:
            delta = (c - b) / b
            marker = "[+]" if delta <= max_regression else "[!]"
            click.echo(f"  {marker} {phase}: {b:.2f}s → {c:.2f}s ({delta:+.0%})")
            if delta > max_regression:
                regressions.append(f"{phase} regressed by {delta:+.0%}")

    # --- Correctness comparison ---
    base_drift = base_phases.get("verify_projection", {}).get("drifted_count", 0)
    curr_drift = curr_phases.get("verify_projection", {}).get("drifted_count", 0)
    if curr_drift > base_drift:
        regressions.append(f"drift: {base_drift} → {curr_drift}")
        click.echo(f"  [!] drift: {base_drift} → {curr_drift}")

    base_audit_err = base_phases.get("audit", {}).get("error_count", 0)
    curr_audit_err = curr_phases.get("audit", {}).get("error_count", 0)
    if curr_audit_err > base_audit_err:
        regressions.append(f"audit errors: {base_audit_err} → {curr_audit_err}")
        click.echo(f"  [!] audit errors: {base_audit_err} → {curr_audit_err}")

    # --- Rejection rate comparison ---
    base_rej = base.get("rejection_rate", 0.0)
    curr_rej = curr.get("rejection_rate", 0.0)
    if curr_rej > base_rej + 0.01:  # 1% slop
        regressions.append(f"rejection rate: {base_rej:.0%} → {curr_rej:.0%}")
        click.echo(f"  [!] rejection rate: {base_rej:.0%} → {curr_rej:.0%}")

    # --- Summary ---
    click.echo()
    if regressions:
        click.echo(f"REGRESSIONS DETECTED ({len(regressions)}):")
        for r in regressions:
            click.echo(f"  - {r}")
        sys.exit(1)
    else:
        click.echo("No regressions detected.")


# --------------------------------------------------------------------------- #
# packet-info
# --------------------------------------------------------------------------- #
@cli.command("packet-info")
@click.argument(
    "file",
    type=click.Path(exists=True, path_type=Path, dir_okay=False),
)
@click.option("--json-output", "json_mode", is_flag=True, help="Output as JSON.")
def packet_info(file: Path, json_mode: bool = False) -> None:
    """Inspect a packet and predict import outcome without DB writes.

    Shows schema version, declared scope, source count, and per-claim
    admissibility predictions. Useful for staging real packets before
    batch import to catch v1 packets or inadmissible claims early.
    """
    from thedose.application.admissibility import evaluate_claim

    try:
        raw = json.loads(file.read_text())
    except json.JSONDecodeError as exc:
        msg = f"Cannot parse JSON: {exc}"
        if json_mode:
            click.echo(json.dumps({"error": msg}))
        else:
            click.echo(f"[X] {msg}", err=True)
        sys.exit(1)

    schema_version = raw.get("schema_version", "unknown")
    ingredient = raw.get("ingredient", {})
    sources = raw.get("sources", [])
    reg_entries = raw.get("regulatory_entries", [])

    # Predict admissibility per claim.
    claim_predictions = []
    admissible_count = 0
    for i, r in enumerate(reg_entries):
        origin = r.get("support_origin", "general_knowledge")
        specificity = r.get("support_specificity", "general_reference")
        result = evaluate_claim(origin, specificity)
        if result.admissible_for_scoring:
            admissible_count += 1
        claim_predictions.append({
            "index": i,
            "jurisdiction": r.get("jurisdiction"),
            "status": r.get("status"),
            "source_id": r.get("source_id"),
            "support_origin": origin,
            "support_specificity": specificity,
            "admissible": result.admissible_for_scoring,
            "rejection_reason": result.rejection_reason,
            "inferred_authoritative": result.inferred_authoritative,
        })

    total_claims = len(reg_entries)
    predicted_outcome = (
        "rejected" if total_claims > 0 and admissible_count == 0
        else "active" if admissible_count > 0
        else "unknown"
    )

    info = {
        "file": str(file),
        "schema_version": schema_version,
        "ingredient": {
            "inci_name": ingredient.get("inci_name"),
            "cas_number": ingredient.get("cas_number"),
        },
        "declared_scope": raw.get("coverage_scope", []),
        "source_count": len(sources),
        "regulatory_entry_count": total_claims,
        "admissible_count": admissible_count,
        "predicted_outcome": predicted_outcome,
        "claim_predictions": claim_predictions,
    }

    if json_mode:
        click.echo(json.dumps(info, indent=2))
        return

    click.echo(f"Packet: {file.name}")
    click.echo(f"  Schema:    {schema_version}")
    click.echo(f"  Ingredient: {ingredient.get('inci_name')} ({ingredient.get('cas_number')})")
    click.echo(f"  Declared scope: {', '.join(info['declared_scope']) or '(none)'}")
    click.echo(f"  Sources: {len(sources)}")
    click.echo(f"  Regulatory claims: {total_claims} ({admissible_count} admissible)")
    click.echo(f"  Predicted outcome: {predicted_outcome.upper()}")

    if claim_predictions:
        click.echo("\n  Per-claim predictions:")
        for p in claim_predictions:
            marker = "[+]" if p["admissible"] else "[X]"
            click.echo(
                f"    {marker} {p['jurisdiction']} ({p['status']}) "
                f"— {p['support_origin']}/{p['support_specificity']}"
            )
            if not p["admissible"] and p["rejection_reason"]:
                click.echo(f"        → {p['rejection_reason'][:80]}")


# --------------------------------------------------------------------------- #
# dry-run
# --------------------------------------------------------------------------- #
@cli.command("dry-run")
@click.argument(
    "directory",
    type=click.Path(exists=True, path_type=Path, file_okay=False),
)
@click.option(
    "--artifact-path", type=click.Path(path_type=Path), default=None,
    help="Persist dry-run artifact to this file.",
)
@click.option(
    "--max-rejection-rate", default=0.05, type=float,
    help="Fail if rejected/total exceeds this fraction (default 0.05).",
)
@click.option(
    "--allow-v1/--no-allow-v1", default=False,
    help="Allow schema v1.0 packets (default: skip them).",
)
def dry_run(
    directory: Path,
    artifact_path: Path | None = None,
    max_rejection_rate: float = 0.05,
    allow_v1: bool = False,
) -> None:
    """Run the full operational cycle on a packet directory.

    Runs: batch-import → reprioritize → refresh-stale → verify-projection
    → audit. Returns a consolidated artifact summarizing each phase.

    Used for 1k+ corpus validation and regression detection.
    """
    import time
    from thedose.application.corpus_audit import run_corpus_audit
    from thedose.application.queue_policy import populate_product_frequency_scores
    from thedose.application.verify_projection import verify_ingredient_projection
    from thedose.infrastructure.persistence.models.ingredient import (
        IngredientModel,
    )

    artifact: dict = {
        "timestamp": datetime.now(UTC).isoformat(),
        "directory": str(directory),
        "phases": {},
    }

    # --- Phase 1: batch import ---
    click.echo("Phase 1: batch import...")
    t0 = time.monotonic()
    batch_summary = _run_batch_import(
        directory, quiet=True, allow_v1=allow_v1,
    )
    batch_time = time.monotonic() - t0
    artifact["phases"]["batch_import"] = {
        "elapsed_seconds": batch_time,
        **batch_summary,
    }
    click.echo(
        f"  {batch_summary['imported']} imported, "
        f"{batch_summary['no_op']} no-op, "
        f"{batch_summary['rejected']} rejected, "
        f"{batch_summary['failed']} failed "
        f"({batch_time:.2f}s)"
    )

    # --- Phase 2: reprioritize queue ---
    click.echo("Phase 2: reprioritize queue...")
    t0 = time.monotonic()
    with session_scope() as session:
        reprioritized = populate_product_frequency_scores(session)
    repri_time = time.monotonic() - t0
    artifact["phases"]["reprioritize"] = {
        "elapsed_seconds": repri_time,
        "entries_updated": reprioritized,
    }
    click.echo(f"  {reprioritized} entries ({repri_time:.2f}s)")

    # --- Phase 3: verify projection ---
    click.echo("Phase 3: verify projection...")
    t0 = time.monotonic()
    drifted = []
    verified = 0
    with session_scope() as session:
        ing_repo = SQLAlchemyIngredientRepository(session)
        snap_repo = SQLAlchemyResearchSnapshotRepository(session)
        for row in session.query(IngredientModel.id).all():
            ing = ing_repo.get_by_id(row.id)
            if ing:
                result = verify_ingredient_projection(ing, snap_repo)
                verified += 1
                if not result.consistent:
                    drifted.append(result.ingredient_id)
    verify_time = time.monotonic() - t0
    artifact["phases"]["verify_projection"] = {
        "elapsed_seconds": verify_time,
        "verified_count": verified,
        "drifted_count": len(drifted),
        "drifted_ingredients": drifted,
    }
    click.echo(f"  {verified} verified, {len(drifted)} drifted ({verify_time:.2f}s)")

    # --- Phase 4: audit ---
    click.echo("Phase 4: corpus audit...")
    t0 = time.monotonic()
    with session_scope() as session:
        audit_report = run_corpus_audit(session)
    audit_time = time.monotonic() - t0
    artifact["phases"]["audit"] = {
        "elapsed_seconds": audit_time,
        "error_count": audit_report.error_count,
        "warning_count": audit_report.warning_count,
        "findings": [
            {"category": f.category, "severity": f.severity, "detail": f.detail}
            for f in audit_report.findings
        ],
    }
    click.echo(
        f"  {audit_report.error_count} errors, "
        f"{audit_report.warning_count} warnings ({audit_time:.2f}s)"
    )

    # --- Summary ---
    total = batch_time + repri_time + verify_time + audit_time
    artifact["total_seconds"] = total

    # Overall pass/fail criteria. Rejection rate is a real signal at
    # 1000+ scale: 100% rejection means the corpus is structurally
    # incompatible with the current admissibility rules (e.g., all v1
    # packets) and should not silently pass. skipped_v1 packets are
    # excluded from the denominator — they were deliberately skipped,
    # not processed, so they shouldn't count toward rejection rate.
    # They DO count as a fail signal if allow_v1 is False and the
    # entire corpus is v1 (nothing processed at all).
    processed = (
        batch_summary["total_files"] - batch_summary["skipped_v1"]
    )
    rejection_rate = (
        batch_summary["rejected"] / processed if processed > 0 else 1.0
    )
    artifact["rejection_rate"] = rejection_rate
    artifact["max_rejection_rate"] = max_rejection_rate
    artifact["processed_count"] = processed

    passed = (
        batch_summary["failed"] == 0
        and len(drifted) == 0
        and audit_report.error_count == 0
        and processed > 0  # corpus wasn't entirely v1 skips
        and rejection_rate <= max_rejection_rate
    )
    artifact["passed"] = passed

    if processed == 0:
        click.echo(
            f"  [!] 0 packets processed ({batch_summary['skipped_v1']} "
            f"skipped v1, pass --allow-v1 to force)"
        )

    if rejection_rate > max_rejection_rate:
        click.echo(
            f"  [!] Rejection rate {rejection_rate:.0%} exceeds "
            f"threshold {max_rejection_rate:.0%}"
        )

    click.echo(f"\nDry run complete in {total:.2f}s: {'PASS' if passed else 'FAIL'}")

    if artifact_path is not None:
        artifact_path.write_text(json.dumps(artifact, indent=2))
        click.echo(f"Artifact: {artifact_path}")

    sys.exit(0 if passed else 1)


# --------------------------------------------------------------------------- #
# audit
# --------------------------------------------------------------------------- #
@cli.command()
@click.option("--json-output", "json_mode", is_flag=True, help="Output as JSON.")
def audit(json_mode: bool = False) -> None:
    """Run corpus quality audit checks."""
    from thedose.application.corpus_audit import run_corpus_audit

    with session_scope() as session:
        report = run_corpus_audit(session)

    if json_mode:
        click.echo(json.dumps({
            "errors": report.error_count,
            "warnings": report.warning_count,
            "findings": [
                {"category": f.category, "severity": f.severity, "detail": f.detail}
                for f in report.findings
            ],
        }))
        sys.exit(1 if report.error_count > 0 else 0)

    click.echo(
        f"Corpus audit: {report.error_count} errors, "
        f"{report.warning_count} warnings"
    )

    if report.findings:
        click.echo("")
        for f in report.findings:
            marker = "[X]" if f.severity == "error" else "[!]"
            click.echo(f"  {marker} {f.category}: {f.detail}")

    sys.exit(1 if report.error_count > 0 else 0)


if __name__ == "__main__":
    cli()
