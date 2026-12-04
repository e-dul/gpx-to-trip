"""The cut and the order (D-78)."""

from __future__ import annotations

from helpers.place_helpers import _place

from gpx_to_trip.models import (
    DayPlan,
    NearestCandidate,
    PlannedStop,
    ResearchCandidate,
    ResearchPlan,
    ResearchTopic,
    RouteInterval,
    StopPlacement,
    StopSearch,
    StretchBackups,
)
from gpx_to_trip.ranking import (
    apply_ranking,
    interval_km,
    query_ranking,
    rank_candidates,
)


def _rank(places, quotas=None, priority=(), to_km=60.0, **kwargs):
    return rank_candidates(
        places,
        {"attraction": ["osm-attraction-1"], "natural": ["osm-natural-1"], "food": ["osm-food-1"]},
        day=1,
        from_km=0.0,
        to_km=to_km,
        quotas=quotas or {"research-sights": 3, "research-services": 2},
        budget="default",
        places_path="places/places-001.json",
        priority=priority,
        **kwargs,
    )


def _sights(ranking):
    return ranking.topic("research-sights")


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


def test_the_riders_priority_orders_and_does_not_exclude():
    places = [
        _place(10.0, "attraction", 1, name="Ruin", offset_m=10.0),
        _place(11.0, "natural", 2, name="Lake", offset_m=300.0),
    ]
    topic = _sights(_rank(places, quotas={"research-sights": 1}, priority=["natural"]))

    assert [p.ref for p in topic.ranked()] == ["node/2", "node/1"]


def test_spread_fills_equal_spans_round_robin():
    # Three spans of 20 km; two candidates in the first span, one in the last.
    places = [
        _place(2.0, "attraction", 1, name="A", offset_m=10.0),
        _place(3.0, "attraction", 2, name="B", offset_m=20.0),
        _place(50.0, "attraction", 3, name="C", offset_m=400.0),
    ]
    topic = _sights(_rank(places))

    assert [p.ref for p in topic.ranked()] == ["node/1", "node/3", "node/2"]
    assert [p.span for p in topic.ranked()] == [0, 2, 0]


def test_a_dense_run_of_kilometres_is_one_cluster_ranked_once():
    sparse = [_place(float(km) + 0.5, "attraction", km, name=f"S{km}") for km in (10, 20, 30, 40)]
    centre = [_place(55.1 + i * 0.1, "attraction", 100 + i, name=f"Old town {i}") for i in range(8)]
    centre += [
        _place(55.2, "attraction", 200 + i, name=None, tags={"historic": "wayside_shrine"})
        for i in range(4)
    ]
    topic = _sights(_rank([*sparse, *centre]))

    assert len(topic.clusters) == 1
    cluster = topic.clusters[0]
    assert cluster.from_km == 55.0
    # The density counts the cut places too; the members are what the cut kept.
    assert cluster.count == 12
    assert len(cluster.members) == 8
    ranked = topic.ranked()
    assert sum(1 for p in ranked if p.cluster == cluster.id) == 1
    assert cluster.representative in {p.ref for p in ranked}


def test_the_pass_by_list_is_a_handful_of_unnamed_views_spread_over_the_day():
    views = [
        _place(float(km), "attraction", km, name=None, tags={"tourism": "viewpoint"})
        for km in range(1, 60, 3)
    ]
    ranking = _rank(views)

    # At most five per day (D-78): stated, so a changed allowance fails here.
    assert len(views) == 20
    assert len(ranking.pass_by) == 5
    assert ranking.pass_by_omitted == 15


def _plan(*candidates, worker="research-sights") -> ResearchPlan:
    return ResearchPlan(
        day=1,
        from_km=0.0,
        to_km=60.0,
        topics=[
            ResearchTopic(
                name="sights",
                worker=worker,
                depth="deep",
                claims=["identity"],
                candidates=list(candidates),
            )
        ],
    )


def test_a_plan_with_no_ranking_is_refused():
    _, issues = apply_ranking(_plan(), None, None)

    assert [i.code for i in issues] == ["research_plan_without_ranking"]
    assert issues[0].severity == "error"


def test_a_plan_names_its_ranking_and_ranks_its_candidates():
    ranking = _rank([_place(5.0, "attraction", 1, name="Zamek")])

    plan, issues = apply_ranking(
        _plan(ResearchCandidate(osm_type="node", osm_id=1)), ranking, "places/ranking-v1.json"
    )

    assert plan.ranking == "places/ranking-v1.json"
    assert plan.ranking_version == ranking.version
    assert plan.topics[0].candidates[0].rank == 1
    assert issues == []


def test_a_departure_without_a_note_is_reported_and_with_one_is_not():
    ranking = _rank(
        [
            _place(5.0, "attraction", 1, name="Zamek"),
            _place(6.0, "attraction", 2, name=None, tags={"historic": "memorial"}),
        ]
    )
    cut = ResearchCandidate(osm_type="node", osm_id=2)

    _, issues = apply_ranking(_plan(cut), ranking, "r")
    # An unnamed place is also unsearchable, reported beside the departure.
    unexplained = next(i for i in issues if i.code == "research_departure_unexplained")
    assert unexplained.detail["departures"][0]["departure"] == "cut: unnamed"

    noted = cut.model_copy(update={"note": "The rider asked about war memorials."})
    _, issues = apply_ranking(_plan(noted), ranking, "r")
    assert "research_departure_unexplained" not in [i.code for i in issues]
    assert "research_departures" in [i.code for i in issues]


def test_skipping_a_higher_rank_is_a_departure_and_a_riders_candidate_is_not():
    ranking = _rank(
        [_place(5.0, "attraction", 1, name="A"), _place(6.0, "attraction", 2, name="B")],
        quotas={"research-sights": 1},
    )
    second = ResearchCandidate(osm_type="node", osm_id=2)

    _, issues = apply_ranking(_plan(second), ranking, "r")
    assert issues[0].detail["departures"][0]["departure"].startswith("rank 2")

    rider = second.model_copy(update={"selected_by": "rider"})
    _, issues = apply_ranking(_plan(rider), ranking, "r")
    assert issues == []


def test_a_ranking_of_another_day_is_refused():
    ranking = _rank([]).model_copy(update={"day": 2})

    _, issues = apply_ranking(_plan(), ranking, "r")

    assert [i.code for i in issues] == ["research_ranking_other_day"]


def test_a_clusters_representative_is_a_member_stage_three_can_fetch():
    sparse = [_place(float(km) + 0.5, "attraction", km, name=f"S{km}") for km in (10, 20, 30, 40)]
    centre = [
        _place(55.1 + i * 0.1, "attraction", 100 + i, name=f"Tower {i}", offset_m=5.0)
        for i in range(5)
    ]
    castle = _place(
        55.5, "attraction", 300, name="Zamek", offset_m=220.0, tags={"wikipedia": "pl:Zamek"}
    )
    topic = _sights(_rank([*sparse, *centre, castle]))

    assert topic.clusters[0].representative == "node/300"


def _sparse():
    return [_place(float(km) + 0.5, "attraction", km, name=f"S{km}") for km in (10, 20, 30, 40)]


def test_places_off_the_track_cluster_like_any_other():
    """Discovery's radius is the one bound (D-86): an offset cuts nothing, here too."""
    far = [
        _place(55.1 + i * 0.05, "natural", 500 + i, name=f"Hill {i}", offset_m=2000.0)
        for i in range(12)
    ]
    topic = _sights(_rank([*_sparse(), *far]))

    assert [c.id for c in topic.clusters] == ["cluster-km-55-56"]


def test_a_dense_kilometre_with_one_kept_member_is_no_cluster_and_is_reported():
    ponds = [_place(55.1 + i * 0.05, "natural", 600 + i, name=None) for i in range(10)]
    lake = _place(55.5, "natural", 700, name="Jezioro")
    topic = _sights(_rank([*_sparse(), *ponds, lake]))

    assert topic.clusters == []
    reported = {b.km: b for b in topic.cluster_bins}
    assert reported[55.0].dense and reported[55.0].too_few_members
    assert (reported[55.0].in_reach, reported[55.0].kept) == (11, 1)
    assert topic.cluster_threshold == 3.0


# --- funnel B: where the selected day turns on a service (D-88) -------------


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


def _day(stops=(), backups=None) -> DayPlan:
    return DayPlan(
        day=1, start_km=0.0, end_km=60.0, distance_km=60.0, stops=list(stops), backups=backups
    )


def _meal(at_km: float, place_ref: str | None = None, **extra) -> PlannedStop:
    return PlannedStop(
        name="Meal",
        kind="meal",
        duration_min=30.0,
        at_km=at_km,
        placement=StopPlacement(placed_by="effort", place_ref=place_ref) if place_ref else None,
        **extra,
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


def test_a_rhythm_in_minutes_is_turned_into_km_at_the_riders_speed():
    every, speed = interval_km(RouteInterval(minutes=30), 20.0)
    assert (every, speed) == (10.0, 20.0)
    every, speed = interval_km(RouteInterval(minutes=60), None)
    assert (every, speed) == (16.0, 16.0)
    assert interval_km(RouteInterval(km=25), 20.0) == (25, None)


def test_places_to_see_carry_no_trigger():
    places = [_place(5.0, "attraction", 1, name="Zamek")]
    ranking = _rank(places, selected=_day([_meal(5.0)], []))

    assert _sights(ranking).ranked()[0].trigger is None
    assert _sights(ranking).thin_stretches == []


# --- the stored ranking, queried (D-94) --------------------------------------


def _clustered():
    sparse = [_place(float(km) + 0.5, "attraction", km, name=f"S{km}") for km in (10, 20, 30, 40)]
    centre = [_place(55.1 + i * 0.1, "attraction", 100 + i, name=f"Old town {i}") for i in range(8)]
    centre += [
        _place(55.2, "attraction", 200 + i, name=None, tags={"historic": "wayside_shrine"})
        for i in range(4)
    ]
    return _rank([*sparse, *centre])


def test_a_ranking_page_lists_the_order_from_a_rank_and_names_the_next():
    ranking = _clustered()
    ranked = _sights(ranking).ranked()

    (topic,) = query_ranking(ranking, topic="research-sights", from_rank=2, limit=2).topics

    assert [e["rank"] for e in topic["entries"]] == [2, 3]
    assert topic["next_rank"] == 4
    assert topic["ranked"] == len(ranked)
    assert {e["standing"] for e in topic["entries"]} == {"ranked"}


def test_a_name_the_order_does_not_hold_says_who_stands_for_it():
    ranking = _clustered()
    cluster = _sights(ranking).clusters[0]
    absorbed = next(m for m in cluster.members if m != cluster.representative)
    name = _sights(ranking).place(absorbed).name

    (topic,) = query_ranking(ranking, topic="research-sights", name=name.upper()).topics

    (entry,) = topic["entries"]
    assert entry["standing"] == "absorbed"
    assert entry["rank"] is None
    assert entry["represented_by"]["ref"] == cluster.representative
    assert topic["next_rank"] is None


def test_a_ref_finds_a_cut_entry_with_its_reason():
    ranking = _clustered()

    (topic,) = query_ranking(ranking, topic="research-sights", refs=["node/200"]).topics

    (entry,) = topic["entries"]
    assert (entry["standing"], entry["cut"]) == ("cut", "unnamed")


def test_a_ranking_names_a_day_without_backups_and_a_stretch_whose_backups_found_none():
    from gpx_to_trip.ranking import ranking_issues

    bare = _day([_meal(31.0)])
    empty = _day([_meal(31.0)], [StretchBackups(from_km=0.0, to_km=31.0, found=0, places=[])])

    (without,) = ranking_issues(bare, _rank([], selected=bare))
    (stretch,) = ranking_issues(empty, _rank([], selected=empty))

    assert (without.code, without.severity) == ("ranking_without_backups", "warning")
    assert (stretch.code, stretch.severity) == ("stretch_without_backups", "info")
    assert stretch.detail["stretches"][0]["to_km"] == 31.0


def test_a_ranked_day_is_one_the_variant_has_and_a_query_names_a_topic_it_holds():
    import pytest

    from gpx_to_trip.models import StageVariant
    from gpx_to_trip.ranking import query_checks, ranked_day
    from gpx_to_trip.result import Refusal

    variant = StageVariant(
        variant_id="v",
        day_count=1,
        strategies=["balanced"],
        days=[_day()],
        day_characteristics=[],
        meets_hard_limits=True,
    )
    ranking = _rank([])

    assert ranked_day(variant, 1).day == 1
    with pytest.raises(Refusal) as missing:
        ranked_day(variant, 2)
    assert missing.value.code == "ranking_day_not_selected"
    query_checks(ranking, "research-sights", 1)
    with pytest.raises(Refusal) as topic:
        query_checks(ranking, "research-castles", 1)
    assert topic.value.code == "unknown_topic"
    with pytest.raises(Refusal) as rank:
        query_checks(ranking, None, 0)
    assert rank.value.code == "from_rank_invalid"


# --- the starting-point band, the rider's lift, the representative ---


def test_a_place_research_can_start_from_ranks_before_any_without_one():
    """D-78: a span's only place no longer outranks a denser span's best (Grób, rank 3 of 77)."""
    places = [
        # Span 0 holds one place with no page; span 1 two places with one.
        _place(5.0, "attraction", 1, name="Grób", offset_m=10.0),
        _place(25.0, "attraction", 2, name="Zamek", tags={"wikipedia": "pl:Zamek"}),
        _place(26.0, "attraction", 3, name="Pałac", tags={"wikidata": "Q1"}),
        _place(27.0, "attraction", 4, name="Dwór", tags={"website": "https://example.org"}),
    ]
    topic = _sights(_rank(places, quotas={"research-sights": 2}, to_km=30.0))

    assert [p.ref for p in topic.ranked()] == ["node/2", "node/3", "node/1", "node/4"]


def test_the_riders_interest_is_a_group_of_its_own_and_the_band_runs_inside_it():
    places = [
        _place(5.0, "attraction", 1, name="Zamek", tags={"wikipedia": "pl:Zamek"}),
        _place(25.0, "natural", 2, name="Jezioro", offset_m=900.0),
    ]
    topic = _sights(_rank(places, quotas={"research-sights": 2}, priority=["natural"], to_km=30.0))

    assert [p.ref for p in topic.ranked()] == ["node/2", "node/1"]


def test_a_class_inside_attraction_is_an_interest_and_attraction_still_names_all():
    """D-53: `historic` orders the castle before the viewpoint, `attraction` as before."""
    castle = _place(5.0, "attraction", 1, name="Zamek", tags={"historic": "castle"})
    lookout = _place(6.0, "attraction", 2, name="Wieża", tags={"tourism": "viewpoint"})
    museum = _place(7.0, "attraction", 3, name="Muzeum", tags={"tourism": "museum"})
    places = [lookout, museum, castle]

    def order(*priority):
        topic = _sights(_rank(places, quotas={"research-sights": 1}, priority=priority))
        return [p.ref for p in topic.ranked()]

    assert order("historic")[0] == "node/1"
    assert order("viewpoint")[0] == "node/2"
    assert order("museum")[0] == "node/3"
    assert order("attraction") == order()


def test_a_minor_kind_the_request_keeps_ranks_first_only_where_named_an_interest():
    shrine = _place(
        5.0,
        "attraction",
        1,
        name="Kapliczka",
        offset_m=200.0,
        tags={"historic": "wayside_shrine"},
    )
    castle = _place(6.0, "attraction", 2, name="Zamek", offset_m=10.0, tags={"historic": "castle"})

    kept = _sights(_rank([shrine, castle], quotas={"research-sights": 1}))
    named = _sights(
        _rank([shrine, castle], quotas={"research-sights": 1}, priority=["wayside_shrine"])
    )

    # Kept, a glance is an ordinary place: the nearer castle ranks first.
    assert [p.ref for p in kept.ranked()] == ["node/2", "node/1"]
    # Named an interest as well, it ranks first.
    assert [p.ref for p in named.ranked()] == ["node/1", "node/2"]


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


def test_a_clusters_representative_is_the_member_the_order_puts_first():
    """Under an attraction priority a peak with a Wikidata tag no longer stands for a fortress."""
    sparse = _sparse()
    peak = _place(
        55.5,
        "natural",
        400,
        name="Chochoł",
        offset_m=5.0,
        tags={"wikidata": "Q1", "natural": "peak"},
    )
    works = [
        _place(55.1 + i * 0.1, "attraction", 100 + i, name=f"Work {i}", offset_m=5.0)
        for i in range(5)
    ]

    plain = _sights(_rank([*sparse, *works, peak]))
    interested = _sights(_rank([*sparse, *works, peak], priority=["attraction"]))

    assert plain.clusters[0].representative == "node/400"
    assert interested.clusters[0].representative == "node/100"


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
