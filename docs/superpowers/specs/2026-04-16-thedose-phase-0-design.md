# TheDose — Phase 0 Design (V3): Lean Foundation + Planned Pre-Launch Sprint

**Date:** 2026-04-16
**Status:** Approved design.
**Branches:** current `claim-admissibility-tranche-1` → new `phase-0-foundation` for implementation.
**Supersedes:** V1 and V2 of this spec (V1 contained baseline errors; V2 had over-scoped Phase 0). Both replaced before publication. See "Spec evolution" appendix.

## Repo state as of 2026-04-16 (baseline freeze)

This section captures what exists in the repo on the day this spec was authored. Implementation scopes against this snapshot, not memory.

**Stack & versions** (from `pyproject.toml`, `web/package.json`):
- Python ≥3.12 (CLAUDE.md mentions 3.14; pyproject.toml is authoritative)
- SQLAlchemy 2.0, Alembic 1.13+, Pydantic 2.0, click 8.1, httpx 0.27, pymupdf 1.27
- Next.js **16.2.4**, React **19.2.4** — `web/AGENTS.md` warns: *"This is NOT the Next.js you know... read the relevant guide in `node_modules/next/dist/docs/` before writing any code."* Web-architecture decisions are provisional pending bundled-docs verification.

**Corpus state:**
- **32 research packets** in `research/*.json` (schema v2.0)
- **All 32 pass the source verification gate** as of commit `87fd8b0`
- **442 source-archive files** in `web/archives/` (89 MB, nested SHA-prefix directories) — **gitignored** at `web/.gitignore:42`, **local-only**, no remote durability
- 1,157-INCI deck-derived queue in DB

**Migrations applied** (`migrations/versions/`): initial schema, backfill_legacy_snapshots, research_queue table, FTS5 search indexes + sync triggers, tranche-3 policy columns, claim-admissibility tranche-1 scaffolding, last_verified rename.

**Already-built CLI surface** (`src/thedose/cli/__main__.py`):
- `intake-product`, `import-research`, `readiness`, `assess`
- `batch-import-research` with `--allow-v1` and JSON output
- `override-claim` with reason codes
- `rebuild-accepted`, `verify-projection` (drift detection)
- `queue` group: `list`, `priority`, `blockers`, `stats`, `run`, `reprioritize`, `refresh-stale`
- `search` (FTS over ingredients / sources / queue)
- `audit`, `benchmark`, `dry-run`, `compare-artifacts`, `packet-info`

**Already-built application use cases** (`src/thedose/application/`):
- `import_ingredient_research.py` (878 lines — full importer)
- `assess_product.py` (374 lines — product-level safety assessment)
- `admissibility.py` (396 lines — rule matrix + projection + promotion)
- `queue_policy.py` (typed `BlockerReason` taxonomy + priority calculation)
- `verify_projection.py`, `corpus_audit.py`, `benchmark.py`, `backfill.py`, `intake_product.py`, `override_claim.py`, `readiness.py`

**Scoring engine** (`src/thedose/domain/scoring/engine.py`): Fully implemented 250-line `assess_product()` runs all 5 dimensions, synthesizes tier + confidence, emits flags. Algorithm version `"1.0"`.

**Web app** (`web/`):
- Next.js 16 App Router, static generation
- Reads `web/data/*.json` synced from `../research/` via `npm run sync-packets` prebuild (scripted full-overwrite per build)
- Reads `web/verification.json` for verification status
- **Verification UI fully wired**: `web/src/lib/packets.ts:112-145` + `web/src/app/ingredients/[slug]/page.tsx:247-274, 401-413` render verification label, per-source SHA-256, freshness footer

**Verification gate** (`docs/ops/scripts/verify_sources.py`):
- Mechanical traceability scanner; archive-first with live-fetch fallback
- Writes static `web/verification.json`
- Runs on-demand (no scheduled re-verification)

**Architecture discipline** (verified by grep): No Pydantic in `domain/` or `application/`. `session.commit()` only in `infrastructure/persistence/database.py`. 12 integration tests covering batch-import, FTS5, override, queue-run, session atomicity, projection verification.

**Prior specs** in `docs/specs/`: foundation design (2026-04-05), packet-based research pipeline (2026-04-09), claim admissibility + research snapshots (2026-04-10).

## Terminology

| Term | Meaning |
|---|---|
| **Foundation** (project memory's "Phase 1") | Prior work: packet pipeline, admissibility matrix, verification gate, operational CLI. Already built. |
| **Phase 0** (this spec) | 4-week lean architectural prep: durability, throughput unlock, retroactive-pain prevention. |
| **Grind Phase** | ~5.3 months calendar (research from packet ~42 → ~1,000, with a 4-week pause for the pre-launch sprint at packet 800). Method frozen; rhythm prioritized. |
| **Pre-launch sprint** | 4-week focused architectural sprint at packet ~800, inside the Grind Phase, that bundles the launch-cliff work (Postgres, DB-backed web, verification cron, UX polish). |
| **Scale Phase** | Post-launch continued research toward 10,000 ("relevant CosIng"), ~4 years. |
| **Reference Phase** | Long-arc push toward 30,000+ (beyond 2030). |

## Context

TheDose is a science-based directory of cosmetic ingredients with "Show Your Work" receipts — every safety claim traces to a verified primary source. The foundation is operationally mature (see baseline) but runs on infrastructure sized for the current 32 packets, not the long-term target.

Long-term target: **~30,000 ingredients**. Launch threshold: **1,000 packets**. Intermediate target: **10,000 "relevant CosIng"** over ~4 years.

At current throughput (~10/week) the 30K target is unreachable in any reasonable timeframe. The sequence below re-engineers per-packet Claude usage to make 10/day sustainable, locks the production system so iteration on *method* stops interrupting iteration on *corpus*, and times architectural investments to operational reality rather than pre-emptive defense against problems that don't yet exist.

## Operating constraints

- **Solo with Claude Code.** Jin + Claude Code is the entire team. No contractors, no hires.
- **Max 20x subscription.** Claude API is flat-rate; quota is the binding constraint, not dollars.
- **Architecture discipline preserved.** CLAUDE.md layer rules hold: Pydantic at infrastructure boundary; transactions at CLI boundary; no `.commit()` in repos.
- **Integrity-first, scoped:** *No automated judgment on research claims* — admissibility, evidence tiers, safety verdicts. Operational triage (drift categorization, queue priority, source metadata extraction) may be bucketed by model; classifications log to a review queue; **no triage state is terminal without human acknowledgment.**
- **"Show Your Work" is the moat.** Every claim traces to a verified source; verification artifacts are content-addressed.

## Target shape

| Milestone | Packet count | Target timeframe |
|---|---|---|
| Phase 0 complete | ~42 in corpus (+ 20–30 calibration reference packets) | mid-May 2026 (+4 weeks) |
| Pre-launch sprint trigger | ~800 | late September 2026 |
| Pre-launch sprint complete (research paused) | ~800 | late October 2026 |
| Soft launch | 1,000 | **late November 2026** (Q4 2026) |
| "Relevant CosIng" coverage | 10,000 | ~2030 (Scale Phase) |
| Long-arc vision | 30,000+ | ~2034+ (Reference Phase) |

Throughput target: **10 packets/day weekday average** (≈50/week, 2,500/year).

**Grind Phase calendar (with explicit research pause during sprint):**
- Phase 0 produces ~10 template-validation packets → corpus reaches ~42
- Grind from 42 → 800 = 758 packets ÷ 50/week = ~15 weeks (3.5 months)
- Pre-launch sprint = 4 weeks, **research paused** (solo with Claude Code can't split heavy infra work + research)
- Grind from 800 → 1,000 = 200 packets ÷ 50/week = 4 weeks
- **Total Grind Phase calendar: ~23 weeks (~5.3 months)**

The research-pauses-during-sprint commitment is deliberate. Splitting attention across Postgres migration + DB-web rebuild + research production reliably degrades both. Cleaner to take the calendar hit and produce both well.

## Phase 0 objectives

Phase 0 is **4 weeks** of architectural work. Three objectives:

1. **Eliminate single-machine data-loss risk.** R2-backed content-addressed archives.
2. **Unlock 10/day throughput.** Class templates + Sonnet calibration.
3. **Prevent retroactive launch pain.** URL governance now (cheap), not after public links accumulate (painful).

Plus: **freeze the method** so the Grind Phase doesn't spend cycles re-deciding admissibility rules, schema choices, or verification policy.

What Phase 0 explicitly does NOT do: build infrastructure for problems that won't exist until packet 5K+. Those move to the planned pre-launch sprint and post-launch JIT queue.

## Phase 0 workstreams (5 items, 4 weeks)

### 1. R2 archive durability

**Why now:** 442 archives are local-only (`web/.gitignore:42`). One disk failure damages the mission. This is the only Phase 0 item that is purely defensive — and the only one that has *actual current downside* if deferred.

**Scope:**
- Provision Cloudflare R2 (primary bucket + secondary backup bucket)
- **Pre-migration durability step:** tar `web/archives/` → upload to backup bucket as immutable durability copy *before any mutation*
- Storage key pattern: `archives/{sha256}.{ext}`
- New `source_archive` table: `(source_url, sha256, fetched_at, content_type, byte_size, archived_by)`
- Migrate 442 archives to primary R2, hash-verifying each
- Update `verify_sources.py` to read/write R2
- Local `web/archives/` retained for 90 days post-migration as recovery insurance
- Backup tarball retained 90 days, then deleted only after primary-bucket integrity verified
- Tertiary fallback documented: source re-fetch from original URLs

**Cost:** ~$0–10/mo at current scale, ~$10–40/mo at 30K.

**Timeline:** Week 1 setup; Week 2 migration + verify.

### 2. Sonnet calibration test

**Why now:** Gates the model-triad decision that affects every subsequent throughput choice (caching strategy, template design, agent pattern).

**Scope:**
1. Select 20–30 already-completed Opus-era packets from current corpus
2. Re-run research on same ingredients via Sonnet (fresh, no prior packet reference)
3. Have Opus review each Sonnet-produced packet
4. Measure:
   - Classification disagreement rate (admissibility, `support_origin`, `support_specificity`)
   - Missed-source rate
   - Rejection-rate delta vs. Opus-era baseline (current dry-run SLO: 5%)

**Gate:** Opus-Sonnet classification disagreement `< 5%` → Sonnet-primary approved. `≥ 5%` → either Opus-primary (with throughput recalibration) or hybrid routing by class complexity.

**Output artifact:** 20–30 dual-verified gold-standard packets, committed as permanent calibration reference.

**Timeline:** Week 1 (parallel with R2 setup).

### 3. Class templates (10)

**Why now:** Load-bearing for 10/day throughput. Without templates, throughput stays at ~10/week.

**Note on output:** Each template is validated by producing one new packet using it as starting point. **These 10 packets are real corpus additions** (real ingredients picked from the queue, real verification, real archival). They count toward the 1,000 launch threshold. Phase 0 ends with ~42 packets in corpus, not 32.

**First 10 templates:**
1. Glycols (butylene, propylene, pentylene, 1,2-hexanediol…)
2. Fatty alcohols (cetyl, stearyl, cetearyl…)
3. Polysaccharide thickeners (xanthan, hyaluronates, carrageenan…)
4. Organic acids (citric, lactic, salicylic…)
5. Chelators (EDTA, EDDS, phytic acid…)
6. Preservatives (paraben-class, phenoxyethanol-class, benzoate-class)
7. Silicones (dimethicone, cyclomethicone…)
8. Emollient esters (triglycerides, palmitates…)
9. Humectants (glycerin, sodium PCA, urea…)
10. Antioxidants (tocopherols, ascorbates…)

**Deferred to later phases:** UV filters, surfactants, fragrance components, novel/actives.

**Scope:**
- Template content: starting source targets, common citations, typical regulatory verdicts, known class edge cases, glossary of class-specific terms
- Storage: `research/templates/{class}.md` (markdown with embedded JSON structure blocks)
- Each template tested by producing one new packet via Sonnet using the template as starting point
- Accessed by Haiku class router at research-task start

**Timeline:** Weeks 2–4 (one template per 1–2 days; parallelizable; final week buffers any overruns).

### 4. URL governance

**Why now:** Cheap insurance against retroactive pain. Once public links exist, broken slugs hurt; before public, governance is a paperwork exercise. The asymmetry strongly favors doing this before launch.

**Scope:**
- Slug policy doc committed: normalized INCI (lowercase, ASCII, hyphens), stable forever
- `slug_alias` table (Alembic migration on existing SQLite — Postgres migration in pre-launch sprint will carry it forward): `(historical_slug, current_slug, reason, effective_date)` + `(cas_number, slug)` for CAS lookups
- 301 redirect handling in Next.js middleware (verify pattern against bundled Next.js 16 docs)
- 3 deprecated-slug test cases exercising the alias resolution

**Timeline:** Week 3 (after R2 + calibration done; before templates final batch).

### 5. Method freeze + deferred_judgment policy

**Why now:** The whole point of Phase 0. Stops the "perfecting forever" loop that has been the actual throughput bottleneck.

**Scope:**
- `deferred_judgment/` directory created with template:
  ```
  ---
  packet: <id>
  claim_index: <n>
  matrix_classification: <current>
  reviewer_suggestion: <what felt wrong>
  ---
  <free-form reasoning>
  ```
- Matrix-revision policy documented in `docs/ops/matrix_revision_policy.md`
  - Frozen during grind
  - Edge cases logged, not re-classified
  - Tiered review cadence: every 50 packets (0–500), every 250 (500–5K), every 1000 (5K+)
  - Mandatory full re-verification of affected prior packets on any rule change
- Freeze list documented (what stays unchanged through packet 1,000):
  - Packet schema v2 (`support_origin`, `support_specificity`, `verification_method`)
  - Admissibility matrix — six rule outcomes + conservative INADMISSIBLE default (`application/admissibility.py:149-162`)
  - Verification gate mechanism + normalization rules
  - Import pipeline semantics — REPLACE, hash short-circuit, atomic accepted-truth promotion
  - Research runbook — class-template start → Sonnet research → Opus escalation-on-uncertainty → verification gate → import

**Timeline:** Week 1 draft, Week 4 final commit (after templates exist to reference).

## Pre-launch sprint (4 weeks at packet ~800)

Triggered by hitting **packet 800** (≈4 months into Grind Phase). Bundles the launch-cliff infrastructure work into one focused window with 800 packets of operational data informing decisions.

**Pre-commit:** scope is fixed at four items below. Adding scope at trigger-time is the failure mode that turned V1's Phase 0 from 3 weeks into 8.

### A. Postgres migration (Weeks 1–2 of sprint)

- Add `psycopg2-binary`, configure Postgres-only connection
- Local dev + CI run against ephemeral Postgres in Docker
- All 7+ Alembic migrations against Postgres; resolve JSON → JSONB divergences
- **Port SQLite FTS5 to Postgres FTS** — `tsvector` columns + `tsvector_update_trigger` per indexed table; preserve `infrastructure/search.py` external API; existing 12 FTS-related integration tests must pass
- One-shot data migration script: SQLite → Neon (~800 packets + queue + sources + snapshots)
- Deploy production Postgres on Neon (Scale plan; reassess at 10K)
- SQLite removed from code after migration verified

### B. DB-backed web rebuild (Weeks 2–3 of sprint)

- Next.js queries Postgres for ingredient data (Drizzle or raw SQL — implementation choice in plan)
- ISR with tag-based revalidation; `revalidateTag(slug)` fired via webhook from Python import command
- Paginated homepage (replaces flat list); virtualized at 10K+
- Verification UI preservation — DB-sourced data, same render
- Remove `npm run sync-packets` prebuild step
- Remove static `verification.json` (replaced by DB-backed queries)
- `slug_alias` table from Phase 0 carries through; middleware redirects continue working

### C. Verification cron + drift_flagged lifecycle (Week 3 of sprint)

- `verification_runs` table: `(packet_id, run_at, status, source_hashes_jsonb, diff_notes)`
- `source_freshness` table: `(source_url, last_verified_at, content_hash, drift_flag)`
- Add `drift_flagged` to `packet_lifecycle` status set; expose in `queue list --status drift_flagged`
- Scheduled re-verification cron: nightly batch re-verifies oldest N packets; freshness target = every source re-checked within 90 days
- Drift detection: re-fetched hash ≠ stored hash → packet → `drift_flagged` → entered into review queue
- Haiku classifies drift: `cosmetic` / `substantive` / `breaking` — all classifications **logged to review queue, not auto-resolved**

### D. CosIng acquisition (parallel during sprint, async)

**Why here, not earlier:** Current 1,157-INCI deck-derived queue gives only ~3 weeks of buffer past 1,000 packets at target rate. Acquisition must resolve before that buffer runs out, so the sprint trigger doubles as the CosIng kickoff.

**Scope (four-track parallel):**

1. **EU Open Data Portal check** (2 hrs): bulk CosIng exports — free jackpot if it exists
2. **EU Commission FOI request** (4 hrs to file, 4–12 wk response): long-timeline insurance
3. **Playwright scraper** (3–5 days dev): respectful scraper; cached output; quarterly drift re-scrape — fits inside sprint window
4. **Commercial vendor quote** (1 day to solicit): SpecialChem / ChemSec / cosmetic-data vendors. **Vendor budget ceiling: $5,000 one-time, no ongoing subscription.** Used only if Tracks 1–3 fail or are blocked by ToS.

**Resolution gate:** by sprint Week 3, one of Tracks 1–3 has succeeded, OR vendor budget approved, OR scope reduced to demand-driven (3K–8K ceiling) if all four paths blocked.

**Track 4 only is post-launch fallback** — if all three cheap tracks complete or are pending past launch, Track 4 stays in JIT queue.

### E. UX polish + launch readiness (Weeks 3–4 of sprint)

- Design audit (consistency, hierarchy, "Show Your Work" feel)
- Mobile responsive testing (real devices, not just emulated)
- Accessibility check (WCAG 2.1 AA baseline: keyboard nav, screen reader, color contrast)
- Performance budget (LCP < 2.5s, CLS < 0.1, TBT < 200ms — measure on representative device/network)
- Launch readiness checklist:
  - SSL / domain configured
  - Error monitoring (Sentry free tier)
  - Basic analytics (Plausible or similar — privacy-first; no surveillance)
  - 404 / 500 pages
  - Robots.txt + sitemap
  - Backup strategy verified
  - Rollback plan documented

## Post-launch just-in-time queue

These items come off the queue when their trigger fires. None block launch.

| Item | Trigger | Estimated effort |
|---|---|---|
| **CosIng vendor procurement (Track 4 only)** | Pre-launch sprint Tracks 1–3 all blocked or pending past launch | $5K cap + 1 wk |
| **Faceted filters / comparison pages** | User feedback shows demand or coverage exceeds 3K | 2–3 weeks |
| **Product-level analyzer UI** | Wire `assess_product.py` to web; NaOH split-CIR-finding test case as acceptance | Scale Phase |
| **Human override UI** | Override volume exceeds CLI tolerance | Scale Phase |
| **Agent orchestration** | Throughput plateau requires parallelism beyond solo + templates | Scale Phase |
| **Postgres FTS → Typesense or similar** | Search latency breaches budget at 10K+ | If needed |
| **API layer** | **Never** — explicitly ruled out by principle | — |

## Model triad strategy

| Model | Role | Use cases |
|---|---|---|
| **Haiku** | Glue | Class routing, drift triage categorization (post-launch), source metadata extraction, frontend search assist |
| **Sonnet** (primary) | Body | Research production, PDF reading, packet drafting, schema-structured output |
| **Opus** | Judgment | Review passes, QC escalation, gold-standard verification, admissibility edge cases |

**All three share the Max 20x quota pool.** Haiku used only where speed materially changes session flow.

## Cost envelope

**Phase 0 one-time:** ~$0–50 (R2 setup is API-key + minor storage; no vendor procurement in Phase 0).

**Pre-launch sprint one-time:** ~$0 (Neon free tier covers initial migration; production tier toggles on at launch).

**Ongoing monthly (after pre-launch sprint, post-launch):**

| Line | At 1K | At 10K | At 30K |
|---|---|---|---|
| Neon (Postgres) | $20–30 | $50–100 | $80–200 |
| R2 (storage) | $2 | $10 | $10–40 |
| Vercel (web) | $0 | $20 | $20 |
| Misc (domain, Sentry, analytics) | $3 | $5 | $10 |
| **Total** | **~$25/mo** | **~$85/mo** | **~$120–270/mo** |

Claude API: **$0 marginal** (Max 20x flat-rate). Quota is the binding constraint on throughput.

CosIng acquisition (during pre-launch sprint, parallel async): expected $50 (Playwright); worst case $5,000 ceiling (commercial vendor as Track 4 fallback) — re-decide at sprint trigger, not now.

## Sequencing & gates

### Phase 0 (Weeks 1–4)

| Week | Primary | Parallel |
|---|---|---|
| 1 | R2 provision + backup tarball; Sonnet calibration test runs; method-freeze policy doc draft | Read `node_modules/next/dist/docs/` (informs Phase 0 URL middleware + future sprint) |
| 2 | R2 archive migration + hash verify; class templates start (3 templates) | Calibration test concludes (gate decision recorded) |
| 3 | URL governance (alias table + middleware + tests); class templates continue (4 more) | — |
| 4 | Class templates finish (last 3); method freeze formalized; smoke test; first Grind tranche kickoff | — |

### Critical Phase 0 gates

1. **Week 2 calibration gate** — Sonnet-primary vs. Opus-primary decision recorded.
2. **Week 4 readiness gate** — all 5 Phase 0 items meet success criteria; first Grind tranche commits.

### Grind Phase (~5.3 months calendar; ~4.3 months of active research)

Sustained 10/day research from packet ~42 → ~1,000. Matrix-revision checkpoints at 50-packet cadence (every ~5 days at target rate). One mid-grind health review at packet 500. **Pre-launch sprint trigger fires at packet 800; research pauses for the 4-week sprint window, then resumes for the final 200 packets.**

### Pre-launch sprint (4 weeks, packet 800–~1,000; research paused)

| Week | Primary | Parallel (async) |
|---|---|---|
| 1 | Postgres migration (data + tests); FTS5 → Postgres FTS port | CosIng Tracks 1–3 kick off |
| 2 | DB-backed web rebuild start (Next.js 16 patterns); Postgres production cutover | CosIng tracks continue |
| 3 | DB-backed web finish; verification cron + `drift_flagged` lifecycle; UX polish start | **CosIng resolution gate** (one of Tracks 1–3 succeeds, vendor approved, or scope reduction) |
| 4 | UX polish finish; launch readiness checklist; soft launch | — |

**Pre-launch sprint scope is locked at trigger-time.** No additions; new requirements queue for post-launch.

## Risks & contingencies

| Risk | Likelihood | Impact | Contingency |
|---|---|---|---|
| **Sonnet calibration fails (≥5% disagreement)** | Low–Med | Medium-High | Opus-primary. **Phase 0 slips 1–3 days** (templates produced via Opus instead of Sonnet — slower per packet, higher quota burn). Grind Phase throughput recalibrates to ~5–7/day; total Grind extends 30–50%; 30K vision timeline roughly doubles. |
| **R2 archive integrity issue during migration** | Very low | Very high | Pre-migration tarball + content-addressed hashes both verified; local `web/archives/` retained 90 days; source re-fetch tertiary fallback. |
| **Mid-grind context-switch dread at packet 800** | Medium | Low | Trigger known and scheduled today; sprint scope pre-committed; treat as planned pause not surprise. |
| **Pre-launch sprint scope creep** | Medium | Medium | Pre-commit scope **today** in this spec. Any "while we're in here" requests queue for post-launch JIT. |
| **Next.js 16 / React 19 APIs differ from training data** | High | Medium | Read bundled docs in Phase 0 Week 1; allocate 2–3 days inside the sprint for unknowns. |
| **Postgres FTS migration loses query parity** | Low | Medium | Existing 12 FTS integration tests must pass; SQLite trigger logic kept as reference until parity confirmed. |
| **Jin burnout during 5.3-month Grind Phase** | Medium | Medium | Matrix-revision checkpoints provide structured pauses every 50 packets (~weekly); mid-grind health review at packet 500; pre-launch sprint at packet 800 is itself a research pause. |
| **Max 20x quota tightens (Anthropic policy change)** | Low | High | Re-evaluate; calibration test output informs revised throughput. |
| **CosIng Tracks 1–3 all blocked or pending past sprint Week 3** | Low | High | Vendor (Track 4) within $5K cap, OR scope reduce to demand-driven 3K–8K ceiling. Decision recorded in spec amendment at gate-time. |
| **CosIng vendor exceeds $5K ceiling** | Low | High | Hard scope reduction: launch as demand-driven directory, 30K vision deferred pending alternative data path (academic partnership, EU FOI eventual response, public dataset release). |

## Success criteria (delta-only)

Existing capability (verification UI, scoring engine, batch CLI, queue management, FTS5, audit, override) must continue working — that's a regression test, not a success criterion.

### Phase 0 complete when:

1. R2 buckets live; pre-migration tarball uploaded to backup bucket; 442 archives migrated to primary bucket and hash-verified; `verify_sources.py` reads/writes R2; local `web/archives/` retained for 90-day grace period.
2. Calibration test executed: ≥20 dual-verified gold-standard packets committed; Sonnet-primary go/no-go decision recorded in spec or successor doc.
3. 10 class templates authored at `research/templates/{class}.md`; each exercised by producing one new packet using the production-runtime model (Sonnet by default; Opus if calibration failed) — these 10 packets are real corpus additions, bringing corpus to ~42.
4. `slug_alias` table created via Alembic migration; URL middleware live in dev; 3 deprecated-slug test cases redirect correctly.
5. Method freeze formalized: `deferred_judgment/` directory exists with template; `docs/ops/matrix_revision_policy.md` committed; freeze list documented.
6. **Phase 0 smoke test passes**: end-to-end exercise of the 5 Phase 0 items — produce one new packet using a class template, verify against R2-stored sources, resolve through alias-mapped URL, log a deferred_judgment entry as a smoke check.
7. Implementation plan exists at `docs/superpowers/specs/2026-04-16-thedose-phase-0-implementation-plan.md`.

### Pre-launch sprint complete when:

8. Production Postgres on Neon; all migrations applied; full test suite passes against Postgres; SQLite removed from code.
9. Postgres FTS replaces SQLite FTS5; `infrastructure/search.py` external API unchanged; existing 12 FTS integration tests pass; query latency at 800-packet baseline within 2× of FTS5 baseline.
10. Web is DB-backed: Next.js queries Postgres; `npm run sync-packets` prebuild and static `verification.json` removed; verification UI continues to render correctly via DB-sourced data.
11. Verification cron live: ran successfully 3 consecutive nights; planted-test drift triggers `drift_flagged` lifecycle; Haiku drift-classification surfaces in review queue (no terminal auto-acknowledge).
12. **CosIng acquisition resolved**: one of Tracks 1–3 succeeded with structured CosIng entries available, OR vendor budget approved (≤$5K), OR scope formally reduced to demand-driven (3K–8K ceiling). Grind-Phase-onward queue source is concrete.
13. UX polish: design audit complete; mobile responsive verified on 3+ device classes; accessibility WCAG 2.1 AA spot-checked; performance budget met (LCP < 2.5s, CLS < 0.1, TBT < 200ms on representative device/network).
14. Launch readiness checklist signed: SSL + domain + error monitoring + analytics + 404/500 pages + robots.txt + sitemap + backup strategy + rollback plan.

### Soft launch complete when:

15. Site live at production URL with ≥1,000 packets, all verification statuses current within 90 days, launch smoke test passes end-to-end (intake → research → verify → import → DB → web revalidation within 60 seconds).

## Out of scope

Explicitly out of any phase covered by this spec:

- **API layer for external consumers** — ruled out by principle.

Explicitly deferred to post-launch JIT (see queue above):
- CosIng vendor procurement (Track 4 only; Tracks 1–3 happen during pre-launch sprint)
- Faceted filters / comparison pages
- Product-level analyzer UI
- Human override UI
- Agent orchestration / parallel research runners
- Search migration beyond Postgres FTS

## Follow-on artifact

After this spec is approved:

- **Implementation plan** written directly to `docs/superpowers/specs/2026-04-16-thedose-phase-0-implementation-plan.md` — workstream-by-workstream task breakdown for Phase 0 only (the pre-launch sprint gets its own plan at trigger time, informed by 800 packets of operational data).
- **Optional artifacts** (deferred until first need): `scripts/phase0_smoke.sh` (Phase 0 readiness smoke-test script — exercises the 5 Phase 0 items end-to-end; referenced in Week-4 sequencing), `docs/ops/phase0_runbook.md` (daily Phase 0 operating procedure).

## Spec evolution

This spec went through three iterations before publication. The lessons are recorded here so they live with the doc, not as git-history noise.

**V1 → V2 (baseline corrections):** V1 contained factual errors about repo state — claimed the verification UI was an "existing wiring gap" (it was fully wired), the scoring engine was "stubbed" (it was a 250-line implementation), pipeline scaffolding needed building (most was already in `cli/__main__.py`), search needed adding (SQLite FTS5 with triggers existed), and archives were "in git" (gitignored, local-only). V1's archive count of 442 was right; an intermediate "238" correction was wrong (`ls | wc -l` counted top-level entries, not recursive files). V2 opened with an explicit baseline-freeze section verified against `git`, `ls`, and `grep` results.

**V2 → V3 (scope refinement):** V2 contained 8 Phase 0 workstreams over 8 weeks. Mission audit revealed about half were premature optimization — Postgres migration, DB-backed web rebuild, verification cron, and `drift_flagged` lifecycle all addressed problems that don't exist until packet 5K+ or post-launch. V3 narrows Phase 0 to 5 items (R2 durability, Sonnet calibration, class templates, URL governance, method freeze), defers infrastructure-cliff items to a planned 4-week pre-launch sprint at packet 800, and queues truly flat-cost items for post-launch JIT.

**The institutional lesson:** for any spec describing a multi-month plan, two disciplines are non-negotiable: (a) the baseline section must be verified against `git`/`ls`/`grep`, not against memory or summarized exploration; (b) every workstream must answer "is this needed *now*, or am I anticipating problems that don't exist?" before being included. The "30K-capable from day one" framing is seductive but produces the YAGNI failure mode CLAUDE.md explicitly warns against. Architectural discipline (clean layers, portable types, content-addressable design) preserves the right to defer; build *for* that right, not against it.
