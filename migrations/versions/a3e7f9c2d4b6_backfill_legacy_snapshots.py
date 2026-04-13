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
- promotes the accepted-truth rows by stamping ``research_snapshot_id``
  so every promoted fact traces back to the snapshot that admitted it

Idempotency: the migration checks for an existing active snapshot with
a matching ``packet_hash`` before creating a new one. A second run of
``alembic upgrade`` skips ingredients that have already been backfilled.

Downgrade: no-op. Snapshot rows are dropped by the DDL downgrade of
``e4a9c6b2f8d1`` which removes the ``research_snapshots`` table entirely.
Stale ``research_snapshot_id`` FK values on accepted-truth rows become
harmless dangling references in SQLite.

--------------------------------------------------------------------
2026-04-13 ORM-drift rewrite
--------------------------------------------------------------------
This migration originally called
``thedose.application.backfill.backfill_legacy_ingredients`` which
imports ``IngredientModel`` and queries existing ingredients through
the application's SQLAlchemy ORM. The ORM model reflects **HEAD**
schema, not the schema at this migration's point in time. As later
migrations added columns (notably
``ingredient_regulatory_entries.inferred_authoritative`` in
``d8e0f4a6b9c3_tranche3_policy_columns``), ``alembic upgrade head`` on
a populated legacy DB started failing because SQLAlchemy's SELECT
statements referenced columns the backfill's own schema hadn't added
yet:

    sqlite3.OperationalError: no such column:
    ingredient_regulatory_entries.inferred_authoritative

Fresh empty DBs were unaffected because the backfill loop iterated
zero rows and the failing SELECT was never sent — but that made the
default operator path (data/thedose.db with real data) a footgun.

This file now contains a fully self-contained Core-level
implementation that defines point-in-time ``sa.Table()`` objects
matching the schema immediately after ``f7b3d91c5a28`` and uses
``op.get_bind().execute(...)`` with those tables for every read and
write. No imports from ``thedose.*``. No dependency on the application
ORM models. The migration is now idempotent against future schema
drift by construction: adding columns in later migrations does not
affect this file's schema view.

The application helper ``backfill_legacy_ingredients`` and its
integration tests remain untouched — they test the forward-looking
code path that the live importer uses, and they are decoupled from
this historical migration now that the migration no longer depends
on them. The source canonicalization step (``resolve_or_create_canonical_source``)
is dropped from the migration: it's a deduplication optimization and
the backfill is a one-time operation, so existing source_ids are
used as-is in the synthetic snapshots. Canonicalization is still
applied to live imports by the application helper.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a3e7f9c2d4b6"
down_revision: Union[str, None] = "f7b3d91c5a28"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Literal baked in to keep the migration free of application imports.
# Source of truth lives in ``thedose.application.admissibility`` but the
# migration is a point-in-time record and must not pick up future changes.
ADMISSIBILITY_RULES_VERSION = "1.0"


# --------------------------------------------------------------------------- #
# Point-in-time table definitions — schema AS OF this migration.
#
# These Tables are local to the migration and are NOT registered with any
# application metadata. Columns added by LATER migrations are deliberately
# absent (see the "ORM-drift rewrite" note in the module docstring). Only
# the columns this migration actually reads or writes are declared.
# --------------------------------------------------------------------------- #
_metadata = sa.MetaData()

_ingredients = sa.Table(
    "ingredients",
    _metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("cas_number", sa.String(20)),
    sa.Column("inci_name", sa.String(500), nullable=False),
    sa.Column("coverage_scope", sa.JSON, nullable=False),
    sa.Column("pubmed_pmids", sa.JSON, nullable=False),
    sa.Column("evidence_summary", sa.String(5000)),
    sa.Column("evidence_quality", sa.String(20), nullable=False),
    sa.Column("known_concerns", sa.JSON, nullable=False),
    sa.Column("known_benefits", sa.JSON, nullable=False),
    sa.Column("last_researched_at", sa.DateTime(timezone=True)),
)

_ingredient_regulatory_entries = sa.Table(
    "ingredient_regulatory_entries",
    _metadata,
    sa.Column("ingredient_id", sa.String(36), primary_key=True),
    sa.Column("jurisdiction", sa.String(20), primary_key=True),
    sa.Column("status", sa.String(50), nullable=False),
    sa.Column("max_concentration", sa.Float),
    sa.Column("conditions", sa.String(2000)),
    sa.Column("assessment_date", sa.Date),
    sa.Column("source_id", sa.String(36), nullable=False),
    sa.Column("research_snapshot_id", sa.String(36)),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    # inferred_authoritative (added later by d8e0f4a6b9c3) intentionally
    # NOT declared here — this Table is a point-in-time view.
)

_ingredient_safety_thresholds = sa.Table(
    "ingredient_safety_thresholds",
    _metadata,
    sa.Column("ingredient_id", sa.String(36), primary_key=True),
    sa.Column("product_type", sa.String(30), primary_key=True),
    sa.Column("safe_concentration", sa.Float, nullable=False),
    sa.Column("threshold_source", sa.String(500), nullable=False),
    sa.Column("threshold_date", sa.Date),
    sa.Column("source_id", sa.String(36), nullable=False),
    sa.Column("research_snapshot_id", sa.String(36)),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
)

_ingredient_byproducts = sa.Table(
    "ingredient_byproducts",
    _metadata,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("ingredient_id", sa.String(36), nullable=False),
    sa.Column("byproduct_name", sa.String(500), nullable=False),
    sa.Column("byproduct_cas", sa.String(20)),
    sa.Column("formation_process", sa.String(1000), nullable=False),
    sa.Column("typical_contamination_level", sa.String(200)),
    sa.Column("safety_threshold", sa.Float),
    sa.Column("detectable_on_label", sa.Boolean, nullable=False),
    sa.Column("source_id", sa.String(36), nullable=False),
    sa.Column("research_snapshot_id", sa.String(36)),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("natural_key", sa.String(500)),
)

_research_snapshots = sa.Table(
    "research_snapshots",
    _metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("ingredient_id", sa.String(36), nullable=False),
    sa.Column("packet_schema_version", sa.String(20), nullable=False),
    sa.Column("admissibility_rules_version", sa.String(20), nullable=False),
    sa.Column("packet_hash", sa.String(64), nullable=False),
    sa.Column("raw_packet_json", sa.JSON, nullable=False),
    sa.Column("declared_coverage_scope", sa.JSON, nullable=False),
    sa.Column("accepted_coverage_scope", sa.JSON, nullable=False),
    sa.Column("last_researched_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("claude_model", sa.String(100), nullable=False),
    sa.Column("claude_session_id", sa.String(100)),
    sa.Column("prompt_version", sa.String(100), nullable=False),
    sa.Column("status", sa.String(20), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
)

_snapshot_sources = sa.Table(
    "snapshot_sources",
    _metadata,
    sa.Column("snapshot_id", sa.String(36), primary_key=True),
    sa.Column("source_id", sa.String(36), primary_key=True),
    sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("verification_method", sa.String(50), nullable=False),
    sa.Column("source_specificity", sa.String(50), nullable=False),
    sa.Column("retrieval_notes", sa.String(2000)),
    sa.Column("content_hash", sa.String(64)),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
)

_snapshot_regulatory_entries = sa.Table(
    "snapshot_regulatory_entries",
    _metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("snapshot_id", sa.String(36), nullable=False),
    sa.Column("ingredient_id", sa.String(36), nullable=False),
    sa.Column("jurisdiction", sa.String(20), nullable=False),
    sa.Column("status", sa.String(50), nullable=False),
    sa.Column("max_concentration", sa.Float),
    sa.Column("restriction_text", sa.String(2000)),
    sa.Column("assessment_date", sa.Date),
    sa.Column("source_id", sa.String(36), nullable=False),
    sa.Column("support_origin", sa.String(50), nullable=False),
    sa.Column("support_specificity", sa.String(50), nullable=False),
    sa.Column("support_excerpt_json", sa.JSON),
    sa.Column("admissible_for_scoring", sa.Boolean, nullable=False),
    sa.Column("rejection_reason", sa.String(500)),
    sa.Column("human_override_admitted", sa.Boolean),
    sa.Column("human_override_reason_code", sa.String(50)),
    sa.Column("human_override_reason_notes", sa.String(2000)),
    sa.Column("human_override_approved_by", sa.String(100)),
    sa.Column("human_override_approved_at", sa.DateTime(timezone=True)),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
)

_snapshot_safety_thresholds = sa.Table(
    "snapshot_safety_thresholds",
    _metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("snapshot_id", sa.String(36), nullable=False),
    sa.Column("ingredient_id", sa.String(36), nullable=False),
    sa.Column("product_type", sa.String(30), nullable=False),
    sa.Column("safe_concentration", sa.Float, nullable=False),
    sa.Column("threshold_source", sa.String(500), nullable=False),
    sa.Column("threshold_date", sa.Date),
    sa.Column("source_id", sa.String(36), nullable=False),
    sa.Column("support_origin", sa.String(50), nullable=False),
    sa.Column("support_specificity", sa.String(50), nullable=False),
    sa.Column("support_excerpt_json", sa.JSON),
    sa.Column("admissible_for_scoring", sa.Boolean, nullable=False),
    sa.Column("rejection_reason", sa.String(500)),
    sa.Column("human_override_admitted", sa.Boolean),
    sa.Column("human_override_reason_code", sa.String(50)),
    sa.Column("human_override_reason_notes", sa.String(2000)),
    sa.Column("human_override_approved_by", sa.String(100)),
    sa.Column("human_override_approved_at", sa.DateTime(timezone=True)),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
)

_snapshot_byproducts = sa.Table(
    "snapshot_byproducts",
    _metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("snapshot_id", sa.String(36), nullable=False),
    sa.Column("ingredient_id", sa.String(36), nullable=False),
    sa.Column("natural_key", sa.String(500), nullable=False),
    sa.Column("byproduct_name", sa.String(500), nullable=False),
    sa.Column("byproduct_cas", sa.String(20)),
    sa.Column("formation_process", sa.String(1000), nullable=False),
    sa.Column("typical_contamination_level", sa.String(200)),
    sa.Column("safety_threshold", sa.Float),
    sa.Column("detectable_on_label", sa.Boolean, nullable=False),
    sa.Column("source_id", sa.String(36), nullable=False),
    sa.Column("support_origin", sa.String(50), nullable=False),
    sa.Column("support_specificity", sa.String(50), nullable=False),
    sa.Column("support_excerpt_json", sa.JSON),
    sa.Column("admissible_for_scoring", sa.Boolean, nullable=False),
    sa.Column("rejection_reason", sa.String(500)),
    sa.Column("human_override_admitted", sa.Boolean),
    sa.Column("human_override_reason_code", sa.String(50)),
    sa.Column("human_override_reason_notes", sa.String(2000)),
    sa.Column("human_override_approved_by", sa.String(100)),
    sa.Column("human_override_approved_at", sa.DateTime(timezone=True)),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
)

_safety_assessments = sa.Table(
    "safety_assessments",
    _metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("product_id", sa.String(36)),
    sa.Column("ingredient_research_versions", sa.JSON),
)

_product_ingredients = sa.Table(
    "product_ingredients",
    _metadata,
    sa.Column("product_id", sa.String(36)),
    sa.Column("ingredient_id", sa.String(36)),
)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _compute_packet_hash(raw: dict) -> str:
    """Canonical hash per spec §5.1.

    Literal reimplementation of ``thedose.application.import_ingredient_research.compute_packet_hash``
    so the migration stays free of application imports. If the upstream
    helper changes, the migration should NOT follow: packet_hash on
    historical snapshots must remain stable across schema drift.
    """
    canonical = json.dumps(raw, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _build_synthetic_payload(ing_row: sa.RowMapping, reg_rows, thresh_rows, byp_rows) -> dict:
    """Deterministic raw_packet_json per spec §10.1.

    Deliberately excludes ``source_id`` from claim entries so a second
    run of the backfill (idempotent retry) produces the same hash even
    if source canonicalization would have collapsed two legacy sources
    to the same canonical row.
    """
    regulatory = [
        {
            "jurisdiction": r["jurisdiction"],
            "status": r["status"],
            "max_concentration": r["max_concentration"],
            "conditions": r["conditions"],
            "assessment_date": (
                r["assessment_date"].isoformat() if r["assessment_date"] else None
            ),
        }
        for r in reg_rows
    ]
    thresholds = [
        {
            "product_type": t["product_type"],
            "safe_concentration": t["safe_concentration"],
            "threshold_source": t["threshold_source"],
            "threshold_date": (
                t["threshold_date"].isoformat() if t["threshold_date"] else None
            ),
        }
        for t in thresh_rows
    ]
    byproducts = [
        {
            "byproduct_name": b["byproduct_name"],
            "byproduct_cas": b["byproduct_cas"],
            "formation_process": b["formation_process"],
        }
        for b in byp_rows
    ]

    return {
        "_synthetic_backfill": True,
        "schema_version": "1.0-legacy",
        "ingredient_id": ing_row["id"],
        "accepted_state_at_migration": {
            "inci_name": ing_row["inci_name"],
            "cas_number": ing_row["cas_number"],
            "coverage_scope": list(ing_row["coverage_scope"] or []),
            "regulatory_entries": regulatory,
            "safety_thresholds": thresholds,
            "byproducts": byproducts,
            "evidence": {
                "pubmed_pmids": list(ing_row["pubmed_pmids"] or []),
                "evidence_summary": ing_row["evidence_summary"],
                "evidence_quality": ing_row["evidence_quality"],
                "known_concerns": list(ing_row["known_concerns"] or []),
                "known_benefits": list(ing_row["known_benefits"] or []),
            },
        },
    }


# --------------------------------------------------------------------------- #
# upgrade / downgrade
# --------------------------------------------------------------------------- #
def upgrade() -> None:
    bind = op.get_bind()
    now = datetime.now(UTC)
    ingredient_snapshot_map: dict[str, str] = {}

    ingredient_rows = bind.execute(sa.select(_ingredients)).mappings().all()

    for ing_row in ingredient_rows:
        ing_id = ing_row["id"]

        reg_rows = bind.execute(
            sa.select(_ingredient_regulatory_entries).where(
                _ingredient_regulatory_entries.c.ingredient_id == ing_id
            )
        ).mappings().all()

        thresh_rows = bind.execute(
            sa.select(_ingredient_safety_thresholds).where(
                _ingredient_safety_thresholds.c.ingredient_id == ing_id
            )
        ).mappings().all()

        byp_rows = bind.execute(
            sa.select(_ingredient_byproducts).where(
                _ingredient_byproducts.c.ingredient_id == ing_id
            )
        ).mappings().all()

        raw_payload = _build_synthetic_payload(ing_row, reg_rows, thresh_rows, byp_rows)
        packet_hash = _compute_packet_hash(raw_payload)

        # Idempotency: skip if an active snapshot with this hash already
        # exists for this ingredient. Matches the live importer's §8 step 3
        # short-circuit.
        existing_id = bind.execute(
            sa.select(_research_snapshots.c.id).where(
                sa.and_(
                    _research_snapshots.c.ingredient_id == ing_id,
                    _research_snapshots.c.packet_hash == packet_hash,
                    _research_snapshots.c.status == "active",
                )
            )
        ).scalar_one_or_none()
        if existing_id is not None:
            ingredient_snapshot_map[ing_id] = existing_id
            continue

        snapshot_id = str(uuid.uuid4())
        ingredient_snapshot_map[ing_id] = snapshot_id
        declared_scope = list(ing_row["coverage_scope"] or [])
        # Preserve the ingredient's original last_researched_at so the
        # synthetic snapshot doesn't rewrite historical freshness. Only
        # imported_at gets the current timestamp.
        original_last_researched = ing_row["last_researched_at"] or now

        bind.execute(
            _research_snapshots.insert().values(
                id=snapshot_id,
                ingredient_id=ing_id,
                packet_schema_version="1.0-legacy",
                admissibility_rules_version=ADMISSIBILITY_RULES_VERSION,
                packet_hash=packet_hash,
                raw_packet_json=raw_payload,
                declared_coverage_scope=declared_scope,
                accepted_coverage_scope=declared_scope,
                last_researched_at=original_last_researched,
                imported_at=now,
                claude_model="migration-backfill",
                claude_session_id=None,
                prompt_version="backfill/1.0",
                status="active",
                created_at=now,
                updated_at=now,
            )
        )

        # snapshot_sources: one row per unique source referenced by the
        # existing accepted-truth rows. Source canonicalization is NOT
        # applied here (see module docstring); existing source_ids are
        # used as-is.
        referenced_source_ids: set[str] = set()
        for r in reg_rows:
            referenced_source_ids.add(r["source_id"])
        for t in thresh_rows:
            referenced_source_ids.add(t["source_id"])
        for b in byp_rows:
            referenced_source_ids.add(b["source_id"])

        for src_id in referenced_source_ids:
            bind.execute(
                _snapshot_sources.insert().values(
                    snapshot_id=snapshot_id,
                    source_id=src_id,
                    retrieved_at=now,
                    verification_method="manual_read",
                    source_specificity="general_reference",
                    retrieval_notes=(
                        "reconstructed from legacy accepted state during backfill"
                    ),
                    content_hash=None,
                    created_at=now,
                    updated_at=now,
                )
            )

        for r in reg_rows:
            bind.execute(
                _snapshot_regulatory_entries.insert().values(
                    id=str(uuid.uuid4()),
                    snapshot_id=snapshot_id,
                    ingredient_id=ing_id,
                    jurisdiction=r["jurisdiction"],
                    status=r["status"],
                    max_concentration=r["max_concentration"],
                    restriction_text=r["conditions"],
                    assessment_date=r["assessment_date"],
                    source_id=r["source_id"],
                    support_origin="general_knowledge",
                    support_specificity="general_reference",
                    support_excerpt_json=None,
                    admissible_for_scoring=True,
                    rejection_reason=None,
                    human_override_admitted=True,
                    human_override_reason_code="migration_backfill",
                    human_override_reason_notes=(
                        "Backfilled from pre-snapshot accepted state"
                    ),
                    human_override_approved_by="migration",
                    human_override_approved_at=now,
                    created_at=now,
                    updated_at=now,
                )
            )

        for t in thresh_rows:
            bind.execute(
                _snapshot_safety_thresholds.insert().values(
                    id=str(uuid.uuid4()),
                    snapshot_id=snapshot_id,
                    ingredient_id=ing_id,
                    product_type=t["product_type"],
                    safe_concentration=t["safe_concentration"],
                    threshold_source=t["threshold_source"],
                    threshold_date=t["threshold_date"],
                    source_id=t["source_id"],
                    support_origin="general_knowledge",
                    support_specificity="general_reference",
                    support_excerpt_json=None,
                    admissible_for_scoring=True,
                    rejection_reason=None,
                    human_override_admitted=True,
                    human_override_reason_code="migration_backfill",
                    human_override_reason_notes=(
                        "Backfilled from pre-snapshot accepted state"
                    ),
                    human_override_approved_by="migration",
                    human_override_approved_at=now,
                    created_at=now,
                    updated_at=now,
                )
            )

        for b in byp_rows:
            nk = (
                f"{ing_id}:"
                f"{b['byproduct_cas'] or b['byproduct_name'].strip().lower()}"
            )
            bind.execute(
                _snapshot_byproducts.insert().values(
                    id=str(uuid.uuid4()),
                    snapshot_id=snapshot_id,
                    ingredient_id=ing_id,
                    natural_key=nk,
                    byproduct_name=b["byproduct_name"],
                    byproduct_cas=b["byproduct_cas"],
                    formation_process=b["formation_process"],
                    typical_contamination_level=b["typical_contamination_level"],
                    safety_threshold=b["safety_threshold"],
                    detectable_on_label=b["detectable_on_label"],
                    source_id=b["source_id"],
                    support_origin="general_knowledge",
                    support_specificity="general_reference",
                    support_excerpt_json=None,
                    admissible_for_scoring=True,
                    rejection_reason=None,
                    human_override_admitted=True,
                    human_override_reason_code="migration_backfill",
                    human_override_reason_notes=(
                        "Backfilled from pre-snapshot accepted state"
                    ),
                    human_override_approved_by="migration",
                    human_override_approved_at=now,
                    created_at=now,
                    updated_at=now,
                )
            )

        # Promote: stamp research_snapshot_id on existing accepted-truth
        # rows. In the backfill context, the "new accepted state" is
        # identical to the existing rows by construction, so the full
        # delete-and-reinsert dance that promote_accepted_state does for
        # live imports is unnecessary — a plain UPDATE has the same
        # observable effect (ledger -> projection linkage established).
        bind.execute(
            _ingredient_regulatory_entries.update()
            .where(_ingredient_regulatory_entries.c.ingredient_id == ing_id)
            .values(research_snapshot_id=snapshot_id, updated_at=now)
        )
        bind.execute(
            _ingredient_safety_thresholds.update()
            .where(_ingredient_safety_thresholds.c.ingredient_id == ing_id)
            .values(research_snapshot_id=snapshot_id, updated_at=now)
        )
        bind.execute(
            _ingredient_byproducts.update()
            .where(_ingredient_byproducts.c.ingredient_id == ing_id)
            .values(research_snapshot_id=snapshot_id, updated_at=now)
        )

    # Spec §10 step 6: backfill safety_assessments.ingredient_research_versions
    # with per-ingredient version pinning. Resolves which ingredients belong
    # to each assessment's product via product_ingredients, then builds the
    # version map from the ingredient_snapshot_map we just constructed.
    assessment_rows = bind.execute(
        sa.select(_safety_assessments.c.id, _safety_assessments.c.product_id).where(
            _safety_assessments.c.ingredient_research_versions.is_(None)
        )
    ).mappings().all()

    for assessment in assessment_rows:
        product_ingredient_ids = bind.execute(
            sa.select(_product_ingredients.c.ingredient_id).where(
                _product_ingredients.c.product_id == assessment["product_id"]
            )
        ).scalars().all()

        versions: dict[str, str] = {}
        for pid in product_ingredient_ids:
            snap = ingredient_snapshot_map.get(pid)
            if snap is not None:
                versions[pid] = snap

        if versions:
            bind.execute(
                _safety_assessments.update()
                .where(_safety_assessments.c.id == assessment["id"])
                .values(ingredient_research_versions=versions)
            )


def downgrade() -> None:
    # No-op: snapshot data is dropped by the DDL downgrade of e4a9c6b2f8d1
    # which removes the research_snapshots table entirely. Stale
    # research_snapshot_id FK values on accepted-truth rows become
    # harmless dangling references in SQLite.
    pass
