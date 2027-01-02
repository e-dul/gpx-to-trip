"""The run benchmark: a scenario's replay and its recorded run, measured against the last record.

The command for `gpx_to_trip_tools.run_benchmark`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.run_benchmark import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
