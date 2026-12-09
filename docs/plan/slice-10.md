# Slice 10 — multi-day: stages across days, and the overnight area between them

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-16) so the commitment survives the session that made it. Its place in
the sequence is PLAN.md § Slice order's; PLAN.md § Planning the next slice
names the registers to read and the shape this file takes once it is designed.
Slice 9f prepares its design: the multi-day flow through the procedure, and
its batches restated against it (docs/plan/slice-9f.md, task 8).
Its notes were checked against 0.57.0 and grouped into batches on 2026-12-09
(§ *The notes' state on 0.57.0*); the batches are a grouping for design, not
a design.

## Why it is a slice

Every run so far planned one day. `propose-stages` splits a route into days
(D-57) and a request carries `days` and per-day start times, but no run has
proposed more than one day. `propose-stages` ends each day but the last in an
overnight area (`stages.overnight_areas`), untried in a run. Milestone 4's
*Done when* is a complete multi-day plan, and R-04 — overnight suggestions are
areas, never an accommodation offer — has been exercised by none.

**V1's bar, provisional** (owner, 2026-11-22: "for now I would say V1 should
have at least basic version that will handle selecting multi day variant and
planning stops over those days"). "Basic" is a "signal to not overcomplicate
things and get usable but limited version" (owner, 2026-11-22). What V1 holds
beyond that is PLAN.md § V1 scope (rows *Multi-day stages*, *Multi-day
research*, *Overnight area*, *Correction*, *Multi-day tests*). Its example
request is docs/vision.md § Success's exchange, with the daily limit that
exchange's correction refers to and its request does not state (from slice
9a, docs/plan/history.md).

## The notes' state on 0.57.0 (2026-12-09)

**Done: none.** `tests/scenarios/test_dry_runs.py` still holds all eight
multi-day expected failures, each one still failing on 0.57.0 (`uv run pytest
tests/scenarios/test_dry_runs.py`: 5 passed, 8 xfailed). The code each note
names is unchanged in the respect the note names:

| Note | Checked in | Still so |
| --- | --- | --- |
| MD-2 | `variants.py:172`, `stage_proposal.py:217` | the minimum day count and the finish window read `start_time_for(1)` |
| MD-5 | `checks_sources.check_overnight_is_area` | warns whenever some days lack an area, so a last day without one always warns |
| 9d, an area's source | `assemble.fill_sources` | copies the sources an area cites into the register; it doesn't fill the area's `source_ids` |
| One buffer for every day | `models/request.py` `DailyLimits.buffer_minutes` | trip-wide; no per-day override beside `start_time_overrides` |
| The rider's margin counted twice | procedure/validation.md § figures, D-60 | names the rider's minutes as theirs, but no rule forbids the same figure as deadline and buffer |
| Camping places | `constants/places.py` `overnight` | still holds `camp_site`, `caravan_site`, `alpine_hut`, `wilderness_hut` |
| The research cap with nothing spent | D-64 | unamended: every saved plan's allocation counts |
| `plan_inputs_are_current` | `run_inputs.superseded_inputs` | walks `derived_from` transitively and lists every superseded document it reaches |

**Obsolete, taken out of this file** (each kept in git at the commit before
this rewrite):

- *Its order against slices 8a and 8b.* Both closed on 2026-11-18
  (docs/plan/history.md). 8b built the settlement as a label (D-83, D-84), and
  slice 10 is next by § Slice order. The question that survives is the
  overnight area's relation to the settlement (batch C).
- *It comes after slice 9.* Slice 9 closed on 2026-11-27, and 9b, 9c, 9d and
  9e have closed too.
- *engineering.md § Multi-day, each entry read before design.* That section
  now holds only the locked boundary (MD-6, batch A). The loop track, a
  position relative to a day and time near the overnight area are in
  docs/plan/future/v2.md § *Multi-day: not in the basic version*, which agrees
  with PLAN.md § V1 scope.
- *"To sync with slice 9"* as a heading. Slice 9 is closed. Its rows are
  facts about this slice now, under MD-3 and batch E.

**Out of V1 by PLAN.md § V1 scope** ("*Not in V1* means V2"): the rest of
MD-7 and MD-8, moved to docs/plan/future/v2.md § *Multi-day: not in the basic
version* (owner, 2026-12-09, to be analysed later).

**Placed here after V1's scope was set, and not in its table** (2026-11-22).
The owner gave each of these a home here later: the camping category
(2026-11-30), the cap counted at delegation (2026-11-30), one buffer for every
day (2026-12-01), and the margin counted twice and `plan_inputs_are_current`
(2026-12-09). By § V1 scope's rule ("an issue found before V1 closes enters
only when the owner calls it critical, and is then added here"), each needs
the owner's word that it is in V1. Each is marked *V1: to confirm* below.

## Batches

Ordered so each batch builds on the ones before it: the split first, because
every multi-day figure after it is read from its days; then the day's own
time; the overnight area on those days; research per day; and the correction
and the run last, because they exercise all four. Every MD case has a
reproduction (moved from slice 9's appendix, owner, 2026-11-25, from slice 9
task 3c's dry run, `scripts/testing/dry_run.py
tests/fixtures/dry-runs/multi-day.json`): that file's cases, re-measured on
0.32.1, each a strict expected failure in `tests/scenarios/test_dry_runs.py`
(slice 9 task 3c's table maps each to its test). Each fix's *Done when* can
name its test: the fix makes it pass, and the marker comes off with it.

The MD findings (2026-11-22, before design) were made by driving the command
chain on 0.24.0, offline,
over `example/multi-day.gpx` (180.9 km): 3 days, 18 km/h, 09:00, preferred
70 km and at most 90 km, over 191 synthetic places (a guest house on two km of
every seven). There was no live discovery, no worker and no rider, so the
counts show the faults and are not figures about this route. "Feasible" means
every pair of permitted day ends was put through the proposal's own per-day
assessment (`stages._variant`). The chain itself completes: select, adjust a
break on each day, save, validate, export three files, save the report. A fix
named below is a direction, not a design.

### A. The split: days that fit the rider's stops, windows and boundaries

V1 (§ V1 scope, *Multi-day stages*): MD-1, MD-2. *Still open there:* how far
the split fix goes. MD-6 is open in the *Correction* row.

- **MD-1. The split does not see the rider's stops.** `stages._split` picks
  day ends from riding and the stop budget, and the stops are added afterwards
  (`_variant`). With two 90-min stops at km 20 and 40 and 6.5 h days, none of
  the variants complies and `select-variant` refuses, while 12 splits are
  feasible (km 43 / 106 among them). procedure §4 derives the day counts from
  the placed constraints too. On 0.32.1 it is refused one step earlier:
  `propose-stages` returns `no_variant_meets_hard_limits` where 0.24.0's
  `select-variant` refused. Test:
  `test_a_variant_meets_the_limits_where_a_split_does`.
- **MD-2. Day 1's finish window is every day's.** `propose_variants` and
  `variants.propose` (the minimum day count) read `start_time_for(1)`. With
  day 1 at 11:00 and a latest finish of 15:00 or 15:30, no 3-day variant
  complies and 4 days are offered, while 12 and 40 splits are feasible. The
  long-first split, given each day's own window, finds one in both cases.
  Test: `test_each_day_is_split_by_its_own_finish_window`.
- **MD-6. A locked day end is ignored in silence.** "Day 2 ends at km 100"
  leaves every boundary as it was (km 71 / 141), with no issue. Read through
  `resolve-stops`, it becomes a stop. procedure §4 says a locked stage end is
  a boundary each variant keeps. A correction keeps its overnight area only
  where recomputing happens to give the same split. Test:
  `test_a_locked_day_end_is_a_boundary_or_is_reported`.
  - *Replayed on 0.27.0* (2026-11-22), the line read at each km 2–179 of a
    synthetic 181 km route, 3 days at 18 km/h, first variant: no boundary
    moved and the response gained no issue. At 133 of the 178 positions the
    stop is 0 min. At 45 it takes a break's or the meal's place and minutes
    (15–36, `effort`): a town at km 107.2 becomes day 2's meal.
  - On route 1 (run `20261121T192906Z-single-day`, copied), "Day 1 ends in
    Bielawa." read as the town is an 18-min stop in place of the rest break,
    status `ok`. Only a reading left unresolved warns
    (`stage_constraint_unplaced`).
  - From docs/plan/engineering.md § *Multi-day: what to settle before it is
    built*: §3.1 reads a locked line only as a stop, and a boundary is not
    one; and since D-83 gave discovery a settlement, a town resolves as a
    position. The owner's idea (2026-11-12): read it as a stop candidate of
    category `overnight` that stands for an *area*, and let `propose-stages`
    treat a resolved one as a fixed day end. That note's tag: *expose the
    conflict in V1; honouring the day end is V2*.
  - *Meets MD-8* (V2, docs/plan/future/v2.md § *Multi-day: not in the basic
    version*, *A stop on a day's end is the next morning's*): once a locked
    town is a boundary, a rider's line about that town falls on it and moves
    to the next day.
- **Left to design** (owner, 2026-11-22):
  - *How far the split fix goes* (MD-1, MD-2): which of each day's own time
    window and the rider's fixed stops the split respects, and whether it
    searches beyond today's four strategies. Proposed, not decided: both, and
    no optimiser.
  - *Whether a locked day end, and a correction that keeps it, is inside the
    basic version* (MD-6). Not known yet. The *Done when* below and
    acceptance row 7 depend on it, and so does slice 13's RC-3 ("Slice 10
    decides. If it does not, the recording shows the conflict").

### B. Each day's own time: the buffer, the rider's margin, the overnight detour

V1: the overnight detour sits under *Multi-day stages*. The buffer items are
*V1: to confirm*.

- **The limit recheck reads a day without its overnight detour** (D-49),
  which the proposal times and limits. Moved from slice 8e's records (owner,
  2026-11-23): built and checked on single days only. 8e made the recheck
  count the stops' detours (the gap was 0.0 min on runs 1–3's six plans). The
  overnight detour is the same gap on a multi-day plan.
- **One buffer for every day** (from slice 9d, 2026-12-01; *V1: to confirm*).
  - *What happens.* Slice 9d's batch E makes a buffer the rider states a
    request field, `limits.buffer_minutes`, and lets the rider spend part of
    it on stops ("use 30 min of the buffer for stops": the buffer lowered, a
    `spare_time_taken` entry). `TripRequest.limits` is trip-wide
    (`src/gpx_to_trip/models/request.py`, `DailyLimits`), so a buffer lowered
    to spend on day 1 is lowered on every day.
  - *Case.* Slice 9d's entry 17 (slice 8e's second closing run,
    `20261123T204155Z-single-day`): «use 30min of buffers to allocate to stops
    along way», then «2 + 3», the buffer down to about 10 min. One day, so
    nothing else moved.
  - *Cost.* On a multi-day trip a decision about one day's spare time changes
    every day's contingency without the rider saying so.
  - *Fix, proposed.* A buffer per day where the rider sets one for a day, as
    `start_time_overrides` does for the start. A stated 0 is a known zero, not
    an unknown (D-74).
  - *Proposed home.* This slice (owner, 2026-12-01, from slice 9d's § Design,
    round 4, item 10: accepted while plans are one day).
- **The rider's margin counted twice** (from slice 9c's closing run,
  2026-12-09; *V1: to confirm*). Run review of `20261209T160114Z-single-day`
  (0.57.0, route 1, driven), § 2 issues 1, 2 and 7; moved here by the owner,
  2026-12-09.
  - *What happens.* The rider: «finish ~16:00 in Świdnica to catch train
    17:00, with 20min buffer», then «16:00 planned to be in Świdnica, 16:40
    plan has to end, 20min before train at 17:00». Requests v2–v5 hold
    `max_finish_time: 16:40` and `buffer_minutes: 20`. The report's assumption
    states both: «the day must end by the 17:00 train less the rider's 20
    minutes; the planner's buffer is the 20 minutes the rider stated». Plan
    v3's last stop, the old-town walk, ends 16:15. The day «ends 16:35, its
    buffer included», which leaves 45 min before the train against the
    rider's 20. The planner told the rider «only 5 min before the 16:40
    limit».
  - *Why it is here.* Slice 9c task 13 (b) took the planner's *default*
    buffer: it is stated as the rider's to change, and it is 0 before a last
    stop the rider can shorten before a fixed point. In this run the planner
    passed no `--buffer-minutes` and quoted no figure, so (b) held for the
    default. The stack came from the rider's *own* figure, used twice: once
    to derive the deadline and once as `limits.buffer_minutes`. No task's text
    covers that case. The fix is a planner behaviour (the skill or the
    procedure at §1), which a replay cannot show, so it waits for a driven run
    (owner, 2026-12-09: «9c is closing»).
  - *Related, the same run.* «16:00 planned to be in Świdnica» became
    `preferred_finish_time: 16:00`, a day-end preference, so plans v2 and v3
    warn `hard_limits_respected` (preferred finish exceeded). The plan message
    and the report then explain a conflict that isn't there: «It ends well
    past your 16:00 preferred finish … You arrive in Świdnica long before
    16:00». This is slice 9c task 13's option (a), a typed limit for the end
    of the riding, dropped 2026-12-08. It is the second run on this request
    to show it (route 1's `20261207T162340Z-single-day` was the first).
  - *Cost.* The rider loses 25 min of the time they asked for and doesn't see
    it. The «little room» message is wrong by that much.
  - *Fix, proposed.* One rule at §1: a margin the rider states before a fixed
    point is one figure. Either it derives the deadline (`max_finish_time` =
    the train less the margin) with `buffer_minutes: 0`, or the deadline is
    the fixed point and the margin is the buffer, never both. The procedure's
    buffer line and D-60's case say so. Whether (a) comes back, with the
    arrival as its own limit, is for the design, given the second run.
  - *Proposed home.* This slice, beside *One buffer for every day*: the
    per-day buffer touches the same field.
  - *Not yet exercised* (owner, 2026-12-09: «leave it to slice 10»). Slice 9c
    task 13's default path: where the rider states no buffer, the first
    proposal states the planner's figure as the rider's to change, and that
    figure is 0 before a last stop the rider can shorten before a fixed
    point. Route 1's request always states a buffer, so the closing run
    couldn't show it, and no planner trial case holds it. This slice's driven
    run (batch E) shows it with the fix above, on a request that states no
    buffer, or a planner trial cut before §4.1 does.
- **The buffer's shape** (*V1: to confirm*), moved from slice 9c § *A buffer
  per day, flat whatever the day's length* (raised 2026-11-14, from runs 1
  and 2 of slice 7e). `DEFAULT_BUFFER_H` is one flat figure a day, so a
  2-hour day and an 8-hour day get the same contingency. Slice 9c task 13
  kept it flat «until a run shows a short day hurt by it» (owner,
  2026-12-08). Still open:
  - whether a flat buffer a day is the right shape. D-68 uses the buffer as
    its threshold, so a change of shape changes when the rider is asked;
  - whether the buffer is stated only where it changes something. D-68
    states it once a day, because `finish_time` and `day_end_time` include
    it. Leaving it out needs an end time without the buffer from code (moved
    from slice 7f, 2026-11-16).

### C. The overnight area: stated as an area, with its name and source

V1 (§ V1 scope, *Overnight area*): the area's name and source, and MD-5 under
*Multi-day stages*. The camping category is *V1: to confirm*.

- **The area itself** (R-04): proposed by code from the discovery pass,
  stated as an area with what it offers, never as a property or a booking.
  *Its relation to the settlement:* an overnight area may be the settlement
  that slice 8b states a decision over. 8b built the settlement as a label
  (D-83, D-84), and docs/plan/engineering.md § *A settlement is a category*
  keeps the bound on its wording that this slice answers to. Whether the
  overnight area is a new command or a variant property of `propose-stages`
  is not decided.
- **MD-5. Warnings on a sound multi-day plan.** `overnight_is_area` warns
  that the last day has no overnight area, which by construction it never
  has. `claims_have_sources` warns for each proposed area, whose `source_ids`
  are empty unless the judgement fills them, though the discovery pass holds
  the source. Test: `test_a_sound_multi_day_plan_draws_no_overnight_warning`.
- **An overnight area's source looked up by script** (from slice 9d,
  2026-11-30; MD-5's second half, seen on a single day).
  - *What happens.* `claims_have_sources` warned that a plan's overnight area
    carried no source, and the coordinator opened the discovery register by
    script to find one, against D-94.
  - *Case.* Smoke run `20261130T115157Z` (route 1, 0.35.0, Opus at medium),
    turn 77. Plan v1 was saved and validated; `claims_have_sources` warned of
    `{"day": 1, "kind": "overnight", "name": "Świdnica"}`. The coordinator
    ran `python3 -c` over `places/sources-001.json`, put `osm-settlement-1` on
    the day judgement's overnight and saved plan v2. `save-plan` fills the
    plan's discovery and worker sources itself (`sources_filled`), but not an
    area's. Checked in the run's transcript, 2026-11-30.
  - *Cost.* One call re-reading about 150k of context, and a plan saved
    twice, for an id discovery already holds.
  - *Fix, proposed.* With MD-5: `save-plan` fills an overnight area's source
    from the discovery pass, as it fills the stops', so the judgement does
    not look it up.
  - *Proposed home.* This slice (owner, 2026-11-30, from slice 9d #36), with
    MD-5.
- **MD-7, its V1 part: the area's name.** The area reaches the plan as
  `km 70-72` and a candidate count. The proposal also holds its offset and
  the previous area. (R-04's nearby services, alternatives and trade-offs are
  V2: docs/plan/future/v2.md § *Multi-day: not in the basic version*.)
- **Overnight places that need the rider's own equipment, on request**
  (owner, 2026-11-30; *V1: to confirm*). `overnight` holds `camp_site`,
  `caravan_site`, `alpine_hut` and `wilderness_hut` beside hotels and
  hostels, searched whenever the request needs an overnight area, unnamed
  (`constants/places.py`). Proposed: a category of their own, on demand like
  `water` or `toilets`, so a rider asks for it in their own words and the
  agent names it in `preferences.extra_categories` (D-84), the field that
  already carries a request's on-demand categories. No new request field;
  the category's name joins the field's enum, and `overnight` loses those
  four tags. Its name and whether a camping trip makes it the overnight
  category rather than an addition are this slice's design.
- **Synced with slice 11** (its § *To sync with slice 10*, proposed there):
  the overnight area's row in the timeline, with its name and source (R-04);
  the map over several days, each day told apart and its end marked.

### D. Research per day

V1 (§ V1 scope, *Multi-day research*): MD-3, MD-4. *Still open there:* the
cap's figures. The cap counted at delegation and `plan_inputs_are_current` on
a single day are *V1: to confirm*.

- **MD-3. Research holds one current plan, and multi-day has one per day.**
  `save-worker-result` checks a result against the newest plan and brief, and
  `merge-research` requires only the newest plan answered (D-71). Three
  forms, one test each:
  - With three days planned and then delegated, day 1's result is refused
    (`worker_brief_mismatch`). Test:
    `test_a_day_planned_before_the_next_keeps_its_brief`.
  - With only day 3 answered, the merge passes without a warning: days 1
    and 2 were never researched and nothing says so. The check for it is the
    one slice 8e task 15 built (`research_answered`,
    `checks_run.check_research_answered`), cited here and not built again
    (Y-8, slice 9's appendix, 2026-11-22). Test:
    `test_days_never_researched_are_reported`.
  - Planned and answered strictly day by day it works, which the skill does
    not say, and `plan_inputs_are_current` then warns that the earlier days'
    briefs were revised. Test:
    `test_research_day_by_day_leaves_the_plans_inputs_current`.
  - *Workers across days at once* (owner, 2026-12-09, V2's days planned in
    parallel, its first form): where MD-3's fix lets every day's research
    plan stand together, every day's briefs go out in one message, 3 days
    by 2 topics. No new agent, and the run's writes stay serial (workers
    write to the inbox; the coordinator saves each result). Whether the fix
    takes it is decided when MD-3 is designed; docs/plan/future/v2.md
    § *Multi-day: not in the basic version*, *Days planned in parallel*.
- **MD-4. The research cap runs out on day 3** when each day delegates both
  topics: 17, 17, then 6 and 0, refused with `research_cap_exhausted` (A-17,
  D-64). Sights alone fit (12 a day), with 4 left for any replan. The cap is
  to be per day (owner, 2026-11-22), defined later; A-17 and D-64 stand until
  then. Test: `test_every_day_gets_its_research`. *Left to design* (owner,
  2026-11-22): the cap's figures, and whether a day may take what another
  left.
- **The research cap falls with nothing spent** (from slice 9d, 2026-11-30;
  *V1: to confirm*).
  - *What happens.* The research cap fell from 40 to 23 between research
    plan v1 and v2, with nothing spent: "17 of 23 retrievals allocated".
  - *Case.* Slice 8c's closing runs (1; 0.23.7, X-05). Checked 2026-11-22: as
    D-64 specifies, every saved plan's allocation counts, delegated or not,
    so the fix amends D-64.
  - *Fix, proposed.* D-64 amended: an allocation counts once it is delegated,
    not when a plan is saved. A rule, designed before it is built.
  - *Proposed home.* This slice (owner, 2026-11-30, from slice 9d #32),
    designed with the research cap per day (MD-4): both amend D-64's one
    budget, so the rule is designed once.
- **`plan_inputs_are_current` on a single day's rounds** (from slice 9c's
  closing run, 2026-12-09, issue 7 of its review; *V1: to confirm*).
  - *What happens.* Every plan of a run with more than one round warns
    `plan_inputs_are_current`, even when the plan holds the newest of each
    input. validation-001 listed 12 earlier versions («request v1/v2,
    selections v1/v2, stages v1/v2, candidates v1/v3, ranking v1/v2, merged
    v1, brief v1»). Plans v2 and v3 warned again.
  - *Cost.* The planner spent 4 calls on plan v1 checking the warning by
    hand: Python over plan-v1.json and validation-001.json, and report-v1's
    header. It then carried the warning through three versions and explained
    it to the rider each time. The planner's lesson 3 in notes.md: «the
    warning cannot be cleared inside the run».
  - *Fix, proposed.* The check compares the plan's own inputs against the
    newest version of each, and warns only where an input is not the newest.
    It does not list the run's history.
  - *Proposed home.* This slice, with MD-3: the multi-day form of the same
    check (the earlier days' briefs).
- **The research merge per day through the commands is not verified**
  (D-71, the unanswered topic's `day`): its rule is unit tested only. Moved
  from slice 8e's records (owner, 2026-11-23).

### E. The correction, the scenario and the closing run

V1 (§ V1 scope, *Correction* and *Multi-day tests*): the day-2 correction,
limited, its known issues stated, with an example request; one scenario; one
driven 3-day run. Batches A to D come before it.

- **A multi-day run** over `example/multi-day.gpx` with
  `example/request.full.json` (three dated days, start-time overrides),
  driven through `/plan-trip` to a closed run. It also shows slice 9c task
  13's default buffer path (batch B), on a request that states no buffer.
  Its session load and the harness's compactions are measured
  (`transcript_stats.py`), for slice 9f's note on what can leave the
  planner's context mid-run.
- **The multi-day scenario** (Y-8, slice 9's appendix, 2026-11-22): multi-day
  is outside slice 9's scope, so this slice adds the scenario, in the format
  of slice 9 task 1. Slice 10a takes it from this slice's closing run to
  every test level (its § *What it would hold*).
- **The day-2 correction.** Its shape depends on MD-6's decision (batch A):
  the locked day end held, or the conflict exposed. A known issue to state
  with it: a stop on a day's end is the next morning's (MD-8, V2), so a line
  asking for an evening visit in the locked town lands on day 3.
- **Not verified on multi-day**, moved from slice 8e's records (owner,
  2026-11-23: built and checked on single days only):
  - the stated-minutes rule (D-85, D-90 as amended): no multi-day replay;
  - a re-plan compared with the last saved plan (D-89): no multi-day
    comparison.
- **Synced with slice 11** (its § *To sync with slice 10*, proposed there):
  after a correction, §9's round, restaged days and inherited research.

## Not decided

- **Its *Done when***, which needs a request-level outcome (PLAN.md
  § Planning the next slice): at least, the rider's locked boundary is in the
  plan or named as not served.
- **The scope of the items marked *V1: to confirm***: § *The notes' state on
  0.57.0*.
- **The design questions left to this slice** (owner, 2026-11-22), each under
  its batch: how far the split fix goes and whether a locked day end holds
  (A); the buffer's shape (B); a new command or a variant property for the
  overnight area, and the camping category's name and role (C); the cap's
  figures and whether a day may take what another left (D).
