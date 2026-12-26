"""The local_facts records: pure data that more than one module passes around."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stops import LocalFactCited


@dataclass(frozen=True)
class DayFacts:
    """One date in one country, as the store reads it.

    ``holiday``, ``ban`` and ``early_closing`` are each True, False or None,
    unknown. ``unknown_why`` says why one is unknown; ``facts`` are the
    local facts each known answer rests on.

    The closest existing type is :class:`~gpx_to_trip.models.stops.StopHours`,
    one value read at one moment, and it cannot hold the invariant this exists
    for: **one date's status, read once for every place read on it**, with
    the ban's coverage beside it so each place is read against the same rule.
    """

    date: dt.date
    country: str | None
    holiday: bool | None
    ban: bool | None
    early_closing: bool | None
    covers: tuple[str, ...]
    unknown_why: str | None = None
    facts: tuple[LocalFactCited, ...] = field(default_factory=tuple)

    @property
    def status(self) -> str:
        """The day in one word: ban, early_closing, holiday, ordinary, or unknown."""
        if self.ban:
            return "ban"
        if self.early_closing:
            return "early_closing"
        if self.holiday:
            return "holiday"
        if None in (self.holiday, self.ban, self.early_closing):
            return "unknown"
        return "ordinary"

    def to_dict(self) -> dict[str, object]:
        return {
            "date": self.date.isoformat(),
            "country": self.country,
            "status": self.status,
            "holiday": self.holiday,
            "ban": self.ban,
            "early_closing": self.early_closing,
            "covers": list(self.covers),
            "unknown_why": self.unknown_why,
            "facts": [fact.model_dump(mode="json") for fact in self.facts],
        }

    @property
    def restricts(self) -> bool:
        """Whether the places a ban covers read unknown today: a ban, an early closing, or not known."""
        return self.ban is not False or self.early_closing is not False

    def restriction(self) -> str:
        """Why a covered place reads unknown on this date, in words."""
        where = self.country or "the route's country"
        on = self.date.strftime("%a %Y-%m-%d")
        if self.ban:
            return f"{on} is a trading-ban day in {where}, so its mapped hours do not hold"
        if self.early_closing:
            return f"{on} is a day shops close early in {where}, so its mapped hours do not hold"
        unknown = (
            "whether a trading ban closes shops"
            if self.ban is None
            else "whether shops close early"
            if self.early_closing is None
            else "the day's status"
        )
        return (
            f"{unknown} in {where} on {on} is unknown ({self.unknown_why}), so its mapped hours "
            "may not hold"
        )


@dataclass(frozen=True)
class LocalFacts:
    """The request's route as dates read in its countries: the stretch at a kilometre (A-03, D-101).

    The closest existing type is :class:`TripRequest`, which holds the
    stretches and the start date but not the store, and a reader of a date
    needs both together, one reading per date and country however many places
    are read on it.
    """

    request: TripRequest
    # Every fact a reading through these local facts rested on, by id: what a
    # day's stops cite is looked up here, so the day holds each once.
    cited: dict[str, LocalFactCited] = field(default_factory=dict, compare=False)

    def country_at(self, km: float | None) -> str | None:
        stretch = self.request.stretch_at(km)
        return stretch.country if stretch is not None else None
