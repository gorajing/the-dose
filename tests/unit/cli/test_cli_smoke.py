"""Smoke tests for the CLI entry point.

The ``thedose`` script declared in ``pyproject.toml`` points at
``thedose.cli.__main__:cli``. This test exists so that if anyone deletes
or breaks that module, the test suite fails instead of the published
console script silently crashing at runtime.
"""

from __future__ import annotations

from click.testing import CliRunner


def test_cli_module_is_importable() -> None:
    """The module referenced by pyproject.toml must be importable."""
    import thedose.cli.__main__ as cli_module

    assert hasattr(cli_module, "cli"), (
        "thedose.cli.__main__ must export a 'cli' click group"
    )


def test_cli_help_exits_zero() -> None:
    """`thedose --help` must exit cleanly, even if no commands exist yet."""
    from thedose.cli.__main__ import cli

    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])

    assert result.exit_code == 0, (
        f"--help exited {result.exit_code}: {result.output}"
    )
    assert "Usage:" in result.output
