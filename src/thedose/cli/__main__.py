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
def import_research(file: Path) -> None:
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
@cli.command("batch-import-research")
@click.argument(
    "directory",
    type=click.Path(exists=True, path_type=Path, file_okay=False),
)
def batch_import_research(directory: Path) -> None:
    """Import all .json research packets in a directory.

    Each packet is processed independently with its own transaction.
    Failures in one packet do not abort the batch. Prints a summary
    at the end.
    """
    files = sorted(directory.glob("*.json"))
    if not files:
        click.echo(f"[X] No .json files found in {directory}", err=True)
        sys.exit(1)

    imported = 0
    no_op = 0
    rejected = 0
    failed = 0
    errors: list[tuple[str, str]] = []

    for f in files:
        try:
            raw = json.loads(f.read_text())
            validated = validate_packet(raw)
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            failed += 1
            errors.append((f.name, str(exc)[:120]))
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
                no_op += 1
                click.echo(f"  [=] {f.name}: no-op ({report.inci_name})")
            elif report.snapshot_status == "rejected":
                rejected += 1
                click.echo(f"  [!] {f.name}: rejected ({report.inci_name})")
            else:
                imported += 1
                click.echo(f"  [+] {f.name}: imported ({report.inci_name})")
        except Exception as exc:
            failed += 1
            errors.append((f.name, str(exc)[:120]))
            click.echo(f"  [X] {f.name}: {exc}")

    click.echo(
        f"\nBatch complete: {len(files)} files, "
        f"{imported} imported, {no_op} no-op, "
        f"{rejected} rejected, {failed} failed"
    )
    if errors:
        click.echo("\nErrors:")
        for name, msg in errors:
            click.echo(f"  {name}: {msg}")
    sys.exit(1 if failed > 0 else 0)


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
def queue_run(limit: int, mark_in_progress: bool) -> None:
    """Show (or claim) the next N items to research.

    By default, dry-run mode: shows what would be processed without
    changing queue state. With --mark-in-progress, transitions entries
    to in_progress so other operators know they're claimed.
    """
    from datetime import UTC, datetime

    with session_scope() as session:
        repo = SQLAlchemyResearchQueueRepository(session)
        entries = repo.list_by_priority(limit)

        if not entries:
            click.echo("Queue is empty (no pending/blocked entries).")
            return

        mode = "CLAIMING" if mark_in_progress else "DRY RUN"
        click.echo(f"Queue run ({mode}): {len(entries)} entries\n")

        for e in entries:
            blocked = f"  blocked_on={e.blocked_on}" if e.blocked_on else ""
            missing = f"  missing=[{', '.join(e.missing_scopes)}]" if e.missing_scopes else ""
            reason = f"\n    reason: {e.failure_reason[:80]}" if e.failure_reason else ""
            click.echo(
                f"  [{e.priority:3d}] {e.ingredient_id} ({e.status})"
                f"  attempts={e.attempt_count}{blocked}{missing}{reason}"
            )

            if mark_in_progress and e.status == "pending":
                e.status = "in_progress"
                e.last_attempted_at = datetime.now(UTC)
                repo.save(e)

    if mark_in_progress:
        claimed = sum(1 for e in entries if e.status == "pending")
        click.echo(f"\n{claimed} entries marked as in_progress.")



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
def benchmark(corpus_size: int) -> None:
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
    click.echo(f"\nBenchmark complete ({corpus_size} ingredients):")
    click.echo(f"  {'Operation':<25} {'Time':>8} {'Per-item':>10}")
    click.echo(f"  {'-'*25} {'-'*8} {'-'*10}")
    for r in report.results:
        click.echo(
            f"  {r.operation:<25} {r.elapsed_seconds:>7.2f}s "
            f"{r.per_item_ms:>8.1f}ms"
        )
    click.echo(f"  {'TOTAL':<25} {report.total_seconds:>7.2f}s")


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
