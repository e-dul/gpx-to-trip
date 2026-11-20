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
A suggestion names the area and its position along the route, its effect on
the stages before and after it, any deviation from the track, the services
found near it, why it was chosen, the alternative areas and their trade-offs,
and its sources and open questions (from the original proposal's §5.1,
docs/plan/history.md).

### R-05 — Preserve evidence
Link material researched claims to source records.
Keep conflicting, inconclusive, and unsuccessful research visible.

### R-06 — Preserve accepted decisions during corrections
Create a new plan version for material changes.
Keep locked decisions unless the user approves changing them; `save-request`
refuses a version that drops one without the rider's release (D-72).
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

### 4.1 The deterministic layer

The deterministic layer is the Python package `gpx_to_trip`. It has no
dependency on an LLM, an agent harness, or a model provider, which is what
keeps the constraints above enforceable.

Its modules depend in one direction only, and network access is confined to
the one module that retrieves place data. Which modules exist and what each
owns is docs/development.md § The package; this document constrains the shape
rather than recording it, because a list of modules drifts without anything
failing.

### 4.2 Dependencies

Dependencies are kept few so that the calculation layer stays inspectable, and
a figure the plan rests on is not imported. Two consequences bind:

- A calculation a plan's figures rest on is implemented here rather than taken
  from a library, so it is directly testable and can be cross-checked against
  an independent implementation (D-08).
- A dependency is justified by what would otherwise have to be written and
  trusted, not by convenience. What is installed, and why each one is there,
  is docs/development.md § Dependencies; the versions are pinned in `uv.lock`,
  which is committed.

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

Workers run concurrently because delegating twice does that; nothing schedules them.

### 4.5 Implementation boundaries

- Do not build a custom agent loop for the initial demonstration.
- Do not introduce an Agent SDK application or LangGraph initially.
- Keep core Python logic and artifact formats independent of Claude.
- Keep Claude-specific entry points, worker definitions, and configuration in
  `.claude/`.
- Keep shared product procedures outside harness-specific configuration.
- Avoid duplicate copies of workflow instructions. Which document a given rule
  belongs in, and how one cites another instead of restating it, is
  docs/documentation.md.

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
| A-02 | Attractions and logistics can be researched by separate workers. | **Held** — slice 6's run was its test: the topics shared no input, neither read the other's output, the two results merged without contradiction, and each spent its own quota (12 of 12, 4 of 5). | Repeated coordination problems reduce result quality. |
| A-03 | The track stays within one time zone, and every time is the route's local time. Assumed rather than checked: nothing derives a zone from a coordinate, so a planner does not plan around the possibility (procedure §1). The zone is named by `TripRequest.time_zone`, an IANA name assumed from the route's country unless the rider names it (D-75). | Demo constraint | A real route crosses a boundary, which this version plans as though it did not. Cross-time-zone support is a later-version feature (docs/plan/future.md, V1.1). |
| A-05 | Riding time can be estimated from distance and ascent using uncalibrated parameters: 16 km/h on the flat, plus one hour per 1000 m of ascent. | Provisional | Real rides provide actual times, or input tracks carry point timestamps. |
| A-05a | A speed the rider states is their average over their own terrain and already contains what their climbing costs them, so it replaces A-05's parameters rather than calibrating them: the riding time is the distance at that average and the ascent carries no penalty on top. | Provisional, decided 2026-11-09 | A rider's stated average turns out to be a flat-ground figure, or a day's climbing is so unlike the terrain behind the average that the estimate misleads. |
| A-06 | Elevation change below 3 m is GPS noise rather than ascent. | Provisional | Ascent totals disagree materially with a trusted source for the same track. |
| A-07 | Claude Code provides sufficient runtime capabilities for the first multi-agent demonstration. | Provisional | A required behavior cannot be implemented reliably with the available tools and configuration. |
| A-08 | One trip is planned at a time, so runs need no grouping above the run directory. | Provisional | Two trips are planned in parallel, or runs for different tracks become hard to tell apart. |
| A-09 | One-kilometre profile bins in the artifact, and twelve coarse bins in the response, are enough to choose stage boundaries. | Provisional | A real route's boundary falls where the response's resolution cannot see the climb. |
| A-10 | The per-category search radii (4 km overnight, 400 m water, 1.2 km food, 1.5 km supplies and settlements, 2.5 km attractions and natural features, 600 m rest and toilets) select the right candidates, and 250 m query vertices describe the corridor closely enough. | Provisional | A real route is read against a map and the radii bring in the wrong places, or a hairpin loses a place to corner-cutting in the thinned line. |
| A-11 | A request without a start date plans for a trip starting tomorrow, labelled as an assumption. | Provisional | A user plans a trip far enough ahead that the default misleads, or anything other than the day dates depends on the date. |
| A-12 | Where the user states no stop time, a day's break budget is ten minutes per hour ridden plus five minutes per 200 m climbed, measured over everything but the final hour of riding, whose climbing is excluded with it, and over no time spent off the bike before or after the ride (D-39). A stop falls at each hour mark; the one at every second hour is the meal, which takes 30 minutes **beside** the budget, and the budget spreads over the other breaks (amended 2026-11-19, slice 8d decision 1: a meal served out of the budget turned a rider's "5 min per hour" into 3-minute breaks). The rider's `rest_minutes_per_hour` and `rest_minutes_per_climb_step` replace the ten and the five, and `meal_minutes` the meal's 30, each where stated (D-54; the meal's amended 2026-11-20); a stated meal under the floor stands and is reported; one left unstated stays A-12's. **The budget is the floor** of the day's breaks: the rule's rest and resupply stops and the rider's own on the ride, a visit included, against the budget computed before the merge (D-85); a shortfall beyond the rounding, or a rider's meal under the 20-minute meal floor, is `stop_time_below_effort_floor` (warning), a proposal for §4.1 that places nothing (slice 8d decision 1, L-11). `schedule.evaluate_day`'s `stop_minutes` still replaces the whole derivation for a caller outside the request (D-14); `propose-stages` never passes it. A default day is longer by its meals' minutes than before the amendment, which the closing run of slice 8d re-checks. | Provisional | A real ride shows the budget is wrong in either direction, or a rider states their own pattern. |
| A-17 | One run's research is capped at 40 retrievals across all workers, which is a development-stage guard rather than a measured figure: slice 4 spent 21 across two purposes. The cap and the per-worker quotas inside it are the `RESEARCH_BUDGETS` figures in `src/gpx_to_trip/models.py`, which is where a change to either is made (D-36). | Provisional | A run is cut off with claims a rider needed, or a cap is never approached across several routes and the figure is measuring nothing. |
| A-18 | An area break runs a quarter of an hour of riding either side of the riding-time mark that placed it, clipped to the day, and offers every candidate inside it, within the category radius discovery searched, the best three by D-87's weight named as options (amended 2026-11-19, D-86: the reach budget's offset term is gone). The same window bounds where a named break may settle and a lower mark folds (D-85, D-86). Breaks fall an hour apart (A-12), so the stretches of neighbouring breaks never share a candidate; at A-05's 16 km/h it is about 4 km either way. The figure is `AREA_STRETCH_H` in `src/gpx_to_trip/schedule.py` (D-58), which is also the window of the merge of marks (D-85). | Provisional | A rider handed an area break finds the options too far apart to be one decision, or too few to be a choice, on a route other than the one it was reasoned on (docs/plan/slice-9.md). |
| A-19 | A candidate's weight is per purpose, on a base of 1.0. **Kind**, by what the place is: for a break, a viewpoint +1.25, a historic sight +1.0, another attraction +0.75, food +0.25; for a meal, food +1.0; for a resupply, a shop +1.0, food +0.5; for a visit, a viewpoint +1.25, a historic sight +1.0, an attraction or museum +0.75. **Comfort**, for a break alone: roofed +0.5, seating +0.25. **Everywhere**: named +0.5, documented +0.25, contactable +0.25, researched +0.5, the rider's `interest_categories` +0.5, the stop's own `prefer` (a break rhythm's, or supplies for a break holding the resupply) +0.75, mapped shut on arrival −0.5. A minor kind (D-78) earns no kind, priority or preference term. **A stop's `prefer` speaks for it** (amended 2026-11-20, 0.16.0, slice 8d closing run 1): a stop with a `prefer` takes no priority term, and a break preferring supplies prices a shop at the resupply's +1.0. Case 6 ("snack breaks … at shops", the km 72.5 shop over Pałac 932 m off) fixes it; with `prefer: [supplies, attraction]` the palace stays the pick. Figures in `src/gpx_to_trip/weights.py` (D-87). Fitted against the five rider corrections slice 8d recorded on both example routes (`tests/fixtures/places/weight-cases.json`): each passes, case 1 with Fort Ostróg on the track ahead of the viaduct the rider took, tied second — both sights, the shelter rejected (owner, 2026-11-19). | Provisional | A rider overrules a pick the weights make on a third route, or slice 9's labelled set (docs/plan/slice-9.md) shows the five cases were reproduced by weights that still choose badly. |
| A-20 | A stretch between two of a day's stops lists at most three backups, food and supplies together, nearest by detour first, and counts every one it holds past that (`BACKUPS_PER_STRETCH`, `stops.py`; D-88). Three for A-18's reason: a choice, not a search result. A stretch whose backups hold one option or none is where the day turns on a service. | Provisional, a starting figure (slice 8d task 7, 2026-11-19) | The closing run's rider finds the three nearest are one village's and wants them spread along the stretch, or wants food and supplies listed apart. |
| A-16 | A stretch is dense enough to spend an allowance in when a run of kilometres carries at least twice the route's own mean count per occupied kilometre for the category, extended outward while kilometres stay at or above that mean, and the run holds enough candidates to fill the allowance at ten minutes each. | Provisional | A route is read against a map and the rule promotes a stretch nobody would stop in, or passes over one they would; or candidate ranking makes the weights worth more than the counts. |

A-05 is not a tuning detail. The example tracks carry no point timestamps, so
riding time cannot be measured from a track and must be modelled. Every
estimate therefore reports the parameters that produced it, and R-03's
"estimated riding time" rests entirely on this assumption.

## 6. Open questions

- Which routing method will calculate detour costs? **Answered on 2026-11-10,
  in D-49: none.** A detour is twice the straight-line offset, out and back,
  which is the figure the placement step already costs a stop's reach with. No
  routing is introduced, so nothing blocks `propose-stages` any more.
- What may a day's stop time contain? **Answered, in D-38, D-39, D-40 and
  D-41, and closed with slice 6a (docs/plan/history.md)'s run.** A derived budget takes a
  named addition beside it rather than being restated as stated (D-38); a stop
  with no riding on one side of it is time off the bike at one end of the day,
  outside the limit on the day the rider rides and inside the time the rider
  spends (D-39), decided together with A-12's exclusion of the final riding
  hour; every stop of a day is placed in one step against the position, the
  reach cost and the candidate weight, the weight reading the hours the run
  already holds at the hour the rider arrives (D-40); and a citation resolves
  in the result or in the run's own discovery register (D-41).

  **One part of it is deliberately still open:** the cheap stop. Nothing can
  offer a two-minute stop at something on the way past, which is neither a rest
  nor a visit. Its note is under *A two-minute stop is a different kind of
  offer* in docs/plan/future.md. Its deterministic half is built, the
  ranking's pass-by list (D-78); whether and how it reaches the rider is open
  in that note (D-90 deferred a zero-minute stop as a kind of its own).
- Is a settlement a discovered category, and is it the unit a stop's decision
  is stated in? **Answered on 2026-11-18, in D-83 and D-84 (slice 8b).** It is a
  category, `settlement`, and a label rather than an object: a window, an area
  break or a stop is called by the settlements its span holds or its nearest
  node, with no membership radius, no reach point and no reach cost of its
  own. A stop stated over a settlement is procedure §6's *time in the area*
  rule with a name on the area, so the duration does not grow with the town
  and no hours check applies; a rider's line names a town in a field of its
  own. Mapped presence is still not availability (D-11, D-29, L-08).
- Is the derived stop budget (A-12) right, and in what terms should a rider
  override it? A rider's stated minutes per hour and per 200 m climbed
  (`rider.rest_minutes_per_hour`, `rider.rest_minutes_per_climb_step`) tune it,
  and the meal sits beside the budget (A-12, amended 2026-11-19); a rhythm and
  a floor check come with slice 8d. No ride data supports or contradicts
  the parameters. The rider's own framing is that the budget is a reasonable
  minimum for an average person, which they would normally raise — so the
  *direction* of an override is part of this question and not only its terms,
  and a day's stop time exceeding what the rule derived is the expected case
  rather than a finding. L-11 in docs/trip-planning/lessons.md is the
  observation behind it; D-85 built the floor.
- Where does a constraint's position live? How later input reaches the
  request record is D-42's: another version. What a version cannot carry is
  where a constraint applies — the position §3.1 establishes for a named stop,
  the stretch a mid-run limit covers — because `TripRequest` holds values, not
  positions along the track.
- How does a rider narrow a run in a form a check can read? A rider who wants
  only one category researched has nowhere to say so: `interests` is free text
  with no relation to the category names, so a deliberately narrow run and a
  run that skipped the work are the same record (D-28).

Settled since this list was written: which place data source backs the
discovery pass (D-11); what a check may say about what a plan left out, which
is almost nothing, the omission being made legible in fields and judged above
the code (D-28); and what research is required, which is a bar per claim type
and a cap on cost rather than a quota (D-29).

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

Refer to docs/plan/future.md for future-version priorities.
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

### D-02e — A projection reads one figure out of a response; the envelope is unchanged

Every subcommand takes `--field <path>`, repeatable, which narrows the
response's `data` to the paths named and leaves `status`, `command`, `message`
and `issues` as they were. A path is relative to `data`, dotted, with list
indexes as steps; one that does not resolve is a usage error (`field_unknown`),
never a null. The projection is read-only: it is applied after the call is
recorded, so a run's event log holds the call and not one reader's view of it.
The option is registered once for every subcommand rather than declared per
command, because it is a property of the envelope and not of any command's
arguments.

Reason: a reader needing three figures out of a 6.4 kB response had to
reprocess it with a throwaway script, at nearly every step of a run
(pass 1 (docs/plan/history.md) § *Reading a tool response requires reprocessing it*), and
the one figure estimated by hand instead of read was the one published wrong
(pass 2 (docs/plan/history.md) § *The report published a wrong arrival time*). D-02's
envelope is right and is not changed by this: the projection is a view over the
same response, not a second shape, which is why it cannot drop `issues` and why
it is not a response-detail mode of the kind D-02b refuses. A narrower default
was considered and rejected by measurement — in that 6.4 kB response nothing is
padding, and carrying less by default would delete the derivation D-02c keeps.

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
`research_place` in the original proposal's tool list (§10.3,
docs/plan/history.md), and is why procedure §3 runs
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
- Vertex spacing is derived per category from its own radius, so a query's
  size scales with how narrow the search is rather than with a fixed step: the
  query floor's margin for a small radius, which covers it on any track shape,
  and 0.75 of the radius otherwise (D-52).
- Tag values are matched exactly, one statement per value, never by regex
  (D-51); a request holds at most the statement budget (D-24).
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

Every day's budget is derived from A-12 and each stop placed along the track;
a rider's stated minutes per hour (`rider.rest_minutes_per_hour`) replaces
A-12's hourly figure, and a stated figure per 200 m climbed
(`rider.rest_minutes_per_climb_step`) its climbing one, leaving the rest of the
derivation standing. The parameters travel with the result, as a speed-model
estimate does (D-05).

Reason: R-03 requires meals and other stops in the day budget. Left silent,
the budget is zero, which makes a day of riding look like a day of touring and
puts the error in the one figure a reader acts on — the finish time. A derived figure that reports its rule is a stated assumption; a zero is
a wrong measurement.

The exclusion of the final hour is applied along the track, not to the day's
totals, because a day that climbs early and descends to the finish and a day
that climbs at the end have the same totals and different final hours. Where
the climbing inside the counted stretch is unmeasured, the surcharge is
reported unknown and the budget understates the day, which is stated rather
than filled in (D-04).

**The budget is the breaks'; the meal sits beside it** (amended 2026-11-19,
slice 8d decision 1). Until then one budget covered every stop and the meal
was served out of it first, on the reasoning that eating is resting; a rider's
"5 min per hour" then became two 3-minute breaks, because a rider giving a
rate per hour means breaks. Every meal mark takes the rest model's meal
minutes, and the budget spreads over the rest marks. A mark the budget cannot
pay for is not a stop at all — a break of no length would read as a break. Time the rule does not derive is
not folded into that budget either: it is named beside it (D-38).

A derived stop is a position, not a place. Before anything is searched, nothing
has been looked up there and the stop says so. Once a run has searched, it
either takes a place in reach of that position or records what was searched for
and not found; the sentence about nothing being known stops being available
either way (D-25).

### D-40 — One step places every stop, against the position, the cost and the weight

A day's stops are placed in one call, by one module, against the same three
criteria whatever placed them: the position (the riding-time mark the rule
derived, or the position a decision stated), the detour to the candidate in
minutes (D-86), and what the candidate is worth (D-87), the research
component included.

`stops.place_day_stops` is that step, wherever placement runs: it takes the
day's legs and their riding times as values, so every caller places by the
figures that budgeted the day. `propose-stages` calls it for every variant day
(D-58) and `adjust-variant` for the adjusted one (D-60), never a second
placement. It resolves the day's rule-placed positions as D-25 already
describes, and it also places the stops a decision named — a rider's resolved
stop, a place §6 settled a break to. Every stop it places carries a
`StopPlacement`: the position it was placed from, the reach cost, the budget,
whether the cost is inside it, the weighted cost the choice was made on, the
weight with its components, and how many candidates were in reach. So the plan
holds the figures rather than prose a reader has to parse, and the arithmetic
happens once. Its `placed_by` names what placed the stop — `rhythm` or
`effort`, the rule (D-85), or `decision` — and a rule stop that took no place
carries one too, its place's figures unknown, so which rule placed it is read
from the stop either way (amended 2026-11-19, slice 8d; a plan saved before
then says `rule`, read as `effort`).

**A decision is reported, not re-ranked.** For a rule-placed stop the cost and
the weight *choose* the place: the smallest weighted cost inside the budget.
For a decided one they are computed about a place the decision already named,
and `candidates_in_reach` is unknown because nothing was ranked. A cost over
the budget is `decided_stop_beyond_reach_budget` (warning) and the stop stands:
a worker can establish what no tag says, and a weight that overruled that would
make research worth less than a bench. The one correction the step makes is the
position — a decided stop takes the position of the place it names, with the
stated one kept in the placement and `decided_stop_moved_to_its_place` (info)
where the two differ by more than D-07's 100 m.

**And the step reads the hours the run already holds.** A candidate's own
mapped `opening_hours`, read against the hour the rider reaches that position,
is one more component of the weight — `shut_on_arrival`, the only component
that subtracts (D-87). A mapped closure at that hour orders the candidate
behind an open one inside the same budget and buys or loses no reach, like
every other weight. The arrival is derived from the day's own figures: the
riding start, the riding hours the stop falls after, and the stops before it
whose minutes the rider has already spent. Those earlier breaks are not
optional: reading the riding time alone put a stop at the end of the slice-6a
run's 64 km day at 13:52 rather than the 14:50 the rider gets there, which is a
different answer from the same mapped value. `--date` gives the step the ride
date, without which a value selecting by weekday or month cannot be read.

Three readings, and the asymmetry between them is the decision. **Unknown is
the normal case and is never a closure** (D-04): an absent value, a value using
part of the syntax the reader does not implement, a stop with no derived
arrival, or a weekday rule with no date — each is reported `unknown`, leaves
the candidate admissible, and weighs nothing either way. Only a value the
reader *does* read, saying the place is shut at that hour, carries the
component, and even then it stays a **lead**: `stop_place_mapped_shut_on_arrival`
(warning), and `claims_verified_or_leads` still says the stop is unverified.
The slice-6 run met a mapped `Apr-Oct` that was wrong about November, which is
why half a weight and a warning rather than a veto.

Every placed stop records the reading on its placement — the value, the moment
it was read at, the verdict, the rule that decided it and the reason — and its
note says so on every reading, including unknown. A note that mentions hours
only when they are inconvenient leaves a reader unable to tell a place checked
and open from one never checked. `validate-plan` then reports
`stop_hours_allow_the_arrival` off that record rather than reading the places
again, warning where a stop names a place the run's own data says is shut, and
counting the unknowns rather than passing silently over them. It is the one
check here that can be satisfied by a value being absent, which is why it says
how many were read.

The reader is `hours`, a module that depends on nothing: weekday and month
selectors, time ranges, `24/7` and `off`. Anything else — public holidays,
sunrise, week numbers, comments, fallback rules — makes the whole value
unreadable rather than partly believed, because a value half understood can
assert a closure it does not state.

**The join is the OSM reference**, read from the stop document's own
`osm_type` and `osm_id`, for the reason the research merge joins on it (D-37).
Those two fields are dropped on the way into the plan, like `after_h` and
`criterion`: they are the join, not a citation. A reference in `source_ids` is
still accepted behind them and is not where a decision should state one — the
slice-6a run put `osm-way-257204676` among a stop's citations and
`source_ids_resolve` failed the plan, correctly, because a place is not a
source record. A decided stop naming no
reference the run discovered has an unknown cost and an unknown weight —
`decided_stop_place_not_discovered` (info), with `unknown` saying why — never
zero and never "inside the budget". A place research established and discovery
never matched is a legitimate case (D-04).

Reason: the three criteria were in three places. The rule placed a position,
`match-stops` resolved it, and a researched visit was chosen by hand and
entered the day as a stop document nothing weighed — so the one stop in a day
most worth inspecting was the one stop carrying no figures, and the skill had
to tell the coordinator to apply the comparison itself. A choice is
inspectable when the figures it was made on travel with it.

### D-39 — A stop with no riding on one side of it is not a break in the day

The boundary is whether any riding follows the stop, not how far along the
route it is. A stop beyond the last metre of riding is an after-ride activity
and one before the first metre is a before-ride activity; both are done off the
bike with the bike parked, at one end of the day rather than during it.
`schedule.ride_position` is the one rule, read from the day's own span with a
100 m tolerance for D-07's snapping, and it is called by the day's load and by
`validate-plan` so that no two of them can classify a stop differently.

Where the time goes: `off_ride_time_h`, a figure of its own beside riding,
stops and buffer. It does not vanish — an activity outside the ride is still
time the rider spends, and it is inside `total_time_h` — but it is outside
`riding_day_h`, which is what `max_day_duration_h` bounds, because that limit
is a limit on the day the rider rides. The narrowing of that scope is never
silent: `day_limit_excludes_off_ride_time` (info) states it, and
`off_ride_time_passes_the_day_limit` (warning) fires where the riding day is
inside the limit and the rider's whole day is not.

No arrival time is lost with it. A before-ride activity pushes
`riding_start_time` and every arrival after it back by its own length, the
riding day ends at `finish_time`, and the rider is free at `day_end_time`. A
church closing at 16:30 bounds a visit whether its minutes sit inside the ride
or after it, and all three clock times are reported so that check has figures
to read.

Reason: the rest budget exists to break up riding, and there is no riding on
one side of these stops to break up. In the slice-5 run a 40-minute visit at
km 64.651 — the end of the track — spent the day's rest budget and competed
against a fortress at km 19.6 and an hour's wandering for the same 8 h limit.

A-12 is decided with this rather than after it. The rest rule already excludes
the final hour of riding from the budget it derives, for the same reason; this
is that thought carried to the edge, so the two are one rule read at two
scales. A derived break can therefore never be an off-ride activity, and
`derived_stop_outside_the_ride` (warning) says so out loud if one ever is —
if it fires, one of the two rules has moved.

Unknown stays unknown. A stop with no position, or a day whose own bounds are
not given, is `"unknown"` and its time stays in the stop budget, with
`stop_addition_position_unknown` naming it. A day that counts a break twice
reads as a long day; one that moved a visit out of its budget on a guess reads
as a short one, which is the worse failure (D-04).

### D-38 — A day's stop time is one budget plus named additions beside it

A day's stop time is a derived budget (D-14) and, beside it, one addition per
stop the rule does not derive. The budget's own assumptions are untouched —
counted hours, counted ascent, the excluded tail, the rounding — and each
addition sits beside them carrying its name, its minutes and what placed it.
The day's schedule reports the three figures separately: `stop_budget_minutes`,
`stop_addition_minutes`, and the `stop_time_h` they sum to.

Reason: D-05. Before this there were two modes and not three, so a day that
gained a researched visit had to restate its whole stop time as stated — the
slice-5 run passed 98 minutes for a figure 58 minutes of which A-12 derived,
and the saved day then read "stated by the caller" for all of it. Nothing was
retyped and no arithmetic was wrong; what was lost was the derivation, and no
check saw it because every check recomputes the budget from the plan's own
stops.

An addition is a request line the rider approved, with its minutes, resolved by
§3.1 into a stop candidate (D-60). `propose-stages` reads that one candidate for
both the addition and the decided stop it places, so the minutes are stated
once and read twice (D-02c), and the day's stop time covers the stops it holds
by construction. The addition says what placed it — the rider's line — and
one given no length counts as zero and says so.

What it does not decide: whether a stop with no riding after it belongs in the
riding day's budget at all. That is the other half of §6's question and is open.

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
later iteration lifts it, and what that needs is recorded in
docs/plan/engineering.md — the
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
across two runs, with a planning run now querying several categories. After the
endpoint change and D-51/D-52 the estimate is 3–45 s per category and about
90 s for a typical five-category pass (docs/plan/engineering.md § *Query
cost*): smaller, still once per track, and still worth not repeating. It also
reduces load on a free public service, which Overpass's usage policy asks for
independently of speed. What makes it acceptable at all is that a cached answer
is distinguishable from a fresh one; that is sufficient for OSM facts and
explicitly not sufficient for the volatile claims research establishes, which
is why §5 retrievals are not cached.

### D-21 — Every Overpass query is its own event in the run log

`events.jsonl` carries an `overpass_query` event per category per chunk,
alongside the `tool_call` event for the subcommand: the category, the chunk and
its span, the vertex count, the statement count, the radius, a short digest of
the query, the duration, the outcome, and — for a cache hit — `cached: true`
with the entry's age in seconds. A query refused under D-50 also carries the server's `remark`
and `rejected_elements`, the count it returned and the pass discarded.

Reason: one call to `find-places-along-route` sends a query per category per
chunk, so a single `tool_call` record cannot say what any one of them cost.
Without the per-query event a cache hit appears in the log as a
two-millisecond Overpass query that never happened, and the measured cost of a
category — the figure L-03 and D-20 both rest on — exists only in whatever
terminal someone had open. The progress lines on stderr stay as they are: those
are for the person watching a fifty-second call, the log is for the closed run.

### D-27 — An area is measured against the route's own density, not a fixed count

The density rule reads the route-bins table and finds the stretches dense
enough in one category to spend an allowance *in* rather than to visit one
place in; `propose-stages` lists them on each day it passes, with their
`peak_ratio` (D-58). A candidate stretch is a run of kilometres at or above a factor
(default 2.0) times the route's own mean count per **occupied** kilometre,
extended outward while kilometres stay at or above that mean. It is accepted
when it holds enough candidates to fill the allowance at an assumed ten minutes
each — six for an hour (A-16).

Four things it settles:

- **Relative to the route, not an absolute count.** A count per kilometre is a
  number nothing can justify, and a route's own candidates are the only scale it
  has. Measured over one 65 km route, factors of 2, 3 and 4 select exactly the
  same two town centres, so the factor is not load-bearing over that range —
  which is the property an absolute threshold cannot have.
- **A window, not a bin.** A cluster is a run of route a rider rides into. Two
  levels of one background figure give the core and its approach; on the
  measured route a bin threshold returned km 64–65 with 178 candidates where
  the window returns km 63–65 with 193.
- **The occupancy bound is in the unit of the decision.** Stating it as "enough
  to fill the allowance" rather than as a count is what rejects noise on a flat
  route: where the mean occupied kilometre holds 1.5, a kilometre holding 3
  clears twice the mean and fails the occupancy.
- **The allowance is an input.** How long a rider wants to wander is theirs to
  say; the density answers only whether the stretch can absorb it. Deriving a
  duration from the count would propose thirty hours for a town centre.

**The whole derivation is recorded, not only the selection.** The artifact
carries the background and the core threshold it implies, a scored row for
every bin -- count, per kilometre, per square kilometre, ratio to the
background, its role and its window -- and the stretches that cleared the core
and then failed the occupancy bound. A reader handed only the accepted windows
cannot check the rule without recomputing it, which is doing the work again
rather than reviewing it, and the same argument is why an unmatched stop
carries its whole search (D-25).

A known inconsistency, recorded rather than hidden: the background and the core
are a mean and a multiple of the **raw count per bin**, while every reported
figure is per kilometre. Where a route's bins are not all the same length -- a
final part-kilometre -- that bin's count enters both comparisons as though it
covered a full one. Computing both over per-kilometre densities is the fix and
would change A-16's wording.

The score is carried as a weight per kilometre and per square kilometre of the
corridor searched — the span by twice the radius, which is what makes two
categories comparable at all. Every weight is 1 for now; the sum keeps its
shape so that candidate ranking changes what the score says without a rewrite,
and `heritage`, `wikidata` and `wikipedia` are already kept tags, so a first
weight needs no research.

Weighting happens where an area is read, never in the bins table: that table is
per track and shared by every run over it (D-23), while a request's interests
are per request, so weights written into it would hand the next run someone
else's preferences.

Two things deliberately not done. Categories are not summed into one
"interestingness" figure: a bench and a museum both weighing 1 measures
*built-up*, not interesting, and if that figure is wanted it should be named for
what it measures. And an isolated essential — one shop in a thirty-kilometre
stretch — is not a density finding and no density rule will surface it, its
density being near zero. That is the service-gap machinery, and it belongs in a
day's uncertainties.

### D-35 — A report says what the run did, not what the code does

Two reports were written by the code's own shape rather than by what the run
found, and both misled a reader of slice 4's closed run.

**A gap in one category is not a gap in everything.** The day warned about
43.7 km with no water from km 19.7 to 63.4 while the rider passed 26 shops
within 300 m of the track at km 38.2, several with recorded opening hours,
because the finding never cross-referenced the other categories. So a reported
gap now carries `longest_gap_covered_by` — every other searched category with
candidates inside the stretch, its count, and the one of them nearest the
*track* — and `longest_gap_unknown_categories`, the categories whose own query
failed and are therefore unknown inside it rather than empty (D-04). The
warning says it in prose too, and where nothing covers the stretch it says
that instead of leaving the silence to be read as emptiness.

On the slice-4 route the water gap now reads: rest 235 (nearest km 32.6, on
the track), attraction 115, supplies 66 (nearest km 58.9 at 10 m off), food 30.
Every covering category is listed rather than the largest few, because a cap
by count is exactly what would drop the one that matters — food or supplies
for a gap in water.

The nearest candidate is the one nearest the track, not the one nearest a
point inside the gap: a gap has no reference position, and what a rider can
act on is how far off the route the closest of them is.

**Water's cover is its answer** (amended 2026-11-18, slice 8b decision 9).
Route 2 (`20261118T111127Z`) reported a 95.7 km water gap from its one water
place, a tap at km 0.5 mapped as out of order, while 52 supplies and 32 food
places stood inside it. Water is now one row of its own, `water` beside
`categories` in the pass and the response: `answered_from` the sources it was
answered from — `supplies`, `food`, and `water` points once fetched (D-84) —
the `longest_gap` over their union, `unknown_categories` for a source that
failed or was not searched, and `water_points`, the taps' status. The message
reads *Water: from supplies and food, longest gap 23.4 km, water points not
searched* on route 2. Water points keep their count and have no gap of their
own; `long_service_gap` for water is the row's. Which stretch the row leaves
thin enough to research `water_available` on is the agent's judgement
(procedure §5); a route with no shops is what a later trigger fetches water
points for.

**And the summary reaches the artifact, not only the response.** The slice-5
run exposed this: the pass's own places document carried radius, status and
found per category and no gap at all, while `events.jsonl` records an issue's code
without its detail — so a reader opening a closed run could see that
`long_service_gap` had fired and not what covered the stretch. The artifact now
carries the same per-category summary the response does, gaps included.
Recomputing it from the places is doing the work again rather than reading what
the run established, which is the argument that already keeps an unmatched
stop's whole search (D-25) and the density rule's rejected windows (D-27).

**A source register row is prose a rider can act on.** "OpenStreetMap food
data near the route" came from a format string while `CATEGORIES` already
carried a description of every category that nothing read. The row is now
built from it: *"Restaurants, cafes, bars, pubs and takeaways, within 1.2 km of
the route (OpenStreetMap)"*, and the `claim` from the same description, so the
OpenStreetMap rows read like the research rows beside them.

A description stays an **enumeration** of what the tags select. A caveat
inside it would read as part of what was searched for, and the caveats belong
to the source's `limitations`, where a reader looks for them and where the
Open Database License attribution and "presence is not verification" already
sit.

### D-34 — A derived figure is rounded to the precision the rule has, and says what it is

A derived stop's `duration_min` is rounded to the minute and its position to
the metre, and its note states what the duration is: a share of a budget
divided between the breaks that share it, or the rest model's meal, which
sits beside the budget (A-12).

**Why it is not cosmetic.** `duration_min: 13.785585942258145` was `27.571 /
2` — what the budget had left after the meal took its 30 (as A-12 read before
2026-11-19), split between two rest stops. Fourteen digits assert a care about the length that nothing in the
rule has, and a rider reads it as a recommendation for this break at this
place. The figure is a remainder, and the plan has to say so.

**The day's stop time is what its stops take.** Rounding each stop and leaving
the day's budget at the unrounded figure would put a day at odds with the
breaks inside it, and every check recomputes the budget from the stops
(`hard_limits_respected`). So `total_minutes` is the sum of the rounded stops
— 58 on the single-day route — while `derived_total_minutes` (57.571) and
`rounding_min` (+0.429) keep the rule's own derivation checkable against the
parameters that produced it.

**A break that rounds to nothing is reported, not dropped.** A budget too
small to divide that many ways is a finding — `rest_stops_rounded_away`,
`meal_stops_rounded_away`, severity `warning` — because a break the budget did
owe disappearing without a word is the shape of fault this project exists to
avoid.

**Only derived figures.** A measurement is not rounded for presentation: a
distance, an ascent and a riding time carry the precision of the arithmetic
that produced them, and a day's schedule still reports them in full. The
rounding here is of figures the rule *chose*, where the digits claim a
decision that was never made.

### D-33 — A derived stop states the criterion that placed it, and the terrain it only happens to follow

Every stop the rest rule places carries a `criterion`: the riding-time mark
that placed it, the meal interval, the stretch since the previous stop, the
climbing over that stretch with its steepest leg, and
`placement_reads_terrain: false`. The stop's note opens with the same thing in
prose, because the note is what reaches a plan and a reader meets it there.

**The fault is a reading the rule invites and does not support.** On slice 4's
run the km 10.88 break landed immediately after the route's steepest
kilometres, and the rider read it as a response to the climb. It was the 1.0 h
mark. Elevation enters the stop *budget* — 18.79 of that day's 57.57
stop-minutes came from 751.5 m of counted ascent — but never the *placement*,
and nothing in the plan said so. The same run's third stop is the other half
of it: the 3.0 h mark fell at km 36.32 where the terrain is mild, so the stop
looked forced to a distance, because it was.

So a stop now says, on the single-day route:

| Stop | Mark | Stretch | Climb | Steepest |
|---|---|---|---|---|
| rest | 1.0 h, km 10.88 | km 0–10 | 253 m | km 9–10, 76 m |
| meal | 2.0 h, km 21.87 | km 11–21 | 304 m | km 17–18, 71 m |
| rest | 3.0 h, km 36.32 | km 22–36 | 97 m | km 33–34, 23 m |

**The terrain is stated, never used.** Whether placement should consider
terrain at all is a change to the rest rule and so to A-12, and this is not
it. The figure exists so a rider can tell a decision from a coincidence, which
is what neither the plan nor the report could do before.

**Only whole legs inside the stretch are counted.** A leg that straddles the
stop carries climbing from past it, so counting it would describe route the
rider has not reached, and prorating it would assume the climbing inside it is
spread evenly, which the leg does not say. A day supplied as bare figures has
one leg, no leg fits inside any stretch, and the stop says its terrain is
unresolved rather than reporting the whole day's climbing as what it follows.
Where a leg inside the stretch has unmeasured climbing the total is unknown
rather than smaller (D-04), and the note says "unknown rather than no".

**A matched stop keeps its criterion.** The placement step rewrites a stop whole
(D-25), and the note it writes now opens with what placed the stop before
saying what was found there: "found at a café" does not say why the break is
there at all. The `criterion` field stays on the schedule's own stop and is
dropped on the way into the plan like `after_h`, the plan carrying it as the
opening of the note.

### D-30 — A day is built by a tool from the run's own documents, and versioned

A plan's days are computed by `propose-stages` — each variant day's load,
clock times and placed stops in one pass (D-57, D-58) — recomputed by
`adjust-variant` (D-60), and taken by `save-plan` from the run's selection and
its adjustment rather than from the draft (D-59). Nothing between computes a
figure, and a draft that lists days of its own is saved as given, not mixed
with the selection's.

Reason: hand-assembly was the single place in the workflow where a
consistently wrong figure passed every check, because `save-plan` validates a
structure and `validate-plan` checks a plan against itself — so a day whose
figures were retyped agrees with itself and is still wrong. Both runs of slice
3 and the run of slice 4 used a script of about 150 lines to copy values
across, which mitigated the fault without removing it. Until slice 7e a day was
assembled from one call's schedule and another call's stops and had to be
refused where the two disagreed — slice 4's day held a 40-minute visit its
stops did not; a variant's day is one computation, so its stops and its budget
cannot come from different evaluations.

**Versioned for the reason a plan is (D-13).** The proposal, the selection and
the adjustment are each a revision, so a day that was adjusted and the day it
replaced are both part of what the run did, and two versions side by side are
what a reader needs when they ask why a day changed.

**The judgement arrives separately from the figures.** A `DayJudgement`
document carries the date, the assumptions, the uncertainties, the overnight
area and whether the day is provisional — what no tool can calculate and
someone has to be accountable for. Its unknown fields are rejected rather than
dropped, so a misspelling cannot silently lose an uncertainty.

**A run's own documents belong in the run, and the rule is one check for every
command that reads one.** `runs.inputs_outside` names every input whose path is
not inside the run being written, and it **splits by severity** (2026-11-10,
generalised from `assemble-day`'s own check):

- `input_outside_the_run`, an **error**, for a role that is only ever a
  document a tool wrote — a bins table, a places pass, a proposal, a plan. Such a document is addressable in the run it was written into, so one
  taken from elsewhere is a provenance break: the run would record figures read
  from a document it cannot show. Nothing is written and the call is refused.
- `input_not_in_the_run`, a **warning**, for everything else. The slice-5 run
  assembled a day from a judgement in a scratch directory, so the run recorded
  a path that would not exist the next day: the figures were all from tools and
  what the day's prose rested on was somewhere else, which is D-06d's rule about
  evidence one step in. Whether such a path is durable is not something the tool
  can tell — a judgement kept beside the code is fine and the same file in a
  temporary directory is not — and the same holds for a draft or a judgement
  the agent wrote. A rule that had to tell those apart would need a list
  of exceptions, which is the test D-28 sets for a check. So the fact is
  recorded and the choice stays the caller's.

### D-28 — A check reads recorded data; whether a plan covered enough is judgement

A check in `validate` compares recorded fields against each other or against a
named run artifact. It never asks whether the work behind them was adequate.
Three conditions, all required: both sides recorded, decidable offline without
a model, and one fixed severity. The diagnostic is that **a check needing a
list of exceptions to stay correct is a quality judgement wearing a check's
clothes**.

This settles §6's question about what a check can say about what a plan left
out. The answer is almost nothing, and the reason is docs/vision.md's own
division: validity is deterministic and never negotiable, quality is judgement
carried out as a step someone performs and records. A plan omitting a category
is legitimate on a short day where no rest stop was placed at all, legitimate
where the rider wanted only resupply, and a defect where neither is true — and
no deterministic check can tell the three apart from the plan's own figures.

**So the obligation moves to the tools, not away from the problem.** A tool
makes the omission legible in fields, and the model reasons over it and is
accountable for the reasoning (R-05, and procedure §8's statement that the
checks do not confirm a plan agrees with the world). `StopSearch` is the
pattern already built: the categories a stop's kind admits and this run
searched, the ones it did not, the radius each was discovered within, and the
nearest candidate of each in or out of reach. A reader — human or model — can
see what was not looked for. Nothing in the record claims that silence is
acceptable.

One check class does generalise, because both its sides are data and it needs
no exceptions: **nothing recorded in a run artifact is silently absent from
the plan.** A worker result carrying unsuccessful searches against a plan
carrying none is a dropped fact, and dropping it is how R-05's "research that
failed or conflicted stays visible" fails in practice. Severity `warn`, since
a plan may legitimately carry fewer claims than were researched; what it may
not do is carry fewer *failures*.

Built as `worker_findings_reach_the_plan`. Two forms, both exact: a worker
source with status `conflicting` whose id is not in the plan's register, and
unsuccessful searches recorded against a plan carrying no uncertainty, open
question or verification task anywhere. **And the seam it opens, decided
once:** `validate_plan` is given the worker results by the caller rather than
reading them, so the package keeps off the filesystem; the cli loads
`workers/` for `--run` and takes `--worker-result` otherwise. With none passed
the check is **unverifiable**, in the shape of `max_ascent_unverifiable` —
silently passing would assert an agreement nobody looked for, which is D-04's
rule applied to a check.

Rejected with it, and recorded so they are not re-proposed: a check that the
plan states which categories were discovered, a check that a researched
candidate declares its misses, a check that a requested constraint was
addressed, and a check that an uncertainty names what would resolve it. Each
reads intent, and each needed exceptions for a short day, a narrowed request,
or research deliberately switched off.

And no waiver flag on the plan. A plan that marks its own omission as
mitigated is a self-report no check can contradict. Scope belongs on the
request, where the rider put it — which is what §6's post-request input
question now also blocks.

### D-29 — A claim is verified by a source that covers the ride date; research is bounded by a cap, not a quota

What makes a lead verified is answerable from fields that already exist on
`Source`: **a claim is verified when a source of tier `official` carries it,
with `retrieved_at` set and `applies_to` covering the date it is planned for.
A source whose `status` is not `used` verifies nothing: a page recorded as
`inconclusive`, `conflicting` or `superseded` did not establish the claim.
Everything else is a lead, and a lead reaches a plan marked as one or not at
all.** This settles §6's research-budget question in the only terms the
project can check.

**The bar is per claim type, not per place.** "This exists" and "this opens at
09:00" are different claims with different volatility, and a single verified
flag per place cannot carry "exists: confirmed, hours: unknown" — which is the
normal state of nearly every candidate. The granularity is therefore the
claim, the same conclusion *Does the cache extend to research?* in
docs/plan/engineering.md reached from the other direction.

Each of L-08's measurements falls out of it: OpenStreetMap `opening_hours` is
`crowd_sourced` and so a lead, which is what both misleading values were; a
`website` tag leading to the operator's own page produces verification, which
is why that tag paid; a blog restating the operator is `derived` and
`original_id` already stops three restatements reading as three sources
(D-12). The `applies_to` clause is the load-bearing part and the one a run can
skip today: an official page retrieved in March stating summer hours is not
verification for a November ride, which is exactly the Kościół Pokoju case.

**What of this is now checked.** `validate-plan`'s
`claims_verified_or_leads` reads each researched stop's cited sources against
the day it is planned for: tier `official`, `status` `used`, `retrieved_at`
set, and `applies_to` covering that date. The status clause came from slice 7e
run 2: an official menu page recorded `inconclusive`, its `applies_to` saying it
"does not cover 2026-11-14", passed as verified because the date in that
sentence was read as the period. A stop with no such source rests on a lead and
is reported as doing so. Where an `applies_to` carries no date the coverage is
**untestable** and reported as that rather than as either answer — free text
with no date in it says nothing, and calling it coverage would be D-04's fault
applied to a period. An overnight area is out of scope: it is not a dated
claim, and the plan is careful never to assert that accommodation there exists.
The check reports; what to do about a lead stays above the code (D-28).

**A retrieval count is not the standard.** L-08 measured one run settling more
than another while finishing with two of its twelve retrievals unspent, so a
quota measures spending and not adequacy. Depth is spent where a lead has to
become a claim, which is a shortlist, and the rest of the plan carries leads
with the operator's contact as a verification task for the rider — procedure
§5's existing requirement, and the anti-goal that this project is no
replacement for the rider's own verification.

**But adequacy per claim gives no stop condition, so cost is capped
separately.** A rule stating only "every claim is verified or marked" can
spend without bound: each answer raises a question, and a run deepening one
more place is always locally justified. So a run carries a hard cap on
retrievals (A-17), and **reaching it ends research rather than extending it.**
The cap is not a target and says nothing about quality: a run may finish far
under it, as slice 4's did. What matters is that hitting it is recorded as a
declared limit on the plan, in the same form as any other unknown — the
remaining leads stay leads, named, and the plan says research stopped because
the cap was reached. A silent stop at a cap would assert completeness the run
did not reach, which is D-04's rule applied to effort instead of to figures.

### D-37 — A candidate carries its OSM identity, and results merge on it

Joined back to the discovery pass by name string, a worker's finding turns an
ASCII-folded spelling into a fault rather than a typo -- `Katedra sw.` in the
slice-5 run -- and lets two workers research one place twice with nothing
noticing.

`Candidate` therefore carries `osm_type` and `osm_id`, given together or not at
all. **Null is the documented way to say the discovery pass did not have this
place**, and such a candidate comes back with `at_km` null and its position
unestablished — a deliberate path, since a worker may find something discovery
never positioned. `save-worker-result` refuses the two forms that are not that
path: a reference this run never discovered, which is a fabrication or a
transcription fault, and a position without a reference it could have come
from, which is a figure the run never measured (D-04 applied to a position).
A result naming discovered places when the places artifact cannot be read is
refused too: an unchecked reference is not a reference.

`merge-research` joins the results. **One candidate per `(osm_type, osm_id)`**,
carrying the sources of every finding about it, its name, categories and
position taken from the discovery pass the response names rather than from
either worker, and
each worker's finding kept attributable to the claims its topic was given in
the research plan (D-36). Two workers settling different claims about one place
is the normal case and merges into one candidate citing both; the claim-level
disjointness D-36 enforces is what keeps two findings inside it from
contradicting each other.

What this buys beyond the merge: **a worker's spelling can no longer reach the
plan at all.** A stop's name comes from the merged candidate, which is
`place_label` over the discovered place — the OSM `name`, or the matched tag's
value for an unnamed one — so the fold-and-retype class of fault stops being
something to check and becomes something that cannot happen. The worker's own
wording is kept on the finding as `name_as_returned`, which is a record and
never a name.

Deliberately not built: a **status per claim** on the merged candidate —
"exists: confirmed, hours: unknown", the state nearly every candidate is in.
It belongs with the staged research pass, which has a third status for it to
carry. Built since: D-76.

### D-36 — A research plan is an artifact, and the cap is pre-allocated across topics

A brief that exists only in the transcript leaves nothing in a run recording
what a worker was asked, what it was allowed to spend, or what was left out.
`save-research-plan` writes `workers/research-plan-<NNN>.json`: the run, the day,
the span, the cap with its reason, and one topic per purpose carrying the
worker that owns it, its depth, its retrieval quota, the claims it is to
settle, and its candidate list. The planner distributes and the worker
researches — the boundary `rank-candidates` draws between ranking and
selecting — and the call retrieves nothing.

**A candidate is given as an OSM reference and named from discovery.** Its
name, categories and position are read from the discovery pass the call read,
and a value the caller states in those fields is replaced. A reference the run
never discovered is refused rather than stored: nothing in the run holds it, so
it is a fabrication or a transcription fault, and both are worse in a plan than
in a refusal.

**This is what makes A-17 enforceable.** The cap is a figure across all
workers, and two workers in flight cannot read a shared counter, so
pre-allocation is the only form it can take: the quotas are checked to sum
within the cap, and a distribution over it is refused. The sum against the cap
is reported either way, because a cap that binds nothing in a run has to say so
rather than be read as a limit that held.

**The second check's key is `(osm_type, osm_id, claim)`, not the place.** One
object can legitimately match two categories, and a node that is both `food`
and `attraction` raises two different questions — is it worth the detour, and
is it still open for resupply. Two topics settling *different* claims about one
place is the normal case, and the merge in the plan is what joins them. What is
refused is two topics buying the *same* claim about the same place, the one
form that wastes a quota and the one form that can produce two answers nothing
adjudicates. Both sides are recorded data — the ids and the claim lists are in
the artifact — so the check needs no list of exceptions, which is the test D-28
sets.

**And what it makes checkable afterwards.** A result reports
`retrievals_spent`, counted as the retrievals happen rather than derived from
`len(sources)`: a retrieval that produced nothing usable lands in
`failed_research` and not as a `Source`, so the subtraction would
undercount the spend. `save-worker-result` reports that figure against the
quota its topic stated, and `merge-research` reports the run's total against the
cap. All three are warnings rather than refusals, deliberately: the retrievals
are already spent by the time a result exists, so refusing to save it would
lose the only record of what it cost, and A-17 is enforced where it can be — on
the distribution, before anything is spent. A spend not reported is unknown and
not zero, and it leaves the run's own cost unknown with it. Reaching the cap is
reported as the declared limit D-29 requires it to be.

**The cap and the quotas are the code's figures, not the planner's.** They
were prose — A-17 here, and the per-topic shape in the skill — and a planner
typed them into every plan it wrote, which is a figure a model states and
therefore a figure nothing measured (D-04). They are now `RESEARCH_BUDGETS` in
`src/gpx_to_trip/models.py`, keyed on the *worker* because that is the identity
the plan already requires to be distinct across topics, and `retrieval_cap` and
`retrieval_quota` are optional in the document: `save-research-plan` fills what
the plan leaves out and reports which figure came from where. A figure the plan
does state is kept and reported as an override, so raising a budget stays
visible in the artifact rather than becoming indistinguishable from the
default. A topic whose worker the budget has no quota for is **refused and not
allocated zero**: a quota of zero is a topic permitted to spend nothing, which
is a different plan from one whose budget forgot it.

**And a second named budget, `test`, is what makes the step developable.**
Lowering the figures for a development run meant editing prose a model may or
may not follow, in two documents, which is why `--budget test` exists: one flag
lowers the cap and every quota together, and the plan records which budget it
was planned on, so a run planned on the test figures is never read as a run
planned on A-17's.
The test figures are not a measurement of anything and say so at the constant.

**Two figures, and only one of them bounded.** `save-worker-result` returns
`data.cost`: `retrievals_spent`, the worker's own count, and
`elapsed_since_plan_s`, the gap between the run's research plan and the result,
computed from two timestamps the run already holds. The duration is the tool's
and never the worker's — a research worker's tools are `Read`, `Write`,
`WebSearch` and `WebFetch`, none of them a clock, and asking for the figure
would ask it to invent one (D-04) — so the field is left out of the schema a
worker writes against, and a value a worker writes is replaced. It bounds the
worker's own time from above: it covers the briefs and any worker running
beside this one. Rejected: a dispatcher-measured `runtime_s` and a `tokens`
field — slice 7e run 2's two durations agreed within 3 s, and nothing could
fill `tokens`. Only retrievals are capped (A-17); the time is collected to be
read, because research was 31% of one run's wall time and no artifact in that
run said so.

Two topics must also be distinguishable in the run: distinct names, and
distinct workers, since `save-worker-result` derives a result's path from the
worker's own name. A candidate whose position falls outside the span the plan
states is a warning rather than a refusal — the position came from discovery
and the span is the figure a planner typed, so the span is the one in doubt.

### D-25 — A stop takes a place in reach of its position, or records the search

The placement step (D-40) resolves a day's rule-placed stops against the places
the run discovered, every stop in one call. What §6 may change of it is the
place — kept, declined, or settled to another — and, by the agent's `move`
within A-18's reach of the mark, the position (D-65); never its length
(procedure §6, D-60). The rule keeps the position it gave a stop and takes a
place only if one inside its window has a detour that fits its minutes (D-86);
the rule never moves a stop to find one.

A match rewrites the stop whole: `derived` becomes false, `source_ids` gain the
category's discovery sources, `at_km` becomes the place's, the riding time it
falls after is recomputed from that, it gains the `StopPlacement` carrying the
figures the choice was made on (D-40), and `duration_min` is **unchanged**.
Matching establishes what a stop is, never how long it lasts; otherwise every
success would inflate the day (A-12).

A stop with nothing in reach keeps `derived: true` and carries a `StopSearch`:
the categories searched and at what radius, the categories the run never
searched, and the nearest candidate of each with its distance along the route
and what reaching it would have cost.
That is the point of the whole decision. A stretch can genuinely have nothing
within reach, so a rule demanding every break be a real place would be
satisfied two bad ways -- by moving the stop until it reached one, which
distorts a schedule the riding time determined, or by naming a place nothing
established. The outcome is an attempt; a stop that stays a position is a
correct answer, and the recorded negative result is what a rider can act on.

Four things it settles:

- **One call for the whole day, not one per position.** The rule that one place
  answers one stop is global across a day's stops and cannot be applied a stop
  at a time; four calls would also be four chances to mistranscribe a figure.
  D-40 carried this to the stops the rule did not place: the same call takes
  them, so a day's stops are placed once by one arithmetic.
- **Which categories may answer which kind of stop is a parameter**, not a
  table in `places`: that is planning guidance, the same boundary candidate
  ranking draws. Water is not a target by default -- a tap found within 400 m
  and presented as a break is worse than the service gap already measured.
- **The detour is in minutes, and the category radius is the only reach
  bound** (amended 2026-11-19, D-86). This was a cost in metres against a
  budget, kept apart from the speed model so a re-run could not change which
  places matched; the larger fault was a detour the day's time never held. A
  2.5 km attraction corridor does not send a 5-minute break 2.5 km off the
  route: the break settles only on a candidate whose detour fits its minutes,
  and offers the rest.

Two checks hold the result to its claims: `derived_stops_report_their_search`
warns when a rule-placed stop records no search, and
`area_stops_name_their_density` fails when an area stop states no measured
count over a span with its provenance -- including a `per_km` that is unknown
because the span has no length. Neither reads a stop's `at_km` against
the place it names -- that arithmetic happens once, in the placement step.

### D-26 — A choice between stops is nested, so offering one cannot inflate a day

A `PlannedStop` carries `alternatives`, a list of `StopAlternative`: stops it
could be replaced by, never stops taken as well as it. Their time is not in the
day's stop budget, because every check sums `day.stops` and nothing else.

Reason: a dense centre can be offered either as an hour's wandering or as a
visit to one known place inside it, and a rider has to be able to weigh them.
Adding both to `stops` would count both, which on a day already near its limit
fails the limit -- so the day would be made invalid by the act of offering a
choice. Nesting makes the exclusion structural rather than a rule each check
has to remember.

`StopAlternative` is deliberately not a `PlannedStop`. A self-referencing model
serves a schema whose root is a bare reference, which is what the `schema`
subcommand hands the planning agent, and the restrictions are real: an
alternative is already established, so it carries no `derived` flag and no
search, and it carries no alternatives of its own. A shared model would have to
forbid all three by a check.

### D-24 — A request is bounded by its statement count, not by a route length

`find-places-along-route` splits a category's thinned corridor into chunks of
at most `--query-budget` Overpass statements, default **420**. A query holds one
`around` per exact tag filter per vertex (D-51), so the vertices a chunk may
carry are `budget // filter_count(category)` and the route length per request is
derived from that and the category's own spacing. There is no per-category setting: the cap
belongs to the server, so one global budget expresses it.

Reason: a chunk length in kilometres is the same limit in the wrong unit. Vertex
spacing is already derived per category from its radius (`vertex_spacing_for`),
and the filter count varies from one to five, so a single width of 50 km spanned
18 statements for `overnight` and 560 for `rest` — a 31-fold spread under one
number nothing could justify. Worse, the width is part of the cache key (D-20),
so a run naming categories cached at different widths re-queried the mismatched
ones live; that cost one abandoned run.

420 is the largest exact request measured: `rest` over 60 vertices at seven
values, in 28 s on the default endpoint, a quarter of the declared timeout. It
replaced 304, which was counted in regex statements; the regex, not the radius,
was what made per-statement cost vary tenfold (docs/plan/future.md
§ *Query cost*). An exact statement cost 0.05–0.075 s from 600 to 2000 m, so the
statement count is now a fair predictor. A slower endpoint is not covered:
`overpass-api.de` was about 12× slower on one exact query.

Chunks are filled in order rather than equalised in size. Both take
`ceil((n - 1) / (max_vertices - 1))` requests, so equalising saves nothing and
would change every query's text — and with it every cache key.

A budget too small to hold two vertices of a category's filters is refused
rather than quietly sending a single circle, which is not a corridor.

**The query unit is a tag group** (amended 2026-11-18, slice 8b decision 6). A
category is one or more `places.TagGroup`s at the category's radius and
spacing, and each group is chunked from its own filter count
(`overpass.group_queries`), so `filter_count` above is the group's. A group
added to a category adds its own requests and changes no other group's query
text or chunk boundaries, and so strands no cache entry; what the groups find
is one category's places, merged by `survey.dedupe`. A category's first group
is named after it, any other `<category>-<what it adds>`, and that name is what
the group's evidence files and source ids carry. Every category existing at the
amendment is one group with its filters as before, so its queries are
byte-identical and no entry was stranded.

### D-23 — Terrain and candidate density share one table

`find-places-along-route` writes `places/route-bins-<NNN>.json`, numbered by call
with the track in its manifest row (D-22, D-43): one row per
kilometre of route carrying the bin's terrain and a candidate count per
category. `--route-bin-km` sets the
width, `--ascent-threshold-m` the terrain threshold. The response keeps the
coarse per-bin summary at `PROFILE_PLACES_BIN_KM`; only the artifact is at one
kilometre, which is the `inspect-route` precedent (D-02d).

One table rather than a density file beside the profile, because the reading a
day is made from is terrain and density together — flat and dense is a stop,
steep and empty is not, and a climb whose top has a shelter is a different day
from one whose top has nothing. Two files would leave that join to whoever read
them.

The terrain is **recomputed** from the track by the same `elevation_profile`
call the route step uses, not read from `route/profile-*.json` and not written
into it. Reading it would make discovery depend on an earlier step's artifact
existing; writing into it would be one step overwriting evidence it did not
produce, which is L-09 one step out. The threshold is recorded in the table so
a reader can tell whether it matches the profile's.

Four rules the rows hold to:

- **The dimensions stay separate.** No combined score: collapsing them decides
  in advance which question is being asked.
- **A zero is a negative search result and a missing key is unknown.** A
  category whose query failed is absent from every bin's `counts` and carries
  `status: "failed"` with `found: null` in the header (D-04).
- **The final bin takes everything from its start onwards**, as the response's
  bins do, so a cluster projecting past the last track point is not dropped and
  the per-bin counts sum to the number found. On the example track 178 of 406
  attraction candidates are in that bin.
**No time is carried.** Discovery runs before the request exists, so it has no
pacing to time a bin at. `route_table.route_view` reads the rows at the trip's
`SpeedModel` where stage proposal knows it: a bin's riding time is unknown only
where the model reads the climbing and the bin's is unmeasured, and nothing
accumulates from the route start, so one gap leaves only the days that span it
unknown. A day's stop budget is computed over the day, never summed from bins,
because A-12 excludes each day's final hour. Rejected: per-bin riding and stop
time at the project's default pacing, which is wrong for a rider with a stated
pace (D-54) and restates A-12.

Beyond the categories searched, `rest_sheltered` counts the rest places
*established* to be under a roof: `amenity=shelter`, `shelter=yes` or
`covered=yes`. A picnic site is frequently roofed and nothing in its tags says
so, and a bus stop silent about a shelter is unknown rather than open to the
sky, so neither is counted. It is derived from places already found and costs no
query. The example track shows why the split is needed: 498 rest places hold 76
roofed ones, and the bin at km 63–64 has 161 rest places of which 5 are
sheltered.

Reason: *Systematic candidate selection* in docs/plan/engineering.md
measured the need. At the
15 km response width the example route reports "km 60–75: 200" and hides that
178 are inside one kilometre; at 1 km the same data names four clusters
outright — km 0–1 (75, Bardo), km 19–20 (15, the fortress), km 56–57 (14,
Krzyżowa) and km 63–65 (193, Świdnica). Procedure §6 needs that concentration
measured in order to allow time against an area rather than commit a day to one
place inside it.

### D-22 — A discovery pass is a numbered call, and a second search destroys nothing

A pass is a numbered call -- `places-<NNN>`, with the figures that distinguish
it in the document's manifest row rather than in its name -- and its queries,
answers and register are numbered with it, so discovery may be run at several
settings in one run.

Every consumer names the pass it read: `propose-stages`, `resolve-stops`,
`save-research-plan`, `save-worker-result` and `merge-research` each return the
document, its number and the parameters it was written with, resolved by the
run rather than by a path convention. *Newest* means the highest number of
that kind.

The naming policy itself is one rule for every document a tool writes: D-43
names it, D-44 separates a call from a revision, and D-45 is the manifest row
it rests on.

Reason: L-09. Re-querying is legitimate -- a rider's day can turn on something
that may have changed since an entry was cached, which is what `--refresh` is
for -- and what has to be stopped is a re-query silently taking the place of
the record of the first one. It is held by the tool rather than by the
procedure because the failure is that nobody thought about it, so an
instruction to think about it is the one remedy that cannot work.

Rejected: refusing a second search, which forbade a legitimate re-query to
protect documents written at fixed paths; and versioning the pass, which would
make every reader decide which set is current. A number is another call and
supersedes nothing, and a consumer that wants the latest asks the run for it.

### D-42 — A request is drafted from the rider's words, and every value says whose it is

§1 takes the rider's own words (procedure §1, *Takes*), so the request a run
plans from is normally one the agent drafted for them: a rider arrives with a
track and a sentence and does not write JSON. `save-request` is the boundary
that turns the draft into an input. It validates a `RequestRecord` — the
`TripRequest` plus `stated`, the rider's own words per field, `derived` (D-69),
`assumed`, why anything else was supplied, and `open_questions` — and writes
`input/request-record-v<N>.json`, one version per correction so the version the
rider corrected and the one it replaced both survive. Each is a revision with a
manifest row naming the version it supersedes (D-44, D-45), and a consumer
reads the newest through the run. Only `save-request` writes one, so a record
named from outside the run — another run's, or a draft nothing reviewed — is
refused (`request` in `runs.TOOL_WRITTEN_ROLES`, D-30's severity rule).

**Input after §1 is another version too** (procedure, *Reading user input*). An
answer that completes the request is quoted into `stated`; a confirmed
assumption moves from `assumed` to `stated`; a change is a correction. **The
version is the mark of having arrived later**: a value first present in a
later version arrived after §1, and nothing else records it. Rejected for now:
a per-value field naming the step a value arrived at, because nothing reads
it — a report or a check that needs it can compare versions, and the field is
added when one does.

**What it refuses, and why that is the point.** A request field carrying a
value that neither `stated`, `derived` nor `assumed` accounts for
(`request_field_without_provenance`). A limit the planner supplied and a limit
the rider stated are the same field in a `TripRequest`, and §1's whole
instruction is not to plan around a silence — so without the record the
distinction does not exist, and "the agent did not invent a limit" is a promise
rather than a check. Also refused: a field recorded as both stated and assumed;
a decision only the rider can make recorded as an assumption — `preferences`
and any field of it (D-81), `rider`, `mandatory_stops`, `locked_decisions`,
`notes`, because an
invented interest is a request the rider never made and a supposed preference
plans a trip nobody asked for; a preferred limit past its own maximum, which
is one of the two read as the other (D-03); and a `track` that does not resolve
to a readable file.

The track check is there to stop a failure rather than to report one. A path
that resolves to nothing fails at §2, at §3, at every day placed on it and at
the export, and the cheapest place to catch it is before the run has spent a
query or a retrieval. Whether it resolves is decided by the command line and
passed in, so `request` stays off the filesystem; nobody having checked is
reported as unknown rather than passed over (D-04). The rider's own spelling of
the path is kept — §1 records what they gave — and the resolved path is
reported beside it for later calls to use.

An assumption recorded here is **not** discharged: it has to reach the plan's
own `assumptions`, where a reader meets it (R-03, A-11, D-05). An open question
travels into the plan the same way; planning may start with gaps open and may
not close them itself.

Reason, measured: six slices each ran from `example/request.single-day.json`,
so no run ever exercised §1 from prose, and the first human-driven attempt hit
it immediately — the skill demanded a JSON file the procedure never asked for.
The runtime sketch had predicted exactly this gap and carried `read-request`
as *not built*, with the verdict "§1 cannot start from prose".
This is that step, under the name the rest of the boundary tools use.

**Amended 2026-11-17 (package 0.6.0): a correction carries the words for what
it changes.** `save-request --amend` takes a `request-amendment` — the fields a
correction changes, each with its provenance — applies it to the run's newest
version and carries everything else verbatim. The previous provenance for a
changed value is dropped, and a changed value with no words of its own in the
amendment is refused (`amend_change_unaccounted`): an old quote never covers a
new value. Reason: slice 7e's run 2 made each correction by editing the
previous record, and a sentence the correction made false had to be scrubbed
by hand.

### D-41 — A citation resolves in the result or in the run's own discovery register

`save-worker-result` resolves a cited source id against the result's own
sources **and** against the register the run's discovery pass wrote
(`places/sources-<NNN>.json`, resolved by the run rather than by a sibling
filename). A record it finds
there is copied into the saved result verbatim, with
`worker_citation_resolved_from_the_run` (info) naming the ids, so the stored
artifact is self-contained while the worker was not asked to retype a register
it was handed a pointer to. An id that resolves in neither is refused exactly
as before: the rule widens where a citation may resolve, never whether it has
to (D-17).

A worker's own record of the same id wins and is never overwritten. Its
`status` is a statement about its own research — `conflicting` where the mapped
value lost to the operator — and replacing it with the register's `used` would
destroy the one thing the worker established about it. Nothing is rewritten in
that register either; this step reads it (L-09).

Reason: procedure §5 requires a brief to hand a discovered opening time over
*carrying the discovery query's source id*, so the worker does not spend a
retrieval rediscovering it, and D-17 requires a result's citations to resolve.
Nothing said which the worker satisfies. In slice 6's run the sights result was
refused on its first submission — `worker_source_ids_resolve` — and the worker
amended its own result to get past it, which is a worker editing provenance to
satisfy a tool: the fault class this decision removes.

**Rejected, and recorded so it is not re-proposed:** requiring the worker to
carry the discovery query as a `Source` of its own. It keeps `WorkerResult`
self-contained by construction, which is the one real argument for it, but it
asks a worker to restate a record the run already holds and the brief just
handed it — provenance retyped is provenance that can diverge, and a worker
transcribing a title, a tier and a licence note is doing the work this project
spent a tag budget on not repeating (L-08). Copying the record at the boundary
gets the self-containment without the retyping. A worker that *chooses* to
carry it is still right to, which is why its own record wins.

### D-17 — A worker's output enters a run only through `save-worker-result`

It validates against the `WorkerResult` model and writes
`workers/worker-result-<worker>-<NNN>.json`. A result citing a source id that resolves neither
in the result nor in the run's own discovery register is refused and nothing is
written (D-41). A candidate with no source is stored with a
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

Status: `save-report` writes the template -- the notice, the section headings
and a header naming the plan version and stating its granularity (places,
areas, positions; an area-level plan says it is a proposition to refine), with
*To refine with the rider* added where the plan holds an area -- and the agent
fills the prose; the
audit pass is a later slice. Until it exists, whether the report communicates
rests on the agent following procedure §9.

### D-03 — Preferences and hard limits produce different severities

Exceeding a preferred value is `severity: "warning"` and still exits `0`.
Exceeding a hard limit is `severity: "error"` and exits `3`.

Reason: R-02. Collapsing the two would make a hard limit silently relaxable.

### D-04 — Unknown values are never defaulted to zero

Absent elevation yields no ascent figure and a finding, not a flat route. A
hard ascent limit that cannot be checked yields `max_ascent_unverifiable`.

Reason: R-05. A zero that means "unknown" becomes fabricated certainty once it
reaches a report.

### D-04a — An unknown is classified by who can settle it

Three kinds, and the destination follows from the kind rather than from how
important the item is. A **preference** the rider holds and has not stated, and
a **decision** that is the rider's to make, are **asked**: the rider settles
either in a sentence, at no cost. A **fact about the world** is **retrieved**
(procedure §5) or carried as a verification task naming what would settle it.
A decision is never recorded as an uncertainty or as an open question in place
of asking it; where the rider cannot be reached it is still recorded as a
question put to them, with the consequence of either answer.

Reason: D-04 says an unknown stays unknown, and this says whose unknown it is.
Measured on pass 1 (docs/plan/history.md): three decisions a sentence would have settled
became open questions of the plan while the world facts correctly became
verification tasks, so the plan read as blocked on the route when it was
waiting on questions nobody had put — and the rider's attention went on reading
caveats instead of answering them. The same classification decides when to ask:
a decision taken after the deep research pass costs the run the retrievals it
would have redirected, which that pass priced at four of twelve.

### D-05 — Estimates carry their assumptions

Every riding-time estimate includes the speed model's parameters and states
that they are uncalibrated. Every ascent total includes the noise threshold
used. **Which of the two speed models produced the estimate is one of those
parameters** (A-05a): a day states `model` as either
`flat-speed-with-ascent-penalty` with its two figures or `stated-average-speed`
with the rider's own, and a day built on a stated average is checked against
that average rather than recomputed at the project's parameters.

Reason: R-05 and procedure §9, which require estimates to be distinguishable
from deterministic calculations and from source-reported facts. Naming the
model matters more once there are two of them: the same day's riding time
differs by a quarter between them, and a stop's position is a riding-time mark,
so a reader who cannot tell which model ran cannot tell why a stop sits where
it does.

### D-06 — Run artifacts are saved per run, with inputs copied

Each run is a directory `runs/<timestamp>-<slug>/` containing `input/`,
`exports/`, `workers/`, and `manifest.json`. Inputs are copied into the run
rather than referenced.

Reason: A-01, and a run must stay reproducible after the original request or
track is edited. `runs/` is excluded from version control.

### D-06a — A run records what happened, not only what it produced

Each run keeps two chronological records beside its artifacts.
`events.jsonl` is machine-written: the CLI appends one event per call, with the
arguments, duration, response size, status, and issue codes. The manifest names
the code that produced the run: `tool_version`, and `source_commit` with
`source_dirty` when the run came from a checkout, both `null` when it did not. `notes.md` is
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

### D-06d — A run says where its evidence came from, or it came from here

Everything a plan rests on is in the run that produced it. Evidence from an
earlier run enters a plan only when `manifest.json` names that run in
`derived_from` and every reused claim keeps the retrieval time it originally
had (R-05, D-12). There is no `derived_from` field yet, so today no run
derives: the planning agent works from the run it opened, and does not read
another run's `plans/`, `report-v<N>.md`, `notes.md` or `workers/`.

What crosses between runs is promoted by a person — a lesson in
docs/trip-planning/lessons.md, which procedure §7 reads by design, or a
decision here. Both are reviewed; a run directory is not.

Reason: D-20's first rule, one level up. A cache hit was never the problem,
because it carries the age of the answer it held; the problem is reuse that
cannot be told apart from fresh work. A run directory is the deliverable, for
a reader who was not in the session, so a plan resting on another run's
researched hours with nothing in the manifest saying so does not merely risk
bias — it misstates its own evidence.

Reuse when replanning the same track is wanted, and is deferred rather than
refused. It needs `derived_from` and a freshness policy that is per claim
rather than per retrieval, because one page carries a description that never
changes beside an opening time that changes without notice
(docs/plan/engineering.md § Observability and reuse). A real replanning
session should set that policy; inventing one before then would be
speculative.

Unlike D-22, nothing enforces this: no tool can see a file being read. It is
narrow for that reason, and it binds the run whose output is read as a plan. A
probe that reads one tool's response has nothing to reuse.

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
### D-43 — A document a tool writes is named by the run, per call

`Run.write_document` names every document a tool writes:
`<kind>[-<discriminator>]-<NNN><suffix>`, numbered by counting the documents of
that kind already in the run. No command composes a path of its own, so a
second call cannot overwrite the first call's answer, and a tool absorbed later
costs two lines of adoption rather than a rename.

Parameters in the filename were considered and rejected: they read well for the
one or two a `propose-areas` call distinguishes and become unreadable at
`match-stops`' four. **They go in the document and in its manifest row
instead** (D-45), which is what makes the name disposable.

Reason: the 1.2v revision's one structural demand is that no tool output is
overwritten and every consumer can name what it read. D-22 records the five
places the run held the opposite.

### D-44 — A number is not a version

`-v<N>` means one document superseded an earlier one — a plan, a day, a request
record, a report. A bare `-<NNN>` means a separate call whose output supersedes
nothing: `areas-cafe-002` answers a different question from `-001` rather than
correcting it. `Run.write_revision` assigns the first, `write_document` the
second.

Reason: two punctuations, two meanings, applied to every document a tool writes,
so a reader needs no per-tool convention to tell a correction from another call
— and a consumer that wants the latest asks the run rather than deciding which
set is current.

### D-45 — The manifest carries a row per document

`manifest.documents` holds, per document: the path, the kind, the
discriminator, whether it is a call or a version, its number, the call's
parameters, `derived_from`, when it was written, and what it supersedes. The row
is written by the same helper that writes the document, so a writer cannot
record one and forget the other, and the kinds are data in the row rather than a
list in the code — a new kind of document needs no change to the shape.
`RunManifest` publishes it (`schema --model manifest`).

`derived_from` names documents **inside this run only**. There is no freshness
field and no second relation beside it: D-06d forbids a run reading another
run's output at all, so there is no second consumer to design for. Cross-run
reuse, if it is ever built, adds its own per-claim freshness record beside this
relation rather than inside it.

Reason: this is the price of D-43. With the parameters out of the name, nothing
else can answer *which call produced this*, and the mapping from a report to a
plan version to the documents behind it is read off these rows.

### D-46 — Run identity is `manifest.run_id`; `--run` stays a path

Every response carries `run_id` in the envelope, set from the run's own
manifest whenever the call named a run and `null` otherwise. `--run` remains a
path: a run id as the argument would need a runs directory to resolve against,
and only `new-run` has one, so accepting an id would put configuration on every
command.

Reason: every response that names a document names it by a path, and a path
alone leaves a reader who did not make the call unable to say which run it
belongs to. Two consequences are rules of their own: containment is checked for
every command that reads a run document (D-30), and `close-run` refuses
`complete` while a required call has no successful event.

### D-47 — A closed run is immutable at the write

`Run.write_json` and `write_text` refuse every write into a run whose manifest
status is not `in_progress`, raising `RunClosedError`, reported as `run_closed`.
One guard on the two methods every document goes through, so a writer inherits
the rule rather than restating it.

Reason: a closed run's artifacts are the record a report was built from, and a
file that changed after the run closed cannot be told from one that did not.
Enforced at the write rather than re-verified by an audit, which is also why
`artifacts()` staying an `rglob` is harmless: the listing is derived, and what
is prevented is the write.

So a run closes only once the rider has accepted the plan (procedure § Working
notes). A correction after the close would land in a new run, which D-06d bars
from reading this one's plan, and every decision R-06 preserves would be lost.
Whether the rider accepted is the agent's judgement: `close-run` cannot read it.

### D-48 — No run is migrated

The helper writes the layout D-43 to D-45 describe and readers accept only it.
A run written before them stays readable as a record and is not an input to the
new tools.

Reason: the alternative is a compatibility branch in every reader, which every
tool added later would inherit. It is also why the traceability demonstration
is an isolated check over a fixture run built through the helper rather than a
replay of an existing run.


### D-49 — A detour is twice the straight-line offset, and no route is found

A detour cost is `2 × offset_m`: the straight-line distance from the track to
the place, ridden out and back. It is **derived, not unknown**, so procedure
§4's invariant is satisfied by a figure rather than by a null — and it is not
an `offset_m` reported as a cost, which is the thing that invariant forbids.
It is `stages.OVERNIGHT_DETOUR_FACTOR = 2.0`; a stop's detour is the same
factor in minutes (D-86).

**It is an estimate and says so.** A straight line is a lower bound on the road
distance, so a detour cost under this rule understates a real one; what it
never does is understate it as zero or omit it. The overnight's figure is a
distance folded into its day, which the speed model then times as riding.

Reason: docs/vision.md specifies no route finding, and a router is the only
thing that could do better. A cost every tool can derive from what a run
already holds is worth more than a correct cost that needs a service, a key and
a network call at the one step that must stay cheap. Revisiting it means
introducing routing, which is a V1.1+ question and is noted as one in
docs/plan/engineering.md.

### D-50 — An Overpass answer carrying a remark is refused

A response with a `remark` is `OverpassIncomplete`, an `OverpassError`, whether
or not it also holds elements. The category is reported as failed through the
path a 502 already takes; nothing is cached; a cached body with a remark is a
miss. It is not retried: the measured timeouts repeated on every attempt.

Reason: Overpass reports a query it gave up on as HTTP 200 with
`"elements": []` and `remark: "runtime error: Query timed out"` (measured
2026-11-10, `natural`, both instances). Accepted, that is a zero meaning "the
server stopped", reported as "no lake within 2.5 km" and cached across runs —
the false negative D-04 forbids. A remark with elements is the same answer cut
short at an unknown point, so its gap figures would be wrong while looking
complete.

**Revisit on evidence, not on taste.** No answer with both a remark and
elements has been observed. `rejected_elements` in the `overpass_query` event
(D-21) is what would show one; keeping a truncated answer, marked incomplete
and uncached, is the softer rule that evidence could justify.

### D-51 — Tag values are matched exactly, one statement per value

`build_query` emits `["amenity"="cafe"]`, `["amenity"="pub"]`, … rather than
`["amenity"~"^(cafe|pub)$"]`. A key with no value list (`historic`) stays a
key-only filter.

Reason: measured on the same vertices, the two forms returned identical objects
and the regex was the dominant cost — `natural` 52 s against 3 s, `supplies` at
2000 m 64.5 s against 7.5 s, and even single-value `toilets` 13 s against 5.7 s
(docs/plan/future.md § *Query cost*). Exact loses only where many values
meet few vertices (`overnight` 5.6 s against 7.2 s); one rule is kept over a
per-category choice worth about 12 s a pass, paid once per track.

The query text changes, so every cache entry (D-20) is stranded once.

### D-52 — A small radius is queried at 1200 m and filtered back

A category whose radius is at most about 686 m — `water`, `rest`, `toilets` —
is queried at `QUERY_RADIUS_FLOOR_M` (1200 m), with vertices spaced
`1200 − radius` apart, and its answer filtered to its own radius with the
centre tolerance it had before (0.75 × radius). Above that the radius is sent
as it stands, at 0.75 × radius spacing. The response reports `query_radius_m`
beside `radius_m`; `places_outside_radius` fires only for a place past the
query radius.

Reason: an exact statement costs the same at 600 m and 1200 m, so the wider
circle is nearly free and buys sparser vertices — measured per km, `water` 2.4×
and `rest` 1.8× faster at 0.75 × R spacing. Spaced by the margin, every track
point is within it of a vertex, so every place within the radius of the track
is inside a circle however the track winds; the 0.75 × r rule only covers ~93%
of the radius on a straight track, and missed 5 `attraction` objects on a
winding one. The ~686 m limit is where the margin stops being wider than the
default spacing, so the floor never adds vertices.

**Known limitation:** categories at or above the limit keep the uncovered
0.75 × r spacing. Closing it needs R > r for them too, unmeasured in exact form.

### D-53 — The categories a rider prioritises are a request field of discovery's own names

`TripRequest.preferences.interest_categories` (D-81) lists the place categories the rider
prioritises, as `places.CATEGORIES` names them. The agent maps the rider's
words onto the vocabulary — *lakes* is `natural` — and the words stay in
`stated`; code holds the vocabulary and the schema publishes it as an enum. A
name outside it, or one named twice, is refused by the model; an assumed value
is refused by `save-request` with the other rider-only fields (D-42). Empty is
the default and means no priority.

**A priority, not an exclusion.** A category the rider named orders the options
§3.1 offers when a name is ambiguous — it never settles a match, which
procedure §3.1 leaves to the rider — and what research spends on first (§5);
one left out is still searched and still eligible. **It does not steer discovery**:
procedure §3 searches its first pass beside §1, what it fetches beyond that is
`extra_categories`' (amended 2026-11-18, D-84), and it sends nothing that came
from the rider (D-19).

Reason: `interests` is free text with no relation to the categories, so what
the rider cares about reached matching and research only through the agent
reading it, and nothing could check either. An exclusion would answer a
different question — whether a run was deliberately narrow (§6) — and would
make a category the rider did not think to name unreachable, which a priority
does not.

Rejected: a field in the rider's own words, which is what `interests` already
is; and a priority that also narrows discovery, which procedure §3's order
forbids.

### D-54 — Rider facts that a tool reads are typed, and grouped

`TripRequest.rider` is a typed group, as `limits` is, of what the rider says
about themselves that a tool computes with. A field joins it when **the rider
states it, a tool reads it, and neither the route nor the run can derive it**.
The first is `avg_speed_kmh`, the rider's own average (A-05a); the second
`rest_minutes_per_hour`, the minutes they say they stop for each hour ridden,
which replaces A-12's hourly figure (slice 7e task 11); the third
`rest_minutes_per_climb_step`, which replaces its climbing figure (slice 8d
decision 1). Either is the breaks' alone: the meal sits beside them (A-12). The
fourth is `meal_minutes`, a meal's length stated with no place ("a major meal
~30min"), which replaces A-12's 30 for the effort model's meal (amended
2026-11-20, 0.16.0, slice 8d closing run 1; a meal at a named place stays a
stop line, decision 1). Every field is
the rider's: `save-request` refuses one recorded as assumed, because an assumed
rider fact is a figure nobody gave and the project's own model is already the
default. Provenance is keyed by the group, as it is for `limits`.

**What stays out.** A tool's own settings — a reach budget, a core factor, a
query budget — are the agent's choices, recorded per call in the manifest
(D-45); repeating them here would give one value two homes. A default the
rider never states is an assumption in § 5, not request data.

**How a tool uses it.** It reads the field from the run's request record
rather than having the value retyped as a flag; a flag stays as an explicit
override, and the response says which of the two it used. `propose-stages` reads
it through `pacing.trip_pacing` and records the request version in its row's
`derived_from`; the day's `assumptions.pacing` says which figures were stated.

Reason: the rider's average reached a run only as prose in `stated`, retyped
into every call that needed it, so nothing could check it and a call that
forgot it planned at the wrong speed without saying so. A field per fact at
the top of the request would grow it without bound; a free-form map of
parameters would lose what a typed model buys — an unknown key refused, the
accepted fields published by `schema`, provenance per field.

Rejected: `custom_params`, a free-form map, for those reasons; and mirroring
every tool flag in the request, which makes it a second home for the agent's
settings.

### D-55 — §3.1 matches a rider-named stop only where no judgement is needed

`resolve-stops` takes the agent's reading of each `mandatory_stops` line, and
of each `locked_decisions` line it read as a stop, and resolves it against one
discovery pass. The agent extracts the name, the kilometre the rider gave and
the category; the tool matches only that. `save-stop-candidates` records the
agent's or the rider's choice afterwards.

- **A name matches when it is equal once folded**: `casefold`, NFKD, combining
  marks stripped, and a table for the letters NFKD leaves whole (ł, ø, đ, ß, æ,
  œ, þ). It is compared with `name`, `alt_name`, `official_name` and
  `short_name`, and the outcome says which matched. Never a substring.
  **The fold is the package's one rule for text** (amended 2026-11-16):
  `text.fold` for every comparison — a query's words, two research claims, the
  terms `overnight_is_area` looks for — and `text.slug`, built on it, for every
  identifier made from a name: a candidate id, a run id, a worker's file name.
  A candidate id from a line holding ł, ø or ß changed with it (`paac-kornow`
  is now `palac-kornow`), so stop candidates written before 0.5.0 with such a
  line no longer validate.
- **A match is one OSM object.** Discovery stores an object once per category
  it matched; the reading's category picks the entry, and an object under
  several categories with no category read is unresolved.
- **A kilometre settles a match and never excludes a candidate.** One object
  answering the name is a match when no kilometre was given, or when it is
  inside the window around it (D-86: a quarter hour of riding at the rider's
  speed, `window_km`); otherwise every option is offered, sorted by distance
  from the kilometre. **It settles a name tie** (amended 2026-11-18, slice 8b
  task 1): of several objects answering the name, the one alone inside the
  window around the kilometre is the match.
- **A category disqualifies only where the reading states one.**
  `interest_categories` (D-53) orders the options offered and never makes a
  match.
- **More than one object is a judgement** — none or two or more of them in
  reach where a kilometre was given, and the reason counts those in reach: the
  line is unresolved, with up to five alternatives — the name's matches, places sharing a whole word of it,
  places of the category within reach — and the total.
- **One order for every option list** (amended 2026-11-18, slice 8b task 14).
  Where the rider's kilometre orders the options, nearest it first. Where none
  does — no kilometre given, or the places in a town — the rider's prioritised
  categories, then nearest the track (`offset_m`, standing in for the detour
  until D-86 measured the detour as time), and only named places are
  listed: an unnamed one gives a rider nothing to choose by, so it is counted
  (`considered_unnamed`, and *N unnamed are counted, not listed* in a reason).
  On route 1 the Żabka 13 m off at km 64.35 had not been among the five
  listed from km 62.27, and Bielawa's food was led by Siesta, 964 m off.
- **A town is read apart from the place** (amended 2026-11-18, D-83): a
  reading's `settlement` narrows a named facility to the town's places, and a
  line naming only a town resolves to it as a position. **A kilometre given
  beside a town wins** (slice 8b task 13), by this entry's rule and with no
  exception for the route's ends: the position is that kilometre with the town
  as its label, and a kilometre outside the town is unresolved with the
  conflict named.
- **Structural checks, run on creation and on every revision**: each reading's
  line is verbatim in its field of the request version read, every
  `mandatory_stops` line has a reading, every place is in the pass by OSM
  reference, and two lines on one place is a warning. A revision changes
  outcomes, not readings; a better reading is a new `resolve-stops` call.
- **A new call keeps what a revision decided** (amended 2026-11-16, slice 8's
  second route, where every call dropped them). A line read the same way as in
  the run's newest version keeps the outcome a decision gave it there, a place
  refilled from the pass; the response lists them as `carried`. A decided
  outcome is marked `decided` by `save-stop-candidates` when it changes one,
  never by the agent's draft, and the tool's own outcomes are made afresh. **A
  line edited without moving its place keeps it too** (amended 2026-11-19, slice
  8d task 11): where exactly one line of the new version reads the same place
  fields — name, settlement, category, `at_km`, kind — whatever its words or
  minutes, and no decision of its own claims it, the decision moves to that
  line, `stop_decision_carried_across_edit` (info). Pass 8b-1's correction
  "…; merge total 40min" changed only the minutes and dropped the lunch's
  place, which an agent missing the warning would have planned at Bielawa's
  node. A decision that cannot be kept — its line gone, read differently, two
  lines sharing its place fields, or its place not in the pass — is
  `stop_decision_not_carried`, a warning naming `settle-stop` to decide it
  again.
- **The rider's minutes travel in the reading** (`StopReading.minutes`), read
  from that line's own words. They outrank every other origin of a visit's
  length, and since a revision cannot change a reading nothing adjusts them; a
  corrected figure is a new request version. None where the line gives none,
  and a range is not read: the agent asks the rider for one figure.

The document is `stops/stop-candidates-v<N>.json`, a revision (D-44), naming
the request version and the pass in itself, its row's `derived_from` and the
response; a newer request version than the one read is a warning. A run cannot
close `complete` without the call, and a request with no stop lines writes an
empty document.

Reason: three of pass 2's five named places reached the plan because the
coordinator recognised them in `places.json` (pass 2 (docs/plan/history.md)), which is
neither cheap nor reproducible, and a match rule held separately by the tool
and the procedure would drift. Code settles what equality settles and offers
the rest, because procedure §3.1 leaves a doubtful match to the rider.

Rejected: substring or fuzzy matching, which settles a doubtful match in code;
a kilometre as a gate, which hides a name the rider gave behind a kilometre
they may have misremembered; a tie-break between two objects of one name
within reach of the kilometre, or with none given — the options are offered
instead; and
a tolerant, folded match of the request line itself, which would blur the one
place a misreading can be traced to.

### D-56 — A plan names what it answers, and validation reads it back

A plan version's row names the request record it answers and the
`stop-candidates` version its stops answer, ahead of the day documents. `save-plan`
takes both by flag, defaulting to the run's newest, and refuses three things: a
run with no request record, a draft whose `request` differs from the record — a
copy that differs is a retyped figure — and candidates resolved against a
different request version than the plan answers.

- **What the run holds is filled, not retyped** (amended 2026-11-16, slice 8):
  a draft with no `request` takes the record's, and every source id a day
  cites, or a worker marked `conflicting` (D-28), that the draft's `sources`
  lack is copied from the run's discovery registers and saved worker results
  (`sources_filled`). An id the run does
  not hold stays missing, so `source_ids_resolve` still fails on it. Slice 7f's
  closing run and both runs of slice 8 merged both into the draft by script.

- **A stop names the candidate it answers** (`PlannedStop.candidate_id`), and
  a line no stop answers is in `Plan.unresolved_stops` with a reason. The join
  is the id, never a name.
- **`request_reaches_the_plan`** fails when a mandatory stop was never resolved,
  when a resolved line is neither a stop nor unresolved, or when the plan names
  an id the candidates do not hold; a candidate in both warns. A plan that names
  no candidates version answered none. Whether a stop sits where its candidate
  resolved is §6's (slice 7e (docs/plan/history.md) task 15), not this check's.
- **`plan_inputs_are_current`** walks the plan's `derived_from` transitively
  and warns on every document a later revision supersedes, naming the newest:
  a plan answering `request-record-v1` when the run holds `-v2` answers a
  request the rider has since changed. It reads the rows' `supersedes`, so it
  needs no clock and is not a freshness policy (D-45). A document reached only
  through the revision that replaced it is not stale — a revision derives from
  the version it revises — and its own inputs are still walked (slice 7e run 2). Re-running the steps
  from the earliest superseded document is the agent's call (§10).
- **Both checks read the plan's own row**, not the run's newest documents, and
  report themselves unverifiable when there is no run or the plan is not one
  of its documents.

Reason: nothing checked that a plan answered its request — three of pass 2's
named places reached the plan because the coordinator recognised them — and a
request the rider corrected left every plan built on the earlier version
looking current. The derivation chain 7d built (D-43 to D-45) already holds
both facts; this reads them.

Rejected: matching plan stops to request lines by name; reading the
newest candidates at validation, which checks a plan against a document it never
claimed to answer; and a supersession that fails, since only §10 can say
whether a revision changes the plan.

### D-57 — Stage variants are proposed whole, and every one is returned

`propose-stages` splits the route into days for §4 and writes
`stages/stages-v<N>.json`, a revision (D-44): a new proposal replaces the
current one, so D-56's supersession check sees a plan built on an earlier one.
It reads the request record, the route-bins table and the pass that table was
built from, and the stop candidates, each by flag defaulting to the newest, and
names each in `derived_from`. Limits come from the request record only. Its one
setting of the agent's own is `--buffer-h`, the trip's contingency (procedure
§6), recorded in each day's pacing and the row's parameters (D-54: a tool's
setting, not a rider fact); `adjust-variant` reuses the proposal's pacing.

- **A day ends in an overnight area**: a run of adjacent route-table bins each
  holding an `overnight` candidate. Closeness to the day's target decides —
  the preferred distance, or the even split where none is stated — and a
  difference of one bin or less is a tie the larger count wins.
- **Day counts** run from the hard minimum to `ceil(total / preferred) + 1`, at
  most four; a fixed `days` is the base, and the smallest count meeting the
  hard limits is added where it falls short. A request bounding nothing tries 1
  to 3 and says so. Distance and ascent minimums are the ceiling of an even
  split and true lower bounds; duration's is an estimate.
- **Four strategies** — `preferred`, `balanced`, `long-first`, `short-first` —
  and identical splits are one variant carrying every tag.
- **Each day is a `DayPlan`** loaded through `schedule.day_load`, the arithmetic
  `evaluate_day` shares: riding at the trip's pace, A-12's budget over the day's
  own legs, the rider's resolved stops at their minutes (zero, and saying so,
  where none were given), the buffer, and the overnight detour folded in
  (D-49). Its `schedule` carries the violations; `day_characteristics` carry
  the figures a day is compared by. Unmeasured climbing leaves a duration limit
  unverifiable, never passed (D-04).
- **Every variant is returned**, a violating one included: `meets_hard_limits`
  is True, None (a limit could not be checked) or False, compliant variants
  first. One summary issue answers the call's question: a warning where some
  variants break a hard limit, an error (exit 3) where none meets them, naming
  the closest miss — every variant still in the document. A variant is a
  proposal; a plan is built on a violating one only on the rider's decision,
  recorded as a new request version, and `hard_limits_respected` is the
  backstop.

`propose-stages` is required for `complete` on every run.

Reason: nothing chose a stage boundary — the rider stated them or the agent
did — and a refusal with no variants hides the figure a rider would change:
82 km against an 80 km limit asks a different question from 300 m of climbing
too many. Code owns the arithmetic and the splits; the order and the
recommendation are the agent's.

Rejected: a preflight before any variant (task 13), whose even-split estimate a
real split supersedes; withholding a variant that breaks a limit; limit flags on
the command; and ending a day at any kilometre, which leaves the overnight area
to be found afterwards.

### D-58 — A variant's days carry their stops, and one variant commits to stretches

`propose-stages` places every variant day's stops through D-40's one step,
with the legs the day was budgeted on, the pass the route table was built
from and `match-stops`' default targets, now `stops.DEFAULT_STOP_TARGETS`.
So a variant's days are `DayPlan`s with their stops, and a chosen variant
becomes the plan's days with no placement left to do.

- **A named variant commits to places.** A rule-placed break takes the place
  in reach the weighted cost chooses, or stays a position carrying its
  search. The rider's resolved stops are decided stops carrying their
  `candidate_id`: a place outcome has its cost and weight reported against the
  place, a position outcome keeps the rider's kilometre with its figures
  unknown. Each day's `schedule.placement` records the budget, the targets,
  the date the hours were read for, and the issues; research runs after §4,
  so nothing was weighed by it.
- **One variant is area-based**: the first variant's split, `area_based`
  true, id `<n>d-area-based`. Each rule-placed break whose stretch holds a
  candidate is a `PlannedStop` with a `span` — the stretch (A-18), the count,
  the source — its options as `alternatives`, its minutes and its arrival at
  the mark; one whose stretch holds none is matched as any other. Decided stops
  are never areas. The overnights are areas in every variant, so the variants
  differ by stops only.
- **An unresolved line makes every day provisional**, each naming it in
  `uncertainties`: with no kilometre, every day is one it could fall in.
- **Each day lists where stopping makes sense**: every D-27 window overlapping
  it, per category but overnight, found at the background itself and
  accepted by A-16's occupancy, each with its `peak_ratio` — its densest
  kilometre over the background. The core factor never changes a window,
  only which are accepted, so that one figure carries every setting and no
  second run or parameter is needed. Figures with no time; which window a
  break or a visit uses is the adjust step's.

Reason: a variant whose days hold no stops leaves §6 to place every one, and
a rider shown variants cannot compare what a day offers. The area-based
variant is the one that leaves the agent most room: a break with its options
and a rough time rather than a place chosen on unweighted tags before any
research. Its stretch is not a D-27 window, because breaks fall mid-route
where windows are weak or absent — on the slice-6a route every window at
factor 2 is a start or end town.

Rejected: an area-based variant with every stop an area regardless of its
candidates (an area of nothing fails `area_stops_name_their_density`);
choosing between place and area per stop by how many candidates are in
reach (a second rule beside the variant that already makes that choice);
density at several core factors as a parameter, which hands the agent a
setting to pick rather than a figure to read; and a window's time budget,
which comes from the rider only (D-83).

### D-59 — The agent's choice of variant is a run document, and the plan is built from it

At the end of §4 the agent records the variant planning continues with:
`select-variant` takes its draft — the `variant_id`, the reason, and what each
other variant gives up (`StageSelection`) — checks it against the run's newest
proposal and writes `stages/selection-v<N>.json`, a revision whose row names
that proposal. A tool reads the current selection; none takes the choice as a
flag. An id the proposal does not hold is refused, and so is a variant breaking
a hard limit: the rider's decision about it is a new request version and a new
proposal (D-57), so the refusal names the violations to take to them.

`save-plan` with neither `--day` nor days in the draft builds the plan from the
selection — the variant's `DayPlan`s, from the proposal the selection names —
with an optional day judgement laid over each, in riding order. A judgement
names the overnight area for the rider, gives the boundary's reason, and adds
assumptions and uncertainties; it never clears a provisional day (D-15). The
plan's row names the selection and the judgements, so `plan_inputs_are_current`
reaches a superseded selection or proposal through them. No field on `Plan`
records the variant: the row states it.

A day carries `boundary_reason`, and `validate-plan`'s
`off_preferred_days_give_a_reason` warns on every day — the last included —
more than one route-bins row (1 km) from the preferred distance without one.
It passes, saying so, where no preferred distance is stated.

Reason: procedure §4 has the agent choose before §5 and §6 read the choice,
so it cannot wait for `save-plan`; and since one proposal holds every variant,
naming a document no longer names a variant. The reason rule (R-07) was prose
nothing checked.

Rejected: `save-plan --variant`, which records the choice after the steps
that need it; a `stages` field on the selection or a variant field on `Plan`,
second sources for what a row states; exempting the last day from the reason
check, a second rule to follow; and reading the tolerance from the stages
document, which a plan on the rider's own boundaries does not have.

### D-60 — §6 adjusts the selected variant, and never adds time

`adjust-variant` takes the agent's draft — every adjustment to the selected
variant, the whole set each time — and recomputes that variant from its own
split, writing `stages/adjustment-v<N>.json`, a revision whose row names the
selection and the research merge it read. `save-plan` builds from the newest
adjustment of the current selection where there is one, else from the
selection, and names it in its row. Three operations, each on one rule-placed
break, named by its `break_id` — its day, kind and riding-time mark, as the
day's `schedule.stops` and each placed stop carry it (package 0.6.0). The id
holds while the marks hold — a rider stop resets the marks after it (D-85),
which makes them a later proposal's breaks — and an adjustment naming a break the variant does not hold is refused
(`break_not_found`), so one written for a break a later proposal absorbed or
re-placed never lands on another:

- **decline** a place: it leaves that day's candidates and the break is placed
  again without it, at its own minutes.
- **settle** a break — a place or an area — to a chosen discovered place: the
  break takes it at its own minutes, and its placement is a decision (D-40),
  the cost and weight reported, nothing ranked.
- **move** a break to a kilometre within A-18's reach of its mark, placed again
  from there at its own minutes (D-65).

**Where a day's time is spent is the agent's; how much a day holds is the
rider's.** A settled place whose stated minutes exceed its break keeps the
break's minutes and is reported, `visit_exceeds_break`, with the extra
minutes as the question to put. Once approved it is a request line with its
minutes, which §3.1 resolves and `propose-stages` counts in the day's load —
so D-38's additions beside the budget now arrive from the request, and a
visit's minutes have one way in. Speed and stop pattern are rider facts
(D-54): a change is a request version and a new proposal, not an adjustment.
No adjustment moves a boundary; re-staging is another selection, or a new
proposal. An adjustment naming a day, a break or a place the variant and the
pass do not hold applies nothing.

Reason: nothing changed a selected variant's days, and the chain that could —
`evaluate-day`, `match-stops`, `assemble-day` — counted a visit twice when one
document was passed to two of its steps. Recomputing from the variant keeps the
adjusted days the proposed days with only the adjustments differing.

Rejected: an *add a visit* operation, which would let the agent add time the
rider never approved; a speed or stop-time override on the command; a
duplicate-stop check in `validate-plan`, against a mechanism this removes;
moving a boundary here.

### D-61 — One chain builds a plan, and the day-level commands are retired

A plan is built by one chain: `propose-stages` → `select-variant` →
`adjust-variant` where a day needs it → `save-plan` (D-57 to D-60).
`evaluate-day`, `match-stops`, `assemble-day` and `propose-areas` are removed,
with `save-plan --day`, which only ever took `assemble-day`'s output. What only
they did moved:

- **A variant day is the full schedule record** — clock times
  (`riding_start_time`, `finish_time`, `day_end_time`), the stop budget's
  derivation, the additions and what placed them, time off the bike at either
  end — because `stages` builds every day through `schedule.evaluate_day`. The
  report reads `finish_time` and `day_end_time` off the plan's day.
- **A rider's stated stop pattern** is `rider.rest_minutes_per_hour` and
  `rider.rest_minutes_per_climb_step` (D-54),
  in place of `--stop-minutes`.
- **`runs.REQUIRED_FOR_COMPLETE`** names `resolve-stops`, `propose-stages` and
  `select-variant`; not `adjust-variant`, since a selected variant may need no
  change.
- **The package is 0.2.0.** Runs written by 0.1 are kept and read as they are
  (D-48); a run's `tool_version` tells the two apart.

Reason: two chains building a day — one per day by hand-chosen spans, one per
trip from the variants — would each need the other's checks, and the older one
counted a visit twice (D-60). Everything a rider sees now comes from a variant
the agent chose and recorded.

Rejected: keeping the flags those commands took. `--target` and
`--reach-budget-m` are project defaults whose verdicts are in docs/plan/slice-9.md; `--date`
is the request's; `--allowance-min` is a time nobody gave (D-83);
`--core-factor` became `peak_ratio` (D-58); a speed or stop-time flag is a
rider fact (D-54). Rejected too: migrating old runs, and a duplicate-stop
check in `validate-plan` against a mechanism that no longer exists.

### D-62 — A preference that names no place lives in `interests`, and no tool matches it

A rider's preference — *point out anything worth a look, as a reminder rather
than a stop* — is `preferences.interests`, their words in `stated`, and where
it names kinds of place, `interest_categories` too (D-53). A tool reads
`interest_categories`, as an order and never a filter: `resolve-stops` orders
the options it offers by it. The free text is the agent's to read and plan by;
no tool matches it, and one shows it: `save-research-plan` echoes `interests`
and `stop_preferences` verbatim beside the plan it saved (amended
2026-11-17, slice 8a).

A `mandatory_stops` or `locked_decisions` line that names no place comes back
from `resolve-stops` unresolved, as a name nothing matched does: the tool does
not tell the two apart, and `StopCandidate` keeps its three outcomes. The agent
decides what the line is — a preference moves to `interests` in a new request
version, the quote kept (D-42); a stop stays a named unresolved constraint,
which makes every day it could fall in provisional (D-58).

**Not in the report and no check, for now.** An interest informs the agent's
decisions and is not dropped silently, but it may be impossible to serve on
the route, so whether a plan served it is not yet a decision a check or a
report section can take. `propose-stages` does not read `interest_categories`
yet: ordering an area break's options by it is the obvious first use, and is
not built.

Reason: an interest reached the plan and nothing read it (the slice-7a map (docs/plan/history.md) D2),
and a field per kind of preference would grow the request without a tool to
read it. Keeping the free text the agent's, and the categories an order, is
what D-53 already decided for matching.

**A preference field a tool reads is admitted** (amended 2026-11-17, D-81):
`resupply_every` and `declined_places` each have a reader, which is what this
decision's reason asked of a field.

Rejected: a field per kind of preference that no tool reads; matching free
text against discovered places; a check that each interest was served.

### D-64 — A run's research is one budget and one register, across its research plans

A run may write more than one research plan — a second pass after the rider
asks for something §5 did not cover — and research is still one thing:

- **The cap is the run's.** `save-research-plan` fills a later plan's
  `retrieval_cap` with what the run's earlier plans left of the budget's, and
  cuts a quota it fills to what the topics before it left
  (`research_quota_cut_to_cap`, warning). A topic left nothing is
  `research_cap_exhausted` and the plan is refused: a quota of zero is a topic
  that may spend nothing. A figure the plan states is still kept, as an
  override.
- **`merge-research` reads every plan.** A result is joined to the topic it
  answered by its worker and, where that worker owns topics in several plans,
  by the topic whose candidates hold every place it returned; ambiguous is no
  topic, reported, never a guess. The spend is checked against the first
  plan's cap, which is the run's.
- **A stop cites what research established about its place.** `adjust-variant`
  reads the newest merge's source ids per OSM reference, and a rule-placed or
  decided stop that takes a researched place adds them to its `source_ids`, so
  `claims_verified_or_leads` can see an `official` source on it.

- **The workers' contract is in the run.** `save-research-plan` writes the
  `WorkerResult` schema once to `workers/contract/worker-result.schema.json`
  and returns its path; the brief names it. A worker has no shell to run
  `schema`, and reading `models.py` for three models cost 90 KB.

Reason: slice 7e task 21's first run wrote a second plan for the Świdnica
visit. It got a fresh test cap and the run spent 11 of 10; the merge read only
the newest plan and reported the first plan's services worker as owning no
topic; and the fortress the first pass verified from the operator's pages
cited only the discovery query, so the plan read it as a lead.

**The package is 0.2.1**, with D-63: a run's stages, research plans and
stops record what 0.2.0 did not — `absorbed_minutes`, a cap net of earlier
plans, research source ids on a stop — so `tool_version` tells the two apart.
**0.2.2** carries the fixes runs 1 and 2 of slice 7e task 21 found: a source
not `used` verifies nothing (D-29), a worker result carries one duration and no
`tokens` (D-36), a revision the plan already replaced is not stale (D-56), a
rider's stop records its `resolution`, and run documents and responses are
written at `output.JSON_INDENT`.
**0.2.3** carries D-63's day-wide meal reach, found by slice 7e's closing run:
a rider's meal anywhere in the day takes the rule meal's place, so a run's
stages hold one meal where 0.2.2's held two.

Rejected: recording the plan a result answered in the result, which is the
writers' adoption of 7d's naming mechanism (done since, package 0.7.0); merging only the newest plan's results, which drops what the first pass
established.

### D-65 — A stop's purpose is read against what is near it, and the agent may move a break

**The rider's priority now also enters the weight** (amended 2026-11-19, D-87): the readings keep naming the prioritised categories first, and the candidates they offer are weighed with it.

Two readings, reported on a stop as its `alternatives` (`StopAlternative`: a
stop that could replace this one, its time the stop's own) and never applied,
both from the one placement step (D-40) when it runs for a named variant
(`place_day_stops(reading_h=AREA_STRETCH_H)`):

- **A rule-placed break** reads its kilometre against the best kilometre within
  A-18's ±15 riding minutes of its mark: per kilometre —
  the route table's unit (D-23) — the discovered places of the categories its
  kind targets (D-25) within reach of the track, the best holding most of the
  rider's `interest_categories` first (D-53), then most in all. The one
  alternative is that kilometre as a `span` with its count; its note states the
  counts against the break's own kilometre, the distance and the riding minutes
  from the mark. None where no kilometre beats the break's own. The area-based
  variant carries no reading: its breaks' alternatives are already their
  options.
- **A rider's stop whose named place does not serve its kind** — a lake for a
  meal, or a line that named no place — lists the places that do, inside the
  window around the stop's position (D-86), best weight first at the arrival hour,
  the rider's priority first, as its alternatives, and says so in its note.
  Never a stretch elsewhere:
  the rider chose where. A pick completes the request (procedure, *Reading user
  input*) as a stop-candidates revision naming the place, the rider's minutes
  kept. A named place that serves the kind gets no reading.

**The agent may move a rule-placed break**: `adjust-variant`'s third action,
`move`, names the break and a kilometre. The break is placed again from there
through the same step, at its own minutes, the day's budget unchanged (D-60);
the breaks after it keep their marks (owner, 2026-11-14, to be revisited). A
move outside the day (`move_outside_the_day`) or further than A-18's 15 riding
minutes from the mark (`move_beyond_stretch`) is refused: further changes where
the day's time goes, which is a request change. `propose-stages` and
`adjust-variant` list the readings the agent has to act on in their response
(`readings`).

Reason: the riding-time mark decides where a break falls with no reference to
what is there. On the example track at the rider's 20 km/h the meal mark fell
at km 27.08 in four kilometres holding no food, 3.6 km past km 22–24 holding 6
of the route's 113 food candidates (pass 1); slice 7e's run 2 and closing run
put the meal at a supermarket at km 34–36. And a rider's "lunch close to
Bielawa Lake" resolved to the lake itself: the restaurants that made it a lunch
were found by hand in the places pass the run already held.

**The package is 0.3.0** with it: a named variant's stops carry these
alternatives, `adjust-variant` takes `move`, and both stage responses list
`readings`, so a
run's `tool_version` tells a run that could read and move from one that could
not.

Rejected: a score combining the counts (D-23 keeps the dimensions apart, and a
weight would be fitted to one route — docs/plan/slice-9.md); a rule that moves
a break (D-86); a reading for the rider's own stop that points elsewhere on the
route; resetting the riding clock at a moved break (D-63); a type of its own
for the readings (`StopNearby`, built and dropped the same day: `StopAlternative`
already means a stop that could replace this one, and the figures it could not
hold as fields — per-category counts, the riding minutes — no check reads).

### D-66 — A validation verdict is a run document, bound to the plan version it checked

`validate-plan` with `--run`, on a plan version the run saved, writes its
verdict as `validation/validation-<NNN>.json`: the plan's path, the overall
status and every check. Its row's `derived_from` names that plan version, which
is the binding. A verdict that cannot be bound — `--run` names a plan the run
did not save, or the run is closed — is `validation_not_recorded` (warning),
and the verdict stays in the response. Without `--run` the call is exploratory
and records nothing, as any calculation tool's does.

`save-report` reads the newest verdict bound to the plan version it names. None,
or one whose status is neither `pass` nor `warn`, is `report_plan_unvalidated`
(warning); a verdict that covers the plan joins the report's `derived_from`.

Reason: a verdict lived only in the response, and `save-report` took the run's
newest plan without asking whether it was validated, so a report could name a
plan whose checks never ran, or ran on an earlier version (FLW-08/09, external
review of 2026-11-08).

**The package is 0.3.1** with it: a run records verdicts, and a reader of one
written by 0.3.0 must not read their absence as a plan never validated.

Rejected: refusing the report (an unvalidated report still serves the rider,
and the warning says what is missing); naming the verdict
`validation-v<N>.json` after the plan (a document's number is its call, and the
plan version is in the row, as for every other derived document); reading the
verdict off `events.jsonl` (the event records the call, not which version it
checked).

### D-67 — Before research, the rider hears what it would spend on, and narrows and adds to it

After §4 and before `save-research-plan`, the agent shows the rider the
selection it would research, from the tools' output rather than its own
composition (procedure §4.1, the funnel's research question): the counts per category the
ranking left (D-78), the ranked names with the prefetch's first line labelled
*Wikipedia* (D-80), the claims each would settle and each claim's lead; for
the services, each day's `supplies_gap` reading and the stretch view beside the
rider's `resupply_every`, and the meal and sole backups the ranking put first (D-88).
It asks what to leave out and what to add. **An addition** is a new request
version naming the place, and the plan carries it as `selected_by: rider` — in
the first research plan, not a second pass. **A declined place** is
`preferences.declined_places` in a new request version with the rider's words
(D-42, D-81), and `save-research-plan` refuses a plan carrying one
(`research_plan_declined_place`). **The decline holds for the whole plan**
(amended 2026-11-20, 0.15.0, slice 8d closing run 1, where the declined
Platforma viewpoint was still a break): stop placement never takes a declined
place, `resolve-stops` refuses a stop line naming one
(`stop_line_names_declined_place`), since the rider has asked for the stop and
against the place and only they can say which holds, and `validate-plan` fails
a stop holding one (`stops_avoid_declined_places`). A declined kind is the rider's words in
`interests`. A rider who keeps the selection, and any reason given, is a note.

That the question was asked is the agent's judgement; no check reads it. The
run shows it in the request versions or the note. No longer experimental
(2026-11-17, slice 8a part 3): slice 8's verdict was that subtraction held, and
the tool output now behind the question makes it predictable.

Reason: pass 1 spent 4 of 12 retrievals on the Świdnica tower and dropped it
once research came back, while three free outdoor candidates matching the
rider's interest in viewpoints got none. The general question alone would not
have caught it — the rider likes viewpoints — and the named heavy spend does.

Rejected: the agent's own prose as what is shown (nothing checks it); the
topic's claims once per topic (they tell no candidate from another); a
category counterpart to `interest_categories` (too broad — the tower is a kind
the rider likes); recording a decline as a note alone (no later step reads it),
as the research plan's omission alone (it does not say why, and the place stays
in `places.json` for a break to land on), or in `locked_decisions`
(`resolve-stops` reads those lines as stops, so "skip the tower" would resolve
to the tower).

### D-68 — A day with room before its deadline is put to the rider, with the buffer as the threshold

`propose-stages` and `adjust-variant` return `spare_time` per variant: for each
day, the deadline, `day_end_time`, the buffer, the room and an outcome.

- **The deadline is the whole day's**: the rider's `max_finish_time` (D-74),
  or the day's start plus `max_day_duration_h`, the nearer where both are set,
  against `day_end_time`, which holds the buffer and time off the bike at
  either end (D-39) — an activity after the ride is still the rider's time.
  Neither set, no deadline and no entry.
- **The room** is the limit less the whole day, the buffer included. Room of at
  least one buffer is `ask`: the rider is asked whether to fill it (procedure
  §4.1). Room under one buffer is `suggest`: close to the contingency, and the
  report may say what it could go to. No room is no entry — the limit check
  speaks. A day whose climbing is unmeasured has an understated duration, so
  its room is `unknown`, never computed.
- **The question is whether, not where.** How much a day holds is the rider's;
  where the time goes is the agent's proposal at §6, first the dense stretch
  the day ends in. A conflict a filled hour causes is reported when it happens,
  by `adjust-variant`'s day verdict and `off_ride_time_passes_the_day_limit`.
- **The answer is a typed record** (amended 2026-11-19, slice 8d decision 7):
  `TripRequest.spare_time_taken`, one entry per day — the minutes the rider
  agreed, their words, and the `mandatory_stops` lines placing them, which
  quote the entry itself rather than a `stated` key. Each entry lists the
  day's labelled windows (D-83), the one the day ends in first, so the
  proposal names a place ("20 min in Świdnica") against the room. `save-plan`
  refuses a plan whose stops answering those lines, joined by `candidate_id`,
  hold fewer minutes than agreed (`spare_time_not_placed`), unless the entry
  carries the rider's release in their own words, as a released lock does
  (D-72). Slice 8's second run turned "yes, 20 min" into four lines spread
  along the route that the rider saw only in the final stop table, and nothing
  read the agreement back.

**A worked example, D-39's.** Run 1 of slice 7e: start 09:00, a hard finish of
17:00 (`max_day_duration_h` 8), a buffer of 1.0 h, and the day free at 13:54.
The room is 3 h 06 min, three buffers: `ask`. The rider takes 90 minutes at the
end of the route. Nothing follows it but the overnight, so it is an after-ride
activity: its minutes are `off_ride_time_h`, outside the `riding_day_h` the
limit bounds and inside `total_time_h`, and `day_end_time` moves to 15:24. The
room is now 1 h 36 min, still at least a buffer. Had the rider taken three
hours, `day_end_time` would pass 17:00 while the riding day stayed inside the
limit — `off_ride_time_passes_the_day_limit`, a warning, at that call.

Reason: run 1's day ended three hours inside its deadline, every check passed,
and nothing put the hours to the rider, who filled them in request v3; pass 1
left an hour unscheduled at its route's densest stretch (km 63.0–64.7, 193
candidates). The buffer is a figure the plan already carries, so the threshold
fits no constant to a route.

Rejected: a margin threshold of its own (a constant fitted to one route); the
agent filling the room by itself (*how much a day holds is the rider's*); a
`validate-plan` check (a lesson is not a check by default); a separate
question per day (one exchange, §4.1).

### D-69 — A value worked out from the rider's words is derived, not stated

Amends D-42. A `RequestRecord` has a third account beside `stated` and
`assumed`: `derived`, request field to the rider's words the value was worked
out from (`from_words`, each quoted) and how (`reasoning`). A key is a request
field or one level into `limits` or `rider` — `limits.max_day_duration_h` — so
a value worked out beside one the rider stated is accounted for on its own. A
field is accounted for when an account names it, or when `derived` names every
one of its subfields that carries a value. Refused: one key in `derived` and
in `stated` or `assumed` (`request_field_derived_and_quoted`). A dotted key
naming a value the request does not set warns
(`request_derivation_names_no_value`). `save-request` reports the count and the
keys; package 0.3.4.

Reason: slice 7f's closing run filed `max_day_duration_h: 8` under `stated`,
with the quote "starting around 9:00 … before train ~17:00h". The 8 is the
agent's arithmetic on two of the rider's statements: as a quote it reads as the
rider's own figure, as an assumption as the agent's guess, and D-42 had no
third place. A derived hard limit is the one a rider is most likely to want
read back, because it is the agent's reading of a constraint.

Rejected: dotted keys in `stated` and `assumed` too (no case yet, and a quote
covering a whole field is what both already hold); deeper nesting (no request
field has it). Not built: nothing downstream reads `derived` yet — a report
saying "from your words" rather than "yours" is the reader it exists for.

### D-70 — A topic with no candidates is recorded, not delegated

`save-research-plan` writes a `WorkerResult` itself for each topic the plan
gives no candidates, at the path a worker's would take
(`workers/worker-result-<worker>-<NNN>.json`), and names them in the response's
`not_delegated`. The result spends 0, carries `delegated: false` — a field
left out of the worker's contract — and in `budget_note` the planner's reason
from the plan's `notes` beside each category's longest gap and what covers it,
read from the discovery pass. `save-worker-result` refuses a result claiming
`delegated: false` (`worker_result_claims_not_delegated`): only the tool
writes one. Procedure §5's "both briefs in one step" holds for the topics with
candidates. Package 0.3.5.

Reason: slice 7f's closing run, pass 2, delegated a services brief with no
candidates; the worker spent about 20k tokens and no retrieval to return the
verdict the planner had written into the brief. The outcome still has to be in
the run, attributable to its topic, and distinguishable from a worker that
looked and found nothing (§5, *Done when*).

Rejected: the coordinator writing the result through `save-worker-result`
(figures retyped by hand, and indistinguishable from a worker's); skipping the
topic with no result (a topic with nothing on record reads as one never
considered).

### D-71 — The newest research plan is answered in full before research is used

`save-worker-result` stamps each result with the version of the research plan
it was saved against (`research_plan_version`, left out of the worker's
contract; `save-research-plan` stamps its not-delegated results, D-70).
`merge-research` refuses, writing nothing, where a topic of the run's newest
research plan has no result stamped with that plan's version
(`research_topic_unanswered`), whether the results are read from the run or
named with `--result`. Results of every plan are still merged together
(D-64): a later pass extends what earlier passes established. `adjust-variant`
refuses where the run holds a research plan and its newest merge was made for
an earlier one, or none was made (`research_not_merged`). A topic a worker
found nothing for is answered by an empty result naming why, so the refusal
never traps a run. Package 0.4.0.

Reason: slice 8's run, pass 2. `save-worker-result` refused the sights result,
and `merge-research` and `adjust-variant`, chained on the same shell line, ran
on pass 1's sights result instead; nothing reported the gap. A rule in the
skill alone is not a check.

Rejected: a warning (it exits 0, so a chained line continues); matching a
result to the newest plan by its worker and places (a pass-1 result whose
places overlap pass 2's candidates would pass for its answer); requiring every
candidate to be researched or named in `failed_research` (a worker may stop at
its quota, and a skipped candidate is already reported there).

### D-72 — A new request version keeps every lock, or names the rider's release

`save-request` compares the record it is given with the run's newest request
version. Every `locked_decisions` line there is either carried verbatim or named
in the new field `released`: the line, and the rider's own words giving it up
(`LockRelease`). A lock that is neither is refused, and nothing is written
(`request_lock_dropped`). So is a line both released and still locked
(`request_lock_released_and_kept`). A release that names no lock of the
previous version warns (`request_release_names_no_lock`). Lines compare
verbatim, so a reworded lock counts as a dropped one plus a new one, and the
release of the old wording is what shows that. The response names the version
the locks were checked against (`locks_checked_against`). Package 0.5.0.

Reason: R-06 had no check. Slice 7e named the gap, and slice 8's task 3 is
where it lands. Without the check, a correction that relaxes a decision the
rider accepted reads exactly like one that keeps it.

Rejected: a check in `validate-plan`, because the plan copies one request
version and cannot see the one before it. A warning, because it exits 0, so a
dropped lock would still reach a plan. A lock matched by meaning, which would
be a paraphrase passing for the rider's decision.

Not settled here: a lock on a stop that is already placed. A locked line naming
a place is read as a stop, and a stop line with no minutes takes the
zero floor; D-85's lock case keeps a folded mark's minutes instead.

### D-73 — Discovery does not query a bare bench

The `rest` category matches `amenity=shelter`, `tourism=picnic_site`,
`leisure=park|picnic_table`, `highway=bus_stop` and `public_transport=platform`,
and no longer `amenity=bench`. A bus stop's `bench=yes` is still a kept tag
(`survey.KEPT_TAGS`), what tells a seat from a bare pole. The `rest` queries
change, so each track's `rest` entries are re-queried once (on
`example/single-day.gpx` the split moves from 60 + 30 vertices to 70 + 20).
Package 0.5.0.

Reason: benches were most of the category on both routes — 315 of 498 `rest`
places on the first — and none of what a question, a brief or a break asked
for; an unnamed bench winning a rest break is the noise slice 8's places
reading kept filtering out by script (owner, 2026-11-16). Slice 8's verdict on
the `rest` extent was "held" on gap length alone; this is the owner's call on
what the places are worth, not a measurement.

Rejected: keeping benches in the pass and hiding them in `query-places` —
density windows and placement would still count them, and two readings of one
pass is the duplication a view exists to remove.

### D-74 — A finish the rider gives is a clock time, not a duration

`DailyLimits` holds `preferred_finish_time` and `max_finish_time`: the clock
time the rider's **whole** day ends by — riding, breaks, the buffer and the time
off the bike at either end (D-39). "Finish 15:00 at latest" is
`max_finish_time: "15:00"` under `stated`; "train at 17:00" is a finish the
agent works out, under `derived` (D-69). `max_day_duration_h` keeps its own
meaning, the hours of the riding day (D-39), and is no longer worked out from
a start and a finish.

- **Checked against the day's end**: `schedule.check_finish` compares the whole
  day from the day's start with the clock time — `max_finish_exceeded` an
  error, `preferred_finish_exceeded` a warning — in each day's schedule and in
  `validate-plan`'s `hard_limits_respected`. A finish at or before the start is
  the next day's.
- **The deadline `spare_time` reads** (D-68 amended): the finish time where one
  is set, the nearer of it and the duration limit where both are.
- **The split and the fewest days** read day 1's start against
  `max_finish_time`, as an estimate; each day's own start is what its schedule
  checks.

Reason: slice 8's second route derived `max_day_duration_h` 6.67 from "finish
15:00" and a riding start of 08:20, the riding day D-39 bounds, while D-68 read
the same figure from the day's start, 08:00: one field, two starts, and the
room before the train reported 20 minutes short (28 against 48), which turned
`ask` into `suggest`. A soft finish had no field at all and lived in `notes`.

Rejected: amending D-68 to count from the riding start — an after-ride walk
would then stop counting against a train it can miss; a duration worked out by
the agent, which is the arithmetic that was wrong. Refined later if a case
needs it (owner, 2026-11-16).

### D-75 — A day carries the sun's times, computed, not remembered

`propose-stages` and `adjust-variant` give each day `schedule.daylight`:
sunrise at the day's start point, sunset and the end of civil twilight at its
end point, on the day's date, in the request's `time_zone`, with the method and
its limits stated. The arithmetic is `clock.sun_times` — NOAA's sunrise
algorithm, within a few minutes between the polar circles — in `clock`, the
shared module for clock arithmetic (`add_hours`, `finish_window_h`). The
positions come from the request's track, read by the command, because the route
bins carry kilometres and no coordinates.

- **Unknown, never guessed**: no `time_zone`, no `start_date`, an unreadable
  track or a sun that does not cross the horizon gives `known: false` and the
  reason.
- **`finish_after_dusk`, a warning**, where the riding day's `finish_time`,
  buffer included, is after civil dusk. Whether a day has to end in daylight is
  not decided (docs/plan/engineering.md § *Daylight*), and an unstated rule is
  not a hard limit.
- **`TripRequest.time_zone`** is an IANA name, refused where the system knows no
  such zone. The agent assumes it from the route's country, labelled, unless
  the rider names it.

Reason: slice 7f's closing run and both of slice 8's runs printed a sunset from
model knowledge ("about 15:50", "dark around 16:00"), the one kind of figure the
skill forbids, because nothing in a run held one. Sun times follow from a
position and a date, so they are code's (owner, 2026-11-16), and a weather
service is not needed for them.

Rejected: a time zone derived from the track by a dependency (timezonefinder),
which the owner declined for a request field; a fixed UTC offset, wrong across
a daylight-saving change; sun times from a weather service, which would vanish
whenever the service is absent.

### D-76 — A claim is from a fixed vocabulary and carries one of six statuses

A research topic's claims are drawn from `identity`, `access`, `visit_forms`,
`hours`, `visit_minutes` and `water_available`, replacing free text.
`CLAIMS` in `models.py` gives each the funnel step that asks it (the prefetch's
shallow confirm for `identity`, research for the rest; D-78) and its bar: the source tiers a `confirmed`
status may rest on — `official` only for `access`, `hours` and
`water_available` (D-29). A worker's candidate and a merged candidate carry
`claims`, one `ClaimFinding` per claim answered: a status, the sources it
rests on, and a value shaped by the claim (minutes, a list of forms, one line).

- **Statuses**: `lead`, `confirmed`, `contradicted`, `not_found`,
  `not_applicable` (no hours apply: a park, a ruin seen from the road). Any but
  `not_found` cites a source; `lead` and `confirmed` state a value. `unasked`
  is never written: it is what a claim no finding answered reads as
  (`MergedCandidate.status`). A closure is `contradicted` on `identity` or
  `access`, and a lead until an official source settles it (D-40).
- **The merge never picks** (`research.merge_claims`). `not_found` gives way to
  any other status; findings agreeing on a value are one claim, `confirmed`
  where one confirmed it; any other difference in status or value is
  `contradicted`, with no value, every finding kept and the newest plan's
  first. `merge-research` reports, per claim, how many candidates stand at
  each status (`data.claims`), and every contradicted claim
  (`merged_claim_contradicted`, a warning).
- **`save-worker-result` reports**, as warnings, a claim the topic did not ask
  for, an asked claim a returned candidate leaves out, and a `confirmed` claim
  citing no source its bar admits (`worker_claim_not_asked`,
  `worker_claim_unreported`, `worker_claim_below_bar`).
- `visit_minutes`, `visit_minutes_source_id` and `visit_time_unknown` are
  retired from the candidate models: a visit's cost is the `visit_minutes`
  claim.

Reason: one boolean, or one figure per field, could not say "identity:
confirmed, hours: unknown", the state nearly every candidate is in after a
shallow pass, nor *no hours apply*, which the sights worker's runs kept
meeting (slice 8a, docs/plan/history.md). Free-text claims were
compared by folding and checked by nothing else.

Rejected: a merge that keeps the stronger status (it picks); a confirmed claim
below its bar rewritten to a lead at save (the worker's words are the record,
and the warning says what they are worth); `unasked` as a status a worker may
write (it is the absence of an answer, not one).

### D-77 — Every candidate gets one retrieval before any gets a second, and none more than its cap

A research topic's quota is spread inside it: every candidate gets at least
one retrieval (the floor), every candidate's one is spent before any
candidate's second (breadth first), and no candidate takes more than the
topic's `candidate_cap`, X. `save-research-plan` fills X as it fills the
quotas, `max(2, 2 × ceil(quota / candidates))`, with `candidate_cap_reason`; a
cap the plan states itself is an override and needs its reason
(`research_candidate_cap_unexplained`). A topic listing more candidates than
its quota cannot meet the floor and is refused
(`research_candidates_over_quota`), so ranking and cutting the list comes
before the deep pass.

The spend is attributed per candidate. A worker's `Source` and each
`failed_research` entry name the candidates they served in `candidate_refs`,
and a retrieval serving two counts for both; `research.candidate_spend`
derives the figure from those records, leaving out what was carried in from
the discovery register (D-41). A candidate left at zero says why in
`not_researched`: `quota_spent` or `nothing_searchable`. A ref naming no
candidate of the topic or the result is refused
(`worker_candidate_ref_unknown`).

`save-worker-result` reports, as warnings since the retrievals are spent,
a planned candidate at zero with no reason (`worker_candidate_below_floor`), one
over its cap (`worker_candidate_over_cap`), and a second retrieval while a
candidate still owed its one had none (`worker_not_breadth_first`, from the
counts and from `Source.retrieved_at`; a failed search has no time and counts
for the floor only).

**Amended 2026-11-18 (package 0.10.0): the order is handed over, not left to
the worker.** The brief lists the rider's candidates first, then the
planner's in the plan's order, and carries `first_round`: the candidates still
owed their one retrieval, in that order, a prefetched one left out since its
page was its one (D-80). A rider's candidate left at zero, whatever its
`not_researched` reason, is `worker_rider_candidate_unresearched` (warning).
Slice 8a's run: with the rule in the contract alone, both workers broke the
order, one went over its cap, and the rider's meal shop got nothing while a
ranked supermarket got three. Still warnings, for the reason above.

Reason: D-36's quota bounds a topic and nothing inside it. In every run slice
8a measured, one place took the topic's budget and 2–6 candidates got none;
slice 7f's closing run spent 7 of 12 on the fortress, and the rider's two
palaces then cost a second pass of 11. X is a starting figure (owner,
2026-11-17). **Kept after slice 8a's two runs on route 2** (2026-11-18): X
was 2 in both topics. The first run's services worker took 3 for one Dino;
the second run's workers kept every candidate at 2 or under. Revisit when a
topic's quota is well above its candidate count, where the formula first
gives more than 2.

Rejected: a cap alone (the first candidates still take the quota before the
last is reached); the cap as a sentence in the brief (nothing checks it); the
spend reported by the worker beside its records (it could disagree with
them); a singular `candidate_ref` (a page serving two candidates could count
for one).

### D-78 — Code ranks a day's candidates by priority and spread, and the plan cites the ranking

`rank-candidates` is the cut and the order of the research funnel, per topic over
one day's span, and writes `places/ranking-v<N>.json` as a revision over the
discovery pass (`ranking.rank_candidates`). The topics are the funnels:
`research-sights` reads `attraction` and `natural`, `research-services` reads
`food`, `supplies` and `water`.

The funnel's five steps are named, not numbered, here and in the code (owner,
2026-11-20; package 0.17.0):

| Step | Where | Produces | The claim it settles |
|---|---|---|---|
| the cut | `rank-candidates` | the places kept; a cut one with its reason | none: facts discovery holds |
| the order | `rank-candidates` | the ranked order, per span | none: a derived order, reproducible |
| the prefetch | `prefetch-references` (D-80) | each candidate's own reference | `identity`, the shallow confirm (D-76) |
| the research question | procedure §4.1 (D-67) | the rider's narrowing, additions and declines, in the request | none: the rider's input is the filter |
| the selection | procedure §5, `save-research-plan` (D-77, D-79) | the research plan, its briefs, the workers' research | every other claim, at D-29's bar |

- **The cut is on facts discovery holds**: a minor kind
  (`historic=wayside_cross`, `wayside_shrine`, `memorial`, `tourism=artwork`;
  sights only), or unnamed (sights only — an unnamed shop stays and ranks
  below a named one). A cut place is kept in the ranking with its reason,
  counted per reason and per minor kind. Its offset is no reason (amended
  2026-11-19, D-86): the category radius is the one bound, and a place 1.6 km
  off is a visit's to weigh by its detour, not the ranking's to cut. A ranking
  recorded before then may carry `out_of_reach`, D-31's 500 m cut.
- **The order is by the rider's priority, then spread**, never by a tag
  score. The priority is `interest_categories` (D-53) through
  `places.priority_rank`, the one helper `stops` and `resolve` also read. The
  day is cut into one equal span per retrieval of the topic's budgeted quota
  and the spans are filled round-robin. A run of consecutive 1 km bins each
  holding at least `CLUSTER_FACTOR` (3) times the day's median per occupied
  kilometre, **counted in reach** (cut by kind or name or not), is a cluster
  when the cut kept at least two of its places: one ranking entry with its
  span, its members and a representative, which carries its rank — the first
  member in the order that carries a `wikipedia` or `wikidata` tag the prefetch
  can fetch, else the first. The ranking reports the dense and near-miss bins
  with their counts, so the factor is fitted from it.
- **The pass-by list** is the ranking's: unnamed viewpoints, peaks and passes
  in reach, at most five per day, spread over it (D-27).

`save-research-plan` refuses a plan when the run holds no ranking
(`research_plan_without_ranking`) or the newest ranks another day
(`research_ranking_other_day`), fills `ranking` and `ranking_version` and each
candidate's `rank` and `cluster`, and reports a planner's candidate taken from
outside the ranked order — cut, absorbed into a cluster, not held, or ahead of
one it skipped — without a `note` (`research_departure_unexplained`). A
rider's candidate is its own reason.

**Amended 2026-11-18 (package 0.11.0).** A candidate of either kind that
the ranking cut as `unnamed` is reported at `save-research-plan`
(`research_candidate_unsearchable`, a warning): it has nothing a worker can
search, so the report comes before the spend instead of after it, as
`worker_rider_candidate_unresearched`. Slice 8a's second run: the rider's two
unnamed viewpoints reached the sights brief and came back
`nothing_searchable`.

Reason: the plan's candidate list was one person's reading of hundreds of
places, and in every run slice 8a measured the rider added the places research
missed at a second pass's cost. A tag score put the fortress 39th
(docs/plan/engineering.md § *Systematic candidate selection*), so the ranking
is read and departed from, never trusted. The reach, the cluster factor and
the minor kinds were starting figures. **Kept after slice 8a's two runs on
route 2** (2026-11-18), unfitted, because two runs on one route can fit
nothing:

- *Reach, 500 m.* Both runs left 106 sights and 30 services between 500 and
  800 m, against 95 sights on route 1. The ones listed were unnamed ponds and
  parks, the dragon sculptures and the shops of Żmigród's centre. No plan
  wanted one, and the rider named none. Revisit when a rider names a place in
  that band.
- *`CLUSTER_FACTOR`, 3.* Both runs gave Żmigród km 0–2, km 24–25 and
  km 56–57, the three centres expected. The km 24 cluster stood for its
  museum rather than its viewpoint, a choice of representative, not of factor.
- *The minor kinds.* 52 cut on route 2 (wayside crosses 15, shrines 15,
  artworks 14, memorials 8); neither rider asked for one.

Rejected: ranking inside `find-places-along-route` (re-ranking would cost a
live query); a tag-prominence score; dropping cut places from the document
(the pass-by list and a rider's interest both read them); a request field
restoring a minor kind (the plan's note is the departure); density over every
place the corridor holds (off-track hills raised route 1's median to 9.5, made
a pass a cluster and left the fortress out at every factor).

### D-79 — A worker's brief is derived from the research plan, stored, and carries no why

`save-research-plan` emits one brief per topic with candidates,
`workers/brief-<worker>-v<N>.json` through `write_revision`, with the plan,
the ranking, the prefetch and the merged candidates it read in
`derived_from`, and `research_plan_version` inside (`brief.derive_brief`).
Its schema is `workers/contract/worker-brief.schema.json`, beside the
result's. Nothing edits a brief: a wrong one is fixed in the plan and emitted
again. The delegation names the worker and the brief's path.

Per candidate it carries the OSM reference, discovery's name, `at_km`,
`lat`/`lon`, the rank, `selected_by`, the discovery source ids, the tags in
two maps — `starting_points` (`website`, `wikipedia`, `wikidata`, opened
directly, D-19 not in play) and `leads` (every other tag, to confirm or
contradict) — the planner's `note` as its `question`, a cluster's span and
members, the prefetch's summary, and **only the claims the run's merged
research has not yet `confirmed` or found `not_applicable`**; a candidate with
none left is out of the brief and named in `settled`. The brief also carries
the ride date, never a passing time, the quota, the floor, the cap, the
contract, an output path beside the run, and whether the prefetch was used.

It carries no rider text and none of the plan's `notes`: the rider's
preferences reach the worker as the claims and the questions, which retires
D-18's question of where the rider's words end inside a brief.

**Amended 2026-11-18 (package 0.10.0).** The brief's candidates are in
spending order with `first_round` (D-77), and a prefetched website's entry
names its readable `text` (D-80). Beside the result's schema,
`save-research-plan` writes `workers/contract/worker-result.example.json`, a
valid `WorkerResult` built from the models (`brief.example_result`) showing
every field a worker writes. The worker copies its shape and opens the schema
only for a field it lacks. Slice 8a's run: each worker read the 16.6 KB schema
before any search, and composing the result was the costliest turn (33k of the
sights worker's 56k output tokens).
**Amended again 2026-11-18 (package 0.11.0): the example names no real
place.** Its places are placeholders: an `Example` name, an id below 100, an
`example.org` page. Drawn from route 2's run, its "Krzyż Pokutny Siedlec" was
searched by a sights worker on route 2 (slice 8a, second run). A test holds it
to no word of a tracked example route's name. **And the brief names it**, as
`example`, ahead of `contract`, the schema, which is now described as the
place for a field the example does not show. In the same run both workers
still read the schema: the brief named it as the contract and the example
nowhere, and the contract text said a brief whose contract was missing could
not be fulfilled.

`save-worker-result` reads the worker's brief for the newest plan: it stamps
`WorkerResult.brief` and refuses a result naming another
(`worker_brief_mismatch`); refuses a claim the brief did not ask of that
candidate (`worker_claim_not_asked`, an error against a brief and a warning
against a topic); flags a candidate the brief does not hold as an addition
(`worker_candidate_not_in_brief`); checks the floor against the brief's
candidates; resolves the brief's prefetched records as it does the discovery
register's (D-41); and measures `elapsed_since_plan_s` from the brief's
write.

Reason: every brief so far was prose retyped from the plan, so a result that
looked wrong could not be traced to what the worker was asked
(docs/plan/history.md, passes 1 and 2). Everything a brief needs is in the
run, so a derived one cannot restate a name wrongly or mislabel a lead.

Rejected: an authored brief checked after the fact (two copies of one
selection); the rider's quotes in the brief (the worker is the simpler model
and needs only the task); passing times (whether the rider passes inside the
hours is §6's reading).

### D-80 — The prefetch is code, bounded and monitored, outside A-17's cap

`prefetch-references` fetches each ranked candidate's own references, in
rank order up to `--limit` (20): the Wikipedia REST summary by its
`wikipedia` tag, or by its `wikidata` tag's sitelink, and its `website`. It
saves each raw response under `workers/prefetch/`, a `Source` per fetch
(Wikipedia `crowd_sourced`, a website `unknown`, each naming its
`candidate_refs`), and `workers/prefetch-<NNN>.json` with what was fetched,
each fetch's first line, what failed, and the elapsed time. It asserts
nothing: the summary reaches the worker as a source the run holds, and the
claim stays the worker's (D-11). A prefetched summary meets its candidate's
floor (D-77) without spending the quota, and the merge counts it as no
worker's spend.

Bounded as discovery is: one user agent, a 10 s timeout per fetch, a 1 s
pause between fetches, the limit per call. Not counted against A-17, which
bounds the agents' retrievals; monitored instead, the call in `events.jsonl`
and its fetches and time in the response. `save-research-plan --no-prefetch`
switches it off for comparison: the briefs then carry the same references as
`starting_points` only, and each records which way it went. A prefetch made
from another ranking than the plan's is left out of the briefs
(`research_prefetch_other_ranking`). The call may run in the background while
the rider is asked §4.1's question; the plan is saved after it.

**Amended 2026-11-18 (package 0.10.0): a website is also kept as its
readable text.** Beside the raw response, `prefetch-references` saves
`workers/prefetch/prefetch-text-<kind>-<call>-<fetch>-<NNN>.md`: the page's visible
text with its links, scripts and markup dropped, a table row on one line,
bounded at `MAX_TEXT_CHARS` (`prefetch.page_text`). Nothing is extracted or
judged: what the page says about hours or access stays the worker's to read
and settle (D-11). The brief names the file per prefetched entry, the worker
path hook admits it, and reading it is no retrieval. Slice 8a's run: the brief
carried only a website's first line (a name, a chain's slogan, or nothing),
so the services worker fetched again a page the run held. A website stays
tier `unknown`, and every URL is still fetched once per call, a chain's
homepage included. The raw and the text are named for the fetch, as its source
id `prefetch-<call>-<fetch>` is (amended 2026-11-18, package 0.11.0): named
after the first candidate it served, a chain's page shared by every store read
to the worker of another store as a wrong mapping (slice 8a, second run).

**`prefetch` is the second module that touches the network**, imported only
by `cli_research` and not through `overpass`
(`tests/repo/test_architecture.py`). What it fetches is what OpenStreetMap
holds, so D-19 is not in play.

Reason: slice 7f's closing run spent 11 retrievals learning from Wikipedia
that two palaces are ruins, the claim a structured lookup makes for nothing.
A fetch by code is in the run — raw response, `Source`, a spend that is
counted rather than asserted — and testable offline.

Rejected: an MCP server (the run sees no call, no response and no source
until a hook records it; docs/plan/future.md § *Wikipedia as a funnel
stage*); the worker's fetch counted against its quota (what the prefetch
exists to avoid); counting the prefetch against A-17 (the cap is the agents').

### D-81 — The rider's preferences are one submodel, each field saying who reads it

`TripRequest.preferences: RiderPreferences`, beside `limits` and `rider`. Its
rule: the rider states it, and it shapes what the plan offers rather than what
the rider can ride (`limits`) or how they ride (`rider`, D-54).

| Field | Read by |
| --- | --- |
| `interests` | the agent (D-62); echoed by `save-research-plan` |
| `interest_categories` | `resolve-stops`, `propose-stages`, `rank-candidates` (D-53) |
| `stop_preferences` | the agent; echoed by `save-research-plan` |
| `declined_places` | `save-research-plan`, which refuses a plan carrying one; stop placement, which never takes one; `resolve-stops` and `validate-plan`, which refuse one (D-67) |
| `resupply_every` | `query-places --stretches`, and whether `propose-stages` reads a supplies gap (D-88); with `minutes`, stop placement (slice 8d) |
| `break_every` | stop placement, in place of the effort model's marks (slice 8d) |

`declined_places` holds OpenStreetMap refs (`way/123`), each once, read by the
agent from the rider's words, which stay in `stated`. A rhythm's spacing is a
`RouteInterval`, `km` or `minutes`, exactly one: the unit the rider used, since the runs said
both; a reader turns minutes into a distance where it needs one and says at
what speed. **The two rhythms** (amended 2026-11-19, slice 8d decision 2):
`break_every` and `resupply_every` are one shape, `StopRhythm {every, minutes,
prefer}` — the spacing, the length of each stop, and the categories it should
settle on. What an unstated length means is the field's: a break rhythm's is
the effort budget's share (A-12); a resupply rhythm's is no stop at all, the
shops listed as backups between the plan's stops, because a stop is time the
rider did not assign and a shop stop's length is neither a break's nor the
effort budget's. A record written before 0.14.0 holds the bare interval as
`resupply_every` and reads as `{every: <interval>}`, backups, what it meant
then. Every field is the rider's: `save-request` refuses any of them
assumed (`request_decision_assumed`).

**A provenance key may reach one level into `limits`, `rider` or
`preferences`** in `stated` and `assumed` as it already could in `derived`
(D-69): `"preferences.interests": "castles would be nice"`, so each preference
keeps its own quote and an amendment drops only the changed one's.

Requests in run directories are not migrated: a run recorded before 0.9.0
reads under its own `tool_version`.

Reason: three top-level fields read by different steps, two more that slice 8a
needed, and nothing saying which a tool reads. `resupply_every` was the rider's
"resupply about every 30 min" landing in `stop_preferences`, which nothing
reads; a decline lived in `interests` (D-67's experiment), which no tool could
enforce.

Rejected: the new fields at the top level (the request grows a field per
need with no grouping saying whose it is); `resupply_every` as one figure in
km (a rider in minutes would have the agent convert it, a figure nobody gave);
a declined place by name (a name matches several objects; the ref is what a
plan's candidate is).

### D-83 — A settlement is a category that labels the route, not a service

Discovery queries `place=city|town|village|hamlet` as the category
`settlement`, at 1.5 km (the `supplies` radius, a starting figure), with
`place` kept as a tag so the rank is read from the place. It is the one
category with `Category.service` false (`places.LABEL_CATEGORIES`), and that
flag keeps it out of every reading a service feeds: it has no gap of its own,
covers no other category's gap (`survey.gap_coverage`), gets no density window
(`stages.route_windows`, beside `overnight`), and is no stop line's match in
`resolve-stops`. Three mapped restaurants in a town are still three mapped
restaurants (D-11, D-29, L-08); the town's name adds no promise.

Cost (slice 8b task 4, D-24's budget of 420): one request on each single-day
route — 176 statements over 64.7 km, 284 over 96.2 km — and two over the
180.9 km multi-day track (420 + 80), about a tenth of each pass's statements.

**The label is span membership** (slice 8b task 7). A D-27 window is called by
every named `place` node whose `at_km` falls inside its span, by rank (city,
town, village, hamlet) and then route order — *Świdnica*, or *Rudnica,
Grodziszcze* — and an area break the same way over its span; a point stop by
the nearest node within the settlement radius (`settlements.label_point`, the
straight line `hypot(along, offset_m)` from the stop's point on the route). No
node, no label: an empty `settlements` is a kilometre range, never a town; a
pass that did not search settlements leaves it None. Beside it, `near` gives
each searched service category a count and up to three names — inside the
span, or within the radius of a point stop, nearest first. D-78's minor kinds
(memorials, wayside crosses and shrines, artwork) are counted and never named
(slice 8b task 15): Świdnica's and Bardo's names had been led by memorials. A window keeps its
span, its `at_km` and its cost: the label adds no reach point and no radius.
A day's windows carrying one label are grouped under one name
(`DayCharacteristics.settlements`, the stage responses' `settlements` rows):
route 1's Świdnica windows of four categories read once, at km 63–64.7. A
group is listed only where one of its windows is a service's or an
attraction's (slice 8b task 10); a group of `natural` windows alone — ponds
around a village — is left out of the day's list, and its windows, stops and
area breaks keep the label. On route 1 that leaves out Żdanów, Jemna,
Rudnica/Grodziszcze, Piskorzów/Dorotka and Lutomia Dolna/Stachowiczki, and
keeps Bardo, Bielawa, Pieszyce, Krzyżowa, Opoczka/Makowice and Świdnica.

**The empty settlement is a result** (slice 8b task 8): a labelled stop whose
every searched service category counts nothing around it reads *Jemna: a
mapped settlement, nothing mapped in it.*, in its notes and the stage
responses' `settlement_reading` — a village whose shop nobody mapped, not road
with nothing there, which reads *Nothing mapped here, not even a settlement.*
(`settlements.empty_reading`). Where something is mapped the counts say it, and
where nothing was searched nothing is said.

**A town in a stop line is a field of its own** (slice 8b task 9):
`StopReading.settlement`, the agent's reading, never split out of a name in
code — that would guess at the rider's words. The town is the `place` node
answering the name, folded as every match is (D-55); two nodes of one name are
a judgement. Its places are those inside the D-27 windows labelled with it,
computed by `resolve-stops` from the pass's own route-bins table, or, where it
has no window, those within 1.5 km of its node — a hamlet and a city alike; a
radius per `place` rank is the alternative kept in docs/plan/engineering.md.
A line naming a facility is matched among the town's places only, by D-55's
rule. A line naming no facility resolves to a position with `settlement` set
and what of its category is in the town listed (named, nearest the track
first, the unnamed counted: D-55), with no reach test and no detour: the name
stands for the route's stretch through the town, not for the node. **The
position is the kilometre the reading gave, where the town holds it** — inside
one of its windows, or within 1.5 km of its node where it has none — and the
node's `at_km` where none was given (amended 2026-11-18, slice 8b task 13). A
kilometre outside the town is unresolved, the two named: *"30min in Bardo"*
read at km 0 had resolved to the node's km 0.52, past `OFF_RIDE_TOLERANCE_KM`,
so a walk before the ride read as a break in it. A planned stop resolved so is
called by the town and cites the `settlement` discovery source its node came
from. On
route 1 *"snack in Żabka in Świdnica"* offers Świdnica's 18 Żabkas and none
from the route's start, and *"lunch in Bielawa"* resolves to Bielawa at km
38.2 with its food places.

**A window's time comes from the rider only**: a stop line (*an hour in
Świdnica*) or a spare-time answer (D-68). A-16's sixty minutes stay a density
threshold and never become stop time; an allowance derived from a window would
be a time nobody gave.

Rejected: an administrative boundary or `addr:city` as membership
(docs/plan/engineering.md § *A settlement is a category*).

### D-84 — Discovery searches a first pass; the request fetches the rest, and an unfetched category is not searched

`find-places-along-route` searches the first pass — `food`, `supplies`,
`rest`, `attraction`, `natural`, `settlement` — whatever the request says, and
before one exists. The rest is fetched on demand, and **the trigger is the
request record, never a flag** (D-54's rule for a rider-owned fact; the
`--categories` option is removed): `overnight` for any request that is not a
single day (`days != 1`), and the categories in
`preferences.extra_categories`, which the agent maps the rider's words onto
(*water every 20 km*, *toilet stops*), the words in `stated`. The schema accepts
only the on-demand categories there (`places.ON_DEMAND`).

**A call carries what the run's newest pass answered and fetches what is
missing**, into a new pass: a category it answered (`ok`) with the same track,
radius overrides, spacing, query budget and endpoint is carried with its
source records; one that failed, was not searched or was searched otherwise is
fetched. The row names `fetched` and `carried_from`, and the pass is derived
from the carried pass and the request record. `--refresh` carries nothing.

The response's message says what the call fetched beside the counts: how
many categories came from the cache, with the entries' age range, how many
were queried, with their time, and how many were carried (slice 8b task 12) —
route 1 replayed offline reads *6 categories: 6 from cache (2 h-5 days old)*.
Run `20261118T172107Z` had told the rider a pass was all cached while `rest`
was queried for 125 s.

**A category not searched reads as not searched, never as none found** (D-04):
`CategoryResult.searched` false, `status: not_searched` with no figure in the
pass and the route-bins table; listed in every gap's
`longest_gap_unknown_categories` and said apart from a failure in the gap's
sentence; named in the response's message; left out of `discovered_places`'
categories, so a break searching it says *not searched*; written by
`save-report` as a *Not searched* row per category into the report's Source
register, from the pass the plan was derived from (slice 8b task 11), not left
to the prose; left out of
`query-places --stretches`, which names it, and of the day's `supplies_gap`
reading, which is unknown rather than read where supplies was not searched
(D-88). `propose-stages` refuses a request that is not a single day over a
pass without `overnight` (`overnight_not_searched`).

Reason: route 2 (`20261118T111127Z`) reported a 95.7 km water gap from one
broken tap while 52 shops and 32 food places stood inside it, and queried 10
toilets nothing reads; every run re-used one track and single-day requests,
where `overnight` is not read. A later trigger from a reading — a long gap on a
hot day — needs a weather or season input that does not exist.

Rejected: a tool flag for the categories (the request is where a rider-owned
fact lives, and a flag is a second path to the same choice); a pass that
re-queries what the previous one answered (the cache serves it, but an expired
or disabled cache would send it again for nothing); a no-op without a new pass
when nothing is missing (one path, and every pass names what it holds).

### D-85 — One merge of marks places a day's stops, whichever rule produced them

Supersedes D-63 (slice 8d decision 3, owner 2026-11-18; built 2026-11-19).
`schedule.derive_stop_plan` places a day's stops in one pass along its riding
time, from four kinds of mark:

- **rest marks**, from the rider's `preferences.break_every` (D-81) where
  stated, otherwise the effort model's hours (A-12);
- **the meal mark**, from the effort model's meal interval; a rider stop of
  kind `meal` or `food` is the day's meal instead, replacing the mark it falls
  before the next one of;
- **resupply marks**, from `preferences.resupply_every` with `minutes` only;
- **the rider's own stops**, fixed where they resolved.

**Precedence: rider stop > meal > break > resupply.** A mark due at or up to
`AREA_STRETCH_H` (A-18) of riding before a higher one folds into it, keeps the
longer length and adds its purpose to the stop's `purposes` — a meal that is
also the resupply, a rider's stop that is also the break. A rider line with no
minutes that a meal or break folds into keeps that mark's minutes rather than
the zero floor (the lock case). A break folded into the rule's meal is the
meal's, which keeps its own minutes. **Reset:** the next break is due one
interval after the last stop placed, whatever its kind; the next meal one meal
interval after the last meal, so frequent breaks never push it back. A stop
placed before a mark is due resets that clock instead of folding the mark —
unless it is a rider's line with no minutes that nothing folded into, a stop
nobody rests at. **The clocks run on marks, not places** (owner, 2026-11-20):
a place moves a stop in its window, never the rhythm, which drifts by a window.
The effort model's marks stay out of the final riding hour; a rider's rhythm
places into it. The rider's stops off the ride (D-39) take part in none of it.

**Lengths:** a rhythm's are the rider's; under the effort model, or a rhythm
with no minutes, A-12's budget is split over the rest marks the merge left —
a break standing as its own stop, or one a rider's stop holds — and computed
before the merge, so a merge cannot hide a shortfall against it (task 4's
floor). Each rule stop says which rule placed it, `placement.placed_by:
rhythm | effort` (D-40). A fold into a rider's stop is reported as
`break_absorbed_by_rider_stop` (info), with where each folded mark was due
(`folded_at_km`), and as `only_service_removed` where it leaves the stretch's
only shop or food place to no stop (D-89), and `stop_budget.absorbed_minutes`
keeps `total = derived + rounding − absorbed` checkable.

Reason: slice 7e task 21's first run placed the rider's 60-minute visit to
Twierdza Srebrna Góra at km 19.6 and then the rule's 1 h rest at Fort Rogowy,
400 m on and inside the same fortress; run `20261114T144756Z-single-day` v3
put a rule break 2.8 km before the fortress visit and another 4 km after a
40-minute meal, because D-63 made only the meal give way. A rider's stated
rhythm ("snack breaks … every 28km", runs `20261118T073335Z` and
`20261118T111127Z`) was read by nothing: the breaks fell at whole riding hours
and held near 28 km by the arithmetic of 22 km/h. And a rider line naming a
placed meal without minutes (`20261116T161840Z`, "stop at 48.0 is obligatory")
took D-63's zero floor and lost the meal's 30 minutes.

D-63 rejected three things this entry adopts, each for a reason since
answered: resetting the riding clock at a rider stop, because it moves the
meal with it — the meal now keeps its own clock; absorbing a meal into a
visit — a fold now adds the meal as a purpose of the stop, and whether that
stretch holds food is `meal_in_food_gap`'s reading (D-88); and
absorbing a break into a shorter stop — the stop now keeps the longer length,
so nothing is lost.

### D-86 — A stop's detour is time, and the reach budget goes

Supersedes D-31 (slice 8d decision 4, owner 2026-11-18; built 2026-11-19).

1. **No reach limit beyond the category radius**: nothing past it is
   discovered. The ranking's cut on the offset goes with it.
2. **A stop's time is its minutes plus its detour**: `PlannedStop.detour_min`,
   `2 × offset_m / speed` out and back at the rider's `avg_speed_kmh` or the
   flat speed, beside `duration_min` so the origin of the stated minutes stays
   clean, and summed into the day's riding time
   (`assumptions.stop_detours`). A straight line, so a lower bound, and
   labelled so. The day table reads it as "XYZ 15 min (5 min detour)".
   **An arrival counts the detours of the stops before it** (amended
   2026-11-20, 0.15.0): the day's end did and an arrival did not, so slice
   8d's closing run published Pałac Kornów at 13:11 against 13:14. A stop's
   own detour comes after its arrival. The hours a place was chosen on were
   read before the shift, a few minutes earlier.
3. **A decided stop's detour longer than its minutes** is
   `detour_exceeds_stop_time` (warning), put to the rider; their yes keeps it
   with the time counted. It replaces `decided_stop_beyond_reach_budget`.
4. **A rule break settles on its own only where the detour fits inside its
   minutes**: candidates inside the merge window (A-18) are ordered by weight
   (D-87), then the smaller detour, and the first that fits is taken. A better
   one past that bound is offered as an alternative, never placed silently.
   The bound is the stop's own minutes, with no constant of its own. A stop
   over a settlement (D-83) carries no detour.
5. **Along the route** a rider's named stop costs nothing; a rule break is
   bounded by the merge window, a quarter hour of riding either side of its
   mark. D-31's 0.2 weight goes.
6. **`resolve-stops`' "within reach of km X"** is "inside the window around
   km X": a quarter hour of riding at the rider's speed, `window_km` in the
   stop candidates, and no `--reach-budget-m` flag. D-55's tie fix stays.

Reason: D-31's `0.2 × along + 2 × offset ≤ 1000 m` bounded a fortress and a
roadside chapel alike, measured a straight line, and never appeared in the
day's time. On route 2, of 659 natural and 234 attraction candidates many lay
0.8–2.3 km off, and the palaces at Blizocin and Sucha Wielka 1.6 km off were
searched for nothing a plan could use, since nothing past 500 m was reachable
by a break. A detour in minutes is what the rider spends, and what a day's
time has to hold.

What D-31 fixed stays fixed: a candidate along the route is weighed rather than
gated, and the slice-4 day's Bielawa shops 1.8 km past the mark are inside its
window. A routed detour (road distance) would replace the straight line, but it
is an external service and a new data transfer: docs/plan/future.md if a run
shows the lower bound misleads. The overnight area's detour is unchanged (D-49).

### D-87 — A candidate's weight is what it is worth to the stop's purpose

Supersedes D-32 (slice 8d decision 5, owner 2026-11-18; built 2026-11-19).
`weights.candidate_weight` turns a discovered place into one figure for the
purpose of the stop weighing it — a break, a meal, a resupply or a visit, read
off the stop's kind — with the component names it is made of (A-19's figures).
A match orders candidates by it, then by the smaller detour (D-86); an area
break's options, a reading's alternatives, a decided stop's reported weight
and `query-break` read the same figure for the same purpose.

**The kind term is the purpose's.** D-32's weight summed how completely a
place is mapped, not what it is: a named shelter (2.0) outweighed a named
viewpoint (1.5), `contactable` rewarded services (on route 2, 18 supplies
places carried a `website` and one attraction did), and nothing said what a
place is for. The rule took a roofed shelter and a roofed bus stop where the
rider took the Srebrna Góra viaduct and Pieszyce palace, Dino where they took a
restaurant for "a proper lunch", a shelter 1.6 km past the Zawonia shops for a
break joined with resupply, and an artwork for a rest break (A-19's five
cases, each reproduced from its run's own places).

**The rider's priority and the stop's own words enter it.** `interest_categories`
(D-53) was an order the readings named first and nothing the weight read;
decision 5 revisits that, and D-65's readings keep their order beside it. A
break rhythm's `prefer` is the stop's own request and weighs more. Neither
lifts a minor kind (D-78): an artwork is a glance, not a stop.

**What carries over from D-32.** `researched` is the one component that is not
the place's own — a worker settled something about it, citing a source,
joined on the OSM reference alone (D-37) — and it says research happened,
never that it was favourable. The weight is not a score of how good a place
is: each component names what produced it, and it travels with those names.
`opening_hours`' presence is worth nothing (L-08); what a mapped value says
at the arrival hour is `shut_on_arrival`, the one term that subtracts.
**A weight orders; it never admits**: the window and the category radius
admit (D-86), and a researched café 1.5 km off is still eleven minutes out and
back for a five-minute stop.

### D-88 — Backups between stops, and services research only where the day turns on one

Supersedes D-82 (slice 8d task 7, owner 2026-11-19; built 2026-11-19).

- **Backups.** Each day of a variant carries, per stretch between its stops —
  the day's start, each stop with a position, its end — the food and supplies
  discovered inside it, the stops' own places left out, nearest by detour first
  and capped by A-20, with the count past the cap (`DayPlan.backups`,
  `stops.day_backups`). Computed by the placement step in `propose-stages` and
  again in `adjust-variant`, so a move or a settle moves the stretches; carried
  into the plan unchanged (D-57); listed by `save-report` under its own heading.
  None is a day nothing computed, never one without backups. A backup takes no
  time: a rider who wants a shop as a stop states `resupply_every` with minutes,
  and placement makes it one (D-85).
- **What the services funnel ranks first.** `rank-candidates` ranks the
  selected variant's day and is refused without a selection
  (`ranking_without_selection`); its span is the day's, not a flag. Its
  services rank, ahead of the spread: the day's **meal** — the place it took,
  else the best food inside its window — then each stretch's **sole backup**,
  the one option of a stretch whose backups hold one. A stretch whose backups
  hold none is listed in `thin_stretches` with nothing to research
  (`stretch_without_backups`, info). The trigger is the ranking's, not the
  worker's, and the services worker researches its brief as given.
- **What §4.1 asks.** Where the request states no `resupply_every`,
  `propose-stages`' `readings` lists each day's stretch with no `supplies` place
  longer than its stop rhythm — `break_every`'s interval, else an hour's riding
  at the trip's pace, the effort model's spacing (A-12) — as `supplies_gap`;
  a stop serving the meal whose own place is not food and whose window — A-18's
  quarter hour at the trip's pace — holds no `food` place is `meal_in_food_gap`
  in the same list, whatever the request says, with the nearest food either way
  and the shops in the window: the rider is asked the meal's time or place
  (slice 8d task 8). Food not searched is unknown, and no reading. A rider who stated `resupply_every` said what they want,
  and the backups answer it. `query-places --stretches` stays the view of where
  a rider can resupply, beside the rider's `resupply_every`
  (`stretch_longer_than_resupply_every`).

Reason: slice 8's runs on route 2 had the rider name Zawonia and Siedlec both
times though discovery held both, and "resupply about every 30 min as optional"
was answered by a scratch script listing shops within 400 m per 11 km. D-82
cut the day into the rider's stretches and researched the best of each, and its
long-gap trigger never fired on either route: research was spent on stretches
holding five shops while nothing listed the shops a rider could fall back on.
Across 14 runs web research settled a service only from a chain's standard
hours and the Sunday-trading calendar, so it is worth spending where one place
is all the stretch has, and on the meal.

Rejected: D-82's triggers kept beside these (two rules, and the agent would
still take everything they put forward); backups as stops (time nobody asked
for); a supplies gap asked about whatever the request says (a question the
rider already answered).

### D-89 — What a change takes away is said, and so is a settle no longer carried

Slice 8d decision 7 (owner 2026-11-18; built 2026-11-19).

- **`only_service_removed`** (warning). A move or a settle (`adjust-variant`,
  read break by break against the selected day) that takes a break off a shop
  or food place, and a mark the merge folds into a rider's stop with a shop or
  food place inside the folded mark's window (D-85), name that place where no
  stop takes it afterwards and it is the only one of its category in the
  stretch between the day's stops that holds it. The finding names the place,
  the stretch and the change; it is put to the rider and undoes nothing. A
  settle onto another place of the same category takes nothing away, and a
  decline is a no to that place, not a removal.
- **`settle_not_carried`**. `save-plan` reads each settle of an adjustment made
  against an earlier selection, which a plan built from the current selection
  never applies: `info` where a rider's stop now holds the place, `warning`
  where no stop does, since the settle is then gone. A break of the current
  selection holding the place has carried it.

Reason: slice 8's first run on route 2 moved break 1 from Rabat (km 22.3), the
only shop before the meal, to a pond shore, and run `20261118T111127Z` let the
rider's Platforma stop (km 24.0) absorb the rule rest at Rabat, the only shop
between km 2 and 47; nothing said either. The same run's `adjustment-v1`
settled `d1-rest-3.00h` on Dino; the rider's later Dino line absorbed that
break, and plan v2 was built without the adjustment and without a word.

Rejected: refusing the change (the rider may want the pond); counting food and
supplies as one service (a café is not the shop a rider needed); reading the
backups' cap (the count is the category's, over everything discovered).

### D-90 — A stop's minutes come from the rider, a source, the effort model, or nowhere

Slice 8d decision 6 (settled 2026-11-09) and P9, P24 (owner 2026-11-19; built
2026-11-19). Every stop says where its length came from, `PlannedStop.minutes_origin`:

| Origin | The minutes are | How they reach the day |
| --- | --- | --- |
| `rider` | the rider's figure (D-55), a rhythm's `minutes` included, 0 a stop ridden past | a request line or rhythm |
| `source` | a source's figure the rider agreed to, its ids in the stop's `source_ids` | a request line whose reading carries `minutes_source_ids` (§5's proposal, the rider's yes) |
| `effort` | the effort model's share of the break budget, or A-12's meal | the merge of marks (D-85) |
| `none` | zero: no figure, so the stop is ridden past | a rider's line with no minutes |

After a merge the stop takes the longer length's origin. A visit never falls
back to `effort`: a line with no figure is zero, not a share of the break
budget, since a researched visit is an addition beside that budget (D-38);
a rule mark folding into it is the merge, and gives its own origin with its
minutes. `placement.placed_by` says where a stop is, this how long: they
differ for a rhythm without minutes, the lock case and a merge whose longer
length was the folded mark's. A source's figure reaches the day only through
the request (D-60): `resolve-stops` refuses a reading citing an id the run's
register does not hold (`minutes_source_not_recorded`), so `source` never rests
on a retrieval nobody made (D-17). `stop_preferences` is a stance, never a
figure, and nothing scales one. A plan saved before 0.14.0 has no origin, which
is unknown.

Reason: a stop's duration had three possible origins and nothing said which,
so "Zamek 15 min" read the same whether the rider said it, a site stated it, or
the budget's division produced it — and the last is a share, not a
recommendation (D-34).

Rejected: the source's figure taken from the merged research by
`propose-stages` (P24 B: minutes the rider never approved, against D-60); the
effort share as a visit's fallback (an invented length for a stop nobody
timed).

### D-91 — A research worker reads and writes an allow-list of paths

A hook on each research worker's definition (`.claude/hooks/worker-paths.py`)
narrows the Read and Write the definition grants to paths. A worker reads
its own brief, the contract the brief names and its example, the prefetched
pages' text (D-80), `research-worker.md`, `source-records.md` and the agent
definitions. It writes only its own result beside the run, at the brief's
`output_path`, which `save-worker-result` brings in (D-17). Anything else is
refused, with a reason addressed to the worker: another worker's brief or
result, and every run document the brief does not name.

Reason: a worker that opened `places/places-*.json` (411 KB on route 2) or
another topic's result spent its context on what the brief had already cut,
and a field it needs that the brief lacks is a fault in the brief, which a
refusal shows. Enforced in the harness rather than in the package, because it
governs an agent's tools (AGENTS.md § Code boundaries).

Rejected: a deny-list of heavy documents (every new document would be readable
until named); trusting the worker definition's prose (nothing would fail).

## 10. Retired ids

An id is never reused. A retired entry is deleted from the section that held
it, and its row here is what a citation in an older slice file, a test or a
code comment resolves to. Why it was retired is in git history and in the
entry that replaced it, not here.

| Id | Retired | Replaced by |
|---|---|---|
| A-04 | 2026-11-11 | Workers run concurrently (§4.4); nothing schedules them |
| A-13 | 2026-11-11 | D-25 |
| A-14 | 2026-11-11 | D-86 |
| A-15 | 2026-11-11 | D-86, D-87 |
| D-31 | 2026-11-19 | D-86 |
| D-32 | 2026-11-19 | D-87 |
| D-63 | 2026-11-19 | D-85 |
| D-82 | 2026-11-19 | D-88 |
