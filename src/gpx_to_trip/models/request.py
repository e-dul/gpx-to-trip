"""The rider's request and its record: limits, facts, preferences, the amendments and the locks (§1)."""

from __future__ import annotations

import datetime as dt
from typing import Annotated, Any, Literal

from pydantic import (
    Field,
    NonNegativeFloat,
    PositiveFloat,
    PositiveInt,
    ValidationInfo,
    field_validator,
    model_validator,
)

from gpx_to_trip.models.base import (
    MAX_LIST_ITEMS,
    PLACE_REF_PATTERN,
    BoundedText,
    CategoryName,
    InterestName,
    OnDemandCategory,
    OneLine,
    OneLineList,
    StrictModel,
    _bounded_lines,
    _bounded_text,
    _one_line,
)
from gpx_to_trip.utils.clock import zone


class DailyLimits(StrictModel):
    """Soft preferences and hard limits for a riding day.

    ``preferred_*`` fields may be exceeded with an explanation. ``max_*`` fields
    are hard limits and must not be silently relaxed.
    """

    preferred_distance_km: NonNegativeFloat | None = None
    max_distance_km: NonNegativeFloat | None = None
    max_ascent_m: NonNegativeFloat | None = None
    max_day_duration_h: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "Hours the riding day may take: riding, breaks and the buffer, not the time off "
            "the bike before or after it (D-39). A clock time the day must end by is "
            "max_finish_time, not a duration worked out from it (D-74)."
        ),
    )
    preferred_finish_time: dt.time | None = Field(
        default=None,
        description=(
            "The clock time the rider would like the whole day to end by, time off the bike "
            "and the buffer included (D-74)."
        ),
    )
    max_finish_time: dt.time | None = Field(
        default=None,
        description=(
            "The clock time the whole day must end by -- a train, a closing door -- time off "
            "the bike and the buffer included (D-74)."
        ),
    )
    buffer_minutes: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "The contingency each riding day carries, in minutes, where the rider states it "
            "or spends part of it ('use 30 min of the buffer for stops'); 0 is a known zero. "
            "Set, propose-stages reads it and refuses --buffer-minutes; None leaves the figure to "
            "the agent's flag or the project's default (D-74)."
        ),
    )


class RiderFacts(StrictModel):
    """What the rider says about themselves that a tool computes with (D-54).

    A field belongs here when the rider states it, a tool reads it, and neither
    the route nor the run can derive it. A tool's own settings do not: they are
    the agent's choice and are recorded per call in the manifest (D-45).
    """

    avg_speed_kmh: PositiveFloat | None = Field(
        default=None,
        description=(
            "The rider's own average speed over their own terrain, where they state one. "
            "It replaces the speed model's parameters rather than tuning them (A-05a); "
            "None means the project's model applies."
        ),
    )
    rest_minutes_per_hour: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "Minutes the rider says they stop for each hour ridden, where they state a "
            "pattern ('about ten minutes every hour'). It replaces A-12's hourly figure and "
            "is the breaks' alone: food is its own rate beside it. None means "
            "A-12's ten."
        ),
    )
    rest_minutes_per_climb_step: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "Minutes of rest the rider says each 200 m of climbing adds, where they state "
            "it; zero says climbing adds none. It replaces A-12's climbing figure, and the "
            "200 m step stays the project's. None means A-12's five."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _drop_retired_null(cls, data: Any) -> Any:
        """Read a record from before 0.36.0, which wrote ``meal_minutes: null``.

        ``meal_minutes`` left the rider's facts: a meal length is a meal line, a
        meal rhythm's ``minutes``, or the rider's words in ``stop_preferences``
        (D-54, D-90). Every record written while it existed carries it, almost
        always unset; an unset one says nothing and is dropped, and a stated one
        is still refused, since what it meant is not this version's to guess.
        """
        if isinstance(data, dict) and "meal_minutes" in data and data["meal_minutes"] is None:
            return {key: value for key, value in data.items() if key != "meal_minutes"}
        return data

    food_minutes_per_hour: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "Minutes of food stops the rider says each hour ridden takes, where they state "
            "it ('half an hour of eating every two hours' is 15). It replaces A-12's fifteen "
            "and is food's alone, as rest_minutes_per_hour is the breaks': the day's meals "
            "share it. None means A-12's fifteen."
        ),
    )


class RouteInterval(StrictModel):
    """A spacing along the route, as a distance or as riding time: exactly one.

    The closest existing type is ``DailyLimits``' pairs of figures, and it
    cannot hold the invariant this exists for: **exactly one unit, the one the
    rider used**. Riders state a spacing both ways ("a shop every 25 km",
    "resupply about every 30 min"); turning one into the other is a reader's
    arithmetic, done where a speed is known and reported there, never stored as
    if stated. The spacing of ``StopRhythm``; any other
    "every so often" the rider states takes the same shape.
    """

    km: PositiveFloat | None = None
    minutes: PositiveFloat | None = None

    @model_validator(mode="after")
    def _one_unit(self) -> RouteInterval:
        if (self.km is None) == (self.minutes is None):
            raise ValueError(
                "an interval takes km or minutes, exactly one: the unit the rider used"
            )
        return self


class StopRhythm(StrictModel):
    """A stop the rider wants every so often: how often, how long, and where (D-81).

    The closest existing type is ``RouteInterval``, its spacing, and it cannot
    hold the invariant this exists for: **a stated rhythm places stops of the
    rider's length**, with the kind of place they asked for beside the
    spacing. The spacing nests under ``every`` because ``RouteInterval`` has a
    ``minutes`` of its own ("every 30 min"), which a stop's length beside it
    would make ambiguous. One type serves the break and the resupply rhythm;
    what an unstated length means is the field's, below.
    """

    every: RouteInterval
    minutes: PositiveFloat | None = Field(
        default=None,
        description=(
            "The length of each stop, as the rider gave it ('quick 5min stops'). What None "
            "means is the field's: break_every's is the effort budget's share, "
            "meal_every's a share of the food owed, resupply_every's no stop at all."
        ),
    )
    prefer: list[CategoryName] = Field(
        default_factory=list,
        description=(
            "The categories the stop should settle on where the stretch holds one, as the "
            "discovery vocabulary names them: 'joined with resupply or viewpoint' is "
            "[supplies, attraction]. A preference, never an exclusion. Empty means the "
            "purpose's own: any for a break, supplies and food for a resupply."
        ),
    )

    @field_validator("prefer")
    @classmethod
    def _distinct(cls, value: list[str]) -> list[str]:
        repeated = sorted({name for name in value if value.count(name) > 1})
        if repeated:
            raise ValueError(f"prefer names {', '.join(repeated)} more than once")
        return value


class RiderPreferences(StrictModel):
    """What the rider wants the plan to offer, as they stated it (D-81).

    The rule for a field here: the rider states it, and it shapes what the plan
    offers -- not what the rider can ride (``limits``) or how they ride
    (``rider``, D-54). Which fields a tool reads and which only the agent does:

    - ``interests``, ``stop_preferences``: the agent only (D-62). No tool
      matches the prose; ``save-research-plan`` echoes it.
    - ``interest_categories``: ``resolve-stops``, ``rank-candidates`` and the
      stop proposals order by it (D-53).
    - ``extra_categories``: ``find-places-along-route`` fetches the
      categories beside the first pass and keeps the minor kinds it would
      otherwise set aside (D-84).
    - ``declined_places``: ``rank-candidates`` cuts one (``declined``),
      ``save-research-plan`` refuses a plan carrying one,
      stop placement never takes one, ``resolve-stops`` refuses a line naming
      one, and ``validate-plan`` fails a stop holding one (D-67).
    - ``resupply_every``: the stretch view of ``query-places``, and whether
      ``propose-stages`` reads a supplies gap (D-88); with ``minutes``, stop
      placement.
    - ``break_every``: stop placement, in place of the effort model's marks
      (D-81).
    - ``meal_every``: stop placement, in place of the effort model's meal
      marks, read as ``break_every`` is (D-81).
    """

    interests: OneLineList = Field(default_factory=list)
    interest_categories: list[InterestName] = Field(
        default_factory=list,
        description=(
            "What the rider prioritises, as the discovery vocabulary names it: a category "
            "('lakes' is natural), a class inside attraction ('historic places' is historic, "
            "'viewpoints' viewpoint, 'museums' museum; attraction names all of them), or a "
            "minor kind the rider wants first (wayside_shrine, memorial, marker, exhibit, "
            "artwork; also named in extra_categories to be kept). The words stay in 'stated'. A priority, not an exclusion (D-53). Empty means no "
            "priority."
        ),
    )
    extra_categories: list[OnDemandCategory] = Field(
        default_factory=list,
        description=(
            "The on-demand categories and minor kinds the rider's words ask discovery for, "
            "beside the first pass it always searches: the agent maps them ('water every 20 "
            "km' is water, 'toilet stops' is toilets, 'murals' is artwork, 'roadside "
            "shrines' is wayside_shrine, 'penance crosses' is marker, 'old cannons and "
            "aircraft' is exhibit, 'monuments' is memorial) and the words stay in 'stated' (D-84). A minor "
            "kind not named is set aside by the pass. overnight needs no naming. Empty "
            "means the first pass."
        ),
    )
    stop_preferences: OneLineList = Field(
        default_factory=list,
        description=(
            "What the rider wants out of the stops themselves, in their own words: long "
            "visits, or mostly riding along. Never a figure a tool reads (D-90): a meal "
            "length with no place stays here in their words until it is a meal line. A "
            "break rhythm or length is break_every, a meal rhythm meal_every, a resupply "
            "rhythm resupply_every."
        ),
    )
    declined_places: list[Annotated[str, Field(pattern=PLACE_REF_PATTERN)]] = Field(
        default_factory=list,
        max_length=MAX_LIST_ITEMS,
        description=(
            "Places the rider said they do not want, as OpenStreetMap refs ('way/123') the "
            "agent read from their words, which stay in 'stated'. Kept across request "
            "versions (D-67)."
        ),
    )
    resupply_every: StopRhythm | None = Field(
        default=None,
        description=(
            "How often the rider wants a shop within reach, in the unit they used. With "
            "minutes, each interval is a resupply stop of that length in the day; without, "
            "the shops are backups and the day holds no time for them -- 'resupply about "
            "every 30 min as optional'. None means no rhythm (D-88)."
        ),
    )
    break_every: StopRhythm | None = Field(
        default=None,
        description=(
            "The rider's break rhythm: 'snack breaks joined with resupply or viewpoint every "
            "28km' with 'quick 5min stops' is {every: {km: 28}, minutes: 5, prefer: "
            "[supplies, attraction]}. It places the breaks in place of the effort model's "
            "hourly marks; a rhythm without minutes takes the effort budget's share. None "
            "means the effort model (A-12)."
        ),
    )
    meal_every: StopRhythm | None = Field(
        default=None,
        description=(
            "The rider's meal rhythm: 'meal breaks at shops, but shorter 20min ones, every "
            "three hours' is {every: {minutes: 180}, minutes: 20, prefer: [supplies]}. It "
            "places the meals as break_every places the breaks, in place of the effort "
            "model's two-hourly marks; a rhythm without minutes takes a share of the food "
            "owed. It spaces the meals and leaves the food owed as it is. None means the "
            "effort model (A-12)."
        ),
    )

    @field_validator("interests", "stop_preferences")
    @classmethod
    def _check_lines(cls, value: list[str], info: ValidationInfo) -> list[str]:
        return _bounded_lines(value, str(info.field_name))

    def declined_keys(self) -> set[tuple[str, int]]:
        """``declined_places`` as (osm_type, osm_id) pairs, the key placement matches on."""
        keys: set[tuple[str, int]] = set()
        for ref in self.declined_places:
            osm_type, _, osm_id = ref.partition("/")
            keys.add((osm_type, int(osm_id)))
        return keys

    @field_validator("interest_categories", "extra_categories", "declined_places")
    @classmethod
    def _check_distinct(cls, value: list[str], info: ValidationInfo) -> list[str]:
        repeated = sorted({name for name in value if value.count(name) > 1})
        if repeated:
            raise ValueError(f"{info.field_name} names {', '.join(repeated)} more than once")
        return value


class SpareTimeTaken(StrictModel):
    """Minutes of a day's room the rider agreed to fill, and the lines that place them (D-68).

    The closest existing type is a ``mandatory_stops`` line, and it cannot hold
    the invariant this exists for: **an amount the rider agreed to, kept apart
    from where it went** -- the lines say where, this says how much and in whose
    words, so a plan that drops a line, or never gets one, is caught against the
    figure rather than read as a plan with fewer stops (D-68).
    """

    day: PositiveInt
    minutes: PositiveFloat = Field(description="The minutes the rider agreed to, their figure.")
    stated: BoundedText = Field(
        description="The rider's own words agreeing, quoted: 'yes, 20 min'.",
    )
    lines: OneLineList = Field(
        default_factory=list,
        description=(
            "The mandatory_stops lines, verbatim, that place these minutes: §5's proposal "
            "the rider said yes to (D-83's '20 min in Świdnica'). save-plan refuses a plan "
            "whose stops answering them hold fewer minutes, spare_time_not_placed."
        ),
    )
    released: BoundedText | None = Field(
        default=None,
        description=(
            "The rider's own words giving the minutes up, as a released lock is given up "
            "(D-72): with them, the plan need not place the minutes."
        ),
    )


class Stretch(StrictModel):
    """A stretch of the route in one country and one time zone (A-03, D-75).

    The closest existing type is the request's former ``time_zone``, one zone
    for the whole route, and it cannot hold the invariant this exists for:
    **the country and the clock are facts of a position on the route**, so a
    reader asks for the stretch at a kilometre and a route crossing a border
    changes the data, never the readers. An entry is a stretch, not a country:
    PL, CZ, PL is three entries.
    """

    country: str | None = Field(
        default=None,
        pattern=r"^[A-Z]{2}$",
        description=(
            "The ISO 3166-1 alpha-2 code of the country the stretch is in, e.g. 'PL': "
            "whose public holidays and trading rules its dates read (D-04). None leaves "
            "every holiday and trading-ban reading unknown. Filled from the route's country "
            "unless the rider names it, as the zone is."
        ),
    )
    time_zone: OneLine | None = Field(
        default=None,
        description=(
            "The IANA zone every clock time on the stretch is in, e.g. 'Europe/Warsaw' "
            "(A-03). Read where a time is computed rather than given -- the sun's -- and "
            "None leaves those unknown."
        ),
    )
    from_km: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "Where the stretch starts along the route. None on the first, which starts at "
            "the route's start; set on every later one, ascending."
        ),
    )

    @field_validator("time_zone")
    @classmethod
    def _known_zone(cls, value: str | None) -> str | None:
        if value is not None:
            zone(value)  # raises with the reason where the system knows no such zone
        return value


class TripRequest(StrictModel):
    """The user's request: route, dates, limits, and fixed decisions.

    Every free-text field here is untrusted input. It is checked at this
    boundary rather than wherever it is later used, because it reaches several
    places — agent context, a worker brief, the report — and each of them would
    otherwise have to remember (D-18). The text is bounded and rejected, never
    rewritten: §1 requires the user's constraints to be recorded as given.
    """

    title: OneLine
    track: OneLine = Field(description="Path to the GPX track used as the route backbone.")
    start_date: dt.date | None = None
    days: PositiveInt | None = None
    default_start_time: dt.time = Field(
        description="Start time for riding days without an explicit override."
    )
    start_time_overrides: dict[int, dt.time] = Field(
        default_factory=dict,
        description="Day number to start time, for days that differ from the default.",
    )
    stretches: list[Stretch] = Field(
        default_factory=list,
        description=(
            "The route's country and IANA zone, as stretches of the route: one entry in V1, "
            "[{'country': 'PL', 'time_zone': 'Europe/Warsaw'}]. Assumed from the route's "
            "country unless the rider names it. A later entry, where a route crosses a "
            "border, carries from_km; two neighbours never hold the same country and zone."
        ),
    )
    limits: DailyLimits = Field(default_factory=DailyLimits)
    rider: RiderFacts = Field(
        default_factory=RiderFacts,
        description=(
            "Rider facts that a tool reads, each one stated by the rider and never assumed (D-54)."
        ),
    )
    preferences: RiderPreferences = Field(
        default_factory=RiderPreferences,
        description=(
            "What the rider wants the plan to offer: interests, priorities, declined places, "
            "a resupply rhythm. Each stated by the rider and never assumed."
        ),
    )
    mandatory_stops: OneLineList = Field(default_factory=list)
    locked_decisions: OneLineList = Field(
        default_factory=list,
        description="Decisions the user has accepted; corrections must preserve these.",
    )
    spare_time_taken: list[SpareTimeTaken] = Field(
        default_factory=list,
        description=(
            "Each agreement to fill a day's room, at §4.1 or later, with the rider's figure "
            "and words and the stop lines placing it (D-68): a second agreement on a day is "
            "a second entry, its own lines, never merged into the first. Each entry quotes "
            "the rider itself, so it needs no 'stated' key of its own."
        ),
    )
    notes: BoundedText | None = None

    @model_validator(mode="after")
    def _spare_time_lines_are_stops(self) -> TripRequest:
        """A line placing agreed minutes is a stop line of this request, until released."""
        for taken in self.spare_time_taken:
            if taken.released is not None:
                continue
            missing = [line for line in taken.lines if line not in self.mandatory_stops]
            if missing:
                raise ValueError(
                    f"spare_time_taken for day {taken.day} names "
                    f"{', '.join(repr(line) for line in missing)}, which mandatory_stops does "
                    "not hold. The lines placing the minutes are stop lines, verbatim."
                )
        # One entry per agreement, so a day may hold several and each keeps its
        # quote whole; a line places one entry's minutes, never two entries'.
        held = [line for t in self.spare_time_taken if t.released is None for line in t.lines]
        shared = sorted({line for line in held if held.count(line) > 1})
        if shared:
            raise ValueError(
                f"spare_time_taken places {', '.join(repr(line) for line in shared)} in more "
                "than one entry. A line places one agreement's minutes: give each entry its "
                "own lines."
            )
        return self

    @model_validator(mode="before")
    @classmethod
    def _zone_into_stretches(cls, data: Any) -> Any:
        """Read a request from before 0.38.0, whose one ``time_zone`` covered the route.

        It becomes the one stretch's zone, with no country: what the record did
        not say is not this version's to fill (D-04).
        """
        if isinstance(data, dict) and "time_zone" in data:
            data = dict(data)
            zone_name = data.pop("time_zone")
            if zone_name is not None and not data.get("stretches"):
                data["stretches"] = [{"time_zone": zone_name}]
        return data

    @field_validator("stretches")
    @classmethod
    def _stretches_in_order(cls, value: list[Stretch]) -> list[Stretch]:
        for i, stretch in enumerate(value):
            if i == 0 and stretch.from_km is not None:
                raise ValueError("stretches[0] starts at the route's start: it takes no from_km")
            if i == 0:
                continue
            before = value[i - 1]
            if stretch.from_km is None or (
                before.from_km is not None and stretch.from_km <= before.from_km
            ):
                raise ValueError(
                    f"stretches[{i}] needs a from_km past the stretch before it: they are "
                    "listed in order along the route"
                )
            if (stretch.country, stretch.time_zone) == (before.country, before.time_zone):
                raise ValueError(
                    f"stretches[{i}] holds the country and zone of the stretch before it: "
                    "they are one stretch"
                )
        return value

    def stretch_at(self, km: float | None = None) -> Stretch | None:
        """The stretch the route is in at ``km``, the first where no kilometre is given."""
        found = None
        for stretch in self.stretches:
            if stretch.from_km is None or (km is not None and km >= stretch.from_km):
                found = stretch
        return found

    def date_of(self, day: int) -> dt.date | None:
        """The date riding day ``day`` (from 1) falls on; None where no start date is given."""
        return self.start_date + dt.timedelta(days=day - 1) if self.start_date else None

    @field_validator("title", "track")
    @classmethod
    def _check_line(cls, value: str, info: ValidationInfo) -> str:
        return _one_line(value, str(info.field_name))

    @field_validator("mandatory_stops", "locked_decisions")
    @classmethod
    def _check_lines(cls, value: list[str], info: ValidationInfo) -> list[str]:
        return _bounded_lines(value, str(info.field_name))

    @field_validator("mandatory_stops", "locked_decisions")
    @classmethod
    def _check_lines_distinct(cls, value: list[str], info: ValidationInfo) -> list[str]:
        """A line §3.1 resolves appears once: its candidate's id is derived from it."""
        repeated = sorted({line for line in value if value.count(line) > 1})
        if repeated:
            raise ValueError(
                f"{info.field_name} holds {', '.join(repr(line) for line in repeated)} more "
                "than once. Ask the rider whether they meant one stop or two, and record "
                "two in words that tell them apart."
            )
        return value

    @field_validator("notes")
    @classmethod
    def _check_text(cls, value: str | None, info: ValidationInfo) -> str | None:
        return None if value is None else _bounded_text(value, str(info.field_name))

    def start_time_for(self, day: int) -> dt.time:
        """Start time for ``day``, falling back to the default."""
        return self.start_time_overrides.get(day, self.default_start_time)


# The request fields a provenance key may reach one level into, as in
# 'limits.max_day_duration_h' or 'preferences.interests': the ones holding
# several values the rider states separately.
NESTED_REQUEST_FIELDS: dict[str, type[StrictModel]] = {
    "limits": DailyLimits,
    "rider": RiderFacts,
    "preferences": RiderPreferences,
}


# The request's list fields, each item quoted on its own in
# ``RequestRecord.quotes`` (D-42): a line, or for ``start_time_overrides`` the
# day as text. A preference list is keyed one level into ``preferences``.
LIST_QUOTE_FIELDS: tuple[str, ...] = (
    "mandatory_stops",
    "locked_decisions",
    "start_time_overrides",
    "preferences.stop_preferences",
    "preferences.interests",
)

# The list fields whose line may be edited, its quotes carried by ``replaces``.
# A lock is never edited: a reworded lock is a release and a new lock (D-72).
ReplaceableField = Literal[
    "mandatory_stops", "preferences.stop_preferences", "preferences.interests"
]


def list_items(request: TripRequest, key: str) -> list[str]:
    """The items of a list field a quote is keyed by: its lines, or its days as text."""
    head, _, sub = key.partition(".")
    value = getattr(getattr(request, head), sub) if sub else getattr(request, head)
    return [str(day) for day in value] if isinstance(value, dict) else list(value)


QuoteMap = dict[str, dict[str, list[str]]]


def _check_quotes(value: QuoteMap, account: str) -> QuoteMap:
    """A quote map names a list field, and each item carries quotes, none blank."""
    for key, items in value.items():
        if key not in LIST_QUOTE_FIELDS:
            raise ValueError(
                f"{account} names {key!r}, which is not a list field. Known: "
                f"{', '.join(LIST_QUOTE_FIELDS)}; any other field is quoted in stated."
            )
        for item, quotes in items.items():
            if not quotes:
                raise ValueError(f"{account}[{key!r}][{item!r}] holds no quote")
            for text in quotes:
                if not text.strip():
                    raise ValueError(f"{account}[{key!r}][{item!r}] holds an empty quote")
                _bounded_text(text, f"{account}[{key}]")
    return value


class LineReplacement(StrictModel):
    """A list line this version edits, naming the line of the previous version it replaces.

    The closest existing type is :class:`LockRelease`, a previous line named
    with the rider's words, and it cannot hold the invariant this exists for:
    **two lines of two versions that are one request**. Compared by text, an
    edited line is a line dropped and one added, and its earlier quotes and a
    stop decided for it go with the old text (a recorded run's meal line lost its
    quotes at v3 and v4). The words for the edit are the new line's quotes.
    """

    field: ReplaceableField = Field(description="The list field both lines are in.")
    line: OneLine = Field(description="The line as this version holds it, verbatim.")
    replaces: OneLine = Field(
        description="The previous version's line it edits, verbatim as that version held it."
    )


class Derivation(StrictModel):
    """A request value the agent worked out from the rider's words (D-69).

    The closest existing type is ``RequestRecord.stated``'s value, one quote per
    field, and it cannot hold the invariant this exists for: **the words and
    the step from them to the value, kept apart**. "Starting around 9:00" and
    "before train ~17:00h" are the rider's; 8 hours is the agent's arithmetic
    on them. Filed as a quote, the figure reads as the rider's own; filed as an
    assumption, it reads as the agent's guess. It is neither.
    """

    from_words: list[str] = Field(
        min_length=1,
        description="The rider's own words the value was worked out from, each quoted.",
    )
    reasoning: str = Field(
        min_length=1,
        description="How the value follows from those words, in one sentence.",
    )

    @field_validator("from_words")
    @classmethod
    def _check_quotes(cls, value: list[str]) -> list[str]:
        for text in value:
            if not text.strip():
                raise ValueError("a quote in from_words is empty")
            _bounded_text(text, "derived.from_words")
        return value

    @field_validator("reasoning")
    @classmethod
    def _check_reasoning(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("reasoning is empty: a derivation says how the value follows")
        _bounded_text(value, "derived.reasoning")
        return value


class LockRelease(StrictModel):
    """A locked decision the rider gave up, with their words giving it up (D-72).

    The closest existing type is ``RequestRecord.stated``'s value, a quote per
    request field, and it cannot hold the invariant this exists for: **a lock
    that is absent from this version and present in the one before, named with
    the words that removed it**. A quote accounts for a value the request
    carries; a released lock is one it no longer carries, so there is no field
    left for a quote to sit under.
    """

    line: OneLine = Field(
        description="The locked_decisions line released, verbatim as the previous version held it."
    )
    words: str = Field(
        min_length=1,
        description="The rider's own words releasing it, quoted rather than paraphrased.",
    )

    @field_validator("words")
    @classmethod
    def _check_words(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("words is empty: a lock is released by the rider, in their words")
        _bounded_text(value, "released.words")
        return value


class RequestAmendment(StrictModel):
    """A correction to the run's newest request record: the fields it changes, and why.

    The closest existing type is :class:`RequestRecord`, and it cannot hold the
    invariant this exists for: **a partial request, whose every changed value
    carries its own provenance**. A whole record restates what did not change,
    and a recorded run made each correction by loading the previous record
    and editing it: ``notes`` grew by concatenation, and a quote the correction
    made false survived beside the new value. Here a field not named is carried
    verbatim, a field named is replaced -- ``limits``, ``rider`` and
    ``preferences`` one level into them -- and ``save-request --amend`` refuses a changed value whose
    words are not in the amendment, so an old quote never covers a new figure.
    """

    request: dict[str, Any] = Field(
        description=(
            "The request fields this correction changes, each with its whole new value; "
            "limits, rider and preferences take only the keys that change. A field not named keeps the "
            "previous version's value. null or an empty list clears a field."
        )
    )
    stated: dict[str, str] = Field(
        default_factory=dict, description="As RequestRecord.stated, for the changed fields."
    )
    assumed: dict[str, str] = Field(
        default_factory=dict, description="As RequestRecord.assumed, for the changed fields."
    )
    derived: dict[str, Derivation] = Field(
        default_factory=dict, description="As RequestRecord.derived, for the changed fields."
    )
    open_questions: OneLineList | None = Field(
        default=None,
        description="The open questions now, replacing the previous list; null keeps it.",
    )
    released: list[LockRelease] = Field(
        default_factory=list, description="As RequestRecord.released (D-72)."
    )
    quotes: QuoteMap = Field(
        default_factory=dict,
        description=(
            "As RequestRecord.quotes, the new words only: each is appended to its item's "
            "quotes, which an unchanged item and an edited one named in replaces carry over. "
            "A new or edited item needs words here."
        ),
    )
    replaces: list[LineReplacement] = Field(
        default_factory=list, description="As RequestRecord.replaces (D-42)."
    )
    source: str | None = Field(
        default=None,
        description="Where the correction's words arrived; null keeps the previous source.",
    )

    @field_validator("quotes")
    @classmethod
    def _check_quote_map(cls, value: QuoteMap) -> QuoteMap:
        return _check_quotes(value, "quotes")


def _check_request_key(key: str, account: str) -> None:
    """A provenance key names a request field, or one level into a nested one."""
    field, _, sub = key.partition(".")
    if field not in TripRequest.model_fields:
        raise ValueError(
            f"{account} names {key!r}, which is not a request field. "
            f"Known: {', '.join(sorted(TripRequest.model_fields))}."
        )
    if not sub:
        return
    nested = NESTED_REQUEST_FIELDS.get(field)
    if nested is None or sub not in nested.model_fields:
        known = ", ".join(
            f"{name}.{inner}"
            for name, model in NESTED_REQUEST_FIELDS.items()
            for inner in model.model_fields
        )
        raise ValueError(
            f"{account} names {key!r}, which is not a field one level into a request "
            f"field. Known: {known}."
        )


class RequestRecord(StrictModel):
    """The request as §1 established it, with where every value came from.

    A rider does not write JSON. §1 takes "the user's own words" and the agent
    turns them into a request, which leaves one question that matters more than
    the structure: which of these values did the rider actually give? A limit
    the agent supplied and a limit the rider stated read identically in a
    `TripRequest`, and the whole of §1 is the instruction not to plan around a
    silence.

    So every field the request sets is accounted for here -- quoted in
    ``stated``, labelled in ``assumed``, or worked out from the rider's words
    in ``derived`` -- and `save-request` refuses a record that leaves one
    unaccounted. That turns "the agent did not invent a limit" from a promise
    into a check (D-42, D-69).
    """

    request: TripRequest
    stated: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Request field name -- or one level into limits, rider or preferences, as in "
            "'preferences.interests' -- to the rider's own words it came from, quoted rather "
            "than paraphrased."
        ),
    )
    assumed: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Request field name, or a dotted key as in 'stated', to why this value was "
            "assumed; it becomes a labelled assumption of the plan (R-03, A-11)."
        ),
    )
    derived: dict[str, Derivation] = Field(
        default_factory=dict,
        description=(
            "Request field name -- or one level into limits, rider or preferences, as in "
            "'limits.max_day_duration_h' -- to the rider's words a value was worked out from "
            "and how (D-69): '09:00 start' and 'train ~17:00' give an 8 h day. A dotted "
            "key accounts for that one value, ahead of a quote for the whole field."
        ),
    )
    open_questions: OneLineList = Field(
        default_factory=list,
        description=(
            "What the rider still has to answer. It travels into the plan, never settled by "
            "the planner."
        ),
    )
    source: str | None = Field(
        default=None,
        description=(
            "Where the rider's words arrived: a conversation, a message, a file they wrote."
        ),
    )
    released: list[LockRelease] = Field(
        default_factory=list,
        description=(
            "Each locked_decisions line of the run's previous request version that this one "
            "no longer carries, with the rider's words releasing it. save-request refuses a "
            "version that drops a lock without naming it here (D-72)."
        ),
    )
    quotes: QuoteMap = Field(
        default_factory=dict,
        description=(
            "Each list field -- mandatory_stops, locked_decisions, start_time_overrides "
            "(keyed by the day), preferences.stop_preferences, preferences.interests -- to "
            "each of its items, verbatim, to the rider's words for that item in the order "
            "they were said: the question asked and the reply included. A list field is "
            "quoted here, item by item, never in stated (D-42)."
        ),
    )
    replaces: list[LineReplacement] = Field(
        default_factory=list,
        description=(
            "Each line this version edits, with the previous version's line it replaces: "
            "its quotes and a stop decided for it follow the edit (D-42, D-55)."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _zone_key_into_stretches(cls, data: Any) -> Any:
        """A record from before 0.38.0 accounts for ``time_zone``: it accounts for ``stretches``."""
        if not isinstance(data, dict):
            return data
        data = dict(data)
        for account in ("stated", "assumed", "derived"):
            held = data.get(account)
            if isinstance(held, dict) and "time_zone" in held and "stretches" not in held:
                data[account] = {
                    ("stretches" if key == "time_zone" else key): value
                    for key, value in held.items()
                }
        return data

    @field_validator("stated", "assumed")
    @classmethod
    def _check_provenance(cls, value: dict[str, str], info: ValidationInfo) -> dict[str, str]:
        for field, text in value.items():
            _check_request_key(field, str(info.field_name))
            if not text.strip():
                raise ValueError(
                    f"{info.field_name}[{field!r}] is empty. A field is accounted for by "
                    "what the rider said or by why it was assumed, never by a blank."
                )
            _bounded_text(text, f"{info.field_name}[{field}]")
        return value

    @field_validator("quotes")
    @classmethod
    def _check_quote_map(cls, value: QuoteMap) -> QuoteMap:
        return _check_quotes(value, "quotes")

    @field_validator("derived")
    @classmethod
    def _check_derived_keys(cls, value: dict[str, Derivation]) -> dict[str, Derivation]:
        for key in value:
            _check_request_key(key, "derived")
        return value

    @field_validator("open_questions")
    @classmethod
    def _check_questions(cls, value: list[str]) -> list[str]:
        return _bounded_lines(value, "open_questions")
