"""The stops records: what placing, resolving and pricing a stop pass around.

``Verdict`` is what an ``opening_hours`` value says about one moment, ``shut``
only where the value says so. ``StopContext`` is what placement reads beyond
the day, ``InReach`` one place a break could take, ``Mark`` a stop the rule
derives before it is placed. ``Resolution`` is what a stated stop resolves to,
and ``Pricing`` with its ``PricedStop`` rows what a draft costs a day's room.

The classes a stop itself passes through are not here: ``StopPosition``,
``StopMatch``, ``DecidedStop``, ``StopPlan`` and ``StopAddition`` stay with
their modules.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from gpx_to_trip.constants.stops import DEFAULT_STOP_TARGETS
from gpx_to_trip.models.stop_candidates import StopCandidate
from gpx_to_trip.models.stops import LocalFactCited
from gpx_to_trip.types.places import CandidateWeight, Discovered, Place
from gpx_to_trip.types.result import Issue

Reading = Literal["open", "shut", "unknown"]


@dataclass(frozen=True)
class Verdict:
    """What one ``opening_hours`` value says about one moment, and why.

    ``reading`` is the answer and ``reason`` is how it was reached, because a
    verdict a reader cannot check against the value is a figure to be taken on
    trust. ``rule`` names the part of the value that decided it, where one did.
    """

    reading: Reading
    reason: str
    rule: str | None = None
    # The moment the value was read against, as a reader has to be able to
    # check it: the date and the hour, or the hour alone where no date was
    # given, or None where there was no moment to read it at.
    checked_at: str | None = None
    # The local facts the reading rests on: the date's holiday or ban status,
    # and a chain's facts as leads (D-101).
    facts: tuple[LocalFactCited, ...] = ()

    @property
    def shut(self) -> bool:
        """Whether the value *says* the place is shut. Unknown is not shut."""
        return self.reading == "shut"

    def to_dict(self) -> dict[str, str | None]:
        return {
            "reading": self.reading,
            "reason": self.reason,
            "rule": self.rule,
            "checked_at": self.checked_at,
            "local_facts": [fact.model_dump(mode="json") for fact in self.facts],
        }


@dataclass(frozen=True)
class StopContext:
    """What placing a variant's stops reads beyond the day: the pass and its rules.

    The closest existing type is :class:`~gpx_to_trip.types.places.Discovered`, and it
    cannot hold the invariant this exists for: **one placement setting for
    every variant of a proposal**, so two variants differ by their splits and
    their granularity, never by the rules their stops were placed under.
    """

    discovered: Discovered
    targets: Mapping[str, Sequence[str]] = field(default_factory=lambda: dict(DEFAULT_STOP_TARGETS))
    # What the run's research settled something about, by OSM reference. Empty
    # at §4, which runs before research; §6's adjustment reads the merge (D-87).
    researched: Collection[tuple[str, int]] = frozenset()
    # The rider's interest_categories: what the readings name first (D-53, D-65).
    priority: Sequence[str] = ()


@dataclass(frozen=True)
class InReach:
    """One place a break could take, with the figures it would be placed on.

    The closest existing type is :class:`StopMatch`, which records the one
    place a stop *took*; this is every place it *could* take, which the match
    discards after ranking (D-60: a recorded run computed Tkalnia's reach cost
    by hand to settle a break).
    """

    place: Place
    detour_min: float
    weight: CandidateWeight
    hours: Verdict


@dataclass(frozen=True)
class Resolution:
    """The candidates a call produced and what it found wrong with them.

    Empty candidates with an error among the issues means the call is refused
    and nothing should be written.
    """

    candidates: list[StopCandidate]
    issues: list[Issue] = field(default_factory=list)
    # The candidates whose decided outcome in the run's previous version this
    # call kept, by id (D-55).
    carried: list[str] = field(default_factory=list)

    @property
    def refused(self) -> bool:
        return any(issue.severity == "error" for issue in self.issues)

    def counts(self) -> dict[str, int]:
        # "area" answers a pin (D-103), counted only where there is one.
        counts = {"place": 0, "position": 0, "unresolved": 0}
        for candidate in self.candidates:
            resolution = candidate.outcome.resolution
            counts[resolution] = counts.get(resolution, 0) + 1
        return counts

    def to_dict(self) -> dict[str, Any]:
        return {
            "counts": self.counts(),
            "carried": list(self.carried),
            "candidates": [c.model_dump(mode="json") for c in self.candidates],
        }


@dataclass(frozen=True)
class PricedStop:
    """One drafted stop with what it costs the day.

    The closest existing type is :class:`InReach`, and it cannot hold
    the invariant this exists for: **the rider's minutes beside the detour** --
    a place in reach is priced against a break's minutes, this against what
    the agent proposes the rider spend there.
    """

    name: str | None
    place: str | None
    at_km: float
    minutes: float
    detour_min: float

    @property
    def cost_min(self) -> float:
        return self.minutes + self.detour_min


@dataclass(frozen=True)
class Pricing:
    """A draft's stops priced against one day's room.

    The closest existing type is a ``spare_time`` entry, and it cannot hold
    the invariant this exists for: **the room set against named stops, each
    costing its detour** -- the entry says how much room a day has, this what
    a proposal would spend of it, in the order it would spend it.
    """

    day: int
    stops: list[PricedStop]
    detour_speed_kmh: float
    agreed_minutes: float | None
    room_minutes: float | None
    buffer_minutes: float | None

    @property
    def total_min(self) -> float:
        return sum(stop.cost_min for stop in self.stops)

    @property
    def fit_count(self) -> int | None:
        """How many stops, in order, fit the room; None where the room is unknown."""
        if self.room_minutes is None:
            return None
        spent, count = 0.0, 0
        for stop in self.stops:
            spent += stop.cost_min
            if spent > self.room_minutes + 1e-9:
                break
            count += 1
        return count

    def to_dict(self) -> dict[str, Any]:
        total = self.total_min
        running = 0.0
        rows = []
        for stop in self.stops:
            running += stop.cost_min
            rows.append(
                {
                    "name": stop.name,
                    "place": stop.place,
                    "at_km": round(stop.at_km, 3),
                    "minutes": stop.minutes,
                    "detour_min": round(stop.detour_min, 1),
                    "cost_min": round(stop.cost_min, 1),
                    "running_min": round(running, 1),
                }
            )
        return {
            "day": self.day,
            "detour_speed_kmh": self.detour_speed_kmh,
            "stops": rows,
            "minutes": round(sum(stop.minutes for stop in self.stops), 1),
            "detour_min": round(sum(stop.detour_min for stop in self.stops), 1),
            "total_min": round(total, 1),
            "agreed_minutes": self.agreed_minutes,
            "over_agreed_min": (
                None if self.agreed_minutes is None else round(total - self.agreed_minutes, 1)
            ),
            "buffer_minutes": self.buffer_minutes,
            "room_minutes": self.room_minutes,
            "room_left_min": (
                None if self.room_minutes is None else round(self.room_minutes - total, 1)
            ),
            "fit_count": self.fit_count,
        }


@dataclass
class Mark:
    """One stop of the merge: a rule's mark or a rider's stop, and what it serves.

    Internal to the merge. ``purposes`` starts with the mark's own and gains
    each lower mark that folded into it; ``rule`` says which rule placed a rule
    mark (``rhythm`` or ``effort``), None for the rider's. ``folded_h`` is the
    riding hour each folded mark was due at, so what a fold took away can be
    read where the mark would have stood (D-89).
    """

    h: float
    kind: str
    rule: str | None
    purposes: list[str]
    addition: int | None = None
    folded_h: list[float] = field(default_factory=list)
