"""LookupIngredientUseCase -- orchestrates ingredient research from external sources.

Queries CosIng, CIR, and PubMed in parallel to enrich an Ingredient
with regulatory, safety, and evidence data.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime

from thedose.application.ports.data_sources import (
    CIRResult,
    CIRSource,
    CosIngResult,
    CosIngSource,
    PubMedSearchResults,
    PubMedSource,
)
from thedose.application.ports.repositories import (
    IngredientRepository,
    SourceRepository,
)
from thedose.domain.ingredients.entities import (
    EvidenceQuality,
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
)
from thedose.domain.ingredients.value_objects import CASNumber, INCIName, Jurisdiction
from thedose.domain.sources.entities import AuthorityLevel, Source, SourceType


class LookupIngredientUseCase:
    """Orchestrates ingredient lookup from external data sources."""

    def __init__(
        self,
        ingredient_repo: IngredientRepository,
        source_repo: SourceRepository,
        cosing: CosIngSource,
        cir: CIRSource,
        pubmed: PubMedSource,
    ) -> None:
        self._ingredient_repo = ingredient_repo
        self._source_repo = source_repo
        self._cosing = cosing
        self._cir = cir
        self._pubmed = pubmed

    async def execute(self, query: str) -> Ingredient:
        """Look up an ingredient by CAS number or INCI name.

        1. Finds or creates the ingredient.
        2. Queries CosIng, CIR, PubMed in parallel.
        3. Maps results to domain entities.
        4. Saves and returns the enriched ingredient.
        """
        ingredient = self._find_or_create(query)

        # Query all sources in parallel; individual failures don't block
        cosing_result, cir_result, pubmed_result = await asyncio.gather(
            self._safe_cosing_lookup(str(ingredient.inci_name)),
            self._safe_cir_lookup(str(ingredient.inci_name)),
            self._safe_pubmed_search(str(ingredient.inci_name)),
        )

        # Map CosIng result
        if cosing_result is not None:
            source = Source(
                id=str(uuid.uuid4()),
                source_type=SourceType.cosing_entry,
                title=f"CosIng: {cosing_result.inci_name}",
                url=cosing_result.source_url,
                publication_date=None,
                last_verified_date=None,
                authority_level=AuthorityLevel.regulatory,
                retrieval_method="api",
                date_retrieved=datetime.now(UTC),
            )
            self._source_repo.save(source)

            status = _map_cosing_status(cosing_result.restriction_status)
            entry = RegulatoryEntry(
                ingredient_id=ingredient.id,
                jurisdiction=Jurisdiction.cosing,
                status=status,
                max_concentration=cosing_result.max_concentration,
                conditions=cosing_result.conditions,
                assessment_date=None,
                source_id=source.id,
            )
            ingredient.regulatory_entries.append(entry)

            # Update CAS number if we didn't have one
            if ingredient.cas_number is None and cosing_result.cas_number:
                try:
                    ingredient.cas_number = CASNumber(cosing_result.cas_number)
                except ValueError:
                    pass  # Invalid CAS from source, skip

        # Map CIR result
        if cir_result is not None:
            source = Source(
                id=str(uuid.uuid4()),
                source_type=SourceType.cir_report,
                title=f"CIR: {cir_result.ingredient_name}",
                url=cir_result.report_url or "",
                publication_date=cir_result.assessment_date,
                last_verified_date=None,
                authority_level=AuthorityLevel.peer_reviewed,
                retrieval_method="api",
                date_retrieved=datetime.now(UTC),
            )
            self._source_repo.save(source)

            status = _map_cir_status(cir_result.safety_assessment)
            entry = RegulatoryEntry(
                ingredient_id=ingredient.id,
                jurisdiction=Jurisdiction.cir,
                status=status,
                max_concentration=None,
                conditions=None,
                assessment_date=cir_result.assessment_date,
                source_id=source.id,
            )
            ingredient.regulatory_entries.append(entry)

        # Map PubMed results
        if pubmed_result is not None:
            pmids = [r.pmid for r in pubmed_result.results]
            ingredient.pubmed_pmids = pmids
            ingredient.evidence_quality = _evidence_quality_from_count(
                pubmed_result.total_count
            )

        # Mark lookup as complete
        ingredient.lookup_completed_at = datetime.now(UTC)

        # Save
        self._ingredient_repo.save(ingredient)

        return ingredient

    # ------------------------------------------------------------------ #
    # Private helpers
    # ------------------------------------------------------------------ #
    def _find_or_create(self, query: str) -> Ingredient:
        """Find an existing ingredient or create a stub."""
        # Try parsing as CAS number
        try:
            cas = CASNumber(query)
            existing = self._ingredient_repo.find_by_cas(cas)
            if existing is not None:
                return existing
        except ValueError:
            pass

        # Treat as INCI name
        try:
            inci = INCIName(query)
            existing = self._ingredient_repo.find_by_inci_name(inci)
            if existing is not None:
                return existing
        except ValueError:
            pass

        # Create new stub
        inci_name = INCIName(query)
        return Ingredient(
            id=str(uuid.uuid4()),
            cas_number=None,
            inci_name=inci_name,
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            lookup_completed_at=None,
        )

    async def _safe_cosing_lookup(self, name: str) -> CosIngResult | None:
        """Query CosIng, returning None on failure."""
        try:
            return await self._cosing.lookup(name)
        except Exception:
            return None

    async def _safe_cir_lookup(self, name: str) -> CIRResult | None:
        """Query CIR, returning None on failure."""
        try:
            return await self._cir.lookup(name)
        except Exception:
            return None

    async def _safe_pubmed_search(self, name: str) -> PubMedSearchResults | None:
        """Query PubMed, returning None on failure."""
        try:
            return await self._pubmed.search(name)
        except Exception:
            return None


# --------------------------------------------------------------------------- #
# Module-level mapping helpers
# --------------------------------------------------------------------------- #
def _map_cosing_status(restriction_status: str) -> RegulatoryStatus:
    """Map a CosIng restriction status string to a RegulatoryStatus."""
    normalized = restriction_status.lower().strip()
    if normalized in ("banned", "prohibited"):
        return RegulatoryStatus.banned
    if normalized in ("restricted",):
        return RegulatoryStatus.restricted
    if normalized in ("approved", "permitted", "allowed"):
        return RegulatoryStatus.approved
    return RegulatoryStatus.not_assessed


def _map_cir_status(safety_assessment: str | None) -> RegulatoryStatus:
    """Map a CIR safety assessment string to a RegulatoryStatus."""
    if safety_assessment is None:
        return RegulatoryStatus.not_assessed
    normalized = safety_assessment.lower().strip()
    if "safe" in normalized:
        return RegulatoryStatus.approved
    if "unsafe" in normalized or "insufficient" in normalized:
        return RegulatoryStatus.restricted
    return RegulatoryStatus.not_assessed


def _evidence_quality_from_count(count: int) -> EvidenceQuality:
    """Map PubMed article count to an EvidenceQuality level."""
    if count >= 50:
        return EvidenceQuality.extensive
    if count >= 10:
        return EvidenceQuality.moderate
    if count >= 1:
        return EvidenceQuality.limited
    return EvidenceQuality.none
