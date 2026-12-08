"""Research: the budget and the claim vocabulary (D-76), the plan and its topics, a worker's result and brief, and the merge."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Literal

from pydantic import (
    Field,
    NonNegativeFloat,
    PositiveInt,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic.json_schema import SkipJsonSchema

from gpx_to_trip.models.base import (
    BoundedText,
    Claim,
    ClaimStatus,
    OneLine,
    OneLineList,
    OsmType,
    ResearchDepth,
    StopKind,
    StrictModel,
    _bounded_text,
    _one_line,
)
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import LocalFactCited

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


def _settled(claims: dict[str, ClaimFinding]) -> list[str]:
    """The sources of every claim answered about the place, in order, once each (D-64).

    A ``not_found`` claim settled nothing, and an id cited only beside the
    claims settled nothing about this place: a recorded run's worker cited the
    year's trading-Sunday calendar on a restaurant whose hours it never found,
    and the official calendar then "verified" the stop for the day (D-29).
    """
    seen: list[str] = []
    for finding in claims.values():
        if finding.status != "not_found":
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
    # Filled by save-worker-result where it named the candidate from the brief
    # and discovery (D-96): the worker's own spelling, or None where it wrote
    # none. Left out of the schema the worker writes.
    name_as_returned: SkipJsonSchema[str | None] = Field(
        default=None,
        description=(
            "The name the worker wrote, where save-worker-result replaced it with "
            "discovery's; null where it wrote none or the name was kept."
        ),
    )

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

    def settled(self) -> list[str]:
        """The source ids of the claims this candidate answered about its place."""
        return _settled(self.claims)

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

    def settled(self) -> list[str]:
        """The source ids of the claims this finding answered about its place."""
        return _settled(self.claims)


class MergedCandidate(StrictModel):
    """One place, with every worker's findings about it joined on its OSM reference.

    The name, the categories and the position come from the run's own
    ``places/places.json`` and not from either worker, so a worker's spelling
    cannot reach the plan at all. A candidate no worker could identify keeps
    the worker's own name, because nothing else holds one, and says so in
    ``name_from``. Where the prefetch reached the article the place's own
    ``wikipedia`` tag names, the article's title names it: a code-fetched
    string, not a worker's, and unique where OpenStreetMap's is not («Pałac»).

    ``claims`` is the merge of the findings' claims, which never picks between
    them: findings that disagree make the claim ``contradicted`` and both stay
    in ``findings``, newest plan first (``research.merge_claims``).
    """

    osm_type: OsmType | None = None
    osm_id: int | None = None
    name: str
    name_from: Literal["discovery", "worker", "prefetch"] = Field(
        default="discovery",
        description=(
            "Where the name comes from: discovery; the worker, for a place no worker could "
            "identify; or prefetch, the title of the article the place's own wikipedia tag "
            "names, fetched by code (D-41), the OpenStreetMap name kept in osm_name."
        ),
    )
    osm_name: str | None = Field(
        default=None,
        description="Discovery's name, where the candidate is named from the prefetch.",
    )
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
        description=("Every category discovery matched this object in, assigned from the pass."),
    )
    at_km: NonNegativeFloat | None = Field(
        default=None, description="Assigned from places.json; not for the caller to state."
    )
    offset_m: NonNegativeFloat | None = Field(
        default=None, description="Assigned from places.json; not for the caller to state."
    )
    note: OneLine | None = Field(
        default=None,
        description=(
            "Why the planner put this candidate in this topic: the plan's record, never "
            "in the brief (D-79)."
        ),
    )
    claims: list[Claim] | None = Field(
        default=None,
        min_length=1,
        description=(
            "The claims this candidate is to settle, from its topic's: a look from the road "
            "carries identity alone. Left out, the topic's whole list, filled by "
            "save-research-plan."
        ),
    )
    selected_by: Literal["planner", "rider"] = Field(
        default="planner",
        description=(
            "Who put this candidate on the list: the planner, or the rider at §4.1 (D-67)."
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

    @field_validator("claims")
    @classmethod
    def _check_claims(cls, value: list[str] | None) -> list[str] | None:
        if value is not None and len(set(value)) != len(value):
            raise ValueError("a candidate names each claim once")
        return value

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
        description=("The worker definition that owns this topic, distinct across topics (D-36).")
    )
    depth: ResearchDepth
    retrieval_quota: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Retrievals this topic may spend, counted against the run's cap. Leave it out: "
            "save-research-plan fills it from the run's budget (D-36)."
        ),
    )
    claims: list[Claim] = Field(
        min_length=1,
        description=(
            "The claims this topic is to settle, from the fixed vocabulary: identity, "
            "access, visit_forms, hours, visit_minutes, water_available (D-76). Two topics "
            "may not both research the same claim about one place."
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
            "save-research-plan fills it from the run's budget; a figure stated here is "
            "reported as an override (D-36)."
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
    """A candidate, or one claim of it, the worker never reached, and why (D-77).

    The reason is one of two, so a reader can count them: the quota ran out
    before it was reached, or nothing about it was searchable.
    ``budget_note`` said this in prose nothing could trace to a candidate.
    With ``claim`` the entry is one claim of a candidate the result returned,
    filled by ``save-worker-result`` for a claim the worker left unwritten: a
    claim never reached is not one looked for and not found.
    """

    candidate_ref: str
    reason: Literal["quota_spent", "nothing_searchable"]
    claim: Claim | None = Field(
        default=None,
        description=(
            "The claim never reached, on a candidate the result returned; null where the "
            "candidate itself got nothing."
        ),
    )


class ResultRepair(StrictModel):
    """One change ``save-worker-result`` made to a worker's file before saving it (D-96).

    The raw file stays as the worker wrote it; this is the list a reader diffs
    against it, each entry named by the issue code that reported it. The
    closest type is ``Issue``, which reports the repair in the response; a
    response is not kept with the document, so the saved result holds its own
    record of what changed.
    """

    code: str
    candidate_ref: str | None = None
    field: str
    was: str | None = None
    now: str | None = None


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
            "Retrievals this result cost, counted as they happen, failed ones included: "
            "never the count of sources (D-36). Null is unknown, not zero."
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
    # Filled by save-worker-result, never by the worker: what it repaired in the
    # worker's file before saving, the raw file kept as written (D-96).
    repairs: SkipJsonSchema[list[ResultRepair]] = Field(
        default_factory=list,
        description=(
            "What save-worker-result changed in the worker's file before saving it, each "
            "entry under the code of the issue that reported it."
        ),
    )


class BriefCluster(StrictModel):
    """The span of a cluster a brief's candidate stands for.

    No members: what the centre offers is answered from the representative's
    page, and a member nothing checks is not in the brief (D-79); the members
    are the rider's at §4.1 (D-78).
    """

    id: str
    from_km: NonNegativeFloat
    to_km: NonNegativeFloat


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
    answered: Literal["identity"] | None = Field(
        default=None,
        description=(
            "The claim this page already settled, which is why it is not in the claims: "
            "identity, for an article the place's own OpenStreetMap tag names (D-80)."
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
    claims: list[Claim] = Field(
        description=(
            "The claims to settle, only those still open, in the order to settle them: "
            "identity, access, hours, water_available, visit_minutes, visit_forms."
        )
    )
    prefetched: list[BriefPrefetched] = Field(default_factory=list)
    cluster: BriefCluster | None = None
    trading_day: str | None = Field(
        default=None,
        description=(
            "Where the ride date's trading rule may close this shop, why its mapped hours may "
            "not hold that day: a ban day, an early closing, or a status the store of country "
            "facts cannot place (D-101). Settle its hours on the ride date as for any shop "
            "whose hours are unknown."
        ),
    )
    chain_facts: list[LocalFactCited] = Field(
        default_factory=list,
        description=(
            "What the store of local facts holds about the shop's chain, with its page and "
            "date (D-101): leads to verify for this shop, never findings to repeat. Cite the "
            "page you read, not this."
        ),
    )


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
    output_path: str = Field(
        description=(
            "Where to write the result: the run's inbox, read as a result only once "
            "save-worker-result has checked it."
        )
    )
    prefetch: Literal["used", "off", "not_run", "other_ranking"] = Field(
        description=(
            "Whether the plan's own prefetch -- its candidates' pages, carried or fetched "
            "for it -- is in the candidates (used), was switched off for this plan (off), or "
            "the plan named no ranking to fetch for (not_run). other_ranking: a brief "
            "before D-80's top-up, whose run's newest prefetch was made from another ranking."
        )
    )
    candidates: list[BriefCandidate] = Field(
        description="Rider-selected candidates first, then the planner's in rank order."
    )
    order: list[str] = Field(
        default_factory=list,
        description=(
            "The turns, in the order to take them: '<ref> <claim>', each candidate's first "
            "open claim, then each one's second, and so on (D-77). A turn is one retrieval; "
            "a claim an earlier page already settled is skipped. Quota left after the last "
            "turn goes back over the unsettled ones in the same order, up to the cap."
        ),
    )
    settled: list[str] = Field(
        default_factory=list,
        description=(
            "The plan's candidates left out because the run's research already settled "
            "every claim the topic asks."
        ),
    )
