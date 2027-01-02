"""The planners behind the web UI, one per run, and when each takes a message.

A conversation is addressed by its session's id, which the run records
(`planner_session`), so it has one address before the run is made and after.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from uuid import uuid4

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient
from pydantic import Field

from gpx_to_trip_web.library.conversation import Standing, standing
from gpx_to_trip_web.library.recording import before_a_run
from gpx_to_trip_web.library.runs import Library, NotFound, in_progress, projects_folder, stamp
from gpx_to_trip_web.session import launch
from gpx_to_trip_web.session.elsewhere import held_elsewhere
from gpx_to_trip_web.session.planner import Background, Client, Event, Lost, Planner, Prompt
from gpx_to_trip_web.shown import Shown
from gpx_to_trip_web.view.conversation import ChatItem, chat

LOOK_S = 1.0  # how often a listened run's files are looked at
RIDERS = launch.Setup()
ORDER: tuple[Event, ...] = ("prompt", "text", "changed", "ended")


class Refused(Exception):
    """What was asked is not done now; the message says why."""


class Live(Shown):
    """What no file of the run says: whether the planner works, and what it waits for.

    ``question``: the number of the newest planner message, which an answer
    names. ``elsewhere``: another process holds the session, a terminal's say,
    and whether it works is not known here. ``cut``: the run is open, its last turn has no end
    and nobody is working on it. ``chat``: the conversation while there is no run to show it.
    """

    session: str
    run: str | None
    working: bool
    elsewhere: bool
    question: int
    cut: bool
    closed: bool
    text: str = ""
    prompts: list[Prompt] = Field(default_factory=list)
    background: list[Background] = Field(default_factory=list)
    problem: str | None = None
    chat: list[ChatItem] = Field(default_factory=list)


class Listener:
    """What one page has not been told yet: each kind once, however often it happened."""

    def __init__(self) -> None:
        self._kinds: set[Event] = {"changed"}  # a page that connects asks for the state
        self._some = asyncio.Event()
        self._some.set()

    def tell(self, kind: Event) -> None:
        self._kinds.add(kind)
        self._some.set()

    async def next(self, seconds: float) -> set[Event]:
        try:
            await asyncio.wait_for(self._some.wait(), seconds)
        except TimeoutError:
            pass
        kinds, self._kinds = self._kinds, set()
        self._some.clear()
        return kinds


class Sessions:
    def __init__(
        self,
        library: Library,
        client: Callable[[ClaudeAgentOptions], Client] = ClaudeSDKClient,
        cwd: Path = launch.REPO,
        projects: Path | None = None,
        scratch: Path = launch.SCRATCH,
        setup: launch.Setup = RIDERS,
    ) -> None:
        self._library = library
        self._client = client
        self.cwd = cwd  # the folder the planner works in
        self._projects = projects or projects_folder()
        self._scratch = scratch
        self._setup = setup
        self._planners: dict[str, Planner] = {}
        self._runs: dict[str, Path] = {}
        self._leaving = False
        self._listeners: defaultdict[str, set[Listener]] = defaultdict(set)

    async def start(self, text: str) -> str:
        """A new session, opened with the rider's request; its id."""
        session = str(uuid4())
        try:
            await self._connect(session, text)
        except Refused:
            del self._planners[session]  # nobody was given its id
            raise
        return session

    async def say(self, session: str, text: str, answers: int) -> None:
        """Take the rider's message, or refuse it (D-119).

        Nothing is awaited between the checks and the planner's `working`, so
        of two messages sent at once one is refused.
        """
        run = self._known(session)
        planner = self._planners.get(session)
        if planner is not None and planner.working:
            raise Refused("the planner is working")
        if run is not None and not in_progress(run):
            raise Refused("the run is closed")
        if self._elsewhere(session):
            raise Refused("the session is open elsewhere, in a terminal perhaps: close it there")
        if answers != self._standing(session).turns:
            raise Refused("the planner has written since")
        if planner is not None and planner.connected:
            await planner.say(text)
        else:
            await self._connect(session, text)

    async def stop(self, session: str) -> None:
        planner = self._planner(session)
        if not planner.working or not planner.connected:
            raise Refused("no turn is running")
        await planner.stop()

    def answer(self, session: str, prompt: str, allowed: bool) -> None:
        if not self._planner(session).answer(prompt, allowed):
            raise Refused("this is not waiting for an answer")

    def live(self, session: str) -> Live:
        run = self._known(session)
        planner = self._planners.get(session)
        stands = self._standing(session)
        working = planner is not None and planner.working
        elsewhere = self._elsewhere(session)
        closed = run is not None and not in_progress(run)
        shown = Live(
            session=session,
            run=run.name if run else None,
            working=working,
            elsewhere=elsewhere,
            question=stands.turns,
            cut=not (working or elsewhere or stands.ended or closed),
            closed=closed,
        )
        if planner is not None:
            shown.text = planner.text
            shown.prompts = planner.prompts
            shown.background = planner.background
            shown.problem = planner.problem
        said = before_a_run(self._transcript(session)) if run is None else None
        if said is not None:
            shown.chat = chat(said, said.messages[-1].at)
        return shown

    def text(self, session: str) -> str:
        planner = self._planners.get(session)
        return planner.text if planner else ""

    async def events(self, session: str) -> AsyncIterator[Event]:
        """What happens in a conversation, as it happens.

        Its files are looked at meanwhile, and whether another process holds it.
        """
        listener = Listener()
        self._listeners[session].add(listener)
        try:
            seen = self._stamp(session)
            while not self._leaving:
                kinds = await listener.next(LOOK_S)
                now = self._stamp(session)
                if now != seen:
                    kinds.add("changed")
                    seen = now
                for kind in ORDER:
                    if kind in kinds:
                        yield kind
        finally:
            self._listeners[session].discard(listener)

    def leave(self) -> None:
        """End every page's stream: the server stops, and would wait for them."""
        self._leaving = True
        for session in list(self._listeners):
            self._tell(session, "changed")

    async def close(self) -> None:
        await asyncio.gather(*(planner.close() for planner in self._planners.values()))

    async def _connect(self, session: str, text: str) -> None:
        """A session with a transcript is taken up again, another is started under this id."""
        resumed = self._transcript(session).is_file()
        if not resumed and self._run(session) is not None:
            raise Refused("its session was held in another folder, or its transcript is gone")
        planner = Planner(
            lambda ask, note: launch.options(
                session,
                resumed,
                self.cwd,
                self._projects,
                self._scratch,
                ask,
                note,
                self._setup,
            ),
            self._client,
            lambda kind: self._tell(session, kind),
            lambda: self._over(session),
        )
        self._planners[session] = planner
        try:
            await planner.start(text)
        except Lost as problem:
            raise Refused(str(problem)) from problem

    def _tell(self, session: str, kind: Event) -> None:
        for listener in self._listeners[session]:
            listener.tell(kind)

    def _over(self, session: str) -> bool:
        run = self._run(session)
        return run is not None and not in_progress(run)

    def _elsewhere(self, session: str) -> bool:
        """A planner of this server's own is listed by the harness too, so it is not asked about."""
        planner = self._planners.get(session)
        if planner is not None and (planner.working or planner.connected):
            return False
        return held_elsewhere(session, self._projects)

    def _planner(self, session: str) -> Planner:
        if session not in self._planners:
            self._known(session)
            raise Refused("the planner is not running")
        return self._planners[session]

    def _known(self, session: str) -> Path | None:
        """The session's run, None before it is made; a session of neither kind is not taken."""
        run = self._run(session)
        if run is None and session not in self._planners:
            raise NotFound("this conversation had no run yet and is lost: start again")
        return run

    def _run(self, session: str) -> Path | None:
        if session not in self._runs:
            run = self._library.planned_by(session)
            if run is None:
                return None
            self._runs[session] = run
        return self._runs[session]

    def _transcript(self, session: str) -> Path:
        return self._projects / launch.project_folder(self.cwd) / f"{session}.jsonl"

    def _standing(self, session: str) -> Standing:
        return standing(self._transcript(session))

    def _stamp(self, session: str):
        files = stamp(self._run(session), self._transcript(session))
        return files, self._elsewhere(session)
