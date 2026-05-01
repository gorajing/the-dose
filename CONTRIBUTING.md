# Contributing

TheDose is a one-person reference work in active development toward launch. The repository is published as a portfolio piece showing engineering process, audit discipline, and "show your work" data integrity.

## Issues — yes, please

If you find:
- a regulatory citation that doesn't match its source,
- a packet whose encoded `status` / `max_concentration` / `conditions` contradicts the FR or QRT it cites,
- a bug in the audit scripts or CI gate,
- a methodology gap that the existing [`deferred_judgment/`](deferred_judgment/) entries don't already cover,

…please file an issue with the specific packet, line numbers, and the source you're cross-checking against. That's exactly the kind of feedback that makes the corpus better.

## Pull requests — not currently accepted

The admissibility matrix and other load-bearing interfaces are frozen during the Grind Phase. Accepting external PRs that touch encoding, scoring, or matrix logic would break the re-verification cost discipline that keeps rule changes deliberately expensive.

After launch, this policy will likely loosen. Until then, file an issue and let the maintainer triage.

## Reading the code

- **Architecture**: start with [`CLAUDE.md`](CLAUDE.md). Three-layer clean architecture with strict import rules.
- **What ships**: see the "What's in the repo" map in [`README.md`](README.md).
- **Process discipline**: [`docs/ops/matrix_checkpoint_log.md`](docs/ops/matrix_checkpoint_log.md) (every checkpoint review, including the no-change ones), [`deferred_judgment/`](deferred_judgment/) (edge cases logged for batched review).
- **Audit pattern**: [`docs/ops/scripts/audit_*.py`](docs/ops/scripts/) — bounded audit scripts that confirm OR disconfirm hypothesized failure modes. Both terminal states are valid outcomes.

## Code of conduct

Standard expectations: be civil, stay on topic, assume good faith. Issues that aren't about the actual content (e.g., generic complaints about the project's existence) will be closed without engagement.
