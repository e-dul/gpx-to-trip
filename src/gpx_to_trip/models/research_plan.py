"""The research plan (procedure §4.1): its topics, and each topic's candidates.

The agent drafts which candidates each research topic covers and why, before
any worker is briefed; `research` holds what a worker returns and the merge.
"""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import Field, NonNegativeFloat, PositiveInt, ValidationInfo, field_validator
from pydantic.json_schema import SkipJsonSchema

from gpx_to_trip.models.base import (
    BoundedText,
    Claim,
    OneLine,
    OsmType,
    ResearchDepth,
    StrictModel,
    _bounded_text,
    _one_line,
)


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
    day's cap directly. A topic settles at least one claim -- a quota buying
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
            "Retrievals this topic may spend, counted against the day's cap. Leave it out: "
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
            "Retrievals this day's research may spend across all workers. Leave it out: "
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
