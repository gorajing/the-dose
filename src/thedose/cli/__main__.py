"""TheDose CLI entry point.

This module is referenced by the ``thedose`` console script in
``pyproject.toml``. It currently exposes an empty click group -- Task 16
of the Phase 1 implementation plan will fill in the actual subcommands
(``ingest``, ``assess``, ``readiness``, ``approve``, ``status``).

This stub exists so that:

1. The console script declared in ``pyproject.toml`` resolves to a real
   importable module, instead of crashing at runtime with
   ``ModuleNotFoundError``.
2. A smoke test can lock down "the CLI imports and ``--help`` works",
   catching any future regression where someone deletes or breaks the
   module before Task 16 lands.
"""

from __future__ import annotations

import click


@click.group()
@click.version_option(package_name="thedose")
def cli() -> None:
    """TheDose -- dose-contextualized consumer product safety CLI."""


if __name__ == "__main__":
    cli()
