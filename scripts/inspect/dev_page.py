"""A run's dev page: its intermediate data as one HTML file, in the procedure's step order.

The command for `gpx_to_trip_tools.dev_page`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.dev_page import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
