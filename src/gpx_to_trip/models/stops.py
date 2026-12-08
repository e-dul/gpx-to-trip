"""A stop on the wire: the planned stop and its components, a stretch's backups, and §3.1's readings and candidates (D-55)."""

from __future__ import annotations

import datetime as dt
import hashlib
from typing import Annotated, Literal

from pydantic import (
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    PositiveFloat,
    ValidationInfo,
    field_validator,
    model_validator,
)

from gpx_to_trip.models.base import (
    MAX_LIST_ITEMS,
    PLACE_REF_PATTERN,
    CategoryName,
    OneLine,
    OsmType,
    StopKind,
    StrictModel,
    _one_line,
)
from gpx_to_trip.models.country_facts import FactSource
from gpx_to_trip.utils.text import slug


class NearestCandidate(StrictModel):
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
    osm_type: OsmType = Field(
        description="The place's OSM element: the join to it, not a citation."
    )
    osm_id: int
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
            "or failed, so the negative result does not cover them: the stop's notes say "
            "which failed (D-84). Searching one may still find a place."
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
    reading: Literal["open", "shut", "unknown"] = Field(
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
            "the day's backups leave out and rank-candidates reads the meal by (D-88)."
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
    "settlement radius. Empty where the pass searched settlements and none is there, so "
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
    duration_min: NonNegativeFloat = 0.0
    at_km: NonNegativeFloat | None = None
    source_ids: list[str] = Field(default_factory=list)
    span: StopSpan | None = None
    notes: str | None = None


class PlannedStop(StrictModel):
    """A stop placed in the schedule, with the time it is expected to consume."""

    name: str
    kind: StopKind = "other"
    duration_min: NonNegativeFloat = 0.0
    at_km: NonNegativeFloat | None = None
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
            "place's id, at_km becomes the place's, duration_min is unchanged -- matching "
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
            "Riding out to the stop's place and back, in minutes, beside duration_min and "
            "counted in the day's time: twice the place's offset from the track at the "
            "rider's avg_speed_kmh or the flat speed. A straight line, so a lower bound "
            "(D-86). Zero for a stop over a settlement, which is on the route (D-83); None "
            "where no place was taken."
        ),
    )
    minutes_origin: Literal["rider", "source", "effort", "none"] | None = Field(
        default=None,
        description=(
            "Where duration_min came from (D-90): rider -- the rider's figure, a rhythm's "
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

StopLineField = Literal["mandatory_stops", "locked_decisions"]
# The names a match is compared with (D-55): discovery's label and the three
# alternative-name tags `survey._KEPT_TAGS` retains.
NameTag = Literal["name", "alt_name", "official_name", "short_name"]
STOP_LINE_FIELDS: tuple[str, ...] = ("mandatory_stops", "locked_decisions")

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


class LineReadingParts(StrictModel):
    """What the agent read one request line §3.1 resolves as, the line itself aside.

    The part a stored reading and a draft share: a draft names its line by id
    (:class:`LineReading`), the stored reading carries it verbatim
    (:class:`StopReading`).

    Every part of the reading is optional but the purpose. A line that names
    neither a place nor a kilometre is still read: it comes back unresolved and
    the agent decides what it is (D-55), and a reading that had to carry a
    name would make one up.
    """

    name: OneLine | None = Field(
        default=None,
        description="The place the line names, as the agent read it. None where it names none.",
    )
    at_km: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "The kilometre the rider gave, where they gave one, or the route's own start "
            "(0) or end (the length inspect-route measured) where the line names one. "
            "Never estimated: a guessed kilometre becomes a stage boundary (procedure §3.1)."
        ),
    )
    category: CategoryName | None = Field(
        default=None,
        description=(
            "The kind of place the line names, as the discovery vocabulary names it, where "
            "it names one. It disqualifies a match only where it is stated."
        ),
    )
    settlement: OneLine | None = Field(
        default=None,
        description=(
            "The town or village the line names, as the agent read it, kept apart from the "
            "place: 'Żabka in Świdnica' is name Żabka, settlement Świdnica; 'lunch in "
            "Bielawa' is settlement Bielawa alone. A facility is then matched among the "
            "town's places only, and a line naming no facility resolves to the town "
            "(D-83). None where the line names none; never split out "
            "of a name the rider did not split."
        ),
    )
    kind: StopKind = Field(description="What the stop is for.")
    minutes: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "How long the rider said the stop takes, read from this line's own words "
            "('two hours at the fortress' is 120). The rider's figure outranks every other "
            "and nothing adjusts it: a revision cannot change it, and a corrected figure is "
            "a new request version. None where the line gives none, never 0 -- 0 is a "
            "rider saying they ride past. A line of kind meal with none takes "
            "the day's meal length (a meal rhythm's minutes, else a share of the food owed); "
            "any other, food included, is zero (D-90). A range "
            "('an hour or two') is not read: ask the rider for one figure; any tolerance "
            "they add stays in the line's words."
        ),
    )
    minutes_source_ids: list[str] = Field(
        default_factory=list,
        description=(
            "Where minutes is a source's figure the rider agreed to -- a visit_minutes "
            "finding put to them at \u00a75 and taken as a line ('Twierdza, 45 min, as the "
            "site states') -- the source ids it was read from, each in the run's register. "
            "The stop's minutes_origin is then source rather than rider (D-90). Empty for "
            "the rider's own figure; never without minutes."
        ),
    )

    @model_validator(mode="after")
    def _sourced_figure(self) -> LineReadingParts:
        if self.minutes_source_ids and self.minutes is None:
            raise ValueError("minutes_source_ids names the sources of minutes, and none is given")
        return self

    @field_validator("name", "settlement")
    @classmethod
    def _check_line(cls, value: str | None, info: ValidationInfo) -> str | None:
        return None if value is None else _one_line(value, str(info.field_name))


class StopReading(LineReadingParts):
    """The agent's reading of one request line, the line verbatim, as a candidate stores it.

    The closest existing type is the line itself, a ``OneLine`` in
    ``TripRequest.mandatory_stops`` or ``locked_decisions``, and it cannot hold
    the invariant this exists for: **the rider's words verbatim beside what the
    agent read them as**, so a misreading can be traced to the interpretation
    rather than disappearing into it (procedure, *Reading user input*).
    ``resolve-stops`` writes the line from the request version it read, so a
    stored line is the record's, never retyped.
    """

    field: StopLineField = Field(description="The request field the line is in.")
    line: OneLine = Field(description="The request line, verbatim, as save-request recorded it.")

    @field_validator("line")
    @classmethod
    def _check_request_line(cls, value: str) -> str:
        return _one_line(value, "line")


class LineReading(LineReadingParts):
    """The agent's reading of one request line, the line named by its id: a draft's.

    The closest existing type is :class:`StopReading`, and it cannot hold the
    invariant this exists for: **the line is the request's, never retyped**.
    A line copied into a draft drifts -- a dropped accent, a straightened quote
    -- and an index would shift when an edit adds a line. The id is
    ``candidate_id(field, line)``, a function of the line, so it holds across
    versions while the line does, and an edited line has a new one: a reading
    naming the old line is refused rather than resolved against the new.
    """

    candidate_id: str = Field(
        description=(
            "The line read, by its id: save-request's stop_lines lists each mandatory_stops "
            "and locked_decisions line with its candidate_id. resolve-stops writes the line "
            "itself from the request version it reads."
        )
    )


class StopReadings(StrictModel):
    """Every reading the agent hands ``resolve-stops`` for one request version.

    The closest existing type is a bare list of :class:`LineReading`, and it
    cannot hold the invariant this exists for: **one reading per line** -- two
    for the same line would be two answers to one question. The request
    version the readings were made from is not in here: a draft carries
    judgement, and the documents it was made from are named by flag
    (docs/development/tools.md § *How a command takes the agent's judgement*).
    """

    readings: list[LineReading] = Field(
        default_factory=list, max_length=len(STOP_LINE_FIELDS) * MAX_LIST_ITEMS
    )

    @field_validator("readings")
    @classmethod
    def _one_reading_per_line(cls, value: list[LineReading]) -> list[LineReading]:
        seen: set[str] = set()
        for reading in value:
            if reading.candidate_id in seen:
                raise ValueError(
                    f"line {reading.candidate_id} is read more than once. One reading per "
                    "line; a better reading replaces the first."
                )
            seen.add(reading.candidate_id)
        return value


class ConsideredPlace(StrictModel):
    """A place a match considered and did not take, and why.

    The closest existing type is :class:`StopAlternative`, and it cannot hold
    the invariant this exists for: **a place identified as discovery identified
    it, measured against the position the reading implied** -- an alternative
    is a planned stop's substitute, with no OSM reference and no distance.
    Field names follow ``types.places.Place``, for the place reference a later model split may
    extract (D-37).
    """

    osm_type: OsmType
    osm_id: int
    category: CategoryName
    name: str | None = Field(default=None, description="Discovery's label for the place.")
    at_km: NonNegativeFloat
    offset_m: NonNegativeFloat
    distance_from_implied_km: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "How far along the route this place is from the kilometre the reading gave. "
            "None where the reading gave none."
        ),
    )
    rejected_because: OneLine = Field(description="Why this place was not taken.")


class PlaceResolution(StrictModel):
    """The line names a place the discovery pass found.

    The closest existing type is ``types.places.Place``, and it cannot hold the
    invariant this exists for: **an outcome a reader tells apart from the other
    two by its shape**, every field of the place required. It uses ``Place``'s
    field names so the place reference can later be extracted by a move (D-37).
    """

    resolution: Literal["place"] = "place"
    osm_type: OsmType
    osm_id: int
    category: CategoryName
    name: str | None = Field(default=None, description="Discovery's label for the place.")
    at_km: NonNegativeFloat
    offset_m: NonNegativeFloat
    matched_on: NameTag | None = Field(
        default=None,
        description=(
            "Which of the place's names equalled the reading's (D-55). None where the "
            "agent chose the place rather than the match rule."
        ),
    )


class PositionResolution(StrictModel):
    """The line names a position along the route and no place.

    The closest existing type is :class:`PlaceResolution`, and it cannot hold
    the invariant this exists for: **a position with no place behind it**.
    Which place answers it, if any, is settled later (procedure §3.1).
    """

    resolution: Literal["position"] = "position"
    at_km: NonNegativeFloat
    settlement: OneLine | None = Field(
        default=None,
        description=(
            "The settlement the line named and no place in it, as the position's label. The "
            "position is the kilometre the reading gave, where it lies in the town's stretch "
            "of the route, else the town node's at_km, with no reach test: the name stands "
            "for the route's stretch through it (D-83). None for a kilometre alone."
        ),
    )
    considered: list[ConsideredPlace] = Field(
        default_factory=list,
        description=(
            "Places of the reading's category within reach of the position, or in the "
            "settlement, listed and never chosen: which one answers it is the agent's to "
            "settle."
        ),
    )
    considered_unnamed: NonNegativeInt | None = Field(
        default=None,
        description=(
            "How many unnamed places qualified as options and are counted rather than "
            "listed, where the options are ordered by offset -- no kilometre given, or the "
            "places in a town: an unnamed place gives a rider nothing to choose by (D-55). "
            "None where none was left out for it."
        ),
    )


class UnresolvedResolution(StrictModel):
    """Nothing the line names was found, reported as its own outcome.

    The closest existing type is a missing candidate, and it cannot hold the
    invariant this exists for: **a failure that names what it considered**, so
    the agent can offer the options to the rider instead of the line vanishing.
    A line that names no place at all is unresolved too, with nothing
    considered; the agent decides what it is (D-55).
    """

    resolution: Literal["unresolved"] = "unresolved"
    reason: OneLine
    considered: list[ConsideredPlace] = Field(default_factory=list)
    considered_total: NonNegativeInt | None = Field(
        default=None,
        description=(
            "How many places qualified as options before the list was cut to the first "
            "few. None where the agent wrote the outcome."
        ),
    )
    considered_unnamed: NonNegativeInt | None = Field(
        default=None,
        description=(
            "How many unnamed places qualified as options and are counted rather than "
            "listed, where the options are ordered by offset -- no kilometre given, or the "
            "places in a town: an unnamed place gives a rider nothing to choose by (D-55). "
            "None where none was left out for it."
        ),
    )


StopResolution = Annotated[
    PlaceResolution | PositionResolution | UnresolvedResolution,
    Field(discriminator="resolution"),
]


class StopCandidate(StrictModel):
    """One request line, the agent's reading of it, and what it resolved to.

    The closest existing type is :class:`ResearchCandidate`, which requires an
    OSM reference, and it cannot hold the invariant this exists for: **the
    rider's line verbatim, and an outcome that may be no place at all**.

    ``candidate_id`` is the tool's, never the agent's, and is checked against
    :func:`candidate_id`: a plan stop, a check and ``propose-stages`` name the
    candidate they answer by it rather than by matching names.
    """

    candidate_id: str = Field(
        description="Assigned by resolve-stops from the request field and line; never written."
    )
    reading: StopReading
    outcome: StopResolution
    decided: bool = Field(
        default=False,
        description=(
            "Set by save-stop-candidates on an outcome it changed, and kept by a later "
            "resolve-stops for a line read the same way (D-55); never written by the agent."
        ),
    )

    @model_validator(mode="after")
    def _id_is_the_lines(self) -> StopCandidate:
        expected = candidate_id(self.reading.field, self.reading.line)
        if self.candidate_id != expected:
            raise ValueError(
                f"candidate_id {self.candidate_id!r} is not the one this line has "
                f"({expected!r}). The id is derived from the request field and its line, "
                "so a candidate cannot be renamed or moved to another line."
            )
        return self


class StopCandidates(StrictModel):
    """Every candidate one ``resolve-stops`` call, or one revision, produced.

    The closest existing type is :class:`StopReadings`, and it cannot hold the
    invariant this exists for: **the request version and the discovery pass the
    outcomes were resolved against**, which a reading has none of and which a
    revision has to resolve its places against again.

    It is also ``save-stop-candidates``' input: the agent edits the version it
    was given and hands it back. The tool takes the request version and the
    pass from the version revised, refuses a draft naming others, refuses a
    changed reading, and refills a place's label and position from the pass by
    its OSM reference -- so only the outcome is the agent's.
    """

    request_record: OneLine = Field(
        description="The request record the lines were read from, as its path in the run."
    )
    places: OneLine = Field(
        description="The discovery pass the outcomes were resolved against, as its path in the run."
    )
    window_km: PositiveFloat | None = Field(
        default=None,
        description=(
            "How far either side of a kilometre the rider gave a place still answers the "
            "line: a quarter hour of riding at the rider's speed (D-86)."
        ),
    )
    candidates: list[StopCandidate] = Field(default_factory=list)
