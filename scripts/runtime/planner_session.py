"""The environment a planning session runs in: its tools, its sandbox, what it may not read.

The command for `gpx_to_trip_tools.planner_session`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.planner_session import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
