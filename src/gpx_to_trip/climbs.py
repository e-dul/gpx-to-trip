"""A route's climbs, and the order a listing takes (D-110).

A climb ends at a top of the elevation profile whose prominence is at least
``min_prominence_m``: how far it stands above the higher of the two lowest
points between it and the nearest higher ground on either side, the measure
``scipy.signal.find_peaks`` takes as ``prominence``, written here so the
package keeps its two dependencies. Nothing is smoothed and no noise
threshold applies: a bump of less than the prominence is not a top.

The rules, in the order they apply, each over the heights as recorded:

1. *Tops.* A climb is the rise from the lowest point after the last climb's
   top (or the route's start) to the next top. A new climb starts only after
   a descent of the prominence; across a shallower dip a higher top extends
   the climb and a lower one is passed (a twin summit, ``single-day.gpx`` km
   20.05 and 20.14, is one climb).
2. *The span's end.* Where the road still rises to the end of the track, by
   the prominence from the lowest point after the last top, that rise is a
   climb too: a day ending on a climb has it.
3. *Level road.* A point is level where the next ``CLIMB_LEVEL_WINDOW_KM``
   gains under ``CLIMB_LEVEL_GAIN_M``. A climb is cut at level road inside it
   spanning ``CLIMB_SPLIT_LEVEL_KM`` or more, each part running from its low
   to its highest point within the window past it; then each part's start
   moves forward past level road.
4. *The floor.* A climb or a part gaining less than the prominence is not
   listed.

Each climb carries its steepest ``CLIMB_STEEPEST_WINDOW_M`` stretch's grade,
since a climb's average hides it, and a listing is ordered by ``score``, gain
times that grade, unless asked otherwise.

A span (``from_km``/``to_km``, a day) takes the whole route's climbs and cuts
those crossing its ends to the part inside, so a day and the route agree on a
climb; a cut climb is measured again from its points inside the span.

Points without an elevation are skipped, each kept point carrying its own
route kilometre. A track with none has no climbs to find: ``None``, not an
empty list (D-04).
"""

from __future__ import annotations

from collections.abc import Sequence

from gpx_to_trip.constants.route import (
    CLIMB_LEVEL_GAIN_M,
    CLIMB_LEVEL_WINDOW_KM,
    CLIMB_MIN_PROMINENCE_M,
    CLIMB_SPLIT_LEVEL_KM,
    CLIMB_STEEPEST_WINDOW_M,
)
from gpx_to_trip.types.route import Climb
from gpx_to_trip.utils.geo import Point, cumulative_distances_m


def local_maxima(values: Sequence[float]) -> list[int]:
    """Each local maximum's index; a flat top's middle, as ``find_peaks`` reports it."""
    peaks = []
    i, last = 1, len(values) - 1
    while i < last:
        if values[i - 1] < values[i]:
            ahead = i + 1
            while ahead < last and values[ahead] == values[i]:
                ahead += 1
            if values[ahead] < values[i]:
                peaks.append((i + ahead - 1) // 2)
                i = ahead
        i += 1
    return peaks


def prominence(values: Sequence[float], peak: int) -> float:
    """How far ``values[peak]`` stands above the higher of its two bases."""
    height = values[peak]
    left_min = height
    for k in range(peak - 1, -1, -1):
        if values[k] > height:
            break
        left_min = min(left_min, values[k])
    right_min = height
    for k in range(peak + 1, len(values)):
        if values[k] > height:
            break
        right_min = min(right_min, values[k])
    return height - max(left_min, right_min)


class _Profile:
    """The kept points' kilometres and heights, and the rules over index ranges of them."""

    def __init__(self, kms: list[float], eles: list[float], prominence_m: float) -> None:
        self.kms = kms
        self.eles = eles
        self.prominence_m = prominence_m

    def _lowest(self, first: int, last: int) -> int:
        return min(range(first, last + 1), key=lambda k: self.eles[k])

    def _highest(self, first: int, last: int) -> int:
        return max(range(first, last + 1), key=lambda k: self.eles[k])

    def tops(self) -> list[tuple[int, int]]:
        """Rules 1 and 2: each climb as its (low, top) indices."""
        eles, floor = self.eles, self.prominence_m
        peaks = [k for k in local_maxima(eles) if prominence(eles, k) >= floor]
        spans: list[tuple[int, int]] = []
        for index in peaks:
            if spans:
                low, top = spans[-1]
                if eles[top] - min(eles[top : index + 1]) < floor:
                    if eles[index] >= eles[top]:
                        spans[-1] = (low, index)
                    continue
            start = spans[-1][1] if spans else 0
            spans.append((self._lowest(start, index), index))
        spans = [(low, top) for low, top in spans if eles[top] - eles[low] >= floor]
        after = spans[-1][1] + 1 if spans else 0
        last = len(eles) - 1
        if after < last:
            low = self._lowest(after, last)
            if low < last and eles[last] - eles[low] >= floor:
                spans.append((low, last))
        return spans

    def _ahead(self, index: int, last: int) -> int | None:
        """The first point a level window past ``index``, up to ``last``."""
        for k in range(index, last + 1):
            if self.kms[k] - self.kms[index] >= CLIMB_LEVEL_WINDOW_KM:
                return k
        return None

    def split(self, low: int, top: int) -> list[tuple[int, int]]:
        """Rule 3's cut: the parts of a climb between its level stretches of ``CLIMB_SPLIT_LEVEL_KM``."""
        kms, eles = self.kms, self.eles
        level = []
        for k in range(low, top + 1):
            ahead = self._ahead(k, top)
            level.append(ahead is not None and eles[ahead] - eles[k] < CLIMB_LEVEL_GAIN_M)
        n = len(level)
        # A level run counts where its road spans CLIMB_SPLIT_LEVEL_KM: each
        # level point stands for the window after it.
        k = 0
        while k < n:
            if not level[k]:
                k += 1
                continue
            j = k
            while j + 1 < n and level[j + 1]:
                j += 1
            if kms[low + j] - kms[low + k] + CLIMB_LEVEL_WINDOW_KM < CLIMB_SPLIT_LEVEL_KM:
                level[k : j + 1] = [False] * (j + 1 - k)
            k = j + 1
        parts = []
        i = 0
        while i < n:
            if level[i]:
                i += 1
                continue
            first = i
            while i < n and not level[i]:
                i += 1
            reach = kms[low + i - 1] + CLIMB_LEVEL_WINDOW_KM
            limit = max(k for k in range(first, n) if kms[low + k] <= reach)
            part_top = self._highest(low + first, low + limit)
            part_low = self._lowest(low + first, part_top)
            if part_top > part_low:
                parts.append((part_low, part_top))
            i = max(i, part_top - low + 1)
        return parts

    def trim(self, low: int, top: int) -> int:
        """Rule 3's trim: the start moved forward past level road."""
        eles = self.eles
        for k in range(low, top + 1):
            ahead = self._ahead(k, top)
            if ahead is None or eles[ahead] - eles[k] >= CLIMB_LEVEL_GAIN_M:
                return k
        return low

    def rule(self, low: int, top: int) -> list[tuple[int, int]]:
        """Rules 3 and 4 over one climb."""
        parts = [(self.trim(a, b), b) for a, b in self.split(low, top)]
        return [(a, b) for a, b in parts if self.eles[b] - self.eles[a] >= self.prominence_m]

    def cut(self, low: int, top: int, from_km: float, to_km: float) -> tuple[int, int] | None:
        """A climb's part inside the span, its low and top found again; None if it has none."""
        kms = self.kms
        if kms[top] <= from_km or kms[low] >= to_km:
            return None
        if from_km <= kms[low] and kms[top] <= to_km:
            return low, top
        inside = [k for k in range(low, top + 1) if from_km <= kms[k] <= to_km]
        if len(inside) < 2:
            return None
        part_top = self._highest(inside[0], inside[-1])
        part_low = self._lowest(inside[0], part_top)
        return (part_low, part_top) if part_top > part_low else None

    def steepest(self, low: int, top: int) -> float:
        """The steepest ``CLIMB_STEEPEST_WINDOW_M`` stretch's grade; the average on a shorter climb."""
        kms, eles = self.kms, self.eles
        window_km = CLIMB_STEEPEST_WINDOW_M / 1000.0
        if kms[top] - kms[low] <= window_km:
            return (eles[top] - eles[low]) / ((kms[top] - kms[low]) * 1000.0) * 100.0
        best, j = 0.0, low
        for i in range(low, top + 1):
            j = max(j, i)
            while j < top and kms[j] - kms[i] < window_km:
                j += 1
            if kms[j] - kms[i] < window_km:
                break
            best = max(best, (eles[j] - eles[i]) / ((kms[j] - kms[i]) * 1000.0) * 100.0)
        return best


def find_climbs(
    points: Sequence[Point],
    min_prominence_m: float = CLIMB_MIN_PROMINENCE_M,
    from_km: float | None = None,
    to_km: float | None = None,
) -> list[Climb] | None:
    """The climbs of ``points`` in route order, cut to a span if one is given.

    None where no point has an elevation.
    """
    distances = cumulative_distances_m(points)
    kept = [(d / 1000.0, p) for p, d in zip(points, distances, strict=True) if p.ele is not None]
    if not kept:
        return None
    profile = _Profile([km for km, _ in kept], [p.ele for _, p in kept], min_prominence_m)
    parts = [part for low, top in profile.tops() for part in profile.rule(low, top)]
    span_from = -1.0 if from_km is None else from_km
    span_to = profile.kms[-1] + 1.0 if to_km is None else to_km
    climbs = []
    for low, top in parts:
        found = profile.cut(low, top, span_from, span_to)
        if found is None:
            continue
        cut_at = tuple(
            end for end, cut in (("start", found[0] != low), ("end", found[1] != top)) if cut
        )
        if cut_at:
            found = (profile.trim(*found), found[1])
            if profile.eles[found[1]] - profile.eles[found[0]] < min_prominence_m:
                continue
        a, b = found
        climbs.append(
            Climb(
                start_km=profile.kms[a],
                end_km=profile.kms[b],
                start_ele_m=profile.eles[a],
                end_ele_m=profile.eles[b],
                steepest_grade_pct=profile.steepest(a, b),
                start=kept[a][1],
                end=kept[b][1],
                cut_at=cut_at,
            )
        )
    return climbs


def ordered(climbs: Sequence[Climb], order: str = "score", top: int | None = None) -> list[Climb]:
    """``climbs`` in ``order``: ``score``, ``gain`` or ``grade`` the largest first, or ``route``.

    The first ``top`` of them, or all.
    """
    keys = {
        "score": lambda c: (-c.score, c.start_km),
        "route": lambda c: (c.start_km,),
        "gain": lambda c: (-c.gain_m, c.start_km),
        "grade": lambda c: (-c.average_grade_pct, c.start_km),
    }
    listed = sorted(climbs, key=keys[order])
    return listed if top is None else listed[:top]
