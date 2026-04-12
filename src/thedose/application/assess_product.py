"""AssessProductUseCase -- orchestrates product safety assessment.

Coordinates domain scoring through port interfaces.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from thedose.application.ports.repositories import (
    AssessmentRepository,
    IngredientRepository,
    ProductRepository,
    ResearchSnapshotRepository,
    SourceRepository,
)
from thedose.application.readiness import (
    DEFAULT_REQUIRED_SCOPE,
    STALE_THRESHOLD,
)
from thedose.domain.assessments.entities import SafetyAssessment
from thedose.domain.ingredients.entities import Ingredient
from thedose.domain.ingredients.value_objects import ResearchScope
from thedose.domain.products.entities import Product
from thedose.domain.scoring.engine import assess_product
from thedose.domain.sources.entities import AuthorityLevel


# --------------------------------------------------------------------------- #
# ReadinessReport support classes
# --------------------------------------------------------------------------- #
@dataclass
class BlockingReason:
    """A reason that blocks assessment from proceeding."""

    ingredient_id: str
    ingredient_name: str
    reason: str
    missing_scopes: list[str] | None = None  # populated for coverage_incomplete


@dataclass
class WarningReason:
    """A non-blocking concern about data quality."""

    ingredient_id: str
    ingredient_name: str
    reason: str


@dataclass
class ReadinessReport:
    """Report on whether a product is ready for safety assessment."""

    product_id: str
    ready: bool
    blocking_reasons: list[BlockingReason] = field(default_factory=list)
    warning_reasons: list[WarningReason] = field(default_factory=list)
    estimated_outcome: str | None = None
    message: str = ""


# --------------------------------------------------------------------------- #
# NotReadyError
# --------------------------------------------------------------------------- #
class NotReadyError(Exception):
    """Raised by AssessProductUseCase.execute when blocking readiness issues exist.

    Carries the full ReadinessReport so callers (CLI) can display
    blocking reasons without issuing a second query.
    """

    def __init__(self, product_id: str, report: ReadinessReport) -> None:
        self.product_id = product_id
        self.report = report
        super().__init__(
            f"Product {product_id} is not ready for assessment: "
            f"{len(report.blocking_reasons)} blocking issues"
        )


# --------------------------------------------------------------------------- #
# Use case
# --------------------------------------------------------------------------- #
class AssessProductUseCase:
    """Orchestrates product safety assessment through port interfaces."""

    def __init__(
        self,
        product_repo: ProductRepository,
        ingredient_repo: IngredientRepository,
        assessment_repo: AssessmentRepository,
        source_repo: SourceRepository,
        research_snapshot_repo: ResearchSnapshotRepository | None = None,
    ) -> None:
        self._product_repo = product_repo
        self._ingredient_repo = ingredient_repo
        self._assessment_repo = assessment_repo
        self._source_repo = source_repo
        self._research_snapshot_repo = research_snapshot_repo

    # ------------------------------------------------------------------ #
    # check_readiness
    # ------------------------------------------------------------------ #
    def check_readiness(
        self,
        product_id: str,
        required_scope: frozenset[ResearchScope] | None = None,
        stale_threshold: timedelta | None = None,
    ) -> ReadinessReport:
        """Check whether a product is ready for safety assessment.

        Returns a ReadinessReport with blocking/warning reasons and an
        estimated outcome. ``required_scope`` and ``stale_threshold``
        override the module-level defaults for testability.
        """
        product = self._product_repo.get_by_id(product_id)
        if product is None:
            raise ValueError(f"Product '{product_id}' not found")

        ingredients_by_id: dict[str, Ingredient | None] = {
            pi.ingredient_id: self._ingredient_repo.get_by_id(pi.ingredient_id)
            for pi in product.ingredients
        }

        return self._evaluate_readiness(
            product=product,
            ingredients_by_id=ingredients_by_id,
            required_scope=required_scope or DEFAULT_REQUIRED_SCOPE,
            stale_threshold=stale_threshold or STALE_THRESHOLD,
        )

    # ------------------------------------------------------------------ #
    # _evaluate_readiness -- single source of truth for the policy matrix
    # ------------------------------------------------------------------ #
    def _evaluate_readiness(
        self,
        product: Product,
        ingredients_by_id: dict[str, Ingredient | None],
        required_scope: frozenset[ResearchScope],
        stale_threshold: timedelta,
    ) -> ReadinessReport:
        """Run the 5-step readiness rule set against loaded data.

        Called by both ``check_readiness`` (for status display) and
        ``execute`` (for enforcement gate). Accepts already-loaded
        ingredients to avoid double-querying the repo.

        Rule set:
            1. ingredient_unknown (blocking)
            2. no_research_imported (blocking, coverage_scope empty)
            3. coverage_incomplete (blocking, missing required scopes)
            4. research_stale (warning, older than stale_threshold)
            5. no_regulatory_data (defensive warning)
        """
        now = datetime.now(UTC)
        blocking: list[BlockingReason] = []
        warnings: list[WarningReason] = []

        for pi in product.ingredients:
            ingredient = ingredients_by_id.get(pi.ingredient_id)

            # --- Rule 1: ingredient_unknown ---
            if ingredient is None:
                blocking.append(
                    BlockingReason(
                        ingredient_id=pi.ingredient_id,
                        ingredient_name="<unknown>",
                        reason="ingredient_unknown",
                    )
                )
                continue

            # --- Rule 2: no_research_imported ---
            if not ingredient.coverage_scope:
                blocking.append(
                    BlockingReason(
                        ingredient_id=ingredient.id,
                        ingredient_name=str(ingredient.inci_name),
                        reason="no_research_imported",
                    )
                )
                continue

            # --- Rule 3: coverage_incomplete ---
            # Tranche 3 coverage-tier policy: partial coverage is a
            # warning, not a blocker. At 1000+ ingredients, many will
            # have only one of cosing/cir. Blocking on partial coverage
            # would prevent assessment of entire products. Only
            # no_research_imported (zero scopes) blocks.
            covered = set(ingredient.coverage_scope)
            missing = required_scope - covered
            if missing:
                missing_names = sorted(s.value for s in missing)
                warnings.append(
                    WarningReason(
                        ingredient_id=ingredient.id,
                        ingredient_name=str(ingredient.inci_name),
                        reason="coverage_incomplete",
                    )
                )

            # --- Rule 4: research_stale (warning) ---
            if (
                ingredient.last_researched_at is not None
                and now - ingredient.last_researched_at > stale_threshold
            ):
                warnings.append(
                    WarningReason(
                        ingredient_id=ingredient.id,
                        ingredient_name=str(ingredient.inci_name),
                        reason="research_stale",
                    )
                )

            # --- Rule 5: no_regulatory_data (defensive warning) ---
            if not ingredient.regulatory_entries:
                warnings.append(
                    WarningReason(
                        ingredient_id=ingredient.id,
                        ingredient_name=str(ingredient.inci_name),
                        reason="no_regulatory_data",
                    )
                )

        ready = len(blocking) == 0

        # Estimated outcome: a human-readable hint, not rule-matrix-critical.
        # When many ingredients have warnings, hint at likely INSUFFICIENT_DATA.
        estimated_outcome: str | None = None
        total_ingredients = len(product.ingredients)
        if ready and total_ingredients > 0:
            warning_ingredient_ids = {w.ingredient_id for w in warnings}
            warning_ratio = len(warning_ingredient_ids) / total_ingredients
            if warning_ratio > 0.3:
                estimated_outcome = "likely INSUFFICIENT_DATA"

        message = _build_readiness_message(
            ready=ready,
            blocking_reasons=blocking,
            warning_reasons=warnings,
            estimated_outcome=estimated_outcome,
            total_ingredients=total_ingredients,
        )

        return ReadinessReport(
            product_id=product.id,
            ready=ready,
            blocking_reasons=blocking,
            warning_reasons=warnings,
            estimated_outcome=estimated_outcome,
            message=message,
        )

    # ------------------------------------------------------------------ #
    # execute
    # ------------------------------------------------------------------ #
    def execute(self, product_id: str) -> SafetyAssessment:
        """Run full safety assessment on a product.

        1. Loads the product and all its ingredients.
        2. Enforces the readiness gate -- raises NotReadyError if blocked.
        3. Delegates scoring to the domain engine.
        4. Resolves authoritative_source_count from source_repo.
        5. Saves and returns the assessment.
        """
        product = self._product_repo.get_by_id(product_id)
        if product is None:
            raise ValueError(f"Product '{product_id}' not found")

        # Load all ingredients once, into a dict keyed by id. This dict
        # is reused by both the readiness gate and the scoring call.
        ingredients_by_id: dict[str, Ingredient | None] = {
            pi.ingredient_id: self._ingredient_repo.get_by_id(pi.ingredient_id)
            for pi in product.ingredients
        }

        # --- Enforcement: refuse to assess if blocking readiness issues exist.
        # This closes the "CLI bypasses the readiness gate" integrity hole.
        readiness_report = self._evaluate_readiness(
            product=product,
            ingredients_by_id=ingredients_by_id,
            required_scope=DEFAULT_REQUIRED_SCOPE,
            stale_threshold=STALE_THRESHOLD,
        )
        if not readiness_report.ready:
            raise NotReadyError(product_id, readiness_report)

        # At this point, every ingredient in the product is known to be
        # present in the repo (rule 1 passed) -- so the dict values are
        # non-None. Extract into the list form the scoring engine expects.
        ingredients: list[Ingredient] = []
        for pi in product.ingredients:
            ingredient = ingredients_by_id[pi.ingredient_id]
            if ingredient is None:
                raise RuntimeError(
                    f"Invariant violation: ingredient {pi.ingredient_id!r} should "
                    f"have been caught by _evaluate_readiness rule 1 "
                    f"(ingredient_unknown). This indicates a bug in the readiness "
                    f"gate, not a normal runtime condition."
                )
            ingredients.append(ingredient)

        # Run domain scoring engine (preserved verbatim).
        assessment = assess_product(product=product, ingredients=ingredients)

        # Pin per-ingredient research versions (spec §5.7).
        if self._research_snapshot_repo is not None:
            versions: dict[str, str] = {}
            for ing in ingredients:
                snap = self._research_snapshot_repo.find_active_by_ingredient(
                    ing.id
                )
                if snap is not None:
                    versions[ing.id] = snap.id
            if versions:
                assessment.ingredient_research_versions = versions

        # Resolve authoritative_source_count (preserved verbatim).
        authoritative_count = 0
        for source_id in assessment.source_ids:
            source = self._source_repo.get_by_id(source_id)
            if source is not None and source.authority_level in (
                AuthorityLevel.regulatory,
                AuthorityLevel.peer_reviewed,
            ):
                authoritative_count += 1
        assessment.trust_metadata.authoritative_source_count = authoritative_count

        # Persist (preserved verbatim).
        self._assessment_repo.save(assessment)

        return assessment


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _build_readiness_message(
    *,
    ready: bool,
    blocking_reasons: list[BlockingReason],
    warning_reasons: list[WarningReason],
    estimated_outcome: str | None,
    total_ingredients: int,
) -> str:
    """Build a human-readable readiness message."""
    parts: list[str] = []

    if ready:
        parts.append(f"Product is ready for assessment ({total_ingredients} ingredients).")
    else:
        parts.append(
            f"Product is NOT ready for assessment. "
            f"{len(blocking_reasons)} blocking issue(s) found."
        )

    if blocking_reasons:
        blockers = ", ".join(
            f"{br.ingredient_name} ({br.reason})" for br in blocking_reasons
        )
        parts.append(f"Blockers: {blockers}.")

    if warning_reasons:
        warnings = ", ".join(
            f"{wr.ingredient_name} ({wr.reason})" for wr in warning_reasons
        )
        parts.append(f"Warnings: {warnings}.")

    if estimated_outcome:
        parts.append(f"Estimated outcome: {estimated_outcome}.")

    return " ".join(parts)
