"""What a fetch becomes in the run: a source, an entry per candidate, an issue (D-80)."""

from __future__ import annotations

from gpx_to_trip.types.network import Fetched


def _fetched(ok: bool = True, refs=("node/1",)):
    from datetime import UTC, datetime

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


def test_a_fetch_is_recorded_once_as_a_source_and_once_per_candidate_it_served():
    from gpx_to_trip.prefetch.records import fetch_entries, fetch_source, prefetch_issues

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


# --- The geosearch of a linkless sight (D-80) -------------------------------------
