"""The order of a topic, its clusters and its pass-by list (D-78)."""

from __future__ import annotations

from helpers.place_helpers import _place
from helpers.ranking_helpers import _day, _rank, _sights

from gpx_to_trip.models.ranking import CandidateRanking
from gpx_to_trip.models.stops import PlannedStop, StopPlacement
from gpx_to_trip.ranking.order import cluster_places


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


def _row(first_id, at_km, count, step_km=0.1, **overrides):
    """Named sights one after the other along the track, ``step_km`` apart."""
    return [
        _place(
            at_km + i * step_km,
            "attraction",
            first_id + i,
            name=f"Sight {first_id + i}",
            **overrides,
        )
        for i in range(count)
    ]


def test_a_dense_core_is_one_cluster_ranked_once():
    shrines = [
        _place(55.2, "attraction", 200 + i, name=None, tags={"historic": "wayside_shrine"})
        for i in range(4)
    ]
    topic = _sights(_rank([*_sparse(), *_row(100, 55.1, 8), *shrines]))

    (cluster,) = topic.clusters
    assert (cluster.from_km, cluster.to_km) == (55.1, 55.8)
    assert sorted(cluster.members) == [f"node/{100 + i}" for i in range(8)]
    ranked = topic.ranked()
    assert sum(1 for p in ranked if p.cluster == cluster.id) == 1
    assert cluster.representative in {p.ref for p in ranked}


def test_six_named_sights_make_a_core_and_an_unnamed_one_does_not_count():
    """D-78a's six, stated, so a changed figure fails here; unnamed ponds made no centre."""
    ponds = [_place(55.1 + i * 0.01, "natural", 600 + i, name=None) for i in range(10)]

    assert _sights(_rank([*_row(100, 55.1, 5), *ponds])).clusters == []
    assert len(_sights(_rank([*_row(100, 55.1, 6), *ponds])).clusters) == 1


def test_sights_passed_at_one_kilometre_on_either_side_of_the_track_are_no_cluster():
    """Places up to 8.9 km from each other were one cluster when only the kilometre counted."""
    west = _row(100, 55.1, 3, lon=19.97, offset_m=2200.0)
    east = _row(200, 55.1, 3, lon=20.03, offset_m=2200.0)

    assert _sights(_rank([*west, *east])).clusters == []


def test_a_core_runs_on_past_the_reach_and_a_thin_tail_is_left_out():
    # A core 1.9 km long, then a sight every 600 m: the first is its edge, the next nothing.
    town = _row(100, 50.0, 20)
    tail = _row(200, 52.5, 4, step_km=0.6)
    topic = _sights(_rank([*town, *tail]))

    (cluster,) = topic.clusters
    assert (cluster.from_km, cluster.to_km) == (50.0, 52.5)
    assert "node/200" in cluster.members and "node/201" not in cluster.members
    # What the tail holds stays a place of its own.
    assert {"node/201", "node/202", "node/203"} <= {p.ref for p in topic.ranked()}


def test_an_edge_two_cores_reach_is_the_nearer_ones_and_joins_neither_to_the_other():
    # 680 m from the south's last, 660 m from the north's first, and no core of its own.
    south = _row(100, 50.0, 6, step_km=0.02)
    north = _row(200, 51.44, 6, step_km=0.02)
    between = _place(50.78, "attraction", 300, name="Between")
    topic = _sights(_rank([*south, *north, between]))

    holds = {c.from_km: "node/300" in c.members for c in topic.clusters}
    assert holds == {50.0: False, 50.78: True}
    assert len({c.id for c in topic.clusters}) == 2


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

    assert [len(c.members) for c in topic.clusters] == [12]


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


def test_a_world_heritage_site_comes_before_the_nearer_among_members_alike():
    """Świdnica's Kościół Pokoju, 630 m off, came 7th of its cluster by distance (D-78)."""
    near = [
        _place(55.1 + i * 0.1, "attraction", 100 + i, name=f"Church {i}", offset_m=5.0,
               tags={"wikipedia": f"pl:Church {i}"})
        for i in range(5)
    ]  # fmt: skip
    unesco = _place(
        55.5,
        "attraction",
        500,
        name="Kościół Pokoju",
        offset_m=630.0,
        tags={"wikipedia": "pl:Kościół Pokoju", "heritage": "1"},
    )
    regional = _place(
        55.6,
        "attraction",
        501,
        name="Ratusz",
        offset_m=600.0,
        tags={"wikipedia": "pl:Ratusz", "heritage": "2"},
    )
    topic = _sights(_rank([*_sparse(), *near, unesco, regional]))

    assert topic.clusters[0].representative == "node/500"
    # heritage=2, a regional register, is not read: the nearer still comes first.
    members = topic.clusters[0].members
    assert members.index("node/501") > members.index("node/100")


def test_each_sight_pick_takes_the_next_of_its_span_and_none_from_a_neighbour():
    # Three spans of 20 km: four places in the first, one in the last.
    places = [
        _place(2.0 + i, "attraction", i + 1, name=f"Place {i}", offset_m=10.0 * (i + 1))
        for i in range(4)
    ]
    places.append(_place(50.0, "attraction", 9, name="Far", offset_m=10.0))
    topic = _sights(_rank(places))

    # The picks: node/1 and node/2 share span 0, node/9 holds span 2 alone.
    assert [p.ref for p in topic.ranked()[:3]] == ["node/1", "node/9", "node/2"]
    alternative = {p.ref: p.alternative for p in topic.ranked()}
    # A different alternative for each pick of the span; none past the picks.
    assert alternative == {"node/1": "node/3", "node/9": None, "node/2": "node/4",
                           "node/3": None, "node/4": None}  # fmt: skip


def test_an_alternative_is_never_the_pick_mapped_as_another_object():
    # Route 1's Fort Ostróg drew Fort "Ostróg", one fort mapped twice (D-78).
    places = [
        _place(2.0, "attraction", 1, name="Fort Ostróg", offset_m=10.0, lat=50.6, lon=16.6),
        _place(2.0, "attraction", 2, name='Fort "Ostróg"', offset_m=20.0, lat=50.6, lon=16.601),
        _place(3.0, "attraction", 3, name="Wiadukt", offset_m=30.0, lat=50.61, lon=16.61),
    ]
    topic = _sights(_rank(places, quotas={"research-sights": 1}))

    assert topic.ranked()[0].alternative == "node/3"


def test_a_clusters_places_are_its_first_ten_in_ranked_order_and_the_count_of_the_rest():
    """Linked or not, its first among them and marked as nothing (D-78a)."""
    tagged = [
        _place(55.1 + i * 0.05, "attraction", 100 + i, name=f"Church {i}", offset_m=10.0 + i,
               tags={"wikipedia": f"pl:Church {i}"})
        for i in range(8)
    ]  # fmt: skip
    bare = _row(300, 55.5, 5, step_km=0.05)
    topic = _sights(_rank([*_sparse(), *tagged, *bare]))

    shown, more = cluster_places(topic.clusters[0], topic)
    assert [p.ref for p in shown] == [
        *(f"node/{100 + i}" for i in range(8)),
        "node/300",
        "node/301",
    ]
    assert more == 3


def test_a_clusters_places_leave_out_the_ones_the_rider_named():
    places = _row(100, 55.1, 8)
    named = PlannedStop(
        name="Sight 103",
        at_km=55.4,
        candidate_id="c",
        resolution="place",
        placement=StopPlacement(placed_by="decision", place_ref="node/103"),
    )
    topic = _sights(_rank(places, selected=_day([named])))

    shown, more = cluster_places(topic.clusters[0], topic)
    assert [p.ref for p in shown] == [f"node/{n}" for n in (100, 101, 102, 104, 105, 106, 107)]
    assert more == 0


def test_a_ranking_written_before_a_cluster_held_only_its_members_is_still_read():
    """D-48: a run of this line carries fields its clusters no longer have."""
    ranking = _rank(_row(100, 55.1, 8))
    stored = ranking.model_dump(mode="json")
    stored["cluster_factor"] = 3.0
    for topic in stored["topics"]:
        topic.update(cluster_threshold=6.0, cluster_bins=[{"km": 55.0, "all": 8}])
        for cluster in topic["clusters"]:
            cluster.update(count=8, bins=[8], threshold=6.0, summary_tier=[])

    assert CandidateRanking.model_validate(stored) == ranking
