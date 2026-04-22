"""Abstract repository interfaces for the application layer.

These ABCs define what the application layer needs from persistence
without specifying how. Infrastructure adapters implement them.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from thedose.domain.assessments.entities import SafetyAssessment
from thedose.domain.brands.entities import Brand
from thedose.domain.ingredients.entities import Ingredient
from thedose.domain.ingredients.value_objects import CASNumber, INCIName
from thedose.domain.products.entities import Product
from thedose.domain.products.value_objects import ProductComparisonKey, ProductType
from thedose.domain.research.entities import ResearchQueueEntry, ResearchSnapshot
from thedose.domain.sources.entities import Source


# --------------------------------------------------------------------------- #
# IngredientRepository
# --------------------------------------------------------------------------- #
class IngredientRepository(ABC):
    """Persistence port for Ingredient aggregates."""

    @abstractmethod
    def get_by_id(self, ingredient_id: str) -> Ingredient | None: ...

    @abstractmethod
    def find_by_cas(self, cas: CASNumber) -> Ingredient | None: ...

    @abstractmethod
    def find_by_inci_name(self, name: INCIName) -> Ingredient | None: ...

    @abstractmethod
    def save(self, ingredient: Ingredient) -> None: ...

    @abstractmethod
    def list_stubs_for_product(self, product_id: str) -> list[Ingredient]: ...


# --------------------------------------------------------------------------- #
# ProductRepository
# --------------------------------------------------------------------------- #
class ProductRepository(ABC):
    """Persistence port for Product aggregates."""

    @abstractmethod
    def get_by_id(self, product_id: str) -> Product | None: ...

    @abstractmethod
    def save(self, product: Product) -> None: ...

    @abstractmethod
    def list_by_category(
        self,
        category: str,
        subcategory: str | None = None,
        product_type: ProductType | None = None,
    ) -> list[Product]: ...

    @abstractmethod
    def list_comparable(self, comparison_key: ProductComparisonKey) -> list[Product]: ...

    @abstractmethod
    def count_by_category(self, category: str) -> int: ...


# --------------------------------------------------------------------------- #
# BrandRepository
# --------------------------------------------------------------------------- #
class BrandRepository(ABC):
    """Persistence port for Brand aggregates."""

    @abstractmethod
    def get_by_id(self, brand_id: str) -> Brand | None: ...

    @abstractmethod
    def find_by_name(self, name: str) -> Brand | None: ...

    @abstractmethod
    def save(self, brand: Brand) -> None: ...


# --------------------------------------------------------------------------- #
# SourceRepository
# --------------------------------------------------------------------------- #
class SourceRepository(ABC):
    """Persistence port for Source aggregates."""

    @abstractmethod
    def get_by_id(self, source_id: str) -> Source | None: ...

    @abstractmethod
    def find_by_url(self, url: str) -> Source | None: ...

    @abstractmethod
    def save(self, source: Source) -> None: ...

    # ------------------------------------------------------------------ #
    # Canonical source catalog (added in claim-admissibility tranche 1).
    # These are not wired into the importer yet; PR 4's importer rewrite
    # will call ``resolve_or_create_canonical_source`` instead of
    # ``save`` to dedupe sources across snapshots.
    # ------------------------------------------------------------------ #
    @abstractmethod
    def find_by_canonical_key(self, canonical_key: str) -> Source | None: ...

    @abstractmethod
    def resolve_or_create_canonical_source(self, candidate: Source) -> Source: ...


# --------------------------------------------------------------------------- #
# ResearchSnapshotRepository
# --------------------------------------------------------------------------- #
class ResearchSnapshotRepository(ABC):
    """Persistence port for the research-snapshot ledger.

    Added in claim-admissibility tranche 1, PR 2. Wired into the
    importer in PR 4. ``mark_superseded`` and ``find_active_by_hash``
    support the §8 importer algorithm's status lifecycle and
    idempotency short-circuit respectively.
    """

    @abstractmethod
    def save_snapshot(self, snapshot: ResearchSnapshot) -> None: ...

    @abstractmethod
    def get_by_id(self, snapshot_id: str) -> ResearchSnapshot | None: ...

    @abstractmethod
    def find_active_by_ingredient(
        self, ingredient_id: str
    ) -> ResearchSnapshot | None: ...

    @abstractmethod
    def find_active_by_hash(
        self, ingredient_id: str, packet_hash: str
    ) -> ResearchSnapshot | None: ...

    @abstractmethod
    def mark_superseded(self, snapshot_id: str) -> None: ...

    @abstractmethod
    def set_status(self, snapshot_id: str, status: str) -> None:
        """Set a snapshot's status. Used by override lifecycle transitions."""
        ...

    @abstractmethod
    def find_claim_by_id(self, claim_id: str) -> tuple[str, str, dict] | None:
        """Find a snapshot claim by ID across all claim tables.

        Returns ``(claim_type, snapshot_id, claim_fields)`` or None.
        ``claim_type`` is one of ``"regulatory"``, ``"threshold"``,
        ``"byproduct"``. ``claim_fields`` contains the mutable override
        fields and the support metadata needed for re-evaluation.
        """
        ...

    @abstractmethod
    def apply_override(
        self,
        claim_id: str,
        claim_type: str,
        override_fields: dict,
    ) -> None:
        """Write override fields onto a snapshot claim row.

        ``override_fields`` must contain: ``human_override_admitted``,
        ``human_override_reason_code``, ``human_override_reason_notes``,
        ``human_override_approved_by``, ``human_override_approved_at``,
        ``admissible_for_scoring``, ``rejection_reason``.
        """
        ...


# --------------------------------------------------------------------------- #
# AssessmentRepository
# --------------------------------------------------------------------------- #
class AssessmentRepository(ABC):
    """Persistence port for SafetyAssessment aggregates."""

    @abstractmethod
    def get_by_id(self, assessment_id: str) -> SafetyAssessment | None: ...

    @abstractmethod
    def get_latest_for_product(self, product_id: str) -> SafetyAssessment | None: ...

    @abstractmethod
    def get_latest_approved_for_product(
        self, product_id: str
    ) -> SafetyAssessment | None: ...

    @abstractmethod
    def list_latest_approved_by_category(
        self,
        category: str,
        subcategory: str | None = None,
        limit: int = 50,
    ) -> list[SafetyAssessment]: ...

    @abstractmethod
    def save(self, assessment: SafetyAssessment) -> None: ...

    @abstractmethod
    def backfill_research_versions(
        self, ingredient_snapshot_map: dict[str, str]
    ) -> int:
        """Backfill ingredient_research_versions on existing assessments.

        For each assessment lacking version pinning, resolves the
        product's ingredients and builds a ``{ingredient_id: snapshot_id}``
        map from ``ingredient_snapshot_map``. Returns the number of
        assessments updated. Idempotent: assessments that already have
        a non-null ``ingredient_research_versions`` are skipped.
        """
        ...


# --------------------------------------------------------------------------- #
# ResearchQueueRepository
# --------------------------------------------------------------------------- #
class ResearchQueueRepository(ABC):
    """Persistence port for research queue entries (spec §5.8).

    Provides CRUD plus operational queries for research planning:
    what needs researching, what's blocked, and what would unblock
    the most ingredients.
    """

    @abstractmethod
    def get_by_id(self, entry_id: str) -> ResearchQueueEntry | None: ...

    @abstractmethod
    def find_by_ingredient(
        self, ingredient_id: str
    ) -> ResearchQueueEntry | None:
        """Find the queue entry for an ingredient (at most one active entry)."""
        ...

    @abstractmethod
    def save(self, entry: ResearchQueueEntry) -> None: ...

    @abstractmethod
    def list_by_status(
        self, status: str, limit: int = 50
    ) -> list[ResearchQueueEntry]: ...

    @abstractmethod
    def list_by_priority(self, limit: int = 50) -> list[ResearchQueueEntry]:
        """Return pending/blocked entries ordered by priority descending."""
        ...

    @abstractmethod
    def count_by_blocked_on(self) -> dict[str, int]:
        """Return {blocked_on_reason: count} for infrastructure roadmap."""
        ...
