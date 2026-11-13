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
uv run gpx-to-trip evaluate-day --gpx example/single-day.gpx --start-time 09:00 \
  --field riding_time_h --field finish_time
```

```json
{
  "status": "ok",
  "command": "evaluate-day",
  "message": "Day 1: 64.7 km starting 09:00, finishing about 15:35 on a 6.6 h budget.",
  "data": { "riding_time_h": 4.878389395117553, "finish_time": "15:35" },
  "issues": []
}
```

- A path is **relative to `data`** and dotted, with list indexes as steps:
  `stops.0.at_km`, `assumptions.stop_budget.counted_time_h`. The key in the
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
  --run runs/20261031T192249Z-multi-day --categories water,overnight
```

`--run` is required here, unlike the other tools: every query is a source
record the plan needs, and the run is where evidence is kept. The run gains

```text
places/query-water-1-001.overpassql  the exact query sent
places/raw-water-1-001.json          what came back, unmodified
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
`toilets` and `natural`; omit `--categories` for all of them. Each has its own
search radius, since four kilometres is a reasonable detour to a town and four
hundred metres is the limit for a water tap. Override one with
`--radius overnight=6000`.

`natural` is lakes, reservoirs, summits and beaches, at the attraction radius:
the feature a rider names as the stop itself. Most are mapped as ways or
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

### evaluate-day

Build the time budget for one riding day and check it against limits.

Give it the track and the span, and it measures the distance and ascent itself:

```bash
uv run gpx-to-trip evaluate-day \
  --day 1 --start-time 11:00 \
  --gpx example/multi-day.gpx --from-km 0 --to-km 60 \
  --stop-minutes 90 \
  --preferred-distance-km 70 --max-distance-km 90 --max-duration-h 8 \
  --run runs/<run>
```

`--run` is required, because the call **writes its schedule**:
`plans/schedule-day-<n>-<NNN>.json`, returned as `data.artifact` with its
number as `data.evaluation`. Pass that path to `match-stops` and
`assemble-day` rather than redirecting the response to a file of your own:
the run records only what a tool wrote. Re-evaluating the same day, with a researched stop's
time, writes `-002` beside it rather than over it.

`--from-km` and `--to-km` default to the start and the end of the track. The
response records the span it measured under `data.span`, including the file,
the requested boundaries, and the elevation coverage behind the ascent.

Prefer this over copying figures out of an `inspect-route` response: a mistyped
distance or ascent would produce a confident but wrong schedule, and nothing
would catch it. For a day that does not come from a track, supply the figures
instead:

```bash
uv run gpx-to-trip evaluate-day --start-time 11:00 --distance-km 60 --ascent-m 300 \
  --run runs/<run>
```

The two forms cannot be combined, since that would give the same number two
sources of truth.

The day budget is riding time plus stops plus buffer; that is `riding_day_h`,
the day the rider rides, and the finish time belongs to it. Riding time is
estimated, never measured: the example tracks carry no point timestamps, so
every result includes the speed model's parameters.

The day's pacing is recorded whole in `assumptions.pacing`: the speed model,
the rest rule, the buffer, and `sources`, which says for each figure whether
the rider stated it in the run's request, a flag set it, or it is the project's
default. There are two speed models, and `assumptions.pacing.speed.model` says
which one ran. By default distance and ascent are read against the project's
own uncalibrated figures (A-05). Where the run's request states
`rider.avg_speed_kmh` — a speed the *rider* gave — that average **replaces**
the model: the riding time is the distance at that average, the climbing
carries no penalty on top of it, and the response reports `avg_speed_kmh`
instead of the two parameters (A-05a). `--avg-speed-kmh` overrides it; where
it replaces a figure the rider stated, the call warns with
`pacing_flag_overrides_request`. `data.request_record` names the request
version read, and the schedule's manifest row lists it in `derived_from`.

Expect the stops to move with it. A stop's position is a riding-time mark, so a
day at 20 km/h puts its first break somewhere a day at 16 km/h does not — the
figures are consistent, the day is simply a different day. `validate-plan`
rechecks each day at the pacing it recorded; what it will not do is recheck a
stated-average day at the project's parameters.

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

A stop's duration is rounded to the minute and its position to the metre, and
its note says what the duration is — a share of the budget divided between the
breaks, or the meal ceiling (D-34). The day's `stop_time_h` is then what its
stops take; `stop_budget.derived_total_minutes` and `rounding_min` carry the
rule's own figure and the difference. Distances, ascents and riding times are
measurements and are not rounded.

A stop the rule does not derive — a researched visit, a stop the rider asked
for — is added beside that budget rather than replacing it (D-38). Pass
`--stop-addition <file>`, repeatable, where the file is a stop document: the
same one `assemble-day --stops` takes, so the minutes are stated once instead
of being retyped into a total. Each stop's `notes` is read as what placed it,
and a stop without one is refused. The response then carries
`stop_budget_minutes`, `stop_addition_minutes` and the `stop_time_h` they sum
to, with the additions under `data.stop_additions` and
`data.assumptions.stop_additions`, while `assumptions.stop_budget` keeps the
rule's own derivation. `--stop-minutes` still overrides the derivation;
additions add to whichever budget applies, and the response says which.

A stop with no riding on one side of it is not a break in the day (D-39). It
is done off the bike at one end of the day rather than during it, so its
minutes leave the stop budget for `off_ride_time_h`: outside `riding_day_h`,
which is what `--max-duration-h` bounds, and inside `total_time_h`, because the
rider still spends the time. Where it is checked is never silent — the response
carries `day_limit_excludes_off_ride_time`, or
`off_ride_time_passes_the_day_limit` where the riding day fits the limit and
the whole day does not. Three clock times come back with it: `riding_start_time`
(a before-ride activity pushes the ride and every arrival after it back),
`finish_time` for the end of the riding day, and `day_end_time` for when the
rider is done. The boundary is whether any riding follows, read from the day's
own span with 100 m of tolerance for D-07's snapping — not a distance — and a
stop that cannot be placed stays in the stop budget and says so.

A derived stop is a *position*, not a place. Nothing has been looked up there
and nothing is known to exist; `find-places-along-route` is what finds places,
and `match-stops` is what resolves these positions against what it found.

Each stop also carries a `criterion` — the riding-time mark that placed it,
the stretch since the previous stop, and the climbing over that stretch with
its steepest kilometre (D-33) — and its note opens with the same thing in
prose. The terrain is stated and never used: the rule reads riding time alone,
and the figure is there so a reader can tell a decision from a coincidence. A
day given as bare figures has one leg, so it reports its terrain as unresolved
rather than attributing the whole day's climbing to the first stop.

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

### match-stops

Place every stop of one day, against the position, the reach cost and the
candidate weight.

```bash
uv run gpx-to-trip evaluate-day --start-time 08:00 --gpx example/single-day.gpx \
  --run runs/20261103T120000Z-single-day > day1.json
uv run gpx-to-trip match-stops day1.json --run runs/20261103T120000Z-single-day
```

Every stop in the response is resolved in one call. Per-position calls would be
one set of arithmetic per stop and one chance each to mistranscribe it, and the
rules that say one place answers one stop cannot be applied a stop at a time.

Each stop comes back with an `arrival` — about when the rider reaches it, as
`HH:MM`. It is the riding time to that position plus the stops taken before it,
so it is **buffer-free**: the day's `buffer_h` is what absorbs the difference,
and `finish_time` and `day_end_time` are the figures that include it. Read this
rather than re-running `evaluate-day` on a sub-span; a stop nothing could place
carries no arrival, because an arrival nothing derived is unknown. It is
carried into the plan by `assemble-day`.

A stop keeps the position the rule gave it and takes a place only if one is
within its reach budget — `--reach-budget-m` (default 1000), against a cost of
`2 x offset_m + 0.2 x metres along the route`, so admissibility and the
ranking are one figure (D-31). Inside the budget the order is that cost
divided by what the candidate is worth, so a roofed place wins over one a
little cheaper to reach and the stop's note says which components decided it
(D-32).

One of those components is not a tag: a candidate the run's research settled
something about, citing a source, is worth +0.5. `--research` names the
merged-candidates file to read it from, and defaults to the run's own newest,
so `match-stops` after `merge-research` weighs research without being told to.
It orders candidates inside the budget and buys no reach — a researched café
three kilometres off-route is still three kilometres off-route — and
`data.matching.research` says which references were counted, which findings
cited no source and which matches the component weighed, so a run where it was
never exercised says so. It is never moved further to find one: moving a stop until it reaches a place would distort a schedule
the riding time decided, and naming a place nothing established would be worse.
So the outcome is an *attempt*, and a stop that stays a position is a correct
answer rather than a failure.

Which categories may answer which kind of stop is planning guidance, not
arithmetic, so it is a parameter: `--target rest=rest,food,supplies,attraction`
and `--target meal=food,supplies` are the defaults. `natural` is deliberately
not a target: a rider-named feature is a *decided* stop, positioned from the
OSM reference its `source_ids` carry, and a derived break placed on a lake's
centre by the rule is not the same decision. Water is deliberately not a
target — a tap found within 400 m and presented as a break is worse than the
day-level service gap `find-places-along-route` already measures.

Within reach, a named place wins over an unnamed one, and then the smallest
reach cost: `2 × offset_m + |delta_m|`. The detour counts twice because it is
ridden out and back, while the distance along the route was being ridden
anyway. It stays in metres rather than minutes so that re-running the speed
model cannot change which places matched.

A match rewrites the stop whole: `derived` becomes false, `source_ids` gain the
category's discovery sources, `at_km` becomes the place's, `after_h` is
recomputed from it, and `duration_min` is **unchanged** — matching establishes
what a stop is, never how long it lasts.

Every stop it places also carries a `placement`: the position it was placed
from, the reach cost, the budget, whether the cost is inside it, the weighted
cost the choice was made on, the weight with its components and how many
candidates were in reach. The figures the choice was made on travel with the
stop, so nothing downstream recomputes them (D-40).

**And the hours the run already holds are read at the arrival.** With `--date
<YYYY-MM-DD>` each candidate's own mapped `opening_hours` is read against the
hour the rider reaches that position — derived from the day's riding start, the
riding hours the stop falls after, and the stops before it. A mapped closure at
that hour is one more weight component, the only one that subtracts, so an open
place orders ahead of a shut one inside the same budget and neither buys nor
loses reach.

An absent value, a value using syntax the reader does not implement, a stop
with no derived arrival and a weekday rule with no date are all **unknown**:
admissible, weighed as nothing, and never read as a closure. Only a value that
does say the place is shut then carries the component, with
`stop_place_mapped_shut_on_arrival` (warning) — a crowd-sourced lead to settle,
not an established closure. Every placed stop records the value, the moment,
the verdict and the reason under `placement.hours`, and `validate-plan` reports
`stop_hours_allow_the_arrival` off that record.

**A stop a decision placed goes through the same call.** `--stop <file>`,
repeatable, takes a document carrying a `stops` list — the shape `assemble-day
--stops` takes — for a researched visit or anything the rider asked for. It
keeps the place the decision named and nothing is ranked against it: the cost
and the weight are *reported*, because a worker can establish what no tag says.
A cost over the budget is `decided_stop_beyond_reach_budget`, a warning, and
the stop stands. The place is joined on the stop document's own `osm_type` and `osm_id`, the
pair a candidate carries (D-37); an OSM reference in `source_ids` is still
read behind them, but it is not where a decision should state one — a place
reference is not a source record, and a plan citing one fails
`source_ids_resolve`. Without the pair the cost and the weight are **unknown**
rather than zero, which `decided_stop_place_not_discovered` says and the
placement's `unknown` explains.

A stop with nothing in reach keeps `derived: true` and gains a `search` block
instead, naming the categories that were searched and at what radius, the ones
the run never searched, and the nearest candidate of each with its distance
along the route. That is what a rider can act on; "nothing has been looked up
here" only warns them off.

The rewritten day is written to `plans/stops-day-<n>-<NNN>.json` in the run, and
`data.matching` records the tolerance, the offset bound, the targets, the
counts, and the stops a decision placed with the document each came from —
counted apart from the matches, since nothing was ranked to produce them.

`<NNN>` is the match. `--reach-budget-m`, `--target`, `--date` and `--research`
are in the document's `parameters` and in its manifest row rather than in its
name — four parameters is the case that policy was decided on — so a rematch at
a different budget writes `-002` and the first match's evidence stays readable.
The response's `match` is that number, and `matching.places_read` names the
discovery pass it matched against.

### propose-stages

Propose stage variants for the whole route (procedure §4).

```bash
uv run gpx-to-trip propose-stages --run runs/20261105T150133Z-single-day
```

Reads the request record, the route-bins table and the pass it was built from,
and the stop candidates `resolve-stops` wrote, each defaulting to the run's
newest (`--request`, `--bins`, `--places`, `--candidates`). Limits and pace come
from the request; there are no limit flags. Writes `stages/stages-v<N>.json`:
every variant, each day a `DayPlan` with its load, violations, figures and
placed stops, and what they were computed from (D-57). Each break takes a place
in reach or keeps its search; the rider's resolved stops are decided stops, and
an unresolved one makes every day provisional. One more variant, `area_based`,
copies the first's split and offers each break as a stretch with its options
instead of a place. Each day's `day_characteristics.windows` lists the density
windows it passes, with their `peak_ratio` (D-58). The response summarises each
variant — its boundaries, whether it meets the hard limits, its longest day
and detour.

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
day, a rule-placed break by its number in that day's `schedule.stops`, a place
by `osm_type` and `osm_id`, and a reason:

- `decline` — the place leaves that day's candidates and the break is placed
  again without it;
- `settle` — the break takes the place, a researched visit included, at its own
  minutes. A stated `minutes` over the break's is reported
  (`visit_exceeds_break`) with the extra minutes for the rider: added time is a
  request line, never an adjustment.

Neither changes a day's time or a boundary. A draft naming a day, a break or a
place the variant and the pass do not hold applies nothing (exit `1`). The run's
newest research merge weighs the candidates (D-60).

### propose-areas

Find the stretches of a route dense enough to spend an allowance *in*, rather
than to visit one place in.

```bash
uv run gpx-to-trip propose-areas --run runs/20261103T120000Z-single-day
```

Reads the `route-bins-<NNN>.json` the discovery pass wrote — the run's newest, or `--bins`; nothing is
queried. A candidate stretch is a run of kilometres at or above
`--core-factor` (default 2.0) times **the route's own mean count per occupied
kilometre**, extended outward while kilometres stay at or above that mean. Two
levels of one figure rather than two constants: the core is where a rider would
say the town is, and the shoulder is the approach to it, which a threshold on
single bins clips off.

Relative to the route rather than an absolute count because a count per
kilometre is a number nothing can justify — a route's own candidates are the
only scale it has. Measured over one 65 km route, factors of 2, 3 and 4 select
exactly the same two town centres, so the factor is not load-bearing over that
range.

A stretch is accepted only when it holds enough candidates to fill
`--allowance-min` (default 60) at `--look-min` (default 10) each — six for an
hour. That bound is what stops a route with no cluster from promoting its own
noise: where the mean occupied kilometre holds 1.5, a kilometre holding 3
clears twice the mean and fails the occupancy. **The allowance is an input, not
a derivation**: how long a rider wants to wander is theirs to say, and the
density answers only whether the stretch can absorb it.

Each area comes back as a `StopSpan` — the span, the count, `per_km`, and
`per_km2` over the corridor that was searched, which is the span by twice the
category's radius and is what makes two categories comparable — with the
discovery sources that produced the count. `per_km` is `null` where the span
has no length, because that figure is then unknown rather than zero.
`peak_ratio` is the densest kilometre over the background: the highest
`--core-factor` the window survives, since the factor decides only which
windows are accepted, never their extent. Beside
them, `unknown_km` names the kilometres on the span's edge whose category was
never counted: a bin omits a failed query, so such a kilometre cannot seed a
core and cannot extend a window, and a window bounded by one holds a count
over a stretch that may run further. Where it is empty, both boundaries were
counted and the route itself thinned out. `notes` says the same in prose. Beside the count is a `weight`: the
sum of the candidates' own tag weights, read from `--places` (default the
run's own), so a busy stretch and a good one are not the same figure (D-32).
Acceptance is still on the raw count; the weight scores a window and never
admits one. Without a places file the score stays the count and the response
says so. `--category` defaults to
`attraction`, because this is the overnight rule applied to sightseeing: sixty
shops in a kilometre is not a reason to spend an hour.

An area is attached to a day as a stop, or as an `alternatives` entry beside a
named visit inside it. An alternative's time is **not** in the day's stop
budget, which is what keeps offering the choice from inflating a day already
near its limit.

Finding nothing is an answer, not a gap: a route through open country has no
centre to wander.

The artifact at `plans/areas-<category>-<NNN>.json` carries the **whole
derivation**,
not only what was selected: `rule` holds `background_per_km` and the
`core_per_km` it implies; `scored_bins` holds every bin with its count,
`per_km`, `per_km2`, `ratio_to_background`, its role (`core`, `shoulder`,
`below`, `unknown`) and the window it belongs to; `rejected` holds the
stretches that cleared the core and then failed the occupancy bound. The
selection is a filter over `scored_bins`, and a reader given only the filter's
output cannot check the filter without redoing its arithmetic.

`<NNN>` is the call. `--core-factor`, `--allowance-min` and `--look-min` are in
the document's `parameters` and in its manifest row rather than in its name, so
a second call at a different core factor is proposal `-002` beside the first
rather than a replacement of it; the response's `proposal` is that number and
`bins_read` and `places_read` name the documents it rests on.

One inconsistency to know about: `background_per_km` and `core_per_km` are a
mean and a multiple of the **raw count per bin**, while the reported figures
are per kilometre. Where a route's final bin is shorter than the rest, its
count enters both comparisons as though it covered a full kilometre.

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

Writes `workers/research-plan-<n>.json` inside the run: the day, the span, the
cap with its reason, and one topic per purpose carrying the worker that owns
it, its depth, its retrieval quota, the claims it is to settle and its
candidate list. The planner distributes, the worker researches; this call
retrieves nothing.

Each candidate is given as an OSM reference — `{"osm_type": "node", "osm_id":
11}` — and its name, categories and position are read from the run's
the run's newest discovery pass. A name or position the caller states is replaced by the
discovered one, so a candidate list is never retyped beside discovery. A
reference the run never discovered is **refused**.

Two further refusals: quotas summing past the cap (A-17 only holds if it is
pre-allocated — two workers in flight cannot read a shared counter), and the
same `(osm_type, osm_id, claim)` in two topics. Two topics may research one
place for *different* claims, which is the normal case for a node that is both
`food` and `attraction`; both buying the same claim spends two quotas on one
answer. A candidate outside the stated span is a warning: the position came
from discovery, so the span is the figure in doubt.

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
(`interests`, `interest_categories`, `rider`, `mandatory_stops`,
`locked_decisions`, `notes`) recorded as an
assumption, a preferred limit past its own maximum, and a `track` that does not
resolve to a readable file — that last one is caught here rather than at §2,
before the run has spent a query or a retrieval on a path that leads nowhere.

A bare `trip-request` file is accepted as the input too, and is then a request
nothing accounts for — which the response says rather than passing over.

Writes `input/request-record-v<N>.json`, one version per correction, and reports
the rider's own spelling of the track beside the resolved path to pass to later
calls.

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
call and writes nothing. Writes `stops/stop-candidates-v<N>.json`, and a run
with no stop lines writes an empty one: the call is required for `complete`.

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
a better reading or a newer request is a new `resolve-stops` call. The same structural checks run, and the next version is
written with the one it supersedes in `derived_from`.

### save-worker-result

Check a research worker's output against the `WorkerResult` model and save it
in a run.

```bash
uv run gpx-to-trip save-worker-result worker.json --run runs/20261031T192249Z-multi-day
```

Writes `workers/<worker>-<n>.json` inside the run. This is the only way a
worker's output enters a run: a worker writing raw JSON into the run directory
would bypass the model boundary.

A result reports `retrievals_spent`, and the response checks it against the
quota the run's research plan gave that worker's topic. An overrun is a
**warning** and the result is still saved: the retrievals are already spent,
and refusing would lose the record of them. A spend left unreported is a
warning too — it is unknown, not zero.

`data.cost` carries the three axes of what a result cost, and each is known by
a different party:

| Axis | Comes from | Missing means |
| --- | --- | --- |
| `retrievals_spent` | the worker's own count | a warning; it is countable by construction |
| `runtime_s` | **the caller**: `--started-at $(date +%s)` read before dispatching, and the tool subtracts it from the clock at save time | a warning — a worker has no clock among its tools, so nobody else could have timed it |
| `elapsed_since_plan_s` | **the run itself**: the gap between the research plan being saved and this result | nothing, where the run holds no research plan |
| `tokens` | the harness's transcript | nothing; no model can see its own usage, so the field is where the figure will land |

`--started-at` takes the clock as it read before the worker was dispatched, in
Unix seconds, and the elapsed time is computed here rather than by the caller:
a duration a model worked out by hand is one nothing checked. `--runtime-s`
takes a duration already in hand instead; giving both is a usage error, since
two sources for one figure is what these flags exist to avoid. Either one,
where the result already states a runtime, saves the measured figure and
reports both (`worker_runtime_restated`) — the caller holds the clock, and
neither figure is dropped silently.

`elapsed_since_plan_s` needs no flag: both timestamps are already in the run,
so the response carries it wherever a research plan exists. It is an **upper
bound and not a runtime** — it also covers the coordinator composing the
briefs, and with workers in flight at once it covers the others — so it keeps
its own field and never fills `runtime_s`. With it in hand, a missing
measurement is reported as `info` rather than a warning: the run can say
roughly what its research took, and what is left is the precision.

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

### assemble-day

Build one day of a plan from the documents the run already holds.

```bash
uv run gpx-to-trip assemble-day runs/.../plans/day-1-schedule.json \
  --stops runs/.../plans/stops-day-1-001.json \
  --judgement day-1-judgement.json \
  --run runs/20261103T120000Z-single-day
```

Writes `plans/day-<n>-v<N>.json` inside the run and never over an earlier
version. Nothing is calculated: every figure is read from the schedule
response and the stop documents as they were written. `--stops` repeats, so an
area or a visit decided on after matching arrives as its own file rather than
being edited into the artifact `match-stops` wrote.

`--judgement` carries what no tool can calculate — the date, the assumptions,
the uncertainties, the overnight area, whether the day is provisional. See
`schema --model day-judgement`; an unknown field is rejected rather than
dropped.

It warns when an input's path is not inside the run — the day is still built,
and the run would otherwise record a location a later reader cannot open. A
day's own documents belong in `plans/`.

It fails, exit `3`, when the stops do not add up to the schedule's own stop
time: that is two evaluations stitched together, and it is the one fault no
later check would catch, since a hand-assembled day agrees with itself
once it is written. Re-run `evaluate-day` for the stops the day actually holds
and assemble from that response.

### merge-research

Join every worker result in a run into one candidate list, keyed by the OSM
reference.

```bash
uv run gpx-to-trip merge-research --run runs/20261031T192249Z-multi-day
```

Writes `workers/merged-candidates-<n>.json`: one candidate per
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

The response also carries `data.spend`: one row per worker with its topic, its
quota and what it spent, so "neither worker borrowed from the other" is two
figures rather than a sentence. Where the reported spends reach the run's cap,
`research_cap_reached` says so — reaching it ends research rather than
extending it (D-29), and every lead left unsettled stays a lead.

### save-plan

Check a plan against the `Plan` model and save it as the next version in a run.

```bash
uv run gpx-to-trip save-plan draft.json --day runs/.../plans/day-1-v1.json \
  --run runs/20261031T192249Z-multi-day
```

Writes `plans/plan-v<N>.json` inside the run, where `N` is the next version
there. `--day` repeats, in riding order, and takes the days from what
`assemble-day` wrote so a figure reaches the plan without passing through
anyone's hands; a draft that lists `days` of its own as well is refused, two
sources for one field being how they come to disagree. A submitted `version` is reported as reassigned rather than honoured, so
a revision cannot overwrite the plan it revises (R-06). A misspelled field is
rejected here — `invalid_plan`, exit `1` — instead of becoming a plan carrying
a limit nobody applied.

**Built from the selection.** With no `--day` and no days in the draft, the
days are the run's selected variant's (`select-variant`), from the proposal the
selection names. `--judgement FILE`, repeatable, one per day in riding order,
lays a day judgement over each — the overnight area named for the rider, the
`boundary_reason`, assumptions and uncertainties — never clearing a day the
variant marked provisional; a count other than the variant's days is refused
(`judgement_count_mismatch`), and `--judgement` with no selection to build
from is `judgement_without_selection`. The row names the selection and the
judgements, and the response the `variant_id` (D-59). Where `adjust-variant`
has adjusted the current selection, the newest adjustment's variant is used and
named instead (D-60).

Saving checks the plan's structure, not its truth. A plan that saves cleanly
has had nothing verified; run `validate-plan` for the checks.

It answers a request version: `--request` and `--candidates` name the request
record and the `stop-candidates` version, each defaulting to the run's newest.
A run with no request record is refused (`request_missing`; `save-request`
takes a rider's own file too), as are a draft whose `request` differs from the
record (`plan_request_mismatch`) and candidates resolved against another request
version (`plan_inputs_disagree`). A stop answering a rider-named line carries its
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
carries a `TO WRITE` marker to replace by editing the file in place. A body
passed on the command line would be the stdout redirect this replaced, in
another form. A run with no saved plan still gets a report, with
`report_names_no_plan` saying its header names no plan version — and therefore
no document a figure in it could be traced to.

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
`inspect-route`, `find-places-along-route`, `resolve-stops`, `evaluate-day`,
`match-stops`, `assemble-day`, `save-plan`, `validate-plan`, `save-report` and
`export-days`, each with a successful call — and `required_calls_missing` names the ones that
are. A call the run does not record did not happen as far as a reader of the
run is concerned, and this is the one place that is checkable. Research and
`propose-areas` are not required: a day may turn on nothing that needs them.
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
- `input_not_in_the_run`, a **warning**, for everything else — a judgement or a
  visit you wrote by hand, and anything passed through an option that takes
  both kinds, as `assemble-day --stops` does. Whether such a path is durable is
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
