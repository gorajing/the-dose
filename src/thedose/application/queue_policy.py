"""Research queue policy: blocker taxonomy and priority calculation.

Typed blocker reasons and a deterministic priority function so
the queue can answer "what should I research next?" rather than
just "what failed?"
"""

from __future__ import annotations

from sqlalchemy.orm import Session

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
