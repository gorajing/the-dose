# Slug Policy

**Status:** Frozen during the Grind Phase (see `docs/ops/freeze_list.md` item 7). Changes require the unfreeze process.

Slugs identify ingredients in URLs. Every URL is a public commitment; every broken link is an integrity failure. This doc codifies the rules that keep that commitment without locking us into early mistakes.

## The three rules

### 1. Slugs are forever

Once a URL has been published with a given slug, that slug must keep resolving to a valid ingredient page — forever. Even if the canonical name changes, even if the ingredient is renamed by regulators, even if we decide the original slug was a mistake. The old slug becomes an alias redirecting to the new canonical one.

**Never 404 a previously-published slug.**

### 2. Slugs are derived, not invented

The slug is a mechanical transformation of the INCI name:

1. Lowercase
2. Replace non-alphanumeric runs with a single hyphen (this collapses spaces, slashes, commas, periods, and other punctuation)
3. Strip leading and trailing hyphens
4. If the result is empty or starts with a digit followed by non-alphanumeric (edge case), prepend the CAS number — but this should never happen for valid INCI names

Examples:

| INCI name | Slug |
|---|---|
| `GLYCERIN` | `glycerin` |
| `CETEARYL ALCOHOL` | `cetearyl-alcohol` |
| `1,2-HEXANEDIOL` | `1-2-hexanediol` |
| `CAPRYLIC/CAPRIC TRIGLYCERIDE` | `caprylic-capric-triglyceride` |
| `ACRYLATES/C10-30 ALKYL ACRYLATE CROSSPOLYMER` | `acrylates-c10-30-alkyl-acrylate-crosspolymer` |

The existing helper `toSlug()` at `web/src/lib/packets.ts:27-32` implements this correctly and is the canonical reference. Any server-side slug derivation must match it byte-for-byte.

### 3. Aliases map historical slugs to current slugs

The `slug_alias` table holds two kinds of records:

**Historical slug aliases** — entries of the form `(historical_slug, current_slug, reason, effective_date)`. Created when:
- An INCI name officially changes (regulator-driven rename)
- A typo in a published slug needs correction (the old slug is grandfathered as an alias to the correct one)
- A common common-name is added as an additional entry point (e.g., `vitamin-e` → `tocopherol`)

**CAS number aliases** — entries of the form `(cas_number, slug)`. Let users type a CAS number into a URL and land on the right page. One row per CAS number; no retention requirement (CAS numbers themselves are stable, so the mapping doesn't churn).

### 4. 301, not 302

Redirects from historical slugs are **permanent** (HTTP 301). Search engines and bookmarks treat 301 as a canonical redirect; 302 suggests "temporarily, try again later" and keeps the old URL in indexes.

## When to add an alias

Add an alias whenever you're about to publish a URL change that would otherwise break an existing link. Specifically:

- Before renaming a slug in the DB, add the old slug as an alias to the new one.
- Before deploying a corrected slug spelling, add the old spelling as an alias.
- Before consolidating two ingredients into one record, add the losing slug as an alias to the survivor.

Never ship a slug change without simultaneously shipping the alias entry.

## When NOT to add an alias

- As a marketing decision (e.g., "add `hydrating-glycerin` as an alias because it ranks better in search"). That's URL squatting, not governance.
- For synonyms of the current name that haven't been published. If `vitamin-e-acetate` was never a published URL, adding it as an alias is speculative. Add it only if you're about to publish it, or if a user actually asks for it.
- For typos in user input. User typo handling belongs in the frontend search layer (autocomplete, "did you mean"), not in redirects.

## Forever-slug discipline during the Grind Phase

The Grind Phase produces ~1,000 packets. Each one gets a slug. Ideally, **zero of those slugs need to change before launch**. To enforce this:

- Validate each new slug against the policy before it's ever written to a packet filename.
- Catch potential issues at packet write time (e.g., `packet-info` could warn on slugs that don't match the current canonical form for the INCI).
- If a slug change is genuinely required during the grind, treat it as a freeze-list amendment per `docs/ops/freeze_list.md`.

## Table schema

From the Alembic migration at `migrations/versions/a1b2c3d4e5f7_add_slug_alias_table.py`:

```
slug_alias:
  id              String(36) PK
  historical_slug String(200) unique-indexed not null
  current_slug    String(200) indexed not null
  reason          String(500) not null
  effective_date  Date not null
  created_at      DateTime(tz) default now

cas_to_slug:
  cas_number String(20) PK
  slug       String(200) indexed not null
```

## Implementation reference

- Derivation: `web/src/lib/packets.ts:27-32` (`toSlug`)
- Middleware/proxy resolution: `web/src/proxy.ts` (added in [W4.4]); see `docs/ops/nextjs_16_notes.md` for Next.js 16 proxy conventions
- Migration: `migrations/versions/a1b2c3d4e5f7_add_slug_alias_table.py`
- Tests: `tests/integration/test_slug_aliases.py` ([W4.5])
