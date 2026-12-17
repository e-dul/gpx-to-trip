"""What a fetch becomes in the run: a source, an entry per candidate, an issue (D-80)."""

from __future__ import annotations

from datetime import UTC, datetime

from gpx_to_trip.models.prefetch import Prefetch, PrefetchedReference
from gpx_to_trip.prefetch.records import first_lines, held_by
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


def _call(*entries: PrefetchedReference) -> Prefetch:
    return Prefetch(
        version=1,
        run_id="run",
        created_at=datetime(2026, 6, 1, tzinfo=UTC),
        ranking="places/ranking.json",
        made=len(entries),
        failed=0,
        elapsed_s=0.0,
        fetched=list(entries),
    )


def _page(line: str | None, ok: bool = True, carried_from: str | None = None):
    return PrefetchedReference(
        candidate_ref="node/1",
        kind="website",
        found_by="tag",
        url="https://example.test/",
        ok=ok,
        source_id="prefetch-1-1" if ok else None,
        first_line=line,
        carried_from=carried_from,
    )


def test_a_page_is_held_by_the_call_that_fetched_it_and_a_failed_one_by_none():
    first, again = _call(_page("Castle")), _call(_page("Castle", carried_from="a.json"))
    earlier, held, _ = held_by([("a.json", first), ("b.json", again)])
    key = ("tag", "https://example.test/")
    assert earlier.fetches == {key}
    assert held["pages"][key][1] == "a.json"
    assert held_by([("a.json", _call(_page(None, ok=False)))])[0].fetches == set()


def test_the_first_line_is_the_newest_calls_that_has_one():
    newest, older = _call(_page("New")), _call(_page("Old"))
    assert first_lines([newest, older]) == {"node/1": "New"}
    assert first_lines([_call(_page(None, ok=False)), older]) == {"node/1": "Old"}
