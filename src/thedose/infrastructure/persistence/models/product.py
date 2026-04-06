"""ORM models for the Product entity and its sub-entities.

Models:
- ProductModel
- ProductIngredientModel
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from thedose.infrastructure.persistence.models.base import (
    Base,
    TimestampMixin,
    VersionMixin,
)


class ProductModel(Base, TimestampMixin, VersionMixin):
    """Persistence model for products."""

    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    brand_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("brands.id"), nullable=True
    )
    product_name: Mapped[str] = mapped_column(String(500), nullable=False)
    upc_barcode: Mapped[str | None] = mapped_column(String(50), nullable=True)
    category: Mapped[str] = mapped_column(String(200), nullable=False)
    subcategory: Mapped[str | None] = mapped_column(String(200), nullable=True)
    product_type: Mapped[str] = mapped_column(String(30), nullable=False)
    format: Mapped[str | None] = mapped_column(String(30), nullable=True)
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    size: Mapped[str | None] = mapped_column(String(100), nullable=True)
    price_per_oz: Mapped[float | None] = mapped_column(Float, nullable=True)
    purchase_urls: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    inci_source_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    inci_verified_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    formulation_version: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False
    )
    brand_claims: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    # Relationships
    ingredients: Mapped[list[ProductIngredientModel]] = relationship(
        "ProductIngredientModel",
        back_populates="product",
        cascade="all, delete-orphan",
    )


class ProductIngredientModel(Base):
    """Persistence model for the product-ingredient association."""

    __tablename__ = "product_ingredients"

    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    ingredient_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("ingredients.id"),
        primary_key=True,
    )
    inci_position: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_concentration_min: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_concentration_max: Mapped[float] = mapped_column(Float, nullable=False)
    concentration_estimation_method: Mapped[str] = mapped_column(
        String(30), nullable=False
    )
    exceeds_threshold: Mapped[bool] = mapped_column(Boolean, nullable=False)
    threshold_applied: Mapped[str | None] = mapped_column(String(500), nullable=True)

    product: Mapped[ProductModel] = relationship(
        "ProductModel", back_populates="ingredients"
    )
