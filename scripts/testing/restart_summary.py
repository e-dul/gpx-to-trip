"""The first message of a restart: the run's state, composed by code from its documents.

The command for `gpx_to_trip_tools.restart_summary`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.restart_summary import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
