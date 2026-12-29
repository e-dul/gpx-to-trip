"""The plan: its days, overnight areas, unresolved stops, and the agent's judgement of a day."""

from __future__ import annotations

import datetime as dt  # DayPlan has a field named `date`
from typing import Any

from pydantic import (
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    PositiveInt,
    model_validator,
)
from pydantic.json_schema import SkipJsonSchema

from gpx_to_trip.models.base import (
    BoundedEntries,
    BoundedText,
    BoundedTextList,
    OneLine,
    StopVerdict,
    StrictModel,
)
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import LocalFactCited, PlannedStop, StretchBackups


class OvernightArea(StrictModel):
    """A suggested overnight *area*.

    This never asserts that suitable accommodation exists or is available, which
    is why there is no field for a specific property, price, or booking.
    """

    area: str
    rationale: str | None = None
    at_km: NonNegativeFloat | None = None
    offset_m: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "The straight-line distance from the track to the area's night: the ride "
            "out that ends the day and the ride back that starts the next, D-49's "
            "detour half on each (D-103). None where it was not recorded."
        ),
    )
    candidates: NonNegativeInt | None = Field(
        default=None,
        description=(
            "The places to stay discovery mapped in the area: mapped, none booked or "
            "verified (D-11). Code's, from the stage proposal, as at_km and offset_m are; "
            "None where no proposal counted them."
        ),
    )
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
    backups: list[StretchBackups] | None = Field(
        default=None,
        description=(
            "Per stretch between the day's stops, the food and supplies discovered in it, "
            "by detour and capped (D-88, A-20). None where nothing computed them "
            "-- a day placed without a discovery pass -- which is not a day without backups."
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
    local_facts: list[LocalFactCited] = Field(
        default_factory=list,
        description=(
            "Each local fact the day's stops' hours readings cite, once (D-101): a holiday, "
            "a trading-ban day, a chain's hours as a lead, with its page and the day it was "
            "read. Day assumptions from the store of local facts, not sources this run "
            "retrieved."
        ),
    )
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

    def cited_source_ids(self) -> set[str]:
        """Every source id the day cites, wherever it sits (D-28).

        The stops, their spans, their alternatives and the nearest candidates a
        position's search reports, the backups between them and the overnight
        area: ``save-plan`` copies each into the plan's sources and
        ``source_ids_resolve`` follows each, so a citation the plan carries is
        one its own register holds.
        """
        cited: set[str] = set()
        for stop in self.stops:
            cited.update(stop.source_ids)
            if stop.span is not None:
                cited.update(stop.span.source_ids)
            for alternative in stop.alternatives:
                cited.update(alternative.source_ids)
                if alternative.span is not None:
                    cited.update(alternative.span.source_ids)
            if stop.search is not None:
                for nearest in stop.search.nearest:
                    cited.update(nearest.source_ids)
        for stretch in self.backups or []:
            for backup in stretch.places:
                cited.update(backup.source_ids)
        if self.overnight is not None:
            cited.update(self.overnight.source_ids)
        return cited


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


class VerificationTask(StrictModel):
    """One item of the rider's checklist: what to check, and the day and stop it is about.

    The closest existing type is a plain line of text, as a plan held its
    checklist before, and it cannot hold the invariant this exists for:
    **the day and the stop an item is about, as data**, so code orders the
    checklist by day and by stop and writes the stop's arrival from the
    schedule beside the agent's words (D-16): text written at one plan
    version and carried to the next held an arrival two versions old.
    """

    day: PositiveInt | None = Field(
        default=None, description="The day it is about; none for the whole trip."
    )
    stop: OneLine | None = Field(
        default=None,
        description=(
            "The stop it is about, by its name in the day's plan; none for the day as a whole. "
            "Its arrival is written beside the text by the report: the text names no time "
            "or distance the schedule holds."
        ),
    )
    text: BoundedText = Field(description="What to check, and what would settle it.")

    @model_validator(mode="before")
    @classmethod
    def _from_text(cls, value: Any) -> Any:
        # A plan saved before the record held its checklist as lines: each one
        # is an item of no day.
        return {"text": value} if isinstance(value, str) else value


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
    verification_tasks: list[VerificationTask] = Field(
        default_factory=list,
        description=(
            "The rider's checklist: each item with the day and the stop it is about, where it "
            "is about one. The report orders it, the trip's first, then each day's in its "
            "stops' order."
        ),
    )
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
    # An entry is bounded and not held to one line: it is the agent's own
    # explanation, read in the report, where saying what was searched and what
    # that does not establish takes more than a line.
    assumptions: BoundedEntries = Field(default_factory=list)
    uncertainties: BoundedEntries = Field(
        default_factory=list,
        description=(
            "What the day rests on that nobody has settled -- about the world, not about "
            "the rider. A preference the rider has not stated and a decision that is "
            "theirs are asked, not filed here: they are settled in a sentence for "
            "nothing, and recording one as an uncertainty makes the plan read as blocked "
            "on the route while it waits on a question nobody put (procedure \u00a76)."
        ),
    )
    overnight: OvernightArea | None = Field(
        default=None,
        description=(
            "The night this day ends at, named for the rider: area, rationale and "
            "uncertainties. Its kilometre, offset and discovery sources are the "
            "proposal's and need no retyping; source_ids adds research's. Leave it "
            "out on the last day."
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
    provisional: bool = Field(
        default=False,
        description=(
            "True when the day rests on something unresolved. The unresolved item has to "
            "be named in uncertainties; validate-plan reports a provisional day that names "
            "no blocker."
        ),
    )
