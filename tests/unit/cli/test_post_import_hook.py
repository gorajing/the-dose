"""Unit tests for the post-import verify hook helpers (Tranche 7 addition).

The full subprocess flow is exercised by the manual smoke test in the
Tranche 7 commit message; these tests cover only the pure-Python helpers
that do path / stem derivation. The actual subprocess.run call is
out-of-scope for unit testing (would require mocking subprocess + the
verify_sources.py output format).
"""
from pathlib import Path

from thedose.cli.__main__ import _packet_stem_from_inci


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
