"""A stop on the wire: the planned stop and its components, a stretch's backups, and a stop line's id.

§3.1's readings and candidates are `stop_candidates`.
"""

from __future__ import annotations

import datetime as dt
import hashlib
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    PositiveInt,
)
from pydantic.json_schema import SkipJsonSchema

from gpx_to_trip.models.base import (
    MAX_LIST_ITEMS,
    PLACE_REF_PATTERN,
    DayPart,
    OneLine,
    PlaceRef,
    StopKind,
    StrictModel,
)
from gpx_to_trip.models.country_facts import FactSource
from gpx_to_trip.utils.text import slug


class NearestCandidate(PlaceRef):
    """The closest discovered place of one category to a stop that stayed a position.

    Reported whether or not it was within reach, because a rider can act on
    "the nearest water is 3.2 km further on" and cannot act on silence.
    """

    category: str
    name: str | None = Field(
        default=None,
        description="None for a place mapped without a name. Not a reason to omit it.",
    )
    what: str | None = Field(
        default=None,
        description=(
            "The tags the category matched on, which are the whole of what identifies an "
            "unnamed place: a picnic site and a bench are both rest matches and are not "
            "the same offer to a rider."
        ),
    )
    at_km: NonNegativeFloat
    delta_km: float = Field(
        description="Signed distance along the route from the stop to the place."
    )
    offset_m: NonNegativeFloat = Field(
        description="Straight line from the place to the nearest recorded track point."
    )
    detour_min: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "Riding out to it and back, in minutes: twice the offset at the detour speed, "
            "a straight-line lower bound (D-86)."
        ),
    )
    source_ids: list[str] = Field(
        default_factory=list,
        description=(
            "The discovery records of its category, as a stop's and an alternative's: "
            "sources the plan holds, so source_ids_resolve can follow them."
        ),
    )


class StopSearch(StrictModel):
    """What was looked for at a stop that is still a position, and not found.

    A derived stop in a run that has searched for places is no longer a stop
    with nothing known about it: something was looked for and the answer was
    negative. This records the negative result in fields rather than in prose,
    so a check can see it and a reader does not have to parse a sentence for
    the figures.
    """

    categories: list[str] = Field(
        description=(
            "The categories admissible for this stop's kind that this run searched and "
            "got an answer for. One never queried, or whose query failed, belongs in "
            "not_searched instead: claiming it was looked for is the failure this whole "
            "record exists to remove."
        )
    )
    not_searched: list[str] = Field(
        default_factory=list,
        description=(
            "Categories admissible for this kind the run has no answer for, never searched "
            "or failed, so the negative result does not cover them: the discovery "
            "document says which failed (D-84). Searching one may still find a place."
        ),
    )
    window_km: list[NonNegativeFloat] | None = Field(
        default=None,
        description=(
            "The stretch searched, [from, to] in km: the merge window around the stop's "
            "position, a quarter hour of riding either side (A-18, D-86)."
        ),
    )
    radius_m: dict[str, float] = Field(
        default_factory=dict,
        description="The corridor radius each category was discovered within.",
    )
    nearest: list[NearestCandidate] = Field(
        default_factory=list,
        description="The closest candidate of each category searched, in the window or not.",
    )


class StopWeight(StrictModel):
    """What a candidate was worth when a stop was placed, and what said so.

    The components travel with the figure because a bare multiplier is a score
    this project cannot justify, while "roofed, named, researched" is a
    statement a reader can check against the place's own tags and the run's own
    research.
    """

    value: float = Field(description="1.0 plus the weight of each component below (D-87).")
    components: list[str] = Field(
        default_factory=list,
        description="The tags, and the research, that produced the figure. Empty is 1.0.",
    )


class LocalFactCited(StrictModel):
    """A local fact a reading rests on, as a plan cites it: its words, page and date (D-101).

    The closest existing type is ``FactSource``, the page alone, and it cannot
    hold the invariant this exists for: **the statement a reading used, beside
    the page it came from**, so a plan's assumption says what was read, not
    only where. A day holds each once and the stops' hours readings cite it
    by ``id``, so a fact read at every shop of a ban day is stored once.
    """

    id: str = Field(pattern=r"^lf-[0-9a-f]{8}$")
    statement: str
    url: str
    title: str
    retrieved: dt.date

    @classmethod
    def of(cls, statement: str, source: FactSource) -> LocalFactCited:
        """The fact as cited, its id derived from what it says and where: one id on every day."""
        key = f"{statement}|{source.url}|{source.retrieved.isoformat()}"
        return cls(
            id="lf-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:8],
            statement=statement,
            url=str(source.url),
            title=source.title,
            retrieved=source.retrieved,
        )


Reading = Literal["open", "shut", "unknown"]


class StopHours(StrictModel):
    """What the run's own mapped hours say about the moment the day arrives.

    A lead, not verification (D-11, D-29). The value is crowd-sourced, often
    absent, and read by a parser that gives up on the parts of the syntax it
    does not know -- so ``reading`` is ``"unknown"`` far more often than it is
    anything else, and an unknown is never a closure (D-04). It is recorded
    rather than recomputed because `validate` reads the plan and not the
    places, and because a reader has to be able to see which value was read,
    at what moment, and how.
    """

    opening_hours: str | None = Field(
        default=None,
        description="The place's own mapped value, or None where it carries none.",
    )
    checked_at: str | None = Field(
        default=None,
        description=(
            "The moment it was read against: the day's date and the hour the rider "
            "reaches the stop, or the hour alone where the date is unknown."
        ),
    )
    reading: Reading = Field(
        default="unknown",
        description=(
            "What the value says at that moment. 'shut' is a mapped closure worth acting "
            "on; 'unknown' covers an absent value, an unreadable one, and a missing date."
        ),
    )
    reason: str = Field(
        description="How the reading was reached, so it can be checked against the value."
    )
    rule: str | None = Field(
        default=None, description="The part of the value that decided it, where one did."
    )
    local_facts: list[str] = Field(
        default_factory=list,
        description=(
            "The ids of the local facts the reading rests on (D-101): a public holiday, a "
            "trading-ban day, a chain's hours as a lead, each held once in the day's "
            "local_facts. Package data, not a source this run retrieved, so never in the "
            "run's sources register."
        ),
    )

    @property
    def shut(self) -> bool:
        """Whether the value *says* the place is shut. Unknown is not shut."""
        return self.reading == "shut"


class StopPlacement(StrictModel):
    """The three criteria one stop was placed against, as figures (D-40).

    Position, detour and candidate weight are one step and one record, so the
    arithmetic happens once and a reader never recomputes it. A figure the run
    does not have is None and says why in ``unknown``: a stop whose place was
    never discovered has an unknown detour, which is not a detour of zero.

    ``placed_by`` separates the ways a stop comes to be placed. For a
    rule-placed stop the weight and the detour *chose* the place -- the best
    weight inside the merge window whose detour fits the stop's minutes (D-86).
    For a decided one they are reported about a place the decision already
    named, and a detour longer than the stop is a warning rather than a
    refusal: the rider's judgement outranks the weight, and this records what
    it cost. The detour itself is the stop's ``detour_min``.
    """

    placed_by: Literal["rhythm", "effort", "decision"] = Field(
        description=(
            "Which rule placed the stop -- the rider's rhythm or the effort model (A-12) -- or "
            "decision, where a decision named the place (D-85)."
        )
    )

    position_at_km: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "Where the stop stood before it took a place: the rule's riding-time mark, or "
            "the position the decision stated. The stop's own at_km is the place's."
        ),
    )
    place_ref: Annotated[str, Field(pattern=PLACE_REF_PATTERN)] | None = Field(
        default=None,
        description=(
            "The discovered place the stop took, as its OpenStreetMap ref ('node/123'): what "
            "the day's backups leave out and the meal's reading reads its place by (D-88)."
            " None for a stop that stayed a position, and an area."
        ),
    )
    within_stop_time: bool | None = Field(
        default=None,
        description=(
            "Whether the stop's detour fits inside its own minutes, the bound a rule-placed "
            "break settles within (D-86). None where the detour is unknown; false on a "
            "decided stop is detour_exceeds_stop_time, never a silent correction."
        ),
    )
    weight: StopWeight | None = Field(
        default=None, description="What the place was worth, and which tags and findings said so."
    )
    researched: bool = Field(
        default=False,
        description=(
            "Whether the run's research settled something about this place, citing a "
            "source. One component of the weight; it orders candidates and buys no reach."
        ),
    )
    candidates_in_reach: int | None = Field(
        default=None,
        description=(
            "How many candidates were inside the merge window at this position, so a choice "
            "of one out of one reads differently from one out of nine. None for a decided "
            "stop, which ranked nothing."
        ),
    )
    hours: StopHours | None = Field(
        default=None,
        description=(
            "What the run's own mapped opening hours say about the hour the rider reaches "
            "this place. Absent where no placement read them; a reading of 'shut' is one "
            "component of the weight above and a lead, never a verified closure (D-40)."
        ),
    )
    unknown: str | None = Field(
        default=None,
        description="Why a figure above is None. Set whenever one is, so none reads as zero.",
    )


class NearbyPlaces(StrictModel):
    """What one category holds around a labelled window or stop.

    The closest existing type is :class:`StopSpan`'s ``count``, and it cannot
    hold the invariant this exists for: **every searched category's count
    beside the label, with names to read it by** -- a span counts the one
    category that made it. Up to three names, the nearest first; the count is
    every place, named or not (D-83). Three mapped restaurants
    are three mapped restaurants, never a promise of food (D-11, D-29, L-08).
    """

    count: NonNegativeInt
    names: list[str] = Field(default_factory=list, max_length=3)


# A label's fields, shared by a window and a stop (D-83).
SETTLEMENTS_DESCRIPTION = (
    "The settlements this is called by: for a span, every place node whose at_km falls "
    "inside it, by rank then route order; for a point stop, the nearest node within the "
    "settlement radius. With no node, the town most addresses there give. Empty where the "
    "pass searched settlements and neither is there, so "
    "the stretch is a kilometre range and never a town; None where it did not search them."
)
NEAR_DESCRIPTION = (
    "What each searched category holds in it: for a span, the places inside it; for a "
    "point stop, those within the settlement radius, the nearest first. None where no "
    "pass was read."
)


class StopSpan(StrictModel):
    """The area a stop covers when it is a stretch of route rather than a point.

    An area allowance for a dense centre, where the stop is time spent among
    many candidates rather than at one of them. The density is carried as
    figures with their provenance because the rule requires it measured and
    reported; prose would put it past every check.
    """

    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    category: str = Field(description="The category whose density defines the area.")
    count: int = Field(ge=0, description="Candidates of that category inside the span.")
    per_km: float | None = Field(
        default=None,
        description=(
            "count divided by the span, as reported. None where the span has no length, "
            "which makes the figure unknown rather than zero."
        ),
    )
    unknown_km: list[tuple[float, float]] = Field(
        default_factory=list,
        description=(
            "Kilometres on the span's edge whose category was never counted, as "
            "(from_km, to_km). Present means the span stops where the search failed, so "
            "the count is a floor over a stretch that may run further."
        ),
    )
    per_km2: float | None = Field(
        default=None,
        description=(
            "Candidates per square kilometre of searched corridor, which is the span "
            "times twice the category's radius. None where the radius is unknown."
        ),
    )
    peak_ratio: float | None = Field(
        default=None,
        description=(
            "For a density window (D-27): its densest kilometre's count over the route's mean "
            "per occupied kilometre -- the highest core factor at which the window still "
            "stands. None for a span no density rule produced."
        ),
    )
    source_ids: list[str] = Field(
        default_factory=list,
        description="Where the count came from. An area with no provenance fails validation.",
    )
    settlements: list[str] | None = Field(
        default=None,
        description=SETTLEMENTS_DESCRIPTION
        + " Set on a D-27 window; an area stop's is the stop's.",
    )
    near: dict[str, NearbyPlaces] | None = Field(
        default=None, description=NEAR_DESCRIPTION + " Set on a D-27 window."
    )


class SettlementGroup(StrictModel):
    """A day's D-27 windows that carry one label, under that one name.

    The closest existing type is :class:`StopSpan`, and it cannot hold the
    invariant this exists for: **one name over several categories' windows** --
    a city yields a window per category, and the day reads it once (D-83).
    """

    settlements: list[str] = Field(min_length=1)
    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    categories: list[str] = Field(description="The categories whose windows carry the label.")


class StopAlternative(StrictModel):
    """A stop that could replace another, never one taken as well as it.

    Deliberately not a ``PlannedStop``. A self-referencing model would serve a
    schema whose root is a bare reference, and the restrictions are real rather
    than incidental: an alternative is already established, so it carries no
    ``derived`` flag and no search, and it carries no alternatives of its own,
    which a shared model would have to forbid by a check instead of by shape.

    Its time is not in the day's stop budget. That is what keeps offering a
    choice from inflating a day already against its limit, and it is why the
    cost has to be stated here for a reader to weigh.
    """

    name: str
    kind: StopKind = "other"
    minutes: NonNegativeFloat = 0.0
    at_km: NonNegativeFloat | None = None
    source_ids: list[str] = Field(default_factory=list)
    span: StopSpan | None = None
    notes: str | None = None


class DenseArea(StrictModel):
    """A dense area as a rider is offered it and a stop is spent in it: a cluster's figures (D-78a, D-83).

    The closest existing type is :class:`StopSpan`, a stretch of the track with
    its density per kilometre, and it cannot hold the invariant this exists
    for: **an area measured on the ground**, which may lie to one side of the
    track and have no length along it, and is counted in named sights.
    """

    ref: str = Field(
        pattern=PLACE_REF_PATTERN,
        description=(
            "Its sight nearest the track, as TYPE/ID: where the rider turns off to it, and the "
            "id a reading's dense_area and a fit-stops draft's place name it by."
        ),
    )
    settlement: OneLine | None = Field(
        default=None,
        description="The town it is in, where one is mapped or addressed among its sights.",
    )
    from_km: NonNegativeFloat = Field(description="Where the track passes its first sight.")
    to_km: NonNegativeFloat = Field(
        description="Where the track passes its last; from_km's own where it lies to one side."
    )
    sights: PositiveInt = Field(description="The named sights mapped in it.")
    offset_m: NonNegativeFloat = Field(
        description="How far off the track its nearest sight is: the detour to it is out and back."
    )


class PlaceInside(StrictModel):
    """A place to see during a stop, as the rider's line calls it and as the map does (D-83).

    The closest existing type is :class:`StopAlternative`, and it cannot hold
    the invariant this exists for: **a place seen within the stop's own
    minutes**, where an alternative replaces the stop and has minutes of its
    own. It holds no finding: what research found is read from the run's
    merged research by ``ref`` when the report is written, so it is never
    older than the research (D-16).
    """

    ref: Annotated[str, Field(pattern=PLACE_REF_PATTERN)] | None = Field(
        description=(
            "The place in the discovery pass, as TYPE/ID: way/123. Null for one the map does "
            "not hold; a reference the pass lacks is refused."
        )
    )
    called: OneLine = Field(
        description=(
            "What the rider's line calls the place, in the language they write in; where they "
            "gave no word of their own, the map's name translated."
        )
    )
    # Written by resolve-stops, so it is left out of the schema the agent fills.
    name: SkipJsonSchema[str | None] = Field(
        default=None,
        description="The map's own name, the one on the signs; null where it holds none.",
    )


def one_place_once(places: list[PlaceInside]) -> list[PlaceInside]:
    """A place to see during a stop is listed once, by its reference."""
    refs = [place.ref for place in places if place.ref is not None]
    twice = sorted({ref for ref in refs if refs.count(ref) > 1})
    if twice:
        raise ValueError(f"{', '.join(twice)} listed more than once among the stop's places")
    return places


PlacesInside = Annotated[
    list[PlaceInside], Field(max_length=MAX_LIST_ITEMS), AfterValidator(one_place_once)
]


class PlannedStop(StrictModel):
    """A stop placed in the schedule, with the time it is expected to consume."""

    name: str
    called: OneLine | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description=(
            "What the rider's line calls the stop's place, shown before its name, which is "
            "the map's and the one every join reads (D-83). None where the line gave no word "
            "of its own, and for a position with no name."
        ),
    )
    places: PlacesInside = Field(
        default_factory=list,
        exclude_if=lambda value: not value,
        description=(
            "The places to see during the stop, in the order the rider agreed, copied from "
            "its line's reading. They take no minutes and no detour of their own: the stop's "
            "minutes are the whole block's (D-83)."
        ),
    )
    dense_area: DenseArea | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description=(
            "The dense area the stop's time is spent in, where the rider took one (D-83): its "
            "figures, copied from its line's outcome. None for every other stop, an area break "
            "a rule placed included, whose stretch is its span."
        ),
    )
    kind: StopKind = "other"
    minutes: NonNegativeFloat = 0.0
    at_km: NonNegativeFloat | None = None
    day_part: DayPart | None = Field(
        default=None,
        description=(
            "Which part of the day the stop is in, and so which time it counts in (D-39, "
            "D-107): ride, a break inside the riding day its limit bounds; before_ride or "
            "after_ride, time off the bike outside that limit and inside the rider's day. "
            "Set for each stop: a rider's stop its reading's, else its kilometre's; a place "
            "found in the night's area after_ride (D-109). None reads by the kilometre, as a plan "
            "saved before it was recorded."
        ),
    )
    break_id: str | None = Field(
        default=None,
        description=(
            "The rule-placed break this stop is, as the day's schedule.stops names it (day, "
            "kind, riding-time mark): what an adjustment and query-break name it by, and what "
            "a tool call or a plan stop is traced to. Assigned by placement; None for a stop "
            "no rule placed."
        ),
    )
    candidate_id: str | None = Field(
        default=None,
        description=(
            "The stop candidate this stop answers, as resolve-stops assigned it -- the join "
            "between a rider-named line and the plan, so neither a check nor a reader has "
            "to match names. Written by the agent in the stop document; None for a stop no "
            "request line asked for."
        ),
    )
    what: str | None = Field(
        default=None,
        description=(
            "What the discovered place the stop took is, as a backup's what holds it: the "
            "tags its category matched on ('amenity=restaurant'), which a stop row words "
            "beside the name (D-88). None for a position, an area and a town stop, which "
            "town and settlements describe, and for a plan saved before it."
        ),
    )
    town: OneLine | None = Field(
        default=None,
        description=(
            "The settlement a position stop stands for, where the rider's line named a town "
            "and no place in it: the stop is called by what it is for in the town (D-83). "
            "None for any other stop, a position the reading named by its subject included."
        ),
    )
    resolution: Literal["place", "position"] | None = Field(
        default=None,
        description=(
            "What \u00a73.1 resolved the stop's request line to, copied from its candidate's "
            "outcome: a discovered place, or a position with no place behind it. Set with "
            "candidate_id and None without it. An unresolved line places no stop, so it "
            "has no value here."
        ),
    )
    arrival: str | None = Field(
        default=None,
        pattern=r"^([01]\d|2[0-3]):[0-5]\d$",
        description=(
            "About when the rider reaches this stop, as HH:MM on the day's own date. "
            "Approximate by decision and **buffer-free**: it is the riding time to this "
            "position plus the stops taken before it, and the day's contingency buffer is "
            "what absorbs the difference between the estimate and the day (\u00a79 states the "
            "convention once). Null where nothing derived it -- a day never matched, or a "
            "stop whose position is unknown -- because an arrival nothing computed is "
            "unknown rather than the hour the riding alone would reach."
        ),
    )
    source_ids: list[str] = Field(default_factory=list)
    derived: bool = Field(
        default=False,
        description=(
            "True when a rule placed this stop rather than a place being found for it: a "
            "position along the track, with nothing established to exist there. A derived "
            "stop has no source because none exists, and demanding one would invite an "
            "invented record. When a discovered place within reach is taken for it, the "
            "whole transition happens at once: this becomes false, source_ids gain the "
            "place's id, at_km becomes the place's, minutes is unchanged -- matching "
            "changes what a stop is, never how long it lasts -- and the reason is recorded. "
            "A derived stop that stayed a position in a run that searched for places "
            "carries a search instead, which says what was looked for and not found."
        ),
    )
    search: StopSearch | None = Field(
        default=None,
        description="Set on a derived stop once a search for a place there has come back empty.",
    )
    detour_min: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "Riding out to the stop's place and back, in minutes, beside minutes and "
            "counted in the day's time: twice the place's offset from the track at the "
            "rider's avg_speed_kmh or the flat speed. A straight line, so a lower bound "
            "(D-86). Zero for a stop over a settlement, which is on the route (D-83); None "
            "where no place was taken."
        ),
    )
    minutes_origin: Literal["rider", "source", "effort", "none"] | None = Field(
        default=None,
        description=(
            "Where minutes came from (D-90): rider -- the rider's figure, a rhythm's "
            "included; source -- a source's figure the rider agreed to, its ids in "
            "source_ids; effort -- the effort model's share or A-12's meal; none -- no "
            "figure on a line that is not a meal's, so zero and the stop is ridden past. "
            "After a merge, the length's that stood: an effort mark never wins over "
            "rider or source. placement.placed_by says where the stop is; this, how long."
        ),
    )
    purposes: list[StopKind] = Field(
        default_factory=list,
        description=(
            "What the stop serves: its own kind, then each mark that folded into it within "
            "15 riding minutes -- a meal that is also the resupply, a rider's stop that is "
            "also the break (D-85). More than one is a merge."
        ),
    )
    placement: StopPlacement | None = Field(
        default=None,
        description=(
            "The three criteria this stop was placed against, as figures: the position, "
            "what reaching the place cost, and what the candidate was worth (D-40). Set by "
            "the one placement step, for a stop the rule placed and for one a decision did. "
            "Absent on a stop that stayed a position, which carries a search instead."
        ),
    )
    span: StopSpan | None = Field(
        default=None,
        description=(
            "Set when the stop is an area rather than a point. at_km stays a point inside "
            "it, so every existing arithmetic path is unaffected."
        ),
    )
    settlements: list[str] | None = Field(default=None, description=SETTLEMENTS_DESCRIPTION)
    near: dict[str, NearbyPlaces] | None = Field(default=None, description=NEAR_DESCRIPTION)
    alternatives: list[StopAlternative] = Field(
        default_factory=list,
        description=(
            "Stops this one could be replaced by, not stops taken as well as it. Their "
            "time is deliberately not in the day's stop budget: nesting them is what keeps "
            "a choice from inflating a day that is already against its limit, and it is why "
            "no check has to remember to exclude them."
        ),
    )
    notes: str | None = None


class StretchBackups(StrictModel):
    """The shops and food places between two of a day's stops (D-88, A-20).

    The closest existing type is :class:`StopSearch`, which holds the nearest
    candidates around one stop that stayed a position; it cannot hold the
    invariant this exists for: **a stretch bounded by two stops, and every
    service discovered inside it counted**, so a stretch with one option reads
    apart from one with five whatever the cap lists. Backups are not stops:
    they take no time in the day, and a rider who wants one as a stop asks for
    it (``resupply_every`` with minutes).
    """

    from_km: NonNegativeFloat = Field(description="The stop, or the day's start, it runs from.")
    to_km: NonNegativeFloat = Field(description="The stop, or the day's end, it runs to.")
    found: int = Field(
        ge=0,
        description=(
            "Every food and supplies place discovered inside the stretch, the stops' own "
            "places left out, before the cap."
        ),
    )
    places: list[NearestCandidate] = Field(
        default_factory=list,
        description=(
            "The first BACKUPS_PER_STRETCH of them by detour, then along the route; delta_km "
            "is from the stretch's start. Mapped, not verified open (D-11)."
        ),
    )


# --- §3.1: what the rider named (D-55) ------------------------------


# How much of the line the id's readable part keeps. The hash is what makes the
# id unique; the slug is only there so a reader can tell two ids apart at a
# glance.
CANDIDATE_SLUG_CHARS = 24


def candidate_id(field: str, line: str) -> str:
    """The id of the stop candidate one request line becomes.

    ``stop-<slug>-<hash6>``: the slug from the line, the hash over the field
    and the line. A function of the line alone, so a re-run over an unchanged
    line keeps its id with no earlier version to consult, an edited line is a
    new candidate -- which it is -- and a line that names no place has one too.
    ``hashlib`` rather than ``hash()``, whose value changes between processes.
    """
    label = slug(line, "line")[:CANDIDATE_SLUG_CHARS].rstrip("-") or "line"
    digest = hashlib.sha256(f"{field}\n{line}".encode()).hexdigest()[:6]
    return f"stop-{label}-{digest}"
