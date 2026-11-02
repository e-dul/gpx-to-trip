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
            "True when a rule placed this stop rather than research finding it: a position "
            "along the track, with nothing looked up there and nothing known to exist. A "
            "derived stop has no source because none exists, and demanding one would invite "
            "an invented record. Once research matches it to a real place it carries source "
            "ids like any other stop."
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


# The models a caller actually produces or consumes, under the names the
# ``schema`` subcommand accepts. Kebab-case to match the subcommand names.
MODELS: dict[str, type[StrictModel]] = {
    "candidate": Candidate,
    "daily-limits": DailyLimits,
    "day-plan": DayPlan,
    "overnight-area": OvernightArea,
    "plan": Plan,
    "planned-stop": PlannedStop,
    "source": Source,
    "trip-request": TripRequest,
    "worker-result": WorkerResult,
}
