"""A recorded run as an L1 scenario: its commands, each step's input, and stand-ins.

The command for `gpx_to_trip_tools.extract_scenario`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.extract_scenario import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
