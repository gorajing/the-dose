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
def verify_projection(sample_size: int) -> None:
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


if __name__ == "__main__":
    cli()
