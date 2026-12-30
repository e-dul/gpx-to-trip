"""Everything the web UI shows at a moment: a function of what the run held then (D-113)."""

from __future__ import annotations

from gpx_to_trip_web.library.recording import Recording
from gpx_to_trip_web.shown import Shown
from gpx_to_trip_web.view.conversation import ChatItem, Moment, Worker, chat, workers
from gpx_to_trip_web.view.route import MapView, map_view
from gpx_to_trip_web.view.search import Search, search


class State(Shown):
    index: int
    chat: list[ChatItem]
    working: bool
    workers: list[Worker]
    search: Search | None
    map: MapView | None
    reports: list[int]


def state_now(recording: Recording, last: Moment) -> State:
    """What the run shows after all it holds, the newest being later than its ``last`` moment."""
    held = [*recording.messages, *recording.documents, *recording.commands]
    return state_at(recording, last.model_copy(update={"at": max(row.at for row in held)}))


def state_at(recording: Recording, moment: Moment) -> State:
    at = moment.at
    items = chat(recording, at)
    held = [d for d in recording.documents if d.at <= at]
    return State(
        index=moment.index,
        chat=items,
        working=bool(items) and (items[-1].kind == "rider" or items[-1].running),
        workers=workers(recording, at),
        search=search(recording, at),
        map=map_view(recording, at) if recording.created_at <= at else None,
        reports=[d.number for d in held if d.kind == "report"],
    )
