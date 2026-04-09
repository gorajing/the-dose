"""Tests for LookupIngredientUseCase.

Written TDD-first after a code review surfaced three defects in the
previously untested implementation:

1. CAS input was routed through CosIngSource.lookup() instead of
   lookup_by_cas(), ignoring the CAS-specific port method.
2. lookup_completed_at was set unconditionally, marking totally-failed
   lookups as "researched" in violation of the integrity rule
   "no data -> insufficient data, never infer safety".
3. CIR status parsing used substring matching, so "unsafe" matched
   the "safe" branch and got classified as approved.

These tests also lock in Approach C for the CAS-vs-name bifurcation:
execute_by_name(), execute_by_cas(), and a thin execute(query) dispatcher.
"""

from __future__ import annotations

from datetime import date
from unittest.mock import AsyncMock, MagicMock

import pytest

from thedose.application.ports.data_sources import (
    CIRResult,
    CosIngResult,
    PubMedResult,
    PubMedSearchResults,
)
from thedose.domain.ingredients.entities import (
    Ingredient,
    RegulatoryStatus,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    Jurisdiction,
)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _build_mocks():
    """Return (ingredient_repo, source_repo, cosing, cir, pubmed) with sane defaults.

    All async methods default to returning None (or empty results) so tests
    only override the sources they care about.
    """
    ingredient_repo = MagicMock()
    source_repo = MagicMock()
    cosing = MagicMock()
    cir = MagicMock()
    pubmed = MagicMock()

    cosing.lookup = AsyncMock(return_value=None)
    cosing.lookup_by_cas = AsyncMock(return_value=None)
    cir.lookup = AsyncMock(return_value=None)
    pubmed.search = AsyncMock(
        return_value=PubMedSearchResults(query="", total_count=0, results=[])
    )

    ingredient_repo.find_by_cas.return_value = None
    ingredient_repo.find_by_inci_name.return_value = None

    return ingredient_repo, source_repo, cosing, cir, pubmed


def _cosing_result(
    inci: str = "GLYCERIN", cas: str | None = "56-81-5"
) -> CosIngResult:
    return CosIngResult(
        inci_name=inci,
        cas_number=cas,
        restriction_status="approved",
        max_concentration=None,
        conditions=None,
        sccs_opinions=[],
        source_url="https://ec.europa.eu/cosing/glycerin",
    )


def _cir_result(assessment: str = "safe as used") -> CIRResult:
    return CIRResult(
        ingredient_name="Glycerin",
        safety_assessment=assessment,
        concentration_of_use=None,
        assessment_date=date(2019, 1, 1),
        report_url="https://cir-safety.org/glycerin",
    )


def _pubmed_search(total: int = 5) -> PubMedSearchResults:
    return PubMedSearchResults(
        query="GLYCERIN",
        total_count=total,
        results=[
            PubMedResult(
                pmid=str(i),
                title=f"Paper {i}",
                abstract=None,
                publication_date=None,
                journal=None,
            )
            for i in range(min(total, 3))
        ],
    )


def _build_use_case(ing_repo, src_repo, cosing, cir, pubmed):
    from thedose.application.lookup_ingredient import LookupIngredientUseCase

    return LookupIngredientUseCase(
        ingredient_repo=ing_repo,
        source_repo=src_repo,
        cosing=cosing,
        cir=cir,
        pubmed=pubmed,
    )


# =========================================================================== #
# execute_by_name: the "I know the INCI name" entry point
# =========================================================================== #
class TestExecuteByName:
    """Name-path lookup: parallel fan-out against all three sources."""

    async def test_returns_stub_when_all_sources_raise(self) -> None:
        """Bug #2: lookup_completed_at must stay None if every source fails.

        A totally-failed lookup must not be marked as "researched" or the
        ingredient will silently look trustworthy to the readiness gate.
        """
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        cosing.lookup.side_effect = ConnectionError("unreachable")
        cir.lookup.side_effect = ConnectionError("unreachable")
        pubmed.search.side_effect = ConnectionError("unreachable")

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)
        result = await uc.execute_by_name("Glycerin")

        assert result.is_stub is True
        assert result.lookup_completed_at is None

    async def test_marks_complete_when_at_least_one_source_returns(self) -> None:
        """Partial success counts: one reachable source marks the lookup complete."""
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        cosing.lookup.return_value = _cosing_result()
        cir.lookup.side_effect = ConnectionError("unreachable")
        pubmed.search.side_effect = ConnectionError("unreachable")

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)
        result = await uc.execute_by_name("Glycerin")

        assert result.is_stub is False
        assert result.lookup_completed_at is not None

    async def test_populates_cosing_regulatory_entry(self) -> None:
        """A CosIng hit produces a matching RegulatoryEntry on the ingredient."""
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        cosing.lookup.return_value = _cosing_result()

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)
        result = await uc.execute_by_name("Glycerin")

        cosing_entries = [
            e for e in result.regulatory_entries
            if e.jurisdiction is Jurisdiction.cosing
        ]
        assert len(cosing_entries) == 1
        assert cosing_entries[0].status is RegulatoryStatus.approved

    async def test_reuses_existing_ingredient_found_by_inci(self) -> None:
        """If the repo already has this INCI, enrich the existing row, don't create a new one."""
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        existing = Ingredient(
            id="ing-existing",
            cas_number=None,
            inci_name=INCIName("Glycerin"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            lookup_completed_at=None,
        )
        ing_repo.find_by_inci_name.return_value = existing
        cosing.lookup.return_value = _cosing_result()

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)
        result = await uc.execute_by_name("Glycerin")

        assert result.id == "ing-existing"


# =========================================================================== #
# execute_by_cas: the "I only know the CAS number" entry point
# =========================================================================== #
class TestExecuteByCas:
    """CAS-path lookup: serial CosIng resolve, then parallel CIR + PubMed."""

    async def test_uses_cas_specific_cosing_port_method(self) -> None:
        """Bug #1: must call lookup_by_cas(), never lookup() with a CAS string."""
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        cosing.lookup_by_cas.return_value = _cosing_result()

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)
        await uc.execute_by_cas("56-81-5")

        cosing.lookup_by_cas.assert_awaited_once_with("56-81-5")
        cosing.lookup.assert_not_called()

    async def test_fans_out_to_cir_and_pubmed_with_resolved_inci(self) -> None:
        """After CosIng returns the INCI name, CIR and PubMed are queried with that name.

        The CAS itself is useless to CIR and PubMed (neither indexes by CAS),
        so this serial dependency is intrinsic to the flow.
        """
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        cosing.lookup_by_cas.return_value = _cosing_result(
            inci="GLYCERIN", cas="56-81-5"
        )
        cir.lookup.return_value = _cir_result()
        pubmed.search.return_value = _pubmed_search(total=5)

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)
        result = await uc.execute_by_cas("56-81-5")

        cir.lookup.assert_awaited_once_with("GLYCERIN")
        pubmed.search.assert_awaited_once_with("GLYCERIN")
        assert result.cas_number == CASNumber("56-81-5")
        assert str(result.inci_name) == "GLYCERIN"

    async def test_raises_when_cas_unknown_to_cosing(self) -> None:
        """If CosIng has no record of the CAS, raise -- we cannot meaningfully
        query CIR or PubMed without a name, and creating a stub with the CAS
        as its INCI name would be garbage data.
        """
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        # cosing.lookup_by_cas.return_value stays None (default)

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)

        with pytest.raises(ValueError, match="not found in CosIng"):
            await uc.execute_by_cas("56-81-5")

        cir.lookup.assert_not_called()
        pubmed.search.assert_not_called()

    async def test_reuses_existing_ingredient_found_by_cas(self) -> None:
        """If the repo already has this CAS, enrich the existing row."""
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        existing = Ingredient(
            id="ing-existing",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("Glycerin"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            lookup_completed_at=None,
        )
        ing_repo.find_by_cas.return_value = existing
        cosing.lookup_by_cas.return_value = _cosing_result()

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)
        result = await uc.execute_by_cas("56-81-5")

        assert result.id == "ing-existing"


# =========================================================================== #
# CIR status mapping (Bug #3: substring matching misclassified "unsafe")
# =========================================================================== #
class TestCirStatusMapping:
    """CIR safety_assessment text -> RegulatoryStatus.

    The original implementation did `if "safe" in text: return approved`,
    which matches "unsafe" and "not safe" as substrings. This class locks
    down the correct mapping.
    """

    @pytest.mark.parametrize(
        ("cir_text", "expected"),
        [
            # True positives: should be approved
            ("safe as used", RegulatoryStatus.approved),
            ("safe", RegulatoryStatus.approved),
            ("Safe for use in cosmetics", RegulatoryStatus.approved),
            # Bug #3 cases: must NOT be approved
            ("unsafe", RegulatoryStatus.restricted),
            ("UNSAFE", RegulatoryStatus.restricted),
            ("not safe for use", RegulatoryStatus.restricted),
            # Insufficient data: conservative default is restricted
            ("insufficient data to support safety", RegulatoryStatus.restricted),
        ],
    )
    async def test_cir_assessment_text_mapped_correctly(
        self, cir_text: str, expected: RegulatoryStatus
    ) -> None:
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        cir.lookup.return_value = _cir_result(assessment=cir_text)

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)
        result = await uc.execute_by_name("Glycerin")

        cir_entry = next(
            (e for e in result.regulatory_entries if e.jurisdiction is Jurisdiction.cir),
            None,
        )
        assert cir_entry is not None, f"CIR entry should be created for '{cir_text}'"
        assert cir_entry.status is expected


# =========================================================================== #
# execute(query): the convenience dispatcher
# =========================================================================== #
class TestExecuteDispatcher:
    """execute(query) dispatches to the CAS or name path based on query format."""

    async def test_routes_cas_shaped_input_to_cas_path(self) -> None:
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        cosing.lookup_by_cas.return_value = _cosing_result()

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)
        await uc.execute("56-81-5")

        cosing.lookup_by_cas.assert_awaited_once_with("56-81-5")
        cosing.lookup.assert_not_called()

    async def test_routes_name_shaped_input_to_name_path(self) -> None:
        ing_repo, src_repo, cosing, cir, pubmed = _build_mocks()
        cosing.lookup.return_value = _cosing_result()

        uc = _build_use_case(ing_repo, src_repo, cosing, cir, pubmed)
        await uc.execute("Glycerin")

        cosing.lookup.assert_awaited_once_with("GLYCERIN")
        cosing.lookup_by_cas.assert_not_called()
