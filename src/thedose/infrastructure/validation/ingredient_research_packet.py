"""Pydantic v2 models for the IngredientResearchPacket product contract.

Two schema versions coexist during the deprecation window:

- ``IngredientResearchPacketModel`` (schema_version "1.0") -- the
  original contract. Preserved unchanged so existing packets continue
  to parse. 1.0 packets produce DTOs with conservative support-metadata
  defaults (``general_knowledge`` / ``general_reference``), which the
  admissibility rule matrix rejects, so they route through the §8.3
  inadmissible path and no longer auto-populate accepted truth.
- ``IngredientResearchPacketModelV2`` (schema_version "2.0") -- adds
  required support metadata on sources and claim rows so the importer
  can evaluate admissibility for real.

The module-level ``validate_packet`` function dispatches on
``schema_version`` and bundles the result into a ``ValidatedPacket``
(DTO + raw dict + precomputed hash) that the importer consumes.

Enforces all integrity rules from spec §6.3 at the infrastructure
boundary, then produces an application-layer DTO via ``.to_dto()`` so
the use case stays free of Pydantic imports.

Pydantic lives in infrastructure/validation/ per the clean-architecture
rule: framework imports only in the outermost layer.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from thedose.application.import_ingredient_research import (
    ByproductDTO,
    ClaudeRunDTO,
    EvidenceDTO,
    IngredientIdentityDTO,
    IngredientResearchPacketDTO,
    RegulatoryEntryDTO,
    ResearchMetadataDTO,
    SafetyThresholdDTO,
    SourceDTO,
    ValidatedPacket,
    compute_packet_hash,
)
from thedose.domain.ingredients.entities import EvidenceQuality, RegulatoryStatus
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    IngredientClass,
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.value_objects import ProductType
from thedose.domain.sources.entities import AuthorityLevel, SourceType


class IngredientIdentityModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inci_name: str
    cas_number: str | None = None
    common_names: list[str] = Field(default_factory=list)
    chemical_formula: str | None = None
    ingredient_class: IngredientClass | None = None

    @field_validator("inci_name")
    @classmethod
    def _inci_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("inci_name must not be empty or whitespace-only")
        return v

    @field_validator("cas_number")
    @classmethod
    def _cas_checksum(cls, v: str | None) -> str | None:
        if v is None:
            return None
        # Delegate to the domain value object's validation.
        CASNumber(v)  # raises ValueError on bad format or checksum
        return v


class ClaudeRunModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    session_id: str | None = None
    prompt_version: str


class ResearchMetadataModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    last_researched_at: datetime
    claude_run: ClaudeRunModel


class SourceModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)  # packet-local ID, must be non-empty
    source_type: SourceType
    title: str
    url: str
    publication_date: date | None = None
    retrieved_at: datetime
    authority_level: AuthorityLevel
    retrieval_method: str


class RegulatoryEntryModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jurisdiction: Jurisdiction
    status: RegulatoryStatus
    max_concentration: float | None = None
    conditions: str | None = None
    assessment_date: date | None = None
    source_id: str = Field(min_length=1)


class SafetyThresholdModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_type: ProductType
    safe_concentration: float
    threshold_source: str
    threshold_date: date | None = None
    source_id: str = Field(min_length=1)


class ByproductModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    byproduct_name: str
    byproduct_cas: str | None = None
    formation_process: str
    typical_contamination_level: str | None = None
    safety_threshold: float | None = None
    detectable_on_label: bool
    source_id: str = Field(min_length=1)


class EvidenceModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pubmed_pmids: list[str] = Field(default_factory=list)
    evidence_summary: str | None = None
    evidence_quality: EvidenceQuality = EvidenceQuality.none
    known_concerns: list[str] = Field(default_factory=list)
    known_benefits: list[str] = Field(default_factory=list)


class IngredientResearchPacketModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"]
    ingredient: IngredientIdentityModel
    coverage_scope: list[ResearchScope] = Field(min_length=1)
    research_metadata: ResearchMetadataModel
    sources: list[SourceModel] = Field(default_factory=list)
    regulatory_entries: list[RegulatoryEntryModel] = Field(default_factory=list)
    safety_thresholds: list[SafetyThresholdModel] = Field(default_factory=list)
    byproducts: list[ByproductModel] = Field(default_factory=list)
    evidence: EvidenceModel

    @model_validator(mode="after")
    def _validate_source_ids_unique(self) -> "IngredientResearchPacketModel":
        ids = [s.id for s in self.sources]
        if len(ids) != len(set(ids)):
            raise ValueError("source ids must be unique within the packet")
        return self

    @model_validator(mode="after")
    def _validate_source_references_resolve(self) -> "IngredientResearchPacketModel":
        valid_ids = {s.id for s in self.sources}

        for entry in self.regulatory_entries:
            if entry.source_id not in valid_ids:
                raise ValueError(
                    f"regulatory_entry.source_id {entry.source_id!r} does not "
                    f"match any declared source"
                )

        for threshold in self.safety_thresholds:
            if threshold.source_id not in valid_ids:
                raise ValueError(
                    f"safety_threshold.source_id {threshold.source_id!r} does not "
                    f"match any declared source"
                )

        for byproduct in self.byproducts:
            if byproduct.source_id not in valid_ids:
                raise ValueError(
                    f"byproduct.source_id {byproduct.source_id!r} does not "
                    f"match any declared source"
                )

        return self

    @model_validator(mode="after")
    def _validate_pubmed_requires_evidence(self) -> "IngredientResearchPacketModel":
        if ResearchScope.pubmed in self.coverage_scope:
            has_pmids = bool(self.evidence.pubmed_pmids)
            has_summary = bool(
                self.evidence.evidence_summary
                and self.evidence.evidence_summary.strip()
            )
            if not (has_pmids or has_summary):
                raise ValueError(
                    "pubmed in coverage_scope requires evidence "
                    "(non-empty pubmed_pmids or non-empty evidence_summary)"
                )
        return self

    @model_validator(mode="after")
    def _validate_jurisdiction_scopes_have_regulatory_entries(
        self,
    ) -> "IngredientResearchPacketModel":
        jurisdictional_scopes = {
            ResearchScope.cosing: Jurisdiction.cosing,
            ResearchScope.cir: Jurisdiction.cir,
            ResearchScope.sccs: Jurisdiction.sccs,
            ResearchScope.fda: Jurisdiction.fda,
            ResearchScope.prop65: Jurisdiction.prop65,
        }

        jurisdictions_with_entries = {
            e.jurisdiction for e in self.regulatory_entries
        }

        for scope, jurisdiction in jurisdictional_scopes.items():
            if (
                scope in self.coverage_scope
                and jurisdiction not in jurisdictions_with_entries
            ):
                raise ValueError(
                    f"{scope.value} in coverage_scope requires at least one "
                    f"regulatory_entry with jurisdiction={jurisdiction.value} "
                    f"(use status='not_assessed' for 'checked but no listing')"
                )

        return self

    # Conversion to application-layer DTO
    def to_dto(self) -> IngredientResearchPacketDTO:
        return IngredientResearchPacketDTO(
            schema_version=self.schema_version,
            ingredient=IngredientIdentityDTO(
                inci_name=self.ingredient.inci_name,
                cas_number=self.ingredient.cas_number,
                common_names=list(self.ingredient.common_names),
                chemical_formula=self.ingredient.chemical_formula,
                ingredient_class=self.ingredient.ingredient_class,
            ),
            coverage_scope=list(self.coverage_scope),
            research_metadata=ResearchMetadataDTO(
                last_researched_at=self.research_metadata.last_researched_at,
                claude_run=ClaudeRunDTO(
                    model=self.research_metadata.claude_run.model,
                    session_id=self.research_metadata.claude_run.session_id,
                    prompt_version=self.research_metadata.claude_run.prompt_version,
                ),
            ),
            sources=[
                SourceDTO(
                    id=s.id,
                    source_type=s.source_type,
                    title=s.title,
                    url=s.url,
                    publication_date=s.publication_date,
                    retrieved_at=s.retrieved_at,
                    authority_level=s.authority_level,
                    retrieval_method=s.retrieval_method,
                )
                for s in self.sources
            ],
            regulatory_entries=[
                RegulatoryEntryDTO(
                    jurisdiction=e.jurisdiction,
                    status=e.status,
                    max_concentration=e.max_concentration,
                    conditions=e.conditions,
                    assessment_date=e.assessment_date,
                    source_id=e.source_id,
                )
                for e in self.regulatory_entries
            ],
            safety_thresholds=[
                SafetyThresholdDTO(
                    product_type=t.product_type,
                    safe_concentration=t.safe_concentration,
                    threshold_source=t.threshold_source,
                    threshold_date=t.threshold_date,
                    source_id=t.source_id,
                )
                for t in self.safety_thresholds
            ],
            byproducts=[
                ByproductDTO(
                    byproduct_name=b.byproduct_name,
                    byproduct_cas=b.byproduct_cas,
                    formation_process=b.formation_process,
                    typical_contamination_level=b.typical_contamination_level,
                    safety_threshold=b.safety_threshold,
                    detectable_on_label=b.detectable_on_label,
                    source_id=b.source_id,
                )
                for b in self.byproducts
            ],
            evidence=EvidenceDTO(
                pubmed_pmids=list(self.evidence.pubmed_pmids),
                evidence_summary=self.evidence.evidence_summary,
                evidence_quality=self.evidence.evidence_quality,
                known_concerns=list(self.evidence.known_concerns),
                known_benefits=list(self.evidence.known_benefits),
            ),
        )


# --------------------------------------------------------------------------- #
# Schema v2.0 models
# --------------------------------------------------------------------------- #
# Per spec §6, v2.0 adds support metadata to sources and claim rows.
# Deliberately implemented as fresh Pydantic classes rather than via
# inheritance so the shape of each version is explicit and diff-able,
# and so adding a required field to v2 never accidentally affects v1.


class SupportExcerptModelV2(BaseModel):
    model_config = ConfigDict(extra="forbid")

    excerpt_text: str
    page_reference: str | None = None
    extraction_method: str
    excerpt_hash: str


class SourceModelV2(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    source_type: SourceType
    title: str
    url: str
    publication_date: date | None = None
    retrieved_at: datetime
    authority_level: AuthorityLevel
    retrieval_method: str
    # v2.0 retrieval metadata (required, per spec §6.1).
    verification_method: str
    source_specificity: str


class RegulatoryEntryModelV2(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jurisdiction: Jurisdiction
    status: RegulatoryStatus
    max_concentration: float | None = None
    conditions: str | None = None
    assessment_date: date | None = None
    source_id: str = Field(min_length=1)
    # v2.0 admissibility metadata (required, per spec §6.2).
    support_origin: str
    support_specificity: str
    support_excerpt: SupportExcerptModelV2 | None = None


class SafetyThresholdModelV2(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_type: ProductType
    safe_concentration: float
    threshold_source: str
    threshold_date: date | None = None
    source_id: str = Field(min_length=1)
    support_origin: str
    support_specificity: str
    support_excerpt: SupportExcerptModelV2 | None = None


class ByproductModelV2(BaseModel):
    model_config = ConfigDict(extra="forbid")

    byproduct_name: str
    byproduct_cas: str | None = None
    formation_process: str
    typical_contamination_level: str | None = None
    safety_threshold: float | None = None
    detectable_on_label: bool
    source_id: str = Field(min_length=1)
    support_origin: str
    support_specificity: str
    support_excerpt: SupportExcerptModelV2 | None = None


class IngredientResearchPacketModelV2(BaseModel):
    """Schema 2.0 packet model with required admissibility support metadata."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["2.0"]
    ingredient: IngredientIdentityModel
    coverage_scope: list[ResearchScope] = Field(min_length=1)
    research_metadata: ResearchMetadataModel
    sources: list[SourceModelV2] = Field(default_factory=list)
    regulatory_entries: list[RegulatoryEntryModelV2] = Field(default_factory=list)
    safety_thresholds: list[SafetyThresholdModelV2] = Field(default_factory=list)
    byproducts: list[ByproductModelV2] = Field(default_factory=list)
    evidence: EvidenceModel

    # Same integrity rules as v1 (duplicated here rather than inherited
    # because Pydantic v2 BaseModel subclass model_validators don't
    # compose cleanly across versions, and duplicating keeps the
    # per-version invariants explicit and grep-able).

    @model_validator(mode="after")
    def _validate_source_ids_unique(self) -> "IngredientResearchPacketModelV2":
        ids = [s.id for s in self.sources]
        if len(ids) != len(set(ids)):
            raise ValueError("source ids must be unique within the packet")
        return self

    @model_validator(mode="after")
    def _validate_source_references_resolve(
        self,
    ) -> "IngredientResearchPacketModelV2":
        valid_ids = {s.id for s in self.sources}

        for entry in self.regulatory_entries:
            if entry.source_id not in valid_ids:
                raise ValueError(
                    f"regulatory_entry.source_id {entry.source_id!r} does not "
                    f"match any declared source"
                )

        for threshold in self.safety_thresholds:
            if threshold.source_id not in valid_ids:
                raise ValueError(
                    f"safety_threshold.source_id {threshold.source_id!r} does not "
                    f"match any declared source"
                )

        for byproduct in self.byproducts:
            if byproduct.source_id not in valid_ids:
                raise ValueError(
                    f"byproduct.source_id {byproduct.source_id!r} does not "
                    f"match any declared source"
                )

        return self

    @model_validator(mode="after")
    def _validate_pubmed_requires_evidence(
        self,
    ) -> "IngredientResearchPacketModelV2":
        if ResearchScope.pubmed in self.coverage_scope:
            has_pmids = bool(self.evidence.pubmed_pmids)
            has_summary = bool(
                self.evidence.evidence_summary
                and self.evidence.evidence_summary.strip()
            )
            if not (has_pmids or has_summary):
                raise ValueError(
                    "pubmed in coverage_scope requires evidence "
                    "(non-empty pubmed_pmids or non-empty evidence_summary)"
                )
        return self

    @model_validator(mode="after")
    def _validate_jurisdiction_scopes_have_regulatory_entries(
        self,
    ) -> "IngredientResearchPacketModelV2":
        jurisdictional_scopes = {
            ResearchScope.cosing: Jurisdiction.cosing,
            ResearchScope.cir: Jurisdiction.cir,
            ResearchScope.sccs: Jurisdiction.sccs,
            ResearchScope.fda: Jurisdiction.fda,
            ResearchScope.prop65: Jurisdiction.prop65,
        }

        jurisdictions_with_entries = {
            e.jurisdiction for e in self.regulatory_entries
        }

        for scope, jurisdiction in jurisdictional_scopes.items():
            if (
                scope in self.coverage_scope
                and jurisdiction not in jurisdictions_with_entries
            ):
                raise ValueError(
                    f"{scope.value} in coverage_scope requires at least one "
                    f"regulatory_entry with jurisdiction={jurisdiction.value} "
                    f"(use status='not_assessed' for 'checked but no listing')"
                )

        return self

    # Conversion to application-layer DTO
    def to_dto(self) -> IngredientResearchPacketDTO:
        return IngredientResearchPacketDTO(
            schema_version=self.schema_version,
            ingredient=IngredientIdentityDTO(
                inci_name=self.ingredient.inci_name,
                cas_number=self.ingredient.cas_number,
                common_names=list(self.ingredient.common_names),
                chemical_formula=self.ingredient.chemical_formula,
                ingredient_class=self.ingredient.ingredient_class,
            ),
            coverage_scope=list(self.coverage_scope),
            research_metadata=ResearchMetadataDTO(
                last_researched_at=self.research_metadata.last_researched_at,
                claude_run=ClaudeRunDTO(
                    model=self.research_metadata.claude_run.model,
                    session_id=self.research_metadata.claude_run.session_id,
                    prompt_version=self.research_metadata.claude_run.prompt_version,
                ),
            ),
            sources=[
                SourceDTO(
                    id=s.id,
                    source_type=s.source_type,
                    title=s.title,
                    url=s.url,
                    publication_date=s.publication_date,
                    retrieved_at=s.retrieved_at,
                    authority_level=s.authority_level,
                    retrieval_method=s.retrieval_method,
                    verification_method=s.verification_method,
                    source_specificity=s.source_specificity,
                )
                for s in self.sources
            ],
            regulatory_entries=[
                RegulatoryEntryDTO(
                    jurisdiction=e.jurisdiction,
                    status=e.status,
                    max_concentration=e.max_concentration,
                    conditions=e.conditions,
                    assessment_date=e.assessment_date,
                    source_id=e.source_id,
                    support_origin=e.support_origin,
                    support_specificity=e.support_specificity,
                    support_excerpt_json=(
                        e.support_excerpt.model_dump()
                        if e.support_excerpt is not None
                        else None
                    ),
                )
                for e in self.regulatory_entries
            ],
            safety_thresholds=[
                SafetyThresholdDTO(
                    product_type=t.product_type,
                    safe_concentration=t.safe_concentration,
                    threshold_source=t.threshold_source,
                    threshold_date=t.threshold_date,
                    source_id=t.source_id,
                    support_origin=t.support_origin,
                    support_specificity=t.support_specificity,
                    support_excerpt_json=(
                        t.support_excerpt.model_dump()
                        if t.support_excerpt is not None
                        else None
                    ),
                )
                for t in self.safety_thresholds
            ],
            byproducts=[
                ByproductDTO(
                    byproduct_name=b.byproduct_name,
                    byproduct_cas=b.byproduct_cas,
                    formation_process=b.formation_process,
                    typical_contamination_level=b.typical_contamination_level,
                    safety_threshold=b.safety_threshold,
                    detectable_on_label=b.detectable_on_label,
                    source_id=b.source_id,
                    support_origin=b.support_origin,
                    support_specificity=b.support_specificity,
                    support_excerpt_json=(
                        b.support_excerpt.model_dump()
                        if b.support_excerpt is not None
                        else None
                    ),
                )
                for b in self.byproducts
            ],
            evidence=EvidenceDTO(
                pubmed_pmids=list(self.evidence.pubmed_pmids),
                evidence_summary=self.evidence.evidence_summary,
                evidence_quality=self.evidence.evidence_quality,
                known_concerns=list(self.evidence.known_concerns),
                known_benefits=list(self.evidence.known_benefits),
            ),
        )


# --------------------------------------------------------------------------- #
# Dispatch -- schema_version -> validator -> ValidatedPacket
# --------------------------------------------------------------------------- #
def validate_packet(raw: dict[str, Any]) -> ValidatedPacket:
    """Validate a raw packet dict and bundle it for the importer.

    Picks the Pydantic validator class based on ``schema_version``,
    calls ``model_validate`` + ``to_dto``, computes the canonical
    ``packet_hash`` from the raw dict (once, for both the idempotency
    short-circuit and the snapshot row's hash column), and returns a
    ``ValidatedPacket`` that the importer consumes.

    Raises ``pydantic.ValidationError`` on validator failure (caller
    at the CLI boundary formats it for display). Raises ``ValueError``
    for unknown ``schema_version`` values.
    """
    schema_version = raw.get("schema_version")

    if schema_version == "1.0":
        model = IngredientResearchPacketModel.model_validate(raw)
        dto = model.to_dto()
    elif schema_version == "2.0":
        model = IngredientResearchPacketModelV2.model_validate(raw)
        dto = model.to_dto()
    else:
        raise ValueError(
            f"Unsupported schema_version: {schema_version!r}. "
            f"Expected '1.0' or '2.0'."
        )

    return ValidatedPacket(
        dto=dto,
        raw_packet_json=raw,
        packet_hash=compute_packet_hash(raw),
    )
