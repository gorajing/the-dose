"""AssessProductUseCase -- orchestrates product safety assessment.

Coordinates domain scoring through port interfaces.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from thedose.application.ports.repositories import (
    AssessmentRepository,
    IngredientRepository,
    ProductRepository,
    SourceRepository,
)
from thedose.domain.assessments.entities import SafetyAssessment
from thedose.domain.ingredients.entities import EvidenceQuality, Ingredient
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


@dataclass
class WarningReason:
    """A non-blocking concern about data quality."""

    ingredient_id: str
    ingredient_name: str
    reason: str


@dataclass
class ReadinessReport:
    """Report on whether a product is ready for safety assessment."""

    ready: bool
    blocking_reasons: list[BlockingReason] = field(default_factory=list)
    warning_reasons: list[WarningReason] = field(default_factory=list)
    estimated_outcome: str | None = None
    message: str = ""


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
    ) -> None:
        self._product_repo = product_repo
        self._ingredient_repo = ingredient_repo
        self._assessment_repo = assessment_repo
        self._source_repo = source_repo

    # ------------------------------------------------------------------ #
    # check_readiness
    # ------------------------------------------------------------------ #
    def check_readiness(self, product_id: str) -> ReadinessReport:
        """Check whether a product is ready for safety assessment.

        Returns a ReadinessReport with blocking/warning reasons and an
        estimated outcome.
        """
        product = self._product_repo.get_by_id(product_id)
        if product is None:
            raise ValueError(f"Product '{product_id}' not found")

        blocking_reasons: list[BlockingReason] = []
        warning_reasons: list[WarningReason] = []
        ingredients_with_warnings: int = 0
        total_ingredients: int = len(product.ingredients)

        for pi in product.ingredients:
            ingredient = self._ingredient_repo.get_by_id(pi.ingredient_id)

            # --- Blocking: ingredient not found ---
            if ingredient is None:
                blocking_reasons.append(
                    BlockingReason(
                        ingredient_id=pi.ingredient_id,
                        ingredient_name=pi.ingredient_id,
                        reason="lookup_not_attempted",
                    )
                )
                continue

            # --- Blocking: ingredient is a stub ---
            if ingredient.is_stub:
                blocking_reasons.append(
                    BlockingReason(
                        ingredient_id=ingredient.id,
                        ingredient_name=str(ingredient.inci_name),
                        reason="lookup_not_completed",
                    )
                )
                continue

            # --- Warnings for existing, non-stub ingredients ---
            has_warning = False

            if not ingredient.regulatory_entries:
                warning_reasons.append(
                    WarningReason(
                        ingredient_id=ingredient.id,
                        ingredient_name=str(ingredient.inci_name),
                        reason="no_regulatory_data",
                    )
                )
                has_warning = True

            if ingredient.get_threshold_for(product.product_type) is None:
                warning_reasons.append(
                    WarningReason(
                        ingredient_id=ingredient.id,
                        ingredient_name=str(ingredient.inci_name),
                        reason="no_threshold",
                    )
                )
                has_warning = True

            if ingredient.evidence_quality in (EvidenceQuality.none, EvidenceQuality.limited):
                warning_reasons.append(
                    WarningReason(
                        ingredient_id=ingredient.id,
                        ingredient_name=str(ingredient.inci_name),
                        reason="limited_evidence",
                    )
                )
                has_warning = True

            if has_warning:
                ingredients_with_warnings += 1

        ready = len(blocking_reasons) == 0

        # Estimate outcome
        estimated_outcome: str | None = None
        if ready and total_ingredients > 0:
            warning_ratio = ingredients_with_warnings / total_ingredients
            if warning_ratio > 0.3:
                estimated_outcome = "likely INSUFFICIENT_DATA"

        # Build human-readable message
        message = _build_readiness_message(
            ready=ready,
            blocking_reasons=blocking_reasons,
            warning_reasons=warning_reasons,
            estimated_outcome=estimated_outcome,
            total_ingredients=total_ingredients,
        )

        return ReadinessReport(
            ready=ready,
            blocking_reasons=blocking_reasons,
            warning_reasons=warning_reasons,
            estimated_outcome=estimated_outcome,
            message=message,
        )

    # ------------------------------------------------------------------ #
    # execute
    # ------------------------------------------------------------------ #
    def execute(self, product_id: str) -> SafetyAssessment:
        """Run full safety assessment on a product.

        1. Loads the product and all its ingredients.
        2. Delegates scoring to the domain engine.
        3. Resolves authoritative_source_count from source_repo.
        4. Saves and returns the assessment.
        """
        product = self._product_repo.get_by_id(product_id)
        if product is None:
            raise ValueError(f"Product '{product_id}' not found")

        # Load all ingredients
        ingredients: list[Ingredient] = []
        for pi in product.ingredients:
            ingredient = self._ingredient_repo.get_by_id(pi.ingredient_id)
            if ingredient is None:
                raise ValueError(
                    f"Ingredient '{pi.ingredient_id}' not found in repository"
                )
            ingredients.append(ingredient)

        # Run domain scoring engine
        assessment = assess_product(product=product, ingredients=ingredients)

        # Resolve authoritative_source_count
        authoritative_count = 0
        for source_id in assessment.source_ids:
            source = self._source_repo.get_by_id(source_id)
            if source is not None and source.authority_level in (
                AuthorityLevel.regulatory,
                AuthorityLevel.peer_reviewed,
            ):
                authoritative_count += 1
        assessment.trust_metadata.authoritative_source_count = authoritative_count

        # Persist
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
