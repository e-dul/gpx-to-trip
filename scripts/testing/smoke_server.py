"""The web UI's server as a smoke run starts it: the same app, its planner's session narrowed.

    .venv/bin/python scripts/testing/smoke_server.py --port PORT --setup SETUP.json

Started by `smoke_run.py --web` in the run's fresh worktree, whose `runs/` it
serves (testing § 13). The app, the routes and the session are the rider's.
`SETUP.json` holds what `session.launch.Setup` changes: paths denied beyond the
launcher's, the network's domains, the environment, the model and effort. A
rider's command has no such option. There is no client: the runner is the page.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--setup", type=Path, required=True)
    args = parser.parse_args(argv)

    import uvicorn

    from gpx_to_trip_web.api.app import create_app
    from gpx_to_trip_web.library.runs import Library, projects_folder
    from gpx_to_trip_web.session import launch
    from gpx_to_trip_web.session.sessions import Sessions

    setup = launch.Setup(**json.loads(args.setup.read_text(encoding="utf-8")))
    library = Library(launch.REPO / "runs", projects_folder())
    app = create_app(library, tiles=None, sessions=Sessions(library, setup=setup))
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=args.port,
        log_level="warning",
        timeout_graceful_shutdown=1,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
