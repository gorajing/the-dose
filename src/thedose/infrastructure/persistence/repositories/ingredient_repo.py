"""SQLAlchemy implementation of IngredientRepository."""

from __future__ import annotations

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from thedose.application.ports.repositories import IngredientRepository
from thedose.domain.ingredients.entities import Ingredient
from thedose.domain.ingredients.value_objects import CASNumber, INCIName
from thedose.infrastructure.persistence.mappers import ingredient_mapper
from thedose.infrastructure.persistence.models.ingredient import IngredientModel


class SQLAlchemyIngredientRepository(IngredientRepository):
    """Persists Ingredient aggregates via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def _base_query(self):
        """Query with eager loading of all sub-entity collections."""
        return (
            self._session.query(IngredientModel)
            .options(
                joinedload(IngredientModel.regulatory_entries),
                joinedload(IngredientModel.safety_thresholds),
                joinedload(IngredientModel.byproducts),
            )
        )

    def get_by_id(self, ingredient_id: str) -> Ingredient | None:
        model = (
            self._base_query()
            .filter(IngredientModel.id == ingredient_id)
            .first()
        )
        if model is None:
            return None
        return ingredient_mapper.to_domain(model)

    def find_by_cas(self, cas: CASNumber) -> Ingredient | None:
        model = (
            self._base_query()
            .filter(IngredientModel.cas_number == str(cas))
            .first()
        )
        if model is None:
            return None
        return ingredient_mapper.to_domain(model)

    def find_by_inci_name(self, name: INCIName) -> Ingredient | None:
        # INCIName normalizes to uppercase, and inci_name is stored uppercase,
        # so a direct equality check is effectively case-insensitive.
        model = (
            self._base_query()
            .filter(IngredientModel.inci_name == str(name))
            .first()
        )
        if model is None:
            return None
        return ingredient_mapper.to_domain(model)

    def save(self, ingredient: Ingredient) -> None:
        model = ingredient_mapper.to_model(ingredient)
        self._session.merge(model)

    def list_stubs_for_product(self, product_id: str) -> list[Ingredient]:
        from thedose.infrastructure.persistence.models.product import (
            ProductIngredientModel,
        )

        models = (
            self._base_query()
            .join(
                ProductIngredientModel,
                ProductIngredientModel.ingredient_id == IngredientModel.id,
            )
            .filter(ProductIngredientModel.product_id == product_id)
            .filter(
                or_(
                    func.json_array_length(IngredientModel.coverage_scope) == 0,
                    IngredientModel.coverage_scope.is_(None),
                )
            )
            .all()
        )
        return [ingredient_mapper.to_domain(m) for m in models]
