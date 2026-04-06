"""Product domain entity and sub-entities.

Pure Python -- ZERO framework imports (no SQLAlchemy, no Pydantic).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductComparisonKey,
    ProductFormat,
    ProductType,
)


# --------------------------------------------------------------------------- #
# BrandClaim (sub-entity)
# --------------------------------------------------------------------------- #
@dataclass
class BrandClaim:
    """A marketing claim made by the brand about a product."""

    claim: str
    verified: bool | None
    discrepancy_note: str | None


# --------------------------------------------------------------------------- #
# ProductIngredient (sub-entity)
# --------------------------------------------------------------------------- #
@dataclass
class ProductIngredient:
    """An ingredient's presence in a product with concentration data."""

    product_id: str
    ingredient_id: str
    inci_position: int
    concentration: ConcentrationRange
    concentration_method: ConcentrationMethod
    exceeds_threshold: bool
    threshold_applied: str | None


# --------------------------------------------------------------------------- #
# Product
# --------------------------------------------------------------------------- #
@dataclass
class Product:
    """A cosmetic / personal-care product."""

    id: str
    brand_id: str | None
    product_name: str
    upc_barcode: str | None
    category: str
    subcategory: str | None
    product_type: ProductType
    format: ProductFormat | None
    price: float | None
    size: str | None
    price_per_oz: float | None
    purchase_urls: list[dict] = field(default_factory=list)
    ingredients: list[ProductIngredient] = field(default_factory=list)
    inci_source_url: str | None = None
    inci_verified_date: date | None = None
    formulation_version: int = 1
    brand_claims: list[BrandClaim] = field(default_factory=list)

    @property
    def comparison_key(self) -> ProductComparisonKey:
        """Key used for 'safer alternatives' queries."""
        return ProductComparisonKey(
            category=self.category,
            subcategory=self.subcategory,
            product_type=self.product_type,
        )
