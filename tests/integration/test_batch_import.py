"""Integration test for batch-import-research CLI command."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from thedose.cli.__main__ import cli


REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests/fixtures/packets"


@pytest.fixture()
def batch_dir(tmp_path: Path) -> Path:
    """Create a temp directory with a mix of valid and invalid packets."""
    # Copy two valid packets.
    shutil.copy(FIXTURES / "glycerin_research_v2.json", tmp_path / "glycerin.json")

    # Create an invalid packet.
    (tmp_path / "bad_packet.json").write_text(json.dumps({"invalid": True}))

    return tmp_path


@pytest.fixture()
def _setup_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Point the app at a temp SQLite DB and run migrations."""
    import subprocess

    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        check=True,
        capture_output=True,
    )


@pytest.mark.usefixtures("_setup_db")
class TestBatchImport:
    def test_batch_processes_valid_and_invalid_packets(
        self, batch_dir: Path
    ) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["batch-import-research", str(batch_dir)])

        # Should have processed 2 files.
        assert "2 files" in result.output
        # One should have imported, one should have failed validation.
        assert "1 imported" in result.output or "1 no-op" in result.output
        assert "1 failed" in result.output

    def test_rerun_is_idempotent(self, batch_dir: Path) -> None:
        """Second run of the same packets produces no-ops, not duplicates."""
        # Remove the bad packet so both runs succeed.
        (batch_dir / "bad_packet.json").unlink()

        runner = CliRunner()
        result1 = runner.invoke(cli, ["batch-import-research", str(batch_dir)])
        assert "1 imported" in result1.output

        result2 = runner.invoke(cli, ["batch-import-research", str(batch_dir)])
        assert "1 no-op" in result2.output
        assert "0 imported" in result2.output or "imported" not in result2.output
