"""The worker benchmark, live: one research worker on a fixed brief, k trials, against the last set.

The command for `gpx_to_trip_tools.worker_trial`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.worker_trial import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
