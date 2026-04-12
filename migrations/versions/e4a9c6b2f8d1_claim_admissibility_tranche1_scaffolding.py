"""claim admissibility tranche1 scaffolding

Revision ID: e4a9c6b2f8d1
Revises: 6e78159ecbd4
Create Date: 2026-04-11 00:00:00.000000

Implements Tranche 1 step 0 of
``docs/specs/2026-04-10-claim-admissibility-and-research-snapshots-design.md``:

    - ``research_snapshots`` table (immutable ledger of import attempts)
    - ``snapshot_sources`` join table (per-access retrieval metadata)
    - ``snapshot_regulatory_entries`` / ``snapshot_safety_thresholds`` /
      ``snapshot_byproducts`` (structured claims + admissibility metadata)
    - canonical source-catalog additions on ``sources``
      (``canonical_source_key``, ``normalized_url``, ``title_fingerprint``,
      ``drift_check_method``)
    - ``research_snapshot_id`` FK columns on existing accepted-truth
      tables so every promoted fact traces back to the snapshot that
      admitted it
    - ``natural_key`` column on ``ingredient_byproducts`` and
      ``snapshot_byproducts`` for cross-snapshot claim identity
      (see spec sec. 5.4.1)
    - ``ingredient_research_versions`` JSON column on ``safety_assessments``
      for per-ingredient research-version pinning

Strictly additive schema changes. No existing columns are renamed,
retyped, or dropped. No behavior change. SQLAlchemy models, repositories,
admissibility evaluation, the importer rewrite, and backfill all land in
subsequent PRs on this branch.

The ``last_verified_date`` -> ``last_verified_at`` rename/widen listed in
spec sec. 5.2 is deferred to PR 2 (model scaffolding), because renaming
the column requires coordinated updates across the domain entity, ORM
model, mappers, application importer, and tests that can't be delivered
inside a "migration only" PR. The rename lands in a follow-up migration
alongside the matching model updates.

Uses ``op.batch_alter_table`` for adding columns and foreign keys to
existing tables: SQLite does not support in-place ``ALTER COLUMN`` for
foreign-key additions, so batch mode's create-copy-swap dance is
required.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e4a9c6b2f8d1'
down_revision: Union[str, None] = '6e78159ecbd4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. sources: canonical catalog additions.
    #    (The last_verified_date -> last_verified_at rename/widen is
    #    deferred to PR 2 per the docstring above.)
    with op.batch_alter_table('sources') as batch_op:
        batch_op.add_column(
            sa.Column('canonical_source_key', sa.String(length=2500), nullable=True)
        )
        batch_op.add_column(
            sa.Column('normalized_url', sa.String(length=2000), nullable=True)
        )
        batch_op.add_column(
            sa.Column('title_fingerprint', sa.String(length=200), nullable=True)
        )
        batch_op.add_column(
            sa.Column('drift_check_method', sa.String(length=50), nullable=True)
        )
        batch_op.create_unique_constraint(
            'uq_sources_canonical_source_key', ['canonical_source_key']
        )

    # 2. research_snapshots: immutable per-import ledger.
    op.create_table(
        'research_snapshots',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('ingredient_id', sa.String(length=36), nullable=False),
        sa.Column('packet_schema_version', sa.String(length=20), nullable=False),
        sa.Column('admissibility_rules_version', sa.String(length=20), nullable=False),
        sa.Column('packet_hash', sa.String(length=64), nullable=False),
        sa.Column('raw_packet_json', sa.JSON(), nullable=False),
        sa.Column('declared_coverage_scope', sa.JSON(), nullable=False),
        sa.Column('accepted_coverage_scope', sa.JSON(), nullable=False),
        sa.Column('last_researched_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('imported_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('claude_model', sa.String(length=100), nullable=False),
        sa.Column('claude_session_id', sa.String(length=100), nullable=True),
        sa.Column('prompt_version', sa.String(length=100), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['ingredient_id'], ['ingredients.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_research_snapshots_ingredient_status',
        'research_snapshots',
        ['ingredient_id', 'status'],
    )
    op.create_index(
        'ix_research_snapshots_ingredient_hash',
        'research_snapshots',
        ['ingredient_id', 'packet_hash'],
    )

    # 3. snapshot_sources: per-snapshot retrieval metadata linking a
    #    snapshot to canonical sources.
    op.create_table(
        'snapshot_sources',
        sa.Column('snapshot_id', sa.String(length=36), nullable=False),
        sa.Column('source_id', sa.String(length=36), nullable=False),
        sa.Column('retrieved_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('verification_method', sa.String(length=50), nullable=False),
        sa.Column('source_specificity', sa.String(length=50), nullable=False),
        sa.Column('retrieval_notes', sa.String(length=2000), nullable=True),
        sa.Column('content_hash', sa.String(length=64), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['snapshot_id'], ['research_snapshots.id'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(['source_id'], ['sources.id']),
        sa.PrimaryKeyConstraint('snapshot_id', 'source_id'),
    )

    # 4. snapshot_regulatory_entries: structured regulatory claims with
    #    admissibility metadata. Natural key (ingredient_id, jurisdiction)
    #    is enforced per-snapshot via the unique constraint.
    op.create_table(
        'snapshot_regulatory_entries',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('snapshot_id', sa.String(length=36), nullable=False),
        sa.Column('ingredient_id', sa.String(length=36), nullable=False),
        sa.Column('jurisdiction', sa.String(length=20), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('max_concentration', sa.Float(), nullable=True),
        sa.Column('restriction_text', sa.String(length=2000), nullable=True),
        sa.Column('assessment_date', sa.Date(), nullable=True),
        sa.Column('source_id', sa.String(length=36), nullable=False),
        sa.Column('support_origin', sa.String(length=50), nullable=False),
        sa.Column('support_specificity', sa.String(length=50), nullable=False),
        sa.Column('support_excerpt_json', sa.JSON(), nullable=True),
        sa.Column('admissible_for_scoring', sa.Boolean(), nullable=False),
        sa.Column('rejection_reason', sa.String(length=500), nullable=True),
        sa.Column('human_override_admitted', sa.Boolean(), nullable=True),
        sa.Column('human_override_reason_code', sa.String(length=50), nullable=True),
        sa.Column(
            'human_override_reason_notes', sa.String(length=2000), nullable=True
        ),
        sa.Column('human_override_approved_by', sa.String(length=100), nullable=True),
        sa.Column(
            'human_override_approved_at',
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['snapshot_id'], ['research_snapshots.id'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(['ingredient_id'], ['ingredients.id']),
        sa.ForeignKeyConstraint(['source_id'], ['sources.id']),
        sa.UniqueConstraint(
            'snapshot_id',
            'ingredient_id',
            'jurisdiction',
            name='uq_snapshot_regulatory_entries_natural',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_snapshot_regulatory_entries_cross_snapshot',
        'snapshot_regulatory_entries',
        ['ingredient_id', 'jurisdiction'],
    )

    # 5. snapshot_safety_thresholds: structured threshold claims with
    #    admissibility metadata.
    op.create_table(
        'snapshot_safety_thresholds',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('snapshot_id', sa.String(length=36), nullable=False),
        sa.Column('ingredient_id', sa.String(length=36), nullable=False),
        sa.Column('product_type', sa.String(length=30), nullable=False),
        sa.Column('safe_concentration', sa.Float(), nullable=False),
        sa.Column('threshold_source', sa.String(length=500), nullable=False),
        sa.Column('threshold_date', sa.Date(), nullable=True),
        sa.Column('source_id', sa.String(length=36), nullable=False),
        sa.Column('support_origin', sa.String(length=50), nullable=False),
        sa.Column('support_specificity', sa.String(length=50), nullable=False),
        sa.Column('support_excerpt_json', sa.JSON(), nullable=True),
        sa.Column('admissible_for_scoring', sa.Boolean(), nullable=False),
        sa.Column('rejection_reason', sa.String(length=500), nullable=True),
        sa.Column('human_override_admitted', sa.Boolean(), nullable=True),
        sa.Column('human_override_reason_code', sa.String(length=50), nullable=True),
        sa.Column(
            'human_override_reason_notes', sa.String(length=2000), nullable=True
        ),
        sa.Column('human_override_approved_by', sa.String(length=100), nullable=True),
        sa.Column(
            'human_override_approved_at',
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['snapshot_id'], ['research_snapshots.id'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(['ingredient_id'], ['ingredients.id']),
        sa.ForeignKeyConstraint(['source_id'], ['sources.id']),
        sa.UniqueConstraint(
            'snapshot_id',
            'ingredient_id',
            'product_type',
            name='uq_snapshot_safety_thresholds_natural',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_snapshot_safety_thresholds_cross_snapshot',
        'snapshot_safety_thresholds',
        ['ingredient_id', 'product_type'],
    )

    # 6. snapshot_byproducts: structured byproduct claims. Byproducts
    #    have no natural composite key like the other claim types, so a
    #    dedicated natural_key column provides cross-snapshot identity.
    op.create_table(
        'snapshot_byproducts',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('snapshot_id', sa.String(length=36), nullable=False),
        sa.Column('ingredient_id', sa.String(length=36), nullable=False),
        sa.Column('natural_key', sa.String(length=500), nullable=False),
        sa.Column('byproduct_name', sa.String(length=500), nullable=False),
        sa.Column('byproduct_cas', sa.String(length=20), nullable=True),
        sa.Column('formation_process', sa.String(length=1000), nullable=False),
        sa.Column(
            'typical_contamination_level', sa.String(length=200), nullable=True
        ),
        sa.Column('safety_threshold', sa.Float(), nullable=True),
        sa.Column('detectable_on_label', sa.Boolean(), nullable=False),
        sa.Column('source_id', sa.String(length=36), nullable=False),
        sa.Column('support_origin', sa.String(length=50), nullable=False),
        sa.Column('support_specificity', sa.String(length=50), nullable=False),
        sa.Column('support_excerpt_json', sa.JSON(), nullable=True),
        sa.Column('admissible_for_scoring', sa.Boolean(), nullable=False),
        sa.Column('rejection_reason', sa.String(length=500), nullable=True),
        sa.Column('human_override_admitted', sa.Boolean(), nullable=True),
        sa.Column('human_override_reason_code', sa.String(length=50), nullable=True),
        sa.Column(
            'human_override_reason_notes', sa.String(length=2000), nullable=True
        ),
        sa.Column('human_override_approved_by', sa.String(length=100), nullable=True),
        sa.Column(
            'human_override_approved_at',
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['snapshot_id'], ['research_snapshots.id'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(['ingredient_id'], ['ingredients.id']),
        sa.ForeignKeyConstraint(['source_id'], ['sources.id']),
        sa.UniqueConstraint(
            'snapshot_id',
            'natural_key',
            name='uq_snapshot_byproducts_natural',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_snapshot_byproducts_cross_snapshot',
        'snapshot_byproducts',
        ['ingredient_id', 'natural_key'],
    )

    # 7. ingredient_regulatory_entries: add research_snapshot_id FK.
    with op.batch_alter_table('ingredient_regulatory_entries') as batch_op:
        batch_op.add_column(
            sa.Column('research_snapshot_id', sa.String(length=36), nullable=True)
        )
        batch_op.create_foreign_key(
            'fk_ingredient_regulatory_entries_research_snapshot',
            'research_snapshots',
            ['research_snapshot_id'],
            ['id'],
        )

    # 8. ingredient_safety_thresholds: add research_snapshot_id FK.
    with op.batch_alter_table('ingredient_safety_thresholds') as batch_op:
        batch_op.add_column(
            sa.Column('research_snapshot_id', sa.String(length=36), nullable=True)
        )
        batch_op.create_foreign_key(
            'fk_ingredient_safety_thresholds_research_snapshot',
            'research_snapshots',
            ['research_snapshot_id'],
            ['id'],
        )

    # 9. ingredient_byproducts: add research_snapshot_id FK and natural_key
    #    (nullable; uniqueness enforcement deferred per spec sec. 5.5).
    with op.batch_alter_table('ingredient_byproducts') as batch_op:
        batch_op.add_column(
            sa.Column('research_snapshot_id', sa.String(length=36), nullable=True)
        )
        batch_op.add_column(
            sa.Column('natural_key', sa.String(length=500), nullable=True)
        )
        batch_op.create_foreign_key(
            'fk_ingredient_byproducts_research_snapshot',
            'research_snapshots',
            ['research_snapshot_id'],
            ['id'],
        )

    # 10. safety_assessments: add ingredient_research_versions JSON.
    with op.batch_alter_table('safety_assessments') as batch_op:
        batch_op.add_column(
            sa.Column('ingredient_research_versions', sa.JSON(), nullable=True)
        )


def downgrade() -> None:
    with op.batch_alter_table('safety_assessments') as batch_op:
        batch_op.drop_column('ingredient_research_versions')

    with op.batch_alter_table('ingredient_byproducts') as batch_op:
        batch_op.drop_constraint(
            'fk_ingredient_byproducts_research_snapshot', type_='foreignkey'
        )
        batch_op.drop_column('natural_key')
        batch_op.drop_column('research_snapshot_id')

    with op.batch_alter_table('ingredient_safety_thresholds') as batch_op:
        batch_op.drop_constraint(
            'fk_ingredient_safety_thresholds_research_snapshot', type_='foreignkey'
        )
        batch_op.drop_column('research_snapshot_id')

    with op.batch_alter_table('ingredient_regulatory_entries') as batch_op:
        batch_op.drop_constraint(
            'fk_ingredient_regulatory_entries_research_snapshot', type_='foreignkey'
        )
        batch_op.drop_column('research_snapshot_id')

    op.drop_index(
        'ix_snapshot_byproducts_cross_snapshot', table_name='snapshot_byproducts'
    )
    op.drop_table('snapshot_byproducts')

    op.drop_index(
        'ix_snapshot_safety_thresholds_cross_snapshot',
        table_name='snapshot_safety_thresholds',
    )
    op.drop_table('snapshot_safety_thresholds')

    op.drop_index(
        'ix_snapshot_regulatory_entries_cross_snapshot',
        table_name='snapshot_regulatory_entries',
    )
    op.drop_table('snapshot_regulatory_entries')

    op.drop_table('snapshot_sources')

    op.drop_index(
        'ix_research_snapshots_ingredient_hash', table_name='research_snapshots'
    )
    op.drop_index(
        'ix_research_snapshots_ingredient_status', table_name='research_snapshots'
    )
    op.drop_table('research_snapshots')

    with op.batch_alter_table('sources') as batch_op:
        batch_op.drop_constraint(
            'uq_sources_canonical_source_key', type_='unique'
        )
        batch_op.drop_column('drift_check_method')
        batch_op.drop_column('title_fingerprint')
        batch_op.drop_column('normalized_url')
        batch_op.drop_column('canonical_source_key')
