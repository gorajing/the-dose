"""SQLAlchemy implementation of ProductRepository."""

from __future__ import annotations

from sqlalchemy.orm import Session, joinedload

from thedose.application.ports.repositories import ProductRepository
from thedose.domain.products.entities import Product
from thedose.domain.products.value_objects import ProductComparisonKey, ProductType
from thedose.infrastructure.persistence.mappers import product_mapper
from thedose.infrastructure.persistence.models.product import ProductModel


class SQLAlchemyProductRepository(ProductRepository):
    """Persists Product aggregates via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def _base_query(self):
        """Query with eager loading of ingredients."""
        return (
            self._session.query(ProductModel)
            .options(joinedload(ProductModel.ingredients))
        )

    def get_by_id(self, product_id: str) -> Product | None:
        model = (
            self._base_query()
            .filter(ProductModel.id == product_id)
            .first()
        )
        if model is None:
            return None
        return product_mapper.to_domain(model)

    def save(self, product: Product) -> None:
        model = product_mapper.to_model(product)
        self._session.merge(model)
        self._session.commit()

    def list_by_category(
        self,
        category: str,
        subcategory: str | None = None,
        product_type: ProductType | None = None,
    ) -> list[Product]:
        query = self._base_query().filter(ProductModel.category == category)
        if subcategory is not None:
            query = query.filter(ProductModel.subcategory == subcategory)
        if product_type is not None:
            query = query.filter(
                ProductModel.product_type == product_type.value
            )
        models = query.all()
        return [product_mapper.to_domain(m) for m in models]

    def list_comparable(
        self, comparison_key: ProductComparisonKey
    ) -> list[Product]:
        query = self._base_query().filter(
            ProductModel.category == comparison_key.category,
            ProductModel.product_type == comparison_key.product_type.value,
        )
        if comparison_key.subcategory is not None:
            query = query.filter(
                ProductModel.subcategory == comparison_key.subcategory
            )
        models = query.all()
        return [product_mapper.to_domain(m) for m in models]

    def count_by_category(self, category: str) -> int:
        return (
            self._session.query(ProductModel)
            .filter(ProductModel.category == category)
            .count()
        )
