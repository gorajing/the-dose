"""ImportIngredientResearchUseCase -- snapshot-first import pipeline.

Implements the §8 importer algorithm from
``docs/specs/2026-04-10-claim-admissibility-and-research-snapshots-design.md``:

1. Validate packet (done upstream at the infrastructure validator boundary).
2. Resolve ingredient identity (create stub if new).
3. Compute ``packet_hash`` and short-circuit if a matching active snapshot exists.
4. Resolve or create canonical sources.
5. Create the snapshot and its ``snapshot_sources`` rows.
6. Write snapshot claim rows with support metadata.
7. Run admissibility rules per claim.
8. Compute ``accepted_coverage_scope``. Branch: if zero admissible claims
   remain, follow the §8.3 fully-inadmissible path (snapshot persisted as
   ``rejected``, accepted truth untouched, prior active not superseded).
9. Otherwise promote admissible claims via ``promote_accepted_state``.
10. Mark prior active snapshot (if any) as ``superseded``.
11. Return an ``ImportReport``.

Transaction ownership: this use case does NOT commit. ``session_scope``
at the CLI boundary commits once the unit of work is complete.

Accepts a ``ValidatedPacket`` (DTO + raw dict + precomputed hash) from
the infrastructure validator module. The DTOs are plain dataclasses --
no Pydantic imports -- per the clean-architecture layer rules.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from thedose.application.admissibility import (
    ADMISSIBILITY_RULES_VERSION,
    evaluate_claim,
    project_accepted_from_snapshot,
    promote_accepted_state,
)
from thedose.application.ports.repositories import (
    IngredientRepository,
    ResearchQueueRepository,
    ResearchSnapshotRepository,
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
from thedose.domain.research.entities import (
    ResearchQueueEntry,
    ResearchSnapshot,
    SnapshotByproduct,
    SnapshotRegulatoryEntry,
    SnapshotSafetyThreshold,
    SnapshotSource,
)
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
    id: str  # packet-local ID, mapped to a canonical DB id at import time
    source_type: SourceType
    title: str
    url: str
    publication_date: date | None
    retrieved_at: datetime
    authority_level: AuthorityLevel
    retrieval_method: str
    # Schema 2.0 retrieval metadata. Defaults are conservative so that
    # 1.0 packets (produced before these fields existed) route through
    # the §8.3 inadmissible path instead of auto-admitting claims under
    # unknown support metadata.
    verification_method: str = "manual_read"
    source_specificity: str = "general_reference"


@dataclass(frozen=True)
class RegulatoryEntryDTO:
    jurisdiction: Jurisdiction
    status: RegulatoryStatus
    max_concentration: float | None
    conditions: str | None
    assessment_date: date | None
    source_id: str
    # Schema 2.0 admissibility metadata with conservative defaults.
    support_origin: str = "general_knowledge"
    support_specificity: str = "general_reference"
    support_excerpt_json: dict[str, Any] | None = None


@dataclass(frozen=True)
class SafetyThresholdDTO:
    product_type: ProductType
    safe_concentration: float
    threshold_source: str
    threshold_date: date | None
    source_id: str
    support_origin: str = "general_knowledge"
    support_specificity: str = "general_reference"
    support_excerpt_json: dict[str, Any] | None = None


@dataclass(frozen=True)
class ByproductDTO:
    byproduct_name: str
    byproduct_cas: str | None
    formation_process: str
    typical_contamination_level: str | None
    safety_threshold: float | None
    detectable_on_label: bool
    source_id: str
    support_origin: str = "general_knowledge"
    support_specificity: str = "general_reference"
    support_excerpt_json: dict[str, Any] | None = None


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
# ValidatedPacket -- DTO + raw bytes + precomputed hash bundle
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ValidatedPacket:
    """A validated research packet bundled with its raw form and hash.

    The raw form is preserved so the importer can persist it verbatim
    into ``research_snapshots.raw_packet_json`` for audit replay. The
    hash is computed once at validation time from the canonical
    serialization of the raw form, and then reused for the §8 step 3
    idempotency short-circuit and the snapshot row's ``packet_hash``
    column.

    Bundling these at the validator boundary means the importer never
    has to re-parse the raw JSON or recompute the hash.
    """

    dto: IngredientResearchPacketDTO
    raw_packet_json: dict[str, Any]
    packet_hash: str


def compute_packet_hash(raw: dict[str, Any]) -> str:
    """Canonical hash per spec §5.1.

    ``sha256(json.dumps(packet, sort_keys=True, separators=(",", ":")))``
    -- stable across whitespace, key order, and Unicode normalization
    of the raw dict representation.
    """
    canonical = json.dumps(raw, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------- #
# ImportReport
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ImportReport:
    """Structured import result surfaced to the CLI formatter.

    Per spec §8.2, carries declared vs accepted coverage scope so that
    the admissibility layer is visible to the operator at import time.
    """

    ingredient_id: str
    inci_name: str
    was_new: bool
    # Snapshot-first fields (spec §8.2)
    snapshot_id: str
    snapshot_status: str  # "active" | "rejected"
    declared_coverage_scope: list[ResearchScope]
    accepted_coverage_scope: list[ResearchScope]
    rejected_claims_count: int
    admissibility_rules_version: str
    # Legacy REPLACE-semantics fields preserved for CLI output compatibility
    replaced: bool
    previous_coverage_scope: list[ResearchScope] | None
    sources_written: int
    regulatory_entries_written: int
    safety_thresholds_written: int
    byproducts_written: int
    last_researched_at: datetime
    previous_last_researched_at: datetime | None
    imported_at: datetime
    # No-op short-circuit flag (spec §8 step 3)
    no_op: bool = False


# --------------------------------------------------------------------------- #
# Use case
# --------------------------------------------------------------------------- #
class ImportIngredientResearchUseCase:
    """Snapshot-first import pipeline. See module docstring for algorithm."""

    def __init__(
        self,
        ingredient_repo: IngredientRepository,
        source_repo: SourceRepository,
        research_snapshot_repo: ResearchSnapshotRepository,
        research_queue_repo: ResearchQueueRepository | None = None,
    ) -> None:
        self._ingredient_repo = ingredient_repo
        self._source_repo = source_repo
        self._research_snapshot_repo = research_snapshot_repo
        self._research_queue_repo = research_queue_repo

    # ------------------------------------------------------------------ #
    # Public entry point
    # ------------------------------------------------------------------ #
    def execute(self, packet: ValidatedPacket) -> ImportReport:
        now = datetime.now(UTC)
        dto = packet.dto

        # --- Step 2: resolve ingredient identity ---
        existing = self._resolve_identity(dto.ingredient)
        if existing is None:
            ingredient = self._new_ingredient(dto.ingredient)
            was_new = True
            previous_coverage: list[ResearchScope] | None = None
            previous_last_researched: datetime | None = None
            self._ingredient_repo.save(ingredient)
        else:
            ingredient = existing
            was_new = False
            previous_coverage = list(ingredient.coverage_scope)
            previous_last_researched = ingredient.last_researched_at

        ingredient_id = ingredient.id

        # --- Step 3: hash short-circuit ---
        # Find the current active snapshot (if any). If its hash matches
        # the incoming packet, short-circuit without any further writes.
        # Either way, the result is cached so we can supersede it later
        # without re-querying.
        active_snapshot = self._research_snapshot_repo.find_active_by_ingredient(
            ingredient_id
        )
        if (
            active_snapshot is not None
            and active_snapshot.packet_hash == packet.packet_hash
        ):
            return self._make_no_op_report(
                ingredient=ingredient,
                existing_snapshot=active_snapshot,
                dto=dto,
                was_new=was_new,
                previous_coverage=previous_coverage,
                previous_last_researched=previous_last_researched,
                now=now,
            )

        # --- Step 4: canonical source resolution ---
        # packet-local source id -> canonical DB source id
        canonical_source_id_map: dict[str, str] = {}
        for source_dto in dto.sources:
            candidate = Source(
                id=str(uuid.uuid4()),
                source_type=source_dto.source_type,
                title=source_dto.title,
                url=source_dto.url,
                publication_date=source_dto.publication_date,
                last_verified_at=None,
                authority_level=source_dto.authority_level,
                retrieval_method=source_dto.retrieval_method,
                date_retrieved=source_dto.retrieved_at,
            )
            resolved = self._source_repo.resolve_or_create_canonical_source(
                candidate
            )
            canonical_source_id_map[source_dto.id] = resolved.id

        # --- Step 5 & 6: build snapshot and its children (in-memory) ---
        snapshot_id = str(uuid.uuid4())

        snapshot_sources = self._build_snapshot_sources(
            dto, snapshot_id, canonical_source_id_map
        )
        snapshot_regulatory_entries = self._build_snapshot_regulatory_entries(
            dto, snapshot_id, ingredient_id, canonical_source_id_map
        )
        snapshot_safety_thresholds = self._build_snapshot_safety_thresholds(
            dto, snapshot_id, ingredient_id, canonical_source_id_map
        )
        snapshot_byproducts = self._build_snapshot_byproducts(
            dto, snapshot_id, ingredient_id, canonical_source_id_map
        )

        # --- Step 7 & 8: compute admissibility outcome ---
        admissible_regulatory = [
            r for r in snapshot_regulatory_entries if r.admissible_for_scoring
        ]
        admissible_thresholds = [
            t for t in snapshot_safety_thresholds if t.admissible_for_scoring
        ]
        admissible_byproducts = [
            b for b in snapshot_byproducts if b.admissible_for_scoring
        ]

        total_claims = (
            len(snapshot_regulatory_entries)
            + len(snapshot_safety_thresholds)
            + len(snapshot_byproducts)
        )
        total_admissible = (
            len(admissible_regulatory)
            + len(admissible_thresholds)
            + len(admissible_byproducts)
        )
        total_rejected = total_claims - total_admissible

        # "Fully inadmissible" means: the packet declared at least one
        # claim, and every one of those claims was rejected.
        is_fully_inadmissible = total_claims > 0 and total_admissible == 0

        declared_scope = list(dto.coverage_scope)

        snapshot_status = "rejected" if is_fully_inadmissible else "active"

        # --- Update ingredient identity fields in both paths ---
        # Identity updates are orthogonal to admissibility: a packet
        # with correct INCI but inadmissible claims should still refresh
        # the ingredient's identity metadata.
        ingredient.inci_name = INCIName(dto.ingredient.inci_name)
        if dto.ingredient.cas_number is not None:
            ingredient.cas_number = CASNumber(dto.ingredient.cas_number)
        ingredient.common_names = list(dto.ingredient.common_names)
        ingredient.chemical_formula = dto.ingredient.chemical_formula
        ingredient.ingredient_class = dto.ingredient.ingredient_class

        # --- Build the ResearchSnapshot aggregate ---
        # accepted_coverage_scope starts empty; set from projection below.
        snapshot = ResearchSnapshot(
            id=snapshot_id,
            ingredient_id=ingredient_id,
            packet_schema_version=dto.schema_version,
            admissibility_rules_version=ADMISSIBILITY_RULES_VERSION,
            packet_hash=packet.packet_hash,
            raw_packet_json=packet.raw_packet_json,
            declared_coverage_scope=[s.value for s in declared_scope],
            accepted_coverage_scope=[],
            last_researched_at=dto.research_metadata.last_researched_at,
            imported_at=now,
            claude_model=dto.research_metadata.claude_run.model,
            claude_session_id=dto.research_metadata.claude_run.session_id,
            prompt_version=dto.research_metadata.claude_run.prompt_version,
            status=snapshot_status,
            snapshot_sources=snapshot_sources,
            snapshot_regulatory_entries=snapshot_regulatory_entries,
            snapshot_safety_thresholds=snapshot_safety_thresholds,
            snapshot_byproducts=snapshot_byproducts,
        )

        # Derive accepted_coverage_scope from the projection for active
        # snapshots. Rejected snapshots keep [].
        if not is_fully_inadmissible:
            pre_projection = project_accepted_from_snapshot(
                snapshot, ingredient_id
            )
            snapshot.accepted_coverage_scope = [
                s.value for s in pre_projection.coverage_scope
            ]

        self._research_snapshot_repo.save_snapshot(snapshot)

        if is_fully_inadmissible:
            # --- §8.3 fully inadmissible path ---
            # Snapshot persists as status=rejected. Accepted truth is
            # NOT promoted — including evidence fields (pubmed_pmids,
            # evidence_summary, etc.), which are part of accepted truth.
            # A fully-inadmissible packet contributes nothing to the
            # ingredient's accepted state; only the snapshot is
            # preserved for audit. Prior active snapshot is NOT
            # superseded. Identity updates on the ingredient are still
            # saved because identity is orthogonal to admissibility.
            self._ingredient_repo.save(ingredient)

            # Queue: all claims rejected → ingredient needs re-research.
            from thedose.application.queue_policy import classify_batch_blocker

            rejection_reasons = self._collect_rejection_reasons(
                snapshot_regulatory_entries,
                snapshot_safety_thresholds,
                snapshot_byproducts,
            )
            blocker = classify_batch_blocker(
                snapshot_regulatory_entries,
                snapshot_safety_thresholds,
                snapshot_byproducts,
            )
            self._upsert_research_queue(
                ingredient_id=ingredient_id,
                declared_scope=declared_scope,
                missing_scopes=[s.value for s in declared_scope],
                failure_reason="; ".join(rejection_reasons) or None,
                blocker=blocker,
                now=now,
            )

            return ImportReport(
                ingredient_id=ingredient_id,
                inci_name=str(ingredient.inci_name),
                was_new=was_new,
                snapshot_id=snapshot_id,
                snapshot_status="rejected",
                declared_coverage_scope=declared_scope,
                accepted_coverage_scope=[],
                rejected_claims_count=total_rejected,
                admissibility_rules_version=ADMISSIBILITY_RULES_VERSION,
                replaced=False,
                previous_coverage_scope=previous_coverage,
                sources_written=len(dto.sources),
                regulatory_entries_written=len(snapshot_regulatory_entries),
                safety_thresholds_written=len(snapshot_safety_thresholds),
                byproducts_written=len(snapshot_byproducts),
                last_researched_at=dto.research_metadata.last_researched_at,
                previous_last_researched_at=previous_last_researched,
                imported_at=now,
                no_op=False,
            )

        # --- Step 9: promote admissible claims into accepted truth ---
        # Use the shared pure projection function (spec §9) instead of
        # inline conversion. The snapshot aggregate was already persisted
        # above, so we project from the in-memory domain entity.
        projection = project_accepted_from_snapshot(snapshot, ingredient_id)

        # Update evidence fields and timestamps on the success path.
        # Evidence doesn't pass through admissibility -- it's a soft
        # signal that feeds the scoring engine's confidence dimension.
        ingredient.pubmed_pmids = list(dto.evidence.pubmed_pmids)
        ingredient.evidence_summary = dto.evidence.evidence_summary
        ingredient.evidence_quality = dto.evidence.evidence_quality
        ingredient.known_concerns = list(dto.evidence.known_concerns)
        ingredient.known_benefits = list(dto.evidence.known_benefits)
        ingredient.last_researched_at = dto.research_metadata.last_researched_at
        ingredient.imported_at = now

        promote_accepted_state(
            ingredient_repo=self._ingredient_repo,
            ingredient=ingredient,
            research_snapshot_id=snapshot_id,
            accepted_coverage_scope=projection.coverage_scope,
            accepted_regulatory_entries=projection.regulatory_entries,
            accepted_safety_thresholds=projection.safety_thresholds,
            accepted_byproducts=projection.byproducts,
        )

        # --- Step 10: supersede prior active snapshot ---
        # Done after the promote step; both land in the same transaction
        # via session_scope at the CLI boundary. active_snapshot was
        # cached above, before any writes, so this never matches the
        # new snapshot that was just saved.
        if active_snapshot is not None:
            self._research_snapshot_repo.mark_superseded(active_snapshot.id)

        # Queue: check for missing scopes. If accepted covers all
        # declared scopes, mark any existing entry completed.
        declared_set = {s.value for s in declared_scope}
        accepted_set = {s.value for s in projection.coverage_scope}
        missing = sorted(declared_set - accepted_set)
        if missing:
            self._upsert_research_queue(
                ingredient_id=ingredient_id,
                declared_scope=declared_scope,
                missing_scopes=missing,
                failure_reason=None,
                blocker=None,
                now=now,
            )
        else:
            self._complete_research_queue(ingredient_id)

        return ImportReport(
            ingredient_id=ingredient_id,
            inci_name=str(ingredient.inci_name),
            was_new=was_new,
            snapshot_id=snapshot_id,
            snapshot_status="active",
            declared_coverage_scope=declared_scope,
            accepted_coverage_scope=projection.coverage_scope,
            rejected_claims_count=total_rejected,
            admissibility_rules_version=ADMISSIBILITY_RULES_VERSION,
            replaced=not was_new,
            previous_coverage_scope=previous_coverage,
            sources_written=len(dto.sources),
            regulatory_entries_written=len(snapshot_regulatory_entries),
            safety_thresholds_written=len(snapshot_safety_thresholds),
            byproducts_written=len(snapshot_byproducts),
            last_researched_at=dto.research_metadata.last_researched_at,
            previous_last_researched_at=previous_last_researched,
            imported_at=now,
            no_op=False,
        )

    # ------------------------------------------------------------------ #
    # Helpers -- identity resolution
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

        # Guard against silent INCI overwrite via CAS-only match.
        # When CAS matches an existing record but the new INCI is unknown to
        # the DB, the prior code path returned the CAS-matched record and
        # then overwrote its INCI with the new packet's INCI (line 391).
        # That path silently merges genuinely-distinct ingredients that
        # happen to share a registry-level CAS (genus-level extracts like
        # Glycyrrhiza Glabra/Inflata sharing 84775-66-6) AND prevents true
        # synonyms (Ceramide 3 / Ceramide NP both at 178436-06-1) from
        # coexisting cleanly.
        #
        # Resolution: when the CAS-matched record's existing INCI differs
        # from the new packet's INCI AND the new INCI is NOT already
        # recognized as a synonym in the existing record's common_names,
        # raise IdentityConflictError. The orchestrator must then resolve:
        #   (a) genus-level CAS sharing across distinct species — remove
        #       CAS from one packet or use a more specific identifier;
        #   (b) true synonymy — add the new INCI to the existing record's
        #       common_names rather than introducing a competing INCI.
        if match_by_cas is not None and match_by_inci is None:
            # Use INCIName normalization (strip + upper) on BOTH sides of
            # the comparison so the guard isn't brittle to incidental
            # whitespace in packet INCI strings (Codex P2 finding on PR #6).
            # `match_by_cas.inci_name` is already an INCIName instance and
            # therefore already normalized. `identity.inci_name` is a raw
            # str from the DTO and must be normalized through INCIName
            # before comparison. Ditto for `common_names` entries.
            existing_inci = str(match_by_cas.inci_name)  # already normalized
            new_inci = str(INCIName(identity.inci_name))
            if existing_inci != new_inci:
                # Bidirectional synonym recognition (Codex P1 finding on PR #6,
                # 2nd follow-up review): the prior implementation only checked
                # the existing record's common_names. But import REPLACEs
                # common_names rather than UNIONing, so import-order can break
                # the guard:
                #   1. Import packet A with common_names=[A, B]
                #   2. Import packet B with common_names=[B] — B is in
                #      existing_synonyms, resolves cleanly. Save overwrites
                #      common_names to [B], dropping A.
                #   3. Re-import packet A with common_names=[A] — A is no
                #      longer in existing_synonyms. False IdentityConflictError.
                #
                # Fix: synonym recognition is bidirectional. Either side can
                # declare the relationship by listing the other's INCI in its
                # common_names. The guard checks if EITHER:
                #   - the new INCI appears in the existing record's common_names
                #   - the existing INCI appears in the new packet's common_names
                # Both directions are honest signals of synonymy.
                #
                # Build both synonym sets defensively. INCIName(...) raises
                # ValueError on blank/whitespace-only strings; skip those.
                def _normalize_synonyms(names: list[str]) -> set[str]:
                    out: set[str] = set()
                    for n in names:
                        try:
                            out.add(str(INCIName(n)))
                        except ValueError:
                            continue
                    return out

                existing_synonyms = _normalize_synonyms(
                    list(match_by_cas.common_names)
                )
                new_synonyms = _normalize_synonyms(
                    list(identity.common_names)
                )
                cross_recognized = (
                    new_inci in existing_synonyms
                    or existing_inci in new_synonyms
                )
                if not cross_recognized:
                    raise IdentityConflictError(
                        f"CAS {identity.cas_number} matches ingredient "
                        f"{match_by_cas.id} with canonical INCI "
                        f"'{match_by_cas.inci_name}', but new packet has "
                        f"INCI '{identity.inci_name}' which is not in the "
                        f"existing record's common_names. Two possibilities:\n"
                        f"  (a) Genus-level CAS sharing across distinct "
                        f"species (e.g., Glycyrrhiza Glabra / Glycyrrhiza "
                        f"Inflata both at CAS 84775-66-6). Resolve by "
                        f"removing the shared CAS from one packet, or by "
                        f"using a species-specific identifier.\n"
                        f"  (b) True synonymy (e.g., Ceramide 3 = Ceramide "
                        f"NP, same chemical, two INCI names). Resolve by "
                        f"adding '{identity.inci_name}' to the existing "
                        f"record's common_names rather than introducing a "
                        f"competing INCI."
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

    # ------------------------------------------------------------------ #
    # Helpers -- snapshot children builders
    # ------------------------------------------------------------------ #
    def _build_snapshot_sources(
        self,
        dto: IngredientResearchPacketDTO,
        snapshot_id: str,
        canonical_source_id_map: dict[str, str],
    ) -> list[SnapshotSource]:
        return [
            SnapshotSource(
                snapshot_id=snapshot_id,
                source_id=canonical_source_id_map[s.id],
                retrieved_at=s.retrieved_at,
                verification_method=s.verification_method,
                source_specificity=s.source_specificity,
                retrieval_notes=None,
                content_hash=None,
            )
            for s in dto.sources
        ]

    def _build_snapshot_regulatory_entries(
        self,
        dto: IngredientResearchPacketDTO,
        snapshot_id: str,
        ingredient_id: str,
        canonical_source_id_map: dict[str, str],
    ) -> list[SnapshotRegulatoryEntry]:
        result: list[SnapshotRegulatoryEntry] = []
        for re_dto in dto.regulatory_entries:
            decision = evaluate_claim(
                re_dto.support_origin, re_dto.support_specificity
            )
            result.append(
                SnapshotRegulatoryEntry(
                    id=str(uuid.uuid4()),
                    snapshot_id=snapshot_id,
                    ingredient_id=ingredient_id,
                    jurisdiction=re_dto.jurisdiction.value,
                    status=re_dto.status.value,
                    max_concentration=re_dto.max_concentration,
                    restriction_text=re_dto.conditions,
                    assessment_date=re_dto.assessment_date,
                    source_id=canonical_source_id_map[re_dto.source_id],
                    support_origin=re_dto.support_origin,
                    support_specificity=re_dto.support_specificity,
                    support_excerpt_json=re_dto.support_excerpt_json,
                    admissible_for_scoring=decision.admissible_for_scoring,
                    rejection_reason=decision.rejection_reason,
                    human_override_admitted=None,
                    human_override_reason_code=None,
                    human_override_reason_notes=None,
                    human_override_approved_by=None,
                    human_override_approved_at=None,
                )
            )
        return result

    def _build_snapshot_safety_thresholds(
        self,
        dto: IngredientResearchPacketDTO,
        snapshot_id: str,
        ingredient_id: str,
        canonical_source_id_map: dict[str, str],
    ) -> list[SnapshotSafetyThreshold]:
        result: list[SnapshotSafetyThreshold] = []
        for t_dto in dto.safety_thresholds:
            decision = evaluate_claim(
                t_dto.support_origin, t_dto.support_specificity
            )
            result.append(
                SnapshotSafetyThreshold(
                    id=str(uuid.uuid4()),
                    snapshot_id=snapshot_id,
                    ingredient_id=ingredient_id,
                    product_type=t_dto.product_type.value,
                    safe_concentration=t_dto.safe_concentration,
                    threshold_source=t_dto.threshold_source,
                    threshold_date=t_dto.threshold_date,
                    source_id=canonical_source_id_map[t_dto.source_id],
                    support_origin=t_dto.support_origin,
                    support_specificity=t_dto.support_specificity,
                    support_excerpt_json=t_dto.support_excerpt_json,
                    admissible_for_scoring=decision.admissible_for_scoring,
                    rejection_reason=decision.rejection_reason,
                    human_override_admitted=None,
                    human_override_reason_code=None,
                    human_override_reason_notes=None,
                    human_override_approved_by=None,
                    human_override_approved_at=None,
                )
            )
        return result

    def _build_snapshot_byproducts(
        self,
        dto: IngredientResearchPacketDTO,
        snapshot_id: str,
        ingredient_id: str,
        canonical_source_id_map: dict[str, str],
    ) -> list[SnapshotByproduct]:
        result: list[SnapshotByproduct] = []
        for b_dto in dto.byproducts:
            decision = evaluate_claim(
                b_dto.support_origin, b_dto.support_specificity
            )
            natural_key = self._byproduct_natural_key(
                ingredient_id, b_dto.byproduct_cas, b_dto.byproduct_name
            )
            result.append(
                SnapshotByproduct(
                    id=str(uuid.uuid4()),
                    snapshot_id=snapshot_id,
                    ingredient_id=ingredient_id,
                    natural_key=natural_key,
                    byproduct_name=b_dto.byproduct_name,
                    byproduct_cas=b_dto.byproduct_cas,
                    formation_process=b_dto.formation_process,
                    typical_contamination_level=b_dto.typical_contamination_level,
                    safety_threshold=b_dto.safety_threshold,
                    detectable_on_label=b_dto.detectable_on_label,
                    source_id=canonical_source_id_map[b_dto.source_id],
                    support_origin=b_dto.support_origin,
                    support_specificity=b_dto.support_specificity,
                    support_excerpt_json=b_dto.support_excerpt_json,
                    admissible_for_scoring=decision.admissible_for_scoring,
                    rejection_reason=decision.rejection_reason,
                    human_override_admitted=None,
                    human_override_reason_code=None,
                    human_override_reason_notes=None,
                    human_override_approved_by=None,
                    human_override_approved_at=None,
                )
            )
        return result

    def _byproduct_natural_key(
        self, ingredient_id: str, cas: str | None, name: str
    ) -> str:
        """Compose a cross-snapshot natural key for a byproduct row.

        Per spec §5.4.1: ``(ingredient_id, byproduct_cas || normalized_name)``.
        Prefers CAS when available; falls back to a lowercased name.
        """
        tail = cas if cas else name.strip().lower()
        return f"{ingredient_id}:{tail}"

    # ------------------------------------------------------------------ #
    # Helpers -- ImportReport construction for the no-op path
    # ------------------------------------------------------------------ #
    def _make_no_op_report(
        self,
        *,
        ingredient: Ingredient,
        existing_snapshot: ResearchSnapshot,
        dto: IngredientResearchPacketDTO,
        was_new: bool,
        previous_coverage: list[ResearchScope] | None,
        previous_last_researched: datetime | None,
        now: datetime,
    ) -> ImportReport:
        """Build an ImportReport for the §8 step 3 hash short-circuit path.

        ``rejected_claims_count`` is reported as 0 because the no-op
        path skips claim loading entirely. This is a NON-AUTHORITATIVE
        approximation: the original import's report carried the real
        count. Tranche 2 may persist the count on the snapshot row so
        the no-op path can echo it accurately.
        """
        return ImportReport(
            ingredient_id=ingredient.id,
            inci_name=str(ingredient.inci_name),
            was_new=was_new,
            snapshot_id=existing_snapshot.id,
            snapshot_status="active",
            declared_coverage_scope=list(dto.coverage_scope),
            accepted_coverage_scope=[
                ResearchScope(s) for s in existing_snapshot.accepted_coverage_scope
            ],
            rejected_claims_count=0,
            admissibility_rules_version=existing_snapshot.admissibility_rules_version,
            replaced=False,
            previous_coverage_scope=previous_coverage,
            sources_written=0,
            regulatory_entries_written=0,
            safety_thresholds_written=0,
            byproducts_written=0,
            last_researched_at=existing_snapshot.last_researched_at,
            previous_last_researched_at=previous_last_researched,
            imported_at=now,
            no_op=True,
        )

    # ------------------------------------------------------------------ #
    # Helpers -- research queue integration (Tranche 2 item 3)
    # ------------------------------------------------------------------ #
    def _collect_rejection_reasons(
        self,
        regulatory: list[SnapshotRegulatoryEntry],
        thresholds: list[SnapshotSafetyThreshold],
        byproducts: list[SnapshotByproduct],
    ) -> list[str]:
        """Gather distinct rejection reasons from all snapshot claims."""
        reasons: set[str] = set()
        for claim in [*regulatory, *thresholds, *byproducts]:
            if claim.rejection_reason:
                reasons.add(claim.rejection_reason)
        return sorted(reasons)

    def _upsert_research_queue(
        self,
        *,
        ingredient_id: str,
        declared_scope: list[ResearchScope],
        missing_scopes: list[str],
        failure_reason: str | None,
        blocker: str | None,
        now: datetime,
    ) -> None:
        """Create or update a research queue entry for the ingredient.

        Increments ``attempt_count`` and updates ``last_attempted_at``
        on every call. ``failure_reason`` is overwritten with the latest
        rejection info (previous reasons are preserved in the snapshot
        ledger, not in the queue). ``blocker`` is an explicit
        classification from the caller — no text parsing.
        """
        if self._research_queue_repo is None:
            return

        existing = self._research_queue_repo.find_by_ingredient(ingredient_id)
        if existing is not None:
            existing.missing_scopes = missing_scopes
            existing.attempt_count += 1
            existing.last_attempted_at = now
            if failure_reason is not None:
                existing.failure_reason = failure_reason
            if blocker is not None:
                existing.blocked_on = blocker
            if existing.status == "completed":
                existing.status = "pending"
            self._research_queue_repo.save(existing)
        else:
            entry = ResearchQueueEntry(
                id=str(uuid.uuid4()),
                ingredient_id=ingredient_id,
                required_scopes=[s.value for s in declared_scope],
                missing_scopes=missing_scopes,
                priority=0,
                status="blocked" if blocker else "pending",
                blocked_on=blocker,
                suggested_retrieval_method=None,
                failure_reason=failure_reason,
                attempt_count=1,
                last_attempted_at=now,
                product_frequency_score=0,
                upstream_version_at_research_time=None,
            )
            self._research_queue_repo.save(entry)

    def _complete_research_queue(self, ingredient_id: str) -> None:
        """Mark a queue entry as completed when all declared scopes are covered."""
        if self._research_queue_repo is None:
            return

        existing = self._research_queue_repo.find_by_ingredient(ingredient_id)
        if existing is not None and existing.status != "completed":
            existing.status = "completed"
            existing.missing_scopes = []
            self._research_queue_repo.save(existing)
