"""The planner evaluation: one planner decision per case, taken from documents alone, k trials.

The command for `gpx_to_trip_tools.planner_trial`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.planner_trial import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
