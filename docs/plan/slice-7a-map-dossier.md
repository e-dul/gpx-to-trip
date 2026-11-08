# Slice 7a map — the external review dossier

**What this is.** docs/plan/slice-7a-map.md is a review of one codebase, written
inside it, and it cites that codebase 105 times across 24 files and 23 recorded
decisions by id. A reader without the repository can follow its prose and verify
none of it. **This file holds what the map points at**, so the two together can
be read and checked with no access to the source.

**It carries the substance, not only the references.** The artifact flow map,
the flow the skill prescribes on top of it, and what data each procedure step
uses are reproduced below verbatim — a review that cannot see the flow or the
per-step data is not a review of this work. They are **copies, not a second
version**: the map is the source, this file is a distribution of it, and the
rule for keeping them from drifting is in § *How to keep this file current*.
Send the map as well: it holds the module dependency map, the `places`
measurement, the class map and the open items, each of which this file either
grounds in an appendix or names.

**The question the review is asked.** Not *is the system good* — the map does
not claim to answer that. Two questions only:

1. **Is the map accurate?** Parts 1, 3 and 4 were computed from the source;
   Appendices 1–4 below are that computation, printed. Parts 5 and 6 are a
   reading of two documents, whose load-bearing text is in §§ C–E below.
2. **Are the findings' consequences drawn correctly?** Each finding names where
   it lands. Whether that is the right place is a judgement the map does not
   claim to settle, and § F holds the rules it judged against.

**What is absent, and what that forecloses.**

| Absent | A reviewer therefore cannot |
| --- | --- |
| `src/gpx_to_trip/` (13 169 lines) | check a rule's *implementation*, only its existence, location and relations. Appendices 1–4 are extracted mechanically, so a disagreement with them is a disagreement with the extractor, which §§ Appendix 1–4 names |
| `docs/specification.md` in full (109 kB) | read a decision's reasoning. § A gives each cited id's statement, which is enough to check whether the map cites it correctly, not enough to re-argue it |
| the run directories | check the flow map against a real run. Runs are untracked and may hold a rider's own track and request, so none is included by default |
| the map's Parts 1, 2 and 4 | read the module dependency map, the `places` cohesion measurement and the class map as prose. Their data is Appendices 1, 2 and 4 below, and § B is the fixture Part 1 is a diff against |
| `docs/plan/pass-1.md`, `pass-2.md` (70 kB) | judge whether a finding matters to a rider. They are the 49 observations the slice exists to answer, and they are a separate bundle for a separate question |

---

## § A — the recorded decisions the map cites

Every `D-`, `A-`, `R-` and `L-` id appearing in the map, with its own statement.
`D-`/`A-`/`R-` are docs/specification.md; `L-` is
docs/trip-planning/lessons.md. A heading is quoted as written; where the
heading does not convey the clause the map relies on, the clause follows it.

| Id | What it states |
| --- | --- |
| **R-02** | *Respect hard constraints.* A hard limit or a locked decision is never relaxed to make a plan fit; the conflict is exposed and the rider decides |
| **A-12** | Where the user states no stop time, a day's whole stop budget is ten minutes per hour ridden plus five minutes per 200 m climbed, measured over everything but the final hour of riding, whose climbing is excluded with it, and over no time spent off the bike before or after the ride (D-39). A stop falls at each hour mark; the one at every second hour is the meal, which takes up to 30 minutes of that budget rather than adding to it |
| **A-16** | A stretch is dense enough to spend an allowance in when a run of kilometres carries at least twice the route's own mean count per occupied kilometre for the category, extended outward while kilometres stay at or above that mean, and the run holds enough candidates to fill the allowance at ten minutes each |
| **A-17** | One run's research is capped at 40 retrievals across all workers — a development-stage guard rather than a measured figure: slice 4 spent 21 across two purposes |
| **D-07** | Day boundaries snap to recorded track points |
| **D-09** | The elevation profile is measured in one pass, and reports both forms |
| **D-13** | A plan enters a run through `save-plan`, which assigns the version |
| **D-14** | Rest and meal stops are derived when the user states no stop time |
| **D-15** | A day that rests on something unresolved is marked provisional |
| **D-22** | A run that has been searched once refuses a second search |
| **D-24** | A request is bounded by its statement count, not by a route length |
| **D-25** | A stop takes a place in reach of its position, or records the search. *The two clauses the map turns on:* a stop *"is never moved further to find one"*, and *"matching establishes what a stop is, never how long it lasts; otherwise every success would inflate the day (A-12)"* |
| **D-27** | An area is measured against the route's own density, not a fixed count |
| **D-29** | A claim is verified by a source that covers the ride date; research is bounded by a cap, not a quota |
| **D-31** | A stop reaches a place on one budget, not through two gates. *The rule:* the cost is `2.0 x offset_m + 0.2 x metres along the route`, admissible at or under 1000 m of equivalent riding |
| **D-32** | A candidate carries one weight from its own tags and the run's research, used at both places a candidate is weighed |
| **D-34** | A derived figure is rounded to the precision the rule has, and says what it is |
| **D-35** | A report says what the run did, not what the code does. *The clause the map turns on:* a reported gap carries `longest_gap_covered_by` — every other searched category with candidates inside the stretch — and `longest_gap_unknown_categories`, the categories whose own query failed and are unknown inside it rather than empty |
| **D-38** | A day's stop time is one budget plus named additions beside it |
| **D-39** | A stop with no riding on one side of it is not a break in the day |
| **D-40** | One step places every stop, against the position, the cost and the weight |
| **D-41** | A citation resolves in the result or in the run's own discovery register |
| **D-42** | A request is drafted from the rider's words, and every value says whose it is |
| **L-03** | Repeated lookups along a track are the expensive part. The figure: 54 s per category over a 65 km route, reproduced across two runs |
| **L-09** | A step re-run inside a live run destroys the evidence of the first one |

Two ids the map relies on without citing by number, both from the same
specification: **D-02** — every tool returns one self-describing JSON envelope,
which is why P6 is a projection and not a format change — and **D-19** — no
name from the rider's request reaches an external query.

---

## § B — the fixture Part 1 is a diff against

docs/development.md § The package, verbatim. The map's M1, M2 and M3 are
disagreements between this table and Appendix 1.

### The package (as docs/development.md states it)

Each module depends only on those above it. Nothing imports `cli`.

| Module | Responsibility | Depends on |
|---|---|---|
| `geo` | Distance, cumulative distance, elevation statistics and profile, projection | nothing |
| `result` | The response envelope and the `Issue` wire format | nothing |
| `gpx_io` | Reading, slicing, and writing GPX | `geo`, gpxpy |
| `route` | Route summaries and data-quality findings | `geo`, `gpx_io`, `result` |
| `models` | Request, plan, source, worker-result contracts | pydantic |
| `hours` | Reading one OpenStreetMap `opening_hours` value against one moment | nothing |
| `request` | What §1 establishes: a drafted request checked against where its values came from | `models`, `result` |
| `places` | Place categories, dedup, positions along the route, what a place is called, what its tags are worth, service gaps, the per-bin route table | `geo` |
| `overpass` | Querying OpenStreetMap; the only network code | `geo`, `places` |
| `overpass_cache` | Local cache of Overpass responses | `overpass` |
| `schedule` | Speed model, day budgets, limit checks | `models`, `result` |
| `assemble` | Building one day of a plan from a run's own documents | `models`, `result` |
| `day` | One day's span and legs | `geo`, `gpx_io`, `result`, `schedule` |
| `stops` | Where a day's stops go: the position, the reach cost and the candidate weight, in one step (D-40) | `day`, `geo`, `gpx_io`, `hours`, `models`, `places`, `result`, `schedule` |
| `validate` | Plan consistency and constraint checks, including the plan against the worker results its caller passes in | `models`, `schedule`, `result` |
| `research` | A research plan resolved against the run's discovered places, the checks on its quotas and its topics, and the merge of the workers' results onto those places | `models`, `places`, `result` |
| `runs` | Run directories and manifests | nothing |
| `cli_support` | The envelope, the parser that reports a usage error in it, `--run` | `result` |
| `cli_<group>` | One group of subcommands: their parsers, handlers, and response prose | `cli_support`, and the modules its commands call |
| `cli` | `main`, the exception mapping, the event log, parser assembly | the `cli_<group>` modules |


---

## § C — the fixture Parts 3 and 5 are a diff against

docs/development.md § runs § *The layout of a closed run*, verbatim. The map's
F-findings and S-findings are disagreements between this table and Appendix 3,
and the map reports that **this table's `evaluate-day` row is itself stale**.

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
| `report.md` | the agent | The §9 report: the experimental-use notice, the source register, and the preparation and verification checklist |
| `input/<request>.json` | `new-run`, copied | A request file the rider wrote, where there was one; most runs are opened with a track alone |
| `input/request-record-<n>.json` | `save-request` | The request §1 established, with the rider's own words per field, the labelled assumptions, and what is still open — one version per correction (D-42) |
| `input/<track>.gpx` | `new-run`, copied | The track, copied so the run survives an edit to the original |
| `route/profile-<track>.json` | `inspect-route --run` | The per-kilometre elevation profile: ascent and descent per bin, coverage, and the unmeasured bins reported as unknown |
| `places/query-<category>-<chunk>.overpassql` | `find-places-along-route` | The query as sent, so what was asked can be read without re-asking |
| `places/raw-<category>-<chunk>.json` | `find-places-along-route` | The Overpass response body, unaltered |
| `places/places.json` | `find-places-along-route` | Every candidate kept: position along the route, offset from the track, the tags it matched on and those in `KEPT_TAGS` — plus the per-category summary the response carries, including each category's longest gap and which other categories cover it (D-35) |
| `places/sources.json` | `find-places-along-route` | One source record per query, including the queries that returned nothing |
| `places/route-bins-<track>.json` | `find-places-along-route` | The joined per-kilometre table: candidate counts per category, terrain, and accrued stop time (D-23). Terrain is recomputed here rather than read from `route/`, so this step does not depend on `inspect-route` having run |
| `plans/day-<n>-stops.json` | `match-stops` | Every stop of the day, placed in one call against its position, the reach cost and the candidate weight: a rule-placed stop either takes a place or carries the search that found none (D-25), a decided stop keeps the place it names, and each carries the figures the choice was made on (D-40) |
| `plans/areas-<category>.json` | `propose-areas` | The dense stretches and the whole derivation behind them, including the ones that cleared the density and failed the occupancy bound (D-27) |
| `plans/day-<n>-schedule.json` | the agent, redirecting `evaluate-day` | The day's schedule response as the tool returned it, including the speed model's and the rest rule's parameters. `evaluate-day` writes nothing itself, so the path is a convention of the skill |
| `plans/day-<n>-schedule-with-visit.json` | the agent, redirecting `evaluate-day` | A second schedule response for the same day, re-evaluated with a researched stop's time included. `evaluate-day` takes a derived budget or a stated one and not a derived budget plus an addition, so adding a visit means restating the whole stop budget — and both responses stay, because the first is where the derivation is |
| `plans/day-<n>-judgement.json` | the agent | The day's date, assumptions, uncertainties, overnight area and provisional state: what assembly cannot calculate (`schema --model day-judgement`). It belongs in the run, not in a scratch directory: it is the input the day's prose rests on, and `assemble-day` records the path it was given |
| `plans/day-<n>-visit.json` | the agent | A stop decided on after matching — a researched visit, or an area taken from `propose-areas` — as its own `--stops` file. Its own file rather than an edit to `day-<n>-stops.json`, which would overwrite a step's evidence (L-09) |
| `plans/day-<n>-v<N>.json` | `assemble-day` | One built day; the version is assigned by the tool and never overwritten, for the reason D-13 versions a plan |
| `plans/plan-v<N>.json` | `save-plan` | One plan version; the version is assigned by the tool and never overwritten (D-13) |
| `workers/research-plan-<n>.json` | `save-research-plan` | One run's retrieval cap distributed across topics: the day, the span, the cap with its reason, and per topic the worker that owns it, its depth, its quota, its claims and its candidate list, each candidate named and positioned from `places/places.json` rather than retyped (D-36) |
| `workers/<worker>-<n>.json` | `save-worker-result` | One validated worker result: candidates with their OSM references, sources, uncertainties, and unsuccessful searches, plus any discovery-register record a citation resolved against, copied in verbatim (D-41) |
| `workers/merged-candidates-<n>.json` | `merge-research` | Every worker result joined on the OSM reference: one candidate per place, named and positioned from `places/places.json`, with each worker's finding against the claims its topic was given (D-37) |
| `exports/day-<n>.gpx` | `export-days --out-dir <run>/exports` | One GPX per riding day, cut at recorded track points (D-07) |
| `day-<n>.json`, `day-<n>-with-visit.json` | nothing, any more | **Superseded.** Intermediate `evaluate-day` payloads from walking a day by hand, left at the run root in runs up to slice 4 and carried in the manifest with the same standing as a saved plan. A day's schedule response now goes to `plans/day-<n>-schedule.json` and the day itself is built by `assemble-day` |


---

## § D — the step contract Part 6 is a reading of

docs/trip-planning/procedure.md §1–§10, the five contract lines of each step,
verbatim. The prose around them explains why each line is drawn where it is and
is not reproduced. § How to read a step states what the lines mean:

- **Takes** and **Gives** describe information, not formats.
- **Code owns** is calculation, retrieval and checking. *"A figure on this line
  is never produced by model arithmetic, and code that cannot produce it reports
  it as unknown rather than supplying a value."*
- **Agent owns** is judgement: choosing, interpreting, asking, explaining.
  *"A decision on this line is recorded with its reason, in the plan where a
  check can see it."*
- **Not settled here** names what the step must leave alone. *"Nothing on that
  line may be settled in passing."*

#### 1. Establish the request
- **Takes:** the user's own words — the track, dates, daily limits, preferences, interests, mandatory stops, and decisions already taken.

- **Gives:** a request fit to plan from: every limit marked preference or hard, a start time for every riding day, a date for every day, constraints recorded verbatim, labelled assumptions, and the questions that must be answered before planning can start.

- **Code owns:** reading and validating the request, resolving each day's start time from the default and its overrides, deriving day dates from the start date, deriving which kinds of place the request implies from its interests, limits and mandatory stops, and refusing what it cannot read.

- **Agent owns:** which statements are preferences and which are hard limits; what is missing, and whether a gap is critical enough to ask about or small enough to carry a labelled assumption; whether the request is coherent enough to proceed at all.

- **Not settled here:** where a named stop or a locked decision sits on the route (§3), and the day count — whether it is derived here or whether a count the request fixed can be satisfied at all (§4).

#### 2. Inspect the route
- **Takes:** the supplied track.

- **Gives:** route length, ascent and descent, an elevation profile at two resolutions, data-quality findings, and an explicit account of what is unmeasured.

- **Code owns:** every figure, including which stretches have no elevation data at all; whether the track returns to where it started; and the mechanical contradiction check — the route's length and climbing against the recorded hard limits, and the measured coverage against an ascent limit that cannot be checked without it.

- **Agent owns:** whether this track is usable as a route backbone at all — large gaps between recorded points, several tracks in one file, no elevation anywhere — and therefore whether to plan on it or take it back to the user. Also whether the track plausibly is the trip the request describes: a one-way ride where the request says a loop, or a length nothing like the trip described. That is raised as a question, not settled here; confirming which places the track actually passes is §3's work.

- **Not settled here:** no stage boundary is chosen, and what the profile implies for staging is not decided yet. That reading needs candidate boundaries to be about anything, so it belongs to §4.

#### 3. Discover places along the route
- **Takes:** the track, the kinds of place the request implies (§1), how far from the track each kind may be, and the named constraints from §1.

- **Gives:** candidates with their positions along the route; the gaps between them per kind; which kinds could not be retrieved at all; a position for each named constraint that could be matched and a named unresolved constraint for each that could not; one source record per query.

- **Code owns:** the queries, the deduplication, the positions along the track, the gaps — computed once for the whole route — the unambiguous name matches, and the evidence written into the run.

- **Agent owns:** only the matches code cannot make: a named constraint with several plausible candidates, or one whose nearest candidate is not clearly the place meant. Deciding that such a match is too uncertain to make, and recording the constraint as unresolved, is this step's judgement.

- **Not settled here:** nothing is researched in depth (§5), and no detour cost is established; the positions are straight-line offsets from the track, not detour costs, and must not be presented as one.

#### 4. Propose stages
- **Takes:** the elevation profile, the candidates and service gaps from §3, the limits and preferences, the placed constraints, and the day count where the request fixed one.

- **Gives:** several complete sets of stage boundaries, ordered best first with the reason for that order; each day's distance, ascent, and riding time per set; the reason recorded with any boundary that undershoots a preferred distance for terrain; a candidate overnight area at each day's end; and which days are provisional because a constraint could not be placed.

- **Code owns:** the permitted day counts, derived from the route's length and climbing against the limits and the placed constraints — and the conflict when none is permitted; enumerating the boundary sets those day counts and the distinct overnight options allow; each candidate day's load; and checking every set against the recorded limits.

- **Agent owns:** the order and the recommendation, with the reason for both; the trade of distance against climbing on a particular boundary and the reason recorded with it; which candidate becomes the proposed overnight area; what the profile's shape means for these sets — where the climbing sits, which stretches are flat, which day falls short of the preferred distance because of it; and whether a conflict has to go to the user rather than be planned around.

- **Not settled here:** a hard limit is never relaxed to make a set work; the choice between sets is not put to the user at this point; and no set establishes that accommodation exists.

#### 5. Research selected stops and services
- **Takes:** the recommended set's days and their spans, the user's interests and mandatory stops, and the research budget.

- **Gives:** researched options the chosen days can actually reach, each with its sources; conflicts between sources; searches that failed or found nothing; and what could not be verified.

- **Code owns:** running the delegated research, placing a researched location against the track, and persisting results and source records into the run.

- **Agent owns:** what is worth researching inside the budget and what is left undone; when the evidence is strong enough to plan on; how to describe a conflict it cannot settle.

- **Not settled here:** re-staging the trip, however poor a chosen area turns out to be, and inventing a source or a verification that did not happen.

#### 6. Assemble the schedule
- **Takes:** the chosen boundaries, each day's start time, the researched stops worth making, the buffer and riding-speed assumptions, and everything still unresolved from §1, §3 and §5.

- **Gives:** for each riding day — start time, distance and ascent, estimated riding time, the stops and their durations, buffer, and an estimated finish time or range; the trip's totals; the labelled assumptions behind them; and every unresolved item attached to the day it affects, with a verification task against it and the day marked provisional.

- **Code owns:** all of the arithmetic — durations, totals, finish times — and the assumptions each estimate rests on. Also the baseline rest and meal budget where the user stated none, derived from the day's riding and climbing and placed along the track (A-12, D-14), so a day never carries an unstated zero for the time a rider spends off the bike. A stop the budget does not derive is named beside it rather than folded into it (D-38), and one with no riding on one side of it is counted as time off the bike at one end of the day, outside the limit on the day the rider rides and inside the time the rider spends (D-39).

- **Agent owns:** which *researched* stops belong to which day and how long to allow for each; whether a derived break should move, lengthen, or go, with the reason recorded; what buffer this trip warrants; how to word an assumption so a reader can judge it.

- **Not settled here:** nothing unknown becomes a number in this step, and no unresolved constraint is resolved by the schedule needing it.

#### 7. Review the trip as a whole
- **Takes:** the assembled plan, the request it answers, and the lessons recorded from earlier runs.

- **Gives:** a recorded assessment — what was examined, what it found, what it changed, and what it deliberately left — and one of three outcomes: accept the plan, take another candidate set from §4, or stop and state the conflict.

- **Code owns:** continuity along the supplied track, and the figures the judgement reads — how the load is distributed across days, where the stops fall.

- **Agent owns:** the judgement itself, and saying that it is one: whether effort is sensibly distributed across the trip and not only within each day; whether interests and mandatory stops are spread rather than crowded into one day; whether the trip has somewhere to arrive, or the last day is merely what remained; whether the plan answers the request that was made.

- **Not settled here:** the recorded constraints are not revisited, and a judgement is never presented as a calculation.

#### 8. Validate
- **Takes:** the assembled plan, with the constraints and decisions it records.

- **Gives:** an outcome per check and the issues behind it, then either a revised plan or a stated conflict for the user to settle.

- **Code owns:** the checks and the verdict. Whether the plan passes is not the agent's assessment to make or to summarise differently.

- **Agent owns:** how to revise within the existing constraints; when a conflict cannot be resolved without changing a constraint, which is the user's call; when to stop and report a partial result.

- **Not settled here:** a check is never weakened, reinterpreted, or reported as something other than what it returned.

#### 9. Save and report
- **Takes:** the validated plan, the sources behind it, the decisions taken, and the inputs its calculations used.

- **Gives:** a persisted plan version outside conversation history; the readable report, its source register, the preparation and verification checklist, the required notice, and the supported exports.

- **Code owns:** persistence and versioning, and emitting the register, the checklist, the notice, and the exports, so none of them can be omitted or paraphrased away. Where a statement came from is derived from where its value sits in the plan, not asserted after the fact.

- **Agent owns:** what the report foregrounds and how the trip is described to a reader. The report is written for the rider — the only output that is — so it is written in their terms, not the project's: a check code, a requirement id, or an internal path belongs in the run, not in the report.

- **Not settled here:** the notice, the register, and the checklist are not the agent's to rewrite, shorten, or decide to leave out.

#### 10. Handle corrections
- **Takes:** the user's requested change and the current plan version.

- **Gives:** a new plan version; what changed and why; what was preserved; the conflicts the change exposed; and revalidation of everything it affected.

- **Code owns:** versioning rather than overwriting, revalidating affected results, and showing what differs between versions.

- **Agent owns:** what the change means, which parts of the plan it touches, how far back to re-enter the procedure, and what can be preserved as it was.

- **Not settled here:** a lock or hard constraint is never overridden to make a requested change fit; the conflict is exposed instead, and the user decides.

---

## § E — what the skill prescribes, where Parts 5 and 6 read it

`.claude/skills/plan-trip/SKILL.md` (41 kB) is the runtime instruction. It is
not reproduced; what follows is its structure and the passages the map's
findings turn on, each with the step it sits in.

Its own standing, quoted: *"Read docs/trip-planning/procedure.md before
starting. It is the contract; this file says which part of it runs today and
with which commands. **Where the two disagree, the procedure wins and this file
is wrong.**"* It runs procedure §1, §2, §3, §5, §6, §8 and §9 only; §4, §7 and
§10 are listed under § *What this skill does not do*.

| SKILL step | Procedure step | Commands it calls |
| --- | --- | --- |
| 0. Open the run | none — § Working notes | `new-run` |
| 1. Establish the request | §1 | `save-request`, `append-note` |
| 2. Inspect the route | §2 | `inspect-route` |
| 3. Discover places | §3 | `find-places-along-route` |
| 4a / 4b / 4c. Research | §5 | `save-research-plan`, `save-worker-result`, `merge-research` |
| 5. Assemble the schedule | §6 | `evaluate-day` |
| 6. Resolve the breaks | §6 | `evaluate-day` (redirected), `match-stops`, `propose-areas` |
| 7. Build each day, then save the plan | §6 and §9's persistence | `assemble-day`, `save-plan` |
| 8. Validate | §8 | `validate-plan` |
| 9. Export and report | §9 | `export-days`, then `report.md` by hand |
| 10. Close the run | none — § Working notes | `close-run` |

The passages the findings rest on:

- **§ Commands, the rule S1 measures against.** *"Every call takes `--run <run
  dir>`, so the run records it. A call without it goes unrecorded and did not
  happen as far as the run is concerned."*
- **Step 6, the redirect behind F1 and S3.** *"`uv run gpx-to-trip evaluate-day
  ... > <run>/plans/day-1-schedule.json`"*, and: *"`evaluate-day` writes nothing
  itself, so the response goes where you redirect it. Put it in `plans/` beside
  what the tools write there, named for the day it belongs to."*
- **Step 6, the reach budget (D-31, D-32).** *"A stop takes a place only if
  reaching it costs no more than the stop's reach budget: `2 x offset_m + 0.2 x
  metres along the route`, against 1000 m of equivalent riding."* And:
  *"It is **never moved further** to find one."*
- **Step 6, the matching bound behind D5.** *"A match rewrites the stop whole …
  and `duration_min` is **unchanged**. Matching establishes what a stop is,
  never how long it lasts — a match that lengthened the stop would inflate the
  day every time it succeeded."*
- **Step 6, the judgement no tool can make.** *"It says research happened, not
  that research was favourable. A finding that a fort is an unschedulable ruin
  weighs the same as one that it opens at nine, because no tool can tell them
  apart. Where a finding rules a place out, do not take that stop: that
  judgement is yours."*
- **Step 6 vs step 7, the contradiction S5 reports.** Step 6: *"do not pass the
  visit document to `assemble-day` as well: this call's artifact already carries
  it."* Against the tool's own help for `evaluate-day --stop-addition`: *"the
  same file goes to assemble-day --stops, so its minutes are stated once rather
  than retyped into a total."*
- **Step 7, the mandatory re-run that is loop 1.** *"`assemble-day` fails when
  the stops total something the schedule's own stop time does not cover …  If
  you added a visit after evaluating, re-run `evaluate-day` with its time and
  assemble from that response."* And: *"Do not retype a figure anywhere in this
  step. A number typed from memory is a fabrication whatever its source felt
  like, and neither `save-plan` nor `validate-plan` can catch it."*
- **Step 7, where the hand-written nodes are required to live.** *"Write the
  judgement and the visit file inside the run, as `plans/day-<n>-judgement.json`
  and `plans/day-<n>-visit.json`."*
- **Step 9, the report obligations behind S6.** `report.md` *"carries, and these
  are not yours to shorten or leave out"*: the experimental-use notice verbatim,
  the source register, the preparation and verification checklist, and every
  assumption and open question. Then: *"Label each statement by where its value
  came from — source-reported, calculated, estimated, model recommendation,
  unverified, or user-supplied (§9). An estimate presented as a measurement is
  the failure this whole project exists to avoid."*
- **§ Done when, the list D7 measures against.** It requires `events.jsonl` to
  hold the `save-request`, `inspect-route`, `find-places-along-route`,
  `save-research-plan`, `evaluate-day`, `match-stops`, `propose-areas`,
  `save-worker-result`, `merge-research`, `assemble-day`, `save-plan`,
  `validate-plan` and `export-days` calls — four of which take `--run`
  optionally (Appendix 3).

---

## § F — the rules the findings were judged against

**docs/vision.md § Non-negotiables**, verbatim. *"These outrank every feature.
A feature that cannot be built without breaking one of them does not get
built."*

> - **Unknown stays unknown.** No missing figure becomes zero, no absent time
>   becomes an estimate, no unnamed source becomes a tier (D-04).
> - **Every material claim is traceable.** A report distinguishes what a source
>   said, what code calculated, what was estimated, and what the model
>   recommended. Research that failed or conflicted stays visible (R-05).
> - **Evidence is described, never scored.** A source carries what kind of
>   source it is. It never carries a confidence number the project cannot
>   justify, and three restatements of one original are not three sources (D-12).
> - **Hard limits do not bend.** A preference exceeded is a warning; a hard
>   limit exceeded is an error, and no plan is completed by quietly relaxing one
>   (R-02, D-03).
> - **Calculation stays in code.** Route figures and constraint checks are
>   deterministic and reproducible without a model. The model interprets the
>   request, researches, weighs options, and explains.
> - **Overnight means an area.** Not a property, not a price, not a booking, and
>   never a claim that somewhere to sleep has been found (R-04).
> - **The plan announces what it is.** The experimental-use notice travels with
>   every report, not only with the repository.

The first and the fifth are the two most of the map's findings are measured
against: *unknown stays unknown* behind F6 and D1, *calculation stays in code*
behind the whole of Part 6.

**AGENTS.md § Code boundaries**, verbatim on the two the map tests:

> Report unknowns as unknown. Never default a missing value to zero, and never
> supply a distance, a time, or a source the input did not provide.

> Keep coding instructions, runtime prompts, and harness configuration separate.
> The planning workflow's entry point, worker definitions, and permissions belong
> in `.claude/`; its shared procedure in docs/trip-planning/. Coordinator and
> worker behavior does not go into `src/`.

**AGENTS.md § Product context**, which is why the map records conflicts instead
of resolving them:

> A lesson in docs/trip-planning/lessons.md takes effect only where that lesson
> says it must land: a check in `validate`, a step in the procedure, or open.
> Implementing it elsewhere leaves it inert.

**`.claude/rules/self-review.md`**, the checklist every change is held to. The
two items the map's findings cite: *"Unknowns reported as unknown; no value
defaulted to zero, no figure, time, or source invented"*, and *"Module
dependency direction intact (docs/development.md § The package); nothing in the
package calls a model or depends on a harness."*

**The vocabulary**, from `.claude/rules/communication-style.md`, because the map
uses these words precisely and a reviewer reading them loosely will misread it:
*preferred* vs *max* limits, never "limit" for both; *warning* vs *error*
severity, and *pass* / *warn* / *fail* for a check's outcome; an overnight
**area**, never a property, price or booking; a *finding* (route), a *violation*
(schedule) and a *check* (validate), all carried as `Issue` on the wire; and
unknown is unknown, never zero.

---

# The substance under review

**Three parts of docs/plan/slice-7a-map.md are reproduced here verbatim**, because
without them this file is a reference appendix and not a review document: the
artifact flow map, the flow the skill prescribes on top of it, and what data each
procedure step uses. They are the map's Parts 3, 5 and 6, copied without
alteration — a `src/` link in them resolves against Appendices 1–4 below rather
than against a checkout.

The map's remaining parts stay in the map: the **module dependency map** (Part 1,
whose raw data is Appendix 1 and whose fixture is § B), the **`places`
measurement** (Part 2), the **class map** (Part 4, whose raw data is Appendix 2),
and the **items to review** list. Any of them can be pulled in the same way if
the review reaches them.

## Part 3 — the artifact flow map

Every path below is relative to the run directory. `--run` is how a command
learns the directory; a command given no `--run` writes nothing (`inspect-route`
with neither `--run` nor `--profile-out` says so as `profile_detail_not_persisted`).

| Command | Reads | Writes |
| --- | --- | --- |
| `new-run` | the request and track given on the command line, **copied** rather than referenced | `manifest.json`, `input/<request>`, `input/<track>`, and the empty `input/`, `exports/`, `workers/` |
| `save-request` | a request record on the command line | `input/request-record-<n>.json` |
| `inspect-route` | the GPX | `route/profile-<track-slug>.json`, or `--profile-out` |
| `find-places-along-route` | the GPX; the Overpass endpoint or `--cache-dir` | `places/places.json`, `places/sources.json`, `places/query-<category>-<chunk>.overpassql`, `places/raw-<category>-<chunk>.json`, `places/route-bins-<track-slug>.json` |
| `save-research-plan` | a research plan; `places/places.json` | `workers/research-plan-<n>.json` |
| `save-worker-result` | a worker result; `places/places.json`, `places/sources.json` | `workers/<worker-slug>-<n>.json` |
| `merge-research` | `workers/<worker>-*.json`, the newest `workers/research-plan-*.json`, `places/places.json` | `workers/merged-candidates-<n>.json` |
| `evaluate-day` | the GPX, figures on the command line, and **`--stop-addition FILE`, a stop document** ([cli_day.py:103](../../src/gpx_to_trip/cli_day.py#L103)) | **nothing** |
| `propose-areas` | `places/route-bins-*.json`, `places/places.json` | `plans/areas-<category>.json` |
| `match-stops` | an `evaluate-day` response **as a file**, `--stop` documents, `places/places.json`, the newest `workers/merged-candidates-*.json` | `plans/day-<n>-stops.json` |
| `assemble-day` | an `evaluate-day` response as a file, `--stops` documents (the `match-stops` artifact, areas), a `--judgement` document | `plans/day-<n>-v<version>.json` |
| `save-plan` | a plan document, `--day` files | `plans/plan-v<version>.json` |
| `validate-plan` | a plan document, `--worker-result` files | nothing |
| `export-days` | the GPX, boundaries on the command line | `--out-dir/<prefix>-<n>.gpx` |
| `append-note` | — | `notes.md` |
| `close-run` | `manifest.json` | `manifest.json` |
| `schema` | — | nothing |

Every write also appends to `events.jsonl` and refreshes `manifest.json`'s
artifact listing.

The chain, with the joins that matter:

```
input/<track>.gpx ─┬─> inspect-route ──> route/profile-<slug>.json
                   ├─> find-places-along-route ──> places/places.json ─┐
                   │                               places/sources.json │
                   │                               places/route-bins-<slug>.json ─┐
                   ├─> evaluate-day ──> (envelope only, no artifact) ──┐          │
                   └─> export-days ──> exports/<prefix>-<n>.gpx        │          │
                                                                       │          │
places/places.json ──> save-research-plan ──> workers/research-plan-<n>.json      │
                  └──> save-worker-result ──> workers/<worker>-<n>.json           │
                                                   └──> merge-research ──> workers/merged-candidates-<n>.json
                                                                                  │          │
   (evaluate-day envelope) + places.json + merged-candidates ──> match-stops ──> plans/day-<n>-stops.json
                           route-bins + places.json ──> propose-areas ──> plans/areas-<category>.json
                                                                                  │          │
   (evaluate-day envelope) + day-<n>-stops.json + areas-*.json + judgement ──> assemble-day ──> plans/day-<n>-v<v>.json
                                                                 └──> save-plan ──> plans/plan-v<v>.json
                                                                           └──> validate-plan (+ workers/<worker>-*.json)
```

### What the flow map shows

| # | Finding | Where it lands |
| --- | --- | --- |
| F1 | **`evaluate-day` writes no artifact, and two later commands require its response as a file.** `match-stops` and `assemble-day` both take it as a positional path, and `assemble-day` reads every figure of a day out of it. So the one document the day's arithmetic rests on exists only because the caller redirected stdout. The name is not unchosen — `.claude/skills/plan-trip/SKILL.md` § 6 prescribes `<run>/plans/day-<n>-schedule.json` and says why — but **no code holds it**: `assemble-day` warns only that an input is outside the run (`day_input_outside_the_run`), never about where inside it or under what name. This is the mechanism behind P5, and it is why F2 and S4 are possible | P5, and the §9 evidence rule |
| F2 | **Two writes are not distinguished by what distinguishes the call.** `plans/areas-<category>.json` ignores `--core-factor`, `--allowance-min` and `--look-min`, so a second `propose-areas` at a different core factor destroys the first; `plans/day-<n>-stops.json` ignores `--reach-budget-m`, `--target`, `--date` and `--research`, so a rematch destroys the evidence of the first match. Against this, `assemble-day`, `save-plan`, `save-research-plan`, `merge-research` and `save-worker-result` all version or count | P5 exactly |
| F3 | **Three commands default to the run's own newest input silently.** `match-stops --research`, `merge-research --research-plan` and `propose-areas --bins` each fall back to the newest matching artifact. The response records the path used, so a run can be read back, but the *choice* is not an issue anywhere — a stale merged-candidates file is read without a word | task 3's register: a decision with no check that sees it |
| F4 | **`validate-plan` and `evaluate-day` are the two commands that write nothing.** For `validate-plan` that is the §8 contract. For `evaluate-day` it is F1 | — |
| F5 | **`places/places.json` is the single join for everything downstream of discovery** — five commands read it, and four of them refuse without it. It has no version, and that is held by a refusal rather than by a name: [cli_places.py:211](../../src/gpx_to_trip/cli_places.py#L211) refuses a second search while any `places/` artifact exists, and `--replace-places` is the deliberate override that then rewrites the document every later artifact was derived against. L-09 is the run that cost. So the join is protected where `plans/day-<n>-stops.json` and `plans/areas-<category>.json` are not (F2) — the same risk, answered in one place and not the other two | task 3, and slice 7c's immutability entry |
| F6 | Not a flow finding but found while reading the writers: **seven sites coerce an unknown to zero, and one of them reaches a reported figure.** The real one is the density rule, [places.py:714–728](../../src/gpx_to_trip/places.py#L714): an unknown bin count reads as `0` in the core test, in the window extension test and in the window's `total` and `weighted` sums, so `DensityWindow.count` can span bins whose count is unknown and is reported as a measured count — only the per-bin `role: "unknown"` in `DensityScan` says otherwise. Narrow: [cli_day.py:688](../../src/gpx_to_trip/cli_day.py#L688) and [:765](../../src/gpx_to_trip/cli_day.py#L765) report `per_km` as `0.0` for a zero-span window. **Not defects**, on a second reading: [schedule.py:578](../../src/gpx_to_trip/schedule.py#L578) and [:582](../../src/gpx_to_trip/schedule.py#L582) sit behind a guard that returns `ascent_m: None` when any leg inside the stretch is unmeasured, so the `or 0.0` is unreachable as a default and only reads like one; `assemble.py:222` and `research.py:576` are sort keys and report nothing | docs/plan/slice-7c.md, as one entry |

## Part 5 — the flow SKILL.md requires, and what Part 3 was missing

Part 3 was read out of the code, so it holds only the edges a command makes.
`.claude/skills/plan-trip/SKILL.md` prescribes a flow with **twelve more nodes
and three loops**, and most of the missing nodes are documents the agent writes
by hand: **a flow map built from the code cannot see the half of the run that no
tool writes**, and that half is where the figures a plan rests on are assembled.

**Those nodes were already documented, and this part should have started from
that.** docs/development.md § runs § *The layout of a closed run* lists every
path a run holds with what writes it, the hand-written ones included, derived
from a closed run of 32 artifacts. Reading it afterwards changed two rows below
and found a third thing: it names one node this file had missed —
`plans/day-<n>-schedule-with-visit.json` — and **its own `evaluate-day` row is
stale**, saying the tool *"takes a derived budget or a stated one and not a
derived budget plus an addition, so adding a visit means restating the whole
stop budget"*, which `--stop-addition`
([cli_day.py:103](../../src/gpx_to_trip/cli_day.py#L103)) and D-38 contradict.
That is M1 again in the other direction: the layout table is a map nothing
checks either.

### The nodes no command writes

| Node | Written by | Read by | Named where |
| --- | --- | --- | --- |
| `<record.json>` | the agent, from the rider's own words | `save-request` | SKILL § 1. **Location unspecified** — only the `input/request-record-<n>.json` it becomes is in the run |
| `<run>/plans/day-<n>-schedule.json` | **a shell redirect** of `evaluate-day` | `match-stops`, `assemble-day` | SKILL § 6, which names the path and says why `plans/` and not the run root; docs/development.md § runs lists it |
| `<run>/plans/day-<n>-schedule-with-visit.json` | **a second shell redirect** of `evaluate-day`, re-run with a visit's time | `assemble-day` | **docs/development.md § runs only.** SKILL § 7 requires the re-run (loop 1) and names no path for it |
| `<run>/plans/day-<n>-judgement.json` | the agent — the date, assumptions, uncertainties, overnight area, provisional | `assemble-day --judgement` | SKILL § 7, which requires it inside the run |
| `<run>/plans/day-<n>-visit.json` | the agent | `match-stops --stop` **and** `evaluate-day --stop-addition` | SKILL § 6 and § 7 |
| `<research-plan.json>` | the agent, selecting from `places/places.json` | `save-research-plan` | SKILL § 4a. Location unspecified |
| the worker's result | a research worker, **deliberately outside the run** | `save-worker-result` | SKILL § 4b: a worker writing into `<run>/workers/` is the one thing the boundary exists to prevent |
| `<draft.json>` | the agent; its `request` is **copied back out of** `input/request-record-<n>.json` | `save-plan` | SKILL § 7. Location unspecified |
| `<run>/report.md` | the agent, by hand | nobody | SKILL § 9. **The only artifact the Done-when list requires that no command writes and no check reads** |
| `<run>/notes.md` | `append-note` | nobody | write-only; five phases are prescribed (`request`, `discovery`, `research`, `schedule`, `validation`) |
| `<run>/events.jsonl` | every command, via [cli.py:121](../../src/gpx_to_trip/cli.py#L121) | nobody in `src/` — `Run.events()` has no caller outside tests | SKILL § Done when checks it by eye |
| `places/places.json`, read **back** | — | the agent, for §4a candidate selection and for each category's `longest_gap_covered_by` | SKILL § 4a |
| `workers/research-plan-<n>.json`, read **back** | — | the agent, to compose both briefs "read back from the research plan rather than composed afresh" | SKILL § 4b |

### The loops

Part 3's chain is a line. The prescribed flow is not:

1. **`evaluate-day` runs at least twice for one day, and the second run is
   mandatory.** Once for the figures (§ 5), once redirected to
   `plans/day-<n>-schedule.json` (§ 6), and again whenever a visit was added:
   *"If you added a visit after evaluating, re-run `evaluate-day` with its time
   and assemble from that response"* (§ 7), because `assemble-day` fails when
   the stops total more than the schedule's own stop time covers.
2. **`match-stops` runs again when a stop is decided on**, with `--stop`.
3. **`validate-plan` at exit 3 sends the agent back to `assemble-day` and
   `save-plan`**, which version; the schedule redirect does not.

### What the comparison shows

| # | Finding | Where it lands |
| --- | --- | --- |
| S1 | **Four commands make `--run` optional, and they are exactly four of the commands whose events the Done-when list requires**: `inspect-route` ([cli_route.py:96](../../src/gpx_to_trip/cli_route.py#L96)), `evaluate-day` ([cli_day.py:126](../../src/gpx_to_trip/cli_day.py#L126)), `validate-plan` ([cli_plan.py:887](../../src/gpx_to_trip/cli_plan.py#L887)), `export-days` ([cli_plan.py:958](../../src/gpx_to_trip/cli_plan.py#L958)). `cli_support.add_run_option`'s docstring gives the reason — an exploratory call outside a run is legitimate — and it is a good reason. The consequence is that SKILL.md's *"a call without it did not happen as far as the run is concerned"* is a rule only the agent keeps, on the four calls where forgetting it is invisible | task 3: a decision with no check that sees it |
| S2 | **`export-days --out-dir` is required, unchecked, and can write the day's GPX anywhere** while `<run>/exports/` — which Done-when requires to hold one GPX per riding day — stays empty. `assemble-day` has `day_input_outside_the_run` for its *inputs*; nothing is the equivalent for this output, and the run would record the export event with a path outside itself | a check; sits with P5 |
| S3 | **The schedule redirect is the one unversioned document in a chain of versioned ones**, and the two documents disagree on whether loop 1 even writes a second file. `save-request`, `save-research-plan`, `save-worker-result`, `merge-research`, `assemble-day` and `save-plan` all version or count. `plans/day-<n>-schedule.json` is a fixed name written by a shell redirect; docs/development.md § runs says the re-run goes to `day-<n>-schedule-with-visit.json` *"and both responses stay, because the first is where the derivation is"*, while SKILL § 7 — the file the agent actually follows — requires the re-run and names no second path. So whether the mandatory re-run destroys the schedule the first `match-stops` resolved against depends on which document was read, and `plans/day-<n>-stops.json` (F2, also fixed-name) may then belong to a schedule the run no longer holds. **Nothing in code holds either convention** | **P5, and it is the strongest case in it** |
| S4 | **A day's figures can be assembled from a schedule that is not the day's.** `assemble-day` reads every figure from the document it is given and checks only that the stops fit the schedule's stop time. With both the schedule and the stops artifact at fixed names and rewritten by loop 1, the pairing of the two is held by nothing — and SKILL.md § 7's *"Pass the schedule the day actually holds"* is the only statement of the requirement | task 3; the check belongs with P5 |
| S5 | **The tool's own help and SKILL.md give different instructions for the visit document.** [cli_day.py:111](../../src/gpx_to_trip/cli_day.py#L111) says of `--stop-addition` that *"the same file goes to `assemble-day --stops`"*; SKILL.md § 6 says *"do not pass the visit document to `assemble-day` as well: this call's artifact already carries it."* Both are right about their own path — the help assumes the visit did not go through `match-stops --stop`, SKILL.md assumes it did — and neither says which path it is describing. The outcomes differ by a stop placed in the day twice | task 2, which has to state the two paths; then one of the two texts is wrong and gets fixed |
| S6 | **`report.md` is the deliverable and the only required artifact outside the tool chain.** Nothing writes it, nothing reads it, and no check sees it, while §9's labelling rule — every statement marked source-reported, calculated, estimated, model recommendation, unverified or user-supplied — applies to it alone. pass 2's wrong published arrival time was a figure in this file | P3 and P6: the projection exists so a report can be written without reprocessing |
| S7 | **Eight of the twelve nodes are written by hand, and three of those have no prescribed location at all** — see § *The hand-written nodes* below. Two commands persist the path of such a document into the run, and only one of them warns: `assemble-day` records all three of its input paths and raises `day_input_outside_the_run` ([cli_day.py:461](../../src/gpx_to_trip/cli_day.py#L461)), while `save-request` writes `source: str(args.record)` ([cli_run.py:252](../../src/gpx_to_trip/cli_run.py#L252)) into `input/request-record-<n>.json` — the path of the one document whose location nothing prescribes — and says nothing | task 2; the warning's coverage is a register row |
| S8 | **`notes.md` and `events.jsonl` are write-only inside the package**, and both are load-bearing in Done-when. The spend figures, the cached-answer ages and the per-call `duration_ms` a reader is told to check are all read by eye. P7's `runtime_s`/`tokens` lands in the same place | P6, P7 |

### The hand-written nodes

Eight of Part 5's twelve nodes are produced outside the tool chain. `notes.md`
and `events.jsonl` are written by commands, and the two read-back edges are
reads, not nodes — which is why the count here is eight and not twelve.

| Node | Written by | Location | Prescribed where | Path persisted into the run? |
| --- | --- | --- | --- | --- |
| `<record.json>` — the drafted `RequestRecord` | the agent, from the rider's own words | **unspecified** | SKILL § 1 names the artifact it becomes, not where the draft lives | **yes, unwarned** — `save-request` writes `source: str(args.record)` ([cli_run.py:252](../../src/gpx_to_trip/cli_run.py#L252)) |
| `<research-plan.json>` — the budget distribution | the agent, selecting from `places/places.json` | **unspecified** | SKILL § 4a | no |
| `<draft.json>` — the plan draft, carrying `title` and the request copied back out of `input/request-record-<n>.json` | the agent | **unspecified** | SKILL § 7 | no |
| the worker's result | `research-sights` / `research-services` | **a scratch path outside the run**, and no path beyond that | SKILL § 4b, which gives the reason: a worker writing into `<run>/workers/` is what the boundary exists to prevent | no — `save-worker-result` writes a checked copy and does not record where the original was |
| `<run>/plans/day-<n>-schedule.json` | a **shell redirect** of `evaluate-day` | prescribed, inside the run | SKILL § 6, with the reason a day's documents do not sit at the run root | yes — `assemble-day` records it, and warns only if it is outside the run |
| `<run>/plans/day-<n>-judgement.json` | the agent — date, assumptions, uncertainties, overnight area, provisional | prescribed, inside the run | SKILL § 7 | yes, as above |
| `<run>/plans/day-<n>-visit.json` | the agent | prescribed, inside the run | SKILL § 6 and § 7; read by `match-stops --stop` **and** `evaluate-day --stop-addition` (S5) | yes, as above, when passed to `assemble-day --stops` |
| `<run>/report.md` | the agent, by hand | prescribed, inside the run | SKILL § 9 | n/a — nothing reads it (S6) |

Three of the eight are the §9 labelling rule's whole surface at once: the
report, the judgement and the visit are where a figure can be stated without a
tool having produced it. The other five are inputs a tool validates.

## Part 6 — what data each step uses (task 2)

docs/trip-planning/procedure.md § How to read a step makes **Takes**, **Gives**,
**Code owns**, **Agent owns** and **Not settled here** the contract.
`.claude/skills/plan-trip/SKILL.md` says which part of it runs and with which
commands, and that *"where the two disagree, the procedure wins and this file is
wrong."* This part puts the two beside the code: per step, the artifacts it
reads, what it writes, the decision it makes and on what — and, where they
differ, what the procedure assigns to code against what code performs.

**The numbering does not line up, and that is worth stating once.** SKILL.md
runs seven of the ten steps (§1, §2, §3, §5, §6, §8, §9) in eleven numbered
sections of its own:

| SKILL step | Procedure step | Commands |
| --- | --- | --- |
| 0. Open the run | none — § Working notes | `new-run` |
| 1. Establish the request | §1 | `save-request`, `append-note` |
| 2. Inspect the route | §2 | `inspect-route` |
| 3. Discover places | §3 | `find-places-along-route` |
| 4a/4b/4c. Research | §5 | `save-research-plan`, `save-worker-result`, `merge-research` |
| 5. Assemble the schedule | §6 | `evaluate-day` |
| 6. Resolve the breaks | §6 | `evaluate-day` (redirected), `match-stops`, `propose-areas` |
| 7. Build each day, then save the plan | §6, **and §9's persistence** | `assemble-day`, `save-plan` |
| 8. Validate | §8 | `validate-plan` |
| 9. Export and report | §9 | `export-days`, `report.md` by hand |
| 10. Close the run | none — § Working notes | `close-run` |
| — | §4, §7, §10 | not run; SKILL § *What this skill does not do* |

Three consequences: **§6 is three SKILL steps**, which is why a day's figures
pass through four documents before reaching a plan; **§9's persistence runs
inside SKILL step 7, before §8 validates**, so the plan version is written and
then validated rather than the reverse the procedure's *"Takes: the validated
plan"* implies; and **the run's own lifecycle is outside the numbered
contract**, so `close-run --status complete | abandoned` — a judgement — has no
step that states its criteria.

### Step 0 — open the run (no procedure step)

| | |
| --- | --- |
| **Reads** | the track, and `--request` where the rider wrote one; both **copied** into `input/` rather than referenced |
| **Writes** | `manifest.json`, `input/<track>`, `input/<request>`, the empty `input/`, `exports/`, `workers/` |
| **Decision** | none in code. The run slug and whether a run is `complete` or `abandoned` at the end are the agent's, on no recorded criterion |
| **Code performs** | the copy, the timestamped id, `source_commit`/`source_dirty` passed in by `cli_run` |

### Step §1 — establish the request

| | |
| --- | --- |
| **Reads** | the rider's own words — **not an artifact**. `schema --model trip-request`, `schema --model request-record` as the contract |
| **Writes** | `input/request-record-<n>.json`, one per version the rider corrected |
| **Code performs** | `review_request` and D-42's refusal of a value nothing accounts for; the track resolving to a readable file; `TripRequest.start_time_for` resolving a day's start from the default and its overrides |
| **Agent decides** | preference vs hard limit — **on the rider's own wording**, quoted into `stated`; ask vs carry a labelled assumption — on *"critical enough to ask or small enough to carry"*, which names no threshold; whether the request is coherent enough to proceed — no criterion recorded anywhere |
| **Not settled here** | where a named stop sits (§3); the day count (§4) |

Two of §1's **Code owns** clauses have no code:

- *"deriving day dates from the start date."* `request.py:231` warns
  `request_has_no_start_date` and nothing derives a date. `DayPlan.date`
  arrives from the hand-written `day-<n>-judgement.json`, so a date the
  procedure assigns to calculation is in practice a judgement.
- *"deriving which kinds of place the request implies from its interests,
  limits and mandatory stops."* Nothing in `src/` does this. SKILL § 3 assigns
  it to the agent instead — *"`attraction` where the request shows an interest
  in sights"* — with the criterion stated as *search what the day turns on*.

### Step §2 — inspect the route

| | |
| --- | --- |
| **Reads** | `input/<track>.gpx` only |
| **Writes** | `route/profile-<slug>.json` (full resolution); the response carries the summary, the coarse profile and the findings |
| **Code performs** | every figure, the noise threshold reported with the ascent, elevation coverage apart from the totals, which stretches have no elevation at all |
| **Agent decides** | whether the track is usable as a backbone — **on the response's own findings**: recording gaps, several tracks in one file, no elevation anywhere; and whether the track plausibly is the trip described, which is raised as a question, not settled |

Two more **Code owns** clauses with no code, both for the same reason:

- *"whether the track returns to where it started."* `RouteSummary` carries
  `start` and `end` coordinates and nothing compares them.
- *"the mechanical contradiction check — the route's length and climbing
  against the recorded hard limits."* **`inspect-route` never receives the
  request**, so this check cannot exist in this step. It exists one step later
  and against a different subject: `schedule.evaluate_day` checks a day's
  limits, and `validate._check_hard_limits` checks the plan's. SKILL § 2 assigns
  the route-level contradiction to the agent — *"If the route total already
  breaks a hard limit… Report it; do not plan around it (R-02)."*

### Step §3 — discover places along the route

| | |
| --- | --- |
| **Reads** | the track; the category list, chosen by the agent; `--cache-dir` where a query was already asked |
| **Writes** | `places/places.json`, `places/sources.json`, `places/query-<category>-<chunk>.overpassql`, `places/raw-<category>-<chunk>.json`, `places/route-bins-<slug>.json` |
| **Code performs** | the queries, the chunking against `--query-budget` (D-24), dedup, positions along the track, the gaps over the whole route, `longest_gap_covered_by`, one source record per retrieval, and the refusal of a second search (D-22, L-09) |
| **Agent decides** | which categories — on *what the day turns on*, with an unsearched category staying visible by name (D-25); `--refresh` — on whether the day turns on something that may have changed; `--replace-places` — on whether the earlier answer is meant to go; and whether an empty answer is believed, on the endpoint's own status page |

**§3's named-constraint half is not built.** The step's **Gives** promises *"a
position for each named constraint that could be matched and a named unresolved
constraint for each that could not"*, and **Code owns** *"the unambiguous name
matches"*. `mandatory_stops` appears in `src/` only in `models.py` (validation)
and `request.py` (provenance): **nothing ever matches a rider-named place to a
discovered one**, and none of `validate`'s 16 checks reads `mandatory_stops`,
`interests` or `locked_decisions`. SKILL § 3 does not mention the matching at
all. It is slice 7c's, as *§3's local match of a rider-named stop*.

### Step §4 — propose stages

Not run, and no command exists. **Takes** the profile, the §3 candidates and
gaps, the limits and the placed constraints; **Gives** several ordered boundary
sets. Blocked on detour costing (docs/specification.md §6). SKILL says to ask
the rider where the days end rather than choosing, so for a multi-day request
the boundaries are user-supplied and the step's **Code owns** — permitted day
counts, the enumeration, each day's load — does not exist.

### Step §5 — research selected stops and services

| | |
| --- | --- |
| **Reads** | `places/places.json` — by the agent, for selection and for each category's longest gap and `longest_gap_covered_by`; `workers/research-plan-<n>.json` — **read back** by the agent to compose both briefs; the workers' scratch results, deliberately outside the run; `places/sources.json`, so a cited id may resolve in the run's own discovery register (D-41) |
| **Writes** | `workers/research-plan-<n>.json`, `workers/<worker>-<n>.json` (one per worker), `workers/merged-candidates-<n>.json` |
| **Code performs** | the quota arithmetic against A-17's cap of 40 and the refusal of quotas over it; the refusal of a candidate the run never discovered, of a citation resolving nowhere, and of a position without a reference; the join on the OSM reference; the spend report per topic |
| **Agent decides** | which candidates and which claims per topic — **on a `note` per candidate, because the reproducible rule is not built and SKILL says so**; the quota split — on *12 sights and 5 services*, justified by slice 4 having spent 18 and 3; whether the day turns on a service at all — on D-35, the longest gap against what covers it; when evidence is strong enough to plan on — **no recorded criterion**; whether to drop `provisional` — on D-15, only where research settled something the day depends on |

The pre-allocation is the step's own structural decision: two workers in flight
cannot read a shared counter, so the cap is distributed here or not enforced at
all. What the code cannot see is the second axis of the spend — P7.

### Step §6 — assemble the schedule (three SKILL steps)

| | |
| --- | --- |
| **Reads** | the track and the day's span; the limits the request states; `plans/day-<n>-schedule.json` (the redirect) — by `match-stops` and `assemble-day`; `places/places.json`; the newest `workers/merged-candidates-*.json`; `places/route-bins-*.json`; `plans/day-<n>-visit.json` — by `match-stops --stop` **and** `evaluate-day --stop-addition`; `plans/day-<n>-stops.json`; `plans/areas-<category>.json`; `plans/day-<n>-judgement.json`; `input/request-record-<n>.json` — read back for the plan draft's `request` |
| **Writes** | nothing from `evaluate-day`; `plans/day-<n>-stops.json`; `plans/areas-<category>.json`; `plans/day-<n>-v<N>.json`; `plans/plan-v<N>.json` |
| **Code performs** | all the arithmetic and the assumptions behind it; the derived rest and meal budget where none was stated (A-12, D-14); an addition named beside the budget rather than folded into it (D-38); an activity at a day's end counted off the bike (D-39); the position, the reach cost and the candidate weight in one pass for rule-placed and decided stops alike (D-40); the mapped `opening_hours` read against the arrival; the density rule over the route bins (D-27, A-16); the version on every day and every plan |
| **Agent decides** | which researched stops belong to the day **and how long to allow for each — the criterion for the duration is nowhere, which is P8**; whether a finding rules a place out, *because no tool can tell a fort worth visiting from an unschedulable ruin*; whether to accept a mapped closure — on D-29, verify or carry it as a lead; what buffer the trip warrants, against the `--buffer-hours` default; the day's date, assumptions, uncertainties, overnight area and provisional flag, written as the judgement document |

**The one place the procedure and the implementation assign a decision
differently.** §6 **Agent owns** *"whether a derived break should move,
lengthen, or go, with the reason recorded."* SKILL § 6 removes two thirds of
that: a stop *"is **never moved** further"* to find a place (D-25), and
*"matching establishes what a stop is, never how long it lasts — a match that
lengthened the stop would inflate the day every time it succeeded."* Both
halves are D-25, which states them in those words. The
code implements SKILL. By SKILL's own preamble the procedure wins and SKILL is
wrong; by the decisions the runs produced, D-25 and D-34 are right. **Recorded,
not resolved** — it is a register row, and whichever way it goes one of the two
documents changes.

### Step §7 — review the trip as a whole

Not run; needs a delegated audit pass. Its **Code owns** half is partly built
but lives in §8: *"continuity along the supplied track"* is
`validate._check_trip_is_continuous`. Its **Agent owns** half — whether effort
is distributed across the trip and not only within a day, whether interests are
spread rather than crowded, whether the trip has somewhere to arrive — has no
artifact and no check.

### Step §8 — validate

| | |
| --- | --- |
| **Reads** | `plans/plan-v<N>.json`; `workers/<worker>-*.json` via `--run` |
| **Writes** | nothing. Exit `0` / `3` / `1` is the outcome |
| **Code performs** | 16 checks and the verdict. *"Whether the plan passes is not the agent's assessment to make or to summarise differently"* |
| **Agent decides** | how to revise within the constraints; when a conflict needs the rider; when to stop and report a partial result |

`--run` is optional here (S1), and without it the two research-aware checks —
`worker_findings_reach_the_plan` and `claims_verified_or_leads` — report
themselves unverifiable. So the one step whose **Code owns** line is absolute
can be run in a form that checks less, and nothing records that it was.

### Step §9 — save and report

| | |
| --- | --- |
| **Reads** | the plan draft and `--day` files (`save-plan`, in SKILL step 7); the track and the boundaries (`export-days`); the plan, `places/sources.json` and the workers' records — **by the agent**, to write the report |
| **Writes** | `plans/plan-v<N>.json`; `exports/<prefix>-<n>.gpx`; `report.md` **by hand** |
| **Code performs** | persistence and versioning; the exports, with boundaries snapped to recorded track points (D-07) |
| **Agent decides** | what the report foregrounds and how the trip is described, in the rider's terms rather than the project's |

**§9 is where a Code-owns line and the implementation diverge most.** The
procedure says code owns *"emitting the register, the checklist, the notice, and
the exports, so none of them can be omitted or paraphrased away"*, and that
*"where a statement came from is derived from where its value sits in the plan,
not asserted after the fact."* **Only the exports are emitted by code.** The
source register, the preparation and verification checklist, the required
notice and the §9 provenance labels are all written by hand into `report.md`,
which no command writes and no check reads (S6). pass 2's published arrival
time was a figure in this file.

Two smaller ones in the same step: `export-days` takes `--boundaries-km` **on
the command line and not from the plan**, so a day boundary is retyped by the
agent and nothing compares the exports with the plan's days; and `--out-dir` is
unchecked against the run (S2).

### Step §10 — handle corrections

Not run; one pass only. **Code owns** versioning rather than overwriting —
which exists, on every `save-` command — plus *"revalidating affected results"*
and *"showing what differs between versions"*. **No diff exists**: nothing in
`src/` compares two plan versions or two day versions, although both are
deliberately kept.

### What the step-by-step reading shows

| # | Finding | Where it lands |
| --- | --- | --- |
| D1 | **Seven clauses on a Code owns line have no code.** §1's day dates and implied place kinds; §2's loop detection and route-level contradiction check; §3's unambiguous name matches and its named-unresolved-constraint output; §9's register, checklist and notice. Five of the seven are performed by the agent instead, and the procedure's own § How to read a step says a figure on that line *"is never produced by model arithmetic"* | task 3: each is a register row whose owner is wrong in one of the two documents |
| D2 | **A rider's `mandatory_stops`, `interests` and `locked_decisions` reach the plan and no check reads them.** All 16 `validate` checks are about the plan's internal consistency and its sources. So the question *does this plan answer the request* is asked by nothing — which is also §7's **Agent owns** half, and §7 is not run | task 3; slice 7c owns the §3 half |
| D3 | **§6 is three SKILL steps and four documents**, and the procedure's `Takes` line names none of them because it describes information, not formats. The consequence is S3 and S4: the pairing of a schedule with the stops resolved against it is held by no artifact name and no check | P5 |
| D4 | **§9's persistence runs before §8 validates.** `save-plan` is in SKILL step 7; `validate-plan` in step 8. The procedure's §9 *"Takes: the validated plan"* describes the report, not the plan version — the version is written first and validated after, and the exit-3 loop writes another. Nothing is wrong with the order; what is missing is that one sentence covers both and a reader cannot tell which | task 2's own output: the procedure sentence needs splitting |
| D5 | **The procedure grants a judgement the implementation removed.** §6 **Agent owns** *"whether a derived break should move, lengthen, or go"*; SKILL § 6 and the code forbid moving it and forbid lengthening it on a match, both under D-25. One of the two documents is wrong by its own rule | a register row; one document changes |
| D6 | **Three agent decisions rest on no recorded criterion at all**: whether the request is coherent enough to proceed (§1), when research evidence is strong enough to plan on (§5), and how long to allow for a researched stop (§6). The third is P8 — `validate-plan` cannot tell a worker's figure from an invented one | task 3, and P8 |
| D7 | **The run's lifecycle is specified outside the ten steps**, so `close-run --status complete` — the claim that the spine ran end to end — is an agent judgement against a Done-when list no code reads | task 3 |
| D8 | **`export-days` takes its boundaries from the command line, not from the plan.** A day boundary is retyped by the agent at the last step of the run, and `_check_trip_is_continuous` checks the plan's own days rather than the exported files. SKILL § 7's *"do not retype a figure anywhere"* applies to assembly and stops short of the export | a check; sits with P5 |
| D9 | **Two steps are not run and each leaves a code half stranded.** §7's continuity check lives in §8; §10's revalidation and version diff do not exist although every artifact is versioned for them. The versioning is therefore paid for and not yet used | docs/plan/future.md, and slice 7's build half |
| D10 | **Nothing a step writes records which step wrote it.** The artifact names carry a subject (`places`, `workers`, `plans`) and the event log carries a command, but no artifact says *this is §6's output*, so this table is the only mapping from a procedure step to the data it used — and it is prose, which is what task 1's test exists to avoid for the module graph | task 5: a map nothing checks is the drift M1 demonstrates |


---

## The extracted appendices

Everything below is printed from `src/gpx_to_trip/` by one script that walks the
abstract syntax tree; no row is hand-written, and that is the point — a reviewer
disagreeing with a row is disagreeing with the extractor and not with a
judgement. What each appendix cannot see is stated under it.


**What the appendices cannot see.** Appendix 1 resolves `import` statements and
nothing dynamic. Appendix 2 reads a class's own docstring, so a wrong docstring
is reproduced as written. Appendix 3 reads each subcommand's parser and its
handler, so a write performed in a helper the handler calls is reported as
*nothing in its handler* — true of `inspect-route`, which writes
`route/profile-<track>.json` through a helper, and of `export-days`, which
writes `<out-dir>/<prefix>-<n>.gpx` through `gpx_io.write_gpx`. Those two are
the only such cases and are stated here rather than patched into the table.
Appendix 4 lists names, never values or provenance.

### Appendix 1 — the import graph

| Module | Imports (internal) | Third-party |
|---|---|---|
| `__init__` | — | — |
| `assemble` | `models`, `result`, `schedule` | — |
| `cli` | `cli_day`, `cli_places`, `cli_plan`, `cli_route`, `cli_run`, `cli_support`, `gpx_io`, `result`, `runs` | `pydantic` |
| `cli_day` | `assemble`, `cli_support`, `day`, `geo`, `models`, `places`, `research`, `result`, `runs`, `schedule`, `stops` | — |
| `cli_places` | `cli_support`, `geo`, `gpx_io`, `models`, `overpass`, `overpass_cache`, `places`, `research`, `result`, `runs`, `schedule`, `stops` | — |
| `cli_plan` | `cli_support`, `geo`, `gpx_io`, `models`, `research`, `result`, `runs`, `schedule`, `stops`, `validate` | — |
| `cli_route` | `cli_support`, `geo`, `gpx_io`, `models`, `result`, `route`, `runs` | — |
| `cli_run` | `cli_support`, `models`, `request`, `result`, `runs` | — |
| `cli_support` | `result` | — |
| `day` | `geo`, `gpx_io`, `result`, `schedule` | — |
| `geo` | — | — |
| `gpx_io` | `geo` | `gpxpy` |
| `hours` | — | — |
| `models` | — | `pydantic` |
| `overpass` | `geo`, `places` | — |
| `overpass_cache` | `overpass` | — |
| `places` | `geo` | — |
| `request` | `models`, `result` | — |
| `research` | `models`, `places`, `result` | — |
| `result` | — | — |
| `route` | `geo`, `gpx_io`, `result` | — |
| `runs` | — | — |
| `schedule` | `models`, `result` | — |
| `stops` | `day`, `geo`, `gpx_io`, `hours`, `models`, `places`, `result`, `schedule` | — |
| `validate` | `models`, `result`, `schedule` | — |

**Reverse dependencies.**

| Module | Imported by |
|---|---|
| `__init__` | nobody |
| `assemble` | `cli_day` |
| `cli` | nobody |
| `cli_day` | `cli` |
| `cli_places` | `cli` |
| `cli_plan` | `cli` |
| `cli_route` | `cli` |
| `cli_run` | `cli` |
| `cli_support` | `cli`, `cli_day`, `cli_places`, `cli_plan`, `cli_route`, `cli_run` |
| `day` | `cli_day`, `stops` |
| `geo` | `cli_day`, `cli_places`, `cli_plan`, `cli_route`, `day`, `gpx_io`, `overpass`, `places`, `route`, `stops` |
| `gpx_io` | `cli`, `cli_places`, `cli_plan`, `cli_route`, `day`, `route`, `stops` |
| `hours` | `stops` |
| `models` | `assemble`, `cli_day`, `cli_places`, `cli_plan`, `cli_route`, `cli_run`, `request`, `research`, `schedule`, `stops`, `validate` |
| `overpass` | `cli_places`, `overpass_cache` |
| `overpass_cache` | `cli_places` |
| `places` | `cli_day`, `cli_places`, `overpass`, `research`, `stops` |
| `request` | `cli_run` |
| `research` | `cli_day`, `cli_places`, `cli_plan` |
| `result` | `assemble`, `cli`, `cli_day`, `cli_places`, `cli_plan`, `cli_route`, `cli_run`, `cli_support`, `day`, `request`, `research`, `route`, `schedule`, `stops`, `validate` |
| `route` | `cli_route` |
| `runs` | `cli`, `cli_day`, `cli_places`, `cli_plan`, `cli_route`, `cli_run` |
| `schedule` | `assemble`, `cli_day`, `cli_places`, `cli_plan`, `day`, `stops`, `validate` |
| `stops` | `cli_day`, `cli_places`, `cli_plan` |
| `validate` | `cli_plan` |

### Appendix 2 — every class

| Class | Location | Base / kind | Responsibility (its own docstring, first line) |
|---|---|---|---|
| `AssembledDay` | `assemble.py:53` | frozen dataclass | One built day, with what assembling it found. |
| `JsonArgumentParser` | `cli_support.py:41` | argparse.ArgumentParser | An argument parser that reports usage errors in the response envelope. |
| `DaySpan` | `day.py:35` | frozen dataclass | The distance and ascent for one day, however they were obtained. |
| `Point` | `geo.py:25` | frozen dataclass | A single track point. Elevation is optional and often absent. |
| `BoundingBox` | `geo.py:34` | frozen dataclass | **no docstring** |
| `ElevationStats` | `geo.py:42` | frozen dataclass | Elevation totals, reported together with the threshold that produced them. |
| `ProfileBin` | `geo.py:159` | frozen dataclass | Elevation change over one stretch of the route. |
| `ElevationProfile` | `geo.py:218` | frozen dataclass | How a route's climbing is distributed along it. |
| `TrackPosition` | `geo.py:418` | frozen dataclass | Where something sits in relation to the track. |
| `GpxError` | `gpx_io.py:15` | ValueError | Raised when a GPX file cannot be read or contains no usable track. |
| `Track` | `gpx_io.py:20` | frozen dataclass | A flattened track: all segments of all tracks, in file order. |
| `Verdict` | `hours.py:75` | frozen dataclass | What one ``opening_hours`` value says about one moment, and why. |
| `StrictModel` | `models.py:36` | BaseModel | Base model that rejects unknown fields. |
| `DailyLimits` | `models.py:102` | StrictModel | Soft preferences and hard limits for a riding day. |
| `TripRequest` | `models.py:115` | StrictModel | The user's request: route, dates, limits, and fixed decisions. |
| `RequestRecord` | `models.py:165` | StrictModel | The request as §1 established it, with where every value came from. |
| `Source` | `models.py:237` | StrictModel | A record of one external source actually consulted. |
| `NearestCandidate` | `models.py:330` | StrictModel | The closest discovered place of one category to a stop that stayed a position. |
| `StopSearch` | `models.py:371` | StrictModel | What was looked for at a stop that is still a position, and not found. |
| `StopWeight` | `models.py:422` | StrictModel | What a candidate was worth when a stop was placed, and what said so. |
| `StopHours` | `models.py:438` | StrictModel | What the run's own mapped hours say about the moment the day arrives. |
| `StopPlacement` | `models.py:476` | StrictModel | The three criteria one stop was placed against, as figures (D-40). |
| `StopSpan` | `models.py:556` | StrictModel | The area a stop covers when it is a stretch of route rather than a point. |
| `StopAlternative` | `models.py:583` | StrictModel | A stop that could replace another, never one taken as well as it. |
| `PlannedStop` | `models.py:606` | StrictModel | A stop placed in the schedule, with the time it is expected to consume. |
| `OvernightArea` | `models.py:660` | StrictModel | A suggested overnight *area*. |
| `DayPlan` | `models.py:674` | StrictModel | One riding day of the plan. |
| `Plan` | `models.py:706` | StrictModel | A versioned trip plan. |
| `Candidate` | `models.py:730` | StrictModel | One option returned by a research worker, before the coordinator selects. |
| `CandidateFinding` | `models.py:773` | StrictModel | What one worker returned about one place, against the claims it was asked for. |
| `MergedCandidate` | `models.py:798` | StrictModel | One place, with every worker's findings about it joined on its OSM reference. |
| `MergedCandidates` | `models.py:825` | StrictModel | The run's research joined into one candidate list the coordinator selects from. |
| `ResearchCandidate` | `models.py:840` | StrictModel | One place a topic is to research, identified as discovery identified it. |
| `ResearchTopic` | `models.py:879` | StrictModel | One purpose, owned by one worker, with its own depth and its own quota. |
| `ResearchPlan` | `models.py:921` | StrictModel | How one run's research is distributed before any of it is spent. |
| `WorkerResult` | `models.py:970` | StrictModel | The structured result of one bounded research task. |
| `DayJudgement` | `models.py:1000` | StrictModel | What a day carries that no tool can calculate: the reading of it. |
| `OverpassError` | `overpass.py:76` | RuntimeError | A query could not be completed. |
| `OverpassRateLimited` | `overpass.py:84` | OverpassError | The server refused the request under its per-IP rate limit. |
| `OverpassUnavailable` | `overpass.py:88` | OverpassError | The server did not answer, twice: overloaded, or unreachable from here. |
| `CachedResponse` | `overpass.py:93` | frozen dataclass | A response a cache already held, with the time it was actually fetched. |
| `ResponseCache` | `overpass.py:100` | Protocol | What ``fetch_cached`` needs of a cache, and nothing more. |
| `FetchResult` | `overpass.py:126` | frozen dataclass | One answer, and whether it came from the network or from a cache. |
| `Chunk` | `overpass.py:147` | frozen dataclass | One stretch of route queried in a single request. |
| `MemoryCache` | `overpass_cache.py:75` | plain | A cache that lives for the length of the process. |
| `FileCache` | `overpass_cache.py:112` | plain | Entries as files under ``root``, one JSON document each. |
| `Category` | `places.py:34` | frozen dataclass | What one category looks for, and how far from the route it may be. |
| `Place` | `places.py:297` | frozen dataclass | One place found near the route, positioned against it. |
| `Gap` | `places.py:334` | frozen dataclass | A stretch of route with no place of one category found near it. |
| `GapCoverage` | `places.py:353` | frozen dataclass | What another category found inside a gap this one reports. |
| `CategoryResult` | `places.py:413` | frozen dataclass | What the pass established about one category. |
| `DensityBin` | `places.py:565` | frozen dataclass | One stretch of route and what was counted in it, for density alone. |
| `DensityWindow` | `places.py:592` | frozen dataclass | A stretch of route dense enough in one category to be spent time in. |
| `DensityBinScore` | `places.py:633` | frozen dataclass | One kilometre of route with the density figures the rule computed for it. |
| `DensityScan` | `places.py:656` | frozen dataclass | Every window the density rule considered, and what it decided about each. |
| `CandidateWeight` | `places.py:808` | frozen dataclass | One candidate's weight, with the tags that produced it. |
| `RouteBin` | `places.py:908` | frozen dataclass | Terrain, candidate density, and accrued stop time over one stretch. |
| `RouteBinTable` | `places.py:942` | frozen dataclass | Every bin of a route, with what the discovery pass found in each. |
| `PlaceSurvey` | `places.py:1074` | frozen dataclass | Everything the discovery pass established for one route. |
| `RequestReview` | `request.py:40` | frozen dataclass | A request record and what is wrong with it. |
| `ResearchPlanReview` | `research.py:79` | frozen dataclass | A research plan with its candidates resolved, and what is wrong with it. |
| `Researched` | `research.py:375` | frozen dataclass | Which places a run's research settled something about, and which it did not. |
| `Merge` | `research.py:479` | frozen dataclass | Every worker's findings joined on the places the run discovered. |
| `Issue` | `result.py:34` | frozen dataclass | One thing worth the caller's attention. |
| `Result` | `result.py:98` | frozen dataclass | What a subcommand returns, ready to be serialised as the response. |
| `RouteSummary` | `route.py:49` | frozen dataclass | Deterministic summary of one GPX track. |
| `Run` | `runs.py:49` | frozen dataclass | A created run directory and its standard subdirectories. |
| `SpeedModel` | `schedule.py:64` | frozen dataclass | Converts distance and ascent into an estimated riding time. |
| `Leg` | `schedule.py:100` | frozen dataclass | One stretch of a riding day, with the climbing recorded inside it. |
| `RestModel` | `schedule.py:129` | frozen dataclass | Turns a day's riding into rest and meal stops. |
| `StopPlan` | `schedule.py:189` | frozen dataclass | Rest and meal stops derived for one day, and what produced them. |
| `StopAddition` | `schedule.py:674` | frozen dataclass | Stop time added to a day beside its budget, and what placed it. |
| `DaySchedule` | `schedule.py:707` | frozen dataclass | The computed time budget for one riding day. |
| `StopPosition` | `stops.py:117` | frozen dataclass | Where a rule placed a stop, and what kind of stop it is. |
| `StopMatch` | `stops.py:135` | frozen dataclass | What a discovered place did or did not establish at one stop's position. |
| `Discovered` | `stops.py:360` | frozen dataclass | The places a run found, with the radius each category was searched at. |
| `DecidedStop` | `stops.py:688` | frozen dataclass | A stop a decision placed, with the place the run's own data holds for it. |
| `Placed` | `stops.py:703` | frozen dataclass | Every stop of one day after one placement pass (D-40). |
| `CheckResult` | `validate.py:55` | frozen dataclass | The outcome of one validation check. |
| `ValidationReport` | `validate.py:78` | frozen dataclass | The combined outcome of validating one plan. |

80 classes.

### Appendix 3 — every subcommand, its arguments and its writes

| Command | Arguments | `--run` | Writes (run-relative) |
|---|---|---|---|
| `evaluate-day` | `--day` `--start-time` `--gpx` `--from-km` `--to-km` `--distance-km` `--ascent-m` `--ascent-threshold-m` `--stop-minutes` `--stop-addition` `--buffer-hours` `--flat-speed-kmh` `--ascent-penalty-h-per-1000m` `--preferred-distance-km` `--max-distance-km` `--max-ascent-m` `--max-duration-h` | **optional** | nothing in its handler |
| `assemble-day` | `schedule` `--stops` `--judgement` `--start-km` `--end-km` | required | `plans/day-<n>-v<n>.json` |
| `propose-areas` | `--bins` `--category` `--allowance-min` `--look-min` `--core-factor` `--places` | required | `plans/areas-<n>.json` |
| `find-places-along-route` | `gpx` `--categories` `--radius` `--bin-km` `--ascent-threshold-m` `--route-bin-km` `--gap-warning-km` `--vertex-spacing-m` `--query-budget` `--endpoint` `--cache-dir` `--no-cache` `--refresh` `--replace-places` | required | `places/query-<n>-<n>.overpassql`, `places/raw-<n>-<n>.json`, `places/places.json`, `places/sources.json` |
| `match-stops` | `day` `--stop` `--places` `--reach-budget-m` `--target` `--date` `--research` | required | `plans/day-<n>-stops.json` |
| `save-research-plan` | `plan` `--places` `--run` | required (own `add_argument`) | `workers/research-plan-<n>.json` |
| `save-worker-result` | `result` `--places` `--run` | required (own `add_argument`) | `workers/<n>-<n>.json` |
| `merge-research` | `--result` `--research-plan` `--places` `--run` | required (own `add_argument`) | `workers/merged-candidates-<n>.json` |
| `save-plan` | `plan` `--day` `--run` | required (own `add_argument`) | `plans/plan-v<n>.json` |
| `validate-plan` | `plan` `--flat-speed-kmh` `--ascent-penalty-h-per-1000m` `--worker-result` | **optional** | nothing in its handler |
| `export-days` | `gpx` `--boundaries-km` `--out-dir` `--name-prefix` | **optional** | nothing in its handler |
| `schema` | `--model` | — (takes no `--run`) | nothing in its handler |
| `inspect-route` | `gpx` `--ascent-threshold-m` `--gap-threshold-m` `--bin-km` `--profile-out` | **optional** | nothing in its handler |
| `new-run` | `--slug` `--request` `--track` `--runs-dir` | — (takes no `--run`) | nothing in its handler |
| `append-note` | `--phase` `--text` | required | nothing in its handler |
| `close-run` | `--status` | required | nothing in its handler |
| `save-request` | `record` | required | `input/request-record-<n>.json` |

### Appendix 4 — every module-level constant

| Module | Constants |
|---|---|
| `assemble` | `SCHEDULE_ONLY_STOP_FIELDS`, `STOP_TIME_TOLERANCE_MIN`, `SPAN_TOLERANCE_KM` |
| `cli` | `_UNLOGGED_ARGUMENTS` |
| `cli_day` | `DEFAULT_LOOK_MINUTES`, `DEFAULT_AREA_ALLOWANCE_MIN` |
| `cli_places` | `PROFILE_PLACES_BIN_KM`, `DEFAULT_STOP_TARGETS` |
| `cli_plan` | `REFUSAL_REASONS` |
| `cli_run` | `NOTE_PHASES`, `REFUSAL_REASONS` |
| `geo` | `EARTH_RADIUS_M`, `DEFAULT_ASCENT_THRESHOLD_M`, `DEFAULT_PROFILE_BIN_KM`, `DEFAULT_VERTEX_SPACING_M` |
| `hours` | `_DAYS`, `_MONTHS`, `_UNREADABLE`, `_TIME_RANGE`, `_DAY_SELECTOR`, `_MONTH_SELECTOR` |
| `models` | `MAX_LINE_CHARS`, `MAX_TEXT_CHARS`, `MAX_LIST_ITEMS`, `_ISO_DATE`, `_ISO_MONTH`, `_ISO_YEAR`, `DEFAULT_RETRIEVAL_CAP`, `RETRIEVAL_CAP_REASON`, `MODELS` |
| `overpass` | `DEFAULT_ENDPOINT`, `DEFAULT_QUERY_TIMEOUT_S`, `DEFAULT_HTTP_TIMEOUT_S`, `DEFAULT_QUERY_BUDGET`, `DEFAULT_RETRY_AFTER_S`, `RETRYABLE_STATUSES`, `USER_AGENT` |
| `overpass_cache` | `CACHE_FORMAT_VERSION`, `TTL_WITH_ELEMENTS`, `TTL_EMPTY`, `_FANOUT` |
| `places` | `CATEGORIES`, `DEFAULT_GAP_WARNING_KM`, `VERTEX_SPACING_FRACTION`, `DEFAULT_DENSITY_CORE_FACTOR`, `DEFAULT_DENSITY_MIN_CANDIDATES`, `CANDIDATE_WEIGHTS`, `KEPT_TAGS`, `SHELTER_TAGS`, `DERIVED_COUNTS` |
| `request` | `RIDER_ONLY_FIELDS`, `TIMING_FIELDS`, `HANDED_OVER_FIELDS`, `ALWAYS_ACCOUNTED_FIELDS` |
| `research` | `_WHITESPACE` |
| `result` | `EXIT_OK`, `EXIT_INPUT_ERROR`, `EXIT_CHECKS_FAILED`, `SEVERITIES` |
| `route` | `DEFAULT_GAP_THRESHOLD_M`, `MIN_USEFUL_POINTS`, `MAX_REPORTED_ITEMS`, `SUMMARY_PROFILE_BINS` |
| `runs` | `DEFAULT_RUNS_DIR`, `MANIFEST_NAME`, `EVENTS_NAME`, `NOTES_NAME`, `NOTES_HEADER` |
| `schedule` | `DEFAULT_FLAT_SPEED_KMH`, `DEFAULT_ASCENT_PENALTY_H_PER_1000M`, `DEFAULT_BUFFER_H`, `DEFAULT_REST_MINUTES_PER_HOUR`, `DEFAULT_REST_MINUTES_PER_ASCENT_STEP`, `DEFAULT_REST_ASCENT_STEP_M`, `DEFAULT_UNBROKEN_TAIL_H`, `OFF_RIDE_TOLERANCE_KM`, `DEFAULT_MEAL_INTERVAL_H`, `DEFAULT_MEAL_MINUTES`, `DEFAULT_MIN_MEAL_MINUTES`, `_MARK_TOLERANCE_H` |
| `stops` | `DEFAULT_REACH_BUDGET_M`, `ALONG_ROUTE_COST_WEIGHT`, `OFFSET_COST_WEIGHT`, `DECIDED_POSITION_TOLERANCE_KM`, `_OSM_SOURCE_PREFIXES` |
| `validate` | `_POSITION_TOLERANCE_KM`, `_SEVERITY_FOR_STATUS`, `_OFFER_TERMS` |

88 constants. Their provenance is slice 7a task 4, not this appendix.

---

## How to keep this file current

Three kinds of content, and they age differently.

| Section | Kind | When it needs updating |
| --- | --- | --- |
| Front matter, § A, § E, § F | hand-written, quotations | when the map cites an id it did not before, or when a quoted passage changes in its source |
| § *The substance under review* — Parts 3, 5 and 6 | **verbatim copies** of docs/plan/slice-7a-map.md | whenever the map changes. **The map is the source and this is the copy**: a correction goes into the map first and is re-copied here. Editing it here instead is how the two become two maps, which is the drift M1 reports |
| § B, § C, § D | **verbatim extracts** of docs/development.md § The package, docs/development.md § runs § *The layout of a closed run*, and docs/trip-planning/procedure.md §1–§10's contract lines | whenever those sections change. Replace wholesale; do not edit in place, or this file becomes a third version of a table that already has two |
| Appendices 1–4 | **generated** from `src/gpx_to_trip/` by one AST walk | whenever the package changes. Regenerate; never hand-edit a row |

The generator is about ninety lines: it walks every module's AST for imports,
classes with their docstring first line, each `_add_*` parser's arguments and
`--run` form, each handler's `write_json`/`write_text` targets, and every
module-level `UPPER_CASE` or `DEFAULT_*` assignment. **It is not committed.**
It was written for this dossier and lives outside the repository, which is a
deliberate choice while the map is reviewed once: committing it would be the
speculative infrastructure AGENTS.md § Working approach warns against. If
regeneration becomes routine — or if slice 7a task 1's import-direction test is
written, which needs the same walk — the walk belongs in `tests/` and this
table's last row should then point at it instead.

**Known staleness in the sources, recorded so a reviewer is not confused by
it.** § C's `evaluate-day` row says the tool *"takes a derived budget or a
stated one and not a derived budget plus an addition"*. Appendix 3 shows
`--stop-addition`, and D-38 states the opposite. The row is stale; the map
reports this in its Part 5.

## What is deliberately not in this file

- **The map's Parts 1, 2 and 4, and its review list.** The module dependency
  map, the `places` cohesion measurement, the class map and § *What this map
  does not cover* stay in docs/plan/slice-7a-map.md. Their underlying data is
  Appendices 1, 2 and 4 here, so a reviewer can check the figures those parts
  rest on without the parts themselves; pull them in the same way if the review
  reaches them.
- **The reasoning behind any decision.** § A gives each id's statement so a
  citation can be checked, not its argument so it can be re-litigated. That is
  docs/specification.md, 109 kB, and a reviewer who needs one `D-` in full
  should ask for that section rather than receive all of them.
- **The 49 findings of the two human-driven passes.** They are the input the
  slice answers, not the subject of this review, and they are their own bundle.
- **Any run directory.** A run may hold a rider's own track and request. A
  reviewer who needs to check the flow map against a real run should be sent a
  path listing, which is a decision for the repository owner and not a default.
- **`src/gpx_to_trip/`.** If the review needs to read an implementation, the
  map's own § *What this map does not cover* names R2 — the function level — as
  the missing layer, and that is the gap to close before source becomes the
  answer.
