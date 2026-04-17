---
packet: smoke-test-sample
claim_index: 0
support_origin: directly_stated
support_specificity: ingredient_specific
matrix_classification: ADMISSIBLE
reviewer_suggestion: no action — this is a smoke-test sample
created_at: 2026-04-17
ingredient: smoke-test-sample
jurisdiction: smoke-test
smoke_test: true
---

## Why this entry exists

This file is the Phase 0 smoke test's [S.7] deferred_judgment entry. It exercises the deferred_judgment/ directory structure, verifies the frontmatter template parses correctly, and confirms the logging discipline works end-to-end before the Grind Phase begins.

## Is this a real observation?

No — this is labeled `smoke_test: true` in frontmatter. The matrix classification ADMISSIBLE for a `directly_stated + ingredient_specific` claim is correct; there's no actual disagreement to log. This entry exists purely to verify the mechanical flow.

## After Phase 0

This file can be deleted or retained as a template example. It does NOT count toward any real review checkpoint threshold — the `smoke_test: true` marker excludes it.

## Related references

- `deferred_judgment/README.md`
- `deferred_judgment/TEMPLATE.md`
- `docs/ops/matrix_revision_policy.md`
- Phase 0 smoke test plan: implementation-plan.md [S.7]
