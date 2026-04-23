"""drop snapshot_regulatory_entries UNIQUE + add oral product_type

Drops the natural-key UNIQUE constraint on snapshot_regulatory_entries
to support multi-entry-per-jurisdiction cases like benzyl alcohol
(preservative cap + allergen disclosure both on `cosing`) and benzoic
acid (per-product-type caps).

The promote-to-projection step in application/admissibility.py is
responsible for aggregating multi-snapshot-entries into a single
projection row using the most-restrictive aggregation rule. This
preserves the projection-layer one-per-jurisdiction contract enforced
by ingredient_regulatory_entries' composite primary key.

Also notes the addition of `oral` to ProductType enum (no DDL needed
since product_type is stored as String(30); the enum value just becomes
a permitted value going forward).

See docs/specs/2026-04-22-schema-fix-decision-doc.md for rationale.

Revision ID: 6b89edce0875
Revises: a1b2c3d4e5f7
Create Date: 2026-04-23 00:46:50.518264

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "6b89edce0875"
down_revision: Union[str, None] = "a1b2c3d4e5f7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # SQLite requires batch_alter_table to drop constraints (no direct
    # ALTER TABLE DROP CONSTRAINT support). For non-SQLite backends this
    # is also safe — batch mode no-ops the table-rebuild step.
    with op.batch_alter_table("snapshot_regulatory_entries") as batch_op:
        batch_op.drop_constraint(
            "uq_snapshot_regulatory_entries_natural", type_="unique"
        )


def downgrade() -> None:
    # Recreate the UNIQUE constraint. Note: this will FAIL if any data
    # has accumulated multiple entries per (snapshot, ingredient,
    # jurisdiction) since the upgrade — that's the correct behavior;
    # downgrading is only safe before such data is written.
    with op.batch_alter_table("snapshot_regulatory_entries") as batch_op:
        batch_op.create_unique_constraint(
            "uq_snapshot_regulatory_entries_natural",
            ["snapshot_id", "ingredient_id", "jurisdiction"],
        )
