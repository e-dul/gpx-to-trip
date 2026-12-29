"""The repository's fixed locations, stated once for every test folder.

A test file's depth below ``tests/`` depends on its kind, so a path computed
from ``__file__`` breaks whenever a file moves between folders. These do not.
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
