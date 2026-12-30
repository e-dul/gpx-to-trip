"""What a session cost in API dollars, estimated from its harness transcript.

The command for `gpx_to_trip_tools.session_cost`, whose docstring says how to call it.
"""

from __future__ import annotations

import sys

from gpx_to_trip_tools.session_cost import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
