"""What the planner's turns did, labelled by rules on their calls, over recorded runs.

The command for `gpx_to_trip_tools.turn_labels`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.turn_labels import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
