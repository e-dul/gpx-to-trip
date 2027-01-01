"""Reading a ranking and applying a research plan to it (D-78)."""

from __future__ import annotations

from helpers.place_helpers import _place
from helpers.ranking_helpers import _day, _meal, _plan, _rank, _sights

from gpx_to_trip.models.research_plan import ResearchCandidate
from gpx_to_trip.models.stops import StretchBackups
from gpx_to_trip.ranking.selection import (
    apply_ranking,
    query_ranking,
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


def _clustered():
    sparse = [_place(float(km) + 0.5, "attraction", km, name=f"S{km}") for km in (10, 20, 30, 40)]
    centre = [_place(55.1 + i * 0.1, "attraction", 100 + i, name=f"Old town {i}") for i in range(8)]
    centre += [
        _place(55.2, "attraction", 200 + i, name=None, tags={"historic": "wayside_shrine"})
        for i in range(4)
    ]
    return _rank([*sparse, *centre])


def test_a_cluster_the_rider_picked_from_is_not_a_rank_the_plan_skipped():
    ranking = _clustered()
    ranked = _sights(ranking).ranked()
    cluster = next(p for p in ranked if p.cluster)
    member = next(p for p in _sights(ranking).places if p.cluster and p.ref != cluster.ref)
    taken = [p for p in ranked if p is not cluster]

    plan = _plan(
        ResearchCandidate(osm_type="node", osm_id=member.osm_id, selected_by="rider"),
        *(ResearchCandidate(osm_type="node", osm_id=p.osm_id) for p in taken),
    )
    _, issues = apply_ranking(plan, ranking, "r")

    assert issues == []


def test_a_ranking_page_lists_the_order_from_a_rank_and_names_the_next():
    ranking = _clustered()
    ranked = _sights(ranking).ranked()

    (topic,) = query_ranking(ranking, topic="research-sights", from_rank=2, limit=2).topics

    assert [e["rank"] for e in topic["places"]] == [2, 3]
    assert topic["next_rank"] == 4
    assert topic["counts"]["ranked"] == len(ranked)
    assert {e["standing"] for e in topic["places"]} == {"ranked"}


def test_a_name_the_order_does_not_hold_says_who_stands_for_it():
    ranking = _clustered()
    cluster = _sights(ranking).clusters[0]
    absorbed = next(m for m in cluster.members if m != cluster.representative)
    name = _sights(ranking).place(absorbed).name

    (topic,) = query_ranking(ranking, topic="research-sights", names=[name.upper()]).topics

    (entry,) = topic["places"]
    assert entry["standing"] == "absorbed"
    assert entry["rank"] is None
    assert entry["represented_by"]["ref"] == cluster.representative
    assert topic["next_rank"] is None


def test_a_ref_finds_a_cut_entry_with_its_reason():
    ranking = _clustered()

    (topic,) = query_ranking(ranking, topic="research-sights", refs=["node/200"]).topics

    (entry,) = topic["places"]
    assert (entry["standing"], entry["cut"]) == ("cut", "unnamed")


def test_a_ranking_names_a_day_without_backups_and_a_stretch_whose_backups_found_none():
    from gpx_to_trip.ranking.selection import ranking_issues

    bare = _day([_meal(31.0)])
    empty = _day([_meal(31.0)], [StretchBackups(from_km=0.0, to_km=31.0, found=0, places=[])])

    (without,) = ranking_issues(bare, _rank([], selected=bare))
    (stretch,) = ranking_issues(empty, _rank([], selected=empty))

    assert (without.code, without.severity) == ("ranking_without_backups", "warning")
    assert (stretch.code, stretch.severity) == ("stretch_without_backups", "info")
    assert stretch.detail["stretches"][0]["to_km"] == 31.0


def test_a_ranked_day_is_one_the_variant_has_and_a_query_names_a_topic_it_holds():
    import pytest

    from gpx_to_trip.models.stages import StageVariant
    from gpx_to_trip.ranking.selection import query_checks, ranked_day
    from gpx_to_trip.types.result import Refusal

    variant = StageVariant(
        variant_id="v",
        day_count=1,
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


def test_a_ranking_row_carries_a_picks_alternative_and_its_clusters_places():
    sparse = [_place(float(km) + 0.5, "attraction", km, name=f"S{km}") for km in (10, 20, 30, 40)]
    centre = [
        _place(55.1 + i * 0.1, "attraction", 100 + i, name=f"Old town {i}", offset_m=10.0 + i,
               tags={"wikipedia": f"pl:Old {i}"} if i < 3 else {})
        for i in range(8)
    ]  # fmt: skip
    ranking = _rank([*sparse, *centre], quotas={"research-sights": 1})
    topic = _sights(ranking)
    cluster = topic.clusters[0]

    (row,) = query_ranking(ranking, topic="research-sights", refs=[cluster.representative]).topics
    (entry,) = row["places"]
    # All eight, the one that stands for it among them (D-78a).
    assert [m["ref"] for m in entry["cluster_places"]] == [f"node/{100 + i}" for i in range(8)]
    assert entry["cluster_more"] == 0
    first = topic.ranked()[0]
    (row,) = query_ranking(ranking, topic="research-sights", refs=[first.ref]).topics
    assert row["places"][0]["alternative"] == (
        {"ref": first.alternative, "name": topic.place(first.alternative).name,
         "at_km": topic.place(first.alternative).at_km}
        if first.alternative else None
    )  # fmt: skip
