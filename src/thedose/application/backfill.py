"""Backfill legacy ingredients with synthetic research snapshots.

Extracted from the Alembic data migration so it can be tested
independently against an in-memory SQLite with seeded data.

Both the Alembic migration and integration tests call
``backfill_legacy_ingredients(session)``. The function is idempotent:
ingredients that already have an active snapshot with a matching
``packet_hash`` are skipped (same ``find_active_by_hash`` mechanism
the live importer's §8 step 3 short-circuit uses).

Per spec §10 and §3.6, backfill uses the shared ``promote_accepted_state``
helper and never writes to accepted-truth tables directly.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from thedose.application.admissibility import (
    ADMISSIBILITY_RULES_VERSION,
    promote_accepted_state,
)
from thedose.application.import_ingredient_research import compute_packet_hash
from thedose.domain.ingredients.entities import (
    Byproduct,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
)
from thedose.domain.ingredients.value_objects import (
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.value_objects import ProductType
from thedose.domain.research.entities import (
    ResearchSnapshot,
    SnapshotByproduct,
    SnapshotRegulatoryEntry,
    SnapshotSafetyThreshold,
    SnapshotSource,
)
from thedose.infrastructure.persistence.models.ingredient import (
    IngredientModel,
)
from thedose.infrastructure.persistence.repositories.assessment_repo import (
    SQLAlchemyAssessmentRepository,
)
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.research_snapshot_repo import (
    SQLAlchemyResearchSnapshotRepository,
)
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
)


def _build_synthetic_payload(ing: IngredientModel) -> dict:
    """Deterministic raw_packet_json per spec §10.1.

    Deliberately excludes ``source_id`` from claim entries because
    source IDs are volatile across canonicalization: if legacy sources
    collapse to a different canonical row during the first backfill run,
    a second run would see different source_ids in accepted truth and
    produce a different hash, breaking idempotency. Claim content
    (jurisdiction, status, concentration, etc.) is stable and sufficient
    for identity.
    """
    regulatory = []
    for r in ing.regulatory_entries:
        regulatory.append({
            "jurisdiction": r.jurisdiction,
            "status": r.status,
            "max_concentration": r.max_concentration,
            "conditions": r.conditions,
            "assessment_date": (
                r.assessment_date.isoformat() if r.assessment_date else None
            ),
        })

    thresholds = []
    for t in ing.safety_thresholds:
        thresholds.append({
            "product_type": t.product_type,
            "safe_concentration": t.safe_concentration,
            "threshold_source": t.threshold_source,
            "threshold_date": (
                t.threshold_date.isoformat() if t.threshold_date else None
            ),
        })

    byproducts = []
    for b in ing.byproducts:
        byproducts.append({
            "byproduct_name": b.byproduct_name,
            "byproduct_cas": b.byproduct_cas,
            "formation_process": b.formation_process,
        })

    return {
        "_synthetic_backfill": True,
        "schema_version": "1.0-legacy",
        "ingredient_id": ing.id,
        "accepted_state_at_migration": {
            "inci_name": ing.inci_name,
            "cas_number": ing.cas_number,
            "coverage_scope": list(ing.coverage_scope or []),
            "regulatory_entries": regulatory,
            "safety_thresholds": thresholds,
            "byproducts": byproducts,
            "evidence": {
                "pubmed_pmids": list(ing.pubmed_pmids or []),
                "evidence_summary": ing.evidence_summary,
                "evidence_quality": ing.evidence_quality,
                "known_concerns": list(ing.known_concerns or []),
                "known_benefits": list(ing.known_benefits or []),
            },
        },
    }


def backfill_legacy_ingredients(session: Session) -> dict[str, str]:
    """Create synthetic snapshots for all existing ingredients without one.

    Returns a map of ``{ingredient_id: snapshot_id}`` for every
    ingredient processed (including skipped-by-idempotency).
    """
    now = datetime.now(UTC)
    ingredient_repo = SQLAlchemyIngredientRepository(session)
    source_repo = SQLAlchemySourceRepository(session)
    snapshot_repo = SQLAlchemyResearchSnapshotRepository(session)

    ingredient_snapshot_map: dict[str, str] = {}

    for ing_model in session.query(IngredientModel).all():
        raw_payload = _build_synthetic_payload(ing_model)
        packet_hash = compute_packet_hash(raw_payload)

        existing = snapshot_repo.find_active_by_hash(
            ingredient_id=ing_model.id, packet_hash=packet_hash
        )
        if existing is not None:
            ingredient_snapshot_map[ing_model.id] = existing.id
            continue

        snapshot_id = str(uuid.uuid4())
        ingredient_snapshot_map[ing_model.id] = snapshot_id

        referenced_source_ids: set[str] = set()
        for r in ing_model.regulatory_entries:
            referenced_source_ids.add(r.source_id)
        for t in ing_model.safety_thresholds:
            referenced_source_ids.add(t.source_id)
        for b in ing_model.byproducts:
            referenced_source_ids.add(b.source_id)

        canonical_source_id_map: dict[str, str] = {}
        for src_id in referenced_source_ids:
            src_entity = source_repo.get_by_id(src_id)
            if src_entity is None:
                continue
            resolved = source_repo.resolve_or_create_canonical_source(src_entity)
            canonical_source_id_map[src_id] = resolved.id

        snapshot_sources = [
            SnapshotSource(
                snapshot_id=snapshot_id,
                source_id=cid,
                retrieved_at=now,
                verification_method="manual_read",
                source_specificity="general_reference",
                retrieval_notes="reconstructed from legacy accepted state during backfill",
                content_hash=None,
            )
            for cid in canonical_source_id_map.values()
        ]

        snapshot_regulatory: list[SnapshotRegulatoryEntry] = []
        for r in ing_model.regulatory_entries:
            c_src = canonical_source_id_map.get(r.source_id, r.source_id)
            snapshot_regulatory.append(
                SnapshotRegulatoryEntry(
                    id=str(uuid.uuid4()),
                    snapshot_id=snapshot_id,
                    ingredient_id=ing_model.id,
                    jurisdiction=r.jurisdiction,
                    status=r.status,
                    max_concentration=r.max_concentration,
                    restriction_text=r.conditions,
                    assessment_date=r.assessment_date,
                    source_id=c_src,
                    support_origin="general_knowledge",
                    support_specificity="general_reference",
                    support_excerpt_json=None,
                    admissible_for_scoring=True,
                    rejection_reason=None,
                    human_override_admitted=True,
                    human_override_reason_code="migration_backfill",
                    human_override_reason_notes="Backfilled from pre-snapshot accepted state",
                    human_override_approved_by="migration",
                    human_override_approved_at=now,
                )
            )

        snapshot_thresholds: list[SnapshotSafetyThreshold] = []
        for t in ing_model.safety_thresholds:
            c_src = canonical_source_id_map.get(t.source_id, t.source_id)
            snapshot_thresholds.append(
                SnapshotSafetyThreshold(
                    id=str(uuid.uuid4()),
                    snapshot_id=snapshot_id,
                    ingredient_id=ing_model.id,
                    product_type=t.product_type,
                    safe_concentration=t.safe_concentration,
                    threshold_source=t.threshold_source,
                    threshold_date=t.threshold_date,
                    source_id=c_src,
                    support_origin="general_knowledge",
                    support_specificity="general_reference",
                    support_excerpt_json=None,
                    admissible_for_scoring=True,
                    rejection_reason=None,
                    human_override_admitted=True,
                    human_override_reason_code="migration_backfill",
                    human_override_reason_notes="Backfilled from pre-snapshot accepted state",
                    human_override_approved_by="migration",
                    human_override_approved_at=now,
                )
            )

        snapshot_byproducts: list[SnapshotByproduct] = []
        for b in ing_model.byproducts:
            c_src = canonical_source_id_map.get(b.source_id, b.source_id)
            nk = f"{ing_model.id}:{b.byproduct_cas or b.byproduct_name.strip().lower()}"
            snapshot_byproducts.append(
                SnapshotByproduct(
                    id=str(uuid.uuid4()),
                    snapshot_id=snapshot_id,
                    ingredient_id=ing_model.id,
                    natural_key=nk,
                    byproduct_name=b.byproduct_name,
                    byproduct_cas=b.byproduct_cas,
                    formation_process=b.formation_process,
                    typical_contamination_level=b.typical_contamination_level,
                    safety_threshold=b.safety_threshold,
                    detectable_on_label=b.detectable_on_label,
                    source_id=c_src,
                    support_origin="general_knowledge",
                    support_specificity="general_reference",
                    support_excerpt_json=None,
                    admissible_for_scoring=True,
                    rejection_reason=None,
                    human_override_admitted=True,
                    human_override_reason_code="migration_backfill",
                    human_override_reason_notes="Backfilled from pre-snapshot accepted state",
                    human_override_approved_by="migration",
                    human_override_approved_at=now,
                )
            )

        declared_scope = list(ing_model.coverage_scope or [])
        # Preserve the ingredient's original last_researched_at so the
        # synthetic snapshot doesn't rewrite historical freshness. A
        # backfill should not make stale legacy research look newly
        # researched. Only imported_at gets the current timestamp.
        original_last_researched = ing_model.last_researched_at or now
        snapshot = ResearchSnapshot(
            id=snapshot_id,
            ingredient_id=ing_model.id,
            packet_schema_version="1.0-legacy",
            admissibility_rules_version=ADMISSIBILITY_RULES_VERSION,
            packet_hash=packet_hash,
            raw_packet_json=raw_payload,
            declared_coverage_scope=declared_scope,
            accepted_coverage_scope=declared_scope,
            last_researched_at=original_last_researched,
            imported_at=now,
            claude_model="migration-backfill",
            claude_session_id=None,
            prompt_version="backfill/1.0",
            status="active",
            snapshot_sources=snapshot_sources,
            snapshot_regulatory_entries=snapshot_regulatory,
            snapshot_safety_thresholds=snapshot_thresholds,
            snapshot_byproducts=snapshot_byproducts,
        )
        snapshot_repo.save_snapshot(snapshot)

        ingredient = ingredient_repo.get_by_id(ing_model.id)
        if ingredient is not None:
            accepted_reg = [
                RegulatoryEntry(
                    ingredient_id=ing_model.id,
                    jurisdiction=Jurisdiction(r.jurisdiction),
                    status=RegulatoryStatus(r.status),
                    max_concentration=r.max_concentration,
                    conditions=r.restriction_text,
                    assessment_date=r.assessment_date,
                    source_id=r.source_id,
                )
                for r in snapshot_regulatory
            ]
            accepted_thresh = [
                SafetyThreshold(
                    ingredient_id=ing_model.id,
                    product_type=ProductType(t.product_type),
                    safe_concentration=t.safe_concentration,
                    threshold_source=t.threshold_source,
                    threshold_date=t.threshold_date,
                    source_id=t.source_id,
                )
                for t in snapshot_thresholds
            ]
            accepted_byp = [
                Byproduct(
                    ingredient_id=ing_model.id,
                    byproduct_name=b.byproduct_name,
                    byproduct_cas=b.byproduct_cas,
                    formation_process=b.formation_process,
                    typical_contamination_level=b.typical_contamination_level,
                    safety_threshold=b.safety_threshold,
                    detectable_on_label=b.detectable_on_label,
                    source_id=b.source_id,
                )
                for b in snapshot_byproducts
            ]

            promote_accepted_state(
                ingredient_repo=ingredient_repo,
                ingredient=ingredient,
                research_snapshot_id=snapshot_id,
                accepted_coverage_scope=[
                    ResearchScope(s) for s in declared_scope
                ],
                accepted_regulatory_entries=accepted_reg,
                accepted_safety_thresholds=accepted_thresh,
                accepted_byproducts=accepted_byp,
            )

    # Spec §10 step 6: backfill safety_assessments with per-ingredient
    # version pinning. Deferred from Tranche 1 because direct ORM access
    # from the application layer violated clean-architecture rules. Now
    # resolved via AssessmentRepository.backfill_research_versions() —
    # the port method encapsulates the ORM join at the infrastructure
    # boundary.
    assessment_repo = SQLAlchemyAssessmentRepository(session)
    assessment_repo.backfill_research_versions(ingredient_snapshot_map)

    return ingredient_snapshot_map
