"""The per-kilometre route table and the density rule over it.

``route_bins`` joins the discovery pass to the terrain profile, one row per
bin (D-23); ``density_scan`` finds the stretches dense enough to stop in
(D-27). A count of zero is a negative search result and a category that could
not be searched is None, as in ``survey``.

``route_bins`` times nothing, since discovery runs before the request exists.
``route_view`` reads the rows at the trip's ``SpeedModel`` and adds each bin's
nearest overnight offset, for stage proposal. Every bin has a riding time,
missing elevation being flat (D-09). No stop time is carried: a
day's budget depends on its final hour (A-12) and is computed over the day.

``density_scan`` returns everything it computed -- the background, the core
threshold, the accepted windows, those the occupancy bound rejected, and a
``DensityBinScore`` for every bin -- because a caller writing an artifact has
to record the table the selection filtered, not only the selection;
``density_windows`` is the thin wrapper returning the accepted windows. It
measures against the route's own mean count per occupied kilometre. It takes
``DensityBin``, not ``RouteBin``, because density asks nothing of the terrain,
and the weight is carried beside the count so that a weighted count changes
what the score says without changing its shape.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.pacing import SpeedModel
from gpx_to_trip.place_rules import CategoryResult, is_sheltered
from gpx_to_trip.types.places import Place
from gpx_to_trip.utils.geo import ProfileBin

# What makes a stretch dense enough to spend an allowance in, rather than to
# visit one place in. Both figures are relative to something that means
# something, because an absolute count per kilometre is a number nothing can
# justify: a route's own candidates are the only scale it has.
#
# The core factor is against the route's mean count per kilometre that holds
# any candidate at all. Measured over one 65 km route, 2, 3 and 4 all select
# exactly the two town centres a rider would name, so the factor is not
# load-bearing over that range -- which is the property an absolute threshold
# cannot have.
DEFAULT_DENSITY_CORE_FACTOR = 2.0


# The occupancy an allowance needs, stated in the unit the decision is in: an
# hour's wandering at roughly ten minutes a look. This is what keeps a route
# with no cluster from promoting its own noise -- where the mean is 1.5, a
# kilometre holding 3 clears twice the mean and fails this.
DEFAULT_DENSITY_MIN_CANDIDATES = 6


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


def density_bins_from_rows(rows: Iterable[Mapping[str, Any]]) -> list[DensityBin]:
    """The density bins of a ``route-bins-<track>.json`` artifact, as written."""
    return [
        DensityBin(
            from_km=row["from_km"],
            to_km=row["to_km"],
            counts=dict(row.get("counts") or {}),
        )
        for row in rows
    ]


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


def _at_least(count: int | None, threshold: float) -> bool:
    """Whether a bin's count is known to reach ``threshold``.

    An uncounted bin is False, which is not the same as being below the
    threshold: the caller records the kilometre as unknown rather than
    extending a window over a figure nobody retrieved.
    """
    return count is not None and count >= threshold


def density_scan(
    bins: Sequence[DensityBin],
    category: str,
    core_factor: float = DEFAULT_DENSITY_CORE_FACTOR,
    min_candidates: int = DEFAULT_DENSITY_MIN_CANDIDATES,
    weights: Mapping[int, float] | None = None,
) -> DensityScan | None:
    """Run the density rule over ``bins`` and keep what it rejected as well.

    None where the category was never searched, which is not the same as a
    route with no dense stretch: a bin omits a category whose query failed, so
    a count that is nowhere is unknown rather than zero.
    """
    if core_factor <= 0:
        raise ValueError("core_factor must be positive")
    counts = [bin_.counts.get(category) for bin_ in bins]
    occupied = [count for count in counts if count]
    if not occupied:
        return None

    background = sum(occupied) / len(occupied)
    core = background * core_factor

    accepted: list[DensityWindow] = []
    rejected: list[DensityWindow] = []
    # role and window index per bin, filled as the windows are walked, so the
    # per-bin table says which window a kilometre ended up in rather than
    # leaving that to be inferred from the spans.
    roles: list[str] = [
        "unknown" if count is None else "core" if count >= core else "below" for count in counts
    ]
    membership: list[int | None] = [None] * len(bins)

    index = 0
    while index < len(bins):
        seed = counts[index]
        # An uncounted kilometre cannot seed a core and cannot extend a window:
        # neither test can be answered about it, and answering it as a zero
        # would read an unknown as a measured negative (D-04). What it does
        # instead is bound the window, recorded on the window below.
        if seed is None or seed < core:
            index += 1
            continue
        start = end = index
        while start > 0 and _at_least(counts[start - 1], background):
            start -= 1
        while end + 1 < len(bins) and _at_least(counts[end + 1], background):
            end += 1

        # Every bin between start and end cleared a test, so each carries a
        # count; the sums are over measured kilometres only.
        inside = range(start, end + 1)
        total = sum(counts[position] or 0 for position in inside)
        weighted = (
            total
            if weights is None
            else sum((counts[position] or 0) * weights.get(position, 1.0) for position in inside)
        )
        unknown_km = tuple(
            (bins[position].from_km, bins[position].to_km)
            for position in (start - 1, end + 1)
            if 0 <= position < len(bins) and counts[position] is None
        )
        window = DensityWindow(
            category=category,
            from_km=bins[start].from_km,
            to_km=bins[end].to_km,
            count=total,
            weight=float(weighted),
            background_per_km=background,
            peak_ratio=max(counts[position] or 0 for position in inside) / background,
            unknown_km=unknown_km,
        )
        (accepted if total >= min_candidates else rejected).append(window)
        number = len(accepted) + len(rejected)
        for position in range(start, end + 1):
            membership[position] = number
            if roles[position] != "core":
                roles[position] = "shoulder"
        index = end + 1

    scored = [
        DensityBinScore(
            from_km=bin_.from_km,
            to_km=bin_.to_km,
            count=count,
            per_km=(
                None
                if count is None or bin_.to_km <= bin_.from_km
                else count / (bin_.to_km - bin_.from_km)
            ),
            ratio_to_background=None if count is None else count / background,
            role=roles[position],
            window=membership[position],
        )
        for position, (bin_, count) in enumerate(zip(bins, counts, strict=True))
    ]

    return DensityScan(
        category=category,
        background_per_km=background,
        core_per_km=core,
        min_candidates=min_candidates,
        accepted=accepted,
        rejected=rejected,
        bins=scored,
    )


def density_windows(
    bins: Sequence[DensityBin],
    category: str,
    core_factor: float = DEFAULT_DENSITY_CORE_FACTOR,
    min_candidates: int = DEFAULT_DENSITY_MIN_CANDIDATES,
    weights: Mapping[int, float] | None = None,
) -> list[DensityWindow]:
    """The stretches of ``bins`` dense enough in ``category`` to be an allowance.

    A core of kilometres at or above ``core_factor`` times the route's own mean
    count per occupied kilometre, extended outward while kilometres stay at or
    above that mean. Two levels of one background figure rather than two
    constants: the core is where a rider would say the town is, and the shoulder
    is the approach to it, which a bin threshold alone clips off.

    Accepted only when the window holds at least ``min_candidates``. That bound
    is the one stated in the unit of the decision -- enough to occupy an hour at
    roughly ten minutes a look -- and it is what stops a route with no cluster
    from promoting its own noise.

    ``weights`` maps a bin's index to the weight of its candidates, for when
    ranking can say that one place is worth more than sixty. Absent, every
    candidate weighs one and the score is the count.

    Only the accepted windows. ``density_scan`` is the same rule keeping what
    it rejected, which is what a caller writing an artifact wants.
    """
    scan = density_scan(bins, category, core_factor, min_candidates, weights)
    return [] if scan is None else scan.accepted


@dataclass(frozen=True)
class RouteBin:
    """Terrain and candidate density over one stretch.

    The two readings are kept side by side and never combined. Flat and dense
    is a stop, steep and empty is not, and a climb whose top has a shelter is a
    different day from one whose top has nothing; a single score would decide in
    advance which of those questions is being asked. No time is here: discovery
    runs before the request exists, so it has no pacing to time a bin at, and
    :func:`route_view` adds the trip's (D-23).

    ``counts`` omits a category whose query failed, which is why
    ``RouteBinTable.categories`` carries each category's status: a missing key is
    unknown and a zero is a negative search result.
    """

    profile: ProfileBin
    counts: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {**self.profile.to_dict(), "counts": dict(self.counts)}


def _round_or_none(value: float | None, places: int) -> float | None:
    return None if value is None else round(value, places)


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


# Counts reported per bin beyond the categories searched, each derived from
# places already found rather than from a query of its own.
DERIVED_COUNTS: dict[str, tuple[str, Callable[[Place], bool]]] = {
    "rest_sheltered": ("rest", is_sheltered),
}


def route_bins(
    profile_bins: Sequence[ProfileBin],
    results: Sequence[CategoryResult],
    *,
    bin_km: float,
    length_km: float,
    ascent_threshold_m: float,
) -> RouteBinTable:
    """Join the terrain and the candidate counts, one row per bin."""
    rows: list[RouteBin] = []
    last = len(profile_bins) - 1

    for index, profile in enumerate(profile_bins):
        counts: dict[str, int] = {}
        for result in results:
            if result.places is None:
                continue
            inside = _places_in_bin(result.places, profile, final=index == last)
            counts[result.name] = len(inside)
            for label, (category, predicate) in DERIVED_COUNTS.items():
                if category == result.name:
                    counts[label] = sum(1 for place in inside if predicate(place))

        rows.append(RouteBin(profile=profile, counts=counts))

    return RouteBinTable(
        bin_km=bin_km,
        length_km=length_km,
        ascent_threshold_m=ascent_threshold_m,
        categories={
            result.name: {
                "radius_m": result.radius_m,
                "status": result.status,
                "found": result.found,
            }
            for result in results
        },
        bins=rows,
    )


def _places_in_bin(places: Sequence[Place], profile: ProfileBin, *, final: bool) -> list[Place]:
    """The places of one category inside one bin.

    The final bin takes everything from its start onwards, as
    :meth:`PlaceSurvey.bins` does and for the same reason: a place beyond the
    last track point projects onto the end of the route, so a bounded final bin
    would drop the busiest stretch and the per-bin counts would stop summing to
    the number found.
    """
    return [
        place
        for place in places
        if profile.from_km <= place.at_km and (final or place.at_km < profile.to_km)
    ]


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
            "overnight_offset_m": _round_or_none(self.overnight_offset_m, 1),
        }


def route_view(
    rows: Sequence[Mapping[str, Any]],
    speed: SpeedModel,
    overnight: Sequence[Place] = (),
) -> list[ViewBin]:
    """The route-bins table's rows at the trip's pace, with the nearest overnight.

    ``rows`` are a route-bins document's ``bins`` as written. An ascent a
    row does not define is flat, as it is in the profile (D-09).
    ``overnight_offset_m`` is the straight-line
    offset of the bin's nearest ``overnight`` candidate, None where the bin has
    none; what reaching it costs is the stage's to derive (D-49).
    """
    view: list[ViewBin] = []
    last = len(rows) - 1
    for index, row in enumerate(rows):
        from_km, to_km = float(row["from_km"]), float(row["to_km"])
        ascent = float(row.get("ascent_m") or 0.0)
        riding = speed.riding_time_h(to_km - from_km, ascent) * 60.0
        inside = [
            p.offset_m
            for p in overnight
            if p.at_km >= from_km and (index == last or p.at_km < to_km)
        ]
        view.append(
            ViewBin(
                from_km=from_km,
                to_km=to_km,
                ascent_m=ascent,
                counts=dict(row.get("counts") or {}),
                riding_min=riding,
                overnight_offset_m=min(inside) if inside else None,
            )
        )
    return view


# The empty run of kilometres that breaks a service stretch. A village a
# kilometre or two from the next is one stretch to a rider; five kilometres
# with nothing is where "no shop" starts to matter. A starting figure.
STRETCH_BREAK_KM = 5.0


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


def service_stretches(
    bins: Sequence[DensityBin],
    categories: Sequence[str],
    break_km: float = STRETCH_BREAK_KM,
) -> list[ServiceStretch]:
    """The route cut at its gaps in service: stretches that hold one, and those that hold none.

    A bin holds a service when any of ``categories`` counts one there. A run of
    empty bins shorter than ``break_km`` stays inside the stretch around it;
    a longer one is a stretch of its own, ``served`` false. Rolled up from the
    route bins (D-23), so the counts are what discovery found within each
    category's radius, not in reach.
    """
    if not bins:
        return []
    runs: list[list[DensityBin]] = []
    for bin_ in bins:
        served = any(bin_.counts.get(c, 0) > 0 for c in categories)
        if runs and _served(runs[-1], categories) == served:
            runs[-1].append(bin_)
        else:
            runs.append([bin_])
    # A short empty run joins the served stretch beside it -- the one before,
    # or at the route's start the one after -- and served neighbours join up.
    merged: list[list[DensityBin]] = []
    carried: list[DensityBin] = []
    for run in runs:
        served = _served(run, categories)
        short = run[-1].to_km - run[0].from_km < break_km
        if not served and short and len(runs) > 1:
            if merged and _served(merged[-1], categories):
                merged[-1].extend(run)
            else:
                carried.extend(run)
        elif served and merged and _served(merged[-1], categories):
            merged[-1].extend(run)
        else:
            merged.append([*carried, *run])
            carried = []
    if carried:
        merged.append(carried)
    return [
        ServiceStretch(
            from_km=run[0].from_km,
            to_km=run[-1].to_km,
            served=_served(run, categories),
            counts={c: sum(b.counts.get(c, 0) for b in run) for c in categories},
            unknown=tuple(c for c in categories if any(c not in b.counts for b in run)),
        )
        for run in merged
    ]


def _served(run: Sequence[DensityBin], categories: Sequence[str]) -> bool:
    return any(b.counts.get(c, 0) > 0 for b in run for c in categories)


def overnight_areas(view: Sequence[ViewBin]) -> list[StageArea]:
    """Every run of adjacent bins holding at least one overnight candidate."""
    areas: list[StageArea] = []
    run: list[ViewBin] = []
    for bin_ in [*view, None]:
        if bin_ is not None and bin_.counts.get("overnight", 0) > 0:
            run.append(bin_)
            continue
        if run:
            offsets = [b.overnight_offset_m for b in run if b.overnight_offset_m is not None]
            areas.append(
                StageArea(
                    from_km=run[0].from_km,
                    to_km=run[-1].to_km,
                    candidates=sum(b.counts.get("overnight", 0) for b in run),
                    isolated=len(run) == 1,
                    nearest_offset_m=min(offsets) if offsets else None,
                )
            )
            run = []
    return areas
