"""The network records: what a call counts of its answers."""

from __future__ import annotations

from datetime import UTC, datetime

from gpx_to_trip.types.network import Carried, Fetched, FetchResult, Prefetched

_WHEN = datetime(2026, 1, 2, tzinfo=UTC)


def test_an_answer_counts_its_elements():
    result = FetchResult({"elements": [{}, {}]}, "", _WHEN, cached=False)

    assert result.elements == 2


def test_a_call_keeps_what_it_fetched_apart_from_what_it_carried():
    fetched = Fetched(
        candidate_refs=["node/1"],
        kind="website",
        url="https://example.org",
        ok=False,
        body=None,
        content_type=None,
        title=None,
        first_line=None,
        extract=None,
        error="timeout",
        elapsed_s=1.0,
        retrieved_at=_WHEN,
    )
    carried = Carried(("tag", "https://example.com"), ["node/2"])

    done = Prefetched(planned=[carried, fetched])

    assert done.fetched == [fetched]
    assert done.carried == [carried]
