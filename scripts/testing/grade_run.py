"""The shared graders: properties a run's documents must hold, whatever wrote them.

The command for `gpx_to_trip_tools.grade_run`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.grade_run import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
