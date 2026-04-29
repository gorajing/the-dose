#!/usr/bin/env python3
"""Compatibility wrapper for the packaged source verifier.

The implementation lives in ``thedose.ops.verify_sources`` so the CLI can
invoke it from installed environments without depending on a repo-local docs
script. This wrapper keeps the historical operator command working:

    uv run python docs/ops/scripts/verify_sources.py [--packet NAME]
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from thedose.ops.verify_sources import main  # noqa: E402


if __name__ == "__main__":
    main()
