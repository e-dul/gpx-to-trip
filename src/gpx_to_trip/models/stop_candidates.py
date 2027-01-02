"""§3.1's contracts: the agent's reading of each stop line, and what it resolved to (D-55).

`StopReadings` is the agent's reading of each `mandatory_stops` and
`locked_decisions` line, named by its id; `StopCandidate` stores the reading
with the line verbatim and an `outcome` discriminated on `resolution`: a
place, a position, or unresolved with the options considered. The id is
`stops.candidate_id`'s, derived from the line alone.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import (
    Discriminator,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    PositiveFloat,
    PositiveInt,
    Tag,
    field_validator,
    model_validator,
)

from gpx_to_trip.constants.stops import STOP_LINE_FIELDS
from gpx_to_trip.models.base import (
    MAX_LIST_ITEMS,
    OFF_RIDE_PARTS,
    PLACE_REF_PATTERN,
    CategoryName,
    DayPart,
    OneLine,
    PlaceRef,
    StopKind,
    StrictModel,
)
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.models.stops import DenseArea, PlacesInside, candidate_id

StopLineField = Literal["mandatory_stops", "locked_decisions"]

# The names a match is compared with (D-55): discovery's label and the three
# alternative-name tags `survey._KEPT_TAGS` retains.
NameTag = Literal["name", "alt_name", "official_name", "short_name"]


class LinePlace(StrictModel):
    """Where a request line's place is, as the agent read it: the part every reading shares.

    The closest existing type is :class:`LineReadingParts`, a stop's reading,
    and it cannot hold the invariant this exists for: **a place read apart
    from what the line is for** -- a stop or a day's end (D-103) is matched
    against the pass by the same parts (``resolve.match``).

    Every part is optional. A line that names neither a place nor a kilometre
    is still read: it comes back unresolved and the agent decides what it is
    (D-55), and a reading that had to carry a name would make one up.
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


class LineReadingParts(LinePlace):
    """What the agent read a stop line as, the line itself aside: its place and its purpose.

    The part a stored reading and a draft share: a draft names its line by id
    (:class:`LineReading`), the stored reading carries it verbatim
    (:class:`StopReading`). Every part but the kind is optional.
    """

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
    day_part: DayPart | None = Field(
        default=None,
        description=(
            "Which part of the day the line puts the stop in, from the rider's words or the "
            "conversation ('walk around the town after the ride' is after_ride, 'before we "
            "set off' before_ride, 'on the way' ride). An off-ride item (before_ride, "
            "after_ride) takes no detour and no riding time, and names its day. None where "
            "nothing says: the stop is on the ride, placed by its kilometre, and one past "
            "the ride's last metre or before its first is off the ride by it (D-39, D-107)."
        ),
    )
    day: PositiveInt | None = Field(
        default=None,
        # Left out of a stored reading where there is none: every stop on the ride.
        exclude_if=lambda value: value is None,
        description=(
            "The day an off-ride item (before_ride, after_ride) belongs to, as the rider "
            "said it or the conversation gives it ('day 1 post ride activity' is 1, 'after "
            "we arrive in Olkusz' the day ending there). Required beside an off-ride "
            "day_part; never with any other, since a stop on the ride is the day whose "
            "riding passes its kilometre (D-107)."
        ),
    )
    called: OneLine | None = Field(
        default=None,
        # Left out of a stored reading where there is none, as day is.
        exclude_if=lambda value: value is None,
        description=(
            "What the rider's line calls the place, in the language they write in, where the "
            "map's name differs: 'fort remains' beside name 'Relikty drewniano-ziemnego "
            "za\u0142o\u017cenia obronnego'. Shown first, the map's name after it. A name that needs "
            "no translation, a shop's or a restaurant's, takes none."
        ),
    )
    places: PlacesInside = Field(
        default_factory=list,
        exclude_if=lambda value: not value,
        description=(
            "The places to see during the stop, in the order the rider agreed: those the line "
            "names, or those agreed in the conversation ('1 h in the old town: castle ruins, "
            "the tower'). Each is told at the stop with what research found; the minutes stay "
            "the whole stop's (D-83). Never the stop's own place."
        ),
    )
    dense_area: Annotated[str, Field(pattern=PLACE_REF_PATTERN)] | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description=(
            "The dense area the line's time is spent in ('an hour in the old town'), where the "
            "rider took one: the ref its figures gave, or any named sight's in it. It says "
            "where the stop is, so at_km, settlement and category are left out; name only "
            "where the area has no town to be called by (D-83)."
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
        if self.day is not None and self.day_part not in OFF_RIDE_PARTS:
            raise ValueError(
                "day names the day of an off-ride item (day_part before_ride or after_ride); "
                "a stop on the ride is placed by its kilometre (D-107)"
            )
        if self.dense_area is not None and (
            self.at_km is not None or self.settlement is not None or self.category is not None
        ):
            raise ValueError(
                "dense_area says where the stop is: leave out at_km, settlement and category"
            )
        return self


class DayEndParts(LinePlace):
    """What the agent read a pin as, the line itself aside: its place and the day it ends (D-103).

    The closest existing type is :class:`LineReadingParts`, a stop's, and it
    cannot hold the invariant this exists for: **a line that is no stop** --
    "Day 1 ends in Szczawnica" has no kind and no minutes, and a stop kind
    standing for a night would need a day number valid only beside it.
    """

    day: PositiveInt = Field(
        description=(
            "The day the line ends: the night after it is in the place the line names. "
            "Never the trip's last day, which ends at the route's end."
        )
    )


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


class DayEndReading(DayEndParts):
    """The agent's reading of a pin, the line verbatim, as a candidate stores it (D-103).

    The closest existing type is :class:`StopReading`, and it cannot hold the
    invariant this exists for: **a locked line read as a day's end**, never a
    stop. Only a ``locked_decisions`` line is one: a pin is the rider's
    decision, recorded as a lock.
    """

    field: Literal["locked_decisions"] = Field(description="The request field the line is in.")
    line: OneLine = Field(description="The request line, verbatim, as save-request recorded it.")


def _purpose(value: Any) -> str:
    """Which reading a value is: a day's end where it names a day and no kind, else a stop.

    A stop names its kind, and an off-ride one its day too (D-107); a pin is
    no stop and has no kind (D-103).
    """

    def part(name: str) -> Any:
        return value.get(name) if isinstance(value, dict) else getattr(value, name, None)

    return "day_end" if part("day") is not None and part("kind") is None else "stop"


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


class DayEndLineReading(DayEndParts):
    """The agent's reading of a pin, the line named by its id: a draft's (D-103).

    The closest existing type is :class:`LineReading`, and it cannot hold the
    invariant this exists for: **a line read as a day's end**, with a day and
    no kind; the id holds as :class:`LineReading`'s does.
    """

    candidate_id: str = Field(
        description=(
            "The locked line read, by its id, as save-request's stop_lines lists it. "
            "resolve-stops writes the line itself from the request version it reads."
        )
    )


AnyReading = Annotated[
    Annotated[StopReading, Tag("stop")] | Annotated[DayEndReading, Tag("day_end")],
    Discriminator(_purpose),
]
AnyLineReading = Annotated[
    Annotated[LineReading, Tag("stop")] | Annotated[DayEndLineReading, Tag("day_end")],
    Discriminator(_purpose),
]


class StopReadings(StrictModel):
    """Every reading the agent hands ``resolve-stops`` for one request version.

    The closest existing type is a bare list of :class:`LineReading`, and it
    cannot hold the invariant this exists for: **one reading per line** -- two
    for the same line would be two answers to one question. The request
    version the readings were made from is not in here: a draft carries
    judgement, and the documents it was made from are named by flag
    (docs/development/tools.md § *How a command takes the agent's judgement*).
    """

    readings: list[AnyLineReading] = Field(
        default_factory=list,
        max_length=len(STOP_LINE_FIELDS) * MAX_LIST_ITEMS,
        description=(
            "One per line: a stop's reading, or a locked line's read as a day's end, "
            "which names its day and no kind (D-103)."
        ),
    )

    @field_validator("readings")
    @classmethod
    def _one_reading_per_line(cls, value: list[Any]) -> list[Any]:
        seen: set[str] = set()
        for reading in value:
            if reading.candidate_id in seen:
                raise ValueError(
                    f"line {reading.candidate_id} is read more than once. One reading per "
                    "line; a better reading replaces the first."
                )
            seen.add(reading.candidate_id)
        return value


class ConsideredPlace(PlaceRef):
    """A place a match considered and did not take, and why.

    The closest existing type is :class:`StopAlternative`, and it cannot hold
    the invariant this exists for: **a place identified as discovery identified
    it, measured against the position the reading implied** -- an alternative
    is a planned stop's substitute, with no OSM reference and no distance.
    Field names follow ``types.places.Place``, for the place reference a later model split may
    extract (D-37).
    """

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


class PlaceResolution(PlaceRef):
    """The line names a place the discovery pass found.

    The closest existing type is ``types.places.Place``, and it cannot hold the
    invariant this exists for: **an outcome a reader tells apart from the other
    two by its shape**, every field of the place required. It uses ``Place``'s
    field names so the place reference can later be extracted by a move (D-37).
    """

    resolution: Literal["place"] = "place"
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
            "of the route, else the town node's at_km, or with no node its middle address's, with no reach test: the name stands "
            "for the route's stretch through it (D-83). None for a kilometre alone."
        ),
    )
    area: DenseArea | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description=(
            "The dense area the reading named, its figures read from the pass; the position is "
            "then where the track passes its nearest sight (D-83)."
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


class AreaResolution(StrictModel):
    """A day's end resolved to one of the overnight areas the pass found (D-103).

    The closest existing type is :class:`PositionResolution`, and it cannot
    hold the invariant this exists for: **a night that is an area** -- its
    name, its night's kilometre and offset, the places to stay mapped in it
    -- where a position is a kilometre with no place behind it.
    """

    resolution: Literal["area"] = "area"
    matched_on: Literal["name", "km"] = Field(
        description=(
            "name: the town or village the line names is the area's own (an area holds "
            "one, D-57); km: the area holds the kilometre or the place the line "
            "resolved to."
        )
    )
    area: StageArea


StopResolution = Annotated[
    PlaceResolution | PositionResolution | UnresolvedResolution | AreaResolution,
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
    reading: AnyReading
    outcome: StopResolution
    decided: bool = Field(
        default=False,
        description=(
            "Set by save-stop-candidates on an outcome it changed, and kept by a later "
            "resolve-stops for a line read the same way (D-55); never written by the agent."
        ),
    )

    @property
    def day_end(self) -> bool:
        """Whether the line is a pin, read as a day's end (D-103), rather than a stop."""
        return isinstance(self.reading, DayEndReading)

    @model_validator(mode="after")
    def _area_is_a_day_end(self) -> StopCandidate:
        if isinstance(self.outcome, AreaResolution) and not self.day_end:
            raise ValueError("an area outcome answers a day's end, and this line is a stop")
        return self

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

    @property
    def stops(self) -> list[StopCandidate]:
        """The candidates that are stops: every line but a pin (D-103)."""
        return [c for c in self.candidates if not c.day_end]

    @property
    def day_ends(self) -> list[StopCandidate]:
        """The pins: locked lines read as a day's end (D-103)."""
        return [c for c in self.candidates if c.day_end]
