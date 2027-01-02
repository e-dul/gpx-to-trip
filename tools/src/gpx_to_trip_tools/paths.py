"""Where the repository is: the checkout this package is installed from."""

from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
