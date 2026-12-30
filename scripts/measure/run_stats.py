"""What a run holds and what its calls returned, per data layer, across runs.

The command for `gpx_to_trip_tools.run_stats`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.run_stats import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
