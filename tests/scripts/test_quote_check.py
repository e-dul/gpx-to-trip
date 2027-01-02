"""scripts/measure/quote_check.py: a quote told from its page's own text, offline."""

from __future__ import annotations

import importlib.util
import json
import sys

import pytest
from helpers.paths import REPO_ROOT

from gpx_to_trip.constants.network import MAX_TEXT_CHARS
from gpx_to_trip_tools.asking import Asker

_SCRIPT = REPO_ROOT / "scripts" / "measure" / "quote_check.py"
_spec = importlib.util.spec_from_file_location("quote_check", _SCRIPT)
check = importlib.util.module_from_spec(_spec)
sys.modules["quote_check"] = check
_spec.loader.exec_module(check)

URL = "https://fort.example/hours"
HTML = "<body><p>Listopad – marzec: <b>10.00–17.00</b></p><p>Bilet <a href='/b'>normalny</a> 30 zł</p></body>"
BRIEF = "workers/brief-research-sights-v1.json"


def _asker(asked: list[str], body: str = HTML, kind: str = "text/html") -> Asker:
    def get(url, timeout):
        asked.append(url)
        return 200, kind, body

    return Asker(get, sleep=lambda s: None)


def _never() -> Asker:
    def sent(*args):
        raise AssertionError("a request was sent")

    return Asker(sent, sent, sent, sleep=lambda s: None)


def _trial(tmp_path, claim: str, url: str = URL, prefetched: list | None = None):
    """One kept trial: its record, run, brief, result and the worker's transcript."""
    results = tmp_path / "T" / "results"
    run = results / "runs" / "sights-constant-1-R"
    (run / "workers" / "inbox").mkdir(parents=True)
    record = {"trial": 1, "run": "R", "session": "S", "brief": BRIEF}
    (results / "worker-sights-constant-trial-1.json").write_text(json.dumps(record))
    brief = {
        "output_path": "/gone/R/workers/inbox/r.json",
        "candidates": [{"prefetched": prefetched or []}],
    }
    (run / BRIEF).write_text(json.dumps(brief))
    claims = {"hours": {"status": "confirmed", "source_ids": ["s1"]}}
    result = {
        "candidates": [{"claims": claims}],
        "sources": [{"id": "s1", "url": url, "claim": claim}],
    }
    (run / "workers" / "inbox" / "r.json").write_text(json.dumps(result))
    folder = check._project_folder((tmp_path / "T" / "repo").resolve())
    workers = tmp_path / "projects" / folder / "S" / "subagents"
    workers.mkdir(parents=True)
    (tmp_path / "projects" / folder / "S.jsonl").write_text("")
    use = {"type": "tool_use", "id": "t", "name": "WebFetch", "input": {"url": URL, "prompt": "?"}}
    said = {"type": "tool_result", "tool_use_id": "t", "content": "Open 10 to 17 in winter."}
    rows = [
        {"type": "user", "message": {"content": BRIEF}},
        {"type": "assistant", "message": {"content": [use]}},
        {"type": "user", "message": {"content": [said]}},
    ]
    (workers / "agent-a.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    return results, tmp_path / "projects"


def _found(results, projects, asker, capsys) -> dict[str, str]:
    assert check.main([str(results), "--send", "--json"], asker, projects) == 0
    return json.loads(capsys.readouterr().out)[0]["found"]


@pytest.mark.parametrize(
    ("quote", "expected"),
    [
        ("listopad - marzec: 10:00 - 17:00", "page"),
        ("Bilet normalny 30 zł", "page"),
        ("Listopad … 30 zł", "page"),
        ("Bilet normalny 30 zl", "page"),
        ("Open 10 to 17 in winter", "summary"),
        ("Listopad … in winter", "nowhere"),
        ("0.00–17.00", "nowhere"),
        ("Zamknięte w poniedziałki", "nowhere"),
    ],
)
def test_a_quote_is_placed_by_where_its_words_stand(tmp_path, capsys, quote, expected):
    results, projects = _trial(tmp_path, f"Hours: «{quote}»")
    assert _found(results, projects, _asker([]), capsys) == {quote: expected}


@pytest.mark.parametrize(
    ("body", "kind"),
    [("%PDF", "application/pdf"), ("<p>Godziny \ufffd</p>", "text/html"), ("", "text/html")],
)
def test_a_page_that_cannot_be_read_settles_nothing(tmp_path, capsys, body, kind):
    results, projects = _trial(tmp_path, "«Open 10 to 17 in winter»")
    found = _found(results, projects, _asker([], body, kind), capsys)
    assert found == {"Open 10 to 17 in winter": "unknown"}


def test_a_kept_page_is_read_past_the_prefetchs_cut(tmp_path, capsys):
    """Five quotes of a run stood past it, and none could be placed (slaskie.travel)."""
    long = f"<p>{'słowo ' * MAX_TEXT_CHARS}</p><p>Wstęp jest wolny.</p>"
    results, projects = _trial(tmp_path, "«Wstep jest wolny» «Wstęp płatny»")
    found = _found(results, projects, _asker([], long), capsys)
    assert found == {"Wstep jest wolny": "page", "Wstęp płatny": "nowhere"}


def test_without_send_the_pages_are_listed_and_none_is_asked_for(tmp_path, capsys):
    results, projects = _trial(tmp_path, "«Listopad»")
    assert check.main([str(results)], _never(), projects) == 0
    said = capsys.readouterr().out
    assert "1 pages to ask for" in said and URL in said
    assert not (results / "pages").exists()


def test_a_page_is_asked_for_once(tmp_path, capsys):
    results, projects = _trial(tmp_path, "«Listopad»")
    asked: list[str] = []
    _found(results, projects, _asker(asked), capsys)
    _found(results, projects, _never(), capsys)
    assert asked == [URL]


def test_a_prefetched_page_is_read_from_the_run(tmp_path, capsys):
    page = {"source_id": "s1", "url": URL, "text": "workers/prefetch/s1.txt"}
    results, projects = _trial(tmp_path, "«Listopad»", prefetched=[page])
    text = results / "runs" / "sights-constant-1-R" / page["text"]
    text.parent.mkdir()
    text.write_text("Listopad")
    assert _found(results, projects, _never(), capsys) == {"Listopad": "page"}


def test_a_source_with_no_quote_is_counted_and_asks_for_nothing(tmp_path, capsys):
    results, projects = _trial(tmp_path, "Winter opening hours")
    assert check.main([str(results), "--send"], _never(), projects) == 0
    said = capsys.readouterr().out
    assert "| sights-constant | 1 | 1 | 0 | 0 |" in said and "no quote" in said


def test_a_folder_with_no_trial_is_refused(tmp_path, capsys):
    assert check.main([str(tmp_path)], _never(), tmp_path) == 1
    assert "no worker trial" in capsys.readouterr().err


def _run(tmp_path, session: str | None = "S"):
    """The same worker in a planned run: its manifest, the brief's row and the session's transcript."""
    results, projects = _trial(tmp_path, "Hours: «Listopad – marzec»")
    run = tmp_path / "runs" / "R"
    run.parent.mkdir()
    (results / "runs" / "sights-constant-1-R").rename(run)
    (run / "manifest.json").write_text(json.dumps({"run_id": "R", "planner_session": session}))
    (run / "documents.jsonl").write_text(json.dumps({"path": BRIEF, "kind": "brief"}) + "\n")
    (worker,) = projects.glob("*/S/subagents/agent-a.jsonl")
    worker.write_text(worker.read_text().replace(BRIEF, f"runs/R/{BRIEF}"))
    return run, projects


def test_a_runs_quotes_are_read_by_its_briefs_and_its_pages_kept_beside_it(tmp_path, capsys):
    run, projects = _run(tmp_path)
    before = sorted(run.rglob("*"))
    asked: list[str] = []
    assert check.main([str(run), "--send", "--json"], _asker(asked), projects) == 0
    (source,) = json.loads(capsys.readouterr().out)
    assert (source["trial"], source["read"]) == ("r", "fetch")
    assert source["found"] == {"Listopad – marzec": "page"} and asked == [URL]
    assert len(list((tmp_path / "runs" / "R-quotes").iterdir())) == 1
    assert sorted(run.rglob("*")) == before, "a closed run is not written into"
    assert check.main([str(run)], _never(), projects) == 0
    assert "| r | 1 | 1 | 1 | 1 | 1 |" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("session", "reason"), [(None, "names no session"), ("another", "another is gone")]
)
def test_a_run_whose_transcript_cannot_be_found_is_refused(tmp_path, capsys, session, reason):
    run, projects = _run(tmp_path, session)
    assert check.main([str(run)], _never(), projects) == 1
    assert reason in capsys.readouterr().err
