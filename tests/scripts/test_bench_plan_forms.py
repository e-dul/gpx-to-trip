"""The query-form benchmark, offline: its queries answered by a small stand-in for Overpass."""

from __future__ import annotations

import importlib.util
import itertools
import json
import re
import sys
import urllib.error

import pytest
from helpers.paths import REPO_ROOT

from gpx_to_trip.constants.network import DEFAULT_QUERY_BUDGET
from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.discovery import category_geometry
from gpx_to_trip.overpass_query import group_queries

_SCRIPT = REPO_ROOT / "scripts" / "measure" / "bench_plan_forms.py"
_spec = importlib.util.spec_from_file_location("bench_plan_forms", _SCRIPT)
bench = importlib.util.module_from_spec(_spec)
sys.modules["bench_plan_forms"] = bench
_spec.loader.exec_module(bench)

AREA = bench.Area("sudety", "example/single-day.gpx", 0, 50)
COMBINED = [form for form in bench.FORMS if form != "today"]


@pytest.fixture(scope="module")
def index():
    return bench.area_index(AREA, REPO_ROOT)


# --- a stand-in for the server --------------------------------------------------

_STATEMENT = re.compile(
    r"^\s*nwr(?:\.(?P<set>\w+))?(?P<filters>(?:\[[^\]]*\])*)(?:\((?P<box>[^)]*)\))?;$"
)
_FILTER = re.compile(r'\["(\w+)"(?:(!?=)"([^"]*)")?\]')


def _holds(tags, filters):
    for key, sign, value in _FILTER.findall(filters):
        if sign == "=" and tags.get(key) != value:
            return False
        if sign == "!=" and tags.get(key) == value:
            return False
        if not sign and key not in tags:
            return False
    return True


def answer(query, world):
    """The elements of ``world`` a query selects: unions, named sets, filters and rectangles."""
    sets, union = {}, {}
    for line in query.splitlines()[1:]:
        if line == "(":
            union = {}
        elif line.startswith(")->."):
            sets[line[4:-1]] = union
        elif statement := _STATEMENT.match(line):
            held = sets[statement["set"]] if statement["set"] else world
            for key, element in held.items():
                if statement["box"]:
                    south, west, north, east = map(float, statement["box"].split(","))
                    if not (south <= element["lat"] <= north and west <= element["lon"] <= east):
                        continue
                if _holds(element["tags"], statement["filters"]):
                    union[key] = element
        else:
            assert line in (");", "out center tags;"), line
    return list(union.values())


def body(elements, **more):
    envelope = {"osm3s": {"timestamp_osm_base": "2026-12-30T20:20:00Z"}, "elements": elements}
    return json.dumps({**envelope, **more})


KINDS = [
    {"tourism": "hotel"},
    {"tourism": "information"},
    {"tourism": "viewpoint", "name": "Widok"},
    {"tourism": "picnic_site"},
    {"amenity": "restaurant", "tourism": "guest_house", "name": "Zajazd"},
    {"amenity": "bench"},
    {"amenity": "marketplace"},
    {"amenity": "shelter"},
    {"shop": "bakery"},
    {"shop": "hairdresser"},
    {"historic": "castle", "name": "Zamek"},
    {"historic": "building"},
    {"historic": "building", "name": "Dwór"},
    {"historic": "wayside_cross"},
    {"place": "village", "name": "Wieś"},
    {"place": "locality", "name": "Pole"},
    {"natural": "water", "name": "Staw"},
    {"natural": "water"},
    {"natural": "water", "name": "Rów", "water": "canal"},
    {"natural": "tree"},
    {"natural": "peak"},
    {"mountain_pass": "yes", "highway": "tertiary"},
    {"leisure": "park", "name": "Park"},
    {"leisure": "pitch"},
    {"highway": "bus_stop", "public_transport": "platform"},
]


@pytest.fixture(scope="module")
def world(index):
    """Every kind at several distances from the track, all along it."""
    found = {}
    for at in range(0, len(index.points), 40):
        point = index.points[at]
        for offset in (0.0, 0.007, 0.012, 0.02, 0.03, 0.05):
            for tags in KINDS:
                osm_id = len(found) + 1
                found[osm_id] = {
                    "type": "node",
                    "id": osm_id,
                    "lat": point.lat + offset,
                    "lon": point.lon,
                    "tags": tags,
                }
    return found


# --- the queries ----------------------------------------------------------------


def test_todays_form_is_what_the_package_sends(index):
    sent = [r.query for r in bench.form_requests(AREA, "today", index)]
    names = [name for group in bench.GROUPS.values() for name in group]
    expected = [
        request.query
        for name in names
        for request in group_queries(
            CATEGORIES[name],
            category_geometry(CATEGORIES[name], index.points, index.distances_m),
            timeout_s=bench.QUERY_TIMEOUT_S,
        )
    ]
    assert sent == expected


def test_the_groups_hold_every_first_pass_category_and_the_nights():
    first_pass = {name for name, category in CATEGORIES.items() if category.first_pass}
    grouped = [name for group in bench.GROUPS.values() for name in group]
    assert sorted(grouped) == sorted(first_pass | {"overnight"})


def _statements(requests):
    return sorted(
        line.strip() for r in requests for line in r.query.splitlines() if line.startswith("  nwr")
    )


def test_the_union_holds_exactly_todays_statements(index):
    union = bench.form_requests(AREA, "union", index)
    assert _statements(union) == _statements(bench.form_requests(AREA, "today", index))
    assert len(union) == len(bench.GROUPS)


def test_a_long_stretch_is_cut_at_the_query_budget():
    whole = bench.Area("whole", "example/multi-day-alt.gpx", 0, 200)
    requests = bench.form_requests(whole, "union", bench.area_index(whole, REPO_ROOT))
    assert [r.id for r in requests if r.group == "first"] == [
        "whole.union.first.1",
        "whole.union.first.2",
    ]
    assert max(r.statements for r in requests) <= DEFAULT_QUERY_BUDGET


def test_a_shared_key_is_selected_once_per_rectangle_and_filtered_exactly(index):
    first = bench.form_requests(AREA, "set", index)[0].query
    rectangles = len(category_geometry(CATEGORIES["food"], index.points, index.distances_m))
    assert first.count('nwr["amenity"](') == rectangles
    assert first.count('nwr.amenity["amenity"="cafe"];') == 1
    assert '["amenity"="cafe"](' not in first


def test_no_form_asks_for_any_natural_or_any_highway(index):
    for form in bench.FORMS:
        for request in bench.form_requests(AREA, form, index):
            assert 'nwr["natural"](' not in request.query
            assert 'nwr["highway"](' not in request.query


@pytest.mark.parametrize("form", COMBINED)
def test_a_combined_answer_sorts_into_todays_places(form, index, world):
    def places(which):
        found = {}
        for request in bench.form_requests(AREA, which, index):
            elements = answer(request.query, world)
            for name in request.categories:
                found.setdefault(name, set()).update(
                    bench.sorted_places(elements, name, index, by_tags=which != "today")
                )
        return found

    today = places("today")
    assert all(today.values()), "every category must have something to lose"
    assert places(form) == today


def test_a_way_past_the_kinds_own_rectangles_shows_as_one_more(index):
    """Its centre does not say whether it reaches in, so it is not dropped unseen."""
    point = index.points[0]
    past = {"id": 1, "lat": point.lat - 0.03, "lon": point.lon, "tags": {"tourism": "viewpoint"}}
    kept = {
        kind: bench.sorted_places([{"type": kind, **past}], "attraction", index, by_tags=True)
        for kind in ("node", "way")
    }
    assert kept == {"node": set(), "way": {("way", 1)}}


# --- the order ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "forms", "count"),
    [
        ("pilot", bench.FORMS, 26),
        ("full-1", ("today", "set"), 36),
        ("full-2", ("today", "set"), 36),
        ("full-1", ("today", "set", "broad"), 44),
        ("full-2", ("today", "set", "broad"), 44),
    ],
)
def test_a_session_takes_turns_between_areas(name, forms, count):
    plan = bench.session_plan(bench.SESSIONS[name], forms, REPO_ROOT)
    assert len(plan) == count
    assert len({request.id for request in plan}) == count
    assert all(a.area != b.area for a, b in itertools.pairwise(plan))


def test_each_form_goes_first_as_often_as_the_other():
    firsts = [bench.forms_order(("today", "set"), number)[0] for number in range(4)]
    assert sorted(firsts) == ["set", "set", "today", "today"]
    assert bench.forms_order(bench.FORMS, 1) == bench.forms_order(bench.FORMS, 0)[::-1]


def test_no_stretch_is_asked_in_two_sessions():
    areas = [area for session in bench.SESSIONS.values() for area in session.areas]
    for number, one in enumerate(areas):
        for other in areas[number + 1 :]:
            assert (
                one.gpx != other.gpx or one.to_km <= other.from_km or other.to_km <= one.from_km
            ), (one.name, other.name)


def test_the_small_requests_change_and_keep_off_every_sessions_stretch():
    small = bench.between_requests(43, REPO_ROOT)
    assert len({(request.area, request.categories) for request in small}) == 43
    assert len({request.id for request in small}) == 43
    assert all(a.area != b.area for a, b in itertools.pairwise(small))
    timed = [area for session in bench.SESSIONS.values() for area in session.areas]
    for area in bench.BETWEEN:
        assert len(bench.area_index(area, REPO_ROOT).points) > 1
        for other in timed:
            assert (
                area.gpx != other.gpx
                or area.to_km + 5 <= other.from_km
                or other.to_km + 5 <= area.from_km
            ), (area.name, other.name)


# --- sending --------------------------------------------------------------------


def _run(tmp_path, transport, between=()):
    plan = bench.session_plan(
        bench.Session((AREA, bench.SESSIONS["pilot"].areas[0]), 30), ("today", "union"), REPO_ROOT
    )
    slept = []
    now = [0.0]

    def sleep(seconds):
        slept.append(seconds)
        now[0] += seconds

    code = bench.run_session(
        "pilot",
        plan,
        tmp_path,
        endpoint="https://example.invalid/api/interpreter",
        minutes=30,
        transport=transport,
        between=between,
        sleep=sleep,
        clock=lambda: now[0],
    )
    return code, plan, slept


def test_a_session_is_spread_over_its_minutes(tmp_path):
    code, plan, slept = _run(tmp_path, lambda endpoint, query: body([]))
    assert code == 0
    assert len(bench.read_attempts(tmp_path)) == len(plan)
    assert sum(slept) == pytest.approx(30 * 60 * (len(plan) - 1) / len(plan))
    assert min(slept) >= bench.MIN_PAUSE_S


def test_a_small_request_goes_between_every_two_timed_ones(tmp_path):
    small = bench.between_requests(40, REPO_ROOT)
    sent = []
    code, plan, slept = _run(
        tmp_path, lambda endpoint, query: sent.append(query) or body([]), between=small
    )
    assert code == 0
    assert sent[::2] == [request.query for request in plan]
    assert sent[1::2] == [request.query for request in small[: len(plan) - 1]]
    assert sum(slept) == pytest.approx(30 * 60 * (len(plan) - 1) / len(plan))
    assert "between" not in bench.report(tmp_path, REPO_ROOT)


def test_the_second_refusal_stops_and_the_same_command_sends_the_rest(tmp_path):
    sent = []

    def refusing(endpoint, query):
        sent.append(query)
        if len(sent) in (2, 4):
            raise urllib.error.HTTPError(endpoint, 429, "Too Many Requests", {}, None)
        return body([])

    code, plan, slept = _run(tmp_path, refusing)
    assert (code, len(sent)) == (3, 4)
    assert bench.REFUSED_PAUSE_S in slept

    again = []
    code, _, _ = _run(tmp_path, lambda endpoint, query: again.append(query) or body([]))
    assert code == 0
    assert len(again) == len(plan) - 2
    assert all(entry["outcome"] == "ok" for entry in bench.read_attempts(tmp_path).values())


@pytest.mark.parametrize(
    ("reply", "outcome"),
    [
        (body([], remark="runtime error: Query timed out"), "failed"),
        ("<html><p><strong>Error</strong>: duplicate_query</p></html>", "refused"),
    ],
)
def test_an_unfinished_query_is_the_forms_fault_and_an_error_page_a_refusal(
    tmp_path, reply, outcome
):
    request = bench.Request("a", "union", "first", ("food",), 1, "q")
    entry, kept = bench.send_one(request, "https://example.invalid", lambda e, q: reply)
    assert (entry["outcome"], kept) == (outcome, None)
    assert entry["error"]


def test_without_send_nothing_is_sent(monkeypatch, capsys):
    def refuse(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(bench, "http_transport", refuse)
    monkeypatch.setattr(bench, "http_status", refuse)
    assert bench.main(["--session", "pilot", "--full-text"]) == 0
    printed = capsys.readouterr().out
    assert "jura-1.today.overnight.1" in printed and "out center tags;" in printed


@pytest.mark.parametrize("argv", [["--session", "full-1"], ["--session", "pilot", "--send"]])
def test_a_full_session_names_its_forms_and_sending_names_a_folder(argv):
    with pytest.raises(SystemExit):
        bench.main(argv)


# --- whole routes ----------------------------------------------------------------


def test_the_two_route_sittings_swap_the_tracks_ways():
    ways = [{area.name: combined for area, combined in r} for r in bench.ROUTES.values()]
    assert ways[0].keys() == ways[1].keys()
    assert all(ways[0][track] is not ways[1][track] for track in ways[0])


@pytest.mark.parametrize("name", bench.ROUTES)
def test_a_route_sitting_asks_as_a_planning_run_does(name):
    plan = bench.route_plan(name, "broad", REPO_ROOT)
    assert len({request.id for request in plan}) == len(plan) == 11
    for area, combined in bench.ROUTES[name]:
        asked = [r for r in plan if r.area == area.name]
        assert [r.group for r in asked] == sorted(r.group for r in asked)
        assert {r.form for r in asked if r.group == "first"} == {"broad" if combined else "today"}
        assert {r.form for r in asked if r.group == "second"} == {"today"}


def _route(out, name, transport, count=None):
    slept = []
    bench.run_session(
        name,
        bench.route_plan(name, "broad", REPO_ROOT)[:count],
        out,
        endpoint="https://example.invalid",
        minutes=0,
        min_pause_s=0,
        transport=transport,
        sleep=slept.append,
    )
    return slept


def test_the_route_report_sets_the_sittings_side_by_side(tmp_path, capsys):
    outs = [tmp_path / name for name in bench.ROUTES]
    for out in outs:
        assert not any(_route(out, out.name, lambda endpoint, query: body([])))
    assert bench.main(["--report", *map(str, outs)]) == 0
    text = capsys.readouterr().out
    for track, sitting, form in (
        ("multi-day-alt", "route-1", "today"),
        ("multi-day", "route-1", "broad"),
        ("multi-day-alt", "route-2", "broad"),
        ("multi-day", "route-2", "today"),
    ):
        assert re.search(rf"\| {track} \| {sitting} \| {form} \| \d", text)
    assert text.count("lost none; more none") == 2


def test_a_route_sitting_cut_short_reads_as_unknown(tmp_path):
    _route(tmp_path, "route-1", lambda endpoint, query: body([]), count=3)
    text = bench.route_report([tmp_path], REPO_ROOT)
    assert "| multi-day-alt | route-1 | today | unknown | unknown | unknown |" in text
    assert "| multi-day | route-1 | not asked | unknown | unknown | unknown |" in text


@pytest.mark.parametrize("more", [[], ["--form", "set", "--form", "broad"]])
def test_a_route_session_takes_one_form(more):
    with pytest.raises(SystemExit):
        bench.main(["--session", "route-1", *more])


# --- the verdict ----------------------------------------------------------------


def _reading(seconds, places=None, faults=(), base="day"):
    held = None if seconds is None else {"food": set(places or {("node", 1)})}
    return bench.Reading(seconds, 0.1, held, tuple(faults), frozenset({base}))


@pytest.mark.parametrize(
    ("session", "form", "today", "said"),
    [
        ("pilot", _reading(9), _reading(10), "kept: 0.90"),
        ("full-1", _reading(9), _reading(10), "dropped: 0.90"),
        ("full-1", _reading(6), _reading(10), "kept: 0.60"),
        ("pilot", _reading(10), _reading(10), "dropped: not faster"),
        ("pilot", _reading(5), _reading(10, {("node", 1), ("node", 2)}), "dropped: places lost"),
        ("pilot", _reading(5, {("node", 1), ("node", 2)}), _reading(10), "kept: 0.50"),
        ("pilot", _reading(None), _reading(10), "unknown: a request"),
        ("pilot", _reading(5), _reading(None), "unknown: a request"),
        ("pilot", _reading(None, faults=["x: timed out"]), _reading(10), "dropped: x: timed out"),
        ("pilot", _reading(5, base="next"), _reading(10), "unknown: the map data changed"),
    ],
)
def test_a_form_is_kept_dropped_or_unknown(session, form, today, said):
    assert bench.verdict(session, {"a": (form, today)}).startswith(said)


def test_the_report_leaves_a_missing_total_unknown(tmp_path, world):
    plan = bench.session_plan(bench.SESSIONS["pilot"], ("today", "union"), REPO_ROOT)
    missing = "dunajec-1.union.second.1"
    bench.run_session(
        "pilot",
        [request for request in plan if request.id != missing],
        tmp_path,
        endpoint="https://example.invalid",
        minutes=1,
        transport=lambda endpoint, query: body([]),
        sleep=lambda seconds: None,
    )
    text = bench.report(tmp_path, REPO_ROOT)
    assert "| dunajec-1 | union | unknown | unknown | unknown | unknown |" in text
    assert re.search(r"\| jura-1 \| union \| \d", text)
    assert "**union**:" in text
