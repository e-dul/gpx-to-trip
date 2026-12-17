"""The cut and the funnels' triggers (D-78); the order is test_ranking_order, the reading test_ranking_selection."""

from __future__ import annotations

from helpers.place_helpers import _place
from helpers.ranking_helpers import _day, _meal, _plan, _rank, _sights

from gpx_to_trip.models.research_plan import ResearchCandidate
from gpx_to_trip.models.stops import (
    NearestCandidate,
    PlannedStop,
    StopPlacement,
    StopSearch,
    StretchBackups,
)
from gpx_to_trip.ranking.cut import rank_candidates
from gpx_to_trip.ranking.selection import (
    apply_ranking,
)


def test_stage_one_cuts_by_name_and_never_by_minor_kind():
    """No offset cuts a place: the category radius is the one bound (D-86).

    A minor kind in the pass is one the rider asked for, so it ranks (D-84).
    """
    places = [
        _place(5.0, "attraction", 1, name="Zamek"),
        _place(6.0, "attraction", 2, name="Far palace", offset_m=650.0),
        _place(7.0, "attraction", 3, name="Krzyż", tags={"historic": "wayside_cross"}),
        _place(8.0, "attraction", 4, name=None, tags={"tourism": "viewpoint"}),
        _place(9.0, "attraction", 5, name="Very far", offset_m=1500.0),
    ]
    topic = _sights(_rank(places))

    assert {p.ref for p in topic.ranked()} == {"node/1", "node/2", "node/3", "node/5"}
    assert topic.cut_counts == {"unnamed": 1}
    # Cut is not deleted: every place stays in the document with its reason.
    assert {p.ref: p.cut for p in topic.places}["node/4"] == "unnamed"


def test_a_declined_place_is_cut_under_its_own_reason_and_offered_nowhere():
    """Ranking v2, on a request declining Grób, still listed it at rank 3 (D-67)."""
    places = [
        _place(5.0, "attraction", 1, name="Zamek"),
        _place(6.0, "attraction", 2, name="Grób"),
        _place(7.0, "attraction", 3, name=None, tags={"tourism": "viewpoint"}),
        _place(8.0, "attraction", 4, name="Pałac"),
    ]
    ranking = _rank(places, declined=["node/2", "node/3"])
    topic = _sights(ranking)

    assert [p.ref for p in topic.ranked()] == ["node/1", "node/4"]
    assert topic.cut_counts == {"declined": 2}
    assert {p.ref: p.cut for p in topic.places}["node/3"] == "declined"
    assert ranking.pass_by == []


def test_a_place_after_a_declined_one_is_no_departure():
    """Route 2: ranks 11 and 12 were reported, taken only because three were declined."""
    places = [
        _place(5.0, "attraction", 1, name="Zamek"),
        _place(6.0, "attraction", 2, name="Grób"),
        _place(7.0, "attraction", 3, name="Pałac"),
    ]
    ranking = _rank(places, quotas={"research-sights": 3}, declined=["node/2"])
    plan = _plan(
        ResearchCandidate(osm_type="node", osm_id=1), ResearchCandidate(osm_type="node", osm_id=3)
    )

    _, issues = apply_ranking(plan, ranking, "r")

    assert issues == []


def test_an_unnamed_service_stays_and_ranks_below_a_named_one():
    places = [
        _place(10.0, "water", 1, name=None, tags={"amenity": "drinking_water"}),
        _place(10.2, "food", 2, name="Bar"),
    ]
    services = _rank(places).topic("research-services")

    assert [p.ref for p in services.ranked()] == ["node/2", "node/1"]
    assert services.cut_counts == {}


def _services(ranking):
    return ranking.topic("research-services")


def _backup(at_km: float, osm_id: int, category: str = "supplies") -> NearestCandidate:
    return NearestCandidate(
        category=category,
        at_km=at_km,
        delta_km=0.0,
        offset_m=50.0,
        osm_type="node",
        osm_id=osm_id,
    )


def test_the_meal_ranks_first_then_each_stretchs_sole_backup_then_the_spread():
    places = [
        _place(5.0, "supplies", 1, name="Sklep A"),
        _place(31.0, "food", 2, name="Bar"),
        _place(45.0, "supplies", 3, name="Sklep B"),
        _place(48.0, "supplies", 4, name="Sklep C"),
    ]
    day = _day(
        [_meal(31.0, "node/2")],
        [
            StretchBackups(from_km=0.0, to_km=31.0, found=1, places=[_backup(5.0, 1)]),
            StretchBackups(
                from_km=31.0, to_km=60.0, found=2, places=[_backup(45.0, 3), _backup(48.0, 4)]
            ),
        ],
    )
    services = _services(_rank(places, selected=day))

    assert [(p.ref, p.trigger) for p in services.ranked()] == [
        ("node/2", "meal"),
        ("node/1", "sole_backup"),
        ("node/3", "spread"),
        ("node/4", "spread"),
    ]
    # A stretch with two options turns on neither; one with one turns on it.
    assert [(t.from_km, t.found) for t in services.thin_stretches] == [(0.0, 1)]


def test_a_stretch_with_no_backup_is_reported_with_nothing_to_research():
    places = [_place(31.0, "food", 2, name="Bar")]
    day = _day([], [StretchBackups(from_km=0.0, to_km=60.0, found=0)])

    services = _services(_rank(places, selected=day))

    assert [(t.from_km, t.to_km, t.found) for t in services.thin_stretches] == [(0.0, 60.0, 0)]
    assert [p.trigger for p in services.ranked()] == ["spread"]


def test_a_meal_that_stayed_a_position_takes_the_best_food_in_its_window():
    """The meal's search window bounds it; a shop of supplies is not a meal."""
    places = [
        _place(28.0, "supplies", 1, name="Sklep"),
        _place(29.0, "food", 2, name="Bar", offset_m=300.0),
        _place(33.0, "food", 3, name="Restauracja", offset_m=100.0),
        _place(45.0, "food", 4, name="Far bar", offset_m=10.0),
    ]
    search = StopSearch(categories=["food"], window_km=[26.0, 36.0])
    day = _day([_meal(31.0, search=search)], [])

    services = _services(_rank(places, selected=day))

    assert (services.ranked()[0].ref, services.ranked()[0].trigger) == ("node/3", "meal")


def test_a_merged_stop_holding_the_meal_is_the_meal():
    places = [_place(20.0, "food", 2, name="Bar")]
    stop = PlannedStop(
        name="Lake",
        kind="attraction",
        at_km=20.0,
        purposes=["attraction", "meal"],
        placement=StopPlacement(placed_by="decision", place_ref="node/2"),
    )

    services = _services(_rank(places, selected=_day([stop], [])))

    assert services.ranked()[0].trigger == "meal"


def test_a_meal_folded_into_a_place_serving_no_meal_looks_in_its_merge_window():
    """The rider's lake took the meal (D-85): research checks the food beside it."""
    places = [
        _place(20.0, "attraction", 1, name="Jezioro"),
        _place(23.0, "food", 2, name="Bar"),
        _place(30.0, "food", 3, name="Far bar", offset_m=10.0),
    ]
    lake = PlannedStop(
        name="Jezioro",
        kind="attraction",
        at_km=20.0,
        purposes=["attraction", "meal"],
        placement=StopPlacement(placed_by="decision", place_ref="node/1"),
    )

    within = _services(_rank(places, selected=_day([lake], []), meal_window_km=5.0))
    unknown = _services(_rank(places, selected=_day([lake], [])))

    assert (within.ranked()[0].ref, within.ranked()[0].trigger) == ("node/2", "meal")
    assert all(p.trigger == "spread" for p in unknown.ranked())


def test_without_a_selected_day_nothing_is_triggered():
    places = [_place(5.0, "supplies", 1, name="Sklep A")]

    services = _services(_rank(places))

    assert [p.trigger for p in services.ranked()] == ["spread"]
    assert services.thin_stretches == []


def test_a_shop_ranks_before_a_tap_inside_a_span():
    places = [
        _place(5.0, "water", 1, name="Źródło", offset_m=10.0),
        _place(6.0, "food", 2, name="Bar", offset_m=300.0),
    ]
    services = _services(_rank(places, quotas={"research-services": 1}))

    assert [p.ref for p in services.ranked()] == ["node/2", "node/1"]


def test_places_to_see_carry_no_trigger():
    places = [_place(5.0, "attraction", 1, name="Zamek")]
    ranking = _rank(places, selected=_day([_meal(5.0)], []))

    assert _sights(ranking).ranked()[0].trigger is None
    assert _sights(ranking).thin_stretches == []


def _stop(name, at_km, resolution, place_ref=None, candidate_id="stop-x"):
    return PlannedStop(
        name=name,
        kind="attraction",
        duration_min=30.0,
        at_km=at_km,
        candidate_id=candidate_id,
        resolution=resolution,
        placement=StopPlacement(placed_by="decision", place_ref=place_ref) if place_ref else None,
    )


def test_the_riders_stops_head_the_topic_in_route_order_with_the_rider_trigger():
    """The rider's fortress ranked 103 of 164 (D-78)."""
    places = [
        _place(5.0, "attraction", 1, name="Zamek", tags={"wikipedia": "pl:Zamek"}),
        _place(15.0, "attraction", 2, name="Twierdza", offset_m=40.0),
        _place(35.0, "natural", 3, name="Przełęcz"),
        _place(45.0, "attraction", 4, name="Pałac", tags={"wikidata": "Q9"}),
    ]
    day = _day(
        [
            _stop("Przełęcz", 35.0, "place", "node/3", candidate_id="stop-b"),
            _stop("Twierdza", 15.0, "place", "node/2", candidate_id="stop-a"),
            PlannedStop(name="Rest", kind="rest", at_km=5.0),  # no request line: no lift
        ]
    )
    topic = _sights(_rank(places, selected=day, quotas={"research-sights": 2}, to_km=60.0))

    ranked = topic.ranked()
    assert [p.ref for p in ranked][:2] == ["node/2", "node/3"]
    assert [p.trigger for p in ranked] == ["rider", "rider", None, None]


def test_a_stop_at_a_place_lifts_that_place_and_never_the_cluster_that_absorbed_it():
    sparse = [_place(float(km) + 0.5, "attraction", km, name=f"S{km}") for km in (10, 20, 30, 40)]
    centre = [
        _place(55.1 + i * 0.1, "attraction", 100 + i, name=f"Tower {i}", offset_m=5.0)
        for i in range(5)
    ]
    day = _day([_stop("Tower 4", 55.5, "place", "node/104")])
    topic = _sights(_rank([*sparse, *centre], selected=day))

    cluster = topic.clusters[0]
    assert topic.ranked()[0].ref == "node/104"
    assert topic.ranked()[0].trigger == "rider"
    # The cluster keeps its own entry, and the member is not counted twice.
    assert cluster.representative in {p.ref for p in topic.ranked()}
    assert len([p for p in topic.ranked() if p.ref == "node/104"]) == 1


def test_a_stop_at_a_position_inside_a_cluster_lifts_the_cluster_and_outside_lifts_nothing():
    sparse = [_place(float(km) + 0.5, "attraction", km, name=f"S{km}") for km in (10, 20, 30, 40)]
    centre = [
        _place(55.1 + i * 0.1, "attraction", 100 + i, name=f"Tower {i}", offset_m=5.0)
        for i in range(5)
    ]
    inside = _day([_stop("Old town", 55.5, "position")])
    outside = _day([_stop("A field", 12.0, "position")])

    lifted = _sights(_rank([*sparse, *centre], selected=inside))
    assert lifted.ranked()[0].ref == lifted.clusters[0].representative
    assert lifted.ranked()[0].trigger == "rider"
    untouched = _sights(_rank([*sparse, *centre], selected=outside))
    assert all(p.trigger is None for p in untouched.ranked())


def test_a_place_the_cut_keeps_out_stays_cut_where_the_rider_names_it():
    places = [
        _place(5.0, "attraction", 1, name="Zamek"),
        _place(15.0, "attraction", 2, name=None, tags={"tourism": "viewpoint"}),
    ]
    day = _day([_stop("Viewpoint", 15.0, "place", "node/2")])
    topic = _sights(_rank(places, selected=day))

    assert {p.ref: p.cut for p in topic.places}["node/2"] == "unnamed"
    assert [p.ref for p in topic.ranked()] == ["node/1"]


def test_the_planners_candidates_are_counted_past_the_riders_lifted_entries():
    """The departure count leaves the lifted entries out, or the planner draws false departures."""
    places = [
        _place(5.0, "attraction", 1, name="Zamek", tags={"wikipedia": "pl:Zamek"}),
        _place(25.0, "attraction", 2, name="Twierdza", offset_m=40.0),
        _place(26.0, "attraction", 3, name="Pałac", tags={"wikidata": "Q9"}),
    ]
    day = _day([_stop("Twierdza", 25.0, "place", "node/2")])
    ranking = _rank(places, selected=day, quotas={"research-sights": 2})
    plan = _plan(
        ResearchCandidate(osm_type="node", osm_id=2, selected_by="rider"),
        ResearchCandidate(osm_type="node", osm_id=1),
        ResearchCandidate(osm_type="node", osm_id=3),
    )

    _, issues = apply_ranking(plan, ranking, "r")

    assert issues == []


def test_a_riders_stop_at_a_service_heads_the_services_before_the_meal_trigger():
    """Route 2: the rider's meal at Rabat ranks as the rider's, and research takes it."""
    places = [
        _place(5.0, "supplies", 1, name="Sklep"),
        _place(31.0, "food", 2, name="Rabat"),
    ]
    meal = _meal(31.0, "node/2", candidate_id="stop-rabat", resolution="place")
    services = _services(_rank(places, selected=_day([meal], [])))

    assert [(p.ref, p.trigger) for p in services.ranked()] == [
        ("node/2", "rider"),
        ("node/1", "spread"),
    ]


def test_a_nights_area_is_ranked_as_the_arriving_days_evening():
    """D-107, D-109: a sight past the night's km is day 1's evening, offered once;
    day 2 lists it cut as the evening before (a recorded run: Zamek Bąkowiec,
    km 71.8, day 2's rank 1 in Lgotka's area, km 69-73, night at km 71)."""
    from gpx_to_trip.models.stages import StageArea

    lgotka = StageArea(
        area_id="area-km69", from_km=69.0, to_km=73.0, night_km=71.0, candidates=1, isolated=True
    )
    castle = _place(71.8, "attraction", 7, name="Zamek Bąkowiec")
    further = _place(90.0, "attraction", 8, name="Ruiny")
    places = [castle, further]

    day_1 = _sights(_rank(places, to_km=71.0, areas=(None, lgotka, False)))
    day_2 = rank_candidates(
        places,
        {"attraction": ["osm-attraction-1"]},
        day=2,
        from_km=71.0,
        to_km=124.0,
        quotas={"research-sights": 3, "research-services": 2},
        places_path="places/places-001.json",
        areas=(lgotka, None, False),
    ).topic("research-sights")

    assert day_1.place("node/7").rank == 1
    assert day_1.place("node/8") is None
    assert day_2.place("node/7").cut == "evening_before"
    assert day_2.place("node/7").rank is None
    assert day_2.cut_counts == {"evening_before": 1}
    assert day_2.place("node/8").rank == 1
