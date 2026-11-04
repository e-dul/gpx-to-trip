"""Structured models for the tool and persistence boundaries.

These cover the request, the plan, source records, and worker results. They are
intentionally small: enough to persist a plan and validate it, not a complete
domain model.

:data:`MODELS` names every model a caller writes or reads, so the ``schema``
subcommand can hand out the contract instead of a caller inferring it from an
example.
"""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeFloat,
    PositiveInt,
    ValidationInfo,
    field_validator,
)

StopKind = Literal["attraction", "food", "water", "resupply", "rest", "meal", "other"]
SourceStatus = Literal["used", "conflicting", "superseded", "inconclusive"]
SourceTier = Literal["official", "crowd_sourced", "editorial", "derived", "unknown"]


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
    max_day_duration_h: NonNegativeFloat | None = None


class TripRequest(StrictModel):
    """The user's request: route, dates, limits, and fixed decisions.

    Every free-text field here is untrusted input. It is checked at this
    boundary rather than wherever it is later used, because it reaches several
    places — agent context, a worker brief, the report — and each of them would
    otherwise have to remember (D-18). The text is bounded and rejected, never
    rewritten: §1 requires the user's constraints to be recorded as given.
    """

    title: str
    track: str = Field(description="Path to the GPX track used as the route backbone.")
    start_date: dt.date | None = None
    days: PositiveInt | None = None
    default_start_time: dt.time = Field(
        description="Start time for riding days without an explicit override."
    )
    start_time_overrides: dict[int, dt.time] = Field(
        default_factory=dict,
        description="Day number to start time, for days that differ from the default.",
    )
    limits: DailyLimits = Field(default_factory=DailyLimits)
    interests: list[str] = Field(default_factory=list)
    mandatory_stops: list[str] = Field(default_factory=list)
    locked_decisions: list[str] = Field(
        default_factory=list,
        description="Decisions the user has accepted; corrections must preserve these.",
    )
    notes: str | None = None

    @field_validator("title", "track")
    @classmethod
    def _check_line(cls, value: str, info: ValidationInfo) -> str:
        return _one_line(value, str(info.field_name))

    @field_validator("interests", "mandatory_stops", "locked_decisions")
    @classmethod
    def _check_lines(cls, value: list[str], info: ValidationInfo) -> list[str]:
        return _bounded_lines(value, str(info.field_name))

    @field_validator("notes")
    @classmethod
    def _check_text(cls, value: str | None, info: ValidationInfo) -> str | None:
        return None if value is None else _bounded_text(value, str(info.field_name))

    def start_time_for(self, day: int) -> dt.time:
        """Start time for ``day``, falling back to the default."""
        return self.start_time_overrides.get(day, self.default_start_time)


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
        default=None, description="Date or period the information applies to."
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
        description=(
            "Straight line from the place to the nearest recorded track point. Never a "
            "detour cost: nothing in this project yet costs detours."
        )
    )
    reach_cost_m: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "What reaching this place would have cost the stop, in metres of equivalent "
            "riding, against the budget the search records. This is why it was not taken, "
            "in the terms the rule actually decides on."
        ),
    )
    source_id: str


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
    reach_budget_m: float = Field(
        description=(
            "What reaching a place was allowed to cost this stop, in metres of equivalent "
            "riding. One budget against one cost, rather than a bound along the route and "
            "another off it: a candidate is admissible on the same figure that ranks it "
            "(D-31)."
        )
    )
    along_route_cost_weight: float = Field(
        description="What a metre along the route counted for in that cost."
    )
    offset_cost_weight: float = Field(
        description=(
            "What a metre off the track counted for. Higher than the along-route weight "
            "because a detour is ridden out and back, while the route is ridden either way."
        )
    )
    radius_m: dict[str, float] = Field(
        default_factory=dict,
        description="The corridor radius each category was discovered within.",
    )
    nearest: list[NearestCandidate] = Field(
        default_factory=list,
        description="The closest candidate of each category searched, in or out of reach.",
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
    per_km: float = Field(ge=0.0, description="count divided by the span, as reported.")
    per_km2: float | None = Field(
        default=None,
        description=(
            "Candidates per square kilometre of searched corridor, which is the span "
            "times twice the category's radius. None where the radius is unknown."
        ),
    )
    source_ids: list[str] = Field(
        default_factory=list,
        description="Where the count came from. An area with no provenance fails validation.",
    )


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
    span: StopSpan | None = Field(
        default=None,
        description=(
            "Set when the stop is an area rather than a point. at_km stays a point inside "
            "it, so every existing arithmetic path is unaffected."
        ),
    )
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
    schedule: dict[str, object] | None = Field(
        default=None, description="Output of evaluate_day, including its assumptions."
    )
    assumptions: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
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
    sources: list[Source] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    verification_tasks: list[str] = Field(default_factory=list)

    def source_ids(self) -> set[str]:
        """Identifiers of every recorded source."""
        return {source.id for source in self.sources}


class Candidate(StrictModel):
    """One option returned by a research worker, before the coordinator selects."""

    name: str
    kind: StopKind = "other"
    at_km: NonNegativeFloat | None = None
    source_ids: list[str] = Field(default_factory=list)
    notes: str | None = None
    uncertainty: str | None = None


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
    failed_research: list[str] = Field(
        default_factory=list,
        description="Searches that failed or returned nothing usable.",
    )
    budget_note: str | None = None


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
    uncertainties: list[str] = Field(default_factory=list)
    overnight: OvernightArea | None = None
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


# The models a caller actually produces or consumes, under the names the
# ``schema`` subcommand accepts. Kebab-case to match the subcommand names.
MODELS: dict[str, type[StrictModel]] = {
    "candidate": Candidate,
    "daily-limits": DailyLimits,
    "day-judgement": DayJudgement,
    "day-plan": DayPlan,
    "overnight-area": OvernightArea,
    "plan": Plan,
    "planned-stop": PlannedStop,
    "stop-alternative": StopAlternative,
    "source": Source,
    "trip-request": TripRequest,
    "worker-result": WorkerResult,
}
