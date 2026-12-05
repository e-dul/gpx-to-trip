"""The prefetch (D-80), offline: the references, the parsing, the accounting."""

from __future__ import annotations

import json
import urllib.error

import pytest
from helpers.prefetch_helpers import SUMMARY, _ranked

from gpx_to_trip.prefetch import (
    USER_AGENT,
    prefetch,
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
    assert fetched[0].first_line == "Zamek w Żmigrodzie is a ruined castle."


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
    # One pause between two fetches: the rate limit holds offline too.
    assert len(pauses) == 1


def test_a_place_with_no_reference_is_not_fetched():
    assert references(_ranked(historic="castle"), "pl") == []


def test_the_fetch_identifies_itself_as_discovery_does_with_a_contact():
    # Wikimedia counts a User-Agent with no contact as unidentified (D-80).
    from gpx_to_trip import CONTACT, __version__, overpass

    assert USER_AGENT is overpass.USER_AGENT
    assert USER_AGENT == f"gpx-to-trip/{__version__} ({CONTACT})"
    assert "@" in CONTACT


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


def test_a_call_fetches_the_first_ranked_places_with_a_reference_in_the_rankings_language():
    from gpx_to_trip.models import CandidateRanking, TopicRanking
    from gpx_to_trip.prefetch import chosen, ranking_lang
    from gpx_to_trip.result import Refusal

    tagged = _ranked(wikipedia="pl:Zamek").model_copy(update={"rank": 2})
    bare = _ranked().model_copy(update={"ref": "node/2", "osm_id": 2, "rank": 1})
    topic = TopicRanking(
        worker="research-sights",
        funnel="places_to_see",
        categories=["attraction"],
        quota=4,
        spans=1,
        places=[bare, tagged],
    )
    ranking = CandidateRanking(
        day=1,
        from_km=0.0,
        to_km=60.0,
        budget="default",
        cluster_factor=3.0,
        places="p",
        topics=[topic],
    )

    assert ranking_lang(ranking) == "pl"
    picked, geosearch, skipped = chosen(ranking, "pl", 5)
    # The bare sight is in the sights' first ranks (the quota, 4): geosearched.
    assert [p.ref for p in picked] == ["node/2", "node/1"] and skipped == []
    assert geosearch == {"node/2"}
    picked, geosearch, skipped = chosen(
        ranking.model_copy(update={"topics": [topic.model_copy(update={"quota": 0})]}), "pl", 5
    )
    assert [p.ref for p in picked] == ["node/1"] and skipped == ["node/2"] and not geosearch
    with pytest.raises(Refusal) as limit:
        chosen(ranking, "pl", 0)
    assert limit.value.code == "prefetch_limit_invalid"
