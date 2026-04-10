"""ImportIngredientResearchUseCase -- atomic REPLACE of an ingredient's research payload.

Accepts an application-layer DTO (not a Pydantic model) so the
application layer stays free of framework imports. The Pydantic
validation model lives in infrastructure/validation/ and produces
this DTO via a .to_dto() method.

Error behavior is reject-wholesale: any validation or integrity
failure raises before writing anything to the DB.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from thedose.application.ports.repositories import (
    IngredientRepository,
    SourceRepository,
)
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
from thedose.domain.sources.entities import AuthorityLevel, Source, SourceType


# --------------------------------------------------------------------------- #
# Errors
# --------------------------------------------------------------------------- #
class IdentityConflictError(Exception):
    """Raised when a packet's CAS and INCI both resolve to different ingredients."""


# --------------------------------------------------------------------------- #
# Application-layer DTOs (plain dataclasses, no Pydantic)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class IngredientIdentityDTO:
    inci_name: str
    cas_number: str | None
    common_names: list[str]
    chemical_formula: str | None
    ingredient_class: IngredientClass | None


@dataclass(frozen=True)
class SourceDTO:
    id: str  # packet-local ID
    source_type: SourceType
    title: str
    url: str
    publication_date: date | None
    retrieved_at: datetime
    authority_level: AuthorityLevel
    retrieval_method: str


@dataclass(frozen=True)
class RegulatoryEntryDTO:
    jurisdiction: Jurisdiction
    status: RegulatoryStatus
    max_concentration: float | None
    conditions: str | None
    assessment_date: date | None
    source_id: str  # refers to a SourceDTO.id


@dataclass(frozen=True)
class SafetyThresholdDTO:
    product_type: ProductType
    safe_concentration: float
    threshold_source: str
    threshold_date: date | None
    source_id: str


@dataclass(frozen=True)
class ByproductDTO:
    byproduct_name: str
    byproduct_cas: str | None
    formation_process: str
    typical_contamination_level: str | None
    safety_threshold: float | None
    detectable_on_label: bool
    source_id: str


@dataclass(frozen=True)
class EvidenceDTO:
    pubmed_pmids: list[str]
    evidence_summary: str | None
    evidence_quality: EvidenceQuality
    known_concerns: list[str]
    known_benefits: list[str]


@dataclass(frozen=True)
class ClaudeRunDTO:
    model: str
    session_id: str | None
    prompt_version: str


@dataclass(frozen=True)
class ResearchMetadataDTO:
    last_researched_at: datetime
    claude_run: ClaudeRunDTO


@dataclass(frozen=True)
class IngredientResearchPacketDTO:
    schema_version: str
    ingredient: IngredientIdentityDTO
    coverage_scope: list[ResearchScope]
    research_metadata: ResearchMetadataDTO
    sources: list[SourceDTO]
    regulatory_entries: list[RegulatoryEntryDTO]
    safety_thresholds: list[SafetyThresholdDTO]
    byproducts: list[ByproductDTO]
    evidence: EvidenceDTO


# --------------------------------------------------------------------------- #
# ImportReport
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ImportReport:
    ingredient_id: str
    inci_name: str
    was_new: bool
    replaced: bool
    new_coverage_scope: list[ResearchScope]
    previous_coverage_scope: list[ResearchScope] | None
    sources_written: int
    regulatory_entries_written: int
    safety_thresholds_written: int
    byproducts_written: int
    last_researched_at: datetime
    previous_last_researched_at: datetime | None
    imported_at: datetime


# --------------------------------------------------------------------------- #
# Use case
# --------------------------------------------------------------------------- #
class ImportIngredientResearchUseCase:
    """Atomic REPLACE of an ingredient's research payload from a validated packet."""

    def __init__(
        self,
        ingredient_repo: IngredientRepository,
        source_repo: SourceRepository,
    ) -> None:
        self._ingredient_repo = ingredient_repo
        self._source_repo = source_repo

    def execute(self, packet: IngredientResearchPacketDTO) -> ImportReport:
        now = datetime.now(UTC)

        # Identity resolution
        existing = self._resolve_identity(packet.ingredient)

        # Build or update the Ingredient
        if existing is None:
            ingredient = self._new_ingredient(packet.ingredient)
            was_new = True
            previous_coverage = None
            previous_last_researched = None
        else:
            ingredient = existing
            was_new = False
            previous_coverage = list(ingredient.coverage_scope)
            previous_last_researched = ingredient.last_researched_at
            # Update identity fields (new packet wins)
            ingredient.inci_name = INCIName(packet.ingredient.inci_name)
            if packet.ingredient.cas_number:
                ingredient.cas_number = CASNumber(packet.ingredient.cas_number)
            ingredient.common_names = list(packet.ingredient.common_names)
            ingredient.chemical_formula = packet.ingredient.chemical_formula
            ingredient.ingredient_class = packet.ingredient.ingredient_class

        # REPLACE research payload
        source_id_map = self._write_sources(packet.sources)
        ingredient.regulatory_entries = [
            self._map_regulatory_entry(entry, ingredient.id, source_id_map)
            for entry in packet.regulatory_entries
        ]
        ingredient.safety_thresholds = [
            self._map_safety_threshold(t, ingredient.id, source_id_map)
            for t in packet.safety_thresholds
        ]
        ingredient.byproducts = [
            self._map_byproduct(b, ingredient.id, source_id_map)
            for b in packet.byproducts
        ]
        ingredient.pubmed_pmids = list(packet.evidence.pubmed_pmids)
        ingredient.evidence_summary = packet.evidence.evidence_summary
        ingredient.evidence_quality = packet.evidence.evidence_quality
        ingredient.known_concerns = list(packet.evidence.known_concerns)
        ingredient.known_benefits = list(packet.evidence.known_benefits)
        ingredient.coverage_scope = list(packet.coverage_scope)
        ingredient.last_researched_at = packet.research_metadata.last_researched_at
        ingredient.imported_at = now

        self._ingredient_repo.save(ingredient)

        return ImportReport(
            ingredient_id=ingredient.id,
            inci_name=str(ingredient.inci_name),
            was_new=was_new,
            replaced=not was_new,
            new_coverage_scope=list(packet.coverage_scope),
            previous_coverage_scope=previous_coverage,
            sources_written=len(packet.sources),
            regulatory_entries_written=len(packet.regulatory_entries),
            safety_thresholds_written=len(packet.safety_thresholds),
            byproducts_written=len(packet.byproducts),
            last_researched_at=packet.research_metadata.last_researched_at,
            previous_last_researched_at=previous_last_researched,
            imported_at=now,
        )

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #
    def _resolve_identity(
        self, identity: IngredientIdentityDTO
    ) -> Ingredient | None:
        match_by_cas: Ingredient | None = None
        if identity.cas_number:
            match_by_cas = self._ingredient_repo.find_by_cas(
                CASNumber(identity.cas_number)
            )

        match_by_inci = self._ingredient_repo.find_by_inci_name(
            INCIName(identity.inci_name)
        )

        if (
            match_by_cas is not None
            and match_by_inci is not None
            and match_by_cas.id != match_by_inci.id
        ):
            raise IdentityConflictError(
                f"CAS {identity.cas_number} matches ingredient "
                f"{match_by_cas.id}, but INCI {identity.inci_name} matches "
                f"different ingredient {match_by_inci.id}. Rejecting -- "
                f"resolve the conflict upstream."
            )

        return match_by_cas or match_by_inci

    def _new_ingredient(self, identity: IngredientIdentityDTO) -> Ingredient:
        return Ingredient(
            id=str(uuid.uuid4()),
            cas_number=(
                CASNumber(identity.cas_number) if identity.cas_number else None
            ),
            inci_name=INCIName(identity.inci_name),
            common_names=list(identity.common_names),
            chemical_formula=identity.chemical_formula,
            ingredient_class=identity.ingredient_class,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )

    def _write_sources(self, source_dtos: list[SourceDTO]) -> dict[str, str]:
        """Persist each source with a fresh UUID. Returns packet_id -> db_id map."""
        id_map: dict[str, str] = {}
        for dto in source_dtos:
            db_id = str(uuid.uuid4())
            id_map[dto.id] = db_id
            source = Source(
                id=db_id,
                source_type=dto.source_type,
                title=dto.title,
                url=dto.url,
                publication_date=dto.publication_date,
                last_verified_date=None,
                authority_level=dto.authority_level,
                retrieval_method=dto.retrieval_method,
                date_retrieved=dto.retrieved_at,
            )
            self._source_repo.save(source)
        return id_map

    def _map_regulatory_entry(
        self,
        dto: RegulatoryEntryDTO,
        ingredient_id: str,
        source_id_map: dict[str, str],
    ) -> RegulatoryEntry:
        return RegulatoryEntry(
            ingredient_id=ingredient_id,
            jurisdiction=dto.jurisdiction,
            status=dto.status,
            max_concentration=dto.max_concentration,
            conditions=dto.conditions,
            assessment_date=dto.assessment_date,
            source_id=source_id_map[dto.source_id],
        )

    def _map_safety_threshold(
        self,
        dto: SafetyThresholdDTO,
        ingredient_id: str,
        source_id_map: dict[str, str],
    ) -> SafetyThreshold:
        return SafetyThreshold(
            ingredient_id=ingredient_id,
            product_type=dto.product_type,
            safe_concentration=dto.safe_concentration,
            threshold_source=dto.threshold_source,
            threshold_date=dto.threshold_date,
            source_id=source_id_map[dto.source_id],
        )

    def _map_byproduct(
        self,
        dto: ByproductDTO,
        ingredient_id: str,
        source_id_map: dict[str, str],
    ) -> Byproduct:
        return Byproduct(
            ingredient_id=ingredient_id,
            byproduct_name=dto.byproduct_name,
            byproduct_cas=dto.byproduct_cas,
            formation_process=dto.formation_process,
            typical_contamination_level=dto.typical_contamination_level,
            safety_threshold=dto.safety_threshold,
            detectable_on_label=dto.detectable_on_label,
            source_id=source_id_map[dto.source_id],
        )
