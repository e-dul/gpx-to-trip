# Quick start

Setup and the deterministic tools available today.

Status: these are the route, schedule, validation, and export tools. The
multi-agent planning workflow described in [README.md](README.md) is not
implemented yet, so there is no single command that produces a trip plan.

## Requirements

- Python 3.11 or newer.
- [uv](https://docs.astral.sh/uv/) for dependency management.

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
git clone https://github.com/your-account/gpx-to-trip.git
cd gpx-to-trip
uv sync
```

`uv sync` creates `.venv/` and installs the project with its development
dependencies. It resolves from the committed `uv.lock`, so you get the same
versions these tests were run against. To pick up newer dependencies, run
`uv lock --upgrade`.

## Verify

```bash
uv run pytest
```

All tests run offline against the public-safe tracks in `example/`.

Linting and formatting:

```bash
uv run ruff check .
uv run ruff format .
```

## Commands

Run them through `uv run`, which uses the project environment without you
activating it.

### The response

Every command prints one JSON object to stdout, in the same shape whatever you
called and whether or not it succeeded:

```json
{
  "status": "ok | warning | error",
  "command": "inspect-route",
  "message": "Velo Dunajec: 180.9 km, 874 m ascent, 4400 points. (1 warning)",
  "data": { "...": "the command's own result" },
  "issues": [
    { "code": "large_point_gaps", "severity": "warning", "message": "...", "detail": {} }
  ]
}
```

- `status` is derived from the gravest issue: `error` beats `warning` beats
  `ok`. It is never set by hand, so it cannot disagree with `issues`.
- `issues` holds anything needing attention, with a severity of `info`,
  `warning`, or `error`. An `info` issue leaves the status `ok`.
- `message` is a one-line human summary, with a count appended when something
  needs attention.
- `data` is `null` when the call could not be carried out.
- `command` is the subcommand you called, named the same way on every path —
  including a usage error. A call naming no valid subcommand reports
  `gpx-to-trip`, since there is none to name.
- Repeated detail inside `issues` is capped at twenty items alongside a total
  count, and anything left out is marked `<key>_truncated`.

Exit codes:

| Code | Meaning |
|---|---|
| `0` | status `ok` or `warning` |
| `1` | the call could not be carried out: bad arguments, input, or I/O |
| `3` | the checks ran and did not pass |

Both failures report `status: "error"`; the exit code and the issue's `code`
say which kind. Codes are stable identifiers — `invalid_gpx`, `invalid_plan`,
`not_found`, `target_exists`, `io_error`, `invalid_input`,
`invalid_arguments` — so you never branch on an exception name.

Bad arguments come back in this same envelope, not as argparse's usual plain
text. The exceptions are `--help` and `--version`, which are argparse's own
output.

### schema

Print the JSON Schema of one of the models you write or read.

```bash
uv run gpx-to-trip schema --model trip-request
```

`--model` is one of `candidate`, `daily-limits`, `day-plan`, `overnight-area`,
`plan`, `planned-stop`, `source`, `trip-request`, or `worker-result`. The
response carries the schema under `data.schema`, with the class name and the
model name it was asked for.

Every model rejects unknown fields, which the schema states as
`additionalProperties: false`. A misspelled field name is an error rather than
a silently dropped value, so a mistyped `max_distance_km` cannot turn into a
plan with no hard limit. Read the schema rather than inferring the fields from
an example.

### inspect-route

Summarise a GPX track and report problems with the input data.

```bash
uv run gpx-to-trip inspect-route example/multi-day.gpx
```

Reports distance, ascent and descent, elevation coverage, the bounding box, and
findings such as missing elevation, recording gaps, and absent timestamps.

Total ascent depends on how much elevation noise is filtered out, so the
threshold is a flag and the value used is always reported back:

```bash
uv run gpx-to-trip inspect-route example/multi-day.gpx --ascent-threshold-m 10
```

It also measures where the climbing is, not only how much of it there is. The
response carries twelve coarse bins, the average metres of ascent per
kilometre, and the steepest bin — enough to see that a day should be shorter
than the preferred distance. The full profile, one bin per kilometre, is
written to a file for the tools that need every bin:

```bash
uv run gpx-to-trip inspect-route example/multi-day.gpx --run runs/20261031T192249Z-multi-day
# -> runs/.../route/profile-multi-day.json, and data.profile.detail says where

uv run gpx-to-trip inspect-route example/multi-day.gpx \
  --bin-km 0.5 --profile-out /tmp/profile.json
```

`--bin-km` sets the saved resolution; `--profile-out` overrides where it goes
and wins over the run. With neither `--run` nor `--profile-out` the measured
bins are discarded and the response says so (`profile_detail_not_persisted`),
rather than leaving you to assume the coarse summary was all there was. Read
the file, not the summary, when a boundary depends on a single kilometre.

A bin whose points carry no elevation reports `null` ascent, not `0.0`, and a
track with no elevation at all has no profile.

### find-places-along-route

Find overnight, resupply, and sightseeing candidates near the track, from
OpenStreetMap. This is the cheap pass that runs *before* stage boundaries are
chosen: a boundary can only become an overnight area if something is there.

```bash
uv run gpx-to-trip find-places-along-route example/multi-day.gpx \
  --run runs/20261031T192249Z-multi-day --categories water,overnight
```

`--run` is required here, unlike the other tools: every query is a source
record the plan needs, and the run is where evidence is kept. The run gains

```text
places/query-water-1.overpassql   the exact query sent
places/raw-water-1.json           what came back, unmodified
places/places.json                every place, with name, coordinates, at_km, and tags
places/sources.json               one source record per query
```

Each place carries the tags its category matched on, plus `heritage`,
`ref:nid`, `wikidata`, `wikipedia`, `website` and `opening_hours` where the
object has them. The first four are what let a candidate be ranked by
significance rather than chosen by eye; the last two are what a research brief
would otherwise pay a search each to rediscover. Nothing else is kept — an OSM
object's remaining tags are not a plan's business.

Categories are `overnight`, `water`, `food`, `supplies`, `attraction`, `rest`,
and `toilets`; omit `--categories` for all of them. Each has its own search
radius, since four kilometres is a reasonable detour to a town and four hundred
metres is the limit for a water tap. Override one with
`--radius overnight=6000`.

The response carries the gaps first, then per-bin counts and the nearest named
place in each. The gap is the figure that moves a stage boundary:

```text
42.1 km with no water found, from km 88.0 to km 130.1. A stage boundary in this
stretch has to account for it.
```

Three distinctions the response keeps, and you should not collapse:

- `found: 0` means nothing with the matched tags is in OpenStreetMap within the
  radius searched. It is not evidence that nothing is there.
- `found: null` means that category's query failed. Unknown, not absent.
- **A `found: 0` has already been asked twice.** An empty answer is re-queried
  once before it is believed, because the public endpoint at capacity answers
  HTTP 200 with no elements and no remark — a dropped result arriving in the
  shape of a negative one. A zero that survives the second query is reported as
  a zero; if the second query fails, the first empty answer stands and the
  count is one nothing could confirm. Where a whole category comes back empty
  and matters, <https://overpass-api.de/api/status> says whether the server is
  busy.
- `offset_m` is a straight line to the nearest recorded track point, not a
  detour distance. Nothing yet costs detours.

Long routes are split into chunks of `--chunk-km` (default 50) and queried once
per category per chunk, so one timeout costs one stretch rather than the route.
A rate-limited or unavailable request is retried once and then given up on. The
limit measures the thinned geometry, which is what the server's work scales
with, so a chunk covers more route than 50 km wherever the thinning cut
corners — while the span it reports is route kilometres, the same measure as a
place's `at_km`.
Each query names one circle per track vertex rather than one corridor around
the whole line: the linestring form of Overpass's `around` is valid and matched
nothing against the public endpoint, while a union of circles answers.

How closely the track is followed is derived per category from its own radius,
at `0.75` of it — about 1875 m for `attraction`, 300 m for `water` — so a wide
search sends a fraction of the vertices a narrow one does. `--vertex-spacing-m`
overrides it for every category at once. The spacing each category used is
reported beside its radius in the response.

A long call prints its progress to stderr — which category, which chunk, how
many elements, how long each query took — while the JSON envelope goes to
stdout as usual. The same figures land in the run's `events.jsonl` as one
`overpass_query` event per query, which is where they can be read after the
fact.

**Answers are cached locally.** A category over a 65 km route takes about 54
seconds, so a repeated or replanned call is served from
`.cache/overpass/` beside the run directories rather than from the public
endpoint. Three things to know:

- A hit is not a fresh retrieval. The `Source` record carries the age of what
  the cache held, so a month-old answer is never reported as newly checked, and
  the `overpass_query` event says `cached: true` with that age in seconds.
- An entry lasts 30 days, or 7 if it found nothing, and a failed query is never
  cached. An outage cannot become a persistent "nothing is known here".
- `--no-cache` queries every time and stores nothing, `--refresh` replaces what
  was held, and `--cache-dir` puts it elsewhere. A cached answer and a fresh
  one are otherwise identical.

Data is © OpenStreetMap contributors under the Open Database License, and the
query sends the route's coordinates to a third-party server.

### evaluate-day

Build the time budget for one riding day and check it against limits.

Give it the track and the span, and it measures the distance and ascent itself:

```bash
uv run gpx-to-trip evaluate-day \
  --day 1 --start-time 11:00 \
  --gpx example/multi-day.gpx --from-km 0 --to-km 60 \
  --stop-minutes 90 \
  --preferred-distance-km 70 --max-distance-km 90 --max-duration-h 8
```

`--from-km` and `--to-km` default to the start and the end of the track. The
response records the span it measured under `data.span`, including the file,
the requested boundaries, and the elevation coverage behind the ascent.

Prefer this over copying figures out of an `inspect-route` response: a mistyped
distance or ascent would produce a confident but wrong schedule, and nothing
would catch it. For a day that does not come from a track, supply the figures
instead:

```bash
uv run gpx-to-trip evaluate-day --start-time 11:00 --distance-km 60 --ascent-m 300
```

The two forms cannot be combined, since that would give the same number two
sources of truth.

The day budget is riding time plus stops plus buffer. Riding time is estimated,
never measured: the example tracks carry no point timestamps, so every result
includes the speed model's parameters.

Omit `--stop-minutes` and the stops are derived instead of left at zero. The
day's whole stop budget is ten minutes per hour ridden plus five per 200 m
climbed, over everything but the final hour of riding — a rider within an hour
of the finish rides on, and the climbing inside that hour is excluded with it.

A stop falls at each hour mark, and the one at every second hour is the meal.
Eating is resting, so the meal takes up to 30 minutes *out of* that budget
rather than adding to it, and the remainder spreads over the other breaks. A
day whose budget is smaller than a meal becomes one short meal and no other
stop.

Each stop comes back under `data.stops` with the kilometre it falls at, the
split sits in `data.assumptions.stop_budget`, and the parameters in
`data.assumptions.stops` (A-12, D-14).

A derived stop is a *position*, not a place. Nothing has been looked up there
and nothing is known to exist; `find-places-along-route` is what finds places.

Pass `--stop-minutes` to state the budget yourself, which suppresses the
derivation rather than adding to it. `--stop-minutes 0` plans a day with no
stops at all.

Where the climbing in the counted stretch is unmeasured, the surcharge cannot
be computed: the result carries `rest_time_ascent_unverifiable` and the budget
holds only the hourly part. It is not treated as flat.

Preferences and hard limits are reported differently. Exceeding
`--preferred-distance-km` gives `status: "warning"` and exits `0`; exceeding
`--max-distance-km` gives `status: "error"` and exits `3`.

Omitting `--ascent-m`, or giving a track whose points carry no elevation, means
the ascent is unknown. It is not treated as zero, and the output says the
estimate is optimistic as a result.

### export-days

Split a track into one GPX file per riding day.

```bash
uv run gpx-to-trip export-days example/multi-day.gpx \
  --boundaries-km 60,120 --out-dir ./exports
```

Boundaries are cumulative distances where days end, excluding the start and the
end of the track. They snap to the nearest recorded track point, so exported
distances differ slightly from the requested figures; the output reports both.

### save-worker-result

Check a research worker's output against the `WorkerResult` model and save it
in a run.

```bash
uv run gpx-to-trip save-worker-result worker.json --run runs/20261031T192249Z-multi-day
```

Writes `workers/<worker>-<n>.json` inside the run. This is the only way a
worker's output enters a run: a worker writing raw JSON into the run directory
would bypass the model boundary.

A result citing a source id it does not carry is **refused** and nothing is
written — a dangling citation would reach the plan as evidence resolving to
nothing. A candidate with no source at all is stored with a warning, since the
result is still a record of what the worker said.

An empty result is `info`, not a failure: finding nothing is a legitimate
outcome, and `places_not_found` makes the same distinction. The warning is
reserved for an empty result that records no `failed_research` and no
`uncertainties` — one a reader cannot tell from research that never ran.

### save-plan

Check a plan against the `Plan` model and save it as the next version in a run.

```bash
uv run gpx-to-trip save-plan draft.json --run runs/20261031T192249Z-multi-day
```

Writes `plans/plan-v<N>.json` inside the run, where `N` is the next version
there. A submitted `version` is reported as reassigned rather than honoured, so
a revision cannot overwrite the plan it revises (R-06). A misspelled field is
rejected here — `invalid_plan`, exit `1` — instead of becoming a plan carrying
a limit nobody applied.

Saving checks the plan's structure, not its truth. A plan that saves cleanly
has had nothing verified; run `validate-plan` for the checks.

### validate-plan

Check a saved plan against its own recorded data and constraints.

```bash
uv run gpx-to-trip validate-plan path/to/plan.json
```

Checks that every riding day has an explicit start time, that hard limits are
respected, that distances match their day boundaries, that the days chain into
one journey without gaps or overlaps, that overnight entries stay area-based,
that source references resolve, and that a day marked `provisional` says in its
`uncertainties` what has to be settled (D-15).

A stop flagged `derived` is exempt from the source checks: a break a rule
placed is a calculation, not a claim about the world, and it has no source
because none exists (A-13).

These checks confirm a plan is consistent with what it records. They do not
confirm that it agrees with reality: nothing here establishes that a route is
rideable or that accommodation exists.

### new-run

Create a timestamped run directory and copy the inputs into it.

```bash
uv run gpx-to-trip new-run \
  --request example/request.json --track example/multi-day.gpx
```

Produces `runs/<timestamp>-<slug>/` containing `input/`, `exports/`,
`workers/`, and a `manifest.json`. The slug is the track filename unless
`--slug` overrides it. Inputs are copied rather than referenced so a run stays
reproducible after the originals change. `runs/` is git-ignored.

### Recording a run

Pass `--run` to any command to record the call in the run's `events.jsonl`:

```bash
uv run gpx-to-trip inspect-route example/multi-day.gpx --run runs/20261031T192249Z-multi-day
```

Each event holds the command, its arguments, how long it took, how large the
response was, the status, and any issue codes — so a finished run shows what
planning actually did, not only what it produced. Omit `--run` and the call
simply goes unrecorded. A `--run` that is not a run directory gives you a
`run_log_unwritable` warning, not a failed call.

### append-note

Append a working note to the run's `notes.md`, and a line to its event log.

```bash
uv run gpx-to-trip append-note --run runs/20261031T192249Z-multi-day \
  --phase stages --text "Day 1 ends at 62 km: the next town cluster would push the climb into the afternoon."
```

`--phase` is one of `request`, `route`, `stages`, `research`, `schedule`,
`validation`, `report`, `correction`, or `lesson`.

Notes explain the planning; they do not hold it. Anything the plan depends on
belongs in the plan, the request, or a worker result, where the checks can see
it. A `lesson` note applies to that run alone until a person promotes it into
[docs/trip-planning/lessons.md](docs/trip-planning/lessons.md).

### close-run

```bash
uv run gpx-to-trip close-run --run runs/20261031T192249Z-multi-day --status complete
```

Sets the manifest `status` to `complete` or `abandoned`. A run is `in_progress`
until then, which is what tells work in progress from a previous attempt. One
trip is assumed to be planned at a time, so runs are not grouped above the run
directory.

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

## What is not here yet

- Stage boundary proposals. `evaluate-day` scores a span you supply,
  `inspect-route` says where the climbing is, and
  `find-places-along-route` says where the services are, but nothing chooses
  the boundaries. Detour costing is still an open question in
  [docs/specification.md](docs/specification.md).
- Deep research of attractions, overnight areas, and resupply.
  `find-places-along-route` finds the candidates; nothing researches them yet.
- Request loading, placing a researched point on the route, saving worker
  results, and report rendering. The `TripRequest` and `WorkerResult` models
  exist, and `schema` publishes their contract, but no subcommand loads or
  saves them yet. Plan versions do have a home: `save-plan`.
- The coordinator, research workers, and generated trip reports.

See [PLAN.md](PLAN.md) for the active milestone.
