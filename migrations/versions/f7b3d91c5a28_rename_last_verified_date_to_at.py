"""rename sources.last_verified_date to last_verified_at

Revision ID: f7b3d91c5a28
Revises: e4a9c6b2f8d1
Create Date: 2026-04-11 00:00:00.000000

PR 2 follow-up migration from Tranche 1 step 1 of
``docs/specs/2026-04-10-claim-admissibility-and-research-snapshots-design.md``.

Renames ``sources.last_verified_date`` to ``last_verified_at`` and
widens its type from ``Date`` to ``DateTime(timezone=True)``. This
column stores when the source was last independently verified as
still pointing at the same canonical document; upgrading to a
timezone-aware ``DateTime`` gives drift detection the precision it
needs (see spec sec. 12).

Deliberately separated from the PR 1 additive-DDL migration because
the rename requires coordinated cross-layer updates that ship in
the same PR as this migration:

    - ``SourceModel.last_verified_date`` -> ``last_verified_at``
    - domain ``Source.last_verified_date`` -> ``last_verified_at`` (type widened)
    - ``source_mapper`` field mapping update
    - ``ImportIngredientResearchUseCase._write_sources`` construction site
    - tests that previously referenced ``last_verified_date``

Uses ``op.batch_alter_table`` because SQLite does not support
in-place ``ALTER COLUMN`` for type changes -- batch mode's
create-copy-swap dance is required.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f7b3d91c5a28'
down_revision: Union[str, None] = 'e4a9c6b2f8d1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('sources') as batch_op:
        batch_op.alter_column(
            'last_verified_date',
            new_column_name='last_verified_at',
            existing_type=sa.Date(),
            type_=sa.DateTime(timezone=True),
            existing_nullable=True,
        )


def downgrade() -> None:
    with op.batch_alter_table('sources') as batch_op:
        batch_op.alter_column(
            'last_verified_at',
            new_column_name='last_verified_date',
            existing_type=sa.DateTime(timezone=True),
            type_=sa.Date(),
            existing_nullable=True,
        )
