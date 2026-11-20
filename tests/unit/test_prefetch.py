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
