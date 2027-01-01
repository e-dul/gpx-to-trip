"""Look places up at Wikipedia or OpenStreetMap, a few at a time, without straining either.

The command for `gpx_to_trip_tools.look_up`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.look_up import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
