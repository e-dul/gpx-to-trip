"""The route records: the track, its summary, and the stretches it is read in.

``Track`` is the file as one line and ``RouteSummary`` what ``route``
calculates of it. ``Leg`` is a stretch of riding with its climbing.
``RouteBin`` is discovery's row and ``ViewBin`` the same row at the trip's
pace (D-23), ``Span`` a run of the latter. ``DensityBin``, ``DensityBinScore``,
``DensityWindow`` and ``DensityScan`` are the density rule's input and what it
decided (D-58); ``ServiceStretch`` is a run with or without a service (D-67).
``Climb`` is one rise from its low to its top (D-110).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from typing import Any

from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS, SUMMARY_PROFILE_BINS
from gpx_to_trip.models.request import RouteInterval
from gpx_to_trip.models.stages import OutlineSplit, RuledOutCount, StageArea, StageVariant
from gpx_to_trip.types.pacing import TripPacing
from gpx_to_trip.types.result import Issue
from gpx_to_trip.utils.geo import ElevationProfile, Point, ProfileBin, rounded


@dataclass(frozen=True)
class Leg:
    """One stretch of a riding day, with the climbing recorded inside it.

    The rest rule excludes the final hour of riding, so it has to know where
    along the day that hour begins. Totals cannot say: a day that climbs early
    and descends to the finish and a day that climbs at the end have the same
    totals and different final hours. A sequence of legs can say, to whatever
    resolution the caller supplies them at.

    ``ascent_m`` is the profile's, which is flat where elevation is missing
    (D-09).
    """

    from_km: float
    to_km: float
    ascent_m: float

    def __post_init__(self) -> None:
        if self.to_km < self.from_km:
            raise ValueError("A leg cannot end before it starts")
        if self.ascent_m < 0:
            raise ValueError("ascent_m must not be negative")

    @property
    def distance_km(self) -> float:
        return self.to_km - self.from_km


@dataclass(frozen=True)
class Track:
    """A flattened track: all segments of all tracks, in file order.

    V1 treats the supplied GPX as a single route backbone, so segments are
    concatenated. ``segment_point_counts`` is retained because a segment break
    may indicate a gap in the recorded route.
    """

    points: list[Point]
    name: str | None
    creator: str | None
    segment_point_counts: list[int]
    track_count: int
    has_point_times: bool
    waypoint_count: int
    source_path: str


@dataclass(frozen=True)
class RouteSummary:
    """Deterministic summary of one GPX track.

    ``ascent_m`` counts missing elevation as flat, and ``elevation_coverage``
    says how much was measured (D-09). ``profile`` is full resolution;
    ``to_dict`` emits its coarsened form.
    """

    name: str | None
    source_path: str
    creator: str | None
    point_count: int
    track_count: int
    segment_count: int
    segment_point_counts: list[int]
    waypoint_count: int
    distance_km: float
    ascent_m: float
    descent_m: float
    min_elevation_m: float | None
    max_elevation_m: float | None
    elevation_coverage: float
    ascent_threshold_m: float
    has_point_times: bool
    start: dict[str, float] | None
    end: dict[str, float] | None
    # Straight-line metres from the first point to the last: whether the track
    # returns to where it started, as a figure (procedure §2, *Code owns*).
    # Whether that matches the trip the rider described is the agent's reading,
    # so no threshold turns it into a verdict here.
    start_end_distance_m: float | None
    bbox: dict[str, float] | None
    findings: list[Issue]
    # Full resolution, as calculated. The response carries a coarsened form of
    # it; the whole thing belongs in a run artifact.
    profile: ElevationProfile

    def to_dict(self) -> dict[str, Any]:
        """JSON-serialisable form, including the findings.

        The command line interface moves the findings into the response's issue
        list, so they do not appear twice there.

        ``segment_point_counts`` is capped: a pause-heavy recording can hold
        hundreds of segments, and ``segment_count`` already carries the total.
        """
        data = asdict(self)
        data["findings"] = [f.to_dict() for f in self.findings]
        data["segment_point_counts"] = self.segment_point_counts[:MAX_REPORTED_ITEMS]
        if self.segment_count > MAX_REPORTED_ITEMS:
            data["segment_point_counts_truncated"] = True
        data["profile"] = self.profile_summary()
        return data

    def profile_summary(self) -> dict[str, Any]:
        """The profile as the response carries it: aggregates and coarse bins.

        ``detail`` is left for the caller to fill in once it knows where the
        full profile was written, and stays None when it was not persisted.
        """
        summary = self.profile.coarsen(SUMMARY_PROFILE_BINS).to_dict()
        summary["detail"] = None
        return summary


@dataclass(frozen=True)
class DensityBin:
    """One stretch of route and what was counted in it, for density alone.

    Deliberately not a ``RouteBin``: density asks nothing of the terrain or the
    accrued stop time, and taking the whole row would make every caller rebuild
    a profile it does not read. ``counts`` omits a category whose query failed,
    so a missing key is unknown and a zero is a negative result.
    """

    from_km: float
    to_km: float
    counts: Mapping[str, int]


@dataclass(frozen=True)
class DensityWindow:
    """A stretch of route dense enough in one category to be spent time in.

    A window rather than a bin: a cluster is a run of route, not a row in a
    table, and a count over a stated span is the only form in which the density
    can be read back. ``weight`` is the sum of the candidates' weights and
    equals ``count`` while every weight is one; it is carried separately so
    that ranking candidates later changes what the score says without changing
    its shape -- a single museum and sixty wayside crosses are not the same
    hour, and nothing here can tell them apart yet.
    """

    category: str
    from_km: float
    to_km: float
    count: int
    weight: float
    background_per_km: float
    # The densest kilometre's count over the background: the highest core
    # factor this window survives. The factor never changes a window -- a
    # window is a maximal run of kilometres at or above the background, and the
    # factor tests only its peak -- so this one figure carries every setting
    # the rule could be run at (D-58).
    peak_ratio: float
    # The kilometres this window's measurement stops at for want of a figure:
    # a bin on its edge whose category was never counted (``counts`` omits a
    # failed query). Those kilometres are unknown, not below background, so a
    # window bounded by one holds a count over a span that may fall short of
    # the real stretch -- and nothing downstream could tell that from a window
    # the route itself thinned out around. Empty where every boundary is a
    # counted kilometre.
    unknown_km: tuple[tuple[float, float], ...] = ()

    @property
    def span_km(self) -> float:
        return self.to_km - self.from_km

    @property
    def per_km(self) -> float | None:
        """Weight per kilometre of route, or None for a span of zero length."""
        return None if self.span_km <= 0 else self.weight / self.span_km

    @property
    def span_measured(self) -> bool:
        """Whether both boundaries are a counted kilometre rather than an unknown one."""
        return not self.unknown_km

    def per_km2(self, radius_m: float) -> float | None:
        """Weight per square kilometre of the corridor that was searched.

        The corridor is the span by twice the radius, which is what makes two
        categories comparable: a 400 m water search and a 2.5 km attraction
        search cover areas six times apart over the same kilometre.
        """
        if self.span_km <= 0 or radius_m <= 0:
            return None
        return self.weight / (self.span_km * 2.0 * radius_m / 1000.0)


@dataclass(frozen=True)
class DensityBinScore:
    """One kilometre of route with the density figures the rule computed for it.

    Every bin, not only the ones that ended up in a window. A reader checking
    why a stretch was or was not selected needs the figure the rule saw for
    each kilometre and the threshold it was compared against; recomputing both
    from the counts is not review, it is doing the work again.

    ``count`` is None where the category was never counted in this bin, which
    is unknown and not zero. ``per_km`` divides by the bin's own length, so the
    short final bin of a route is not read as though it were a full kilometre.
    """

    from_km: float
    to_km: float
    count: int | None
    per_km: float | None
    ratio_to_background: float | None
    role: str
    window: int | None


@dataclass(frozen=True)
class DensityScan:
    """Every window the density rule considered, and what it decided about each.

    The rejected windows are carried, not dropped, for the reason an unmatched
    stop carries its search: a stretch that reached the core and then held too
    little to fill an allowance is a measured negative result, and a reader who
    cannot see it cannot tell a route with no centre from a rule that was never
    close. ``core_per_km`` is recorded rather than left to be recomputed from
    the factor and the background.
    """

    category: str
    background_per_km: float
    core_per_km: float
    min_candidates: int
    accepted: list[DensityWindow]
    rejected: list[DensityWindow]
    # Every bin the rule looked at, in route order, with what it computed for
    # each. The accepted windows are a filter over this; the scan keeps the
    # input to that filter so the filtering can be checked.
    bins: list[DensityBinScore]


@dataclass(frozen=True)
class RouteBin:
    """Terrain and candidate density over one stretch.

    The two readings are kept side by side and never combined. Flat and dense
    is a stop, steep and empty is not, and a climb whose top has a shelter is a
    different day from one whose top has nothing; a single score would decide in
    advance which of those questions is being asked. No time is here: discovery
    runs before the request exists, so it has no pacing to time a bin at, and
    :func:`~gpx_to_trip.route_table.route_view` adds the trip's (D-23).

    ``counts`` omits a category whose query failed, which is why
    ``RouteBinTable.categories`` carries each category's status: a missing key is
    unknown and a zero is a negative search result.
    """

    profile: ProfileBin
    counts: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {**self.profile.to_dict(), "counts": dict(self.counts)}


@dataclass(frozen=True)
class RouteBinTable:
    """Every bin of a route, with what the discovery pass found in each.

    One table rather than a density file beside the profile: the reading a day
    is made from is terrain and density together, and two files would have to be
    joined by whoever read them. ``route/profile-*.json`` is left exactly as the
    route step wrote it -- this table recomputes the terrain from the same track
    with the same function instead of editing another step's artifact (D-22),
    so the two cannot drift apart while both remain regenerable.
    """

    bin_km: float
    length_km: float
    ascent_threshold_m: float
    categories: dict[str, dict[str, Any]]
    bins: list[RouteBin]

    def to_dict(self) -> dict[str, Any]:
        return {
            "bin_km": self.bin_km,
            "bin_count": len(self.bins),
            "length_km": round(self.length_km, 3),
            "ascent_threshold_m": self.ascent_threshold_m,
            "categories": self.categories,
            "note": (
                "counts are candidates found with the bin, per category: a zero is a "
                "negative search result within that category's radius and a category "
                "absent from counts had no answer at all. No time is carried: the trip's "
                "pacing is applied where the request is known."
            ),
            "bins": [bin_.to_dict() for bin_ in self.bins],
        }


@dataclass(frozen=True)
class ViewBin:
    """One bin as stage proposal reads it: discovery's row at the trip's pace.

    The closest existing type is :class:`RouteBin`, and it cannot hold the
    invariant this exists for: **time at the trip's own pacing**, which
    discovery cannot know because it runs before the request does. It carries
    no stop time: a day's stop budget depends on the day's last hour (A-12), so
    it is computed over the day, not summed from bins (D-23).
    """

    from_km: float
    to_km: float
    ascent_m: float
    counts: dict[str, int]
    riding_min: float
    overnight_offset_m: float | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_km": self.from_km,
            "to_km": self.to_km,
            "ascent_m": self.ascent_m,
            "counts": dict(self.counts),
            "riding_min": round(self.riding_min, 1),
            "overnight_offset_m": rounded(self.overnight_offset_m, 1),
        }


@dataclass(frozen=True)
class ServiceStretch:
    """A run of route that holds a service, or one that holds none (D-67).

    Deliberately not a ``DensityWindow``: a window is a dense run of one
    category, and this is the opposite question asked of several -- where a
    rider can resupply and where they cannot -- so it holds a count per
    category and the kilometres that could not be counted.
    """

    from_km: float
    to_km: float
    served: bool
    counts: Mapping[str, int]
    # Categories some bin of the stretch never counted: a failed query, which
    # is unknown and not zero.
    unknown: tuple[str, ...] = ()

    @property
    def length_km(self) -> float:
        return round(self.to_km - self.from_km, 3)

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_km": self.from_km,
            "to_km": self.to_km,
            "length_km": self.length_km,
            "served": self.served,
            "counts": dict(self.counts),
            "unknown": list(self.unknown),
        }


@dataclass(frozen=True)
class Span:
    """A run of the view's bins: one day, or the stretch a strategy weighs.

    The closest existing type is :class:`Leg`, and it
    cannot hold the invariant this exists for: **the bins a day covers**, so
    its climbing is the sum of theirs and its final hour can be found along it.
    """

    bins: tuple[ViewBin, ...]

    @property
    def from_km(self) -> float:
        return self.bins[0].from_km

    @property
    def to_km(self) -> float:
        return self.bins[-1].to_km

    @property
    def distance_km(self) -> float:
        return self.to_km - self.from_km

    @property
    def ascent_m(self) -> float:
        return sum(b.ascent_m for b in self.bins)

    def legs(self) -> list[Leg]:
        return [Leg(b.from_km, b.to_km, b.ascent_m) for b in self.bins]


@dataclass(frozen=True)
class DayFit:
    """One day as the split reads it: its distance, and how far it misses a hard limit.

    The closest existing type is ``types.pacing.DayLoad``, and it cannot hold the
    invariant this exists for: **one figure a split is chosen by** -- the
    excess over the hard limits, comparable across limits, which a load's
    violations state per limit in their own units.
    """

    distance_km: float
    # 0.0 within every hard limit; else the largest relative excess over one.
    excess: float
    # The limit missed most, as ``limit_miss`` gives it; None within every one.
    miss: dict[str, Any] | None = None


# How a day split reads a day: (end index of the day before, end index of the
# day, day number, last day?).
Assess = Callable[[int, int, int, bool], DayFit]


@dataclass(frozen=True)
class Split:
    """Where each day but the last ends, for one day count, and whether it meets the limits.

    The closest existing type is ``StageVariant``, and it cannot hold the
    invariant this exists for: **a choice of nights before any day is built**
    -- a variant is the split assessed in full, with its stops placed.
    """

    count: int
    ends: tuple[int, ...]
    meets_hard_limits: bool
    # The day missing a hard limit most, with that day's number; None where it meets them.
    miss: dict[str, Any] | None = None


@dataclass(frozen=True)
class Proposed:
    """A proposal's figures and its variants, before the run names the documents read.

    The closest existing type is ``StageProposal``, which also holds the paths
    of the request, the pass and the table it answers; those are the run's to
    resolve, so the command adds them.
    """

    pacing: TripPacing
    counts: list[int]
    ruled_out: list[RuledOutCount]
    areas: list[StageArea]
    outline: list[OutlineSplit]
    asked: list[OutlineSplit]
    view: list[ViewBin]
    windows: list[Any]
    variants: list[StageVariant]
    issues: list[Issue]


@dataclass(frozen=True)
class StretchView:
    """The route bins rolled up into stretches, read beside the rider's rhythm (D-67).

    ``categories`` are those rolled up; ``not_searched`` those the pass never
    searched (D-84) and ``failed`` those whose query failed, both left out
    rather than counted as none: a failed ``food`` read as no food along the
    whole route, where the truth was shops not found. With nothing left to
    roll up there are no stretches, not one unserved route. ``over`` are the
    unserved stretches longer than ``every_km``, empty where the rider gave no
    rhythm.
    """

    categories: list[str]
    not_searched: list[str]
    failed: list[str]
    stretches: list[ServiceStretch]
    every: RouteInterval | None
    every_km: float | None
    speed_kmh: float | None
    over: list[ServiceStretch]

    @property
    def longest_without(self) -> float | None:
        if not self.stretches:
            return None
        return max((s.length_km for s in self.stretches if not s.served), default=0.0)

    def over_issues(self) -> list[Issue]:
        """An unserved stretch longer than the rider's rhythm, as one info issue."""
        if not self.over:
            return []
        return [
            Issue(
                code="stretch_longer_than_resupply_every",
                severity="info",
                message=(
                    f"{len(self.over)} stretch(es) with no {'/'.join(self.categories)} are "
                    f"longer than the rider's {self.every_km:g} km rhythm: "
                    + ", ".join(f"km {s.from_km:g}-{s.to_km:g}" for s in self.over)
                    + "."
                ),
                detail={
                    "stretches": [s.to_dict() for s in self.over],
                    "resupply_every_km": self.every_km,
                },
            )
        ]


@dataclass(frozen=True)
class Climb:
    """One rise of the route, from its low to its top (D-110).

    ``steepest_grade_pct`` is the steepest stretch's grade, measured by
    ``climbs`` from the track, since the two ends cannot give it.
    ``cut_at`` names an end the asked span cut: ``start``, ``end`` or both.
    """

    start_km: float
    end_km: float
    start_ele_m: float
    end_ele_m: float
    steepest_grade_pct: float
    start: Point
    end: Point
    cut_at: tuple[str, ...] = ()

    @property
    def gain_m(self) -> float:
        return self.end_ele_m - self.start_ele_m

    @property
    def length_km(self) -> float:
        return self.end_km - self.start_km

    @property
    def average_grade_pct(self) -> float:
        return self.gain_m / (self.length_km * 1000.0) * 100.0 if self.length_km else 0.0

    @property
    def score(self) -> float:
        """Gain in metres times the steepest grade in per cent: what a listing is ordered by."""
        return self.gain_m * self.steepest_grade_pct

    def to_dict(self) -> dict[str, Any]:
        return {
            "start_km": round(self.start_km, 2),
            "end_km": round(self.end_km, 2),
            "gain_m": round(self.gain_m, 1),
            "length_km": round(self.length_km, 2),
            "average_grade_pct": round(self.average_grade_pct, 1),
            "steepest_grade_pct": round(self.steepest_grade_pct, 1),
            "score": round(self.score),
            "start_ele_m": round(self.start_ele_m, 1),
            "end_ele_m": round(self.end_ele_m, 1),
            "start": {"lat": self.start.lat, "lon": self.start.lon},
            "end": {"lat": self.end.lat, "lon": self.end.lon},
            "cut_at": list(self.cut_at),
        }
