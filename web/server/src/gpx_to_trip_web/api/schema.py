"""Print the API's description, which the client's types are generated from (D-114).

`npm run types` in `web/client` calls it; `openapi.json` there is its output.
"""

from __future__ import annotations

import json

from gpx_to_trip_web.api.app import create_app
from gpx_to_trip_web.library.runs import Library


def schema() -> str:
    return (
        json.dumps(create_app(Library(None, None), "").openapi(), indent=2, ensure_ascii=False)
        + "\n"
    )


if __name__ == "__main__":
    print(schema(), end="")
