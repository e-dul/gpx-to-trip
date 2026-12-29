"""The transcript measures of `scripts/measure/`, loaded from the repository by path.

The web UI runs from a checkout, and these scripts are not a package's.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[5] / "scripts" / "measure"
sys.path.insert(0, str(SCRIPTS))
import turn_labels

transcript_stats = turn_labels.ts
