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

from dataclasses import dataclass

from thedose.application.ports.repositories import IngredientRepository
from thedose.domain.ingredients.entities import (
    Byproduct,
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
)
from thedose.domain.ingredients.value_objects import (
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.value_objects import ProductType
from thedose.domain.research.admissibility import (
    AdmissibilityResult,
    HumanOverride,
)
from thedose.domain.research.entities import (
    ResearchSnapshot,
    SnapshotByproduct,
    SnapshotRegulatoryEntry,
    SnapshotSafetyThreshold,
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
# AcceptedProjection -- output of the pure projection function
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class AcceptedProjection:
    """The computed accepted truth derived from a snapshot's admissible claims.

    Pure data — no I/O, no side effects. Passed to
    ``promote_accepted_state`` which persists it.
    """

    regulatory_entries: list[RegulatoryEntry]
    safety_thresholds: list[SafetyThreshold]
    byproducts: list[Byproduct]
    coverage_scope: list[ResearchScope]


# --------------------------------------------------------------------------- #
# project_accepted_from_snapshot -- pure projection (spec §9)
# --------------------------------------------------------------------------- #
def project_accepted_from_snapshot(
    snapshot: ResearchSnapshot,
    ingredient_id: str,
) -> AcceptedProjection:
    """Derive accepted truth from a snapshot's admissible claims.

    Pure function — no repos, no session, no side effects. Takes a
    snapshot (with its child claim collections loaded) and returns
    the four collections ``promote_accepted_state`` needs.

    This is the single source of truth for the ledger → projection
    derivation. Both the importer and the override use case call this
    instead of carrying their own inline conversion logic.

    The ``ingredient_id`` parameter exists because snapshot claims
    carry their own ``ingredient_id`` field, but accepted-truth
    entities need it stamped explicitly.
    """
    # Filter to admissible claims.
    admissible_reg = [
        r for r in snapshot.snapshot_regulatory_entries
        if r.admissible_for_scoring
    ]
    admissible_thresh = [
        t for t in snapshot.snapshot_safety_thresholds
        if t.admissible_for_scoring
    ]
    admissible_byp = [
        b for b in snapshot.snapshot_byproducts
        if b.admissible_for_scoring
    ]

    # Convert snapshot claims → accepted-truth domain entities.
    # Snapshot may contain MULTIPLE regulatory entries per (ingredient,
    # jurisdiction) since the UNIQUE constraint was dropped 2026-04-23
    # (see migration 6b89edce0875). The projection layer enforces ONE
    # entry per (ingredient, jurisdiction) via composite PK, so we
    # aggregate here using the most-restrictive rule:
    #   - status: rank banned > restricted > approved > not_assessed
    #   - max_concentration: min of non-null caps
    #   - conditions: '; '-joined non-empty restriction_text values
    #   - source_id, assessment_date: from the entry that wins on status
    accepted_reg = _aggregate_regulatory_entries(
        admissible_reg, ingredient_id
    )
    accepted_thresh = [
        SafetyThreshold(
            ingredient_id=ingredient_id,
            product_type=ProductType(t.product_type),
            safe_concentration=t.safe_concentration,
            threshold_source=t.threshold_source,
            threshold_date=t.threshold_date,
            source_id=t.source_id,
        )
        for t in admissible_thresh
    ]
    accepted_byp = [
        Byproduct(
            ingredient_id=ingredient_id,
            byproduct_name=b.byproduct_name,
            byproduct_cas=b.byproduct_cas,
            formation_process=b.formation_process,
            typical_contamination_level=b.typical_contamination_level,
            safety_threshold=b.safety_threshold,
            detectable_on_label=b.detectable_on_label,
            source_id=b.source_id,
        )
        for b in admissible_byp
    ]

    # Compute accepted coverage scope.
    accepted_jurisdictions = {r.jurisdiction for r in admissible_reg}
    accepted_scope: list[ResearchScope] = []
    for s in snapshot.declared_coverage_scope:
        if s == "pubmed" or s in accepted_jurisdictions:
            accepted_scope.append(ResearchScope(s))

    # Fallback: if non-regulatory claims are the only admissible
    # signals, accept all declared scopes to avoid the semantic
    # mismatch of active accepted truth with empty coverage_scope.
    if not accepted_scope and (admissible_thresh or admissible_byp):
        accepted_scope = [
            ResearchScope(s) for s in snapshot.declared_coverage_scope
        ]

    return AcceptedProjection(
        regulatory_entries=accepted_reg,
        safety_thresholds=accepted_thresh,
        byproducts=accepted_byp,
        coverage_scope=accepted_scope,
    )


# --------------------------------------------------------------------------- #
# _aggregate_regulatory_entries — collapse N snapshot entries → 1 projection
#                                  entry per (ingredient, jurisdiction)
# --------------------------------------------------------------------------- #
# Most-restrictive ranking. Higher rank = more restrictive (wins).
_STATUS_RESTRICTIVENESS_RANK: dict[str, int] = {
    "not_assessed": 0,
    "approved": 1,
    "restricted": 2,
    "banned": 3,
}


def _aggregate_regulatory_entries(
    admissible_reg: list,  # list[SnapshotRegulatoryEntry] — typed loosely to
                           # avoid an infrastructure import in this domain-
                           # adjacent module
    ingredient_id: str,
) -> list[RegulatoryEntry]:
    """Collapse multiple admissible snapshot regulatory entries per
    (ingredient, jurisdiction) into a single projection RegulatoryEntry
    using the most-restrictive aggregation rule.

    Aggregation rules (per docs/specs/2026-04-22-schema-fix-decision-doc.md
    Decision 2):

    - **status**: most-restrictive wins (banned > restricted > approved >
      not_assessed). Ties go to the first seen.
    - **max_concentration**: min of non-null caps (most-restrictive cap
      survives). All-null → None.
    - **conditions**: '; '-joined non-empty restriction_text values across
      all entries for the jurisdiction. Lets per-product-type or per-
      regime nuance survive aggregation as prose, even though the
      structured fields are flattened.
    - **source_id, assessment_date**: from the entry that won on status
      (the most-restrictive). Maintains traceability to the binding
      regulatory action.
    - **inferred_authoritative**: True iff ANY contributing entry was
      inferred-authoritative (conservative: any inference upgrade
      propagates).

    The single-entry case (1 snapshot entry per jurisdiction) is the
    degenerate path of this function and produces an output identical
    to the previous direct-conversion code.
    """
    # Group by jurisdiction. Preserve first-seen ordering for stable output.
    from collections import OrderedDict
    by_jurisdiction: OrderedDict[str, list] = OrderedDict()
    for r in admissible_reg:
        by_jurisdiction.setdefault(r.jurisdiction, []).append(r)

    aggregated: list[RegulatoryEntry] = []
    for jurisdiction, entries in by_jurisdiction.items():
        # Pick winner with a fully-deterministic compound key:
        #   1. Status restrictiveness (most-restrictive wins) — primary.
        #   2. Most-restrictive non-null max_concentration (smallest cap wins;
        #      None compares as +infinity so any cap beats no-cap on ties).
        #   3. source_id alphabetical — pure tiebreaker, no semantic weight.
        #
        # Codex P2 (PR #4): without (3), Python's `max` returns the
        # first equal element when keys tie, but DB-loaded snapshot child
        # ordering isn't guaranteed stable. That meant identical input
        # data could produce different `source_id` / `assessment_date` on
        # the projection between runs. Adding source_id as a final
        # tiebreaker makes promoted-truth lineage stable.
        def _rank_key(r):  # noqa: ANN001 — typed loosely (snapshot DTO)
            cap_rank = (
                r.max_concentration
                if r.max_concentration is not None
                else float("inf")
            )
            return (
                _STATUS_RESTRICTIVENESS_RANK.get(r.status, -1),
                -cap_rank,  # smaller cap wins → negate for "max" semantics
                # Negate-for-min via reversed string sort would be ugly; instead
                # just use the lexical source_id directly with `min`-style logic
                # below.
            )

        # max() with the rank key picks status+cap winner; if multiple still tie,
        # break by source_id alphabetical (smallest = winner) for determinism.
        max_rank = max(_rank_key(r) for r in entries)
        winner_candidates = [r for r in entries if _rank_key(r) == max_rank]
        winner = min(winner_candidates, key=lambda r: r.source_id or "")

        # Aggregate max_concentration: min of non-null caps.
        non_null_caps = [
            r.max_concentration for r in entries
            if r.max_concentration is not None
        ]
        agg_max = min(non_null_caps) if non_null_caps else None

        # Aggregate conditions: '; '-join non-empty restriction_text values.
        non_empty_texts = [
            r.restriction_text for r in entries
            if r.restriction_text and r.restriction_text.strip()
        ]
        agg_conditions = "; ".join(non_empty_texts) if non_empty_texts else None

        # Inferred-authoritative: any contributing entry was inferred.
        any_inferred = any(
            r.support_origin == "regulatory_inference"
            and r.support_specificity == "ingredient_specific"
            for r in entries
        )

        aggregated.append(
            RegulatoryEntry(
                ingredient_id=ingredient_id,
                jurisdiction=Jurisdiction(jurisdiction),
                status=RegulatoryStatus(winner.status),
                max_concentration=agg_max,
                conditions=agg_conditions,
                assessment_date=winner.assessment_date,
                source_id=winner.source_id,
                inferred_authoritative=any_inferred,
            )
        )

    return aggregated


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
