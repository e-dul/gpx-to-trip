"""A run's pages at set widths and in print: screenshots to read, a PDF, and what overflows.

The command for `gpx_to_trip_tools.pages`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.pages import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
