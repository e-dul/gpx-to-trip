"""The prefetch's pace (D-80): one Wikimedia budget, a lane per other server, the retry."""

from __future__ import annotations

import pytest

from gpx_to_trip.constants.network import RETRY_CEILING_S, WIKIMEDIA_PER_MINUTE
from gpx_to_trip.prefetch.pace import Pace, lane, retry_wait, wikimedia


@pytest.mark.parametrize(
    ("url", "counted"),
    [
        ("https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek", True),
        ("https://en.wikipedia.org/w/api.php?action=query", True),
        ("https://www.wikidata.org/wiki/Special:EntityData/Q1.json", True),
        ("https://www.marketdino.pl/", False),
        ("https://wikipedia.example.org/", False),
    ],
)
def test_wikipedia_and_wikidata_share_one_budget_and_nothing_else_does(url, counted):
    assert wikimedia(url) is counted


def test_a_geosearch_waits_in_its_own_lane_and_a_website_in_its_servers():
    summary = "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek"
    assert lane(summary) == "wikimedia"
    assert lane(summary, geosearch=True) == "geosearch"
    assert lane("https://zabka.pl/sklep/1") == "zabka.pl"


def test_the_ceiling_is_the_owners():
    assert RETRY_CEILING_S == 15.0
    assert retry_wait("15") == 15.0 and retry_wait("15.5") is None


def test_a_lane_is_spaced_by_its_interval_and_wikimedias_summaries_are_not():
    now = [0.0]
    pauses: list[float] = []

    def sleep(seconds: float) -> None:
        pauses.append(seconds)
        now[0] += seconds

    pace = Pace(sleep=sleep, interval_s=1.0, concurrent=False, monotonic=lambda: now[0])
    for _ in range(2):
        with pace.request("https://pl.wikipedia.org/api/rest_v1/page/summary/A"):
            pass
    assert pauses == []
    for _ in range(2):
        with pace.request("https://example.org/a"):
            now[0] += 0.25
    assert pauses == [1.0]


def test_a_retrys_wait_counts_as_the_lanes_interval():
    now = [0.0]
    pauses: list[float] = []

    def sleep(seconds: float) -> None:
        pauses.append(seconds)
        now[0] += seconds

    pace = Pace(sleep=sleep, interval_s=1.0, concurrent=False, monotonic=lambda: now[0])
    url = "https://pl.wikipedia.org/w/api.php?list=geosearch"
    with pace.request(url, geosearch=True):
        pass
    pace.backoff(url, 3.0, geosearch=True)
    with pace.request(url, geosearch=True):
        pass
    assert pauses == [3.0]


def test_a_minute_holds_at_most_the_budgets_requests():
    now = [0.0]
    pauses: list[float] = []

    def sleep(seconds: float) -> None:
        pauses.append(seconds)
        now[0] += seconds

    pace = Pace(sleep=sleep, interval_s=0.0, concurrent=False, monotonic=lambda: now[0])
    for _ in range(WIKIMEDIA_PER_MINUTE):
        with pace.request("https://pl.wikipedia.org/api/rest_v1/page/summary/A"):
            now[0] += 0.01
    assert pauses == []
    with pace.request("https://pl.wikipedia.org/api/rest_v1/page/summary/A"):
        pass
    # The first of the minute's requests started at 0: the next waits for 60 s.
    assert len(pauses) == 1 and pauses[0] == pytest.approx(60.0 - WIKIMEDIA_PER_MINUTE * 0.01)
