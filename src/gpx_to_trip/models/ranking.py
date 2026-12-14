"""The research funnel's ranking (D-78)."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import (
    Field,
    NonNegativeFloat,
    PositiveInt,
)

from gpx_to_trip.models.base import OneLine, OsmType, StrictModel
from gpx_to_trip.models.stops import StretchBackups


class RankedPlace(StrictModel):
    """One discovery candidate as a topic's ranking holds it: ranked, cut or absorbed.

    The closest existing type is ``types.places.Place``, and it cannot hold what this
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
    cut: Literal["declined", "unnamed", "evening_before"] | None = Field(
        default=None,
        description=(
            "Why the cut kept it out of research. A place the rider declined is cut first "
            "and is offered nowhere (D-67); evening_before is a place in the area of the "
            "night the day starts from, the day before's evening, researched in that day's "
            "brief (D-107, D-109); any other cut place stays a discovery candidate, "
            "eligible for placement and for the pass-by list."
        ),
    )
    cluster: str | None = Field(default=None, description="The cluster it is a member of, by id.")
    alternative: str | None = Field(
        default=None,
        description=(
            "Sights only: the pick's alternative, by ref -- the next sight of its span by rank "
            "that is not a pick, nor the pick itself mapped as another object (D-78). Null "
            "for a rider's stop, past the picks, and where the span runs out."
        ),
    )
    trigger: Literal["rider", "meal", "sole_backup", "spread"] | None = Field(
        default=None,
        description=(
            "Why it ranks where it does. rider -- a stop of the selected day a request line "
            "asked for, lifted to the head of its topic (D-78). Services also: meal -- the "
            "selected day's meal place, or the best food in its window; sole_backup -- the one "
            "option of a stretch between the day's stops; spread -- the rest, round-robin over "
            "the spans (D-88). Null for a place to see the rider did not name and for an "
            "unranked entry."
        ),
    )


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
    summary_tier: list[str] = Field(
        default_factory=list,
        description=(
            "Tier 2, by ref: the next members after the representative carrying a "
            "wikipedia or wikidata tag, up to SUMMARY_TIER_SIZE -- given the prefetched "
            "summary and first line, no research (D-78). A member the rider named is its "
            "own entry and not here. The rest of the members are tier 3, the name alone."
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

    version: PositiveInt = 1
    run_id: str | None = None
    created_at: dt.datetime | None = None
    day: PositiveInt
    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    places: str = Field(description="The discovery pass ranked.")
    priority: list[str] = Field(
        default_factory=list, description="The request's interest_categories (D-53)."
    )
    selection: OneLine | None = Field(
        default=None,
        description=(
            "The stage selection whose day the services were triggered from (D-88): its "
            "stops cut the stretches, and its meal is researched."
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
