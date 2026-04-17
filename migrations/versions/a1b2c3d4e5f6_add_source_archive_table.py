"""add source_archive table

Revision ID: a1b2c3d4e5f6
Revises: d8e0f4a6b9c3
Create Date: 2026-04-16 00:00:00.000000

Phase 0 workstream [W1.6] from
``docs/superpowers/specs/2026-04-16-thedose-phase-0-implementation-plan.md``.

Creates the ``source_archive`` table that tracks content-addressed
source archives stored in Cloudflare R2. One row per unique archive
(keyed by SHA-256). Migrated from local ``web/archives/`` in
workstream [W1.8].

``source_url`` is nullable because the initial migration from the
content-addressed local directory does not preserve URL mapping;
URLs are backfilled during [W1.10] once ``verify_sources.py`` has
been updated to read/write R2.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = 'd8e0f4a6b9c3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'source_archive',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('source_url', sa.String(2000), nullable=True),
        sa.Column('sha256', sa.String(64), nullable=False),
        sa.Column(
            'fetched_at',
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column('content_type', sa.String(200), nullable=True),
        sa.Column('byte_size', sa.Integer(), nullable=False),
        sa.Column('archived_by', sa.String(100), nullable=False),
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
        'ix_source_archive_sha256',
        'source_archive',
        ['sha256'],
        unique=True,
    )
    op.create_index(
        'ix_source_archive_source_url',
        'source_archive',
        ['source_url'],
    )


def downgrade() -> None:
    op.drop_index('ix_source_archive_source_url', table_name='source_archive')
    op.drop_index('ix_source_archive_sha256', table_name='source_archive')
    op.drop_table('source_archive')
