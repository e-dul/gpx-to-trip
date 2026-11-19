# Quick start

Setup and the deterministic tools available today.

**To plan a trip, you do not call these.** Open the repository in Claude Code
and run `/plan-trip <track.gpx>` with a sentence about the ride — see
[README.md](README.md) § Getting started. This file is the layer underneath:
the route, schedule, placement, validation and export tools, each usable on its
own without an LLM, and what the planning skill calls one at a time.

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

All tests run offline against the public-safe tracks in `example/`. The
repository checks in `tests/repo/` (documents, citations, module boundaries) run
by default; `uv run pytest -m "not repo and not network"` leaves them out.

Linting and formatting:

```bash
uv run ruff check .
uv run ruff format .
```

A snapshot of the package — modules and line counts, the import graph, the
models, the checks and the subcommands — for a review or a session, written to
the untracked `docs/generated/state.md`:

```bash
uv run python scripts/state_summary.py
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
  "run_id": "20261031T192249Z-multi-day",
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
- `run_id` is the run this call was recorded in, read from that run's
  `manifest.json` rather than from the `--run` path you typed, and `null` where
  the call named no run. Every response that names a document names it by a
  path; without this a reader who did not make the call cannot say which run
  the path belongs to. A `--run` pointing at something that is not a run
  leaves it `null` and says so in `issues`.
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

#### Reading one figure: `--field`

Every subcommand takes `--field <path>`, repeatable. It narrows `data` to the
paths you name and changes nothing else — `status`, `command`, `message` and
`issues` are all still there, so a warning cannot be projected away (D-02e), and
`run_id` still says which run the call was in:

```bash
uv run gpx-to-trip inspect-route example/single-day.gpx \
  --field distance_km --field ascent_m
```

```json
{
  "status": "ok",
  "command": "inspect-route",
  "run_id": null,
  "message": "Bardo-Swidnica: 64.7 km, 838 m ascent, 13 m/km, 2189 points.",
  "data": { "distance_km": 64.65071032188085, "ascent_m": 837.7200000000003 },
  "issues": [{ "code": "no_point_times", "severity": "info", "message": "..." }]
}
```

- A path is **relative to `data`** and dotted, with list indexes as steps:
  `segment_point_counts.0`, `start.lat`. The key in the
  response is the path as you wrote it.
- A path that does not resolve is an **error** — `field_unknown`, exit `1`,
  `data: null` — and the message lists the fields available at the step that
  failed. A mistyped path never comes back as a figure the response does not
  carry.
- It is **read-only**: the run's event log records the call, not the view, so
  the logged status, issue codes and response size are the full response's.

### schema

Print the JSON Schema of one of the models you write or read.

```bash
uv run gpx-to-trip schema --model trip-request
```

`--model` is one of `candidate`, `candidate-finding`, `daily-limits`,
`day-judgement`, `day-plan`, `manifest`, `manifest-document`,
`merged-candidates`, `overnight-area`, `plan`, `planned-stop`,
`request-record`, `research-candidate`, `research-plan`, `research-topic`,
`source`, `stop-alternative`, `stop-candidate`, `stop-hours`,
`stop-placement`, `stop-reading`, `stop-readings`, `trip-request`, or
`worker-result`. The response carries the schema under `data.schema`, with
the class name and the model name it was asked for.

**What is published is what you write or are handed.** `research-topic` and
`research-candidate` are published because you write them by hand, and
`manifest` because its rows are what a figure in a report is traced through.
What a tool writes and you only read — a stop's search, its weight, its span, a
merged candidate — stays unpublished and is reachable nested inside the document
that carries it: constructing one would be inventing the arithmetic the tool
exists to do.

**Length bounds are in the schema**, as `maxLength` and `maxItems` on the field
they bind: 300 characters for a single line, 4000 for prose, 50 items for a
list.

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

Reports distance, ascent and descent, elevation coverage, the bounding box,
`start_end_distance_m` — the straight line from the first point to the last,
which says whether the track returns to its start without deciding whether
that matches the trip described — and findings such as missing elevation,
recording gaps, and absent timestamps.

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
  --run runs/20261031T192249Z-multi-day
```

`--run` is required here, unlike the other tools: every query is a source
record the plan needs, and the run is where evidence is kept. The run gains

```text
places/query-food-1-001.overpassql   the exact query sent, per category and chunk
places/raw-food-1-001.json           what came back, unmodified
places/places-001.json               every place, with name, coordinates, at_km, and tags
places/route-bins-001.json           one row per km: terrain, counts per category, accrued stop time
places/sources-001.json              one source record per query
```

`-001` is the **pass**: every document a call writes is numbered, so searching
the same run again writes `places-002` beside the first answer and overwrites
nothing (D-22). The figures that distinguish one pass from another — the
categories, the radii, the bin widths, the endpoint — are in the manifest row
for each document rather than in its name, and the response's `detail.pass`,
`detail.parameters` and `detail.derived_from` say the same. Every consumer
returns a `places_read` or `bins_read` naming the document it used, its number
and those parameters: a figure is re-derivable only against the pass it came
from.

`route-bins-<NNN>.json` is the table a day is read from, at one kilometre per
row (`--route-bin-km`). Each row carries the bin's ascent and descent, a count
per category — plus `rest_sheltered`, the rest places a tag establishes to be
under a roof. The two readings stay separate: flat and dense is a stop, steep
and empty is not. A zero count is a negative search result and a category
missing from a row's `counts` had no answer at all. The table times nothing:
discovery runs before the request exists, so the trip's pace is applied by stage
proposal, where it is known. `route/profile-*.json` is left
exactly as `inspect-route` wrote it; the terrain here is recomputed from the
same track, so pass the same `--ascent-threshold-m` if you changed it.

Each place carries the tags its category matched on, plus `heritage`,
`ref:nid`, `wikidata`, `wikipedia`, `website` and `opening_hours` where the
object has them, and `shelter`, `covered` and `bench` — what separates a roofed
bus stop from a bare pole. The first four are what let a candidate be ranked by
significance rather than chosen by eye; the last two are what a research brief
would otherwise pay a search each to rediscover. Nothing else is kept — an OSM
object's remaining tags are not a plan's business.

Categories are `overnight`, `water`, `food`, `supplies`, `attraction`, `rest`,
`toilets`, `natural` and `settlement`. What a pass searches is the run's
request, not a flag (D-84): `food`, `supplies`, `rest`, `attraction`, `natural`
and `settlement` always; `overnight` for a request that is not a single day;
`water` and `toilets` where `preferences.extra_categories` names them. Without a
request, the first six. A call carries what the run's newest pass answered with
the same parameters and fetches only what is missing; `--refresh` asks
everything again. A category not searched reads `status: not_searched`, never
`found: 0`.
`settlement` is the cities, towns, villages and hamlets the route passes: a
label for a stretch, never a service (D-83). Each has its own
search radius, since four kilometres is a reasonable detour to a town and four
hundred metres is the limit for a water tap. Override one with
`--radius overnight=6000`.

`natural` is lakes, reservoirs, summits, mountain passes and beaches, at the
attraction radius: the feature a rider names as the stop itself. Most are mapped as ways or
relations, so the position is the feature's **centre**, not where the route
meets it — for a long lake that centre can sit kilometres from the track, and
the candidate's reach cost is what says so.

The response carries the gaps first, then per-bin counts and the nearest named
place in each. The gap is the figure that moves a stage boundary, and it names
which other categories cover the stretch it reports (D-35) — a gap in water is
not a gap in everything, and a warning that does not say so sends a rider past
a supermarket 43 m off the track:

```text
42.1 km with no water found, from km 88.0 to km 130.1. The stretch does hold
supplies (26, nearest km 118.2 at 43 m off the track), food (3, nearest km
118.4 at 61 m off the track). A stage boundary in this stretch has to account
for it.
```

Where nothing covers it the finding says that instead, and a category whose own
query failed is listed as unknown inside the stretch rather than counted as
empty.

The same per-category summary is written into the pass's places document, gaps and
their cover included, so a closed run can be read without recomputing it.

Three distinctions the response keeps, and you should not collapse:

- `found: 0` means nothing with the matched tags is in OpenStreetMap within the
  radius searched. It is not evidence that nothing is there.
- `found: null` means that category's query failed. Unknown, not absent. An
  answer the server marked as unfinished — a `remark` beside the elements — is
  a failure too, even with elements in it (D-50).
- **A `found: 0` has already been asked twice.** An empty answer is re-queried
  once before it is believed, because the public endpoint at capacity answers
  HTTP 200 with no elements and no remark — a dropped result arriving in the
  shape of a negative one. A zero that survives the second query is reported as
  a zero; if the second query fails, the first empty answer stands and the
  count is one nothing could confirm. Where a whole category comes back empty
  and matters, the status page of the endpoint that was used — `data.endpoint`
  with `/interpreter` replaced by `/status` — says whether the server is busy.
  A status page that times out is itself that answer.
- `offset_m` is a straight line to the nearest recorded track point, not a
  detour distance. Nothing yet costs detours.

Long routes are split into chunks of at most `--query-budget` Overpass
statements (default 420) and queried once per category per chunk, so one
timeout costs one stretch rather than the route. A rate-limited or unavailable
request is retried once and then given up on. The budget counts what the
server's run time is bound by — one `around` per exact tag value per vertex,
since values are matched exactly rather than by regex (D-51) — so how much
route a request covers is derived rather than configured: `food` at five values
and 900 m spacing takes about 76 km of thinned line, `rest` at seven values and
600 m about 36 km. The span a chunk reports is route kilometres, the same
measure as a place's `at_km`, and is longer than the thinned geometry it sent
wherever the thinning cut corners.
Each query names one circle per track vertex rather than one corridor around
the whole line: the linestring form of Overpass's `around` is valid and matched
nothing against the public endpoint, while a union of circles answers.

A category with a small radius — `water`, `rest`, `toilets` — is queried at
1200 m and filtered back to its own radius (D-52). The wider circle costs
almost nothing, and its margin lets the vertices sit `1200 − radius` apart
while still covering the radius on any track shape: 800 m for `water`, 600 m
for `rest`. Every other category is followed at `0.75` of its radius — about
1875 m for `attraction` — which covers roughly 93% of it on a straight track
and can miss a place where the track winds. `--vertex-spacing-m` overrides the
spacing for every category at once. The response reports each category's
`radius_m`, the `query_radius_m` actually sent, and the spacing used.

A long call prints its progress to stderr — which category, which chunk, how
many elements, how long each query took — while the JSON envelope goes to
stdout as usual. The same figures land in the run's `events.jsonl` as one
`overpass_query` event per query, which is where they can be read after the
fact.

**Answers are cached locally.** A cold pass over a 65 km route takes about
1.5–2 minutes — from a few seconds per category up to about 45 s for `rest` —
so a repeated or replanned call is served from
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

### propose-stages

Propose stage variants for the whole route (procedure §4).

```bash
uv run gpx-to-trip propose-stages --run runs/20261105T150133Z-single-day
```

Reads the request record, the route-bins table and the pass it was built from,
and the stop candidates `resolve-stops` wrote, each defaulting to the run's
newest (`--request`, `--bins`, `--places`, `--candidates`). Limits and pace come
from the request; there are no limit flags. `--buffer-h` is the one setting of
the agent's own: the contingency every day carries, one figure for the trip,
recorded in each day's pacing as `"flag"` (the project default where omitted);
`adjust-variant` keeps the proposal's pacing, buffer included. Writes `stages/stages-v<N>.json`:
every variant, each day a `DayPlan` with its load, violations, figures and
placed stops, and what they were computed from (D-57). Each break takes a place
in reach or keeps its search; the rider's resolved stops are decided stops, and
an unresolved one makes every day provisional. One more variant, `area_based`,
copies the first's split and offers each break as a stretch with its options
instead of a place. Each day's `backups` lists, per stretch between its stops,
the food and supplies discovered in it, nearest by detour, at most three, with
`found` counting them all (A-20, D-88); they take no time in the day. Each
day's `day_characteristics.windows` lists the density windows it passes, with
their `peak_ratio` (D-58). Each variant's `readings` lists what §4.1 puts to
the rider: a stop's reading (`reading: stop`, D-65); a meal whose window holds
no food, with the nearest food either way (`reading: meal_in_food_gap`); and,
where the request states no `resupply_every`, a day's stretch with no shop
longer than its stop rhythm (`reading: supplies_gap`, D-88). A rider's stop
that absorbed the break beside a stretch's only shop is `only_service_removed`
among the issues, as a move or settle in `adjust-variant` that does the same
is; `save-plan` reports a settle of an earlier selection it does not carry as
`settle_not_carried` (D-89). The response summarises each
variant — its boundaries, whether it meets the hard limits, its longest day
and detour — and, where the request states `max_day_duration_h`, each day's
`spare_time`: the deadline, `day_end_time`, the buffer, the room left with the
buffer included, and an outcome. `ask` is a buffer's worth of room or more, a
question for the rider; `suggest` is less, for the report; `unknown` is a day
whose climbing is unmeasured; a day with no room has no entry (D-68). Each
entry's `windows` are the day's labelled windows, the one it ends in first —
where a proposal of the rider's agreed minutes starts.
`max_finish_time` is the deadline where the request gives one (D-74). Each day's
`schedule.daylight` holds sunrise, sunset and civil dusk at its ends on its date,
read from the request's track in its `time_zone`, or `known: false` with the
reason; riding that ends after civil dusk is `finish_after_dusk` (D-75).

Each variant's `days` is the day as the agent reads and quotes it, so no step
opens the document with a script: start, riding start, finish and day-end
times; `riding`, `stop_time`, `buffer` and `total` each as whole `minutes` and
as the `text` to quote (`4 h 22 min`); sunset; and one row per stop —
`break_id` (the name `adjust-variant` and `query-break` take, null for a stop
no rule placed), name, kind, `at_km`, `arrival`, `minutes`, `minutes_origin`
(`rider`, `source`, `effort` or `none` at zero, D-90), `placed_by`
(`rider`, the rule — `rhythm` or `effort` — or `decision`), `purposes` (what
the stop serves: its kind, then each mark that folded into it, D-85),
`detour_min` (out and back to its place, counted in the day; null for a stop
that took no place), `within_stop_time`,
the `hours` reading and the stretch of an area stop. Every figure is copied
from the document; none is computed for the response.

Every variant is returned, one that breaks a limit included, compliant ones
first. Where none meets the hard limits the call exits `3`, names the closest
miss, and still writes the document: ask the rider whether the limit or the
day count changes. A single-day route has one split and no overnight.

### select-variant

Record the variant planning continues with, at the end of §4.

```bash
uv run gpx-to-trip select-variant selection.json --run <run>
```

The draft is the agent's judgement (`schema --model stage-selection`): the
`variant_id`, the `reason`, and per other variant what it gives up, kept for §7,
§8 and the report. It is checked against the run's newest proposal and written
as `stages/selection-v<N>.json`, its row naming that proposal. Refused, exit
`1`: an id the proposal does not hold (`variant_not_found`, listing the ids it
does), and a variant breaking a hard limit (`variant_breaks_hard_limits`, with
its violations) — the rider's decision about it is a new request version and a
new proposal (D-57). A proposal answering an older request than the run's newest
warns `stages_stale` (D-59).

### adjust-variant

Apply §6's adjustments to the selected variant.

```bash
uv run gpx-to-trip adjust-variant adjustment.json --run <run>
```

The draft (`schema --model stage-adjustment`) lists every adjustment, the whole
set each time; the variant is recomputed from its own split and written as
`stages/adjustment-v<N>.json`, which `save-plan` then builds from. Each names a
rule-placed break by its `break_id` — day, kind and riding-time mark, as in
`d1-meal-2.00h`, which the `days` rows and `schedule.stops` carry — a place
by `osm_type` and `osm_id`, and a reason:

- `decline` — the place leaves that day's candidates and the break is placed
  again without it;
- `settle` — the break takes the place, a researched visit included, at its own
  minutes. A stated `minutes` over the break's is reported
  (`visit_exceeds_break`) with the extra minutes for the rider: added time is a
  request line, never an adjustment.

Neither changes a day's time or a boundary. A draft naming a day, a break or a
place the variant and the pass do not hold applies nothing (exit `1`). The run's
newest research merge weighs the candidates (D-60). The response carries the
adjusted variant's `spare_time` and `days`, as `propose-stages` does (D-68).

### query-break

List the places one break of the selected variant could take.

```bash
uv run gpx-to-trip query-break --break d1-meal-2.00h --run <run>
```

The break is read off the run's newest adjustment of the selection, or the
selected variant where nothing adjusted it yet, so a moved break is asked
about where it stands. Each place of the categories the break's kind admits,
inside the window around it (`window_km`, a quarter hour at the proposal's
`detour_speed_kmh`), comes with the figures placement decides on (D-87, D-40,
D-86): `detour_min`, `within_stop_time` against the break's `minutes`, the
`weight` and the tags that gave it, and the `hours` reading at the break's
arrival; `current` marks the
place it takes now. Best first, at most `MAX_REPORTED_ITEMS`, with `in_reach`
counting them all. Nothing is written: a choice is a `settle` or a `decline` in
`adjust-variant`.

### export-days

Split a track into one GPX file per riding day.

```bash
uv run gpx-to-trip export-days example/multi-day.gpx --run runs/<run>
```

The destination is always the run's own `exports/`, as `day-<n>-<NNN>.gpx`
where `<NNN>` is the export call, beside an `exports-<NNN>.json` recording what
that call did. `--run` is required: a day's GPX written anywhere else is a
deliverable the run cannot show.

Boundaries are cumulative distances where days end, excluding the start and the
end of the track. **Omit `--boundaries-km`** and they come from the run's
current plan version, which is where the days were decided; state them only for
a track the run holds no plan for. The response's `boundaries_from` says which
of the two it used — a silent override would reintroduce the retyping. They
snap to the nearest recorded track point, so exported distances differ slightly
from the requested figures; the output reports both.

### rank-candidates

Cut and order a day's discovered candidates per research topic — stages 1
and 2 of the research funnel (D-78).

```bash
uv run gpx-to-trip rank-candidates --run runs/20261031T192249Z-multi-day --day 1
```

The day is the selected variant's: its span, its meal and its backups come
from the run's selection, and a run with none is refused
(`ranking_without_selection`, D-88). Writes `places/ranking-v<N>.json`, a
revision over the run's newest discovery pass. Per topic — `research-sights`
over `attraction` and `natural`, `research-services` over `food`, `supplies`
and `water` — it holds every place of the day's span with its rank, or the
stage-1 reason it was cut (`minor_kind`, `unnamed` for the sights), and the
clusters, each ranked once through a representative. The order is the
request's `interest_categories`, then spread: one equal span per retrieval of
the `--budget`'s quota, filled round-robin. The services rank the day's meal
first — the place it took, else the best food in its window, `trigger: meal` —
then each stretch between its stops whose backups hold one option, that
option as `sole_backup` (D-88); the response gives `thin_stretches`, a stretch
with `found: 0` holding nothing to research. A cluster is a run of kilometres
whose in-reach count is at least three times the day's median, with two or
more places stage 1 kept. The response gives the cut counts per reason and per
minor kind, the clusters with
`cluster_threshold` and `cluster_bins` (each dense or near-miss kilometre's
counts), the top of each order and the day's pass-by list. Computation only, so a
re-rank costs no query.

### prefetch-references

Fetch the ranked candidates' own references — stage 3 (D-80).

```bash
uv run gpx-to-trip prefetch-references --run runs/20261031T192249Z-multi-day --limit 20
```

For the newest ranking's candidates in rank order, up to `--limit`: the
Wikipedia summary by the `wikipedia` tag (or the `wikidata` tag's sitelink in
`--lang`, by default the ranking's commonest article language) and the
`website`. Writes each raw response under `workers/prefetch/`, and
`workers/prefetch-<NNN>.json` with a `Source` per fetch, each fetch's first
line, the failures and the elapsed time. The only command beside
`find-places-along-route` that uses the network: one user agent, a 10 s
timeout, a 1 s pause between fetches. Not counted against A-17's cap, which
bounds the workers; `made`, `failed` and `elapsed_s` are reported beside it.

### save-research-plan

Distribute the run's retrieval cap across research topics and save the
distribution, before any research is done.

```bash
uv run gpx-to-trip save-research-plan research-plan.json \
  --run runs/20261031T192249Z-multi-day

# the small budget, for a development run that has to finish while watched
uv run gpx-to-trip save-research-plan research-plan.json \
  --run runs/20261031T192249Z-multi-day --budget test
```

**Leave `retrieval_cap` and every `retrieval_quota` out of the document.**
They come from the named research budget — `--budget default` (A-17's cap) or
`--budget test` — and the response says which figure the budget supplied and
which the document stated itself. A stated figure overrides the budget and is
reported as an override; a topic whose worker the budget has no quota for is
refused rather than allocated zero.

A plan selects from a ranking: **one with no ranking in the run is refused**
(`research_plan_without_ranking`), as is one whose newest ranking is of another
day. The plan names the ranking it selected from (`ranking`,
`ranking_version`) and each candidate's `rank` and `cluster`; a candidate taken
out of the ranked order, cut, or absorbed into a cluster without a `note` is a
warning (`research_departure_unexplained`, D-78).

Writes `workers/research-plan-<NNN>.json` inside the run: the day, the span, the
cap with its reason, and one topic per purpose carrying the worker that owns
it, its depth, its retrieval quota, the claims it is to settle and its
candidate list. The planner distributes, the worker researches; this call
retrieves nothing.

The claims come from a fixed vocabulary — `identity`, `access`, `visit_forms`,
`hours`, `visit_minutes`, `water_available` (D-76). Each topic is also given
its `candidate_cap`, the most retrievals one candidate may take once every
candidate has had one: `max(2, 2 × ceil(quota / candidates))`, overridable with
a `candidate_cap_reason` (D-77).

Each candidate is given as an OSM reference — `{"osm_type": "node", "osm_id":
11}` — and its name, categories and position are read from the run's
the run's newest discovery pass. A name or position the caller states is replaced by the
discovered one, so a candidate list is never retyped beside discovery. A
reference the run never discovered is **refused**.

Three further refusals: quotas summing past the cap (A-17 only holds if it is
pre-allocated — two workers in flight cannot read a shared counter), a topic
listing more candidates than its quota (not every one could have its one), and
the same `(osm_type, osm_id, claim)` in two topics. Two topics may research one
place for *different* claims, which is the normal case for a node that is both
`food` and `attraction`; both buying the same claim spends two quotas on one
answer. A candidate outside the stated span is a warning: the position came
from discovery, so the span is the figure in doubt.

**One brief per topic with candidates** is written beside the plan,
`workers/brief-<worker>-v<N>.json`, its schema in
`workers/contract/worker-brief.schema.json`, and `data.briefs` names each with
its size in bytes (D-79). It is derived from the plan, the ranking, the
newest prefetch and the newest merged candidates, and never edited: each
candidate's tags as `starting_points` and `leads`, its note as its `question`,
its prefetched summary, and only the claims not yet settled. The delegation
names the worker and the brief's path. `--no-prefetch` leaves the prefetched
summaries out, for comparison; each brief records which. A prefetch made from
another ranking than the plan's is left out with a warning
(`research_prefetch_other_ranking`).

### save-request

Check a request drafted from the rider's own words, and save it in the run.

```bash
uv run gpx-to-trip save-request record.json --run runs/20261105T150133Z-single-day
```

A rider arrives with a track and a sentence, not with JSON, so the request a
run plans from is normally one the agent drafted for them (procedure §1). The
`request-record` document is that request plus where each of its values came
from: `stated` quotes the rider per field, `assumed` says why anything else was
supplied, `open_questions` carries what they still have to answer.

It **refuses** a request carrying a value nothing accounts for. A limit the
planner supplied and a limit the rider stated are the same field in a
`TripRequest`, and §1's whole instruction is not to plan around a silence, so
the distinction has to be recorded beside it (D-42). It also refuses a field
recorded as both stated and assumed, a decision only the rider can make
(`preferences` and any field of it, `rider`, `mandatory_stops`,
`locked_decisions`, `notes`) recorded as an
assumption, a preferred limit past its own maximum, and a `track` that does not
resolve to a readable file — that last one is caught here rather than at §2,
before the run has spent a query or a retrieval on a path that leads nowhere.

The `preferences` group holds what the rider wants the plan to offer, each
field saying which tool reads it (D-81): `interests` and `stop_preferences`,
the agent's to read; `interest_categories`, an order (D-53);
`declined_places`, OSM refs `save-research-plan` refuses a plan carrying; and
`resupply_every` and `break_every`, each `{every: {km | minutes}, minutes,
prefer}`: with `minutes` a resupply stop of that length, without them the
backups every day lists, and stated, no `supplies_gap` reading (D-88); and the rider's break rhythm, without
`minutes` the effort budget's share (D-81).
A
provenance key may reach one level in, `"preferences.interests"`, so each
keeps its own quote.

The `rider` group holds what the rider says about themselves that a tool
computes with: `avg_speed_kmh`, which replaces the speed model, and
`rest_minutes_per_hour` and `rest_minutes_per_climb_step`, which replace
A-12's hourly and climbing rest figures, the meal beside them (D-54). Every
tool that paces a day reads them from here; none takes them as a flag.

A bare `trip-request` file is accepted as the input too, and is then a request
nothing accounts for — which the response says rather than passing over.

Writes `input/request-record-v<N>.json`, one version per correction, and reports
the rider's own spelling of the track beside the resolved path to pass to later
calls.

A correction is `--amend` with a `request-amendment` file: the request fields
it changes (`limits`, `rider` and `preferences` one level in, a field not named carried
verbatim, null or an empty list clearing one) and the words for each changed
value in `stated`, `derived` or `assumed`. The previous version's provenance
for a changed value is dropped, and a changed value with no words of its own is
refused (`amend_change_unaccounted`), so a quote never outlives the value it
was about. `open_questions` replaces the list where given; `released` is as for
a whole record. The result goes through the same review and lock check (D-72),
and the new version names the one it amends in `derived_from`.

```bash
uv run gpx-to-trip save-request correction.json --amend --run <run>
```

### query-places

List what a discovery pass found, without reading the pass whole (procedure §3,
the candidates near a given point or stretch).

```bash
uv run gpx-to-trip query-places --run runs/20261105T150133Z-single-day \
  --category supplies --from-km 60 --to-km 70
```

A stretch (`--from-km`, `--to-km`) or a point (`--at-km K --within-km R`, the
stretch R either side of K), `--category` (repeatable), `--name` (words a name
contains, folded for case and diacritics) and `--tag KEY` or `KEY=VALUE`
(repeatable) narrow it; `--places` names a pass, default the newest. Each place
has its kept tags and `detour_min`, out and back at the rider's speed
(`detour_speed_kmh`, D-86). At most `MAX_REPORTED_ITEMS` are listed, the
quickest to reach — smallest detour, then nearest the point — in route order;
`matched` counts them all, so a cut drops what is farthest to reach and never
one end of the stretch. Where the list is cut, `breakdown` counts every match
by the `key=value` tags the categories query on, most first (`historic=castle
7`), so the next call narrows with `--tag` rather than guessing names; the
message names the first eight, which is what the event log keeps.
`source_ids` names the discovery source each listed category cites. A name here
is not a match (D-55).

`--stretches` is a view over the run's route bins instead (D-88): the route cut
into stretches that hold a service and stretches that hold none — *km 0–30: 4
food; km 30–64: none* — over `food`, `supplies` and `water` unless
`--category` names others, `--from-km`/`--to-km` bounding it. A run of fewer
than 5 km with none stays inside the stretch around it. The request's
`resupply_every` is given beside them, and a stretch with none longer than it
is reported (`stretch_longer_than_resupply_every`). The counts are discovery's
per kilometre within each category's radius, not what is in reach or open.

### resolve-stops

Resolve the stops the rider named against a discovery pass (procedure §3.1).

```bash
uv run gpx-to-trip resolve-stops readings.json --run runs/20261105T150133Z-single-day
```

The agent writes a `stop-readings` document: one reading per
`mandatory_stops` line, and per `locked_decisions` line it read as a stop, each
quoting the line verbatim beside what the agent read it as — a name, the
kilometre the rider gave, a category, the purpose. The tool matches only that,
by the rule D-55 states: a name equal once folded is a match, a kilometre
settles it, and anything needing judgement comes back `unresolved` with the
options it considered, for the agent or the rider to settle. It never matches a
substring and never breaks a tie.

The request version is `--request`, the discovery pass `--places`, each
defaulting to the run's newest; the response names both. A reading of a line
the record does not hold, or a mandatory line with no reading, refuses the
call and writes nothing, as does a reading whose `minutes_source_ids` cite an
id the run's register does not hold (`minutes_source_not_recorded`, D-90).
Writes `stops/stop-candidates-v<N>.json`, and a run
with no stop lines writes an empty one: the call is required for `complete`.
An outcome `save-stop-candidates` decided in the newest version (`decided`) is
kept for a line read the same way, or for the one line of the new version that
reads the same place fields — name, settlement, category, `at_km`, kind — when
only its words or minutes changed (`stop_decision_carried_across_edit`, info),
listed in `carried`; one that cannot be kept, two lines sharing its fields
included, is the warning `stop_decision_not_carried` (D-55).

### save-stop-candidates

Record the agent's or the rider's choice for candidates `resolve-stops` wrote.

```bash
uv run gpx-to-trip save-stop-candidates revisions.json --run runs/20261105T150133Z-single-day
```

The draft is the version revised (`--candidates`, default the newest), edited
and handed back whole: each outcome as decided — a place by its OSM reference,
refilled from the pass whatever else was typed; a position; or unresolved with
a reason. Any place in that pass may be chosen, offered or not. A changed
reading, a missing candidate, or another request version or pass is refused —
a better reading or a newer request is a new `resolve-stops` call. Each outcome it
changes is marked `decided`, which the draft cannot set, and a later
`resolve-stops` keeps it. The same structural checks run, and the next version is
written with the one it supersedes in `derived_from`.

### settle-stop

Settle one line, without handing back the whole document.

```bash
uv run gpx-to-trip settle-stop <candidate_id> --place node/123 --run <run>
uv run gpx-to-trip settle-stop <candidate_id> --position 41.2 --run <run>
```

The same revision as `save-stop-candidates`, of the same version (`--candidates`,
default the newest), with that one outcome changed: a place of the version's
pass by `TYPE/ID` (`--category` where the pass holds the object under several),
refilled from the pass, or a position. Every other candidate is carried as it
was, and the outcome is `decided`.

### save-worker-result

Check a research worker's output against the `WorkerResult` model and save it
in a run.

```bash
uv run gpx-to-trip save-worker-result worker.json --run runs/20261031T192249Z-multi-day
```

Writes `workers/worker-result-<worker>-<NNN>.json` inside the run. This is the only way a
worker's output enters a run: a worker writing raw JSON into the run directory
would bypass the model boundary.

A result reports `retrievals_spent`, and the response checks it against the
quota the run's research plan gave that worker's topic. An overrun is a
**warning** and the result is still saved: the retrievals are already spent,
and refusing would lose the record of them. A spend left unreported is a
warning too — it is unknown, not zero.

`data.cost` carries what a result cost:

| Figure | Comes from | Missing means |
| --- | --- | --- |
| `retrievals_spent` | the worker's own count | a warning; it is countable by construction |
| `elapsed_since_plan_s` | **the tool**: the gap between the worker's brief (or, with none, the research plan) being written and this result | unknown, where the run holds no research plan |

`elapsed_since_plan_s` needs no flag and is not the worker's to write: it is
left out of the worker contract, and a value in a result is replaced. It is an
upper bound — with workers in flight at once it covers the others.

Against the worker's brief for the newest plan (D-79): the result is stamped
with `brief`, and one naming another brief is refused
(`worker_brief_mismatch`); a claim the brief did not ask of that candidate is
**refused** (`worker_claim_not_asked`); a candidate the brief does not hold is
an addition (`worker_candidate_not_in_brief`, a warning); the floor is checked
against the brief's candidates, and a prefetched summary counts as a
candidate's one; a prefetched record the result cites is carried in, as the
discovery register's is.

`data.spend` is derived per candidate from the records that name it — each
`Source`'s and `failed_research` entry's `candidate_refs`, a retrieval serving
two counting for both — with each zero's `not_researched` reason. A ref naming
no candidate of the topic or the result is refused. The floor, the cap and the
breadth-first order are reported as warnings (`worker_candidate_below_floor`,
`worker_candidate_over_cap`, `worker_not_breadth_first`, D-77), and so are the
claims: one the topic did not ask for, one it asked for that a returned
candidate leaves out, and one `confirmed` below its bar (D-76).

A candidate joins back to discovery on its OSM reference, not on its name.
`osm_type` and `osm_id` are given together or left null, and null is how a
worker says the discovery pass did not have this place — that candidate comes
back with `at_km` null too.

A cited source id resolves in the result's own sources **or** in the run's own
the pass's own `sources-<NNN>.json`, and a record found there is copied into the saved result
verbatim, with `worker_citation_resolved_from_the_run` naming the ids. A brief
hands a candidate's discovered opening time over carrying the discovery query's
id, so the worker does not have to retype a register the run already holds
(D-41); a worker's own record of the same id wins and is left as it is, which
is how it says the mapped value lost to the operator.

A citation that resolves in **neither** is refused and nothing is written — a
dangling citation would reach the plan as evidence resolving to nothing. So is a candidate whose OSM reference this run never discovered, a
candidate carrying a position without a reference it could have come from, and
a result naming discovered places when the places artifact cannot be read. A candidate with no source at all is stored with a warning, since the
result is still a record of what the worker said.

An empty result is `info`, not a failure: finding nothing is a legitimate
outcome, and `places_not_found` makes the same distinction. The warning is
reserved for an empty result that records no `failed_research` and no
`uncertainties` — one a reader cannot tell from research that never ran.

### merge-research

Join every worker result in a run into one candidate list, keyed by the OSM
reference.

```bash
uv run gpx-to-trip merge-research --run runs/20261031T192249Z-multi-day
```

Writes `workers/merged-candidates-v<N>.json`: one candidate per
`(osm_type, osm_id)`, carrying the sources of every finding about it, and each
worker's finding kept attributable to the claims its topic was given in the
research plan. Without `--result` every worker result in the run is merged; the
research plan defaults to the latest in the run.

**A merged candidate's name, categories and position come from
the discovery pass, never from a worker** — the worker's own spelling stays
on its finding as `name_as_returned`. That is what stops a retyped or folded
name from reaching a plan. A candidate no worker could identify keeps the
worker's name, says so in `name_from`, has no position, and is reported as a
warning: it is a finding, not a stop a day can be built on.

Two workers researching one place for different claims is the normal case, and
it merges into one candidate citing both.

Each merged candidate carries `claims`, the merge of its findings' claims,
which never picks between them: findings that disagree make a claim
`contradicted`, reported as `merged_claim_contradicted`, with every finding kept
and the newest plan's first (D-76). `data.claims` counts the candidates at each
status per claim, so a lead is reported as a lead.

The response also carries `data.spend`: one row per worker with its topic, its
quota and what it spent, so "neither worker borrowed from the other" is two
figures rather than a sentence, and its `per_candidate` spend. Where the reported spends reach the run's cap,
`research_cap_reached` says so — reaching it ends research rather than
extending it (D-29), and every lead left unsettled stays a lead.

### save-plan

Check a plan against the `Plan` model and save it as the next version in a run.

```bash
uv run gpx-to-trip save-plan draft.json \
  --judgement runs/.../plans/day-1-judgement.json --run runs/20261031T192249Z-multi-day
```

Writes `plans/plan-v<N>.json` inside the run, where `N` is the next version
there. A submitted `version` is reported as reassigned rather than honoured, so
a revision cannot overwrite the plan it revises (R-06). A misspelled field is
rejected here — `invalid_plan`, exit `1` — instead of becoming a plan carrying
a limit nobody applied.

**Built from the selection.** With no days in the draft, the
days are the run's selected variant's (`select-variant`), from the proposal the
selection names. `--judgement FILE`, repeatable, one per day in riding order,
lays a day judgement over each — the overnight area named for the rider, the
`boundary_reason`, assumptions and uncertainties — never clearing a day the
variant marked provisional; a count other than the variant's days is refused
(`judgement_count_mismatch`), and `--judgement` with no selection to build
from is `judgement_without_selection`. The row names the selection and the
judgements, and the response the `variant_id` (D-59). Where `adjust-variant`
has adjusted the current selection, the newest adjustment's variant is used and
named instead (D-60). A plan whose stops on a day's `spare_time_taken.lines`
hold fewer minutes than the rider agreed is refused, `spare_time_not_placed`,
unless the entry carries the rider's release in their words (D-68, D-72); a
settle of an earlier selection the plan does not carry is `settle_not_carried`
(D-89).

Saving checks the plan's structure, not its truth. A plan that saves cleanly
has had nothing verified; run `validate-plan` for the checks.

It answers a request version: `--request` and `--candidates` name the request
record and the `stop-candidates` version, each defaulting to the run's newest.
A run with no request record is refused (`request_missing`; `save-request`
takes a rider's own file too), as are a draft whose `request` differs from the
record (`plan_request_mismatch`) and candidates resolved against another request
version (`plan_inputs_disagree`). A draft with no `request` takes the record's,
and every source id a day cites, or a worker marked `conflicting`, that the
draft's `sources` lack is copied from the run's discovery registers and saved
worker results, listed in `sources_filled`; an id the run does not hold stays missing, for
`source_ids_resolve` to fail. A stop answering a rider-named line carries its
`candidate_id`; a line no stop answers goes in `unresolved_stops` (D-56).

The version's manifest row names the request record and the candidates it
answers, then the day documents it was built from, and each of those names the
schedule behind it. That chain is the mapping `save-report`
reads: a figure in the report traces to the artifact it came from without the
reader knowing the run's history.

### save-report

Write the next version of the run's report.

```bash
uv run gpx-to-trip save-report --run runs/20261031T192249Z-multi-day
```

Writes `report-v<N>.md` inside the run and **leaves the prose to you**: the
tool owns the required notice, the section headings, and a header naming the
plan version and the documents that version was built from; each section
carries a `TO WRITE` marker to replace by editing the file in place. The header
also counts the plan's stops — places, areas, positions — and where every stop
the planner placed is an area or a position, says the plan is an area-level
recommendation to refine with the rider; a plan holding any area gets a
*To refine with the rider* section (procedure § Completion). A body
passed on the command line would be the stdout redirect this replaced, in
another form. A run with no saved plan still gets a report, with
`report_names_no_plan` saying its header names no plan version — and therefore
no document a figure in it could be traced to. A plan version with no recorded
verdict from `validate-plan --run`, or one that did not pass, gets
`report_plan_unvalidated`, a warning: its checks are not behind the report
(D-66).

### validate-plan

Check a saved plan against its own recorded data and constraints.

```bash
uv run gpx-to-trip validate-plan path/to/plan.json
```

Checks that every riding day has an explicit start time, that hard limits are
respected, that distances match their day boundaries, that the days chain into
one journey without gaps or overlaps, that overnight entries stay area-based,
that source references resolve, and that a day marked `provisional` says in its
`uncertainties` what has to be settled (D-15). The full list, and what each
check reads, is docs/development.md § validate.

Four checks read more than the plan's own fields, and one reads the request's
preferred distance:

- **`claims_verified_or_leads`** — a researched stop is verified for the day it
  is planned for when it cites a source of tier `official`, with
  `retrieved_at` set and an `applies_to` covering that date (D-29). Anything
  else is reported as a lead; an `applies_to` with no date in it is untestable
  rather than either, and an overnight *area* is out of scope.
- **`worker_findings_reach_the_plan`** — a conflicting source in a result whose
  id is not in the plan's register, or unsuccessful searches against a plan
  carrying no uncertainty, open question or verification task, is reported as a
  dropped fact (`warn`, D-28). The results come from `--run` or from
  `--worker-result FILE`, repeatable; with none passed the check reports itself
  **unverifiable** rather than passing.
- **`request_reaches_the_plan`** — every line §3.1 resolved is a stop carrying
  its `candidate_id` or in `unresolved_stops`; a line in neither, a mandatory
  stop never resolved, or an id the candidates do not hold fails (D-56).
- **`off_preferred_days_give_a_reason`** — every day, the last included, more
  than 1 km from the preferred distance with no `boundary_reason` warns, named
  with its difference (R-07, D-59).
- **`plan_inputs_are_current`** — a document the plan was built from that the
  run has since revised, most often a newer request version, warns with the
  newest of its series; the fix is to re-run from it (D-56).

Both read the request record and candidates the plan's own row names, so they
need `--run` and a plan the run saved; otherwise they report themselves
unverifiable.

```bash
uv run gpx-to-trip validate-plan <run>/plans/plan-v1.json --run <run>
```

Each entry of `data.checks` is `{check, outcome, message, detail}`: the
check's name, its `pass`, `warn` or `fail`, and what it found. The ones that
did not pass are also `issues`.

With `--run` and a plan the run saved, the verdict is also written as
`validation/validation-<NNN>.json`, bound to that plan version, and
`data.recorded_as` names it; that is what `save-report` reads. A verdict with
nothing to bind to is `validation_not_recorded`, a warning (D-66).

A stop flagged `derived` is exempt from the source checks: a break a rule
placed has no source because none exists (D-14).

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
`workers/`, and a `manifest.json` recording which code planned the run
(`tool_version`, and `source_commit`/`source_dirty` when run from a git
checkout, `null` for both when not). The slug is the track filename unless
`--slug` overrides it. Inputs are copied rather than referenced, so a run stays
reproducible after the originals change (D-06). `runs/` is git-ignored; the
whole layout is docs/development.md § runs.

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

**`complete` is refused while a required call is missing** from the event log —
`inspect-route`, `find-places-along-route`, `resolve-stops`, `propose-stages`,
`select-variant`, `save-plan`, `validate-plan`, `save-report` and `export-days`,
each with a successful call — and `required_calls_missing` names the ones that
are. A call the run does not record did not happen as far as a reader of the
run is concerned, and this is the one place that is checkable. Research and
`adjust-variant` are not required: a day may turn on nothing that needs them.
`abandoned` is always available and is the honest word for a run that stopped
short.

Once a run is closed, **every write into it is refused** — `run_closed` — so a
closed run's artifacts are what the report was built from and cannot change
afterwards. A new answer belongs in a new run.

### Inputs taken from outside the run

Every command that reads a run document reports one that came from elsewhere:

- `input_outside_the_run`, an **error** that writes nothing, for a document
  only a tool writes — a schedule, a bins table, a places pass, a plan, a day.
  Such a document is addressable in the run it was written into, so one from
  elsewhere would leave this run recording figures read from a document it
  cannot show.
- `input_not_in_the_run`, a **warning**, for everything else — a draft or a
  judgement you wrote by hand. Whether such a path is durable is
  yours to judge; the run records that it is not its own.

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
uv run python scripts/bench_endpoints.py --dry-run   # build the queries, send nothing
uv run python scripts/bench_endpoints.py             # 6 requests, 2 s apart
```

Compares Overpass instances on what each says about itself (data timestamp,
rate-limit slots), on latency for the same real query, and on parity — the set
of `(osm_type, osm_id)` each returns. It prints the tables to paste into the
note that holds the rotation decision in
[docs/plan/engineering.md](docs/plan/engineering.md); `--json` keeps the raw
figures. It asserts nothing: a difference is a measurement.

`--radius CATEGORY=METRES`, repeatable, queries a category at another radius,
each value as its own query, sent as given with vertices at 0.75 of it: the
bench does not apply the package's 1200 m query floor (D-52).
Name the category's own radius too to keep a baseline:

```bash
uv run python scripts/bench_endpoints.py --endpoint https://ovp.dresel.systems/api/interpreter \
    --category water --radius water=400 --radius water=1000 --repeats 3
```

Each first chunk is filled to the same statement budget, so a wider radius
reaches further along the route; the label states the span, and the figure to
compare is seconds per route kilometre.

`--filter-form regex --filter-form exact` queries the same chunk twice: with
one exact-match statement per value, as the package sends (D-51, the
default), and with the value-list regex it sent before. Only the filter
differs.

## What is not here yet

- Deep research of attractions, overnight areas, and resupply.
  `find-places-along-route` finds the candidates; nothing researches them yet.
- Request loading, placing a researched point on the route, saving worker
  results, and report rendering. The `TripRequest` and `WorkerResult` models
  exist, and `schema` publishes their contract, but no subcommand loads or
  saves them yet. Plan versions do have a home: `save-plan`.
- The coordinator, research workers, and generated trip reports.

See [PLAN.md](PLAN.md) for the active milestone.
