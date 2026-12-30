"""The server's routes, a thin layer over `view` and `debug` (D-112)."""

from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from markdown_it import MarkdownIt
from starlette.middleware.trustedhost import TrustedHostMiddleware

from gpx_to_trip.report.html import report_html
from gpx_to_trip_web.debug.turns import MessageDebug, TurnContent, message_debug, turn_content
from gpx_to_trip_web.library.recording import Recording
from gpx_to_trip_web.library.runs import Library, NotFound, RunEntry
from gpx_to_trip_web.shown import Shown
from gpx_to_trip_web.view.conversation import Moment, moments
from gpx_to_trip_web.view.state import State, state_at

OSM_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"


class RunList(Shown):
    """``opened``: the run shown where the address names none."""

    runs: list[RunEntry]
    opened: str
    tiles: str | None


class RunInfo(Shown):
    version: str
    closed: bool
    moments: list[Moment]


def create_app(
    library: Library, opened: str, tiles: str | None = OSM_TILES, client: Path | None = None
) -> FastAPI:
    """The server for a library of runs. ``client``: the built client's folder, at the root."""
    app = FastAPI(title="GPX to Trip web UI", version="1", docs_url=None, redoc_url=None)
    # Only this machine's names: a web page elsewhere cannot read the run
    # through a domain pointed at 127.0.0.1 (D-115).
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    # Raw HTML is not passed through: a message quotes web pages and place names.
    markdown = MarkdownIt("commonmark", {"html": False}).enable("table")

    @app.middleware("http")
    async def checked_again(request: Request, call_next):
        """The browser asks before it reuses a copy, so a rebuilt client is seen."""
        answer = await call_next(request)
        answer.headers["Cache-Control"] = "no-cache"
        return answer

    # Every address names its run, so no browser shows one run's drawings in another's report.
    def named(run: str) -> Recording:
        try:
            return library.open(run)
        except NotFound as problem:
            raise HTTPException(404, str(problem)) from problem

    Run = Annotated[Recording, Depends(named)]

    def traced(recording: Run) -> Recording:
        if recording.transcript is None:
            raise HTTPException(
                404, "its transcript is not here, so what the planner did is unknown"
            )
        return recording

    Traced = Annotated[Recording, Depends(traced)]

    def steps(recording: Recording) -> list[Moment]:
        return recording.keep("moments", lambda: moments(recording))

    def written(recording: Recording, version: int) -> Path:
        """A report's file, where the run says it is: older runs hold it in another folder."""
        for document in recording.documents:
            path = recording.folder / document.path
            if (document.kind, document.number) == ("report", version) and path.is_file():
                return path
        raise HTTPException(404, "no such report")

    @app.get("/api/runs")
    def runs() -> RunList:
        return RunList(runs=library.entries(), opened=opened, tiles=tiles)

    @app.get("/api/runs/{run}")
    def run_info(recording: Run) -> RunInfo:
        return RunInfo(version=recording.version, closed=recording.closed, moments=steps(recording))

    @app.get("/api/runs/{run}/state/{index}")
    def state(recording: Run, index: int) -> State:
        if not 0 <= index < len(steps(recording)):
            raise HTTPException(404, "no such moment")
        found = state_at(recording, steps(recording)[index])
        for item in found.chat:
            item.text = markdown.render(item.text)
            item.notes = [markdown.render(note) for note in item.notes]
        return found

    @app.get("/api/runs/{run}/debug/message/{message}")
    def debug_message(recording: Traced, message: int) -> MessageDebug:
        found = message_debug(recording, message)
        if found is None:
            raise HTTPException(404, "no such message")
        return found

    @app.get("/api/runs/{run}/debug/turn/{turn}")
    def debug_turn(recording: Traced, turn: int) -> TurnContent:
        found = turn_content(recording, turn)
        if found is None:
            raise HTTPException(404, "no such turn")
        return found

    @app.get("/report/{run}/report-v{version}.html")
    def report(recording: Run, version: int) -> HTMLResponse:
        return HTMLResponse(report_html(written(recording, version).read_text(encoding="utf-8")))

    @app.get("/report/{run}/report-v{version}/{name}.svg")
    def drawing(recording: Run, version: int, name: str) -> FileResponse:
        folder = written(recording, version).with_suffix("")
        path = next((p for p in folder.glob("*.svg") if p.stem == name), None)
        if path is None:
            raise HTTPException(404, "no such drawing")
        return FileResponse(path, media_type="image/svg+xml")

    if client is not None:
        app.mount("/", StaticFiles(directory=client, html=True), name="client")
    return app
