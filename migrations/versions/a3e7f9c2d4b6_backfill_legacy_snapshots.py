"""backfill legacy snapshots

Revision ID: a3e7f9c2d4b6
Revises: f7b3d91c5a28
Create Date: 2026-04-11 00:00:00.000000

PR 4b data migration from Tranche 1 step 4 of
``docs/specs/2026-04-10-claim-admissibility-and-research-snapshots-design.md``.

Creates one synthetic ``initial_import`` research snapshot per existing
ingredient so that every ingredient has a snapshot lineage from day one
and the ledger / projection commitment (spec §3.6) holds without a
"legacy vs snapshot-era" bifurcation.

Each synthetic snapshot:

- has ``packet_schema_version = "1.0-legacy"`` (internal-only marker,
  NOT a valid external schema_version per spec §10)
- contains a deterministic ``raw_packet_json`` derived from the
  ingredient's current accepted state, so ``packet_hash`` is stable
  across repeated runs (spec §10.1 idempotency guarantee)
- links to the ingredient's existing sources via ``snapshot_sources``
  rows with conservative retrieval metadata
  (``verification_method = manual_read``,
  ``source_specificity = general_reference``)
- has claim rows (``snapshot_regulatory_entries``,
  ``snapshot_safety_thresholds``, ``snapshot_byproducts``) marked
  ``admissible_for_scoring = True`` via the reserved
  ``migration_backfill`` human-override reason code
- is promoted to accepted truth via the shared ``promote_accepted_state``
  helper -- the same write path the live importer uses (spec §10 and §3.6)

Idempotency: the migration checks for an existing active snapshot
with a matching ``packet_hash`` before creating a new one. A second
run of ``alembic upgrade`` skips ingredients that have already been
backfilled. This uses the same ``find_active_by_hash`` repository
method the live importer's §8 step 3 short-circuit uses (spec §10.1).

Downgrade: no-op. Snapshot rows are dropped by the DDL downgrade
of ``e4a9c6b2f8d1`` which removes the ``research_snapshots`` table
entirely. Stale ``research_snapshot_id`` FK values on accepted-truth
rows become harmless dangling references in SQLite.

Imports application-layer code (admissibility helpers, domain entities,
repositories). This is deliberate per the spec requirement that backfill
must use the shared promote path, not one-off direct inserts. The
imported helpers are shared infrastructure designed for exactly this
use case.
"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'a3e7f9c2d4b6'
down_revision: Union[str, None] = 'f7b3d91c5a28'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    from sqlalchemy.orm import Session

    from thedose.application.backfill import backfill_legacy_ingredients

    bind = op.get_bind()
    session = Session(bind=bind)
    backfill_legacy_ingredients(session)


def downgrade() -> None:
    # No-op: snapshot data is dropped by the DDL downgrade of e4a9c6b2f8d1
    # which removes the research_snapshots table entirely.
    pass
