"""The live probes: places known independently, which a discovery pass over their track must hold.

The command for `gpx_to_trip_tools.probes`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.probes import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
