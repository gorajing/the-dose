"""add FTS5 search indexes

Revision ID: c7d9e3f5a8b2
Revises: b5c8d2e4f6a1
Create Date: 2026-04-11 00:00:00.000000

Tranche 2 step 4 from
``docs/specs/2026-04-10-claim-admissibility-and-research-snapshots-design.md``.

Creates SQLite FTS5 virtual tables for full-text search over
ingredients, sources, and research queue entries. Each FTS table
is kept in sync via INSERT/UPDATE/DELETE triggers on the source
table. Existing rows are backfilled on migration.

FTS5 is built into Python's bundled SQLite (3.9+). No extension
loading is required.
"""
from typing import Sequence, Union

from alembic import op
from sqlalchemy import text

# revision identifiers, used by Alembic.
revision: str = 'c7d9e3f5a8b2'
down_revision: Union[str, None] = 'b5c8d2e4f6a1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()

    # ------------------------------------------------------------------ #
    # ingredients_fts: inci_name, cas_number, common_names (flattened)
    # ------------------------------------------------------------------ #
    conn.execute(text("""
        CREATE VIRTUAL TABLE IF NOT EXISTS ingredients_fts
        USING fts5(
            ingredient_id UNINDEXED,
            inci_name,
            cas_number,
            common_names
        )
    """))

    # Populate from existing rows.
    conn.execute(text("""
        INSERT INTO ingredients_fts(ingredient_id, inci_name, cas_number, common_names)
        SELECT
            id,
            inci_name,
            COALESCE(cas_number, ''),
            COALESCE(
                (SELECT GROUP_CONCAT(value, ' ')
                 FROM json_each(ingredients.common_names)),
                ''
            )
        FROM ingredients
    """))

    # Sync triggers.
    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS ingredients_fts_insert
        AFTER INSERT ON ingredients
        BEGIN
            INSERT INTO ingredients_fts(ingredient_id, inci_name, cas_number, common_names)
            VALUES (
                NEW.id,
                NEW.inci_name,
                COALESCE(NEW.cas_number, ''),
                COALESCE(
                    (SELECT GROUP_CONCAT(value, ' ')
                     FROM json_each(NEW.common_names)),
                    ''
                )
            );
        END
    """))

    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS ingredients_fts_update
        AFTER UPDATE ON ingredients
        BEGIN
            DELETE FROM ingredients_fts WHERE ingredient_id = OLD.id;
            INSERT INTO ingredients_fts(ingredient_id, inci_name, cas_number, common_names)
            VALUES (
                NEW.id,
                NEW.inci_name,
                COALESCE(NEW.cas_number, ''),
                COALESCE(
                    (SELECT GROUP_CONCAT(value, ' ')
                     FROM json_each(NEW.common_names)),
                    ''
                )
            );
        END
    """))

    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS ingredients_fts_delete
        AFTER DELETE ON ingredients
        BEGIN
            DELETE FROM ingredients_fts WHERE ingredient_id = OLD.id;
        END
    """))

    # ------------------------------------------------------------------ #
    # sources_fts: title, url
    # ------------------------------------------------------------------ #
    conn.execute(text("""
        CREATE VIRTUAL TABLE IF NOT EXISTS sources_fts
        USING fts5(
            source_id UNINDEXED,
            title,
            url
        )
    """))

    conn.execute(text("""
        INSERT INTO sources_fts(source_id, title, url)
        SELECT id, title, url FROM sources
    """))

    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS sources_fts_insert
        AFTER INSERT ON sources
        BEGIN
            INSERT INTO sources_fts(source_id, title, url)
            VALUES (NEW.id, NEW.title, NEW.url);
        END
    """))

    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS sources_fts_update
        AFTER UPDATE ON sources
        BEGIN
            DELETE FROM sources_fts WHERE source_id = OLD.id;
            INSERT INTO sources_fts(source_id, title, url)
            VALUES (NEW.id, NEW.title, NEW.url);
        END
    """))

    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS sources_fts_delete
        AFTER DELETE ON sources
        BEGIN
            DELETE FROM sources_fts WHERE source_id = OLD.id;
        END
    """))

    # ------------------------------------------------------------------ #
    # research_queue_fts: blocked_on, failure_reason
    # ------------------------------------------------------------------ #
    conn.execute(text("""
        CREATE VIRTUAL TABLE IF NOT EXISTS research_queue_fts
        USING fts5(
            queue_id UNINDEXED,
            ingredient_id UNINDEXED,
            blocked_on,
            failure_reason
        )
    """))

    conn.execute(text("""
        INSERT INTO research_queue_fts(queue_id, ingredient_id, blocked_on, failure_reason)
        SELECT
            id,
            ingredient_id,
            COALESCE(blocked_on, ''),
            COALESCE(failure_reason, '')
        FROM research_queue
    """))

    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS research_queue_fts_insert
        AFTER INSERT ON research_queue
        BEGIN
            INSERT INTO research_queue_fts(queue_id, ingredient_id, blocked_on, failure_reason)
            VALUES (
                NEW.id,
                NEW.ingredient_id,
                COALESCE(NEW.blocked_on, ''),
                COALESCE(NEW.failure_reason, '')
            );
        END
    """))

    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS research_queue_fts_update
        AFTER UPDATE ON research_queue
        BEGIN
            DELETE FROM research_queue_fts WHERE queue_id = OLD.id;
            INSERT INTO research_queue_fts(queue_id, ingredient_id, blocked_on, failure_reason)
            VALUES (
                NEW.id,
                NEW.ingredient_id,
                COALESCE(NEW.blocked_on, ''),
                COALESCE(NEW.failure_reason, '')
            );
        END
    """))

    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS research_queue_fts_delete
        AFTER DELETE ON research_queue
        BEGIN
            DELETE FROM research_queue_fts WHERE queue_id = OLD.id;
        END
    """))


def downgrade() -> None:
    conn = op.get_bind()

    # Drop triggers first, then virtual tables.
    for trigger in [
        'ingredients_fts_insert', 'ingredients_fts_update', 'ingredients_fts_delete',
        'sources_fts_insert', 'sources_fts_update', 'sources_fts_delete',
        'research_queue_fts_insert', 'research_queue_fts_update', 'research_queue_fts_delete',
    ]:
        conn.execute(text(f"DROP TRIGGER IF EXISTS {trigger}"))

    conn.execute(text("DROP TABLE IF EXISTS ingredients_fts"))
    conn.execute(text("DROP TABLE IF EXISTS sources_fts"))
    conn.execute(text("DROP TABLE IF EXISTS research_queue_fts"))
