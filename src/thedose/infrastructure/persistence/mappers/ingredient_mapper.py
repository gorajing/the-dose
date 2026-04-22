"""Mapper: Ingredient domain entity <-> IngredientModel ORM model.

Also maps sub-entities: RegulatoryEntry, SafetyThreshold, Byproduct.
"""

from __future__ import annotations

from thedose.domain.ingredients.entities import (
    Byproduct,
    EvidenceQuality,
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
    SafetyThreshold,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.value_objects import ProductType
from thedose.infrastructure.persistence.mappers import ensure_utc
from thedose.infrastructure.persistence.models.ingredient import (
    ByproductModel,
    IngredientModel,
    RegulatoryEntryModel,
    SafetyThresholdModel,
)


# --------------------------------------------------------------------------- #
# RegulatoryEntry
# --------------------------------------------------------------------------- #
def _regulatory_entry_to_domain(model: RegulatoryEntryModel) -> RegulatoryEntry:
    return RegulatoryEntry(
        ingredient_id=model.ingredient_id,
        jurisdiction=Jurisdiction(model.jurisdiction),
        status=RegulatoryStatus(model.status),
        max_concentration=model.max_concentration,
        conditions=model.conditions,
        assessment_date=model.assessment_date,
        source_id=model.source_id,
        research_snapshot_id=model.research_snapshot_id,
        inferred_authoritative=model.inferred_authoritative,
    )


def _regulatory_entry_to_model(entity: RegulatoryEntry) -> RegulatoryEntryModel:
    return RegulatoryEntryModel(
        ingredient_id=entity.ingredient_id,
        jurisdiction=entity.jurisdiction.value,
        status=entity.status.value,
        max_concentration=entity.max_concentration,
        conditions=entity.conditions,
        assessment_date=entity.assessment_date,
        source_id=entity.source_id,
        research_snapshot_id=entity.research_snapshot_id,
        inferred_authoritative=entity.inferred_authoritative,
    )


# --------------------------------------------------------------------------- #
# SafetyThreshold
# --------------------------------------------------------------------------- #
def _safety_threshold_to_domain(model: SafetyThresholdModel) -> SafetyThreshold:
    return SafetyThreshold(
        ingredient_id=model.ingredient_id,
        product_type=ProductType(model.product_type),
        safe_concentration=model.safe_concentration,
        threshold_source=model.threshold_source,
        threshold_date=model.threshold_date,
        source_id=model.source_id,
        research_snapshot_id=model.research_snapshot_id,
    )


def _safety_threshold_to_model(entity: SafetyThreshold) -> SafetyThresholdModel:
    return SafetyThresholdModel(
        ingredient_id=entity.ingredient_id,
        product_type=entity.product_type.value,
        safe_concentration=entity.safe_concentration,
        threshold_source=entity.threshold_source,
        threshold_date=entity.threshold_date,
        source_id=entity.source_id,
        research_snapshot_id=entity.research_snapshot_id,
    )


# --------------------------------------------------------------------------- #
# Byproduct
# --------------------------------------------------------------------------- #
def _byproduct_to_domain(model: ByproductModel) -> Byproduct:
    return Byproduct(
        ingredient_id=model.ingredient_id,
        byproduct_name=model.byproduct_name,
        byproduct_cas=model.byproduct_cas,
        formation_process=model.formation_process,
        typical_contamination_level=model.typical_contamination_level,
        safety_threshold=model.safety_threshold,
        detectable_on_label=model.detectable_on_label,
        source_id=model.source_id,
        research_snapshot_id=model.research_snapshot_id,
    )


def _byproduct_to_model(entity: Byproduct) -> ByproductModel:
    return ByproductModel(
        ingredient_id=entity.ingredient_id,
        byproduct_name=entity.byproduct_name,
        byproduct_cas=entity.byproduct_cas,
        formation_process=entity.formation_process,
        typical_contamination_level=entity.typical_contamination_level,
        safety_threshold=entity.safety_threshold,
        detectable_on_label=entity.detectable_on_label,
        source_id=entity.source_id,
        research_snapshot_id=entity.research_snapshot_id,
    )


# --------------------------------------------------------------------------- #
# CAS number helper — invalid values in DB become None
# --------------------------------------------------------------------------- #
def _cas_from_db(raw: str | None) -> CASNumber | None:
    if raw is None:
        return None
    try:
        return CASNumber(raw)
    except ValueError:
        return None


# --------------------------------------------------------------------------- #
# Ingredient
# --------------------------------------------------------------------------- #
def to_domain(model: IngredientModel) -> Ingredient:
    """Convert an IngredientModel ORM instance to an Ingredient domain entity."""
    return Ingredient(
        id=model.id,
        cas_number=_cas_from_db(model.cas_number),
        inci_name=INCIName(model.inci_name),
        common_names=list(model.common_names or []),
        chemical_formula=model.chemical_formula,
        ingredient_class=(
            IngredientClass(model.ingredient_class)
            if model.ingredient_class is not None
            else None
        ),
        last_researched_at=ensure_utc(model.last_researched_at),
        imported_at=ensure_utc(model.imported_at),
        coverage_scope=[ResearchScope(s) for s in (model.coverage_scope or [])],
        regulatory_entries=[
            _regulatory_entry_to_domain(r) for r in model.regulatory_entries
        ],
        safety_thresholds=[
            _safety_threshold_to_domain(t) for t in model.safety_thresholds
        ],
        byproducts=[_byproduct_to_domain(b) for b in model.byproducts],
        pubmed_pmids=list(model.pubmed_pmids or []),
        evidence_summary=model.evidence_summary,
        evidence_quality=EvidenceQuality(model.evidence_quality),
        known_concerns=list(model.known_concerns or []),
        known_benefits=list(model.known_benefits or []),
        ewg_score=model.ewg_score,
        ewg_score_date=model.ewg_score_date,
        ewg_data_gaps=model.ewg_data_gaps,
    )


def to_model(entity: Ingredient) -> IngredientModel:
    """Convert an Ingredient domain entity to an IngredientModel ORM instance."""
    model = IngredientModel(
        id=entity.id,
        cas_number=str(entity.cas_number) if entity.cas_number is not None else None,
        inci_name=str(entity.inci_name),
        common_names=entity.common_names,
        chemical_formula=entity.chemical_formula,
        ingredient_class=(
            entity.ingredient_class.value
            if entity.ingredient_class is not None
            else None
        ),
        last_researched_at=entity.last_researched_at,
        imported_at=entity.imported_at,
        coverage_scope=[s.value for s in entity.coverage_scope],
        pubmed_pmids=entity.pubmed_pmids,
        evidence_summary=entity.evidence_summary,
        evidence_quality=entity.evidence_quality.value,
        known_concerns=entity.known_concerns,
        known_benefits=entity.known_benefits,
        ewg_score=entity.ewg_score,
        ewg_score_date=entity.ewg_score_date,
        ewg_data_gaps=entity.ewg_data_gaps,
    )
    model.regulatory_entries = [
        _regulatory_entry_to_model(r) for r in entity.regulatory_entries
    ]
    model.safety_thresholds = [
        _safety_threshold_to_model(t) for t in entity.safety_thresholds
    ]
    model.byproducts = [_byproduct_to_model(b) for b in entity.byproducts]
    return model
