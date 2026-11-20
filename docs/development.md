# Developer guide

How the code is organised and how to work on it.

For installation and command usage, see [QuickStart.md](../QuickStart.md). For
why things are built this way, see the Key decisions in
[specification/](specification/index.md). This document covers the code itself,
and which document a behavioural rule belongs in.

## What exists today

The deterministic package in `src/gpx_to_trip/`, which calculates, checks,
exports and records a run without an LLM, and the planning workflow that drives
it from Claude Code: the `/plan-trip` skill and the research workers in
`.claude/`, the shared procedure in `docs/trip-planning/`. PLAN.md holds what is
built and the active slice; docs/specification/index.md §4.3–§4.6 the runtime boundaries.

## Repository layout

```text
.claude/rules/       Rules loaded by CLAUDE.md for agents developing the repo
.claude/skills/      The planning workflow's entry point, loaded at runtime
.claude/agents/      Worker definitions, one topic each
src/gpx_to_trip/     The package: all calculation, validation, and export logic
tests/               Pytest suite, offline, against example/; folders by kind (§ Testing)
tests/fixtures/      Recorded third-party responses, so the suite needs no network
example/             Public-safe GPX tracks and example requests
docs/                Specification, developer guide, doc layers
docs/trip-planning/  Read by the agent executing trip planning, not by this one
runs/                Generated run artifacts (git-ignored)
```

`docs/trip-planning/` is split out by reader rather than by topic: those files
are what the planning workflow loads at runtime, and the rest of `docs/` is for
developing the repository. `research-worker.md` there is the contract every
research worker reads; a worker definition in `.claude/agents/` holds only its
own topic, its depth and what triggers research at all. `docs/specification/` stays outside it because
both read it — the behavioral requirements bind the planning agent, the key
decisions bind this one.

## The documentation layers

Four documents describe behaviour — vision, specification, procedure, skill —
and which one a rule belongs in is [documentation.md](documentation.md),
together with the placement tests and the citation direction. This document is
the maintainer's half of the sixth test there: module boundaries, import
direction, and why the code is shaped as it is. What a caller needs in order to
invoke a subcommand is [QuickStart.md](../QuickStart.md).

A `D-` entry in the specification holds the decision, its reason and the
alternatives rejected; `tests/repo/test_doc_budget.py` warns past about 60 lines.
Detail is kept over brevity (owner, 2026-11-14): an entry over the budget is
read and kept where its measurements are what the decision rests on, and only
text another layer already states is cut. `git log -p docs/specification/`
finds an entry's earlier text.

## The package

Each module depends only on those above it. Nothing imports `cli`. The rules
the table follows — no cycle, the core never imports the CLI, a `cli_<group>`
imports no other group, only `overpass` and `prefetch` touch the network, `geo`
stands alone, and nothing calls a model — are asserted by `tests/repo/test_architecture.py`.
Today's import graph, line counts, models and checks are not kept here: `uv run
python scripts/state_summary.py` writes them as an untracked snapshot of the
current commit.

| Module | Responsibility |
|---|---|
| `geo` | Distance, cumulative distance, elevation statistics and profile, projection, the track point at a kilometre |
| `text` | Text as the package compares it: `fold`, a name with case, diacritics and spacing folded away (D-55) |
| `clock` | Clock arithmetic every module shares (`add_hours`, `finish_window_h`), IANA zones, and the sun's times at a position on a date (D-75) |
| `result` | The response envelope and the `Issue` wire format |
| `output` | How the package writes JSON: `JSON_INDENT`, one setting for every run document and response, which a call may override |
| `gpx_io` | Reading, slicing, and writing GPX |
| `route` | Route summaries and data-quality findings |
| `places` | The types every place module shares: the category vocabulary, `Place`, a category's result, what makes a place sheltered |
| `survey` | The discovery pass: reading Overpass elements into places, query radius and vertex spacing, dedup, what a place is called, service gaps, the survey payload |
| `route_table` | The per-kilometre route table, the view of it at the trip's pace, and the density rule over it |
| `weights` | What a candidate is worth: tag weights and research |
| `models` | Request, plan, source, worker-result contracts |
| `hours` | Reading one OpenStreetMap `opening_hours` value against one moment |
| `request` | What §1 establishes: a drafted request checked against where its values came from |
| `overpass` | Querying OpenStreetMap; the only network code |
| `overpass_cache` | Local cache of Overpass responses |
| `pacing` | How the trip's time is paced — speed model, rest rule, buffer — and where each figure came from |
| `schedule` | Day budgets, stop derivation, limit checks; `day_load` is one day's arithmetic and `evaluate_day` its full record with clock times, which `stages` builds every variant day through |
| `assemble` | A plan's day from a variant's day: the agent's judgement laid over it, and the stop fields left behind |
| `settlements` | A settlement as a label: what a window, an area break or a stop is called by, and what each category holds around it (D-83) |
| `stops` | Where a day's stops go: the position, the reach cost and the candidate weight, in one step (D-40); what serves a stop's purpose near it, read and never applied (D-65) |
| `resolve` | §3.1: the stops the rider named, matched against a discovery pass where no judgement is needed, and the structural checks a revision runs too (D-55) |
| `stages` | §4's stage variants: overnight areas, the day counts, the strategies' splits, each day's figures, stops and density windows (D-57, D-58); §6's adjustment of one (D-60) |
| `validate` | Plan consistency and constraint checks, including the plan against the worker results its caller passes in |
| `research` | A research plan resolved against the run's discovered places, the checks on its quotas and its topics, and the merge of the workers' results onto those places |
| `ranking` | Stages 1 and 2 of the research funnel: per topic over a day, the cut, the clusters, the order by priority and spread, the pass-by list; and a plan's departures from it (D-78) |
| `brief` | A worker's brief derived from the research plan, the ranking, the prefetch and the merged research (D-79) |
| `prefetch` | Stage 3: fetching a ranked candidate's own Wikipedia and website references; the second network module (D-80) |
| `runs` | Run directories and manifests |
| `report` | The §9 report's template: the notice, the section headings, the header naming the plan version |
| `cli_support` | The envelope, the parser that reports a usage error in it, `--run`, and the run's selection read once for every command acting on it (`read_selected`) |
| `cli_<group>` | One group of subcommands: their parsers, handlers, and response prose |
| `cli` | `main`, the exception mapping, the event log, parser assembly |

`geo` is deliberately free of GPX and pydantic imports. It holds the arithmetic
that everything else rests on, so it stays testable in isolation and can be
cross-checked against an independent implementation.

`overpass` and `prefetch` are the only modules that use the network:
`cli_places` alone imports the first, `cli_research` alone the second, and
neither reaches through the other (D-80). That is what keeps the rest of the
package runnable, and the test suite runnable, without a connection; both take
their HTTP call as a parameter.

`research` has the widest `cli_` fan-out of any module: `cli_stages`,
`cli_research` and `cli_plan` import it, so a change to the §5 funnel reaches
three groups.

The `cli_<group>` modules are `cli_route`, `cli_places`, `cli_stages`,
`cli_research`, `cli_plan` and `cli_run`. They are a layer, not a level: none
imports another, each imports `cli_support`, and `cli` imports all six.
`cli_research` holds the funnel's commands before a plan, `rank-candidates`
and `prefetch-references`; the plan, the results and the merge stay in
`cli_plan`. `cli_stages` holds the
whole-route commands, `propose-stages` and `select-variant` (§4) and
`adjust-variant` (§6); the one-day tools of `cli_day` went with slice 7e
task 11. A handler belongs to the
group its command is in, and a command moves between groups when what it is
about changes -- which is a rename, not a redesign.

### Dependencies

Few, and each one justified by what would otherwise have to be written and
trusted (docs/specification/index.md §4.2). Versions are pinned in `uv.lock`, which is
committed.

| Dependency | Why |
|---|---|
| `gpxpy` | GPX reading and writing. Daily exports must emit valid GPX, so a tested library is preferred over hand-written XML. |
| `pydantic` | Validated, self-describing models at the tool and persistence boundaries. Rejects unknown fields, so a typo in an artifact fails loudly. |

`overpass` uses `urllib.request` from the standard library rather than an HTTP
client dependency: one POST with a timeout and a single retry does not justify
one, and the module stays readable without knowing a third library.

Geodesic distance is implemented in `geo` rather than imported (D-08), which is
what `test_distance_agrees_with_gpxpy` cross-checks.

### request

What §1 establishes, and the one thing a `TripRequest` cannot say afterwards:
which of its values the rider actually gave. `review_request` checks a drafted
record and `save-request` refuses one that leaves a value unaccounted for
(D-42). Pure, like the rest of the package — whether the request's track
resolves is decided by the command line and passed in, and nobody having
checked is reported as unknown rather than assumed either way.

### stops

One concern, one module. A stop is placed against three criteria -- the
position, what reaching a candidate costs, what the candidate is worth -- and
they are the same three whether the rule placed the stop or a decision did, so
they are applied in one pass (D-40), `place_day_stops`, taking the day's legs
as values.

What stayed out of `stops`: candidate weighting (`weights`), and what a place
is called (`survey`), which `research` reads.

`hours` reads one `opening_hours` value against one moment and depends on
nothing, like `geo`: no clock, no filesystem, and no knowledge of stops. Unlike
`geo` it has exactly one consumer, `stops`. It gives up on the parts of the
syntax it does not implement, so what it cannot read it reports unknown rather
than partly believing (D-40).

`match_stops` resolves rule-placed stop positions against discovered places. It
takes the kind-to-category mapping as a parameter rather than holding a table:
which category may answer which kind of stop is planning guidance, the same
boundary candidate ranking draws, and a table here would put it past every
caller. A candidate is admissible inside the stop's window (`window_km`, the
merge window around its mark) and ordered by its weight, then its detour; the
stop takes the first whose `detour_min` fits inside its own minutes, and offers
better ones past that as alternatives (D-86).

### result

Every tool returns a `Result`, which serialises to the one response shape:
`status`, `command`, `message`, `data`, `issues`. See QuickStart.md for the
wire format.

`Issue(code, severity, message, detail)` is the single wire format for the
three things a caller might need to act on: a data-quality finding from
`route`, a constraint violation from `schedule`, and a failed check from
`validate`. Before this existed each layer had its own shape and `validate`
used `warn` where the others used `warning`, so a caller needed two
vocabularies to read one package.

`status` and `exit_code` are both *derived* from the issues in
`Result.from_issues`, never passed in. That is the point: a result cannot claim
success while carrying an error.

The one distinction the three statuses cannot express is bad call versus failed
check, since both are `error`. `Result.input_error` marks the former, which is
what sets exit `1` instead of `3`.

### geo

`Point` is a plain frozen dataclass: latitude, longitude, and optional
elevation. `haversine_m` gives great-circle distance; `path_length_m` and
`cumulative_distances_m` build on it.

`elevation_stats` returns ascent, descent, extremes, and *the threshold it
used*. Raw per-point elevation deltas across thousands of GPS samples inflate
ascent badly, so changes below the threshold are treated as noise. Because the
figure depends on that choice, it is always reported alongside the result.

Elevation coverage is reported separately from the totals. A track with no
elevation gives `min_ele_m = None`, not zero.

`elevation_profile` bins ascent and descent along the route in one traversal,
carrying the noise threshold's moving reference across bin edges. Measuring each
bin separately would restart that reference at every edge and undercount a climb
spanning a boundary -- on a steady one-metre-per-point climb it loses over a
third of the ascent -- so the bins would not sum to the ascent `inspect-route`
reports. Each bin carries its own ascent and the cumulative ascent to its end:
a day's effort is the sum of bins, while a boundary's cost is the difference of
two cumulative figures. `coarsen` merges adjacent bins by addition rather than
remeasuring, so a coarse profile reports the same totals (D-09).

### gpx_io

`load_track` flattens every track and segment into one list of points, because
V1 treats the GPX as a single route backbone. Segment counts are retained so
`route` can report possible gaps.

`slice_points` snaps to the nearest existing track point rather than
interpolating, so exported files contain only recorded positions. Consecutive
slices share their boundary point, which a test enforces: without that, every
day boundary would lose a short section of route.

Failures raise `GpxError` with the path included.

### route

`inspect_route` returns a `RouteSummary` whose `findings` are `Issue`s from
`result`, so they reach the caller in the same shape as constraint violations
and failed checks.

Current findings: `too_few_points`, `no_elevation`, `partial_elevation`,
`no_point_times`, `multiple_segments`, `multiple_tracks`, `large_point_gaps`,
`duplicate_points`.

Findings are the mechanism for keeping input problems visible instead of
smoothing them over. Add new ones in `_findings`; choose `error` only when the
summary itself is not trustworthy.

### models

Pydantic models for the tool and persistence boundaries. They all inherit
`StrictModel`, which forbids unknown fields: a typo in a persisted artifact or
a worker result fails loudly rather than being silently dropped.

Two details encode product requirements rather than convenience:

- `DailyLimits` separates `preferred_*` from `max_*`. These are not
  interchangeable, and the code never treats them alike.
- `OvernightArea` has no field for a property, price, availability, or booking.
  V1 suggests areas, so the model offers nowhere to put an offer. A test
  asserts those field names stay absent.

`RouteSummary.profile` holds the full-resolution profile; `to_dict` emits the
coarsened `SUMMARY_PROFILE_BINS` form of it and leaves `detail` for the caller
to fill in once it knows where the full profile was written. `ascent_m` and
`descent_m` are `None` when no point carries elevation, since a zero there
would read as flat ground (D-04).

`DayPlan.start_time` is optional so that an unresolved start time can be
represented. Validation then fails the plan, which is the intended path:
unknown is recorded, then caught.

`models.py` imports `datetime as dt` because `DayPlan` has a field named
`date`, which would otherwise shadow the type and break annotation resolution.

`MODELS` maps a kebab-case name to each model a caller writes or reads. It is
what the `schema` subcommand serves, so the boundary contract is published by
the tool rather than inferred from an example — which matters because
`extra="forbid"` turns a guessed field name into a failure. A new boundary model
belongs in that map; a test asserts every entry can produce a schema.

**The test of membership is whether a caller writes it or is handed it.**
Publishing a model nothing hands over invites a caller to construct it;
withholding one the agent must write is the defect — which `ResearchTopic` and
`ResearchCandidate` were, reachable only nested inside `research-plan`. The
models a tool writes and a caller only reads (`StopSearch`, `StopWeight`,
`StopSpan`, `NearestCandidate`, `MergedCandidate`) stay unpublished, with the
reason recorded above `MODELS` itself, and are reachable nested inside the
documents that carry them.

**§3.1's two contracts** are `StopReadings` — the agent's `StopReading` of each
`mandatory_stops` and `locked_decisions` line, the line verbatim, with the
request version it was read from — and `StopCandidate`, that reading plus an
`outcome` discriminated on `resolution` (`place`, `position`, `unresolved`).
`candidate_id(field, line)` derives a candidate's id from the line alone and
`StopCandidate` refuses any other, which is why `TripRequest` refuses a line
repeated within either field. The place outcome and `ConsideredPlace` use
`places.Place`'s field names (docs/plan/engineering.md § *Stop and place
models — the outlook*).

`RunManifest` and `ManifestDocument` describe the manifest. `runs` writes it as
plain data and imports no model, because that module depends on nothing; a test
validates a real run's manifest against `RunManifest`, which is the only thing
keeping the two together.

**A length bound travels with the field it binds.** `OneLine`, `BoundedText`,
`OneLineList` and `BoundedTextList` are `Annotated` types carrying
`max_length`, so `maxLength` and `maxItems` reach the published schema. The
field validators stay, for what no JSON Schema keyword states: line breaks and
control characters.

### places

The types the three place modules share, and nothing else: the category
vocabulary (`Category`, `CATEGORIES`), `Place`, a category's `CategoryResult`,
and `is_sheltered`. It imports nothing from the package, so `models`, `overpass`
and the three modules below can all read it without an edge among themselves.
Measured and decided in slice 7e (docs/plan/history.md) task 8a: `survey`, `weights` and
`route_table` are what `places` was, split by the consumer that reads each, and
there is no edge among them since the window score's weights went with
`propose-areas` (slice 7e task 11).

Three things it exists to keep straight. A failed category is `None` and an
empty one is `[]`, because "no answer" and "nothing there" are different facts
(D-04). An object may legitimately appear in two categories -- a guest house
with a restaurant -- so `Place.key` includes the category. And `offset_m` is a
straight-line distance to the nearest recorded track point; detour costing is
open, so nothing may present it as a riding cost.

`Category.description` is what a source register's row reads as, so it names
the kinds of place the category's tags select and stays an enumeration -- a
caveat inside it would read as part of what was searched for, and the caveats
belong to a `Source`'s `limitations`.

`is_sheltered` is the one tag judgement the module makes, and it
reads only tags that establish a roof.

### survey

The discovery pass: Overpass elements read into places, the query radius and
vertex spacing per category, dedup, what a place is called, service gaps, and
the `PlaceSurvey` payload. Pure: no network and no filesystem, so the parsing
and the gap arithmetic are testable against recorded responses.

`gaps` returns every stretch between consecutive places, including before the
first and after the last. Counting them is not useful on its own, so the summary
counts only those past the warning threshold and reports the longest exactly.

`gap_coverage` says which *other* categories hold candidates inside a gap, and
which cannot say because their own query failed (D-35). A gap is a gap in one
category, and a finding that does not cross-reference the others warns a rider
off a stretch holding a supermarket 43 m from the track. The nearest covering
candidate is the one nearest the track: a gap has no reference position inside
it.

### weights

`candidate_weight` turns a place's retained tags into one figure with the
component names that produced it, and `match_cost_m` is the cost divided by it
(D-87). The components travel with the value because a bare multiplier would
be a score the project cannot justify. It is used at the two places a
candidate is weighed: in `stops`' placement, and in the density rule's window score through
`bin_candidate_weights`, which derives a mean weight per bin where an area is
read rather than writing one into the shared bins table (D-23). A weight
orders candidates; admissibility stays on the unweighted cost.

`researched` is the one component that is not a tag, so the caller supplies it:
`weights` knows nothing about worker results, and both weighing sites take a
collection of OSM references with `is_researched` as the membership test.
`research.researched` is what reads those references out of a
merged-candidates file — a candidate counts when a worker's finding about it
cites at least one source. `adjust-variant` reads the run's newest one, found
through the manifest row like any other document (D-60).

### route_table

`route_bins` joins the terrain and the per-category counts into one row per
kilometre (D-23), and times nothing: discovery runs before the request exists.
`route_view` reads those rows at the trip's `SpeedModel` and adds each bin's
nearest overnight offset, for stage proposal. A bin's riding time is unknown
only where the model reads the climbing and the bin's is unmeasured
(`SpeedModel.reads_ascent`), and nothing accumulates from the route start, so
one gap leaves only the days that span it unknown. No stop time is carried: a
day's budget depends on its final hour (A-12), so it is computed over the day.

`density_scan` is the density rule, and it returns everything it computed: the
background, the core threshold, the accepted windows, the ones the occupancy
bound rejected, and a `DensityBinScore` for **every** bin with its role and the
window it fell in. `density_windows` is the thin wrapper returning only the
accepted windows. The scan exists because a caller writing an artifact has to
record the table the selection filtered, not just the selection -- a reader
given only the chosen stretches cannot check the choice. It measures against
the route's own mean count per occupied kilometre rather than an absolute
figure. It takes `DensityBin`, not `RouteBin`: density asks nothing
of the terrain or the accrued stop time, and taking the whole row would make
every caller rebuild a profile it never reads. The weight is carried beside the
count even while every weight is one, so that ranking candidates later changes
what the score says without changing its shape.

### overpass

Query building and HTTP for discovery, one of the two network modules (the
other is `prefetch`, stage 3's fetch of a place's own references). Imported by
`cli_places` alone, so nothing else can acquire a dependency on a remote
service.

One request covers a corridor as a union of one `around` per thinned vertex.
The linestring form of `around` is valid Overpass and matches nothing against
this server (L-05) — do not simplify it back. Vertex spacing is derived per
category from its own radius (`survey.vertex_spacing_for`), so a narrow search
sends more geometry than a wide one. `nwr` with `out center` rather than `node`,
because campsites and many guest houses are mapped as ways or relations. One
query per category per chunk: a combined query would lose every category to one
timeout, and a per-point query would be thousands of requests.

The HTTP call is a `Transport` parameter, so the suite runs offline against
`tests/fixtures/overpass`. The single live test is marked `network` and
deselected by `addopts` in `pyproject.toml`.

429 and the gateway statuses get one retry, honouring `Retry-After`; a rejected
query does not, since retrying something the server understood and declined only
doubles the load. `OverpassRateLimited` and `OverpassUnavailable` are
distinguished because a caller backs off on one and tries elsewhere on the
other.

A `Chunk`'s `from_km`/`to_km` are route kilometres, taken from
`positions_m` — the distances of the kept vertices on the original track, via
`geo.decimate_indices`. Where to split is still decided on the thinned line,
since that is what the server's work scales with. The two differ by several
kilometres and by a different amount per category, so a span measured on the
thinned line understates where a chunk is: `attraction` at 1875 m reported a
48.3 km route where `water` at 300 m reported 57.7 km, for one 64.7 km track.

`fetch` returns the parsed response and the raw body. `fetch_cached` wraps it
and returns a `FetchResult`, which additionally carries `retrieved_at` and
`cached`. Callers take the retrieval time from that field rather than reading a
clock — on a hit it is the entry's own fetch time, which may be weeks old.

### overpass_cache

`FileCache` and `MemoryCache` implement the `ResponseCache` seam that `overpass`
declares, which is how the network module stays free of the filesystem: the
seam is network code's, the implementation is this module's. The design and its
rules are D-20; what matters when editing either module:

- The cache is consulted **outside** `fetch`, never inside it or around its
  transport. `fetch` re-asks an empty answer before believing it (L-04) with
  the byte-identical query, so a cache any closer in would answer that
  confirmation from the entry the first attempt just wrote and the
  false-negative guard would vanish with every test still green.
  `test_an_empty_answer_is_still_confirmed_when_the_cache_is_warm` is what
  catches that.
- Expiry is the store's own decision: `get` returning an entry means the entry
  is usable, so no caller compares an age against a policy.
- `CACHE_FORMAT_VERSION` covers the *entry format*. A changed query needs no
  bump, because it changes the body the key is taken from and misses by itself.
- The key rests on the query text being byte-identical for the same track and
  spacing. `test_query_text_is_stable_across_processes` locks that down; if it
  ever fails the cache silently stops hitting and nothing else says so.

### pacing

`TripPacing` is how one trip's time is paced: a `SpeedModel`, a `RestModel`
and the buffer, built by `trip_pacing(request, **flags)`. A figure the rider
stated in `request.rider` overrides the default, a flag overrides both, and
every parameter records which of the three it is (`sources`); a stated figure a
flag replaced is kept in `overridden`. Every pacing assumption (A-05, A-05a,
A-12, the buffer) lives here, and `pacing` imports `models` only.

A day records its pacing whole as `assumptions.pacing`, and
`TripPacing.from_assumptions` reads it back -- `None` for a record it cannot
read, never a default. Two places do that rather than re-deciding it:
`stops.day_legs`, so a stop is moved by the figures that placed it, and
`validate._day_pacing`, so a day is not rechecked against a model it was never
built with.

`SpeedModel` converts distance and ascent into estimated riding time. Its
`assumptions()` output accompanies every result and states that the parameters
are uncalibrated.

This matters more than it looks: the example tracks carry no point timestamps,
so riding time can never be measured from a track. Estimation is not a
shortcut, it is the only option, which is why the parameters travel with the
number. See assumption A-05 in the specification.

**It holds two models and `model_name` says which ran.** With `avg_speed_kmh`
set -- a speed the rider stated -- the riding time is the distance at that
average and the ascent carries no penalty, because a rider's own average over
their own terrain already contains it (A-05a). The `assumptions()` output then
carries `avg_speed_kmh` and not the two parameters, so a reader cannot mistake
one model's figures for the other's. A stated average also changes what an
unknown ascent means -- the day is no longer optimistic for want of a climbing
figure, and `evaluate_day` says so.

### schedule

`evaluate_day` and `derive_stop_plan` take a `TripPacing` rather than a speed
model, a rest model and a buffer separately. `evaluate_day` builds the day budget as riding time plus stops plus buffer, and
returns `finish_time` with a `finish_date_offset_days` for past-midnight
finishes.

`derive_stop_plan` places the rest, meal and resupply stops through one merge
with the rider's own (D-85) and budgets their time, and
each stop it returns carries a `criterion`: the riding-time mark that placed
it, the stretch since the previous stop, and the climbing over that stretch
with its steepest leg (D-33). `criterion_sentence` is that criterion as prose,
used both here and by the placement step, so a stop that took a place still
says what placed it.

The terrain is stated and never used. `_ascent_between` counts only legs
wholly inside the stretch -- a leg straddling the stop carries climbing from
past it, and prorating one would assume its climbing is spread evenly -- so a
day supplied as bare figures reports its terrain as unresolved rather than
reporting the whole day's climbing as what the first stop follows.

Each stop's `duration_min` is rounded to the minute and its `at_km` to the
metre (D-34), and `total_minutes` is then recomputed from the rounded stops so
a day's stop time is what its stops take. `derived_total_minutes` and
`rounding_min` keep the rule's own figure. A break that rounds to nothing
raises `rest_stops_rounded_away` rather than disappearing. Only figures the
rule *chose* are rounded; distances, ascents and riding times keep the
precision of the arithmetic that produced them.

`check_limits` returns `Issue`s. Severity is the whole point: `warning` for a
preference, `error` for a hard limit. The limit and the actual value go in
`detail`, so a caller can act on them without parsing the message.
`ascent_m=None` against a hard ascent limit produces
`max_ascent_unverifiable` rather than passing silently.

### assemble

`judge_variant_day` lays the agent's day judgement over a stage variant's day:
the overnight area named for the rider, the boundary's reason, assumptions and
uncertainties. The figures and stops are the variant's and are not touched; a
provisional day stays provisional (D-15, D-59). `SCHEDULE_ONLY_STOP_FIELDS` is
what a schedule's stop carries that a planned stop does not -- the rule's
working and the OSM join -- and `stages` leaves it behind.

Containment is `runs.inputs_outside`, applied by every command that reads a run
document rather than restated per tool, and `cli_support.outside_run_issues`
turns its rows into the envelope's `input_outside_the_run` (error, for a role
that is only ever a tool-written document) and `input_not_in_the_run` (warning,
for everything else, including an option that carries both kinds). The rows are
data so that `runs` keeps no dependency on `Issue` and `cli_support` depends on
`result` and nothing else of the core but `output`. D-30 and D-28 carry the severity rule.

`SCHEDULE_ONLY_STOP_FIELDS` names the fields the schedule carries on a stop
that a `PlannedStop` does not define -- `after_h`, the rule's own working.
They are left out, and the response lists what was left out of which stop: a
dropped field is the one thing an assembly tool must not do quietly.

Stops arrive as several documents rather than one edited file, and are ordered
along the route. Editing another step's artifact destroys the evidence of the
first call (L-09), so an area or a visit decided on after matching is its own
file.

### validate

`validate_plan` runs every check and combines them into a `ValidationReport`
whose status is `pass`, `warn`, or `fail`. Each `CheckResult` carries a code,
status, message, and detail naming the days involved.

`CheckResult` keeps that vocabulary because a check reports an *outcome*, and
"this check passed" has no equivalent in `Issue`'s severities. `to_issue()`
maps across for the response, and `report.issues()` drops the passing ones:
they belong in the full report, not in what needs attention. The envelope
carries the overall status, so `to_dict()` leaves it out rather than publishing
a second status in a second vocabulary.

The list of checks is in the state snapshot (`scripts/state_summary.py`), read
off a run of `validate_plan` rather than kept by hand.

`hard_limits_respected` recomputes each day's budget from the plan's own
distances and stops rather than trusting a stored figure, so a plan cannot pass
by carrying a stale or flattering schedule.

`overnight_is_area` is a wordlist check against terms like "hotel" and "per
night". It is a guard against drift, not a guarantee.

`derived_stops_report_their_search` warns rather than fails: a plan built
without a discovery pass is legitimate, and the check cannot tell one from a
plan that had the places and ignored them. `area_stops_name_their_density`
fails, because an area stop *is* its measured density -- an hour among "lots of
sights" is not a figure a rider can weigh against a named visit.

`off_preferred_days_give_a_reason` warns on every day, the last included, more
than `BOUNDARY_TOLERANCE_KM` (one route-bins row) from the preferred distance
with no `boundary_reason` -- procedure §4's reason rule as a check (R-07). It
passes, saying so, where no preferred distance is stated.

`stop_hours_allow_the_arrival` warns where a stop names a place whose own
mapped hours say it is shut when the rider arrives, read off the placement the
step recorded (D-40) rather than from the run's places -- this module reads
models, and a second reading could disagree with the one the choice was made
on. It is the one check that can be satisfied by a value being absent, so it
reports how many stops had hours it could read and how many it could not: an
unmapped value is unknown, never open.

`stops_avoid_declined_places` fails a stop whose `placement.place_ref` the
plan's own request declines (D-67). Placement never takes one and
`resolve-stops` refuses a line naming one, so a stop that holds one came in by
a settle or by hand.

Neither check reads a stop's `at_km` against the places it claims, and
`hard_limits_respected` sums durations only, so a stop naming a place eight
kilometres away still passes. That arithmetic lives in the placement step,
which is the one place it happens; nothing re-derives it here.

A check should `fail` only when the plan contradicts its own recorded data or
constraints. Missing information is `warn`: it needs to be visible, not
treated as an error.

**What may become a check at all is D-28**, which gives the three conditions a
candidate check has to meet and the diagnostic that catches the mistake. Read
it before adding one; it also lists the checks already rejected, so they are
not re-proposed.

These checks confirm internal consistency. Nothing here establishes that a
route is rideable or that accommodation exists.

### runs

`create_run` makes `runs/<timestamp>-<slug>/` with `input/`, `exports/`,
`workers/`, and `manifest.json`, and copies inputs in so a run stays
reproducible after the originals change. It refuses to overwrite an existing
directory.

`Run.write_json`, `write_text`, and `update_manifest` write inside the run.
`update_manifest` refreshes the artifact listing. Both write methods create
the parent directory, which is why `route/`, `places/` and `plans/` exist in a
run that reached those steps although `create_run` does not make them: a run's
directories say which steps ran.

`open_run` loads an existing run and refuses a directory without a manifest, so
a mistyped path fails instead of scattering logs across the filesystem.
`close_run` sets the manifest `status` to `complete` or `abandoned`; a run is
`in_progress` until then. `complete` is refused while
`runs.missing_required_commands` finds a required call with no successful
`tool_call` event — `REQUIRED_FOR_COMPLETE` names them, and a call the run does
not record did not happen as far as a reader of the run is concerned. One check
on the one call whose subject is the run, rather than a check per command in
`validate-plan`.

#### A document is named by the run, not by the tool

`Run.write_document` is the one path a tool's output takes: it names the
document, writes it, records a manifest row saying what produced it, and
returns a `Document` carrying the path to put in the response. No command
composes a path of its own, so a second call cannot overwrite the first call's
answer.

- `<kind>[-<discriminator>]-<NNN><suffix>` for a call — `plans/areas-cafe-002`
  answers a different question from `-001` rather than correcting it. The
  number is counted off the files on disk, the way `_plan_versions` counts
  plan versions, so a document the manifest never recorded still cannot be
  overwritten.
- `write_revision` assigns `-v<N>` instead, for a document that supersedes an
  earlier one — a plan, a report. Two punctuations, two meanings; a reader
  needs no per-tool convention to tell a correction from another call.
- The call's **parameters go in the row, never in the name**: four of them
  make a filename unreadable. `Run.documents` and
  `latest_document` read the rows back, which is what makes *the newest
  document of this kind* definable without a glob or a modification time.
  `cli_support.call_parameters` turns a parser `Namespace` into that mapping,
  so `runs` never depends on the command line's shape.
- `derived_from` names documents **inside this run** and a path outside it is
  refused (D-06d). The kinds are data in the rows, not a list in the code: a
  new kind of document needs no change here.

`Run.write_json` and `write_text` refuse every write into a run whose status
is not `in_progress`, raising `RunClosedError`, which `cli` reports as
`run_closed`. One guard on the two methods every document goes through, so a
closed run's artifacts cannot change — enforced at the write rather than
re-verified by an audit, which is also why `artifacts()` staying an `rglob` is
harmless.

#### The layout of a closed run

Every path a run holds, with what writes it. Derived from a closed single-day
run of 32 artifacts (`20261103T173718Z-single-day`), which is where the
counts in the per-category rows come from: five categories over that track
needed seven query chunks. `<track>` is the track filename slugified,
`<category>` one of `CATEGORIES`, `<chunk>` the chunk index within a category.

A run directory is not tracked and may be deleted at any time, so this table
is the durable statement of the layout and `manifest.json` is not: the
manifest lists the same paths as bare filenames with no writer and no
description.

| Path | Writer | Holds |
|---|---|---|
| `manifest.json` | `new-run`, refreshed by every tool that writes | Run id, times, `tool_version`, source commit and dirty flag, status, the two inputs, and the artifact listing |
| `events.jsonl` | `cli`, automatically for every call | One event per tool call: arguments, duration, response size, status, issue codes — plus one `overpass_query` event per category chunk |
| `notes.md` | the agent, via `append-note` | Why a decision was made, what was rejected, what is unresolved |
| `report-v<N>.md` | `save-report`, then the agent in place | The §9 report. `save-report` assigns the version and writes what code owns — the required notice, the section headings, and a header naming the plan version and the documents that version was built from — leaving a marker per section for the prose (7d-5). A plan version with no passing verdict is `report_plan_unvalidated` (D-66) |
| `input/<request>.json` | `new-run`, copied | A request file the rider wrote, where there was one; most runs are opened with a track alone |
| `input/request-record-v<N>.json` | `save-request` | The request §1 established, with the rider's own words per field, the labelled assumptions, and what is still open — one version per correction (D-42); an `--amend` version names the one it amends in `derived_from` |
| `input/<track>.gpx` | `new-run`, copied | The track, copied so the run survives an edit to the original |
| `route/profile-<track>.json` | `inspect-route --run` | The per-kilometre elevation profile: ascent and descent per bin, coverage, and the unmeasured bins reported as unknown |
| `places/query-<category>-<chunk>-<NNN>.overpassql` | `find-places-along-route` | The query as sent, so what was asked can be read without re-asking |
| `places/raw-<category>-<chunk>-<NNN>.json` | `find-places-along-route` | The Overpass response body, unaltered |
| `places/places-<NNN>.json` | `find-places-along-route` | Every candidate kept: position along the route, offset from the track, the tags it matched on and those in `KEPT_TAGS` — plus the per-category summary the response carries, including each category's longest gap and which other categories cover it (D-35) |
| `places/sources-<NNN>.json` | `find-places-along-route` | One source record per query, including the queries that returned nothing |
| `places/route-bins-<NNN>.json` | `find-places-along-route` | The joined per-kilometre table: candidate counts per category and terrain, with no time: the trip's pace is applied by `route_view` where the request is known (D-23). `<NNN>` is the call, and the track it was built from is in the manifest row rather than in the name (D-22). Terrain is recomputed here rather than read from `route/`, so this step does not depend on `inspect-route` having run |
| `places/ranking-v<N>.json` | `rank-candidates` | A revision over the discovery pass in its row: per research topic over one day, every place with its rank or its stage-1 cut, the clusters, the services' triggers from the selected day and its thin stretches (D-88), and the pass-by list (D-78) |
| `stops/stop-candidates-v<N>.json` | `resolve-stops`, then `save-stop-candidates` or `settle-stop` | One candidate per request line §3.1 read: the line verbatim, the agent's reading, the outcome (a place, a position, or unresolved with the options it considered), the request version and the pass it was resolved against (D-55). `-v1` is the tool's match; a later version is the agent's choice or a re-run against a newer request |
| `plans/day-<n>-judgement.json` | the agent | The day's date, assumptions, uncertainties, overnight area, `boundary_reason` and provisional state: what no tool can calculate (`schema --model day-judgement`). It belongs in the run, not in a scratch directory: it is the input the day's prose rests on, and `save-plan --judgement` records the path it was given |
| `stages/stages-v<N>.json` | `propose-stages` | Every stage variant for the whole route and what they were computed from: the request version, the pass and the route table read, the trip's pacing, the minimum days per hard limit, the day counts tried, the overnight areas and the route view at the trip's pace. Each variant's days are `DayPlan`s carrying their load, violations and placed stops, with its `day_characteristics` — the density windows each day passes among them — and its verdict; one variant is area-based (D-57, D-58). A revision: a new proposal replaces the current one |
| `stages/selection-v<N>.json` | `select-variant` | The variant planning continues with, the agent's reason, and what each other variant gives up (`StageSelection`). Its row names the proposal chosen from (D-59). A revision: a new choice replaces the current one |
| `stages/adjustment-v<N>.json` | `adjust-variant` | §6's adjustments to the selected variant — every decline and settle, the whole set — and the variant recomputed with them (`StageAdjustment`). Its row names the selection and the research merge read (D-60). A revision: a new draft replaces the last |
| `validation/validation-<NNN>.json` | `validate-plan --run` | One verdict on a plan version the run saved: the plan's path, the overall status and every check. Its row's `derived_from` names the plan version it checked, which is how `save-report` finds it (D-66) |
| `plans/plan-v<N>.json` | `save-plan` | One plan version; the version is assigned by the tool and never overwritten (D-13). Its row names the request record and the stop candidates it answers, then the selection it was built from, and its adjustment where there is one, or its days, and any judgements laid over them (D-56, D-59, D-60) |
| `workers/contract/worker-result.schema.json` | `save-research-plan` | The `WorkerResult` schema a worker writes against, written once per run from the code; the brief names it so a worker need not read `models.py` (D-64) |
| `workers/contract/worker-brief.schema.json` | `save-research-plan` | The `WorkerBrief` schema, beside the result's, so a worker reads what its brief holds from the code (D-79) |
| `workers/contract/worker-result.example.json` | `save-research-plan` | A valid `WorkerResult` built from the models, showing every field a worker writes: the shape to copy, the schema beside it to consult (D-79) |
| `workers/prefetch-<NNN>.json`, `workers/prefetch/prefetch-raw-<kind>-<call>-<fetch>-<NNN>.*`, `workers/prefetch/prefetch-text-<kind>-<call>-<fetch>-<NNN>.md` | `prefetch-references` | One call: each fetch of a ranked candidate's own reference with its first line, a `Source` per fetch, the failures and the elapsed time; each raw response unaltered; and a website's readable text with its links, for the worker to read (D-80). A file is named for its fetch, as its source id `prefetch-<call>-<fetch>` is, so a page several candidates share is one file under no one candidate's ref |
| `workers/brief-<worker>-v<N>.json` | `save-research-plan` | One per delegated topic, derived from the plan in its row with the ranking, the prefetch and the merged candidates it read: what the worker is to settle about which place, and nothing about why (D-79) |
| `workers/research-plan-<NNN>.json` | `save-research-plan` | A numbered call: a later plan spends what the earlier left rather than replacing it (D-64, D-71), and the plan's `version` is the number in its name. Its row names the discovery pass and the earlier plans. One run's retrieval cap distributed across topics: the day, the span, the cap with its reason, and per topic the worker that owns it, its depth, its quota, its claims and its candidate list, each candidate named and positioned from the run's newest discovery pass rather than retyped (D-36) |
| `workers/worker-result-<worker>-<NNN>.json` | `save-worker-result`, or `save-research-plan` for a topic it gave no candidates (D-70) | One call per worker, the worker the discriminator; its row names the research plan it answers. One validated worker result: candidates with their OSM references, sources, uncertainties, and unsuccessful searches, plus any discovery-register record a citation resolved against, copied in verbatim (D-41) |
| `workers/merged-candidates-v<N>.json` | `merge-research` | A revision over the results it read, every one of them and the plans and pass it used in its row's `derived_from`. Every worker result joined on the OSM reference: one candidate per place, named and positioned from the discovery pass the response names, with each worker's finding against the claims its topic was given (D-37) |
| `exports/day-<n>-<NNN>.gpx` | `export-days` | One GPX per riding day, cut at recorded track points (D-07). `<NNN>` is the export call; the destination is always the run's own `exports/`, and the boundaries come from the run's current plan version unless `--boundaries-km` overrides them |
| `exports/exports-<NNN>.json` | `export-days` | What that export call did: the boundaries, which of the two sources they came from, and the plan version it read them from |

The table describes the layout as the tools write it today.

`append_event` gives every event the same outer shape — `seq`, `ts`, `kind` —
with the kind's own fields alongside, so one parse handles all of them. The
sequence number is counted from the file, because each tool call is a separate
process with no shared state. `append_note` writes the prose to `notes.md` and
a `note` event to the log, so the two records interleave by timestamp without
duplicating the text.

Neither record is the source of truth (D-06c). Nothing in `validate` reads
them, and nothing should: state that lives only in a note is state the checks
cannot see.

### cli

Argparse subcommands, one handler each. A handler returns a `Result`; `main`
records the call, narrows the response if the caller passed `--field`, and
serialises it with `cli_support.emit`, returning the `exit_code`. Handlers
never choose an exit code themselves.

`cli` itself holds only what belongs to no one command: `main`, the exception
mapping below, the event-log record every call goes through, and a
`_build_parser` that asks each `cli_<group>` module to register its own
subcommands. A group module owns its parsers, its handlers, and the prose of
its responses; `cli_support` holds what every group needs -- `emit`,
`JsonArgumentParser`, `add_command`/`add_run_option`, and the `--field`
projection (`add_field_option`, `project`) -- and is separate so a group can use
them without importing the module that imports it.

What is *not* in a group module is any rule. A handler parses its arguments,
resolves its inputs through `runs`, calls the one core function that owns the
command's concern, and wraps what comes back in the envelope. The core function
takes values rather than paths or argument namespaces, and returns a value
whose `to_dict` is the response's data. So these belong in the core, not in the
handler: arithmetic, a policy derived from arguments (a threshold, a count), a
check that produces an `Issue`, and the rounding and ratios a decision is made
on (D-34). A figure or a verdict produced at the command line is one no test
can reach except through argparse, and one a second command has to copy.

#### How a command takes the agent's judgement

One pattern, in three variants. The agent writes judgement as a draft against a
schema `schema --model` publishes; the command fills in what the run measured,
refuses what it cannot account for, and writes a document the run names
(D-43 to D-45); a consumer reads the newest through `runs` and records which it
read. A new command takes one of the three and cites it rather than restating
it.

| Variant | The agent writes | The command | Writes | Today |
|---|---|---|---|---|
| **Save** | the whole draft | checks it and refuses a value nothing accounts for; fills nothing in | a revision, `-v<N>` | `save-request` |
| **Save and fill** | a draft naming references | resolves each reference against the run — a name and a position come from the discovery pass, never from the draft — and refuses one the run never produced | a revision, or a numbered call where each answers a different question (D-44) | `save-plan --day`, `save-research-plan`, `save-worker-result` |
| **Compute, then revise** | the readings the computation takes | computes the outcome; the agent changes it through a save command, which revises the outcome and fills a place from the pass | `-v1`, then each revision `-v<N>` | `resolve-stops` → `save-stop-candidates` or `settle-stop` (D-55) |

**A draft carries the agent's judgement, never the documents it was made
from.** A run document a command reads — the request record, a discovery
pass, the version a revision supersedes — is named by a flag whose default is
the run's newest of that kind, resolved through `runs.document_read`, refused
when it comes from outside the run where `runs.TOOL_WRITTEN_ROLES` says so,
and recorded in the row's `derived_from` and in the response. A path written
inside the draft would be a second statement of which version was read, and
the one nothing resolves.

**A revision runs the check its creation ran**, through the same core
function: a save path with a weaker check is a way round the rule the compute
path enforces. In the compute-then-revise variant that is the structural check,
not the computation: a revision records the choice the computation exists to
refuse to make.

`schema` is the one subcommand that answers a question about the interface
rather than about a trip. It takes no `--run`, for the same reason `--help` and
`--version` do not: it describes the tool instead of doing planning work, so
there is nothing about a run to record. Its `--model` uses `choices=sorted(MODELS)`,
which makes an unknown name an argparse failure and so already an
`invalid_arguments` response — no code of its own.

`main` translates exceptions into `Result.input_error` with a stable code:

| Exception | Code |
|---|---|
| `GpxError` | `invalid_gpx` |
| pydantic `ValidationError` | `invalid_plan` |
| `FileNotFoundError` | `not_found` |
| `FileExistsError` | `target_exists` |
| other `OSError` | `io_error` |
| other `ValueError` | `invalid_input` |
| argparse failure | `invalid_arguments` |

Order matters in that `except` chain. `GpxError` and pydantic's
`ValidationError` both subclass `ValueError`, and the file errors subclass
`OSError`, so the specific cases must come first.

Catching `OSError` rather than only the two file errors keeps D-02's envelope
intact for a caller parsing stdout: an unwritable export directory would
otherwise escape as a traceback, printing no JSON.

`_JsonArgumentParser` overrides `error()` so a usage error also comes back in
the envelope. Argparse would otherwise print plain text to stderr and exit 2,
which is neither the documented contract nor parseable. Subparsers inherit the
class automatically, since `add_subparsers` defaults to `type(self)`.
`--help` and `--version` remain argparse's own output.

`--field` is added in `_build_parser`, once, by walking
`subparsers.choices` after every group has registered. It is a property of the
envelope rather than of any command's arguments (D-02e), so a new subcommand
gets it by existing and no group module can forget it or word it differently.

`run_id` is set in `main`, after `_record_call` and from the manifest the run
itself holds — never from the `--run` path, which is a path and not an identity
(7d-6). One place, so no handler can forget it, and a result rebuilt on a log
failure cannot lose it. A `--run` that is not a run leaves it `null`: the call
already reports the fault, and a guessed id would be worse than none.

`_projected` applies `--field` **after** `_record_call` and nowhere else. That order
is the whole of the read-only guarantee: the event log's status, issue codes and
`response_bytes` are the full call's, so a run records what the tool did rather
than what one reader chose to look at. A path that does not resolve replaces the
response with a `field_unknown` input error, which is why `project` raises
instead of returning `None` -- an absent figure and a figure that is unknown are
different answers, and the option exists to stop them being confused.

`_record_call` appends the event for every call after the handler returns, so
one place covers the calls that failed as well as those that worked. Argparse
failures are the gap: they are rejected before the arguments are parsed, so no
run is known. `--run` is optional on the calculation tools and required where
the run is the subject of the call. A log that cannot be written becomes a
`run_log_unwritable` warning rather than a failure, because a side record must
not be able to discard a usable result.

`duration_ms` is measured around the handler, so it excludes interpreter
startup — roughly the same again per call, as the agent pays it.

Handler conventions:

- Pop the issue list out of the payload (`data.pop("findings")`,
  `data.pop("violations")`) so the same list is not maintained twice.
- Write a `message` that states the actual outcome, with the figures in it.
  It is the first and sometimes only thing a model reads.

No subcommand assumes a default start time. Omitting it is an argparse error
rather than a filled-in value (R-03, D-04).

## Working on the code

```bash
uv sync                  # install, including dev dependencies
uv run pytest            # full suite, offline
uv run pytest -k geo     # one area
uv run pytest -m "not repo and not network"   # without the repository checks
uv run ruff check .      # lint
uv run ruff format .     # format
```

Line length is 100. Both are configured in `pyproject.toml`; there is no
separate config file.

### Conventions

- Keep calculations, validation, and exports in deterministic code. Nothing in
  this package may call a model or depend on a harness.
- Report unknowns as unknown. Never default a missing value to zero.
- When a result depends on a parameter, return the parameter with it.
- Structured output at boundaries: a code, a severity, and detail, not a
  formatted string an agent has to parse.
- Match the surrounding module's style. Docstrings explain why a choice was
  made where that is not obvious.
- Code implements the specification and holds none of it. A decision above the
  code -- what a tool does and why -- is a `D-` entry, new or amended, and the
  code cites its id; a docstring states only how the code does it. Code, tests
  and runtime documents cite `R-`, `A-`, `D-` or `L-` ids or a procedure
  section, never a slice, a task or a path under `docs/plan/`, which is deleted
  when its slice closes (`tests/repo/test_plan_citations.py`). A run is cited by
  its id or date.

### Adding a tool

1. Put the logic in the module that owns the concern, or add one. Keep the
   dependency direction above intact.
2. Return a dataclass with a `to_dict`, or a pydantic model. Report anything
   the caller may need to act on as `Issue`s, not as prose in a message.
3. Add a `_add_*` parser and a `_handle_*` function in the `cli_<group>`
   module the command belongs to, and name the parser in that module's
   `add_subcommands`. The handler returns `Result.ok` or `Result.from_issues`;
   the status and exit code follow from the issues, so there is no exit code to
   choose. Nothing is added to `cli` itself.
4. Expose parameters that change results as flags, and echo them in the
   output. Do not declare a flag that already exists on other commands for the
   same thing: a common option belongs in `cli_support` with one call site per
   command, as `--run` has, or is registered for every subcommand in
   `_build_parser`, as `--field` is. `--field` needs nothing from a new
   command -- a reader can project any `data` it returns.
5. If the natural output is long, write the full data as a run artifact and
   return a bounded summary with its path, as `inspect-route` does with the
   elevation profile (D-02d). The response is sized for a model's context; the
   file is sized for the next tool. Say in the response when no file was
   written. Truncate only unordered collections -- cutting ordered data such as
   a profile deletes the end of the route instead of shortening a list.
6. Test the logic directly and the subcommand through `main`, asserting the
   envelope rather than a bare payload.
7. If it settles a question, record it in the specification: Key decisions for
   an accepted decision, Working assumptions for a provisional one.

## Testing

The approach — which suites exist, what a test asserts, how a fixture is kept
— is [testing.md](testing.md). This section is the current suite's layout.

The suite is offline and runs against the committed tracks in `example/`.
Fixtures are in `tests/conftest.py`, and recorded Overpass responses are in
`tests/fixtures/overpass/`.

The tests sit in folders by kind:

| Folder | Holds |
|---|---|
| `tests/unit/` | One `test_<module>.py` per package module |
| `tests/cli/` | One `test_cli_<group>.py` per `cli_<group>.py`, and `test_traceability.py` |
| `tests/repo/` | Checks on the repository rather than the package: documents, citations, module boundaries, the skill's commands, this layout. All carry the `repo` marker |
| `tests/scripts/` | Tests of `scripts/` |
| `tests/helpers/` | Shared helpers, imported as `helpers.*`; `paths.py` holds the repository root and the fixtures folder, so no test computes them from its own depth |

`pythonpath = ["tests"]` in `pyproject.toml` is what makes `helpers.*`
importable from every folder. `tests/repo/test_suite_layout.py` fails when a
package module has no test file of its own.

The repository checks run by default. To leave them out, run
`uv run pytest -m "not repo and not network"`: a command-line `-m` replaces the
`not network` in `addopts`, so both have to be named.

One test module per package module, and one `test_cli_<group>.py` per
`cli_<group>.py`. `tests/helpers/cli_helpers.py` holds what every one of those needs:
the call through `main`, the issue codes off the envelope, and a run to record
into. A subcommand is tested through `main` against the envelope, and the logic
it calls is tested directly in that module's own test file — asserting a figure
only through argparse is how a tested figure stays untested.

`tests/cli/test_traceability.py` is the exception to one-module-per-module: it is a
property of the documents rather than of any one tool. It builds a fixture run
through the helper as far as a report, then walks the chain a reader walks —
report header, plan row, day row, the schedule and the match behind it — and
re-derives a published distance and a published arrival from the artifacts those
rows name. A whole-run replay would prove nothing the chain does not already
hold, and no existing run is read, because readers accept only the layout the
helper writes.

`addopts = "-m 'not network'"` in `pyproject.toml` deselects the one test that
reaches a real endpoint, so a routine run sends nothing. Run it deliberately
with `uv run pytest -m network`. Anything calling an external service takes its
transport as a parameter, so the offline path is the default rather than a mock
bolted on in tests.

Tests worth knowing about, because they encode requirements rather than
implementation:

| Test | What it protects |
|---|---|
| `test_multi_day_distance_matches_the_files_own_description` | The GPX states 181 km; the calculation must agree. The figure comes from Locus Map, not this codebase. |
| `test_distance_agrees_with_gpxpy` | Cross-checks the haversine sum against an independent implementation. |
| `test_example_tracks_have_no_point_timestamps` | If this ever fails, the speed model is no longer the only option. |
| `test_consecutive_slices_join_without_gap` | Day exports must not lose route at boundaries. |
| `test_preference_breach_is_a_warning_not_an_error` | R-02. |
| `test_unknown_ascent_against_a_hard_ascent_limit_is_unverifiable` | An uncheckable limit must surface, not pass. |
| `test_overnight_area_has_no_field_for_a_specific_property` | R-04, enforced at the model level. |
| `test_duration_limit_is_rechecked_from_the_plans_own_numbers` | Validation must not trust a stored schedule. |
| `test_dangling_source_reference_fails` | A citation pointing at nothing is worse than no citation. |
| `test_per_day_checks_alone_do_not_catch_a_broken_trip` | R-01. Sound days can still be an unsound trip. |
| `test_an_unwritable_log_warns_but_keeps_the_result` | Logging is a side record and must not discard a result. |
| `test_notes_say_they_are_not_the_source_of_truth` | D-06c. Notes must not become state the checks cannot see. |
| `test_profile_bins_sum_to_the_route_total` | D-09. The profile and the headline ascent must describe one track. |
| `test_measuring_bins_independently_would_undercount` | Guards the single-pass profile by showing what the naive version loses. |
| `test_a_failed_category_is_unknown_not_empty` | D-04 at the discovery boundary. A lost query must not read as empty road. |
| `test_nothing_found_is_reported_as_a_negative_search_result` | "Nothing suitable was found" is not "nothing exists". |
| `test_the_longest_gap_is_measured_across_bin_edges` | The figure a stage boundary turns on must not be cut at a bin edge. |

When changing behaviour, add or update a test. Do not weaken an assertion to
make a check pass: these encode product constraints from the specification.

## Where to look next

- [PLAN.md](../PLAN.md) — active milestone and what is deferred; the slice
  detail, engineering notes and future versions are under [docs/plan/](plan/)
- [specification/](specification/index.md) — requirements, assumptions, decisions
- [trip-planning/procedure.md](trip-planning/procedure.md) — intended runtime
  behaviour, including the required report notice
- [trip-planning/lessons.md](trip-planning/lessons.md) — what runs taught us
  about plan quality, and where each lesson has to land to take effect
- [AGENTS.md](../AGENTS.md) — instructions for agents developing the repository
