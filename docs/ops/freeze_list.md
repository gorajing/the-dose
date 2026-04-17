# Phase 0 → Grind Phase Freeze List

**Status:** In force from end of Phase 0 (~mid-May 2026) through soft launch (~late November 2026, ~packet 1,000).

These interfaces are frozen during the Grind Phase. Changes require explicit checkpoint review with a documented re-work cost — see `docs/ops/matrix_revision_policy.md` for the matrix-specific cadence and the same general principle for everything else on this list.

## What is frozen

### 1. Packet schema v2

- Required fields: `support_origin`, `support_specificity`, `verification_method`, full v2 packet shape per `docs/schemas/ingredient_research_packet.schema.json`
- Validation: `src/thedose/infrastructure/validation/ingredient_research_packet.py`
- **Why frozen:** schema changes propagate to every packet, every test, every researcher's mental model. Any change costs full corpus re-validation.

### 2. Admissibility matrix

- Implementation: `src/thedose/application/admissibility.py` lines 149–162
- Six rule outcomes + INADMISSIBLE default for unknown combos
- Rule version: `ADMISSIBILITY_RULES_VERSION = "1.0"`
- **Why frozen:** the central judgment-as-mechanism artifact. Rule changes require full re-evaluation of prior packets.
- **Specific policy:** `docs/ops/matrix_revision_policy.md`

### 3. Verification gate mechanism + normalization rules

- Implementation: `docs/ops/scripts/verify_sources.py`
- Normalization: whitespace/punctuation collapse, hyphenation standardization, parenthesis normalization, case-insensitive matching
- **Why frozen:** changes to normalization mean previously-passing packets may fail or vice versa. Rerun corpus-wide on any change.

### 4. Import pipeline semantics

- Implementation: `src/thedose/application/import_ingredient_research.py`
- Locked semantics:
  - REPLACE on import (overwrite prior research payload for the ingredient)
  - Hash short-circuit (identical packet hash = no-op)
  - Atomic accepted-truth promotion via cascade
  - Prior-snapshot supersession on successful new active snapshot
  - Old sources retained as historical audit records (orphan-but-keep)
- **Why frozen:** changes to import semantics affect data lineage. Auditability depends on consistent rules across the corpus.

### 5. Research runbook

- Workflow: class-template start → production-runtime research (Sonnet by default per W2.5 calibration; Opus if calibration failed) → Opus escalation on uncertainty → verification gate → import
- Class templates: `research/templates/{class}.md`
- Slash command: `/research-ingredient`
- **Why frozen:** changing the workflow means re-training the human (Jin) on a new procedure mid-grind. That cost is rarely worth a workflow tweak.

### 6. Source verification archive contract

- Storage: Cloudflare R2, content-addressed by SHA-256 at key `archives/{sha256}.{ext}`
- Backup: `web/archives/` retained 90 days post-migration; backup tarball in secondary R2 bucket retained 90 days
- **Why frozen:** integrity of "Show Your Work" depends on the archive being authoritative. Storage migrations during the grind would mean re-verifying the corpus against the new storage.

### 7. URL slug policy

- Authoritative reference: `docs/ops/slug_policy.md`
- Slug derivation: normalized INCI name (lowercase, ASCII, hyphens)
- Alias resolution: `slug_alias` table for historical slugs and CAS lookups
- **Why frozen:** slugs are forever. Renames during the grind without alias entries break URLs. Adding aliases is fine; changing the derivation rule is not.

### 8. CLAUDE.md architecture rules

- Layer rules: `domain/` pure, `application/` no Pydantic, `infrastructure/` only with ORM/Pydantic, `cli/` for click + composition root
- Transaction ownership: `session_scope()` at CLI boundary; no `.commit()` in repos
- Database portability: `native_enum=False`, String UUIDs, tz-aware DateTime, SQLAlchemy JSON type (not Postgres ARRAY)
- **Why frozen:** these are what make pre-launch sprint Postgres migration cheap rather than catastrophic. Violating them mid-grind breaks the cliff timing.

## What is NOT frozen (free to evolve during the grind)

Things that can change without invoking the freeze process:

- Adding new packets (the whole point of the Grind Phase)
- Adding new aliases to `slug_alias` table (governance allows this)
- Adding new entries to `deferred_judgment/` (the whole point of the deferred-judgment policy)
- Bug fixes that don't change rule outcomes (e.g., fixing a typo in a CLI message)
- Documentation updates (this file, runbooks, ops docs)
- Test additions (more coverage is always welcome)
- Performance optimizations that don't change observable behavior
- Class template authoring of the deferred classes (UV filters, surfactants, fragrance, novel/actives)
- New CosIng entries flowing into the queue from acquisition pipeline

## How to unfreeze something

If something on this list genuinely needs to change during the Grind Phase:

1. Document the case in a new file at `docs/ops/freeze_amendments/YYYY-MM-DD-{item}.md`
2. Spell out: what's changing, why now (vs. waiting for soft launch + post-launch JIT queue), what the re-work cost is, who/what gets affected
3. Get explicit Jin approval (not implicit through "I assumed it was fine")
4. Execute the re-work fully before resuming research production
5. Append to the matrix revision log (or create a parallel log for non-matrix freezes)

The bias is heavily toward **wait until launch.** Most "we should change X during the grind" instincts evaporate when measured against the re-work cost.

## Related references

- `docs/ops/matrix_revision_policy.md` — matrix-specific revision process
- `deferred_judgment/README.md` — how to log edge cases without unfreezing
- Phase 0 design spec section "Frozen during grind"
- `CLAUDE.md` — layer and discipline rules referenced in item 8
