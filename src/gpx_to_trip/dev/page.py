"""The dev page: a run's intermediate data as one HTML file, in the procedure's step order.

For reviewing a run step by step, never for the rider: its words and layout
are its own. Read-only from the run's documents, so a closed run, or one
made before this page existed, gets a page and nothing in the run changes.
One file, its SVGs inline, no script and nothing fetched. A section per step
whose documents hold data: §1 the request versions, §2 the track, its
height with its flat stretches (D-09) and its climbs (D-110), numbered on
the profile, §3 the places found per category with a map of each, the
overnight areas banded on the overnight one, and the service gaps (``survey.stretch_gaps``,
the rule the pass's own summary counts by), §3.1 what the rider named and
what it resolved to, §4 the stage proposals with the chosen variant marked,
the overnight areas and the adjustments, §5 the ranking per day before
research, then the merged research with what was fetched for each place,
the prefetch passes and the workers' failures, §6 each plan
version's stops, §7–8 each plan version's verdict, the days it changed and
what it was built from, §9 the report versions and the exports. A
correction (§10) shows as a later version in the sections it changed.

Only the newest discovery pass is drawn, the earlier named: a pass replaces
the one before. A map per category, not one of all: a three-day run's 4,039
places in eight categories on one map read as noise, and a page with no
script has no toggle. An adjustment's variant is not shown: the run stores
the adjustments only, and the page recomputes nothing; its days are §6's.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from html import escape
from typing import Any

from gpx_to_trip.climbs import find_climbs, ordered
from gpx_to_trip.constants.places import DEFAULT_GAP_WARNING_KM
from gpx_to_trip.constants.result import MAP_DAY_COLOURS
from gpx_to_trip.constants.route import CLIMB_MIN_PROMINENCE_M
from gpx_to_trip.dev.html import Html, code, gap_text, json_text, km_span, table, value_text
from gpx_to_trip.dev.svg import corridor_svg
from gpx_to_trip.report.map import thinned, track_profile
from gpx_to_trip.report.profile import profile_svg
from gpx_to_trip.runs import Run
from gpx_to_trip.stops.names import both_names
from gpx_to_trip.survey import stretch_gaps
from gpx_to_trip.types.report import MapStop
from gpx_to_trip.types.route import Climb
from gpx_to_trip.utils.geo import Point, cumulative_distances_m

# How many of a category's longest stretches are listed beside those over the warning.
_LONGEST = 5
# How many of the track's climbs are listed, the highest-scoring.
_CLIMBS = 12

_STYLE = """\
body { font-family: sans-serif; margin: 1rem 2rem; color: #222222; }
h2 { border-top: 2px solid #999999; padding-top: 0.6rem; margin-top: 2rem; }
table { border-collapse: collapse; margin: 0.4rem 0 1rem; font-size: 0.9rem; }
th, td { border: 1px solid #bbbbbb; padding: 0.15rem 0.4rem; vertical-align: top; text-align: left; }
th { background: #f0f0f0; }
.note { color: #666666; }
code, .json { font-family: monospace; font-size: 0.85rem; overflow-wrap: anywhere; }
svg { max-width: 100%; height: auto; }
.maps { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.maps svg { width: 49%; min-width: 360px; border: 1px solid #dddddd; }
"""


def dev_page(run: Run, track: Sequence[Point] | None) -> str:
    """The run's dev page, a standalone HTML document; ``track`` is the run's own, None unread."""
    sections = [
        ("§1 The request", _request(run)),
        ("§2 The route", _route(run, track)),
        ("§3 The places found, by category", _places(run, track)),
        ("§3.1 What the rider named", _named(run)),
        ("§4 The stages", _stages(run)),
        ("§5 The ranking, per day", _rankings(run)),
        ("§5 Research", _research(run)),
        ("§6 The schedule", _schedule(run)),
        ("§7–8 The review and validation", _review(run)),
        ("§9 The report and exports", _deliverables(run)),
    ]
    body = "".join(f"<h2>{escape(title)}</h2>\n{html}" for title, html in sections if html)
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>Dev page: {escape(run.run_id)}</title>\n<style>\n{_STYLE}</style>\n</head>\n"
        f"<body>\n<h1>Run {escape(run.run_id)}</h1>\n"
        f'<p class="note">Written from the run\'s documents at {escape(str(run.path))}.</p>\n'
        f"{body}</body>\n</html>\n"
    )


# --- §1 ---------------------------------------------------------------------------


def _request(run: Run) -> str:
    """Each request version: the first whole, each later one by what it changed."""
    plans = _readers(run, "plan")
    rows, before = [], None
    for row in run.documents("request-record"):
        record = _read(run, row) or {}
        request = record.get("request") or {}
        now = {
            "days": f"{request.get('days')} day(s) from {request.get('start_date')}, "
            f"{request.get('default_start_time')}",
            "limits": json_text(
                {k: v for k, v in (request.get("limits") or {}).items() if v is not None}
            ),
            "lines": [f"stop: {line}" for line in request.get("mandatory_stops") or []]
            + [f"lock: {line}" for line in request.get("locked_decisions") or []],
            "stated": [
                f"{field} = {json_text(_at(request, field))}: «{words}»"
                for field, words in (record.get("stated") or {}).items()
            ],
        }
        lines = _changed(now["lines"], before and before["lines"])
        stated = _changed(now["stated"], before and before["stated"])
        same = before is not None
        rows.append(
            [
                row["path"],
                ", ".join(plans.get(row["path"], [])) or "—",
                "as before" if same and now["days"] == before["days"] else now["days"],
                "as before" if same and now["limits"] == before["limits"] else now["limits"],
                lines,
                stated,
            ]
        )
        before = now
    return (
        '<p class="note">The first version whole; each later one by what it changed.</p>\n'
        + table(["Version", "Read by", "Days", "Limits", "The rider's lines", "Stated"], rows)
    )


def _changed(now: list[str], before: list[str] | None) -> str:
    """``now`` whole for the first version; for a later one the lines added and dropped."""
    if before is None:
        return "\n".join(now) or "—"
    added = [f"+ {x}" for x in now if x not in before]
    dropped = [f"− {x}" for x in before if x not in now]
    return "\n".join(added + dropped) or "as before"


def _at(request: Mapping[str, Any], field: str) -> Any:
    """The value at a dotted field path such as ``day_terms.1.start_time``, or None."""
    value: Any = request
    for key in field.split("."):
        value = value.get(key) if isinstance(value, Mapping) else None
    return value


# --- §2 ---------------------------------------------------------------------------


def _route(run: Run, track: Sequence[Point] | None) -> str:
    out = []
    for path in run.artifacts():
        if not (path.startswith("route/profile-") and path.endswith(".json")):
            continue
        figures = run.read_json(path) or {}
        keys = ("length_km", "ascent_m", "ascent_threshold_m", "elevation_coverage", "bin_km")
        out.append(
            table(
                ["Profile", *keys, "steepest_bin"],
                [
                    [
                        path,
                        *(value_text(figures.get(k)) for k in keys),
                        json_text(figures.get("steepest_bin")),
                    ]
                ],
            )
        )
    if track:
        content = track_profile(track)
        out.append(
            f"<p>The track: {len(track)} points. Stretches with no height, counted flat "
            f"(D-09): {', '.join(f'km {a:.1f}–{b:.1f}' for _, a, b in content.flat) or 'none'}."
            "</p>\n"
        )
        found = find_climbs(track)
        listed = sorted(ordered(found or [], "score", _CLIMBS), key=lambda c: c.start_km)
        # Each listed climb's top pinned with its number in the table below,
        # in the pins the report draws its stops with.
        tops = tuple(
            MapStop(n, c.end.lat, c.end.lon, c.end_km) for n, c in enumerate(listed, start=1)
        )
        out.append(
            profile_svg(replace(content, stops=tops), "Height of the track")
            or "<p>No height profile.</p>\n"
        )
        out.append(_climbs(found, listed))
    return "".join(out)


def _climbs(found: Sequence[Climb] | None, listed: Sequence[Climb]) -> str:
    """The track's climbs (D-110), the highest-scoring in route order, numbered as pinned."""
    if not found:
        return "<p>No climbs: the track has no height or no rise of the prominence.</p>\n"
    keys = ("gain_m", "length_km", "average_grade_pct", "steepest_grade_pct", "score")
    rows = [
        [str(n), km_span(c.start_km, c.end_km), *(value_text(c.to_dict()[k]) for k in keys)]
        for n, c in enumerate(listed, start=1)
    ]
    return (
        f"<p>{len(found)} climbs of at least {CLIMB_MIN_PROMINENCE_M:g} m prominence; "
        f"the {len(listed)} with the highest score (gain × steepest grade), in route order, "
        "each pinned at its top on the profile by its number.</p>\n"
        + table(["#", "Km", *keys], rows)
    )


# --- §3 ---------------------------------------------------------------------------


def _places(run: Run, track: Sequence[Point] | None) -> str:
    row = run.latest_document("places")
    if row is None:
        return ""
    discovery = _read(run, row) or {}
    warning = float(discovery.get("gap_warning_km") or DEFAULT_GAP_WARNING_KM)
    length = float(discovery.get("length_km") or 0.0)
    places = discovery.get("places") or []
    earlier = [r["path"] for r in run.documents("places") if r["path"] != row["path"]]
    out = [
        f"<p>The pass {code(row['path'])}"
        + (f" (earlier: {', '.join(code(p) for p in earlier)})" if earlier else "")
        + f"; {len(places)} places kept, the route {length:.1f} km, a gap warned at "
        f"{warning:g} km.</p>\n"
    ]
    summary, gap_rows, maps = [], [], []
    areas = [
        (float(a["from_km"]), float(a["to_km"]), a.get("candidates"))
        for a in _newest_areas(run)
        if a.get("from_km") is not None and a.get("to_km") is not None
    ]
    cumulative = cumulative_distances_m(track) if track else []
    kept = thinned(cumulative, 0.0, cumulative[-1] / 1000.0) if track else []
    for n, (category, entry) in enumerate((discovery.get("categories") or {}).items()):
        status = entry.get("status")
        at_km = [float(p["at_km"]) for p in places if p.get("category") == category]
        searched = status not in ("not_searched", "failed")
        found = stretch_gaps(at_km, 0.0, length) if searched else []
        over = [g for g in found if g.length_km >= warning]
        longest = sorted(found, key=lambda g: g.length_km, reverse=True)[:_LONGEST]
        summary.append(
            [
                category,
                status or "—",
                value_text(entry.get("radius_m")),
                value_text(entry.get("found")),
                gap_text(entry.get("longest_gap")),
                value_text(entry.get("gaps_over_warning")),
                str(len(over)) if searched and "gaps_over_warning" in entry else "—",
            ]
        )
        if over or longest:
            gap_rows.append(
                [
                    category,
                    "; ".join(km_span(g.from_km, g.to_km) for g in over) or "none",
                    "; ".join(km_span(g.from_km, g.to_km) for g in longest),
                ]
            )
        if track:
            legend = (
                f"{category}: {len(at_km)} places within {entry.get('radius_m'):g} m; "
                f"{len(over)} gap(s) of {warning:g} km or more in red"
                if searched
                else f"{category}: {status} — no corridor drawn; nothing here is unknown, not none"
            )
            maps.append(
                corridor_svg(
                    track,
                    cumulative,
                    kept,
                    [p for p in places if p.get("category") == category] if searched else [],
                    entry.get("radius_m") if searched else None,
                    over,
                    legend,
                    MAP_DAY_COLOURS[n % len(MAP_DAY_COLOURS)],
                    areas if category == "overnight" else (),
                )
            )
    out.append(
        table(
            [
                "Category",
                "Status",
                "Radius m",
                "Found",
                "Longest gap",
                "Over the warning (pass)",
                "Over the warning (here)",
            ],
            summary,
        )
    )
    if maps and areas and "overnight" in (discovery.get("categories") or {}):
        out.append(
            f'<p class="note">Bands on the overnight map: the {len(areas)} overnight areas of '
            "the newest stage proposal (§4), yellow and pink in turn so two that touch read "
            "as two, each with its number of places to stay.</p>\n"
        )
    out.append(f'<div class="maps">\n{"".join(maps)}</div>\n')
    out.append("<h3>The service gaps</h3>\n")
    out.append(
        table(
            ["Category", f"Every gap of {warning:g} km or more", f"The {_LONGEST} longest"],
            gap_rows,
        )
    )
    return "".join(out)


# --- §3.1 -------------------------------------------------------------------------


def _named(run: Run) -> str:
    row = run.latest_document("stop-candidates")
    if row is None:
        return ""
    rows = []
    for candidate in (_read(run, row) or {}).get("candidates") or []:
        reading = candidate.get("reading") or {}
        outcome = dict(candidate.get("outcome") or {})
        resolution = outcome.pop("resolution", None)
        resolved = (
            f"{outcome.get('name')} ({outcome.get('osm_type')}/{outcome.get('osm_id')}), "
            f"km {value_text(outcome.get('at_km'))}, {value_text(outcome.get('offset_m'))} m off, "
            f"matched on {outcome.get('matched_on')}"
            if resolution == "place"
            else _outcome_text(outcome)
        )
        rows.append(
            [
                reading.get("line") or "—",
                reading.get("field") or "—",
                resolution or "—",
                resolved,
                _inside(reading),
                candidate.get("candidate_id") or "—",
            ]
        )
    return f"<p>From {code(row['path'])}.</p>\n" + table(
        [
            "The rider's line",
            "Field",
            "Resolution",
            "Resolved to, or why not",
            "Places inside",
            "Candidate",
        ],
        rows,
    )


def _inside(held: Mapping[str, Any]) -> str:
    """The places to see during a stop, each as both its names and its reference (D-83)."""
    return (
        "; ".join(
            f"{both_names(place.get('name') or '', place.get('called'))} "
            f"({place.get('ref') or 'not in the pass'})"
            for place in held.get("places") or []
        )
        or "—"
    )


def _outcome_text(outcome: Mapping[str, Any]) -> str:
    """A resolution other than a place: its fields, the places considered as a count and reasons."""
    shown = {k: v for k, v in outcome.items() if k != "considered"}
    considered = outcome.get("considered") or []
    reasons = sorted(
        {str(c.get("rejected_because")) for c in considered if c.get("rejected_because")}
    )
    text = json_text(shown)
    if considered:
        text += f"\n{len(considered)} considered, set aside: " + "; ".join(reasons)
    return text


# --- §4 ---------------------------------------------------------------------------


def _stages(run: Run) -> str:
    selections = {
        source: (_read(run, row) or {}, row["path"])
        for row in run.documents("selection")
        for source in row.get("derived_from") or []
    }
    out = []
    for row in run.documents("stages"):
        proposal = _read(run, row) or {}
        chosen, by = selections.get(row["path"], ({}, None))
        out.append(
            f'<h3>{escape(row["path"])}</h3>\n<p class="note">From '
            + ", ".join(code(p) for p in row.get("derived_from") or [])
            + (f"; selected by {code(by)}: {escape(str(chosen.get('reason')))}" if by else "")
            + "</p>\n"
        )
        rows = [
            [
                f"{variant.get('variant_id')}"
                + (" (chosen)" if variant.get("variant_id") == chosen.get("variant_id") else ""),
                value_text(variant.get("meets_hard_limits")),
                str(day.get("day")),
                km_span(day.get("start_km"), day.get("end_km")),
                value_text(day.get("distance_km")),
                value_text(day.get("ascent_m")),
                str(len(day.get("stops") or [])),
                str((day.get("overnight") or {}).get("area") or "—"),
            ]
            for variant in proposal.get("variants") or []
            for day in variant.get("days") or []
        ]
        out.append(
            table(
                [
                    "Variant",
                    "Meets the hard limits",
                    "Day",
                    "km",
                    "Distance",
                    "Climbing",
                    "Stops",
                    "The night",
                ],
                rows,
            )
            if rows
            else '<p class="note">No variant offered.</p>\n'
        )
    areas = _newest_areas(run)
    if areas:
        out.append(
            f"<h3>The overnight areas, from {code(run.latest_document('stages')['path'])}</h3>\n"
        )
        out.append(
            table(
                ["Area", "Name", "Size", "km", "Night km", "Places to stay", "Isolated"],
                [
                    [
                        str(a.get("area_id")),
                        str(a.get("name")),
                        str(a.get("settlement_rank") or "—"),
                        km_span(a.get("from_km"), a.get("to_km")),
                        value_text(a.get("night_km")),
                        value_text(a.get("candidates")),
                        value_text(a.get("isolated")),
                    ]
                    for a in areas
                ],
            )
        )
    for row in run.documents("adjustment"):
        adjustments = (_read(run, row) or {}).get("adjustments") or []
        out.append(
            f"<h3>{escape(row['path'])}</h3>\n<p>On {', '.join(map(code, row['derived_from']))}: "
            f"{len(adjustments)} adjustment(s). The variant it produced is computed by "
            "<code>adjust-variant</code> and not stored.</p>\n"
            + "".join(f'<p class="json">{escape(json_text(a))}</p>\n' for a in adjustments)
        )
    return "".join(out)


def _newest_areas(run: Run) -> list[Mapping[str, Any]]:
    """The newest stage proposal's overnight areas, in route order."""
    row = run.latest_document("stages")
    return list(((_read(run, row) or {}).get("areas") or []) if row else [])


# --- §5 ---------------------------------------------------------------------------


def _rankings(run: Run) -> str:
    """Each day's newest ranking: per topic its funnel's counts and the top of its order.

    A ranked place is listed to twice the topic's quota, and past it where the
    newest merge researched it; «researched» marks those the merge holds.
    """
    newest: dict[Any, Mapping[str, Any]] = {}
    for row in run.documents("ranking"):
        ranking = _read(run, row) or {}
        newest[ranking.get("day")] = {**ranking, "_path": row["path"]}
    researched = _merged_refs(run)
    out = []
    for day in sorted(newest, key=lambda d: (d is None, d)):
        ranking = newest[day]
        topics = ranking.get("topics") or []
        named = {p.get("ref"): p.get("name") for t in topics for p in t.get("places") or []}
        out.append(
            f"<h3>Day {escape(str(day))}: {km_span(ranking.get('from_km'), ranking.get('to_km'))}"
            f'</h3>\n<p class="note">{code(ranking["_path"])}, of variant '
            f"{escape(str(ranking.get('variant_id')))}; priority "
            f"{escape(', '.join(ranking.get('priority') or []) or '—')}.</p>\n"
        )
        for topic in topics:
            places = topic.get("places") or []
            ranked = [p for p in places if p.get("rank") is not None]
            quota = int(topic.get("quota") or 0)
            shown = sorted(
                (p for p in ranked if p["rank"] <= 2 * quota or _ref(p) in researched),
                key=lambda p: p["rank"],
            )
            cuts = ", ".join(f"{k} {v}" for k, v in (topic.get("cut_counts") or {}).items())
            absorbed = sum(1 for p in places if p.get("rank") is None and p.get("cut") is None)
            out.append(
                f"<p><b>{escape(str(topic.get('worker')))}</b> "
                f"({escape(', '.join(topic.get('categories') or []))}): quota {quota}, "
                f"{len(places)} places in the day, {len(ranked)} ranked, cut: {cuts or 'none'}, "
                f"{absorbed} unranked or in a cluster, {value_text(topic.get('outside_span'))} "
                f"outside the day, {len(topic.get('clusters') or [])} cluster(s).</p>\n"
            )
            out.append(
                table(
                    [
                        "Rank",
                        "Place",
                        "km",
                        "Off m",
                        "Categories",
                        "Span",
                        "Cluster",
                        "Trigger",
                        "",
                    ],
                    [
                        [
                            str(p["rank"]),
                            f"{p.get('name') or '(unnamed)'} ({_ref(p)})",
                            value_text(p.get("at_km")),
                            value_text(p.get("offset_m")),
                            ", ".join(p.get("categories") or []),
                            value_text(p.get("span")),
                            str(p.get("cluster") or "—"),
                            str(p.get("trigger") or "—"),
                            "researched" if _ref(p) in researched else "",
                        ]
                        for p in shown
                    ],
                )
            )
        pass_by = ranking.get("pass_by") or []
        out.append(
            f"<p>Pass-by ({len(pass_by)}, {value_text(ranking.get('pass_by_omitted'))} omitted): "
            + (escape("; ".join(f"{named.get(r) or '(unnamed)'} ({r})" for r in pass_by)) or "—")
            + ".</p>\n"
        )
    return "".join(out)


def _ref(place: Mapping[str, Any]) -> str:
    return str(place.get("ref") or f"{place.get('osm_type')}/{place.get('osm_id')}")


def _merged_refs(run: Run) -> set[str]:
    row = run.latest_document("merged-candidates")
    return {_ref(c) for c in ((_read(run, row) or {}).get("candidates") or [])} if row else set()


def _fetched(run: Run) -> dict[str, list[str]]:
    """Per place ref, what the prefetch passes fetched for it, each page once, newest kept.

    A page as ``source id · kind · title``, its first line as a tooltip; a
    failed one with its error; a Wikipedia geosearch by its outcome.
    """
    pages: dict[str, dict[tuple[str, str], str]] = {}
    for row in run.documents("prefetch"):
        prefetch = _read(run, row) or {}
        for page in prefetch.get("fetched") or []:
            ref = str(page.get("candidate_ref"))
            text = (
                f"{page.get('source_id')} · {page.get('kind')} · {page.get('title') or page.get('url')}"
                if page.get("ok")
                else f"failed · {page.get('kind')} · {page.get('error')}"
            )
            tip = page.get("first_line") or page.get("url") or ""
            pages.setdefault(ref, {})[("page", str(page.get("url")))] = (
                f'<span title="{escape(str(tip))}">{escape(text)}</span>'
            )
        for search in prefetch.get("geosearches") or []:
            ref = str(search.get("candidate_ref"))
            pages.setdefault(ref, {})[("geosearch", str(search.get("url")))] = escape(
                f"geosearch · {search.get('outcome')}"
                + (f" · {search['title']}" if search.get("title") else "")
            )
    return {ref: list(found.values()) for ref, found in pages.items()}


def _prefetches(run: Run) -> str:
    rows = []
    for row in run.documents("prefetch"):
        prefetch = _read(run, row) or {}
        rows.append(
            [
                row["path"],
                str(prefetch.get("ranking") or "—"),
                *(value_text(prefetch.get(k)) for k in ("made", "failed", "carried", "refused")),
                str(len(prefetch.get("skipped") or [])),
                str(len(prefetch.get("geosearches") or [])),
            ]
        )
    if not rows:
        return ""
    return "<h3>The prefetch passes</h3>\n" + table(
        ["Pass", "Ranking", "Made", "Failed", "Carried", "Refused", "Skipped", "Geosearches"],
        rows,
    )


def _research(run: Run) -> str:
    out = []
    row = run.latest_document("merged-candidates")
    if row is not None:
        rows = []
        fetched = _fetched(run)
        for candidate in (_read(run, row) or {}).get("candidates") or []:
            # The undated claims, then each date's (hours, access) under its date.
            claims = dict(candidate.get("claims") or {})
            for date, dated in (candidate.get("claims_on") or {}).items():
                claims.update({f"{name} on {date}": claim for name, claim in dated.items()})
            rows.append(
                [
                    str(candidate.get("name")),
                    value_text(candidate.get("at_km")),
                    "\n".join(
                        f"{name}: {claim.get('status')} — {claim.get('value')} "
                        f"[{', '.join(claim.get('source_ids') or [])}]"
                        for name, claim in claims.items()
                    )
                    or "—",
                    str(len(candidate.get("findings") or [])),
                    Html("<br>".join(fetched.get(_ref(candidate), [])) or "—"),
                ]
            )
        out.append(
            f"<p>The newest merge, {code(row['path'])}. Fetched: each page the prefetch "
            "passes fetched for the place, its first line on hover.</p>\n"
        )
        out.append(
            table(["Place", "km", "Claims: verdict, value, sources", "Findings", "Fetched"], rows)
        )
    out.append(_prefetches(run))
    failures = []
    for row in run.documents("worker-result"):
        result = _read(run, row) or {}
        for failed in result.get("failed_research") or []:
            failures.append(
                [
                    row["path"],
                    str(failed.get("what")),
                    ", ".join(failed.get("candidate_refs") or []),
                ]
            )
        for skipped in result.get("not_researched") or []:
            failures.append([row["path"], f"not researched: {json_text(skipped)}", ""])
    if failures:
        out.append("<h3>The workers' failures</h3>\n")
        out.append(table(["Result", "What failed", "Places"], failures))
    return "".join(out)


# --- §6 ---------------------------------------------------------------------------


def _schedule(run: Run) -> str:
    out = []
    for row in run.documents("plan"):
        plan = _read(run, row) or {}
        out.append(f"<h3>{escape(row['path'])}</h3>\n")
        for day in plan.get("days") or []:
            out.append(
                f"<p><b>Day {day.get('day')}</b> {escape(str(day.get('date')))}: "
                f"{km_span(day.get('start_km'), day.get('end_km'))}, start "
                f"{escape(str(day.get('start_time')))}</p>\n"
            )
            out.append(
                table(
                    [
                        "Arrive",
                        "km",
                        "Stop",
                        "Kind",
                        "Minutes",
                        "Candidate",
                        "Place",
                        "Places inside",
                    ],
                    [
                        [
                            str(stop.get("arrival") or "—"),
                            value_text(stop.get("at_km")),
                            both_names(str(stop.get("name")), stop.get("called")),
                            str(stop.get("kind")),
                            value_text(stop.get("minutes")),
                            str(stop.get("candidate_id") or "—"),
                            str((stop.get("placement") or {}).get("place_ref") or "—"),
                            _inside(stop),
                        ]
                        for stop in day.get("stops") or []
                    ],
                )
            )
    return "".join(out)


# --- §7–8 -------------------------------------------------------------------------


def _review(run: Run) -> str:
    validations: dict[str, list[tuple[str, dict]]] = {}
    for row in run.documents("validation"):
        found = _read(run, row) or {}
        plan = str(found.get("plan") or "")
        validations.setdefault(plan.split(f"{run.path.name}/")[-1], []).append((row["path"], found))
    out, previous = [], None
    for row in run.documents("plan"):
        plan = _read(run, row) or {}
        days = {day.get("day"): day for day in plan.get("days") or []}
        changed = (
            "the first version"
            if previous is None
            else ", ".join(
                str(n) for n in sorted(set(days) | set(previous)) if days.get(n) != previous.get(n)
            )
            or "none"
        )
        previous = days
        out.append(
            f"<h3>{escape(row['path'])}</h3>\n<p>Days changed: {escape(changed)}. Built from: "
            + ", ".join(code(p) for p in row.get("derived_from") or [])
            + ".</p>\n"
        )
        for path, found in validations.get(row["path"], []):
            checks = [c for c in found.get("checks") or [] if c.get("outcome") != "pass"]
            out.append(
                f"<p>{code(path)}: <b>{escape(str(found.get('status')))}</b>"
                + ("; every check passed" if not checks else "")
                + ".</p>\n"
            )
            if checks:
                out.append(
                    table(
                        ["Check", "Outcome", "Message"],
                        [
                            [str(c.get("check")), str(c.get("outcome")), str(c.get("message"))]
                            for c in checks
                        ],
                    )
                )
    return "".join(out)


# --- §9 ---------------------------------------------------------------------------


def _deliverables(run: Run) -> str:
    out = []
    reports = run.documents("report")
    if reports:
        out.append(
            table(
                ["Report", "Built from and its parts"],
                [[row["path"], "\n".join(row.get("derived_from") or [])] for row in reports],
            )
        )
    for row in run.documents("exports"):
        record = _read(run, row) or {}
        out.append(
            f"<p>{code(row['path'])}, of {code(str(record.get('plan')))}, boundaries from "
            f"{escape(str(record.get('boundaries_from')))}.</p>\n"
        )
        out.append(
            table(
                ["Day", "File", "Asked km", "Exported km", "Points", "Written"],
                [
                    [
                        str(day.get("day")),
                        str(day.get("path")).split(f"{run.path.name}/")[-1],
                        km_span(day.get("requested_start_km"), day.get("requested_end_km")),
                        value_text(day.get("exported_distance_km")),
                        value_text(day.get("point_count")),
                        value_text(day.get("written")),
                    ]
                    for day in record.get("days") or []
                ],
            )
        )
    return "".join(out)


# --- reading and layout -----------------------------------------------------------


def _readers(run: Run, kind: str) -> dict[str, list[str]]:
    """Each document path a document of ``kind`` read, and the paths that read it."""
    readers: dict[str, list[str]] = {}
    for row in run.documents(kind):
        for source in row.get("derived_from") or []:
            readers.setdefault(source, []).append(row["path"])
    return readers


def _read(run: Run, row: Mapping[str, Any]) -> Any:
    return run.read_json(row["path"])
