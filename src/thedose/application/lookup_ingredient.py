"""LookupIngredientUseCase -- orchestrates ingredient research from external sources.

Exposes three entry points:

- ``execute_by_name(inci_name)`` -- parallel fan-out to CosIng, CIR, and PubMed.
- ``execute_by_cas(cas_number)`` -- serial CosIng resolve for the INCI name,
  then parallel fan-out to CIR and PubMed with the resolved name.
- ``execute(query)`` -- convenience dispatcher that picks a path based on
  whether the query parses as a valid CAS number.

Two integrity rules are enforced:

1. ``lookup_completed_at`` is set only when at least one source was
   successfully reached. A lookup where every source raised is left as a
   stub so the readiness gate can distinguish "we tried and failed" from
   "we tried and found nothing".
2. CIR safety_assessment text is mapped with word-level checks, not
   substring matching, so "unsafe" and "not safe" do not leak into the
   approved branch via the "safe" substring.
"""

from __future__ import annotations

import asyncio
import re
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

    # ------------------------------------------------------------------ #
    # Public entry points
    # ------------------------------------------------------------------ #
    async def execute(self, query: str) -> Ingredient:
        """Dispatch to the CAS or name path based on query format.

        If ``query`` parses as a valid CAS number, route to
        :meth:`execute_by_cas`. Otherwise treat as an INCI name and route
        to :meth:`execute_by_name`.
        """
        try:
            CASNumber(query)
        except ValueError:
            return await self.execute_by_name(query)
        return await self.execute_by_cas(query)

    async def execute_by_name(self, inci_name: str) -> Ingredient:
        """Look up an ingredient by INCI name.

        Fans out in parallel to CosIng, CIR, and PubMed using the INCI
        name as the query for all three.
        """
        ingredient = self._find_or_create_by_name(inci_name)
        name_query = str(ingredient.inci_name)

        results = await asyncio.gather(
            self._cosing.lookup(name_query),
            self._cir.lookup(name_query),
            self._pubmed.search(name_query),
            return_exceptions=True,
        )
        cosing_result, cir_result, pubmed_result = results

        success_count = sum(1 for r in results if not isinstance(r, Exception))

        if isinstance(cosing_result, CosIngResult):
            self._apply_cosing(ingredient, cosing_result)
        if isinstance(cir_result, CIRResult):
            self._apply_cir(ingredient, cir_result)
        if isinstance(pubmed_result, PubMedSearchResults):
            self._apply_pubmed(ingredient, pubmed_result)

        if success_count > 0:
            ingredient.lookup_completed_at = datetime.now(UTC)

        self._ingredient_repo.save(ingredient)
        return ingredient

    async def execute_by_cas(self, cas_number: str) -> Ingredient:
        """Look up an ingredient by CAS registry number.

        CosIng is queried first (by CAS) to resolve the INCI name, which
        is then used to fan out to CIR and PubMed in parallel. If CosIng
        has no record of the CAS, :class:`ValueError` is raised -- we
        cannot query CIR or PubMed without a name, and creating a stub
        with the CAS as its INCI would be garbage data.
        """
        cas = CASNumber(cas_number)

        existing = self._ingredient_repo.find_by_cas(cas)
        cosing_result = await self._cosing.lookup_by_cas(cas_number)

        if cosing_result is None:
            raise ValueError(
                f"CAS number '{cas_number}' not found in CosIng. "
                "Cannot resolve INCI name for downstream lookups."
            )

        resolved_inci_str = cosing_result.inci_name
        ingredient = existing if existing is not None else self._new_ingredient_for_cas(
            cas=cas, resolved_inci=resolved_inci_str
        )

        self._apply_cosing(ingredient, cosing_result)

        # Fan out CIR + PubMed in parallel using the resolved name
        cir_result, pubmed_result = await asyncio.gather(
            self._cir.lookup(resolved_inci_str),
            self._pubmed.search(resolved_inci_str),
            return_exceptions=True,
        )
        if isinstance(cir_result, CIRResult):
            self._apply_cir(ingredient, cir_result)
        if isinstance(pubmed_result, PubMedSearchResults):
            self._apply_pubmed(ingredient, pubmed_result)

        # CosIng succeeded by construction, so at least one source was reached.
        ingredient.lookup_completed_at = datetime.now(UTC)

        self._ingredient_repo.save(ingredient)
        return ingredient

    # ------------------------------------------------------------------ #
    # Source application helpers
    # ------------------------------------------------------------------ #
    def _apply_cosing(
        self, ingredient: Ingredient, cosing_result: CosIngResult
    ) -> None:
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

        ingredient.regulatory_entries.append(
            RegulatoryEntry(
                ingredient_id=ingredient.id,
                jurisdiction=Jurisdiction.cosing,
                status=_map_cosing_status(cosing_result.restriction_status),
                max_concentration=cosing_result.max_concentration,
                conditions=cosing_result.conditions,
                assessment_date=None,
                source_id=source.id,
            )
        )

        # Backfill CAS if we didn't have one and CosIng provided a valid one.
        if ingredient.cas_number is None and cosing_result.cas_number:
            try:
                ingredient.cas_number = CASNumber(cosing_result.cas_number)
            except ValueError:
                pass  # Invalid CAS from source, skip silently

    def _apply_cir(self, ingredient: Ingredient, cir_result: CIRResult) -> None:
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

        ingredient.regulatory_entries.append(
            RegulatoryEntry(
                ingredient_id=ingredient.id,
                jurisdiction=Jurisdiction.cir,
                status=_map_cir_status(cir_result.safety_assessment),
                max_concentration=None,
                conditions=None,
                assessment_date=cir_result.assessment_date,
                source_id=source.id,
            )
        )

    def _apply_pubmed(
        self, ingredient: Ingredient, pubmed_result: PubMedSearchResults
    ) -> None:
        ingredient.pubmed_pmids = [r.pmid for r in pubmed_result.results]
        ingredient.evidence_quality = _evidence_quality_from_count(
            pubmed_result.total_count
        )

    # ------------------------------------------------------------------ #
    # Ingredient construction helpers
    # ------------------------------------------------------------------ #
    def _find_or_create_by_name(self, inci_name: str) -> Ingredient:
        inci = INCIName(inci_name)
        existing = self._ingredient_repo.find_by_inci_name(inci)
        if existing is not None:
            return existing
        return Ingredient(
            id=str(uuid.uuid4()),
            cas_number=None,
            inci_name=inci,
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            lookup_completed_at=None,
        )

    def _new_ingredient_for_cas(
        self, cas: CASNumber, resolved_inci: str
    ) -> Ingredient:
        return Ingredient(
            id=str(uuid.uuid4()),
            cas_number=cas,
            inci_name=INCIName(resolved_inci),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            lookup_completed_at=None,
        )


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


# Word-boundary-aware matchers. Order matters: check negatives before
# positives, because "not safe" and "unsafe" would otherwise slip through
# any "safe"-containing check.
_CIR_UNSAFE_RE = re.compile(r"\b(unsafe|not\s+safe)\b", re.IGNORECASE)
_CIR_INSUFFICIENT_RE = re.compile(r"\binsufficient\b", re.IGNORECASE)
_CIR_SAFE_RE = re.compile(r"\bsafe\b", re.IGNORECASE)


def _map_cir_status(safety_assessment: str | None) -> RegulatoryStatus:
    """Map a CIR safety assessment string to a RegulatoryStatus.

    Uses word-boundary regex matching so "unsafe" and "not safe" do not
    match the "safe" branch as substrings. Order: negatives first.
    """
    if safety_assessment is None:
        return RegulatoryStatus.not_assessed

    if _CIR_UNSAFE_RE.search(safety_assessment):
        return RegulatoryStatus.restricted
    if _CIR_INSUFFICIENT_RE.search(safety_assessment):
        return RegulatoryStatus.restricted
    if _CIR_SAFE_RE.search(safety_assessment):
        return RegulatoryStatus.approved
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
