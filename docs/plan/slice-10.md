# Slice 10 — multi-day: stages across days, and the overnight area between them

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-16) so the commitment survives the session that made it. Its place in
the sequence is PLAN.md § Slice order's; PLAN.md § Planning the next slice
names the registers to read and the shape this file takes once it is designed.

## Why it is a slice

Every run so far planned one day. `propose-stages` splits a route into days
(D-57) and a request carries `days` and per-day start times, but no run has
proposed more than one day. `propose-stages` ends each day but the last in an
overnight area (`stages.overnight_areas`), untried in a run. Milestone 4's
*Done when* is a complete multi-day plan, and R-04 — overnight suggestions are
areas, never an accommodation offer — has been exercised by none.

## What it would hold

- **A multi-day run** over `example/multi-day.gpx` with
  `example/request.full.json` (three dated days, start-time overrides), driven
  through `/plan-trip` to a closed run.
- **An overnight area between days** (R-04): proposed by code from the
  discovery pass, stated as an area with what it offers, never as a property
  or a booking. Its relation to slice 8b's settlement category is to be
  settled first: an overnight area may be the settlement that slice states a
  decision over.
- **What docs/plan/engineering.md § *Multi-day: what to settle before it is
  built* lists**, each entry read before design: a loop track giving a place
  two positions, a position the rider gives relative to a day, a locked
  boundary (*day 2 ends in Nowy Sącz*), and time near the overnight area.
- **The buffer's shape across days**, if slice 8 has not settled it:
  docs/plan/slice-9c.md § *A buffer per day, flat whatever the day's
  length* (slice 9c's task 13).

## Multi-day blockers found before design (2026-11-22)

**V1's bar, provisional** (owner, 2026-11-22: "for now I would say V1 should
have at least basic version that will handle selecting multi day variant and
planning stops over those days"). "Basic" is a "signal to not overcomplicate
things and get usable but limited version" (owner, 2026-11-22). What V1 holds
beyond that is PLAN.md § V1 scope. Its example request is docs/vision.md
§ Success's exchange, with the daily limit that exchange's correction refers
to and its request does not state (from slice 9a, docs/plan/history.md).

Found by driving the command chain on 0.24.0, offline, over
`example/multi-day.gpx` (180.9 km): 3 days, 18 km/h, 09:00, preferred 70 km and
at most 90 km, over 191 synthetic places (a guest house on two km of every
seven). No live discovery, no worker and no rider, so the counts show the
faults and are not figures about this route. "Feasible" is every pair of
permitted day ends put through the proposal's own per-day assessment
(`stages._variant`). The chain itself completes: select, adjust a break on each
day, save, validate, export three files, save the report. A fix named below is
a direction, not a design.

### In the way of that bar

- **MD-1. The split does not see the rider's stops.** `stages._split` picks
  day ends from riding and the stop budget, and the stops are added afterwards
  (`_variant`). With two 90-min stops at km 20 and 40 and 6.5 h days, none of
  the variants complies and `select-variant` refuses, while 12 splits are
  feasible (km 43 / 106 among them). procedure §4 derives the day counts from
  the placed constraints too.
- **MD-2. Day 1's finish window is every day's.** `propose_variants` and
  `variants.propose` (the minimum day count) read `start_time_for(1)`. With
  day 1 at 11:00 and a latest finish of 15:00 or 15:30, no 3-day variant
  complies and 4 days are offered, while 12 and 40 splits are feasible. The
  long-first split given each day's own window finds one in both cases.
- **MD-3. Research holds one current plan, and multi-day has one per day.**
  `save-worker-result` checks a result against the newest plan and brief, and
  `merge-research` requires only the newest plan answered (D-71).
  - With three days planned and then delegated, day 1's result is refused
    (`worker_brief_mismatch`).
  - With only day 3 answered, the merge passes without a warning: days 1 and 2
    were never researched and nothing says so.
  - Planned and answered strictly day by day it works, which the skill does
    not say, and `plan_inputs_are_current` then warns that the earlier days'
    briefs were revised.
- **MD-4. The research cap runs out on day 3** when each day delegates both
  topics: 17, 17, then 6 and 0, refused with `research_cap_exhausted` (A-17,
  D-64). Sights alone fit (12 a day), with 4 left for any replan. The cap
  is to be per day (owner, 2026-11-22), defined later; A-17 and D-64 stand
  until then.

### Warnings on a sound multi-day plan

- **MD-5.** `overnight_is_area` warns that the last day has no overnight area,
  which by construction it never has. `claims_have_sources` warns for each
  proposed area, whose `source_ids` are empty unless the judgement fills them,
  though the discovery pass holds the source.

### Beside that bar, to triage

- **MD-6. A locked day end is ignored in silence.** "Day 2 ends at km 100"
  leaves every boundary as it was (km 71 / 141), with no issue. Read through
  `resolve-stops`, it becomes a stop. procedure §4 says a
  locked stage end is a boundary each variant keeps. A correction keeps its
  overnight area only where recomputing happens to give the same split.
  - *Replayed on 0.27.0* (2026-11-22), the line read at each km 2–179 of a
    synthetic 181 km route, 3 days at 18 km/h, first variant: no boundary
    moved and the response gained no issue. At 133 of the 178 positions the
    stop is 0 min. At 45 it takes a break's or the meal's place and minutes
    (15–36, `effort`): a town at km 107.2 becomes day 2's meal.
  - On route 1 (run `20261121T192906Z-single-day`, copied), "Day 1 ends in
    Bielawa." read as the town is an 18-min stop in place of the rest break,
    status `ok`. Only a reading left unresolved warns
    (`stage_constraint_unplaced`).
- **MD-7. The area reaches the plan as `km 70-72` and a candidate count.** The
  proposal also holds its offset and the previous area. R-04's nearby
  services, alternatives and trade-offs are left to the agent's prose, and no
  check reads them.
- **MD-8. A stop on a day's end is the next morning's** (`stages._additions`):
  at km 71, the boundary, a visit starts day 2. An evening visit in the
  overnight town cannot be expressed.

## To sync with slice 9 (2026-11-22)

Moved from slice 9's appendix (owner, 2026-11-22). Proposed, not decided.

- **Y-8. One check, and the scenario is this slice's.** MD-3's unanswered day
  is caught by the check slice 8e task 15 builds, cited here and not built
  again. Multi-day is outside slice 9's scope, so this slice adds the
  scenario, in the format of slice 9 task 1.

Moved from slice 9's appendix (owner, 2026-11-25): from slice 9 task 3c's
dry run, `scripts/testing/dry_run.py tests/fixtures/dry-runs/multi-day.json`.
Proposed, not decided.

- **MD-1 to MD-6 have a reproduction**: `multi-day.json`'s cases,
  re-measured on 0.32.1, each a strict expected failure in
  `tests/scenarios/test_dry_runs.py` (slice 9 task 3c's table maps each to its
  test). Each fix's *Done when*
  can name its test: the fix makes it pass, and the marker comes off with it.
- **MD-1 is now refused one step earlier**: `propose-stages` returns
  `no_variant_meets_hard_limits` where 0.24.0's `select-variant` refused.
- **MD-3 has three forms**, one test each: a day planned before the next is
  refused its results; a day never researched goes unsaid; day by day,
  `plan_inputs_are_current` warns of the earlier days' briefs.

## Carried from slice 8e (2026-11-23)

Moved from slice 8e's records (owner, 2026-11-23): built and checked on single
days only.

- **The limit recheck reads a day without its overnight detour** (D-49), which
  the proposal times and limits. 8e made the recheck count the stops'
  detours (the gap 0.0 min on runs 1–3's six plans); the overnight detour is
  the same gap on a multi-day plan.
- **Not verified on multi-day:**
  - the stated-minutes rule (D-85, D-90 as amended): no multi-day replay;
  - a re-plan compared with the last saved plan (D-89): no multi-day
    comparison;
  - the research merge per day through the commands (D-71, the unanswered
    topic's `day`): its rule is unit tested only.

## From the owner (2026-11-30)

- **Overnight places that need the rider's own equipment, on request.**
  `overnight` holds `camp_site`, `caravan_site`, `alpine_hut` and
  `wilderness_hut` beside hotels and hostels, searched whenever the request
  needs an overnight area, unnamed (`constants/places.py`).
  Proposed: a category of their own, on demand like `water` or `toilets`, so
  a rider asks for it in their own words and the agent names it in
  `preferences.extra_categories` (D-84), the field that already carries a
  request's on-demand categories. No new request field; the category's name
  joins the field's enum, and `overnight` loses those four tags. Its name
  and whether a camping trip makes it the overnight category rather than an
  addition are this slice's design.

## From slice 9d (2026-11-30)

### The research cap falls with nothing spent

- **What happens.** The research cap fell from 40 to 23 between research
  plan v1 and v2, with nothing spent: "17 of 23 retrievals allocated".
- **Case.** Slice 8c's closing runs (1; 0.23.7, X-05). Checked 2026-11-22:
  as D-64 specifies, every saved plan's allocation counts, delegated or
  not, so the fix amends D-64.
- **Fix, proposed.** D-64 amended: an allocation counts once it is
  delegated, not when a plan is saved. A rule, designed before it is built.
- **Proposed home.** This slice (owner, 2026-11-30, from slice 9d #32),
  designed with the research cap per day (MD-4, below under *Not decided*):
  both amend D-64's one budget, so the rule is designed once.

### An overnight area's source looked up by script

- **What happens.** `claims_have_sources` warned that a plan's overnight
  area carried no source, and the coordinator opened the discovery register
  by script to find one, against D-94. MD-5's case (a proposed area's
  `source_ids` are empty unless the judgement fills them, though the
  discovery pass holds the source), seen on a single day.
- **Case.** Smoke run `20261130T115157Z` (route 1, 0.35.0, Opus at medium),
  turn 77. Plan v1 was saved and validated; `claims_have_sources` warned of
  `{"day": 1, "kind": "overnight", "name": "Świdnica"}`. The coordinator ran
  `python3 -c` over `places/sources-001.json`, put `osm-settlement-1` on the
  day judgement's overnight and saved plan v2. `save-plan` fills the plan's
  discovery and worker sources itself (`sources_filled`), but not an area's.
  Checked in the run's transcript, 2026-11-30.
- **Cost.** One call re-reading about 150k of context, and a plan saved
  twice, for an id discovery already holds.
- **Fix, proposed.** With MD-5: `save-plan` fills an overnight area's source
  from the discovery pass, as it fills the stops', so the judgement does not
  look it up.
- **Proposed home.** This slice (owner, 2026-11-30, from slice 9d #36),
  with MD-5.

## From slice 9d (2026-12-01)

### One buffer for every day

- **What happens.** Slice 9d's batch E makes a buffer the rider states a
  request field, `limits.buffer_minutes`, and lets the rider spend part of
  it on stops ("use 30 min of the buffer for stops": the buffer lowered, a
  `spare_time_taken` entry). `TripRequest.limits` is trip-wide
  (`src/gpx_to_trip/models/request.py`, `DailyLimits`), so a buffer lowered
  to spend on day 1 is lowered on every day.
- **Case.** Slice 9d's entry 17 (slice 8e's second closing run,
  `20261123T204155Z-single-day`): «use 30min of buffers to allocate to stops
  along way», then «2 + 3», the buffer down to about 10 min. One day, so
  nothing else moved.
- **Cost.** On a multi-day trip a decision about one day's spare time
  changes every day's contingency without the rider saying so.
- **Fix, proposed.** A buffer per day where the rider sets one for a day,
  as `start_time_overrides` does for the start. A stated 0 is a known zero, not an unknown (D-74).
- **Proposed home.** This slice (owner, 2026-12-01, from slice 9d's
  § Design, round 4, item 10: accepted while plans are one day).

## From slice 9c's closing run (2026-12-09)

Run review of `20261209T160114Z-single-day` (0.57.0, route 1, driven), § 2
issues 1, 2 and 7; moved here by the owner, 2026-12-09.

### The rider's margin counted twice

- **What happens.** The rider: «finish ~16:00 in Świdnica to catch train
  17:00, with 20min buffer», then «16:00 planned to be in Świdnica, 16:40
  plan has to end, 20min before train at 17:00». Requests v2–v5 hold
  `max_finish_time: 16:40` and `buffer_minutes: 20`. The report's assumption
  states both: «the day must end by the 17:00 train less the rider's 20
  minutes; the planner's buffer is the 20 minutes the rider stated». Plan
  v3's last stop, the old-town walk, ends 16:15. The day «ends 16:35, its
  buffer included», which leaves 45 min before the train against the
  rider's 20. The planner told the rider «only 5 min before the 16:40
  limit».
- **Why it is here.** Slice 9c task 13 (b) took the planner's *default*
  buffer: it is stated as the rider's to change, and it is 0 before a last
  stop the rider can shorten before a fixed point. In this run the planner
  passed no `--buffer-minutes` and quoted no figure, so (b) held for the
  default. The stack came from the rider's *own* figure, used twice: once to
  derive the deadline and once as `limits.buffer_minutes`. No task's text
  covers that case. The fix is a planner behaviour (the skill or the
  procedure at §1), which a replay cannot show, so it waits for a driven run
  (owner, 2026-12-09: «9c is closing»).
- **Related, the same run.** «16:00 planned to be in Świdnica» became
  `preferred_finish_time: 16:00`, a day-end preference, so plans v2 and v3
  warn `hard_limits_respected` (preferred finish exceeded). The plan message
  and the report then explain a conflict that isn't there: «It ends well
  past your 16:00 preferred finish … You arrive in Świdnica long before
  16:00». This is slice 9c task 13's option (a), a typed limit for the end
  of the riding, dropped 2026-12-08. It is the second run on this request to
  show it (route 1's `20261207T162340Z-single-day` was the first).
- **Cost.** The rider loses 25 min of the time they asked for and doesn't
  see it. The «little room» message is wrong by that much.
- **Fix, proposed.** One rule at §1: a margin the rider states before a
  fixed point is one figure. Either it derives the deadline
  (`max_finish_time` = the train less the margin) with `buffer_minutes: 0`,
  or the deadline is the fixed point and the margin is the buffer, never
  both. The procedure's buffer line and D-60's case say so. Whether (a)
  comes back, with the arrival as its own limit, is for the design, given
  the second run.
- **Proposed home.** This slice, beside § *One buffer for every day*: the
  per-day buffer touches the same field.
- **Not yet exercised** (owner, 2026-12-09: «leave it to slice 10»). Slice
  9c task 13's default path: where the rider states no buffer, the first
  proposal states the planner's figure as the rider's to change, and that
  figure is 0 before a last stop the rider can shorten before a fixed point.
  Route 1's request always states a buffer, so the closing run couldn't show
  it, and no planner trial case holds it. This slice's driven run shows it
  with the fix above, on a request that states no buffer, or a planner trial
  cut before §4.1 does.
- **The buffer's shape**, moved from slice 9c § *A buffer per day, flat
  whatever the day's length* (raised 2026-11-14, from runs 1 and 2 of slice
  7e). `DEFAULT_BUFFER_H` is one flat figure a day, so a 2-hour day and an
  8-hour day get the same contingency. Slice 9c task 13 kept it flat «until
  a run shows a short day hurt by it» (owner, 2026-12-08). Still open:
  - whether a flat buffer a day is the right shape. D-68 uses the buffer as
    its threshold, so a change of shape changes when the rider is asked;
  - whether the buffer is stated only where it changes something. D-68
    states it once a day, because `finish_time` and `day_end_time` include
    it. Leaving it out needs an end time without the buffer from code
    (moved from slice 7f, 2026-11-16).

### `plan_inputs_are_current` on a single day's rounds

- **What happens.** Every plan of a run with more than one round warns
  `plan_inputs_are_current`, even when the plan holds the newest of each
  input. validation-001 listed 12 earlier versions («request v1/v2,
  selections v1/v2, stages v1/v2, candidates v1/v3, ranking v1/v2, merged
  v1, brief v1»). Plans v2 and v3 warned again.
- **Cost.** The planner spent 4 calls on plan v1 checking the warning by
  hand: Python over plan-v1.json and validation-001.json, and report-v1's
  header. It then carried the warning through three versions and explained
  it to the rider each time. The planner's lesson 3 in notes.md: «the
  warning cannot be cleared inside the run».
- **Fix, proposed.** The check compares the plan's own inputs against the
  newest version of each, and warns only where an input is not the newest.
  It does not list the run's history.
- **Proposed home.** This slice, with MD-3: the multi-day form of the same
  check (the earlier days' briefs).

## Not decided

Its order against slices 8a and 8b — the settlement work in 8b is the
likeliest prerequisite. It comes after slice 9, whose single-day regression
coverage it builds against (owner, 2026-11-16). Whether the overnight area is a new command or a
variant property of `propose-stages`. Its *Done when*, which needs a
request-level outcome (PLAN.md § Planning the next slice): at least, the
rider's locked boundary is in the plan or named as not served.

Left to this slice's design (owner, 2026-11-22):

- **How far the split fix goes** (MD-1, MD-2): which of each day's own time
  window and the rider's fixed stops the split respects, and whether it
  searches beyond today's four strategies. Proposed, not decided: both, and no
  optimiser.
- **Whether a locked day end, and a correction that keeps it, is inside the
  basic version** (MD-6). Not known yet. The *Done when* above and acceptance
  row 7 depend on it.
- **The research cap per day** (MD-4): its figures, and whether a day may take
  what another left.
