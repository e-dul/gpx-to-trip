"""The research funnel's ranking and the prefetch of a ranked candidate's references (D-78, D-80)."""

from __future__ import annotations

import datetime as dt
from typing import Any, Literal

from pydantic import (
    Field,
    NonNegativeFloat,
    PositiveInt,
    model_validator,
)

from .base import (
    OneLine,
    OsmType,
    StrictModel,
)
from .sources import (
    Source,
)
from .stops import (
    StretchBackups,
)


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
