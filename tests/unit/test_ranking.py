"""Stage 1's cut and stage 2's order (slice 8a § *The funnel*)."""

from __future__ import annotations

from helpers.place_helpers import _place

from gpx_to_trip.models import ResearchCandidate, ResearchPlan, ResearchTopic, RouteInterval
from gpx_to_trip.ranking import (
    PASS_BY_PER_DAY,
    REACH_OFFSET_M,
    apply_ranking,
    interval_km,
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


def test_the_reach_figure_is_d31s_budget_with_no_along_route_term():
    assert REACH_OFFSET_M == 500.0


def test_stage_one_cuts_by_reach_minor_kind_and_name_and_counts_each():
    places = [
        _place(5.0, "attraction", 1, name="Zamek"),
        _place(6.0, "attraction", 2, name="Far palace", offset_m=650.0),
        _place(7.0, "attraction", 3, name="Krzyż", tags={"historic": "wayside_cross"}),
        _place(8.0, "attraction", 4, name=None, tags={"tourism": "viewpoint"}),
        _place(9.0, "attraction", 5, name="Very far", offset_m=1500.0),
    ]
    topic = _sights(_rank(places))

    assert [p.ref for p in topic.ranked()] == ["node/1"]
    assert topic.cut_counts == {"minor_kind": 1, "out_of_reach": 2, "unnamed": 1}
    assert topic.minor_kinds_cut == {"historic=wayside_cross": 1}
    # Between the reach figure and the 800 m the runs used, so it can be fitted.
    assert topic.near_reach == ["node/2"]
    # Cut is not deleted: every place stays in the document with its reason.
    assert {p.ref: p.cut for p in topic.places}["node/4"] == "unnamed"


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
    # The density counts the cut places too; the members are what stage 1 kept.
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

    assert len(ranking.pass_by) == PASS_BY_PER_DAY
    assert ranking.pass_by_omitted == len(views) - PASS_BY_PER_DAY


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
            _place(6.0, "attraction", 2, name="Krzyż", tags={"historic": "memorial"}),
        ]
    )
    cut = ResearchCandidate(osm_type="node", osm_id=2)

    _, issues = apply_ranking(_plan(cut), ranking, "r")
    assert [i.code for i in issues] == ["research_departure_unexplained"]
    assert issues[0].detail["departures"][0]["departure"] == "cut: minor_kind"

    noted = cut.model_copy(update={"note": "The rider asked about war memorials."})
    _, issues = apply_ranking(_plan(noted), ranking, "r")
    assert [i.code for i in issues] == ["research_departures"]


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


def test_places_off_the_track_do_not_make_a_cluster():
    far = [
        _place(55.1 + i * 0.05, "natural", 500 + i, name=f"Hill {i}", offset_m=2000.0)
        for i in range(12)
    ]
    topic = _sights(_rank([*_sparse(), *far]))

    assert topic.clusters == []


def test_a_dense_kilometre_with_one_kept_member_is_no_cluster_and_is_reported():
    ponds = [_place(55.1 + i * 0.05, "natural", 600 + i, name=None) for i in range(10)]
    lake = _place(55.5, "natural", 700, name="Jezioro")
    topic = _sights(_rank([*_sparse(), *ponds, lake]))

    assert topic.clusters == []
    reported = {b.km: b for b in topic.cluster_bins}
    assert reported[55.0].dense and reported[55.0].too_few_members
    assert (reported[55.0].in_reach, reported[55.0].kept) == (11, 1)
    assert topic.cluster_threshold == 3.0


# --- funnel B: the rider's need, then the long gap ---------------------------


def _services(ranking):
    return ranking.topic("research-services")


def test_the_riders_rhythm_cuts_the_services_into_stretches_and_ranks_each_ones_best_first():
    """'A shop every 25 km' over 60 km is three stretches, each with its best shop first."""
    places = [
        _place(2.0, "food", 1, name="Bar A"),
        _place(3.0, "food", 2, name="Bar B"),
        _place(30.0, "supplies", 3, name="Sklep"),
        _place(55.0, "food", 4, name="Bar C"),
    ]
    services = _services(_rank(places, resupply_every=RouteInterval(km=25)))

    assert services.stretch_km == 25
    assert services.spans == 3
    ranked = services.ranked()
    assert [(p.ref, p.trigger) for p in ranked[:3]] == [
        ("node/1", "need"),
        ("node/3", "need"),
        ("node/4", "need"),
    ]
    assert (ranked[3].ref, ranked[3].trigger) == ("node/2", "spread")


def test_a_shop_ranks_before_a_tap_inside_a_stretch():
    places = [
        _place(5.0, "water", 1, name="Źródło", offset_m=10.0),
        _place(6.0, "food", 2, name="Bar", offset_m=300.0),
    ]
    services = _services(_rank(places, resupply_every=RouteInterval(km=60)))

    assert [p.ref for p in services.ranked()] == ["node/2", "node/1"]


def test_a_long_gap_covered_once_makes_that_place_a_dependency():
    """No food for 60 km and one shop of supplies: the day depends on that shop."""
    places = [
        _place(1.0, "supplies", 1, name="Sklep A"),
        _place(2.0, "supplies", 2, name="Sklep B"),
        _place(40.0, "supplies", 3, name="Sklep C"),
        _place(45.0, "water", 4, name=None, tags={"amenity": "drinking_water"}),
    ]
    services = _services(_rank(places, quotas={"research-services": 1}))

    gaps = {(g.category, g.covered_by) for g in services.dependencies}
    # Food: none all day, covered by three shops and a tap -- no dependency.
    assert not any(category == "food" for category, _ in gaps)
    # Supplies: km 2-40 is 38 km, covered by nothing; km 40-60 is under the figure.
    assert ("supplies", None) in gaps
    # Water: km 0-45 is covered by three shops; km 45-60 is short.
    ranked = services.ranked()
    assert all(p.trigger in ("spread", "dependency") for p in ranked)


def test_a_service_the_pass_did_not_search_has_no_gap():
    """Slice 8b decision 8: water never fetched is not 60 km without water."""
    # One shop all day: every other service's gap is covered once by it.
    places = [_place(30.0, "supplies", 1, name="Sklep A")]

    everything = _services(_rank(places, quotas={"research-services": 1}))
    searched = _services(_rank(places, quotas={"research-services": 1}, searched={"supplies"}))

    assert any(g.category == "water" for g in everything.dependencies)
    assert not any(g.category == "water" for g in searched.dependencies)


def test_the_single_cover_of_a_long_gap_ranks_before_the_spread():
    places = [
        _place(1.0, "food", 1, name="Bar A"),
        _place(2.0, "food", 2, name="Bar B"),
        _place(45.0, "supplies", 3, name="Sklep"),
        _place(59.0, "food", 4, name="Bar C"),
    ]
    services = _services(_rank(places, quotas={"research-services": 1}))

    # Food: km 2-59 is 57 km with one shop inside it.
    assert [(g.category, g.covered_by) for g in services.dependencies] == [("food", "node/3")]
    first = services.ranked()[0]
    assert (first.ref, first.trigger) == ("node/3", "dependency")


def test_the_need_ranks_before_the_dependency():
    places = [
        _place(1.0, "food", 1, name="Bar A"),
        _place(45.0, "supplies", 3, name="Sklep"),
        _place(59.0, "food", 4, name="Bar C"),
    ]
    services = _services(_rank(places, resupply_every=RouteInterval(km=30)))

    assert [(p.ref, p.trigger) for p in services.ranked()] == [
        ("node/1", "need"),
        ("node/3", "need"),
        ("node/4", "spread"),
    ]
    # Bar A alone covers supplies' km 0-45, Sklep alone food's km 1-59.
    assert {(g.category, g.covered_by) for g in services.dependencies} == {
        ("supplies", "node/1"),
        ("food", "node/3"),
    }


def test_a_rhythm_in_minutes_is_cut_at_the_riders_speed_and_says_so():
    every, speed = interval_km(RouteInterval(minutes=30), 20.0)
    assert (every, speed) == (10.0, 20.0)
    every, speed = interval_km(RouteInterval(minutes=60), None)
    assert (every, speed) == (16.0, 16.0)
    assert interval_km(RouteInterval(km=25), 20.0) == (25, None)

    ranking = _rank([], resupply_every=RouteInterval(minutes=30), speed_kmh=20.0)
    assert ranking.resupply_every_km == 10.0
    assert ranking.resupply_speed_kmh == 20.0
    assert _services(ranking).spans == 6


def test_places_to_see_carry_no_trigger():
    places = [_place(5.0, "attraction", 1, name="Zamek")]
    ranking = _rank(places, resupply_every=RouteInterval(km=10))

    assert _sights(ranking).ranked()[0].trigger is None
    assert _sights(ranking).stretch_km is None
