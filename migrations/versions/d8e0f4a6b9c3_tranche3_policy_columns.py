"""tranche3 policy columns

Revision ID: d8e0f4a6b9c3
Revises: c7d9e3f5a8b2
Create Date: 2026-04-12 00:00:00.000000

Adds inferred_authoritative boolean column to ingredient_regulatory_entries
for Tranche 3 confidence scoring.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'd8e0f4a6b9c3'
down_revision: Union[str, None] = 'c7d9e3f5a8b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'ingredient_regulatory_entries',
        sa.Column(
            'inferred_authoritative',
            sa.Boolean(),
            nullable=False,
            server_default='0',
        ),
    )


def downgrade() -> None:
    op.drop_column('ingredient_regulatory_entries', 'inferred_authoritative')
