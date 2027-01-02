"""A run's discovery answers as recordings a test replays (D-100).

The command for `gpx_to_trip_tools.record_responses`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.record_responses import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
