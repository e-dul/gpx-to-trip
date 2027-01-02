"""Replay an L1 scenario offline: its script through the commands, then graded.

The command for `gpx_to_trip_tools.replay_scenario`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.replay_scenario import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
