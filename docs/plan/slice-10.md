# Slice 10 — multi-day: stages across days, and the overnight area between them

**Status: in progress (2026-12-14). Batch A is built (0.60.2–0.61.0),
batch B (0.61.1–0.62.0), batch C (0.62.1–0.62.2), the small chunk after the
second run (0.62.3, `2cf7d95`) and batch D (0.62.4–0.63.0); each batch
records its own state below.**

**To pick up:** batch E designed and decided (2026-12-14, § E *Design*);
0.63.1 to 0.63.5 built (§7's figures, what a correction reached, what a
stop's research was done for, the failure path, a night named by a place);
the closing run done and reviewed (2026-12-15, § E *The runs*); its four
fixes built (0.63.6, § *From the closing run*); the multi-day scenario
built (§ E item 7), its fixture waiting for the owner's approval before its
first commit; next is the close (item 8). Batch D is built; its cap per day and a plan reading its
own day's ranking (0.62.4), the one store (0.62.5), scope (0.62.6),
schedules (0.62.7 to 0.62.9, the worker trials run) and the skill's day
loop (0.63.0) are built: batch D is done but for what the closing run
measures. Next is batch E. Further worker trials wait for the slice's end
(§ E *The runs*).
The commitment dates from 2026-11-16; its place in the sequence is PLAN.md
§ Slice order's. Slice 9f (2026-12-09 to 2026-12-11) walked the multi-day
flow through the procedure, wrote its rules (D-103 to D-109)
and drew the skill's target; what this slice needs of that work is copied
here, so nothing below rests on 9f's file. The notes were checked against
0.57.0 on 2026-12-09 and restated against the rules on 2026-12-11.
Design started 2026-12-11: the owner's decisions are written into each batch,
batch 0 added, and the stored shapes the design changes are listed in
§ *Stored shapes, shown before they are built*.

## Why it is a slice

Every run so far planned one day. `propose-stages` splits a route into days
(D-57) and a request carries `days` and per-day start times, but no run has
proposed more than one day. `propose-stages` ends each day but the last in an
overnight area (`stages.overnight_areas`), untried in a run. Milestone 4's
*Done when* is a complete multi-day plan, and R-04 — overnight suggestions are
areas, never an accommodation offer — has been exercised by none.

**V1's bar** (owner, 2026-11-22: "for now I would say V1 should have at least
basic version that will handle selecting multi day variant and planning stops
over those days"). "Basic" is a "signal to not overcomplicate things and get
usable but limited version". What V1 holds beyond that is PLAN.md § V1 scope
(rows *Multi-day stages*, *Multi-day research*, *Overnight area*,
*Correction*, *Multi-day tests*); the rules below move two of its lines, so
the table is to be synced (§ *To sync with other slices*).

## What is decided before design

The procedure (docs/trip-planning/procedure/) holds the rules; each is a
specification entry marked *Not built yet (2026-12-11)*, whose marker comes
off when this slice builds it. The skill does not describe them yet, on
purpose: SKILL.md's multi-day text is written here, with the code it calls.

| Rule | In short |
| --- | --- |
| D-103 | The rider pins the split by its overnight areas, each night a locked line in their words; no step moves a pinned end, and one that would puts it to the rider; a change §7 or §8 finds is proposed, never applied; a change after the pin keeps the pins and reaches what its kind reaches; a stated day count is a lock, its firmness the rider's words |
| D-104 | The outline is built from the overnight areas: a starting split from the limits, per night one or two other areas within reach with their facts, one recommended; with no count stated, a line per permitted count first |
| D-105 | A limit stated for a day overrides the trip's on that day, as the start time does; a request with none reads as today |
| D-106 | The days are worked through in order (each day's two rounds, then its research); every day's cut, order and prefetch run once the split is pinned; an answer worded for the trip covers every day it fits; the grouping of messages is the harness's |
| D-107 | A stop in the area a day ends in is that day's evening, the next morning only where the rider says so |
| D-108 | §7 is code's figures across the days and the planner's judgement, run beside §8, shown with the plan; on one day too |
| D-109 | Research is one store for the trip, keyed by place and read by each day through its span; a place near a night researched once; a date-bound claim says its date or its schedule; findings for different dates not compared; a re-check of one date V2's (2026-12-14) |

Entries amended by them, each with a line "amended by D-x, not built yet" to
remove when the code is built and the entry rewritten: D-57 and D-59 (the
variants, the choice: D-103, D-104), D-64 (one budget: D-106's cap per day),
D-71 (the merge's refusal: D-109), D-76 (contradictions across dates:
D-109; the re-check is V2's, 2026-12-14).

**The drawings.** docs/development/workflow/procedure.md § *Over several days*
(the overview, where a pinned day end would move, what waits on each answer)
and skill.md § *Over several days: the target* (what the skill would run,
three days' messages, what it may shape, and gaps G1–G12, which the notes
below carry).

**Decided in the walk, not rules:**

- *The messages, a starting form to measure.* Over three days a day's
  services research runs while the rider answers the next day's first round,
  and what a day's research found joins the next day's second round: twelve
  answers before the plan become nine, and the rider waits on a worker only
  after the last day's second round. Whether this confuses the rider is
  measured on the first runs (batch E).
- *The day-2 correction* (docs/vision.md § Success): read back once
  ("keeping your nights at …; day 2 starts at 10:00; adding the castle to
  day 2"); day 2 alone recomputed under the pins; a stop it loses asked
  before the selection (D-89); the attraction researched as the rider's
  (D-67); a limit it breaks offered the ways out inside the day, moving the
  night the rider kept offered last and said so; the new plan says day 2
  changed and days 1 and 3 did not. Two to four messages.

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
| A day's own limits | `models/request.py` `DailyLimits` | trip-wide; no per-day override beside `start_time_overrides` |
| The rider's margin counted twice | procedure/validation.md § figures, D-60 | names the rider's minutes as theirs, but no rule forbids the same figure as deadline and buffer |
| Camping places | `constants/places.py` `overnight` | still holds `camp_site`, `caravan_site`, `alpine_hut`, `wilderness_hut` |
| The research cap with nothing spent | D-64 | unamended: every saved plan's allocation counts |
| `plan_inputs_are_current` | `run_inputs.superseded_inputs` | walks `derived_from` transitively and lists every superseded document it reaches |

**Out of V1 by PLAN.md § V1 scope** ("*Not in V1* means V2"): the rest of
MD-7 and MD-8, in docs/plan/future/v2.md § *Multi-day: not in the basic
version*, except MD-8's evening half, which D-107 brings into V1 (batch B).

**Placed here after V1's scope was set, and not in its table** (2026-11-22):
each needed the owner's word that it is in V1 (§ V1 scope: "an issue found
before V1 closes enters only when the owner calls it critical"). Answered
2026-12-11: the rider's margin counted twice, the cap counted at delegation
and `plan_inputs_are_current` are in V1; the camping category is V2; the
buffer stays flat in V1, its shape reviewed in V2. A day's own limits, first among
them as "one buffer for every day", was decided by D-105.

## Batches

Ordered so each batch builds on the ones before it: three single-day fixes
first, which depend on no multi-day work and clear noise out of the first
multi-day runs (batch 0, owner, 2026-12-11); the split and the pin
next, because every multi-day figure after it is read from its days; then
each day's own time; the overnight area on those days; research per day; and
the trip's review, the correction and the runs last, because they exercise
all four. The skill's text for each rule is written in the batch that builds
its code (§ *The skill, rule by rule*).

Every MD case has a reproduction (from slice 9 task 3c's dry run,
`scripts/testing/dry_run.py tests/fixtures/dry-runs/multi-day.json`), each a
strict expected failure in `tests/scenarios/test_dry_runs.py`; a fix's
*Done when* names its test, and the marker comes off with it. The MD findings
(2026-11-22) were made by driving the command chain on 0.24.0, offline, over
`example/multi-day.gpx` (180.9 km): 3 days, 18 km/h, 09:00, preferred 70 km
and at most 90 km, over 191 synthetic places (a guest house on two km of every
seven). "Feasible" means every pair of permitted day ends was put through the
proposal's own per-day assessment (`stages._variant`). A fix named below is a
direction, not a design.

The three tests proposed below without a reproduction
(`test_no_day_ends_where_it_starts`,
`test_a_day_merges_while_another_day_is_researched`,
`test_query_research_reads_a_days_span`) are added as strict expected
failures at the slice's start, as the MD cases are (2026-12-11).

### 0. Single-day fixes first

V1 (owner, 2026-12-11), each a local fix with one test. Moved here from
batches B and D (2026-12-11).

- **The rider's margin counted twice** (from slice 9c's closing run,
  2026-12-09). Run review of `20261209T160114Z-single-day`
  (0.57.0, route 1, driven), § 2 issues 1, 2 and 7.
  - *What happens.* The rider: «finish ~16:00 in Świdnica to catch train
    17:00, with 20min buffer», then «16:00 planned to be in Świdnica, 16:40
    plan has to end, 20min before train at 17:00». Requests v2–v5 hold
    `max_finish_time: 16:40` and `buffer_minutes: 20`. Plan v3's day «ends
    16:35, its buffer included», which leaves 45 min before the train against
    the rider's 20; the planner told the rider «only 5 min before the 16:40
    limit».
  - *Why here.* The stack came from the rider's own figure used twice: to
    derive the deadline and as `limits.buffer_minutes`. A planner behaviour
    (the skill or the procedure at §1), which a replay cannot show.
  - *Related, the same run.* «16:00 planned to be in Świdnica» became
    `preferred_finish_time: 16:00`, so plans v2 and v3 warn
    `hard_limits_respected` and the plan message explains a conflict that
    isn't there.
  - *Cost.* The rider loses 25 min of the time they asked for and doesn't see
    it.
  - *Fix* (owner, 2026-12-11, after the smoke run below): a margin the
    rider states before a fixed point is their buffer; the deadline is the
    fixed point, less only real time after the ride, never lowered by the
    margin. Built first as the deadline less the margin with a buffer of 0,
    which the owner rejected: «when I set buffer 20min it should set buffer
    to 20min, hard deadline 17:00 with 20min buffer gives 16:40». Slice 9c
    task 13's option (a), a typed limit for the end of the riding, does not
    come back.
  - *Not yet exercised.* Slice 9c task 13's default path (the planner's
    buffer stated as the rider's to change, 0 before a last stop the rider
    can shorten before a fixed point): the closing run shows it on a request
    that states no buffer (batch E).
  - *Done when:* the skill and procedure §1 state the rule; a rider's margin
    before a fixed point is recorded once, as the buffer beside the fixed
    point, in a smoke or driven run (a planner behaviour: no replay shows
    it).
- **The research cap falls with nothing spent** (from slice 9d, 2026-11-30).
  The cap fell from 40 to 23 between research plan v1 and v2, nothing spent
  (slice 8c's closing runs, X-05; again in `20261120T075846Z` and
  `20261121T181202Z`, whose second plans were the only ones delegated): every
  saved plan's allocation counts. *Fix:* an allocation counts once it is
  delegated. Amends D-64, beside MD-4's cap per day (batch D).
  *Done when:* a second plan saved after a first that delegated nothing gets
  the full cap (a test), and a replay of `20261121T181202Z`'s plans gives
  plan 2 a cap of 40.
- **`plan_inputs_are_current` on a single day's rounds** (from slice 9c's
  closing run, 2026-12-09, issue 7). Every plan of a run with more than one
  round warns, even holding the newest of each input (validation-001 listed
  12 earlier versions); the planner spent 4 calls checking it by hand and
  explained it to the rider three times. The stale documents come in
  through the research chain (research plan v1 built on request v2).
  *Fix:* compare the plan's own inputs against the newest of each; warn only
  where one is not the newest. Amends D-56 (validation.md), which walks
  `derived_from` transitively. With MD-3 (batch D), its multi-day form.
  - *Beside V3.* docs/plan/future/v3.md § *Stops added after research*
    holds the broader rule (the check names the plan's stops research does
    not cover) and says «Until then the check stays as it is». The narrow
    fix is V1, the coverage rule stays V3 (owner, 2026-12-11): § *To sync*.
  - *Done when:* a plan whose own inputs are each the newest passes (a
    test), one with an older request version still warns naming it, and a
    replay of `20261209T160114Z`'s plans warns only where a plan's own input
    is not the newest.
- **A result checked against the plan it answers** (MD-3's first form,
  moved from batch D by the owner, 2026-12-11, after smoke run 1).
  `save-worker-result` read every result against the newest plan. In smoke
  run 1 the sights worker was delegated under plan 1, the services planned as
  plan 2 while it ran, and its result was refused (`worker_brief_mismatch`);
  the planner saved plan 3 and edited the result to name brief v2, nulling a
  publisher. *Fix:* the result is read against the brief it names while that
  brief stands (until a later plan for the same day briefs its worker again),
  and that brief's plan. Amends D-79a, and D-64's *quota counts* bullet to the
  same day. *Done when:* the smoke sequence saves (a test), and
  `test_a_day_planned_before_the_next_keeps_its_brief` passes, its marker off.

**Built 2026-12-11** (uncommitted):

- *The margin:* D-74's bullet *A margin the rider keeps before a fixed point
  is their buffer*, procedure §1's time-frame paragraph and the skill's
  `derived` example; `route-1-baseline`'s brief and two labels.
  - *Smoke run 1* (2026-12-11, 0.59.0, the first form, the deadline less the
    margin): the planner recorded 16:40 (17:00 less 20 min to the station)
    with a buffer of 0; the rider model answered «Buffer 0 is wrong, so
    please set it to 20 min» (v2: 16:40 and 20, counted once); then the
    planner offered «If you meant to be at the station at 16:40, so the
    limit should be 16:20 … The plan doesn't change either way», the rider
    agreed (v3: 16:20 and 20, counted twice), and the day ended 16:19 with
    the Świdnica walk cut to 44 min. The rule rewritten to the buffer form.
- *The cap:* `worker_review.allocated_by` reads the run's worker results and
  the workers the plan being saved briefs; D-64's bullet *An earlier topic's
  quota counts once it may be spent*. Code sees no delegation, so "counted
  at delegation" is built as its two traces: a result answering the topic,
  and a later brief for its worker (decided while building). Known limit, in
  D-64: a worker still running when its brief is replaced spends what
  nothing counts; in no recorded run. Tests: the CLI cap tests in
  `tests/cli/test_cli_plan.py`, two added (a topic briefed again before any
  result; a topic not delegated), three given the answered result their
  premise needs. Replayed read-only on the recorded second plans: caps
  40 / 40 / 23 against the recorded 23 / 23 / 23 (`20261121T181202Z`,
  `20261120T075846Z`, `20261209T160114Z`).
- *The check:* `run_inputs.superseded_inputs` reads the plan's own inputs
  only; D-56 rewritten. Stale candidates under a current request are already
  `save-plan`'s refusal (`plan_inputs_disagree`), so the narrowing loses
  none. Replayed on `20261209T160114Z`: plan v3 current (it had listed 17
  earlier versions). MD-3's third form (`test_research_day_by_day_leaves_the_plans_inputs_current`)
  passes: its marker is off.
- *Expectations updated* (a reviewed change, testing fixtures.md): every
  route-1 scenario's recorded `validate-plan` steps went from `warning` to
  `ok`, 22 of 22 checks passing, in five `script.json` files (the variants
  share their steps); no other step changed.
- *The result's plan:* `worker_review.standing_brief` picks the brief a
  result is read against, `save-worker-result` reads that brief's plan;
  `answered_brief` removed; `allocated_by` counts a brief again only for the
  same day. D-79a and D-64 amended. Tests: `standing_brief`'s cases
  (`tests/unit/test_worker_review.py`), the smoke sequence
  (`test_a_result_answers_its_own_plan_after_another_topic_was_planned`).
  MD-3's first form passes: its marker is off, six multi-day expected
  failures left.
- *Beside batch 0, from smoke run 1* (owner, 2026-12-11): an Overpass error
  page's attempt keeps the server's error (`server_error`, D-11), which the
  recorder rebuilds for a replay; retrying such a page like a 429 is
  future/v2.md's, once a run shows what it says. The repair check (a repair
  changes only what its refusal named) and the contract path's second
  occurrence are slice 11a's.

### A. The split, the outline and the pin

V1 (§ V1 scope, *Multi-day stages*, *Correction*): MD-1, MD-2, MD-6, the
outline, the area's name and the overnight detour (both moved here,
2026-12-11). How far the split fix goes: a direction decided, its sweep
before building.

**Decided in design** (owner, 2026-12-12; checked against slice 9f's
§ *The outline built from overnight areas* and B2 batch 1, text at
`2e499f9`):

1. *A pinned night's kilometre inside its area:* the bin holding the most
   overnight candidates, a tie to the bin nearer the route; the night's
   detour is that bin's offset. Rejected: the named settlement's km (an
   area "near X" has none, a second rule); the bin nearest the day's target
   (a pin's figures would move when another night does).
2. *A night's other areas:* the nearest area before and the nearest after
   the starting split's, each between the neighbouring nights, shown with
   both days' loads and any hard limit they break; a side with none says
   so, and none on either side is a valid outline. Rejected: the two
   nearest that meet the hard limits (hides an area 1 km over, D-57's
   evidence).
3. *The starting split's measure* (after the sweep): the smallest largest
   distance of a day from the preferred distance, ties by the sum; with
   none stated, from an even share. Rejected: the sum alone, which cannot
   choose where every day is under the preferred distance (180.9 km in 3
   days at a preferred 70: 29.1 for 70/70/41 and 60/60/61 alike) and was
   never the more even on the sweep. A starting measure: riding time may
   replace distance later (owner: "start with a and then it can be adjusted
   later to consider riding time"); the sweep found days within 0.5 h.
4. *No split meets the hard limits:* the starting split is the closest miss
   (`_closest_miss`'s measure), flagged, with the error; the planner
   discusses the ways out with the rider (D-103).
5. *The pin's reading:* in `resolve-stops`, beside the stop readings, its
   outcome an area carrying a `StageArea` (which gains its `name`). The
   reading types become a hierarchy: where a line's place is (name,
   settlement, km, category) one shared type; what the line is for a choice
   between a stop (its kind, its minutes) and a day end (its day); the
   draft and stored readings as today. Rejected: `day_end` as a stop kind
   with a day number beside it, fields valid only together. The stop
   candidates document is a stored shape (§ *Stored shapes*).
6. *The proposal keeps `variants`*, holding only the assessed split and its
   area-based copy, `strategies` replaced by where each end came from
   (pinned or starting), the outline beside it; the full assessment only
   for one day, or a fixed count with every night pinned, otherwise the
   outline alone. Whether the area-based variant stays (never selected in
   the five recent single-day runs' 25 selections) is a triage item, not
   this batch's.

**The sweep** (2026-12-12, 0.59.0; live discovery on the three example
tracks, 18 km/h, 09:00, preferred 70 / at most 90 km, the short track
60 / 80; and the dry run's synthetic MD-1, MD-2 and base cases; scratch
scripts, nothing in the package changed). Each starting split is every
combination of the areas' night bins (decision 1), the areas holding the
route's ends excluded, each day assessed as a variant's day is
(`assess_day`, the overnight detour still whole on the arriving day).

| Track | Areas | Longest | Over 5 km | Towns and villages in no area |
| --- | --- | --- | --- | --- |
| `multi-day-short` 137.6 km | 15 | 6 km (Milicz, 1 town + 4 villages) | 1 | 61 of 79 (town Wąsosz) |
| `multi-day` 180.9 km | 37 | 13 km (6 villages), 9 km (Szczawnica and Krościenko) | 5 | 46 of 104 (town Wojnicz) |
| `multi-day-alt` 189.5 km | 40 | 9.5 km (route's end, Kraków edge, 447 places) | 2 | 46 of 97 (town Olsztyn, 41 m off) |

- *Narrower areas.* Candidates within 1.5 km only: short 15 → 7 areas,
  multi-day still 7 km long. Cut at 5 km at the emptiest bin: cuts Milicz
  out of its own area. One town or village per area (cut between two at the
  emptiest bin): 15 → 17, 37 → 55, 40 → 54 areas, longest 3, 5, 7.5 km;
  Szczawnica and Krościenko apart.
- *The measures* (point 3). Multi-day, 3 days: (a) 61 / 62 / 58 km,
  (b) 61 / 55 / 65 (an equal sum, 29.1). Short, 3 days: (a) 36 / 41 / 61,
  (b) 52 / 60 / 26. Alt, both: 63 / 65 / 62. Four days: identical on every
  track. Riding time under (a) within 0.5 h a day on multi-day and alt
  (alt's 828 m day: 5.51 / 5.73 / 5.35 h).
- *The smallest count that works.* Exact search against the even-split
  estimate: equal on the three tracks (2, 3, 3); MD-2 (day 1 at 11:00,
  15:00 finish) estimate 4, exact 3.
- *MD-1 and MD-2.* A 3-day split meeting the limits found in both
  (57 / 63 / 61, 42 / 71 / 68), where today's variants meet none (MD-1) or
  4 days are offered (MD-2).
- *Cost.* 222 to 1518 day segments, 0.03 to 0.24 s a track. Discovery
  3.5 to 5.7 min a track, live.

**Decided after the sweep** (owner, 2026-12-12):

7. *An area holds one town or village:* a run of overnight bins holding two
   or more (`place` city, town or village) is cut between each pair at the
   emptiest bin between them; a hamlet does not cut; a run holding none
   stays whole and is named "near X". The area is named by its town or
   village, and a pin resolves by that name. Rejected: a length cap (at
   5 km it cut Milicz out of its own area, and it is a figure that knows no
   town); only candidates within 1.5 km (the short track's areas 15 → 7). The
   owner: «good choice also from communication point of view it gives clear
   identification to area». Decision 2 kept: its nearest area may now be
   the next village 2–4 km off, checked on the first run.
   - *Proposed, to verify* (owner): other categories may follow the same
     logic, a group of places identified by its settlement. Not this
     batch's; where it applies and on which runs it is checked is open.
8. *The day counts offered* come from the exact search: from the smallest
   count some split of the areas meets every day's hard limits with, to
   `ceil(total / preferred) + 1`, at most four; `minimum_days`' estimate
   goes (D-57's day-count bullet rewritten). Equal to the estimate on the
   three tracks, smaller on MD-2 (3 against 4).
9. *A pin where no area holds the place* resolves to a position (the
   existing position outcome): the night is a boundary, the plan says no
   place to stay is mapped, the detour is the settlement's offset. 46 to 61
   towns and villages a track lie in no area (Olsztyn 41 m off the route).
10. *The other areas per night for every count's starting split*, the
    planner showing the recommended count's.

**Decided on the drafts** (owner, 2026-12-12):

11. *A full tie at the starting split* (the same largest delta and sum)
    goes to the area with more places to stay, D-57's tie rule kept: on
    `multi-day.gpx` Lesnica (10) and Szczawnica (78), 1 km apart, tie.
12. *A bigger settlement out of decision 2's reach* is the planner's to
    propose from the proposal's `areas`: night 2 starts at Wola Kurowska
    (1 place, 2.9 km off), its other areas hold 1 place each, and Nowy Sącz
    (a city, 20 places) lies 12 km earlier. Not a rule of code's now; the
    owner: "there will be few rules to resolve ties and unexpected
    selections", a ranking of the night's options (§ *To sync*, V2).
13. *Two areas, one name* ("near Gródek nad Dunajcem" at km 130–131,
    "Gródek nad Dunajcem" at km 132–133): no merge rule; a pin resolves to
    the area holding the place.
14. *A day's figures in the outline* reuse the day arithmetic's own record
    (`day_load.DayLoad`, the stored `DaySchedule`), not a new type.

The model changes are put to the owner as each building step names them
(the key changes to models and types), not as a shape document first.

*Within the go, by recommendation:* a split the rider weighs but has not
pinned reaches `propose-stages` as a draft naming some nights by area, the
rest filled by the starting rule; the outline's facts (name, mapped
overnight places, food, shop and attraction counts over the area's own
bins, the detour as time per day) are all in batch A's example document,
so the proposal's shape changes once; an area with two settlements is named
for the larger, a tie for the one nearer its night's bin; "two or three
days" is the planner's reading, no request field.

**The build steps** (owner's go for step 1, 2026-12-12), each naming its
model changes: 1 the areas (decisions 1, 7, 13); 2 the split search
(3, 8, 11; MD-1, MD-2, the one-kilometre day); 3 the detour half on each
day; 4 the outline (2, 10, 14); 5 the pin (5, 9; MD-6); 6 the splits the
planner names before a pin; 7 the text (D-57, D-59, the markers on D-103
and D-104, procedure §4, the skill's §4) and a minor version bump.

**Built: step 1, the areas** (2026-12-12, 0.60.2, a patch bump on the owner's word):

- `route_table.overnight_areas(view, places)`: each run cut between two
  towns or villages at the emptiest bin between them, which goes with the
  nearer one; two in one bin stay together; with no pass, uncut and
  unnamed. Callers pass the pass: `variants.propose`,
  `stage_proposal.propose_variants`, `stage_adjust`, the dry run's
  `feasible_splits`.
- *Model changes.* `StageArea` gains `area_id` (`area-km<from>`), `name`,
  `settlement_rank` (city, town, village; `SettlementRank`, owner's name),
  `named_by` (inside, nearest),
  `name_distance_km` (straight line from the night's point), `night_km`,
  `night_offset_m`, `mapped` (food, supplies, attraction counts), and a
  `label` property ("Szczawnica", "near Gródek nad Dunajcem", or
  "km 2-4" with no pass). `nearest_offset_m` kept until step 2 moves the
  day end to `night_km`, so no day's figures change in this step. The
  plan's `OvernightArea.area` takes the label, its rationale the
  kilometres. New constants (`constants/places.py`): `SETTLEMENT_RANKS`,
  which the settlement category's search, `settlements`' label order,
  `AREA_NAME_RANKS` (down to a village) and the `SettlementRank` type all
  read, where each repeated the ranks; `AREA_COUNTED_CATEGORIES`. The
  distance to a "near X" settlement is `settlements.distance_m`
  (`route_table` now imports `settlements`, its row moved above in
  docs/development/architecture.md).
- *D-57*'s area bullet, reason and rejections rewritten for the rule.
- *Measured* on the sweep's runs: 18, 56 and 51 areas (short, multi-day,
  alt), longest 2, 5 and 7.5 km; 14 of 18, 44 of 56, 39 of 51 named by a
  town or village inside. Szczawnica (km 60–62, 78 places) and Lesnica
  (km 58–60) apart; Milicz one area (km 39–41).
- *Tests.* Three in `tests/unit/test_route_table.py` (the cut, adjacent
  bins, "near X"), the existing area test given the night and the label.
  `uv run pytest`: 2212 passed, 7 expected failures. `replay_versions.py`:
  no document of any scenario differs (no single-day scenario searches
  overnight, so none has an area). Replayed again after `SETTLEMENT_RANKS`:
  no document differs in the 12 scenarios, so the settlement query, read
  from their recordings, is unchanged.

**Built: step 2, the split search** (2026-12-12, 0.60.3, a patch bump on the owner's word):

- `day_split`: a day ends at an area's night bin (`day_ends`; the areas
  holding the route's first or last bin are none). `starting_split` is an
  exact search over those ends in three passes: the smallest largest excess
  over a hard limit, then the smallest largest distance from the preferred
  distance, then the smallest sum, a full tie to the nights with more places
  to stay (decisions 3, 4, 11). `offered_counts` starts from the smallest
  count a split meets the hard limits with, found by search (decision 8),
  and with none, from the closest miss. A day is assessed through a callback,
  `stage_proposal.day_fit` (the cached `assess_day`), so `day_split` stays
  pure. Gone: `minimum_days`, `day_counts`, `split_days`, the four
  strategies.
- `propose_variants`: one starting split per offered count, and an
  area-based copy of the first; ordered limits met first, then day count.
- *Model changes.* `StageProposal.minimum_days` gives way to
  `counts_ruled_out: list[RuledOutCount]` (day count, the day, the limit's
  name, limit and actual: "1 day, `max_distance_km`, 80 against 120").
  `StageVariant.strategies`, `StageStrategy`, `STRATEGIES` and
  `StageArea.nearest_offset_m` removed; the night's detour is
  `night_offset_m`. Variant ids are `<n>d` and `<n>d-area-based` (the eight
  recorded selection drafts renamed from `1d-preferred`). `DayFit`, `Split`
  and `Assess` live in `types/route.py`. The excess of a violation is
  `day_split.limit_miss`, which `stage_readings._closest_miss` now reads.
- *D-57*'s area, starting-split and day-count bullets rewritten, the
  strategies removed, the reason and rejections extended; the
  architecture's `day_split` row and the G1 row in the skill's workflow
  record updated.
- *Measured* on the sweep's runs (`propose-stages`, «about 60 km, never
  more than 80»):

  | Track | Split | Nights | Call | Document | Response |
  | --- | --- | --- | --- | --- | --- |
  | multi-day-short | 38 / 39 / 61 km | Sławoszowice, Żmigród | 0.40 s | 112 KB | 17 KB |
  | multi-day | 61 / 62 / 58 km | Szczawnica, near Wola Kurowska | 0.99 s | 205 KB (332 KB before) | 28 KB |
  | multi-day-alt | 63 / 65 / 61.5 km | Dobrogoszczyce, Olkusz | 0.97 s | 179 KB | 20 KB |

  Every split meets the hard limits. The short track's split is uneven
  because no area lies between km 77 and 111.
- *Tests.* `tests/unit/test_day_split.py` rewritten (12, on a stub
  assessor); `test_stage_proposal`'s strategy tests replaced (closeness,
  the closest miss proposed, too few areas, a single day as `1d`);
  `test_cli_stages` reads `counts_ruled_out`. MD-1, MD-2 and
  `test_no_day_ends_where_it_starts` pass, their strict expected failures
  removed. `uv run pytest`: 2219 passed, 4 expected failures.
  `replay_versions.py` against step 1 (HEAD): the stage documents differ
  only by `counts_ruled_out`, `minimum_days`, `strategies` and the id
  `1d`. HEAD stops at `select-variant` on the renamed id, so its later
  documents are missing and one stop keeps its unresearched name ("Pałac"
  for "Pałac w Krzyżowej").

**Built: step 3, the detour half on each day** (2026-12-12, 0.60.4, a patch bump on the owner's word):

- `day_stops.overnight_legs_m(start, end)`: a day's share of the nights it
  borders, the ride back from the one it starts at and the ride out to the
  one it ends at, each half of D-49's twice the offset. `assess_day` takes
  `start_area`; `build_variant` and the split's `day_fit` pass it, so the
  split is searched on the same figures (a day still hangs on its two
  nights only). A variant's `detour_m` total is unchanged.
- *Model changes.* `OvernightArea.offset_m` (new, optional): the night's
  straight-line offset, written by `build_variant` from
  `StageArea.night_offset_m`. It is a recorded input like a stop's
  `detour_min`, so the recheck needs no stored schedule.
  `hard_limits_respected` adds each day's legs to its distance, and so to
  its riding time; the trip's last day rides out to no night. An area
  with no offset gives a new warning, `overnight_detour_unverifiable`, on
  both its days, counted as a hard-limit check: a detour not known is not
  a zero one (D-49). The plan-check helper's area gained `offset_m=0.0`,
  an area on the track, so the other checks' tests read no detour.
- *D-49* states the halves, the record and the unverifiable case.
- *Measured* on the sweep's runs: the same splits as step 2 on all three
  tracks, every one within the hard limits. The detour now falls on both
  days; "near Wola Kurowska" is 2.94 km off the route, so days 2 and 3 of
  multi-day each ride it once, where day 2 rode it twice.
- *Tests.* `test_the_overnight_detour_is_half_on_each_day_it_borders`
  replaces the folded-into-one-day test; `test_checks_limits` gains the
  recheck at 80.9 and 81 km, the unknown offset on both days, and the last
  day's night. `uv run pytest`: 2222 passed, 4 expected failures.
  `replay_versions.py` against step 2 (HEAD): no document differs in the
  12 scenarios, none having a night.
- *Done when*, its second half (the outline's figures for a day are the
  ones the check reads), is step 4's: the proposal's days already read
  the same legs.

**Built: step 4, the outline** (2026-12-12, 0.60.5, a patch bump on the owner's word):

- `stage_outline.outline`: per offered count over one day, its starting
  split, each day weighed by `assess_day` from its own start (its overnight
  legs included), and per night the nearest area before and after it, each
  between the neighbouring nights, with the two days it changes and
  whether they meet the hard limits; a side with none is null (decisions
  2, 10). `stage_proposal.day_schedules` is the cached day the split's
  `day_fit` and the outline both read.
- *Model changes.* `StageProposal.outline: list[OutlineSplit]`, new:
  `OutlineSplit` (day count, nights as area ids, meets the hard limits,
  largest delta and sum, days, other areas); `OutlineDay` (day, from and
  to km, the night it ends at, `schedule`: the `DaySchedule` record
  `assess_day` writes, its breaks, additions and assumptions left out;
  decision 14); `OutlineNight` (night, area id, `before`, `after`);
  `OtherArea` (area id, meets the hard limits, its two days). Days and
  areas are referred to by `area_id`; an area's facts stay in `areas`.
- *The response* gains `outline` (a row per day: km, distance with legs,
  detour, ascent, start, finish, riding and riding day as quoted, the
  limits broken and preferences missed) and `outline_areas` (the facts of
  each area the outline names, once). `quoted_duration` moved from
  `variants` to `utils/clock` for it; `variants` was over its 800-line
  budget with the summary in it, so the summary is `stage_outline`'s.
- *Not in this step:* the variants stay, one per count (decision 6's
  outline alone waits for the pin, step 5, since `select-variant` needs a
  variant); `night_sources` waits for the pin and the named splits, every
  night being the starting split's until then; the area's detour as time
  is each day's `detour_m` inside its riding time, not a figure on the
  area.
- *D-104*'s marker says what is built; the architecture's package and
  command tables name `stage_outline`.
- *Measured* on the sweep's runs (3 days stated): the response grows by
  5 KB (short 17.2 → 22.3 KB, multi-day 28.8 → 33.8, alt 20.9 → 25.8),
  the document by 7–8 KB (multi-day 210 KB); the command 0.45, 1.28 and
  1.23 s, against 0.40, 0.99 and 0.97 (each module's cache is its own;
  sharing one is a candidate). On multi-day: Szczawnica with Lesnica
  (59.4 / 67.4 km) and Krościenko nad Dunajcem (65.0 / 61.0) either side;
  near Wola Kurowska with near Rdziostów and near Sienna. On the short
  track "near Grabowno" is shown breaking the limit (80.8 km against 80),
  not hidden.
- *Tests.* `tests/unit/test_stage_outline.py` (7: a line per count against
  the variant's split, both sides with their days and a limit broken, a
  side with none, the legs in a day, one day, too few nights, the
  summary); `test_cli_stages` reads the outline; the stage tests' view,
  request and pacing moved to `tests/helpers/stage_helpers.py`.
  `uv run pytest`: 2229 passed, 4 expected failures. `replay_versions.py`
  against step 3 (HEAD): every stage document gains `"outline": []`, the
  scenarios being one day; nothing else differs.

**Built: step 5, the pin** (2026-12-12, 0.60.6, a patch bump on the owner's word):

- *The reading* (decision 5). `LinePlace` is the place part every reading
  shares (name, settlement, km, category); a stop's adds kind and minutes
  (`LineReadingParts`, as before), a pin's its `day` (`DayEndParts`). Stored:
  `StopReading` | `DayEndReading`; draft: `LineReading` | `DayEndLineReading`;
  which one a reading is, is whether it names a `day`, and a reading naming
  both a day and a kind is refused. *Decided while building:* flat, not the
  draft's nested `purpose` object -- "the draft and stored readings as
  today" holds byte for byte for every stop, so no recorded fixture, the
  skill's draft and no old run document change; the types still keep a
  stop's fields and a pin's apart. A pin is a `locked_decisions` line only
  (`day_end_not_a_lock`).
- *The outcome* (decisions 5, 9, 13). `AreaResolution` (`matched_on` name
  or km, the `StageArea`), new in `StopResolution`. `pins.resolve_day_end`:
  an area named by its own town or village (never a "near X" one); else
  what the stop rule resolves the place parts to (`resolve_one`), as the
  area holding its kilometre, else that position; else unresolved.
  `pins.checked_pins`: the trip's last day, a second pin of a day, and
  nights out of route order made unresolved with the reason.
  `resolve-stops` reads the areas from the route-bins table built from the
  pass. A revision may not rewrite a pin's outcome
  (`day_end_outcome_changed`): another night is a new locked line.
  `StopCandidates.stops` and `.day_ends` keep pins out of every stop path
  (the proposal, the plan, the selection's inputs, the day arithmetic).
- *The split.* `day_split.starting_split` and `offered_counts` take
  `fixed`, a pinned night's bin: the only end its day may take, a limit
  broken with it returned flagged; a count too small to hold the last pin is
  not offered. `stage_proposal.pinned_nights`: a pin to an area is its night
  bin; one to a position is a night of its own (`position-km<N>`, no
  candidates, the town's offset). Variants only where every night of the
  count is pinned, or one day (decision 6); otherwise the outline alone,
  `split_to_pin` (info) said, and `no_split_meets_hard_limits` (error) where
  no line meets them. `OutlineSplit.night_sources` (starting, pinned); a
  pinned night shows no other areas.
- *The check.* `pins_are_boundaries` in `validate-plan`: each resolved pin
  kept where its day ends inside the area, or within a route-bins row of a
  position; not kept fails, unresolved warns. The shared grader's
  `lock_is_kept` reads a pin the same way.
- *Not built:* the selection citing the request version holding the pins
  (`StageSelection` has no field; the selection row derives from the
  proposal, which derives from the candidates and their request version) --
  put to the owner. The skill's §4 is step 7: until then a multi-day run
  gets the outline and `split_to_pin`, whose message says what to do.
- *The dry run* (`scripts/testing/dry_run.py`) pins the outline's first
  line meeting the limits as a rider would: a correction adding a locked
  line per night (its town where the area holds one, else its kilometre),
  `resolve-stops`, `propose-stages` again. The multi-day file's
  `locked-day-end` case reads its lock as a pin.
- *Measured* on the sweep's runs (no pins): the response 6.5 KB on all three
  tracks (22.3 to 33.8 KB with the variants), the document 59, 118 and
  104 KB (118 to 210 KB); 0.45, 1.05 and 1.08 s.
- *Tests.* `tests/unit/test_pins.py` (11: by name, "near X" to a position,
  by km inside and outside an area, off the route, the four set checks,
  the two reading shapes, a mandatory line refused, `resolve_stops` with a
  pin); `test_checks_run` (the check's four outcomes); `test_stage_outline`
  (a pinned night); `test_stage_proposal` (the split waits for pins, a
  pinned night breaking a limit flagged); `test_stage_readings` (the two new
  issues); `test_cli_stages` (the unpinned outline; the two-day runs pin day
  1 through `resolve-stops`, `tests/helpers/cli_helpers._staged_run(pins=)`).
  MD-6's `test_a_locked_day_end_is_a_boundary_or_is_reported` passes, its
  strict expected failure removed. `uv run pytest`: 2249 passed, 3
  expected failures. `replay_versions.py` against step 4 (HEAD): every
  validation report gains a 23rd check, `pins_are_boundaries`; no stage or
  stop document differs.

**Built: step 6, the splits the planner names before a pin** (2026-12-12,
on 0.60.6):

- *Model changes.* `NamedNight` (night, `area_id`); `AskedSplit`
  (`day_count` of two or more, its named nights, each once and before the
  last day); `AskedSplits` (one to `MAX_ASKED_SPLITS`, 3). The proposal's
  `asked_splits`, a list of `OutlineSplit`, its `night_sources` gaining
  "asked". Registered as `asked-splits`, with an example.
- *The tool.* `propose-stages --splits <file>`, the agent's draft, named in
  the row's parameters. `stage_outline.asked_splits` weighs each split as an
  outline line: its named nights held, the rider's pins held, every other
  night the starting rule's; an asked night still shows its other areas.
  One naming an area the pass does not hold, moving a pinned night, or with
  nights no split keeps in route order is left out with
  `asked_split_not_weighed` (warning) saying which. The outline's one
  proposal's arithmetic is a `_Weigher` both share. The response carries
  `asked_splits` beside `outline`.
- *Measured* on the sweep's multi-day run, two splits asked: the response
  6.8 to 14.6 KB, 1.05 s.
- *Tests.* `test_stage_outline` (the named nights held, pins kept, three
  reasons for a split not weighed, the model's rules); `test_cli_stages`
  (`--splits`: one weighed, one not, the document and its parameters).
  `uv run pytest`: 2256 passed, 3 expected failures. `replay_versions.py`
  against step 5 (HEAD): each stage document gains an empty `asked_splits`,
  nothing else differs.

**Built: step 7, the text** (2026-12-12, 0.61.0, the minor bump the step
names):

- *D-57* rewritten (title: the days proposed from the overnight areas, a
  limit broken returned flagged): a pinned night the only end of its day,
  counts too small for the last pin not offered, the full assessment only
  for one day or every night pinned, the night's detour half on each day; its
  "amended by" line gone; back to 75 lines (was 86).
- *D-59*: the choice among the pinned split's variants; the pins reach the
  selection through the proposal's row, no field repeating them (the
  existing rejection of a second source). Its "amended by" line gone.
- *D-103*'s marker: what is built and what is left (a step that would move a
  pin, restaging, a change after the pin, a day count's firmness). *D-104*'s
  marker gone, its text matching decisions 2 and 10 and up to three asked
  splits.
- *Procedure §4*: the nearest other area either side, the asked splits, the
  pinned split's variants, the outline kept as what is proposed later.
- *The skill's §4*: the outline's message, a derived count asked first, a
  split the rider weighs sent as `--splits`, the pick written as locked lines
  and read as pins, the conflict's ways out with another split last. The
  workflow drawings: G1, G2 and G11 built, G3 settled, G8's detour built.
- *Left over budget:* SKILL.md 995 lines against 917 (956 before).

- **The outline** (D-104; gap G1). `propose-stages` assesses every day count
  up to `MAX_DAY_COUNTS` by every split strategy, each in full: its stops, the
  readings, its sun times. Needed: per night the areas within reach with their
  facts (distance, climbing, riding time against the day's own start, the
  services and sights counted), a starting split from the limits; a split the
  rider names computed alone, or two or three side by side; the full
  assessment only for the pinned split; with no stated count, a line per
  permitted count first. Still one tool and one proposal.
  - *Measured* (2026-12-11, a scratch run on `example/multi-day-short.gpx`,
    137.6 km, no planner, «about 60 km a day, never more than 80, 18 km/h,
    start 09:00», 0.57.0; discovery live: 143 s, 756 places, 34 overnight):

    | Request | Variants | Response | Document | Time |
    | --- | --- | --- | --- | --- |
    | 3 days stated | 5, all within the hard limits | 34 KB | 208 KB | 0.4 s |
    | no count | 9 over 2, 3, 4 days | 58 KB | 325 KB | 0.4 s |

    The cost is size, not time: a variant is 27 to 36 KB of the document;
    the `areas` list the outline needs is a few hundred bytes. Route 1's
    single-day run wrote stages-v1 to v5 at 55 to 100 KB.
  - *What the areas give there.* 15 areas, each with its km span, a
    candidate count, isolated or not, the nearest offset: one cluster (km
    37–43, 12 candidates), the rest one to four, none between km 77 and 111
    or after 112. A night often has one other area or none, and a night at
    km 112 is 4.8 km off the route. *Decided* (owner, 2026-12-11): every area
    within reach, up to two besides the starting split's, and a night with
    none said so; the rider pins the split's or moves the night by distance.
    The area's name (below), its services and sights and each day's
    climbing are not in the list.
  - *The proposal's shape* (2026-12-11). The document holds the outline and
    the full assessment of the pinned split, and no variants: D-104 rejects
    "several generic splits, one per strategy and day count, each assessed
    in full". A stored shape: shown to the owner with an example document
    before it is built (§ *Stored shapes*).
  - *Done when:* with no day count stated, the outline holds one line per
    permitted count with its starting split; with a count stated, the
    starting split and, per night, up to two other areas with their facts,
    a night with none saying so; a split the rider names is computed alone.
- **A one-kilometre day is offered** (found 2026-12-11, the same run).
  `3d-short-first` ends day 1 at km 1.0, in the area at the start (2 km off
  the route): 17 min of riding, day 3 79.6 km, and the variant "meets every
  hard limit" with one preference breach. A day ending where it starts is no
  day, and the outline would show it as a choice. Test:
  `test_no_day_ends_where_it_starts`. The starting split below excludes it
  by construction: a day ends in another area than it starts in.
  - *Added 2026-12-12* as a strict expected failure: it reproduces offline
    in the multi-day dry run's base case (synthetic places), where
    `3d-short-first` ends day 1 at km 1.0 in the area at km 0–1; the dry
    run's `day_counts` figure now lists the proposal's areas.
- **Two variants, one split** (the same run). With 3 days stated,
  `3d-preferred` and `3d-area-based` are both strategy `preferred` with ends
  at km 58 and 112; with no count stated they are merged. Read twice by the
  planner, and shown twice in an outline. Gone with the strategies (below).
- **MD-1. The split does not see the rider's stops.** `stages._split` picks
  day ends from riding and the stop budget, and the stops are added afterwards
  (`_variant`). With two 90-min stops at km 20 and 40 and 6.5 h days, none of
  the variants complies, while 12 splits are feasible (km 43 / 106 among
  them). On 0.32.1 `propose-stages` returns `no_variant_meets_hard_limits`.
  Test: `test_a_variant_meets_the_limits_where_a_split_does`.
- **MD-2. Day 1's finish window is every day's.** `propose_variants` and
  `variants.propose` (the minimum day count) read `start_time_for(1)`. With
  day 1 at 11:00 and a latest finish of 15:00 or 15:30, no 3-day variant
  complies and 4 days are offered, while 12 and 40 splits are feasible. The
  long-first split, given each day's own window, finds one in both cases.
  Test: `test_each_day_is_split_by_its_own_finish_window`.
- **MD-6. The pin: a locked day end read and kept** (D-103; gaps G2, G11).
  *Decided* (owner, 2026-12-11): inside V1, a precondition of multi-day, not
  an option. Today "Day 2 ends at km 100" leaves every boundary as it was
  (km 71 / 141), with no issue; read through `resolve-stops` it becomes a 0–36
  min stop (replayed on 0.27.0 at each km 2–179 of a synthetic 181 km route;
  on route 1, "Day 1 ends in Bielawa." an 18-min stop in place of the rest
  break). Needed, a direction:

  | Piece | Today | With the pin |
  | --- | --- | --- |
  | The record | `locked_decisions` holds the rider's lines; a dropped one is released in the rider's words (D-72, `request_versions.py`) | The planner writes the rider's pick as a locked line quoting them, a new request version. No new field |
  | The reading (§3.1) | A locked line read only as a stop | A day-end reading: a day number and the overnight area it names, resolved to one of discovery's areas (`StageArea`); unresolved, reported as today (`stage_constraint_unplaced`) |
  | The split (§4) | `day_split.split_days` picks each end by strategy from `day_ends` | A resolved day end is fixed; the split runs only between fixed ends, and with every end pinned code computes the days. A pinned day over a hard limit is returned flagged, never moved |
  | The check (§8) | None | `validate-plan`: each pinned day end is the plan's boundary or reported as not served |

  Test: `test_a_locked_day_end_is_a_boundary_or_is_reported`. With the pin, a
  rider's line about the pinned town falls in its area, which D-107 makes the
  arriving day's evening (batch B), not the next morning's.
- **The area's name** (MD-7, its V1 part; moved from batch C, 2026-12-11,
  because the pin resolves "Day 1 ends in Ashford" by it). The area reaches
  the plan as `km 70-72` and a candidate count; the proposal also holds its
  offset and the previous area. *Recommended:* the settlement the discovery
  pass found in it (D-83, D-84); with none, the nearest named place, said as
  "near X". R-04's nearby services, alternatives and trade-offs are V2.
  *Done when:* every area in the outline and the plan has a name or a
  "near X", and a locked line naming an area the outline showed resolves to
  it.
- **The overnight detour, half on each day** (D-103, the owner's 50/50; gap
  G8; moved from batch B, 2026-12-11, because D-104 lists it among the
  outline's facts: built later, the figures the rider pinned would change).
  The limit recheck reads a day without its overnight detour (D-49), which
  the proposal times and limits; 8e made the recheck count the stops'
  detours only (moved from slice 8e's records, 2026-11-23). Needed: the ride
  out ends day N, the ride back starts day N+1, each in its day's limits.
  *Done when:* each day's limit check counts half of each night's detour it
  borders, and the outline's figures for a day are the ones the check
  reads.
- **`select-variant` once every night is pinned** (gap G3). With every end
  pinned there is one split, and the choice it records is the rider's.
  *Decided* (owner, 2026-12-11): it stays the step that fixes the selection,
  recording the pin as its reason: the ranking, the briefs and `fit-stops`
  read a selection today. *Done when:* with every night pinned, the
  selection names the pinned split and cites the request version holding
  the pins.
  - *Seen in the first run* (`20261212T153038Z-multi-day-short`,
    2026-12-12): 13 selections of the one pinned split, one per
    re-proposal, each with a free-text reason. selection-v13's still reads
    «proposed again after the rider's round-1 answers (request v4)» under
    request v13. Partial: citing the request version is step 5's *Not
    built*.
- **A stated day count is a lock** (D-103). "Over three days" is a lock; "two
  or three days" narrows the outline to those counts; "about three days" a
  preference, the outline showing two or four beside it. Another count is
  offered only where the hard limits cannot be met with it. Nothing new in
  code; §1's reading in the skill.
- **How far the split fix goes** (MD-1, MD-2; left to design by the owner,
  2026-11-22; direction approved 2026-12-11). The starting split is chosen
  from the overnight areas, not from distance with an area looked up after
  (D-104): every combination of areas whose days meet each day's hard limits
  (its own finish window, the minutes of the rider's fixed stops), the one
  closest to the preferred distance. It replaces the four strategies, and
  with them the one-kilometre day and the duplicate split; it weighs no
  area's size against the load (D-104's rejected score), and the rider sees
  only the starting split and up to two other areas a night. None meeting
  the limits is the conflict for the rider. Every day segment between two
  areas is assessed once: about 600 with some 35 areas (an estimate; the
  count on 180 km is measured in the sweep).
  With the pin, it runs only where the rider has not pinned.
  - *Done when:* MD-1's and MD-2's tests and
    `test_no_day_ends_where_it_starts` pass, and the starting split meets
    each day's hard limits wherever some split of the areas does.
  - *Before building:* a sweep on `example/multi-day.gpx`,
    `multi-day-short.gpx`, `multi-day-alt.gpx` and the MD-1 and MD-2 cases,
    its result shown to the owner.

### B. Each day's own time: its limits, the detour, the evening

V1: the evening under *Multi-day stages*; a day's own limits by D-105. The
overnight detour moved to batch A and the rider's margin to batch 0
(2026-12-11). The buffer's shape stays flat in V1, reviewed in V2.

**Decided in design** (owner, 2026-12-13; checked against slice 9f's B2
batch 3 items 11 and 12 and its gaps G4, G8, G12, text at `2e499f9`, which
settled the evening's placement, when the rider is asked about it, and the
area's food on the rider's ask):

1. *The opening goes out while discovery runs.* The read-back and only the
   gaps the next step builds on: over several days the daily time frame and
   the day count (the outline is built on them), on one day the start and a
   finish or deadline. One question asks one thing; the rest is a labelled
   assumption (9f's A4 row 1.2). Discovery's facts (what it left out, its
   gaps) go in the next message, which follows anyway: the outline, or
   §4.1's first round. A request with nothing open gets 9f's one line at
   once, what discovery left out in the next message. Owner: a tool is not
   a question to the rider, so 9f's A4 row 1.1 does not conflict; its
   wording in procedure/request.md is amended to the split. The first run
   started with less information than usual: its question count is not the
   benchmark.
2. *A section per day in the request* (owner: "similar story to rider
   limits that moved into single group"). `TripRequest.day_terms: dict[int,
   DayRequest]`, keyed by day number; `DayRequest` holds `start_time` (was
   `start_time_overrides[d]`), `limits: DailyLimits` (D-105's day values)
   and `spare_time_taken` (moved, its `day` dropped). `default_start_time`
   and `limits` stay at the top as the trip's values: moving them renames
   some 70 references for nothing the rider sees. Every other field stays
   trip-wide (the review, 2026-12-13): `rider` and the rhythms in
   `preferences` per day are V2 (below); `interests`, the categories and
   `declined_places` are the trip's by D-106; `mandatory_stops` are the
   rider's lines, a day read from them (item 6); `locked_decisions` belong
   to a night or to no day; `stretches` are by km. A request written before
   it is read through a before-validator, so recorded runs and fixtures
   load. Its design rules, so V2's fields arrive as an added field and
   their readers, never a migration:
   - a day's entry holds only what the rider stated for that day; a field
     unset is the trip's value, for every field present and future;
   - code reads a day only through `for_day(day)`, its values resolved,
     never `day_terms[d]` directly; `start_time_for` is replaced by it;
   - a day count change reads back the whole entry (item 4);
   - a day's quotes are keyed by the field's path
     (`day_terms.2.limits.max_finish_time`), so a new field needs no quote
     rule.
   - *Keyed by day number:* the rider's own word ("day 2") and today's key;
     a date would go stale with every `start_date` change. Rest days or
     dates not one after another would break it: V2, the one item there
     needing a migration.
   - Rejected: a field per per-day fact (each its lookup, quotes and
     staleness rule); a document per day (a versioning path, worth it only
     with days planned in parallel, future/v2.md); adding V2's fields now
     (a stored rider statement no code reads is ignored without the rider
     told).
3. *A day's limit, without "no limit".* A day's value overrides the trip's;
   the trip's value goes in `limits` where the rider states it for the
   trip. "No limit on this day" against a trip limit is V2 (a `DayLimits`
   type accepting `"none"`; checked 2026-12-13 to arrive without changing a
   stored value, since `request_versions._cleared` reads only null, `[]`
   and `{}` as a removal). In V1, with the count known, the planner records
   the value on every other day and none for the trip; with it unknown, the
   trip's value stands and the rider is told.
4. *A day count change reads back each day's entry* (owner: "a major
   change, requires special care"). A request version changing `days` with
   `day_terms` entries carried and not confirmed is an issue from
   `request_versions` naming each with its quote, as an unreleased lock is
   (D-72); the planner reads them back, kept or dropped in the rider's
   words. A day value for a day the split lacks is a `propose-stages`
   warning naming it; in the outline, each count reads the values of the
   days it has. Covers the start time and the spare time agreed as well.
5. *`spare_time`: an entry for every day.* Outcome `ask`, `suggest`,
   `none` (no room) or `no_deadline`; each names its deadline's source (the
   day's own or the trip's) and the minutes already agreed
   (`spare_time_taken`) with their words. `no_deadline` carries
   `day_end_time` and civil dusk, no room: the planner asks the daily time
   frame (D-105), never claims no room. Dusk stays information (D-75).
   Amends D-68's «Neither set, no deadline and no entry» and «No room is
   no entry».
6. *The next morning, on the rider's line.* The stop reading gains an
   optional `day`, filled only where the rider's words name one ("before
   we ride on" on day 2); a stop in night N's area with day N+1 is that
   day's, before the ride. Without it every stop the scope function puts in
   night N's area is day N's, after the ride, whatever its km (9f's G12:
   «all of it day 1's evening»), several ordered by km.
7. *The evening meal line* (B5): a `mandatory_stops` line quoting the
   rider, resolved to the area with a food category and the rider's food
   minutes, its place chosen from the options shown or left open,
   researched only on the rider's ask (D-107); no `spare_time_taken` entry.
   Where batch A's area outcome serves a day end only, it is widened to a
   stop (decided within the task).
8. *Decided while building, by the recommendation:* the scope sweep reads
   batch A's Overpass cache, the owner's go asked only if it needs live
   Overpass; whether `hours.py` reads an after-ride stop at its own time is
   checked in B4, a fix there if not; a patch bump per task, a minor with
   the skill's text.
9. *From the big-picture review* (owner, 2026-12-13, the recommendations
   approved):
   - *An evening past dusk is flagged by code.* `finish_after_dusk` reads
     the riding's finish and counts no walk after it, so D-107's "an
     evening past dusk" had no figure. An info beside it where the day's
     end with its time off the bike (`day_end_time`) is after civil dusk;
     the planner asks on it (a new `Issue` code, the owner's as what the
     rider sees; the evening's task).
   - *A finish given for the ride, with an evening activity:* recorded as
     the whole day's end (D-74), the finish plus the activity, read back
     to the rider; the skill's §1 (the first run recorded «ride should end
     ~17:00» with a 1 h walk, and the day overran «by design»). Slice 9c
     task 13's typed end of the riding stays rejected.
   - *The request record is converted too.* `RequestRecord.quotes` keys
     `start_time_overrides` by the day as text (`request_record.py`): the
     before-validator converts its keys to the day section's paths, and
     the shape is shown for both documents.
   - *The old names refused on a new save.* A stored document is read
     through the conversion; `save-request` given `start_time_overrides`
     or `spare_time_taken` refuses with an issue naming the new path, so
     one spelling lives on.
   - *A day's own buffer and `--buffer-minutes`.* The flag fills only the
     days with no buffer of their own and no trip value; it is refused
     only where every day has one (today: any stated buffer refuses it).

**Build order:** the day section (item 2), a day's limits on it (with the
read-back, item 4), `spare_time` (item 5), the scope function and the
evening (item 6), the evening meal (item 7); the opening (item 1) is text
only, written with the skill's §1 in any order. Each stored or response
shape is shown with an example before its step (§ *Stored shapes*).

**Build chunks** (owner, 2026-12-13: "split that in few smaller chunks to
commit with version patch update"). One patch bump each; the agent
prepares, bumps, stages and stops, and the owner commits. A chunk's
as-built record goes under its task below.

1. **0.61.1, the day section** (item 2). *Done* (`fdd1f03`).
2. **0.61.2, the readers**: every limit reader through `for_day(d).limits`,
   the `--buffer-minutes` rule (items 3, 9). *Done* (`10126cc`).
3. **0.61.3, a day count change** (item 4): a `request_versions` issue for
   each `day_terms` entry carried unconfirmed when `days` changes, naming
   it with its quote; a `propose-stages` warning for a day value on a day
   the split lacks; the outline's counts each read the values of the days
   they have. Covers the start time and the spare time agreed. *Done*
   (`2ca33b5`).
4. **0.61.4, `spare_time` for every day** (item 5): `ask`, `suggest`,
   `none`, `no_deadline` (with `day_end_time` and civil dusk), the
   deadline's source, the minutes agreed; `cli/stages`' message,
   `stop_fit`'s room, `constants/result.py`'s wording; D-68 amended. A
   response shape: shown to the owner with an example first. *Done*
   (staged); approved on the condition that the figures trace back to
   their request version.
5. **0.61.5, the evening** (items 6, 9; *Done* (`556ed47`); `day_part` in
   place of the reading's `day`, owner 2026-12-13): first
   `test_an_area_stop_is_the_arriving_days_evening` as a strict expected
   failure; the scope function; a stop in night N's area is day N's,
   after the ride; the stop reading's optional `day` (a stored shape, shown
   first); the past-dusk info (a new `Issue` code, the owner's); whether
   `hours.py` reads an after-ride stop at its own time; the scope sweep
   over batch A's Overpass cache (the owner's go if it needs live
   Overpass).
6. **0.61.6, the evening meal** (item 7): a `mandatory_stops` line naming
   an area resolves to it as a stop. *Done* (`add04e5`).
7. **0.62.0, the text**: the skill (the opening, §1's reading rules, §4.1,
   §6), procedure/request.md, the finish given for the ride read as the
   day's end (item 9); D-105's, D-107's and D-68's *not built* markers off.
   *Done* (staged).

**Batch B built** (2026-12-13, 0.62.0). Every task above is built but *The
buffer's shape* (V2). Left to a driven multi-day run, each task's *Done when*
naming one: the first message before discovery returns with one thing per
question; the planner asking a `no_deadline` day's time frame; a yes to an
evening meal reaching the next plan; a count change read back. That run is
the owner's go (a live run). Moved on, recorded with their batch: the
ranking reading `day_stops.day_part_on` (batch D); the evening's options from
the whole area (batch D); a comparison tool giving each version its own
fixtures (chunk 1's tool candidate).

- **A section per day in the request** (item 2; first in the batch). The
  model, the before-validator for old requests, `for_day` replacing
  `start_time_for` and its readers, `request_record`'s quotes by path, the
  skill's and the procedure's field names, D-105's and D-68's text where
  they name the fields. A stored shape (§ *Stored shapes*).
  - *Done when:* a request written before reads into `day_terms` with the
    same start times and agreements (a test over the fixtures that hold
    them), the request record's quotes converted with it, a new save using
    the old names refused naming the new path (item 9), and nothing in
    `src/` reads `start_time_overrides`, `spare_time_taken` or a day's
    entry but through `for_day`.
  - *Before building:* a replay of the recorded runs, every result
    identical.
  - **Built** (2026-12-13, 0.61.1, chunk 1 of the batch's build):
    - *Model.* `DayTerms` (`start_time`, `limits: DailyLimits`,
      `spare_time_taken`), stored as `TripRequest.day_terms: dict[int,
      DayTerms]`; `SpareTimeTaken` lost its `day`. `TripDay`, built by
      `for_day(n)`: the resolved start and limits, the agreements, and
      `own`, what the day stated. `start_time_for` removed; its three
      readers (`stage_proposal`, `day_stops`, `checks_limits`) read
      `for_day(n).start_time`. An empty day entry is dropped.
    - *Old documents.* `TripRequest`'s before-validator moves
      `start_time_overrides` and `spare_time_taken` into `day_terms`;
      `RequestRecord`'s moves a day's start quotes to
      `stated['day_terms.<day>.start_time']` (several joined with " / ") and
      drops a `spare_time_taken` key. No recorded run or fixture held a
      start-time quote.
    - *The record's keys.* `stated`, `assumed`, `derived` take a day's path
      (`day_terms.2`, `day_terms.2.start_time`, `day_terms.2.limits[.f]`); a
      path is accounted for by itself or a prefix; an unaccounted day value
      is named by its path. `start_time_overrides` left `LIST_QUOTE_FIELDS`.
    - *Amendments.* `day_terms` merges per day, a day's limits one level in,
      a day given null removed; a changed value needs words at its path or
      a prefix. An amendment naming a moved field is `amend_field_unknown`
      with `renamed` in its detail.
    - *A new save.* `save-request` refuses a draft whose request or accounts
      name a moved field holding a value (`request_field_renamed`).
      *Decided while building:* an empty one (`{}`, `[]`, null) is left out
      silently: every request ever recorded carries both empty, and a
      refusal there broke every scenario's first `save-request`.
    - *Fixtures and examples converted* (a reviewed change): the four
      scenario amendments holding a `spare_time_taken`, the multi-day dry
      run's patches, `example/request.json` and `request.full.json`.
    - *Text.* D-105's marker *Partly built*, D-99 and D-68's field names,
      request.md's provenance paragraph, the skill's §1 quotes and spare
      time lines.
    - *Verified:* `uv run pytest` 2272 passed, 3 expected failures; ruff
      clean. The replay: every scenario under HEAD with its own fixtures and
      under 0.61.1 with the converted ones, each request read through the
      new model, run paths and timings aside: 1104 documents of 1104
      identical, no step mismatched. `replay_versions.py` cannot show it,
      since it gives both versions today's fixtures and HEAD reads none of
      the converted ones (a tool candidate, beside slice 10b's two
      additions: each version its own fixtures, a stored shape read through
      the newer model).
    - *Not yet:* nothing reads a day's limits (chunk 2); the skill does not
      yet tell the planner to write them.
- **A day's own limits** (D-105; gap G4; items 2 to 4). Every limit with the trip's value
  and, where the rider states one for a day, that day's, read through
  `for_day(day)` as the start time is; a day's limit checked like any other; a request
  without one reads as today (owner: "backward compat"). It takes in the
  former note *One buffer for every day* (slice 9d's entry 17,
  `20261123T204155Z-single-day`: «use 30min of buffers to allocate to stops
  along way», the buffer down to about 10 min; trip-wide, so on several days
  a decision about one day's spare time would change every day's
  contingency). A stated 0 is a known zero, not an unknown (D-74). Every
  limit, not the time ones only (slice 9f rejected those alone), read
  through one per-day lookup as the start time is. The request's per-day
  values are a stored shape (§ *Stored shapes*).
  - *Seen in the first run* (`20261212T153038Z-multi-day-short`,
    2026-12-12): the rider gave «day 1 ride should end ~17:00 … day 2 ~19:00
    with all post ride activities». The planner answered «The tool can only
    store one finish time for the whole trip», and the rider settled on
    17:00 for both, which took two messages.
  - *Readers.* The split's search and day counts (`stage_proposal`,
    `day_split.bounded`, the minimum count), `variants`, `day_load`,
    `request`, `spare_time`, `checks_limits`, `pacing`, `day_stops`,
    `report`, `stage_outline`, `cli/stages` (found by a search over `src/`
    for the limit fields, 2026-12-13): each reads `for_day(day).limits`.
  - *The buffer flag* (item 9): `--buffer-minutes` fills only the days
    with no buffer stated, of their own or the trip's; refused only where
    every day has one.
  - *Done when:* a day's own limit is checked in place of the trip's on
    that day and nowhere else; a request with none gives what it gives
    today; a day count change carrying a day's entry unconfirmed is an
    issue naming it with its quote, and a day value for a day the split
    lacks a `propose-stages` warning (item 4; a test each).
  - *Before building:* a replay of the recorded single-day runs through
    the per-day lookup, every result identical.
  - **Built: the readers** (2026-12-13, 0.61.2, chunk 2; the read-back on a
    count change and the warning for a day the split lacks are chunk 3):
    - *The day's schedule.* `assess_day`, the one place a day is timed, reads
      `for_day(n)`: its start, its limits, and the pacing's buffer through
      `TripPacing.on_day`, which puts a day's own buffer in place of the
      trip's (source `request`). The split, the outline, the variant and
      `adjust-variant` all reach a day through it.
    - *The split.* `starting_split` takes a target per day
      (`day_targets`: the day's preferred distance, else the trip's, else
      an even share); `bounded` reads the trip's limits or any day's own;
      `_characteristics` and the previous-area target read the day's.
    - *The rest.* `spare_time` takes the request and reads each day's
      deadline from its own limits; `validate-plan`'s limit checks and
      `off_preferred_days_give_a_reason` read each day's (one figure in the
      message where every day shares it, unchanged); the report's
      *Your limits* line is each day's; `save-request` refuses a preferred
      distance past a day's own maximum, naming the day, and a day's limit
      alone is a limit stated.
    - *The flag* (item 9): `check_buffer` refuses `--buffer-minutes` where
      the trip states a buffer or every day of a stated count does; a day
      stating its own keeps it over the flag.
    - *Text.* D-105's marker (what is built, what is left), D-74's buffer
      bullet, D-68's deadline, the flag's help and the field's description.
    - *Tests.* Unit: a day's own preferred distance moves the starting
      split (40 km, not the trip's 60); a day's own maximum breaks only
      that day; a day's own buffer times only that day; the day targets and
      `bounded`; the flag's four cases; `on_day`; the request review's two.
      The `spare_time` and split tests take the new arguments.
    - *Verified:* `uv run pytest` 2280 passed, 3 expected failures; ruff
      clean; `replay_versions.py` against 0.61.1: no document differs in
      any of the 12 scenarios. The scenarios are single-day with no day's
      own value, so the replay shows only that nothing else moved; the
      per-day behaviour is the unit tests'.
  - **Built: a day count change** (2026-12-13, 0.61.3, chunk 3):
    - *The read-back.* `request_versions.day_count_issues`, in
      `save_issues` beside `lock_issues`: where the previous version held a
      count and this one changes it, each `day_terms` entry carried with the
      same words is `request_day_terms_unconfirmed` (error, refused), named
      with its values and its words (each account's key, and each
      agreement's `stated`). Kept is new words at `day_terms.<day>` (or a
      value changed with its own); dropped is the day given null.
    - *The split.* `stage_readings.days_beyond_split`, in `propose`'s
      issues: a day's entry past a count weighed (offered or asked) is
      `day_terms_beyond_split` (warning), naming the counts without it. Each
      count already read only its own days (`for_day` per day); a test now
      holds it.
    - *Decided while building:* a count first set (none before) reads back
      nothing, since with no count the day's number was the rider's own; a
      count cleared to none does read back. Confirmed is per entry, by its
      words changing, not per value. The refusal is an error, as a dropped
      lock is. All three in D-105's text.
    - *Text.* D-105: the marker, and a paragraph on the read-back and the
      split.
    - *Tests.* Unit: the read-back named with its words and refused on
      save; kept in words and dropped both pass; no count before, no change
      and no previous version read back nothing; spare time agreed read
      back with its words; the warning's counts and wording; a 2-day
      outline unchanged by day 3's own value, the 3-day one 45/45/30.
    - *Verified:* `uv run pytest` 2286 passed, 3 expected failures; ruff
      clean; `replay_versions.py` against 0.61.2: no document differs in
      any of the 12 scenarios. The multi-day run's 13 request versions
      (`20261212T153038Z-multi-day-short`) read back nothing: its count
      stayed 2 from v2. No recorded run changes a count with a day's entry,
      so only a driven run shows the planner reading one back (chunk 7's
      skill text first).
- **The opening asks while discovery runs, one thing per question** (the first
  run, `20261212T153038Z-multi-day-short`, 2026-12-12; with D-105's
  opening question).
  - *What happens.* The planner's first message came 249 s after the
    rider's. It first tried `sleep 60; cat <task output>; ls runs/<run>`,
    which the harness refused («Blocked: sleep 60 … use Monitor with an
    until-loop»). The owner saw the path cut to `runs/…` and read it as a
    reach for other runs. It then sat in one `until` loop from 15:31:04 to
    15:34:13. The questions it asked after that (start time, day count, a
    deadline) needed nothing from discovery. Question 2 asked three things:
    «How many days, or how far per day? … Is there a latest finish or
    deadline, such as a train home on Sunday?». The rider answered «No
    deadlines per day yet», which left the day's length open (next task).
    Owner: «while waiting for discovery results nothing else really happen
    … then I get 2 questions (which asked about 3-4 different things at
    same time)».
  - *Why.* The skill says «Read both responses before step 3.1»;
    procedure/request.md puts «what discovery leaves out» in the same
    opening. Together they hold the whole read-back until discovery
    returns, 205 s on this track and 3.5–5.6 min on the sweep's.
  - *Fix* (item 1): the read-back and the gaps the next step builds on go
    out while discovery runs, and discovery's facts follow in the next
    message. The harness reports the background command done, so no
    polling is needed. One question asks one thing; over several days the
    daily time frame (D-105) is a question of its own. Text only: the
    skill's §1 and step 3, procedure/request.md's opening (9f's A4 row
    1.1 amended).
  - *Done when:* in a driven run the first message reaches the rider
    before discovery returns, with no wait loop in the transcript, and
    each opening question asks one thing.
  - **Built** (2026-12-13, 0.62.0, chunk 7, text only):
    - *The skill.* Step 0: the opening never waits for discovery, no
      polling or wait loop, its facts in the next message. Step 1: one
      question asks one thing; the daily time frame its own question over
      several days; a finish given for the ride beside an evening activity
      is the whole day's end (item 9); a day's own values in `day_terms`
      with their path quotes, "no limit on a day" as V1 records it (item
      3); a count change read back (`request_day_terms_unconfirmed`). Step
      3: `left_out` in the first message after discovery returns. Step 3.1:
      `day_part` from the line's words only. Step 4:
      `day_terms_beyond_split`. Step 4.1: `none`, `no_deadline` (ask the
      time frame, never claim no room), `agreed`, `deadline_source`,
      `stages_stale`; `day_end_after_dusk` asked; a yes to an evening meal
      as a stop line in the same version.
    - *The procedure.* request.md: the opening not waiting for discovery,
      one thing per question, the daily time frame its own question, the
      finish with an evening activity, a count change read back. stops.md: the area decides, not the kilometre; the
      words outside it. research.md: no deadline is not no room; an evening
      past dusk asked; the evening meal's yes kept as a line. The skill and
      the procedure read side by side for §1, §3.1 and §4.1: the procedure
      names no field, command or code.
    - *The drawings.* workflow/skill.md and procedure.md: the opening not
      waiting for discovery, one thing per question, the time frame its own
      question, a count change read back.
    - *Markers.* D-105 and D-107's *Partly built* off, D-105's text holding
      the day entry's rules; D-68 carried none.
- **No deadline is not no room** (the first run,
  `20261212T153038Z-multi-day-short`, 2026-12-12; D-68, D-105).
  - *What happens.* The rider stated no finish. The planner wrote «Neither
    day has room to fill, so I'm not asking about spare time»; day 1 ended
    at 15:12 and the sun set at 21:03. The rider: «1st day has a lot of
    time to allocate, why are you claiming this???». The planner: «I read
    an empty "spare time" result as "no room"». Owner: it «should ask about
    more info to specify day length etc before claiming».
  - *Why.* D-68: «Neither set, no deadline and no entry», and «No room is
    no entry». In the response an unknown room and no room look the same.
  - *Fix* (item 5): an entry for every day, `no_deadline` among its
    outcomes, each naming its deadline's source and the minutes agreed (a
    response shape, shown to the owner before it is built); the skill
    reads `no_deadline` as the daily time frame still to ask (D-105), never
    as no room. Also `cli/stages`' message for a day without an entry,
    `stop_fit`'s room, `constants/result.py`'s wording, D-68.
  - *Done when:* every day has an entry, a day with no deadline one naming
    it, a day with no room `none` (a test each),
    and in a driven run the planner asks for the day's time frame instead
    of claiming no room.
  - **Built** (2026-12-13, 0.61.4, chunk 4; the shape approved by the
    owner: «if spare_time can track back to specific request version then
    it's ok»):
    - *The entry.* `stage_readings.spare_time` gives one per day: `outcome`
      (`ask`, `suggest`, `none`, `no_deadline`), `deadline`,
      `deadline_source` (`{field, from: day|trip}`, null with no deadline),
      `day_end_time`, `civil_dusk` (from the day's daylight, null where
      unknown), `buffer_minutes`, `room_minutes` (negative on `none`, null
      on `no_deadline`), `agreed` (the day's `spare_time_taken`, words
      included) and `windows` (empty on `none`).
    - *Back to the request version.* `propose-stages` already named its
      `request_record`; `adjust-variant` and `fit-stops` now name the one
      they read (the proposal's) and warn `stages_stale` where the run holds
      a newer one. *Seen:* route-2's step 63 (`fit-stops` after request v3,
      the selection still v2's) now warns: its recorded status changed to
      `warning` in `script.json`, a reviewed fixture change.
    - *Readers.* `fit-stops`: `fit_room_unknown` on `no_deadline`, worded as
      a time frame to ask; on `none` «none fit: the day has no room».
      `stop_fit`'s docstring. `constants/result.py`'s wording holds as it is
      (it names `suggest` only).
    - *Text.* D-68: the entry's keys, the request version, `no_deadline`
      and `none` in place of «no entry».
    - *Tests.* Unit: `none` with its figure and no windows; `no_deadline`
      with no room figure; the deadline's source per day (a day's own
      finish, the trip's duration) and the day's agreement; civil dusk known
      and unknown. CLI: `fit-stops` names its request and warns once a newer
      one is saved; the agreement in `propose-stages`' entry.
    - *Verified:* `uv run pytest` 2289 passed, 3 expected failures; ruff
      clean; `replay_versions.py` against 0.61.3: no document differs (the
      entry is in responses, not documents; the one status changed is
      route-2's step 63 above).
    - *Not yet:* the skill still reads only `ask` and `suggest` (chunk 7):
      until then a planner sees `none` and `no_deadline` entries with no
      instruction for them.
- **The evening at an overnight area** (D-107; gap G8; MD-8's evening half).
  Placement puts a stop inside the area a day ends in at that day's end, after
  the ride, counted outside its riding limit and inside the rider's day
  (D-39); the next morning only on the rider's line. Asked only where hours
  or dusk make it matter. Today a stop at a day's end is the next morning's
  (MD-8), so an evening visit lands on the wrong day.
  - *A place's scope, one function* (owner, 2026-12-11). D-107 and D-109
    are read together as research scope: a place is in day N's span, in a
    pinned night's area (shared by days N and N+1), or in day N+1's span.
    One function returns it, and placement (here) and the ranking (batch D)
    both read it. Placement puts an area's places on day N's evening by
    default. The area, not a kilometre, is the unit: where in it the rider
    sleeps is unknown (R-04), so "ahead of the night" inside it is unknown
    too; a kilometre rule, considered, was rejected for that.
  - *The area's size.* A run of 1 km bins each holding an overnight
    candidate within 4 km of the track (`route_table.overnight_areas`):
    6 km at most on `multi-day-short.gpx` (km 37–43), possibly 10 km or more
    through a town. A larger area widens the shared scope, bounded by each
    brief's quota; a length bound only if a run shows a brief crowded by one
    area.
  - *Known limit in V1:* riding inside the area to an evening stop is not
    counted; the stop is time off the bike (D-39).
  - *Seen in the first run* (`20261212T153038Z-multi-day-short`,
    2026-12-12): the rider asked for «post ride activities, walk around Town
    center … ~1h» in Żmigród. The walk was first placed before the day's
    end and counted as riding, then moved after the ride by hand. Day 1 ends
    at 17:56 against the rider's preferred 17:00, reported as a soft overrun
    «by design».
  - *Where today.* `day_stops.py` gives a stop at or past the day's last
    km to the next day (its two `at_km >= span.to_km and not last` tests),
    MD-8's cause; D-39's after-ride time exists (`legs.ride_position`,
    `day_load`'s `after_ride_minutes`), so only the assignment changes.
  - *The morning* (item 6): the stop reading's optional `day`, a stored
    shape (§ *Stored shapes*).
  - *Past dusk* (item 9): an info where the day's end with its time off
    the bike is after civil dusk, beside `finish_after_dusk`; a test.
  - *Done when:* a stop in the area a day ends in is placed after that
    day's ride, outside its riding limit and inside its day, and on the next
    morning only on the rider's line; the ranking and placement read a
    place's scope from the one function (a test each).
    `test_an_area_stop_is_the_arriving_days_evening` is added as a strict
    expected failure at the batch's start, its marker off with this task.
  - **Built** (2026-12-13, 0.61.5, chunk 5):
    - *Decided with the owner while building.* Item 6's day on the stop
      reading was dropped: a day number there would go stale on a day count
      change, outside chunk 3's read-back. The area's extent as the plan's
      evidence was rejected too: areas are built from overnight bins, and
      the first run's Żmigród castle (km 76.45) lay in «Żmigródek»
      (km 75–76), not the night's area (km 77–78). Instead each stop says
      which part of the day it is in, `day_part` (`ride`, `before_ride`,
      `after_ride`; owner: «position is already ambiguous»), so which time
      it counts in. Set by the rider's words first (an optional field on
      the stop reading), then the area, then the kilometre.
    - *The scope.* `day_stops.day_part_on`: a stop in the area of the night
      the day ends at is this day's, `after_ride` (unless the words say
      `before_ride`: the next morning); in the area the day starts from, the
      day before's (unless `before_ride`); elsewhere the kilometre, as
      before. `_additions` and `_decided` read it, so the schedule's
      additions and the placed stops agree; batch D's ranking is to read it
      too.
    - *Every reader of the part.* `legs.part_position` (the part where set,
      else `ride_position`) in `day_load`, `stops` (placement order and
      clock: an after-ride stop is reached when the riding ends, so its
      hours are read then) and `checks_limits` (`validate-plan`).
      `PlannedStop.day_part` and `StopAddition.day_part` store it.
    - *Past dusk.* `day_end_after_dusk` (info, the owner's wording
      approved): the riding ends by civil dusk, the day's end with its time
      after the ride does not; silent where `finish_after_dusk` speaks.
    - *Tests.* `test_an_area_stop_is_the_arriving_days_evening` first as a
      strict expected failure (it failed: the walk was day 2's), marker
      off. Then: a stop in the area before the night's km is the evening;
      `before_ride` in the words is the next morning; `after_ride` in the
      words holds outside the area, a plain stop beside it riding; each
      placed rider stop records its part and the evening walk is reached at
      the riding's end (11:40, not its km's 11:35); `validate-plan` reads a
      stop's part over its km; the evening past dusk with the finish before
      it.
    - *Verified:* `uv run pytest` 2296 passed, 3 expected failures; ruff
      clean. `replay_versions.py` against 0.61.4: 3174 `day_part` keys
      added (readings, stage proposals, plans), and one new info in route-1
      and its variants: `day_end_after_dusk`, «Day 1 ends at 16:36, with
      100 min after the ride, after civil dusk at 16:31» (the recorded
      Świdnica visit, 2026-11-28); nothing else differs.
    - *Not done:* the sweep over the three example tracks' areas (the
      evening meal task's *Before building*): the scope is now the area plus
      the rider's words, so how many places an area's scope holds is batch
      D's question with the ranking. The skill does not yet read the part
      from the rider's words (chunk 7).
- **A rider's yes to an evening meal reaches the plan** (the first run,
  `20261212T153038Z-multi-day-short`, 2026-12-12; with D-107).
  - *What happens.* The planner asked «do you want me to place a day 1
    evening meal or the day 2 Głogów meal at a chosen place?» and the rider
    answered «2 yes». The next two messages went to research and its budget,
    and plan v2's day 1 held no meal. The rider asked again after the plan:
    «add meal stop in zmigrod, doesn't have to be specific place» (plan v3).
    Owner: «meal proposition in zmigrod was skipped».
  - *Why.* A yes without a place or minutes has nothing to save. The skill
    records such an answer nowhere, so it was lost between rounds. The
    meal offered with its places (slice 11a § *The meal offered as a choice,
    apart from research*) is the same gap on one day.
  - *Fix* (item 7): an evening meal the rider agrees to at an overnight
    area is a `mandatory_stops` line in their words, resolved to the area,
    placed on that day's evening by D-107 at the rider's food minutes, its
    place chosen from the options shown or left open. A finish the rider
    gave for the ride is then recorded as the whole day's end, the meal
    or walk included, and read back (item 9; the skill's §1).
  - *Done when:* in a driven run, a rider's yes to an evening meal is a stop
    on that day's evening in the next plan saved.
  - *Before building:* the scope function run over the overnight areas of
    the three example tracks (with batch A's sweep): how many places each
    night's shared scope holds, and the longest area.
  - **Built** (2026-12-13, 0.61.6, chunk 6):
    - *Found while building.* An evening meal line in the night's area,
      before the night's km, was taken by the merge of the ride's breaks as
      the day's meal (its kilometre within the riding): day 1's own meal was
      gone and the evening meal sized as the ride's share (15 min). The
      merge read a stop's kilometre, not its part of the day.
    - *Fix.* `stop_marks.merge_marks` leaves out an addition whose
      `day_part` is `before_ride` or `after_ride`. An evening meal with no
      figure then takes the meal rhythm's minutes, else A-12's meal (30 min),
      as an off-ride meal line already did; the day keeps its own meal.
    - *Decided while building:* no new outcome. A line naming the night's
      town resolves to a position in it (D-83), with the town's food places
      as options at resolve-stops and the food in reach as the stop's
      alternatives; with chunk 5 it is the evening. Batch A's area outcome
      stays a day end's only: an area named for the nearest settlement has
      that settlement outside it, and the words ("evening meal") give the
      reading `after_ride` wherever the town lies.
    - *Text.* D-107: the evening meal bullet.
    - *Tests.* Unit: an evening meal in the night's town is after the ride
      at 30 min, its café the alternative, and the day's own meal stays.
      Without the fix it fails: the day has no meal of its own.
    - *Verified:* `uv run pytest` 2297 passed, 3 expected failures; ruff
      clean; `replay_versions.py` against 0.61.5: no document differs (no
      recorded run has a stop marked off the ride before its day's end).
    - *Not done:* the skill writing the yes as a line (chunk 7); the
      options from the whole area rather than the stop's window (left to
      batch D's ranking with the scope).
- **The buffer's shape** (*V2*, owner 2026-12-11: "flat in V1, review it again
  in V2; it can be handled and edited to smaller value on rider request, so
  not an blocking issue"; from slice 9c, raised 2026-11-14).
  `DEFAULT_BUFFER_H` is one flat figure a day, so a 2-hour day and an 8-hour
  day get the same contingency; kept flat «until a run shows a short day hurt
  by it» (owner, 2026-12-08). Open: whether a flat buffer is the right shape
  (D-68 uses it as its threshold), and whether the buffer is stated only where
  it changes something (needs an end time without the buffer from code).

### C. The overnight area: stated as an area, with its name, source and facts

V1 (§ V1 scope, *Overnight area*): the area's source, the facts the
outline shows, MD-5; the area's name moved to batch A (2026-12-11). The
camping category is V2 (owner, 2026-12-11).

**Decided before building** (2026-12-14; the recommendations approved by the
owner):

1. *The judgement's area keeps code's figures.* A judgement's `overnight`
   replaced the variant's whole, so the planner retyped its kilometre, offset
   and source ids (the first run did, correctly); an offset left out made the
   day's detour unknown. The judgement gives the name, rationale and
   uncertainties; kilometre and offset stay code's, sources are combined.
2. Every day but the last needs an area, so a multi-day plan with none now
   warns too.
3. An area cites the discovery records of its places to stay, its naming
   settlement and each category it counts, filled where `propose-stages`
   builds it rather than at `save-plan`, which already copies cited sources.

**Built** (2026-12-14):

- **0.62.1, the code:** `overnight_is_area`, `stage_proposal`'s area sources,
  `judge_variant_day`'s merge, the judgement's field description and example;
  D-57 and D-59.
  `test_a_sound_multi_day_plan_draws_no_overnight_warning` passes, its marker
  off. *Verified:* `uv run pytest` 2303 passed, 2 expected failures; ruff
  clean; `replay_versions.py` against 0.62.0: no document differs (the
  scenarios are single-day); `validate-plan` on a copy of
  `20261212T153038Z-multi-day-short`'s plan v4 no longer warns of day 2.
- **0.62.2, the text:** the skill's §7 (what a judgement's area holds, none on
  the last day) and §4.1 (the area's services on the rider's ask, which
  chunk 7 had left out), procedure §9, the skill's drawing.

**Batch C built** (2026-12-14, 0.62.2). The camping category is V2; the
timeline row and the map are slice 11's. Left to the driven run with batch
B's checks: a plan saved with no area warning and no figure of the area
retyped; the evening's food researched only where asked.

- **The area itself** (R-04; with the outline, batch A). Proposed by code from
  the discovery pass, stated as an area with what it offers, never as a
  property or a booking. *Decided:* a property of `propose-stages`' output
  (its `areas` list, already in the document), not a command of its own. Its
  facts for the outline: the name (batch A), the services and sights counted,
  the detour (batch A). *Its relation to the settlement:* an overnight area may be the
  settlement 8b states a decision over (D-83, D-84); docs/plan/engineering.md
  § *A settlement is a category* keeps the bound on its wording.
- **MD-5. Warnings on a sound multi-day plan.** `overnight_is_area` warns that
  the last day has no overnight area, which by construction it never has.
  `claims_have_sources` warns for each proposed area, whose `source_ids` are
  empty unless the judgement fills them, though the discovery pass holds the
  source. Test: `test_a_sound_multi_day_plan_draws_no_overnight_warning`.
- **An overnight area's source looked up by script** (from slice 9d,
  2026-11-30; MD-5's second half on a single day). Smoke run
  `20261130T115157Z` (route 1, 0.35.0), turn 77: `claims_have_sources` warned
  of the day's overnight area, and the coordinator ran `python3 -c` over
  `places/sources-001.json` to find `osm-settlement-1`, against D-94, and saved
  the plan twice. *Fix, proposed:* with MD-5, `save-plan` fills an overnight
  area's source from the discovery pass, as it fills the stops'.
- **Overnight places that need the rider's own equipment, on request**
  (owner, 2026-11-30; *V2*, owner 2026-12-11: to future/v2.md, § *To sync*). `overnight` holds `camp_site`,
  `caravan_site`, `alpine_hut` and `wilderness_hut` beside hotels and hostels
  (`constants/places.py`). Proposed: a category of their own, on demand like
  `water` or `toilets`, named in `preferences.extra_categories` (D-84); its
  name, and whether a camping trip makes it the overnight category rather
  than an addition, are V2's design.
- **The area's services: the rider's ask** (D-88, B2's decision): the
  evening's food and other services at the area are researched where the
  rider asks, otherwise told as the area's mapped counts. No trigger of its
  own in V1 (V2: future/v2.md, beside MD-7).
- **Synced with slice 11** (its § *To sync with slice 10*): the overnight
  area's row in the timeline, with its name and source (R-04); the map over
  several days, each day told apart and its end marked.

### D. Research per day, in one store for the trip

V1 (§ V1 scope, *Multi-day research*): MD-3, MD-4, the store (D-109). The
cap counted at delegation, `plan_inputs_are_current` and MD-3's first form
moved to batch 0 (2026-12-11).

**Decided before building** (owner, 2026-12-14; each checked against what a
later batch already solves):

1. *`overnight` in the first pass* (§ *From the second multi-day run*): where
   the rider's first message says several days, the request is saved before
   step 3. Skill text; D-84 unchanged.
2. *A stop in a night's area meant for the ride:* where the rider's words say
   it is on the ride, its kilometre picks the day, past the night the next
   one. Built with the ranking's scope.
3. *A day never researched while others are:* no check built now; the day
   loop may leave no way to it. The closing run shows whether it happens, and
   `test_days_never_researched_are_reported` stays an expected failure until
   then (*Done when* 5 counts it).
4. *Schedules:* an optional field on the `hours` claim in map-data hours
   syntax, beside the prose. Reuse is the aim: a schedule is asked wherever a
   source gives one, and a place it answers for a new date is not researched
   again. Worker trials on the owner's go.
5. *How messages group the days:* one day per message (owner, 2026-12-14,
   § *Design of the rest*, decision 4); verified in the closing run.

**Build order** (a patch bump each): the small chunk (decision 1, the opening
asking each thing once, a day count the rider is unsure of left open with
their words noted); the cap per day and a plan reading its own day's ranking;
the one store; the ranking and briefs by scope with decision 2, and
`query-research` by span; schedules; the skill's day loop (a
minor bump).

**Built** (2026-12-14, 0.62.3, the small chunk, text only): the skill's step 0
(the request saved before discovery where the first message says several
days), §1 (each thing asked or offered once; an unsettled day count left out
of `days`) and step 3; procedure §1; the skill's drawing. *Checked before
writing:* a request holding only the first message's facts saves, its start
time `assumed`, and an amendment with the rider's time clears the assumption;
decision 1 had not said a start time is required. *Not shown:* a driven run.

**Found in preparation** (2026-12-14, read against 0.62.2; verify before
relying):

- *The store (0.62.5).* `cli/merge_research.py` refuses on any
  `unanswered_topics`; `variants.research_not_merged` compares the merge with
  the plans and needs reading per day. Before building: the recorded runs with
  two research plans merge the same.
- *Scope (0.62.6).* `rank-candidates` ranks the day's kilometres only
  (`ranking.py`, `from_km <= at_km <= to_km`). `day_stops.day_part_on` returns
  a stated `ride` in the end area for the arriving day, past the night too:
  decision 2 changes that.
- *Schedules (0.62.7).* The sampled research `hours` values of four recorded
  runs are free prose, none in the syntax `hours.py` reads.
- *Two tests not yet added,* though § Batches says they were:
  `test_a_day_merges_while_another_day_is_researched` (added in 0.62.5) and
  `test_query_research_reads_a_days_span` (0.62.6).

**Built** (2026-12-14, 0.62.4, the cap per day and a plan's ranking):

- *The cap:* `save-research-plan` counts only the plan's day's earlier plans
  against the budget; `merge-research` warns `research_cap_reached` per day,
  against that day's first plan's cap. D-64, D-106 and A-17 amended.
  `test_every_day_gets_its_research` passes, its marker off.
- *The ranking:* a plan reads the newest ranking of its own day; a day with
  none is `research_plan_without_ranking`, and `research_ranking_other_day` is
  removed.
- *Verified:* `uv run pytest` 2306 passed, 1 expected failure; ruff clean.
  `replay_versions.py` against 0.62.3: only the research plans' `cap_reason`
  differs. Read-only on the recorded runs: single-day caps unchanged;
  `20261214T082706Z` plan 3 (day 3) 40 for 16, `20261212T153038Z` plan 2
  (day 1) 40 for 28.
- *Seen, not built:* nothing checks that a day's ranking covers the plan's
  span, so one made before a re-pin is accepted (before, only where it was
  also the run's newest). D-106 leaves making it again to the planner.
- *Not shown:* a driven run.

**Design of the rest** (2026-12-14, read against 0.62.4; the owner's
decisions are listed at the end of this block, decided 2026-12-14).

*What the recorded runs show* (read-only, both multi-day runs and every
recorded run with a research plan):

- *Merges.* Both multi-day runs merged once, after every day was researched:
  `20261212T153038Z` merged twice (after plans 4 and 6), `20261214T082706Z`
  once (after plan 4). D-71's refusal never held a day back, because the
  planner researched every day before §6. The day loop (D-106) is what makes
  it hold one: day 1's §6 runs while day 2's workers are out.
- *Plans.* No recorded run has a superseded plan answered only in part: eight
  superseded plans, each answered in full or not at all. So "join every
  result" and "join every plan answered in full" merge the same on every
  recorded run.
- *Places on two days.* No place was planned on two days in either run.
  The scope moves two named places: `20261214T082706Z`'s Zamek Bąkowiec
  (km 71.8, day 2's sights rank 1) and Kawiarnia przy Zamku (km 71.9, day 2's
  services rank 14), both in Lgotka's area (km 69–73) past the night's
  km 71. Rabsztyn's area (km 123–124) and Żmigród's (km 77–78) lie before
  their nights' kilometre, so nothing of theirs moves.
- *Dates.* Every recorded brief carries a `ride_date` (42 briefs).
- *Schedules.* Of the 41 distinct researched `hours` values, 25 name days and
  a time range a schedule can hold («Mon-Fri 09:00-15:30, Sat-Sun
  09:00-16:00», «Dec–Feb: Mon–Sat 10:00–15:00; Sun and holidays
  12:00–15:00»); the other 16 are «weekends only», «seasonal, no dates» or
  no hours at all, which stay prose and unknown on another date.
- *Rankings.* `20261214T082706Z` ranked 10 times for 3 days,
  `20261212T153038Z` 12 times for 2.

*Found in the review of 0.62.1–0.62.4* (2026-12-14):

- `prefetch-references` and `query-ranking` read the run's newest ranking of
  any day (`document_read(run, RANKING)`), while `save-research-plan` now reads
  its day's. D-106 ranks and prefetches every day once the split is pinned, so
  a prefetch run after the last day's ranking fetches only that day, and
  `query-ranking` for day 1 lists day 3. Their `--ranking` path option is
  named by no skill, procedure or test.
- The rankings are one revision series for the run: day 2's ranking row
  `supersedes` day 1's, and D-44's "unchanged, not written" compares a new
  ranking with the newest of any day. Nothing reads a ranking's `supersedes`
  today (`superseded_inputs` reads the plan's own inputs), so nothing is
  wrong yet; `_day_ranking` reads every ranking file newest first to find a
  day's.

**0.62.5 — the store.**

- *The rule:* a merge joins every saved result, never refuses for a topic
  unanswered, and names each day's newest plan that still has one; §6 is
  refused only on a day whose own research is open or not yet merged.
- *What changes:*
  - `merge-research` drops D-71's refusal; the merge names its open plans
    (`open`, below). `validate-plan`'s `research_answered` is unchanged: a plan
    left unanswered fails the plan.
  - `adjust-variant`'s `research_not_merged` reads per day: refused where a day
    the draft adjusts has its newest plan open, or answered by a result the
    newest merge does not join. Another day's open plan refuses nothing.
    `adjust-variant` keeps adjusting the whole variant from its draft.
  - A finding says the dates it was researched for (`on`), read at the merge
    from the brief it answered (worker and plan version), never written by
    the worker. A topic with no brief (D-70) has no candidates, so no findings.
  - The three claims that depend on the date (`access`, `hours`,
    `water_available`, each "on the ride date" in its description) are merged
    per date; `identity`, `visit_forms` and `visit_minutes` as today. Findings
    for different dates are never compared (D-109); for one date, D-76's merge
    as it stands.
  - One reader for a dated claim, `claim_on(candidate, claim, date)`: the
    briefs' `_settled` (a claim settled for day 1's date is asked again for
    day 3's), `query-research`, `claim_counts` and the merge's
    contradiction report.
- *Model changes:* `CandidateFinding.on: list[date]`;
  `MergedCandidate.claims_on: dict[date, dict[Claim, ClaimFinding]]` beside
  `claims`, which keeps the three undated claims (decision 1);
  `MergedCandidates.open: list[OpenPlan]` (`research_plan`, `day`, `topics`).
- *Cases added:* a merge with an open plan; §6 refused per day. *Removed:*
  the merge's refusal, and the one-run rule of `research_not_merged`.
- *Expected differences* (replay against 0.62.4): every recorded merge joins
  the same results; its dated claims move from `claims` to `claims_on` under
  the brief's date; every finding gains `on`; `open` is empty. Nothing else.
- *A merge written before 0.62.5* has dated claims under `claims` and no
  date to file them under. Readers refuse it with `research_merge_outdated`
  ("run merge-research again"): the results and briefs it was made from are
  in the run, so the new merge is the old one re-read. Replays merge again
  anyway.
- *Done when:* a merge with another day's plan unanswered writes the store
  and names the open plan, and `adjust-variant` on the merged day passes
  while on the open day it is refused
  (`test_a_day_merges_while_another_day_is_researched`, added as a strict
  expected failure first); two findings on one place for different dates
  both stand, neither `contradicted`; the replay shows only the expected
  differences.
- *The re-check* of one date is V2's (decision 2): a moved date is researched
  for its new date, and both dates' findings stand.

**Built** (2026-12-14, 0.62.5, the store):

- *Code:* `merge-research` merges every saved result, names each open plan
  (`MergedCandidates.open`, `research_plan_open`, warning) and stamps each
  finding with its brief's date (`CandidateFinding.on`); `access`, `hours`
  and `water_available` (`ClaimRule.dated`, `DATED_CLAIMS`) are merged per
  date into `MergedCandidate.claims_on`, read by `claim_on`; the briefs'
  `_settled`, `query-research` (its rows gain `claims_on`), `claim_counts`
  and the contradiction report read them per date. `adjust-variant`'s
  `research_not_merged` reads `results_not_merged` and `open_plans`.
- *Decided while building:*
  - The adjustment's rule is not "per adjusted day" alone: a draft names
    breaks, not the day a call is for, so a draft adjusting nothing would
    pass on a stale merge. Refused where any saved result is missing from the
    newest merge (merging again always mends it), and where the draft adjusts
    a break of a day whose plan is open. D-71 rewritten so.
  - A merge from before 0.62.5 does not read: `MergedCandidate` refuses a
    dated claim under `claims`, its message saying to run `merge-research`
    again. Readers report it as `research_unreadable` with that message; no
    separate `research_merge_outdated` code (one rule, one message).
  - A brief with no date (a request with no start date) leaves its
    findings' dated claims on the finding, unknown on every date, with
    `merged_claim_undated` (warning). Every recorded brief has a date (42).
  - The merge's row names the briefs in `derived_from`: they give the dates.
- *Tests:* `test_a_day_merges_while_another_day_is_researched` added as a
  strict expected failure over a new dry-run order (`day-open`: day 1
  answered, day 2 planned), seen failing, passing now with the marker off;
  unit tests for findings on different dates, an undated dated claim, an old
  merge refused, the open plan and results not merged; CLI tests for the
  open plan named, a dated claim under its brief's date, and `adjust-variant`
  refusing a result saved since the merge and only the open day. Three tests
  of the old refusal rewritten to the rule.
- *Verified:* `uv run pytest` 2313 passed, 1 expected failure
  (`test_days_never_researched_are_reported`, decision 3); ruff clean.
  `replay_versions.py` against 0.62.4: every scenario's merge differs only by
  the expected four kinds (route-1: `claims/access` removed 7,
  `claims/hours` removed 8, `claims_on` added 8, `findings[]/on` added 8;
  `open` added), nothing else in any scenario.
- *Not shown:* a driven run; two dates for one place in a real run (needs
  0.62.6's briefs).

**0.62.6 — scope: the ranking, the briefs, the readers of a ranking, and
`query-research`.**

- *The rule:* a place's day is `day_part_on`'s with no words: in the area a
  day ends in, the arriving day's; elsewhere its kilometre's. A ranking
  ranks its day's places, and each reader of a ranking reads its day's
  newest.
- *What changes:*
  - `rank-candidates --day N` keeps the places `day_part_on` gives day N:
    the span less the area it starts in, plus the area it ends in past the
    night's kilometre. A place in the start area is cut as the day before's
    (`cut: "evening_before"`, counted in `cut_counts` as any cut is), so the
    planner sees why it is not offered.
  - Decision 2: in `day_part_on`, a stop whose stated part is `ride` is placed
    by its kilometre, the area rule skipped: before the night's kilometre the
    arriving day's ride, past it the next day's.
  - A place in a night's area goes into the arriving day's brief (it is in
    that day's ranking) with both dates asked for its dated claims: the
    brief's candidate carries `dates` (the evening's and the next morning's);
    its findings are filed under both (`on`). A place another day's research
    holds for the asked date is not briefed again (`_settled` through
    `claim_on`); for a new date only its dated claims are asked.
  - `prefetch-references` and `query-ranking` take `--day N` (default 1, as
    `rank-candidates`), reading that day's newest ranking; `--ranking` goes.
  - `query-research --day N`: the candidates whose place is day N's by the
    same function.
  - The rankings become one series per day: written with the day as
    discriminator, `places/ranking-day-<N>-v<V>.json`, so a day's newest is
    `latest_document(RANKING, day)`, a row supersedes only its own day's,
    and D-44's "unchanged" compares within the day (decision 3).
- *Model changes:* `RankedPlace.cut` gains `evening_before`;
  `BriefCandidate.dates: list[date]` (empty: the brief's `ride_date`).
- *Cases added:* a stated `ride` in an area; a brief candidate with two dates.
  *Removed:* a place in two days' rankings; the ranking readers' "newest of
  the run".
- *Expected differences* (replay against 0.62.5): in `20261214T082706Z`, day 1's
  ranking gains Zamek Bąkowiec and Kawiarnia przy Zamku, day 2's lists them
  cut as `evening_before`; ranking file names; nothing else in the recorded
  runs.
- *Done when:* a place in a pinned night's area is in one brief, the arriving
  day's, with both dates, and the next day's ranking lists it cut as the
  evening before; a stop whose rider said `ride` past the night is the next
  day's ride, before it the arriving day's; each day's prefetch and
  `query-ranking` read that day's ranking whatever was ranked since;
  `test_query_research_reads_a_days_span` (added as a strict expected failure
  first) passes with `--day`.

**Built** (2026-12-14, 0.62.6, scope):

- *Code:* `day_part_on` takes the day's kilometres and places a stated
  `ride` by its kilometre (decision 2); `day_areas` finds the areas a day
  starts from and ends in. `rank_candidates` reads a place's day through
  it: the end area's places are the day's, past `to_km` too; the start
  area's are cut `evening_before`. Rankings are written per day
  (`ranking_series`, discriminator `day-<N>`) and read by `day_ranking`:
  `save-research-plan`, `prefetch-references --day` and `query-ranking
  --day` (`--ranking` removed). `save-research-plan` hands the brief the
  end area's kilometres and the next day's date; `BriefCandidate.dates`
  holds both for a place in the area, and the merge files that
  candidate's findings under both (its own dates over the brief's).
  `query-research --day` keeps a day's places by the same function.
- *Decided while building:* a claim is settled for a candidate only where
  it is settled for every date it is asked for (`_done`), so an evening
  place researched for the evening alone is asked again for the morning.
  The worker gives one value per claim for both dates, saying what holds
  on each (research-worker.md); a value code reads per date is 0.62.7's.
- *Tests:* unit tests for `day_part_on` in a night's area (the area, a
  stated morning, a stated ride before and past the night), `day_areas`,
  the ranking (Bąkowiec's case: day 1 ranks it past the night, day 2 cuts
  it `evening_before`), the brief's two dates and the evening place asked
  again, the merge filing one answer under two dates; CLI tests for each
  day's `query-ranking` and prefetch reading its own ranking after both
  were ranked, a day never ranked named, and
  `test_query_research_reads_a_days_span`. Written after the code, not as
  a strict expected failure first: before 0.62.6 none of the three readers
  took `--day`, so each test fails at 0.62.5 on the option alone. Four
  tests' file names updated.
- *Verified:* `uv run pytest` 2327 passed, 1 expected failure; ruff clean.
  `replay_versions.py` against 0.62.5 (12 scenarios, all held, no
  errors): only the ranking file names (and the names cited by briefs,
  prefetches and plans) and an empty `dates` on each brief candidate;
  every scenario is one day. On a copy of `20261214T082706Z` reopened,
  each day ranked again: day 1 ranks Zamek Bąkowiec (km 71.8, night at
  km 71) 8th and Kawiarnia przy Zamku 36th; day 2 cuts both
  `evening_before` (8 sights and 1 service in all); ranking day 1 again
  writes nothing (unchanged within its series).
- *Not shown:* a driven run; a brief with two dates in a real run (the
  scenarios are one day, and the two-day CLI fixture's request has no
  start date, so its next date is unknown). The file budgets: 
  `research_merge.py` 807 lines and `models/research.py` 812 (budget 800,
  a warning).

**0.62.7 — schedules (decision 4).**

- *The rule:* a schedule a source gives is kept with the `hours` claim in the
  map-data syntax and read for any date; a date it gives no rule for, or that
  its source's `applies_to` does not cover, is unknown, never closed.
- *What changes:*
  - `ClaimFinding.schedule: str | None` on `hours` only, beside the prose
    value; `save-worker-result` keeps one `hours.py` cannot read and warns
    (`worker_schedule_unreadable`); it reads unknown (D-04).
  - `claim_on(..., "hours", date)`: the date's own findings first; else a
    finding whose schedule `hours.evaluate` reads for the date, its sources'
    `applies_to` not excluding it; else unknown. A schedule naming months
    (`Dec-Feb Mo-Sa 10:00-15:00`) answers only inside them: OpenStreetMap
    reads an unnamed month as closed, research may not.
  - The brief asks for the schedule where a source gives one;
    research-worker.md's contract and the worker's example gain the field.
- *Cases added:* a schedule read for another date; one it cannot read.
- *Premise to test:* the 25 schedule-bearing values above written in the
  syntax by hand and read by `hours.py`; any its reader rejects that a page
  commonly writes (a holiday rule, «last entry 15:50») is listed before the
  worker is asked for it.
- *Done when* (as above): a claim with a schedule is read again for another
  date without new research; a one-date claim, or a date outside the
  schedule, is unknown on the new date; a schedule `hours` cannot read is
  unknown. Worker trials (testing § 7) on the owner's go, before the minor
  bump.

**Built** (2026-12-14, 0.62.7, schedules; the worker trials not run):

- *Code:* `ClaimFinding.schedule` (hours only, left out of a stored claim
  where null); `hours.schedule_unreadable` and `schedule_answers` read it
  with `evaluate`'s own rule reader; `save-worker-result` keeps a schedule
  it cannot read and warns (`worker_schedule_unreadable`); the merge keeps
  the periods its sources state (`CandidateFinding.schedule_applies_to`,
  from the result's sources); `hours.claim_for` reads a claim for a date,
  the hours from a schedule where the date has no finding of its own; the
  briefs' `_done` reads through it, so hours a schedule answers are not
  asked again. `period_covers` is `Source.covers`' reading as a function.
  The worker's example carries a schedule; research-worker.md says how to
  write one.
- *Decided while building:*
  - The fallback is `hours.claim_for`, not `MergedCandidate.claim_on`: a
    model imports no core module (D-102's layers). `claim_on` stays the
    stored findings, and `query-research` shows those.
  - Only a `lead` or `confirmed` schedule is read, with its own status. Two
    that differ on the date read `contradicted` (D-76).
  - Within the months a schedule answers, a weekday no rule names reads as
    the syntax does, shut; the worker is asked to write closed days as
    `off` and a season's months on every rule they bound.
  - A period is read from the result's own sources only; a source the
    worker cited from the run's records gives none.
- *The premise:* of the 25 schedule-bearing values, 20 are written in a
  form `hours` reads (18 distinct schedules, in
  `tests/unit/test_research_schedules.py`). Five are not, for three
  reasons the pages give: a closure on one date of the year («closed 24
  Dec», «1 Nov», in 3 values), a rule tied to Easter («Good Friday»,
  «Easter Sunday», in 2 of them) and a season bounded by days within
  months («23 Sep–1 Dec», in 2). Those stay unknown on another date. Three
  values give fixed tour entries («11:00, 13:00, 15:00»), which a schedule
  holds only as a range: written so, the entry times stay in the value.
- *Tests:* the premise; a schedule naming months answering only inside
  them; a claim read for another date from its schedule; a one-date claim,
  a date outside the months and an unreadable schedule unknown; a period
  excluding the date; two schedules contradicting; a schedule on another
  claim refused; the merge keeping the periods; the intake keeping and
  warning of an unreadable schedule; a brief not asking hours a schedule
  answers.
- *Verified:* `uv run pytest` 2360 passed, 1 expected failure; ruff clean.
  `replay_versions.py` against 0.62.6 (12 scenarios, all held, no errors):
  only `schedule_applies_to: []` added on each merged finding (90); no
  recorded result carries a schedule.
- *For the trials:* the run benchmark counts, per worker, the hours
  answered, those carrying a schedule and those `hours` cannot read; the
  worker trial's spread shows the three. testing § 7 asks for the *before*
  set (0.62.6, which writes no schedule) run on the same day as the
  *after* set, each from its own worktree.
- *Not shown:* whether workers write schedules, and readable ones: the
  worker trials (testing § 7), on the owner's go, before the minor bump.
  The file budgets: `models/research.py` 836 lines, `research_merge.py`
  817 (budget 800, a warning).

**Built** (2026-12-14, 0.62.8, the reader's dates of the year; owner:
"extend the reader first, then run the trials"):

- *Code:* `hours` reads a date of the year and a span of them (`Dec 24`,
  `Dec 24-26`, `Sep 23-Dec 01`, `Dec 24-Jan 02` over the year's end), in a
  mapped value and in a research schedule alike; a schedule bounded by
  dates answers only between them, as one bounded by months does. A month
  before a time stays a month (`Dec 10:00-15:00`). Easter, years and week
  numbers stay unreadable. research-worker.md shows the dates and puts a
  one-date closure last, a later rule overriding an earlier.
- *The premise again:* 23 of the 25 schedule-bearing values are now
  written in a form `hours` reads; the two left name Easter (the
  fortress's «Easter Sunday», Kościół Pokoju's «Good Friday»).
- *Mapped values:* two recorded runs map a value with dates of the year
  (`Jul 01-Oct 13 …`, `Apr 15-Apr 30 …; May 1-Aug 31 …`); both read now,
  shut outside their dates as `Apr-Oct` already is, where they read
  unknown before. No scenario maps one: `replay_versions.py` against
  0.62.7 shows no difference.
- *Verified:* `uv run pytest` 2368 passed, 1 expected failure; ruff clean.

**The schedule's worker trials** (2026-12-14, testing § 7; owner: "extend
the reader first, then run the trials", a smaller *before* set: the empty
cases). *After:* 0.62.8 (0.62.7's commit, the reader's change copied in),
the four cases with baselines, 3 trials each. *Before:* 0.62.6, the empty
cases, 3 each, the same afternoon. Workers on `claude-haiku-5-5`.

- *The fixed cost* (empty cases, median, before → after): peak context
  sights 13,282 → 14,014, services 12,928 → 13,575 tokens (the schedule's
  paragraph, about 700); output, turns, time and cost unchanged within the
  spread.
- *`sights-constant`* (against its 0.48.0 baseline, a version gap): every
  hours answer carried a schedule (7 of 7 over 3 trials), each a whole
  year's — seasons, the Sunday and holiday rule, one-date closures. 5 of 7
  are unreadable, all for one reason: Easter (`easter off`, `easter -2
  days off`, the fortress's Easter Sunday and Kościół Pokoju's Good
  Friday). The two read are a palace's `Mo-Su 06:00-22:00` and one
  Kościół Pokoju schedule that left Good Friday out (wrong on that day).
  Labels unchanged (S-7 2/3, S-12 1/3, S-13 1/1, S-15 3/3); output 35.5k →
  40.7k, turns 9 → 14, worker 202 → 251 s, cost 0.166 → 0.157 (medians;
  the time and turns not separable from the version gap without a
  *before* set of this case).
- *`services-constant`*: no hours answered in any trial (nothing found to
  settle, as in the baseline), so nothing on schedules; S-11 0 of 3
  (baseline 1 of 3).
- *Not shown:* a brief with two dates (every case is one day).

**Built** (2026-12-14, 0.62.9, Easter in the reader; owner: "read Easter
in the hours reader, 0.62.9"):

- *Code:* `hours` reads a day from Easter Sunday (`easter`, `easter -2
  days`, `easter +1 day`), in a mapped value and a research schedule
  alike, by `easter_sunday` (the Gregorian computation, checked for six
  years); a `+` outside it (`08:00+`) stays unreadable. research-worker.md
  shows it; what stays unknown is school holidays, the sun, a year.
- *The premise again:* all 25 schedule-bearing values are now written in a
  form `hours` reads.
- *The trials read again, offline:* the 7 schedules the workers wrote all
  read; each gives 28 November's hours as its value says, and Kościół
  Pokoju's two with Good Friday read it shut. No new trial: the change to
  research-worker.md is one example, and the trials' schedules already
  used the syntax.

**0.63.0 — the skill's day loop (D-106).**

- *The rule:* once the split is pinned, rank and prefetch every day; then day
  by day its two rounds, its research plan and workers, its merge and its
  §6, the next day's rounds going on while a day's workers run.
- *What changes:* SKILL.md §4.1–§6 as a loop over days, calling the per-day
  commands above (`--day` on every ranking reader); its drawing
  (docs/development/workflow/skill.md) moved from the target to the
  one-day drawings' side, G5, G7 and G12 marked built.
- *How messages group the days:* one day per message (decision 4); another
  day's findings that ask nothing go in one line at the head of the next.
- *Done when:* the closing run (batch E) walks three days in order with no
  `research_plan_without_ranking`, no re-ranking that changes nothing, and
  `test_days_never_researched_are_reported` decided there (decision 3).

**Built** (2026-12-14, 0.63.0, the day loop; owner: "build the day loop
0.63.0"):

- *The skill:* step 4.1 opens with the loop over the days: every day ranked
  and prefetched after the pin; then each day in order through 4.1 to 6,
  its merge not waiting on another day's workers; the next day's first
  round while a day's services run; one day per message, findings that ask
  nothing a line at the head of the next; a trip's answer covering the days
  it fits; a day ranked again only where an answer reaches it. Steps 5a, 5c
  and 6 say the same where they act: every day's ranking at once, a merge
  per day (`open` naming the rest), an adjustment per day with the earlier
  days' kept in the draft.
- *The drawing:* docs/development/workflow/skill.md's "Over several days"
  is the skill as built, drawn from SKILL.md at 0.63.0; its messages one
  day per message; G4 and G8 marked built (batch B, 2026-12-13, the rows
  not updated then), G5 and G12 built; G9 and G10 left, batch E's.
- *D-106* marked built; its grouping line names the skill's choice.
- *A check by code:* the dry run's `day-loop` order (`research-day-loop`):
  every day ranked first, then per day its plan, its results and a merge.
  `test_the_day_loop_ranks_each_day_once_and_merges_each_day_in_turn`:
  three rankings and no more, each plan saved on its own day's ranking,
  each day merged before the next day's plan. Written with the order, not
  as an expected failure first: the commands it calls were built in
  0.62.4 to 0.62.6, so it passed on first run.
- *Not shown:* the loop driven by a planner, the messages it sends and
  what the rider waits on: the closing run's (*Done when* above), with
  `test_days_never_researched_are_reported` decided there.

**Decided** (owner, 2026-12-14: «claims_on map, re-check to V2, day
rankings, one day per message»; each a stored shape or what the rider sees.
The options are kept as they were put):

1. *A dated claim's place in the store.* A place researched for two dates
   has two answers for `hours`; the store has one `claims` entry per claim.
   - (a) `claims_on: {date: {claim: finding}}` for the three dated claims,
     `claims` for the rest. Adds a second map, each claim in exactly one of
     them. A single-day run files its dated claims under its one date.
   - (b) `claims` unchanged, holding the newest date's merge, other dates in
     `findings` only. No new map; but a reader of `claims["hours"]` without a
     date gets another day's answer: the briefs' `_settled` would skip asking
     day 3's hours because day 1's were settled.
   - Recommended: (a). Its trap-free read is the reason; the readers of a dated
     claim are four (`_settled`, `query-research`, `claim_counts`, the
     contradiction report).
2. *The re-check of one date* (D-109; *Done when* of the store). A moved date
   needs no replacement: its findings are for a new date and both stand
   (1a). What remains is a re-check of the same date for the rider's doubt,
   which no recorded run asked for; it needs a field on the research plan's
   candidate (`recheck: [claim]`), the brief asking a settled claim, and a
   merge case dropping the older findings from the merged claim.
   - (a) V2 (future/v2.md), D-109's line kept as V2's; the *Done when* drops
     it.
   - (b) In 0.62.5 as designed in D-109.
   - Recommended: (a): no run shows the need, and the date split already
     covers the case V1 has, the moved day.
3. *The rankings' file names*: `places/ranking-day-<N>-v<V>.json` in place of
   `places/ranking-v<V>.json` (run-layout.md). Removes the newest-first scan
   and a cross-day `supersedes`; a run read by replay ranks again, so no old
   name is read by new code. Recommended: yes.
4. *How messages group the days* (decision 5). The second run's feedback
   («multiple days to plan at same day can be overwhelming») was three days in
   one message; D-106's starting form joins two (day N's findings with day
   N+1's second round).
   - (a) One day per message: a day's findings told in that day's own
     message, or in one line at the head of the next where they ask nothing.
     About twelve answers before the plan over three days.
   - (b) D-106's joined form: about nine answers, two days in a message.
   - Recommended: (a), told findings excepted: the owner's feedback names
     the overload, and the closing run measures the answers and waits.

- **MD-3. Research plans per day, standing together** (D-106; gap G6).
  `save-worker-result` checks a result against the newest plan and brief.
  Three forms, one test each:
  - with three days planned and then delegated, day 1's result is refused
    (`worker_brief_mismatch`): `test_a_day_planned_before_the_next_keeps_its_brief`
    (built in batch 0);
  - with only day 3 answered, nothing says days 1 and 2 were never
    researched; the check is `research_answered`
    (`checks_run.check_research_answered`), cited, not built again:
    `test_days_never_researched_are_reported`;
  - planned and answered strictly day by day it works, and
    `plan_inputs_are_current` then warns that the earlier days' briefs were
    revised: `test_research_day_by_day_leaves_the_plans_inputs_current`.
  - *One day's workers beside another's* (D-106): the fix lets a day's plan
    stand while the next day's is saved. Every day's briefs in one message is
    V2's (future/v2.md, *Days planned in parallel*).
- **MD-4. A cap per day** (D-106, amending D-64). The cap runs out on day 3
  when each day delegates both topics: 17, 17, then 6 and 0, refused with
  `research_cap_exhausted` (A-17, D-64). Sights alone fit (12 a day). Test:
  `test_every_day_gets_its_research`.
  - *Decided* (owner, 2026-12-11): **40 retrievals per day, no carry-over**;
    the quotas (sights 12, services 5) stay per day. One day is the N = 1
    case, so a single-day run is unchanged; the longest trip
    (`MAX_DAY_COUNTS`, 4 days) can spend 160. Counted at delegation
    (batch 0).
  - *Evidence:* the 14 recorded single-day runs with worker results
    (`retrievals_spent`, read 2026-12-11): 12 spent 13–17 in one plan, sights
    at their quota of 12 every time, services 1–5; `20261209T160114Z` spent
    22 (a second services pass), `20261130T123033Z` 29 (sights twice). None
    reached 40: the quota binds, not the cap.
  - *Seen in a driven run* (`20261212T153038Z-multi-day-short`, two days,
    2026-12-12): the trip's 40 went 12 + 12 + 5 + 5 to both days' sights and
    services. The Głogów plan (day 2), saved first, took the last 6, and the
    Żmigród walk the rider had asked for (day 1) was refused
    (`research_cap_exhausted`). With 40 a day both would have run.
  - *Rejected:* 40 for the trip (MD-4's refusal on day 3); 40 × days shared
    across the trip (nothing keeps day 1 from taking day 3's); carry-over
    between days (a budget that moves, reported per day).
- **`merge-research`: the trip's one store** (D-109, amending D-71; gap G7).
  The merge already joins every result keyed by place (D-37); what ties it to
  days is D-71's refusal while any day's newest plan has a topic unanswered,
  which holds day 1's merge for day 2's workers. Needed: each merge joins
  every saved result and names each day's newest plan still being answered;
  findings for different dates kept apart (amending D-76). The re-check of one
  date is V2's (2026-12-14). It replaces the
  former note *the research merge per day through the commands is not
  verified* (D-71, unit tested only). Test:
  `test_a_day_merges_while_another_day_is_researched`. The store's
  versioning is a stored shape (§ *Stored shapes*).
  - *Done when:* the store's, in § *Design of the rest*, 0.62.5.
  - *Before building:* a replay of the recorded runs with two research
    plans (`20261209T160114Z`, `20261121T181202Z`), the merge identical.
- **The ranking and the briefs over the store** (D-107, D-109; gap G12).
  - *Found* (2026-12-11, ranking.py): a day's candidates are kept by
    `from_km <= at_km <= to_km`, so by kilometre a place falls on one day
    (both only exactly at the boundary). The duplication comes from the
    overnight area: an area at km 70 with sights at km 69 and 71 is split
    across days 1 and 2 by kilometre, while D-107 makes all of it day 1's
    evening; and after a re-pin a place moves to a day that has not
    researched it.
  - *Needed:* the ranking reads a place's scope from batch B's function,
    which reads the stop reading's `day` (batch B item 6) for an area's
    place the rider put on the next morning
    (owner, 2026-12-11). A pinned night's area is shared by its two days:
    its places go into the arriving day's brief (the days run in order, so
    day N's comes first) with hours asked for both dates, day N's evening
    and day N+1's morning, and day N+1's ranking marks them held. Placement
    then picks the day, so moving a stop between the evening and the morning
    needs no new research. Elsewhere by kilometre; a place the store holds is
    marked, briefed again only for its new date.
  - *Done when:* a place in a pinned night's area is in one brief, the
    arriving day's, with hours asked for both dates, and the next day's
    ranking marks it held.
  - *The claim and the worker:* where a source gives a schedule ("Mon–Fri
    09:00–17:00", "Apr–Oct"), the brief asks for it and the claim keeps it in
    a form `hours` reads, so a place moved to another date is read again,
    not researched again; a one-date claim is unknown on another date until
    re-checked; a schedule code cannot read is unknown (D-04). A change to
    the claim's value shape (D-76) and to research-worker.md's contract; the
    worker trials (testing § 7) run on it, on the owner's go. In V1 (slice
    9f, approved by the owner: «when possible assess when facts in wider time
    window»); built last in this batch. *Done when:* a claim with a
    schedule is read again for another date without new research; a
    one-date claim, or a date outside the schedule, is unknown on the new
    date; a schedule `hours` cannot read is unknown.
- **`query-research` by span** (gap found 2026-12-11). It filters by
  `--name`, `--ref`, `--status` only; with one store a day reads its research
  by its span, as `query-places` does (`--from-km`, `--to-km`). Test:
  `test_query_research_reads_a_days_span`.
- **Called once per day, nothing new** (read 2026-12-11): `rank-candidates
  --day N`, `prefetch-references --day N` (0.62.6), `fit-stops` (the draft names its
  day), `query-break`, `adjust-variant`, `export-days`, `save-plan
  --judgement`, `save-request --amend`, `find-places-along-route` (the
  overnight kind on a multi-day request), `query-places`. A call for every
  day at once only if the runs show the calls cost.
- **A day's research plan reads that day's ranking** (the first run,
  `20261212T153038Z-multi-day-short`, 2026-12-12).
  - *What happens.* With both days ranked, day 1's sights plan was refused:
    «The run's newest ranking is of day 2, and this plan is of day 1. Rank
    day 1 first.» (`research_ranking_other_day`). The planner ranked day 1
    again and saved again. `rank-candidates` ran 12 times over the run for
    two days.
  - *Why.* `save-research-plan` reads the run's newest ranking, a single
    one for the run. With the days' plans standing together (MD-3) the
    newest belongs to whichever day was ranked last.
  - *Fix, a direction:* the plan reads the newest ranking of its own day.
    *Done when:* two days ranked in either order each save a research plan
    without re-ranking (a test).

### E. The trip judged, the correction, the scenario and the runs

V1 (§ V1 scope, *Correction* and *Multi-day tests*): §7, the day-2
correction with its example request, one scenario, one driven 3-day run.
Batches A to D come before it.

**Design** (2026-12-14, read against 0.63.0; the owner's decisions below,
§ *To decide*).

*Found in preparation* (each checked on the code or a scratch copy of
`20261214T082706Z`, reopened):

- *The correction already keeps the other days.* With every night pinned,
  day 2's start moved from 09:00 to 10:30 (a request amendment, then
  `propose-stages`): days 1 and 3 of the variant are byte-identical, day 2
  differs in its start, stops and schedule, and the outline differs only in
  day 2's schedule and `meets_hard_limits` (day 2 then broke a limit). The
  pins make each day its own computation; what G10 lacks is saying what a
  change reached, not recomputing less.
- *A re-plan compared with the last saved plan is per day already* (D-89):
  `planned_day_changed` is one issue a day. Unverified on several days: a
  test, no code.
- *A partial result cannot be built today.* `select-variant` refuses a
  variant over a hard limit (`variant_breaks_hard_limits`, «a plan is built on
  one only on the rider's decision») and has no way to record that
  decision; *Done when* 2 asks for exactly that plan. procedure §4 says «do
  not build a plan around it».
- *The report marks a researched stop by D-29's verdict alone*
  (`Plan.researched_stops`, `report.claim_lines`); a stop has no OSM
  reference, only its `source_ids`, which the findings citing them join to
  their `on` dates and `research_plan_version` (D-109).
- *§7's figures exist in pieces.* `check_hard_limits` computes each day's
  distance with its overnight legs, riding and off-bike time from the plan's
  own positions; `check_request_reaches_the_plan` which rider's lines a stop
  answers; the day's overnight area is on the plan. Nothing returns them as
  figures, and the skill excludes §7 («needs a delegated audit pass»).
- *An area named by a village* (`20261214T082706Z`, «1st maybe kroczyce»):
  `--splits` names a night by `area_id` only; Kroczyce is 2.5 km off the
  route inside the area called Lgotka. A pin («Day 1 ends in Kroczyce») is
  already resolved from a name by `resolve-stops`.

*The items, as chunks* (a patch bump each, the closing run after them):

1. **0.63.1 — §7's figures** (D-108, G9). *Rule:* code gives the figures,
   the planner the judgement. *What changes:* one function computes per day
   the load (distance with its overnight legs, ascent, riding time, the
   day's time from its own start to its end, against its limits), the
   rider's lines it answers and those it does not, its stops by kind with
   minutes, and where it ends (the night's area and km, or the arrival);
   `check_hard_limits` reads the same function, so the check and the
   figures never differ. `validate-plan`'s data gains `days` with these,
   beside the checks, no verdict; on one day too. `save-report` writes a
   section *The trip as a whole* with the figures as a table and a TO WRITE
   marker for the judgement (decision 1). The skill drops §7's exclusion and
   runs it beside §8; the rider gets the plan, the checks and the judgement
   in one message. *Tests:* the figures on a three-day plan equal the
   check's; a rider's line no stop answers is named on its day; one day.
2. **0.63.2 — what a correction reached** (D-103, G10; decision 2).
   *Rule:* a change is compared, never typed by the planner. *What
   changes:* `request_reach(previous, current)` applies the table above to
   two request versions (a stop line by the day `resolve-stops` placed it
   on; a field the table does not name, every day, said so);
   `propose-stages` compares each day of the selected split with the same
   day of the previous proposal and returns `reach`: the fields changed,
   the days they reach, the days that differ, the days kept; a day that
   differs outside the reach is a warning (`day_changed_outside_reach`). A
   count or track change returns the outline, as today. *Tests:* one per row
   of the table; day 2's start changed leaves days 1 and 3 identical and
   named kept; a pace change reaches every day; the stated-minutes rule on
   day 2 of three (D-85, D-90) and `planned_day_changed` per day (D-89),
   the two *Not verified on multi-day* items.
3. **0.63.3 — what a stop's research was done for** (D-109's last part).
   *What changes:* `save-report` reads the newest merge; per researched
   stop, the findings citing its `source_ids` give the dates they were
   asked for and their plan versions, and `hours.claim_for` whether a
   schedule answers the stop's date. Each stop is marked: done for this
   date and the day's newest plan; for another date or an earlier plan
   (which); or none. With a previous plan saved, the report names the days
   it changed (a day compared whole, as in chunk 2). D-109 then carries no
   *not built* line. *Tests:* a stop researched for day 2's old date after a
   date change; one read from a schedule; one with no research; the days
   changed named.
4. **0.63.4 — the failure path** (decision 3). *What changes:* the stage
   selection gains `over_limit_accepted`: the rider's words keeping a split
   over a hard limit after the ways out were put to them, quoted as any
   amendment is; `select-variant` then saves it, warning
   (`selection_over_hard_limit`), and refuses it without the words as
   today. The plan built on it fails `hard_limits` at §8, and the report
   names the day and the limit as the partial result's gap. procedure §4
   and §8 and the skill say so. *The scenario:* an offline replay over
   route 1's recordings whose request no split can meet (a day's maximum
   below the route), ending in the conflict put to the rider, the selection
   with the rider's words, the plan saved, `validate-plan` exit 3 naming
   the day, and the report.
5. **0.63.5 — a night named by a place** (the second run's § 7). *What
   changes:* an `asked-splits` night takes a `place` beside `area_id`,
   resolved as a pin's line is (the area holding it, else the nearest
   either side, said so); the skill says to pass the rider's word. *Test:*
   «Kroczyce» resolves to the Lgotka area on `multi-day-alt`'s fixtures.
6. **The closing run** (on the owner's go): `example/multi-day.gpx` with the
   example request, through `/plan-trip`, the day-2 correction included, and
   the to-exercise lines above typed where they fit. Then its review; D-106's
   measures; `test_days_never_researched_are_reported` decided (batch D
   decision 3); the worker trials decided (§ *Worker trials left to the
   slice's end*).
7. **The multi-day scenario** (Y-8; decision 4), extracted from the closing
   run, and `grade_run.py`'s `lock_is_kept` reading each pinned night as the
   plan's boundary.
8. **The slice closed:** § *To sync with other slices* carried out, slice
   11's sync, the *Done when* checked, a minor bump.

*Decided* (owner, 2026-12-14: «I agree with recommendations»):

1. *Where §7's judgement is recorded:* (a) the report's section *The trip
   as a whole*, code's figures above a TO WRITE judgement; (b), a run note
   only, rejected.
2. *How the correction knows what changed:* (a) the request compared by the
   table, and every day recomputed and compared with the previous proposal,
   both said; (b), only the named days recomputed, rejected as blind to a
   wrong table.
3. *The partial result over a hard limit:* (a) the rider's words keep the
   split; the plan is built on it, fails §8 and is reported partial.
   Procedure §4's «do not build a plan around it» gains the rider's
   exception, recorded where the plan's inputs are.
4. *The scenario's source:* (a) the closing run.
5. *The proposal-figures tool:* left unbuilt; `run_stats.py` gives the
   sizes.

**Built** (2026-12-14, 0.63.1, §7's figures; owner: "build §7 figures
0.63.1"):

- *One load:* `day_figures.plan_day_loads` weighs each saved day through
  `day_load.day_load`, the arithmetic every day already rests on (the
  owner, mid-build: «something similar exists»: a second `DayLoad` was
  dropped for it). Each stop is an addition placed by the day's own ends,
  the stored buffer is the pacing's, a missing one counted as none.
  `check_hard_limits` reads the same loads; the overnight legs and
  `stored_float` moved with it. `day_load.day_ends_at` is the clock end
  `check_finish` already quoted, now shared.
- *The figures:* `trip_figures` gives per day the load against its own
  start (distance with its overnight legs, climbing, riding, breaks, off
  the bike, buffer, the whole day and its end, None while the buffer is
  unknown), the day's limits, the rider's lines it keeps and those placed
  on it that no stop keeps, by the line's resolved kilometre, its stops by
  kind with minutes, and where it ends (the night's area, km and offset,
  or the arrival). A line on no day is listed once, `lines_on_no_day`;
  lines nobody read are None. `validate_plan` adds them to its report at
  the pacing and on the lines the checks read; `validate-plan` returns and
  records them.
- *The report:* `save-report` reads them from the plan's recorded
  validation (`report_trip.trip_lines`, a module of its own: `report.py`
  stood at 763 of its 800 lines) and writes *The trip as a whole*, a table
  a row per day, and a marker for the judgement: three markers now. With
  no recorded figures the section says so.
- *The skill:* step 8.1 «Review the trip as a whole — §7» on the same
  call: judge from code's figures, propose a change never applied, the
  plan, checks and judgement in one message, the judgement recorded in the
  report. The exclusion of §7 is gone. D-108 marked built; G9 built in
  docs/development/workflow/skill.md, its one-day drawing given the §7
  node; run-layout's validation row names the figures.
- *Tests:* `tests/unit/test_day_figures.py` (a limit set at a day's figure
  passes and a minute below fails, on three days; a line no stop keeps
  named on its day, one on no day; unread lines None; stops by kind and
  the ends; an unknown buffer; one day), `tests/unit/test_report_trip.py`,
  `test_the_report_lays_out_the_figures_its_validation_recorded`.
- *Checked:* pytest 2395 passed, 1 xfailed; ruff clean. Replay against
  0.63.0: only the validation records differ, by the two added keys; no
  check's outcome moved. On `20261214T082706Z`'s plan (not recorded, the
  run is closed) the figures end each day a minute after the stored
  schedule's end: the check rounds a day's end up (D-74), the schedule
  down.

**Built** (2026-12-15, 0.63.2, what a correction reached):

- *The comparison:* `correction_reach.request_reach` compares the request
  record the previous proposal answered with the newest one, field by
  field, and gives each change the days D-103's table names: a day's terms
  that day (a day not in the split said so); `default_start_time` and a
  trip-wide limit the days without their own value; the pace
  (`rider`, `limits.buffer_minutes`) every day; `preferences` every day's
  ranking; a stretch the days it covers in either version; `start_date`
  every day's date; `days` and `track` the outline; `title` and `notes`
  nothing. A field the table does not name reaches every day, its note
  saying so.
- *Stop lines:* a line added is placed by the current resolution, one
  removed by the previous proposal's (the stop candidates it was derived
  from); an edit (the record's `replaces`, D-55) is one change reaching
  the days of both lines. A stop's day is D-107's scope through
  `day_stops.day_part_on`, a night's area the arriving day unless the
  rider's words say otherwise; a pin reaches the two days beside its
  night; a line not resolved, or resolved to no place, reaches no day and
  says why. `day_figures._line_km` became public `line_km` for it.
- *The days:* `correction_reach.reach` compares each day of one variant
  with the same day of the previous proposal, whole: `days_differ`,
  `days_kept`. The variant is the one the run last selected where both
  proposals hold it, else the first both hold. A frame change, or a
  variant whose days no longer match in number, compares no day.
- *The response:* `propose-stages` returns `reach` (null on a run's first
  proposal): the proposal compared with, the two request records, the
  changes, `days_reached`, `days_differ`, `days_kept`, and `other_inputs`,
  the inputs besides the request that differ (the documents derived from,
  the buffer and splits given). A day that differs outside the reach warns
  `day_changed_outside_reach`, unless another input changed or the frame
  did. Records in `types.correction` (`Change`, `Reached`).
- *The skill:* step 10 says "day 2 changed, days 1 and 3 as they were"
  from `reach`, never from the planner's reading, and what the warning and
  a frame change mean. D-103 marked built in part; G10 built in part in
  docs/development/workflow/skill.md, the research dates left to 0.63.3;
  architecture.md names the module.
- *Tests:* `tests/unit/test_correction_reach.py`, one per row of the
  table, the days compared, the warning, a count change;
  `tests/unit/test_types_correction.py`;
  `test_a_correction_names_the_days_it_reached_and_those_it_kept` (day 2's
  start moved: day 2 reached and changed, day 1 kept). The two *Not
  verified on multi-day* items: `test_a_lines_stated_minutes_stand_on_day_two_of_three`
  (D-85, D-90) and `test_on_several_days_each_day_is_compared_with_its_own_day`
  (D-89, `planned_day_changed` on day 2 alone).
- *Checked:* pytest 2421 passed, 5 deselected, 1 xfailed; ruff check and
  format clean. Replay of the twelve scenarios against 0.63.1: no document
  differs; `propose-stages` 7.6 s against 6.6 s over the replays, the
  comparison's cost. The scenario baselines differ as they did before this
  chunk (`pins_are_boundaries` added, `plan_inputs_are_current` warn to
  pass, fit-stops and validate-plan codes): older than this chunk, none from
  `reach`.
- *Seen, not built:* no test asserts that every `TripRequest` field is
  named by the table, so the `unnamed` fallback is reached only by a new
  field; a repository test listing the fields would make an added field
  fail until mapped.

**Built** (2026-12-15, 0.63.3, what a stop's research was done for; owner:
"start 0.63.3"):

- *The record:* `research_done_for.research_done_for` gives, per
  `Plan.researched_stops`, a `types.research.DoneFor`: the dates the
  findings about the stop's place were asked for (`on`), whether one is the
  day's date, whether with none the place's hours are read for it from a
  schedule (`hours.claim_for`), the research plans the findings answered,
  and each one a later plan of its day replaced (`newest_plans`). Done for
  the date and the plan: on the date or by a schedule, and no plan
  replaced. Worked out from the run's newest merge on each report, never
  stored.
- *Decided while building:* a stop is joined to its place by the
  placement's `place_ref`, the join `cite_research` makes, not by the
  findings citing its `source_ids` as the item said. On
  `route-1-discovery-faults` the source join marked Pawilon parkowy and
  Ruiny Fortu Witoszowskiego as researched: every place discovery found
  cites `osm-attraction-1`, and so did a finding about another place. A
  plan's research is current while no later plan of *its* day replaces it,
  not the stop's day: a place near a night is briefed once, in one day's
  plan, for both dates (D-109).
- *The report:* each line under the verified-or-lead marks ends with what
  the research was done for: "Research done for this date; research plan
  1.", "for Saturday 12 June 2027, not this date", "its hours read for this
  date from their schedule", "research plan 1, since replaced by 3", or "No
  research was done for it." On a plan version after the first, the header
  names the days changed since the previous one, each compared whole
  (`correction_reach.days_compared`, which `reach` now calls too):
  "Changed since plan version 1: day 2; days 1 and 3 as they were."
  `save-report` returns `changed_since` and `research_done_for` (counts:
  this date and plan, another, none), and its report names the merge in
  `derived_from`. `report._date_text` moved to `utils.clock.date_text`
  (report.py at 779 of its 800 lines).
- *Docs:* D-109 built; G10 built; the skill's §9 and run-layout's report row
  (which said two markers; three since 0.63.1); architecture.md names the
  module.
- *Tests:* `tests/unit/test_research_done_for.py` (a stop researched for
  day 2's old date after a date change; one read from a schedule; a place
  not researched though it shares the discovery source; a plan replaced; a
  place near a night current on both days; the days changed),
  `test_a_revised_plan_names_the_days_it_changed`.
- *Checked:* pytest 2428 passed, 5 deselected, 1 xfailed; ruff clean.
  Replay against HEAD: no JSON document differs (the replay
  compares no report). `route-1-discovery-faults` replayed to scratch and
  its report read: eight stops marked, four researched for the ride date
  by research plan 1 and four with none, as its merge holds; its plan v2
  against v1 "day 1".
- *Only a driven run shows:* a date moved by a correction, and a research
  plan replaced, on a real run; the closing run's day-2 correction moves no
  date.

**Built** (2026-12-15, 0.63.4, the failure path; owner: "start 0.63.4"):

- *The selection:* `StageSelection.over_limit_accepted`, the rider's words
  keeping a split over a hard limit, quoted; blank is refused by the model.
  `variants.check_selection` refuses a violating variant without them
  (`variant_breaks_hard_limits`, its message now naming the ways out and the
  field) and with them returns it, warning `selection_over_hard_limit` with
  the violations and the words. The selection is written without the field
  where it is unset, so every other selection document is as it was.
- *The report:* `save-report` reads the failed `hard_limits_respected`
  check's violations from the plan's recorded validation and the words from
  the newest selection; the header says "A partial result: the plan breaks a
  hard limit, kept on your word: «…»." with a line per day and limit
  (`report_trip.partial_lines`). The response gains `over_hard_limits` (day,
  code, detail). `report_plan_unvalidated` stays, its message adding that a
  plan failing only a kept hard limit is a partial result named in the
  header.
- *Docs:* D-57 (the rider's words as the third way a violating split is
  built on, and why); procedure §4 (the ways out, then the user's words)
  and §8's *Done when*; the skill's step 4 (the field, never filled by the
  planner) and step 8 (the expected fail is not revised back, go on to
  step 9); run-layout's selection and report rows; both workflow drawings
  gain the edge from §4's conflict to the choice.
- *The scenario:* `route-1-over-limit`, route 1's commands, then a 50 km
  maximum (authored amendment) on the 64.7 km day: `propose-stages` exit 3
  `no_variant_meets_hard_limits`; `select-variant` refused without the
  words; selected with them, `selection_over_hard_limit`; plan v2 saved;
  `validate-plan` exit 3, `hard_limits_respected` failing on day 1;
  `export-days`; `save-report`, its header "Day 1: Distance 64.7 km exceeds
  the hard limit of 50.0 km." Every step as authored, no property failing;
  baseline written.
- *Tests:* `test_a_variant_over_a_hard_limit_is_chosen_on_the_riders_words_and_warned_of`,
  `test_a_split_over_a_hard_limit_kept_on_the_riders_words_is_a_partial_result`
  (select, save, validate exit 3, the report's lines).
- *Checked:* pytest 2432 passed, 5 deselected, 1 xfailed; ruff clean.
  Replay against HEAD: only `route-1-over-limit` differs (HEAD refuses its
  selection).
- *Seen, not built:* words given for a variant that breaks no limit are
  kept without a word said; a warning would be one more code, not decided.
  `report.py` is at 781 of its 800 lines.

**Built** (2026-12-15, 0.63.5, a night named by a place; owner: "start
0.63.5"):

- *The model:* `NamedNight` takes `place`, the rider's word, beside
  `area_id`, exactly one of them (the model refuses both or neither).
- *The resolution:* `pins.night_by_place` reads the place as a pin's line
  is, through `resolve_day_end`: as a town first, then as a place's name;
  the area named by it or holding it. Where no area holds it, the nearest
  either side, by the distance to its span, with a note; not found, the
  reason. `stage_outline.asked_splits` resolves each named place before it
  weighs the split: a nearest area warns `asked_night_nearest_area` (split,
  night, area) and the split is weighed there; a place not found leaves the
  split out as `asked_split_not_weighed`, the reason in its message.
- *Decided while building:* the resolution reads the pass's places without
  its D-27 windows (`resolve_one` then takes a town's places near its node):
  plumbing the windows through `propose` is a second input for the same
  answer on every case tried.
- *Docs:* D-104 (a night named by its area or the rider's place); the
  skill's §4 (pass the rider's word as `place`, never a guessed area; the
  warning told); `--splits` help; `schema --model asked-splits --example`
  names a night by «Kroczyce».
- *Tests:* `tests/unit/test_pins.py` on multi-day-alt's values (Kroczyce,
  2.5 km off at km 69.3, to the Lgotka area; Lgotka by its own name;
  Morsko, held by no area, to the nearest, said; Kraków not found);
  `test_an_asked_night_named_by_a_place_is_weighed_at_its_area`.
- *Checked:* pytest 2437 passed, 5 deselected, 1 xfailed; ruff clean.
  Replay against HEAD: no document differs. On a scratch copy of
  `20261214T082706Z-multi-day-alt` (reopened in the copy only),
  `night_by_place` gives Kroczyce and Lgotka `area-km69`, Olkusz
  `area-km126`; `propose-stages --splits` with «Kroczyce» weighs night 1
  at `area-km69`, the run's own pin, no issue.

- **§7's figures** (D-108; gap G9). Per day: the load (distance, climbing,
  riding time against its own start), the interests and stops kept, where it
  ends; on one day too. *Proposed:* in `validate-plan`'s response, as data
  beside the checks with no verdict, since §7 and §8 read the same saved
  plan and run together. Rejected: a command of its own (one more call for
  figures the check already computes); `save-plan` (§7 judges what was
  saved). The skill drops its exclusion of §7 and its stale reason ("needs a
  delegated audit pass"). *Done when:* `validate-plan` returns, per day, the
  load against its own start, the interests and stops kept, and where the
  day ends, on one day too; the skill runs §7 beside §8.
- **A correction for the days it reaches** (D-103; gap G10). `propose-stages`
  recomputes only the days the change reaches, under the pins; the others are
  kept. What each kind reaches: one day's change (a start, a stop, a day's
  limit) that day; the trip's pace (speed, buffer) every day under the pins,
  told how it was applied; the trip's frame (the count, the track) the
  outline again, the old pins released in the rider's words.
  - *How code knows what a change reaches* (owner, 2026-12-11: «in long
    term request comparison can be more stable, even if sometimes will feel
    like waste of time»). Code compares the new request version with the one
    before and applies D-103's table itself; the response names the days it
    recomputed, which gives the plan its "day 2 changed" line. A change with
    no day of its own (a stop added without one) recomputes every day it
    could fall on and says which. A starting rule, checked on the closing
    run's day-2 correction. Rejected: a `--days` argument (the planner types
    which days a rider's change reaches, a fact the request holds).
  - *What each change of the request reaches* (the premise, on paper,
    2026-12-11; read against `models/request.py`'s `TripRequest`):

    | Field changed | Reaches |
    | --- | --- |
    | `day_terms[d]`: its start time, its own limits, its spare time agreed (batch B) | Day d |
    | `default_start_time`, a trip-wide limit in `limits` | Every day without its own value for it, under the pins |
    | The pace: `rider` (speed, rest and food minutes), `limits.buffer_minutes` | Every day, under the pins, told how it was applied |
    | `mandatory_stops`, a locked line read as a stop, `declined_places` | The day whose scope holds the place once `resolve-stops` has placed it (a night's area: the arriving day); a line it cannot place reaches no day and is reported, as today (`stage_constraint_unplaced`) |
    | A locked line read as a day end (a pin) added or released | The two days beside that night |
    | `preferences` (interests, categories, stop rhythms) | Every day's ranking and fill, not the split |
    | `stretches` | The days whose spans they cover |
    | `start_date` | Every day's date: the split kept, research read again by its schedule (D-109); `day_terms` kept on their day numbers, not read back |
    | `days`, `track` | The outline again, the pins released in the rider's words; each `day_terms` entry read back (batch B item 4) |
    | `title`, `notes` | Nothing |

    What the table shows: the request alone does not say which day a stop
    reaches; the comparison reads the request with its resolution. A field
    the table does not name reaches every day, said so, so a new field is
    never silently skipped.
  - *Done when:* a change for day 2 recomputes day 2 alone, the response
    naming it, days 1 and 3 identical; a pace change reaches every day under
    the pins; a change of `days` returns to the outline. A test per row of
    the table.
- **`save-report`: what a stop's research was done for** (D-109; procedure
  §9's *Done when*). The report marks each researched stop by D-29's verdict
  (`researched_stops`), not the date or plan version its research was done
  for. Needed: per stop, research done for another date or an earlier
  version, or none; and which days a revision changed. On one day too, once a
  correction moves the ride date.
  - *Decided* (owner, 2026-12-11): **worked out, not stored on the stop.** A
    stop cites the claims researched about its place (`source_ids`, D-64);
    each claim says the date or schedule it holds for (D-109, batch D); each
    worker result names its `research_plan_version`. The report compares
    those with the stop's day and the newest plan. One stored shape fewer,
    and nothing that can drift from the claims.
  - *Done when:* the report says per researched stop whether its research
    was done for this date and plan version, for another, or not at all,
    and which days a revision changed.
- **The failure path where a hard limit cannot be met** (owner's note,
  2026-12-11): §8's conflict to the rider and a partial result have run in no
  recorded run. *Decided* (owner, 2026-12-11): an offline replay scenario,
  built before the closing run. *Done when:* on a request no split can
  meet, the replay ends in the conflict put to the rider and a saved
  partial result naming it.
- **Not verified on multi-day**, from slice 8e's records (2026-11-23): the
  stated-minutes rule (D-85, D-90 as amended); a re-plan compared with the
  last saved plan (D-89), now per day.
- **The runs.**
  - *First, once batch A is built:* `example/multi-day-short.gpx` (137.6 km,
    432 m), driven, on the owner's go (moved from slice 9f's D2,
    2026-12-11); done 2026-12-12, its record below.
  - *Once batch B is built:* `example/multi-day-alt.gpx` (189.5 km,
    1921 m), driven, on the owner's go. Moved after batch B by the owner
    (2026-12-12): the first run's findings were mostly batch B's, so a
    second run before it would find them again; its climbing exercises a
    day's own limits and the overnight detour, which the flat first run did
    not. Done 2026-12-14 (`20261214T082706Z-multi-day-alt`, 0.62.2, three
    days): plan v1 accepted, 22 of 23 checks, batch C's checks all met.
    Owner: «this multi day plan was easier than previous one», the session
    also shorter (34 min against 95).
  - *To exercise in the next run* (not reached by either run so far; said by
    the rider, so each is a line to type):

    | Say | Expected | Batch |
    | --- | --- | --- |
    | No finish time or deadline in the request | the planner asks each day's time frame, never claims no room | B |
    | A limit for one day («day 2 done by 15:00») | checked on that day only, in `day_terms` | B |
    | A new day count, after a day has its own start or limit («make it 2 days») | each day's entry read back, kept or dropped | B |
    | Yes to an evening meal at a night's town | a stop on that evening in the next plan | B |
    | A stop «before we ride on» in a night's town | the next morning, before the ride | B |
    | A question about the evening's food at a night | researched then, not before | C |
    | A buffer before a fixed point («train at 17:00, 20 min buffer») | recorded once, as the buffer beside 17:00 | 0 |
    | No buffer, the last day ending in a stop before a fixed point | the planner's buffer 0, said as the rider's to change | 0 |

    An evening past dusk is not on the list: in July it takes a finish near
    21:00, and the unit tests cover it. The closing run's own items (the
    day-2 correction, research for each day) wait for batches D and E.
  - *The closing run:* `example/multi-day.gpx` with the example request
    (below), driven through `/plan-trip` to a closed run, the day-2
    correction included. It shows slice 9c task 13's default buffer path on
    a request that states no buffer.
  - *Measured on each* (D-106's starting rules): the rider's answers before
    the first plan, how many were questions and how many only told; the time
    the rider waited for each message, and on what; where one message held
    two days, and whether the answer mixed them; the workers that ran beside
    one another. `dialogue.jsonl` holds each message's time and role: read
    by hand on the first run, and a `scripts/measure/dialogue_stats.py`
    proposed only where that repeats. `run_stats.py` and
    `transcript_stats.py` read no day: a day dimension only where the first
    review needs it.
  - *The stage proposal's size* (owner, 2026-12-12): the outline's response
    (4 KB for 3 days stated, 10 KB with no count, on the sweep's
    `multi-day.gpx`) and the pinned assessment's (15 to 20 KB for 3 days, an
    estimate), against a single day's 13.7 KB a call (route 1,
    `20261209T160114Z`): measured with `run_stats.py` on each run.
  - *A tool for the proposal's figures* (proposed while building batch A,
    owner's agreement 2026-12-12): a script that copies a run to scratch,
    calls `propose-stages` on it, optionally with pins or `--splits`, and
    prints the splits, the response's and the document's sizes and the time.
    Done by hand with scratch scripts on the sweep's runs in steps 1, 4, 5
    and 6; each later batch needs the same figures.
  - *The session's load* (`transcript_stats.py`). One day measured
    2026-12-09: 42k tokens at the first call, 218k at the largest, tool
    results about 55k of it, the model's own output 78k; no compaction. Three
    days estimated at some 300k; whether the boundary between days is where
    the load falls, and whether the harness compacts, decide whether
    clearing old tool results between days is worth designing.
  - *First run, `multi-day-short`* (`20261212T153038Z-multi-day-short`,
    2026-12-12, 0.61.0 with uncommitted changes, driven). The track as
    edited: 152.6 km, 89 m. Planner Sonnet 5.5 at high, workers Haiku 5.5
    at medium. Two days at 20 km/h from 09:00, about 80 km a day, at most
    100. Night 1 pinned in Żmigród (km 78). Plan v4 accepted, 4 warnings, graders
    9 pass and 1 skip. Its review (`review-20261212T153038Z-multi-day-short.md`,
    at `e469343`) placed its findings in batches B, D and E and in
    slice-11a.md (§ *From slice 10's first multi-day run*, and three
    existing items).
    - *Batch 0 and A in it:* met — the default buffer stated as the
      rider's to change, the cap counted once it may be spent, no
      `plan_inputs_are_current` warning over 13 request versions, both days'
      results saved against their own plans, the outline (one line per
      count, two other areas for night 1), no one-kilometre day, the pin
      kept as the boundary (`lock_is_kept`), the areas named, `--splits`,
      the day count as a lock. Partial: `select-variant` once every night is
      pinned (under its task). Not exercised: the margin, MD-1, MD-2, the
      detour half on each day (Żmigród is 63 m off the route).
    - *The rider's answers:* 15 rider messages before the first plan was
      shown, 3 after it. Every planner message from the first plan round to
      the plan held both days; the longest ran 2.5–3.7 KB, and one held
      the saved state, both days' town plans, the research status and three
      questions. Owner: «planning 2 days in parallel is manageable but can
      be confusing» and «too much information at same time, mixed
      together». The run did not work the days in order (D-106), whose
      skill text is batch D's.
    - *The rider's wait:* the first reply 249 s, 205 s of it discovery (see
      batch B § *The opening asks while discovery runs*). The longest later
      wait 178 s, from «lets finalize the plan» to the plan.
    - *Workers beside one another:* two sights workers at once (216 s and
      192 s), then two services workers at once (55 s and 91 s).
    - *The stage proposal's size:* the outline 10.9 KB with no count
      (est. 10). With the count and `--splits` 6.5 KB (est. 4). The pinned
      assessment 14.9 KB at first, growing to 34.6 KB with the stops
      (est. 15–20). Documents 64–217 KB, 15 versions, 2.5 MB.
    - *The session's load:* 192 turns. 44,658 tokens at the first call,
      366,612 at the largest (two days, against some 300k estimated for
      three). Tool results 306.7 KB (≈78.5k tokens), output 188,112 tokens.
      Wall time 94 min 52 s: model 31:10, tools 7:37, idle 56:05.
    - *`dialogue_stats.py`:* the dialogue was read and counted by hand, the
      first time. Proposed if the next run's review needs the same counts.
  - *Second run, `multi-day-alt`* (`20261214T082706Z-multi-day-alt`,
    2026-12-14, 0.62.2, driven): three days, planner Sonnet 5.5 at high,
    workers Haiku 5.5 at medium. Plan v1 accepted, 22 of 23 checks, graders 9
    pass and 1 skip. Its review (`review-20261214T082706Z-multi-day-alt.md`,
    at `17c12ae`) placed its findings in § *From the second multi-day run*, in
    slice-11a.md, slice-11.md, slice-10b.md and future/v2.md.
    - *The rider's turns:* 7 messages before the plan, counting the request,
      1 after. Longest waits 150 s to the outline, 175 s and 171 s to day
      messages.
    - *The session's load:* 89 turns, 47,021 tokens at the first call,
      334,293 at the largest; tool results 434.5 KB, output 86,561 tokens.
      Wall time 34:30: model 10:50, tools 2:51, idle 20:49.
    - *The largest stage proposal response:* 39.3 KB.
  - *The closing run* (`20261215T133834Z-multi-day`, 2026-12-15, 0.63.5,
    driven, opened with the track alone): three days, planner Sonnet 5.5 at
    high, six workers Haiku 5.5 at medium (a sights and a services worker
    per day, each pair run side by side). Plan v3 accepted, 22 of 23 checks
    (`claims_verified_or_leads`: 11 findings on leads); graders 8 pass, 1
    skip, 1 warn (no dialogue in the run: § *From the closing run*, and
    slice-11a.md). Its review was not committed; its findings are in §
    *From the closing run*, slice-11.md, slice-11a.md and future/v2.md.
    - *What it showed of the slice:* pinned nights are the boundaries and
      every hard limit met (*Done when* 1, 2); §7's figures and judgement
      in the plan message and the report (0.63.1, *Done when* 4); a day-1
      start change recomputed day 1 alone, «Changed since plan version 1:
      day 1; days 2 and 3 as they were.», a pace change every day (0.63.2;
      *Done when* 3 shown on day 1, the day-2 correction not typed); a night
      asked by place, «Nowy Sącz», answered in 20 s (0.63.5); the opening
      before discovery, at 22 s, with the time frame its own question;
      `overnight` in the first pass. Not met: the days in order (D-106).
      Partial: what a stop's research was done for (0.63.3). The failure
      path (0.63.4) not exercised: the rider took three days.
    - *The rider's turns:* 9 messages before plan v1, counting the request,
      5 after. Longest waits 150 s (to the first day's message), 127 s,
      102 s.
    - *The session's load:* 170 turns, 49,124 tokens at the first call,
      308,279 at the largest; tool results 243.4 KB, output 132,814 tokens,
      cache read 29.8M. Wall time 57:55: model 18:47, tools 1:40, idle
      37:29.
    - *Workers:* sights 140, 191 and 168 s, 15 to 18 turns, peak context
      43–52k; services 61, 55 and 53 s, 8 to 10 turns, peak 24–26k.
    - *The stage proposals:* 11 versions, 2,124.7 KB; the largest response
      56.9 KB.

- **Worker trials left to the slice's end** (owner, 2026-12-14: "keep next
  trial to end of slice, decide if they are really needed"): decided after
  the closing run, from what it shows. *Decided* (owner, 2026-12-15): no
  trials. The closing run's research problems were of other kinds: the
  worker-paths refusal and a result that is not JSON (slice-11a.md), not
  what the trials measure. Candidates: a two-day case for a
  brief with two dates; `sights-constant` before and after on one day, for
  the turns and time the schedule may add; any change the closing run
  makes to research-worker.md or the briefs.
- **The multi-day scenario** (Y-8): this slice adds it, in the format of
  slice 9 task 1, with the pin in its request and the D-109 store in its
  fixtures. Slice 10a takes it to every test level, and its grader gains
  "each locked day end is the plan's boundary" (`grade_run.py`'s
  `lock_is_kept` checks only that a locked line reaches the plan).
- **Synced with slice 11** (its § *To sync with slice 10*): after a
  correction, §9's report naming the days changed and the stops' research
  done for another date or version.

## From the second multi-day run (2026-12-14)

Run review of `20261214T082706Z-multi-day-alt`, its § 2 and § 7; placed by
the owner, 2026-12-14. Batches (owner, 2026-12-14): the first pass, the
opening and the unsure day count in a small chunk before batch D; the next-day
stop in batch D's ranking; the village lookup in batch E.

- **`overnight` is not in the first pass of a multi-day request** (§ 2 issue 1;
  the owner: «overnight discovery was delayed?»). The first pass starts before
  a request exists, so it leaves `overnight` out (D-84) although the rider's
  first message said «multi day trip». It took 336 s and returned 3 s after
  the rider's answers; `overnight` was then fetched alone, 69 s, the rider
  waiting: 70 of the 150 s to the outline. The planner had just written «The
  place search has also finished». One pass saves about 30 s there, more
  where the rider answers later. Ways: the request is saved before step 3
  where the rider's words already say more than one day, or `overnight` is
  always in the first pass (one more background query on a single day).
- **A stop in a night's area meant for the next day's ride** (§ 2 issue 3;
  batch D's ranking). Bąkowiec (km 71.8) is 0.8 km into day 2 by kilometre,
  where the ranking offered it, and inside the night's area (km 69–73), so
  once accepted D-107 made it day 1's evening. The planner gave it `day_part:
  before_ride` with no words of the rider's placing it; the plan then has day 2
  at km 71.8 at 09:00, riding from km 71 at 09:15. The scope function alone
  mends the offer; a stop wanted on the next day's ride still has no way to be
  said, `before_ride` counting it off the bike.
- **Three days at once** (§ 2 issue 2; batch D, D-106's skill loop). Owner:
  «multiple days to plan at same day can be overwhelming», the second run to
  show it: [11] was 2.7 KB with three tables and two questions, [16] and [21]
  each held all three days.
- **Seen again, batch D:** MD-4 (§ 2 issue 7: sights took 36 of the 40,
  leaving 4 for services) and *A day's research plan reads that day's ranking*
  (§ 2 issue 8).
- **The opening asks its questions twice** (§ 2 issue 12): five «what else you
  can tell me» bullets, then three questions over the same things; the daily
  distance was in the bullets only.
- **An area the rider names by a village** (§ 7): «maybe kroczyce» took
  `query-places`, two searches of the proposal for area ids and a guessed
  `--field` per id before the split could be written.
- **A day count the rider is unsure of** (§ 7): the planner read
  `day_split.py` and searched `src/` and the specification during the run to
  learn how to record «3 days I think, but also assess 2». A line in the
  skill's §1.

## From the closing run (2026-12-15)

Run review of `20261215T133834Z-multi-day` (0.63.5), its § 2 issues 1, 3,
5 and 10; placed by the owner, 2026-12-15. The dialogue's numbers ([15])
are rows of `runs/20261215T133834Z-multi-day-dialogue.jsonl`, counted from 0.

- **The days were not worked through in order** (D-106, built 0.63.0;
  owner: «per day planning was still mixed, confusing experience»). After
  the pin the planner opened with day 2: «Day 2 comes first, because that's
  where you asked for a shortlist. I'll cover days 1 and 3 in my next
  message» ([15]). Day 1 followed in [19], day 3 in [22]; [22] and [25] each
  mixed one day's research with another day's questions and a third day's
  answer. The skill's step 4 says one day per message, in order. The
  owner, on the review: «it suggest that a lot happen in parallel and make
  me miss some questions and info». D-106's measures (§ E item 6) start
  here.
- **A day's time frame is asked unclearly** (D-105's wording, batch B item
  text; owner: «limit per day questions are not very clear, confusing what
  are you asking about»). The opening asked the daily time frame [2]; the
  rider gave a trip-wide 80 (then 90) km and the last day's finish [3].
  Days 1 and 2 were then `no_deadline`, and each was asked again inside
  another question: «Day 2 has no finish time of its own yet, so say if you
  want one» (the tail of the Nowy Sącz question, [12]); «Finish time: you
  gave no finish time for day 1. Sunset is 19:57 and the evening is yours,
  off the bike. Do you want to set one, or leave day 1 as it is?» ([19],
  again [20]). Neither says what the answer changes: the room the day has
  for stops (next item).
- **A day with no deadline gets no fill offer** (owner: «very sparse v1
  plan, just main stop, not sure why, is it just model based?»). Plan v1
  held the rule's meal on days 1 and 3, one 13-min planner break on day 2,
  and the rider's own stops (report-v1: 3, 4 and 2 rows). The causes, read
  from the run:
  - Day 1 had no deadline, so no room and no fill offer: the skill asks the
    time frame instead (`no_deadline`, «never claim no room»), the rider
    said «leave as it is» [21], and day 1 never got a shortlist. Days 2 and
    3 got one ([15], [22]); the rider took one stop [17] and none [24].
  - The rule's breaks are a budget the rider's visits use up (D-14a: a
    visit counts as rest): v1's day 1 had one rule stop, a 53-min meal,
    beside the rider's 25 min at Falsztyn and Niedzica counted as rest;
    day 3 one, a 38-min meal, beside 20 min in Rożnów.
  - The opening's «I would like to focus on time outside while riding, but
    post ride activites can be different» [3] was read as «I'll keep stops
    during the ride light» [4]. The rider later asked «propose some other
    stops like viewpoint and quick ones along track for all days» [32],
    which took plan v3 and a correction round. The owner: the reading «was
    partially ok», so the fault is the fill offer, not the reading.
- **The research marks say a plan was replaced when it was not** (0.63.3,
  partial). report-v3: «Zamek Dunajec … verified for the day by an official
  source … Research done for this date; research plan 3, since replaced by
  4.» Research plan 4 is day 1's services plan and plan 3 its sights plan
  (`workers/research-plan-00{3,4}.json`). The planner wrote one plan per
  topic, and a later plan of the same day spends what the earlier left (D-64,
  D-71) rather than replacing it; the report reads any later plan of the
  day as a replacement. The same for the Poor Clares church («research plan
  1, since replaced by 2»). Beside it, «Research done for no stated date,
  not this date» (Červený kláštor, Janosikowy Skok, Biała Skała) is a line
  a rider cannot act on.

### The fixes, decided (owner, 2026-12-15)

Built before the scenario (§ E item 7); verified offline, the skill's half
read by slice 10a's planner case across days and the next driven run
(owner: delaying another run to 10a is fine).

1. **A plan is current per day and worker.** *Rule:* a research plan is
   superseded only by a later plan of the same day that briefs the same
   worker again; research is never replaced, every result stays merged
   (D-64). *What changes:* `research_merge.newest_plans` becomes the current
   plan per day and worker, read by its four callers: the unanswered topics
   (`research_answered`, the merge's `open`), the rider's picks counted in
   stop placement (`cli/support.py`), and the report's research lines. D-71
   amended with a dated line, its sentence rewritten. Found while reading
   the report's fault: with one topic per plan, as the skill writes them,
   day 1's services plan made its sights plan look superseded, so a missing
   sights result went unreported and the rider's sights picks stopped
   counting. *Tests:* a day's sights plan then its services plan, both owed,
   no replacement named, the picks kept; the sights worker briefed again,
   only that named. *Then:* this run's report replayed on a scratch copy,
   only the research lines changing. The owner: «probably V2 need to provide
   different mechanism to control research» (future/v2.md).
2. **The report's research line** names the plan the research answered;
   «since replaced by» goes, «briefed again in plan N» only where the same
   worker was; a finding with no date reads «researched for what the place
   is, not for a date».
3. **The days in order**, skill text: a request about one day never
   reorders the days; day N's shortlist is answered in day N's message; the
   message confirming the pinned nights names the day that comes next. The
   parallel workers stay.
4. **A day with no finish time**, skill text: the question stands alone and
   gives the day's end as planned (`day_end_time`, buffer included) as a
   starting figure, saying that a later finish of the rider's makes room for
   stops. The figure is never stored as a limit: only the rider's answer is.
   Known: a «no» still leaves the day without a fill offer (owner: «better
   to make smaller steps to figure that out»). Rejected: civil dusk as the
   assumed end (dusk stays informative, owner); a riding-time ratio (a
   figure no input gives).

**Built** (2026-12-15, 0.63.6, the four fixes):

- *Code (1, 2):* `research_merge.current_topics` replaces `newest_plans`:
  the newest brief per day and worker, read by `unanswered_topics` (so
  `research_answered` and the store's `open`), `cli/support.py`'s rider
  picks and `research_done_for`, whose `DoneFor.replaced` is now
  `briefed_again`. `report._done_for_text`: «briefed again in plan N»;
  no dates, «for what the place is, not for a date». `grade_run.py`'s
  `less_evidence_never_improves_the_verdict` read the newest plan per day
  too, and now reads per day and worker.
- *Docs:* D-71 retitled and amended with its dated line, §9's row; D-109's
  store and D-67's pick (research.md, stops.md); run-layout's merge row;
  architecture's module row; assertions.md's property; the skill's
  `research_answered` line; the store's `open` description
  (`models/research.py`).
- *Skill and procedure (3, 4):* SKILL.md step 4.1 item 2 (day 1 first,
  named after the pin; a request about a later day answered in its turn)
  and its `no_deadline` paragraph (its own question, `day_end_time` as a
  starting figure, never stored; `civil_dusk` no longer quoted there);
  procedure/research.md § §4.1 the same, in the procedure's terms; both
  workflow drawings' day loop.
- *Tests:* `test_a_later_plan_for_the_other_topic_replaces_nothing`,
  `test_a_worker_briefed_again_for_its_day_is_named_with_the_later_brief`
  (was «…its day replaced…»), `test_research_asked_for_no_date_says_what_it_was_for`
  (`test_research_done_for.py`);
  `test_a_later_plan_for_another_worker_leaves_the_earlier_topic_owed`
  (`test_research_merge.py`); the rider-picks test gains a services plan
  that keeps the picks. Full suite 2440 passed, 1 expected failure (moved to
  10a); ruff clean.
- *Replay:* this run's plan v3, merge v3 and six research plans through the
  new code on a scratch copy: the five lines expected changed and no other
  (Zamek Dunajec, Červený kláštor, Zbójnicki Skok, Biała Skała: «research
  plan 3.», the last three «for what the place is, not for a date»; the
  Poor Clares church: «research plan 1.»); the grader still passes it.
- *Not shown offline:* fixes 3 and 4 are text; slice 10a's planner case
  across days and the next driven run read them.

**Built** (2026-12-15, § E item 7, the multi-day scenario; no package
change, 0.63.6):

- *The scenario:* `tests/fixtures/scenarios/multi-day`, extracted from the
  closing run (decision 4): 98 steps, 112 prefetch stand-ins, 772 KB; its
  recordings `tests/fixtures/recordings/multi-day` (7 Overpass answers, 451
  contact tags scrubbed, 1.3 MB), unguarded since the track has no probe
  file. Left out: two refused `save-worker-result` attempts and a refused
  `resolve-stops` whose readings were not kept. `uv run pytest` replays it
  (18 s): every step at its recorded status, every property passing, the
  baseline written.
- *The extractor* (`scripts/testing/extract_scenario.py`) needed three
  things this run was the first to hold: `propose-stages --splits` as a file
  input, rebuilt from the proposal's `asked_splits` where the file was
  written again (a night asked by place given by its area); a worker result
  that is not JSON, and a repair written again in place after its refused
  call, each left out as a refused attempt. A run copied without its file
  times (`cp -r`) reads every input as rewritten: copy with `cp -a`.
- *Against the run* (`--against`), every difference explained: contact tags
  and phone numbers scrubbed; the prefetch's stand-ins (a title and no text,
  failures in the stand-in's wording; the services brief's redirecting site
  then counted as a page prefetched); fetch times; 0.63.6's reworded
  `research_answered` message; and fix 1 itself: the rider's sights picks
  now count in placement (each day's `placement.priority` 0 → 10 places,
  day 1's picked stops +0.5 weight), no stop moved.
- *`lock_is_kept`* already read a pin as the plan's boundary (`_pin_kept`,
  built with the pin, `dd3ef25`); the closing run passes it and a copy with
  day 1 ending at km 50 fails it. Untested until now:
  `test_a_pinned_night_is_kept_only_where_its_day_ends_in_it`; its row in
  testing/assertions.md names the pin.
- *Full suite* 2442 passed, 1 expected failure (slice 10a); ruff clean.
- *Owner's approval before its first commit* (testing § 8): the fixture holds
  the rider's words (request versions, readings, drafts) and what research
  found.

## The skill, rule by rule

SKILL.md's multi-day text is written with the code it calls, so it never
names a behaviour the code lacks. What each rule needs of the skill:

| Rule | The skill |
| --- | --- |
| D-103 the pin | §4: the outline's message, the rider's pick written as locked lines quoting them (a request version), the pin before §4.1; a conflict message listing the ways out, another split last where a night was kept |
| D-103 restaging | §7 and §8: a change proposed, never applied; a yes run as §10 |
| D-103 a change after the pin | §10: the table of what each kind of change reaches; saying how a pace change was applied |
| D-103 the day count | §1: reading "over three days", "two or three", "about three" |
| D-104 the outline | §4: the recommendation and its reason; a derived count asked first, simply; a night with no other area said so |
| D-105 a day's limits | §1: a limit tied to a day recorded as that day's; over several days, the daily time frame (a duration, or a start and a latest finish or deadline) asked in the opening where none is stated, since the outline is built on it |
| D-106 the order | §4.1–§5 as a loop over days; a trip's answer applied to later days and told; the messages joined as the starting form above |
| D-107 the evening | §6: asking only where hours or dusk make it matter; the area's services researched on the rider's ask |
| D-108 §7 | §7 run beside §8, one message with the plan; the exclusion and its reason dropped |
| D-109 the store | §5: a place another day's research holds not briefed again but for its new date; `query-research` by span; §9: what a stop's research was done for |

The skill's target over three days, with what it may shape: docs/development/
workflow/skill.md § *Over several days: the target*.

## Done when

Agreed (owner, 2026-12-11). PLAN.md § Planning the next slice asks for a
request-level outcome. On the example request over `example/multi-day.gpx`,
a driven run closes with:

1. every night the rider pinned is the plan's day boundary, or named as not
   served with the reason;
2. every day within its hard limits, its own limits included, or the conflict
   put to the rider and the plan a partial result naming it;
3. the day-2 correction recomputing day 2 alone, under the pins, days 1 and 3
   kept with their research and the new plan saying so;
   *Done* (owner, 2026-12-15): the closing run's day-1 start correction
   recomputed day 1 alone, «Changed since plan version 1: day 1; days 2 and
   3 as they were.», with 0.63.2's tests for day 2;
4. the plan presented with §7's judgement on code's figures;
5. the eight multi-day expected failures (two passing since batch 0) in `tests/scenarios/test_dry_runs.py`
   passing, their markers off, with the three tests added as expected
   failures at the slice's start (§ Batches), and the multi-day scenario
   added;
   `test_days_never_researched_are_reported` excepted: moved to slice
   10a (owner, 2026-12-15), its marker kept, since the closing run
   researched every day and showed no case of it;
6. no `Not built yet` marker left on D-103 to D-109, and no "amended by …,
   not built yet" line on D-57, D-59, D-64, D-71, D-76.

## Its example request

docs/vision.md § Success's exchange as it stands: its correction says «stay
within the daily time limit», which its request does not state (first noted
in slice 9a's triage, topic 4, at `2e8bf13`). *Decided* (owner,
2026-12-11): the request file states none, and the closing run checks that
the planner's opening asks for the daily time frame, since the outline's
starting split is built on it (procedure §1, D-104, D-105); the owner
answers with a figure in the run. The owner's context: a time limit often
comes from a day's start and its end or a deadline, each tracked directly,
a day's value overriding the trip's as other limits do; over several days
that information is needed for a reasonable first guess. Over
`example/multi-day.gpx` (180.9 km), three days at «around 70 km» give about
60 km a day.

## Stored shapes, shown before they are built

What a rider sees or a run stores is the owner's (PLAN.md § Planning levels):
each shape below is shown to the owner with an example document before it is
built (approved as a list, 2026-12-11).

| Shape | Batch | Changes |
| --- | --- | --- |
| The stage proposal | A | The outline and the full assessment of the pinned split; `variants` holds only that split and its area-based copy |
| The stop candidates | A | A locked line read as a day end, its outcome an overnight area |
| The request's day section | B | `day_terms: dict[int, DayRequest]` (start time, limits, spare time agreed), replacing `start_time_overrides` and `spare_time_taken`; an old request and its record's quotes read into it, a new save with the old names refused; shown old and converted, both documents |
| The spare time | B | A `spare_time` entry for every day: outcomes `ask`, `suggest`, `none`, `no_deadline`; the deadline's source; the minutes agreed |
| A stop's part of the day | B | `day_part` (`ride`, `before_ride`, `after_ride`): optional on the stop reading, from the rider's words only; on each rider's stop of a stage proposal or plan and its schedule addition, the words' else the area's else the kilometre's (approved 2026-12-13, replacing the reading's `day`) |
| The research store | D | One per trip, versioned by merge; a merge names a plan still being answered (`open`); a finding's dates (`on`); the dated claims per date (`claims_on`) |
| The claim | D | The date or the schedule it holds for, in a form `hours` reads: `on` from the brief, `schedule` on `hours` (0.62.7) |
| The ranking's file and a brief's candidate | D | `places/ranking-day-<N>-v<V>.json`; `cut: evening_before`; `BriefCandidate.dates` for a place in a night's area (0.62.6) |

A stop's research provenance is not among them: worked out from the claims it
cites (batch E).

## Not decided

- Nothing left to the owner: the *Done when*, the example request, the V1
  scope and the design questions were answered on 2026-12-11. The stored
  shapes are shown as they are designed (§ above).
- **Premises to test before building** (each under its task): the split's
  sweep and the scope function over the three example tracks (A, B; the
  discovery on `multi-day.gpx` and `multi-day-alt.gpx` is live Overpass
  unless cached, so on the owner's go); the replays of the per-day limits
  (B) and the merge (D). Batch 0 needs none.

## To sync with other slices

| Item | Goes to |
| --- | --- |
| PLAN.md § V1 scope: *Correction*'s "whether a locked day end holds (MD-6)" decided (in V1, D-103); *Multi-day stages*' "time near the overnight area" partly in V1 (the evening, D-107); *Multi-day research* gains the one store (D-109) | PLAN.md, by the owner |
| PLAN.md § V1 scope, *Still open* column: *Multi-day stages*' "how far the split fix goes" decided (the split from the overnight areas, batch A); *Multi-day research*' "the cap's figures" decided (40 a day, no carry-over, batch D); both emptied (2026-12-11) | PLAN.md, by the owner |
| docs/plan/engineering.md § *Multi-day: what to settle before it is built*: its tag «expose the conflict in V1; honouring the day end is V2» is superseded by D-103 | engineering.md, due now: the slice's design started 2026-12-11 |
| Slice 13's RC-3 («Slice 10 decides»): decided, the day end held | slice 13 |
| Overnight places that need the rider's own equipment, a category on request (batch C's note): V2 (owner, 2026-12-11) | future/v2.md § *Multi-day: not in the basic version* |
| A re-check of one date replacing the finding it names (the rider's doubt), with its field on the research plan's candidate and its merge case: no run asked for one; a moved date needs none, its findings filed under the new date (owner, 2026-12-14) | future/v2.md § *Multi-day: not in the basic version* |
| The buffer's shape: a flat 45 min a day, which takes half the slack of a short arrival day; proportional with a floor is the option to weigh (batch B's note): V2 (owner, 2026-12-11) | future/v2.md |
| A ranking of a night's options by several criteria (the area's size, the load, the evening's services), with the tie rules it needs: slice 10 keeps code to the nearest area each side and the planner's word (decisions 2, 11, 12; owner, 2026-12-12) | future/v2.md § *Multi-day: not in the basic version* |
| Repeated string literals as constants (owner, 2026-12-12, seen in the stop candidates): no static type checker runs, so a `Literal` is checked only at runtime by pydantic; counted 2026-12-12 in `src/`: `"mandatory_stops"` 15 times in 7 files, `"locked_decisions"` 9 in 7, `"attraction"` 18 in 10, `"overnight"` 11 in 7, the severities `"error"` 113 in 37 and `"warning"` 87 in 32 | slice 10b (owner, 2026-12-12) |
| Discovery over several days: overnight and settlement first (the outline needs only them), the other categories in the background (owner, 2026-12-12: "not V1"); the sweep's discovery took 3.5 to 5.6 min a track, attraction up to 81 s, overnight 44–56 s, settlement 11–20 s | future/v2.md |
| `replay_versions.py`, two additions (proposed while building batch A, owner's agreement 2026-12-12): the first step that fails under each version, found by hand once from step timings and missing documents; and expected differences given to it (a key added to a document) so only the rest is reported, filtered by eye three times (steps 4 to 6) | slice 10b |
| `plan_inputs_are_current` narrowed in V1 to the plan's own inputs (batch 0, owner 2026-12-11): § *Stops added after research*'s «Until then the check stays as it is» becomes "slice 10 narrowed it to the plan's own inputs"; the coverage rule stays V3 | future/v3.md |
| The request's day section in V2 (batch B item 2, owner 2026-12-13), each an added field and its readers, no stored value changed: "no limit on this day" against a trip limit (a `DayLimits` accepting `"none"`, the buffer refusing it), to consider again at design; the rider's pace per day (`DayRequest.rider`, pacing built per day); the stop rhythms per day (with `"none"`). Rest days or dates not one after another: the one change that needs a migration, since days are keyed by number | future/v2.md § *Multi-day: not in the basic version* |
| The specification's cleanup pass (owner, 2026-12-15): 331 KB in 8 files, 133 `R-`/`D-` entries averaging 36 lines, three over the 75-line budget (D-68 86, D-57 85, D-74 78), so the size is the count: entries merged or retired and the history kept inside them ("Built (0.63.x)", measurements) moved out, not text trimmed. After slice 10 closes, once D-103 to D-109 are final; widens 10b beyond "structure only" | slice 10b |
| `test_doc_budget.py` reports the size distribution per document type (specification entries, procedure steps, skill sections, slice files, modules), not only the items over budget (owner, 2026-12-15): the measurement the cleanup above starts from and is checked against | slice 10b |
| The replay's two gaps (owner, 2026-12-15): `replay_versions.py` compares JSON documents only, never the report `.md` (checked by hand twice for 0.63.3 and 0.63.4); every scenario's baseline differs from its replay by changes older than batch E (`pins_are_boundaries` added, `plan_inputs_are_current` warn to pass, fit-stops and validate-plan codes), so a new difference hides among them: baselines re-recorded as a reviewed change | slice 10a, *Stabilisation of the test infrastructure* |
| Planner cases as exploratory tests (owner, 2026-12-15): beyond the six `planner_trial.py` cases, "with this run's context, the rider says «…»: what does the planner do" — the rider's words mapped to a request change, a reading, a command or a question, over a set of utterances per decision point, the multi-day ones from the closing run (a night named by a village, the day-2 correction). The same cases under a cheaper model are the first measure of where one is enough. Chosen by a measurement first: a script beside `transcript_stats.py` labels each planner turn of the recorded runs and the closing run by what it did — mapping (the rider's words to a request change, a reading, a pin, a selection), running commands (choosing the next and its arguments, reading the response), judgement (§7, a recommendation, the report's prose), research (plans, briefs, reading results), relaying (telling, nothing decided) — and sums turns, tokens and time per label: the test of "the planner mostly maps input to actions", the decision points the cases cover first, and the work a cheaper model might take | slice 10a, *More planner cases from the script* |
