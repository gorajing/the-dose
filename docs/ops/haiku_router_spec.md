# Haiku Class Router — Contract Spec

**Status:** Contract only. Implementation deferred beyond Phase 0 per [W3.5].
**Pairs with:** `docs/ops/template_schema.md`, `research/templates/*.md`

The Haiku class router is the "glue" layer of the model triad (Haiku / Sonnet / Opus). It takes an ingredient's identifier and returns a class template slug, so the Sonnet research agent can pre-load the right template before starting work.

This doc defines the contract. Implementation happens when we actually wire the research workflow through an orchestrator (Phase 2 per the design spec).

## Why a contract now, implementation later

Phase 0 authors 10 class templates. The Sonnet research workflow uses them by **manual selection**: Jin (or the dispatcher setting up a research task) picks which template fits the ingredient. That's fine at 10 templates covering ~42 corpus packets.

At 1,000+ packets, manual template selection becomes the kind of repeated mechanical decision that's perfect for Haiku:
- Fast (sub-second response)
- Cheap in quota
- Mechanical (input → enum output)
- Low judgment risk (misroutes are recoverable — the template is just a starting point, not a verdict)

Defining the contract now means the orchestrator can slot Haiku into this role without a design phase when throughput actually demands it.

## Contract

### Input

```json
{
  "inci_name": "string — uppercase INCI, e.g., 'GLYCERIN'",
  "cas_number": "string or null — e.g., '56-81-5'",
  "existing_class_hint": "string or null — if the operator suggests a class, use it as a strong prior but still verify"
}
```

- `inci_name` is required. All other fields optional.
- The router may use web search or internal knowledge. It does NOT need to fetch authoritative sources — this is a routing decision, not a safety judgment.

### Output

```json
{
  "class_slug": "string — matches a filename in research/templates/ (without .md) OR the literal 'unknown'",
  "confidence": "one of 'high' | 'medium' | 'low'",
  "reasoning": "1-2 sentence explanation of why this class was chosen"
}
```

### Valid `class_slug` values

The router's output must be one of the filenames currently in `research/templates/`, or the literal `unknown`:

- `glycols`
- `fatty-alcohols`
- `polysaccharide-thickeners`
- `organic-acids`
- `chelators`
- `preservatives`
- `silicones`
- `emollient-esters`
- `humectants`
- `antioxidants`
- `unknown` — no template fits; research proceeds without a template starting point

As new templates are authored, they get added to this enum. The router is told the current set at invocation time (via a system prompt listing the slugs) — not baked into its training.

### Behavior on ambiguity

Some ingredients sit between two classes. Rules:

1. **Prefer primary function.** If an ingredient is primarily a humectant with secondary preservative-booster activity, return `humectants`. The template's edge-case section handles the secondary.
2. **Prefer the more specific class.** If `preservatives` and `organic-acids` both fit (e.g., salicylic acid), return `preservatives` because the preservative-class template handles the regulatory patterns that matter most.
3. **Confidence low = prefer `unknown`.** A wrong template is worse than no template. If the router can't pick a clear winner, it should say `unknown` with `confidence: low`.

### Behavior on novel classes

If the ingredient doesn't fit any existing template (e.g., a UV filter or a fragrance component during Phase 0, before those templates exist), return `unknown`. Do NOT invent a class slug that isn't in the current template list.

Novel-class ingredients are research signal for which templates to author next. The orchestrator can log `unknown` outcomes by class intent so human review can prioritize template authoring.

## Error modes

| Failure | Response |
|---|---|
| INCI name is missing or empty | Return `{"class_slug": "unknown", "confidence": "low", "reasoning": "Input missing INCI name"}` |
| INCI name is a garbage string | Same — `unknown` with low confidence |
| Router times out or errors | Orchestrator treats it as `unknown`; research proceeds without a template |
| Router returns a slug not in the current template list | Orchestrator logs the invalid response and falls back to `unknown` |

The router is never allowed to block research. Its job is to suggest. If it can't suggest confidently, the research agent proceeds without a template and the ingredient is flagged for post-hoc template assignment.

## What the router is NOT

- Not a safety classifier. It never returns safety verdicts.
- Not a regulatory status predictor. It never predicts whether an ingredient will be `approved`, `restricted`, etc.
- Not an ingredient-identity checker. It does not verify that the INCI name exists — that's a different concern in the validation pipeline.
- Not persistent. Router responses are not stored; they're consumed once per research task.

## Implementation notes (deferred)

When implementation time comes, consider:

- **Caching:** Same ingredient will be routed only once (research is idempotent with REPLACE semantics), so no cross-request cache is needed. Within-request caching is automatic.
- **Prompt shape:** System prompt lists the current template slugs plus a brief description of each class. User prompt is the input JSON. Output is the response JSON. No multi-turn reasoning required.
- **Max tokens:** Set low (~200 output tokens). This is a lookup, not an essay.
- **Quota:** Haiku is on the same Max 20x pool as Sonnet and Opus. Use Haiku for router calls only where its speed meaningfully changes session flow.
- **Batch routing:** At high throughput, batch 10–50 ingredients into one call to amortize overhead. Router output is one JSON per input.

## Related references

- `docs/ops/template_schema.md` — template structure
- `research/templates/` — the template set
- Phase 0 design spec "Model triad strategy" section
- `docs/superpowers/specs/2026-04-16-thedose-phase-0-design.md` (commit 0cee16f)
