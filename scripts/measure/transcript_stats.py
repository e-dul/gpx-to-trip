"""What a planning session read and spent, from the harness transcript.

The command for `gpx_to_trip_web.debug.transcript_stats`, whose docstring says what it prints
and how to call it. That module is standard library only and is found here by
path, so this runs where the web UI is not installed. A script that loads this
file by path gets the module itself, under this file's name in `sys.modules`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web" / "server" / "src"))
from gpx_to_trip_web.debug import transcript_stats

if __name__ == "__main__":
    raise SystemExit(transcript_stats.main(sys.argv[1:]))
sys.modules[__name__] = transcript_stats
