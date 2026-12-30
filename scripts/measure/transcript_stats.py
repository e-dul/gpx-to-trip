"""What a planning session read and spent, from the harness transcript.

The command for `gpx_to_trip_tools.transcript_stats`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.transcript_stats import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
