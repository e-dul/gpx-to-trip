"""The research records: what ranking, delegating and merging research pass around.

``ResearchPlanReview``, ``Intake``, ``WorkerReview`` and ``Merge`` are what a
plan, a worker's result and the join of the results come to, each with the
``Issue``s found: an error refuses, a warning does not. ``Researched`` and
``PrefetchAnswer`` are what research and the prefetch settled about a place,
``RankingQuery`` and ``ResearchQuery`` the answers to one query (D-94).
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.places import CANDIDATE_WEIGHTS
from gpx_to_trip.constants.research import REFUSAL_REASONS
from gpx_to_trip.models.base import OsmReferenced, place_ref
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.ranking import CandidateRanking
from gpx_to_trip.models.research import MergedCandidate, MergedCandidates, WorkerResult
from gpx_to_trip.models.research_plan import ResearchPlan, ResearchTopic
from gpx_to_trip.models.sources import Source
from gpx_to_trip.types.local_facts import LocalFacts
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Issue, Refusable


@dataclass(frozen=True)
class RankingQuery:
    """The entries of a stored ranking that answer one query, per topic (D-94).

    The closest existing type is :class:`~gpx_to_trip.models.TopicRanking`,
    which holds every entry of a topic; it cannot hold the invariant this
    exists for: **one bounded page of it, each entry with its standing** --
    ranked, cut, or absorbed into a cluster and which member stands for it --
    so a reader finds rank 16 or a missing name without reading the document.
    """

    topics: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {"topics": self.topics}


@dataclass(frozen=True)
class Researched:
    """Which places a run's research settled something about, and which it did not.

    The weight component is keyed on the OSM reference alone, for the reason
    the merge is (D-37). ``without_a_source`` is kept because it is the
    interesting negative: a finding that cites nothing established nothing a
    reader can check (D-17, D-29), so it earns no weight, and a run where that
    is most of the findings should be able to see it rather than wonder why
    research changed no ordering.
    """

    references: frozenset[tuple[str, int]]
    names: dict[tuple[str, int], str]
    without_a_source: list[str]
    # Per reference, every source id its findings cite, so a stop that takes
    # the place cites what research established about it (D-64).
    source_ids: dict[tuple[str, int], list[str]] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.references)

    @classmethod
    def empty(cls) -> Researched:
        """What a run that has not researched anything weighs with."""
        return cls(references=frozenset(), names={}, without_a_source=[])

    def to_dict(self, path: Path | None = None) -> dict[str, Any]:
        """What the response says about the research a weight read."""
        return {
            "merged_candidates": None if path is None else str(path),
            "counted": sorted(place_ref(osm_type, osm_id) for osm_type, osm_id in self.references),
            "names": [self.names[key] for key in sorted(self.names)],
            "findings_without_a_source": self.without_a_source,
            "weight": CANDIDATE_WEIGHTS["researched"],
            "basis": (
                "A candidate a worker settled something about, citing a source, carries one "
                "more weight component. It orders the candidates inside the reach budget "
                "and buys no reach (D-87). It says research happened, never that research "
                "was favourable: what a finding means is the coordinator's judgement."
            ),
        }


@dataclass(frozen=True)
class Merge(Refusable):
    """Every worker's findings joined on the places the run discovered."""

    candidates: list[MergedCandidate]
    issues: list[Issue]


@dataclass(frozen=True)
class PrefetchAnswer(OsmReferenced):
    """A claim the prefetch settled for one candidate: its source and what it read (rule 4)."""

    osm_type: str
    osm_id: int
    claim: str
    source_id: str
    value: str
    research_plan_version: int | None = None
    # The article's title, which names the candidate (D-41); None where the
    # record holds none.
    title: str | None = None


@dataclass(frozen=True)
class ResearchPlanReview(Refusable):
    """A research plan with its candidates resolved, and what is wrong with it."""

    plan: ResearchPlan
    issues: list[Issue]


@dataclass(frozen=True)
class ResearchQuery:
    """What the run's research returned for the candidates one query names (D-94).

    The closest existing type is :class:`~gpx_to_trip.models.MergedCandidate`,
    which holds each worker's findings; it cannot hold the invariant this exists
    for: **a candidate beside what research spent and failed on it**, read off
    the worker results the merge joined, so a reader quoting research to the
    rider does not join the merge and the results by script.
    """

    matched: int
    candidates: list[dict[str, Any]]
    unreached: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "matched": self.matched,
            "listed": len(self.candidates),
            "candidates": self.candidates,
            "unreached": self.unreached,
        }


@dataclass(frozen=True)
class Intake:
    """A worker's result as read and repaired, with the issues that report each repair.

    The closest type is ``WorkerReview``, a result as it would be saved; it
    is built from a ``WorkerResult`` that already validated, and a nameless
    candidate or a kind outside the list never gets that far.
    """

    result: WorkerResult
    issues: list[Issue]


@dataclass(frozen=True)
class WorkerReview(Refusable):
    """A worker's result as it would be saved, and what the checks found.

    ``result`` carries the tool's figures (the elapsed time, the plan version,
    the brief); ``saved`` adds the run's own records its citations resolve
    against (``carried``), copied verbatim (D-17, D-41). ``refused`` is set by
    an error among ``issues``, and ``reason`` names the checks that refused it.
    """

    result: WorkerResult
    saved: WorkerResult
    carried: list[Source]
    topic: ResearchTopic | None
    planned: list[str] | None
    issues: list[Issue]

    @property
    def reason(self) -> str:
        reasons = [
            REFUSAL_REASONS.get(issue.code, issue.code)
            for issue in self.issues
            if issue.severity == "error"
        ]
        return "; ".join(dict.fromkeys(reasons))


@dataclass(frozen=True)
class DoneFor:
    """What a researched stop's research was done for: its dates and research plans (D-109).

    The closest existing type is ``models.plan.StopVerdict``, D-29's verdict on
    the sources a stop cites. It cannot hold the invariant this exists for:
    **which date and which research plan the findings behind a stop were
    asked for**, so a revised plan says which stops rest on research done for
    another date or a brief its worker was given again, and which on none. Worked out from
    the merge each time, never stored on the stop.

    ``dates`` are the dates the findings were asked for; ``on_the_date``
    whether one is the stop's day's date; ``from_schedule`` whether, with none
    for that date, the place's hours are read from a schedule for it
    (``hours.claim_for``). ``plans`` are the research plan versions the
    findings answered, and ``briefed_again`` each of them whose worker a later
    plan of its day briefed again, with that plan's version (D-71: a plan for
    another topic replaces nothing); ``unnamed_plan`` a finding whose
    result names no plan. No findings is neither, unless a worker's
    unsuccessful searches name the place: then ``nothing_found``, with those
    searches' plans and dates.
    """

    dates: list[date] = field(default_factory=list)
    on_the_date: bool = False
    from_schedule: bool = False
    plans: list[int] = field(default_factory=list)
    briefed_again: dict[int, int] = field(default_factory=dict)
    unnamed_plan: bool = False
    # Researched with nothing found: the plans are those whose worker's
    # unsuccessful searches name the place, which has no finding.
    nothing_found: bool = False

    @property
    def researched(self) -> bool:
        return bool(self.plans) or self.unnamed_plan

    @property
    def current(self) -> bool:
        """Done for the day's date, by its findings or a schedule, and no worker briefed again."""
        return (self.on_the_date or self.from_schedule) and not self.briefed_again


@dataclass(frozen=True)
class BriefInputs:
    """The documents a brief is derived from, read by the caller."""

    plan: ResearchPlan
    plan_path: str
    discovered: Mapping[tuple[str, int], Sequence[Place]]
    source_ids: Mapping[str, Sequence[str]]
    ranking: CandidateRanking | None
    prefetch: Prefetch | None
    prefetch_state: str
    prefetch_path: str | None
    merged: MergedCandidates | None
    ride_date: dt.date | None
    example: str
    contract: str
    # The ride date where the route is: a shop's trading day and its chain's
    # facts (D-101). None reads neither.
    local_facts: LocalFacts | None = None
    # The area of the night the day ends at, by its kilometres, and the next
    # day's date: a place in it is the arriving day's evening and may be the
    # next morning's, so its dated claims are asked for both (D-107, D-109).
    evening: tuple[float, float] | None = None
    next_date: dt.date | None = None
