"""Tests for the IngredientResearchPacket Pydantic schema.

Covers every integrity rule from
docs/specs/2026-04-09-packet-based-research-pipeline-design.md §6.3.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from thedose.infrastructure.validation.ingredient_research_packet import (
    IngredientResearchPacketModel,
)


def _valid_packet_dict() -> dict:
    return {
        "schema_version": "1.0",
        "ingredient": {
            "inci_name": "GLYCERIN",
            "cas_number": "56-81-5",
            "common_names": ["Glycerin", "Glycerol"],
            "chemical_formula": "C3H8O3",
            "ingredient_class": "humectant",
        },
        "coverage_scope": ["cosing", "cir", "pubmed"],
        "research_metadata": {
            "last_researched_at": "2026-04-08T14:32:00Z",
            "claude_run": {
                "model": "claude-opus-4-6",
                "session_id": None,
                "prompt_version": "research-ingredient/1.0",
            },
        },
        "sources": [
            {
                "id": "src-1",
                "source_type": "cosing_entry",
                "title": "CosIng entry: GLYCERIN",
                "url": "https://ec.europa.eu/growth/tools-databases/cosing/details/34669",
                "publication_date": "2024-01-15",
                "retrieved_at": "2026-04-08T14:32:00Z",
                "authority_level": "regulatory",
                "retrieval_method": "web_search",
            },
            {
                "id": "src-2",
                "source_type": "cir_report",
                "title": "CIR Safety Assessment: Glycerin",
                "url": "https://cir-safety.org/glycerin",
                "publication_date": "2019-05-01",
                "retrieved_at": "2026-04-08T14:32:00Z",
                "authority_level": "peer_reviewed",
                "retrieval_method": "web_search",
            },
        ],
        "regulatory_entries": [
            {
                "jurisdiction": "cosing",
                "status": "approved",
                "max_concentration": None,
                "conditions": None,
                "assessment_date": None,
                "source_id": "src-1",
            },
            {
                "jurisdiction": "cir",
                "status": "approved",
                "max_concentration": None,
                "conditions": "Safe as used",
                "assessment_date": "2019-05-01",
                "source_id": "src-2",
            },
        ],
        "safety_thresholds": [],
        "byproducts": [],
        "evidence": {
            "pubmed_pmids": ["12345678"],
            "evidence_summary": "Extensively studied.",
            "evidence_quality": "extensive",
            "known_concerns": [],
            "known_benefits": ["hydration"],
        },
    }


class TestValidPacket:
    def test_valid_packet_parses(self) -> None:
        IngredientResearchPacketModel.model_validate(_valid_packet_dict())

    def test_to_dto_produces_application_dto(self) -> None:
        from thedose.application.import_ingredient_research import (
            IngredientResearchPacketDTO,
        )

        model = IngredientResearchPacketModel.model_validate(_valid_packet_dict())
        dto = model.to_dto()

        assert isinstance(dto, IngredientResearchPacketDTO)
        assert dto.schema_version == "1.0"
        assert dto.ingredient.inci_name == "GLYCERIN"
        assert len(dto.sources) == 2
        assert len(dto.regulatory_entries) == 2


class TestSchemaVersion:
    def test_rejects_v0_9(self) -> None:
        raw = _valid_packet_dict()
        raw["schema_version"] = "0.9"

        with pytest.raises(ValidationError) as excinfo:
            IngredientResearchPacketModel.model_validate(raw)

        assert "schema_version" in str(excinfo.value)
        assert "1.0" in str(excinfo.value)

    def test_rejects_v2_0(self) -> None:
        raw = _valid_packet_dict()
        raw["schema_version"] = "2.0"

        with pytest.raises(ValidationError):
            IngredientResearchPacketModel.model_validate(raw)

    def test_rejects_missing(self) -> None:
        raw = _valid_packet_dict()
        del raw["schema_version"]

        with pytest.raises(ValidationError):
            IngredientResearchPacketModel.model_validate(raw)


class TestCoverageScope:
    def test_rejects_empty_list(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = []

        with pytest.raises(ValidationError) as excinfo:
            IngredientResearchPacketModel.model_validate(raw)

        assert "coverage_scope" in str(excinfo.value)

    def test_rejects_unknown_scope_value(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "nonexistent"]

        with pytest.raises(ValidationError):
            IngredientResearchPacketModel.model_validate(raw)


class TestSourceIds:
    def test_rejects_duplicate_source_ids(self) -> None:
        raw = _valid_packet_dict()
        raw["sources"][1]["id"] = "src-1"  # collide with src-1

        with pytest.raises(ValidationError, match="source.*id.*unique"):
            IngredientResearchPacketModel.model_validate(raw)

    def test_rejects_dangling_source_reference(self) -> None:
        raw = _valid_packet_dict()
        raw["regulatory_entries"][0]["source_id"] = "src-ghost"

        with pytest.raises(ValidationError, match="source_id.*ghost"):
            IngredientResearchPacketModel.model_validate(raw)


class TestPubmedEvidenceRequirement:
    def test_pubmed_in_scope_requires_evidence(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "cir", "pubmed"]
        raw["evidence"]["pubmed_pmids"] = []
        raw["evidence"]["evidence_summary"] = None

        with pytest.raises(ValidationError, match="pubmed.*evidence"):
            IngredientResearchPacketModel.model_validate(raw)

    def test_pubmed_not_in_scope_allows_empty_evidence(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "cir"]  # no pubmed
        raw["evidence"]["pubmed_pmids"] = []
        raw["evidence"]["evidence_summary"] = None

        # Should not raise
        IngredientResearchPacketModel.model_validate(raw)


class TestJurisdictionRegulatoryEntry:
    def test_cosing_in_scope_requires_cosing_regulatory_entry(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "cir"]
        raw["regulatory_entries"] = [
            e for e in raw["regulatory_entries"] if e["jurisdiction"] != "cosing"
        ]

        with pytest.raises(ValidationError, match="cosing.*regulatory_entry"):
            IngredientResearchPacketModel.model_validate(raw)

    def test_cir_in_scope_requires_cir_regulatory_entry(self) -> None:
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "cir"]
        raw["regulatory_entries"] = [
            e for e in raw["regulatory_entries"] if e["jurisdiction"] != "cir"
        ]

        with pytest.raises(ValidationError, match="cir.*regulatory_entry"):
            IngredientResearchPacketModel.model_validate(raw)

    def test_not_assessed_status_satisfies_the_rule(self) -> None:
        """A 'checked but no listing' entry (status=not_assessed) counts."""
        raw = _valid_packet_dict()
        raw["coverage_scope"] = ["cosing", "cir"]
        raw["regulatory_entries"][0]["status"] = "not_assessed"
        raw["regulatory_entries"][1]["status"] = "not_assessed"

        IngredientResearchPacketModel.model_validate(raw)


class TestCasValidation:
    def test_invalid_cas_checksum_rejected(self) -> None:
        raw = _valid_packet_dict()
        raw["ingredient"]["cas_number"] = "56-81-9"  # bad checksum

        with pytest.raises(ValidationError, match="checksum"):
            IngredientResearchPacketModel.model_validate(raw)

    def test_cas_can_be_null(self) -> None:
        raw = _valid_packet_dict()
        raw["ingredient"]["cas_number"] = None

        IngredientResearchPacketModel.model_validate(raw)


class TestInciNameValidation:
    def test_empty_inci_rejected(self) -> None:
        raw = _valid_packet_dict()
        raw["ingredient"]["inci_name"] = ""

        with pytest.raises(ValidationError):
            IngredientResearchPacketModel.model_validate(raw)

    def test_whitespace_only_inci_rejected(self) -> None:
        raw = _valid_packet_dict()
        raw["ingredient"]["inci_name"] = "   "

        with pytest.raises(ValidationError):
            IngredientResearchPacketModel.model_validate(raw)
