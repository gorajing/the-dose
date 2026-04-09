"""Integration tests for SQLAlchemyIngredientRepository and SQLAlchemyProductRepository.

Uses a real in-memory SQLite database to verify persistence round-trips.
"""

from __future__ import annotations

from datetime import date, datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.domain.ingredients.entities import (
    EvidenceQuality,
    Ingredient,
    RegulatoryEntry,
    RegulatoryStatus,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.products.entities import Product, ProductIngredient
from thedose.domain.products.value_objects import (
    ConcentrationMethod,
    ConcentrationRange,
    ProductType,
)
from thedose.domain.sources.entities import AuthorityLevel, Source, SourceType
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.models.source import SourceModel
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.product_repo import (
    SQLAlchemyProductRepository,
)


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture()
def session():
    """Provide a SQLAlchemy session backed by an in-memory SQLite database."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


@pytest.fixture()
def _seed_source(session: Session) -> str:
    """Insert a source row required by regulatory_entries FK and return its id."""
    source_id = "src-001"
    model = SourceModel(
        id=source_id,
        source_type="cosing_entry",
        title="CosIng DB",
        url="https://ec.europa.eu/growth/tools-databases/cosing/",
        publication_date=None,
        last_verified_date=None,
        authority_level="regulatory",
        retrieval_method="api",
        date_retrieved=datetime.now(timezone.utc),
    )
    session.add(model)
    session.commit()
    return source_id


# --------------------------------------------------------------------------- #
# Ingredient repo tests
# --------------------------------------------------------------------------- #
class TestIngredientRepository:
    """Tests for SQLAlchemyIngredientRepository."""

    def test_save_and_get_by_id(self, session: Session, _seed_source: str) -> None:
        repo = SQLAlchemyIngredientRepository(session)

        ingredient = Ingredient(
            id="ing-001",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("GLYCERIN"),
            common_names=["glycerol"],
            chemical_formula="C3H8O3",
            ingredient_class=None,
            last_researched_at=datetime.now(timezone.utc),
            imported_at=datetime.now(timezone.utc),
            coverage_scope=[ResearchScope.cosing, ResearchScope.cir],
            regulatory_entries=[
                RegulatoryEntry(
                    ingredient_id="ing-001",
                    jurisdiction=Jurisdiction.cosing,
                    status=RegulatoryStatus.approved,
                    max_concentration=None,
                    conditions=None,
                    assessment_date=date(2023, 1, 15),
                    source_id=_seed_source,
                ),
            ],
        )

        repo.save(ingredient)
        result = repo.get_by_id("ing-001")

        assert result is not None
        assert result.id == "ing-001"
        assert result.cas_number == CASNumber("56-81-5")
        assert result.inci_name == INCIName("GLYCERIN")
        assert result.common_names == ["glycerol"]
        assert result.chemical_formula == "C3H8O3"
        assert len(result.regulatory_entries) == 1
        assert result.regulatory_entries[0].jurisdiction == Jurisdiction.cosing
        assert result.regulatory_entries[0].status == RegulatoryStatus.approved

    def test_find_by_cas(self, session: Session, _seed_source: str) -> None:
        repo = SQLAlchemyIngredientRepository(session)

        ingredient = Ingredient(
            id="ing-002",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        repo.save(ingredient)

        result = repo.find_by_cas(CASNumber("56-81-5"))
        assert result is not None
        assert result.id == "ing-002"

    def test_find_by_inci_name_case_insensitive(
        self, session: Session, _seed_source: str
    ) -> None:
        repo = SQLAlchemyIngredientRepository(session)

        ingredient = Ingredient(
            id="ing-003",
            cas_number=None,
            inci_name=INCIName("AQUA"),
            common_names=["water"],
            chemical_formula="H2O",
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        repo.save(ingredient)

        # Search with lowercase — INCIName normalizes to uppercase
        result = repo.find_by_inci_name(INCIName("aqua"))
        assert result is not None
        assert result.id == "ing-003"
        assert result.inci_name == INCIName("AQUA")

    def test_returns_none_for_missing(self, session: Session) -> None:
        repo = SQLAlchemyIngredientRepository(session)

        assert repo.get_by_id("nonexistent") is None
        assert repo.find_by_cas(CASNumber("56-81-5")) is None
        assert repo.find_by_inci_name(INCIName("NOTHING")) is None


# --------------------------------------------------------------------------- #
# Product repo tests
# --------------------------------------------------------------------------- #
class TestProductRepository:
    """Basic tests for SQLAlchemyProductRepository."""

    def test_save_and_get_by_id_with_ingredients(
        self, session: Session, _seed_source: str
    ) -> None:
        # First save an ingredient so the FK is satisfied
        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = Ingredient(
            id="ing-010",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        ing_repo.save(ingredient)

        prod_repo = SQLAlchemyProductRepository(session)
        product = Product(
            id="prod-001",
            brand_id=None,
            product_name="Test Moisturizer",
            upc_barcode=None,
            category="skincare",
            subcategory="moisturizer",
            product_type=ProductType.leave_on,
            format=None,
            price=19.99,
            size="2 oz",
            price_per_oz=9.995,
            ingredients=[
                ProductIngredient(
                    product_id="prod-001",
                    ingredient_id="ing-010",
                    inci_position=1,
                    concentration=ConcentrationRange(min_pct=5.0, max_pct=10.0),
                    concentration_method=ConcentrationMethod.inci_position,
                    exceeds_threshold=False,
                    threshold_applied=None,
                ),
            ],
        )

        prod_repo.save(product)
        result = prod_repo.get_by_id("prod-001")

        assert result is not None
        assert result.id == "prod-001"
        assert result.product_name == "Test Moisturizer"
        assert result.product_type == ProductType.leave_on
        assert len(result.ingredients) == 1
        pi = result.ingredients[0]
        assert pi.ingredient_id == "ing-010"
        assert pi.concentration.min_pct == 5.0
        assert pi.concentration.max_pct == 10.0
        assert pi.concentration_method == ConcentrationMethod.inci_position
