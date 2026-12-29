"""The page's server: a thin layer over `state.py` and `debug.py`, on this machine only.

uv run python app.py RUN --transcript SESSION.jsonl [--port 8710] [--no-tiles]
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from debug import MessageDebug, message_debug, turn_content
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from markdown_it import MarkdownIt
from pydantic import BaseModel
from recording import Recording, load
from starlette.middleware.trustedhost import TrustedHostMiddleware
from state import Moment, State, moments, state_at

from gpx_to_trip.report.html import report_html

STATIC = Path(__file__).resolve().parent / "static"
OSM_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"


class RunInfo(BaseModel):
    run_id: str
    moments: list[Moment]
    tiles: str | None


def create_app(recording: Recording, tiles: str | None = OSM_TILES) -> FastAPI:
    app = FastAPI(title="GPX to Trip: playback prototype")
    # Only this machine's names: a web page elsewhere cannot read the run
    # through a domain pointed at 127.0.0.1.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    steps = moments(recording)
    # Raw HTML is not passed through: a message quotes web pages and place names.
    markdown = MarkdownIt("commonmark", {"html": False}).enable("table")

    @app.get("/api/run")
    def run() -> RunInfo:
        return RunInfo(run_id=recording.run_id, moments=steps, tiles=tiles)

    @app.get("/api/state/{index}")
    def state(index: int) -> State:
        if not 0 <= index < len(steps):
            raise HTTPException(404, "no such moment")
        found = state_at(recording, steps[index])
        for item in found.chat:
            item.text = markdown.render(item.text)
            item.notes = [markdown.render(note) for note in item.notes]
        return found

    @app.get("/api/debug/message/{message}")
    def debug_message(message: int) -> MessageDebug:
        if not 0 <= message < sum(m.role == "rider" for m in recording.messages):
            raise HTTPException(404, "no such message")
        return message_debug(recording, message)

    @app.get("/api/debug/turn/{turn}")
    def debug_turn(turn: int) -> dict[str, Any]:
        found = turn_content(recording, turn)
        if found is None:
            raise HTTPException(404, "no such turn")
        return found

    @app.get("/report/report-v{version}.html")
    def report(version: int) -> HTMLResponse:
        path = recording.folder / "report" / f"report-v{version}.md"
        if not path.is_file():
            raise HTTPException(404, "no such report")
        return HTMLResponse(report_html(path.read_text(encoding="utf-8")))

    @app.get("/report/report-v{version}/{name}.svg")
    def drawing(version: int, name: str) -> FileResponse:
        folder = recording.folder / "report" / f"report-v{version}"
        path = next((p for p in folder.glob("*.svg") if p.stem == name), None)
        if path is None:
            raise HTTPException(404, "no such drawing")
        return FileResponse(path, media_type="image/svg+xml")

    app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
    return app


def main() -> None:
    import uvicorn

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path, help="a closed run's folder")
    parser.add_argument("--transcript", type=Path, required=True, help="the session that made it")
    parser.add_argument("--port", type=int, default=8710)
    parser.add_argument("--no-tiles", action="store_true", help="draw the route on a blank ground")
    args = parser.parse_args()
    app = create_app(load(args.run, args.transcript), None if args.no_tiles else OSM_TILES)
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
