# TheDose — Phase 0 Implementation Plan

**Date:** 2026-04-16
**Pairs with:** [`2026-04-16-thedose-phase-0-design.md`](2026-04-16-thedose-phase-0-design.md) (V3, commit `0cee16f`)
**Scope:** Phase 0 only (4 weeks). The pre-launch sprint gets its own plan at trigger time, informed by 800 packets of operational data.

## How to use this plan

- Tasks are identified as `[W{n}.{m}]` (workstream n, task m). Use these IDs in commit messages and conversation references.
- Each task has: **action**, **acceptance** (how to know it's done), and **prerequisites** where they exist beyond ordering.
- Tasks within a workstream are ordered. Workstreams run in parallel per the calendar at the bottom.
- "Done" means: action complete + acceptance verified + (where applicable) committed to git.
- Anything not in this plan that comes up during execution goes into `deferred_judgment/` or a follow-up issue — **don't expand scope mid-execution.** That's the failure mode this whole approach is fighting.

## Workstream 1 — R2 archive durability

**Goal:** Eliminate single-machine data-loss risk for the 442 source archives currently in `web/archives/` (gitignored, local-only). Migrate to content-addressed R2 storage with pre-migration durability backup.

### [W1.1] Cloudflare R2 account setup

**Action:** If no Cloudflare account, create one. Enable R2 (requires payment method on file even for free tier).

**Acceptance:** Cloudflare dashboard accessible; R2 service enabled.

### [W1.2] Provision two R2 buckets

**Action:** Create two buckets:
- `thedose-archives-primary` — content-addressed primary storage
- `thedose-archives-backup` — pre-migration tarball + future periodic snapshots

Both buckets: private (no public read); object lifecycle rules off initially.

**Acceptance:** Both buckets visible in Cloudflare dashboard; can list contents (empty).

### [W1.3] Generate R2 API token

**Action:** Create R2 API token with read/write to both buckets. Save credentials to `.env` (never commit). Add `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_PRIMARY_BUCKET`, `R2_BACKUP_BUCKET` to `.env.example` as placeholders.

**Acceptance:** `.env` populated locally; `.env.example` updated and committed; `.gitignore` confirms `.env` ignored.

### [W1.4] Add boto3 dependency

**Action:** `uv add boto3` (S3-compatible client; works with R2 via custom endpoint URL). Verify in `pyproject.toml`.

**Acceptance:** `boto3` listed in pyproject.toml dependencies; `uv sync` succeeds.

### [W1.5] Pre-migration durability backup (CRITICAL — do before any mutation)

**Action:**
```bash
tar -czf /tmp/thedose-archives-pre-migration-$(date +%Y%m%d-%H%M%S).tar.gz -C web archives
sha256sum /tmp/thedose-archives-pre-migration-*.tar.gz > /tmp/thedose-archives-pre-migration.sha256
# Upload to R2 backup bucket via boto3 or rclone
# Verify upload by re-downloading and re-hashing
```

Create a Python script `scripts/r2_pre_migration_backup.py` that:
1. Tars `web/archives/`
2. Computes SHA-256 of the tarball
3. Uploads to backup bucket as `pre-migration-{timestamp}.tar.gz`
4. Re-downloads, verifies hash matches
5. Records the upload in `docs/ops/r2_migration_log.md`

**Acceptance:** Tarball in backup bucket; downloaded copy hash matches local hash; log entry committed. **No mutation of `web/archives/` until this is done.**

### [W1.6] `source_archive` table migration

**Action:** Create Alembic migration `g0a1b2c3d4e5_add_source_archive_table.py`:
```python
op.create_table(
    'source_archive',
    sa.Column('id', sa.String(36), primary_key=True),
    sa.Column('source_url', sa.String(2000), nullable=False),
    sa.Column('sha256', sa.String(64), nullable=False),
    sa.Column('fetched_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('content_type', sa.String(200), nullable=True),
    sa.Column('byte_size', sa.Integer(), nullable=False),
    sa.Column('archived_by', sa.String(100), nullable=False),  # 'verify_sources.py' / 'manual' / 'migration'
)
op.create_index('ix_source_archive_sha256', 'source_archive', ['sha256'], unique=True)
op.create_index('ix_source_archive_source_url', 'source_archive', ['source_url'])
```

Run `uv run alembic upgrade head`.

**Acceptance:** Migration applied locally; `source_archive` table exists; both indexes created.

### [W1.7] R2 client wrapper module

**Action:** Create `src/thedose/infrastructure/r2_storage.py`:
- `class R2Storage` with methods: `put_object(key, content, content_type)`, `get_object(key)`, `head_object(key)`, `list_objects(prefix)`
- Configured from environment variables (R2_*)
- S3-compatible endpoint URL: `https://{account_id}.r2.cloudflarestorage.com`
- Hash-verify on put: compute SHA-256 of content before upload, compare against object metadata after

Add corresponding interface to `application/ports/` if R2 needs port abstraction — review existing port pattern first; only abstract if used by application layer (likely not — verify_sources.py is in docs/ops/scripts/).

**Acceptance:** Module imports cleanly; round-trip test (put + get + hash-verify) passes against a test object.

### [W1.8] Migrate 442 archives to primary R2

**Action:** Create `scripts/r2_migrate_archives.py`:
1. Walk `web/archives/` recursively
2. For each file: compute SHA-256, determine content type from extension
3. Upload to primary bucket as `archives/{sha256}.{ext}`
4. Insert row into `source_archive` table: `(source_url=NULL initially, sha256, fetched_at=now(), content_type, byte_size, archived_by='migration')`
5. Re-download from R2 and re-hash to verify
6. Log progress every 25 files; record full results to `docs/ops/r2_migration_log.md`

Run script. Expect ~442 files (verify count beforehand: `find web/archives -type f | wc -l`).

**Acceptance:** All 442 files in primary bucket; `source_archive` table has 442 rows; every uploaded file's hash verified; log committed.

**Note:** `source_url` is NULL on initial migration because the local archive directory uses content-addressed paths, not URL mapping. Backfill source_url in [W1.10] after updating `verify_sources.py`.

### [W1.9] Update `verify_sources.py` to read from R2

**Action:** In `docs/ops/scripts/verify_sources.py`:
- Replace local `web/archives/` reads with R2 `get_object` calls (use the wrapper from [W1.7])
- On verification, also write any newly-fetched live content to R2 (content-addressed key) and insert into `source_archive` table with `source_url` populated
- Keep local `web/archives/` reads as fallback for the 90-day grace period (read locally first if file present, fall back to R2)

**Acceptance:** Re-running verify_sources.py against the existing 32 packets succeeds, reading from R2 (verify by temporarily renaming `web/archives/` and re-running — should still work).

### [W1.10] Backfill `source_url` on `source_archive` rows

**Action:** Run a verification pass that re-fetches each archived source and updates `source_url` in `source_archive` based on what `verify_sources.py` would have stored. Or: walk packet JSONs, map source URLs to known archive hashes, update rows.

**Acceptance:** All `source_archive` rows have `source_url` populated where mappable; orphan rows (archives whose source is no longer referenced) flagged in log.

### [W1.11] Document retention policy

**Action:** Create `docs/ops/r2_retention_policy.md`:
- Local `web/archives/` retained 90 days post-migration
- Backup tarball retained 90 days post-migration
- Both deleted only after primary-bucket integrity verified via cron (cron itself comes in pre-launch sprint)
- Source re-fetch is the tertiary fallback if both copies lost

**Acceptance:** Doc committed.

### [W1.12] Workstream 1 acceptance check

**Acceptance:** Phase 0 success criterion #1 met:
- R2 buckets live ✓
- Pre-migration tarball in backup bucket ✓
- 442 archives in primary, hash-verified ✓
- verify_sources.py reads/writes R2 ✓
- Local web/archives/ retained for 90-day grace ✓

---

## Workstream 2 — Sonnet calibration test

**Goal:** Decide whether Sonnet can produce research packets at <5% classification disagreement vs. Opus. Output: 20–30 dual-verified gold-standard packets and a recorded go/no-go decision.

### [W2.1] Select calibration sample

**Action:** Random sample 20–30 packets from `research/*.json`. Stratify across at least 4 ingredient classes (e.g., 5 glycols, 5 acids, 5 polysaccharides, 5 preservatives, optionally 5 others) to surface class-specific weaknesses.

Save sample list to `calibration/sample.json`:
```json
{
  "selected_at": "2026-04-XX",
  "sample_size": 25,
  "method": "stratified random by ingredient_class",
  "ingredients": ["glycerin", "xanthan-gum", ...]
}
```

**Acceptance:** Sample list committed; selection method documented.

### [W2.2] Sonnet research runs

**Action:** For each ingredient in the sample:
- Open a fresh Claude Code session using Sonnet 4.6
- Run `/research-ingredient {ingredient_name}` (do not reference the existing packet)
- Save the produced packet to `calibration/sonnet/{ingredient_name}.json`
- Log session metadata: tokens used, wall time, any anomalies

**Acceptance:** 20–30 Sonnet-produced packets in `calibration/sonnet/`.

### [W2.3] Opus review of Sonnet packets

**Action:** For each Sonnet packet:
- Open a fresh Claude Code session using Opus 4.7
- Provide both packets (Sonnet + original Opus-era) to Opus for comparison
- Ask for: classification disagreements (admissibility, support_origin, support_specificity), missed sources, any quality concerns
- Save Opus review to `calibration/reviews/{ingredient_name}.md`

**Acceptance:** 20–30 Opus reviews in `calibration/reviews/`.

### [W2.4] Tabulate disagreement metrics

**Action:** Create `scripts/calibration_metrics.py` that:
- Reads `calibration/sonnet/*.json`, original `research/*.json`, and `calibration/reviews/*.md`
- Counts total claims across all sample packets
- Counts disagreements per category (admissibility, support_origin, support_specificity)
- Computes disagreement rate
- Counts Sonnet-missed-sources flagged by Opus
- Outputs summary to `docs/ops/calibration_results.md`

**Acceptance:** Results doc shows: total claims, disagreements per category, missed-source count, overall disagreement rate.

### [W2.5] Calibration decision

**Action:** Apply the gate:
- Disagreement rate < 5% → **Sonnet-primary approved**. Document in `docs/ops/calibration_results.md` with explicit decision statement.
- Disagreement rate ≥ 5% → **Opus-primary** OR **hybrid by class complexity**. Document the chosen contingency.

If Sonnet-primary: copy the 20–30 sample packets to `calibration/gold-standard/` as the permanent reference. These packets are dual-verified (produced by Sonnet, reviewed by Opus, originally produced by Opus).

If Opus-primary: same gold-standard commitment, but flag in [W3] that templates will be validated via Opus instead.

**Acceptance:** Decision recorded in spec or `calibration_results.md`; gold-standard packets committed.

### [W2.6] Workstream 2 acceptance check

**Acceptance:** Phase 0 success criterion #2 met:
- 20–30 dual-verified gold-standard packets committed ✓
- Sonnet-primary go/no-go decision recorded ✓

---

## Workstream 3 — 10 class templates

**Goal:** Author 10 class templates that reduce per-packet research time 20–40% by giving the production-runtime model a structured starting point. Each template validated by producing one new corpus packet.

### [W3.1] Template structure

**Action:** Define the template schema once at `docs/ops/template_schema.md`:
- Class definition + boundaries (what's in / out)
- Common source targets (e.g., for glycols: CIR QRT entries, SCCS opinions, CosIng general inventory)
- Typical regulatory verdict patterns (e.g., glycols typically: CIR safe-as-used, CosIng general inventory, SCCS opinion if controversial)
- Known class edge cases (e.g., for glycols: butylene-glycol vs propylene-glycol concentration limits differ)
- Class-specific glossary (terms a researcher should know)
- Example packet skeleton (which fields are likely populated, which are likely null)

**Acceptance:** Schema doc committed; reviewed by Jin before authoring individual templates.

### [W3.2] Author the 10 templates

**Action:** For each class (parallelizable across days), create `research/templates/{class}.md`:

1. `glycols.md` — butylene, propylene, pentylene, 1,2-hexanediol, etc.
2. `fatty-alcohols.md` — cetyl, stearyl, cetearyl, etc.
3. `polysaccharide-thickeners.md` — xanthan, hyaluronates, carrageenan
4. `organic-acids.md` — citric, lactic, salicylic
5. `chelators.md` — EDTA, EDDS, phytic acid
6. `preservatives.md` — paraben-class, phenoxyethanol-class, benzoate-class (one template, sub-patterns for each class)
7. `silicones.md` — dimethicone, cyclomethicone
8. `emollient-esters.md` — triglycerides, palmitates
9. `humectants.md` — glycerin, sodium PCA, urea
10. `antioxidants.md` — tocopherols, ascorbates

Each template follows the schema from [W3.1]. Source the content from existing packets and known regulatory references.

**Acceptance:** 10 markdown files in `research/templates/`.

### [W3.3] Validate each template by producing one new packet

**Action:** For each template:
- Pick one ingredient from the queue that fits the class and is not yet in corpus
- Run `/research-ingredient {ingredient_name}` using the production-runtime model (Sonnet if calibration passed, Opus otherwise)
- Provide the class template as the starting context
- Confirm packet passes the verification gate (`docs/ops/scripts/verify_sources.py`)
- Import via `uv run thedose import-research {file}`

This produces 10 real corpus packets, bringing corpus from 32 → ~42.

**Acceptance:** 10 new packets imported successfully; all pass verification gate; corpus count is ~42.

### [W3.4] Document template authoring process

**Action:** Create `docs/ops/template_authoring_guide.md`:
- How to add a new class template
- How to test a template
- When to revise a template (deferred to checkpoint reviews per matrix-revision policy)
- How templates feed into the runbook

**Acceptance:** Guide committed.

### [W3.5] Document Haiku class router contract (no implementation)

**Action:** Create `docs/ops/haiku_router_spec.md`:
- Input: ingredient INCI name + maybe CAS number
- Output: class slug (matches `research/templates/{class}.md` filenames) or `unknown`
- Behavior on unknown: returns `unknown`, research proceeds without template
- Implementation deferred (Phase 0 scope is the contract, not the runner)

**Acceptance:** Contract spec committed.

### [W3.6] Workstream 3 acceptance check

**Acceptance:** Phase 0 success criterion #3 met:
- 10 templates authored at `research/templates/` ✓
- Each exercised by producing one new corpus packet ✓
- Corpus reaches ~42 ✓

---

## Workstream 4 — URL governance

**Goal:** Establish slug policy + alias table + redirect handling before public URLs accumulate. Cheap now (1 week); painful retroactively.

**Prerequisite for [W4.4]:** Read `node_modules/next/dist/docs/` first — the bundled Next.js 16 docs override training-data assumptions about middleware patterns. Allocate 0.5 day for this read.

### [W4.1] Slug policy doc

**Action:** Create `docs/ops/slug_policy.md`:
- Normalization rules: lowercase ASCII, hyphens replace spaces and slashes, no trailing/leading hyphens, no double hyphens
- Stability commitment: slugs are forever; deprecated slugs 301 to current
- Alias resolution: `historical_slug → current_slug` and `cas_number → slug`
- Deprecation rules: when an INCI name officially changes (rare), old slug stays as alias; new slug becomes primary
- Examples: 5 worked examples covering common cases

**Acceptance:** Policy doc committed.

### [W4.2] `slug_alias` table migration

**Action:** Create Alembic migration `h1b2c3d4e5f6_add_slug_alias_table.py`:
```python
op.create_table(
    'slug_alias',
    sa.Column('id', sa.String(36), primary_key=True),
    sa.Column('historical_slug', sa.String(200), nullable=False),
    sa.Column('current_slug', sa.String(200), nullable=False),
    sa.Column('reason', sa.String(500), nullable=False),
    sa.Column('effective_date', sa.Date(), nullable=False),
)
op.create_index('ix_slug_alias_historical', 'slug_alias', ['historical_slug'], unique=True)
op.create_index('ix_slug_alias_current', 'slug_alias', ['current_slug'])

op.create_table(
    'cas_to_slug',
    sa.Column('cas_number', sa.String(20), primary_key=True),
    sa.Column('slug', sa.String(200), nullable=False),
)
op.create_index('ix_cas_to_slug_slug', 'cas_to_slug', ['slug'])
```

Run `uv run alembic upgrade head`.

**Acceptance:** Migration applied; tables exist with indexes.

### [W4.3] Backfill aliases for existing 32 packets

**Action:** Walk `research/*.json`, populate `cas_to_slug` for each packet's `cas_number`. Identify any common-name variants worth aliasing (e.g., `vitamin-e` → `tocopherol`, `vitamin-c` → `ascorbic-acid`).

Create `scripts/backfill_slug_aliases.py`. Run it.

**Acceptance:** `cas_to_slug` populated for all 32 packets; common-name aliases populated where obvious.

### [W4.4] Next.js 16 proxy for alias resolution

**Prerequisite already complete:** `docs/ops/nextjs_16_notes.md` was authored as the W4 prerequisite (commit `8262604`). **Read it before starting this task.** Key takeaway: Next.js 16 renamed middleware to **proxy** — the file is `proxy.ts` (not `middleware.ts`), the function is named `proxy`, and the runtime is nodejs only.

**Action:**
- Implement at `web/src/proxy.ts` (NOT `web/src/middleware.ts` — see notes doc):
  - On request to `/ingredients/{slug}`, check if `slug` matches a `historical_slug` in alias table
  - If yes: 301 redirect to `/ingredients/{current_slug}`
  - If no: pass through
  - Also handle `/ingredients/cas/{cas_number}` → 301 to `/ingredients/{slug}` via `cas_to_slug` lookup
- Use the matcher config to scope: `export const config = { matcher: '/ingredients/:path*' }`
- For Phase 0 (still SQLite + static JSON web): proxy reads from a synced JSON snapshot at `web/data/slug_aliases.json` generated by Python at import time. Replace with DB read in pre-launch sprint.
- Reference implementation shape is in the notes doc.

**Acceptance:** Proxy handles redirects in dev; 3 manual test cases work (set up via [W4.5]); file lives at `web/src/proxy.ts` (verify Next.js 16 picks it up — the config error if it's at the wrong path is silent).

### [W4.5] Three deprecated-slug test cases

**Action:** Insert 3 test rows into `slug_alias`:
1. A real INCI rename if any exists (check ingredients with multiple common names)
2. A common typo (e.g., `tocopherol-acetate` → `tocopheryl-acetate`)
3. A common-name alias (e.g., `vitamin-e` → `tocopherol`)

Add corresponding integration tests at `tests/integration/test_slug_aliases.py`.

**Acceptance:** Tests pass; manual visit to deprecated slugs in dev redirects correctly.

### [W4.6] Workstream 4 acceptance check

**Acceptance:** Phase 0 success criterion #4 met:
- `slug_alias` table created via Alembic migration ✓
- URL middleware live in dev ✓
- 3 deprecated-slug test cases redirect correctly ✓

---

## Workstream 5 — Method freeze + deferred_judgment policy

**Goal:** Stop the "perfecting forever" loop. Document what's frozen during the grind, how edge cases are logged without re-deciding rules, and the cadence for revisiting.

### [W5.1] `deferred_judgment/` directory

**Action:**
```bash
mkdir -p deferred_judgment
cat > deferred_judgment/README.md <<'EOF'
# Deferred Judgment Log

Edge cases discovered during the grind that feel like the admissibility matrix
got something wrong. **Logged, not re-classified.** Reviewed at scheduled
checkpoints per `docs/ops/matrix_revision_policy.md`.

Add entries by copying `TEMPLATE.md` to `{packet_id}-{claim_index}.md`.
EOF
```

Create `deferred_judgment/TEMPLATE.md`:
```markdown
---
packet: <packet-id>
claim_index: <n>
matrix_classification: <current admissibility outcome>
reviewer_suggestion: <what felt wrong>
created_at: <YYYY-MM-DD>
---

<free-form reasoning>
```

Add `deferred_judgment/.gitkeep` to keep the directory in git.

**Acceptance:** Directory exists with README and TEMPLATE; visible in git.

### [W5.2] Matrix-revision policy doc

**Action:** Create `docs/ops/matrix_revision_policy.md`:

Content:
- The matrix is frozen during the grind. Six rule outcomes + INADMISSIBLE default.
- Edge cases logged to `deferred_judgment/`, not re-classified.
- Tiered review cadence:
  - 0–500 packets: review every 50
  - 500–5,000: every 250
  - 5,000+: every 1,000
- At each checkpoint:
  - Pattern across deferred entries → matrix change → mandatory full re-verification of all affected prior packets
  - No pattern → acknowledge in log, continue
  - Ambiguous → defer to next checkpoint
- Forcing function: re-verification cost makes rule changes deliberate.

**Acceptance:** Policy doc committed.

### [W5.3] Freeze list doc

**Action:** Create `docs/ops/freeze_list.md` enumerating what's frozen between end of Phase 0 and packet 1,000:
- Packet schema v2 (`support_origin`, `support_specificity`, `verification_method`)
- Admissibility matrix (`application/admissibility.py:149-162`)
- Verification gate mechanism + normalization (`docs/ops/scripts/verify_sources.py`)
- Import pipeline semantics (REPLACE, hash short-circuit, atomic accepted-truth promotion)
- Research runbook (class-template start → production-runtime research → verification gate → import)

**Acceptance:** Doc committed; cross-referenced from spec.

### [W5.4] Update CLAUDE.md if needed

**Action:** Add a brief note to `CLAUDE.md` referencing the freeze list and matrix-revision policy. Don't duplicate content; just point at the docs.

**Acceptance:** CLAUDE.md updated; reference clear.

### [W5.5] Workstream 5 acceptance check

**Acceptance:** Phase 0 success criterion #5 met:
- `deferred_judgment/` directory exists with template ✓
- `matrix_revision_policy.md` committed ✓
- Freeze list documented ✓

---

## Phase 0 readiness smoke test (Week 4)

**Goal:** Exercise the 5 Phase 0 deliverables end-to-end before declaring Phase 0 complete and starting the Grind Phase.

### [S.1] Pick a fresh smoke-test ingredient

**Action:** Select an ingredient from the queue that:
- Is not yet in corpus
- Fits one of the 10 class templates from [W3]
- Has known sources (CIR, CosIng, etc.) so verification has something to bite on

Document the choice in `docs/ops/phase0_smoke_results.md`.

**Acceptance:** Smoke test ingredient selected and recorded.

### [S.2] Class routing (manual stand-in for Haiku router)

**Action:** Manually classify the ingredient → pick the appropriate template. Document the routing decision (in production this would be Haiku-driven; for smoke test, manual is fine).

**Acceptance:** Template selected; recorded in smoke results doc.

### [S.3] Production research run

**Action:** Open Claude Code session, run `/research-ingredient {ingredient}` using the chosen template as starting context. Save the produced packet.

**Acceptance:** Packet produced; saved to `research/{ingredient}.json`.

### [S.4] Verification gate

**Action:** Run `python docs/ops/scripts/verify_sources.py --packet research/{ingredient}.json`. Confirm it reads sources from R2 (newly fetched) and writes them content-addressed.

**Acceptance:** Packet passes verification gate; new sources stored in R2; `source_archive` rows added.

### [S.5] Import to corpus

**Action:** `uv run thedose import-research research/{ingredient}.json`

**Acceptance:** Import succeeds; corpus count increments.

### [S.6] URL alias resolution check

**Action:** In the dev web app, visit a deprecated slug from [W4.5] test cases. Confirm 301 redirect. Then visit `/ingredients/cas/{cas_number}` and confirm CAS-to-slug redirect.

**Acceptance:** Both redirects work in dev.

### [S.7] Deferred judgment entry

**Action:** Create a sample `deferred_judgment/{packet_id}-0.md` entry as a smoke check (you can pick a claim from the smoke-test packet that has any ambiguity, or create a synthetic one and label it `smoke_test: true`). Verify the file structure matches the template.

**Acceptance:** Entry created and structurally valid.

### [S.8] Document smoke results

**Action:** In `docs/ops/phase0_smoke_results.md`, record:
- Ingredient chosen
- Template used
- Verification gate outcome
- R2 storage confirmation (sha256 of stored objects)
- Import outcome
- URL redirect test results
- Deferred judgment file path
- Overall pass/fail

**Acceptance:** Results doc committed.

### [S.9] Phase 0 readiness gate

**Acceptance:** Phase 0 success criterion #6 met:
- All 5 Phase 0 items exercised end-to-end ✓
- Phase 0 readiness gate passes ✓

If any step fails: do not start the Grind Phase. Root-cause and resolve before declaring Phase 0 complete.

---

## Calendar

### Phase 0 Week 1

| Workstream | Tasks |
|---|---|
| 1 — R2 | [W1.1] account, [W1.2] buckets, [W1.3] tokens, [W1.4] boto3 |
| 2 — Calibration | [W2.1] sample, [W2.2] Sonnet runs, [W2.3] Opus reviews |
| 4 — Next.js docs read | Read `node_modules/next/dist/docs/`, document deviations in `docs/ops/nextjs_16_notes.md` |
| 5 — Method freeze | [W5.2] policy doc draft, [W5.3] freeze list draft |

### Phase 0 Week 2

| Workstream | Tasks |
|---|---|
| 1 — R2 | [W1.5] **PRE-MIGRATION BACKUP FIRST**, [W1.6] migration, [W1.7] R2 wrapper, [W1.8] migrate archives, [W1.9] update verify_sources, [W1.10] backfill, [W1.11] retention doc |
| 2 — Calibration | [W2.4] metrics, [W2.5] decision (gate fires here) |
| 3 — Templates | [W3.1] schema, [W3.2] templates 1–3 (glycols, fatty alcohols, polysaccharides) |
| 5 — Method freeze | [W5.1] deferred_judgment dir |

### Phase 0 Week 3

| Workstream | Tasks |
|---|---|
| 3 — Templates | [W3.2] templates 4–7 (acids, chelators, preservatives, silicones), [W3.3] validate via packet for each |
| 4 — URL governance | [W4.1] slug policy, [W4.2] migration, [W4.3] backfill, [W4.4] middleware (Next.js 16 docs informed), [W4.5] test cases |
| 5 — Method freeze | [W5.4] CLAUDE.md update |

### Phase 0 Week 4

| Workstream | Tasks |
|---|---|
| 3 — Templates | [W3.2] templates 8–10 (esters, humectants, antioxidants), [W3.3] validate, [W3.4] authoring guide, [W3.5] router contract spec |
| 5 — Method freeze | [W5.3] freeze list final commit, [W5.5] acceptance |
| Smoke test | [S.1]–[S.9] end-to-end exercise |
| Grind Phase | First tranche of 50 packets kicked off after smoke gate passes |

## Critical gates

1. **Week 2 calibration gate** ([W2.5]) — Sonnet-primary go/no-go decision recorded.
2. **Week 4 Phase 0 readiness gate** ([S.9]) — smoke test passes; Grind Phase commits.

## Things that will probably go wrong (and what to do)

- **Cloudflare R2 setup snags** — billing/account verification can take a day. Start [W1.1]–[W1.3] immediately on Day 1 so any waiting overlaps with [W2] calibration work.
- **Sonnet calibration produces unexpected disagreement patterns** — log full Opus review notes; if disagreement clusters in a specific class, consider class-routed model selection rather than blanket Opus-primary.
- **Next.js 16 middleware patterns differ materially from training data** — `nextjs_16_notes.md` is the authoritative reference; update it as you discover deviations. If middleware is fundamentally different, allocate +1 day to [W4.4] and report.
- **R2 hash mismatch on a migrated archive** — do not delete the local copy; flag the file for re-fetch from source URL; record in `docs/ops/r2_migration_log.md`.
- **Class template authoring takes longer than budgeted** — drop to 8 templates if needed (cover ~70% of corpus instead of ~80%); defer the lowest-frequency 2 to early Grind Phase. Do NOT skip [W3.3] validation runs.
- **Smoke test fails** — extend Phase 0 by 1 week. Do not start Grind Phase on a system that doesn't pass its own smoke test.

## After Phase 0

When all 6 Phase 0 success criteria are met and the smoke gate passes:

1. Commit `docs/ops/phase0_complete.md` declaring Phase 0 done with the gate timestamp.
2. Tag the commit: `git tag phase0-complete`
3. Push the branch (long-overdue) — Phase 0 work is now real, not just planning.
4. Begin first Grind Phase tranche of 50 packets.
5. Pre-launch sprint trigger: when corpus hits packet 800 (~mid-September 2026), pause and write the pre-launch sprint plan as a separate spec + plan pair, informed by the operational data accumulated to that point.

The pre-launch sprint plan is **not written now**. Writing it now would mean designing migrations against guesses; writing it at packet 800 means designing against 800 packets of operational reality.
