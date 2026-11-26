#!/usr/bin/env python3
"""Compare Overpass instances on parity and latency, before anything rotates.

Run deliberately: this is the only thing in the repository that queries a
third-party service without a run directory behind it.

    uv run python scripts/measure/bench_endpoints.py
    uv run python scripts/measure/bench_endpoints.py --json bench.json --repeats 2
    uv run python scripts/measure/bench_endpoints.py --endpoint URL --category water \
        --radius water=400 --radius water=1000 --repeats 3

What it measures, and why each figure is here:

- **Data currency and the rate limit**, from each instance's own
  ``/api/status``: the slots it gives this IP, and the timestamp its data is
  included until. Two instances on different snapshots do not answer the same
  question, however fast either is.
- **Parity**, as the set of ``(osm_type, osm_id)`` each instance returns for
  one identical query. This is the figure the rotation decision rests on:
  ``overpass_cache.cache_key`` hashes the endpoint, so making responses
  interchangeable means taking the endpoint out of the key, and that is sound
  only where the sets agree.
- **Latency**, per query, over ``--repeats`` attempts, reported as the median
  and the spread rather than one reading.
- **Radius against cost**, with ``--radius CATEGORY=METRES``: each override is
  its own query, sent as given with vertices at ``VERTEX_SPACING_FRACTION`` of
  it (no query floor), so a wider corridor's fewer
  vertices and larger area are measured together. Give the category's own
  radius as one of the overrides to keep it as the baseline. The first chunk
  is filled to the same statement budget at every radius, so a wider one
  reaches further along the route: compare seconds per route kilometre, which
  the label's span gives, not seconds per query.
- **Filter form against cost**, with ``--filter-form regex --filter-form
  exact``: the same chunk queried with one exact-match statement per value, as
  the package sends (``["amenity"="cafe"]``, D-51), and with the value-list
  regex it sent before (``["amenity"~"^(cafe|pub)$"]``). The geometry is the
  same chunk in both, so only the filter differs.

The radius given is the radius sent, with vertices at ``VERTEX_SPACING_FRACTION``
of it: the bench measures a query as stated, so the package's query floor and
its spacing (D-52) are not applied here.

It is not a test and asserts nothing: a difference is a measurement to record,
not a failure. Paste the table into docs/plan/future.md § Rotating Overpass
instances, which holds the decision.

**It queries community-run instances.** Requests go one at a time with a pause
between them (``--pause-s``), carrying the project's own ``USER_AGENT``, and
the default run is two queries per endpoint. Keep it that way: a bench that
earns the project a block has measured nothing worth having.

**A repeated query can be refused as a duplicate.** ``--repeats`` sends the
same text again, and an instance may answer a query it has just run with a
``duplicate_query`` HTML page in under a second, while ``/api/status`` still
reports free slots. That reading is a refusal, not a latency. Slice 7f's run
(2026-11-15) met it on the third reading of each query at the default pause.
With ``--repeats`` above 1, raise ``--pause-s`` and check each reading's
``error`` before quoting a median. Planning never repeats a query, so the
package does not meet this (slice 8 (docs/plan/history.md)).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from gpx_to_trip.geo import Point, cumulative_distances_m, decimate_indices
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.overpass import (
    DEFAULT_ENDPOINT,
    DEFAULT_QUERY_BUDGET,
    DEFAULT_QUERY_TIMEOUT_S,
    USER_AGENT,
    build_query,
    chunk_track,
    http_transport,
    max_vertices_for,
)
from gpx_to_trip.places import CATEGORIES, Category
from gpx_to_trip.survey import VERTEX_SPACING_FRACTION

# The instances under comparison. The first is what the CLI defaults to; the
# other two are community instances the owner proposed rotating to. This list
# lives here and not in the package: nothing rotates yet, and a constant in
# `overpass` would read as a decision this bench exists to inform.
ENDPOINTS = [
    DEFAULT_ENDPOINT,
    # "https://overpass.private.coffee/api/interpreter",
    "https://ovp.dresel.systems/api/interpreter",
]

# One narrow-radius dense category and one wide-radius sparse one. `water` at
# the full query budget is the largest request this project has measured
# answering (overpass.DEFAULT_QUERY_BUDGET); `overnight` sends a tenth of the
# geometry at ten times the radius. A difference that shows up in only one of
# the two is a difference in how an instance handles the request rather than in
# what it holds.
DEFAULT_CATEGORIES = ("water", "attraction", "food", "natural", "overnight")

DEFAULT_GPX = "example/single-day.gpx"
DEFAULT_PAUSE_S = 2.0

# Statuses an instance returns instead of an answer. Reported rather than
# retried: a bench that retries measures the retry.
HTTP_TIMEOUT_S = 220.0


@dataclass
class Attempt:
    """One request to one endpoint: what came back, or what went wrong."""

    endpoint: str
    query_name: str
    elapsed_s: float | None = None
    elements: int | None = None
    references: set[tuple[str, int]] = field(default_factory=set)
    # The instance's own data timestamp, out of the response envelope
    # (``osm3s.timestamp_osm_base``). Every answer carries it, which makes it a
    # better source than ``/api/status``: the first bench run got a 502 from
    # one status endpoint whose interpreter answered fine, and no timestamp at
    # all from another.
    osm_base: str | None = None
    # Overpass reports a truncated or partially failed answer as a ``remark``
    # in the envelope, with a 200 and a shorter element list. Kept because a
    # remark is the one way two instances can disagree while both look like
    # they answered: without it, a truncation reads as a parity difference.
    remark: str | None = None
    # The first of an unanswerable body, kept because "unparseable" alone does
    # not say whether an instance returned a rate-limit notice, an HTML error
    # page, or nothing at all -- and the first run could not tell which.
    body_head: str | None = None
    error: str | None = None

    def digest(self) -> str | None:
        """A short hash of the references, so the JSON records the set itself.

        Without it the saved figures carry only the element *count*, and two
        instances returning the same number of different places read as parity.
        """
        if self.error is not None or not self.references:
            return None
        material = "\n".join(f"{kind}/{osm_id}" for kind, osm_id in sorted(self.references))
        return hashlib.sha256(material.encode("utf-8")).hexdigest()[:12]

    def to_dict(self) -> dict[str, Any]:
        return {
            "endpoint": self.endpoint,
            "query": self.query_name,
            # None rather than 0.0: a request that failed has no latency, and a
            # zero here would be read as a fast one.
            "elapsed_s": None if self.elapsed_s is None else round(self.elapsed_s, 3),
            "elements": self.elements,
            "osm_base": self.osm_base,
            "remark": self.remark,
            "body_head": self.body_head,
            "references_digest": self.digest(),
            "references": sorted(f"{kind}/{osm_id}" for kind, osm_id in self.references),
            "error": self.error,
        }


@dataclass
class Status:
    """What an instance says about itself, before anything is asked of it."""

    endpoint: str
    data_until: str | None = None
    slots_available: str | None = None
    rate_limit: str | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "endpoint": self.endpoint,
            "data_until": self.data_until,
            "slots_available": self.slots_available,
            "rate_limit": self.rate_limit,
            "error": self.error,
        }


def parse_radius_overrides(overrides: list[str], names: list[str]) -> dict[str, list[float]]:
    """``CATEGORY=METRES`` pairs, grouped by category in the order given.

    A category may be named more than once, because comparing radii is the
    point: each value becomes its own query. The checks are the ones
    ``find-places-along-route --radius`` makes, so a value the CLI would refuse
    is not benched.
    """
    radii: dict[str, list[float]] = {}
    for override in overrides:
        name, _, value = override.partition("=")
        if name not in names:
            raise ValueError(f"--radius {override} names a category that is not being queried.")
        try:
            radius_m = float(value)
        except ValueError:
            raise ValueError(f"--radius {override} is not a number of metres.") from None
        if radius_m <= 0:
            raise ValueError(f"--radius {override} must be positive.")
        if radius_m in radii.get(name, []):
            raise ValueError(f"--radius {override} is given twice.")
        radii.setdefault(name, []).append(radius_m)
    return radii


FILTER_FORMS = ("regex", "exact")


def build_regex_query(category: Category, line: list[Point]) -> str:
    """``overpass.build_query`` with each value list as one regex, as before D-51.

    Bench-only: kept so the measurement that retired it can be repeated.
    Everything but the filter -- the header, ``nwr``, the ``around`` per
    vertex, ``out center tags`` -- is identical, so a difference in time is the
    filter's.
    """
    filters = [
        f'["{key}"]' if values is None else f'["{key}"~"^({"|".join(values)})$"]'
        for key, values in category.tags
    ]
    statements = "\n".join(
        f"  nwr{tag_filter}(around:{category.radius_m:.0f},{point.lat:.6f},{point.lon:.6f});"
        for tag_filter in filters
        for point in line
    )
    return f"[out:json][timeout:{DEFAULT_QUERY_TIMEOUT_S}];\n(\n{statements}\n);\nout center tags;"


def build_queries(
    gpx: str,
    names: list[str],
    query_budget: int,
    radii: dict[str, list[float]] | None = None,
    forms: list[str] | None = None,
) -> list[tuple[str, str]]:
    """One query per category, radius and filter form, built as `find-places-along-route` builds it.

    The first chunk of each, which is the same geometry the CLI would send
    first: a query composed for the bench would measure a query no run makes.
    A category without an override is queried at its own radius only, and in
    the exact form only unless ``forms`` asks for more.
    """
    track = load_track(gpx)
    distances_m = cumulative_distances_m(track.points)
    queries: list[tuple[str, str]] = []
    for name in names:
        for radius_m in (radii or {}).get(name) or [CATEGORIES[name].radius_m]:
            category = replace(CATEGORIES[name], radius_m=radius_m)
            spacing_m = radius_m * VERTEX_SPACING_FRACTION
            kept = decimate_indices(track.points, min_spacing_m=spacing_m)
            chunks = chunk_track(
                [track.points[index] for index in kept],
                max_vertices=max_vertices_for(category, query_budget),
                positions_m=[distances_m[index] for index in kept],
            )
            chunk = chunks[0]
            # The span is part of the label because a wider spacing reaches
            # further along the route inside one budget: two radii whose first
            # chunks cover different lengths are not the same question.
            span_km = chunk.to_km - chunk.from_km
            for form in forms or ["exact"]:
                if form == "regex":
                    query = build_regex_query(category, chunk.line)
                else:
                    query = build_query(category, chunk.line, radius_m=radius_m)
                statements = query.count("(around:")
                label = (
                    f"{name} @ {radius_m:.0f} m {form} ({len(chunk.line)} vertices, "
                    f"{statements} statements, {span_km:.1f} km)"
                )
                queries.append((label, query))
    return queries


def read_status(endpoint: str) -> Status:
    """What ``/api/status`` reports: the data timestamp and this IP's slots.

    The endpoint is derived from the interpreter URL rather than configured,
    because the two are the same instance by definition.
    """
    url = endpoint.rsplit("/", 1)[0] + "/status"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    status = Status(endpoint=endpoint)
    try:
        with urllib.request.urlopen(request, timeout=30.0) as response:
            body = response.read().decode("utf-8", errors="replace")
    except (urllib.error.HTTPError, urllib.error.URLError, OSError) as exc:
        status.error = f"{type(exc).__name__}: {exc}"
        return status

    for line in body.splitlines():
        lowered = line.lower()
        if lowered.startswith("rate limit"):
            status.rate_limit = line.split(":", 1)[1].strip()
        elif "slots available" in lowered:
            status.slots_available = line.split(":", 1)[-1].strip() or line.strip()
        elif "data included until" in lowered:
            status.data_until = line.split(":", 1)[1].strip()
    return status


def attempt(endpoint: str, query_name: str, query: str) -> Attempt:
    """One timed request. An error is recorded, not raised and not retried."""
    started = time.perf_counter()
    try:
        body = http_transport(endpoint, query, timeout_s=HTTP_TIMEOUT_S)
    except urllib.error.HTTPError as exc:
        return Attempt(endpoint, query_name, error=f"HTTP {exc.code}")
    except (urllib.error.URLError, OSError) as exc:
        return Attempt(endpoint, query_name, error=f"{type(exc).__name__}: {exc}")
    elapsed = time.perf_counter() - started

    try:
        parsed = json.loads(body)
        elements = parsed["elements"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        return Attempt(
            endpoint,
            query_name,
            elapsed_s=elapsed,
            error=f"unparseable: {exc}",
            body_head=" ".join(body[:200].split()) or "(empty body)",
        )

    references = {
        (element["type"], element["id"])
        for element in elements
        if "type" in element and "id" in element
    }
    osm3s = parsed.get("osm3s") if isinstance(parsed, dict) else None
    return Attempt(
        endpoint=endpoint,
        query_name=query_name,
        elapsed_s=elapsed,
        elements=len(elements),
        references=references,
        osm_base=(osm3s or {}).get("timestamp_osm_base"),
        remark=parsed.get("remark") if isinstance(parsed, dict) else None,
    )


def run_bench(
    endpoints: list[str],
    queries: list[tuple[str, str]],
    repeats: int,
    pause_s: float,
) -> tuple[list[Status], list[Attempt]]:
    """Every endpoint against every query, with a pause between calls.

    **Round by round, not endpoint by endpoint**: each round sends every query
    to each instance before any instance sees a query a second time. That is
    the lighter order for the instances, and it also stops ``--repeats`` from
    measuring one instance or one query at one moment and the next at another:
    a server that slows down mid-bench slows down for every endpoint's round
    and for every radius of a category alike, which is what makes two radii
    comparable at all.
    """
    statuses = []
    for endpoint in endpoints:
        statuses.append(read_status(endpoint))
        time.sleep(pause_s)

    attempts: list[Attempt] = []
    total = len(endpoints) * len(queries) * repeats
    sent = 0
    for round_index in range(repeats):
        for query_name, query in queries:
            for endpoint in endpoints:
                sent += 1
                print(
                    f"[{sent}/{total}] round {round_index + 1}/{repeats} "
                    f"{query_name} -> {endpoint}",
                    file=sys.stderr,
                )
                attempts.append(attempt(endpoint, query_name, query))
                time.sleep(pause_s)
    return statuses, attempts


def _latency_cell(values: list[float]) -> str:
    """The median, with the spread when more than one reading exists."""
    if not values:
        return "—"
    median = statistics.median(values)
    if len(values) == 1:
        return f"{median:.1f}"
    return f"{median:.1f} ({min(values):.1f}–{max(values):.1f})"


def report(statuses: list[Status], attempts: list[Attempt], queries: list[tuple[str, str]]) -> str:
    """The tables to paste into the note that holds the decision."""
    lines: list[str] = []

    lines.append("### What each instance says about itself\n")
    lines.append("| Endpoint | Data included until | Slots | Rate limit | Error |")
    lines.append("| --- | --- | --- | --- | --- |")
    for status in statuses:
        lines.append(
            f"| `{status.endpoint}` | {status.data_until or '—'} | "
            f"{status.slots_available or '—'} | {status.rate_limit or '—'} | "
            f"{status.error or '—'} |"
        )

    lines.append("\n### Latency, seconds (median, min–max)\n")
    endpoints = list(dict.fromkeys(a.endpoint for a in attempts))
    header = "| Query | " + " | ".join(f"`{e.split('//')[-1].split('/')[0]}`" for e in endpoints)
    lines.append(header + " |")
    lines.append("| --- " * (len(endpoints) + 1) + "|")
    for query_name, _ in queries:
        cells = []
        for endpoint in endpoints:
            values = [
                a.elapsed_s
                for a in attempts
                if a.endpoint == endpoint
                and a.query_name == query_name
                and a.elapsed_s is not None
                and a.error is None
            ]
            cells.append(_latency_cell(values))
        lines.append(f"| {query_name} | " + " | ".join(cells) + " |")

    lines.append("\n### Parity, against the first endpoint\n")
    lines.append(
        "| Query | Endpoint | Elements | Digest | Missing here | Extra here | Data until "
        "| Remark | Error |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for query_name, _ in queries:
        baseline_endpoint = endpoints[0] if endpoints else None
        baseline = next(
            (
                a.references
                for a in attempts
                if a.endpoint == baseline_endpoint
                and a.query_name == query_name
                and a.error is None
            ),
            None,
        )
        for endpoint in endpoints:
            first = next(
                (a for a in attempts if a.endpoint == endpoint and a.query_name == query_name),
                None,
            )
            if first is None:
                continue
            if first.error is not None or baseline is None:
                # Unknown rather than agreeing: a request that did not answer
                # says nothing about what the instance holds.
                missing = extra = "—"
            else:
                missing = str(len(baseline - first.references))
                extra = str(len(first.references - baseline))
            elements = "—" if first.elements is None else str(first.elements)
            lines.append(
                f"| {query_name} | `{endpoint}` | {elements} | {first.digest() or '—'} | "
                f"{missing} | {extra} | {first.osm_base or '—'} | "
                f"{first.remark or '—'} | {first.error or first.body_head or '—'} |"
            )

    lines.append(
        "\nMissing and extra count `(osm_type, osm_id)` references against the first "
        "endpoint's answer to the same query, and the digest is a hash of that set: "
        "equal counts with different digests is not parity. Both zero is parity for "
        "that query; anything else is a difference to record before the endpoint "
        "leaves `overpass_cache.cache_key`. *Data until* is the instance's own "
        "`timestamp_osm_base`, and a difference there explains a difference above."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--gpx", default=DEFAULT_GPX, help="Track the queries are built from.")
    parser.add_argument(
        "--category",
        action="append",
        dest="categories",
        choices=sorted(CATEGORIES),
        help=f"Category to query, repeatable (default: {', '.join(DEFAULT_CATEGORIES)}).",
    )
    parser.add_argument(
        "--endpoint",
        action="append",
        dest="endpoints",
        help="Endpoint to compare, repeatable (default: the three in ENDPOINTS).",
    )
    parser.add_argument(
        "--repeats",
        type=int,
        default=1,
        help=(
            "Attempts per endpoint per query (default: 1). A repeat is identical text and "
            "may be refused as duplicate_query; raise --pause-s with it."
        ),
    )
    parser.add_argument(
        "--pause-s",
        type=float,
        default=DEFAULT_PAUSE_S,
        help=f"Pause between requests (default: {DEFAULT_PAUSE_S}).",
    )
    parser.add_argument(
        "--query-budget",
        type=int,
        default=DEFAULT_QUERY_BUDGET,
        help=f"Statements per request (default: {DEFAULT_QUERY_BUDGET}).",
    )
    parser.add_argument(
        "--radius",
        action="append",
        default=[],
        metavar="CATEGORY=METRES",
        help=(
            "Query CATEGORY at this radius instead of its own, repeatable; each value "
            "is a separate query, so name the category's own radius too to keep a baseline."
        ),
    )
    parser.add_argument(
        "--filter-form",
        action="append",
        dest="forms",
        choices=FILTER_FORMS,
        help=(
            "Tag filter form, repeatable (default: exact, as the package sends). "
            "regex joins each value list into one regex, the form D-51 retired."
        ),
    )
    parser.add_argument("--json", default=None, help="Also write the raw figures to this path.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Build the queries and print what would be sent, without a request.",
    )
    args = parser.parse_args(argv)

    endpoints = args.endpoints or list(ENDPOINTS)
    categories = args.categories or list(DEFAULT_CATEGORIES)
    try:
        radii = parse_radius_overrides(args.radius, categories)
    except ValueError as exc:
        parser.error(str(exc))
    forms = list(dict.fromkeys(args.forms or ["exact"]))
    queries = build_queries(args.gpx, categories, args.query_budget, radii, forms)

    print(
        f"{len(endpoints)} endpoints x {len(queries)} queries x {args.repeats} "
        f"= {len(endpoints) * len(queries) * args.repeats} requests, "
        f"{args.pause_s:.0f}s apart.",
        file=sys.stderr,
    )
    if args.dry_run:
        for name, query in queries:
            print(f"\n--- {name} -> {', '.join(endpoints)}")
            print(query if len(query) < 600 else query[:600] + f"\n[... {len(query)} chars]")
        return 0
    statuses, attempts = run_bench(endpoints, queries, args.repeats, args.pause_s)

    print(report(statuses, attempts, queries))

    if args.json:
        Path(args.json).write_text(
            json.dumps(
                {
                    "gpx": args.gpx,
                    "query_budget": args.query_budget,
                    "radius_overrides": radii,
                    "filter_forms": forms,
                    "repeats": args.repeats,
                    "queries": [name for name, _ in queries],
                    "status": [s.to_dict() for s in statuses],
                    "attempts": [a.to_dict() for a in attempts],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"\nRaw figures: {args.json}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
