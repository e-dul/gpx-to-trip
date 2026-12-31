"""The server's routes, a thin layer over `view`, `debug` and `session` (D-112)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Body, Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent
from fastapi.staticfiles import StaticFiles
from markdown_it import MarkdownIt
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from gpx_to_trip.gpx_io import GpxError
from gpx_to_trip.report.html import report_html
from gpx_to_trip_web.debug.turns import MessageDebug, TurnContent, message_debug, turn_content
from gpx_to_trip_web.library.recording import Recording
from gpx_to_trip_web.library.runs import Library, NotFound, RunEntry
from gpx_to_trip_web.library.tracks import Track, Tracks
from gpx_to_trip_web.session.sessions import Live, Refused, Sessions
from gpx_to_trip_web.shown import Shown
from gpx_to_trip_web.view.conversation import ChatItem, Moment, moments
from gpx_to_trip_web.view.state import State, state_at, state_now

HERE = ["127.0.0.1", "localhost"]
OSM_TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"


class RunList(Shown):
    """``opened``: the run shown where the address names none; None where there is none."""

    runs: list[RunEntry]
    opened: str | None
    tiles: str | None


class RunInfo(Shown):
    version: str
    closed: bool
    moments: list[Moment]


class Opening(BaseModel):
    text: str = Field(pattern=r"\S")


class Started(Shown):
    session: str


class RiderMessage(BaseModel):
    """``answers``: the number of the planner message it answers, `Live.question` when written."""

    text: str = Field(pattern=r"\S")
    answers: int


class PromptAnswer(BaseModel):
    allowed: bool


def create_app(
    library: Library,
    opened: str | None = None,
    tiles: str | None = OSM_TILES,
    client: Path | None = None,
    sessions: Sessions | None = None,
) -> FastAPI:
    """The server for a library of runs.

    ``opened``: the run shown first, the newest that can be shown without it.
    ``client``: the built client's folder, at the root.
    """
    held = sessions or Sessions(library)
    tracks = Tracks(held.cwd)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await held.close()

    app = FastAPI(
        title="GPX to Trip web UI", version="1", docs_url=None, redoc_url=None, lifespan=lifespan
    )
    # Only this machine's names: a web page elsewhere cannot read the run
    # through a domain pointed at 127.0.0.1 (D-115).
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=HERE)
    # Raw HTML is not passed through: a message quotes web pages and place names.
    markdown = MarkdownIt("commonmark", {"html": False}).enable("table")

    @app.middleware("http")
    async def checked_again(request: Request, call_next):
        """The browser asks before it reuses a copy, so a rebuilt client is seen.

        And a page elsewhere changes nothing here: a browser names the page such
        a request comes from (D-115). A read is not asked: Firefox names no page
        (``null``) for a drawing in the report's sandboxed frame.
        """
        origin = request.headers.get("Origin")
        reads = request.method in ("GET", "HEAD")
        if not reads and origin is not None and urlsplit(origin).hostname not in HERE:
            return JSONResponse({"detail": "only this machine's pages are answered"}, 403)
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

    def rendered(items: list[ChatItem]) -> None:
        for item in items:
            item.text = markdown.render(item.text)
            item.notes = [markdown.render(note) for note in item.notes]

    def with_html(found: State) -> State:
        """Its texts as HTML. The map is the recording's, kept for the next answer: copied."""
        rendered(found.chat)
        if found.map is not None:
            tables = {day: markdown.render(text) for day, text in found.map.tables.items()}
            found.map = found.map.model_copy(update={"tables": tables})
        return found

    def written(recording: Recording, version: int) -> Path:
        """A report's file, where the run says it is: older runs hold it in another folder."""
        for document in recording.documents:
            path = recording.folder / document.path
            if (document.kind, document.number) == ("report", version) and path.is_file():
                return path
        raise HTTPException(404, "no such report")

    @app.get("/api/runs")
    def runs() -> RunList:
        entries = library.entries()
        newest = next((entry.name for entry in entries if entry.problem is None), None)
        return RunList(runs=entries, opened=opened or newest, tiles=tiles)

    @app.get("/api/runs/{run}")
    def run_info(recording: Run) -> RunInfo:
        return RunInfo(
            version=recording.version,
            closed=recording.closed,
            moments=steps(recording),
        )

    @app.get("/api/runs/{run}/state/{index}")
    def state(recording: Run, index: int) -> State:
        if not 0 <= index < len(steps(recording)):
            raise HTTPException(404, "no such moment")
        return with_html(state_at(recording, steps(recording)[index]))

    @app.get("/api/runs/{run}/state")
    def newest_state(recording: Run) -> State:
        """All the run holds, as a page following it asks for."""
        if not steps(recording):
            raise HTTPException(404, "nothing is said in it yet")
        return with_html(state_now(recording, steps(recording)[-1]))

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

    @app.get("/api/tracks")
    def tracks_kept() -> list[Track]:
        return tracks.entries()

    @app.post("/api/tracks")
    def keep_track(
        name: str, content: Annotated[bytes, Body(media_type="application/gpx+xml")]
    ) -> Track:
        """Keep a file of the rider's, sent as it is, among their tracks (D-121)."""
        try:
            return tracks.keep(name, content)
        except GpxError as problem:
            raise HTTPException(422, str(problem)) from problem

    @app.exception_handler(NotFound)
    async def not_found(_: Request, problem: NotFound) -> JSONResponse:
        return JSONResponse({"detail": str(problem)}, 404)

    @app.exception_handler(Refused)
    async def refused(_: Request, problem: Refused) -> JSONResponse:
        return JSONResponse({"detail": str(problem)}, 409)

    # Async, all of them: a planner is held by the server's loop, not by a thread.
    @app.post("/api/sessions")
    async def start(opening: Opening) -> Started:
        return Started(session=await held.start(opening.text))

    @app.get("/api/sessions/{session}")
    async def live(session: str) -> Live:
        found = held.live(session)
        found.text = markdown.render(found.text)
        rendered(found.chat)
        return found

    @app.post("/api/sessions/{session}/message", status_code=204)
    async def message(session: str, said: RiderMessage) -> None:
        await held.say(session, said.text, said.answers)

    @app.post("/api/sessions/{session}/stop", status_code=204)
    async def stop(session: str) -> None:
        await held.stop(session)

    @app.post("/api/sessions/{session}/prompt/{prompt}", status_code=204)
    async def prompt_answer(session: str, prompt: str, answer: PromptAnswer) -> None:
        held.answer(session, prompt, answer.allowed)

    async def known(session: str) -> str:
        held.live(session)  # refused before the stream opens, with its reason
        return session

    @app.get("/api/sessions/{session}/events", response_class=EventSourceResponse)
    async def events(session: Annotated[str, Depends(known)]) -> AsyncIterator[ServerSentEvent]:
        """`changed`, `prompt` and `ended` carry nothing: the page asks for the state.

        `text` carries the message being written, whole, so a page that missed
        a part of it lacks nothing.
        """
        async for kind in held.events(session):
            data = markdown.render(held.text(session)) if kind == "text" else ""
            yield ServerSentEvent(event=kind, data=data)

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
