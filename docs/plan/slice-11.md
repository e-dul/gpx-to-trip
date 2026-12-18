# Slice 11 — the report: a content core, the MD report and its map

**Status: not started; scope agreed in outline (owner, 2026-11-22), design
open in § *Not decided*.** PLAN.md § V1 scope is the scope and § Slice order
its place.

## The design, as a starting point

```
plan + evidence -> content core -> apply the agent's edits -> MD + map SVG
                                                           -> HTML (slice 12)
```

- **The content core says what the report holds, with no markup.** A renderer
  lays it out and words nothing. The day's rows start from
  `variants._day_row`, which lacks the overnight area, sunrise and dusk, and
  the verified-or-lead marks from `Plan.researched_stops`. `backup_lines` and
  `claim_lines` return Markdown today and are split into data and layout.
- **The agent's edits are an input, applied before any rendering** (owner,
  2026-11-22: matching edited text back to blocks "will generate a lot of
  issues", marking it is "another can of worms"). A small file names the plan
  version and does two things: `omit` a section that may be omitted, `add`
  reasoning to a section. Another plan version, an unknown section or a
  section that cannot be omitted is refused.
- **With no edits the report is complete**: no `TO WRITE` marker. With edits
  it is the next report version.
- **The output is never edited or parsed.** Text from the agent and from
  sources is escaped by each renderer.
- **The map is an offline SVG** beside the MD: the track, and stops numbered as
  in the timeline, markers that would overlap merged. A stop with no place is
  put on the track at its `at_km`.

A scratch prototype (2026-11-22, not kept) ran this over the three runs: eight
of their touch-ups, picked and condensed, reached both formats, and all 21
stops reached the map. It had no register, assumptions, failed research,
not-searched rows, provenance classes, sun times or attribution, so it shows
the mechanism and the layout, not that the content is covered.

## What it would hold

- **The report's content, from code:**
  - the notice and a header without run id or paths;
  - the map, and a timeline per day: each arrival from the plan and
    buffer-free, the end of riding, the day's end with the buffer stated once,
    the sun's times from `schedule.daylight` (D-75), never recomputed;
  - a short catalogue of planned places from research's `identity` claim, with
    no new research or fetch;
  - the source register, with failed research and what was not searched or
    failed (slice 8e task 14), kept visible (R-05, D-04);
  - assumptions, open questions and the checklist;
  - OpenStreetMap attribution, on the map too (D-11).
- **Provenance classes as a legend plus exceptions** (owner, 2026-11-22). A
  legend gives the class of each kind of figure that has one class. A value
  is marked only where its class is not the legend's or the legend gives none
  (a stop's minutes), so every figure still has one of §9's six. Code derives
  it from where the value sits:

  | Class | What has it | Known from |
  |---|---|---|
  | user-provided | start, speed, a stop's minutes | the request, `minutes_origin` rider |
  | calculated | distance, ascent, sun times | the tool that made the figure |
  | estimated | riding time, every arrival, detour, effort minutes | rests on A-05, A-12 or a straight line |
  | source-reported | what a place is, hours, visit length | the claim and its source |
  | model recommendation | the planner's pick, the agent's added reasoning | the stop's placement, the edits file |
  | unverified | a lead, an unknown | D-29's verdict |

      Times are estimated from your 15 km/h. Distance, climbing: calculated.
      10:36  Twierdza Srebrna Góra   10 min (yours)      not verified
      11:45  Ostroszowice palace     18 min (estimated)  planner's pick

- **What a correction changed is the agent's statement** (D-95; owner,
  2026-11-22), added to the summary with the conflict that remains. Slice 8e
  task 11's comparison at re-planning is its evidence. The summary is not a
  section that can be omitted. No list of changes comes from code in V1.
- **No internal path, run id, requirement or decision id, or check code** in
  the report (§9).
- **Backups a rider can choose between** (X-12, which slice 9c's register
  reads as this slice's). On the three runs 41 of the 49 listed backups have a
  detour under half a minute, so print "0 min out and back", and 18 have no
  name. They are the nearest by A-20's order, so the detour is the wrong
  figure to show. G-3 and G-8 there are the timeline and the register above.
- **A multi-day plan loops over its days.** What slice 10 adds is § *To sync
  with slice 10*.
- **The decisions and documents that follow when it is built:** D-16 (the
  edits replace editing in place, the classes' form, the audit is V2),
  procedure §9 (*code owns*, and *Done when* with a section omitted), the
  skill, run-layout.md, tools.md, architecture.md. What slice 9e's item 5
  left of the register, the checklist and the day table is this slice's, as
  RP-1 and the classes above settle it: the plan's sources
  alone are not every source consulted, a failed search is no register row
  (source-records.md), and the pacing's `sources` give no §9 class.
- **Tests:** properties on the core (every stop once, figures equal to the
  plan's, no internal content), completeness and escaping per renderer. A
  difference from a baseline report is shown and fails nothing
  (docs/development/testing/index.md § 4).

## What it deliberately leaves out

- **Rewording or shortening one generated entry** (owner, 2026-11-22:
  accepted for V1). The agent omits the section and writes its own, or the
  core improves.
- **V2:** the report's wording as a whole; the audit of the agent's edits
  (docs/plan/future/v2.md § *The audit agent*), so added prose is unchecked in
  V1; PDF.
- **HTML**: slice 12.

## From slice 9e's intermediate report (2026-11-28)

Slice 9e item 5 writes the report's figures from the plan (package 0.34.0).
Read against route 1's hand-written `report-v1.md` (owner, 2026-11-28: good
enough for now), it loses four things this slice's version should consider:

- **Facts in the stop table.** The hand-written note column carried each
  stop's findings ("open 10:00–17:00 Nov–Mar, inside by guided tour only");
  code writes the research verdict and tiers only, so the facts sit in the
  checklist and the uncertainties. A claim's value per stop from the merged
  research would bring them back without prose.
- **Checklist items the plan lacks.** Food and water from the start, lights,
  a restaurant to pick: the coordinator added them to the report, not to the
  plan's `verification_tasks`, which code now writes alone (RP-2). Accepted
  for now (owner, 2026-11-28).
- **The register's depth.** Discovery's queries with radius and count, the
  prefetch sources the plan does not cite, the workers' spend: item 5 lists
  the plan's cited sources with the attribution (RP-1).
- **Bare names.** "Pałac" stands where the coordinator wrote "Krzyżowa —
  palace and Berlin Wall fragment" (RP-6).

### What slice 11 takes from it (slice 9e's close, 2026-11-30)

Item 5 built part of this slice early (owner, 2026-11-28), and closed with
slice 9e:

- **The content core starts from item 5's data**: day figures, stop rows,
  register rows, each with its provenance class (`report.py`). This slice
  extends it with the overnight area, the catalogue and the map, and does
  not replace it.
- **The `TO WRITE` markers** the coordinator edits in place are replaced by
  this slice's edits file (`omit`, `add`), and the skill's report step with
  it.
- **What only the planner writes bounds a report written by code** (owner's
  note in procedure §9, 2026-12-11): the report generated wholly by code,
  the planner reviewing it, and procedure §9's line on what the agent owns
  reread with this slice's redesign of the planner's passages.
- **RP-2 and RP-6** are taken at their starting points; the provenance
  legend's form is item 5's first version. **RP-1 is not:** item 5 writes
  fixed attribution for OpenStreetMap and Wikipedia and lists the plan's
  `sources`; the register over every retrieval, grouped by source, is this
  slice's, and `constants.result.SECTIONS`' "one row per retrieval" is read against
  it then.
- **Closed:** G-3 (the plan's section written by hand), G-8 (worker sources
  for the register) and slice 9d #14 (below): in the two smoke runs since
  item 5 (0.34.0, 0.35.0) the report took 2 turns, one read and the edits,
  with no projection of the plan or the sources (D-16's Reason). *Why it is
  a slice* reads them as done.
- **Measured:** the report's cost before and after is D-16's Reason; the
  report's delegation to a cheaper model is future/v2.md § *Cheaper models and
  further delegation*.

## From slice 9c's closing run (2026-12-09)

Run review of `20261209T160114Z-single-day` (0.57.0, route 1), § 2 issues 5
and 6; moved here by the owner, 2026-12-09.

### A stop's name repeats the rider's line

- **What happens.** report-v3.md's table rows read «Meal in 40 min meal in
  Świdnica old town after the church» and «Time in 30 min walk around
  Świdnica old town after the meal».
- **Why.** A position stop's name is the request line verbatim
  (`propose-stages`' reading `stop`: «40 min meal in Świdnica old town after
  the church»), and the report puts its own prefix in front of it.
- **Fix, proposed.** A stop resolved to a position gets a short name: the
  planner's reading at §3.1, or the kind and the settlement. The line
  verbatim stays in the request. The report adds no prefix to a name that
  already says what the stop is. RP-6 (bare names) is the same question.

- **Seen again** (`20261214T082706Z-multi-day-alt`, 2026-12-14, § 2 issue 9):
  «Meal in Meal close to Ogrodzieniec Castle, 40 min», «Break in Short stop
  after the climb, km 102, 10 min».
- **Seen again** (`20261215T133834Z-multi-day`, slice 10's closing run,
  2026-12-15): «Time in Viewpoint at km 59.7, 5 min», «Time in Falsztyn»,
  «Meal in Szczawnica».

### The day line gives three end times

- **What happens.** «Arrival at the day's end: 14:45. With the 20-min
  buffer: riding done by 15:05, the day done by 16:35.» That is three
  times, with the buffer in two of them. The plan message, fixed in slice
  9c task 13, gave one: «The plan ends 16:35, its buffer included».
- **Fix, proposed.** The report's day line states the day's end once, at
  `day_end_time` with its buffer named, as §4.1 and step 10 do. Riding's end
  is a row of the timeline (RP-6's *Riding ends*), not a second end time.
- **Seen again** (slice 10's closing run, 2026-12-15): «riding done by
  16:22, the day done by 16:22» (day 2), «13:31, … 13:31» (day 3), two
  times that are one where the day has no evening. On day 1, «riding done
  by 16:48, the day done by 18:28»: the 45 min buffer sits between riding
  and the rider's evening meal and walk, which the chat put as «day 1 ends
  18:29 with the buffer» (the chat's half is slice-11a.md).

## From slice 10's second multi-day run (2026-12-14)

### The ride out to a night is counted and not said

Run review of `20261214T082706Z-multi-day-alt`, § 2 issue 10; moved here by
the owner, 2026-12-14.

- **What happens.** The outline gave days 1 and 2 as 72.9 and 55.1 km, the
  plan and report 71.0 and 53.0, with no line for the 1.9 km out to the night
  and back, though the times include it. The area's uncertainties in the
  judgement (that distance, «one place to stay») are not in the report.
- **Where it lands.** The overnight area's row (§ *To sync with slice 10*).

## From slice 10's closing run (2026-12-15)

Run review of `20261215T133834Z-multi-day` (0.63.5), its § 2 issues 6, 9
and 13 and one of its § 7; placed by the owner, 2026-12-15. Dialogue
numbers are rows of `runs/20261215T133834Z-multi-day-dialogue.jsonl`.

### A told floor shortfall is not in the report

- **What happens.** Owner: «no warnings about stops rest/meal below model
  floor, why?». Day 2's `food_time_below_model`, 30 min against 36 (v1) and
  42 (v3), is in `plans/plan-v3.json` day 2's `schedule.violations`; the
  planner told it in [22] and [33], as the skill says, but no line of
  report-v3 carries it, nor does the plan message [38].
- **What was silent by rule** (D-14a), for the record: no day's breaks were
  short, since the rider's visits count as rest (day 1 110 min, day 2 100,
  day 3 40); day 1's food, Margo's 30 min against about 34 owed, is inside
  the 5-min tolerance, and the evening meal (`after_ride`) is not counted.
- **With it, a tool:** the review worked out each day's break and food
  minutes by script over the plan's `stops` and `stop_additions`. Per day
  in `validate-plan`'s `days` (§7's figures, slice 10's 0.63.1): the break
  and food minutes held, the model's floors, and the stops each is counted
  from. The report's line reads the same figures.

### A day's stops in one form, in the chat as in the report

- **What happens.** Owner: «more consisten way to show stops and
  intermediate plans is required, it's very random right now». A day's
  stops took a different form in almost every message: [15] bullets, then
  a table of options; [19] a table (Arrive, Km, Stop, Minutes); [22] and
  [25] bullets with times inline; [28] nested bullets with no km or time;
  [36] bullets with times; [38], the message presenting the plan, bullets
  with neither times nor km.
- **The owner, on the review** (2026-12-15): a draft of the day should
  show «what proposition is», and the same «applies to listing day stops»
  (slice-11a.md, *A draft of every day before research*).
- **Where it lands.** The content core's day rows, rendered in the chat as
  in the report, so a draft and a plan read alike.

### The report names a column it lacks, and counts in code's terms

- «Your own stops are the ones with a `rider` origin in the tables» (*Why
  the plan is what it is*, report v1 and v3): the tables mark only
  *(estimated)*; no column says whose a stop is.
- The header's «Stops: 13 place(s), 0 area(s), 9 position(s)» counts in the
  code's terms, not the rider's.

## Not decided

Its order against slices 9b and 10, which the owner is still to think about
(2026-11-22). It comes after slice 9, whose single-day regression coverage it
builds against (owner, 2026-11-16).

Saved from the scope discussion (owner, 2026-11-22), each with its starting
point.

| Id | Question | Starting point |
|---|---|---|
| RP-1 | What is a register row? | One per distinct source, with its retrieval times, over discovery, prefetch and research; failed searches apart. The plan holds only cited sources, and the three runs' 42, 40 and 47 records are 28, 29 and 32 distinct ones, a re-rank fetching again (X-32). source-records.md says one record per retrieval, so the report groups and the records stay. |
| RP-2 | Where do checklist items come from that code does not have? | The plan's `verification_tasks` before saving, a late one through `add`. All three reports had items the plan lacked (food and water, route access). |
| RP-3 | Which sections can be omitted? | The catalogue and the backups only. |
| RP-4 | What gets a catalogue card? | A planned sight, by the place's category and not the stop's kind, "not researched" shown. By `identity` alone run 2 gave two supermarket cards, and by kind run 3's fort and palace, both `rest` stops, are missed. 6 of the 10 attraction stops had an `identity`. |
| RP-5 | Which food gap survives omitting the backups? | Each day's longest stretch with no shop and its longest with no food, read over the route and not between stops. A-20's rule (a stretch between stops with one option or none) fails on the three runs: it flags run 2's km 0–0.3 and 64.7–71.3, and misses km 22.3–48.0 without a shop there and km 0.5–22.8 in runs 1 and 3. |
| RP-6 | How are after-ride stops and bare names shown? | After *Riding ends*: run 3's walk arrives 14:56 and riding ends 15:02, its detour counted as riding (D-86). A bare name with its km and its catalogue line, never completed from the stop's settlement: run 2's "Pałac" carries Kopiec, and research places it in Rzędziszowice. The shared arrival is slice 8e's N-7. |

Its *Done when*, to be refined: a driven run closes with a report whose
figures, timeline, map, register and checklist are rendered from the run, no
figure in them retyped, nothing internal in it, and what the rider asked for
in it or named as not served.

Added 2026-12-18 (owner decided `PlaceRef` stays here): the place classes and
`PlannedStop`'s join fields carry one place reference (`PlaceRef`,
`PlaceOnRoute`), the content core reads places through it, and the replays
pass with the differences expected (`replay_versions.py --expect`), the
schema's minor version bumped.

## From slice 10 (closed 2026-12-15)

What slice 10 left for this slice's renderer, proposed, not decided:

- The overnight area's row in the timeline, with its name and source (R-04):
  slice 10's report states the area per day («Overnight area: Szczawnica»)
  and its reason, with no row of its own.
- The map over several days: each day told apart, its end marked.

Built by slice 10 (0.63.2, 0.63.3, 0.63.6): after a correction the report
names the days the revision changed, and per researched stop what its
research was done for (D-109); the content core takes them as they are.

## From slice 10b (closed 2026-12-18)

Moved from 10b's appendix and its *Dropped or moved* (owner, 2026-12-17):

- **One place reference** (`PlaceRef`, `PlaceOnRoute`, from slice 9c's list,
  the outlook's second piece: docs/plan/engineering.md § *Stop and place
  models — the outlook*) across the place classes and `PlannedStop`'s join
  fields. It renames fields on the wire, a schema change and a minor
  version, where slice 10b changed no response or document ("a wire change
  in a structure slice", 9c's note, asked which gives way); moved here
  because the report core reads places across documents. The rename of a
  stop's minutes (`duration_min` against `minutes`) that used to join it
  went to slice 9c's task 12. Slice 12a's design reads whether this slice
  made it.
  **Decided 2026-12-18 (owner): it stays in this slice.** Built with the
  core, as a schema change and a minor version; slice 12a's stop-lifecycle
  change reads it as done.
- **A plan's days and stops printed for a run review** (seen in the review of
  `20261214T082706Z-multi-day-alt` § 7: ad-hoc Python twice): the report's
  timeline is that view, and a review reads it there rather than from a
  printer of its own.

## Stale, to review

Notes from the 2026-12-18 read against the code (0.69.3). The sections below
and these points in the main body above are unedited; each note says what is
true now.

Points left in the main body:

- **The head's status line** ("not started; design open") is stale. Slice 9e
  item 5 (0.34.0) built part of the core in `report.py`: `day_contents`,
  `StopRow` with `minutes_class`, `legend_lines`, `source_lines`,
  `checklist_lines`, and `report_trip.py`. § *What slice 11 takes from it*
  says so.
- **§ Not decided, first paragraph** (order against slices 9b and 10): both
  are closed. PLAN.md § Slice order fixes 11, 11a, 12, 12a, 13. The file
  also has no *To pick up* head, which AGENTS.md reads.
- **§ From slice 10's second multi-day run** cites "§ *To sync with slice
  10*", which no longer exists; the section is *From slice 10 (closed
  2026-12-15)*.
- **§ What it would hold** says the day's rows start from
  `variants._day_row` and that `backup_lines` and `claim_lines` return
  Markdown. `_day_row` exists, but § *What slice 11 takes from it* starts
  the core from `report.py`'s `DayContent` and `StopRow`. The two
  contradict each other; `backup_lines` and `claim_lines` are still
  Markdown.
- **§ From slice 9c's closing run, "The day line gives three end times"**:
  `DayContent` holds `finish_time`, `day_end_time` and `buffer_min`, so it
  may be built already. Recheck against a report before building.
- **§ From slice 10b, `PlaceRef` / `PlaceOnRoute`**: neither name appears in
  `src`, so the rename is unbuilt. `duration_min` still has 44 uses in `src`,
  so slice 9c's task 12 rename (a stop's minutes) needs checking too.
- **Ids with no definition left in the repository**: X-12, X-32, G-3, G-8
  and N-7 appear only in slice-11.md and slice-11a.md (X-12). Their
  registers were triaged away in slices 8e and 9c and are in git history.
  Each needs a short description beside it (design.md rule 8) or a
  replacement by what it named. RP-1 to RP-6 are defined in this file.

Sections moved here:

- **Why it is a slice**: its first paragraph says the register, the
  checklist and the day table are `TO WRITE` markers retyped by the agent.
  Code writes all three since 0.34.0; the three markers left are the plan's
  why, the trip's judgement and what was left out (SKILL.md § report,
  `WRITTEN_MARKERS`, `TRIP_MARKER`). The 8c measurements in its list are
  dated evidence and stay true as such.
- **From the Overpass review**: the stdin draft (`-`) is a CLI change, not a
  report one, and `cli/` has no stdin handling yet. Candidate home: slice
  11a.
- **From slice 9d**: #14 is marked closed in its own text (slice 9e item 5,
  0.34.0), and its fix is the report's, so the section is history.

### Why it is a slice

§9 says code emits the source register and the verification checklist "so none
of them can be omitted or paraphrased away". `save-report` writes the notice,
the section skeleton (`constants.result.SECTIONS`), the backups and the verified-or-lead
lines, and warns on an unvalidated plan (D-66). The register, the checklist and
the day table are `TO WRITE` markers the agent fills by retyping figures from
the plan. Retyping is where run 2 of slice 7e's arrival defect surfaced, and
where slice 7f's run carried facts from model knowledge into prose that no
check reads. Both runs on slice 8's route retyped the stop table and converted
hours by hand.

Read on slice 8c's three closing runs (2026-11-22):

- 52–57% of a final report's words are in sections code can write whole.
- Every report opens with the run id and run paths, and the lines code writes
  carry D-11, D-84 and D-86, all of which §9 forbids.
- The same figure gets a different class from one run to the next: riding time
  is *estimated* in run 1 and *calculated* in run 3.
- The day reads as dense text. A timeline and a map of the same data read at a
  glance.

### From the Overpass review (2026-11-26)

- **A draft on stdin** (owner, 2026-11-26). `save-plan`, `select-variant`,
  `adjust-variant` and the other commands that take a draft read it from a
  path, so the coordinator writes a file first. A stray `cat >` in that step
  hung route 1's save for 120 s (slice 9d's § 29, docs/plan/history.md; its fix is the skill's:
  the Write tool). Accepting `-` for stdin removes the file for the
  coordinator. Open: whether the run should still keep the draft as a
  document, since today the file is what a reader of the run sees.

### From slice 9d (2026-11-27)

#### The report's inputs have no query command (slice 9d #14)

- **What happens.** The report's prose needs the plan's stop rows, the
  source register and the workers' `failed_research`; no command returns
  them, so the coordinator reads `plans/plan-v1.json`,
  `places/sources-001.json` and the worker results by script, against D-94.
- **Case.** Four such reads in this run, about 17 KB.
- **Cost.** The rule the skill states is broken by the step that needs it,
  and the figures the report quotes pass through the agent's script.
- **Fix.** Local: `query-plan` (day rows, stops, sources), or `save-report`
  writing the register rows itself.
- **Proposed home.** This slice (owner, 2026-11-27, from slice 9d): the report is rebuilt here, with the register and day tables `save-report` could write (slice 9e's G-3 and G-8).
- **Closed** by slice 9e's item 5 (0.34.0): `save-report` writes the day
  tables and the register, and the report window reads neither by script.
