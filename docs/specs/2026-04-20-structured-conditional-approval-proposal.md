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

| Ingredient | CIR conditions text | Reality |
|---|---|---|
| Sodium Hydroxide | "safe in hair straighteners and depilatories under conditions of recommended use" | Substantive — product-type restriction |
| Acrylates/C10-30 Alkyl Acrylate Crosspolymer | "safe in the present practices of use and concentration when not polymerized in benzene" | Substantive — manufacturing-process restriction |
| Isopropyl Myristate | "safe for use in cosmetics when formulated to be non-irritating" | Fluff — boilerplate |
| Polysorbate 20 | "safe as used when formulated to be non-irritating" | Fluff — boilerplate |

Today all 4 of these render the same way: green "Safe" pill + Use-note
footnote with the prose. The first two should arguably be marked
differently from the second two.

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
