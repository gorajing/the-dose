"""Backfill cas_to_slug entries and obvious aliases for existing corpus.

[W4.3] — TheDose Phase 0. Walks research/*.json, populates
cas_to_slug for each packet that has a CAS number, and identifies
common-name aliases worth surfacing.

PREREQUISITE: migration a1b2c3d4e5f7 (slug_alias + cas_to_slug) must
be applied. If it isn't, run `uv run alembic upgrade head` first.

Usage:
    uv run python scripts/backfill_slug_aliases.py [--dry-run]

The --dry-run flag prints what would be inserted without touching
the DB. Default is to perform the backfill.

This script is idempotent — re-running it will not create duplicate
rows (it uses upsert-like semantics via primary key / unique index
conflicts).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, date
from pathlib import Path

from sqlalchemy import select

from thedose.infrastructure.persistence.database import session_scope


RESEARCH_DIR = Path("research")


def slugify(inci_name: str) -> str:
    """Normalize INCI name to slug per docs/ops/slug_policy.md rules.

    Matches web/src/lib/packets.ts:27-32 toSlug() byte-for-byte.
    """
    import re
    slug = inci_name.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug


# Common-name aliases that are worth surfacing even without a rename event.
# These are either (a) chemical synonyms frequently used in public search,
# or (b) vernacular names (vitamin-e, vitamin-c, etc.). Populated
# conservatively — only add an alias if the redirect would genuinely
# help a user land on the right page.
KNOWN_ALIASES = {
    # vernacular → INCI slug
    "vitamin-e": "tocopherol",
    "vitamin-b3": "niacinamide",
    "vitamin-b5": "panthenol",
    "hyaluronic-acid": "sodium-hyaluronate",
    "ha": "sodium-hyaluronate",
    # common misspellings worth redirecting
    "tocopherol-acetate": "tocopheryl-acetate",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dry-run", action="store_true", help="Print actions without writing to DB"
    )
    args = parser.parse_args()

    if not RESEARCH_DIR.exists():
        print(f"ERROR: {RESEARCH_DIR} does not exist", file=sys.stderr)
        return 1

    packets = sorted(RESEARCH_DIR.glob("*.json"))
    print(f"Scanning {len(packets)} packets in {RESEARCH_DIR}...")

    # Build the cas_to_slug candidates
    cas_candidates: dict[str, str] = {}  # cas -> slug
    inci_slugs: set[str] = set()

    for path in packets:
        data = json.loads(path.read_text())
        ingredient = data.get("ingredient", {})
        inci = ingredient.get("inci_name")
        cas = ingredient.get("cas_number")
        if not inci:
            continue
        slug = slugify(inci)
        inci_slugs.add(slug)
        if cas:
            cas_candidates[cas] = slug

    # Filter KNOWN_ALIASES to only those whose current_slug actually exists in corpus
    alias_candidates = {
        hist: cur for hist, cur in KNOWN_ALIASES.items()
        if cur in inci_slugs
    }

    print()
    print(f"  CAS → slug mappings: {len(cas_candidates)}")
    print(f"  Alias candidates (current slug in corpus): {len(alias_candidates)}")

    if args.dry_run:
        print()
        print("--- DRY RUN — no DB changes ---")
        print()
        print("CAS → slug:")
        for cas, slug in sorted(cas_candidates.items()):
            print(f"  {cas}  →  {slug}")
        print()
        print("Aliases:")
        for hist, cur in sorted(alias_candidates.items()):
            print(f"  {hist}  →  {cur}")
        return 0

    # --- Write to DB -------------------------------------------------
    # Import inside the function so the script can at least print help
    # if the migration hasn't been applied yet.
    from thedose.infrastructure.persistence.models.slug_alias import (  # noqa: F401
        CasToSlugModel,
    )
    # If the model doesn't exist yet (we write it just below when we
    # ship this script), the ImportError will be visible to the operator.

    print()
    print("Writing to DB...")

    inserted_cas = 0
    skipped_cas = 0
    inserted_alias = 0
    skipped_alias = 0

    with session_scope() as session:
        # Upsert cas_to_slug
        from sqlalchemy.exc import IntegrityError

        for cas, slug in cas_candidates.items():
            existing = session.get(CasToSlugModel, cas)
            if existing is None:
                session.add(CasToSlugModel(cas_number=cas, slug=slug))
                inserted_cas += 1
            elif existing.slug != slug:
                existing.slug = slug
                inserted_cas += 1  # counted as an update
            else:
                skipped_cas += 1

        # Upsert slug_alias
        import uuid
        from thedose.infrastructure.persistence.models.slug_alias import (
            SlugAliasModel,
        )
        for hist, cur in alias_candidates.items():
            existing = session.execute(
                select(SlugAliasModel).where(
                    SlugAliasModel.historical_slug == hist
                )
            ).scalar_one_or_none()
            if existing is None:
                session.add(
                    SlugAliasModel(
                        id=str(uuid.uuid4()),
                        historical_slug=hist,
                        current_slug=cur,
                        reason="common-name alias added during Phase 0 backfill",
                        effective_date=date.today(),
                    )
                )
                inserted_alias += 1
            else:
                skipped_alias += 1

    print()
    print(f"  CAS → slug: {inserted_cas} inserted/updated, {skipped_cas} no-op")
    print(f"  Aliases:    {inserted_alias} inserted, {skipped_alias} already present")

    # Write JSON snapshot for web/src/proxy.ts to consume. Phase 0 uses
    # file-based reads; the pre-launch sprint replaces this with direct
    # DB reads from the Next.js proxy.
    snapshot_path = Path("web/data/slug_aliases.json")
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot = {
        "slug_aliases": alias_candidates,
        "cas_to_slug": cas_candidates,
        "generated_at": str(date.today()),
    }
    snapshot_path.write_text(json.dumps(snapshot, indent=2, sort_keys=True))
    print(f"  Snapshot:   wrote {snapshot_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
