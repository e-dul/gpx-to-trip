"""A run's rider and planner dialogue, from the harness transcript, written into the run.

The command for `gpx_to_trip_tools.export_dialogue`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.export_dialogue import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
