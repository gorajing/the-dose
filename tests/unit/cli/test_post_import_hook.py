"""Unit tests for the post-import verify hook helpers (Tranche 7 addition).

The full subprocess flow is exercised by the manual smoke test in the
Tranche 7 commit message; these tests cover only the pure-Python helpers
that do path / stem derivation, plus the test-isolation guard that prevents
the hook from polluting production verification.json during pytest runs.
"""
import os
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from thedose.cli.__main__ import (
    _packet_stem_from_inci,
    _run_batch_import,
    _run_verify_for_packet,
)


class TestPacketStemDerivation:
    def test_uses_packet_path_stem_when_available(self):
        assert _packet_stem_from_inci(
            "ANY INCI NAME",
            packet_path=Path("/tmp/research/cellulose-gum.json"),
        ) == "cellulose-gum"

    def test_falls_back_to_slug_from_inci(self):
        assert _packet_stem_from_inci("CELLULOSE GUM") == "cellulose-gum"

    def test_handles_parenthetical_inci(self):
        assert _packet_stem_from_inci(
            "PERSEA GRATISSIMA (AVOCADO) OIL"
        ) == "persea-gratissima-avocado-oil"

    def test_packet_path_wins_over_inci(self):
        assert _packet_stem_from_inci(
            "PERSEA GRATISSIMA (AVOCADO) OIL",
            packet_path=Path("/tmp/research/persea-gratissima-oil.json"),
        ) == "persea-gratissima-oil"


class TestPytestIsolationGuard:
    """Regression test for the glycerin verification.json pollution bug.

    Before this guard, integration tests that exercised import-research /
    batch-import-research with placeholder-source fixtures (e.g.
    tests/fixtures/packets/glycerin_research_v2.json with src-1, src-2)
    would invoke verify_sources.py. The script writes to a hardcoded path
    (web/verification.json), which meant pytest runs were silently
    overwriting production verification state with test fixture data.

    The fix: _run_verify_for_packet checks PYTEST_CURRENT_TEST (set by
    pytest for every test) and short-circuits before subprocess.run.
    """

    def test_returns_none_when_pytest_current_test_is_set(self):
        # PYTEST_CURRENT_TEST is set by pytest for the duration of every
        # test; assert it's actually set so this test is meaningful.
        assert os.environ.get("PYTEST_CURRENT_TEST"), (
            "Sanity check: pytest must set PYTEST_CURRENT_TEST for this "
            "test to verify the right thing."
        )
        # Pass a real packet path that DOES exist so the only reason to
        # return None is the guard. If the guard regresses, the call would
        # actually invoke verify_sources.py and return a status string.
        result = _run_verify_for_packet(
            packet_path=Path(__file__).resolve().parents[3]
            / "research"
            / "glycerin.json"
        )
        assert result is None, (
            "Guard regression: _run_verify_for_packet ran verify_sources.py "
            "during a pytest run. Production web/verification.json may have "
            "been overwritten by test fixture data."
        )

    def test_does_not_invoke_subprocess_when_under_pytest(self):
        # The strongest assertion: subprocess.run must never be called when
        # PYTEST_CURRENT_TEST is set. Patch subprocess.run inside the CLI
        # module so we can spy on it.
        with patch("subprocess.run") as run_spy:
            _run_verify_for_packet(packet_stem="glycerin")
            assert not run_spy.called, (
                "Guard regression: subprocess.run was invoked from "
                "_run_verify_for_packet during a pytest run."
            )

    def test_runs_when_pytest_current_test_is_unset(self, monkeypatch, tmp_path):
        # Clear PYTEST_CURRENT_TEST to simulate a real CLI invocation.
        # Patch subprocess.run so we don't actually fork verify_sources.py
        # (and so we don't write to web/verification.json from this test).
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        # Point at a real packet path so the existence checks pass.
        real_packet = (
            Path(__file__).resolve().parents[3] / "research" / "glycerin.json"
        )
        if not real_packet.exists():
            pytest.skip("research/glycerin.json missing; skip behavior test")
        with patch("subprocess.run") as run_spy:
            run_spy.return_value.stdout = "  verified_live: 1\n"
            run_spy.return_value.returncode = 0
            _run_verify_for_packet(packet_path=real_packet)
            assert run_spy.called, (
                "When PYTEST_CURRENT_TEST is unset, the hook MUST invoke "
                "subprocess.run — otherwise the production CLI workflow "
                "skips verification entirely."
            )
            cmd = run_spy.call_args.args[0]
            assert cmd[:3] == [
                sys.executable,
                "-m",
                "thedose.ops.verify_sources",
            ]
            assert "uv" not in cmd
            assert "docs/ops/scripts/verify_sources.py" not in cmd

    def test_resolves_relative_packet_path_before_changing_cwd(
        self, monkeypatch, tmp_path
    ):
        """Relative import paths must be anchored to the caller's cwd.

        Regression for PR #9 Codex P2: _run_verify_for_packet sets
        subprocess.run(cwd=repo_root). If it passes a relative --file path
        through unchanged, verify_sources.py interprets it relative to the
        repo root instead of the user's current directory.
        """
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        packet_dir = tmp_path / "staging"
        packet_dir.mkdir()
        packet = packet_dir / "relative-packet.json"
        packet.write_text("{}")
        monkeypatch.chdir(tmp_path)

        with patch("subprocess.run") as run_spy:
            run_spy.return_value.stdout = "  verified_live: 1\n"
            run_spy.return_value.returncode = 0
            _run_verify_for_packet(packet_path=Path("staging/relative-packet.json"))

        cmd = run_spy.call_args.args[0]
        assert cmd[:3] == [sys.executable, "-m", "thedose.ops.verify_sources"]
        assert cmd[-2:] == ["--file", str(packet.resolve())]
        assert Path(cmd[-1]).is_absolute()

    @pytest.mark.parametrize(
        "stdout, expected",
        [
            ("  partial: 1\n", "partial"),
            ("  live_unavailable: 1\n", "live_unavailable"),
            ("  error: 1\n", "error"),
        ],
    )
    def test_parses_all_terminal_verifier_statuses(
        self, monkeypatch, stdout, expected
    ):
        """Non-green terminal statuses must not be mislabeled as skipped."""
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        real_packet = (
            Path(__file__).resolve().parents[3] / "research" / "glycerin.json"
        )
        if not real_packet.exists():
            pytest.skip("research/glycerin.json missing; skip behavior test")

        with patch("subprocess.run") as run_spy:
            run_spy.return_value.stdout = stdout
            run_spy.return_value.returncode = 0
            result = _run_verify_for_packet(packet_path=real_packet)

        assert result == expected


class TestBatchImportAutoVerifyDefault:
    """Regression tests for dry-run inheriting the shared helper default."""

    @pytest.fixture()
    def importable_packet_dir(self, tmp_path: Path) -> Path:
        packet = tmp_path / "packet.json"
        packet.write_text('{"schema_version": "2.0"}')
        return tmp_path

    @pytest.fixture(autouse=True)
    def fake_import_dependencies(self, monkeypatch):
        """Patch DB/import dependencies so tests isolate the helper contract."""

        @contextmanager
        def fake_session_scope():
            yield object()

        class FakeUseCase:
            def __init__(self, **_kwargs):
                pass

            def execute(self, _validated):
                return SimpleNamespace(
                    no_op=False,
                    snapshot_status="active",
                    inci_name="TEST INGREDIENT",
                )

        monkeypatch.setattr("thedose.cli.__main__.validate_packet", lambda raw: raw)
        monkeypatch.setattr("thedose.cli.__main__.session_scope", fake_session_scope)
        monkeypatch.setattr(
            "thedose.cli.__main__.SQLAlchemyIngredientRepository",
            lambda _session: object(),
        )
        monkeypatch.setattr(
            "thedose.cli.__main__.SQLAlchemySourceRepository",
            lambda _session: object(),
        )
        monkeypatch.setattr(
            "thedose.cli.__main__.SQLAlchemyResearchSnapshotRepository",
            lambda _session: object(),
        )
        monkeypatch.setattr(
            "thedose.cli.__main__.SQLAlchemyResearchQueueRepository",
            lambda _session: object(),
        )
        monkeypatch.setattr(
            "thedose.cli.__main__.ImportIngredientResearchUseCase",
            FakeUseCase,
        )

    def test_shared_helper_default_does_not_verify(
        self, monkeypatch, importable_packet_dir: Path
    ):
        """dry-run relies on this default and must not write verification.json."""
        verify_calls = []
        monkeypatch.setattr(
            "thedose.cli.__main__._run_verify_for_packet",
            lambda **kwargs: verify_calls.append(kwargs) or "verified_live",
        )

        summary = _run_batch_import(importable_packet_dir, quiet=True)

        assert summary["imported"] == 1
        assert summary["verify_run"] == 0
        assert summary["verify_skipped"] == 0
        assert verify_calls == []

    def test_cli_batch_can_still_opt_in_to_auto_verify(
        self, monkeypatch, importable_packet_dir: Path
    ):
        verify_calls = []
        monkeypatch.setattr(
            "thedose.cli.__main__._run_verify_for_packet",
            lambda **kwargs: verify_calls.append(kwargs) or "verified_live",
        )

        summary = _run_batch_import(
            importable_packet_dir,
            quiet=True,
            auto_verify=True,
        )

        assert summary["imported"] == 1
        assert summary["verify_run"] == 1
        assert summary["verify_skipped"] == 0
        assert len(verify_calls) == 1
