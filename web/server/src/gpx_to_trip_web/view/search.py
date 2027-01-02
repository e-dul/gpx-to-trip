"""The search for places along the route while it runs, from its queries (D-113)."""

from __future__ import annotations

from datetime import UTC, datetime

from gpx_to_trip.utils.geo import cumulative_distances_m
from gpx_to_trip_web.library.recording import SEARCH, Query, Recording
from gpx_to_trip_web.shown import Shown

# A category in the rider's words; one not named here is shown by its own name.
KINDS = {
    "overnight": "places to stay",
    "supplies": "shops",
    "attraction": "sights",
    "rest": "rest places",
    "natural": "nature",
    "settlement": "towns and villages",
}
END_KM = 0.05  # a query's kilometres are rounded


class Search(Shown):
    """``found``: the kinds found up to the route's end so far, in the order they were."""

    started: datetime
    seconds: float
    found: list[str]


def search(recording: Recording, at: datetime) -> Search | None:
    """The search under way: from its first query, written before it is sent, to its call's end."""
    over = [c.at for c in recording.commands + recording.failed if c.name == SEARCH and c.at <= at]
    over += [loss.at for loss in recording.losses if SEARCH in loss.call and loss.at <= at]
    since = max(over, default=datetime.min.replace(tzinfo=UTC))
    sent = [d.at for d in recording.documents if d.kind == "query" and since < d.at <= at]
    if not sent:
        return None
    answered = [q for q in recording.queries if since < q.at <= at]
    return Search(
        started=sent[0],
        seconds=(at - sent[0]).total_seconds(),
        found=_found(recording, answered),
    )


def _found(recording: Recording, answered: list[Query]) -> list[str]:
    """A long route is asked about in parts, and a kind counts once its last part is answered."""
    length = recording.keep("length", lambda: cumulative_distances_m(recording.track)[-1] / 1000)
    return [
        KINDS.get(kind, kind.replace("_", " "))
        for kind in dict.fromkeys(q.category for q in answered)
        if any(q.category == kind and q.status == "ok" for q in answered)
        and any(
            q.category == kind and q.status != "failed" and q.to_km >= length - END_KM
            for q in answered
        )
    ]
