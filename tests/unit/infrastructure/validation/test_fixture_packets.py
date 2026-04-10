"""Smoke tests that load every committed fixture packet.

Valid fixtures must parse. Invalid fixtures must raise ValidationError
for the reason the filename suggests. This is the safety net that
catches fixture drift from schema changes.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from thedose.infrastructure.validation.ingredient_research_packet import (
    IngredientResearchPacketModel,
)
from thedose.infrastructure.validation.product_intake_packet import (
    ProductIntakePacketModel,
)


REPO_ROOT = Path(__file__).resolve().parents[4]
FIXTURES = REPO_ROOT / "tests/fixtures/packets"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


class TestValidFixtures:
    def test_glycerin_research_parses(self) -> None:
        IngredientResearchPacketModel.model_validate(_load("glycerin_research.json"))

    def test_partial_coverage_research_parses(self) -> None:
        """Partial coverage is valid at the schema level -- the readiness gate
        is what blocks products with partial-coverage ingredients."""
        IngredientResearchPacketModel.model_validate(
            _load("partial_coverage_research.json")
        )

    def test_test_moisturizer_product_parses(self) -> None:
        ProductIntakePacketModel.model_validate(_load("test_moisturizer_product.json"))


class TestInvalidFixtures:
    def test_invalid_version_rejected(self) -> None:
        with pytest.raises(ValidationError, match="schema_version"):
            IngredientResearchPacketModel.model_validate(_load("invalid_version.json"))

    def test_dangling_source_reference_rejected(self) -> None:
        with pytest.raises(ValidationError, match="source_id"):
            IngredientResearchPacketModel.model_validate(
                _load("dangling_source_reference.json")
            )
