"""End-to-end integration tests for the packet-based pipeline.

Uses a real in-memory SQLite with the Alembic schema applied via
Base.metadata.create_all (faster than running migrations per test).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from thedose.application.assess_product import (
    AssessProductUseCase,
    NotReadyError,
)
from thedose.application.import_ingredient_research import (
    ImportIngredientResearchUseCase,
)
from thedose.infrastructure.persistence.models import Base
from thedose.infrastructure.persistence.repositories.assessment_repo import (
    SQLAlchemyAssessmentRepository,
)
from thedose.infrastructure.persistence.repositories.ingredient_repo import (
    SQLAlchemyIngredientRepository,
)
from thedose.infrastructure.persistence.repositories.product_repo import (
    SQLAlchemyProductRepository,
)
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
)
from thedose.infrastructure.validation.ingredient_research_packet import (
    IngredientResearchPacketModel,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests/fixtures/packets"


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def _load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def _import(session: Session, fixture_name: str) -> None:
    packet = IngredientResearchPacketModel.model_validate(
        _load_fixture(fixture_name)
    )
    use_case = ImportIngredientResearchUseCase(
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        source_repo=SQLAlchemySourceRepository(session),
    )
    use_case.execute(packet.to_dto())
    session.commit()


def _make_inci_name(name: str):
    from thedose.domain.ingredients.value_objects import INCIName
    return INCIName(name)


class TestFullFlow:
    def test_import_creates_ingredient_with_full_payload(
        self, session: Session
    ) -> None:
        _import(session, "glycerin_research.json")

        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(_make_inci_name("GLYCERIN"))

        assert ingredient is not None
        assert str(ingredient.inci_name) == "GLYCERIN"
        assert ingredient.coverage_scope != []
        assert len(ingredient.regulatory_entries) == 2
        assert ingredient.last_researched_at is not None
        assert ingredient.imported_at is not None


class TestReplaceCycle:
    def test_reimport_replaces_research_payload(self, session: Session) -> None:
        """Import glycerin twice with different content, verify REPLACE."""
        _import(session, "glycerin_research.json")

        ing_repo = SQLAlchemyIngredientRepository(session)
        first = ing_repo.find_by_inci_name(_make_inci_name("GLYCERIN"))
        assert first is not None
        original_id = first.id

        # Import again with partial coverage -- will reset payload to cosing only
        # and keep the id. The partial fixture has a different CAS (niacinamide's
        # 98-92-0), so we override both cas_number and inci_name to match the
        # first import exactly -- simulating "same ingredient, less research".
        packet_dict = _load_fixture("partial_coverage_research.json")
        packet_dict["ingredient"]["inci_name"] = "GLYCERIN"
        packet_dict["ingredient"]["cas_number"] = "56-81-5"
        packet = IngredientResearchPacketModel.model_validate(packet_dict)

        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
        )
        report = use_case.execute(packet.to_dto())
        session.commit()

        assert report.was_new is False
        assert report.replaced is True
        assert report.ingredient_id == original_id

        reloaded = ing_repo.get_by_id(original_id)
        assert reloaded is not None
        assert len(reloaded.coverage_scope) == 1  # only cosing now
        assert len(reloaded.regulatory_entries) == 1  # replaced, not appended


class TestBlockedAssessment:
    def test_execute_raises_not_ready_for_stub_ingredients(
        self, session: Session
    ) -> None:
        """A product with no imported research for its ingredients blocks assess."""
        from thedose.domain.ingredients.entities import Ingredient
        from thedose.domain.ingredients.value_objects import (
            CASNumber,
            INCIName,
        )
        from thedose.domain.products.entities import Product, ProductIngredient
        from thedose.domain.products.value_objects import (
            ConcentrationMethod,
            ConcentrationRange,
            ProductFormat,
            ProductType,
        )

        ing_repo = SQLAlchemyIngredientRepository(session)
        prod_repo = SQLAlchemyProductRepository(session)

        stub = Ingredient(
            id="ing-stub",
            cas_number=CASNumber("7732-18-5"),
            inci_name=INCIName("TEST STUB"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        ing_repo.save(stub)

        product = Product(
            id="prod-blocked",
            brand_id=None,
            product_name="Blocked Product",
            upc_barcode=None,
            category="test",
            subcategory=None,
            product_type=ProductType.leave_on,
            format=ProductFormat.cream,
            price=None,
            size=None,
            price_per_oz=None,
            purchase_urls=[],
            ingredients=[
                ProductIngredient(
                    product_id="prod-blocked",
                    ingredient_id="ing-stub",
                    inci_position=1,
                    concentration=ConcentrationRange(min_pct=50.0, max_pct=80.0),
                    concentration_method=ConcentrationMethod.inci_position,
                    exceeds_threshold=False,
                    threshold_applied=None,
                ),
            ],
            inci_source_url=None,
            inci_verified_date=None,
            formulation_version=1,
            brand_claims=[],
        )
        prod_repo.save(product)
        session.commit()

        assess_uc = AssessProductUseCase(
            product_repo=prod_repo,
            ingredient_repo=ing_repo,
            assessment_repo=SQLAlchemyAssessmentRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
        )

        with pytest.raises(NotReadyError) as excinfo:
            assess_uc.execute("prod-blocked")

        assert excinfo.value.product_id == "prod-blocked"
        assert any(
            "no_research_imported" in br.reason
            for br in excinfo.value.report.blocking_reasons
        )
