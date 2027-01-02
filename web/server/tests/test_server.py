"""The routes and the debug view, through the server."""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from gpx_to_trip_tools import session_cost
from gpx_to_trip_web.api.app import create_app
from gpx_to_trip_web.api.schema import schema
from gpx_to_trip_web.debug.turns import analysis, message_debug, turn_content
from gpx_to_trip_web.library.recording import Document
from gpx_to_trip_web.library.runs import Library, NotFound
from gpx_to_trip_web.session.sessions import Sessions

CLIENT = Path(__file__).resolve().parents[2] / "client"
EXAMPLES = CLIENT.parents[1] / "example"


class Only:
    """A library of one recording, already open."""

    def __init__(self, recording) -> None:
        self.recording = recording

    def entries(self):
        return []

    def open(self, name):
        if name != self.recording.run_id:
            raise NotFound(name)
        return self.recording


def client_of(recording, **options) -> TestClient:
    app = create_app(Only(recording), recording.run_id, **options)
    return TestClient(app, base_url="http://127.0.0.1")


def test_the_debug_view_counts_every_turn_once(played):
    riders = [m.text for m in played.messages if m.role == "rider"]
    views = [message_debug(played, i) for i in range(len(riders))]
    assert [v.rider for v in views] == [r["text"] for r in analysis(played)["riders"]]
    indexes = [t.index for v in views for t in v.turns]
    assert len(indexes) == len(set(indexes)) > 0
    assert set(indexes) <= {t["index"] for t in analysis(played)["turns"]}
    assert turn_content(played, indexes[0]).calls


def test_a_messages_cost_is_its_turns_and_unknown_where_one_has_no_price(played):
    ids = {t["index"]: t["message_id"] for t in analysis(played)["turns"]}
    priced = session_cost.turn_costs(played.transcript)
    view = message_debug(played, 0)
    turns = [ids[t.index] for t in view.turns]
    assert view.cost_usd == sum(priced[t] for t in turns) > 0
    played.keep("costs", dict)[turns[-1]] = None
    try:
        assert message_debug(played, 0).cost_usd is None
    finally:
        played.keep("costs", dict)[turns[-1]] = priced[turns[-1]]


def test_the_server_answers_for_the_run_and_nothing_else(played):
    client = client_of(played)
    api = f"/api/runs/{played.run_id}"
    run = client.get(api).json()
    last = len(run["moments"]) - 1
    reports = client.get(f"{api}/state/{last}").json()["reports"]
    assert reports == [d.number for d in played.documents if d.kind == "report"]
    newest = f"/report/{played.run_id}/report-v{reports[-1]}"
    assert client.get(f"{newest}.html").status_code == 200
    assert client.get(f"{newest}/map.svg").headers["content-type"] == "image/svg+xml"
    assert client.get(f"{api}/debug/message/0").json()["turns"]
    for missing in (
        f"{api}/state/-1",
        f"{api}/state/{last + 1}",
        f"{api}/debug/message/99",
        f"{api}/debug/message/-1",
        f"{api}/debug/turn/9999",
        f"/report/{played.run_id}/report-v99.html",
        "/api/runs/another-run",
        "/api/runs/..%2F..%2Fsrc",
        f"/report/another-run/report-v{reports[-1]}/map.svg",
        f"{newest}/..%2F..%2Fmanifest.svg",
    ):
        assert client.get(missing).status_code == 404, missing


def test_without_its_transcript_a_run_is_shown_and_its_debug_view_says_why(replayed):
    client = client_of(replace(replayed, transcript=None))
    api = f"/api/runs/{replayed.run_id}"
    assert client.get(f"{api}/state/0").status_code == 200
    for view in ("message/0", "turn/1"):
        answer = client.get(f"{api}/debug/{view}")
        assert (answer.status_code, "transcript is not here" in answer.text) == (404, True)


def test_a_report_is_read_where_its_run_holds_it(written):
    """The oldest runs hold a report in the run's own folder, with no drawings."""
    (written.folder / "report-v1.md").write_text("# An older report", encoding="utf-8")
    written.documents.append(Document(written.created_at, "report", "report-v1.md"))
    client = client_of(written)
    assert "An older report" in client.get("/report/written/report-v1.html").text
    assert client.get("/report/written/report-v1/map.svg").status_code == 404


def test_a_browser_never_reuses_a_copy_unasked(replayed, tmp_path):
    """Runs opened one after the other share an address, and a drawing its name."""
    (tmp_path / "index.html").write_text("the client", encoding="utf-8")
    client = client_of(replayed, client=tmp_path)
    for path in ("/", "/api/runs", f"/report/{replayed.run_id}/report-v1/map.svg"):
        answer = client.get(path)
        assert (answer.status_code, answer.headers["cache-control"]) == (200, "no-cache"), path


def test_another_host_is_refused(written):
    """D-115: a page elsewhere cannot read the run through its own domain."""
    client = client_of(written)
    assert client.get("/api/runs").status_code == 200
    assert client.get("/api/runs", headers={"Host": "elsewhere.example"}).status_code == 400


def test_a_reports_drawings_are_shown_in_its_sandboxed_frame(replayed):
    """Firefox asks for them with ``Origin: null``; Chrome sends no origin."""
    drawing = f"/report/{replayed.run_id}/report-v1/map.svg"
    assert client_of(replayed).get(drawing, headers={"Origin": "null"}).status_code == 200


def test_a_message_never_passes_html_through(written):
    text = client_of(written).get("/api/runs/written/state/0").json()["chat"][0]["text"]
    assert "<b>" not in text and "&lt;b&gt;" in text


def test_the_client_is_served_beside_the_routes(written, tmp_path):
    (tmp_path / "index.html").write_text("the client", encoding="utf-8")
    client = client_of(written, client=tmp_path)
    assert client.get("/").text == "the client"
    assert client.get("/api/runs").json()["opened"] == "written"


def test_the_newest_run_that_can_be_shown_is_opened_first(replayed_files, tmp_path):
    """Asked for with each page, so a run made since is the one opened."""
    run, transcript = replayed_files
    client = TestClient(
        create_app(Library(tmp_path, transcript.parent.parent)), base_url="http://127.0.0.1"
    )
    assert client.get("/api/runs").json()["opened"] is None
    shutil.copytree(run, tmp_path / run.name)
    assert client.get("/api/runs").json()["opened"] == run.name
    newest = client.get(f"/api/runs/{run.name}/state").json()
    said = [item["text"] for item in newest["chat"] if item["kind"] == "planner"]
    assert newest["reports"] and "The report is written." in said[-1]


def test_a_track_file_is_kept_where_the_planner_reads_it(tmp_path):
    held = Sessions(Library(tmp_path / "runs", tmp_path), cwd=tmp_path, projects=tmp_path)
    client = TestClient(
        create_app(Library(tmp_path / "runs", tmp_path), sessions=held),
        base_url="http://127.0.0.1",
    )
    (tmp_path / "example").mkdir()
    shutil.copy(EXAMPLES / "single-day.gpx", tmp_path / "example")
    shutil.copy(EXAMPLES / "request.json", tmp_path / "example")

    def keep(name: str, content: bytes):
        gpx = {"Content-Type": "application/gpx+xml"}
        return client.post("/api/tracks", params={"name": name}, content=content, headers=gpx)

    one, other = ((EXAMPLES / f"{n}.gpx").read_bytes() for n in ("single-day", "multi-day"))
    kept = keep("../../My ride (1).GPX", one).json()
    assert kept == {"path": "private/tracks/My-ride-1.gpx", "name": "My-ride-1", "example": False}
    assert (tmp_path / kept["path"]).read_bytes() == one
    assert keep("My ride (1).gpx", one).json() == kept
    second = keep("My-ride-1.gpx", other).json()["path"]
    assert second == "private/tracks/My-ride-1-2.gpx"
    assert (tmp_path / kept["path"]).read_bytes() == one
    refused = keep("notes.gpx", b"not a track")
    assert (refused.status_code, "notes.gpx" in refused.json()["detail"]) == (422, True)
    assert ".tmp" not in refused.json()["detail"]
    listed = client.get("/api/tracks").json()
    assert {t["path"] for t in listed[:2]} == {kept["path"], second}
    assert [t["path"] for t in listed[2:]] == ["example/single-day.gpx"]
    assert len(list((tmp_path / "private" / "tracks").iterdir())) == 2


def test_the_clients_types_are_of_this_api():
    """D-114: `npm run types` in web/client writes both files again after a change."""
    assert (CLIENT / "openapi.json").read_text(encoding="utf-8") == schema()
