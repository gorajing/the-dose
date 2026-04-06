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
