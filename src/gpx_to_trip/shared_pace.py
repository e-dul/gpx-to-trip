"""The Wikimedia pace every command beside the runs keeps together (D-80b).

Two commands may ask at once -- each day's prefetch, or one the planner waits
for beside one in the background -- and Wikimedia counts them as one client.
What they must agree on is a few small files under ``root``: ``pace.json``, when
the last search ended, the minute's starts and the waits asked for; and locks
held while a request is out, one for the searches and ``WIKIMEDIA_IN_FLIGHT``
for all.

The locks are the system's (``flock``), so a command that dies releases its own
and leaves nothing to clean up. Each is taken on a descriptor of its own, so two
threads of one command exclude each other as two commands do.

Nothing here may fail a planning step. A folder that cannot be written and a
system without these locks are an ``OSError``, on which ``prefetch.pace`` goes on
with the command's own pace; a damaged ``pace.json`` reads as empty; a time
ahead of the clock, as after the clock was set back, is dropped.
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import asdict, dataclass, field
from pathlib import Path

from gpx_to_trip.constants.network import RETRY_CEILING_S, WIKIMEDIA_IN_FLIGHT, WIKIMEDIA_PER_MINUTE
from gpx_to_trip.prefetch.pace import Held

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None  # type: ignore[assignment]

__all__ = ["SharedPace"]

# Between two looks at a lock that another request holds.
_POLL_S = 0.05


@dataclass
class _State:
    """What ``pace.json`` holds, in seconds since the epoch; a wait as (set at, until)."""

    search_ended: float = 0.0
    starts: list[float] = field(default_factory=list)
    held: tuple[float, float] = (0.0, 0.0)
    searches_held: tuple[float, float] = (0.0, 0.0)


def _read(text: str) -> _State:
    try:
        row = json.loads(text)
        return _State(
            float(row["search_ended"]),
            [float(start) for start in row["starts"]],
            (float(row["held"][0]), float(row["held"][1])),
            (float(row["searches_held"][0]), float(row["searches_held"][1])),
        )
    except (ValueError, KeyError, TypeError, IndexError):
        return _State()


def _left(wait: tuple[float, float], now: float) -> float:
    """What is left of a wait; none of one set in the future, whose clock is not this one's."""
    asked_at, until = wait
    return max(until - now, 0.0) if asked_at <= now else 0.0


class SharedPace:
    """The turns of one folder's commands; ``prefetch.pace.Pace`` asks it for each request."""

    def __init__(
        self,
        root: str | Path,
        *,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.root = Path(root)
        self._sleep = sleep
        self._clock = clock

    def take(self, *, search: bool, planner_waits: bool, interval_s: float) -> Callable[[], None]:
        """Wait for a request's turn; the call returned ends it.

        A search starts ``interval_s`` after the last one ended, whoever sent it.

        Raises ``Held`` where Wikimedia asked for more than the ceiling, and
        ``OSError`` where the files cannot be used.
        """
        locks: list[int] = []
        try:
            if search and planner_waits:
                locks.append(self._planner_ahead())
            if search:
                locks.append(self._search_turn(planner_waits, interval_s))
            locks.append(self._slot())
            self._budgeted()
            self._wait_held()
        except BaseException:
            _release(locks)
            raise

        def end() -> None:
            try:
                if search:
                    # The request is over either way: a file lost now fails nothing.
                    with suppress(OSError), self._state() as state:
                        state.search_ended = self._clock()
            finally:
                _release(locks)

        return end

    def ahead(self) -> Callable[[], None]:
        """Keep background searches back until the call returned is made."""
        lock = self._planner_ahead()
        return lambda: _release([lock])

    def hold(self, seconds: float, *, search: bool) -> None:
        """Hold every command's requests for ``seconds``, or its searches alone."""
        with self._state() as state:
            now = self._clock()
            until = now + max(seconds, _left(state.searches_held if search else state.held, now))
            if search:
                state.searches_held = (now, until)
            else:
                state.held = (now, until)

    def _lock(self, name: str, *, shared: bool = False, wait: bool = True) -> int | None:
        """A lock on one of the folder's files, as its descriptor; None where taken and not waited."""
        if fcntl is None:
            raise OSError("this system has no file locks of the kind used")
        self.root.mkdir(parents=True, exist_ok=True)
        handle = os.open(self.root / name, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(
                handle,
                (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | (0 if wait else fcntl.LOCK_NB),
            )
        except BlockingIOError:
            os.close(handle)
            return None
        except BaseException:
            os.close(handle)
            raise
        return handle

    def _taken(self, name: str, *, shared: bool = False) -> int:
        handle = self._lock(name, shared=shared)
        assert handle is not None, "a lock waited for is held"
        return handle

    @contextmanager
    def _state(self) -> Iterator[_State]:
        """``pace.json`` read and written back as one step among the commands."""
        handle = self._taken("pace.json")
        try:
            size = os.fstat(handle).st_size
            state = _read(os.pread(handle, size, 0).decode("utf-8", "replace"))
            yield state
            text = json.dumps(asdict(state)).encode("utf-8")
            os.ftruncate(handle, 0)
            os.pwrite(handle, text, 0)
        finally:
            _release([handle])

    def _planner_ahead(self) -> int:
        """Said by each command with a search the planner waits for; several may at once."""
        return self._taken("planner.lock", shared=True)

    def _planner_waiting(self) -> bool:
        handle = self._lock("planner.lock", wait=False)
        if handle is None:
            return True
        _release([handle])
        return False

    def _search_turn(self, planner_waits: bool, interval_s: float) -> int:
        """The one search's lock, its interval and any wait over, the planner's taken first."""
        while True:
            while not planner_waits and self._planner_waiting():
                self._sleep(_POLL_S)
            turn = self._taken("search.lock")
            try:
                with self._state() as state:
                    now = self._clock()
                    since = now - state.search_ended
                    wait = max(
                        interval_s - since if since >= 0 else 0.0,
                        _left(state.searches_held, now),
                    )
                if wait > 0:
                    self._sleep(wait)
                # Asked again once it is this one's turn: the planner's may have come since.
                if planner_waits or not self._planner_waiting():
                    return turn
            except BaseException:
                _release([turn])
                raise
            _release([turn])

    def _slot(self) -> int:
        """One of the requests in flight."""
        while True:
            for number in range(1, WIKIMEDIA_IN_FLIGHT + 1):
                handle = self._lock(f"flight-{number}.lock", wait=False)
                if handle is not None:
                    return handle
            self._sleep(_POLL_S)

    def _budgeted(self) -> None:
        """Count this start, once the last minute holds fewer than ``WIKIMEDIA_PER_MINUTE``."""
        while True:
            with self._state() as state:
                now = self._clock()
                state.starts = [s for s in state.starts if 0 <= now - s < 60.0]
                if len(state.starts) < WIKIMEDIA_PER_MINUTE:
                    state.starts.append(now)
                    return
                wait = 60.0 - (now - min(state.starts))
            self._sleep(wait)

    def _wait_held(self) -> None:
        while True:
            with self._state() as state:
                left = _left(state.held, self._clock())
            if left <= 0:
                return
            if left > RETRY_CEILING_S:
                raise Held(f"not sent: the service asked for a wait, {left:.0f} s of it left")
            self._sleep(left)


def _release(handles: list[int]) -> None:
    """Close each lock's descriptor, which releases it."""
    for handle in handles:
        os.close(handle)
