"""add research_queue table

Revision ID: b5c8d2e4f6a1
Revises: a3e7f9c2d4b6
Create Date: 2026-04-11 00:00:00.000000

Tranche 2 step 2 from
``docs/specs/2026-04-10-claim-admissibility-and-research-snapshots-design.md``.

Creates the ``research_queue`` table (spec §5.8) which makes research
operations explicit system state. Answers: what should be researched
next, why it's blocked, and which platform fix would unblock the most
ingredients at once.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b5c8d2e4f6a1'
down_revision: Union[str, None] = 'a3e7f9c2d4b6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'research_queue',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column(
            'ingredient_id',
            sa.String(36),
            sa.ForeignKey('ingredients.id'),
            nullable=False,
        ),
        sa.Column('required_scopes', sa.JSON(), nullable=False),
        sa.Column('missing_scopes', sa.JSON(), nullable=False),
        sa.Column('priority', sa.Integer(), nullable=False, server_default='0'),
        sa.Column(
            'status',
            sa.String(20),
            nullable=False,
            server_default='pending',
        ),
        sa.Column('blocked_on', sa.String(200), nullable=True),
        sa.Column('suggested_retrieval_method', sa.String(100), nullable=True),
        sa.Column('failure_reason', sa.String(2000), nullable=True),
        sa.Column(
            'attempt_count', sa.Integer(), nullable=False, server_default='0'
        ),
        sa.Column(
            'last_attempted_at', sa.DateTime(timezone=True), nullable=True
        ),
        sa.Column(
            'product_frequency_score',
            sa.Integer(),
            nullable=False,
            server_default='0',
        ),
        sa.Column(
            'upstream_version_at_research_time', sa.String(200), nullable=True
        ),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("(datetime('now'))"),
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("(datetime('now'))"),
        ),
    )
    op.create_index(
        'ix_research_queue_ingredient_id',
        'research_queue',
        ['ingredient_id'],
        unique=True,
    )
    op.create_index(
        'ix_research_queue_status',
        'research_queue',
        ['status'],
    )
    op.create_index(
        'ix_research_queue_blocked_on',
        'research_queue',
        ['blocked_on'],
    )


def downgrade() -> None:
    op.drop_index('ix_research_queue_blocked_on', table_name='research_queue')
    op.drop_index('ix_research_queue_status', table_name='research_queue')
    op.drop_index(
        'ix_research_queue_ingredient_id', table_name='research_queue'
    )
    op.drop_table('research_queue')
