"""The prefetch (D-80), offline: the references, the parsing, the accounting."""

from __future__ import annotations

import json
import urllib.error

from gpx_to_trip.models import RankedPlace
from gpx_to_trip.prefetch import USER_AGENT, prefetch, references


def _ranked(**tags) -> RankedPlace:
    return RankedPlace(
        ref="node/1",
        osm_type="node",
        osm_id=1,
        name="Zamek",
        categories=["attraction"],
        at_km=1.6,
        offset_m=40.0,
        lat=51.4,
        lon=16.9,
        tags=tags,
    )


SUMMARY = json.dumps(
    {
        "title": "Zamek w Żmigrodzie",
        "description": "ruined castle in Żmigród",
        "extract": "Zamek w Żmigrodzie is a ruined castle. It stands in a park.",
    }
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


def test_the_fetch_identifies_itself_as_discovery_does():
    assert USER_AGENT.startswith("gpx-to-trip/")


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


def test_a_website_is_kept_as_its_readable_text_and_links():
    from gpx_to_trip.prefetch import page_text

    page = (
        "<html><head><title>T</title><style>p{}</style><script>var x=1</script></head>"
        '<body><nav><a href="/menu">Menu</a></nav><h1>Gospoda</h1>'
        "<table><tr><td>Sobota</td><td>12-21</td></tr>"
        "<tr><td>Niedziela</td><td>12-21</td></tr></table>"
        '<p>Napisz: <a href="mailto:a@b.pl">mail</a> lub <a href="https://x.pl/k">kontakt</a></p>'
        "</body></html>"
    )

    text = page_text(page, "https://gospoda.pl/o-nas/")

    assert text.splitlines() == [
        "[Menu](https://gospoda.pl/menu)",
        "Gospoda",
        "Sobota | 12-21",
        "Niedziela | 12-21",
        "Napisz: mail lub [kontakt](https://x.pl/k)",
    ]
    assert "var x" not in text and "p{}" not in text


def test_the_readable_text_is_bounded():
    from gpx_to_trip.prefetch import MAX_TEXT_CHARS, page_text

    text = page_text("".join(f"<p>line {i}</p>" for i in range(20_000)), "https://e.pl")

    assert len(text) <= MAX_TEXT_CHARS + 40
    assert text.endswith("[cut: the page continues]")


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


def _fetched(ok: bool = True, refs=("node/1",)):
    from datetime import UTC, datetime

    from gpx_to_trip.prefetch import Fetched

    return Fetched(
        candidate_refs=list(refs),
        kind="wikipedia",
        url="https://pl.wikipedia.org/x",
        ok=ok,
        body="{}" if ok else None,
        content_type="application/json",
        title="Zamek" if ok else None,
        first_line="Zamek is a castle." if ok else None,
        extract=None,
        error=None if ok else "timeout",
        elapsed_s=0.2,
        retrieved_at=datetime(2026, 11, 1, tzinfo=UTC),
    )


def test_a_call_fetches_the_first_ranked_places_with_a_reference_in_the_rankings_language():
    import pytest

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
    picked, skipped = chosen(ranking, "pl", 5)
    assert [p.ref for p in picked] == ["node/1"] and skipped == ["node/2"]
    with pytest.raises(Refusal) as limit:
        chosen(ranking, "pl", 0)
    assert limit.value.code == "prefetch_limit_invalid"


def test_a_fetch_is_recorded_once_as_a_source_and_once_per_candidate_it_served():
    from gpx_to_trip.prefetch import fetch_entries, fetch_source, prefetch_issues

    fetch = _fetched(refs=("node/1", "node/2"))

    source = fetch_source(fetch, "prefetch-1-1", {"node/1": "Zamek", "node/2": None})
    entries = fetch_entries(fetch, "prefetch-1-1", "workers/prefetch/raw.json", None)
    failed = fetch_entries(_fetched(ok=False), None, None, None)

    assert (source.tier, source.claim) == ("crowd_sourced", "identity of Zamek, node/2")
    assert source.retrieved_at == fetch.retrieved_at
    assert [e.candidate_ref for e in entries] == ["node/1", "node/2"]
    assert prefetch_issues(2, 0, entries) == []
    (issue,) = prefetch_issues(2, 1, [*entries, *failed])
    assert issue.code == "prefetch_failed" and issue.detail["failures"][0]["error"] == "timeout"
