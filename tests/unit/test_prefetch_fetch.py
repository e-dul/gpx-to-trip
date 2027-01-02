"""The prefetch (D-80), offline: the references, the parsing, the accounting."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

import pytest
from helpers.prefetch_helpers import SUMMARY, _ranked

from gpx_to_trip import __version__
from gpx_to_trip.constants.network import CONTACT_ENVIRONMENT
from gpx_to_trip.overpass import http_status, http_transport
from gpx_to_trip.prefetch.fetch import (
    http_get,
    prefetch,
    prefetch_all,
    references,
)


def test_a_wikipedia_tag_is_read_through_the_rest_summary():
    found = references(_ranked(wikipedia="pl:Zamek w Żmigrodzie"), "en")

    assert found == [
        (
            "wikipedia",
            "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek_w_%C5%BBmigrodzie",
        )
    ]


def test_a_wikidata_tag_alone_resolves_its_sitelink_in_the_language_given():
    calls = []

    def transport(url, timeout):
        calls.append(url)
        if "wikidata" in url:
            body = {"entities": {"Q1": {"sitelinks": {"plwiki": {"title": "Zamek"}}}}}
            return 200, "application/json", json.dumps(body)
        return 200, "application/json", SUMMARY

    fetched = prefetch(
        [_ranked(wikidata="Q1")], lang="pl", transport=transport, sleep=lambda s: None
    )

    assert calls[0].endswith("/Special:EntityData/Q1.json")
    assert calls[1] == "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek"
    assert fetched[0].ok
    # The extract's first sentence, not the register-like description.
    assert fetched[0].first_line == "Zamek w Żmigrodzie is a ruined castle. It stands in a park."


def test_a_website_is_read_for_its_title_and_description():
    page = (
        "<html><head><title>Gmina Żmigród</title>"
        '<meta name="description" content="Park and castle ruins"></head></html>'
    )
    fetched = prefetch(
        [_ranked(website="https://zmigrod.pl")],
        lang="pl",
        transport=lambda url, timeout: (200, "text/html", page),
        sleep=lambda s: None,
    )

    assert fetched[0].title == "Gmina Żmigród"
    assert fetched[0].first_line == "Park and castle ruins"


def test_a_failed_fetch_is_recorded_not_raised_and_the_rest_still_run():
    pauses = []

    def transport(url, timeout):
        if "wikipedia" in url:
            raise urllib.error.URLError("timed out")
        return 200, "text/html", "<title>Site</title>"

    fetched = prefetch(
        [_ranked(wikipedia="pl:Zamek", website="https://example.org")],
        lang="pl",
        transport=transport,
        sleep=pauses.append,
    )

    assert [f.ok for f in fetched] == [False, True]
    assert "timed out" in fetched[0].error
    # Two servers: neither waits for the other (rule 10).
    assert pauses == []


def test_one_server_is_asked_one_page_at_a_time_a_second_apart_and_wikipedia_without_a_pause():
    pauses = []

    def transport(url, timeout):
        if "wikipedia" in url:
            return 200, "application/json", SUMMARY
        return 200, "text/html", "<title>Site</title>"

    places = [
        _ranked(wikipedia="pl:Zamek", website="https://example.org/a").model_copy(
            update={"ref": f"node/{n}", "osm_id": n}
        )
        for n in (1, 2)
    ]
    places[1] = places[1].model_copy(
        update={"tags": {"wikipedia": "pl:Pałac", "website": "https://example.org/b"}}
    )
    fetched = prefetch_all(
        places,
        lang="pl",
        transport=transport,
        sleep=pauses.append,
        monotonic=lambda: 0.0,
    ).fetched

    assert [f.ok for f in fetched] == [True] * 4
    # The website's second page waits its server's interval; the summaries none.
    assert pauses == [1.0]


def test_a_place_with_no_reference_is_not_fetched():
    assert references(_ranked(historic="castle"), "pl") == []


@pytest.mark.parametrize("contact", [None, "someone@example.org"])
def test_the_fetch_and_discovery_carry_the_contact_the_environment_sets(monkeypatch, contact):
    # Wikimedia counts a User-Agent with no contact as unidentified (D-80); none is
    # in the code, so a user of the package sends no one else's address.
    if contact is None:
        monkeypatch.delenv(CONTACT_ENVIRONMENT, raising=False)
    else:
        monkeypatch.setenv(CONTACT_ENVIRONMENT, contact)
    sent = []

    def capture(request, timeout):
        sent.append(request.get_header("User-agent"))
        raise urllib.error.URLError("captured")

    monkeypatch.setattr(urllib.request, "urlopen", capture)
    for send in (
        lambda: http_get("https://example.org"),
        lambda: http_transport("https://x", "q"),
        lambda: http_status("https://x/status"),
    ):
        with pytest.raises(urllib.error.URLError):
            send()

    suffix = f" ({contact})" if contact else ""
    assert sent == [f"gpx-to-trip/{__version__}{suffix}"] * 3


def test_a_url_two_candidates_share_is_fetched_once_for_both():
    calls = []

    def transport(url, timeout):
        calls.append(url)
        return 200, "text/html", "<title>Dino</title>"

    first = _ranked(website="https://marketdino.pl")
    second = first.model_copy(update={"ref": "node/2", "osm_id": 2})
    fetched = prefetch([first, second], lang="pl", transport=transport, sleep=lambda s: None)

    assert calls == ["https://marketdino.pl"]
    assert fetched[0].candidate_refs == ["node/1", "node/2"]


def test_a_website_fetch_carries_its_text_and_a_summary_none():
    page = "<html><head><title>T</title></head><body><p>Open daily</p></body></html>"
    site = prefetch(
        [_ranked(website="https://zmigrod.pl")],
        lang="pl",
        transport=lambda url, timeout: (200, "text/html", page),
        sleep=lambda s: None,
    )
    summary = prefetch(
        [_ranked(wikipedia="pl:Zamek")],
        lang="pl",
        transport=lambda url, timeout: (200, "application/json", SUMMARY),
        sleep=lambda s: None,
    )

    assert site[0].text == "Open daily"
    assert summary[0].text is None


def _ranking(*topics):
    from gpx_to_trip.models.ranking import CandidateRanking

    return CandidateRanking(
        day=1,
        from_km=0.0,
        to_km=60.0,
        places="p",
        topics=list(topics),
    )


def test_a_call_fetches_the_sights_first_ranks_as_many_as_the_quota():
    from gpx_to_trip.models.ranking import TopicRanking
    from gpx_to_trip.prefetch.fetch import chosen, ranking_lang

    tagged = _ranked(wikipedia="pl:Zamek").model_copy(update={"rank": 2})
    bare = _ranked().model_copy(update={"ref": "node/2", "osm_id": 2, "rank": 1})
    past = _ranked(wikipedia="pl:Wieża").model_copy(
        update={"ref": "node/3", "osm_id": 3, "rank": 3}
    )
    topic = TopicRanking(
        worker="research-sights",
        funnel="places_to_see",
        categories=["attraction"],
        quota=2,
        spans=1,
        places=[bare, tagged, past],
    )
    ranking = _ranking(topic)

    assert ranking_lang(ranking) == "pl"
    picked, geosearch, skipped = chosen(ranking, "pl")
    # The bare sight is a pick: geosearched. Rank 3 is past the quota: no fetch.
    assert [p.ref for p in picked] == ["node/2", "node/1"] and skipped == ["node/3"]
    assert geosearch == {"node/2"}
    picked, geosearch, skipped = chosen(_ranking(topic.model_copy(update={"quota": 0})), "pl")
    assert picked == [] and not geosearch and skipped == ["node/2", "node/1", "node/3"]


def test_the_services_fetch_only_the_entries_research_takes():
    from gpx_to_trip.models.ranking import TopicRanking
    from gpx_to_trip.prefetch.fetch import chosen

    def shop(n, trigger):
        return _ranked(website=f"https://shop{n}.example").model_copy(
            update={"ref": f"node/{n}", "osm_id": n, "rank": n, "trigger": trigger,
                    "categories": ["supermarket"]}
        )  # fmt: skip

    topic = TopicRanking(
        worker="research-services",
        funnel="services",
        categories=["supermarket"],
        quota=4,
        spans=1,
        places=[shop(1, "rider"), shop(3, "sole_backup"), shop(4, "spread")],
    )

    picked, geosearch, skipped = chosen(_ranking(topic), "pl")
    # Never a geosearch for a shop; the spread no worker researches is not fetched.
    assert [p.ref for p in picked] == ["node/1", "node/3"] and not geosearch
    assert skipped == ["node/4"]


def test_a_refused_summary_waits_the_servers_ask_and_is_tried_once_more():
    from email.message import Message

    headers = Message()
    headers["Retry-After"] = "3"
    pauses = []
    calls = []

    def transport(url, timeout):
        calls.append(url)
        if len(calls) == 1:
            raise urllib.error.HTTPError(url, 429, "Too Many Requests", headers, None)
        return 200, "application/json", SUMMARY

    (fetched,) = prefetch(
        [_ranked(wikipedia="pl:Zamek")], lang="pl", transport=transport, sleep=pauses.append
    )

    assert fetched.ok and len(calls) == 2 and pauses == [3.0]
    (refusal,) = fetched.refusals
    assert (refusal.status, refusal.retry_after, refusal.waited_s, refusal.over_ceiling) == (
        429,
        "3",
        3.0,
        False,
    )


def test_a_summary_asked_to_wait_past_the_ceiling_fails_with_no_retry():
    from email.message import Message

    headers = Message()
    headers["Retry-After"] = "60"
    calls = []

    def transport(url, timeout):
        calls.append(url)
        raise urllib.error.HTTPError(url, 429, "Too Many Requests", headers, None)

    (fetched,) = prefetch(
        [_ranked(wikipedia="pl:Zamek")], lang="pl", transport=transport, sleep=lambda s: None
    )

    assert not fetched.ok and len(calls) == 1
    assert fetched.refusals[0].over_ceiling and "refused" in (fetched.error or "")


def test_a_website_is_never_retried():
    calls = []

    def transport(url, timeout):
        calls.append(url)
        raise urllib.error.HTTPError(url, 503, "Busy", None, None)  # type: ignore[arg-type]

    (fetched,) = prefetch(
        [_ranked(website="https://example.org")],
        lang="pl",
        transport=transport,
        sleep=lambda s: None,
    )

    assert not fetched.ok and len(calls) == 1 and fetched.refusals == ()


def test_a_page_an_earlier_call_answered_is_carried_with_no_request():
    from gpx_to_trip.types.network import Carried, Earlier

    calls = []

    def transport(url, timeout):
        calls.append(url)
        return 200, "text/html", "<title>Site</title>"

    url = "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek"
    done = prefetch_all(
        [_ranked(wikipedia="pl:Zamek", website="https://example.org")],
        lang="pl",
        transport=transport,
        sleep=lambda s: None,
        earlier=Earlier(fetches={("tag", url)}),
    )

    assert calls == ["https://example.org"]
    assert [type(item).__name__ for item in done.planned] == ["Carried", "Fetched"]
    assert done.carried == [Carried(("tag", url), ["node/1"])]


def test_a_geosearch_an_earlier_call_made_is_judged_again_with_no_request():
    from gpx_to_trip.models.prefetch import Geosearch, GeosearchArticle
    from gpx_to_trip.prefetch.geosearch import geosearch_url
    from gpx_to_trip.types.network import Earlier

    place = _ranked().model_copy(update={"name": "Zamek Grodno"})
    url = geosearch_url("pl", place.lat, place.lon)
    before = Geosearch(
        candidate_ref="node/9",
        name="Grodno",
        lat=place.lat,
        lon=place.lon,
        radius_m=300,
        lang="pl",
        url=url,
        articles=[GeosearchArticle(title="Zamek Grodno", dist_m=20.0, accepted=True)],
        outcome="accepted",
        title="Zamek Grodno",
    )
    calls = []

    def transport(u, timeout):
        calls.append(u)
        return 200, "application/json", SUMMARY

    done = prefetch_all(
        [place],
        lang="pl",
        transport=transport,
        sleep=lambda s: None,
        geosearch={"node/1"},
        earlier=Earlier(searches={url: before}),
    )

    # No search sent; the rule read the place's own name; its summary fetched.
    assert done.searches_made == 0 and all("geosearch" not in c for c in calls)
    assert done.geosearches[0].candidate_ref == "node/1" and done.geosearches[0].attempts == []
    assert [f.found_by for f in done.fetched] == ["geosearch"]


def test_fetches_finishing_out_of_order_keep_the_order_planned():
    import threading
    import time as clock

    started = threading.Event()

    def transport(url, timeout):
        # The first page answers last.
        if "Pierwszy" in url:
            started.wait(1.0)
            clock.sleep(0.05)
        else:
            started.set()
        return 200, "application/json", SUMMARY

    places = [
        _ranked(wikipedia=f"pl:{name}").model_copy(update={"ref": f"node/{n}", "osm_id": n})
        for n, name in enumerate(("Pierwszy", "Drugi", "Trzeci"), start=1)
    ]
    done = prefetch_all(places, lang="pl", transport=transport, concurrent=True)

    assert [f.candidate_refs for f in done.fetched] == [["node/1"], ["node/2"], ["node/3"]]
    first, second = done.fetched[0], done.fetched[1]
    assert first.ended_s is not None and second.ended_s is not None
    assert first.ended_s > second.ended_s


def test_a_homepage_the_caller_leaves_is_named_and_not_fetched():
    calls = []

    def transport(url, timeout):
        calls.append(url)
        return 200, "text/html", "<title>Site</title>"

    done = prefetch_all(
        [_ranked(website="https://www.dino.pl/")],
        lang="pl",
        transport=transport,
        sleep=lambda s: None,
        homepage=lambda place, url: "the store holds it",
    )

    assert calls == [] and done.homepages == [
        ("node/1", "https://www.dino.pl/", "the store holds it")
    ]


def test_the_alternatives_and_a_picked_clusters_places_follow_every_pick():
    from gpx_to_trip.models.ranking import RankedCluster, TopicRanking
    from gpx_to_trip.prefetch.fetch import chosen

    def place(n, rank, **update):
        return _ranked().model_copy(
            update={"ref": f"node/{n}", "osm_id": n, "rank": rank, **update}
        )

    pick = place(1, 1, alternative="node/2", tags={"wikipedia": "pl:Rynek"}, cluster="c")
    alternative = place(2, 2)  # linkless: geosearched
    member = place(3, None, cluster="c",
                   tags={"wikipedia": "pl:Ratusz", "website": "https://ratusz.example"})  # fmt: skip
    bare = place(4, None, cluster="c")  # shown, and never geosearched
    past = [place(n, None, cluster="c", tags={"wikipedia": f"pl:Dom {n}"}) for n in range(5, 15)]
    topic = TopicRanking(
        worker="research-sights",
        funnel="places_to_see",
        categories=["attraction"],
        quota=1,
        spans=1,
        places=[pick, alternative, member, bare, *past],
        clusters=[RankedCluster(id="c", from_km=1, to_km=2,
                                representative="node/1",
                                members=["node/1", *(f"node/{n}" for n in range(3, 15))])],
    )  # fmt: skip

    picked, geosearch, skipped = chosen(_ranking(topic), "pl")

    # The cluster is shown to its tenth place, node/11: nothing past it is fetched (D-78a).
    assert [p.ref for p in picked] == [
        *(f"node/{n}" for n in (1, 2, 3)),
        *(f"node/{n}" for n in range(5, 12)),
    ]
    assert geosearch == {"node/2"} and skipped == []
    # A place in a cluster gets its summary, not its website.
    assert "website" not in picked[2].tags


def test_a_service_asking_for_a_long_wait_is_not_asked_for_the_next_page():
    """One refusal past the ceiling: the second summary is not sent, and says why."""
    from email.message import Message

    headers = Message()
    headers["Retry-After"] = "60"
    calls = []

    def transport(url, timeout):
        calls.append(url)
        raise urllib.error.HTTPError(url, 429, "Too Many Requests", headers, None)

    places = [_ranked(wikipedia="pl:Zamek"), _ranked(wikipedia="pl:Kaplica")]
    _, second = prefetch(places, lang="pl", transport=transport, sleep=lambda s: None)

    assert len(calls) == 1
    assert not second.ok and (second.error or "").startswith("not sent")


def test_a_website_is_given_up_on_sooner_than_wikipedia():
    asked = {}

    def transport(url, timeout):
        asked[url.split("/")[2]] = timeout
        return 200, "application/json", SUMMARY

    prefetch(
        [_ranked(wikipedia="pl:Zamek", website="https://example.org/")],
        lang="pl",
        transport=transport,
        sleep=lambda s: None,
    )

    assert asked == {"pl.wikipedia.org": 10.0, "example.org": 5.0}
