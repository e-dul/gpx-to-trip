"""The rider model of the smoke run, and its offline check against the owner's recorded answers.

The command for `gpx_to_trip_tools.rider_model`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.rider_model import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
