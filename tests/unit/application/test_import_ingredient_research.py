"""Tests for ImportIngredientResearchUseCase."""

from __future__ import annotations

from datetime import UTC, date, datetime
from unittest.mock import MagicMock

import pytest

from thedose.application.import_ingredient_research import (
    ByproductDTO,
    ClaudeRunDTO,
    EvidenceDTO,
    IdentityConflictError,
    ImportIngredientResearchUseCase,
    IngredientIdentityDTO,
    IngredientResearchPacketDTO,
    RegulatoryEntryDTO,
    ResearchMetadataDTO,
    SafetyThresholdDTO,
    SourceDTO,
)
from thedose.domain.ingredients.entities import (
    EvidenceQuality,
    Ingredient,
    RegulatoryStatus,
)
from thedose.domain.ingredients.value_objects import (
    CASNumber,
    INCIName,
    IngredientClass,
    Jurisdiction,
    ResearchScope,
)
from thedose.domain.sources.entities import AuthorityLevel, SourceType


def _make_packet(
    inci_name: str = "GLYCERIN",
    cas_number: str | None = "56-81-5",
    coverage_scope: list[ResearchScope] | None = None,
) -> IngredientResearchPacketDTO:
    return IngredientResearchPacketDTO(
        schema_version="1.0",
        ingredient=IngredientIdentityDTO(
            inci_name=inci_name,
            cas_number=cas_number,
            common_names=["Glycerin", "Glycerol"],
            chemical_formula="C3H8O3",
            ingredient_class=IngredientClass.humectant,
        ),
        coverage_scope=(
            coverage_scope
            if coverage_scope is not None
            else [ResearchScope.cosing, ResearchScope.cir]
        ),
        research_metadata=ResearchMetadataDTO(
            last_researched_at=datetime(2026, 4, 8, 14, 32, tzinfo=UTC),
            claude_run=ClaudeRunDTO(
                model="claude-opus-4-6",
                session_id=None,
                prompt_version="research-ingredient/1.0",
            ),
        ),
        sources=[
            SourceDTO(
                id="src-1",
                source_type=SourceType.cosing_entry,
                title="CosIng entry: GLYCERIN",
                url="https://ec.europa.eu/growth/tools-databases/cosing/details/34669",
                publication_date=date(2024, 1, 15),
                retrieved_at=datetime(2026, 4, 8, 14, 32, tzinfo=UTC),
                authority_level=AuthorityLevel.regulatory,
                retrieval_method="web_search",
            ),
        ],
        regulatory_entries=[
            RegulatoryEntryDTO(
                jurisdiction=Jurisdiction.cosing,
                status=RegulatoryStatus.approved,
                max_concentration=None,
                conditions=None,
                assessment_date=None,
                source_id="src-1",
            ),
        ],
        safety_thresholds=[],
        byproducts=[],
        evidence=EvidenceDTO(
            pubmed_pmids=[],
            evidence_summary="Well studied.",
            evidence_quality=EvidenceQuality.extensive,
            known_concerns=[],
            known_benefits=["hydration"],
        ),
    )


def _build_use_case():
    ingredient_repo = MagicMock()
    source_repo = MagicMock()
    ingredient_repo.find_by_cas.return_value = None
    ingredient_repo.find_by_inci_name.return_value = None
    return ImportIngredientResearchUseCase(
        ingredient_repo=ingredient_repo,
        source_repo=source_repo,
    ), ingredient_repo, source_repo


class TestNewIngredient:
    def test_creates_new_ingredient_when_not_in_repo(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()

        report = uc.execute(_make_packet())

        assert report.was_new is True
        assert report.replaced is False
        assert report.previous_coverage_scope is None
        ing_repo.save.assert_called_once()

    def test_new_ingredient_has_packet_data(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()

        uc.execute(_make_packet())

        saved = ing_repo.save.call_args[0][0]
        assert isinstance(saved, Ingredient)
        assert saved.cas_number == CASNumber("56-81-5")
        assert str(saved.inci_name) == "GLYCERIN"
        assert saved.coverage_scope == [ResearchScope.cosing, ResearchScope.cir]
        assert saved.imported_at is not None
        assert len(saved.regulatory_entries) == 1
        assert saved.regulatory_entries[0].jurisdiction == Jurisdiction.cosing


class TestIdentityResolution:
    def test_cas_match_reuses_existing_ingredient(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()
        existing = Ingredient(
            id="ing-existing",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        ing_repo.find_by_cas.return_value = existing
        ing_repo.find_by_inci_name.return_value = existing

        report = uc.execute(_make_packet())

        assert report.was_new is False
        assert report.replaced is True
        assert report.ingredient_id == "ing-existing"

    def test_inci_fallback_when_no_cas_in_packet(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()
        existing = Ingredient(
            id="ing-by-inci",
            cas_number=None,
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        ing_repo.find_by_inci_name.return_value = existing

        report = uc.execute(_make_packet(cas_number=None))

        assert report.was_new is False
        assert report.ingredient_id == "ing-by-inci"
        ing_repo.find_by_cas.assert_not_called()

    def test_dual_match_conflict_raises(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()
        cas_match = Ingredient(
            id="ing-by-cas",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("DIFFERENT"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        inci_match = Ingredient(
            id="ing-by-inci",
            cas_number=None,
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=None,
            imported_at=None,
            coverage_scope=[],
        )
        ing_repo.find_by_cas.return_value = cas_match
        ing_repo.find_by_inci_name.return_value = inci_match

        with pytest.raises(IdentityConflictError, match="different ingredient"):
            uc.execute(_make_packet())

        # Neither ingredient should have been saved.
        ing_repo.save.assert_not_called()


class TestReplaceSemantics:
    def test_preserves_existing_id_and_updates_identity_fields(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()
        existing = Ingredient(
            id="ing-xyz",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("OLD NAME"),
            common_names=["old"],
            chemical_formula="old",
            ingredient_class=None,
            last_researched_at=datetime(2025, 1, 1, tzinfo=UTC),
            imported_at=datetime(2025, 1, 1, tzinfo=UTC),
            coverage_scope=[ResearchScope.cosing],
        )
        ing_repo.find_by_cas.return_value = existing

        uc.execute(_make_packet(inci_name="GLYCERIN"))

        saved = ing_repo.save.call_args[0][0]
        assert saved.id == "ing-xyz"  # id preserved
        assert str(saved.inci_name) == "GLYCERIN"  # identity updated
        assert saved.common_names == ["Glycerin", "Glycerol"]
        assert saved.chemical_formula == "C3H8O3"
        assert saved.coverage_scope == [ResearchScope.cosing, ResearchScope.cir]

    def test_replace_report_includes_previous_state(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()
        existing = Ingredient(
            id="ing-xyz",
            cas_number=CASNumber("56-81-5"),
            inci_name=INCIName("GLYCERIN"),
            common_names=[],
            chemical_formula=None,
            ingredient_class=None,
            last_researched_at=datetime(2025, 1, 1, tzinfo=UTC),
            imported_at=datetime(2025, 1, 1, tzinfo=UTC),
            coverage_scope=[ResearchScope.cosing],
        )
        ing_repo.find_by_cas.return_value = existing

        report = uc.execute(_make_packet())

        assert report.was_new is False
        assert report.replaced is True
        assert report.previous_coverage_scope == [ResearchScope.cosing]
        assert report.new_coverage_scope == [
            ResearchScope.cosing,
            ResearchScope.cir,
        ]
        assert report.previous_last_researched_at == datetime(
            2025, 1, 1, tzinfo=UTC
        )


class TestSourceWriting:
    def test_every_source_in_packet_is_written(self) -> None:
        uc, ing_repo, src_repo = _build_use_case()

        uc.execute(_make_packet())

        assert src_repo.save.call_count == 1  # one source in the fixture packet

    def test_source_id_references_are_remapped_to_fresh_uuids(self) -> None:
        """Packet-local 'src-1' should be replaced with a fresh UUID in the
        persisted regulatory_entry, so two imports citing the same packet-local
        ID don't collide in the DB."""
        uc, ing_repo, src_repo = _build_use_case()

        uc.execute(_make_packet())

        saved = ing_repo.save.call_args[0][0]
        saved_source = src_repo.save.call_args[0][0]
        # regulatory_entry's source_id should match the fresh UUID, not 'src-1'
        assert saved.regulatory_entries[0].source_id == saved_source.id
        assert saved.regulatory_entries[0].source_id != "src-1"
