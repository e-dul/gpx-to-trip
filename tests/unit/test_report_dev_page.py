"""The dev page over a replayed run: its sections in the procedure's order, read-only, offline.

Route 2's scenario replayed once (testing § 6), then the page written from its
documents: each stated field with its value, the track's climbs listed and
pinned on the profile, a map per discovery category, the gaps over the warning
counted as the pass counts them, each day's newest ranking, what was fetched
for each researched place, every plan version and export, no script and
nothing fetched, and the run's files unchanged. The short multi-day scenario,
replayed too, has overnight areas: banded on the overnight map only and
listed in §4.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from html import escape
from html.parser import HTMLParser
from pathlib import Path

import pytest
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip import overpass
from gpx_to_trip.climbs import find_climbs
from gpx_to_trip.prefetch import fetch
from gpx_to_trip.report.dev_page import dev_page
from gpx_to_trip.runs import open_run
from gpx_to_trip.survey import stretch_gaps


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return module


replay_scenario = _load("replay_scenario", REPO_ROOT / "scripts" / "testing" / "replay_scenario.py")
script = _load("dev_page_script", REPO_ROOT / "scripts" / "inspect" / "dev_page.py")

_ORDER = [
    "§1 The request",
    "§2 The route",
    "§3 The places found, by category",
    "§3.1 What the rider named",
    "§4 The stages",
    "§5 The ranking, per day",
    "§5 Research",
    "§6 The schedule",
    "§7–8 The review and validation",
    "§9 The report and exports",
]


def _replay(scenario: str, work: Path):
    patch = pytest.MonkeyPatch()

    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    patch.setattr(overpass.urllib.request, "urlopen", refused)
    patch.setattr(fetch.urllib.request, "urlopen", refused)
    patch.setattr(fetch, "MIN_INTERVAL_S", 0.0)
    try:
        run = replay_scenario.replay(FIXTURES / "scenarios" / scenario, work).run
    finally:
        patch.undo()
    return open_run(run)


@pytest.fixture(scope="module")
def replayed(tmp_path_factory):
    return _replay("route-2", tmp_path_factory.mktemp("r2"))


@pytest.fixture(scope="module")
def multi_day(tmp_path_factory):
    return _replay("multi-day-short", tmp_path_factory.mktemp("mds"))


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict]] = []
        self.headings: list[str] = []
        self._in: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag in ("h2", "h3"):
            self._in, self._text = tag, []

    def handle_endtag(self, tag):
        if tag == self._in:
            self.headings.append(f"{tag}:{''.join(self._text)}")
            self._in = None

    def handle_data(self, data):
        if self._in:
            self._text.append(data)


def _parsed(html: str) -> _Page:
    page = _Page()
    page.feed(html)
    return page


def _digest(path: Path) -> dict[str, str]:
    return {
        p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(path.rglob("*"))
        if p.is_file()
    }


def test_the_sections_follow_the_procedures_step_order(replayed):
    page = _parsed(dev_page(replayed, script.run_track(replayed)))

    sections = [h.removeprefix("h2:") for h in page.headings if h.startswith("h2:")]

    assert [s for s in _ORDER if s in sections] == sections
    assert {"§1 The request", "§3 The places found, by category", "§6 The schedule"} <= set(
        sections
    )


def test_each_category_has_a_map_and_its_gaps_are_the_passs_count(replayed):
    discovery = json.loads(
        (replayed.path / replayed.latest_document("places")["path"]).read_text("utf-8")
    )
    html = dev_page(replayed, script.run_track(replayed))

    maps = re.search(r'<div class="maps">(.*?)</div>', html, re.DOTALL).group(1)
    categories = discovery["categories"]
    assert maps.count("<svg") == len(categories)
    searched = [
        c for c, e in categories.items() if e.get("status") not in ("not_searched", "failed")
    ]
    assert maps.count('stroke="#dbe9f6"') == len(searched)
    warning = discovery["gap_warning_km"]
    for category, entry in categories.items():
        if "gaps_over_warning" not in entry:
            continue
        at_km = [p["at_km"] for p in discovery["places"] if p["category"] == category]
        over = [
            g for g in stretch_gaps(at_km, 0.0, discovery["length_km"]) if g.length_km >= warning
        ]
        assert len(over) == entry["gaps_over_warning"], category
        row = re.search(rf"<tr><td>{category}</td>(.*?)</tr>", html).group(1)
        cells = re.findall(r"<td>(.*?)</td>", row)
        assert cells[-2] == cells[-1] == str(entry["gaps_over_warning"]), category


def test_every_plan_version_and_export_is_shown(replayed):
    page = _parsed(dev_page(replayed, script.run_track(replayed)))
    html = dev_page(replayed, script.run_track(replayed))

    for row in replayed.documents("plan"):
        assert f"h3:{row['path']}" in page.headings
    for row in replayed.documents("exports"):
        assert f"<code>{row['path']}</code>" in html
    assert replayed.documents("plan") and replayed.documents("exports")


def test_the_request_shows_each_stated_field_with_its_value_and_the_route_its_climbs(replayed):
    html = dev_page(replayed, script.run_track(replayed))
    record = json.loads(
        (replayed.path / replayed.documents("request-record")[0]["path"]).read_text("utf-8")
    )
    request = record["request"]

    for field, words in record["stated"].items():
        value = request
        for key in field.split("."):
            value = value.get(key) if isinstance(value, dict) else None
        stated = f"{field} = {json.dumps(value, ensure_ascii=False, separators=(', ', ': '))}"
        assert escape(f"{stated}: «{words}»") in html, field
    found = find_climbs(script.run_track(replayed))
    assert found and f"<p>{len(found)} climbs of at least" in html
    best = max(found, key=lambda c: c.score)
    assert f"<td>km {best.start_km:.1f}–{best.end_km:.1f}</td>" in html


def test_each_listed_climb_is_pinned_on_the_profile_by_its_number(replayed):
    html = dev_page(replayed, script.run_track(replayed))

    profile = re.search(
        r"<svg[^>]*>\s*<title>Height of the track</title>.*?</svg>", html, re.DOTALL
    )
    pinned = set()
    for first, last in re.findall(r">(\d+)(?:–(\d+))?</text>", profile.group(0)):
        pinned |= set(range(int(first), int(last or first) + 1))
    listed = re.findall(r"<tr><td>(\d+)</td><td>km [\d.]+–[\d.]+</td>", html)
    assert listed and pinned == {int(n) for n in listed}


def test_the_overnight_areas_are_banded_on_the_overnight_map_and_listed_in_the_stages(multi_day):
    html = dev_page(multi_day, script.run_track(multi_day))
    stages = json.loads(
        (multi_day.path / multi_day.latest_document("stages")["path"]).read_text("utf-8")
    )
    areas = stages["areas"]

    maps = re.findall(
        r"<svg.*?</svg>", re.search(r'<div class="maps">(.*?)</div>', html, re.DOTALL)[1], re.DOTALL
    )
    bands = {
        m.split("</text>")[0].rsplit(">", 1)[1].split(":")[0]: m.count('stroke="#e6b800"')
        for m in maps
    }
    assert 0 < bands.pop("overnight") <= len(areas)
    assert bands and set(bands.values()) == {0}
    assert f"the {len(areas)} overnight areas" in html
    for area in areas:
        assert f"<tr><td>{area['area_id']}</td><td>{escape(area['name'])}</td>" in html


def test_each_day_shows_its_newest_ranking_with_the_researched_places_marked(multi_day):
    html = dev_page(multi_day, script.run_track(multi_day))
    newest = {}
    for row in multi_day.documents("ranking"):
        ranking = json.loads((multi_day.path / row["path"]).read_text("utf-8"))
        newest[ranking["day"]] = (row["path"], ranking)
    merged = json.loads(
        (multi_day.path / multi_day.latest_document("merged-candidates")["path"]).read_text("utf-8")
    )
    researched = {f"{c['osm_type']}/{c['osm_id']}" for c in merged["candidates"]}

    section = html.split("<h2>§5 The ranking, per day</h2>")[1].split("<h2>")[0]
    for day, (path, ranking) in newest.items():
        assert f"<code>{path}</code>" in section
        for topic in ranking["topics"]:
            for place in topic["places"]:
                if place["rank"] is None:
                    continue
                row = re.search(
                    rf"<tr><td>{place['rank']}</td><td>[^<]*\({place['ref']}\)</td>(.*?)</tr>",
                    section,
                )
                if place["rank"] <= 2 * topic["quota"] or place["ref"] in researched:
                    assert row, (day, place["ref"])
                    assert row[1].endswith("<td>researched</td>") == (place["ref"] in researched)


def test_each_researched_place_lists_what_the_prefetch_fetched_for_it(replayed):
    html = dev_page(replayed, script.run_track(replayed))
    pages = [
        page
        for row in replayed.documents("prefetch")
        for page in json.loads((replayed.path / row["path"]).read_text("utf-8"))["fetched"]
    ]
    merged = json.loads(
        (replayed.path / replayed.latest_document("merged-candidates")["path"]).read_text("utf-8")
    )
    refs = {f"{c['osm_type']}/{c['osm_id']}" for c in merged["candidates"]}

    shown = [p for p in pages if p["candidate_ref"] in refs and p["ok"]]
    assert shown
    for page in shown:
        assert (
            escape(f"{page['source_id']} · {page['kind']} · {page['title'] or page['url']}") in html
        )
    for row in replayed.documents("prefetch"):
        assert f"<tr><td>{row['path']}</td>" in html


def test_the_page_runs_nothing_fetches_nothing_and_changes_nothing_in_the_run(replayed):
    before = _digest(replayed.path)

    page = _parsed(dev_page(replayed, script.run_track(replayed)))

    assert _digest(replayed.path) == before
    tags = {tag for tag, _ in page.tags}
    assert not tags & {"script", "link", "img", "iframe", "object", "embed"}
    assert not [a for _, a in page.tags if "src" in a or "href" in a]


def test_the_script_writes_the_page_beside_the_run(replayed, capsys):
    assert script.main([str(replayed.path)]) == 0

    written = replayed.path.with_name(f"{replayed.path.name}-dev.html")
    assert capsys.readouterr().out.strip() == str(written)
    assert written.read_text("utf-8").startswith("<!DOCTYPE html>")
