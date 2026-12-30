"""What a session cost in API dollars, estimated from its harness transcript.

The command for `gpx_to_trip_web.debug.session_cost`, whose docstring says what it prints
and how to call it. That module is standard library only and is found here by
path, so this runs where the web UI is not installed. A script that loads this
file by path gets the module itself, under this file's name in `sys.modules`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web" / "server" / "src"))
from gpx_to_trip_web.debug import session_cost

if __name__ == "__main__":
    raise SystemExit(session_cost.main(sys.argv[1:]))
sys.modules[__name__] = session_cost
