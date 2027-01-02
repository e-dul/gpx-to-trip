"""The research funnel's ranking (D-78)."""

from __future__ import annotations

import datetime as dt
from typing import Any, Literal

from pydantic import (
    Field,
    NonNegativeFloat,
    PositiveInt,
    model_validator,
)

from gpx_to_trip.models.base import OneLine, PlaceRef, StrictModel
from gpx_to_trip.models.stops import StretchBackups


class RankedPlace(PlaceRef):
    """One discovery candidate as a topic's ranking holds it: ranked, cut or absorbed.

    The closest existing type is ``types.places.Place``, and it cannot hold what this
    exists for: where the place stands in one topic's funnel -- its rank, the
    stage-1 reason it was cut, the cluster it belongs to. One object matched in
    two of the topic's categories is one entry with both, as a research
    candidate is.
    """

    ref: str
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
            "brief (D-109); any other cut place stays a discovery candidate, "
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
    trigger: Literal["rider", "sole_backup", "spread"] | None = Field(
        default=None,
        description=(
            "Why it ranks where it does. rider -- a stop of the selected day a request line "
            "asked for, lifted to the head of its topic (D-78); the meal's place is one once "
            "the rider picked it. Services also: sole_backup -- the one option of a stretch "
            "between the day's stops; spread -- the rest, round-robin over the spans (D-88). "
            "Null for a place to see the rider did not name and for an unranked entry."
        ),
    )


class RankedCluster(StrictModel):
    """A dense core of sights, ranked as one candidate (D-78a).

    The closest existing type is ``StopSpan``, an area a stop covers; it holds
    a placed stop's density and cannot hold what a ranking needs of a cluster:
    the members it absorbed and the one that stands for it in a brief.
    """

    id: str
    from_km: NonNegativeFloat = Field(description="Where the track passes its first member.")
    to_km: NonNegativeFloat = Field(description="Where the track passes its last member.")
    members: list[str] = Field(
        default_factory=list, description="The refs the cut kept, researched as one."
    )
    settlement: str | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description="The town it is in, where one is mapped or addressed among its sights (D-83).",
    )
    representative: str | None = Field(
        default=None,
        description=(
            "The member that carries the cluster's rank and reaches a brief, its question "
            "being what the centre offers. Null where the cut kept no member."
        ),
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


# What a cluster held before 1.9.0: the counts it was read from, and the members
# given a summary, which are now read from its members' order.
_RETIRED_OF_A_CLUSTER = ("count", "bins", "threshold", "summary_tier")


def _topic_of_this_shape(topic: Any) -> Any:
    if not isinstance(topic, dict):
        return topic
    topic = {k: v for k, v in topic.items() if k not in ("cluster_threshold", "cluster_bins")}
    clusters = topic.get("clusters")
    if isinstance(clusters, list):
        topic["clusters"] = [
            {k: v for k, v in c.items() if k not in _RETIRED_OF_A_CLUSTER}
            if isinstance(c, dict)
            else c
            for c in clusters
        ]
    return topic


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
    topics: list[TopicRanking]
    pass_by: list[str] = Field(
        default_factory=list,
        description=(
            "Refs of places the cut kept out of research that a day may still offer as a "
            "pass-by, unresearched (D-27): a handful, spread along the day."
        ),
    )
    pass_by_omitted: int = Field(default=0, ge=0)

    @model_validator(mode="before")
    @classmethod
    def _without_retired_fields(cls, data: Any) -> Any:
        """Read a ranking from before 1.9.0, whose clusters held more than their members.

        The counts of the dense kilometres they were once read from, and the members
        given a summary: no reader takes either, so both are dropped (D-48).
        """
        if not isinstance(data, dict):
            return data
        data = {key: value for key, value in data.items() if key != "cluster_factor"}
        topics = data.get("topics")
        if isinstance(topics, list):
            data["topics"] = [_topic_of_this_shape(topic) for topic in topics]
        return data

    def topic(self, worker: str) -> TopicRanking | None:
        """The ranking of ``worker``'s topic, or None where it has none."""
        return next((t for t in self.topics if t.worker == worker), None)
