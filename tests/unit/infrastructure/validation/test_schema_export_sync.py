"""Enforces that committed JSON schemas stay in sync with the Pydantic models.

Run this test after modifying any Pydantic model — if it fails, regenerate
the schema file with:

    uv run python -c "
    import json
    from thedose.infrastructure.validation.ingredient_research_packet import (
        IngredientResearchPacketModel,
    )
    schema = IngredientResearchPacketModel.model_json_schema()
    with open('docs/schemas/ingredient_research_packet.schema.json', 'w') as f:
        json.dump(schema, f, indent=2, sort_keys=True)
        f.write('\\n')
    "
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from thedose.infrastructure.validation.ingredient_research_packet import (
    IngredientResearchPacketModel,
)
from thedose.infrastructure.validation.product_intake_packet import (
    ProductIntakePacketModel,
)


REPO_ROOT = Path(__file__).resolve().parents[4]


@pytest.mark.parametrize(
    ("model", "schema_path"),
    [
        (
            IngredientResearchPacketModel,
            REPO_ROOT / "docs/schemas/ingredient_research_packet.schema.json",
        ),
        (
            ProductIntakePacketModel,
            REPO_ROOT / "docs/schemas/product_intake_packet.schema.json",
        ),
    ],
)
def test_committed_schema_matches_pydantic_model(model, schema_path) -> None:
    """The committed JSON schema file must match the live Pydantic model.

    If this fails: the model has been changed but the schema file has
    not been regenerated. Run the regeneration one-liner in this file's
    docstring to fix.
    """
    assert schema_path.exists(), (
        f"{schema_path} is missing — generate it with the one-liner in "
        f"this file's docstring"
    )

    committed = json.loads(schema_path.read_text())
    current = model.model_json_schema()

    # Normalize both sides by round-tripping through json.dumps with the
    # same sort_keys setting, so irrelevant key-order differences don't
    # cause false failures.
    committed_normalized = json.dumps(committed, sort_keys=True)
    current_normalized = json.dumps(current, sort_keys=True)

    assert committed_normalized == current_normalized, (
        f"Committed schema at {schema_path} does not match the live "
        f"Pydantic model. Regenerate the schema file."
    )
