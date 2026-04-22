"""Top-level scoring engine that ties the 5 dimensions into a SafetyAssessment.

Pure functions -- ZERO framework imports (no SQLAlchemy, no Pydantic).
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

from thedose.domain.assessments.entities import (
    AssessmentStatus,
    FlagType,
    IngredientFlag,
    ProductFlag,
    SafetyAssessment,
    TrustMetadata,
)
from thedose.domain.ingredients.entities import Ingredient
from thedose.domain.products.entities import Product, ProductIngredient
from thedose.domain.products.value_objects import ConcentrationMethod
from thedose.domain.scoring.confidence import calculate_confidence
from thedose.domain.scoring.dimensions import (
    JURISDICTIONS_TOTAL,
    DimensionResult,
    assess_byproduct_risk,
    assess_data_sufficiency,
    assess_dose_safety,
    assess_evidence_recency,
    assess_regulatory_consensus,
)
from thedose.domain.scoring.tiers import synthesize_tier

ALGORITHM_VERSION: str = "1.0"

# Freshness status ordering (worst to best)
_FRESHNESS_ORDER: dict[str, int] = {
    "stale": 0,
    "aging": 1,
    "current": 2,
}

# Recency labels that map to freshness status strings
_RECENCY_LABEL_TO_FRESHNESS: dict[str, str] = {
    "current": "current",
    "aging": "aging",
    "stale": "stale",
    "no_assessment": "stale",  # no dates counts as stale
}


def assess_product(
    product: Product,
    ingredients: list[Ingredient],
    reference_date: date | None = None,
) -> SafetyAssessment:
    """Run the full scoring engine on a product and its ingredients.

    1. Validates no ingredient is a stub.
    2. Runs all 5 dimensions per ingredient.
    3. Collects flags and trust metadata intermediates.
    4. Synthesizes tier, calculates confidence, assembles TrustMetadata.
    5. Returns a SafetyAssessment with status=DRAFT.
    """
    if reference_date is None:
        reference_date = date.today()

    # Build ingredient lookup
    ingredient_map: dict[str, Ingredient] = {ing.id: ing for ing in ingredients}

    # --- Readiness gate ---
    for ing in ingredients:
        if ing.is_stub:
            raise ValueError(
                f"Ingredient '{ing.id}' is a stub (lookup not completed). "
                "All ingredients must be fully researched before assessment."
            )

    # --- Per-ingredient scoring ---
    all_flags: list[IngredientFlag] = []
    all_dimension_results: list[DimensionResult] = []
    all_source_ids: set[str] = set()
    all_jurisdiction_names: set[str] = set()
    all_concentration_methods: list[ConcentrationMethod] = []
    freshness_labels: list[str] = []
    total_regulatory_claims = 0
    inferred_regulatory_claims = 0

    # Track weight-based coverage
    total_weight = 0.0
    adequate_weight = 0.0

    for pi in product.ingredients:
        ing = ingredient_map.get(pi.ingredient_id)
        if ing is None:
            raise ValueError(
                f"Ingredient '{pi.ingredient_id}' referenced by product but not supplied. "
                "All product ingredients must be provided to the scoring engine."
            )

        # Collect source_ids from ingredient data
        for re_entry in ing.regulatory_entries:
            all_source_ids.add(re_entry.source_id)
            all_jurisdiction_names.add(re_entry.jurisdiction.value)
            total_regulatory_claims += 1
            if re_entry.inferred_authoritative:
                inferred_regulatory_claims += 1
        for th in ing.safety_thresholds:
            all_source_ids.add(th.source_id)
        for bp in ing.byproducts:
            all_source_ids.add(bp.source_id)

        # Collect concentration method
        all_concentration_methods.append(pi.concentration_method)

        # Use midpoint of concentration range as weight proxy
        weight = pi.concentration.midpoint if pi.concentration.midpoint > 0 else 0.01
        total_weight += weight

        # Run all 5 dimensions
        d1 = assess_data_sufficiency(ing)
        d2 = assess_dose_safety(ing, pi.concentration, product.product_type)
        d3 = assess_regulatory_consensus(ing)
        d4 = assess_byproduct_risk(ing)
        d5 = assess_evidence_recency(ing, reference_date=reference_date)

        results = [d1, d2, d3, d4, d5]
        all_dimension_results.extend(results)

        # Collect flags
        for r in results:
            all_flags.extend(r.flags)

        # Data adequacy: data_sufficiency score >= 0.7 means adequate
        if d1.score >= 0.7:
            adequate_weight += weight

        # Track freshness
        freshness = _RECENCY_LABEL_TO_FRESHNESS.get(d5.label, "stale")
        freshness_labels.append(freshness)

        # Tranche 3: snapshot-age staleness flag. If the research
        # hasn't been refreshed in 18+ months, flag it separately
        # from evidence_recency (which checks assessment_date).
        if ing.last_researched_at is not None:
            from datetime import timedelta, timezone
            researched = ing.last_researched_at
            if researched.tzinfo is None:
                researched = researched.replace(tzinfo=timezone.utc)
            research_age = datetime.now(UTC) - researched
            if research_age > timedelta(days=540):
                all_flags.append(IngredientFlag(
                    ingredient_id=ing.id,
                    flag_type=FlagType.stale_snapshot,
                    explanation=(
                        f"Research is {research_age.days} days old "
                        f"(threshold: 540 days)."
                    ),
                ))

    # --- Aggregate metrics ---
    weight_coverage = adequate_weight / total_weight if total_weight > 0 else 0.0
    max_jurisdictions = len(all_jurisdiction_names)

    # Worst freshness
    if freshness_labels:
        worst_freshness = min(
            freshness_labels, key=lambda f: _FRESHNESS_ORDER.get(f, 0)
        )
    else:
        worst_freshness = "stale"

    # --- Synthesize tier ---
    # Per-ingredient check: VERIFIED_SAFE requires every ingredient to have
    # sufficient jurisdiction coverage, not just the aggregate product level.
    # This is derived from whether any ingredient produced a LIMITED_JURISDICTION_COVERAGE flag.
    has_limited_jurisdiction = any(
        f.flag_type == FlagType.limited_jurisdiction_coverage for f in all_flags
    )
    tier = synthesize_tier(
        flags=all_flags,
        ingredient_weight_data_coverage=weight_coverage,
        has_limited_jurisdiction=has_limited_jurisdiction,
    )

    # --- Calculate confidence ---
    inferred_ratio = (
        inferred_regulatory_claims / total_regulatory_claims
        if total_regulatory_claims > 0
        else 0.0
    )
    confidence = calculate_confidence(
        weight_with_adequate_data=weight_coverage,
        concentration_methods=all_concentration_methods,
        inferred_authoritative_ratio=inferred_ratio,
    )

    # --- Product-level flags (Tranche 3) ---
    product_flags: list[ProductFlag] = []
    if inferred_ratio > 0.5:
        product_flags.append(ProductFlag(
            flag_type=FlagType.high_inferred_ratio,
            explanation=(
                f"{inferred_regulatory_claims}/{total_regulatory_claims} "
                f"regulatory claims are inferred-authoritative "
                f"({inferred_ratio:.0%}). Confidence capped at MODERATE."
            ),
        ))

    # --- Assemble trust metadata ---
    jurisdiction_names_sorted = sorted(all_jurisdiction_names)
    all_known_jurisdictions = {"cosing", "cir", "sccs", "fda", "prop65"}
    missing_jurisdictions = sorted(all_known_jurisdictions - all_jurisdiction_names)

    if missing_jurisdictions:
        scope_note = (
            f"Based on {max_jurisdictions}/{JURISDICTIONS_TOTAL} jurisdictions "
            f"({', '.join(jurisdiction_names_sorted)}). "
            f"{', '.join(missing_jurisdictions)} data not yet available."
        )
    else:
        scope_note = f"All {JURISDICTIONS_TOTAL} jurisdictions checked."

    trust_metadata = TrustMetadata(
        data_coverage_percent=weight_coverage * 100,
        jurisdictions_checked=max_jurisdictions,
        jurisdictions_total=JURISDICTIONS_TOTAL,
        source_count=len(all_source_ids),
        authoritative_source_count=None,  # Resolved by use case layer
        freshness_status=worst_freshness,
        assessment_scope_note=scope_note,
    )

    # --- Build and return SafetyAssessment ---
    sorted_source_ids = sorted(all_source_ids)

    return SafetyAssessment(
        id=str(uuid.uuid4()),
        product_id=product.id,
        assessment_date=datetime.now(UTC),
        algorithm_version=ALGORITHM_VERSION,
        composite_tier=tier,
        confidence_level=confidence,
        trust_metadata=trust_metadata,
        ingredient_flags=all_flags,
        product_flags=product_flags,
        status=AssessmentStatus.draft,
        source_ids=sorted_source_ids,
    )
