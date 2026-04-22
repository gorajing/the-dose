"""Research queue policy: blocker taxonomy, classification, and priority.

Typed blocker reasons, an explicit classifier at failure origin, and
a deterministic priority function so the queue can answer "what should
I research next?" rather than just "what failed?"
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from thedose.domain.research.entities import (
    SnapshotByproduct,
    SnapshotRegulatoryEntry,
    SnapshotSafetyThreshold,
)
from thedose.infrastructure.persistence.models.product import (
    ProductIngredientModel,
)
from thedose.infrastructure.persistence.models.research_queue import (
    ResearchQueueModel,
)


# --------------------------------------------------------------------------- #
# Blocker taxonomy
# --------------------------------------------------------------------------- #
# Stable enum-like constants, not ad hoc strings. Importer and research
# workflow should write these, not free-form text.
class BlockerReason:
    SOURCE_UNREACHABLE = "source_unreachable"
    JS_SPA_BLOCKED = "js_spa_blocked"
    CAPTCHA_AUTH_WALL = "captcha_auth_wall"
    AMBIGUOUS_SOURCE = "ambiguous_source"
    MISSING_INGREDIENT_SPECIFIC = "missing_ingredient_specific_evidence"
    CONFLICTING_SOURCES = "conflicting_sources"
    PDF_DOWNLOAD_TIMEOUT = "pdf_download_timeout"
    RATE_LIMITED = "rate_limited"

    ALL = frozenset({
        SOURCE_UNREACHABLE,
        JS_SPA_BLOCKED,
        CAPTCHA_AUTH_WALL,
        AMBIGUOUS_SOURCE,
        MISSING_INGREDIENT_SPECIFIC,
        CONFLICTING_SOURCES,
        PDF_DOWNLOAD_TIMEOUT,
        RATE_LIMITED,
    })


# --------------------------------------------------------------------------- #
# Blocker classification (explicit, not heuristic text-matching)
# --------------------------------------------------------------------------- #
def classify_admissibility_rejection(
    support_origin: str,
    support_specificity: str,
) -> str | None:
    """Return the blocker reason for an inadmissible claim.

    Direct mapping from the admissibility rule matrix — no text
    parsing. Returns None if the claim was admissible or the
    combination doesn't map to a known blocker.
    """
    # Rule matrix from admissibility.py §7:
    #   directly_stated + ingredient_specific → ADMISSIBLE
    #   regulatory_inference + ingredient_specific → ADMISSIBLE_INFERRED
    #   * + general_reference → MISSING_INGREDIENT_SPECIFIC
    #   * + class_specific → MISSING_INGREDIENT_SPECIFIC
    #   secondary_reference + * → MISSING_INGREDIENT_SPECIFIC
    #   general_knowledge + * → MISSING_INGREDIENT_SPECIFIC
    if support_origin in ("directly_stated", "regulatory_inference"):
        if support_specificity == "ingredient_specific":
            return None  # admissible
        return BlockerReason.MISSING_INGREDIENT_SPECIFIC
    if support_origin == "secondary_reference":
        return BlockerReason.MISSING_INGREDIENT_SPECIFIC
    if support_origin == "general_knowledge":
        return BlockerReason.MISSING_INGREDIENT_SPECIFIC
    return BlockerReason.AMBIGUOUS_SOURCE


def classify_batch_blocker(
    regulatory: list[SnapshotRegulatoryEntry],
    thresholds: list[SnapshotSafetyThreshold],
    byproducts: list[SnapshotByproduct],
) -> str | None:
    """Return the dominant blocker for a batch of inadmissible claims.

    If all claims share the same blocker reason, return it. Otherwise
    return AMBIGUOUS_SOURCE to indicate mixed failure modes.
    """
    blockers: set[str] = set()
    for claim in [*regulatory, *thresholds, *byproducts]:
        if claim.admissible_for_scoring:
            continue
        b = classify_admissibility_rejection(
            claim.support_origin, claim.support_specificity,
        )
        if b:
            blockers.add(b)

    if not blockers:
        return None
    if len(blockers) == 1:
        return next(iter(blockers))
    return BlockerReason.AMBIGUOUS_SOURCE


# --------------------------------------------------------------------------- #
# Priority calculation
# --------------------------------------------------------------------------- #
def calculate_priority(
    product_frequency_score: int,
    attempt_count: int,
    has_missing_scopes: bool,
) -> int:
    """Deterministic priority score for queue ordering.

    Higher = research sooner. Favors:
    - Ingredients used in more products (product_frequency_score)
    - Ingredients with fewer failed attempts (diminishing returns)
    - Ingredients with missing scopes (active gaps)
    """
    base = product_frequency_score * 10
    attempt_penalty = min(attempt_count * 5, 50)  # cap penalty at 50
    scope_bonus = 20 if has_missing_scopes else 0
    return max(base - attempt_penalty + scope_bonus, 0)


# --------------------------------------------------------------------------- #
# Product frequency score population
# --------------------------------------------------------------------------- #
def populate_product_frequency_scores(session: Session) -> int:
    """Update product_frequency_score on all queue entries.

    Counts how many products use each ingredient and writes the
    count to the queue entry. Returns number of entries updated.
    """
    from sqlalchemy import func

    # Count products per ingredient.
    freq_query = (
        session.query(
            ProductIngredientModel.ingredient_id,
            func.count(ProductIngredientModel.product_id).label("freq"),
        )
        .group_by(ProductIngredientModel.ingredient_id)
        .all()
    )
    freq_map = {row.ingredient_id: row.freq for row in freq_query}

    entries = session.query(ResearchQueueModel).all()
    updated = 0
    for entry in entries:
        freq = freq_map.get(entry.ingredient_id, 0)
        new_priority = calculate_priority(
            product_frequency_score=freq,
            attempt_count=entry.attempt_count,
            has_missing_scopes=bool(entry.missing_scopes),
        )
        if entry.product_frequency_score != freq or entry.priority != new_priority:
            entry.product_frequency_score = freq
            entry.priority = new_priority
            updated += 1

    return updated
