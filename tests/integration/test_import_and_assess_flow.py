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
from thedose.infrastructure.persistence.repositories.research_snapshot_repo import (
    SQLAlchemyResearchSnapshotRepository,
)
from thedose.infrastructure.persistence.repositories.source_repo import (
    SQLAlchemySourceRepository,
)
from thedose.infrastructure.validation.ingredient_research_packet import (
    validate_packet,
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
    validated = validate_packet(_load_fixture(fixture_name))
    use_case = ImportIngredientResearchUseCase(
        ingredient_repo=SQLAlchemyIngredientRepository(session),
        source_repo=SQLAlchemySourceRepository(session),
        research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
    )
    use_case.execute(validated)
    session.commit()


def _make_inci_name(name: str):
    from thedose.domain.ingredients.value_objects import INCIName
    return INCIName(name)


class TestFullFlow:
    def test_import_creates_ingredient_with_full_payload(
        self, session: Session
    ) -> None:
        """Green-path v2 import populates accepted truth via admissibility."""
        _import(session, "glycerin_research_v2.json")

        ing_repo = SQLAlchemyIngredientRepository(session)
        ingredient = ing_repo.find_by_inci_name(_make_inci_name("GLYCERIN"))

        assert ingredient is not None
        assert str(ingredient.inci_name) == "GLYCERIN"
        assert ingredient.coverage_scope != []
        # Both regulatory entries in the v2 fixture use
        # directly_stated + ingredient_specific, so both survive
        # admissibility and land in accepted truth.
        assert len(ingredient.regulatory_entries) == 2
        assert ingredient.last_researched_at is not None
        assert ingredient.imported_at is not None


class TestReplaceCycle:
    def test_reimport_replaces_research_payload(self, session: Session) -> None:
        """Import glycerin twice with different v2 content, verify REPLACE.

        Under the snapshot-first model, "replace" means: new active
        snapshot supersedes the prior one, and accepted truth is
        projected from the new snapshot only (prior accepted claims
        are deleted via cascade).
        """
        _import(session, "glycerin_research_v2.json")

        ing_repo = SQLAlchemyIngredientRepository(session)
        first = ing_repo.find_by_inci_name(_make_inci_name("GLYCERIN"))
        assert first is not None
        original_id = first.id

        # Import again with a partial-coverage v2 packet, overriding
        # identity fields to match the existing glycerin row so the
        # second import resolves to the same ingredient ("same
        # ingredient, less research"). This exercises the supersede
        # lifecycle plus cascade replace of accepted truth.
        packet_dict = _load_fixture("partial_coverage_research_v2.json")
        packet_dict["ingredient"]["inci_name"] = "GLYCERIN"
        packet_dict["ingredient"]["cas_number"] = "56-81-5"
        validated = validate_packet(packet_dict)

        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
            research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        )
        report = use_case.execute(validated)
        session.commit()

        assert report.was_new is False
        assert report.replaced is True
        assert report.ingredient_id == original_id
        assert report.snapshot_status == "active"
        assert report.no_op is False

        reloaded = ing_repo.get_by_id(original_id)
        assert reloaded is not None
        assert len(reloaded.coverage_scope) == 1  # only cosing now
        assert len(reloaded.regulatory_entries) == 1  # replaced, not appended


class TestCASCollisionGuard:
    """Regression tests for the CAS-collision bug discovered 2026-04-25.

    Two distinct INCIs sharing a CAS number used to silently merge into a
    single ingredient record (the second import would overwrite the first
    record's INCI). Two real cases:

      - Glycyrrhiza Glabra and Glycyrrhiza Inflata share genus-level CAS
        84775-66-6 (different species, different active constituents)
      - Ceramide 3 and Ceramide NP share CAS 178436-06-1 (true synonyms)

    The fix raises IdentityConflictError in both cases and requires the
    orchestrator to resolve explicitly: either remove the shared CAS from
    one packet (genus case) or add the new INCI as a synonym in the
    existing record's common_names (true synonym case).
    """

    def test_shared_cas_with_different_inci_raises_error(
        self, session: Session
    ) -> None:
        """Importing a second packet with same CAS but different INCI raises."""
        from thedose.application.import_ingredient_research import (
            IdentityConflictError,
        )

        # First import: GLYCYRRHIZA GLABRA with CAS 84775-66-6
        first_packet = _load_fixture("glycerin_research_v2.json")
        first_packet["ingredient"]["inci_name"] = "GLYCYRRHIZA GLABRA"
        first_packet["ingredient"]["cas_number"] = "84775-66-6"
        first_packet["ingredient"]["common_names"] = ["Glycyrrhiza Glabra"]
        validated_first = validate_packet(first_packet)
        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
            research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        )
        use_case.execute(validated_first)
        session.commit()

        # Second import: GLYCYRRHIZA INFLATA with same CAS — must raise.
        second_packet = _load_fixture("glycerin_research_v2.json")
        second_packet["ingredient"]["inci_name"] = "GLYCYRRHIZA INFLATA"
        second_packet["ingredient"]["cas_number"] = "84775-66-6"
        second_packet["ingredient"]["common_names"] = ["Glycyrrhiza Inflata"]
        validated_second = validate_packet(second_packet)
        with pytest.raises(IdentityConflictError) as excinfo:
            use_case.execute(validated_second)

        assert "84775-66-6" in str(excinfo.value)
        assert "GLYCYRRHIZA GLABRA" in str(excinfo.value)
        assert "GLYCYRRHIZA INFLATA" in str(excinfo.value)
        assert "common_names" in str(excinfo.value)

    def test_synonym_guard_skips_blank_common_names(
        self, session: Session
    ) -> None:
        """Codex P2 (PR #6 follow-up): blank/whitespace common_names entries
        must not crash the synonym guard with ValueError.

        INCIName.__post_init__ rejects empty/whitespace-only strings. Legacy
        or packet-provided common_names entries can include blanks (they're
        not item-validated before persistence). The guard must skip them
        rather than let ValueError abort the controlled IdentityConflictError
        path.
        """
        from thedose.application.import_ingredient_research import (
            IdentityConflictError,
        )

        # First import: CERAMIDE NP with a blank-string common_names entry
        # AND the legitimate "Ceramide 3" synonym.
        first_packet = _load_fixture("glycerin_research_v2.json")
        first_packet["ingredient"]["inci_name"] = "CERAMIDE NP"
        first_packet["ingredient"]["cas_number"] = "178436-06-1"
        first_packet["ingredient"]["common_names"] = [
            "Ceramide NP",
            "   ",  # whitespace-only — would crash naive INCIName(n)
            "Ceramide 3",
        ]
        validated_first = validate_packet(first_packet)
        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
            research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        )
        use_case.execute(validated_first)
        session.commit()

        # Second import: CERAMIDE 3 (recognized synonym). Guard must
        # iterate common_names without crashing on the blank entry, find
        # "Ceramide 3" as a valid synonym, and resolve cleanly.
        second_packet = _load_fixture("glycerin_research_v2.json")
        second_packet["ingredient"]["inci_name"] = "CERAMIDE 3"
        second_packet["ingredient"]["cas_number"] = "178436-06-1"
        second_packet["ingredient"]["common_names"] = ["Ceramide 3"]
        validated_second = validate_packet(second_packet)
        report = use_case.execute(validated_second)
        session.commit()
        assert report.was_new is False  # resolved via synonym path

        # Third import: a genuinely new INCI with the same CAS. Guard must
        # again iterate without crashing on the blank entry, NOT find the
        # new INCI in synonyms, and raise IdentityConflictError as designed.
        third_packet = _load_fixture("glycerin_research_v2.json")
        third_packet["ingredient"]["inci_name"] = "CERAMIDE FAKE-3"
        third_packet["ingredient"]["cas_number"] = "178436-06-1"
        third_packet["ingredient"]["common_names"] = ["Ceramide Fake-3"]
        validated_third = validate_packet(third_packet)
        with pytest.raises(IdentityConflictError):
            use_case.execute(validated_third)

    def test_synonym_guard_is_order_independent(
        self, session: Session
    ) -> None:
        """Codex P1 (PR #6 2nd follow-up): identity resolution must not be
        order-dependent. The prior implementation only consulted the
        existing record's common_names, but import REPLACEs common_names
        rather than UNIONing them — so the synonym list could be lost
        across re-imports, causing false IdentityConflictError on the same
        ingredient.

        Reproduction:
          1. Import packet A with common_names=[A, B] — succeeds, record
             stored with both synonyms.
          2. Import packet B with common_names=[B] — synonym guard sees
             B in existing_synonyms, resolves cleanly. Save overwrites
             common_names to [B], DROPPING A from the record.
          3. Re-import packet A with common_names=[A] — A is no longer
             in the existing record's common_names. Without the fix this
             would raise IdentityConflictError, blocking a valid re-import
             of the original synonym pair.

        Fix: synonym recognition is bidirectional. EITHER side can declare
        the synonym relationship via its common_names. The guard checks
        both directions before raising.
        """
        from thedose.application.import_ingredient_research import (
            IdentityConflictError,
        )

        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
            research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        )

        # Step 1: import CERAMIDE NP with both synonyms in common_names.
        first = _load_fixture("glycerin_research_v2.json")
        first["ingredient"]["inci_name"] = "CERAMIDE NP"
        first["ingredient"]["cas_number"] = "178436-06-1"
        first["ingredient"]["common_names"] = ["Ceramide NP", "Ceramide 3"]
        use_case.execute(validate_packet(first))
        session.commit()

        # Step 2: import CERAMIDE 3 with common_names=[Ceramide 3] only.
        # This should resolve cleanly via synonym path, AND should NOT cause
        # the bidirectional check to fail later by dropping NP from the record.
        second = _load_fixture("glycerin_research_v2.json")
        second["ingredient"]["inci_name"] = "CERAMIDE 3"
        second["ingredient"]["cas_number"] = "178436-06-1"
        second["ingredient"]["common_names"] = ["Ceramide 3"]
        report2 = use_case.execute(validate_packet(second))
        session.commit()
        assert report2.was_new is False

        # Step 3: re-import CERAMIDE NP. Without the bidirectional fix, this
        # would raise IdentityConflictError because the record's common_names
        # was just overwritten to ["Ceramide 3"] (NP no longer listed). With
        # the fix, the new packet's common_names=["Ceramide NP", "Ceramide 3"]
        # contains the existing INCI ("Ceramide 3") — so cross-recognition
        # allows the resolve.
        third = _load_fixture("glycerin_research_v2.json")
        third["ingredient"]["inci_name"] = "CERAMIDE NP"
        third["ingredient"]["cas_number"] = "178436-06-1"
        third["ingredient"]["common_names"] = ["Ceramide NP", "Ceramide 3"]
        report3 = use_case.execute(validate_packet(third))
        session.commit()
        assert report3.was_new is False

        # And finally: a genuinely-new INCI with same CAS but no synonym
        # cross-recognition still raises (the guard isn't disabled).
        fourth = _load_fixture("glycerin_research_v2.json")
        fourth["ingredient"]["inci_name"] = "CERAMIDE FAKE-3"
        fourth["ingredient"]["cas_number"] = "178436-06-1"
        fourth["ingredient"]["common_names"] = ["Ceramide Fake-3"]
        with pytest.raises(IdentityConflictError):
            use_case.execute(validate_packet(fourth))

    def test_synonym_guard_tolerates_whitespace(
        self, session: Session
    ) -> None:
        """Codex P2 (PR #6): synonym comparison must apply INCIName
        normalization so incidental whitespace in packet INCI strings
        doesn't trigger false IdentityConflictError rejections.
        """
        # First import: CERAMIDE NP with Ceramide 3 in common_names
        first_packet = _load_fixture("glycerin_research_v2.json")
        first_packet["ingredient"]["inci_name"] = "CERAMIDE NP"
        first_packet["ingredient"]["cas_number"] = "178436-06-1"
        first_packet["ingredient"]["common_names"] = [
            "Ceramide NP",
            "  Ceramide 3  ",  # synonym stored with surrounding whitespace
        ]
        validated_first = validate_packet(first_packet)
        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
            research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        )
        use_case.execute(validated_first)
        session.commit()

        # Second import: INCI is "Ceramide 3 " (trailing whitespace).
        # Without normalization, the synonym set would contain "  CERAMIDE 3  "
        # and the new INCI would be "CERAMIDE 3 " — strict equality fails
        # and IdentityConflictError fires falsely.
        second_packet = _load_fixture("glycerin_research_v2.json")
        second_packet["ingredient"]["inci_name"] = "Ceramide 3 "
        second_packet["ingredient"]["cas_number"] = "178436-06-1"
        second_packet["ingredient"]["common_names"] = ["Ceramide 3"]
        validated_second = validate_packet(second_packet)
        report = use_case.execute(validated_second)
        session.commit()

        assert report.was_new is False  # resolved to existing record cleanly

    def test_shared_cas_with_inci_in_common_names_succeeds(
        self, session: Session
    ) -> None:
        """When the new INCI is a recognized synonym (in existing common_names),
        the import refreshes the existing record without raising."""

        # First import: CERAMIDE NP with CAS 178436-06-1, listing Ceramide 3
        # as a known synonym in common_names.
        first_packet = _load_fixture("glycerin_research_v2.json")
        first_packet["ingredient"]["inci_name"] = "CERAMIDE NP"
        first_packet["ingredient"]["cas_number"] = "178436-06-1"
        first_packet["ingredient"]["common_names"] = [
            "Ceramide NP",
            "Ceramide 3",
        ]
        validated_first = validate_packet(first_packet)
        use_case = ImportIngredientResearchUseCase(
            ingredient_repo=SQLAlchemyIngredientRepository(session),
            source_repo=SQLAlchemySourceRepository(session),
            research_snapshot_repo=SQLAlchemyResearchSnapshotRepository(session),
        )
        use_case.execute(validated_first)
        session.commit()

        # Second import: CERAMIDE 3 (the synonym) with same CAS — should
        # NOT raise because Ceramide 3 is in the existing record's
        # common_names. The import resolves to the existing record.
        second_packet = _load_fixture("glycerin_research_v2.json")
        second_packet["ingredient"]["inci_name"] = "CERAMIDE 3"
        second_packet["ingredient"]["cas_number"] = "178436-06-1"
        second_packet["ingredient"]["common_names"] = [
            "Ceramide 3",
            "Ceramide NP",
        ]
        validated_second = validate_packet(second_packet)
        report = use_case.execute(validated_second)
        session.commit()

        assert report.was_new is False  # resolved to existing record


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
