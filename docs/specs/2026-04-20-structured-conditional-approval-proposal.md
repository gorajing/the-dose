# Proposal: Structured Conditional-Approval Fields

**Status:** Draft / for Jin's review (2026-04-20).
**Trigger:** F5E3 (commit `238fa6c`) cleaned up tier inflation from prose
`conditions`, but exposed a representational gap: substantively
conditional approvals (NaOH "only in hair straighteners and depilatories"
under CIR; Acrylates Crosspolymer "safe when not polymerized in benzene")
have no structured signal in our schema. Today they read as plain "Safe"
+ a prose Use-note footnote. The footnote carries the nuance, but the
verdict pill cannot.

This proposal sketches what it would take to make those conditions
machine-readable. **It is intentionally a proposal, not a plan.** The
actual implementation question is "is this worth doing now, or queue
for the pre-launch sprint?"

---

## The current state (post-F5E3)

`RegulatoryEntry` (in `src/thedose/domain/ingredients/entities.py`)
expresses:

```python
status: RegulatoryStatus            # approved/restricted/banned/not_assessed
max_concentration: float | None     # numeric cap when present
conditions: str | None              # free-text from the regulator
assessment_date: date | None
```

Tier elevation (web `getVerdictTier`, Python `assess_regulatory_consensus`)
keys on `status` and `max_concentration`. Free-text `conditions` is
descriptive prose — informational, not status-bearing.

That's correct for ~95% of the corpus. The gap is the residual ~5%
where the regulator's conclusion *is* qualified, but in a way that
can't be captured by a single number. Today on disk:

| Ingredient | Regulator conditions text | Reality |
|---|---|---|
| Sodium Hydroxide | CIR: "safe in hair straighteners and depilatories under conditions of recommended use" | Substantive — product-type *allowlist* |
| Acrylates/C10-30 Alkyl Acrylate Crosspolymer | CIR: "safe in the present practices of use and concentration when not polymerized in benzene" | Substantive — manufacturing-process restriction |
| Benzoic Acid *(added 2026-04-22, Tranche 2 sub-batch 1)* | EU Annex V Entry 1: "leave-on 0.5%; oral 1.7%; rinse-off (except oral) 2.5%" | Substantive — per-product-type **concentration caps** (distinct shape from NaOH's allowlist); freq=5 across 144 product decks. Packet tactically collapsed to one `cosing` entry at the most-restrictive 0.5% cap + `safety_thresholds` rows — see update section below. |
| Isopropyl Myristate | CIR: "safe for use in cosmetics when formulated to be non-irritating" | Fluff — boilerplate |
| Polysorbate 20 | CIR: "safe as used when formulated to be non-irritating" | Fluff — boilerplate |

Of the 5 rows: the first 3 are substantive but in different shapes
(allowlist, process-constraint, per-type cap); the last 2 are prose
fluff. Today all 5 would render the same way under Option C — green
"Safe" pill + Use-note footnote — except benzoic acid, which already
renders "Restricted" (at the wrong, over-conservative 0.5% cap).

---

## What "structured" could mean

Three shapes, ordered from simplest to most expressive.

### Option A — Two list fields on `RegulatoryEntry`

```python
@dataclass
class RegulatoryEntry:
    ...existing...
    allowed_product_types: list[ProductType] | None = None
    # Non-None means this approval is LIMITED to these product types.
    # None means no product-type restriction.
```

Handles NaOH directly (`allowed_product_types=[hair_straightener, depilatory]`).
Web can render: "Safe in hair straighteners and depilatories" instead of
plain "Safe".

Acrylates is *not* covered — manufacturing-process restrictions don't
fit. They stay in the prose footnote. Acceptable: those are rarer.

**Cost:** 1 entity field, 1 Pydantic field, 1 mapper line, 1 DB
migration (add nullable JSON column), web type/render update. Modest.

### Option B — Structured-constraint list (discriminated union)

```python
@dataclass
class RegulatoryConstraint:
    kind: Literal[
        "product_type_allowed",
        "product_type_denied",
        "form_factor_denied",
        "manufacturing_constraint",  # free-text payload only
    ]
    payload: list[str] | str
    source_excerpt: str | None  # the regulator's exact wording

@dataclass
class RegulatoryEntry:
    ...existing...
    constraints: list[RegulatoryConstraint] = field(default_factory=list)
```

Handles every real case in the corpus, including the Acrylates
manufacturing thing. Web can render each constraint as its own chip.

**Cost:** new value object, more validation, schema versioning bump,
larger migration. ~2x option A.

### Option C — Defer entirely

Keep current state. Document that prose `conditions` is the canonical
home for non-numeric constraints. Trust users to read the Use-note
footnote.

**Cost:** zero. **Loss:** the verdict pill stays coarse on the
substantively-conditional cases — the same "Safe" green for NaOH and
Glycerin even though they're meaningfully different.

---

## Recommendation (preliminary — Jin to confirm)

**Option A, scheduled for the pre-launch sprint** (~packet 800,
~3 months out at weekly cadence). Reasons:

1. The corpus has only ~4 known affected ingredients out of 95. The
   honest consumer impact today is small.
2. F5E3 already moved us from misleading-yellow to honest-green-with-
   footnote. That's a 90% improvement at zero cost.
3. The pre-launch sprint is also when Postgres migration happens; a
   new JSON-typed nullable column lands more cleanly there than in a
   SQLite-only migration we'd revisit.
4. By packet 800 we'll have a much better catalog of which kinds of
   substantive constraints actually recur. Designing on 4 cases risks
   over- or under-fitting.

If a Tranche surfaces a high-frequency ingredient with a substantive
conditional approval before then (e.g., a UV filter with `spray=denied`
or a peeling agent with `leave-on=denied`), revisit the timing.

> **2026-04-22 — threshold crossed (revised).** Tranche 2 sub-batch 1
> surfaced Benzoic Acid (per-product-type caps, freq=5 / 144 decks) and
> Benzyl Alcohol (multi-regime, freq=6). Both are higher-frequency than
> any of the original 4 cases. **An earlier draft of this callout claimed
> benzoic acid's tactical collapse causes false-positive `exceeds_threshold`
> flags — that was wrong.** Dose scoring (`assess_dose_safety` in
> `src/thedose/domain/scoring/dimensions.py:128`) reads the per-product-type
> `safety_thresholds`, NOT `regulatory_entries.max_concentration`. The
> packet correctly carries `rinse_off=2.5%` and `leave_on=0.5%` thresholds,
> so dose scoring stays correct. The compromise's actual cost is at the
> *display* layer (regulatory_entries.max_concentration is "wrong" for
> non-leave-on products, but nothing scores against it) and at the *UX*
> layer for benzyl alcohol (allergen-disclosure regime is buried in
> conditions text). Real remaining gap: `oral` is missing from the
> `ProductType` enum, so oral hygiene products with benzoic acid score as
> "unassessable" rather than against the 1.7% oral cap. See the dated
> update section below for the revised recommendation.

---

## Update — 2026-04-22 (Tranche 2 sub-batch 1 surfaced TWO more cases AND a hard schema constraint)

**The recommendation above (defer to pre-launch sprint) needs revisiting.**
Tranche 2 sub-batch 1 hit a previously-undetected hard wall: the database
schema enforces `UNIQUE(snapshot_id, ingredient_id, jurisdiction)` on
`snapshot_regulatory_entries`. That means **at most one regulatory entry
per (ingredient, jurisdiction) pair**.

This blocks two patterns that emerged this morning:

### Case 5: Benzoic Acid (per-product-type caps)

EU Annex V Entry 1 imposes three different concentration caps depending
on product type: **leave-on 0.5%, oral 1.7%, rinse-off (except oral) 2.5%**.
The natural encoding (3 separate `cosing` regulatory_entries with
different `max_concentration` values + `conditions` carrying the
product-type label) is **rejected by the DB UNIQUE constraint**.

**Tactical fix today:** collapsed to one `cosing` entry with the
most-restrictive cap (`max_concentration: 0.5`, the leave-on cap).
The variance is described in `conditions` text:
> "Annex V Entry 1: max concentration depends on product type — leave-on:
> 0.5%; oral (toothpaste, mouthwash): 1.7%; rinse-off (except oral): 2.5%.
> Most-restrictive cap (leave-on) used as max_concentration; leave_on and
> rinse_off caps detailed in safety_thresholds."

Plus `safety_thresholds` rows for leave_on and rinse_off (oral dropped
because `ProductType` enum doesn't include `oral` — that's a separate
small enum addition needed).

**Cost of compromise (corrected after audit)**: the regulatory_entries
layer now misrepresents non-leave-on caps (rinse-off and oral products
shown against the 0.5% leave-on figure on the ingredient page). However
**dose scoring is unaffected** — `assess_dose_safety`
(`src/thedose/domain/scoring/dimensions.py:128`) reads the per-product-type
`safety_thresholds` rows, not `regulatory_entries.max_concentration`. The
packet correctly carries `rinse_off=2.5%` and `leave_on=0.5%` thresholds,
so a rinse-off product with benzoic acid at 2.0% scores correctly (within
the 2.5% cap), not as `exceeds_threshold`. Two real residual concerns:
(a) `oral` is missing from the `ProductType` enum — oral hygiene products
with benzoic acid score "unassessable" rather than against the 1.7% cap;
(b) the ingredient page's verdict prose looks over-conservative for
rinse-off products. Both are display/data-shape issues, not scoring
correctness issues.

### Case 6: Benzyl Alcohol (multi-regime, same jurisdiction)

EU regulation imposes TWO independent restrictions on benzyl alcohol:
- **Annex V Entry 34**: 1.0% cap as preservative
- **Annex III Entry 45**: must be declared on ingredient list when
  concentration exceeds 0.001% leave-on / 0.01% rinse-off (fragrance allergen)

Both originate in `cosing` jurisdiction but are different *regulatory
regimes* (preservative cap vs allergen disclosure). Two `cosing`
regulatory_entries are also rejected by the UNIQUE constraint.

**Tactical fix today:** collapsed to one `cosing` entry with the
preservative cap (`max_concentration: 1.0`); allergen disclosure
captured in `conditions` text + `safety_thresholds` rows.

**Cost of compromise**: the allergen-disclosure regime can't show as a
distinct UI flag — it's buried inside the conditions prose. This is a
real loss in the Show-Your-Work consumer experience.

### What this changes in the proposal

1. **Option A is no longer sufficient.** It only addresses the
   product-type-restriction case (case 5). It doesn't help the
   multi-regime case (case 6). Going to Option B (full constraint
   discriminated union) is now strictly necessary if we want to encode
   benzyl alcohol cleanly.

2. **The schema-fix is mostly display + data-shape, not scoring
   correctness.** The earlier draft of this point claimed scoring
   was producing false positives on rinse-off products. That was
   wrong — see corrected "Cost of compromise" above. The real issues
   are: (i) regulatory_entries layer misrepresents non-leave-on caps
   on the ingredient page; (ii) benzyl alcohol's allergen-disclosure
   regime is buried in conditions prose, no distinct UI flag;
   (iii) `oral` ProductType missing means oral hygiene products score
   benzoic acid as unassessable. Urgency = "soon, before more cases
   accumulate," not "production fire."

3. **A simpler intermediate option emerges**: drop the UNIQUE
   constraint on `snapshot_regulatory_entries` (allow N entries per
   `(ingredient, jurisdiction)` tuple) and let the tier engine
   aggregate. This is structurally cleanest — it just admits that one
   regulator may have multiple distinct restrictions on one ingredient,
   which is how real regulation works.

   - **Cost**: ~30 min — drop the unique index, add an Alembic
     migration, update tier-engine aggregation logic to accept N
     entries instead of assuming 1.
   - **Pros**: Solves both case 5 and case 6 without a discriminated
     union schema change. Preserves all the existing field semantics.
   - **Cons**: Tier engine has to learn aggregation rules ("if multiple
     restricted entries exist for same jurisdiction, take most-restrictive
     cap; OR for context-dependent caps, defer to product context").

4. **Affected ingredients are now 6, not 4.** And the two new cases
   (Benzoic Acid frequency=5 in 144 product decks; Benzyl Alcohol
   frequency=6) are MORE common than the original 4. Pre-launch sprint
   timing no longer matches the cost-of-error.

### Updated decision points for Jin

1. ~~Option A or B?~~ → **Option B (or the simpler "drop UNIQUE
   constraint" intermediate).** Option A doesn't solve case 6.
2. ~~Pre-launch sprint or sooner?~~ → **Sooner, but not emergency.**
   The compromise's actual costs are display-layer (regulatory_entries
   misrepresentation) and data-shape (oral cap loss for oral hygiene
   products). Scoring stays correct. Recommendation: do the
   intermediate "drop UNIQUE constraint + aggregate in tier engine"
   fix BEFORE a tranche heavy with multi-regime or multi-cap
   ingredients (UV filters in particular are likely to surface more).
3. **Method Freeze implication?** This touches the data shape, not the
   admissibility matrix. Per `docs/ops/freeze_list.md` (need to verify),
   schema additions/extensions should NOT be matrix-frozen. But adding
   `oral` to `ProductType` and dropping the UNIQUE constraint is
   non-trivial; needs a deliberate change-window.
4. **Backfill or re-research the affected packets?** Backfill from prose
   is cheap and sufficient — the data is already accurate, just
   incompletely structured.

---

## What this proposal does NOT touch

- The admissibility matrix (frozen — separate process per
  `docs/ops/matrix_revision_policy.md`).
- The composite tier engine. The new field, if added, is an additional
  signal for the *display layer* and confidence dimension; tier
  elevation rules stay structural-only as F5E3 specified.
- The 4 already-affected ingredient pages. They render correctly under
  F5E3 today; this proposal would just upgrade their pills from "Safe"
  to "Safe in [X, Y]".

## Files that would change under Option A

- `src/thedose/domain/ingredients/entities.py` — `RegulatoryEntry` field
- `src/thedose/infrastructure/validation/ingredient_research_packet.py` — Pydantic
- `src/thedose/infrastructure/persistence/models/ingredient.py` — SQLAlchemy column (`Mapped[list[str] | None]`, JSON type per portability rules)
- `src/thedose/infrastructure/persistence/mappers/ingredient_mapper.py` — round-trip
- `migrations/versions/...new...py` — Alembic migration (add column)
- `docs/schemas/ingredient_research_packet.schema.json` — JSON Schema
- `web/src/lib/types.ts` — TS interface
- `web/src/lib/packets.ts` — verdict label
- `web/src/app/ingredients/[slug]/page.tsx` — render

Estimated effort (Option A, pre-launch sprint scope): 1 focused day
including tests + a backfill pass over existing packets to populate
the new field where prose suggests it.

## Decision points for Jin

1. **Is Option A the right shape, or should we go straight to B?**
   B handles Acrylates; A doesn't. Knowing the future research catalog
   would help, but we don't yet.
2. **Pre-launch sprint, or sooner?** The corpus impact today is small;
   waiting costs near-zero.
3. **Do the 4 affected packets get re-research, or just back-population
   from prose?** Re-research is more rigorous; back-population is
   cheaper and good-enough for transparent inputs.
