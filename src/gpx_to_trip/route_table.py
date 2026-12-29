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

import itertools
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from gpx_to_trip.constants.places import AREA_COUNTED_CATEGORIES, AREA_NAME_RANKS
from gpx_to_trip.constants.route import STRETCH_BREAK_KM
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.pacing import trip_pacing
from gpx_to_trip.place_rules import is_sheltered
from gpx_to_trip.settlements import distance_m
from gpx_to_trip.types.pacing import SpeedModel
from gpx_to_trip.types.places import CategoryResult, Discovered, Place
from gpx_to_trip.types.route import (
    DensityBin,
    DensityBinScore,
    DensityScan,
    DensityWindow,
    RouteBin,
    RouteBinTable,
    ServiceStretch,
    ViewBin,
)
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
_DEFAULT_DENSITY_CORE_FACTOR = 2.0


# The occupancy an allowance needs, stated in the unit the decision is in: an
# hour's wandering at roughly ten minutes a look. This is what keeps a route
# with no cluster from promoting its own noise -- where the mean is 1.5, a
# kilometre holding 3 clears twice the mean and fails this.
_DEFAULT_DENSITY_MIN_CANDIDATES = 6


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
    core_factor: float = _DEFAULT_DENSITY_CORE_FACTOR,
    min_candidates: int = _DEFAULT_DENSITY_MIN_CANDIDATES,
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
    core_factor: float = _DEFAULT_DENSITY_CORE_FACTOR,
    min_candidates: int = _DEFAULT_DENSITY_MIN_CANDIDATES,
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


# Counts reported per bin beyond the categories searched, each derived from
# places already found rather than from a query of its own.
_DERIVED_COUNTS: dict[str, tuple[str, Callable[[Place], bool]]] = {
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
            for label, (category, predicate) in _DERIVED_COUNTS.items():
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


def overnight_areas(view: Sequence[ViewBin], places: Sequence[Place] = ()) -> list[StageArea]:
    """The overnight areas along the route, each holding one town or village at most (D-57).

    A run of adjacent bins each holding an overnight candidate is one area,
    cut between each two towns or villages it holds (``AREA_NAME_RANKS``) at
    the emptiest bin between them, so a rider names a night by one place. A
    hamlet does not cut. ``places`` is the discovery pass: its settlements cut
    and name the areas, its food, supplies and attractions are counted in them.
    Without it the runs stand uncut and unnamed.
    """
    named = sorted(
        (p for p in places if p.category == "settlement" and p.name and _rank(p) is not None),
        key=lambda p: p.at_km,
    )
    counted = [p for p in places if p.category in AREA_COUNTED_CATEGORIES]
    areas: list[StageArea] = []
    for run in _overnight_runs(view):
        for piece in _cut_between(run, named):
            areas.append(_area(piece, named, counted, view))
    return areas


def _rank(place: Place) -> int | None:
    kind = place.tags.get("place")
    return AREA_NAME_RANKS.index(kind) if kind in AREA_NAME_RANKS else None


def _overnight_runs(view: Sequence[ViewBin]) -> list[list[ViewBin]]:
    runs: list[list[ViewBin]] = []
    run: list[ViewBin] = []
    for bin_ in [*view, None]:
        if bin_ is not None and bin_.counts.get("overnight", 0) > 0:
            run.append(bin_)
            continue
        if run:
            runs.append(run)
            run = []
    return runs


def _bin_of(run: Sequence[ViewBin], km: float) -> int:
    for index, bin_ in enumerate(run):
        if km < bin_.to_km:
            return index
    return len(run) - 1


def _cut_between(run: list[ViewBin], named: Sequence[Place]) -> list[list[ViewBin]]:
    """The run cut between each two towns or villages it holds.

    Between two settlements in different bins, the cut falls at the emptiest
    bin strictly between them, which goes with the nearer settlement (a tie
    to the earlier), or at the boundary between their bins where none lies
    between. Two in one bin are not cut apart.
    """
    inside = [_bin_of(run, p.at_km) for p in named if run[0].from_km <= p.at_km < run[-1].to_km]
    marks = sorted(set(inside))
    starts: list[int] = []
    for first, second in itertools.pairwise(marks):
        between = range(first + 1, second)
        if not between:
            starts.append(second)
            continue
        middle = (run[first].from_km + run[second].to_km) / 2.0
        emptiest = min(
            between,
            key=lambda i: (run[i].counts.get("overnight", 0), abs(_centre(run[i]) - middle)),
        )
        nearer_first = _centre(run[emptiest]) - _centre(run[first]) <= (
            _centre(run[second]) - _centre(run[emptiest])
        )
        starts.append(emptiest + 1 if nearer_first else emptiest)
    bounds = [0, *starts, len(run)]
    return [run[a:b] for a, b in itertools.pairwise(bounds) if b > a]


def _centre(bin_: ViewBin) -> float:
    return (bin_.from_km + bin_.to_km) / 2.0


def _area(
    piece: Sequence[ViewBin],
    named: Sequence[Place],
    counted: Sequence[Place],
    view: Sequence[ViewBin],
) -> StageArea:
    from_km, to_km = piece[0].from_km, piece[-1].to_km
    night = max(
        piece,
        key=lambda b: (b.counts.get("overnight", 0), -(b.overnight_offset_m or 0.0)),
    )
    last = view[-1].to_km

    def inside(place: Place) -> bool:
        return from_km <= place.at_km < to_km or (to_km == last and place.at_km == last)

    mapped = {category: 0 for category in AREA_COUNTED_CATEGORIES}
    for place in counted:
        if inside(place):
            mapped[place.category] += 1
    name, rank, named_by, distance = None, None, None, None
    held = [p for p in named if inside(p)]
    if held:
        chosen = min(held, key=lambda p: (_rank(p), abs(p.at_km - night.to_km)))
        name, rank, named_by = chosen.name, chosen.tags["place"], "inside"
    elif named:
        chosen = min(named, key=lambda p: distance_m(p, night.to_km))
        name, rank, named_by = chosen.name, chosen.tags["place"], "nearest"
        distance = round(distance_m(chosen, night.to_km) / 1000.0, 1)
    return StageArea(
        area_id=f"area-km{from_km:g}",
        name=name,
        settlement_rank=rank,
        named_by=named_by,
        name_distance_km=distance,
        from_km=from_km,
        to_km=to_km,
        night_km=night.to_km,
        candidates=sum(b.counts.get("overnight", 0) for b in piece),
        isolated=len(piece) == 1,
        night_offset_m=night.overnight_offset_m,
        mapped=mapped,
    )


def pass_areas(
    rows: list[dict[str, Any]], discovered: Discovered, trip: TripRequest
) -> list[StageArea]:
    """The pass's overnight areas, which a pin resolves to (D-103). Empty with no table."""
    if not rows:
        return []
    overnight = [p for p in discovered.places if p.category == "overnight"]
    view = route_view(rows, trip_pacing(trip).speed, overnight)
    return overnight_areas(view, discovered.places)
