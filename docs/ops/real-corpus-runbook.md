# Real-Corpus Operator Runbook

This is the execution playbook for operating TheDose on real research
packets. For the readiness thresholds and synthetic baseline, see
[`1000-ingredient-readiness.md`](./1000-ingredient-readiness.md).

## Producing packets with the /research-ingredient command

Research packets are produced by running the `/research-ingredient`
slash command from a Claude Code session in this repository. The
command is tracked at `.claude/commands/research-ingredient.md` and
is self-contained — every non-negotiable research rule is inlined
in the command file itself.

### Why this workflow exists

Packet production currently runs through Claude Code rather than via
direct Anthropic API calls. This is a deliberate cost-structure
choice for the current phase: Claude Code matches the project's
research labor budget, while API-scale automation would not be
cost-effective at current packet volume. If packet throughput or
operator latency later becomes the bottleneck, this decision can be
revisited — the packet pipeline downstream of `research/` is
transport-agnostic.

### Basic invocation

```
/research-ingredient glycerin
```

or

```
/research-ingredient cetearyl alcohol
```

The command will:
1. Identify the canonical INCI name, CAS number, and ingredient class
2. Fetch the CIR Quick Reference Table (not individual CIR reports —
   those are SPA-blocked; the full reasoning is inlined in the
   command file under "Non-negotiable research rules")
3. Fetch the SCCS opinion if one exists for the ingredient
4. Search PubMed for relevant safety studies
5. Classify each source with the correct `support_origin` and
   `support_specificity` per the admissibility rule matrix
6. Drop any scope it cannot directly verify (per the
   coverage-scope integrity rule)
7. Write the packet to `research/<slug>.json`
8. Verify the packet passes `packet-info` with predicted outcome ACTIVE

### What the command will NOT do

- **Fetch CosIng** — the EU database is JS-rendered SPA and unreachable
  via WebFetch. The command drops `cosing` from `coverage_scope`
  rather than faking it with `not_assessed`. This is by design and
  documented in the command file.
- **Invent CAS numbers** — it only uses CAS numbers it verified against
  an authoritative source.
- **Claim evidence quality beyond what was found** — `limited`
  or `moderate` is the default unless there's an extensive body of work.

### Running at scale

The command is one-at-a-time because research is thinking-dense. For
batches, queue up ingredient names and work through them sequentially:

```
/research-ingredient aqua
/research-ingredient glycerin
/research-ingredient sodium-lauryl-sulfate
...
```

After producing a batch of packets, run the full dry-run to import
them all at once:

```sh
uv run thedose dry-run research/ --artifact-path /tmp/dryrun.json
```

### Picking what to research next

`docs/ops/ingredient-queue.csv` is a data-derived, frequency-ranked
queue built from real product ingredient decks — not from model recall.
Use the top `non_trivial=yes` rows with `research_status=pending` as
the next tranche.

The queue is reproducible from tracked code:
[`docs/ops/scripts/build_queue.py`](./scripts/build_queue.py) embeds the
parsed decks, normalizes name variants, counts frequencies, and emits
the CSV. Re-run after each research batch — the `done` column is
auto-detected from `research/*.json` so completed ingredients advance
the queue without manual bookkeeping:

```sh
uv run python docs/ops/scripts/build_queue.py
```

Current state: **288 unique ingredients ranked across 24 bestseller
decks** (CeraVe, The Ordinary, La Roche-Posay, Neutrogena, Paula's
Choice, COSRX, Cetaphil, Olay, Aveeno, Eucerin, Bioderma, Vichy,
Glossier, Drunk Elephant, Sunday Riley, Tatcha, Kiehl's). This is an
initial tranche-1 corpus, not a complete ~1000-ingredient survey. The
top 20 ranks are stable at this sample size; the long tail grows
linearly as more decks are added. To extend: add more
`(brand, product, [ingredients])` tuples to the `PRODUCTS` list in
`build_queue.py` and re-run.

## Staging packets

Real research packets live in the top-level `research/` directory
(untracked in git by policy — packets are data, not code). Expected
layout:

```
research/
├── <ingredient-slug>.json   # one packet per ingredient
├── ...
```

Each packet must be **schema version 2.0**. Schema 1.0 packets are
still accepted by the importer but route through conservative defaults
to the `§8.3 rejected` path (they contribute nothing to accepted truth).

### Checking a packet before staging

Use `packet-info` to see what will happen on import without writing
anything to the DB:

```sh
uv run thedose packet-info research/cetearyl-alcohol.json
```

Expected output (for the committed cetearyl-alcohol packet, which
dropped `cosing` from coverage_scope per the CosIng drop-scope rule):
```
Packet: cetearyl-alcohol.json
  Schema:    2.0
  Ingredient: CETEARYL ALCOHOL (8005-44-5)
  Declared scope: cir, pubmed
  Sources: 5
  Regulatory claims: 1 (1 admissible)
  Predicted outcome: ACTIVE

  Per-claim predictions:
    [+] cir (approved) — directly_stated/ingredient_specific
```

Note that `cosing` is absent from declared scope — this is correct.
Per the coverage-scope integrity rule, scopes are only claimed when
the source was directly verified. CosIng's JS-SPA front-end makes
that impossible for non-Annex ingredients, so the packet drops the
scope rather than faking it. `packet-info` will still show
`Predicted outcome: ACTIVE` as long as at least one regulatory claim
survives admissibility.

If the predicted outcome is `REJECTED`, the per-claim breakdown shows
exactly which claims need better source metadata. Common fixes:
- Source is a general inventory listing → upgrade to a specific entry
- `support_origin=general_knowledge` → the researcher cited no source
- `support_origin=secondary_reference` → find the primary source

### Backfill migration — ORM drift (fixed 2026-04-13)

Historical note for operators who hit this before 2026-04-13: on a
populated legacy DB, `alembic upgrade head` used to fail crossing
`a3e7f9c2d4b6_backfill_legacy_snapshots` with
`no such column: ingredient_regulatory_entries.inferred_authoritative`.
The backfill queried existing ingredients through the application's
SQLAlchemy ORM model (`IngredientModel`), and the model reflected
HEAD schema — so SELECT statements referenced the
`inferred_authoritative` column which `d8e0f4a6b9c3_tranche3_policy_columns`
hadn't added yet at that point in the chain. Fresh empty DBs weren't
affected because the backfill loop iterated zero rows.

The fix inlines point-in-time `sa.Table()` definitions inside the
migration and uses `op.get_bind().execute(...)` for all reads and
writes — no imports from `thedose.*`. The migration is now idempotent
against future schema drift by construction: later column additions
are invisible to its schema view. The application helper
`backfill_legacy_ingredients` in `src/thedose/application/backfill.py`
is unchanged and still exercised by integration tests for the
forward-looking code path; the migration simply no longer depends on
it. **On both fresh and populated DBs, the default path now works:**

```sh
uv run alembic upgrade head
uv run thedose dry-run research/ --artifact-path /tmp/dryrun.json
```

### Checking a whole corpus directory

Run `dry-run` in preview mode — it imports but also runs the full
verify/audit cycle:

```sh
uv run thedose dry-run research/ --artifact-path /tmp/dryrun.json
```

Exit code 0 = pass. Exit code 1 = one of:
- Failed imports (validation errors)
- Projection drift
- Audit errors
- Rejection rate exceeds `--max-rejection-rate` (default 5%)

The artifact is machine-readable JSON for regression comparison.

## The daily operations loop

```sh
# 1. Stage new packets (outside this tool — researcher produces JSONs)
ls research/*.json | wc -l  # how many waiting

# 2. Check them before committing
for f in research/*.json; do
  uv run thedose packet-info "$f" | grep "Predicted outcome"
done

# 3. Import
uv run thedose batch-import-research research/

# 4. Check queue state
uv run thedose queue stats
uv run thedose queue blockers   # infra roadmap
uv run thedose queue priority --limit 20   # what to research next

# 5. Verify integrity
uv run thedose verify-projection
uv run thedose audit
```

## Triaging rejected packets

When `queue blockers` shows a dominant `blocked_on` reason, use it
to drive infrastructure fixes:

### `blocked_on=missing_ingredient_specific_evidence`
The researcher's sources were general inventory entries, class-level
assessments, or secondary references. The fix is research-side:
- Find the primary ingredient-specific source (CIR safety assessment,
  SCCS opinion, CosIng ingredient detail)
- Upgrade the packet schema from 1.0 to 2.0 with explicit
  `support_origin=directly_stated` and `support_specificity=ingredient_specific`
- Re-import with `thedose import-research <file>`

### `blocked_on=ambiguous_source`
The classifier couldn't decide because the packet mixed source
types. Review the packet manually and re-stage with consistent
metadata.

### `blocked_on` is null but queue entry exists
Either the import succeeded partially (missing scopes) or an override
re-opened the entry. Check with:
```sh
uv run thedose queue list --status pending
```

## Handling v1.0 packets

The `research/` directory may contain legacy v1.0 packets from before
schema 2.0 landed. They will all route to `§8.3 rejected` under the
conservative defaults rule.

**Correct handling:** re-research and produce v2.0 packets. Do not
auto-upgrade — support metadata is a judgment call that requires
reviewing the original source.

**Expedient handling (risk):** if the researcher is confident about
the original sources, manually add `support_origin`/`support_specificity`
fields per source and per claim, then bump `schema_version` to "2.0".
This is a one-shot operation per packet and requires human review.

## Using dry-run as a gate

Before a batch-import run of untrusted packets:

```sh
# 1. Capture a baseline from the last known-good run
cp /tmp/thedose-baselines/last-known-good.json /tmp/baseline.json

# 2. Run dry-run on the new corpus
uv run thedose dry-run research/ --artifact-path /tmp/current.json

# 3. Compare against baseline
uv run thedose compare-artifacts /tmp/baseline.json /tmp/current.json
```

`compare-artifacts` fails non-zero if throughput regresses > 20%,
drift appears, audit errors appear, or rejection rate rises more than
1% above baseline.

## Human overrides

When a single claim is rejected but the operator has independent
verification of the source's authority:

```sh
# 1. Find the snapshot claim ID
uv run thedose search <ingredient-name>
# …look up the active snapshot and its claims via SQL if needed

# 2. Apply override
uv run thedose override-claim <claim-id> \
  --admit \
  --reason-code domain_expert_judgment \
  --approved-by <your-name> \
  --notes "CIR 2019 re-review confirms safety at <10% leave-on"
```

Valid reason codes:
- `source_unreachable_but_independently_verified`
- `conflicting_authoritative_sources`
- `domain_expert_judgment`

Reserved codes rejected at runtime:
- `migration_backfill` (backfill only)
- `test_fixture` (tests only)

The override is audited with timestamp and approver. If the override
flips an active snapshot to rejected (or vice versa), the lifecycle
transition is automatic (spec §14 item 5).

## Drift recovery

When `verify-projection` reports drift on an ingredient:

```sh
# Re-project from the active snapshot (idempotent)
uv run thedose rebuild-accepted <ingredient-id>
```

This overwrites accepted truth with the result of
`project_accepted_from_snapshot()`. Use this when you suspect
accepted-truth tables were mutated outside the promote path
(manual SQL, failed migration, etc.).

## Automation

The dry-run + compare pattern is suitable for cron or CI:

```sh
#!/bin/sh
# nightly-readiness-check.sh
set -e

OUT=/var/log/thedose/dryrun-$(date +%Y%m%d).json
BASELINE=/var/log/thedose/baseline.json

# Use the real corpus directory.
uv run thedose dry-run /var/lib/thedose/research \
  --artifact-path "$OUT" \
  --max-rejection-rate 0.05

if [ -f "$BASELINE" ]; then
  uv run thedose compare-artifacts "$BASELINE" "$OUT"
fi
```

Exit codes:
- `0` — pass, system is healthy
- `1` — fail (validation errors, drift, audit errors, or regression)

## What this runbook does NOT cover

- Packet production (the actual web research) — that happens outside
  this tool using Claude Code with the prompt template in
  `docs/research-prompts/`
- Initial DB bootstrap — see migration docs
- Postgres migration — future work, not needed at 1k–10k scale
