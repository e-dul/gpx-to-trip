"""Every recorded run's documents, each read through today's model of its kind.

The command for `gpx_to_trip_tools.recorded_runs`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.recorded_runs import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
