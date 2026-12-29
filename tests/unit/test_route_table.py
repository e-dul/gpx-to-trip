"""Tests for the per-kilometre route table and the density rule over it."""

from __future__ import annotations

import pytest
from helpers.place_helpers import _place

from gpx_to_trip.route_table import (
    density_scan,
    density_windows,
    overnight_areas,
    route_bins,
    route_view,
)
from gpx_to_trip.types.pacing import SpeedModel
from gpx_to_trip.types.places import CategoryResult
from gpx_to_trip.types.route import DensityBin, ViewBin
from gpx_to_trip.utils.geo import ProfileBin

# --- the joined per-bin table ------------------------------------------------


def _profile_bin(from_km: float, to_km: float, ascent_m: float, cumulative: float = 0.0):
    return ProfileBin(
        from_km=from_km,
        to_km=to_km,
        point_count=10,
        points_with_elevation=10,
        ascent_m=ascent_m,
        descent_m=0.0,
        min_elevation_m=None,
        max_elevation_m=None,
        cumulative_ascent_m=cumulative,
    )


def _table(profile_bins, results, **overrides):
    kwargs = {
        "bin_km": 1.0,
        "length_km": profile_bins[-1].to_km,
        "ascent_threshold_m": 3.0,
    }
    return route_bins(profile_bins, results, **{**kwargs, **overrides})


def test_the_table_carries_terrain_and_density_side_by_side_and_no_time():
    """Two readings at once, never one score; time is the trip's, applied later."""
    bins = [_profile_bin(0.0, 1.0, 10.0), _profile_bin(1.0, 2.0, 50.0)]
    results = [
        CategoryResult(
            name="food", radius_m=1200.0, places=[_place(0.5, "food"), _place(1.5, "food", 2)]
        )
    ]

    table = _table(bins, results)

    first, second = table.bins
    assert first.counts == {"food": 1}
    assert first.profile.ascent_m == 10.0
    assert second.counts == {"food": 1}
    # Discovery has no pacing to time a bin at (D-23).
    assert not {"riding_min", "rest_min_accrued", "rest_min_cumulative"} & set(first.to_dict())


def test_per_bin_counts_sum_to_what_the_category_found():
    """A cluster past the last track point must not fall out of the final bin."""
    bins = [_profile_bin(0.0, 1.0, 5.0), _profile_bin(1.0, 2.0, 5.0)]
    places = [_place(0.5, "water", 1), _place(1.5, "water", 2), _place(2.4, "water", 3)]
    results = [CategoryResult(name="water", radius_m=400.0, places=places)]

    table = _table(bins, results)

    assert [bin_.counts["water"] for bin_ in table.bins] == [1, 2]
    assert sum(bin_.counts["water"] for bin_ in table.bins) == table.categories["water"]["found"]


def test_a_failed_category_is_absent_from_the_counts_rather_than_zero():
    """A zero is a negative search result; a lost query is not one (D-04)."""
    bins = [_profile_bin(0.0, 1.0, 5.0)]
    results = [
        CategoryResult(name="water", radius_m=400.0, places=[]),
        CategoryResult(name="food", radius_m=1200.0, places=None, error="rate_limited"),
    ]

    table = _table(bins, results)

    assert table.bins[0].counts == {"water": 0}
    assert table.categories["food"]["status"] == "failed"
    assert table.categories["food"]["found"] is None


def test_a_sheltered_rest_place_is_counted_separately_from_a_bench():
    """498 rest places on the example route hold 76 roofed ones; the flat count hides it."""
    bins = [_profile_bin(0.0, 1.0, 5.0)]
    places = [
        _place(0.1, "rest", 1, tags={"amenity": "bench"}),
        _place(0.2, "rest", 2, tags={"amenity": "shelter"}),
        _place(0.3, "rest", 3, tags={"highway": "bus_stop", "shelter": "yes"}),
        _place(0.4, "rest", 4, tags={"highway": "bus_stop", "shelter": "no"}),
        _place(0.5, "rest", 5, tags={"highway": "bus_stop"}),
        _place(0.6, "rest", 6, tags={"tourism": "picnic_site"}),
    ]

    table = _table(bins, [CategoryResult(name="rest", radius_m=600.0, places=places)])

    counts = table.bins[0].counts
    assert counts["rest"] == 6
    # A bus stop silent about a roof is unknown, and a picnic site's tags do not
    # establish one either: only shelter=yes, covered=yes and amenity=shelter do.
    assert counts["rest_sheltered"] == 2


def test_the_table_records_the_threshold_its_terrain_was_measured_with():
    """Without it a reader cannot tell whether it matches the route step's profile."""
    table = _table([_profile_bin(0.0, 1.0, 5.0)], [], ascent_threshold_m=8.0)

    assert table.to_dict()["ascent_threshold_m"] == 8.0
    assert "No time is carried" in table.to_dict()["note"]


# --- the view stage proposal reads (D-23) -------------------------


def _rows(*ascents: float | None) -> list[dict]:
    """A route-bins document's rows: one kilometre each, the given climbing."""
    return [
        {"from_km": float(i), "to_km": float(i + 1), "ascent_m": a, "counts": {"overnight": 1}}
        for i, a in enumerate(ascents)
    ]


def test_the_view_times_each_bin_at_the_trips_own_pace():
    stated = route_view(_rows(10.0, 0.0), SpeedModel(avg_speed_kmh=20.0))
    default = route_view(
        _rows(500.0), SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=1.0)
    )

    assert [b.riding_min for b in stated] == [pytest.approx(3.0), pytest.approx(3.0)]
    # Under the default model the climbing costs time: 3 min flat + 30 min for 500 m.
    assert default[0].riding_min == pytest.approx(33.0)


def test_a_bin_with_no_ascent_defined_is_timed_flat():
    """D-09: every bin has a riding time, under either model."""
    rows = _rows(10.0, None, 10.0)

    default = route_view(rows, SpeedModel())
    stated = route_view(rows, SpeedModel(avg_speed_kmh=18.0))

    assert default[1].ascent_m == 0.0
    assert default[1].riding_min == pytest.approx(60.0 / 16.0)
    assert stated[1].riding_min == pytest.approx(60.0 / 18.0)


def test_the_view_carries_each_bins_nearest_overnight_offset():
    overnight = [
        _place(0.4, "overnight", 1, offset_m=900.0),
        _place(0.6, "overnight", 2, offset_m=300.0),
        _place(2.7, "overnight", 3, offset_m=50.0),  # past the last point: final bin
    ]
    view = route_view(_rows(0.0, 0.0), SpeedModel(), overnight)

    assert [b.overnight_offset_m for b in view] == [300.0, 50.0]
    assert route_view(_rows(0.0), SpeedModel())[0].overnight_offset_m is None
    assert view[0].to_dict()["counts"] == {"overnight": 1}


# --- density windows ---------------------------------------------------------


def _bins(counts: list[int], category: str = "attraction") -> list[DensityBin]:
    """One bin per kilometre, carrying only the count the rule reads."""
    return [
        DensityBin(from_km=float(index), to_km=float(index + 1), counts={category: count})
        for index, count in enumerate(counts)
    ]


def test_a_window_is_a_run_of_route_not_a_single_bin():
    """A cluster is a stretch a rider rides into, so the shoulder belongs to it.

    The measured case: the route's last two kilometres hold 15 and 178. A bin
    threshold keeps only the second; the window keeps both, which is the
    stretch someone would say the town is.
    """
    counts = [1] * 60 + [15, 178]
    windows = density_windows(_bins(counts), "attraction")

    assert len(windows) == 1
    assert (windows[0].from_km, windows[0].to_km) == (60.0, 62.0)
    assert windows[0].count == 193


def test_the_core_factor_changes_which_windows_are_accepted_never_the_windows():
    """A window is a maximal run at or above the background; the factor tests its peak.

    So ``peak_ratio`` is the highest factor a window survives, and one scan at
    the background carries every setting (D-58).
    """
    counts = [1, 1, 1, 6, 1, 1, 1, 1, 30, 12, 1, 1]
    bins = _bins(counts)
    every = density_scan(bins, "attraction", core_factor=1.0, min_candidates=1)
    assert every is not None
    spans = {(w.from_km, w.to_km): w for w in every.accepted}
    for factor in (1.5, 2.0, 3.0, 5.0, 8.0):
        scan = density_scan(bins, "attraction", core_factor=factor, min_candidates=1)
        assert scan is not None
        for window in scan.accepted:
            assert spans[(window.from_km, window.to_km)].count == window.count
        expected = {key for key, w in spans.items() if w.peak_ratio >= factor}
        assert {(w.from_km, w.to_km) for w in scan.accepted} == expected

    background = sum(counts) / len(counts)
    assert spans[(8.0, 10.0)].peak_ratio == pytest.approx(30 / background)
    assert spans[(3.0, 4.0)].peak_ratio == pytest.approx(6 / background)


# The attraction count per kilometre of ``example/single-day.gpx``, as the
# route-bins artifact of runs/20261103T092105Z-bins-offline holds it. The empty
# kilometres are load-bearing: they are two thirds of the route and they are
# what puts the mean occupied kilometre at 9.7, which is what lets the 15 at
# km 63 join the 178 at km 64 into one stretch.
MEASURED_ATTRACTION_COUNTS = [
    75,
    4,
    1,
    0,
    0,
    1,
    0,
    1,
    0,
    1,
    2,
    0,
    1,
    1,
    2,
    0,
    5,
    6,
    0,
    15,
    7,
    0,
    7,
    5,
    3,
    0,
    1,
    0,
    1,
    0,
    0,
    2,
    1,
    1,
    4,
    3,
    3,
    2,
    5,
    0,
    1,
    11,
    0,
    1,
    4,
    2,
    0,
    1,
    0,
    0,
    6,
    1,
    0,
    0,
    1,
    0,
    14,
    0,
    3,
    1,
    0,
    0,
    7,
    15,
    178,
]


def test_the_core_factor_is_not_load_bearing_over_the_measured_range():
    """Two, three and four all select the same stretches on the measured route.

    That indifference is the property an absolute count per kilometre cannot
    have, and the reason the rule is relative to the route's own scale. The
    two stretches are the two town centres a rider would name.
    """
    bins = _bins(MEASURED_ATTRACTION_COUNTS)
    selected = {
        factor: [
            (window.from_km, window.to_km, window.count)
            for window in density_windows(bins, "attraction", core_factor=factor)
        ]
        for factor in (2.0, 3.0, 4.0)
    }

    assert selected[2.0] == selected[3.0] == selected[4.0]
    assert selected[2.0] == [(0.0, 1.0, 75), (63.0, 65.0, 193)]


def test_a_route_with_no_cluster_promotes_nothing():
    """The failure a purely relative rule would have: noise above a low mean.

    Where the mean occupied kilometre holds 1.5, a kilometre of three clears
    twice the mean. The occupancy bound is what rejects it, and it is stated in
    the unit of the decision rather than picked.
    """
    counts = [1, 2, 1, 3, 1, 2, 1, 1, 2, 1]
    assert density_windows(_bins(counts), "attraction") == []


def test_a_category_never_searched_has_no_density_rather_than_zero():
    """A bin omits a category whose query failed, so absent is unknown."""
    assert density_windows(_bins([75, 1, 178]), "rest") == []


def test_the_score_is_a_weight_per_kilometre_and_per_square_kilometre():
    """Per km2 is what makes two categories comparable: the corridor is 2r wide."""
    window = density_windows(_bins([1] * 10 + [60]), "attraction")[0]

    assert window.span_km == pytest.approx(1.0)
    assert window.per_km == pytest.approx(60.0)
    assert window.per_km2(2500.0) == pytest.approx(12.0)
    assert window.per_km2(0.0) is None


def test_a_weight_changes_the_score_without_changing_its_shape():
    """One museum against sixty wayside crosses, once ranking can tell them apart."""
    bins = _bins([1] * 10 + [60])
    plain = density_windows(bins, "attraction")[0]
    weighted = density_windows(bins, "attraction", weights={10: 0.5})[0]

    assert weighted.count == plain.count == 60
    assert weighted.weight == pytest.approx(30.0)
    assert weighted.per_km == pytest.approx(30.0)


def test_a_non_positive_core_factor_is_refused():
    with pytest.raises(ValueError, match="core_factor"):
        density_windows(_bins([1, 2]), "attraction", core_factor=0.0)


def test_a_scan_keeps_what_the_occupancy_bound_turned_down():
    """A stretch that cleared the core and held too little is a measured result.

    Kept for the reason an unmatched stop keeps its search: a reader who sees
    only the accepted windows cannot tell a route with no centre from a rule
    that came close and said no.
    """
    # Seven kilometres of one candidate each and one of three: the mean over
    # occupied kilometres is 1.25, so the core is 2.5 and the three clears it,
    # while three candidates cannot fill an hour at ten minutes each.
    counts = [1, 1, 1, 1, 1, 1, 1, 3]
    scan = density_scan(_bins(counts), "attraction")

    assert scan is not None
    assert scan.background_per_km == pytest.approx(1.25)
    assert scan.core_per_km == pytest.approx(2.5)
    assert scan.accepted == []
    assert [(window.from_km, window.count) for window in scan.rejected] == [(7.0, 3)]
    # The thin wrapper returns only what was accepted, which is why the scan
    # exists for a caller that has to write down the whole answer.
    assert density_windows(_bins(counts), "attraction") == []


def test_a_scan_of_a_category_never_counted_is_none_not_empty():
    """None says unknown; an empty accepted list says searched and nothing found."""
    assert density_scan(_bins([75, 1, 178]), "rest") is None

    searched = density_scan(_bins([1, 2, 1, 2]), "attraction")
    assert searched is not None
    assert searched.accepted == []


def test_a_scan_scores_every_bin_not_only_the_selected_ones():
    """The selection is a filter; the scan keeps the table it filtered.

    A reader given only the chosen windows cannot check the choice without
    redoing its arithmetic, which is not review.
    """
    counts = [1, 1, 1, 1, 1, 1, 1, 20, 1, 1]
    scan = density_scan(_bins(counts), "attraction")

    assert scan is not None
    assert len(scan.bins) == len(counts)
    roles = [b.role for b in scan.bins]
    assert roles.count("core") == 1
    assert roles[7] == "core"
    assert scan.bins[7].window == 1
    assert scan.bins[7].ratio_to_background == pytest.approx(20 / scan.background_per_km)
    # A kilometre below the background belongs to no window and says so.
    assert scan.bins[0].role == "below"
    assert scan.bins[0].window is None


def test_a_bin_with_no_count_for_the_category_is_unknown_not_below():
    """A bin omits a category whose query failed, and absence is not a low score."""
    # Enough quiet kilometres that the busy one clears twice the background:
    # with only two counted bins the larger would dominate the mean it is
    # compared against, and nothing could ever be a core.
    bins = [
        DensityBin(from_km=0.0, to_km=1.0, counts={"attraction": 40}),
        DensityBin(from_km=1.0, to_km=2.0, counts={}),
        *(
            DensityBin(from_km=float(km), to_km=float(km + 1), counts={"attraction": 1})
            for km in range(2, 10)
        ),
    ]
    scan = density_scan(bins, "attraction")

    assert scan is not None
    assert [b.role for b in scan.bins[:3]] == ["core", "unknown", "below"]
    assert scan.bins[1].count is None
    assert scan.bins[1].per_km is None
    assert scan.bins[1].ratio_to_background is None


def test_a_window_bounded_by_an_uncounted_kilometre_records_it():
    """F6: unknown bounds the window, and the window says which kilometre.

    The uncounted kilometre splits one stretch into two: it cannot seed a core
    and cannot extend a window, because neither test can be answered about it.
    What it must not do is pass silently, which would make each half's count
    read as a measurement over the whole stretch.
    """
    bins = [
        *(
            DensityBin(from_km=float(km), to_km=float(km + 1), counts={"attraction": 40})
            for km in (0, 1)
        ),
        DensityBin(from_km=2.0, to_km=3.0, counts={}),
        *(
            DensityBin(from_km=float(km), to_km=float(km + 1), counts={"attraction": 40})
            for km in (3, 4)
        ),
        *(
            DensityBin(from_km=float(km), to_km=float(km + 1), counts={"attraction": 1})
            for km in range(5, 20)
        ),
    ]
    scan = density_scan(bins, "attraction")

    assert scan is not None
    first, second = scan.accepted
    assert (first.from_km, first.to_km) == (0.0, 2.0)
    assert (second.from_km, second.to_km) == (3.0, 5.0)
    # Each is bounded by the one kilometre nobody counted, and says so.
    assert first.unknown_km == ((2.0, 3.0),)
    assert second.unknown_km == ((2.0, 3.0),)
    assert not first.span_measured and not second.span_measured
    # The count is over counted kilometres only: the unknown one adds no zero.
    assert first.count == second.count == 80


def test_a_window_whose_boundaries_were_counted_is_measured():
    """The negative: a stretch the route itself thins out around states nothing."""
    window = density_windows(_bins([1] * 10 + [60] + [1] * 5), "attraction")[0]

    assert window.unknown_km == ()
    assert window.span_measured


def test_a_short_final_bin_reports_its_own_density():
    """per_km divides by the bin's own length, so a part-kilometre is not read as one."""
    bins = [
        DensityBin(from_km=0.0, to_km=1.0, counts={"attraction": 10}),
        DensityBin(from_km=1.0, to_km=1.5, counts={"attraction": 10}),
    ]
    scan = density_scan(bins, "attraction")

    assert scan is not None
    assert scan.bins[0].per_km == pytest.approx(10.0)
    assert scan.bins[1].per_km == pytest.approx(20.0)
    # The threshold, however, is still compared against the raw count: both
    # bins carry 10 and both score the same ratio. That is the inconsistency
    # the per-bin table exposes, pinned here so a fix is a deliberate change.
    assert scan.bins[0].ratio_to_background == scan.bins[1].ratio_to_background


# --- service stretches (D-67) -----------------------------------


def _service_bins(food: dict[int, int], length_km: int, missing: frozenset = frozenset()):
    from gpx_to_trip.types.route import DensityBin

    return [
        DensityBin(
            from_km=float(km),
            to_km=float(km + 1),
            counts={
                **({"food": food.get(km, 0)} if km not in missing else {}),
                "water": 0,
            },
        )
        for km in range(length_km)
    ]


def test_a_service_stretch_spans_short_empty_runs_and_breaks_at_long_ones():
    """'km 0-30: 4 shops; km 30-64: none' -- two villages close together are one stretch."""
    from gpx_to_trip.route_table import service_stretches

    bins = _service_bins({1: 2, 4: 2, 20: 1}, 30)
    stretches = service_stretches(bins, ["food", "water"], break_km=5.0)

    assert [(s.from_km, s.to_km, s.served) for s in stretches] == [
        (0.0, 5.0, True),
        (5.0, 20.0, False),
        (20.0, 21.0, True),
        (21.0, 30.0, False),
    ]
    assert stretches[0].counts == {"food": 4, "water": 0}
    assert stretches[1].length_km == 15.0


def test_a_stretch_with_a_bin_never_counted_says_which_category_is_unknown():
    from gpx_to_trip.route_table import service_stretches

    bins = _service_bins({0: 1}, 10, missing=frozenset({7}))
    stretches = service_stretches(bins, ["food", "water"])

    assert stretches[-1].unknown == ("food",)
    assert stretches[0].unknown == ()


def _view(length_km: int, overnight: dict[int, int] | None = None, ascent=10.0) -> list[ViewBin]:
    """One bin per kilometre; ``overnight`` maps a bin's start km to its candidates."""
    overnight = overnight or {}
    return [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=ascent(km) if callable(ascent) else ascent,
            counts={"overnight": overnight.get(km, 0)},
            riding_min=3.0,
            overnight_offset_m=200.0 if overnight.get(km) else None,
        )
        for km in range(length_km)
    ]


def test_an_area_is_a_run_of_adjacent_bins_with_overnight_candidates():
    areas = overnight_areas(_view(10, {2: 1, 3: 4, 7: 2}))

    assert [(a.from_km, a.to_km, a.candidates, a.isolated) for a in areas] == [
        (2.0, 4.0, 5, False),
        (7.0, 8.0, 2, True),
    ]
    assert areas[0].night_offset_m == 200.0
    # The night is the bin with the most candidates; with no pass, nothing names it.
    assert areas[0].night_km == 4.0
    assert (areas[0].area_id, areas[0].name, areas[0].label) == ("area-km2", None, "km 2-4")


def _settlement(at_km: float, name: str, place: str, osm_id: int, offset_m: float = 100.0):
    return _place(at_km, "settlement", osm_id, name=name, tags={"place": place}, offset_m=offset_m)


def test_an_area_is_cut_between_two_towns_or_villages_at_the_emptiest_bin_between_them():
    # One run, km 0-9: a town at km 1.5, a village at km 7.5; km 4-5 holds one candidate.
    view = _view(12, {0: 3, 1: 5, 2: 2, 3: 2, 4: 1, 5: 2, 6: 3, 7: 4, 8: 2})
    places = [
        _settlement(1.5, "Szczawnica", "town", 1),
        _settlement(7.5, "Krościenko", "village", 2),
        _settlement(3.2, "Hamlet", "hamlet", 3),
        _place(2.5, "food", 10),
        _place(8.1, "food", 11),
        _place(5.5, "attraction", 12),
    ]

    areas = overnight_areas(view, places)

    assert [(a.from_km, a.to_km, a.name, a.named_by) for a in areas] == [
        (0.0, 5.0, "Szczawnica", "inside"),
        (5.0, 9.0, "Krościenko", "inside"),
    ]
    assert [a.settlement_rank for a in areas] == ["town", "village"]
    assert [a.mapped for a in areas] == [
        {"food": 1, "supplies": 0, "attraction": 0},
        {"food": 1, "supplies": 0, "attraction": 1},
    ]
    assert [a.night_km for a in areas] == [2.0, 8.0]


def test_two_settlements_in_adjacent_bins_are_cut_at_their_boundary():
    view = _view(5, {1: 1, 2: 1})
    places = [_settlement(1.4, "A", "village", 1), _settlement(2.6, "B", "village", 2)]

    areas = overnight_areas(view, places)

    assert [(a.from_km, a.to_km, a.name) for a in areas] == [(1.0, 2.0, "A"), (2.0, 3.0, "B")]


def test_an_area_holding_no_town_or_village_is_named_near_the_nearest():
    view = _view(10, {5: 2})
    places = [
        _settlement(1.0, "Far", "town", 1),
        _settlement(7.0, "Gródek", "village", 2, offset_m=300.0),
        _settlement(5.5, "Hamlet", "hamlet", 3),
    ]

    (area,) = overnight_areas(view, places)

    assert (area.name, area.named_by, area.settlement_rank) == ("Gródek", "nearest", "village")
    assert area.name_distance_km == pytest.approx(1.0, abs=0.05)
    assert area.label == "near Gródek"
