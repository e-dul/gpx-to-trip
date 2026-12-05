"""The order of a topic, its clusters and its pass-by list (D-78)."""

from __future__ import annotations

from helpers.place_helpers import _place
from helpers.ranking_helpers import _rank, _sights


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


def test_a_clusters_tier_two_is_its_next_tagged_members_up_to_ten():
    sparse = [_place(float(km) + 0.5, "attraction", km, name=f"S{km}") for km in (10, 20, 30, 40)]
    tagged = [
        _place(55.1 + i * 0.05, "attraction", 100 + i, name=f"Church {i}", offset_m=10.0 + i,
               tags={"wikipedia": f"pl:Church {i}"})
        for i in range(13)
    ]  # fmt: skip
    bare = [_place(55.9, "attraction", 300, name="Shrine", offset_m=1.0)]
    topic = _sights(_rank([*sparse, *tagged, *bare]))

    cluster = topic.clusters[0]
    assert cluster.representative == "node/100"
    # Tier 2: the next ten carrying a reference, in the cluster's order; the
    # rest and the linkless member are tier 3.
    assert cluster.summary_tier == [f"node/{100 + i}" for i in range(1, 11)]
