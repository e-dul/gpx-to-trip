"""Structured models for the tool and persistence boundaries.

These cover the request, the plan, source records, and worker results. They are
intentionally small: enough to persist a plan and validate it, not a complete
domain model.

:data:`MODELS` names every model a caller writes or reads, so the ``schema``
subcommand can hand out the contract instead of a caller inferring it from an
example.

Every model inherits ``StrictModel``, which forbids unknown fields: a typo in a
persisted artifact or a worker result fails rather than being dropped. Two
details encode requirements rather than convenience: ``DailyLimits`` keeps
``preferred_*`` apart from ``max_*``, never treated alike; and
``OvernightArea`` has no field for a property, a price, availability or a
booking, which a test asserts (R-04).

``RouteSummary.profile`` holds the full-resolution profile, and ``to_dict``
emits its coarsened ``SUMMARY_PROFILE_BINS`` form, leaving ``detail`` for the
caller to fill in once it knows where the full profile went; ``ascent_m`` is
``None`` where no point carries elevation, since a zero would read as flat
ground (D-04). ``DayPlan.start_time`` is optional so that an unresolved start
can be recorded and then failed by validation. ``datetime`` is imported as
``dt`` because ``DayPlan`` has a field named ``date``.

``MODELS`` holds the documents a caller writes or reads, and not the parts a
tool computes inside them (D-92); a test asserts every entry produces a schema.
§3.1's two contracts are ``StopReadings`` -- the agent's reading of each
``mandatory_stops`` and ``locked_decisions`` line, verbatim, with the request
version -- and ``StopCandidate``, a reading plus an ``outcome`` discriminated
on ``resolution``. ``candidate_id(field, line)`` derives the id from the line
alone and ``StopCandidate`` refuses any other, which is why ``TripRequest``
refuses a line repeated within either field.

``RunManifest`` and ``ManifestDocument`` describe the manifest, which ``runs``
writes as plain data without importing a model; a test validates a real run's
manifest against ``RunManifest``, the one thing keeping the two together. A
length bound travels with its field: ``OneLine``, ``BoundedText``,
``OneLineList`` and ``BoundedTextList`` carry ``max_length``, so ``maxLength``
and ``maxItems`` reach the schema, and the validators stay for what no JSON
Schema keyword states, line breaks and control characters (D-18).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    PositiveFloat,
    PositiveInt,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic.json_schema import SkipJsonSchema

from .clock import zone
from .places import CATEGORIES, ON_DEMAND
from .text import slug

StopKind = Literal["attraction", "food", "water", "resupply", "rest", "meal", "other"]
OsmType = Literal["node", "way", "relation"]
ResearchDepth = Literal["deep", "shallow"]
SourceStatus = Literal["used", "conflicting", "superseded", "inconclusive"]
SourceTier = Literal["official", "crowd_sourced", "editorial", "derived", "unknown"]
# The fixed vocabulary of what research settles about a place (D-76). A
# planner's wish beyond these is a candidate's question, not a new claim: the
# checks key on the claim, so free text would make every check a fold.
Claim = Literal["identity", "access", "visit_forms", "hours", "visit_minutes", "water_available"]
# What is known of one claim about one place. ``unasked`` is never written: it
# is what a claim no finding carries reads as. ``not_applicable`` is *no hours
# apply* -- a park, a ruin seen from the road -- which is neither a lead nor
# verified. A closure is ``contradicted`` on identity or access.
ClaimStatus = Literal["unasked", "lead", "confirmed", "contradicted", "not_found", "not_applicable"]
# D-29's reading of one researched stop's cited sources against its day:
# ``untestable`` is an official, used, retrieved source whose period cannot be
# tested, and ``unsourced`` a stop that cites no source the plan holds.
StopVerdict = Literal["verified", "lead", "untestable", "unsourced"]


class StrictModel(BaseModel):
    """Base model that rejects unknown fields.

    A typo in a persisted artifact or a worker result should fail loudly rather
    than be silently dropped.
    """

    model_config = ConfigDict(extra="forbid")


# Caps on free text arriving from outside. They are structural, not editorial:
# the request's words reach agent context and worker briefs, where a field that
# can carry line breaks can carry something that reads as a new instruction,
# and a field with no length bound can crowd out the brief around it.
MAX_LINE_CHARS = 300
MAX_TEXT_CHARS = 4000
MAX_LIST_ITEMS = 50

# What is read out of a source's free-text ``applies_to``. Nothing is inferred
# from the surrounding words: a period either carries dates or says nothing
# this code can test.
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_ISO_MONTH = re.compile(r"\b(\d{4}-\d{2})(?!-)")
_ISO_YEAR = re.compile(r"\b(\d{4})\b(?!-)")

# The research budget: A-17's cap and the per-worker quotas that fit inside it.
# It is here, as figures, and not in the skill as prose, because it is the one
# thing a planner must not type: a quota a model states is a number nothing
# measured (D-04), and lowering the budget for a test run then means editing
# prose a model may or may not follow. ``save-research-plan --budget`` names
# which of these a run uses, and a plan that states a figure itself keeps it
# and says so, so raising the budget stays visible in the artifact.
#
# A-17: a development-stage guard rather than a measured figure. The quotas are
# the shape the first recorded research spend supports -- it spent 18 on the sights and 3 on the
# services -- and they deliberately leave the cap binding nothing.
DEFAULT_RETRIEVAL_CAP = 40
RETRIEVAL_CAP_REASON = (
    f"A-17: one run's research is capped at {DEFAULT_RETRIEVAL_CAP} retrievals across all "
    "workers, a development-stage guard rather than a measured figure."
)
DEFAULT_WORKER_QUOTAS: dict[str, int] = {
    "research-sights": 12,
    "research-services": 5,
}

# The test budget. Not a measurement of anything: it is small enough that a
# development run reaches the end of the research step while the owner watches,
# which is what makes the step's own machinery testable. A plan saved under it
# says so in ``budget``, so a run planned on the test cap is never mistaken for
# one planned on A-17's.
TEST_RETRIEVAL_CAP = 10
TEST_RETRIEVAL_CAP_REASON = (
    f"The test budget: {TEST_RETRIEVAL_CAP} retrievals across all workers, chosen for a "
    "responsive development run rather than for plan quality. Not a measured figure and "
    "not A-17."
)
TEST_WORKER_QUOTAS: dict[str, int] = {
    "research-sights": 5,
    "research-services": 2,
}


@dataclass(frozen=True)
class ResearchBudget:
    """One named set of research figures: the cap, its reason, and the quotas.

    A budget is keyed by *worker* rather than by topic name: the worker is the
    identity ``save-research-plan`` already requires to be distinct across
    topics, while a topic's name is free text a planner chooses.
    """

    name: str
    retrieval_cap: int
    cap_reason: str
    worker_quotas: dict[str, int]

    def quota_for(self, worker: str) -> int | None:
        """This budget's quota for ``worker``, or None when it has none.

        None is unknown and not zero: a worker the budget says nothing about
        gets no quota, and the plan is refused rather than silently allocated
        nothing.
        """
        return self.worker_quotas.get(worker)


RESEARCH_BUDGETS: dict[str, ResearchBudget] = {
    "default": ResearchBudget(
        name="default",
        retrieval_cap=DEFAULT_RETRIEVAL_CAP,
        cap_reason=RETRIEVAL_CAP_REASON,
        worker_quotas=DEFAULT_WORKER_QUOTAS,
    ),
    "test": ResearchBudget(
        name="test",
        retrieval_cap=TEST_RETRIEVAL_CAP,
        cap_reason=TEST_RETRIEVAL_CAP_REASON,
        worker_quotas=TEST_WORKER_QUOTAS,
    ),
}


@dataclass(frozen=True)
class ClaimRule:
    """Where a claim is settled and what may settle it (D-29).

    ``asked_by`` is the funnel step that asks it (D-76): the prefetch's shallow
    confirm, or the research a worker does.
    ``confirmed_by`` is the bar: the source tiers a ``confirmed`` status may
    rest on. A claim citing only lower tiers is a lead whatever the worker
    called it, and ``save-worker-result`` says so.
    """

    asked_by: Literal["prefetch", "research"]
    confirmed_by: frozenset[str]
    bar: str


CLAIMS: dict[str, ClaimRule] = {
    "identity": ClaimRule(
        "prefetch",
        frozenset({"official", "editorial", "crowd_sourced"}),
        "Still there, and what it is. An encyclopedia entry settles it; a closure is "
        "contradicted, and a lead until an official source settles it (D-40).",
    ),
    "access": ClaimRule(
        "research",
        frozenset({"official"}),
        "Whether and how the public gets in, on the ride date: the operator's or the "
        "authority's own word (D-29).",
    ),
    "visit_forms": ClaimRule(
        "research",
        frozenset({"official", "editorial"}),
        "The forms of visit the place offers -- seen from outside, a walk in the grounds, "
        "a guided tour -- as a list.",
    ),
    "hours": ClaimRule(
        "research",
        frozenset({"official"}),
        "The hours that apply on the ride date, from an official source whose period "
        "covers it (D-29). not_applicable where no hours apply.",
    ),
    "visit_minutes": ClaimRule(
        "research",
        frozenset({"official", "editorial"}),
        "What a visit costs in minutes, as a number a source states. An impression is not "
        "a source.",
    ),
    "water_available": ClaimRule(
        "research",
        frozenset({"official"}),
        "Whether a tap gives water on the ride date; often seasonal.",
    ),
}
DEFAULT_BUDGET_NAME = "default"


# The same bounds as types, so that they travel with the field they bind and
# reach ``schema --model``. The validators below still run: they reject line
# breaks and control characters, which no JSON Schema keyword states. What was
# missing is the length, which the skill calls part of the contract and which
# both independent passes exceeded on their first attempt -- against a limit
# the published schema did not mention.
OneLine = Annotated[str, Field(max_length=MAX_LINE_CHARS)]
BoundedText = Annotated[str, Field(max_length=MAX_TEXT_CHARS)]
OneLineList = Annotated[list[OneLine], Field(max_length=MAX_LIST_ITEMS)]
BoundedTextList = Annotated[list[BoundedText], Field(max_length=MAX_LIST_ITEMS)]


def _one_line(value: str, field: str) -> str:
    """Reject text that cannot be a single line, rather than repairing it.

    Repairing would change the user's words, which §1 requires to be recorded
    as given. A refusal says which field and why; a silent strip would not.
    """
    if len(value) > MAX_LINE_CHARS:
        raise ValueError(f"{field} is longer than {MAX_LINE_CHARS} characters")
    if any(character in value for character in "\r\n"):
        raise ValueError(f"{field} must be a single line; it contains a line break")
    if any(ord(character) < 32 and character != "\t" for character in value):
        raise ValueError(f"{field} contains control characters")
    return value


def _bounded_text(value: str, field: str) -> str:
    """Multi-line text, bounded in length and free of control characters."""
    if len(value) > MAX_TEXT_CHARS:
        raise ValueError(f"{field} is longer than {MAX_TEXT_CHARS} characters")
    if any(ord(character) < 32 and character not in "\t\r\n" for character in value):
        raise ValueError(f"{field} contains control characters")
    return value


def _bounded_lines(values: list[str], field: str) -> list[str]:
    """A list of single-line entries, bounded in count."""
    if len(values) > MAX_LIST_ITEMS:
        raise ValueError(f"{field} holds more than {MAX_LIST_ITEMS} entries")
    return [_one_line(value, f"{field}[{index}]") for index, value in enumerate(values)]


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
            "is the breaks' alone: the meal takes its own minutes beside it. None means "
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
    meal_minutes: PositiveFloat | None = Field(
        default=None,
        description=(
            "How long the rider says a meal takes, where they state a length and no place "
            "('a major meal ~30min'). It replaces A-12's 30 for the effort model's meal; a "
            "meal at a named place is a stop line with its own minutes. Under A-12's "
            "20-minute floor it stands and is reported (stop_time_below_effort_floor). "
            "None means A-12's 30."
        ),
    )


# A category as the discovery pass names it. The names are the vocabulary
# `places` owns, so the schema publishes them as an enum and a caller can see
# what is accepted rather than learning it from a refusal (D-53).
CategoryName = Literal[tuple(CATEGORIES)]  # type: ignore[valid-type]

# A category discovery fetches only where the request asks for it (D-84); the first pass is searched whatever the request says.
OnDemandCategory = Literal[ON_DEMAND]  # type: ignore[valid-type]

# An OpenStreetMap object as a ranking and a research candidate name it.
PLACE_REF_PATTERN = r"^(node|way|relation)/[1-9][0-9]*$"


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
    what an unstated length means is the field's, below. A record written
    before 0.14.0 holds a bare interval as ``resupply_every`` and reads as
    ``{every: <interval>}``: no minutes, so backups, which is what it meant then.
    """

    every: RouteInterval
    minutes: PositiveFloat | None = Field(
        default=None,
        description=(
            "The length of each stop, as the rider gave it ('quick 5min stops'). What None "
            "means is the field's: break_every's is the effort budget's share, "
            "resupply_every's no stop at all."
        ),
    )
    prefer: list[CategoryName] = Field(
        default_factory=list,
        description=(
            "The categories the stop should settle on where the stretch holds one, as the "
            "discovery vocabulary names them: 'joined with resupply or viewpoint' is "
            "[supplies, attraction]. A preference, read by the weight per purpose, never an "
            "exclusion. Empty means the purpose's own: any for a break, supplies and food "
            "for a resupply."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _bare_interval(cls, data: Any) -> Any:
        # A pre-0.14.0 resupply_every holds the interval itself.
        if isinstance(data, dict) and data and set(data) <= {"km", "minutes"}:
            return {"every": data}
        return data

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
    - ``extra_categories``: ``find-places-along-route`` fetches them beside
      the first pass (D-84).
    - ``declined_places``: ``save-research-plan`` refuses a plan carrying one,
      stop placement never takes one, ``resolve-stops`` refuses a line naming
      one, and ``validate-plan`` fails a stop holding one (D-67).
    - ``resupply_every``: the stretch view of ``query-places``, and whether
      ``propose-stages`` reads a supplies gap (D-88); with ``minutes``, stop
      placement.
    - ``break_every``: stop placement, in place of the effort model's marks
      (D-81).
    """

    interests: OneLineList = Field(default_factory=list)
    interest_categories: list[CategoryName] = Field(
        default_factory=list,
        description=(
            "The place categories the rider prioritises, as the discovery vocabulary names "
            "them: the agent maps the rider's words onto them ('lakes' is natural) and the "
            "words stay in 'stated'. A priority, not an exclusion -- a category left out is "
            "still searched and still eligible -- and it does not steer discovery, which "
            "is extra_categories' (D-53, D-84). Empty means no priority."
        ),
    )
    extra_categories: list[OnDemandCategory] = Field(
        default_factory=list,
        description=(
            "The on-demand categories the rider's words ask discovery for, beside the first "
            "pass it always searches: the agent maps them ('water every 20 km' is water, "
            "'toilet stops' is toilets) and the words stay in 'stated'. overnight is fetched "
            "for any request that is not a single day without being named. A category not "
            "fetched reads as not searched, never as none found. Empty means the first pass."
        ),
    )
    stop_preferences: OneLineList = Field(
        default_factory=list,
        description=(
            "What the rider wants out of the stops themselves, in their own words: long "
            "visits, or mostly riding along. §1 records it; no step here reasons about it. "
            "It is not a figure and never becomes one -- it bears on whether to stop and on "
            "which of several sourced durations to take, and a duration it scaled would be "
            "a figure no source gave. A break rhythm or a break's length is break_every, "
            "a resupply rhythm resupply_every, not a line here."
        ),
    )
    declined_places: list[Annotated[str, Field(pattern=PLACE_REF_PATTERN)]] = Field(
        default_factory=list,
        max_length=MAX_LIST_ITEMS,
        description=(
            "Places the rider said they do not want, as OpenStreetMap refs ('way/123') the "
            "agent read from their words, which stay in 'stated'. Kept across request "
            "versions. Stop placement never takes one; save-research-plan, resolve-stops "
            "and validate-plan refuse one."
        ),
    )
    resupply_every: StopRhythm | None = Field(
        default=None,
        description=(
            "How often the rider wants a shop within reach, in the unit they used. With "
            "minutes, each interval is a resupply stop of that length in the day; without, "
            "the shops are the backups every plan lists between its stops and the day holds "
            "no time for them -- 'resupply about every 30 min as optional'. None means the "
            "rider stated no rhythm, and propose-stages reads the day's supplies gaps for "
            "\u00a74.1 (D-88)."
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
    time_zone: OneLine | None = Field(
        default=None,
        description=(
            "The IANA zone every clock time of the trip is in, e.g. 'Europe/Warsaw' (A-03). "
            "Read where a time is computed rather than given -- the sun's -- and None leaves "
            "those unknown. Assumed from the route's country unless the rider names it."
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
            "Each day's room the rider agreed to fill at §4.1, with their figure and words "
            "and the stop lines placing it (D-68). Each entry quotes the rider itself, so "
            "it needs no 'stated' key of its own."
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
        days = [taken.day for taken in self.spare_time_taken]
        if len(days) != len(set(days)):
            raise ValueError("spare_time_taken holds a day more than once: one entry per day")
        return self

    @field_validator("time_zone")
    @classmethod
    def _known_zone(cls, value: str | None) -> str | None:
        if value is not None:
            zone(value)  # raises with the reason where the system knows no such zone
        return value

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
    source: str | None = Field(
        default=None,
        description="Where the correction's words arrived; null keeps the previous source.",
    )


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
            "than paraphrased. §1 records a constraint as given, and a paraphrase is the "
            "agent's reading of it."
        ),
    )
    assumed: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Request field name, or a dotted key as in 'stated', to why this value was "
            "assumed, as the labelled assumption "
            "it has to become in the plan (R-03, A-11). A value with no reason is the "
            "silence §1 forbids planning around."
        ),
    )
    derived: dict[str, Derivation] = Field(
        default_factory=dict,
        description=(
            "Request field name -- or one level into limits, rider or preferences, as in "
            "'limits.max_day_duration_h' -- to the rider's words a value was worked out from "
            "and how (D-69): '09:00 start' and 'train ~17:00' give an 8 h day, which is the "
            "agent's arithmetic on the rider's words, neither a quote nor an assumption. A "
            "dotted key accounts for that one value and takes precedence over a quote for "
            "the whole field."
        ),
    )
    open_questions: OneLineList = Field(
        default_factory=list,
        description=(
            "What the rider still has to answer. A gap recorded here is not an obstacle to "
            "saving the record -- planning may legitimately start with questions open -- "
            "but it travels into the plan rather than being settled by the planner."
        ),
    )
    source: str | None = Field(
        default=None,
        description=(
            "Where the rider's words arrived: a conversation, a message, a file they wrote. "
            "Named so a reader can tell a request the rider typed from one drafted for them."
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


class Source(StrictModel):
    """A record of one external source actually consulted.

    One record per retrieval, not per claim: ``claim`` says what planning role
    the retrieval served, and the per-claim wiring is the ``source_ids`` on the
    stop or overnight area that rests on it.

    Sources that turned out to be conflicting or inconclusive are recorded too,
    not only those supporting the final selection.

    ``status`` and ``tier`` answer different questions and are kept apart:
    ``status`` is what this plan did with the source, ``tier`` is what kind of
    source it is. Neither is a credibility score — a report states the tier and
    lets the reader weigh it rather than asserting a confidence this project
    cannot justify.
    """

    id: str
    title: str
    publisher: str | None = None
    url: str | None = None
    retrieved_at: dt.datetime | None = None
    applies_to: str | None = Field(
        default=None,
        description=(
            "The date or period the information applies to, as ISO dates "
            "('2026-11-01 to 2027-03-31'), and nothing else. Null where the page "
            "states none; why it does not cover a date belongs in limitations."
        ),
    )
    claim: str | None = Field(
        default=None, description="The claim or planning decision this source informed."
    )
    status: SourceStatus = "used"
    tier: SourceTier = Field(
        default="unknown",
        description=(
            "What kind of source this is: the operator's or authority's own publication "
            "(official), a crowd-sourced dataset such as OpenStreetMap (crowd_sourced), "
            "a publication reporting on it (editorial), or a restatement of another source "
            "(derived). Left unknown rather than guessed."
        ),
    )
    original_id: str | None = Field(
        default=None,
        description=(
            "The source this one restates, required when the tier is derived. Several "
            "summaries of one original are not independent confirmation, and without this "
            "link they look like several sources."
        ),
    )
    limitations: str | None = None
    candidate_refs: list[str] = Field(
        default_factory=list,
        description=(
            "In a worker's result: the candidates this retrieval served, each as "
            "'<osm_type>/<osm_id>', or the candidate's name where it has no OSM reference. "
            "A retrieval serving two candidates names both and counts for both. Empty on a "
            "record no worker retrieved, such as discovery's register."
        ),
    )

    def covers(self, day: dt.date) -> bool | None:
        """Whether ``applies_to`` says this source covers ``day``.

        True, False, or **None for cannot be told** -- ``applies_to`` is free
        text, and text with no date in it says nothing either way. Reporting
        that as coverage would be D-04's fault applied to a period, and
        reporting it as a failure would call an unparsed note wrong.

        What is read: ISO dates in the text. Two or more mean the first and
        last bound a period; one means that day alone; a bare ``YYYY-MM``
        means that month, and a bare ``YYYY`` says nothing finer than the year
        and is read as that year.
        """
        dates = [dt.date.fromisoformat(match) for match in _ISO_DATE.findall(self.applies_to or "")]
        if len(dates) >= 2:
            return min(dates) <= day <= max(dates)
        if len(dates) == 1:
            return dates[0] == day
        months = _ISO_MONTH.findall(self.applies_to or "")
        if months:
            return day.strftime("%Y-%m") in months
        years = _ISO_YEAR.findall(self.applies_to or "")
        if years:
            return day.strftime("%Y") in years
        return None

    def verifies(self, day: dt.date | None) -> bool | None:
        """Whether this source verifies a claim for ``day``, in D-29's terms.

        A claim is verified by a source of tier ``official`` carrying it, with
        ``retrieved_at`` set and ``applies_to`` covering the date it is planned
        for. Anything short of official or unretrieved is False -- that is a
        lead, and the plan carries it as one. None means the bar cannot be
        tested: an official, retrieved source whose period says nothing, or a
        day with no date to test against. An official page retrieved in March
        stating summer hours is not verification for a November ride, and this
        is where that is noticed.

        A source whose ``status`` is not ``used`` is a lead whatever its tier:
        an inconclusive or conflicting page did not establish the claim, and
        its ``applies_to`` is often a sentence about why ("does not cover
        2026-11-14"), whose date ``covers`` would read as the period.
        """
        if self.tier != "official" or self.retrieved_at is None or self.status != "used":
            return False
        if day is None:
            return None
        return self.covers(day)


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
    source_id: str

    @model_validator(mode="before")
    @classmethod
    def _no_reach_cost(cls, data: Any) -> Any:
        # Recorded before 0.14.0, against D-31's reach budget, which is gone.
        if isinstance(data, dict) and "reach_cost_m" in data:
            return {k: v for k, v in data.items() if k != "reach_cost_m"}
        return data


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
            "The categories admissible for this stop's kind that this run actually "
            "searched. A category the run never queried belongs in not_searched instead: "
            "claiming it was looked for is the failure this whole record exists to remove."
        )
    )
    not_searched: list[str] = Field(
        default_factory=list,
        description=(
            "Categories admissible for this kind that the run never searched, so the "
            "negative result does not cover them. Searching one may still find a place."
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

    @model_validator(mode="before")
    @classmethod
    def _no_reach_budget(cls, data: Any) -> Any:
        # Recorded before 0.14.0, against D-31's reach budget, which is gone.
        if isinstance(data, dict):
            gone = {"reach_budget_m", "along_route_cost_weight", "offset_cost_weight"}
            return {k: v for k, v in data.items() if k not in gone}
        return data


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

    @model_validator(mode="before")
    @classmethod
    def _before_0_14(cls, data: Any) -> Any:
        # A plan saved before 0.14.0 says "rule", and every rule then was A-12's;
        # its reach figures were against D-31's budget, which is gone.
        if not isinstance(data, dict):
            return data
        gone = {"reach_budget_m", "reach_cost_m", "within_budget", "weighted_cost_m"}
        data = {k: v for k, v in data.items() if k not in gone}
        if data.get("placed_by") == "rule":
            data["placed_by"] = "effort"
        return data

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
            " None for a stop that stayed a position, an area, and a plan saved before 0.14.0."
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
            "figure, so zero and the stop is ridden past. After a merge, the longer "
            "length's. placement.placed_by says where the stop is; this, how long. None on "
            "a plan saved before 0.14.0, which is unknown."
        ),
    )
    purposes: list[StopKind] = Field(
        default_factory=list,
        description=(
            "What the stop serves: its own kind, then each mark that folded into it within "
            "15 riding minutes -- a meal that is also the resupply, a rider's stop that is "
            "also the break (D-85). More than one is a merge. Empty on a plan "
            "saved before 0.14.0."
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


class OvernightArea(StrictModel):
    """A suggested overnight *area*.

    This never asserts that suitable accommodation exists or is available, which
    is why there is no field for a specific property, price, or booking.
    """

    area: str
    rationale: str | None = None
    at_km: NonNegativeFloat | None = None
    source_ids: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)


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


class DayPlan(StrictModel):
    """One riding day of the plan."""

    day: PositiveInt
    date: dt.date | None = None
    start_time: dt.time | None = Field(
        default=None,
        description="Required for a valid plan; None marks it as still unresolved.",
    )
    start_km: NonNegativeFloat
    end_km: NonNegativeFloat
    distance_km: NonNegativeFloat
    ascent_m: NonNegativeFloat | None = None
    stops: list[PlannedStop] = Field(default_factory=list)
    overnight: OvernightArea | None = None
    backups: list[StretchBackups] | None = Field(
        default=None,
        description=(
            "Per stretch between the day's stops, the food and supplies discovered in it, "
            "by detour and capped (D-88, A-20). None where nothing computed them "
            "-- a day placed without a discovery pass, or a plan saved before 0.14.0 -- which "
            "is not a day without backups."
        ),
    )
    boundary_reason: BoundedText | None = Field(
        default=None,
        description=(
            "Why this day ends where it does, in the agent's words, where it is more than a "
            "kilometre from the preferred distance either way: the climbing that pays for a "
            "short day, the overnight area a long one had to reach, the rider's own boundary, "
            "the route's end (procedure \u00a74, R-07). validate-plan warns where such a day "
            "has none."
        ),
    )
    schedule: dict[str, object] | None = Field(
        default=None, description="Output of evaluate_day, including its assumptions."
    )
    assumptions: BoundedTextList = Field(default_factory=list)
    uncertainties: BoundedTextList = Field(default_factory=list)
    provisional: bool = Field(
        default=False,
        description=(
            "True when this day rests on something still unresolved, so its figures are "
            "not to be acted on as planned. It is a state, not a caveat: `uncertainties` "
            "says what to note about a day, this says the day is not finished. A "
            "provisional day must say in `uncertainties` which unresolved item makes it "
            "so (procedure §6)."
        ),
    )


class UnresolvedStop(StrictModel):
    """A rider-named line the plan does not answer with a stop, and why.

    The closest existing type is a plan's ``open_questions``, and it cannot
    hold the invariant this exists for: **which candidate is unanswered, by
    its id**, so a check can account for every line §3.1 resolved without
    searching prose for the rider's words.
    """

    candidate_id: OneLine
    reason: OneLine = Field(
        description="Why no stop answers it -- what was found, and what the rider is asked."
    )


class Plan(StrictModel):
    """A versioned trip plan.

    Material changes create a new version rather than mutating an existing one.
    """

    version: PositiveInt = 1
    created_at: dt.datetime | None = None
    title: str
    request: TripRequest
    route_summary_path: str | None = Field(
        default=None, description="Path to the saved route summary this plan was built on."
    )
    days: list[DayPlan] = Field(default_factory=list)
    # Written by save-plan from the stage proposal its days were built from,
    # once per trip (D-94), so it is left out of the schema the agent writes a
    # plan against.
    pacing: SkipJsonSchema[dict[str, Any] | None] = Field(
        default=None,
        description=(
            "The trip's pacing the days were built at, as the stage proposal records it: one "
            "per trip, never per day. None for a plan that lists its own days."
        ),
    )
    sources: list[Source] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(
        default_factory=list,
        description=(
            "What is still unanswered, each as the question it is. A preference or a "
            "decision belongs here only as a question actually put to the rider, with the "
            "consequence of either answer; it is not a substitute for asking (procedure "
            "\u00a76). A fact nobody has settled is a verification_task instead, naming what "
            "would settle it."
        ),
    )
    verification_tasks: list[str] = Field(default_factory=list)
    unresolved_stops: list[UnresolvedStop] = Field(
        default_factory=list,
        description=(
            "Every stop candidate the plan does not answer with a stop, by its id. Together "
            "with the stops' candidate_id it accounts for every line §3.1 resolved; a line "
            "in neither has been dropped (D-56)."
        ),
    )

    def source_ids(self) -> set[str]:
        """Identifiers of every recorded source."""
        return {source.id for source in self.sources}

    def researched_stops(self) -> list[tuple[DayPlan, PlannedStop, StopVerdict]]:
        """Each stop that makes a claim about a place, with D-29's verdict on it.

        ``validate-plan`` and the report both read this, so the report marks a
        lead exactly where ``claims_verified_or_leads`` finds one (D-29). A
        stop a rule placed (``derived``) and a line §3.1 resolved to a
        position make no claim about a place, and are left out.
        """
        sources = {source.id: source for source in self.sources}
        stops: list[tuple[DayPlan, PlannedStop, StopVerdict]] = []
        for day in self.days:
            for stop in day.stops:
                if stop.derived or stop.resolution == "position":
                    continue
                cited = [sources[i] for i in stop.source_ids if i in sources]
                verdicts = [source.verifies(day.date) for source in cited]
                verdict: StopVerdict
                if not cited:
                    verdict = "unsourced"
                elif True in verdicts:
                    verdict = "verified"
                elif None in verdicts:
                    verdict = "untestable"
                else:
                    verdict = "lead"
                stops.append((day, stop, verdict))
        return stops


class ClaimFinding(StrictModel):
    """What is known of one claim about one place, and what it rests on.

    The one shape for a worker's answer and for the merge of several: a status
    from ``ClaimStatus``, the sources behind it, and the value it settled. A
    boolean could not say "identity: confirmed, hours: unknown", the state
    nearly everything is in after a shallow pass (D-76).

    Anything but ``not_found`` asserts something about the place and cites
    what it rests on (D-17); ``confirmed`` and ``lead`` say what they found.
    The value's shape is the claim's -- ``visit_minutes`` a number,
    ``visit_forms`` a list, every other claim one line -- and is checked on
    the mapping that holds this record, where the claim is known.
    """

    status: Literal["lead", "confirmed", "contradicted", "not_found", "not_applicable"]
    source_ids: list[str] = Field(default_factory=list)
    value: NonNegativeFloat | OneLineList | OneLine | None = Field(
        default=None,
        description=(
            "What the claim settled: minutes for visit_minutes, a list of forms for "
            "visit_forms, one line for the others. Required with lead and confirmed."
        ),
    )

    @model_validator(mode="after")
    def _check_grounds(self) -> ClaimFinding:
        if self.status != "not_found" and not self.source_ids:
            raise ValueError(
                f"a claim that is {self.status} cites the source it rests on; with nothing "
                "to cite, the claim is not_found"
            )
        if self.status in ("lead", "confirmed") and self.value is None:
            raise ValueError(f"a claim that is {self.status} says what was found in value")
        return self


def _check_claim_values(claims: dict[str, ClaimFinding]) -> dict[str, ClaimFinding]:
    """Each claim's value has the claim's shape, so a reader need not guess it."""
    for claim, finding in claims.items():
        value = finding.value
        if value is None:
            continue
        if claim == "visit_minutes":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("visit_minutes' value is a number of minutes")
        elif claim == "visit_forms":
            if not isinstance(value, list):
                raise ValueError("visit_forms' value is a list of the forms of visit")
        elif not isinstance(value, str):
            raise ValueError(f"{claim}'s value is one line of text")
    return claims


def _cited(source_ids: list[str], claims: dict[str, ClaimFinding]) -> list[str]:
    """``source_ids`` and every claim's, in order, without repeating an id."""
    seen = list(source_ids)
    for finding in claims.values():
        seen.extend(i for i in finding.source_ids if i not in seen)
    return seen


CLAIMS_DESCRIPTION = (
    "The status of each claim answered about this place, keyed by the claim. A claim left "
    "out was not answered; unasked is never written."
)


class Candidate(StrictModel):
    """One option returned by a research worker, before the coordinator selects.

    The OSM reference is what a finding joins back to discovery on. Without it
    a worker's finding met the places artifact by name string, which is how an
    ASCII-folded name became a fault in a recorded run and how two workers
    could research one place twice without anything noticing.

    It is nullable because a worker returning something discovery did not
    position is a deliberate path: that candidate comes back with ``at_km``
    null and its position unestablished. What is not allowed is a reference
    nothing in the run holds, or a position without one -- ``save-worker-result``
    refuses both.

    What the worker settled is in ``claims``, one status per claim. A visit's
    cost is the ``visit_minutes`` claim: a figure is ``confirmed`` or a
    ``lead`` with the source that stated it, and one looked for and not found
    is ``not_found`` -- not a visit that takes no time.
    """

    name: str
    kind: StopKind = "other"
    osm_type: OsmType | None = Field(
        default=None,
        description=(
            "The OSM type of the discovered place this candidate is, with osm_id. Null for "
            "a candidate discovery did not position; then at_km is null too."
        ),
    )
    osm_id: int | None = None
    at_km: NonNegativeFloat | None = None
    source_ids: list[str] = Field(default_factory=list)
    claims: dict[Claim, ClaimFinding] = Field(default_factory=dict, description=CLAIMS_DESCRIPTION)
    notes: str | None = None
    uncertainty: str | None = None

    @field_validator("claims")
    @classmethod
    def _check_claims(cls, value: dict[str, ClaimFinding]) -> dict[str, ClaimFinding]:
        return _check_claim_values(value)

    @model_validator(mode="after")
    def _check_reference(self) -> Candidate:
        """Half a reference is not a reference.

        An ``osm_type`` without an ``osm_id`` resolves to nothing and would
        reach the merge as an unidentified candidate, where the half that was
        given would be silently dropped.
        """
        if (self.osm_type is None) != (self.osm_id is None):
            raise ValueError("osm_type and osm_id are given together or not at all")
        return self

    def cited(self) -> list[str]:
        """Every source id this candidate cites, its own and its claims'."""
        return _cited(self.source_ids, self.claims)

    def ref(self) -> str:
        """How a ``Source`` or a failed search names this candidate (``candidate_refs``)."""
        return f"{self.osm_type}/{self.osm_id}" if self.osm_type is not None else self.name


class CandidateFinding(StrictModel):
    """What one worker returned about one place, against the claims it was asked for.

    ``asked`` comes from the research plan's topic rather than from the result:
    a worker says what it found, and what it was asked to settle is what the
    planner distributed (D-36). Where no research plan names the worker,
    ``asked`` is empty rather than guessed, and the merge says so. ``claims``
    is the worker's answer, per claim.
    """

    worker: str
    task: str
    topic: str | None = None
    research_plan_version: PositiveInt | None = Field(
        default=None,
        description="The research plan the result answered; the merge shows the newest first.",
    )
    asked: list[Claim] = Field(
        default_factory=list, description="The claims the topic was given, from the plan."
    )
    claims: dict[Claim, ClaimFinding] = Field(default_factory=dict, description=CLAIMS_DESCRIPTION)
    name_as_returned: str = Field(
        description=(
            "The worker's own spelling, kept for the record and never used to name a stop: "
            "a merged candidate is named from discovery."
        )
    )
    kind: StopKind = "other"
    source_ids: list[str] = Field(default_factory=list)
    notes: str | None = None
    uncertainty: str | None = None

    @field_validator("claims")
    @classmethod
    def _check_claims(cls, value: dict[str, ClaimFinding]) -> dict[str, ClaimFinding]:
        return _check_claim_values(value)

    def cited(self) -> list[str]:
        """Every source id this finding cites, its own and its claims'."""
        return _cited(self.source_ids, self.claims)


class MergedCandidate(StrictModel):
    """One place, with every worker's findings about it joined on its OSM reference.

    The name, the categories and the position come from the run's own
    ``places/places.json`` and not from either worker, so a worker's spelling
    cannot reach the plan at all. A candidate no worker could identify keeps
    the worker's own name, because nothing else holds one, and says so in
    ``name_from``.

    ``claims`` is the merge of the findings' claims, which never picks between
    them: findings that disagree make the claim ``contradicted`` and both stay
    in ``findings``, newest plan first (``research.merge_claims``).
    """

    osm_type: OsmType | None = None
    osm_id: int | None = None
    name: str
    name_from: Literal["discovery", "worker"] = "discovery"
    categories: list[str] = Field(default_factory=list)
    at_km: NonNegativeFloat | None = None
    offset_m: NonNegativeFloat | None = None
    source_ids: list[str] = Field(
        default_factory=list, description="Every source cited by any finding about this place."
    )
    claims: dict[Claim, ClaimFinding] = Field(
        default_factory=dict,
        description=(
            "Each claim any finding answered, merged. A claim left out is unasked. Where "
            "findings disagree it is contradicted, with no value: each finding keeps its own."
        ),
    )
    findings: list[CandidateFinding] = Field(default_factory=list)

    def status(self, claim: Claim) -> ClaimStatus:
        """This place's status on ``claim``: ``unasked`` where no finding answered it."""
        found = self.claims.get(claim)
        return "unasked" if found is None else found.status


class MergedCandidates(StrictModel):
    """The run's research joined into one candidate list the coordinator selects from."""

    version: PositiveInt = 1
    run_id: str | None = None
    created_at: dt.datetime | None = None
    research_plan: str | None = Field(
        default=None, description="The research plan the claims were attributed from."
    )
    results: list[str] = Field(
        default_factory=list, description="The worker results merged, in the order read."
    )
    candidates: list[MergedCandidate] = Field(default_factory=list)


class ResearchCandidate(StrictModel):
    """One place a topic is to research, identified as discovery identified it.

    The caller gives the OSM reference and its own note. ``name``,
    ``categories``, ``at_km`` and ``offset_m`` are filled in by
    ``save-research-plan`` from the run's own ``places/places.json``, so a
    candidate list is *read* from discovery rather than retyped beside it --
    which is how an ASCII-folded name became a fault in a recorded run. A
    value a caller supplies in one of those fields is replaced.
    """

    osm_type: OsmType
    osm_id: int
    name: str | None = Field(
        default=None, description="Assigned from places.json; not for the caller to state."
    )
    categories: list[str] = Field(
        default_factory=list,
        description=(
            "Every category discovery matched this object in, assigned from places.json. "
            "One object can legitimately match two, which is why this is a list."
        ),
    )
    at_km: NonNegativeFloat | None = Field(
        default=None, description="Assigned from places.json; not for the caller to state."
    )
    offset_m: NonNegativeFloat | None = Field(
        default=None, description="Assigned from places.json; not for the caller to state."
    )
    note: BoundedText | None = Field(
        default=None, description="Why the planner put this candidate in this topic."
    )
    selected_by: Literal["planner", "rider"] = Field(
        default="planner",
        description=(
            "Who put this candidate on the list. `planner` is the default because that "
            "is how every candidate arrives today; `rider` is one the rider asked for. "
            "A deselection is the candidate's absence from the plan, which is why this "
            "records the choice rather than a flag per outcome -- and without it a "
            "checkpoint that asks the rider what not to spend on could never be checked, "
            "whichever slice builds it."
        ),
    )

    rank: PositiveInt | None = Field(
        default=None,
        description=(
            "Assigned from the run's ranking (rank-candidates): the candidate's position in "
            "its topic's order. Null for one the ranking cut or never held, which is a "
            "departure the note explains."
        ),
    )
    cluster: OneLine | None = Field(
        default=None,
        description=(
            "Assigned from the ranking: the cluster this candidate stands for or belongs to, "
            "so a town centre is researched as one candidate."
        ),
    )

    @field_validator("note")
    @classmethod
    def _check_note(cls, value: str | None, info: ValidationInfo) -> str | None:
        return None if value is None else _one_line(value, str(info.field_name))

    def ref(self) -> str:
        """How a worker's records name this candidate (``Source.candidate_refs``)."""
        return f"{self.osm_type}/{self.osm_id}"


class ResearchTopic(StrictModel):
    """One purpose, owned by one worker, with its own depth and its own quota.

    The purposes do not share a pot: a cheap question eats a dear one, which is
    why a topic states the retrievals it may spend rather than drawing on the
    run's cap directly. A topic settles at least one claim -- a quota buying
    nothing is a topic with no purpose.
    """

    name: OneLine
    worker: OneLine = Field(
        description=(
            "The worker definition that owns this topic. Distinct across topics: "
            "save-worker-result derives a result's path from the worker's own name, so two "
            "topics sharing one would make the two results unattributable."
        )
    )
    depth: ResearchDepth
    retrieval_quota: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Retrievals this topic may spend, counted against the run's cap. Leave it out: "
            "save-research-plan fills it from the run's research budget, keyed on the worker, "
            "and reports which figure came from where. A worker the budget says nothing about "
            "gets no quota and the plan is refused -- unknown is not zero."
        ),
    )
    claims: list[Claim] = Field(
        min_length=1,
        description=(
            "The claims this topic is to settle, from the fixed vocabulary: identity, "
            "access, visit_forms, hours, visit_minutes, water_available. The claim is part "
            "of what makes two topics disjoint: two topics may research one place for "
            "different claims, and may not both buy the same claim about it. What a planner "
            "wants beyond them is the candidate's note."
        ),
    )
    candidates: list[ResearchCandidate] = Field(default_factory=list)
    candidate_cap: int | None = Field(
        default=None,
        ge=1,
        description=(
            "The most retrievals any one candidate may take, after every candidate has had "
            "one (D-77). Leave it out: save-research-plan fills it from the quota and the "
            "candidates. A figure stated here overrides that and needs candidate_cap_reason."
        ),
    )
    candidate_cap_reason: OneLine | None = Field(
        default=None,
        description="Why candidate_cap is this figure; filled with it, required with an override.",
    )

    @field_validator("name", "worker")
    @classmethod
    def _check_line(cls, value: str, info: ValidationInfo) -> str:
        return _one_line(value, str(info.field_name))

    @field_validator("claims")
    @classmethod
    def _check_claims(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("a topic names each claim once")
        return value


class ResearchPlan(StrictModel):
    """How one run's research is distributed before any of it is spent.

    The planner distributes and the worker researches -- the boundary
    ``rank-candidates`` draws between ranking and selecting. It exists as an
    artifact rather than as prose in a brief so that what a worker was asked,
    what it was allowed to spend, and what was left out are in the run, and so
    that the cap of A-17 is enforceable at all: two workers in flight cannot
    read a shared counter, so the cap is pre-allocated between the topics here.

    ``run_id``, ``version`` and ``created_at`` are assigned by
    ``save-research-plan``, for the reason a plan's version is (D-13).
    """

    version: PositiveInt = 1
    run_id: str | None = None
    created_at: dt.datetime | None = None
    day: PositiveInt
    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    retrieval_cap: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Retrievals this run's research may spend across all workers. Leave it out: "
            "save-research-plan fills it from the run's research budget. A figure stated "
            "here overrides the budget and is reported as an override, so raising the cap "
            "stays visible in the artifact."
        ),
    )
    cap_reason: OneLine | None = Field(
        default=None,
        description=(
            "Why the cap is this figure, so a reader need not go looking for A-17. Filled "
            "from the budget alongside the cap."
        ),
    )
    topics: list[ResearchTopic] = Field(min_length=1)
    notes: BoundedText | None = Field(
        default=None, description="What this distribution deliberately leaves out."
    )
    # Assigned by save-research-plan, so left out of the schema the agent
    # writes the plan against.
    ranking: SkipJsonSchema[str | None] = Field(
        default=None,
        description=(
            "The ranking the candidates were selected from, assigned by save-research-plan "
            "from the run's newest; not for the caller to state."
        ),
    )
    ranking_version: SkipJsonSchema[PositiveInt | None] = Field(
        default=None, description="That ranking's version, assigned with it."
    )

    @field_validator("cap_reason")
    @classmethod
    def _check_reason(cls, value: str | None, info: ValidationInfo) -> str | None:
        return None if value is None else _one_line(value, str(info.field_name))

    @field_validator("notes")
    @classmethod
    def _check_notes(cls, value: str | None, info: ValidationInfo) -> str | None:
        return None if value is None else _bounded_text(value, str(info.field_name))

    def budgeted(self) -> bool:
        """Whether every figure the cap arithmetic needs is filled in."""
        return self.retrieval_cap is not None and all(
            topic.retrieval_quota is not None for topic in self.topics
        )

    def allocated(self) -> int:
        """Retrievals the topics have between them.

        Readable only once the budget has been applied: an unfilled quota is
        unknown, and summing it as zero would report an allocation no topic
        was given.
        """
        if not self.budgeted():
            raise ValueError(
                "a research plan's quotas are unfilled; apply a research budget before "
                "reading its allocation"
            )
        return sum(topic.retrieval_quota or 0 for topic in self.topics)


class FailedResearch(StrictModel):
    """A search that failed or returned nothing usable, and whom it was for.

    A sentence stays a sentence, since some entries are not retrievals at all
    (a missing contract, a command a worker may not run); ``candidate_refs``
    is what lets a fruitless retrieval count towards the candidate it was spent
    on, as a ``Source``'s does.
    """

    what: BoundedText
    candidate_refs: list[str] = Field(
        default_factory=list,
        description=(
            "The candidates this search was for, as a Source names them. Empty where the "
            "entry was no retrieval for a candidate."
        ),
    )


class NotResearched(StrictModel):
    """A candidate the worker spent nothing on, and why (D-77).

    The reason is one of two, so a reader can count them: the quota ran out
    before the candidate was reached, or nothing about it was searchable.
    ``budget_note`` said this in prose nothing could trace to a candidate.
    """

    candidate_ref: str
    reason: Literal["quota_spent", "nothing_searchable"]


class WorkerResult(StrictModel):
    """The structured result of one bounded research task.

    Unsuccessful and incomplete research is reported explicitly, so that a
    worker finding nothing is distinguishable from nothing existing.
    """

    worker: str
    task: str
    candidates: list[Candidate] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    failed_research: list[FailedResearch] = Field(
        default_factory=list,
        description="Searches that failed or returned nothing usable, each with its candidates.",
    )
    not_researched: list[NotResearched] = Field(
        default_factory=list,
        description=(
            "Each candidate of the brief this result spent nothing on, with the reason: "
            "quota_spent or nothing_searchable."
        ),
    )
    retrievals_spent: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Retrievals this result cost, against the quota its topic stated (D-36). Not "
            "derived from the sources: a retrieval that produced nothing usable lands in "
            "failed_research and not as a Source, so counting the Sources alone "
            "would undercount the spend. Null means the worker did not report it, which is "
            "unknown and not zero."
        ),
    )
    # Filled by save-worker-result, never by the worker, so it is left out of
    # the schema the worker writes against (workers/contract/). Run 2 of slice
    # 7e measured it against a dispatcher's clock for every worker, within 3 s,
    # so it is the one duration a result carries (owner, 2026-11-14).
    elapsed_since_plan_s: SkipJsonSchema[NonNegativeFloat | None] = Field(
        default=None,
        description=(
            "Seconds between the worker's brief being written -- or, with no brief, the "
            "run's research plan -- and this result being saved, computed by "
            "`save-worker-result`. An upper bound on the worker's own time: with workers in "
            "flight at once it covers the others too. Null where the run holds no research "
            "plan, which is unknown and not zero."
        ),
    )
    # Stamped by save-worker-result, never by the worker: which research plan
    # the result answers. merge-research reads it to refuse a merge the newest
    # plan's topics are not all answered in (D-71).
    research_plan_version: SkipJsonSchema[PositiveInt | None] = Field(
        default=None,
        description=(
            "The version of the research plan this result was saved against, stamped by "
            "`save-worker-result` from the run's newest plan, or by `save-research-plan` for "
            "a topic it recorded as not delegated. Null where the run held no research plan."
        ),
    )
    # Written false only by save-research-plan, for a topic it gave no
    # candidates, and refused from a worker: a result no worker produced has to
    # say so, or "nothing was looked for" reads as "nothing was found" (D-70).
    delegated: SkipJsonSchema[bool] = Field(
        default=True,
        description=(
            "False where no worker ran: the research plan gave the topic no candidates and "
            "save-research-plan recorded the outcome itself, with the figures it rests on in "
            "budget_note, so no worker was spent on a brief with nothing to research."
        ),
    )
    brief: str | None = Field(
        default=None,
        description=(
            "The path of the brief this result answers, as the delegation named it. "
            "save-worker-result stamps the run's own and refuses a result naming another."
        ),
    )
    budget_note: str | None = None


class RankedPlace(StrictModel):
    """One discovery candidate as a topic's ranking holds it: ranked, cut or absorbed.

    The closest existing type is ``places.Place``, and it cannot hold what this
    exists for: where the place stands in one topic's funnel -- its rank, the
    stage-1 reason it was cut, the cluster it belongs to. One object matched in
    two of the topic's categories is one entry with both, as a research
    candidate is.
    """

    ref: str
    osm_type: OsmType
    osm_id: int
    name: str | None = None
    categories: list[str]
    at_km: NonNegativeFloat
    offset_m: NonNegativeFloat
    lat: float
    lon: float
    tags: dict[str, str] = Field(default_factory=dict)
    source_ids: list[str] = Field(
        default_factory=list, description="The discovery sources its categories cite (D-41)."
    )
    rank: PositiveInt | None = Field(
        default=None,
        description=(
            "Its position in the topic's order. Null for a place the cut removed and for a "
            "cluster member its representative stands for."
        ),
    )
    span: int | None = Field(
        default=None, description="The equal span of the day it was spread into, from 0."
    )
    cut: Literal["unnamed", "out_of_reach", "minor_kind"] | None = Field(
        default=None,
        description=(
            "Why the cut kept it out of research. A cut place stays a discovery candidate, "
            "eligible for placement and for the pass-by list. out_of_reach is a ranking "
            "recorded before 0.14.0, under D-31's offset cut, which is gone (D-86)."
        ),
    )
    cluster: str | None = Field(default=None, description="The cluster it is a member of, by id.")
    trigger: Literal["meal", "sole_backup", "spread"] | None = Field(
        default=None,
        description=(
            "Services only: why it ranks where it does (D-88). meal -- the selected day's "
            "meal place, or the best food in its window; sole_backup -- the one option of a "
            "stretch between the day's stops; spread -- the rest, round-robin over the spans. "
            "Null for places to see, unranked entries, and a ranking recorded before 0.14.0 "
            "under D-82's need and dependency."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _before_0_14(cls, data: Any) -> Any:
        # D-82's triggers, superseded by D-88: what they said is not what these say.
        if isinstance(data, dict) and data.get("trigger") in {"need", "dependency"}:
            return {**data, "trigger": None}
        return data


class RankedCluster(StrictModel):
    """A run of dense kilometres, ranked as one candidate (D-78).

    The closest existing type is ``StopSpan``, an area a stop covers; it holds
    a placed stop's density and cannot hold what a ranking needs of a cluster:
    the members it absorbed and the one that stands for it in a brief.
    """

    id: str
    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    count: int = Field(ge=0, description="The topic's discovered places in reach inside the span.")
    bins: list[int] = Field(description="The in-reach count per 1 km bin of the span (D-23).")
    threshold: float = Field(
        description=(
            "The count a bin had to reach: cluster_factor times the day's median in-reach "
            "count per occupied kilometre."
        )
    )
    members: list[str] = Field(
        default_factory=list, description="The refs the cut kept, researched as one."
    )
    representative: str | None = Field(
        default=None,
        description=(
            "The member that carries the cluster's rank and reaches a brief, its question "
            "being what the centre offers. Null where the cut kept no member."
        ),
    )


class ClusterBin(StrictModel):
    """One kilometre's counts as the cluster rule read them, for fitting its factor."""

    km: NonNegativeFloat
    all: int = Field(ge=0, description="Every discovered place of the topic, any offset.")
    in_reach: int = Field(ge=0, description="What the density counts: within the reach.")
    kept: int = Field(ge=0, description="What the cut kept, which a cluster's members are.")
    dense: bool
    too_few_members: bool = Field(
        default=False,
        description="Dense, but its run kept fewer members than a cluster needs.",
    )


class TopicRanking(StrictModel):
    """One topic's funnel over one day: what the cut removed, and the order."""

    worker: str
    funnel: Literal["places_to_see", "services"]
    categories: list[str]
    quota: int | None = Field(
        default=None, description="The budget's quota for the worker, which sets the spans."
    )
    spans: PositiveInt
    places: list[RankedPlace] = Field(default_factory=list)
    clusters: list[RankedCluster] = Field(default_factory=list)
    cluster_threshold: float | None = Field(
        default=None, description="The in-reach count a bin had to reach; null with no clusters."
    )
    cluster_bins: list[ClusterBin] = Field(
        default_factory=list,
        description="The dense bins and the near-misses (half the threshold or more).",
    )
    cut_counts: dict[str, int] = Field(default_factory=dict)
    minor_kinds_cut: dict[str, int] = Field(
        default_factory=dict, description="Per tag of a minor kind, how many were cut."
    )
    outside_span: int = Field(
        default=0, ge=0, description="The topic's discovered places outside the day's span."
    )
    thin_stretches: list[StretchBackups] = Field(
        default_factory=list,
        description=(
            "Services only: the selected day's stretches between stops whose backups hold one "
            "option or none (D-88). One is that option's sole_backup; none is a finding with "
            "nothing to research."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _before_0_14(cls, data: Any) -> Any:
        # Recorded before 0.14.0: D-31's offset cut (D-86) and D-82's stretches and
        # long gaps (D-88), all gone.
        if isinstance(data, dict):
            gone = {"near_reach", "stretch_km", "dependencies"}
            return {k: v for k, v in data.items() if k not in gone}
        return data

    def ranked(self) -> list[RankedPlace]:
        """The ranked entries, in rank order."""
        return sorted((p for p in self.places if p.rank is not None), key=lambda p: p.rank or 0)

    def place(self, ref: str) -> RankedPlace | None:
        """The entry for ``ref``, ranked or not."""
        return next((p for p in self.places if p.ref == ref), None)


class CandidateRanking(StrictModel):
    """What rank-candidates wrote: each topic's funnel over one day, and the pass-by list.

    Code ranks and the planner selects: a research plan names the ranking it
    selected from, and a candidate it carries out of order or from outside
    states why in its note (D-78). ``version``, ``run_id`` and
    ``created_at`` are the tool's.
    """

    @model_validator(mode="before")
    @classmethod
    def _before_0_14(cls, data: Any) -> Any:
        # Recorded before 0.14.0: D-31's offset cut (D-86) and D-82's rhythm and
        # long gap (D-88), all gone.
        if isinstance(data, dict):
            gone = {
                "reach_offset_m",
                "near_reach_offset_m",
                "resupply_every",
                "resupply_every_km",
                "resupply_speed_kmh",
                "long_gap_km",
            }
            return {k: v for k, v in data.items() if k not in gone}
        return data

    version: PositiveInt = 1
    run_id: str | None = None
    created_at: dt.datetime | None = None
    day: PositiveInt
    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    places: str = Field(description="The discovery pass ranked.")
    budget: str
    priority: list[str] = Field(
        default_factory=list, description="The request's interest_categories (D-53)."
    )
    selection: OneLine | None = Field(
        default=None,
        description=(
            "The stage selection whose day the services were triggered from (D-88): its "
            "stops cut the stretches, and its meal is researched. None on a ranking recorded "
            "before 0.14.0."
        ),
    )
    variant_id: OneLine | None = Field(
        default=None, description="The selected variant the day is read from."
    )
    cluster_factor: float
    topics: list[TopicRanking]
    pass_by: list[str] = Field(
        default_factory=list,
        description=(
            "Refs of places the cut kept out of research that a day may still offer as a "
            "pass-by, unresearched (D-27): a handful, spread along the day."
        ),
    )
    pass_by_omitted: int = Field(default=0, ge=0)

    def topic(self, worker: str) -> TopicRanking | None:
        """The ranking of ``worker``'s topic, or None where it has none."""
        return next((t for t in self.topics if t.worker == worker), None)


class PrefetchedReference(StrictModel):
    """One fetch of a candidate's own tagged reference (D-80).

    The closest existing type is ``Source``, which a fetch also writes; it
    cannot hold what the fetch returned for a reader to act on -- the first
    line and the extract -- or which candidate and tag it was fetched for, and
    a fetch that failed has no source at all.
    """

    candidate_ref: str
    kind: Literal["wikipedia", "website"]
    url: str
    ok: bool
    source_id: str | None = None
    raw: str | None = Field(default=None, description="The saved response, inside the run.")
    text: str | None = Field(
        default=None,
        description=(
            "A website's readable text and links, saved inside the run beside the raw "
            "response: markup stripped, nothing extracted (D-80)."
        ),
    )
    title: str | None = None
    first_line: str | None = None
    extract: str | None = None
    error: str | None = None
    elapsed_s: NonNegativeFloat | None = None


class Prefetch(StrictModel):
    """One prefetch-references call: what was fetched, what failed, what it took.

    Code, as discovery's queries are, so it is bounded and monitored rather
    than counted against A-17's cap (D-80).
    """

    version: PositiveInt = 1
    run_id: str | None = None
    created_at: dt.datetime | None = None
    ranking: str
    ranking_version: PositiveInt | None = None
    limit: PositiveInt
    fetched: list[PrefetchedReference] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    made: int = Field(ge=0, description="Fetches made; a URL two candidates share is one.")
    failed: int = Field(ge=0)
    elapsed_s: NonNegativeFloat
    skipped: list[str] = Field(
        default_factory=list,
        description="Ranked candidates past the limit, or carrying no reference, by ref.",
    )


class BriefCluster(StrictModel):
    """The span and members of a cluster a brief's candidate stands for."""

    id: str
    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    members: list[str] = Field(description="Member names, as discovery names them.")


class BriefPrefetched(StrictModel):
    """A prefetched reference the brief hands over, as a source the run already holds."""

    source_id: str
    kind: Literal["wikipedia", "website"]
    url: str
    extract: str | None = None
    text: str | None = Field(
        default=None,
        description=(
            "The page's readable text and links, saved by the prefetch inside the run. "
            "Read it instead of fetching the url: it is the same page, already paid for, "
            "and what it says is yours to settle and cite by source_id."
        ),
    )


class BriefCandidate(StrictModel):
    """One candidate as a worker is given it: what to settle about which place.

    The closest existing type is ``ResearchCandidate``, the planner's entry;
    it cannot hold what the worker needs and the planner does not write -- the
    claims still open, the tags sorted into starting points and leads, the
    prefetched summary -- and it carries the planner's reasoning, which a
    brief leaves out.
    """

    ref: str = Field(
        description=(
            "The place's OpenStreetMap reference, <osm_type>/<osm_id>: the two fields a "
            "result's candidate carries for it."
        )
    )
    name: str
    at_km: NonNegativeFloat | None = None
    selected_by: Literal["planner", "rider"] = "planner"
    source_ids: list[str] = Field(
        default_factory=list, description="The discovery sources to cite for its tags (D-41)."
    )
    starting_points: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "References OpenStreetMap holds -- website, wikipedia, wikidata -- to open "
            "directly; D-19 is not in play."
        ),
    )
    leads: dict[str, str] = Field(
        default_factory=dict,
        description="Every other tag: a claim to confirm or contradict, never to repeat.",
    )
    question: str | None = Field(
        default=None, description="The planner's question about this place; answer it in notes."
    )
    claims: list[Claim] = Field(description="The claims to settle: only those still open.")
    prefetched: list[BriefPrefetched] = Field(default_factory=list)
    cluster: BriefCluster | None = None


class WorkerBrief(StrictModel):
    """What one worker is given, derived from the research plan and never edited.

    The plan stays the one source: a wrong brief is fixed in the plan and
    emitted again (D-79). It carries what to do
    and nothing about why -- no rider text, no planner's notes.
    """

    version: PositiveInt = 1
    run_id: str | None = None
    created_at: dt.datetime | None = None
    research_plan: str
    research_plan_version: PositiveInt
    ranking: str | None = None
    worker: str
    topic: str
    stage: Literal[5] = 5
    depth: ResearchDepth
    ride_date: dt.date | None = Field(
        default=None,
        description="The date the claims are to hold on (D-29). Null where the request has none.",
    )
    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    retrieval_quota: int = Field(ge=0)
    candidate_floor: int = Field(ge=0)
    candidate_cap: int | None = None
    example: str = Field(
        description=(
            "A valid WorkerResult to write yours from, in the run: copy its shape. Placeholder "
            "places only (D-79)."
        )
    )
    contract: str = Field(
        description=(
            "The WorkerResult schema, in the run: open it only for a field the example does "
            "not show."
        )
    )
    output_path: str = Field(description="Where to write the result: outside the run.")
    prefetch: Literal["used", "off", "not_run", "other_ranking"] = Field(
        description=(
            "Whether the prefetch's summaries are in the candidates (used), were "
            "switched off for this plan (off), the run held none (not_run), or the newest "
            "was made from another ranking and was left out (other_ranking)."
        )
    )
    prefetch_document: str | None = None
    candidates: list[BriefCandidate] = Field(
        description="Rider-selected candidates first, then the planner's in rank order."
    )
    first_round: list[str] = Field(
        default_factory=list,
        description=(
            "The candidate refs still owed their one retrieval, in the order to spend it: "
            "one retrieval each, in this order, before any candidate's second (D-77). A "
            "candidate with a prefetched page already had its one and is not listed."
        ),
    )
    settled: list[str] = Field(
        default_factory=list,
        description=(
            "The plan's candidates left out because the run's research already settled "
            "every claim the topic asks."
        ),
    )


class DayJudgement(StrictModel):
    """What a day carries that no tool can calculate: the reading of it.

    Assembly separates the figures from the judgement. Every number in a day
    comes from the documents the run already holds, and everything in this
    model is something a person or an agent decided and has to be accountable
    for -- which is why it arrives as its own structured input rather than as
    prose typed beside the figures. A misspelled field is rejected here for
    the same reason it is in ``TripRequest``: this text reaches the plan, the
    report and the checks.
    """

    date: dt.date | None = None
    assumptions: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(
        default_factory=list,
        description=(
            "What the day rests on that nobody has settled -- about the world, not about "
            "the rider. A preference the rider has not stated and a decision that is "
            "theirs are asked, not filed here: they are settled in a sentence for "
            "nothing, and recording one as an uncertainty makes the plan read as blocked "
            "on the route while it waits on a question nobody put (procedure \u00a76)."
        ),
    )
    overnight: OvernightArea | None = None
    boundary_reason: BoundedText | None = Field(
        default=None,
        description=(
            "Why this day ends where it does, in the agent's words, where it is more than a "
            "kilometre from the preferred distance either way: the climbing that pays for a "
            "short day, the overnight area a long one had to reach, the rider's own boundary, "
            "the route's end (procedure \u00a74, R-07). validate-plan warns where such a day "
            "has none."
        ),
    )
    provisional: bool = Field(
        default=False,
        description=(
            "True when the day rests on something unresolved. The unresolved item has to "
            "be named in uncertainties; validate-plan reports a provisional day that names "
            "no blocker."
        ),
    )

    @field_validator("assumptions", "uncertainties")
    @classmethod
    def _check_entries(cls, value: list[str], info: ValidationInfo) -> list[str]:
        """Bounded in count and in length, but not to one line each.

        Unlike a request's fields, these are the agent's own explanation and
        they reach a reader through the report, where an uncertainty that has
        to say what was searched, over what stretch, and what that does not
        establish does not fit in a line. So ``_bounded_text`` per entry: the
        structural bound stays, the editorial one would truncate a reason.
        """
        field = str(info.field_name)
        if len(value) > MAX_LIST_ITEMS:
            raise ValueError(f"{field} holds more than {MAX_LIST_ITEMS} entries")
        return [_bounded_text(entry, f"{field}[{index}]") for index, entry in enumerate(value)]


class ManifestDocument(StrictModel):
    """One row of the manifest: a document a tool wrote, and what produced it.

    The row is the price of naming a document by a number rather than by its
    parameters: with the figures out of the name, nothing else can answer
    *which call produced this*.
    """

    path: str = Field(description="The document, relative to the run directory.")
    kind: str = Field(description="What kind of document it is, as the writer named it.")
    discriminator: str | None = Field(
        default=None,
        description="What separates two series of one kind -- a category, a day number.",
    )
    numbering: Literal["call", "version"] = Field(
        description=(
            "`call` means another call whose answer supersedes nothing; `version` means a "
            "revision of the document before it."
        )
    )
    number: PositiveInt = Field(description="The call, or the version, this document is.")
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="The options that distinguish this call, as the command line carried them.",
    )
    derived_from: list[str] = Field(
        default_factory=list,
        description="Documents of this run that this one was built from. Never a path outside it.",
    )
    written_at: dt.datetime = Field(description="When the document was written.")
    supersedes: str | None = Field(
        default=None, description="The revision this one replaces, where it replaces one."
    )


class RunManifest(StrictModel):
    """A run's manifest, as `new-run` writes it and every tool refreshes it.

    Published because the manifest is a document a caller reads: the rows below
    are what a figure in a report is traced through, and a reader needs to know
    their shape without opening the code that writes them.

    `runs` writes this as plain data and does not import this model -- that
    module depends on nothing, deliberately. The test suite validates a real
    run's manifest against this, so the two cannot drift apart.
    """

    run_id: str
    created_at: dt.datetime
    tool_version: str
    source_commit: str | None = Field(
        default=None,
        description="The commit the run was planned from, or null where there is none to name.",
    )
    source_dirty: bool | None = Field(
        default=None,
        description="Whether that working tree had uncommitted changes. Null is unknown.",
    )
    status: Literal["in_progress", "complete", "abandoned"]
    closed_at: dt.datetime | None = Field(
        default=None, description="When the run was closed; absent while it is in progress."
    )
    inputs: dict[str, str] = Field(
        default_factory=dict, description="The inputs copied into the run, by role."
    )
    artifacts: list[str] = Field(
        default_factory=list,
        description="Every file in the run, relative to it. Derived, refreshed on each write.",
    )
    documents: list[ManifestDocument] = Field(
        default_factory=list,
        description=(
            "A row per document a tool wrote. The kinds are data here rather than a list in "
            "the code, so a new kind of document needs no change to this shape."
        ),
    )


# The models a caller actually produces or consumes, under the names the
# ``schema`` subcommand accepts. Kebab-case to match the subcommand names.
#
# What is published is what a caller writes or is handed. Publishing a model
# nothing hands over invites a caller to construct it; withholding one the
# agent has to write is the defect, and ``ResearchTopic`` and
# ``ResearchCandidate`` were both -- reachable only nested inside
# ``research-plan``, while the agent writes them by hand.
#
# --- §3.1: what the rider named (D-55) ------------------------------

StopLineField = Literal["mandatory_stops", "locked_decisions"]
# The names a match is compared with (D-55): discovery's label and the three
# alternative-name tags `survey.KEPT_TAGS` retains.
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


class StopReading(StrictModel):
    """The agent's reading of one request line §3.1 resolves.

    The closest existing type is the line itself, a ``OneLine`` in
    ``TripRequest.mandatory_stops`` or ``locked_decisions``, and it cannot hold
    the invariant this exists for: **the rider's words verbatim beside what the
    agent read them as**, so a misreading can be traced to the interpretation
    rather than disappearing into it (procedure, *Reading user input*).

    Every part of the reading is optional but the purpose. A line that names
    neither a place nor a kilometre is still read: it comes back unresolved and
    the agent decides what it is (D-55), and a reading that had to carry a
    name would make one up.
    """

    field: StopLineField = Field(description="The request field the line is in.")
    line: OneLine = Field(description="The request line, verbatim, as save-request recorded it.")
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
            "rider saying they ride past. A range ('an hour or two') is not read: ask the "
            "rider for one figure; any tolerance they add stays in the line's words."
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
    def _sourced_figure(self) -> StopReading:
        if self.minutes_source_ids and self.minutes is None:
            raise ValueError("minutes_source_ids names the sources of minutes, and none is given")
        return self

    @field_validator("line", "name", "settlement")
    @classmethod
    def _check_line(cls, value: str | None, info: ValidationInfo) -> str | None:
        return None if value is None else _one_line(value, str(info.field_name))


class StopReadings(StrictModel):
    """Every reading the agent hands ``resolve-stops`` for one request version.

    The closest existing type is a bare list of :class:`StopReading`, and it
    cannot hold the invariant this exists for: **one reading per line** -- two
    for the same line would be two answers to one question. The request
    version the readings were made from is not in here: a draft carries
    judgement, and the documents it was made from are named by flag
    (docs/development/tools.md § *How a command takes the agent's judgement*).
    """

    readings: list[StopReading] = Field(
        default_factory=list, max_length=len(STOP_LINE_FIELDS) * MAX_LIST_ITEMS
    )

    @field_validator("readings")
    @classmethod
    def _one_reading_per_line(cls, value: list[StopReading]) -> list[StopReading]:
        seen: set[tuple[str, str]] = set()
        for reading in value:
            key = (reading.field, reading.line)
            if key in seen:
                raise ValueError(
                    f"{reading.field} line {reading.line!r} is read more than once. One "
                    "reading per line; a better reading replaces the first."
                )
            seen.add(key)
        return value


class ConsideredPlace(StrictModel):
    """A place a match considered and did not take, and why.

    The closest existing type is :class:`StopAlternative`, and it cannot hold
    the invariant this exists for: **a place identified as discovery identified
    it, measured against the position the reading implied** -- an alternative
    is a planned stop's substitute, with no OSM reference and no distance.
    Field names follow ``places.Place``, for the place reference a later model split may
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

    The closest existing type is ``places.Place``, and it cannot hold the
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
            "line: a quarter hour of riding at the rider's speed (D-86). Null in a version "
            "written before 0.14.0, which measured D-31's reach budget instead."
        ),
    )
    candidates: list[StopCandidate] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _no_reach_budget(cls, data: Any) -> Any:
        # Recorded before 0.14.0, against D-31's reach budget, which is gone.
        if isinstance(data, dict) and "reach_budget_m" in data:
            return {k: v for k, v in data.items() if k != "reach_budget_m"}
        return data


StageStrategy = Literal["preferred", "balanced", "long-first", "short-first"]


class StageArea(StrictModel):
    """An overnight area along the route: a run of bins holding overnight candidates.

    The closest existing type is :class:`OvernightArea`, and it cannot hold the
    invariant this exists for: **where along the route the area lies and what it
    holds, as figures** -- an ``OvernightArea`` is the plan's suggestion, named
    for the rider, and carries no extent, no count and no isolation.
    """

    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    candidates: NonNegativeInt = Field(description="Overnight candidates found in its bins.")
    isolated: bool = Field(description="True where the area is a single bin.")
    nearest_offset_m: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "Straight-line offset of its nearest candidate from the track; what reaching it "
            "costs is the stage's to derive (D-49)."
        ),
    )


class DayCharacteristics(StrictModel):
    """One day of a stage variant, as figures the code can establish.

    The closest existing type is :class:`DayPlan`, and it cannot hold the
    invariant this exists for: **how a day compares** -- to the preferred
    distance, to the route's mean climbing, to the areas it could have ended in
    -- which is the variant's to state and not the plan's. The reason a day
    misses the preferred distance is the agent's sentence, written as the plan
    day's ``boundary_reason`` (D-57).
    """

    day: PositiveInt
    preferred_delta_km: float | None = Field(
        default=None,
        description=(
            "The day's distance less the preferred distance: negative short, positive long. "
            "None where the request states no preferred distance."
        ),
    )
    ascent_vs_mean_m: float | None = Field(
        default=None,
        description=(
            "The day's ascent less the route's mean ascent per day. None where any of the "
            "day's climbing is unmeasured."
        ),
    )
    steepest_from_km: NonNegativeFloat | None = None
    steepest_to_km: NonNegativeFloat | None = Field(
        default=None,
        description="The bin of the day with the most climbing. None where none is measured.",
    )
    overnight: StageArea | None = Field(
        default=None, description="The area the day ends in. None for the last day."
    )
    previous_area_to_km: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "For a day ending past its target, where the nearest area before the target "
            "ends -- what a shorter day would have ended in. None where there is none."
        ),
    )
    settlements: list[SettlementGroup] = Field(
        default_factory=list,
        description=(
            "The proposal's windows overlapping the day that carry a settlement label, grouped "
            "by it: one entry per name, however many categories' windows carry it. A window "
            "with no node in its span is in no group (D-83)."
        ),
    )


class StageVariant(StrictModel):
    """One complete split of the route into days, and what it costs.

    The closest existing type is :class:`Plan`, and it cannot hold the
    invariant this exists for: **a candidate split that may break a limit and
    stands beside alternatives** -- a plan is the one the rider is given, and a
    plan breaking a hard limit is refused. Its days are ``DayPlan`` so a chosen
    variant's days become the plan's without conversion (D-57).
    """

    variant_id: OneLine
    day_count: PositiveInt
    strategies: list[StageStrategy] = Field(
        min_length=1, description="Every strategy that produced this same split."
    )
    area_based: bool = Field(
        default=False,
        description=(
            "True for the variant that commits to stretches rather than places: another "
            "variant's boundaries, each rule-placed break offered as a span with its options "
            "and a rough time, for the rider or the adjust step to settle (D-58). "
            "False where a break takes a place in reach, or stays a position with its search."
        ),
    )
    days: list[DayPlan]
    day_characteristics: list[DayCharacteristics]
    meets_hard_limits: bool | None = Field(
        default=None,
        description=(
            "False where any day breaks a hard limit; None where none does but one could "
            "not be checked -- an unmeasured climb under an ascent or duration limit; "
            "True only where every day was checked and passed. Never a pass by default."
        ),
    )
    longest_day_km: NonNegativeFloat | None = None
    longest_riding_day_h: NonNegativeFloat | None = Field(
        default=None, description="None where any day's riding time is unknown."
    )
    max_preferred_delta_km: NonNegativeFloat | None = Field(
        default=None,
        description="The largest distance from the preferred distance, either way.",
    )
    preference_breaches: NonNegativeInt = 0
    detour_m: NonNegativeFloat = Field(
        default=0.0, description="Every overnight's detour, out and back (D-49), summed."
    )


class StageProposal(StrictModel):
    """The variants ``propose-stages`` produced, and everything they were computed from.

    The closest existing type is :class:`StopCandidates`, and it cannot hold
    the invariant this exists for: **the inputs and intermediate figures a set
    of variants was computed from** -- the areas, the minimum days per limit, the
    day counts tried -- so a reader can check a variant against what it rests on.
    """

    request_record: OneLine
    places: OneLine
    route_bins: OneLine
    pacing: dict[str, Any] = Field(description="The trip's pacing, as its assumptions state it.")
    minimum_days: dict[str, PositiveInt | None] = Field(
        description=(
            "Per hard limit, the fewest days an even split meets it with; None where it "
            "cannot be known (an ascent limit over unmeasured climbing)."
        )
    )
    day_counts: list[PositiveInt]
    areas: list[StageArea]
    view: list[dict[str, Any]] = Field(
        default_factory=list,
        description=(
            "The route view the variants were computed over: one row per bin at the trip's "
            "pace, with its nearest overnight offset (route_table.route_view)."
        ),
    )
    windows: list[StopSpan] = Field(
        default_factory=list,
        description=(
            "Where stopping makes sense along the route: every D-27 window, per category, at "
            "or above the route's background, each with its peak_ratio. Figures with no "
            "time -- which one a break or a visit uses is the adjust step's (D-58). A day "
            "passes those overlapping its start_km to end_km. Empty where no pass was read."
        ),
    )
    variants: list[StageVariant]


class BreakAdjustment(StrictModel):
    """One change §6 makes to a rule-placed break of the selected variant.

    The closest existing type is :class:`PlannedStop`, and it cannot hold the
    invariant this exists for: **a change that moves where a break's time is
    spent and never how much** -- so no action carries a duration for the day,
    and a visit longer than its break is a question for the rider rather than
    minutes added here (D-60, D-38). ``move`` takes the break to
    another kilometre within A-18's reach of its mark, the agent's to make with
    the reason recorded; no rule moves a break (D-31, D-65).
    """

    break_id: OneLine = Field(
        description=(
            "Which rule-placed break: its break_id, as the variant day's schedule.stops and "
            "the stage responses' days rows carry it -- day, kind and riding-time mark, as "
            "in d1-meal-2.00h. One the variant does not hold is refused, so an adjustment "
            "written for a break a later proposal absorbed or re-placed never lands on "
            "another."
        )
    )
    action: Literal["decline", "settle", "move"] = Field(
        description=(
            "decline: the break is placed again without this place. settle: the break "
            "takes this place, at its own minutes. move: the break is placed again from "
            "at_km, within the riding minutes either side of its mark that A-18 allows, at "
            "its own minutes; the breaks after it keep their marks."
        )
    )
    osm_type: OsmType | None = Field(default=None, description="decline and settle: the place.")
    osm_id: int | None = Field(default=None, description="decline and settle: the place.")
    at_km: NonNegativeFloat | None = Field(
        default=None,
        description="move only: the kilometre the break is placed again from.",
    )
    minutes: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "settle only: the time the place asks for, as research or the agent states it. "
            "Compared with the break's minutes; more than the break is reported for the "
            "rider to decide, never added."
        ),
    )
    reason: BoundedText

    @model_validator(mode="after")
    def _fields_match_the_action(self) -> BreakAdjustment:
        if self.action == "move":
            if self.at_km is None:
                raise ValueError("a move names the kilometre in at_km")
            if self.osm_type is not None or self.osm_id is not None:
                raise ValueError("a move names a kilometre, not a place")
        else:
            if self.osm_type is None or self.osm_id is None:
                raise ValueError(f"{self.action} names the place by osm_type and osm_id")
            if self.at_km is not None:
                raise ValueError(f"{self.action} names a place; at_km is for a move")
        return self


class StageAdjustment(StrictModel):
    """Every §6 change to the selected variant.

    The closest existing type is :class:`StageSelection`, and it cannot hold
    the invariant this exists for: **changes to days the selection only
    names** -- the whole set at once, applied to the variant as proposed, so a
    new draft replaces the last rather than stacking on it. The variant they
    produce is not stored: every reader applies the list again to the
    selection it was made against (D-60).
    """

    adjustments: list[BreakAdjustment] = Field(default_factory=list)


class StageSelection(StrictModel):
    """The variant the agent plans on, and why, at the end of §4.

    The closest existing type is :class:`DayJudgement`, and it cannot hold the
    invariant this exists for: **one decision over the whole trip, naming the
    proposal it chose from, beside what it rejected** -- procedure §4 keeps the
    other variants for §7, §8 and the report, so what each gives up is recorded
    with the choice rather than reconstructed later (D-59). The
    proposal it chose from is not a field: ``select-variant`` resolves the
    newest and its row's ``derived_from`` names it. A first cut, refined in use.
    """

    variant_id: OneLine = Field(description="A variant_id of the proposal it chose from.")
    reason: BoundedText = Field(description="Why this variant, in the agent's words.")
    alternatives: dict[str, BoundedText] = Field(
        default_factory=dict,
        description=(
            "Per other variant_id, what it gives up against the chosen one. Keyed by id so "
            "a reader can find the variant the sentence is about."
        ),
    )


# Deliberately unpublished, and why: ``NearestCandidate``, ``StopSearch``,
# ``StopWeight``, ``StopSpan``, ``StopPlacement``'s neighbours and
# ``MergedCandidate`` are written by a tool and only read -- a caller that
# constructed one would be inventing the arithmetic the tool exists to do. They
# are reachable nested inside the documents that carry them (``plan``,
# ``merged-candidates``), which is where a reader meets them.
MODELS: dict[str, type[StrictModel]] = {
    "candidate": Candidate,
    "candidate-finding": CandidateFinding,
    "merged-candidates": MergedCandidates,
    "daily-limits": DailyLimits,
    "day-judgement": DayJudgement,
    "day-plan": DayPlan,
    "overnight-area": OvernightArea,
    "plan": Plan,
    "planned-stop": PlannedStop,
    "manifest": RunManifest,
    "manifest-document": ManifestDocument,
    "request-amendment": RequestAmendment,
    "request-record": RequestRecord,
    "research-plan": ResearchPlan,
    # The two of the seven unpublished contracts the agent writes itself.
    "research-topic": ResearchTopic,
    "research-candidate": ResearchCandidate,
    "stop-alternative": StopAlternative,
    "stop-hours": StopHours,
    "stop-placement": StopPlacement,
    # §3.1's two contracts: the readings the agent writes, and the candidate
    # resolve-stops writes and save-stop-candidates takes back (D-55).
    "stop-reading": StopReading,
    "stop-readings": StopReadings,
    "stop-candidate": StopCandidate,
    "stop-candidates": StopCandidates,
    "stage-proposal": StageProposal,
    "stage-selection": StageSelection,
    "stage-adjustment": StageAdjustment,
    "source": Source,
    "trip-request": TripRequest,
    "worker-result": WorkerResult,
    # What a worker is given, published beside worker-result in the run's
    # contract folder (D-79).
    "worker-brief": WorkerBrief,
    "candidate-ranking": CandidateRanking,
}
