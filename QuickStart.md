# Quick start

Setup and the deterministic tools available today.

**To plan a trip, you do not call these.** Start `scripts/runtime/plan_trip.sh`
and run `/plan-trip <track.gpx>` with a sentence about the ride, or plan it on a
page in the browser — see [README.md](README.md) § Quick start for both. This file is the layer underneath:
the route, schedule, placement, validation and export tools, each usable on its
own without an LLM, and what the planning skill calls one at a time.

## Requirements

- Python 3.12 or newer.
- [uv](https://docs.astral.sh/uv/) for dependency management.
- Node 18.19 or newer, for the web UI alone.

Install uv if you do not have it:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

uv installs to `~/.local/bin`. If `uv` is not found afterwards, add it to your
path for the session:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Other installation methods, including Homebrew and pipx, are listed in the
[uv installation guide](https://docs.astral.sh/uv/getting-started/installation/).

## Install

```bash
git clone https://github.com/e-dul/gpx-to-trip.git
cd gpx-to-trip
uv sync
```

`uv sync` creates `.venv/` and installs the project with its development
dependencies. It resolves from the committed `uv.lock`, so you get the same
versions these tests were run against. To pick up newer dependencies, run
`uv lock --upgrade`. The web UI's server is left out; the command that starts it
installs it ([docs/development/ui.md](docs/development/ui.md)).

## Verify

```bash
uv run pytest
```

All tests run offline against the public-safe tracks in `example/`. The
repository checks in `tests/repo/` (documents, citations, module boundaries) run
by default; `uv run pytest -m "not repo and not network"` leaves them out.

The web UI has tests of its own, on the client and on the server:

```bash
npm --prefix web/client ci
npm --prefix web/client test
npm --prefix web/client run build
uv run --package gpx-to-trip-web pytest web/server
```

Linting and formatting:

```bash
uv run ruff check .
uv run ruff format .
```

A snapshot of the package — modules and line counts, the import graph, the
models, the checks and the subcommands — for a review or a session, written to
the untracked `docs/generated/state.md`:

```bash
uv run python scripts/repo/state_summary.py
```

## Commands

Run them through `uv run`, which uses the project environment without you
activating it. `uv run gpx-to-trip --help` lists them, and
`uv run gpx-to-trip <command> --help` describes one. Every command prints one
JSON object, the same envelope whatever you called; `--help --verbose` adds
what a command reads, writes and implements, and the envelope itself is in
[docs/development/tools.md](docs/development/tools.md).

`find-places-along-route` sends the route's coordinates to a third-party
Overpass server; its data is © OpenStreetMap contributors under the Open
Database License. `prefetch-references` fetches the candidates' own Wikipedia
and website pages.

## Example input

`example/request.json` holds the request from the README: the Velo Dunajec
track over three days, 09:00 starts with an 11:00 start on day one, a preferred
70 km per day, and a hard 90 km limit. It is a realistic request, so it leaves
the fields it has no use for unset.

`example/request.full.json` is the complete template: every field of
`TripRequest` populated, including the ones the README scenario omits
(`start_date`, `max_ascent_m`, `mandatory_stops`, `locked_decisions`). Copy it
when writing a request by hand, and use `schema --model trip-request` for what
each field means. A test asserts it stays complete, so a new field cannot leave
it behind.

The tracks in `example/` are public-safe. Keep personal tracks and requests out
of the repository; `private/` and `*.private.*` are git-ignored for that.

## Using the tools from Python

The package has no dependency on an LLM or an agent harness:

```python
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.route import inspect_route

summary = inspect_route(load_track("example/multi-day.gpx"))
print(summary.distance_km, summary.ascent_m)
```

## Benchmarks

Not part of the suite, and not run by accident: these reach third-party
services.

```bash
uv run python scripts/measure/bench_endpoints.py --dry-run   # build the queries, send nothing
uv run python scripts/measure/bench_endpoints.py             # 6 requests, 2 s apart
```

Compares Overpass instances on what each says about itself (data timestamp,
rate-limit slots), on latency for the same real query, and on parity — the set
of `(osm_type, osm_id)` each returns. It prints the tables to paste into
[docs/plan/future/v3.md](docs/plan/future/v3.md) § *Rotating Overpass instances*,
which holds the rotation decision; `--json` keeps the raw
figures. It asserts nothing: a difference is a measurement.

`--radius CATEGORY=METRES`, repeatable, queries a category at another radius,
each value as its own query. The default form is the circles the package
sent before rectangles (D-11), with vertices at 0.75 of the radius; add
`--geometry-form bbox` to measure the rectangles it sends now.
Name the category's own radius too to keep a baseline:

```bash
uv run python scripts/measure/bench_endpoints.py --endpoint https://ovp.dresel.systems/api/interpreter \
    --category water --radius water=400 --radius water=1000 --repeats 3
```

Each first chunk is filled to the same statement budget, so a wider radius
reaches further along the route; the label states the span, and the figure to
compare is seconds per route kilometre.

`--filter-form regex --filter-form exact` queries the same chunk twice: with
one exact-match statement per value, as the package sends (D-51, the
default), and with the value-list regex it sent before. Only the filter
differs.

`bench_plan_forms.py` compares today's one query per kind of place with queries
that combine them. It prints the queries unless given `--send`, which for the pilot sends 26
timed requests and 25 small ones between them, over half an hour:

```bash
uv run python scripts/measure/bench_plan_forms.py --session pilot   # print the queries, send nothing
```

## What this file does not cover

Planning a trip, with the planner and its research workers on Claude Code, is
[README.md](README.md) § Quick start; what 1.0.0 does not do is its
§ Limitations, and what is planned after it [docs/plan/future/](docs/plan/future/).
