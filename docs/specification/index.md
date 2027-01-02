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
and its sources and open questions.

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
the modules that retrieve place data and a candidate's own references (D-80). Which modules exist and what each
owns is docs/development/architecture.md § The package; this document constrains the shape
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
  is docs/development/architecture.md § Dependencies; the versions are pinned in `uv.lock`,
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

- The core runs no agent loop and calls no model. The planner runs as the
  `/plan-trip` skill, in a front end over the Agent SDK, or as code that takes
  the procedure's steps, outside the core (D-111).
- Code that takes the procedure's steps is plain Python, with Pydantic AI for
  the decisions a language model makes; LangGraph only where that falls short.
- Keep core Python logic and artifact formats independent of Claude.
- Keep Claude-specific entry points, worker definitions, and configuration in
  `.claude/`.
- Keep shared product procedures outside harness-specific configuration.
- Avoid duplicate copies of workflow instructions. Which document a given rule
  belongs in, and how one cites another instead of restating it, is
  docs/documentation.md.

## 5. Working assumptions

These are implementation assumptions, not user requirements or established
facts. Revisit them when evidence changes.

| ID | Assumption | Status | Revisit when |
|---|---|---|---|
| A-01 | File-based state is sufficient for the demonstrator. | Provisional | Concurrent writes or recovery become difficult. |
| A-02 | Attractions and logistics can be researched by separate workers. | **Held** — a recorded run was its test: the topics shared no input, neither read the other's output, the two results merged without contradiction, and each spent its own quota (12 of 12, 4 of 5). | Repeated coordination problems reduce result quality. |
| A-03 | The track stays within one time zone, and every time is the route's local time. Assumed rather than checked: nothing derives a zone from a coordinate (procedure §1). The zone is an IANA name, and the country an ISO code, held together as the request's `stretches`, assumed from the route's country unless the rider names them (D-75, D-101). | Demo constraint | A real route crosses a boundary, which this version plans as though it did not. Cross-time-zone support is a later-version feature (docs/plan/future/v3.md, Weather and time zones). |
| A-05 | Riding time can be estimated from distance and ascent using uncalibrated parameters: 16 km/h on the flat, plus one hour per 1000 m of ascent. | Provisional | Real rides provide actual times, or input tracks carry point timestamps. |
| A-05a | A speed the rider states is their average over their own terrain and already contains what their climbing costs them, so it replaces A-05's parameters rather than calibrating them: the riding time is the distance at that average and the ascent carries no penalty on top. | Provisional, decided 2026-11-09 | A rider's stated average turns out to be a flat-ground figure, or a day's climbing is so unlike the terrain behind the average that the estimate misleads. |
| A-06 | Elevation change below 3 m is GPS noise rather than ascent. | Provisional | Ascent totals disagree materially with a trusted source for the same track. |
| A-07 | Claude Code provides sufficient runtime capabilities for the first multi-agent demonstration. | Provisional | A required behavior cannot be implemented reliably with the available tools and configuration. |
| A-08 | One trip is planned at a time, so runs need no grouping above the run directory. | Provisional | Two trips are planned in parallel, or runs for different tracks become hard to tell apart. |
| A-09 | One-kilometre profile bins in the artifact, and twelve coarse bins in the response, are enough to choose stage boundaries. | Provisional | A real route's boundary falls where the response's resolution cannot see the climb. |
| A-10 | The per-category search radii (4 km overnight, 400 m water, 1.2 km food, 1.5 km supplies and settlements, 2.5 km attractions and natural features, 600 m rest and toilets) select the right candidates, and 250 m query vertices describe the corridor closely enough. | Provisional | A real route is read against a map and the radii bring in the wrong places, or a hairpin loses a place to corner-cutting in the thinned line. |
| A-11 | A request without a start date plans for a trip starting tomorrow, labelled as an assumption. | Provisional | A user plans a trip far enough ahead that the default misleads, or anything other than the day dates depends on the date. |
| A-12 | Where the user states no stop time, a day's break budget is ten minutes per hour ridden plus five minutes per 200 m climbed, measured over everything but the final hour of riding, whose climbing is excluded with it, and over no time spent off the bike before or after the ride (D-39). A stop falls at each hour mark; the one at every second hour is the meal. Food is a second rate **beside** the budget, fifteen minutes per counted hour, over the same riding: the budget spreads over the other breaks and the food over the meals with no length of their own, a meal served out of the budget having turned a rider's "5 min per hour" into 3-minute breaks. A day under one interval gets its one break and its one meal in the middle. The rider's stated minutes per hour, per climb step and of food per hour replace the ten, the five and the fifteen (D-54); a meal rhythm spaces the meals and changes no rate (D-81). The budget is the floor of the day's breaks, and the food that of its food time (D-14). | Provisional | A real ride shows the budget is wrong in either direction, or a rider states their own pattern. |
| A-17 | One day's research is capped at 40 retrievals across all workers, which is a development-stage guard rather than a measured figure: an early run spent 21 across two purposes. The cap and the per-worker quotas inside it are the `RESEARCH_BUDGET` figures in `src/gpx_to_trip/constants/research.py`, which is where a change to either is made (D-36). | Provisional | A run is cut off with claims a rider needed, or a cap is never approached across several routes and the figure is measuring nothing. |
| A-18 | An area break runs a quarter of an hour of riding either side of the riding-time mark that placed it, clipped to the day, and offers every candidate inside it, within the category radius discovery searched, the best three by D-87's weight named as options. The same window bounds where a named break may settle and a lower mark folds (D-85, D-86). Breaks fall an hour apart (A-12), so the stretches of neighbouring breaks never share a candidate; at A-05's 16 km/h it is about 4 km either way. The figure is `AREA_STRETCH_H` in `src/gpx_to_trip/constants/pacing.py` (D-58), which is also the window of the merge of marks (D-85). | Provisional | A rider handed an area break finds the options too far apart to be one decision, or too few to be a choice, on a route other than the one it was reasoned on. |
| A-19 | A candidate's weight is per purpose, on a base of 1.0. **Kind**, by what the place is, in the interest's names (D-53): for a break, a viewpoint +1.0, a historic place +1.0, another attraction +0.75, a glance +0.5, food +0.25; for a meal, food +1.0; for a resupply, a shop +1.0, food +0.5; for a visit, a viewpoint +1.0, a historic place +1.0, a museum +1.0, an attraction +0.75, a glance +0.5. **Comfort**, for a break alone: roofed +0.5, seating +0.25. **Everywhere**: named +0.5, documented +0.25, contactable +0.25, researched +0.5, the rider's interest +0.5 (`interest_categories` read as the ranking reads it, or a place they picked for research, D-67), the stop's own `prefer` (a break rhythm's, or supplies for a break holding the resupply) +0.75, mapped shut on arrival −0.5. A minor kind (D-84) is a glance, in the pass only where the rider asked for it, and weighs as any class. **A stop's `prefer` speaks for it**: a stop with a `prefer` takes no priority term, and a break preferring supplies prices a shop at the resupply's +1.0. Figures in `src/gpx_to_trip/weights.py` (D-87). Fitted against the rider corrections recorded on both example routes (`tests/fixtures/places/weight-cases.json`), each of which passes; a seventh, a 1-h rest that does not take a tomb, holds with the figures above. | Provisional | A rider overrules a pick the weights make on a third route, or a labelled set of ranked windows shows the five cases were reproduced by weights that still choose badly. |
| A-20 | A stretch between two of a day's stops lists at most three backups, food and supplies together, nearest by detour first, and counts every one it holds past that (`BACKUPS_PER_STRETCH`, `constants/stops.py`; D-88). Three for A-18's reason: a choice, not a search result. A stretch whose backups hold one option or none is where the day turns on a service. | Provisional, a starting figure (2026-11-19) | The closing run's rider finds the three nearest are one village's and wants them spread along the stretch, or wants food and supplies listed apart. |
| A-16 | A stretch is dense enough to spend an allowance in when a run of kilometres carries at least twice the route's own mean count per occupied kilometre for the category, extended outward while kilometres stay at or above that mean, and the run holds enough candidates to fill the allowance at ten minutes each. | Provisional | A route is read against a map and the rule promotes a stretch nobody would stop in, or passes over one they would; or candidate ranking makes the weights worth more than the counts. |

A-05 is not a tuning detail. The example tracks carry no point timestamps, so
riding time cannot be measured from a track and must be modelled. Every
estimate therefore reports the parameters that produced it, and R-03's
"estimated riding time" rests entirely on this assumption.

## 6. Open questions

None are kept here (owner, 2026-12-07). An assumption still open is its
*Provisional* status in §5, with what would revise it. Open work is in the
plan: the active slice, docs/plan/engineering.md, or docs/plan/future/ by
version. Once settled, a question is a `D-` entry, listed in §9.

Do not treat an open question as a settled decision.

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

Refer to docs/plan/future/index.md for future-version priorities.
List only exclusions needed to prevent ambiguity in the current behavior.

## 9. Key decisions

Accepted decisions and their reasons, one file per topic. A decision is cited
by its bare id; the table below says which file holds it, and
`tests/repo/test_specification_index.py` keeps the two in step.

| File | Topic | Decisions |
|---|---|---|
| [tools.md](tools.md) | Tools and the envelope | 15 |
| [runs.md](runs.md) | Runs and their documents | 14 |
| [route.md](route.md) | The route and its terrain | 5 |
| [places.md](places.md) | Place discovery | 14 |
| [ranking.md](ranking.md) | Ranking and the prefetch | 8 |
| [research.md](research.md) | The research plan, its budget and the days | 9 |
| [workers.md](workers.md) | Research workers, their sources and claims | 12 |
| [request.md](request.md) | The request | 13 |
| [stages.md](stages.md) | Stages and the day's schedule | 13 |
| [stops.md](stops.md) | A day's stop time and the merge | 9 |
| [placement.md](placement.md) | A stop at a place | 10 |
| [validation.md](validation.md) | Validation and the report | 7 |
| [web-ui.md](web-ui.md) | The web UI | 11 |

| Id | Decision | File |
|---|---|---|
| D-01 | Agents invoke deterministic tools as CLI subcommands | [tools.md](tools.md) |
| D-02 | One response envelope for every tool | [tools.md](tools.md) |
| D-02a | Exit codes distinguish a bad call from failed checks | [tools.md](tools.md) |
| D-02b | Responses stay bounded; large artifacts go to the run directory | [tools.md](tools.md) |
| D-02c | Tools do the work that is cheap in code, and return what the next decision needs | [tools.md](tools.md) |
| D-02d | Detail goes to a file; the response carries the decision and the path | [tools.md](tools.md) |
| D-02e | A command prints a short view, and a projection reads any figure of the whole; the envelope is unchanged | [tools.md](tools.md) |
| D-03 | Preferences and hard limits produce different severities | [tools.md](tools.md) |
| D-04 | Unknown values are never defaulted to zero | [tools.md](tools.md) |
| D-04a | An unknown is classified by who can settle it | [tools.md](tools.md) |
| D-05 | Estimates carry their assumptions | [tools.md](tools.md) |
| D-06 | Run artifacts are saved per run, with inputs copied | [runs.md](runs.md) |
| D-06a | A run records what happened, not only what it produced | [runs.md](runs.md) |
| D-06b | A run is open until it is deliberately closed | [runs.md](runs.md) |
| D-06c | Notes are never the source of truth | [runs.md](runs.md) |
| D-06d | A run says where its evidence came from, or it came from here | [runs.md](runs.md) |
| D-07 | Day boundaries snap to recorded track points | [route.md](route.md) |
| D-08 | Geodesic distance is implemented, not imported | [route.md](route.md) |
| D-09 | The elevation profile is measured in one pass, and reports both forms | [route.md](route.md) |
| D-10 | Place discovery is cheap first, deep later | [places.md](places.md) |
| D-11 | OpenStreetMap through Overpass is the place data source | [places.md](places.md) |
| D-12 | A source record says what kind of source it is, and never how good | [workers.md](workers.md) |
| D-13 | A plan enters a run through `save-plan`, which assigns the version | [runs.md](runs.md) |
| D-14 | Rest and meal stops are derived when the user states no stop time | [stops.md](stops.md) |
| D-14a | The break budget and the food are floors, and a shortfall is told | [stops.md](stops.md) |
| D-15 | A day that rests on something unresolved is marked provisional | [stages.md](stages.md) |
| D-16 | The report's §9 obligations are carried by a template, and audited | [validation.md](validation.md) |
| D-17 | A worker's output enters a run only through `save-worker-result` | [workers.md](workers.md) |
| D-18 | Everything from outside is data, and bounded where it arrives | [tools.md](tools.md) |
| D-19 | What the rider wrote is not sent, except the name of a place looked up | [ranking.md](ranking.md) |
| D-20 | Overpass answers are cached locally once believed, and a hit says how old it is | [places.md](places.md) |
| D-21 | Every Overpass query is its own event in the run log | [places.md](places.md) |
| D-22 | A discovery pass is a numbered call, and a second search destroys nothing | [places.md](places.md) |
| D-23 | Terrain and candidate density share one table | [route.md](route.md) |
| D-24 | A request is bounded by its statement count, not by a route length | [request.md](request.md) |
| D-25 | A stop takes a place in reach of its position, or records the search | [placement.md](placement.md) |
| D-26 | A choice between stops is nested, so offering one cannot inflate a day | [placement.md](placement.md) |
| D-27 | An area is measured against the route's own density, not a fixed count | [places.md](places.md) |
| D-28 | A check reads recorded data; whether a plan covered enough is judgement | [validation.md](validation.md) |
| D-29 | A claim is verified by a source that covers the ride date; research is bounded by a cap, not a quota | [research.md](research.md) |
| D-30 | A day is built by a tool from the run's own documents, and versioned | [stages.md](stages.md) |
| D-33 | A derived stop states the criterion that placed it, and the terrain it only happens to follow | [stops.md](stops.md) |
| D-34 | A derived figure is rounded to the precision the rule has, and says what it is | [validation.md](validation.md) |
| D-35 | A report says what the run did, not what the code does | [validation.md](validation.md) |
| D-36 | A research plan is an artifact, and the cap is pre-allocated across topics | [research.md](research.md) |
| D-36a | A result reports its spend, and the tool its time | [research.md](research.md) |
| D-37 | A candidate carries its OSM identity, and results merge on it | [workers.md](workers.md) |
| D-38 | A day's stop time is one budget plus named additions beside it | [stops.md](stops.md) |
| D-39 | A stop with no riding on one side of it is not a break in the day | [stops.md](stops.md) |
| D-40 | One step places every stop, against the position, the cost and the weight | [placement.md](placement.md) |
| D-40a | Placement reads a candidate's mapped hours at the arrival | [placement.md](placement.md) |
| D-41 | A citation resolves in the result or in the run's own discovery register | [workers.md](workers.md) |
| D-42 | A request is drafted from the rider's words, and every value says whose it is | [request.md](request.md) |
| D-43 | A document a tool writes is named by the run, per call | [runs.md](runs.md) |
| D-44 | A number is not a version | [runs.md](runs.md) |
| D-45 | A run carries a row per document | [runs.md](runs.md) |
| D-46 | Run identity is `manifest.run_id`; `--run` stays a path | [runs.md](runs.md) |
| D-47 | A closed run is immutable at the write | [runs.md](runs.md) |
| D-48 | No run is migrated; a reader accepts its own compatibility line | [runs.md](runs.md) |
| D-49 | A detour is twice the straight-line offset, and no route is found | [stages.md](stages.md) |
| D-50 | An Overpass answer carrying a remark is refused | [places.md](places.md) |
| D-51 | Tag values are matched exactly, one statement per value | [places.md](places.md) |
| D-53 | The categories a rider prioritises are a request field of discovery's own names | [request.md](request.md) |
| D-54 | Rider facts that a tool reads are typed, and grouped | [request.md](request.md) |
| D-55 | §3.1 matches a rider-named stop only where no judgement is needed | [placement.md](placement.md) |
| D-55a | The stop candidates document: its checks, the decisions it carries and the rider's minutes | [placement.md](placement.md) |
| D-56 | A plan names what it answers, and validation reads it back | [validation.md](validation.md) |
| D-57 | The days are proposed from the overnight areas, a limit broken returned flagged | [stages.md](stages.md) |
| D-58 | A variant's days carry their stops, and one variant commits to stretches | [stages.md](stages.md) |
| D-59 | The agent's choice of variant is a run document, and the plan is built from it | [stages.md](stages.md) |
| D-60 | §6 adjusts the selected variant, and never adds time | [stages.md](stages.md) |
| D-61 | One chain builds a plan, and the day-level commands are retired | [stages.md](stages.md) |
| D-62 | A preference that names no place lives in `interests`, and no tool matches it | [request.md](request.md) |
| D-64 | A day's research is one budget, a run's one register, across its research plans | [research.md](research.md) |
| D-65 | A stop's purpose is read against what is near it, and the agent may move a break | [placement.md](placement.md) |
| D-66 | A validation verdict is a run document, bound to the plan version it checked | [validation.md](validation.md) |
| D-67 | Before research, the rider hears what it would spend on, and narrows and adds to it | [research.md](research.md) |
| D-68 | A day with room before its deadline is put to the rider, with the buffer as the threshold | [stages.md](stages.md) |
| D-69 | A value worked out from the rider's words is derived, not stated | [request.md](request.md) |
| D-70 | A topic with no candidates is recorded, not delegated | [research.md](research.md) |
| D-71 | Each standing brief is answered before its day uses research | [research.md](research.md) |
| D-72 | A new request version keeps every lock, or names the rider's release | [request.md](request.md) |
| D-73 | Discovery does not query a bare bench | [places.md](places.md) |
| D-74 | A finish the rider gives is a clock time, not a duration | [request.md](request.md) |
| D-75 | A day carries the sun's times, computed, not remembered | [stages.md](stages.md) |
| D-76 | A claim is from a fixed vocabulary and carries one of six statuses | [workers.md](workers.md) |
| D-77 | Every candidate gets one retrieval before any gets a second, and none more than its cap | [workers.md](workers.md) |
| D-77a | A candidate stops where its premise fails, and an unwritten claim was never reached | [workers.md](workers.md) |
| D-78 | Code ranks a day's candidates by the rider's stops, priority, a starting point and spread, and the plan cites the ranking | [ranking.md](ranking.md) |
| D-78a | A cluster is one ranking entry, and a funnel of its own | [ranking.md](ranking.md) |
| D-78b | The sight picks carry an alternative, and the research plan reads the ranking | [ranking.md](ranking.md) |
| D-79 | A worker's brief is derived from the research plan, stored, and carries no why | [workers.md](workers.md) |
| D-79a | The brief's example result and website text, and what save-worker-result reads from the brief | [workers.md](workers.md) |
| D-80 | The prefetch is code, bounded and monitored, outside A-17's cap | [ranking.md](ranking.md) |
| D-80a | What the prefetch carries across a run, settles, and keeps as text | [ranking.md](ranking.md) |
| D-80b | The prefetch's pace | [ranking.md](ranking.md) |
| D-80c | A linkless sight is geosearched, and matched by a name rule | [ranking.md](ranking.md) |
| D-81 | The rider's preferences are one submodel, each field saying who reads it | [request.md](request.md) |
| D-83 | A settlement is a category that labels the route, not a service | [places.md](places.md) |
| D-83a | A town a stop line names is a field of its own, matched among its places | [places.md](places.md) |
| D-83b | A stop may list the places to see during it, or be time in a dense area | [places.md](places.md) |
| D-84 | Discovery searches a first pass; the request fetches the rest, and an unfetched category is not searched | [places.md](places.md) |
| D-84a | A pass carries what it answered, and says what it did not search | [places.md](places.md) |
| D-85 | One merge of marks places a day's stops, whichever rule produced them | [stops.md](stops.md) |
| D-86 | A stop's detour is time, and the reach budget goes | [placement.md](placement.md) |
| D-87 | A candidate's weight is what it is worth to the stop's purpose | [placement.md](placement.md) |
| D-88 | Backups between stops, and services research only where the rider or the day turns on one | [placement.md](placement.md) |
| D-89 | What a change takes away is said, and so is a settle no longer carried | [stops.md](stops.md) |
| D-90 | A stop's minutes come from the rider, a source, the effort model, or nowhere | [stops.md](stops.md) |
| D-91 | A research worker reads and writes an allow-list of paths | [workers.md](workers.md) |
| D-92 | `schema` publishes the documents a caller writes or reads, not their computed parts | [tools.md](tools.md) |
| D-93 | A day's GPX is exported into the run, at the plan's boundaries | [stages.md](stages.md) |
| D-94 | A run stores the decisions and what they read; a view is computed when asked | [runs.md](runs.md) |
| D-95 | What a correction changed is the agent's to state | [request.md](request.md) |
| D-96 | A tool repairs a draft only where the run determines the repair; the draft stays as written | [workers.md](workers.md) |
| D-97 | A run keeps its dialogue | [runs.md](runs.md) |
| D-98 | The rider's turn comes before what it decides | [request.md](request.md) |
| D-99 | Each list item keeps its own quotes, and an edit names the line it replaces | [request.md](request.md) |
| D-100 | A test answers the network from recordings, below the cache | [places.md](places.md) |
| D-101 | What a ride date is, read from a store of local facts | [places.md](places.md) |
| D-102 | The package is layered; a core module holds logic, and its constants and records sit below it | [tools.md](tools.md) |
| D-103 | The split is the rider's, pinned by its overnight areas | [stages.md](stages.md) |
| D-104 | The outline is built from the overnight areas | [stages.md](stages.md) |
| D-105 | A limit stated for a day overrides the trip's on that day | [request.md](request.md) |
| D-106 | The days are worked through in order, and an answer for the trip covers them | [research.md](research.md) |
| D-107 | A rider's stop is on the day and in the part the plan read | [stops.md](stops.md) |
| D-108 | §7 is code's figures across the days and the planner's judgement, shown with the plan | [validation.md](validation.md) |
| D-109 | Research belongs to the place, for the whole trip | [research.md](research.md) |
| D-110 | A climb runs from a low to a top of 20 m prominence, cut at level road, listed by gain times its steepest grade | [route.md](route.md) |
| D-111 | The web UI lives in `web/`, and the core never depends on it | [web-ui.md](web-ui.md) |
| D-112 | The web UI's server is FastAPI, run by uvicorn | [web-ui.md](web-ui.md) |
| D-113 | What the web UI shows is a function of what the run holds | [web-ui.md](web-ui.md) |
| D-114 | The web UI's client is React with TypeScript, built with Vite | [web-ui.md](web-ui.md) |
| D-115 | The web UI serves one user on one machine | [web-ui.md](web-ui.md) |
| D-116 | A message in the web UI is what ends the planner's turn | [web-ui.md](web-ui.md) |
| D-117 | The web UI draws the route the planner's last message left | [web-ui.md](web-ui.md) |
| D-118 | The map's background is OpenStreetMap's tiles, on by default | [web-ui.md](web-ui.md) |
| D-119 | A message is taken when no turn runs and it answers the newest question | [web-ui.md](web-ui.md) |
| D-120 | The web UI holds the launcher's session, taken up again by the rider | [web-ui.md](web-ui.md) |
| D-121 | A trip starts in the web UI from a track file and a sentence | [web-ui.md](web-ui.md) |
| D-122 | A rider's answer goes to a new proposal in one call | [tools.md](tools.md) |
| D-123 | A place the rider names and the pass lacks is looked up, and becomes a place of the run | [places.md](places.md) |
| D-124 | A source the worker writes quotes the line that settles its claim | [workers.md](workers.md) |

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
| D-52 | 2026-12-03 | D-11 (padded rectangles at each category's own radius) |
| D-63 | 2026-11-19 | D-85 |
| D-82 | 2026-11-19 | D-88 |
| L-01 | 2026-11-21 | R-01 |
| L-02 | 2026-11-21 | Procedure §7 |
| L-03 | 2026-11-21 | D-20 |
| L-04 | 2026-11-21 | D-20 |
| L-05 | 2026-11-21 | D-11 |
| L-06 | 2026-11-21 | D-75 |
| L-07 | 2026-11-21 | D-39 |
| L-09 | 2026-11-21 | D-22 |
| L-10 | 2026-11-21 | D-16 |
| L-11 | 2026-11-21 | D-85 |
| L-12 | 2026-11-21 | Procedure §4.1 |
| L-13 | 2026-12-23 | Procedure §4 (the ways out of a limit), D-60 |
