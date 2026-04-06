"""Abstract data-source interfaces for external service integration.

These ABCs define what the application layer needs from external data
providers (CosIng, CIR, PubMed) without specifying how. Infrastructure
adapters implement them.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


# --------------------------------------------------------------------------- #
# Result dataclasses
# --------------------------------------------------------------------------- #
@dataclass
class CosIngResult:
    """Result from a CosIng database lookup."""

    inci_name: str
    cas_number: str | None
    restriction_status: str
    max_concentration: float | None
    conditions: str | None
    sccs_opinions: list[str]
    source_url: str


@dataclass
class CIRResult:
    """Result from a Cosmetic Ingredient Review lookup."""

    ingredient_name: str
    safety_assessment: str | None
    concentration_of_use: dict[str, float] | None
    assessment_date: date | None
    report_url: str | None


@dataclass
class PubMedResult:
    """A single PubMed article result."""

    pmid: str
    title: str
    abstract: str | None
    publication_date: date | None
    journal: str | None


@dataclass
class PubMedSearchResults:
    """Aggregated PubMed search results."""

    query: str
    total_count: int
    results: list[PubMedResult]


# --------------------------------------------------------------------------- #
# Data source ABCs
# --------------------------------------------------------------------------- #
class CosIngSource(ABC):
    """Port for querying the EU CosIng cosmetic-ingredient database."""

    @abstractmethod
    async def lookup(self, inci_name: str) -> CosIngResult | None: ...

    @abstractmethod
    async def lookup_by_cas(self, cas_number: str) -> CosIngResult | None: ...


class CIRSource(ABC):
    """Port for querying the Cosmetic Ingredient Review database."""

    @abstractmethod
    async def lookup(self, ingredient_name: str) -> CIRResult | None: ...


class PubMedSource(ABC):
    """Port for querying PubMed / NCBI."""

    @abstractmethod
    async def search(
        self, query: str, max_results: int = 20
    ) -> PubMedSearchResults: ...

    @abstractmethod
    async def fetch_article(self, pmid: str) -> PubMedResult | None: ...
