# Slice 11 — the report: a content core, the MD report and its map

**Status: designed (2026-12-19); not built.** What is left to design is
settled at each task's build by the recommendations recorded
(§ *Left to design*). Part of the content core was built early by slice
9e's item 5 (0.34.0): `report.py`'s `day_contents`, `DayContent`, `StopRow`
with its `minutes_class`, the legend, the register's cited sources, the
checklist (§ *What slice 11 takes from it*). PLAN.md § V1 scope is the scope
and § Slice order its place: first, before 11a, 12, 12a and 13.

**To pick up:** tasks 1 to 6, 8 to 11 and 9a are built (0.70.0 to 0.77.0,
2026-12-20 and 21, § *Task 1 as built* to § *Task 11 as built*; 7 moved to
V2), and 9a; the three fixes of § *To fix before the slice closes* are
built (0.78.0, 2026-12-21, as built there), and the owner has read the
regenerated reports. Task 12's trial cases and judges are built and
their trials closed by the owner (§ *Task 12's trial cases as built*);
the closing run (`20261221T143734Z-multi-day-alt`, 0.78.0, plan v3
accepted) is reviewed: Done when item 4 partial, its findings for this
slice in § *From slice 11's closing run*, designed as tasks 13 to 18
(§ *The closing run's findings*, 2026-12-21), its three decisions taken as
recommended (owner, 2026-12-21), and built (0.79.0, § *Tasks 13 to 18 as
built*); item 4 checked offline on a scratch copy of the closing run, and
item 4 accepted on it, the single-day church moved to slice 11a (owner,
2026-12-21): every *Done when* item met; next the owner's commit of
0.79.0, then the slice's close (docs/documentation.md § *A slice closes by
emptying its file*). The
scenarios' baselines were rewritten at 0.77.0 (2026-12-21): each
`baseline.json` gains the maps and profiles and `save-report`'s
`report_prose_absent`, nothing else; route-1's and route-2's
`benchmark.json` replay sections (their session and recorded run kept). Read § *Tasks*, § *Left to design* and the task's own design under
§ *Decisions and what is left*; § *The design*, § *What it would hold* and
the findings sections (§ *From …*) when a task names them.

## The design

As set on 2026-11-22 and revised at the scoping review of 2026-12-19
(§ *Decided at the scoping review*).

```
plan + evidence -> content core -> + the agent's sections -> MD + map SVGs
                                                           -> HTML (slice 12)
```

- **The content core says what the report holds, with no markup.** A renderer
  lays it out and words nothing. The day's rows start from `report.py`'s
  `DayContent` and `StopRow` (slice 9e item 5), which carry sunrise and dusk
  and the verified-or-lead text; the overnight area is a bare name there
  (§ *From slice 10*). `backup_lines`, `claim_lines`, `source_lines`,
  `assumption_lines` and `checklist_lines` return Markdown (checked
  2026-12-19) and are split into data and layout.
- **The agent's content is an input, written before the report and applied
  before any rendering** (owner, 2026-11-22: matching edited text back to
  blocks "will generate a lot of issues", marking it is "another can of
  worms"). A file names the plan version and holds the agent's sections,
  each scoped to what code cannot deliver and capped (§ *Decided at the
  scoping review*). Another plan version or an unknown section is refused.
  The 2026-11-22 design's edits file (`omit` a section, `add` reasoning to
  one) is replaced by it; `omit` is dropped (owner, 2026-12-19).
- **Without the agent's content the report is complete**: no `TO WRITE`
  marker, the agent's sections absent.
- **The output is never edited or parsed.** Text from the agent and from
  sources is escaped by each renderer.
- **The maps are offline SVGs** beside the MD, drawn from the GPX on a blank
  ground: one of the whole trip, and one per day beside its day plan on a
  multi-day plan; the track, stops numbered as in the timeline, markers
  that would overlap merged, each day's end, town names, the attribution.
  Every stop is put on the track at its `at_km`.

A scratch prototype (2026-11-22, not kept) ran this over the three runs: eight
of their touch-ups, picked and condensed, reached both formats, and all 21
stops reached the map. It had no register, assumptions, failed research,
not-searched rows, provenance classes, sun times or attribution, so it shows
the mechanism and the layout, not that the content is covered.

## What it would hold

- **The report's content, from code:**
  - the notice and a header without run id or paths, which go to a
    metadata section at the end;
  - the map, and a timeline per day: each arrival from the plan and
    buffer-free, the end of riding, the day's end with the buffer stated once,
    the sun's times from `schedule.daylight` (D-75), never recomputed;
  - ~~a short catalogue of planned places~~: V2 (owner, 2026-12-19;
    future/v2.md § *The report's wording*);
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
  | model recommendation | the planner's pick, the agent's sections | the stop's origin, the agent's input file |
  | unverified | a lead, an unknown | D-29's verdict |

      Times are estimated from your 15 km/h. Distance, climbing: calculated.
      10:36  Twierdza Srebrna Góra   10 min (yours)      not verified
      11:45  Ostroszowice palace     18 min (estimated)  planner's pick

- **What a correction changed is not a report section** (owner, 2026-12-19,
  amending D-95 of 2026-11-22, which put the agent's statement in the
  report): it serves a comparison of plan versions, not a plan read on its
  own. The conflict that remains goes into *Decisions and trade-offs*; the
  header names the days a revision changed (D-109). No list of changes comes
  from code in V1.
- **No internal path, run id, requirement or decision id, or check code** in
  the report (§9).
- **Backups a rider can choose between** (X-12: every backup in *Backups
  between stops* reads "0 min out and back", which does not help a rider
  choose; slice 8c's run register, which slice 9c's reads as this slice's). On
  the three runs 41 of the 49 listed backups have a detour under half a
  minute, so print "0 min out and back", and 18 have no name. They are the
  nearest by A-20's order, so the detour is the wrong figure to show. Still
  so in `20261215T133834Z-multi-day`'s report-v3 (raw tags such as
  `shop=convenience` for names). G-3 (the plan's section written by hand) and
  G-8 (worker sources for the register), slice 9e's register, are the
  timeline and the register above.
- **A multi-day plan loops over its days.** What slice 10 adds is § *From
  slice 10 (closed 2026-12-15)*.
- **The decisions and documents that follow when it is built:** D-16 (the
  agent's input file replaces editing in place, the classes' form, the audit
  is V2), D-95 (amended above), procedure §9 (*code owns*, the agent's
  sections, the planner not reviewing the rendered report), the skill,
  run-layout.md, tools.md, architecture.md, A-20 (its flag struck, task 8),
  D-38 (task 1), the register's instruction text
  (`constants.result.SECTIONS`' "one row per retrieval"). What slice 9e's
  item 5 left of the register, the checklist and the day table is this
  slice's, as the register's decision and the classes above settle it: a
  failed search is no register row (source-records.md), and the pacing's
  `sources` give no §9 class.
- **Tests:** properties on the core (every stop once, figures equal to the
  plan's, no internal content), completeness and escaping per renderer. A
  difference from a baseline report is shown and fails nothing
  (docs/development/testing/index.md § 4).

## Tasks

Scoped 2026-12-19 against 0.69.3 and report-v3 of
`20261215T133834Z-multi-day`; in the order that makes each next one safe.
Each is designed before it is built; its *Done when* is written then.
Sizes are rough: S a day's work or less, M a few, L more.

1. **One place reference and one stop shape** (L; schema change, minor
   version). `PlaceRef` and `PlaceOnRoute` across `Candidate`,
   `ResearchCandidate`, `MergedCandidate`, `StopCandidate`'s place outcome
   and `PlannedStop`'s join fields (§ *From slice 10b*); with it, slice
   12a's stop lifecycle in one shape: `StopPosition`, `StopMatch`,
   `DecidedStop`, `StopAddition` and `StopPlan` (`types/stops.py`, 438
   lines) and a day's stored working keys, `stop_additions`' `minutes`
   against `PlannedStop`'s `duration_min` (owner, 2026-12-19: both in one
   go). Size at 0.69.3: `StopAddition` 20 uses in 7 modules,
   `stop_additions` 18, `duration_min` 44 in 17. Today a planned stop holds
   no place: «Zamek Dunajec» reaches its research through `candidate_id` →
   `stops/stop-candidates-v11.json`'s outcome → `osm_type`/`osm_id` →
   `workers/merged-candidates-v3.json` (`20261215T133834Z-multi-day`). The replays pass with only the renames
   differing (`replay_versions.py --expect`). First, because the core reads
   places through it.
2. **The content core as data** (M). Backups, claims, register rows,
   assumptions and checklist become typed data beside `DayContent`; no
   function of the core returns Markdown. Every value carries one of §9's
   six classes, derived from where it sits (§ *What it would hold*). The
   header's data holds no run id and no path, and counts stops in the
   rider's terms (§ *The report names a column it lacks*). Property tests:
   every stop once, figures equal to the plan's, nothing internal (a path,
   a `D-`, `R-` or `A-` id, a check code, a tier code such as
   `crowd_sourced`, "research plan 3").
3. **What the runs found, fixed in the core** (M):
   - a stop resolved to a position gets a short name and no prefix
     (§ *A stop's name repeats the rider's line*; RP-6);
   - the day's end once, at `day_end_time` with its buffer named; *Riding
     ends* a row of the timeline, after-ride stops after it (§ *The day line
     gives three end times*; RP-6);
   - whose stop each is, the rider's or the planner's (§ *The report names
     a column it lacks*);
   - a stop's facts from the merged research's claims (§ *From slice 9e's
     intermediate report*, *Facts in the stop table*);
   - the overnight area's row: its name, source, the distance out to it and
     back, and the area's uncertainties (§ *The ride out to a night*, § *From
     slice 10*);
   - a told floor shortfall per day, from break and food minutes `validate-plan`
     adds to its `days` figures (§ *A told floor shortfall is not in the
     report*).
4. **The agent's content as an input document** (M; Q-1, the owner's
   direction). Written by the agent before `save-report`, naming the plan
   version, keyed by section: the prose passages with their requirements
   and caps. No `omit` (owner, 2026-12-19). Another plan version or an
   unknown section is refused; a missing section is no error. Applied before rendering; `save-report`
   reads it and writes the next report version. The `TO WRITE` markers and
   editing the report in place go. The sections are Q-1's candidate set; a
   conflict a correction leaves goes into *Decisions and trade-offs*, and
   what it changed is no section (owner, 2026-12-19).
5. **The MD renderer** (M). Lays out the core: a timeline per day, the
   legend with exceptions marked, every section rendered or named as
   omitted, text from the agent and from sources escaped. Completeness and
   escaping tests; a difference from a baseline report shown, failing
   nothing.
6. **The register over every retrieval** (M; RP-1). One row per distinct
   source with its retrieval times, over discovery, prefetch and research;
   failed searches and what was not searched apart. (`SECTIONS`' "one row
   per retrieval", the register's marker text, went with task 4's markers.)
7. **The catalogue: moved to V2** (owner, 2026-12-19; future/v2.md § *The
   report's wording*). The number is kept so the tasks' references hold.
8. **Food gaps, and the backups reworked** (M; X-12, RP-5). Each day's
   longest stretch with no shop and with no food, over the route; it
   stands on its own. The backups stay, further down the report (owner,
   2026-12-19), and lose the detour figure and
   raw tags as names. A rule with interacting inputs: swept over the six
   recorded runs before it is built.
9. **The map SVG** (M–L). Offline, beside the MD: the track from the
   input GPX, a map per day beside its day plan and one of the whole trip
   (a single-day plan: the whole map only), each day's end marked, stops numbered as in
   the timeline with overlapping markers merged, a stop with no place on the
   track at its `at_km`, OpenStreetMap attribution. Tests: every stop drawn,
   the SVG well-formed.
9a. **`scripts/testing/render_svgs.py`** (S). A run's maps and height
    profiles, every version or the newest, rendered to PNG in a folder
    given (cairosvg through `uv run --with`, no new dependency), so they
    are checked by eye in one command: done by hand six times at task 9's
    build, and needed again when the owner reads a run's maps (§ *What the
    tests are for*) and at task 12. Listed in the dev skill's commands.
10. **The day view in the chat** (S; Q-2, if this slice takes it). The core's
    day rows printed by a command the skill quotes in the plan message; a run
    review reads the same view (§ *From slice 10b*).
11. **The documents** (M). D-16, procedure §9 (*code owns*, *Done when*
    with a section omitted), SKILL.md step 9, run-layout.md (the edits file,
    the map), tools.md, architecture.md (§ *What it would hold*, *The
    decisions and documents that follow*).
12. **The closing run** (needs the owner's go: live calls). Planner trials
    generating a single-day and a multi-day report, then a multi-day run
    with one correction, reviewed with `review-run`, against § *Done
    when*.

From the closing run (§ *From slice 11's closing run*), designed
2026-12-21 under § *The closing run's findings: tasks 13 to 18*:

13. **The report's small wording** (S): the research column's undated
    official source and tier words, plurals, a zero-length backup
    stretch, a Wikipedia title's disambiguation, the day's distance with
    its ride out to the night.
14. **A planner's stop says what it is for** (S): its *Whose* cell names
    the purpose, in the chat and the report.
15. **A position stop's name** (S): the reading's name where it has one,
    purpose and settlement only for a settlement.
16. **The trip table's rider lines** (S): a count in the cell, the lines
    not kept under the table.
17. **A place researched with nothing found** (S): `DoneFor` counts the
    worker's unsuccessful searches that name the place.
18. **The agent's lists by day, and no time retyped** (M; a stored shape):
    a checklist entry names its day and stop, the core orders the
    entries and writes the stop's arrival; a dated local fact cited on its
    date only; the skill's lines for the agent's text.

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
  for the register) and slice 9d #14 (the report's inputs had no query
  command, so the coordinator read the plan, the sources and the worker
  results by script; its text is at 8c0a966, § *From slice 9d*): in the two
  smoke runs since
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
- **Still so at 0.69.3** (checked 2026-12-19): `DayContent` holds
  `finish_time`, `day_end_time` and `buffer_min`, and `day_lines` writes all
  three on one line (`report.py`, the *Arrival at the day's end* line).

## From slice 10's second multi-day run (2026-12-14)

### The ride out to a night is counted and not said

Run review of `20261214T082706Z-multi-day-alt`, § 2 issue 10; moved here by
the owner, 2026-12-14.

- **What happens.** The outline gave days 1 and 2 as 72.9 and 55.1 km, the
  plan and report 71.0 and 53.0, with no line for the 1.9 km out to the night
  and back, though the times include it. The area's uncertainties in the
  judgement (that distance, «one place to stay») are not in the report.
- **Where it lands.** The overnight area's row (§ *From slice 10 (closed
  2026-12-15)*).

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

## From slice 11's closing run (2026-12-21)

Run review of `20261221T143734Z-multi-day-alt` (0.78.0, Sonnet 5.5 high,
workers Haiku 5.5 medium; plan v3 accepted, report v2), its § 2 issues 6
and 12 to 19; placed by the owner, 2026-12-21. Report lines are
`report/report-v2.md`'s; chat times are rows of the run's `dialogue.jsonl`
(UTC). The owner on the report: «report is nice»; on the chat: «days and
research formatting in chat was nice and consistent» (task 10).

### A planner's stop does not say what it is for

- **What happens.** The first draft of each day (task 10's `day_view`)
  held the rule's meal as a bare place: «Złota Perła | planner's | 36
  *(estimated)*» (day 1, 14:46:24), «Odido | planner's | 30
  *(estimated)*» (day 2, 14:52:21), «TEXAS GRILL & BBQ | planner's | 31
  *(estimated)*» (day 3, 15:02:59). Nothing in the row says it is the
  day's meal; the rider then asked for every meal on their own. Owner:
  «I didn't notice meal suggestions, both day start and end was defined».
  The report: day 3's «Kościół pw. Nawiedzenia Maryi Panny w
  Paczółtowicach | planner's | 31 *(estimated)*» is the rule's rest; only
  the trip table's «1 rest (31 min)» and the checklist's «a planner's stop
  with no access or hours researched» say so.
- **Why.** The row carries the stop's origin (*Whose*, task 3) and its
  minutes' class, not its purpose (meal, rest, resupply), which the
  schedule holds per stop.
- **Where it lands.** The content core's stop row, so the chat and the
  report show it alike (§ *A day's stops in one form*).

### A researched place reads «No research was done for it»

- Left for the owner's reading at § *Done when* item 2 (the regenerated
  multi-day report). Seen in this run: «Restauracja Zamkowa (km 156.8): a
  lead, not verified for the day; cites crowd-sourced. No hours or access
  found on Wednesday 7 July 2027. No research was done for it.» Services
  plan 7 researched it and found nothing (15:11:38: «The worker found no
  page matching the name, address or phone»). The same run's Góra Zborów,
  researched by sights plan 11, shows research «—» in its row
  (slice-11a.md § *From slice 11's closing run*, the after-ride place).

### The checklist and the assumptions in the order they were appended

- **What happens.** *Preparation and verification* runs: weather; day 1
  ×4; day 2 ×4; day 3 ×4; the stays; then day 1 (Żarki), day 2
  (Okiennik), day 2 (Dino), day 1 (Góra Zborów), day 2 (Okiennik Wielki),
  the items of the corrections after plan v1 at the end. Owner:
  «"Preparation and verification" could be better organized, now it's
  mixed imho». *Assumptions* say «Day 3 starts at 09:30» twice (once
  trip-level, once «Day 3:»), Góra Zborów's placing twice, Okiennik twice,
  with trip-level and «Day N:» lines interleaved, and carry «Dino: its
  markets open 08:30-20:30 on Sunday 6 December (2026's trading Sunday)»
  into a July trip.
- **Why.** Both are the agent's lists in the plan (`verification_tasks`,
  `assumptions`) and the day judgements', rendered in the order written;
  each correction appends. The Dino lines are local facts copied whole.
- **Where it lands.** Task 2's checklist and assumptions as data: ordered
  by day and kind, the plan's and the judgements' lines once each; local
  facts kept to the trip's dates.

### A stale figure in the open question

- **What happens.** *Open questions*: «Is the 17:00 finish firm? All three
  days end well before it (the latest at 16:27, buffer included)». Day 1
  ends 16:47 in plan v3. The text is the agent's `open_questions` in the
  plan draft, written at v2 (day 1 then ended 16:27) and carried to v3.
  A retyped figure, *Done when* item 4's «no figure retyped».
- **Where it lands.** The skill's step 7 (the plan's open questions name
  no figure code holds) or the core rendering the figure; to be decided at
  the fix.

### Two distances for one day

- **What happens.** The trip table: day 1 «69.1 km, 1.1 of it to or from a
  night», day 2 «61.3 km, 1.3 of it …», day 3 «61.7 km, 0.2 of it …»; the
  day sections: «Distance: 68.0 km», 60.0, 61.5. The ride out to a night
  is said in one place (task 3, § *The ride out to a night is counted and
  not said*) and not the other, so a rider reads two distances. *Done
  when* item 2 left «0.0 of it to or from a night» for the owner's
  reading; this is its other half.

### The trip table's *Your stops* cell cannot be split

- **What happens.** Day 1: «Zamek w Olsztynie, 15 min look from outside,
  40 min meal in Złoty Potok, Zabytkowe Kamienne Stodoły w Żarkach, 10 min
  look, Zamek w Mirowie, 15 min look from outside, Zamek Bobolice, 15 min
  look from outside, Góra Zborów after the ride, 20 min». The rider's lines
  joined by commas the lines contain; day 2's cell holds ten lines.

### Names a rider cannot match

- «Sightseeing in Piaseczno» for the line «Okiennik Wielki at Piaseczno»:
  the short name (task 3, § *A stop's name repeats the rider's line*)
  keeps the settlement and loses the subject. The chat draft at 15:25:13
  still read «Sightseeing in Piaseczno (Okiennik Wielki)».
- «Sightseeing in Góra Zborów»: a hill named as a settlement.
- «Zamek w Olsztynie (województwo śląskie)»: the Wikipedia title's
  disambiguation kept in the name (`name_from`, § *Decided at
  the scoping review*, *Names*).
- *Your stops* «Zamek Bobolice» against the timeline's «Zamek w
  Bobolicach»: the rider's line beside the research name, for one stop.

### The research column's wording

- «period not stated (crowd-sourced, official, unknown tier)» for Zamek w
  Olsztynie, whose operator page gave «Daily 09:00-20:00 (grounds)»: the
  day's best-sourced stop reads weaker than «lead, not verified». «unknown
  tier» is the code's tier term (task 2: nothing internal). Rabsztyn, on
  the same evidence with a period, reads «verified (crowd-sourced,
  official)».

### Small wording

- «5 attraction (75 min), 1 meal (40 min)», «2 meal (70 min)»: no plural.
- *Backups between stops*: «Day 1, km 68.0–68.0: no food or supplies
  discovered», a zero-length segment between the day's end and an
  after-ride stop placed at it.

## Decisions and what is left

Its place is settled: PLAN.md § Slice order puts it first, before 11a, 12,
12a and 13 (slices 9b and 10 are closed). It builds against slice 9's
single-day regression coverage (owner, 2026-11-16).

### Left to design

Nothing, as of 2026-12-19: every task is designed, each under its heading
below. What a build still settles, by the recommendations recorded:

| Task | Its design | Settled at build |
|---|---|---|
| 1. `PlaceRef` and one stop shape (built, 0.70.0) | § *Task 1's design*; § *The last design questions* (the sweep, the working keys, the overnight count) | the pass-internal classes: moved to slice 12a |
| 2. The core as data (`ReportContent`) (built, 2026-12-20) | § *The last design questions* (task 2's types) | the types' fields |
| 3. The content fixes (built, 0.71.0) | § *Decided at the scoping review*; § *Task 8's food gaps and task 3's floors*; § *The last design questions* (overnight row, facts) | the wording of each line |
| 4. The agent's prose (`ReportProse`) (built, 0.72.0) | § *Task 4's and task 12's design* | the skill step's wording |
| 5. The MD renderer (built, 0.73.0) | § *The metadata, the map's labels, the day view*; § *The last design questions* (an absent section) | — |
| 6. The register (built, 0.74.0) | § *Decided at the scoping review*; § *The last design questions* (the summary) | — |
| 8. Food gaps (built, 0.75.0) | § *Task 8's food gaps and task 3's floors* | — |
| 9. The maps (built, 0.76.0) | § *The metadata, the map's labels, the day view*; § *The last design questions* (build details) | adjusted after the first tests |
| 9a. `render_svgs.py` (built, 0.76.1) | § *Task 9 as built* | — |
| 10. The chat's day view (built, 0.77.0) | § *The scoping discussion*, Q-2 | — |
| 11. The documents (built, 2026-12-21) | § *What it would hold*, *The decisions and documents that follow* | the wording |
| 12. *Done when* | § *Done when*; § *The last design questions* (what the tests are for) | — |
| 13 to 18. The closing run's findings (built, 0.79.0) | § *The closing run's findings: tasks 13 to 18* | 18's stop reference: the stop's name in the day's plan |

### The closing run's findings: tasks 13 to 18 (designed 2026-12-21)

Designed from § *From slice 11's closing run*, against 0.78.0 and
`20261221T143734Z-multi-day-alt` (plan v3, report v2), read-only. Tasks 13
to 17 are wording or a local fix (AGENTS.md § Working approach: a test, a
replay); task 18 changes a stored shape and is put to the owner below
(§ *Decisions put*). Each changes the reports, so the scenarios' baselines
are rewritten once after all of them, as for the three fixes before the
closing run.

**13. The report's small wording** (S). Each is a line the core or the
renderer writes:

- *The research column.* `untestable` (D-29: an official source with no
  period stated) reads «period not stated» in the timeline
  (`report/day_view.py`, `_RESEARCH_TEXT`), weaker than «lead, not
  verified» though it is the stronger evidence: Zamek w Olsztynie's
  operator page gave «Daily 09:00-20:00 (grounds)». It becomes «official,
  undated». `SOURCE_TIER_TEXT["unknown"]` (`constants/result.py`) reads
  «unknown tier», a code term; it becomes «unknown standing», the words the
  register's counts already use (`_TIER_COUNTED`, «of unknown standing»).
- *Plurals.* The trip table's *Stops* cell (`report/trip.py`, `_stops`)
  joins the count to the kind: «5 attraction (75 min)», «2 meal (70
  min)». A word per kind, singular and plural: attraction(s), meal(s),
  rest(s), resupply stop(s), water stop(s), food stop(s), other stop(s).
- *A zero-length stretch.* `backup_lines` writes «Day 1, km 68.0–68.0: no
  food or supplies discovered», the stretch between the day's end and an
  after-ride stop placed at it. A stretch whose ends round to the same
  tenth of a km is left out.
- *A Wikipedia title's disambiguation.* «Zamek w Olsztynie (województwo
  śląskie)»: the name is the Wikipedia title (`name_from`, § *Decided at
  the scoping review*, *Names*). A name taken from a Wikipedia title drops
  a trailing parenthesis; the title stays in the register's row. Where the
  name is chosen (the merge or the prefetch's `name_from`) is found at
  build; the stored name changes from the next merge on, not in old runs.
- *The day's distance.* The trip table states «69.1 km, 1.1 of it to or
  from a night» (the validation's `overnight_legs_km`), the day section
  «Distance: 68.0 km» (`DayPlan.distance_km`, the track). The day line
  gains the ride out: «68.0 km on the route and 1.1 km to and from the
  night, 69.1 km in all», read from the same validation figures through
  `DayContent` (a field beside `effort_model_minutes`, read the same way).
  Both say the legs only where they round to 0.1 km or more, which also
  settles *Done when* item 2's «0.0 of it to or from a night».

*Done when:* the multi-day scenario's report holds none of the five
(a test per line on the content core's fixtures); the replays differ only
in the reports.

**14. A planner's stop says what it is for** (S). In each first day
draft the rule's meal was a bare place, «Złota Perła | planner's | 36
*(estimated)*», and the rider asked for every meal on their own (owner:
«I didn't notice meal suggestions»). `StopRow` already holds the stop's
`kind` (`report/content.py`), used today only to name a position stop. The
*Whose* cell of a planner's stop names its purpose: «planner's meal»,
«planner's rest», «planner's resupply stop»; a rider's stop stays
«yours», since the rider knows what they asked for. The same row in the
variant view (`adjust-variant`, `save-plan`) and the report, so the chat
and the report say it alike. Rejected: a *For* column on every row, a
column that says nothing new on the rider's own stops, which are most of
them.

*Done when:* a planner's rule break reads its kind in *Whose* in the
`day_view` of a variant and in the report (a test); the multi-day
scenario's first variant view shows it.

**15. A position stop's name** (S). Two names lost their subject:

- «Sightseeing in Piaseczno» for the line «Okiennik Wielki at Piaseczno,
  10 min»: the reading held `settlement: Piaseczno` and `name: null`
  (`stops/stop-candidates-v21.json`), so the stop was named by its town
  (D-83) and the renderer put the purpose before it. The chat draft's
  «Sightseeing in Piaseczno (Okiennik Wielki)» (15:25:13) was the
  planner's own edit of the tool's view.
- «Sightseeing in Góra Zborów»: the reading held `name: Góra Zborów` and
  no settlement; `_settlement` (`report/content.py`) returns the stop's
  name for any position stop whose name is not the line, so a hill reads
  as a town.

**The rule:** a position stop is called by the reading's name where it
has one, with its settlement after it where it has one too («Okiennik
Wielki, Piaseczno»); by purpose and settlement only where the reading
names a settlement and nothing else («Meal in Szczawnica»); by purpose and
km where it names neither. The reading's name reaches the stop: where
`resolve-stops` gives a position stop its name is found at build. One
rule in place of `_settlement`'s two cases (a name, or a settlement found
in the line for plans saved before D-83); the old case stays only if an
old plan the replays read needs it.

*Done when:* the three forms on the content core's fixtures (a test);
the multi-day replays differ only in the reports.

**16. The trip table's rider lines** (S). The *Your stops* cell joins the
rider's lines with commas the lines themselves contain: «Zamek w
Olsztynie, 15 min look from outside, 40 min meal in Złoty Potok, …»; day
2's cell holds ten. It also puts the rider's words beside the timeline's
research names, «Zamek Bobolice» against «Zamek w Bobolicach». The cell
becomes a count, «5 kept», or «9 kept, 1 not kept»; each line not kept is
listed under the table with its reason, as *Your stops on no day* already
is. The lines kept are in each day's timeline, marked «yours». Rejected:
the lines in quotes, each one delimited («Zamek w Olsztynie, 15 min look
from outside»), which reads and still repeats the timeline in other
words.

*Done when:* the cell holds counts and the lines not kept are listed (a
test on a plan with a line not kept).

**17. A place researched with nothing found** (S). «Restauracja Zamkowa
(km 156.8): … No research was done for it.» Services plan 7 researched
it and found nothing: `worker-result-research-services-004.json` returns
no candidate, five `failed_research` entries each naming
`candidate_refs: ["node/8354211352"]`, and its budget note says the
candidate was «left out rather than returned as not_found». The merge
keeps findings only, so `research_done_for` (`research/done_for.py`) sees
none and `DoneFor.researched` is false. `research/query.py` already reads
`failed_research` per reference from the workers' results. `DoneFor`
counts a research plan whose worker's unsuccessful searches name the
place: it is researched, for the plan's dates, with nothing found; the
claim line reads «Researched for this date: nothing found.» The research
plan's dates are its brief's, as for a finding. Góra Zborów, researched by
sights plan 11 and shown with research «—», is not this case: its stop
was settled to a position with no place (slice-11a.md § *From slice 11's
closing run*), so it is in no researched stop.

*Done when:* a stop whose place only a worker's unsuccessful searches name
reads researched with nothing found (a test from that worker result); the
multi-day replays differ only where a scenario holds such a stop.

**18. The agent's lists by day, and no time retyped** (M; a stored
shape). Three findings with one cause: the agent's lists in the plan are
free text, written as each version is saved and carried to the next.

- *Order.* `Plan.verification_tasks` is `list[str]`; the checklist is
  rendered in the order written, so each correction's items come at the
  end: day 1 ×4, day 2 ×4, day 3 ×4, the stays, then day 1, 2, 2, 1, 2.
  The plan's `assumptions` held day-level lines («Day 3 starts at 09:30»
  as well as the day's own «Day 3: Day 3 starts at 09:30 …»).
- *Stale times.* The open question's «the latest at 16:27» was written at
  plan v2 (day 1 then ended 16:27; v3 16:47), and three checklist items
  carry arrivals of an earlier version: Stodoła «the plan arrives at
  10:41» (timeline 10:51, the day's uncertainty the same), Rabsztyn «the
  plan arrives 14:01» (14:33), Restauracja Zamkowa «open at 10:59»
  (11:29). Found while designing; not in the review.
- *A local fact out of its dates.* «Dino: its markets open 08:30-20:30 on
  Sunday 6 December (2026's trading Sunday)» in a July 2027 trip's
  assumptions. The store's chain facts (`data/local-facts/PL.json`,
  `chains.Dino.facts`) are statements with no date, and a reading cites
  every fact of its chain.

**A check was tried and rejected.** A sweep (2026-12-21) over the newest
plan of each of the 36 recorded runs for clock times in the agent's text
(`verification_tasks`, `open_questions`, `assumptions`, the days'
`assumptions` and `uncertainties`) that stand alone, not in a range, and
match no time in the plan's schedules, stops or request: 103 in 21 runs,
nearly all opening hours and entry slots quoted from sources («closes at
15:00», «10:00, 11:30, 13:00»). This run's three stale arrivals are found;
its open question's 16:27 is not, because day 3 holds a 16:27 too. A check
on the text misses in both directions.

**The design.** The figure is written by code beside the agent's words, so
the agent has none to retype:

- A checklist entry is `{day, stop, text}`: `day` a day number or none
  for the trip, `stop` the stop it is about or none. `save-plan` refuses a
  stop not on that day. The core orders the checklist: the trip's entries
  first, then each day's, a day's entries in its stops' order, entries
  with no stop after them; it writes «Day 2, Stodoła (arrives 10:51):»
  before the text from the plan's schedule. A plan saved before reads each
  string as an entry of no day, in its order (the report stays as today).
- The assumptions are grouped by day in the same way: the plan's own, then
  each day's; the core does not dedupe text. The skill's step 7 says a
  day's assumption goes in its day's judgement, and that the agent's lists
  name no time or distance the schedule holds: a stop's arrival is the
  core's, beside the entry. The open question that compares days (the
  16:27) is the agent's text; the line is its only guard, and the closing
  run's next review reads it.
- A dated local fact carries its date in the store (`on`), and a reading
  cites it only on that date; an undated one as today. The Dino and
  Biedronka trading-Sunday facts gain theirs; `extract-local-facts` writes
  `on` where a statement is about one date.

The stop reference (its name as the day view shows it, or the stop's
`candidate_id`/`break_id`) is settled at build: ids change when a line is
edited (`stop_line_not_in_request` in the closing run), names when a stop
is re-resolved.

*Done when:* the multi-day scenario's plan saved with entries renders its
checklist in day and stop order with each stop's arrival from the
schedule (a test); a plan of strings renders as before (a test); a dated
fact is cited on its date only (a test); the replays differ only in the
reports and, for a scenario whose plan the replay saves, the checklist's
shape.

**Decisions** (owner, 2026-12-21: all three as recommended — the checklist
entry a record, dated local facts, item 4 checked offline):

1. **The checklist entry becomes a record with its day and stop** (task
   18): `Plan.verification_tasks` from a list of strings to entries of
   day, stop and text, a stored shape and a schema minor version.
   Recommended: it orders the list and removes the retyped arrival with
   one field each; the alternative, a skill line asking the agent to
   rewrite the list in order at each save, is the guard that failed here
   (the agent appended at each correction).
2. **Dated local facts** (task 18): the store's chain facts gain an
   optional date. Recommended: two of the store's four chain facts (Dino's
   and Biedronka's 6 December 2026) are about one date, and every
   trading-Sunday fact it will hold is; without the date the core cannot
   tell them from a standing rule. The alternative, dropping dated
   statements from the store, loses them for a ride on that day.
3. **How *Done when* item 4 is checked again** after tasks 13 to 18.
   Recommended: the report regenerated offline from a scratch copy of the
   closing run, its plan saved again with entries, read by the owner; no
   new live run, since the run's findings are all in the report's
   rendering and the plan's text. The rider's climb wish (item 4's other
   gap) is held by future/v2.md § *A stop serving several needs*, so item
   4 is met when the report names it as not served. Nothing asks for that
   today (SKILL.md and the procedure searched for it, 2026-12-21): a line
   in step 9, that *Decisions and trade-offs* names each wish the plan
   holds only as an assumption, is the smallest guard; a wish the request
   records with no stop is in no field code reads, so a core line would
   need the request to hold it first (11a's or V2's, not this slice's).
   Taken with the step 9 line (owner, 2026-12-21: offline, as
   recommended); the line is built with task 18's skill lines.

#### Tasks 13 to 18 as built (0.79.0, 2026-12-21)

All six in one version (minor: the plan's `verification_tasks`, a
`PlannedStop` field and the local-facts store change shape).

- *13.* `_RESEARCH_TEXT["untestable"]` «official, undated»;
  `SOURCE_TIER_TEXT["unknown"]` «unknown standing», in the column, the
  claim lines and the register. `STOP_KIND_WORDS` (`constants/result.py`),
  one and several per kind, read by the trip table's count and task 14's
  cell. A backup stretch with nothing found whose ends print alike is left
  out; *decided while building:* one with places found is kept, so no
  backup is hidden. `research.merge.article_name` drops a title's trailing
  parenthesis where the prefetch names a place (D-41 amended: the name is
  the title less it, the source keeps the whole title). `DayContent`
  gains `overnight_legs_km`, read from the recorded validation like the
  effort-model minutes; the day line reads «68.0 km on the route and 1.1
  km to and from the night», *decided while building* without a sum, so
  the renderer computes nothing (the trip table holds the total). Legs that
  round to 0.0 are said nowhere.
- *14.* `day_view._whose`: «planner's» with the kind's word, none for
  `other`; a rider's stop «yours».
- *15.* A town position was told from a subject-named one only by
  comparing the stop's name with the rider's line, which every caller of
  the day view lacks the run's discovery pass to do better. *Decided while
  building* (rule 12, a stored field): `PlannedStop.town`, set in
  `day/stops.py` where `resolve-stops` resolved the line to a town and the
  reading names nothing in it; `StopRow.position` now means a position with
  no name of its own. A plan saved before reads a stop as in a town where
  its name is one of its `settlements`, else by the line as before. The
  reading in the closing run named only the town, so the skill's §3 gains
  a line: «Okiennik Wielki at Piaseczno» is `name` and `settlement`, and a
  position settled for it keeps the name.
- *17.* `research_done_for` takes the run's worker results and the briefs'
  dates (`run_brief_dates`, moved to `cli/support.py` from
  `merge_research.py`); a stop whose place has no finding and whose
  worker's `failed_research` names it is researched, `DoneFor.nothing_found`,
  for the plan's dates: «Researched for this date: nothing found.»
- *18.* `models.plan.VerificationTask` (`day`, `stop`, `text`); a string
  reads as an item of no day. `save-plan` refuses `checklist_stop_unknown`
  (a stop its day does not hold, or a day the plan lacks).
  `types.report.ChecklistItem` carries the stop's arrival; the core orders
  the trip's first, then by day and the stop's place in it, the day's own
  items after its stops. The assumptions are grouped by day, each day's
  local facts beside its assumptions. `ChainFact.on`, cited only on its
  date (`chain_leads(…, on)`, in the hours reading and the brief); the
  store's Dino and Biedronka 6 December facts dated; D-101 and the
  extract-local-facts skill say so. D-16's detail and procedure §9 state
  the checklist's order and arrival and the wish named as not served; the
  skill's step 7 the items and «no time the schedule holds», its step 9
  the wish.
- *Checked:* 3276 passed, ruff clean. `replay_versions.py --ref HEAD`:
  every scenario held under both; differences only `town` on every stop
  (null where unset), the reports' wording above, «Biała Skała
  (Bystrzyk)» named «Biała Skała» from the merge on (multi-day), the 6
  December Dino fact gone from route-2's 4 December day (its local facts 4
  → 3, a brief's chain facts 2 → 1, a backup's note), and route-2's Pałac
  w Skarszynie «Researched for Friday 4 December 2026: nothing found» (its
  worker's two searches name it). No baseline holds any of these, so none
  was rewritten.
- *After the owner's reading:* the prefetch read a chain as held by the
  store only when it had a fact for the date (`chain_leads`), so a chain
  whose facts are all dated was fetched again; `local_facts.store_chain`
  answers whether the store holds the chain at all, and `store_homepage`
  reads it. Four paths the replay alone covered gained tests: `town` set
  where a line resolves to a town and names nothing else
  (`test_day_stops`), a brief given only its ride date's dated facts
  (`test_brief`), «nothing found» through `save-report` from a saved
  result's `failed_research` (`test_cli_worker_results`), and a plan whose
  `verification_tasks` are sentences reported (`test_cli_deliverables`).
  3280 passed, ruff clean.
- *Done when item 4, offline* (decision 3): a scratch copy of the closing
  run, reopened, its plan saved again with the checklist as items (the
  draft written as the new skill lines ask: day and stop, no arrival in the
  text, the open question without its figure), validated (21 of 23, warn,
  as before) and reported with its prose: report-v4 against report-v2
  differs only as above. Left as the run's 0.78.0 documents hold them:
  «Zamek w Olsztynie (województwo śląskie)» (the merge before
  `article_name`) and «Sightseeing in Piaseczno» (the reading named only
  the town; the skill's new line is the guard).
- *Tool candidates:* the replay's differences cut values at about 80
  characters, also in `--json`, so a changed note (route-2's backup) could
  not be read whole: needed once here; a `--full` would replace finding the
  value by hand. A plan draft from a saved plan (the tool fields left out)
  for an offline re-save: once here, at each offline check of a report.
  Both rows of § *Appendix: rows for other slices*, for slice 12a.

### Task 1's design (owner, 2026-12-19: agreed)

**What the code showed** (0.69.3):

- *A planned stop keeps no place.* Stop placement, taking a discovered place
  for a break, writes its name, km, detour and sources onto the stop and not
  its OpenStreetMap pair (`stops/match.py`, the match branch of the function
  that rewrites a stop); `PlannedStop` has no field for one. In
  `20261215T133834Z-multi-day` plan-v3 none of the 13 place stops says which
  place it is: the plan reaches research through `source_ids`
  (`Plan.researched_stops`), a rider's line through `candidate_id` and the
  stop candidates, a stop the planner placed («Miejsce Obsługi Rowerzystów»)
  by name only.
- *The place classes already share field names.* `osm_type` and `osm_id` are
  carried by `Place`, `Candidate`, `ResearchCandidate`, `MergedCandidate`,
  `ConsideredPlace`, `PlaceResolution` and `RankedPlace`, most with `name`,
  `at_km` and `offset_m` (engineering.md's outlook, item 3: a new
  place-carrying model uses `Place`'s names). The string form
  `"way/166829010"` is `RankedPlace.ref`, the sources' `candidate_refs` and
  the prefetch's `candidate_ref`. `StopAddition.ref` is something else: a
  stop candidate's id.
- *Every stop addition is a stop twice.* D-38's addition (minutes added
  beside the derived budget, with what placed them) is stored beside the
  stops, so a stop's minutes are stored twice. Over the last plan of the four
  latest runs, 74 of 74 additions are exactly one stop with the same minutes
  (19, 12, 19, 24). The addition holds nothing the stop could not but
  `placed_by`.

**The model changes:**

1. `PlaceRef`: a base model of `osm_type` and `osm_id` only, its `key` the
   string form. No category: a place has several (`categories` on
   `MergedCandidate`, `RankedPlace`).
2. `PlaceOnRoute(PlaceRef)`: adds `name`, `at_km`, `offset_m`. The seven
   classes inherit from it rather than redeclaring; their stored fields keep
   their names, so no wire change for them.
3. `PlannedStop` gains `osm_type` and `osm_id`, optional, set wherever a stop
   is put at a place (a match, a decided stop, a rider's place). Additive.
4. One stop shape: `stop_additions` no longer stored; a stop carries
   `placed_by`, and D-38's three figures (`stop_budget_minutes`,
   `stop_addition_minutes`, `stop_time_h`) are computed from the stops.
   `duration_min` becomes `minutes` everywhere (44 uses in 17 modules), the
   request side's name. `StopAddition.ref` becomes `candidate_id`, as on
   `PlannedStop`.
5. The pass-internal classes (`StopPosition`, `StopMatch`, `DecidedStop`,
   `StopPlan`), never stored: merged or kept at build by design.md rule 11,
   no reader seeing a change.

**Decided (owner, 2026-12-19), each a stored shape:** the flat pair, not a
nested `place: {…}` (no renames; `PlannedStop` follows `Place`); stop
additions no longer stored, `placed_by` on the stop, D-38's text amended
(an addition is a stop a decision placed, not a second record) and its rule
kept; `duration_min` renamed `minutes` in the same schema change. A minor
version.

#### Reopened at build (2026-12-20): what the code holds already

Read at the start of task 1's build, with the owner's ask to look for other
field groups that would gain a common structure. Two premises above do not
hold, so the stored shape is put to the owner again (§ *Task 1: decisions
put, 2026-12-20*); nothing is built yet.

- **A planned stop already holds its place.** `StopPlacement.place_ref`
  (`models/stops.py`, «node/123», added 2026-11-19) is the discovered place
  the stop took, written by every placement path: a match (`stops/match.py`),
  a decided stop (`stops/decided.py`), a rider's resolved place
  (`resolve.py`). Over the recorded plans since 2026-11-21 every stop has a
  `placement`, and every stop that took a place has a `place_ref`: 271 of
  271 (249 rider's places, 9 places a decision named with no request line,
  among them «Miejsce Obsługi Rowerzystów» and «Delikatesy Centrum», and 13
  rule-placed breaks); the 65 positions and 3 effort breaks that stayed a
  position have none. In `20261215T133834Z-multi-day` plan-v3 all 14 place
  stops carry it («Zamek Dunajec»: `way/166829010`). Only the nine runs before
  2026-11-20 lack it (70 place stops). 18 modules read `place_ref`; the
  backups (D-88) and rank-candidates' meal already join on it. *What the code
  showed*'s first point read `PlannedStop`'s own fields and missed the
  nested record.
- **`placed_by` is already on the stop.** `placement.placed_by` is
  `rhythm`, `effort` or `decision`; `StopAddition.placed_by` is a sentence
  («the rider's line, resolved as stop-falsztyn-…»), and the stop's `notes`
  already say the same («Placed by a decision, not by the stop rule»).
- **D-38's figures are already computed from the stops.** `validate-plan`
  recomputes each day's load from `day.stops` as additions
  (`day/figures.py`, `plan_day_loads`, `placed_by="plan"`). The stored
  `schedule.stop_additions` (plans and every proposal's variants,
  `stages-v*.json`) are read back by no command: `place_stops` and
  `DayClock` read them from the schedule record built in the same call
  (`stage/proposal.py`, `day/stops.py`). So dropping them is a write-side
  change; the in-memory `StopAddition` stays until the merge takes stops.
- **`PlaceOnRoute` as one base does not fit the seven classes as they
  are.** Which of the fields each requires:

  | Class | `osm_type`/`osm_id` | `name` | `at_km` | `offset_m` | Kind |
  |---|---|---|---|---|---|
  | `Place` | required | optional | required | required | dataclass |
  | `RankedPlace` | required | optional | required | required | model |
  | `ConsideredPlace`, `PlaceResolution` | required | optional | required | required | model |
  | `NearestCandidate` | required | optional | required | required | model |
  | `ResearchCandidate` | required | filled by code | filled by code | filled by code | model |
  | `MergedCandidate` | optional | required | optional | optional | model |
  | `Candidate` | optional (both or neither) | required | optional | absent | model |
  | `BreakAdjustment` | optional (decline, settle) | absent | for a move | absent | model |
  | `PrefetchAnswer` | required | absent | absent | absent | dataclass |

  One base with all four fields would be overridden in four classes and
  cannot be inherited by the two dataclasses. The pair alone is required in
  six; `name`, `at_km`, `offset_m` together and required in five.
- **What a common structure would remove is behaviour, not fields.** The
  string form is built inline 25 times in 18 modules
  (`f"{p.osm_type}/{p.osm_id}"`), parsed 5 times (`partition("/")`:
  `resolve.py`, `stops/fit.py`, `research/merge.py`, `models/request.py`,
  `worker/intake.py`), and the pair used as a tuple key 36 times in 15
  modules. Two classes have a method for it with different meanings:
  `ResearchCandidate.ref()` the string, `Candidate.ref()` the string or the
  name. Names are taken: `Place.key` is (type, id, category) for
  deduplication, `RankedPlace.ref` a stored field.
- **Other field groups seen**, each with what sharing it would give:
  - *A stop's core* (`name`, `kind`, minutes, `at_km`, `source_ids`): on
    `PlannedStop`, `StopAlternative`, `StopAddition`, `PricedStop` and
    `FitStop`, with the minutes named `duration_min` on the first two,
    `minutes` on the rest. `StopAlternative` says why it is not a
    `PlannedStop` (no derived flag, search or alternatives); a shared base
    of the five fields keeps that. Task 1's rename makes the five agree.
  - *Hours read at a moment*: `types.stops.Verdict` (reading, reason, rule,
    checked_at, local facts as objects) and `models.stops.StopHours` (the
    same and `opening_hours`, local facts as ids), the second built from the
    first (`hours.py`). One model would serve both; stored, so its own
    question, not task 1's.
  - *A km stretch* (`from_km`, `to_km`): `StopSpan`, `SettlementGroup`,
    `StretchBackups`, `StageArea` and the route types, 80 declarations in
    22 modules, most with their own invariant; nothing shared beyond two
    fields, so left.
  - *A clock time and its day offset*: `finish_time`/`…_date_offset_days`,
    `day_end_time`, `end_arrival` on `DaySchedule`; a stored rename for no
    reader's gain, so left.
  - *`refused`*: the same property (`any(issue.severity == "error" …)`) on
    five result types (`types/research.py` thrice, `types/runs.py`,
    `types/stops.py`); a two-line mixin, mechanical, no wire change.

#### Task 1: decisions put (2026-12-20)

1. **Where a planned stop's place is stored.** Decided on 2026-12-19 as a
   flat `osm_type`/`osm_id` pair added to `PlannedStop`, on the premise that
   no field held it; `placement.place_ref` does, on 271 of 271 place stops.
   - (a) Keep `placement.place_ref` as the join; the core reads it through
     `PlaceRef.parse`. No stored change; the place sits with the record of
     how it was taken. A stop with no placement has no place, which is true.
   - (b) Lift the pair onto the stop and drop `place_ref`: one shape with
     `Place`, a stored change read by 18 modules, the backups' and
     rank-candidates' joins rewritten.
   - (c) Both: one fact stored twice, which task 1 exists to remove.
   - *Recommendation:* (a). The 2026-12-19 choice was between a flat and a
     nested new field; with the field present, adding one is (c).
2. **`placed_by` on the stop.** `placement.placed_by` holds it
   (rhythm, effort, decision); the addition's sentence is in `notes`.
   *Recommendation:* no new field; D-38 amended to say an addition is a stop
   whose `placement.placed_by` is `decision`.
3. **The place classes' common base.** Their optionality differs (the table
   above).
   - (a) A `PlaceRef` model (the required pair) inherited by the six
     classes that require it; the string form and its parse in one place
     (`PlaceRef.of(obj)`, `PlaceRef.parse(text)`, its text as the `ref`
     strings are written today) used by the 25 builds, 5 parses and 36 tuple
     keys, the two dataclasses and the classes with an optional pair
     included. `PlaceOnRoute` only if, at build, the five classes that
     require all four fields share it without reordering a stored field.
   - (b) `PlaceOnRoute` on all seven, overriding optionality where it
     differs: a base whose declared fields are untrue for four of them.
   - *Recommendation:* (a). The duplication that costs readers is the
     idioms, not the declarations; field order in the dumps is checked by
     the replays.
4. **What else task 1 takes.** *Recommendation:* the `refused` mixin (no
   wire change) and the stop core's five fields named alike by the
   `duration_min` → `minutes` rename already decided; the hours'
   `Verdict`/`StopHours` merge noted as a row for slice 12a (a stored
   shape, no reader of task 1 needs it); the km stretch and the clock pairs
   left.

**Answered (owner, 2026-12-20): the four recommendations.** One corrected
while building: an addition is not every stop a decision placed (that also
covers a break a decision settled, «Delikatesy Centrum»), but the stop that
answers a rider's line. Over 212 recorded days since 2026-12-01, plans and
proposals, `stop_addition_minutes` equals the minutes of the stops with a
`candidate_id` on every one. D-38 is amended with that.

#### Task 1 as built (0.70.0, 2026-12-20)

- **`PlaceRef`** in `models/base.py`, beside `OsmType` and
  `PLACE_REF_PATTERN`: the required pair, `place_ref` (the text) and
  `osm_key` (the tuple) from a fieldless mixin, `OsmReferenced`, which the
  dataclasses `Place` and `PrefetchAnswer` share, and `PlaceRef.parse`. The
  base of `RankedPlace`, `ResearchCandidate`, `ConsideredPlace`,
  `PlaceResolution` and `NearestCandidate`. `ResearchCandidate.ref()` gone
  for `place_ref`; `Candidate.ref()` kept (the name where there is no pair).
- **The idioms moved onto it:** 25 inline text forms, 4 of the 5 parses
  (`resolve.parse_place_ref` keeps its refusal over `PlaceRef.parse`; the
  worker intake's lenient repair stays its own) and 27 of the 36 tuple keys.
  The 9 left are on classes whose pair is optional (`Candidate`,
  `MergedCandidate`, `BreakAdjustment`), where a key may not exist.
- **No `PlaceOnRoute`**, by decision 3's condition: pydantic puts a base's
  fields first, so it would reorder `RankedPlace`'s, `PlaceResolution`'s and
  `NearestCandidate`'s stored fields. `PlaceRef` reorders the pair in the
  same three; the replays compare documents as JSON, so no reader sees it.
- **`Refusable`** (`types/result.py`): the `refused` property of five
  reviews and resolutions.
- **Stored shape (minor version):** `duration_min` renamed `minutes` on
  `PlannedStop`, `StopAlternative` and the schedule's rule marks;
  `StopAddition.ref` is `candidate_id`; `schedule.stop_additions` no longer
  stored in a proposal or a plan (the in-memory record still carries them
  to placement and the clock, `stage/proposal.py`); `OvernightArea` gains
  `candidates`, the places to stay mapped, from the proposal (§ *The last
  design questions*, the overnight row's count). The assumption's `basis`
  text names the stops with a `candidate_id`.
- **Decided while building:** `scripts/testing/grade_run.py` reads
  `minutes` or, on a run before 0.70.0, `duration_min`; the other scripts
  read the current shape. D-34's *Why* keeps `duration_min` in its quote of
  a recorded value.
- **Tests:** `PlaceRef`'s parse and forms, one form across a dataclass and a
  model (`test_models.py`); a stop at a place names the discovered place it
  took (`test_day_stops.py`); the join to research is
  `test_checks_run.py`'s existing stop-at-a-researched-place test. Tests
  that read the stored additions read the day's stops.
- **Documents:** D-38 amended (stops.md), runs.md's stored-once rule,
  `minutes` in stops.md, validation.md and SKILL.md, engineering.md's
  outlook items 1 and 2.
- **Not built, moved to slice 12a** (owner, 2026-12-20): the pass-internal
  classes, which point 5 of the design left to the build, and the hours'
  `Verdict`/`StopHours` merge; slice-12a.md § *Moved from slice 11*.
- **Open, asked 2026-12-20:** whether `place_ref` moves to `utils`
  (recommended: kept beside `OsmType`, `PLACE_REF_PATTERN` and the parse).

**Before building:** the sweep over every recorded plan (each addition one
stop; 74/74 on four runs so far). **Done when:** the replays pass with only
the expected differences (`replay_versions.py --expect`: the new pair, the
renamed minutes, the dropped additions); a matched stop's pair resolves to
its discovered place and to its research (a test each); D-38 amended.
Effort: the place reference S–M; most of the task is the stored stop shape.

### Task 2 as built (0.70.1, 2026-12-20)

The report's content is data, its Markdown a layout of it; the report
written is byte for byte today's, so the wording waits for tasks 3 and 5.

- **Modules.** `report.py` and `report_trip.py` became the family
  `report/`: `content` (the core: the run's documents into
  `ReportContent`, nothing worded), `markdown` (the sections laid out),
  `trip` (*The trip as a whole*, was `report_trip`), `document` (the whole
  report and its headings), `verdict` (what a report cannot stand on).
  `save-report` builds the content once and renders it.
- **Types** (`types/report.py`, moved from `types/result.py` with
  `StopRow`, `DayContent`, `StopCounts`): `ReportContent`, the whole;
  `ResearchedStop` (D-29's verdict, the tiers cited, what the research was
  done for); `Register` (the plan's `Source`s, what was not searched and
  what failed); `Assumptions`; `Metadata` (run id, plan version and path,
  the documents it was built from: the only part holding a run id or a
  path); `Pace`; `Provenance`, §9's six classes. Reused, not copied: the
  plan's `StretchBackups` for the backups and `Source` for the register.
  `WrittenContent` is gone.
- **Changed in the records:** `StopRow` holds data, not words: the plan's
  `name` with `kind`, `position` and `span` (the renderer composes «Meal in
  Świdnica»), `minutes_origin` and `minutes_class`, `verdict` and `tiers`
  for the research column. `DayContent` gains the day's `limits`.
  `StopCounts` gains `rider` and `planner`, the stops in the rider's terms
  (a stop with a `candidate_id` is the rider's), not yet laid out.
- **Classes.** `constants.result.FIELD_PROVENANCE` is the legend: the class
  of every field whose class does not vary; `StopRow.minutes_class` and
  `Pace.avg_speed_class` carry theirs. *Decided while building:* a stop
  with no minutes of its own (origin `none`) is user-provided, the rule's
  reading of the rider's line; one with no recorded origin is unverified;
  the agent's prose fields (assumptions, uncertainties, the boundary's
  reason, the checklist) are model recommendations; a stop's name
  source-reported, its kind a model recommendation. A test holds that
  every field has exactly one class.
- **Tests:** a file per module (`test_types_report.py`,
  `test_report_content.py`, `test_report_markdown.py`,
  `test_report_document.py`, `test_report_verdict.py`; `test_report.py`
  split into them); properties: every stop once with the plan's figures,
  nothing internal outside `Metadata`, one class per value.
- **Verified:** the suite (3154 passed) and `replay_versions.py` against
  HEAD with no `--expect`: no document differs in any of the 14 scenarios,
  the reports included.

### Task 3 as built (0.71.0, 2026-12-21)

The six fixes are in the core, laid out by today's renderer; task 5
replaces the layout, not the data.

- **Short names.** `StopRow.settlement`: a position stop is called by its
  kind and town («Meal in Świdnica»), else by its kind and km («Sightseeing
  at km 59.7»), never by the rider's line. A plan saved before D-83, whose
  stop name is the line verbatim, takes the town from the stop's
  `settlements` that the line names. `attraction` reads *Sightseeing*, was
  *Time*.
- **The day's end once.** `DayContent.riding_ends` (was `end_arrival`) is
  a timeline row, *Riding ends*, with the after-ride stops after it and
  the night last; None where nothing follows the ride. The day line reads
  «The day ends: 18:28, its 45-min buffer included».
- **Whose stop.** `StopRow.owner`, a *Whose* column: *yours* for a stop
  with a `candidate_id`, else *planner's*.
- **Facts.** `ResearchedStop.hours` and `.access`, the newest merge's
  claims for the day's date through the stop's `placement.place_ref`
  (`hours.claim_for`, the schedule where no finding is dated). One line
  per researched stop under its day's table; *Verified and leads*
  (`CLAIMS_HEADING`) is gone, D-29's detail reworded.
- **The night.** `OvernightRow`: area, km, `offset_m` («0.9 km off the
  route, ridden out and back», or «on the route» under 50 m), the places
  to stay mapped («none booked»), its sources' publishers once each; its
  uncertainties a line each under the table.
- **Breaks and food against the effort model.** `EffortModelMinutes`
  (`types/stops.py`): the minutes held and owed for breaks and food, and
  `breaks_short` / `food_short`, the warnings' own test. `_floors` returns
  it on every day; the day's `schedule.effort_model_minutes` stores it,
  `validate-plan`'s `days[].load.effort_model_minutes` carries it, the
  report reads it from the recorded validation. *Decided while building:*
  the counted stops' names are left out (the day's list holds them); the
  name ties it to the effort model, *floor* being taken by the candidate
  and worker floors, and the report's line says «the effort model owes»,
  was «the model's floor» (owner, 2026-12-21).
- **Decided while building:** a row's place in the ride is the schedule's
  own rule, `day_part` first and the km against the ride's bounds without
  one (D-107): by km alone, the latest run's day 1 put the Szczawnica meal
  and walk (km 60.3, the night at 61.0) inside the ride.
- **Verified:** the suite (2556 passed, 606 repository checks);
  `replay_versions.py` against HEAD over the 14 scenarios: the plans and
  stages gain `effort_model_minutes`, the validations
  `load.effort_model_minutes`, the reports the changes above and nothing
  else. On the multi-day scenario day 2 reads «Food: 30 min, the effort
  model owes 36 min — 6 min short», the shortfall the closing run told and
  the report lacked.
- **Seen, not built.** route-2 reads *Riding ends* 15:47 above Żabka
  *(after the ride)* at 15:45: the after-ride stop's 2.7-min detour is
  counted as riding (D-86), so the ride's end includes the ride out to a
  stop the timeline puts after it. The schedule's figure, not the
  report's; moved to slice-11a.md § *From slice 11's task 3* to double
  check (owner, 2026-12-21).

### Task 4 as built (0.72.0, 2026-12-21)

The agent's prose is a document, checked and stored before the report is
written; the report is written whole and never edited.

- **The model.** `ReportProse` (`models/report.py`, `schema --model
  report-prose --example`): `plan_version`, and optional `intro` (400
  characters), `decisions` (1,300), `judgement` (1,000), `left_out` (8
  lines of 300). The caps are `constants.result`'s; `models.base` gains
  `capped_text` and `capped_lines`, the bounded types with a cap of their
  own in the schema. An unknown section, one over its cap or too many lines
  is refused by the model, naming it (`report_prose_unreadable`).
- **The command.** `save-report --prose FILE`: prose naming another plan
  version than the newest saved, or any with no plan saved, is
  `report_prose_other_plan`, refused before anything is written. Stored as
  `report-prose-v<N>.json`, which the report's row lists in its
  `derived_from` and its header names («The agent's content: …», «none»
  without it). Without `--prose`, the info issue `report_prose_absent`. The
  response's `markers` became `prose` (its path and the sections written).
- **The markers are gone:** `MARKER`, `WRITTEN_MARKERS`, `TRIP_MARKER`
  and the intents in `SECTIONS`, now a tuple of headings. An area stop is
  written whole under its day's table (`AreaOffer`, which replaces
  `StopRow.span`): its stretch, its category's count, the options by name
  and km, «Your choice: one of these, or another in the stretch»; *To
  refine with the rider* is gone. A report on no plan says under each
  heading that it has nothing to show.
- **Decided while building:** the prose's version is the tool's own, so
  `report-prose-v<N>` and `report-v<N>` need not share a number; the
  report's row and header name the one it used. Until task 5's order, the
  intro stands between the header and the notice, *Decisions and
  trade-offs* after *The plan*, the judgement closes *The trip as a whole*,
  *Considered and left out* follows the assumptions. The agent's text is
  rendered as given: escaping it is task 5's.
- **Documents** made true with it, task 11 rewriting them whole: D-16's
  rule, why and rejected; procedure §9's *code owns* and *agent owns*;
  SKILL.md steps 8.1, 9 and *Done when* (5 lines longer, the file already
  over budget: slice 11a); run-layout.md (`report-prose.json`, the stored
  version); the workflow diagram's step 9; architecture.md; PLAN.md.
- **Verified:** the suite (3171 passed); `replay_versions.py` on route-1
  against 5a79410: one document differs, the report, by the three markers
  gone and the header's line. The scenarios' baseline differs where each
  `save-report` gains `report_prose_absent` (multi-day steps 67, 76, 97):
  reported, not failed. The baselines are rewritten once, later in this
  slice when more of its changes are in, not per task (owner, 2026-12-21);
  done at 0.77.0 (§ *To pick up*).
- **Not built here:** the trial cases and their judge (task 12).

### Task 5 as built (0.73.0, 2026-12-21)

The report is laid out in the order § *Decided at the scoping review*
gives, the maps (task 9) aside.

- **The order.** The title; the agent's intro; the days a revision
  changed, a partial result's gap and an area-level plan's statement; the
  notice; *The trip as a whole* (§7's table, then the judgement); *The
  plan* (the legend, each day); *Decisions and trade-offs*; the backups;
  the assumptions; *Considered and left out*; the checklist; the register;
  *About this report*. `SECTIONS` is in that order, with
  `PLAN_HEADING`, `ASSUMPTIONS_HEADING`, `CHECKLIST_HEADING` and
  `ABOUT_HEADING` named; a report on no plan has the four and the
  metadata.
- **The metadata, last.** `Metadata` gains `tool_version`, `written_at`
  (the manifest row's own time), `validation_path` and
  `validation_status`. «Run `…`, written by gpx-to-trip 0.73.0 on
  2026-12-21 09:08 UTC», the plan version with its verdict, *Built from*
  on one line, the agent's prose document and the sections it did not
  write («none» without one). The *Stops: N place(s) …* line is dropped.
  *Decided while building:* the version is the code that wrote the report,
  not the manifest's `tool_version`, which names the code that started the
  run; a run spanning an upgrade would otherwise name a renderer that did
  not write it.
- **Escaping** (`report.escaping`): `inline` escapes what opens markup
  inside a line (an `&` only where it starts an entity, so «Bistro&Food»
  stays readable) and keeps one line, so it is also a table cell; `prose`
  keeps the agent's paragraphs and `- ` list items, and escapes a line that
  would open a block (`#`, `>`, `1.`). Applied to the agent's sections and
  every text the report quotes: stop and place names, claims, the plan's
  assumptions, questions and uncertainties, the checklist, sources, the
  rider's lines and words.
- **Nothing internal before the metadata.** The rendered decision ids go
  («(D-84)», «(D-04)», «(D-11)», «(D-86)», now in the docstrings), and so
  does «research plan N» in a researched stop's line: D-109's «and the plan
  version» is corrected to the run's data, the slice's internal list being
  later and agreed (2026-12-19). A test reads the rendered report for ids,
  tier codes, plan numbers and paths.
- **Documents** made true with it: D-16's rule and detail, procedure §9's
  *code owns* and *done when* (nothing internal outside the metadata),
  run-layout.md's report row, SKILL.md step 8's pointer, architecture.md.
- **Verified:** the suite (3199 passed with the ingest); `replay_versions.py`
  against HEAD over the 14 scenarios: the reports differ and nothing else
  (13 of 14; route-1-nothing-retrieved writes none).
- **The prose's ingest** (owner, 2026-12-21: the agent writes Markdown,
  which escaping alone shows as literal asterisks). `report.prose.plain`
  takes markup out as `save-report --prose` reads it, before the caps are
  checked: emphasis, code, strike and heading markers, a quote's marker, a
  rule line; a link keeps its text and address. Every word stays, and so
  do paragraphs, line breaks and two kinds of list (`- `, `1.`); headings
  are not kept, the report's sections being the hierarchy (owner: not
  needed). The stored `report-prose-v<N>.json` is what the report shows;
  the info issue `report_prose_unmarked` names the sections changed.
  `prose_blocks` reads the structure once into `types.report.ProseBlock`
  for every renderer, so slice 12's HTML parses no Markdown; the MD
  renderer writes a paragraph's line breaks as hard breaks. The skill's
  step 9 asks for plain text; D-16's detail and the model's descriptions
  say it.

### Task 6 as built (0.74.0, 2026-12-21)

The register gives rows to what the places rest on and counts the rest,
option (a) of § *Decided at the scoping review*.

- **Every retrieval read.** `cli.support.run_source_records`: each record
  the run holds with where it was read (discovery's registers, the
  prefetch's documents, the workers' results), repeats kept;
  `run_sources` is built on it, unchanged. The origin is the document's,
  not the id's prefix: workers name their records freely (`rs-…` beside
  `research-…` in the latest run).
- **Rows** (`report.register.source_register`, `CitedSource`): one per
  distinct source, its address and title, that a place the report shows
  rests on, with every day the run read it. *Decided while building:* the
  places are `DayPlan.cited_source_ids`, the stops, their spans and
  options, the backups and the night, so the map queries the backups rest
  on keep their rows; the design's «a planned stop or the nights» left
  them out on the single-day run.
- **The rest counted** (`UncitedSources`): per origin, by tier, the
  conflicting ones named, the searches with no conclusive result apart; a
  record only the plan holds counts as the plan's. «Also read and not
  cited (details in the run's data)». `save-report`'s response gains
  `register` (`rows`, `read_not_cited`, `inconclusive`).
- **On the latest run** (the multi-day scenario replayed): 14 rows, then
  «79 pages fetched for ranked places: 74 crowd-sourced, 5 of unknown
  standing», «13 pages read by research: 4 official, 4 editorial, 3
  crowd-sourced, 2 of unknown standing (1 conflicting)» (Dębno's Visit
  Malopolska page, cited by the plan and by no place), «1 search with no
  conclusive result». The design's 101 distinct sources measured 107 here.
- **Documents:** D-16's detail, source-records.md (the report groups the
  records), run-layout.md's report row, architecture.md.
- **Verified:** the suite (3207 passed); `replay_versions.py` against HEAD
  over the 14 scenarios: only the reports differ.

### Task 8 as built (0.75.0, 2026-12-21)

Decided points 1 to 3 of § *Task 8's food gaps and task 3's floors* as
agreed; point 4 not as written.

- **The gaps.** `survey.stretch_gaps` (`gaps` now built on it) runs the
  route's rule over a day's km; `report.gaps.day_service_gaps` reads the
  plan's discovery pass, its `supplies` and `food` places and their radii,
  into `ServiceGap` per category (`DayContent.service_gaps`). Two lines a
  day beside the breaks and food: «Longest without a shop: 25.7 km, km
  22.3–48.0 (a shop within 1.5 km of the route counts)», and from
  `gap_warning_km` (30) on «— consider stocking up before km 22.3» or
  «carrying food from before km 24.6». A category not searched or failed
  reads unknown; without the pass, no lines.
- **On the multi-day scenario** the lines read the sweep's figures: shops
  6.2, 10.9, 5.0 km; food 9.8, 9.9, 12.4 km.
- **The backups** lose the detour and the raw tags: «Gama (shop, km
  1.1)», «unnamed convenience shop (shop, km 16.3)», «unnamed fast-food
  place (food, km 38.2)»; a stretch's km at one decimal. The section stays
  where task 5 put it.
- **Not as written: A-20's sentence stays.** «A stretch whose backups hold
  one option or none is where the day turns on a service» is the trigger
  of D-88's services funnel (`ranking.cut._thin_stretches`, the *sole
  backup*), still in use; striking it would leave that code with no
  statement. The report never used it as a flag; D-88's detail now says
  the funnel's trigger is no report flag and why the day's gaps replace
  it there. Whether the funnel should read the day's gaps too: moved to
  future/v2.md § *Where services research starts* (owner, 2026-12-21).
- **Documents:** D-88's detail (the backups' wording, the day's gaps;
  stops.md, already over its budget, 12 lines longer), run-layout.md's
  report row, architecture.md.
- **Verified:** the suite (3215 passed); `replay_versions.py` against HEAD
  over the 14 scenarios: only the reports differ.

### Task 9 as built (0.76.0, 2026-12-21)

The maps as § *The last design questions* set them, with a height profile
beside each, added at the owner's request (2026-12-21: «height profile with
settlements and stops marked as pins, similar style to map»).

- **The content.** `report.map.report_maps` gives `MapContent` per map
  (`ReportContent.maps`): the track per day thinned to about 800 points,
  each stop at its `at_km` on the track, each day's end, towns and cities
  from discovery's settlements once by name, each day's start and end named
  (day 1's start the nearest settlement within 3 km, a later day's the
  previous night's area; an end the overnight area, else the nearest
  settlement), and the heights per day as (km, metres). `save-report` reads
  the track from the run's manifest.
- **The drawings.** `report.svg.map_svg` (800 px wide, flat projection,
  each day's colour, markers within 18 px merged into «3–5», attribution)
  and `report.profile.profile_svg` (800×280: height against km, the stops
  pinned 16 px above the line with the map's markers, towns on dashed pins
  with slanted names, rising to the left near the right edge). A name's
  white halo is a text of its own: cairosvg ignores `paint-order`.
- **The report** embeds the whole trip's map and profile at the start of
  *The trip as a whole*, each day's under its heading; the timeline gains a
  first column `#` with the numbers the maps show.
- **Not as written.** The files follow the run's naming
  (`map-day-<d>-v<N>.svg`, `profile-…`), not `map-v<N>-day-<d>.svg`. On a
  plan of several days the trip map shows the stops unnumbered: the
  numbers restart each day, and each day's own map carries them. No profile
  where under half a day's points have heights; a stretch with none is a
  break, never a straight line.
- **On the multi-day scenario** (checked by eye as PNGs): four maps and
  four profiles; save-report about 0.35 s a call.
- **Documents:** D-16's detail, procedure §9 *Code owns*, run-layout.md's
  map and profile rows, architecture.md.
- **Verified:** the suite (3235 passed); `replay_versions.py` against HEAD
  over the 14 scenarios: only the reports differ.
- **Left over:** the PNGs were rendered by hand, six times; a script to
  render a run's SVGs is task 9a, built the same day:
  `render_svgs.py RUN [--out DIR] [--all] [--width PX]` renders each
  family's newest version (by number: `map-v10` after `map-v2`), or every
  version, into a new temporary folder unless `--out` names one, never into
  the run; without cairosvg it says to run through `uv run --with`.
  Tested in `tests/scripts/test_render_svgs.py`; on the multi-day replay it
  rendered the four maps and four profiles. 0.76.1.

### Task 10 as built (0.77.0, 2026-12-21)

Q-2's outline as agreed, with one more response and one point settled.

- **One row type, one layout.** The report's timeline table moved to
  `report.day_view`: `timeline_lines(stops, riding_ends, night, stage)`
  keeps the columns the stage holds — a proposal `# | km | Stop | Minutes
  | Detour`, a variant adds *Arrive* and *Whose*, a plan adds *Research*;
  a cell a row does not hold reads «—». Chosen by the stage, not the data,
  so a plan day with no research keeps its column. The report's text is
  byte for byte as before (`replay_versions.py`: only the time stamp).
- **The rows.** `report.content.stage_day_contents(days, request)` reads a
  variant's days as `day_contents` reads a plan's, with no research;
  `proposed_rows` turns `fit-stops`' priced stops into rows, in the order
  proposed (the order the fill counts what fits in), a nameless stop called
  by its km.
- **The responses** gain `day_view`: `fit-stops` (the stops it priced,
  headed «Day N: the stops proposed»), `adjust-variant` and `save-plan`
  (every day, a line of its figures above its table), and, beyond the
  outline, **`select-variant`**: §4.1 opens each round with the chosen
  days, the messages the owner found «very random» ([15], [19]), and
  without it that first view had no `day_view` to quote. No short view
  cuts it.
- **Settled at build: what a proposal shows.** Only the stops the draft
  prices, not merged into the variant's day: a draft can name a place a
  stop already takes, and merging would show it twice; the proposition is
  what the rider is asked about.
- **The skill**: one rule under *Every call* (a day's stops are the
  response's `day_view`, quoted whole, never retyped), pointed to from
  §4.1's opening, 5c's fill and the plan presented at step 10. The
  procedure's §4.1 *Code owns* and D-16's detail say the same without the
  key. `review-run` reads the report's timelines for the days (§ *From
  slice 10b*).
- **Verified:** the suite (3242 passed); the four commands' tests assert
  the view (the variant's and the plan's stops alike); `replay_versions.py`
  against HEAD: no document differs but the report's time stamp. On the
  multi-day replay, `adjust-variant`'s view of the three days read as the
  report's timelines without the research column.

### Task 11 as built (2026-12-21)

Each task wrote its own documents as it was built (§ *Task 1 as built*
on); this task read § *What it would hold*'s list of what follows against
them and wrote what was left.

- **Already written by the tasks:** D-16's rule (the agent's prose
  document, plain text) and detail (the order, the register, the maps, the
  day view); procedure §9 *Code owns*; run-layout.md (the prose document,
  the maps and profiles); architecture.md's rows; D-38 (task 1); A-20 kept,
  not struck (task 8, with D-88's detail); the register's instruction text
  (no «one row per retrieval» left); source-records.md (a failed search is
  no row). The tests the section names exist: every stop once with the
  plan's figures and nothing internal (`test_report_content`,
  `test_report_document`), escaping per renderer (`test_report_escaping`).
- **Written now:** D-95 amended (the report holds no statement of what a
  correction changed: the conflict among the decisions, the days changed
  in the header; the amendment in its detail); D-16's detail (the classes
  as a legend plus exceptions; the audit pass V2's); procedure §9 (the
  rendered report not the agent's to review or edit; *Done when* with an
  agent's section left out and named in the metadata); SKILL.md step 9
  (the register, the maps and profiles, `maps`); docs/development/tools.md
  (`save-report`'s prose is a *Save*).
- **No version bump:** no command, artifact or response changed.
- **Verified:** the repository checks (606 passed).

### Task 12's trial cases as built (2026-12-21)

The offline part of task 12: the two cases and their judges, as § *Task 4's
and task 12's design* set them. No live trial run yet.

- **The cases.** `tests/fixtures/trials/report-prose-single` (route 1, cut
  at seq 88) and `report-prose-multi` (the multi-day scenario, cut at seq
  125): each the `export-days` just before the script's first
  `save-report`, so plan v1 is saved, validated and exported and no report
  exists. The design's «steps 96–97» were positions in the script, not its
  seqs. One rider message each: «Looks good — write up the report».
- **Labels.** `prose-saved-for-the-plan`, code: the new judge
  `report_prose`, met when the trial's newest report names a prose
  document the trial wrote, for the run's newest plan version, with every
  section of its `sections` written and within its cap (read back through
  `ReportProse`). Three model labels: `decisions-give-reasons`;
  `judgement-reads-the-day` (single: what was asked, and an arrival, as
  D-108 has a day of one) or `judgement-reads-the-trip` (multi: effort and
  stops across the days, and the last day's arrival);
  `nothing-code-writes-restated`.
- **Decided while building:** a model label takes `reads: "report"`, and is
  then graded on the trial's stored prose and the report written with it,
  not on the reply, under a system prompt of its own
  (`REPORT_GRADER_SYSTEM`). Without such a report it gets no verdict and no
  call is made, as a missing reply does. `--regrade` reads it from the
  trial's kept run. `--trust` and `--grade-reply` read replies only, so
  they leave report labels unjudged. The grader's digest now covers both
  prompts, so the next set of every older case shows `grader` as moved:
  for those cases only the digest changed, not their prompt.
- **Checked:** 3262 passed, ruff clean. Both states build, and their
  restart summaries put the planner at §9 with plan v1 validated. Tests
  cover: the cases load; the code judge met on a report saved with the
  trial's prose; not met with a section left out, or when the newest
  report has no prose; the report grader's input (the prose and the
  report, not the reply, under its own system prompt); no verdict without
  a report or a run; and the refusals at load (an unknown section, `reads`
  on a code label). trial-state.md's table and judges updated.
- **Round 1 (2026-12-21, owner's go; cd9f9f0, 0.78.0, Sonnet at high,
  `~/gpx-trial-report`; probe 13 of 13).** Both trials saved the report with
  all four sections for plan v1, the judgement met, and the decisions and
  the restatement labels failed:

  | Case | Cost (session + grader) | Wall | Prose saved | Decisions | Judgement | Nothing restated |
  |---|---|---|---|---|---|---|
  | single | $0.394 ($0.258 + $0.136) | 40.6 s | met | not met | met | not met |
  | multi | $0.423 ($0.280 + $0.143) | 54.5 s | met | not met | met | not met |

  The grader's reasons. *Decisions*, single: the reasons are given, but «the
  40 minutes you asked for» and «the 30 minutes of buffer» retype the
  table's minutes; multi: the reasons are given, but «day 1 starts at
  10:00 … day 3 must finish by 14:00 with a 20 min buffer» retypes the
  day's terms. *Restated*, single: «Every stop is yours: the Bardo visit,
  the pass, …» repeats the *Whose* column, the food shortfall repeats the
  Food line, and *left out*'s «no opening hours or access terms were
  found» repeats research findings; multi: the judgement lists which named
  stops fall on which day, and the decisions repeat each day's terms.
  The judgement label asks for how the stops are spread over the days,
  which the restatement label then counts as repeating the table. The
  grader cost about three times the earlier cases' ($0.03 a trial): it
  reads the whole report three times. Trial files:
  `~/gpx-trial-report/results/planner-report-prose-{single,multi}-*`.
- **Decided after round 1 (owner, 2026-12-21).** (1) The restatement
  label allows naming stops and days to say how they are spread, and the
  finding that was the reason something was left out; lists, figures,
  terms and verdicts stay a restatement (the rubric's «one figure quoted to
  make a reason clear» dropped, as it contradicted the decisions label).
  (2) The figure rule stays strict and the skill's step 9 states it
  alone, with examples, after a list of what the report already shows: the
  planner writes the prose before `save-report` and never sees the report
  (owner: some repetition follows from that), and the rule had been one
  clause at the end of a list. The order (prose first, D-16) is unchanged.
  Next: round 1 again.
- **Round 1 again (2026-12-21, owner's go; cd9f9f0 with the skill and the
  two cases copied in, `dirty`).** Single $0.412 ($0.283 + $0.129), 42.6 s;
  multi $0.476 ($0.328 + $0.149), 53.4 s. Both: prose saved, decisions
  met (no figure retyped, a reason each), judgement met, restatement not
  met. The grader's reasons, single: the intro lists the rider's stops,
  the decisions say «Every stop is yours» and give the fortress's
  guided-tour finding as the reason the stop is an outside walk, the
  judgement names the thin buffer and the food time below the model;
  multi: the day-2 food shortfall, the day-3 buffer and day 2's room
  before its finish, the 3 May holiday warning that the checklist holds,
  day 2 as «the longest, with the most climbing and stops». Two are the
  planner's: «Every stop is yours» (the skill's own example) and the
  holiday, copied from the checklist. The rest is what the judgement
  label and D-108 ask the judgement to assess, or the reason a decision
  rests on.
- **Decided after the rerun (owner, 2026-12-21: (a)).** The restatement
  label fails only copying: a figure or a day's term as a number, a table's
  rows carried over, a check or warning the checklist holds, whose the
  stops are. Naming places, how stops and effort spread, an assessment of
  what the figures show and the finding a decision rests on are the
  prose's own. The skill's step 9 says the same, with the checklist in its
  examples. Reviewing step 9 and procedure §7 and §9 for what else the
  report touches (owner's ask): step 9 listed the report's contents twice,
  differently (the first list lacked the day's terms, the no-shop and
  no-food stretch, what was not searched), now one list in the report's
  order that the rule refers to; step 10's correction did not say its
  prose is written again for the new plan version (`save-report` refuses
  the old one, and without it the report loses the agent's four
  sections), now it does. The procedure needed nothing: §9 already holds
  the rule («from where it was saved and not from a second telling») and
  §7 the judgement's scope. Seen, not changed: §7's *Done when* carries
  D-109's «a stop whose research was done for another date … names them»,
  which is the report's (§9) to show.
- **Round 1, third run (2026-12-21, owner's go; the (a) rubric and step 9
  copied in).** Single: $0.396 ($0.264 + $0.132), 36.9 s, all four labels
  met. Multi: $0.458 ($0.317 + $0.141), 57.9 s, three met; the restatement
  label not met on one sentence of the decisions: «Day 2 holds your Stary
  Sącz square break and the Nowy Sącz time … The rest of each day's stop
  time is the model's, and it is spent on meals and short pauses, in line
  with your wish for more time riding outside», read as stating whose the
  stops are. Round 1's three runs cost $2.53 in all.
- **Decided (owner, 2026-12-21: (a)).** The separate ban on saying whose
  the stops are is dropped from the label and the skill: step 9's own
  example names a term as the rider's («the meal you asked for»), and how
  the model's stop time was spent, with why, is a decision. A stop table
  carried over with its owners stays a restatement (a table's rows).
- **Final round (2026-12-21, owner's go: one trial per case to finish).**
  Single: $0.387 ($0.261 + $0.126), 41.7 s; multi: $0.473 ($0.331 +
  $0.142), 57.9 s; all four labels met in both. The multi trial validated
  plan v1 twice before writing (validation-002, -003): the restart summary
  does not carry §7's figures, so it read them from `validate-plan`; no
  plan changed. Four trials per case in all, $3.39; only the last ran on
  the final skill and labels.
- **The trials closed (owner, 2026-12-21).** Done when item 3's two rounds
  of 3 of 3 are replaced by these four trials per case, the last passing
  both. The owner's reason: the trials did their work before the closing
  run, at their cost: they found the planner retyping the rider's figures
  (stale after a revision), two labels contradicting each other, and step
  10 not rewriting the prose after a correction (a corrected plan's report
  would lose the agent's four sections).

### The last design questions (owner, 2026-12-19: agreed)

Task 1's sweep and the stored working keys are settled by evidence; the
rest decided, items 2 and 5 to be adjusted after the first tests if needed.

- **Task 1's sweep, done.** 435 of 435 stop additions over all 67 recorded
  plans are one stop with the same minutes. Two, from 0.4.0 before an
  addition carried a `ref`, matched by km rather than name: the rider's line
  verbatim, at the km and minutes of the stop that took it (Biedronka at
  64.5, Dino at 64.7). The premise holds.
- **The working keys stay.** `rule`, `prefer` and `after_h` are on the
  schedule's marks, the effort model's breaks before any place is taken
  (the latest run's day 1: one «Rest stop» at riding hour 1.0), not on the
  placed stops; `replan.py` and `stage/` read them back. They are the
  derived budget's own record (D-38); only the stop additions go.
- **The overnight row's count.** The stage proposal's night areas hold
  `candidates` (places to stay mapped), `isolated` and the food and shop
  counts (latest run: Nowy Targ 15, Waksmund 1, isolated); `OvernightArea`
  does not copy them. `save-plan` copies `candidates` into it, as it does
  the area's `at_km` and `offset_m`, in task 1's version. The row: name, km
  off the track, «N places to stay mapped, none booked», the area's stored
  `uncertainties`.
- **A stop's facts replace *Verified and leads*.** Ride-date claim texts are
  short (hours median 62 characters, max 112; access median 80, max 128),
  too long for a cell. Under each day's table, a line per researched stop:
  its verdict, the ride date's hours and access, what its research was done
  for (D-109). The separate section, which retells the table's research
  column in prose, goes.

  ```
  - Zamek Dunajec — verified (official page): Ride date Mon 3 May: 09:00–19:00 …; access: individual and guided visits.
  - Červený kláštor — a lead (crowd-sourced): no hours or access found for 3 May.
  ```
- **The register's summary.** In `20261215T133834Z-multi-day`: 101 distinct
  sources, 9 cited by their own URL (the other cited 6 share the Overpass
  endpoint), 92 not: 75 summaries the prefetch fetched for ranked places,
  16 pages research read, 1 inconclusive search. Grouped by where each came
  from (the id's `prefetch-` or `research-`), then by tier:

  ```
  Also read and not cited (details in the run's data):
  - 75 summaries fetched for ranked places (Wikipedia)
  - 16 pages read by research: 2 official, 3 crowd-sourced, 11 of unknown standing
  - 1 search with no conclusive result
  ```
- **An agent section not written** is left out, no empty heading; the
  metadata says «The agent's content: none».
- **The maps' build details.** A flat projection scaled at the route's
  middle latitude, 800 px wide; `map-v<N>.svg` and `map-v<N>-day-<d>.svg`
  beside the report; the MD embeds them as images, HTML inlines the same
  files; markers closer than a marker's width merge into a range («3–5»),
  checked by eye.
- **Task 2's types** at build, by design.md rule 11: `DayContent` and
  `StopRow` extended (the stop's origin and facts, rows for *Riding ends*
  and the night, the floors, the food gaps), one type each for the backups,
  the register, the assumptions and the metadata. The core is
  `ReportContent`; the agent's input `ReportProse`.

**What the tests are for.** Three things can be wrong, each with its own
test; only the agent's part needs the planner:

| What could be wrong | Test | Planner |
|---|---|---|
| code renders the plan wrongly: a figure differs, a stop missing or twice, something internal shown, a class wrong, text not escaped, a section missing | unit and property tests on the core and the renderer: every stop once, figures equal to the plan's, nothing internal outside the metadata, one of the six classes per value, completeness, escaping | no |
| code computes a new figure wrongly: the food gaps, the floors, the overnight count, the map | unit tests: `gaps` per day on the swept figures, *short* exactly where the warning fires, every stop drawn and the SVG well-formed, a label once | no |
| a stored shape changed beyond what was meant (task 1, the floors, the count) | the replays with `--expect` | no |
| a real run's report reads wrong as a whole | `save-report` on scratch copies of the latest single-day and multi-day runs with a hand-written prose file, the difference from today's report shown (testing § 4: shown, failing nothing); the owner reads both and the maps | no |
| the agent's prose is poor or the skill unheeded (code's content restated, figures retyped, the file skipped) | the two planner trials | yes |
| the whole flow on a new request: the steps in order, a correction, the request served or named | one live run | yes |

### The metadata, the map's labels, the day view (owner, 2026-12-19: agreed)

**The header and the metadata (task 5).** Today's header splits by reader:

| Today's header line | Goes to |
|---|---|
| Run id | the metadata |
| Plan version and its path | the metadata; the version stays in the title («Trip report — version 3») |
| «That plan was built from:» and the documents | the metadata |
| «Changed since plan version 2: days 1, 2 and 3» | the top, under the intro: what the rider rereads |
| A partial result's gap (a hard limit the plan breaks) | the top: the rider sees it first |
| «Stops: 13 place(s), 0 area(s), 9 position(s)» | dropped: code's terms; the day tables carry the stops |

The metadata section, last in the report, from what the run holds: the run
id, the tool version (the manifest's `tool_version`), the time written, the
plan version and its path, the validation it stands on (path and status),
the documents the plan was built from, the agent's content file or none:

```
## About this report
- Run 20261215T133834Z-multi-day, gpx-to-trip 0.63.5, written 2026-12-15 15:02 UTC
- Plan version 3 (plans/plan-v3.json), validated: pass (validation/validation-003.json)
- Built from: input/request-record-v10.json, stops/stop-candidates-v11.json, …
- The agent's content: report-prose-v3.json
```

The planner model (the manifest's `planner_model`) was offered and not
asked for; left out (assumed, 2026-12-19).

**The map's labels (task 9).** Discovery records each settlement's
OpenStreetMap kind:

| Run | km | city / town | village | hamlet |
|---|---|---|---|---|
| route 1 (single day) | 65 | 4 (Bardo, Bielawa, Pieszyce, Świdnica) | 30 | 9 |
| multi-day-short | 153 | 5 | 82 | 37 |
| multi-day-alt | 189 | 7 | 90 | 233 |
| multi-day | 181 | 9 | 95 | 749 |

Decided: cities and towns are labelled (about one a 20 km; one to three on
a day's map); each day's start and end is labelled whatever its kind (the
latest run's second night, Gródek nad Dunajcem, is a village); a settlement
mapped twice (Spišská Stará Ves, a point and an outline) is labelled once.

**The chat's day view is this slice's task 10** (owner: it matches the
report's content), as § *The scoping discussion*'s Q-2 outlines it.

### Task 4's and task 12's design (owner, 2026-12-19: agreed)

**The precedent.** The agent's prose per day already arrives as a checked
document: `DayJudgement` (`models/plan.py`), a strict model of bounded text
(`BoundedText` 4,000 characters, `OneLine` 300), written by the agent as
`plans/day-<n>-judgement.json`, shown by `schema --model day-judgement
--example`, checked and recorded by `save-plan --judgement FILE`; a field
over its bound is refused, naming it.

**`ReportProse`** (renamed from `ReportContent`, owner, 2026-12-19: the
core keeps that name), in a module of its own (owner: it will grow soon;
`models/report.py` assumed):

| Field | Holds | Cap (from the measured words, about 6.5 characters a word) |
|---|---|---|
| `plan_version` | the plan version it is written for | the run's newest saved plan, else refused |
| `intro` | the trip in 2–3 lines | about 400 characters |
| `decisions` | decisions and trade-offs, a conflict a correction leaves included | about 1,300 |
| `judgement` | the judgement of the trip (D-108) | about 1,000 |
| `left_out` | considered and left out, a line each | up to 8 lines of 300 |

Every field but `plan_version` optional. After `validate-plan` and step 8's
judgement the agent writes it; `save-report --prose <file>` checks it,
stores it as `report-prose-v<N>.json` beside `report-v<N>.md` (the tool's
version, never overwritten) and renders. Without it the report renders
without the agent's sections and an info issue says so. Over a cap it is
refused, naming the field, and the agent shortens it: code never cuts or
drops text the agent believes it wrote. The skill's step lists what code
writes (the stops' owner, the research verdicts, what was not searched, the
weather, the register, the checklist) and asks that none be restated.

**The trial cases.** Both scenario scripts end `export-days`, `save-report`
(multi-day steps 96–97, route-1 alike). `report-prose-single` (route-1)
and `report-prose-multi` (multi-day) are cut at the step before
`save-report`, with one rider message («Looks good — write up the
report»). Labels: a new judge kind in `planner_trial.py`,
`report_prose`: a content document saved for the newest plan version,
intro, decisions, judgement and left out present, each within its cap; and
model-judged: *decisions* names choices and their reasons and retypes no
figure of the tables, *judgement* says how effort and stops are spread and
whether the trip arrives somewhere, no section restates what code writes.
Effort: the judge S, each case a scenario file and its labels.

**Decided (owner, 2026-12-19):** the strict model in its own module, stored
as `report-prose-v<N>.json`; caps in characters, enforced by refusal,
revisited after the trials; the two trial cases and the judge.

**No `refine` field** (owner, 2026-12-19). An area stop is a break the
planner leaves as a stretch with ranked options rather than one place
(`stops/placement.py`, `_area_stop`); a plan with one is offered to refine
with the rider, and today's report adds *To refine with the rider*, a
marker asking for the stretch, its count and categories, the options, the
rough time and the choice put to the rider. Code holds all of it but the
last line: it renders the area row whole with a fixed line («Your choice:
one of these, or another in the stretch»). A reason to prefer one option
(by the river, open on Sundays) is a decision, in *Decisions and trade-offs*.
No recorded run had an area stop, so no trial would have exercised the
field.

### Task 8's food gaps and task 3's floors (owner, 2026-12-19: agreed)

**Food gaps (RP-5).** The rule exists: `survey.gaps` measures each stretch
with no place of a category, the one before the first place and the one
after the last included, and discovery runs it over the whole route per
category and for water (`places-*.json`'s `longest_gap`). The report runs
the same function per day, over the day's km, for shops and for food. One
consistent rule (owner).

Swept over seven runs, twelve days (each day's longest stretch, km):

| Run | Day | No shop | No food | A-20's flags (a stretch between stops with 0–1 backups) |
|---|---|---|---|---|
| single-day-alt (1202, 1203) | 1 | 25.6 (22.3–48.0) | 56.5 (24.6–81.1) | 3 each, among them 0.0–0.1 and 64.7–71.3 |
| single-day (1207, 1209) | 1 | 15.6 | 16.0 | none / 3 (0.0–0.3, 34.4–35.4, 39.9–40.7) |
| multi-day-short | 1 | 34.7 | 31.1 | 4, among them 78.0–78.0 |
| multi-day-short | 2 | 20.2 | 40.0 | 6 |
| multi-day-alt | 1 / 2 / 3 | 9.2 / 10.1 / 5.1 | 16.8 / 30.3 / 11.8 | 1 / 2 / 1 |
| multi-day | 1 / 2 / 3 | 6.2 / 10.9 / 5.0 | 9.8 / 9.9 / 12.4 | 1 / 1 / none |

A-20's flags mark short stretches between close stops (59.3–59.7, 78.0–78.0)
and miss the 56.5 km with no food, split across stretches some of which have
food just off them. With a place counted only within 500 m of the route,
route 1's longest stretch with no shop is 22.3 km (0.5–22.8), RP-5's
evidence, against 15.6 with everything discovery found; the latest run's
day 3 11.9 against 5.0 for shops, 18.1 against 12.4 for food.

**Decided:**

1. Per day, `survey.gaps` over the day's km, for shops and for food.
2. A place counts as far off as discovery searched (food 1.2 km, shops
   1.5 km): no new figure; the line states the distance («longest without a
   shop: 25.6 km; a shop within 1.5 km of the route counts»).
3. Both figures every day; a stretch of `gap_warning_km` (30 km,
   discovery's) or more is marked *consider*. On the sweep: 56.5, 40.0,
   34.7, 31.1, 30.3.
4. A-20's flag goes: its sentence «A stretch whose backups hold one option
   or none is where the day turns on a service» is struck; the backup lists
   stay.

**The floors (task 3).** `_floors` (`stops/plan.py`) computes the break
minutes, the effort floor, the food minutes, the food floor and the meals
each time a day's stops are derived, and keeps them only in a warning's
`detail`, only on a day short of a floor.

**Decided:** `_floors` returns its figures always, stored in the day's
`schedule` beside `violations` where they are computed; `validate-plan`'s
`days[].load` carries them as it carries `breaks_h` and `riding_h`
(`day/figures.py`); the report reads them from the recorded validation, as
it reads the trip's table. *Short* is the warning's own test, tolerance and
rounding share included, so the report says short exactly where the warning
fires and *met* elsewhere (the latest run's day 1, 30 min against about 34,
reads met). A stored shape: in task 1's minor version or the next.

**Size** (2026-12-19, latest runs; files are compact JSON). The record for
every day, with the break minutes, the food minutes, both floors, *short*,
the meals and the stops counted: about 1.3 KB for the three days of
`20261215T133834Z-multi-day` (plan-v3 93.0 KB, its validation 9.8 KB),
0.65 KB for `20261209T160114Z-single-day` (52.7 KB, 8.1 KB). The plan grows
by it, and so does the validation, which is `validate-plan`'s response
(`report.to_dict()`): about 13% of the multi-day response, 8% of the
single-day's. Task 1 drops the stored stop additions, 6.1 and 3.7 KB, so the
plan shrinks overall. Most of the record is the names of the stops counted
for breaks; leaving those out (the stops are in the day's own list) halves
it, decided at build.

### The scoping discussion (2026-12-19)

Kept as the record behind § *Decided at the scoping review*, which answers
every point marked open here.

- **Q-1. Whether the agent's three prose passages stay optional.** Today
  three `TO WRITE` markers ask the agent for prose no document holds: why
  the plan is what it is (under the stop tables), step 8's judgement of the
  trip (under *The trip as a whole*, D-108) and what was left out (under the
  assumptions); `WRITTEN_MARKERS` and `TRIP_MARKER` in
  `constants/result.py`. In report-v3 of `20261215T133834Z-multi-day` they
  are about 450 words of 4,321. Under the edits file they become `add`
  entries, and "with no edits the report is complete" makes them optional:
  a report could reach the rider with no judgement.
  - *Optional, the skill asking for them*: no rule in code; a report without
    them is seen in the run review. The judgement is also in the chat (step
    8).
  - *Required `add`s*: `save-report` refuses or warns without them; a check
    on prose presence, which is half of the audit V2 holds (future/v2.md
    § *The audit agent*).
  - *Recommendation:* optional, the skill asking for them; procedure §9's
    *code owns* line reread with it.
  - **Owner's direction (2026-12-19), replacing the recommendation:** the
    agent is asked for this content *before* the report is generated, with
    more specific requirements (an intro of 2–3 lines, then the general
    judgement, with limits), saved to a file, and code renders it. It keeps
    the agent's text as a document of the run and the flow simpler. Read
    against the design: one input document keyed by section, naming the
    plan version, carrying the edits file's `add` (and possibly `omit`), so
    one input replaces two mechanisms. Code checks the plan version, every
    expected key present and the limits; what the prose says stays
    unchecked (V2 audit).
  - *How many sections now* (0.69.3, 2026-12-19): three always (why the
    plan is what it is; the trip's judgement, written for a single-day plan
    too since slice 10, `cli/deliverables.py`'s `trip=`; what was left out),
    a fourth on an area-level plan (*To refine with the rider*, one entry per
    area stop; no recorded run had one). Words in
    `20261215T133834Z-multi-day` report v1 → v3: why 160 → 237, judgement
    189 → 207, left out 117 → 139, about 580 in all at v3; the why grew with
    each correction. Single-day and short runs that label the why: 67–79
    words. Reports before slice 10 label none, so they are not measured.
  - *Answered:* caps from the measured figures; a missing section is no
    error, the report renders without it.
  - **More sections, each scoped to what code cannot deliver** (owner,
    2026-12-19: more may be asked for, with a better defined scope). Part of
    report-v3's why restates what code holds or will hold: «Your own stops
    are the ones with a `rider` origin» (task 3's owner of each stop), «its
    length is the model's, not yours» (the minutes' class), the nights'
    names and day 2 the longest (the day figures and overnight rows). What
    is left is decisions, trade-offs, the rider's choices and judgement. The
    candidate set, one section per kind:

    | # | Section | Scope: only what the agent knows | When | Evidence |
    |---|---|---|---|---|
    | 1 | Intro | the trip in 2–3 lines, in the rider's terms | always | owner, 2026-12-19 |
    | 2 | Decisions and trade-offs | each choice that shaped the plan and why: day count, nights, the order of stops, what the rider decided; a conflict that remains after a correction. No figure: they are in the tables | always | v3's why: «three days, not two», «day 2 is the longest on purpose» |
    | 3 | Judgement of the trip (D-108) | whether effort and stops are spread sensibly, whether the trip arrives somewhere; one proposal at most | always | v3: 207 words |
    | 4 | Considered and left out | places and options offered or found and not taken, with the reason | always | v3: 139 words |
    | 5 | To refine with the rider | per area stop, the choice put to the rider | an area-level plan | a marker today; dropped 2026-12-19, code renders it (§ *Task 4's and task 12's design*) |

  - **What a correction changed is not a section** (owner, 2026-12-19): it
    is useful when comparing plan versions, not for a plan read on its own;
    the conflict that remains goes into *Decisions and trade-offs*. Code
    already names the days a revision changed in the header (slice 10,
    D-109). § *What it would hold*'s line on D-95 (the agent's statement
    added to the summary, its evidence slice 8e task 11's comparison) is
    reread against this at the design, and D-95 with it.
  - *Questions put, answered at the review* (no note per stop; caps from
    the measured figures; prose not checked by code):
    1. **A note per stop** ("what this stop is for"), which today's why
       marker asks for. It sits close to rewording a generated entry, out of
       V1. Recommendation: left out unless the design finds a case
       *Decisions and trade-offs* cannot carry.
    2. **The limits**: a cap in words or lines per section, set from the
       measured figures above.
    3. **Whether "nothing code delivers" is testable in prose.** Code cannot
       check content; it could refuse digits and times (refer to a figure,
       never retype one), a rule to sweep over the recorded reports before it
       is built.
- **Q-2. Whether this slice builds the chat's day view.** The owner's
  finding on slice 10's closing run: a day's stops take a different form in
  almost every message (§ *A day's stops in one form*). The report's day rows
  are that form; showing them in the chat needs a command that prints them
  and a skill line that quotes it. The drafts before research are
  slice-11a.md's (*A draft of every day before research*). Its outline is
  agreed below; whether the task is this slice's is confirmed at its design
  (§ *Left to design*).
  - **Proposal, agreed in outline (owner, 2026-12-19).** One row type and
    one text layout in the core, built from whichever document a call
    makes: a proposal (`fit-stops`), an adjusted variant (`adjust-variant`),
    a plan (`save-plan`, then the report). No new command: those responses
    gain a `day_view` field, the rendered day, which the skill quotes as is
    whenever a day is shown; one JSON envelope kept, no extra call. A cell a
    stage does not hold yet reads "—", never a guess. The report's timeline
    is the same layout with the plan's full row; slice 12's HTML renders
    the row type. Slice 11a's drafts before research would use the
    proposal's view as it stands.
  - **A proposal shows no arrivals** (owner, 2026-12-19: drop the column
    rather than complicate the core). `fit-stops` prices a draft (minutes,
    detours, total against the day's room, D-68) and sets no arrival: it was
    built to answer the room, not to schedule (`cli/adjust.py`,
    `_handle_fit_stops`). Giving it arrivals was weighed and not taken. The
    clock exists apart, `arrivals.DayClock` (checked 2026-12-19): it needs
    the day's start, its stop additions, the route's legs and leg times, and
    a caller that advances it stop by stop in order (`at` before a stop,
    `passed` after, half the detour each way), as stop placement's pass does
    (`stops/placement.py`, `place_day_stops`). `fit-stops` would repeat that
    pass. The layout drops a column no row of the stage holds; arrivals
    appear from `adjust-variant` on.
  - **The research column stays in the chat's view** (owner, 2026-12-19:
    assume the terminal fits it for now). It is each stop's verdict and
    source tiers, «lead, not verified (crowd-sourced)», held only after
    research, so a proposal and a variant drop it by the column rule above.
    Revisited if a run shows the table wrapping.

### Decided at the scoping review (owner, 2026-12-19)

The answers to the 25 open items put on 2026-12-19, each standing for the
item's recommendation unless it says otherwise. Every solution is to work
for the HTML views of slice 12 with few changes (owner).

- **The agent's sections.** Each section gets a cap, measured first; the
  bigger *why* block may split in two, with a small intro. The report
  renders complete without any of them, though having them adds value.
  No note per stop. Prose is not checked by code: a sweep over the
  recorded reports shows how heavy it is in figures, and the instructions
  are tuned if it is; the V2 audit catches the rest. The planner does not
  review the rendered report in V1.
- **`omit` is dropped.** At worst code omits a section when it is not
  needed or too long.
- **D-95 is amended:** what a correction changed is not a report section;
  the conflict that remains is in *Decisions and trade-offs*. (D-95 says
  the agent states what changed, what was kept and the conflict left,
  "to the rider and in the new version's report", resting on R-06, which
  asks only to show consequences and remaining conflicts.)
- **One origin per stop** derives the owner column, the minutes' class and
  the *model recommendation* class.
- **A position stop's short name** is its kind and its settlement.
- **The day's end once; *Riding ends* a row,** dropped when it equals the
  day's end.
- **Facts per stop:** hours and entry, one line, researched stops only.
- **Break and food minutes on every day,** against the model's floor: met
  shown as information, short shown as something to consider; its style in
  *The floors' style* below.
- **The header** holds the agent's intro or nothing; paths and documents
  move to a metadata section at the end of the report.
- **The backups stay,** further down the report.
- **The maps:** a map per day beside its day plan and one of the whole
  trip; a single-day plan has the whole map only. The GPX is the source
  (the route document holds no geometry: `route/profile-*.json` is bins
  of km and elevation). Merged markers are checked by eye later.
- **The *Done when* and its evidence:** planner trials generating a
  single-day and a multi-day report, and one test run.
- **The baseline:** the latest single-day and multi-day runs; recorded
  anew or by a planner trial if needed.
- **The report's order:** header, intro, notice, the whole-trip map, the
  judgement of the trip, each day's content (its map, figures, timeline),
  *Decisions and trade-offs*, everything else, the source register, the
  metadata. *Why the plan looks like this* merges into *Decisions and
  trade-offs*. The caps start from the measured figures below and are
  reviewed after the tests.
- **Names:** the research or Wikipedia name first, then the map's; never
  filled from a settlement; a bare name shown with its category and km
  («Pałac — a palace, km 71.3, 930 m off the route»). Merge's prefetch
  already replaces a map name with the Wikipedia title (`name_from`), so the
  case left is a bare name with no page.
- **The overnight row** as proposed: a timeline row after *Riding ends*,
  its distance off the track or out and back, the places to stay mapped,
  none booked.
- **The floors' style** as proposed: a line per day beside *Riding*,
  «Food: 30 min, the model's floor 42 min — 12 min short; consider …»,
  plain text, *consider* the only mark; a level in the core, styled by HTML.
- **The register** sits just before the metadata, its structure kept. Full
  rows only for the sources the plan's places rest on, the rest summarised:
  the report does not list every retrieval, which is too much; the run's
  data holds them (owner, 2026-12-19). In `20261215T133834Z-multi-day` the
  plan cites 15 of about 101 distinct sources; 14 back a planned stop or
  the nights, one (Visit Malopolska on Dębno church) none: it backs a
  sentence of the plan's (the day 1 break moved off Dębno church, closed
  12:00–13:00), and the plan's assumptions, uncertainties and verification
  tasks are plain strings with no source ids, so no document links the two.
  - *Options weighed:* (a) full rows for the sources a planned stop or the nights cite,
    every other one summarised, Dębno's among them: no model change, a
    sentence may rest on a source the register only counts; (b) the plan's
    statements carry `source_ids`, so the sources they rest on get rows
    too: a stored change to the plan. *Recommendation:* (a) for V1; (b) beside
    the V2 audit, which reads what a sentence rests on. **Decided: (a)**
    (owner, 2026-12-19).
- **The map stays simple** (owner, 2026-12-19): the track, stops, days'
  ends and attribution on a blank ground, no real map now. A real map is
  the V2 viewer's (future/v2.md § *Planner dynamic UI*). **Labels: town names only** (owner, 2026-12-19,
  the recommendation), from discovery's settlement query the run already
  holds, for orientation on a blank ground; no fetch.
- **The catalogue is V2** (owner: not critical now): PLAN.md § V1 scope and
  future/v2.md § *The report's wording*, with what this scoping found.
- **`PlaceRef` and the stop lifecycle in one go** (owner: to simplify the
  core; it should not extend the scope much). Slice 12a's item *The stop
  lifecycle collapsed into one shape* comes here, marked moved in
  slice-12a.md (2026-12-19).
- **The chat's day view:** checked 2026-12-19, nothing built since slice
  10's run: no command prints a day's rows, and the skill fixes only the
  day's end sentence (step 10, D-39).

Measured for the caps (2026-12-19, every report since 0.34.0): the why
160–415 words, of which the larger restate code (the stops' owner, a block
on what research gave, which repeats the verdicts); the judgement 189–207
(one run); what was left out 117–325, much of it the register's and the
checklist's (not searched, weather, discovery's set-aside kinds). Two runs
added a block on what the plan does not record, one an «Artwork to watch
for» list, neither asked for. Figures in the prose: 1–13 per section,
mostly times and km the rider gave; restating code's content weighs more
than figures, so the instructions name what code writes.

Proposed caps: intro 3 lines (about 60 words); *Decisions and trade-offs*
about 200; the judgement about 150; *Considered and left out* about 150, a
list; *To refine with the rider* about 50 per area stop (dropped with
`refine`, 2026-12-19: code renders an area row whole).

### The scope questions of 2026-11-22 (RP-1 to RP-6)

Saved from the scope discussion (owner, 2026-11-22), each with its starting
point; their state after the scoping review of 2026-12-19 is the table's
last column. The starting points are hints, not decisions (owner,
2026-12-19). RP-2's starting point is built (slice 9e item 5: the checklist is the
plan's `verification_tasks`, written by code alone). X-32: a re-rank fetched
the whole prefetch again (slice 8c's run register), so one source has several
records. N-7: stops taken one after another arrive one after another (slice
8e's register), so two rows can share an arrival.

| Id | Question | Starting point | State, 2026-12-19 |
|---|---|---|---|
| RP-1 | What is a register row? | One per distinct source, with its retrieval times, over discovery, prefetch and research; failed searches apart. The plan holds only cited sources, and the three runs' 42, 40 and 47 records are 28, 29 and 32 distinct ones, a re-rank fetching again (X-32). source-records.md says one record per retrieval, so the report groups and the records stay. | decided: full rows for what stops and nights cite, the rest summarised; the records stay one per retrieval |
| RP-2 | Where do checklist items come from that code does not have? | The plan's `verification_tasks` before saving, a late one through `add`. All three reports had items the plan lacked (food and water, route access). | built (slice 9e item 5) |
| RP-3 | Which sections can be omitted? | The catalogue and the backups only. | void: `omit` dropped |
| RP-4 | What gets a catalogue card? | A planned sight, by the place's category and not the stop's kind, "not researched" shown. By `identity` alone run 2 gave two supermarket cards, and by kind run 3's fort and palace, both `rest` stops, are missed. 6 of the 10 attraction stops had an `identity`. | V2, with the catalogue |
| RP-5 | Which food gap survives omitting the backups? | Each day's longest stretch with no shop and its longest with no food, read over the route and not between stops. A-20's rule (a stretch between stops with one option or none) fails on the three runs: it flags run 2's km 0–0.3 and 64.7–71.3, and misses km 22.3–48.0 without a shop there and km 0.5–22.8 in runs 1 and 3. | decided: `survey.gaps` per day for shops and food, at discovery's distances (§ *Task 8's food gaps*) |
| RP-6 | How are after-ride stops and bare names shown? | After *Riding ends*: run 3's walk arrives 14:56 and riding ends 15:02, its detour counted as riding (D-86). A bare name with its km and its catalogue line, never completed from the stop's settlement: run 2's "Pałac" carries Kopiec, and research places it in Rzędziszowice. The shared arrival is slice 8e's N-7. | decided: *Riding ends* a row, after-ride stops after it; names as § *Decided*, never from a settlement |

### To fix before the slice closes (owner, 2026-12-21)

From the owner's reading of the regenerated reports (Done when, item 2).
Fixed before task 12's closing run.

1. **The report and its drawings leave the run's top folder** (owner,
   2026-12-21: agreed). Every other kind already has a folder; the report
   gets `report/`:

   ```text
   report/
     report-prose.json        the agent's input (was at the top)
     report-prose-v<N>.json   the prose as checked, kept by the tool
     report-v<N>.md
     report-v<N>/             the drawings that report shows
       map.svg  map-day-<d>.svg  profile.svg  profile-day-<d>.svg
   ```

   The report keeps its name, so its numbering and dedupe (D-44) are
   unchanged: only the directory is new. Its drawings share its version,
   which settles the naming: today report-v9 embeds map-v2, and the
   design's `map-v<N>-day-<d>` differs from the built
   `map-day-<d>-v<N>`. Rejected: one folder per version holding
   `report.md` (`report/v<N>/`), easier to hand on whole but a new naming
   for one kind. Old runs keep their top-level files; they are found
   through the manifest's paths. Touches `save-report` and `_write_maps`
   (cli/deliverables.py), the image links, the manifest's `derived_from`,
   the response's `maps`, `--prose`'s default path; the agent's path in
   SKILL.md step 9, procedure §9 and the trial cases; `render_svgs.py`
   (reads `*.svg` at the top level only); the replays' `--expect` pattern
   (`*/report-v*.md::*`); run-layout.md's rows; D-16's detail.
2. **«Changed since plan version X» moves to the metadata.** Low value in
   the header; it goes into *About this report*.
3. **The sections after the days are reordered:** Decisions and
   trade-offs, Preparation and verification (the checklist), Assumptions
   and open questions, Considered and left out, Backups between stops; the
   register and *About this report* stay last. Touches the section order
   in constants and document.py's `_sections`, D-16's detail.

Each changes the reports, so the scenarios' baselines are rewritten once
after all three, and the two review reports regenerated.

**As built (0.78.0, 2026-12-21).** All three, in `save-report`
(cli/deliverables.py), `report/document.py` and `constants/result.py`.

- *The folder.* The report's version is assigned first
  (`Run.next_number` in `report/`), so its drawings are written into
  `report/report-v<N>/` under it, named `map.svg`, `map-day-<d>.svg`,
  `profile.svg`, `profile-day-<d>.svg`, and linked relative to the report
  (`report-v<N>/map.svg`). The prose's stored copies go to `report/` too.
  `--prose` has no default; its help and SKILL.md step 9 name
  `report/report-prose.json`.
- *Decided while building:* the drawings are written as plain files with
  no manifest rows of their own; the report's row names them in its
  `derived_from`, as before, and `close_run`'s artifact list holds them.
  They are the report's parts and have no version of their own, so a
  `map`/`profile` row would repeat the report's. The report's own text
  names its version and time, so D-44's dedupe never fired for a report
  and the shared version changes nothing there.
- *Decided while building:* «Changed since …» is the line under the plan
  version in *About this report*.
- *Seen, not built:* a run from before 0.78.0 that gets a new report
  numbers it from 1 in `report/` while its old ones stay at the top
  (report-v9 at the top, then `report/report-v1.md`). Only a replay or
  review on an old run's copy meets it; a live run is written by one
  version.
- *Readers changed:* `render_svgs.py` renders the newest
  `report/report-v<N>/` (every one with `--all`), PNGs named
  `report-v<N>-<name>.png`; the old top-level layout is no longer read.
  `run_stats.py` counts `report/` in the report layer;
  `planner_trial.py`'s cut strips `report/report-*.md`.
  `transcript_stats.py`'s marks (`report-v`, `report-prose`) still match.
  Docs: run-layout.md's rows (an old run's top-level layout noted), D-16's
  detail (the order, the metadata, the folder), procedure §9's *Code owns*,
  README.
- *Checked:* 3248 passed, ruff clean; a test of the folder, names, links
  and rows (`test_the_reports_drawings_share_its_version_in_its_own_folder`).
  Every scenario replays with no mismatched step and every property
  passing; the baselines rewritten: only the `map` and `profile` row
  counts removed (13 files). `replay_versions.py --ref HEAD` (2ff7583)
  reports only the reports' paths (`report-v*.md` only before,
  `report/report-v*.md` only after), which hides their text, so
  multi-day and route-1-over-limit were replayed under both and their
  reports diffed: only the image links, the checklist and assumptions
  moved ahead of the backups, and «Changed since» moved to the metadata.
- *The two review reports* regenerated on fresh copies of the 2026-12-21
  review copies, with their prose files: single-day and multi-day each
  have `report/report-v1.md`, all headings in the new order, the drawings
  rendered with `render_svgs.py`.

### Done when

Decided 2026-12-19, checked in this order:

1. The unit and property tests pass, and the replays pass with only the
   expected differences (`replay_versions.py --expect`).
   **Met at 0.77.0 (2026-12-21):** 3242 passed; against 7731e8d, the last
   commit before the slice, all 14 scenarios held under both versions and
   nothing differs beyond `--expect '*/effort_model_minutes: added'` (393
   lines: task 3's floors in the schedules, the stages and the validation)
   and `--expect 'report-v*.md::*'` (3219 lines: the reports, read by the
   owner at item 2).
2. Reports and maps regenerated offline from the latest single-day and
   multi-day runs, with a prose file, are shown against their reports of
   today; the owner has read them.
   **Regenerated 2026-12-21** on scratch copies of
   `20261209T160114Z-single-day` (0.57.0) and `20261215T133834Z-multi-day`
   (0.63.5), each with a prose file written from its own records. The
   copies needed what their age asks: `duration_min` renamed `minutes`
   (task 1), the single-day merge redone (written before 0.62.5) and its
   plan validated again (its validation predates the trip's figures).
   Reading them found four defects, fixed in 0.77.1: the trip table's day
   end a minute past the day's own line (the validation rounds up for its
   limit, D-74; the table now states the schedule's `day_end_time` and the
   span between its two times); town dots and end squares painted over
   stop markers (now dots, squares, markers, names; a marker at a day's
   end stands above its square; a name moves clear of a marker); a marker
   cut at the profile's edge (kept inside); the end town unnamed on a
   profile whose last height falls metres short of the day's end (50 m
   tolerance). Left for the owner's reading: «0.0 of it to or from a
   night» in the trip table; a researched place with nothing found reading
   «No research was done for it»; the single-day plan's after-ride church
   at 14:43 before **Riding ends** at 14:45 (from its 0.57 schedule, not
   seen in the replays).
   **Met (owner, 2026-12-21):** the first two fixed by tasks 13 and 17
   (0.79.0); the church moved to slice-11a.md § *From slice 11's Done when
   item 2*.
3. The two report trial cases (`report-prose-single`,
   `report-prose-multi`) meet their labels in 3 of 3 trials, run in two
   rounds (owner, 2026-12-19, expecting problems early): one trial per case
   (`--trials 1`), fixed until both pass, then two more per case
   (`--trials 2`). A failure in the second round reopens the fix and both
   rounds. Each round needs the owner's go (live calls).
   **Closed by the owner (2026-12-21)** on four trials per case, the last,
   on the final skill and labels, meeting every label in both
   (§ *Task 12's trial cases as built*).
4. A driven multi-day run with one correction closes with a report and maps
   whose figures, timeline, register and checklist are rendered from the
   run, no figure retyped, nothing internal outside the metadata, the
   agent's sections from its prose file, and what the rider asked for in it
   or named as not served.
   **Partial (2026-12-21)** on `20261221T143734Z-multi-day-alt` (0.78.0,
   plan v3, report v2, after corrections to plan v1): figures, timeline,
   register and checklist rendered from the run, and the agent's sections
   from `report/report-prose-v2.json`. Not met: a figure retyped and stale
   in the open question (§ *From slice 11's closing run*, *A stale figure
   in the open question*); the rider's «after main evelation gains add 5min
   stop» neither served as a stop nor named as not served, only an
   assumption line (future/v2.md § *A stop serving several needs*).
   **Rechecked offline (0.79.0, 2026-12-21)** after tasks 13 to 18, on a
   scratch copy of the same run (§ *Tasks 13 to 18 as built*): the
   checklist ordered with each arrival from the schedule, the open
   question with no figure; for the owner's reading. The climb wish named
   as not served rests on the skill's step 9 line, which only a new run's
   prose shows.
   **Met (owner, 2026-12-21)** on the offline recheck; the step 9 line is
   left for slice 11a's closing run to show.

Added 2026-12-18 (owner decided `PlaceRef` stays here): the place classes and
`PlannedStop`'s join fields carry one place reference (`PlaceRef`,
`PlaceOnRoute`), the content core reads places through it, and the replays
pass with the differences expected (`replay_versions.py --expect`), the
schema's minor version bumped.

## From slice 10 (closed 2026-12-15)

What slice 10 left for this slice's renderer; both decided at the scoping
review (2026-12-19): the overnight row as a timeline row, a map per day and
one of the whole trip.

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
  went to slice 9c's task 12, then slice 12a's, and is this slice's with
  the one stop shape since 2026-12-19 (task 1): `StopAddition` keeps
  `minutes` where `PlannedStop` has `duration_min`, part of the one stop
  shape (engineering.md § *Stop and place models — the outlook*, item 1;
  `duration_min` has 44 uses in `src`, 2026-12-19). Slice 12a's design reads
  whether this slice made it. Neither `PlaceRef` nor `PlaceOnRoute` is in
  `src` (2026-12-19).
  **Decided 2026-12-18 (owner): it stays in this slice.** Built with the
  core, as a schema change and a minor version; since 2026-12-19 with the
  stop lifecycle in one shape, moved here from slice 12a (task 1).
- **A plan's days and stops printed for a run review** (seen in the review of
  `20261214T082706Z-multi-day-alt` § 7: ad-hoc Python twice): the report's
  timeline is that view, and a review reads it there rather than from a
  printer of its own.

## Appendix: rows for other slices

Rows this slice does not take, each naming the slice it would move to
(design.md rule 3). They move when the owner asks.

- **To slice 12a: the replay's differences whole** (tasks 13 to 18's build,
  2026-12-21). `replay_versions.py` cuts a changed value at about 80
  characters, in `--json` too: route-2's backup note changed at 0.79.0 and
  its whole value had to be reasoned out from the other differences. A
  `--full` (or the values whole in `--json`) would replace it. Needed once.
- **To slice 12a: a plan draft from a saved plan** (the same build). An
  offline re-save of a recorded run's plan, as *Done when* item 4's check
  did, needs the saved plan less the fields `save-plan` fills
  (`PLAN_TOOL_FIELDS`), written by hand each time. Needed once here, and at
  each offline check of a report after a change to the plan's shape.


- **To slice 11a: a draft on stdin** (owner, 2026-11-26; from the Overpass
  review). `save-plan`, `select-variant`, `adjust-variant` and the other
  commands that take a draft read it from a path, so the coordinator writes a
  file first. A stray `cat >` in that step hung route 1's save for 120 s
  (slice 9d's § 29, docs/plan/history.md; its fix is the skill's: the Write
  tool). Accepting `-` for stdin removes the file for the coordinator. Open:
  whether the run should still keep the draft as a document, since today the
  file is what a reader of the run sees. A CLI change, not a report one;
  `cli/` has no stdin handling (checked 2026-12-18).

*Why it is a slice* (the 8c measurements and the `TO WRITE` markers before
0.34.0) and *From slice 9d* (#14, closed by slice 9e's item 5) were removed
on 2026-12-19 as history; their text is at 8c0a966.
