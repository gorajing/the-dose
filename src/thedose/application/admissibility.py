"""Claim admissibility evaluation and accepted-truth promotion.

Two responsibilities, deliberately kept in one module because they are
the only two things PR 3 adds to the application layer and they share
the same versioning (bumping the rules version means both the
evaluation and any subsequent promotion are under the new rules).

1. ``evaluate_claim`` -- apply the versioned §7 rule matrix to a single
   claim's support metadata, producing an ``AdmissibilityResult``.
   Pure function, no I/O. Human overrides are respected but never
   erase the underlying automated classification.

2. ``promote_accepted_state`` -- replace an ingredient's accepted
   truth (``regulatory_entries``, ``safety_thresholds``, ``byproducts``,
   ``coverage_scope``) from a list of already-admitted claims and
   stamp each accepted row with the ``research_snapshot_id`` that
   produced it. The sole allowed write path to accepted-truth tables
   per the ledger -> projection commitment (spec §3.6).

What's NOT in this module:

- Packet parsing or Pydantic -- that's the infrastructure validation layer
- Snapshot row persistence -- that's the ``ResearchSnapshotRepository``
- Admissibility rule *selection* based on packet schema version -- PR 4
  decides which rules version to run at import time; this module just
  exposes the current version and applies it

The importer (PR 4) orchestrates all of this; PR 3 only provides the
building blocks.
"""

from __future__ import annotations

from thedose.application.ports.repositories import IngredientRepository
from thedose.domain.ingredients.entities import (
    Byproduct,
    Ingredient,
    RegulatoryEntry,
    SafetyThreshold,
)
from thedose.domain.ingredients.value_objects import ResearchScope
from thedose.domain.research.admissibility import (
    AdmissibilityResult,
    HumanOverride,
)


# --------------------------------------------------------------------------- #
# Rule version constant
# --------------------------------------------------------------------------- #
# The version of the rule matrix defined below. Stamped onto every new
# ``research_snapshots.admissibility_rules_version`` row at import time
# so that historical snapshots remain reproducible under their original
# rules (spec §7.1 lifecycle rule: "changing admissibility rules never
# mutates stored admissibility decisions on existing snapshots").
#
# Bump this constant any time the rule matrix changes in a way that
# could flip an existing claim's admissibility.
ADMISSIBILITY_RULES_VERSION = "1.0"


# --------------------------------------------------------------------------- #
# Pre-constructed AdmissibilityResult singletons
# --------------------------------------------------------------------------- #
# Frozen dataclasses are hashable and immutable, so we can share a
# single instance per rule outcome instead of allocating a fresh result
# per call. Minor optimization but also makes the rule matrix below
# trivially inspectable.

_ADMISSIBLE = AdmissibilityResult(
    admissible_for_scoring=True,
    rejection_reason=None,
    inferred_authoritative=False,
)

_ADMISSIBLE_INFERRED = AdmissibilityResult(
    admissible_for_scoring=True,
    rejection_reason=None,
    inferred_authoritative=True,
)

_INADMISSIBLE_GENERIC_REFERENCE = AdmissibilityResult(
    admissible_for_scoring=False,
    rejection_reason=(
        "Support is in a general-reference source rather than an "
        "ingredient-specific document; cannot back an ingredient-level "
        "regulatory claim."
    ),
    inferred_authoritative=False,
)

_INADMISSIBLE_CLASS_SPECIFIC = AdmissibilityResult(
    admissible_for_scoring=False,
    rejection_reason=(
        "Support is class-specific; an ingredient-level claim requires "
        "ingredient-specific support."
    ),
    inferred_authoritative=False,
)

_EVIDENCE_TIER_ONLY = AdmissibilityResult(
    admissible_for_scoring=False,
    rejection_reason=(
        "Secondary reference; admissible for evidence-tier signals only, "
        "not for regulatory status or safety-threshold claims."
    ),
    inferred_authoritative=False,
)

_INADMISSIBLE_GENERAL_KNOWLEDGE = AdmissibilityResult(
    admissible_for_scoring=False,
    rejection_reason=(
        "General knowledge; no verifiable ingredient-specific source."
    ),
    inferred_authoritative=False,
)

_UNKNOWN_COMBINATION = AdmissibilityResult(
    admissible_for_scoring=False,
    rejection_reason=(
        "Unknown support_origin / support_specificity combination; "
        "defaulting to inadmissible."
    ),
    inferred_authoritative=False,
)


# --------------------------------------------------------------------------- #
# Rule matrix
# --------------------------------------------------------------------------- #
# Keyed by (support_origin, support_specificity). Order and contents
# follow spec §7's rule matrix exactly; where the spec says
# "secondary_reference + any" we enumerate each specificity explicitly
# so that the matrix is fully covered and any unknown combination
# falls through to ``_UNKNOWN_COMBINATION``.
_RULE_MATRIX: dict[tuple[str, str], AdmissibilityResult] = {
    ("directly_stated", "ingredient_specific"): _ADMISSIBLE,
    ("directly_stated", "class_specific"): _INADMISSIBLE_CLASS_SPECIFIC,
    ("directly_stated", "general_reference"): _INADMISSIBLE_GENERIC_REFERENCE,
    ("regulatory_inference", "ingredient_specific"): _ADMISSIBLE_INFERRED,
    ("regulatory_inference", "class_specific"): _INADMISSIBLE_CLASS_SPECIFIC,
    ("regulatory_inference", "general_reference"): _INADMISSIBLE_GENERIC_REFERENCE,
    ("secondary_reference", "ingredient_specific"): _EVIDENCE_TIER_ONLY,
    ("secondary_reference", "class_specific"): _EVIDENCE_TIER_ONLY,
    ("secondary_reference", "general_reference"): _EVIDENCE_TIER_ONLY,
    ("general_knowledge", "ingredient_specific"): _INADMISSIBLE_GENERAL_KNOWLEDGE,
    ("general_knowledge", "class_specific"): _INADMISSIBLE_GENERAL_KNOWLEDGE,
    ("general_knowledge", "general_reference"): _INADMISSIBLE_GENERAL_KNOWLEDGE,
}


# --------------------------------------------------------------------------- #
# evaluate_claim
# --------------------------------------------------------------------------- #
def evaluate_claim(
    support_origin: str,
    support_specificity: str,
    *,
    human_override: HumanOverride | None = None,
) -> AdmissibilityResult:
    """Evaluate a single claim's support metadata against the §7 rule matrix.

    Applies the automated rule for the given (support_origin,
    support_specificity) combination. If a ``human_override`` is
    provided, it takes precedence over the automated decision but
    preserves the ``inferred_authoritative`` flag -- the override
    controls admission, not the underlying classification of the
    support evidence.

    Unknown combinations fall through to inadmissible, matching the
    spec's conservative-default principle.
    """
    automated = _RULE_MATRIX.get(
        (support_origin, support_specificity), _UNKNOWN_COMBINATION
    )

    if human_override is None:
        return automated

    if human_override.admitted:
        return AdmissibilityResult(
            admissible_for_scoring=True,
            rejection_reason=None,
            inferred_authoritative=automated.inferred_authoritative,
        )

    return AdmissibilityResult(
        admissible_for_scoring=False,
        rejection_reason=f"Rejected by human override ({human_override.reason_code}).",
        inferred_authoritative=automated.inferred_authoritative,
    )


# --------------------------------------------------------------------------- #
# promote_accepted_state
# --------------------------------------------------------------------------- #
def promote_accepted_state(
    *,
    ingredient_repo: IngredientRepository,
    ingredient: Ingredient,
    research_snapshot_id: str,
    accepted_coverage_scope: list[ResearchScope],
    accepted_regulatory_entries: list[RegulatoryEntry],
    accepted_safety_thresholds: list[SafetyThreshold],
    accepted_byproducts: list[Byproduct],
) -> Ingredient:
    """Replace an ingredient's accepted truth with already-admitted claims.

    The sole write path to accepted-truth tables per the ledger ->
    projection commitment (spec §3.6). Both the live importer (PR 4)
    and the backfill migration call this routine.

    **Contract:**

    - The caller has already loaded the target ``ingredient`` (via
      ``ingredient_repo.get_by_id`` or equivalent). Passing the entity
      directly lets the caller apply non-claim mutations (evidence
      fields, timestamps, identity updates) on the same instance so
      they all persist atomically in the single save below.
    - The caller has already persisted the ``research_snapshot`` row
      whose id is passed as ``research_snapshot_id``. This routine does
      NOT create snapshot rows and does NOT reach into the snapshot
      repository.
    - The caller has already filtered claims by admissibility -- every
      entry in the three accepted-claim lists is already known to be
      admissible. This routine does NOT re-evaluate admissibility.
    - The caller owns the transaction boundary. This routine does not
      commit or flush; per CLAUDE.md, ``session_scope`` at the CLI
      commits once all mutations in the unit of work are queued.

    **Behavior:**

    - Stamps every passed accepted claim with ``research_snapshot_id``
      for audit lineage, regardless of what the caller may have set
      previously
    - Replaces accepted truth atomically via the existing
      ``cascade="all, delete-orphan"`` relationship on ``IngredientModel``
      (spec §8 step 9 implementation note)
    - Replaces ``coverage_scope`` with ``accepted_coverage_scope``
    - Saves the updated ingredient via the repo in one merge call,
      picking up any additional mutations the caller applied to the
      same ingredient instance

    Returns the updated ingredient so callers (and tests) can assert on
    its final state without reloading.
    """
    # Stamp every accepted claim with the source snapshot for audit lineage.
    # This is done here (not at the caller) so the promote routine is
    # authoritative about the ledger -> projection relationship.
    for entry in accepted_regulatory_entries:
        entry.research_snapshot_id = research_snapshot_id
    for threshold in accepted_safety_thresholds:
        threshold.research_snapshot_id = research_snapshot_id
    for byproduct in accepted_byproducts:
        byproduct.research_snapshot_id = research_snapshot_id

    # Replace accepted truth atomically. The cascade on IngredientModel's
    # relationships handles the delete-orphan + insert in a single unit
    # of work when the mapper applies the new collections.
    ingredient.regulatory_entries = accepted_regulatory_entries
    ingredient.safety_thresholds = accepted_safety_thresholds
    ingredient.byproducts = accepted_byproducts
    ingredient.coverage_scope = list(accepted_coverage_scope)

    ingredient_repo.save(ingredient)
    return ingredient
