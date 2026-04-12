"""Mapper: ResearchSnapshot domain aggregate <-> ResearchSnapshotModel ORM.

Round-trips the research-snapshot ledger root and its four claim-child
collections. Dumb field copies -- no business logic. ``ensure_utc``
normalizes timezone-aware datetimes on read because SQLite strips
tzinfo on ``DateTime(timezone=True)`` round-trips.
"""

from __future__ import annotations

from thedose.domain.research.entities import (
    ResearchSnapshot,
    SnapshotByproduct,
    SnapshotRegulatoryEntry,
    SnapshotSafetyThreshold,
    SnapshotSource,
)
from thedose.infrastructure.persistence.mappers import ensure_utc
from thedose.infrastructure.persistence.models.research_snapshot import (
    ResearchSnapshotModel,
    SnapshotByproductModel,
    SnapshotRegulatoryEntryModel,
    SnapshotSafetyThresholdModel,
    SnapshotSourceModel,
)


# --------------------------------------------------------------------------- #
# SnapshotSource
# --------------------------------------------------------------------------- #
def snapshot_source_to_domain(model: SnapshotSourceModel) -> SnapshotSource:
    return SnapshotSource(
        snapshot_id=model.snapshot_id,
        source_id=model.source_id,
        retrieved_at=ensure_utc(model.retrieved_at),
        verification_method=model.verification_method,
        source_specificity=model.source_specificity,
        retrieval_notes=model.retrieval_notes,
        content_hash=model.content_hash,
    )


def snapshot_source_to_model(entity: SnapshotSource) -> SnapshotSourceModel:
    return SnapshotSourceModel(
        snapshot_id=entity.snapshot_id,
        source_id=entity.source_id,
        retrieved_at=entity.retrieved_at,
        verification_method=entity.verification_method,
        source_specificity=entity.source_specificity,
        retrieval_notes=entity.retrieval_notes,
        content_hash=entity.content_hash,
    )


# --------------------------------------------------------------------------- #
# SnapshotRegulatoryEntry
# --------------------------------------------------------------------------- #
def snapshot_regulatory_entry_to_domain(
    model: SnapshotRegulatoryEntryModel,
) -> SnapshotRegulatoryEntry:
    return SnapshotRegulatoryEntry(
        id=model.id,
        snapshot_id=model.snapshot_id,
        ingredient_id=model.ingredient_id,
        jurisdiction=model.jurisdiction,
        status=model.status,
        max_concentration=model.max_concentration,
        restriction_text=model.restriction_text,
        assessment_date=model.assessment_date,
        source_id=model.source_id,
        support_origin=model.support_origin,
        support_specificity=model.support_specificity,
        support_excerpt_json=model.support_excerpt_json,
        admissible_for_scoring=model.admissible_for_scoring,
        rejection_reason=model.rejection_reason,
        human_override_admitted=model.human_override_admitted,
        human_override_reason_code=model.human_override_reason_code,
        human_override_reason_notes=model.human_override_reason_notes,
        human_override_approved_by=model.human_override_approved_by,
        human_override_approved_at=ensure_utc(model.human_override_approved_at),
    )


def snapshot_regulatory_entry_to_model(
    entity: SnapshotRegulatoryEntry,
) -> SnapshotRegulatoryEntryModel:
    return SnapshotRegulatoryEntryModel(
        id=entity.id,
        snapshot_id=entity.snapshot_id,
        ingredient_id=entity.ingredient_id,
        jurisdiction=entity.jurisdiction,
        status=entity.status,
        max_concentration=entity.max_concentration,
        restriction_text=entity.restriction_text,
        assessment_date=entity.assessment_date,
        source_id=entity.source_id,
        support_origin=entity.support_origin,
        support_specificity=entity.support_specificity,
        support_excerpt_json=entity.support_excerpt_json,
        admissible_for_scoring=entity.admissible_for_scoring,
        rejection_reason=entity.rejection_reason,
        human_override_admitted=entity.human_override_admitted,
        human_override_reason_code=entity.human_override_reason_code,
        human_override_reason_notes=entity.human_override_reason_notes,
        human_override_approved_by=entity.human_override_approved_by,
        human_override_approved_at=entity.human_override_approved_at,
    )


# --------------------------------------------------------------------------- #
# SnapshotSafetyThreshold
# --------------------------------------------------------------------------- #
def snapshot_safety_threshold_to_domain(
    model: SnapshotSafetyThresholdModel,
) -> SnapshotSafetyThreshold:
    return SnapshotSafetyThreshold(
        id=model.id,
        snapshot_id=model.snapshot_id,
        ingredient_id=model.ingredient_id,
        product_type=model.product_type,
        safe_concentration=model.safe_concentration,
        threshold_source=model.threshold_source,
        threshold_date=model.threshold_date,
        source_id=model.source_id,
        support_origin=model.support_origin,
        support_specificity=model.support_specificity,
        support_excerpt_json=model.support_excerpt_json,
        admissible_for_scoring=model.admissible_for_scoring,
        rejection_reason=model.rejection_reason,
        human_override_admitted=model.human_override_admitted,
        human_override_reason_code=model.human_override_reason_code,
        human_override_reason_notes=model.human_override_reason_notes,
        human_override_approved_by=model.human_override_approved_by,
        human_override_approved_at=ensure_utc(model.human_override_approved_at),
    )


def snapshot_safety_threshold_to_model(
    entity: SnapshotSafetyThreshold,
) -> SnapshotSafetyThresholdModel:
    return SnapshotSafetyThresholdModel(
        id=entity.id,
        snapshot_id=entity.snapshot_id,
        ingredient_id=entity.ingredient_id,
        product_type=entity.product_type,
        safe_concentration=entity.safe_concentration,
        threshold_source=entity.threshold_source,
        threshold_date=entity.threshold_date,
        source_id=entity.source_id,
        support_origin=entity.support_origin,
        support_specificity=entity.support_specificity,
        support_excerpt_json=entity.support_excerpt_json,
        admissible_for_scoring=entity.admissible_for_scoring,
        rejection_reason=entity.rejection_reason,
        human_override_admitted=entity.human_override_admitted,
        human_override_reason_code=entity.human_override_reason_code,
        human_override_reason_notes=entity.human_override_reason_notes,
        human_override_approved_by=entity.human_override_approved_by,
        human_override_approved_at=entity.human_override_approved_at,
    )


# --------------------------------------------------------------------------- #
# SnapshotByproduct
# --------------------------------------------------------------------------- #
def snapshot_byproduct_to_domain(
    model: SnapshotByproductModel,
) -> SnapshotByproduct:
    return SnapshotByproduct(
        id=model.id,
        snapshot_id=model.snapshot_id,
        ingredient_id=model.ingredient_id,
        natural_key=model.natural_key,
        byproduct_name=model.byproduct_name,
        byproduct_cas=model.byproduct_cas,
        formation_process=model.formation_process,
        typical_contamination_level=model.typical_contamination_level,
        safety_threshold=model.safety_threshold,
        detectable_on_label=model.detectable_on_label,
        source_id=model.source_id,
        support_origin=model.support_origin,
        support_specificity=model.support_specificity,
        support_excerpt_json=model.support_excerpt_json,
        admissible_for_scoring=model.admissible_for_scoring,
        rejection_reason=model.rejection_reason,
        human_override_admitted=model.human_override_admitted,
        human_override_reason_code=model.human_override_reason_code,
        human_override_reason_notes=model.human_override_reason_notes,
        human_override_approved_by=model.human_override_approved_by,
        human_override_approved_at=ensure_utc(model.human_override_approved_at),
    )


def snapshot_byproduct_to_model(
    entity: SnapshotByproduct,
) -> SnapshotByproductModel:
    return SnapshotByproductModel(
        id=entity.id,
        snapshot_id=entity.snapshot_id,
        ingredient_id=entity.ingredient_id,
        natural_key=entity.natural_key,
        byproduct_name=entity.byproduct_name,
        byproduct_cas=entity.byproduct_cas,
        formation_process=entity.formation_process,
        typical_contamination_level=entity.typical_contamination_level,
        safety_threshold=entity.safety_threshold,
        detectable_on_label=entity.detectable_on_label,
        source_id=entity.source_id,
        support_origin=entity.support_origin,
        support_specificity=entity.support_specificity,
        support_excerpt_json=entity.support_excerpt_json,
        admissible_for_scoring=entity.admissible_for_scoring,
        rejection_reason=entity.rejection_reason,
        human_override_admitted=entity.human_override_admitted,
        human_override_reason_code=entity.human_override_reason_code,
        human_override_reason_notes=entity.human_override_reason_notes,
        human_override_approved_by=entity.human_override_approved_by,
        human_override_approved_at=entity.human_override_approved_at,
    )


# --------------------------------------------------------------------------- #
# ResearchSnapshot (aggregate root + children)
# --------------------------------------------------------------------------- #
def to_domain(model: ResearchSnapshotModel) -> ResearchSnapshot:
    """Convert a ResearchSnapshotModel ORM instance to a ResearchSnapshot aggregate.

    Eagerly materializes all child collections. Callers that only need
    the root should fetch via a separate query without loading children.
    """
    return ResearchSnapshot(
        id=model.id,
        ingredient_id=model.ingredient_id,
        packet_schema_version=model.packet_schema_version,
        admissibility_rules_version=model.admissibility_rules_version,
        packet_hash=model.packet_hash,
        raw_packet_json=model.raw_packet_json,
        declared_coverage_scope=list(model.declared_coverage_scope),
        accepted_coverage_scope=list(model.accepted_coverage_scope),
        last_researched_at=ensure_utc(model.last_researched_at),
        imported_at=ensure_utc(model.imported_at),
        claude_model=model.claude_model,
        claude_session_id=model.claude_session_id,
        prompt_version=model.prompt_version,
        status=model.status,
        snapshot_sources=[
            snapshot_source_to_domain(s) for s in model.snapshot_sources
        ],
        snapshot_regulatory_entries=[
            snapshot_regulatory_entry_to_domain(r)
            for r in model.snapshot_regulatory_entries
        ],
        snapshot_safety_thresholds=[
            snapshot_safety_threshold_to_domain(t)
            for t in model.snapshot_safety_thresholds
        ],
        snapshot_byproducts=[
            snapshot_byproduct_to_domain(b) for b in model.snapshot_byproducts
        ],
    )


def to_model(entity: ResearchSnapshot) -> ResearchSnapshotModel:
    """Convert a ResearchSnapshot aggregate to an ORM model with its children.

    The returned model has its child relationship collections populated
    so a single ``session.add`` (or ``session.merge``) writes the full
    aggregate in one unit of work.
    """
    model = ResearchSnapshotModel(
        id=entity.id,
        ingredient_id=entity.ingredient_id,
        packet_schema_version=entity.packet_schema_version,
        admissibility_rules_version=entity.admissibility_rules_version,
        packet_hash=entity.packet_hash,
        raw_packet_json=entity.raw_packet_json,
        declared_coverage_scope=list(entity.declared_coverage_scope),
        accepted_coverage_scope=list(entity.accepted_coverage_scope),
        last_researched_at=entity.last_researched_at,
        imported_at=entity.imported_at,
        claude_model=entity.claude_model,
        claude_session_id=entity.claude_session_id,
        prompt_version=entity.prompt_version,
        status=entity.status,
    )
    model.snapshot_sources = [
        snapshot_source_to_model(s) for s in entity.snapshot_sources
    ]
    model.snapshot_regulatory_entries = [
        snapshot_regulatory_entry_to_model(r)
        for r in entity.snapshot_regulatory_entries
    ]
    model.snapshot_safety_thresholds = [
        snapshot_safety_threshold_to_model(t)
        for t in entity.snapshot_safety_thresholds
    ]
    model.snapshot_byproducts = [
        snapshot_byproduct_to_model(b) for b in entity.snapshot_byproducts
    ]
    return model
