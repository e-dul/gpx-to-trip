"""The brief, derived from the plan (D-79)."""

from __future__ import annotations

import datetime as dt
from dataclasses import replace

from helpers.place_helpers import _place
from helpers.ranking_helpers import _rank, _sights

from gpx_to_trip.brief import derive_brief, spending_order
from gpx_to_trip.models.prefetch import Prefetch, PrefetchedReference
from gpx_to_trip.models.research import (
    CandidateFinding,
    ClaimFinding,
    MergedCandidate,
    MergedCandidates,
)
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.sources import Source
from gpx_to_trip.research.plan_review import place_reference
from gpx_to_trip.types.research import BriefInputs

TAGS = {
    "historic": "castle",
    "wikipedia": "pl:Zamek w Żmigrodzie",
    "website": "https://example.org",
    "opening_hours": "Mo-Su 10:00-16:00",
}


def _topic(claims=("identity", "access", "hours")) -> ResearchTopic:
    return ResearchTopic(
        name="sights",
        worker="research-sights",
        depth="deep",
        retrieval_quota=4,
        candidate_cap=2,
        claims=list(claims),
        candidates=[
            ResearchCandidate(
                osm_type="node",
                osm_id=1,
                name="Zamek",
                at_km=1.6,
                rank=1,
                note="Ruin, park, tower: which can be walked without a tour?",
            )
        ],
    )


def _prefetch() -> Prefetch:
    return Prefetch(
        ranking="places/ranking-v1.json",
        limit=20,
        fetched=[
            PrefetchedReference(
                candidate_ref="node/1",
                kind="wikipedia",
                url="https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek",
                ok=True,
                source_id="prefetch-1-1",
                first_line="ruined castle",
            )
        ],
        sources=[Source(id="prefetch-1-1", title="Zamek", tier="crowd_sourced")],
        made=1,
        failed=0,
        elapsed_s=0.4,
    )


def _inputs(topic, prefetch=None, state="not_run", merged=None) -> BriefInputs:
    plan = ResearchPlan(version=3, day=1, from_km=0.0, to_km=60.0, topics=[topic])
    return BriefInputs(
        plan=plan,
        plan_path="workers/research-plan-003.json",
        discovered=place_reference([_place(1.6, "attraction", 1, name="Zamek", tags=TAGS)]),
        source_ids={"attraction": ["osm-attraction-1"]},
        ranking=None,
        prefetch=prefetch,
        prefetch_state=state,
        prefetch_path="workers/prefetch-001.json",
        merged=merged,
        ride_date=dt.date(2026, 11, 20),
        example="workers/contract/worker-result.example.json",
        contract="workers/contract/worker-result.schema.json",
    )


def test_the_brief_sorts_the_tags_into_starting_points_and_leads():
    brief, _ = derive_brief(_topic(), _inputs(_topic()), "/tmp/out.json")
    candidate = brief.candidates[0]

    assert set(candidate.starting_points) == {"wikipedia", "website"}
    assert candidate.leads == {"historic": "castle", "opening_hours": "Mo-Su 10:00-16:00"}
    assert candidate.source_ids == ["osm-attraction-1"]
    assert brief.ride_date == dt.date(2026, 11, 20)
    assert (brief.candidate_cap, brief.retrieval_quota) == (2, 4)


def test_the_brief_carries_no_rider_text_and_no_planner_notes():
    """Not the plan's notes, and not a candidate's note: the claims carry its scope (D-79)."""
    topic = _topic()
    inputs = _inputs(topic)
    inputs = BriefInputs(
        **{
            **inputs.__dict__,
            "plan": inputs.plan.model_copy(update={"notes": "Izba left out: indoor."}),
        }
    )
    brief, _ = derive_brief(topic, inputs, "/tmp/out.json")

    assert "Izba" not in brief.model_dump_json()
    assert "Ruin, park, tower" not in brief.model_dump_json()


def _zamek_researched_on(date: dt.date) -> MergedCandidates:
    return MergedCandidates(
        candidates=[
            MergedCandidate(
                osm_type="node",
                osm_id=1,
                name="Zamek",
                claims={
                    "identity": ClaimFinding(status="confirmed", source_ids=["w"], value="ruin"),
                },
                claims_on={
                    date: {
                        "hours": ClaimFinding(status="not_applicable", source_ids=["g"]),
                        "access": ClaimFinding(status="lead", source_ids=["g"], value="park open"),
                    }
                },
            )
        ]
    )


def test_a_stage_five_brief_asks_only_the_claims_not_yet_settled():
    merged = _zamek_researched_on(dt.date(2026, 11, 20))
    brief, settled = derive_brief(_topic(), _inputs(_topic(), merged=merged), "/tmp/out.json")

    assert brief.candidates[0].claims == ["access"]
    assert settled == []


def test_a_claim_settled_for_another_date_is_asked_again():
    """D-109: day 1's hours leave day 3's to ask; identity holds on every date."""
    merged = _zamek_researched_on(dt.date(2026, 11, 18))
    brief, _ = derive_brief(_topic(), _inputs(_topic(), merged=merged), "/tmp/out.json")

    assert "identity" not in brief.candidates[0].claims
    assert {"hours", "access"} <= set(brief.candidates[0].claims)


def test_a_candidate_with_every_claim_settled_is_left_out_and_named():
    merged = MergedCandidates(
        candidates=[
            MergedCandidate(
                osm_type="node",
                osm_id=1,
                name="Zamek",
                claims={
                    "identity": ClaimFinding(status="confirmed", source_ids=["w"], value="ruin")
                },
            )
        ]
    )
    topic = _topic(claims=("identity",))
    brief, settled = derive_brief(topic, _inputs(topic, merged=merged), "/tmp/out.json")

    assert brief.candidates == []
    assert settled == brief.settled == ["node/1"]


def test_a_prefetched_summary_reaches_the_brief_as_a_source_the_run_holds():
    brief, _ = derive_brief(_topic(), _inputs(_topic(), _prefetch(), state="used"), "/tmp/out.json")

    assert brief.prefetch == "used"
    assert brief.candidates[0].prefetched[0].source_id == "prefetch-1-1"
    # The record stays in the prefetch the brief names, not copied into it (D-94).
    assert "sources" not in brief.model_dump()


def test_the_prefetch_switched_off_gives_the_same_references_as_starting_points():
    on, _ = derive_brief(_topic(), _inputs(_topic(), _prefetch(), state="used"), "/tmp/o.json")
    off, _ = derive_brief(_topic(), _inputs(_topic(), _prefetch(), state="off"), "/tmp/o.json")

    assert off.prefetch == "off"
    assert off.candidates[0].prefetched == []
    assert off.candidates[0].starting_points == on.candidates[0].starting_points


def _two() -> ResearchTopic:
    """Two candidates, the planner's ranked first and the rider's after it."""
    topic = _topic()
    rider = ResearchCandidate(osm_type="node", osm_id=2, name="Sklep", selected_by="rider")
    return topic.model_copy(update={"candidates": [*topic.candidates, rider]})


def test_the_riders_candidates_come_first_and_lead_each_round():
    """8a run: the rider's meal shop got nothing while a ranked shop got three."""
    topic = _two()
    inputs = _inputs(topic)
    inputs = BriefInputs(
        **{
            **inputs.__dict__,
            "discovered": place_reference(
                [
                    _place(1.6, "attraction", 1, name="Zamek", tags=TAGS),
                    _place(48.1, "supplies", 2, name="Sklep"),
                ]
            ),
        }
    )

    brief, _ = derive_brief(topic, inputs, "/tmp/out.json")

    assert [c.ref for c in brief.candidates] == ["node/2", "node/1"]
    assert brief.order[:2] == ["node/2 identity", "node/1 identity"]


def test_a_candidate_carries_only_its_own_claims_in_the_fixed_order():
    """A look from the road carries identity alone; the topic's list is the default (D-79)."""
    topic = _two()
    look = topic.candidates[0].model_copy(update={"claims": ["hours", "identity"]})
    topic = topic.model_copy(update={"candidates": [look, topic.candidates[1]]})

    brief, _ = derive_brief(topic, _inputs(topic), "/tmp/out.json")

    claims = {c.ref: c.claims for c in brief.candidates}
    assert claims == {"node/2": ["identity", "access", "hours"], "node/1": ["identity", "hours"]}


def test_the_order_deals_each_candidate_s_claims_out_in_rounds():
    """The design's example: P1 [identity, access], P2 [access, hours, visit_minutes]."""
    from gpx_to_trip.models.research import BriefCandidate

    p1 = BriefCandidate(ref="node/1", name="P1", claims=["identity", "access"])
    p2 = BriefCandidate(ref="node/2", name="P2", claims=["access", "hours", "visit_minutes"])

    assert spending_order([p1, p2]) == [
        "node/1 identity",
        "node/2 access",
        "node/1 access",
        "node/2 hours",
        "node/2 visit_minutes",
    ]


def test_a_prefetch_takes_a_claim_off_the_list_and_is_no_turn():
    """The answered identity leaves the list; the candidate still has its first turn (D-80)."""
    answered = _prefetch()
    answered.fetched[0].answered = "identity"
    brief, _ = derive_brief(_topic(), _inputs(_topic(), answered, state="used"), "/tmp/o.json")
    off, _ = derive_brief(_topic(), _inputs(_topic(), answered, state="off"), "/tmp/o.json")

    assert brief.order == ["node/1 access", "node/1 hours"]
    assert off.order == ["node/1 identity", "node/1 access", "node/1 hours"]


def test_the_example_result_is_valid_and_shows_every_field_a_worker_writes():
    from gpx_to_trip.brief import example_result
    from gpx_to_trip.models.research import Candidate, ClaimFinding, WorkerResult

    example = example_result()
    WorkerResult.model_validate(example)

    schema = WorkerResult.model_json_schema()
    assert set(example) == set(schema["properties"])
    assert set(example["candidates"][0]) == set(Candidate.model_json_schema()["properties"])
    assert set(example["sources"][0]) == set(Source.model_fields)
    statuses = {f["status"] for f in example["candidates"][0]["claims"].values()}
    assert {"confirmed", "lead", "not_found"} <= statuses
    # Every field a claim takes, the hours' schedule on the hours alone.
    assert set(ClaimFinding.model_fields) <= set(example["candidates"][0]["claims"]["hours"])
    assert "schedule" not in example["candidates"][0]["claims"]["access"]


def test_the_example_result_names_no_real_place():
    """A recorded run: the example's 'Siedlec' became a worker's search query."""
    import json
    import re
    from pathlib import Path
    from urllib.parse import urlparse

    from gpx_to_trip.brief import example_result

    example = example_result()
    names = [c["name"] for c in example["candidates"]]
    assert names and all(n.startswith("Example") for n in names)
    refs = [f"{c['osm_type']}/{c['osm_id']}" for c in example["candidates"]]
    refs += [r for s in example["sources"] for r in s["candidate_refs"]]
    refs += [r for f in example["failed_research"] for r in f["candidate_refs"]]
    refs += [n["candidate_ref"] for n in example["not_researched"]]
    assert all(int(ref.split("/")[1]) < 100 for ref in refs)
    assert all(urlparse(s["url"]).hostname == "example.org" for s in example["sources"])
    # No word of a tracked example route's names -- the track's and its
    # waypoints' -- reaches the example. A word naming a kind of place in
    # English as well ("Park w Postolinie") is no place a worker could search
    # for, so it is generic; matched as whole words, so "Parkowy" is no "Park".
    generic = {"Park"}
    root = Path(__file__).resolve().parents[2] / "example"
    tracked = " ".join(p.read_text("utf-8") for p in root.glob("*.gpx"))
    route_words = set(re.findall(r"<name>([^<]*)</name>", tracked))
    words = {w for name in route_words for w in re.split(r"[-\s]+", name) if len(w) > 3}
    text = json.dumps(example, ensure_ascii=False)
    found = {w for w in words - generic if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text)}
    assert not found


def test_a_shop_the_ride_dates_rule_may_close_carries_why_and_its_chains_leads(monkeypatch):
    """D-101: the worker settles the shop's hours on the date, from its chain's facts."""
    from gpx_to_trip import local_facts
    from gpx_to_trip.models.country_facts import CountryFacts
    from gpx_to_trip.models.request import Stretch, TripRequest
    from gpx_to_trip.types.local_facts import LocalFacts

    source = {
        "url": "https://example.org/zabka",
        "title": "Example chain page",
        "retrieved": "2026-11-20",
        "extracted_from": "page",
    }
    store = CountryFacts.model_validate(
        {
            "country": "PL",
            "chains": {
                "Żabka": {
                    "facts": [
                        {"statement": "opens on Sundays", "source": source},
                        # D-101: a dated fact is given for its date only.
                        {"statement": "closes at 14:00", "on": "2026-11-22", "source": source},
                        {"statement": "closes at 12:00", "on": "2026-11-29", "source": source},
                    ]
                }
            },
        }
    )
    monkeypatch.setattr(local_facts, "load", lambda country: store if country == "PL" else None)
    shop_tags = {"shop": "convenience", "brand": "Żabka", "opening_hours": "Mo-Su 06:00-23:00"}
    topic = ResearchTopic(
        name="services",
        worker="research-services",
        depth="shallow",
        retrieval_quota=2,
        claims=["hours"],
        candidates=[ResearchCandidate(osm_type="node", osm_id=7, name="Żabka", at_km=3.0, rank=1)],
    )
    request = TripRequest(
        title="t",
        track="t.gpx",
        default_start_time="09:00",
        stretches=[Stretch(country="PL", time_zone="Europe/Warsaw")],
    )
    inputs = BriefInputs(
        plan=ResearchPlan(version=1, day=1, from_km=0.0, to_km=60.0, topics=[topic]),
        plan_path="workers/research-plan-001.json",
        discovered=place_reference([_place(3.0, "supplies", 7, name="Żabka", tags=shop_tags)]),
        source_ids={"supplies": ["osm-supplies-1"]},
        ranking=None,
        prefetch=None,
        prefetch_state="not_run",
        prefetch_path=None,
        merged=None,
        ride_date=dt.date(2026, 11, 22),
        example="workers/contract/worker-result.example.json",
        contract="workers/contract/worker-result.schema.json",
        local_facts=LocalFacts(request),
    )

    brief, _ = derive_brief(topic, inputs, "/tmp/out.json")

    (candidate,) = brief.candidates
    # The store holds no trading rule for PL: the ban is unknown, strictly.
    assert "is unknown" in candidate.trading_day
    assert "settle its hours on the date" in candidate.trading_day
    assert [(f.statement, f.url) for f in candidate.chain_facts] == [
        ("Żabka: opens on Sundays", "https://example.org/zabka"),
        ("Żabka: closes at 14:00", "https://example.org/zabka"),
    ]


def test_a_sight_carries_no_trading_day():
    brief, _ = derive_brief(_topic(), _inputs(_topic()), "/tmp/out.json")

    assert brief.candidates[0].trading_day is None
    assert brief.candidates[0].chain_facts == []


def test_a_candidates_address_contact_and_nearest_settlement_are_leads():
    """D-79: a name and a kilometre are nothing to search a place by."""
    topic = _topic()
    inputs = _inputs(topic)
    castle = _place(
        1.6,
        "attraction",
        1,
        name="Zamek",
        lat=49.0,
        tags=TAGS,
        contact={"addr:street": "Zamkowa", "phone": "+48 1"},
    )
    town = _place(
        2.0, "settlement", 50, name="Żmigród", lat=49.0, lon=20.01, tags={"place": "town"}
    )
    inputs = BriefInputs(**{**inputs.__dict__, "discovered": place_reference([castle, town])})
    candidate = derive_brief(topic, inputs, "/tmp/out.json")[0].candidates[0]

    assert candidate.leads == {
        "historic": "castle",
        "opening_hours": "Mo-Su 10:00-16:00",
        "addr:street": "Zamkowa",
        "phone": "+48 1",
        "near": "Żmigród (town), 0.7 km",
    }
    assert set(candidate.starting_points) == {"wikipedia", "website"}


def test_a_website_with_no_text_is_left_to_the_workers_own_fetch():
    """D-80: carried, a page drawn by script bars the fetch that could read it."""
    topic = _topic()
    prefetch = _prefetch()
    prefetch.fetched.append(
        PrefetchedReference(
            candidate_ref="node/1",
            kind="website",
            url="https://example.org",
            ok=True,
            source_id="prefetch-1-2",
            extract="A page's description.",
            text=None,
        )
    )
    candidate = derive_brief(topic, _inputs(topic, prefetch, "used"), "/tmp/out.json")[
        0
    ].candidates[0]

    assert [p.kind for p in candidate.prefetched] == ["wikipedia"]
    assert candidate.starting_points["website"] == "https://example.org"
    # What the page says of itself stays, as a search term (D-79).
    assert candidate.leads["website_description"] == "A page's description."
    prefetch.fetched[-1] = prefetch.fetched[-1].model_copy(update={"extract": None})
    candidate = derive_brief(topic, _inputs(topic, prefetch, "used"), "/tmp/out.json")[
        0
    ].candidates[0]
    assert "website_description" not in candidate.leads
    prefetch.fetched[-1] = prefetch.fetched[-1].model_copy(update={"text": "workers/prefetch/t.md"})
    candidate = derive_brief(topic, _inputs(topic, prefetch, "used"), "/tmp/out.json")[
        0
    ].candidates[0]
    assert [p.kind for p in candidate.prefetched] == ["wikipedia", "website"]
    assert "website_description" not in candidate.leads


def _evening_inputs(topic, at_km: float, merged=None) -> BriefInputs:
    """Zamek at ``at_km``, day 1 ending in an area of km 1-3."""
    inputs = _inputs(topic, merged=merged)
    return BriefInputs(
        **{
            **inputs.__dict__,
            "discovered": place_reference(
                [_place(at_km, "attraction", 1, name="Zamek", tags=TAGS)]
            ),
            "evening": (1.0, 3.0),
            "next_date": dt.date(2026, 11, 21),
        }
    )


def test_a_place_in_the_nights_area_is_asked_for_both_dates():
    """D-107, D-109: the arriving evening and the next morning, in one brief."""
    brief, _ = derive_brief(_topic(), _evening_inputs(_topic(), 1.6), "/tmp/out.json")

    assert brief.candidates[0].dates == [dt.date(2026, 11, 20), dt.date(2026, 11, 21)]


def test_a_place_outside_the_nights_area_carries_no_dates():
    topic = _topic()
    topic.candidates[0].at_km = 0.5
    brief, _ = derive_brief(topic, _evening_inputs(topic, 0.5), "/tmp/out.json")

    assert brief.candidates[0].dates == []


def test_an_evening_place_settled_for_one_date_is_asked_again():
    """Settled on the evening only: the morning's hours are still open."""
    merged = _zamek_researched_on(dt.date(2026, 11, 20))
    brief, _ = derive_brief(_topic(), _evening_inputs(_topic(), 1.6, merged), "/tmp/out.json")

    assert "hours" in brief.candidates[0].claims
    assert "identity" not in brief.candidates[0].claims


def test_hours_a_schedule_answers_for_the_new_date_are_not_asked_again():
    """D-109: day 1's source gave the week, so day 3's hours are read, not researched."""
    merged = _zamek_researched_on(dt.date(2026, 11, 18))
    zamek = merged.candidates[0]
    week = ClaimFinding(
        status="confirmed", source_ids=["g"], value="Daily 10-16", schedule="Mo-Su 10:00-16:00"
    )
    zamek.findings = [
        CandidateFinding(
            worker="research-sights",
            task="sights",
            claims={"hours": week},
            name_as_returned="Zamek",
            on=[dt.date(2026, 11, 18)],
        )
    ]
    brief, _ = derive_brief(_topic(), _inputs(_topic(), merged=merged), "/tmp/out.json")

    assert brief.candidates[0].claims == ["access"]


def test_only_the_place_that_stands_for_a_cluster_is_asked_what_its_centre_offers():
    """A member the rider picked is asked about itself (D-78a)."""
    places = [
        _place(5.0 + i * 0.1, "attraction", 100 + i, name=f"Sight {i}", offset_m=5.0)
        for i in range(8)
    ]
    ranking = _rank(places)
    (cluster,) = _sights(ranking).clusters
    topic = ResearchTopic(
        name="sights",
        worker="research-sights",
        depth="deep",
        claims=["identity"],
        candidates=[
            ResearchCandidate(osm_type="node", osm_id=100, cluster=cluster.id),
            ResearchCandidate(osm_type="node", osm_id=103, cluster=cluster.id, selected_by="rider"),
        ],
    )
    inputs = replace(_inputs(topic), ranking=ranking, discovered=place_reference(places))

    brief, _ = derive_brief(topic, inputs, "/tmp/out.json")

    assert cluster.representative == "node/100"
    asked = {c.ref: c.cluster and c.cluster.id for c in brief.candidates}
    assert asked == {"node/100": cluster.id, "node/103": None}
