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
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from gpx_to_trip.constants.pacing import DEFAULT_FLAT_SPEED_KMH
from gpx_to_trip.constants.stops import DEFAULT_STOP_TARGETS
from gpx_to_trip.models.base import with_refs
from gpx_to_trip.models.stop_candidates import StopCandidate
from gpx_to_trip.models.stops import LocalFactCited
from gpx_to_trip.types.places import CandidateWeight, Discovered, Place
from gpx_to_trip.types.result import Issue, Refusable
from gpx_to_trip.utils.clock import Moment, add_hours, clock_text, read_clock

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
class Resolution(Refusable):
    """The candidates a call produced and what it found wrong with them.

    Empty candidates with an error among the issues means the call is refused
    and nothing should be written.
    """

    candidates: list[StopCandidate]
    issues: list[Issue] = field(default_factory=list)
    # The candidates whose decided outcome in the run's previous version this
    # call kept, by id (D-55).
    carried: list[str] = field(default_factory=list)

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
            # A place named by its ref too, as the rankings name it.
            "candidates": with_refs([c.model_dump(mode="json") for c in self.candidates]),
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
    # The day's end as it stands, buffer included (the spare_time entry's),
    # so the end with the stops taken is read, not summed by hand (D-68).
    day_end_time: str | None = None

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

    @property
    def end_with_stops(self) -> str | None:
        """The day's end with the stops taken, ``HH:MM``; None where its end is unknown."""
        if self.day_end_time is None:
            return None
        # Whole minutes, as the stops' total is quoted: the end the rider hears is
        # the quoted end plus the quoted total.
        end, _ = add_hours(read_clock(self.day_end_time), round(self.total_min) / 60.0)
        return clock_text(end)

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
            # With the stops taken, from the same clock as propose-stages.
            "day_end_time": self.end_with_stops,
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


@dataclass(frozen=True)
class StopAddition:
    """Stop time added to a day beside its budget, and what placed it.

    An addition is a decision rather than a rule's output -- a researched
    visit, a stop the rider asked for -- so it carries ``placed_by``: the
    account of what put it in the day. The budget it sits beside keeps its own
    assumptions, which is the whole point. Before this there was no third mode,
    so a day that gained a visit had to restate its whole stop time as stated
    and lost A-12's derivation of the minutes the rule produced.
    """

    name: str
    minutes: float
    placed_by: str
    at_km: float | None = None
    source_ids: list[str] = field(default_factory=list)
    # What kind of stop it is, where the rider's line said: only a meal or food
    # stop is the day's meal (D-14). None reads as no meal.
    kind: str | None = None
    # What the stop serves after the merge: its own kind and each rule mark
    # that folded into it (D-85). Empty before the merge.
    purposes: list[str] = field(default_factory=list)
    # The stop candidate the addition was resolved from, where there is one,
    # so the placement step finds its merged minutes without matching names.
    candidate_id: str | None = None
    # Where ``minutes`` came from (D-90): rider, source, effort or none. A
    # merge that gives the stop a folded mark's length gives it that mark's
    # origin. rider and source are stated: no effort mark competes with one
    # (D-85). None for a caller that does not say, so it is not stated.
    minutes_origin: str | None = None
    # Which part of the day it is in (D-107, D-109), where it was decided rather than
    # read from its kilometre: the reading's for a rider's stop, the area's for
    # a place found in a night's area. None reads by the kilometre.
    day_part: str | None = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("a stop addition must be named")
        if self.minutes < 0:
            raise ValueError("minutes must not be negative")
        if not self.placed_by.strip():
            raise ValueError(
                "a stop addition must say what placed it: minutes added to a day with no "
                "account of their own are the provenance D-05 requires an estimate to carry"
            )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DecidedStop:
    """A stop a decision placed, with the place the run's own data holds for it.

    ``place`` is None where the decision names a place this run never
    discovered. That is a real case -- a worker can establish a place discovery
    never matched -- and it leaves the cost and the weight unknown rather than
    zero.
    """

    stop: dict[str, Any]
    place: Place | None
    document: str


@dataclass(frozen=True)
class StopPosition:
    """Where a rule placed a stop, and what kind of stop it is.

    The input to matching, kept to the three fields the arithmetic needs, so
    this module stays independent of how a day is scheduled.
    """

    index: int
    kind: str
    at_km: float
    # When the rider reaches this position, where the day's own figures give
    # it. It is here because the third thing a candidate is weighed on is what
    # its mapped hours say at that moment, and None is unknown: a stop with no
    # arrival reads every candidate's hours as unknown rather than as open.
    at_time: Moment | None = None
    # The stop's own minutes, which a rule break's detour must fit inside to
    # settle on its own (D-86), and the stretch it may settle in, [from, to] km.
    minutes: float = 0.0
    window: tuple[float, float] | None = None
    # What the stop is weighed with beside its purpose (A-19): the categories it
    # asked for -- a rhythm's ``prefer``, supplies for a break that is also the
    # resupply -- and the rider's interest_categories.
    prefer: tuple[str, ...] = ()
    priority: tuple[str, ...] = ()


@dataclass(frozen=True)
class StopMatch:
    """What a discovered place did or did not establish at one stop's position.

    ``place`` is the match, None when nothing of a target category was in
    reach. ``nearest`` carries the closest candidate of every category
    searched, in reach or not, because a rider can act on "the nearest water is
    3.2 km further on" and cannot act on silence.
    """

    stop: StopPosition
    categories: tuple[str, ...]
    place: Place | None
    nearest: tuple[Place, ...]
    taken_elsewhere: Place | None = None
    # Whether the run's research settled something about the match. Carried on
    # the match rather than looked up again, so the weight a reader is shown is
    # the weight the choice was made on.
    researched: bool = False
    # How many candidates were inside the budget at this position, the chosen
    # one included. A choice of one out of one and one out of nine are not the
    # same statement, and the ranking is only inspectable with both.
    in_reach: int = 0
    # What the match's own mapped hours say at the moment the day reaches it.
    # Carried rather than read again for the same reason ``researched`` is: the
    # weight a reader is shown has to be the weight the choice was made on.
    hours: Verdict | None = None
    # A place a decision chose for this break rather than the ranking: the
    # cost and weight are reported, not used, and nothing was ranked, so how
    # many were in reach is not stated (D-40).
    decided: bool = False

    @property
    def delta_km(self) -> float | None:
        """Signed distance along the route from the stop's position to the match."""
        return None if self.place is None else self.place.at_km - self.stop.at_km

    # Candidates that rank ahead of the match, or stand in for none, but whose
    # detour is longer than the stop's minutes: offered as options, never
    # placed silently (D-86).
    beyond: tuple[Place, ...] = ()
    # The speed a detour is timed at: the rider's avg_speed_kmh or the flat one.
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH


@dataclass(frozen=True)
class EffortModelMinutes:
    """A day's break and food minutes against what the effort model owes each (D-14a).

    The closest existing type is the shortfall warnings' ``detail``, and it
    cannot hold the invariant this exists for: **the figures on every day, met
    or short**, so a reader states a met figure as well as a short one.
    ``breaks_short`` and ``food_short`` are the warnings' own test, tolerance
    and rounding share included: short exactly where a warning fires.
    """

    break_minutes: float
    break_owed_minutes: float
    breaks_short: bool
    food_minutes: float
    food_owed_minutes: float
    food_short: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class StopPlan:
    """Rest and meal stops derived for one day, and what produced them.

    ``total_minutes`` is what the day's rule-placed stops take:
    ``rest_minutes``, ``meal_minutes`` and ``resupply_minutes`` sum to it. ``break_budget_minutes`` is A-12's budget,
    computed from riding and climbing alone and split over the rest marks; the
    meal takes its own minutes beside it (D-14), so the budget
    is also the effort floor a day's breaks are checked against.
    """

    rest_minutes: float
    meal_minutes: float
    total_minutes: float
    stops: list[dict[str, Any]]
    activity_h: float
    counted_h: float
    counted_ascent_m: float
    # What the rule produced before the stops were rounded to the minute, and
    # the difference. The day's budget is the rounded figure, because that is
    # what the stops tell the rider to take; this is kept so the derivation can
    # still be checked against the parameters that produced it.
    derived_total_minutes: float
    rounding_min: float
    break_budget_minutes: float
    # A-12's food for the day: its rate over the counted riding, the floor the
    # day's food time is read against (D-14) and what its meals share.
    food_floor_minutes: float
    assumptions: dict[str, Any]
    findings: list[Issue] = field(default_factory=list)
    # Minutes of the rule's marks that folded into a rider's own stop, whether
    # or not that stop is as long (D-85). The rule's stops take the rest, so
    # total = derived + rounding - absorbed.
    absorbed_minutes: float = 0.0
    resupply_minutes: float = 0.0
    # The day's rider stops after the merge: a rule mark folded into one adds
    # its purpose, and its length where D-85 has it win -- a line with no
    # minutes that names where a meal fell keeps the meal's, not the zero floor.
    additions: list[StopAddition] = field(default_factory=list)
    # The day's break and food minutes against what the effort model owes, met or short.
    effort_model_minutes: EffortModelMinutes | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["findings"] = [finding.to_dict() for finding in self.findings]
        data["additions"] = [addition.to_dict() for addition in self.additions]
        return data


@dataclass(frozen=True)
class Placed:
    """Every stop of one day after one placement pass (D-40)."""

    stops: list[dict[str, Any]]
    matches: list[StopMatch]
    decided: list[DecidedStop]
    issues: list[Issue] = field(default_factory=list)
