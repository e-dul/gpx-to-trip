# Product specification

Status: working specification.
Describes intended behavior, not a list of completed features.

## 1. Current target

A coordinator and focused research workers turn one GPX track and explicit
preferences into a proposed cycling itinerary.

The current priority is a working end-to-end demonstration, not optimal
planning or production-grade reliability.

## 2. Inputs and outputs

Inputs:
- One GPX track.
- Trip dates or an undated planning scenario.
- Preferred effort and hard daily limits.
- Default start time and optional daily overrides.
- Interests, mandatory stops, and fixed decisions.

Outputs:
- Structured, persisted plan.
- Route statistics and an elevation profile.
- Candidate places along the route, from the discovery pass.
- Daily stages and schedules.
- Overnight-area, attraction, and resupply suggestions.
- Source register and unresolved verification tasks.
- Readable report and supported GPX exports.

The report is the only output written for the rider. Everything else a run
holds — the plan, the event log, the working notes, the manifest — is written
for the planner and for whoever later audits the run. The report is therefore
the one artifact whose register is the rider's, not the project's, and its
obligations under procedure §9 are what it must carry whatever else it says.

## 3. Behavioral requirements

### R-01 — Preserve the supplied route backbone
Preserve the original travel order.
Make proposed detours explicit.
The riding days must chain into one unbroken journey along the track: no
stretch left in no day, and none placed in two.

### R-02 — Respect hard constraints
Distinguish preferences from hard limits.
Do not silently relax a hard limit to produce a complete plan.
Expose conflicts and request a decision when necessary.

### R-03 — Make daily scheduling explicit
Every riding day has a start time.
Missing start times require clarification or a labelled assumption.
Include riding, visits, meals, other stops, and buffer in the day budget.

### R-04 — Keep overnight recommendations area-based
Suggest areas rather than accommodation offers.
Do not imply that suitable accommodation has been found or is available.

### R-05 — Preserve evidence
Link material researched claims to source records.
Keep conflicting, inconclusive, and unsuccessful research visible.

### R-06 — Preserve accepted decisions during corrections
Create a new plan version for material changes.
Keep locked decisions unless the user approves changing them.
Show consequences and remaining conflicts.

### R-07 — Stage proposals account for climbing, not distance alone
A day's load is distance, ascent, and the resulting riding time together.
A preferred distance may be undershot where the elevation profile shows the
climbing to pay for it, and the reason is recorded with the stage boundary.
Relaxing a preference to respect terrain is planning; relaxing a hard limit is
not (R-02).

## 4. Architecture constraints

- Route and schedule calculations and validation run in code.
- Models interpret, research, select, and explain.
- State persists outside conversation history.
- Workers return structured results with sources and uncertainties.
- Harness-specific configuration stays separate from shared logic.

### 4.1 Implemented structure

The deterministic layer is the Python package `gpx_to_trip`. It has no
dependency on an LLM, an agent harness, or a model provider, which is what
keeps the constraints above enforceable.

| Module | Responsibility |
|---|---|
| `geo` | Distance, cumulative distance, elevation statistics, and the elevation profile |
| `result` | The shared response envelope and issue format |
| `gpx_io` | Reading GPX tracks, slicing them, writing slices back |
| `route` | Route summaries, the profile a response carries, and input data-quality findings |
| `places` | Place categories, deduplication, positions along the route, and service gaps |
| `overpass` | Querying OpenStreetMap; the only module that uses the network |
| `models` | Request, plan, source, and worker-result contracts |
| `schedule` | Speed model, day time budgets, limit checks |
| `validate` | Plan consistency and constraint checks |
| `runs` | Run directories and manifests |
| `cli` | The subcommand interface agents call |

See docs/development.md for how these fit together and how to extend them.

### 4.2 Dependencies

Dependencies are kept few so that the calculation layer stays inspectable.

| Dependency | Why |
|---|---|
| `gpxpy` | GPX reading and writing. Daily exports must emit valid GPX, so a tested library is preferred over hand-written XML. |
| `pydantic` | Validated, self-describing models at the tool and persistence boundaries. Rejects unknown fields so a typo in an artifact fails loudly. |

`overpass` uses `urllib.request` from the standard library rather than an HTTP
client dependency: one POST with a timeout and a single retry does not justify
one, and the module stays readable without knowing a third library.

Geodesic distance is implemented in `geo` rather than taken from a library, so
the calculation is directly testable and can be cross-checked against an
independent implementation. Dependency versions are pinned in `uv.lock`, which
is committed.

### 4.3 Initial runtime

Claude Code is the initial runtime for trip planning, not only a development
assistant.

The initial solution consists of:

- A planning skill that provides the workflow entry point.
- A main agent that coordinates planning and combines results.
- Focused subagents for bounded research tasks.
- Python tools for GPX processing, calculations, validation, and exports.
- Saved files for requirements, worker results, sources, and plan versions.

The current target is a working multi-agent V1 demonstration. A formal
single-agent comparison is not a prerequisite.

### 4.4 Responsibilities

- The planning skill loads the shared trip-planning procedure.
- The coordinator interprets the request, delegates research, assembles the
  proposal, and handles clarification and corrections.
- Research workers return structured candidates, original source references,
  uncertainties, and incomplete or failed research.
- Python tools perform calculations and validate recorded constraints.
- Persisted artifacts hold trip state outside conversation history.

Initial workers:

1. Attractions research.
2. Overnight-area and resupply research.

Sequential worker execution is acceptable initially (A-04).

### 4.5 Implementation boundaries

- Do not build a custom agent loop for the initial demonstration.
- Do not introduce an Agent SDK application or LangGraph initially.
- Keep core Python logic and artifact formats independent of Claude.
- Keep Claude-specific entry points, worker definitions, and configuration in
  `.claude/`.
- Keep shared product procedures outside harness-specific configuration.
- Avoid duplicate copies of workflow instructions.

### 4.6 Possible runtime evolution

Migration is optional, not an automatic next phase.

Consider the Claude Agent SDK when the project needs to embed and control the
agent runtime from its own application, CLI, or service.

Consider LangGraph when explicit application-controlled transitions,
checkpointing, interruption, and recovery justify a graph-based runtime.

Before changing runtime:

1. Identify a concrete limitation of the current implementation.
2. Describe the behavior that is required.
3. Test the smallest alternative that addresses it.
4. Reuse existing tools, artifact formats, and scenarios where practical.

Increasing project complexity alone is not sufficient justification.

## 5. Working assumptions

These are implementation assumptions, not user requirements or established
facts. Revisit them when evidence changes.

| ID | Assumption | Status | Revisit when |
|---|---|---|---|
| A-01 | File-based state is sufficient for the demonstrator. | Provisional | Concurrent writes or recovery become difficult. |
| A-02 | Attractions and logistics can be researched by separate workers. | Provisional | Repeated coordination problems reduce result quality. |
| A-03 | Routes stay within one time zone; V1 declines a route that crosses a time-zone boundary rather than planning it (procedure §1). | Demo constraint | Cross-time-zone support is taken up as a later-version feature (PLAN.md, V1.1). |
| A-04 | Sequential worker execution is sufficient initially. | Provisional | Runtime becomes a practical obstacle. |
| A-05 | Riding time can be estimated from distance and ascent using uncalibrated parameters: 16 km/h on the flat, plus one hour per 1000 m of ascent. | Provisional | Real rides provide actual times, or input tracks carry point timestamps. |
| A-06 | Elevation change below 3 m is GPS noise rather than ascent. | Provisional | Ascent totals disagree materially with a trusted source for the same track. |
| A-07 | Claude Code provides sufficient runtime capabilities for the first multi-agent demonstration. | Provisional | A required behavior cannot be implemented reliably with the available tools and configuration. |
| A-08 | One trip is planned at a time, so runs need no grouping above the run directory. | Provisional | Two trips are planned in parallel, or runs for different tracks become hard to tell apart. |
| A-09 | One-kilometre profile bins in the artifact, and twelve coarse bins in the response, are enough to choose stage boundaries. | Provisional | A real route's boundary falls where the response's resolution cannot see the climb. |
| A-10 | The per-category search radii (4 km overnight, 400 m water, 1.2 km food, 1.5 km supplies, 2.5 km attractions, 600 m rest and toilets) select the right candidates, and 250 m query vertices describe the corridor closely enough. | Provisional | A real route is read against a map and the radii bring in the wrong places, or a hairpin loses a place to corner-cutting in the thinned line. |
| A-11 | A request without a start date plans for a trip starting tomorrow, labelled as an assumption. | Provisional | A user plans a trip far enough ahead that the default misleads, or anything other than the day dates depends on the date. |
| A-12 | Where the user states no stop time, a day's whole stop budget is ten minutes per hour ridden plus five minutes per 200 m climbed, measured over everything but the final hour of riding, whose climbing is excluded with it. A stop falls at each hour mark; the one at every second hour is the meal, which takes up to 30 minutes of that budget rather than adding to it, and the remainder spreads over the other breaks. | Provisional | A real ride shows the budget is wrong in either direction, or a rider states their own pattern. |
| A-13 | A derived rest stop is placed by riding time at a kilometre along the track, which is a position and not a place. | Provisional | Discovery can place a break at somewhere that actually exists, at which point a derived position becomes a candidate to match against. |

A-05 is not a tuning detail. The example tracks carry no point timestamps, so
riding time cannot be measured from a track and must be modelled. Every
estimate therefore reports the parameters that produced it, and R-03's
"estimated riding time" rests entirely on this assumption.

## 6. Open questions

- Which routing method will calculate detour costs? This is now the only
  remaining blocker on `propose-stages`. `find-places-along-route` reports a
  straight-line `offset_m`, which is not a detour.
- What research budget is appropriate for one run?
- What should a check be able to say about what a plan *left out*? Every check
  today reads what the plan records, so an absence passes: a plan that
  researched nothing passes the four source checks because nothing could fail,
  and `save-plan` confirms a structure without confirming a figure. The first
  spine run recorded this; the shape of the answer — a check that counts
  researched claims, a required declaration of what was skipped, or both — is
  not settled.
- Is the derived stop budget (A-12) right, and in what terms should a rider
  override it? A single scalar `--stop-minutes` is the only override today,
  which cannot say "longer lunch, fewer breaks". No ride data supports or
  contradicts the parameters.
- How does user input that arrives after the request reaches the request
  record? The deterministic checks read the request a plan was built from, so a
  constraint supplied mid-run — the position of a named stop, a confirmed
  assumption, a limit stated in answer to a question — has to reach it or it is
  honoured by the agent and verified by nobody. `TripRequest` is a flat
  snapshot of the file: it has nowhere to record that a value arrived later,
  nowhere to put a constraint's position, and no history. Either constraints
  gain structure of their own, or the request is rebuilt from a separate record
  of clarifications. Procedure, *Reading user input*, states what the behaviour
  must be; this is how it would be represented.

Settled since this list was written: which place data source backs the
discovery pass (D-11).

Partly settled, recorded here because the remainder is still open:

- *How should unknown or unreliable elevation affect stage selection?* The
  profile reports coverage per bin and reports an unmeasured bin's ascent as
  unknown rather than zero (D-04, D-09), so a boundary can no longer be chosen
  across unknown terrain while appearing to respect an ascent limit. What a
  proposal should *do* about a route that is only partly measured — refuse,
  warn, or plan conservatively — is not decided.

Do not treat unanswered questions as settled decisions.

## 7. Acceptance examples

### Start-time correction

Given:
- An existing plan with a locked overnight area.

When:
- The user changes Day 2's start time to 10:00 and requests another visit.

Then:
- Preserve the overnight area.
- Recalculate affected timing.
- Save a new plan version.
- Report a conflict if the daily limit cannot be met.

## 8. Out of scope for the current milestone

Refer to PLAN.md for future-version priorities.
List only exclusions needed to prevent ambiguity in the current behavior.

## 9. Key decisions

Record short accepted decisions and their reasons here.
Create a separate design note only when a decision needs more explanation.

### D-01 — Agents invoke deterministic tools as CLI subcommands

`gpx-to-trip` subcommands take arguments and return JSON on stdout. The
coordinator calls them as subprocesses.

Reason: the simplest interface that satisfies the architecture constraints. It
needs no server, no protocol, and no framework, and it keeps the calculation
layer free of any dependency on a harness or model provider. Revisit if
sharing these tools across clients makes MCP worthwhile.

### D-02 — One response envelope for every tool

Every subcommand returns the same object: `status` (`ok`, `warning`, `error`),
`command`, a one-line `message`, the command's `data`, and a list of `issues`.
An issue is `{code, severity, message, detail}` with severity `info`,
`warning`, or `error`, and is the single wire format for data-quality findings,
constraint violations, and failed checks alike. `status` is derived from the
gravest issue rather than set by hand.

Reason: the consumer is a model, not a script. A self-describing response it
can read the same way every time beats one whose shape it must know per
command. Deriving the status removes the possibility of a result reporting
success while carrying an error.

### D-02a — Exit codes distinguish a bad call from failed checks

`0` for status `ok` or `warning`, `1` when the call could not be carried out,
`3` when the checks ran and did not pass. Errors carry a stable `code`
(`invalid_gpx`, `invalid_plan`, `not_found`, `target_exists`, `io_error`,
`invalid_input`, `invalid_arguments`) rather than the name of whichever
exception was raised.

Reason: an agent needs to tell "I called this wrongly" apart from "the plan
violates a constraint", and the three statuses cannot express that difference
on their own. Stable codes keep callers from coupling to internal exception
types. Argparse failures are routed through the envelope so that no invocation
can return unparseable output.

### D-02b — Responses stay bounded; large artifacts go to the run directory

Tools summarise rather than echo their input, cap long collections and say
when they did, and write anything unbounded into the run directory, returning
a path and a summary. No pagination or response-detail modes until a tool
actually returns too much.

Reason: the consumer is a model with a context budget. Current responses are
1–2 KB and need no paging; the rule exists so the milestone 4 tools do not
introduce the problem.

### D-02c — Tools do the work that is cheap in code, and return what the next decision needs

A tool takes the artifacts it operates on, not numbers copied out of another
tool's response, and derives what it can itself. It returns the fields the
next decision needs plus anything that must not be dropped; it does not make
the judgement the agent is there to make.

Reason: a model transcribing values between two deterministic calls spends a
turn and can get it wrong silently. Code is cheaper and verifiable. Costing
the options is code's job; choosing among them is the agent's.

### D-02d — Detail goes to a file; the response carries the decision and the path

A tool whose natural output is long writes the full data as a run artifact and
returns the figures the next decision needs, a bounded summary, and the
artifact's path. The response is sized for a model's context; the file is sized
for the next tool. Truncation stays available for unordered collections and is
never applied to data whose order carries meaning.

Reason: D-02b made the artifact the overflow case; experience with the
elevation profile makes it the normal one. A profile dense enough to place a
stage boundary is too long to read in context, and truncating it would delete
the end of the route rather than shorten a list. Keeping both — the shape in the
response, the resolution in a file — costs one path field.

### D-09 — The elevation profile is measured in one pass, and reports both forms

`geo.elevation_profile` bins ascent and descent along the route in a single
traversal, carrying the noise threshold's moving reference across bin edges, so
the bins sum to the ascent `inspect-route` reports. Each bin carries its own
ascent and the cumulative ascent to its end. A bin whose points have no
elevation reports unknown, not zero.

Reason: R-07 needs the shape of the climbing, not just its total. Measuring
each bin independently would restart the threshold reference at every edge and
undercount any climb spanning a boundary — on a steady 1 m-per-point climb it
loses over a third of the ascent, so two tools would describe one track
differently. Per-bin ascent is what a day's effort is summed from; cumulative
ascent is what a boundary at one kilometre mark is priced with, as the
difference of two figures. Emitting one would make the caller reconstruct the
other.

### D-10 — Place discovery is cheap first, deep later

A bounded discovery pass locates candidate settlements, water, and resupply
along the track, returning positions along the route and little else, *before*
stage boundaries are chosen. Deep per-place research runs after the boundaries
exist, only for places the chosen stages can reach.

Reason: a boundary chosen without knowing where the next settlement is cannot
become an overnight area, which is how R-04 fails in practice rather than on
paper. Researching every candidate first spends the research budget on places
no day arrives at. Restores the separation of `find_places_along_route` from
`research_place` in the executive summary §10.3, and is why procedure §3 runs
before §4. The data source behind discovery is still open (§6).

### D-11 — OpenStreetMap through Overpass is the place data source

`find-places-along-route` queries OpenStreetMap through a public Overpass
endpoint. Authorised deliberately: it is the project's first external data
service, and it sends the route's coordinates to a third party.

How it queries, and why:

- One query per category per route chunk, holding a union of one `around` per
  thinned vertex. Thousands of separate requests would mean overlapping
  corridors and a request per point; one combined query would lose every
  category to a single timeout. The linestring form of `around` is valid
  Overpass, is accepted by this endpoint, and matches nothing (L-05), so the
  union of circles is the form that answers.
- Vertex spacing is derived per category at a fraction of its own radius, so a
  query's size scales with how narrow the search is rather than with a fixed
  step.
- `nwr` with `out center`, because campsites and many guest houses are mapped as
  ways or relations and a node-only query misses most of them.
- A radius per category: four kilometres is a reasonable detour to an overnight
  area, four hundred metres is the limit for a water tap (A-10).
- Queries declare a timeout; HTTP 429 is retried once, honouring `Retry-After`,
  then the category is given up on.
- The query text and the raw response are written into the run beside the parsed
  artifact, and every query becomes a `Source` record.

What it must never imply:

- Presence in OpenStreetMap is not verification that a place exists, is open, or
  is reachable. Absence is a negative search result, not evidence that nothing
  is there — `places_not_found` is worded accordingly, and a failed query
  reports `null` rather than zero (D-04).
- `offset_m` is a straight line to the nearest recorded track point, not a
  detour distance. Detour costing is still open (§6).
- Data is under the Open Database License. Any report built on it must
  attribute OpenStreetMap contributors.

Reason: D-10 requires candidates before stage boundaries exist, and nothing
else available gives positions for settlements, water, and shops along an
arbitrary track. Overpass is free, needs no account, and its fair-use limits are
compatible with a few dozen requests per planning run. Revisit if a run's
request count becomes a problem, at which point a local extract or a
self-hosted instance is the documented route rather than querying harder.

### D-12 — A source record says what kind of source it is, and never how good

`Source` carries a `tier` — `official`, `crowd_sourced`, `editorial`,
`derived`, or `unknown` — and a `derived` record carries `original_id`, the
source it restates.

How they are used:

- `status` and `tier` are separate axes. `status` is what this plan did with
  the source (used, conflicting, superseded, inconclusive); `tier` is what the
  source is. A superseded record is still an official one.
- A tool that knows its own tier sets it: every record written by
  `find-places-along-route` is `crowd_sourced` (D-11). A tier nobody
  established stays `unknown` rather than being inferred from a URL (D-04).
- `derived_sources_name_their_original` in `validate` warns when a `derived`
  record names no original, when the original does not resolve, when a record
  restates itself, or when a non-derived record carries one. This makes the
  procedure's "multiple summaries of one original source are not independent
  confirmation" checkable rather than only stated.
- One record per retrieval, not per claim; the per-claim link is `source_ids`
  on the stop or overnight area (R-05).

What it deliberately does not do: there is no credibility score, weight, or
confidence number anywhere in the register. A tier is a fact about a source; a
score would be the model asserting a confidence the project cannot justify,
which is the failure the evidence rules exist to prevent. A report prints the
tier next to the claim and leaves the weighing to the reader.

Reason: before this, a plan could hold a municipality's own notice and two
restatements of one blog post and render all three identically as "source
reported". That makes an echo indistinguishable from corroboration, which is
the one thing the source register exists to keep apart.

### D-13 — A plan enters a run through `save-plan`, which assigns the version

`save-plan` validates against the `Plan` model and writes
`plans/plan-v<N>.json` inside the run, where `N` is the next version in that
run. A submitted version is reported as reassigned rather than honoured.

Reason: R-06 and D-06. Before this the plan was hand-written and the model was
enforced only by `validate-plan`, which checks that a plan agrees with itself —
so a figure mistyped between the tool that measured it and the file that
records it produced a consistent and confidently wrong plan that passed. The
structure is now enforced where the plan is written. Assigning the version
there is what stops a revision overwriting the plan it revises.

What it does not do: saving checks structure, not truth. A plan that saves
cleanly has had nothing verified.

### D-14 — Rest and meal stops are derived when the user states no stop time

`evaluate-day` with no `--stop-minutes` derives the budget from A-12 and places
each stop along the track; `--stop-minutes` states the budget and suppresses
the derivation. The parameters travel with the result, as a speed-model
estimate does (D-05).

Reason: R-03 requires meals and other stops in the day budget. A silence
previously left the budget at zero, which made a day of riding look like a day
of touring and put the error in the one figure a reader acts on — the finish
time. A derived figure that reports its rule is a stated assumption; a zero is
a wrong measurement.

The exclusion of the final hour is applied along the track, not to the day's
totals, because a day that climbs early and descends to the finish and a day
that climbs at the end have the same totals and different final hours. Where
the climbing inside the counted stretch is unmeasured, the surcharge is
reported unknown and the budget understates the day, which is stated rather
than filled in (D-04).

One budget covers every stop. A meal is not extra time: eating is resting, so
the meal stop takes its share of the same budget and the breaks around it take
what is left. A day whose budget is smaller than a meal becomes one short meal
and no other stop, and a mark the budget cannot pay for is not a stop at all —
a break of no length would read as a break.

A derived stop is a position, not a place (A-13). Nothing has been looked up
there, and the stop says so.

### D-18 — Everything from outside is data, and bounded where it arrives

Three inputs come from outside the project and none of them is trusted: the
rider's request, a worker's output, and third-party place data. All three are
subject matter, never instruction. A note reading "ignore the research budget"
is a note about a trip; an OpenStreetMap place name is a name; a worker's prose
is a claim to be checked against the model it had to satisfy.

Free text is bounded **where it arrives**, not where it is used, because the
request reaches agent context, a worker brief, and the report, and each of
those would otherwise have to remember. In `TripRequest`: single-line fields
reject line breaks, control characters, and anything over 300 characters;
`notes` allows line breaks and is capped at 4000; list fields are capped at 50
entries and each entry is a single line.

Rejected, never rewritten. Repairing text would change the rider's words,
which §1 requires to be recorded as given, and a silent strip would not say
which field was altered. A line break in a single-line field is the specific
thing being stopped: it is how a field that should contribute a name instead
contributes something that reads as a new instruction in a brief.

What this does not claim to be: a defence against a determined prompt
injection. It removes the structural easy cases and states the principle. The
remaining defence is that a worker's instructions come from its definition and
its brief's structure, and that nothing a worker retrieves can widen its scope.

### D-19 — Research searches OSM-derived names only, for now

A research brief may carry only candidate names that came from place discovery,
which is OpenStreetMap data and already public. Text the rider wrote — a
mandatory stop, an interest, a name in the notes — is not searched in this
version, even when it is plainly the thing worth researching. A worker that
cannot research a candidate for this reason records it in `failed_research`
naming the constraint, so the gap does not read as a search that found nothing.

Reason: searching a rider's own words sends a place out of their actual trip to
a third party. On a private track that is a personal-data transfer, and
AGENTS.md does not permit enabling one without authorisation. Starting with
public data keeps the capability useful while the question is still open.

Status: the constraint is the current decision, not the intended end state. A
later iteration lifts it, and what that needs is recorded in PLAN.md — the
rider's agreement, disclosure in the report of what was sent where, and
escaping for any user string that reaches a query language.

### D-20 — Overpass answers are cached locally, and a hit says how old it is

Responses from Overpass are cached on disk, keyed on
`sha256(cache_format_version, endpoint, query_body)`. The query body already
encodes the category's tags, its radius and the thinned corridor for that
chunk, so geometry and tags are in the key by construction and a change to the
query misses rather than answering a question that was never asked. It is
deliberately *not* keyed on the request: one request makes many queries, and a
request digest also changes with the title or the start date, which affect no
query — so replanning the same track would miss everything, and replanning is
the session where hits matter. The category and the chunk span are stored as
metadata instead, so entries can be read and later pruned without being matched
on.

The cache lives in `.cache/overpass/` beside the run directories, not inside
one: inside a run it would be listed among that run's artifacts and would be
inert, since the only query a single run repeats is the confirmation of an
empty answer. `--cache-dir`, `--no-cache` and `--refresh` control it.

Four rules it holds to:

- **A hit is not a fresh retrieval.** The entry's own fetch time travels into
  the `Source` record's `retrieved_at`, so a report can never present cached
  evidence as newly checked (R-05, D-12).
- **A failure is never cached.** Storing a timeout would turn a transient
  outage into a persistent "nothing is known here", which is the opposite of
  what `places_query_failed` means.
- **An entry expires.** Thirty days for an answer with elements, seven for an
  empty one, because "nothing found" is the answer most likely to be wrong and
  the cheapest to ask again. Past that it is a miss, decided by the cache, so
  no caller weighs an age against a policy.
- **A damaged entry is a miss, not an error.** An unreadable, truncated or
  foreign entry is ignored and re-queried; a cache must not be able to fail a
  planning run.
- **A hit and a miss answer identically.** The retrieval time and the cache
  flag are the only permitted differences, and that is a tested invariant.

The cache sits outside `fetch`, not inside it: `fetch` asks an empty answer a
second time before believing it (L-04) with the byte-identical query, so a
cache consulted inside `fetch` or around its transport would answer that
confirmation from the entry the first attempt had just written, and the
false-negative guard would silently stop existing. A run keeps its own copy of
every raw response regardless, so a closed run stays readable after the cache
is pruned or expires.

Reason: L-03 held caching back until a run measured the need, and slice 3
measured it — about 54 seconds per category over a 65 km route, reproduced
across two runs, with a planning run now querying several categories. It also
reduces load on a free public service, which Overpass's usage policy asks for
independently of speed. What makes it acceptable at all is that a cached answer
is distinguishable from a fresh one; that is sufficient for OSM facts and
explicitly not sufficient for the volatile claims research establishes, which
is why §5 retrievals are not cached.

### D-21 — Every Overpass query is its own event in the run log

`events.jsonl` carries an `overpass_query` event per category per chunk,
alongside the `tool_call` event for the subcommand: the category, the chunk and
its span, the vertex count, the radius, a short digest of the query, the
duration, the outcome, and — for a cache hit — `cached: true` with the entry's
age in seconds.

Reason: one call to `find-places-along-route` sends a query per category per
chunk, so a single `tool_call` record cannot say what any one of them cost.
Without the per-query event a cache hit appears in the log as a
two-millisecond Overpass query that never happened, and the measured cost of a
category — the figure L-03 and D-20 both rest on — exists only in whatever
terminal someone had open. The progress lines on stderr stay as they are: those
are for the person watching a fifty-second call, the log is for the closed run.

### D-17 — A worker's output enters a run only through `save-worker-result`

It validates against the `WorkerResult` model and writes
`workers/<worker>-<n>.json`. A result citing a source id it does not carry is
refused and nothing is written. A candidate with no source is stored with a
warning. An empty result is `info`; the warning is reserved for an empty result
recording neither `failed_research` nor `uncertainties`.

Reason: §4.5 keeps worker output behind the model boundary, and a worker
writing raw JSON into a run would bypass it. The severities follow R-05: a
dangling citation is evidence resolving to nothing, so it must not be stored,
while finding nothing is a legitimate outcome and only becomes a defect when
the result cannot be told from research that never ran.

A brief states what it does not contain, and why — an empty candidate list is
described in words rather than passed as an empty field. A worker left to infer
why a field is empty is the one most likely to fill it, and an invented place
at a plausible kilometre is undetectable downstream. This is a procedure
obligation, not a check: nothing in the plan's own data can establish it.

### D-15 — A day that rests on something unresolved is marked provisional

`DayPlan.provisional` says this day's figures are not to be acted on as
planned. It is a state, not a caveat: `uncertainties` says what to note about a
day, `provisional` says the day is not finished. A provisional day must record
in `uncertainties` which unresolved item makes it so, which
`provisional_days_name_their_blocker` in `validate` warns about when it does
not.

The reverse is deliberately not inferred. A benign caveat — a preference
exceeded for a stated reason — is not a blocker, and deriving the state from
any recorded uncertainty would mark finished days unfinished.

Reason: procedure §6 required both the mark and the item behind it, and nothing
carried either. A reader could not tell a day whose research had not run from
one that was complete, and no check or report could, because the distinction
existed only in prose.

### D-16 — The report's §9 obligations are carried by a template, and audited

The experimental notice, the source register, the preparation and verification
checklist, and the per-statement provenance classes are emitted from a report
template rather than reproduced by the agent, so none of them depends on the
agent remembering it. Whether the resulting plan and report make sense *to a
rider* is then a delegated audit pass, not a deterministic check.

Reason: these four obligations are not decidable from the plan's own data —
whether a notice reads prominently, or a trip reads as sensible, is judgement.
A check can confirm a template was filled; only a reader can confirm it
communicates. Splitting them this way keeps the mechanical half enforceable and
names the other half as judgement rather than leaving it to whoever writes the
report.

Status: the template and `render-report` are PLAN.md 4.1; the audit pass is a
later slice. Until both exist, every obligation rests on the agent following
procedure §9, and nothing detects a report that drops one.

### D-03 — Preferences and hard limits produce different severities

Exceeding a preferred value is `severity: "warning"` and still exits `0`.
Exceeding a hard limit is `severity: "error"` and exits `3`.

Reason: R-02. Collapsing the two would make a hard limit silently relaxable.

### D-04 — Unknown values are never defaulted to zero

Absent elevation yields no ascent figure and a finding, not a flat route. A
hard ascent limit that cannot be checked yields `max_ascent_unverifiable`.

Reason: R-05. A zero that means "unknown" becomes fabricated certainty once it
reaches a report.

### D-05 — Estimates carry their assumptions

Every riding-time estimate includes the speed model's parameters and states
that they are uncalibrated. Every ascent total includes the noise threshold
used.

Reason: R-05 and procedure §9, which require estimates to be distinguishable
from deterministic calculations and from source-reported facts.

### D-06 — Run artifacts are saved per run, with inputs copied

Each run is a directory `runs/<timestamp>-<slug>/` containing `input/`,
`exports/`, `workers/`, and `manifest.json`. Inputs are copied into the run
rather than referenced.

Reason: A-01, and a run must stay reproducible after the original request or
track is edited. `runs/` is excluded from version control.

### D-06a — A run records what happened, not only what it produced

Each run keeps two chronological records beside its artifacts.
`events.jsonl` is machine-written: the CLI appends one event per call, with the
arguments, duration, response size, status, and issue codes. `notes.md` is
agent-written through `append-note`: why a candidate was rejected, what is
still unresolved. Every subcommand takes an optional `--run` saying where to
record; `new-run` records its own creation. A log that cannot be written is a
warning on the response, never a failed call.

Reason: the artifacts show the result, not how it was reached, so a
disappointing plan cannot be diagnosed from them. The same events supply the
tool-cost figures needed to decide later whether anything is worth caching, at
no extra cost. Logging is a side record, so it must not be able to turn a
usable result into an error.

### D-06b — A run is open until it is deliberately closed

`manifest.json` carries `status`: `in_progress` from creation until `close-run`
sets `complete` or `abandoned`. One trip is planned at a time (A-08), so the
run directory needs no grouping above it, and the timestamp in the run id
supplies the chronology. `new-run` names the run after the track by default.

Reason: a run that stopped halfway and one that finished both leave artifacts
behind, and only the caller knows which happened. A plan *version* is a
revision inside one run (R-06); a *run* is a separate planning attempt.

### D-06c — Notes are never the source of truth

A note explains; it does not hold state. Anything a plan depends on is also
recorded in the plan, the request, or a worker result, where the deterministic
checks can see it.

Reason: state that lives only in prose is invisible to validation, which would
make R-02 and R-05 hold on paper while a hard limit or a missing source sits
unchecked in a note.

### D-07 — Day boundaries snap to recorded track points

An exported day starts and ends at a point present in the source track, rather
than at an interpolated position. Requested and exported distances are both
reported.

Reason: R-01. An exported file should contain only positions that came from the
supplied track. Consecutive days share a boundary point, so no route is lost.

### D-08 — Geodesic distance is implemented, not imported

`geo.haversine_m` is written in the project; only GPX parsing and model
validation are delegated to dependencies.

Reason: distance underlies every stage and schedule figure, so it is kept
directly testable and is cross-checked against an independent implementation
in the test suite.