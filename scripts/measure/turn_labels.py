"""What the planner's turns did, labelled by rules on their calls, over recorded runs.

The command for `gpx_to_trip_web.debug.turn_labels`, whose docstring says what it prints
and how to call it. That module is standard library only and is found here by
path, so this runs where the web UI is not installed. A script that loads this
file by path gets the module itself, under this file's name in `sys.modules`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web" / "server" / "src"))
from gpx_to_trip_web.debug import turn_labels

if __name__ == "__main__":
    raise SystemExit(turn_labels.main(sys.argv[1:]))
sys.modules[__name__] = turn_labels
