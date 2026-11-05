# Slice 5 — the plan says why, and nothing in it was hand-copied

**Status: run and closed.** `runs/20261104T165920Z-single-day`, 36 artifacts, `validate-plan` exit 0. What the run established and what it exposed is at the end of this file.

Two fault classes, one thin path over the same single day. Neither is
anticipated: both were measured by slice 4's own run, and the figures are in
docs/plan/slice-4.md § *What slice 4's run exposed*, which this file does not
restate.

## What the slice is for

**A plan today cannot say why it is what it is, and the last figure in it is
typed by a person.**

Every derived break's criterion is a riding-time mark and nothing else, so a
stop lands where the budget put it and the plan cannot say so. Slice 4's rider
read the km 10.88 break as a response to the climb at km 8–11 — the reading
the rule invites and does not support. And the step from an `evaluate-day`
response to a valid `DayPlan` is still a ~150-line script run by hand, which
is the one place in the whole workflow where a consistently wrong figure passes
every check: `save-plan` checks the structure and `validate-plan` checks the
plan against itself.

The two belong in one slice because the second is how the first is trusted. A
stop that explains itself is worth little if the explanation was transcribed.

## The eight tasks

In this order, because each makes the next one safe or possible.

**1. Document the run layout, which no file states.** A closed run holds 32
artifacts across four directories and nothing says which holds what.
docs/development.md § runs describes only what `create_run` makes — `input/`,
`exports/`, `workers/`, `manifest.json` — and so omits `route/`, `places/` and
`plans/`, which is 25 of the 32. The skill's exit checklist is the best
inventory there is, but it is a list of what must be *shown*, not a reference,
and one of its entries is a behavioural assertion sitting inside a list of file
locations. `manifest.json` lists all 32 as bare filenames with no writer and no
description.

So: a layout table in docs/development.md § runs, one row per path with its
writer and what it holds, derived from a real closed run rather than from the
existing prose. It belongs there because that is where someone already looks
for `runs.py` behaviour, and because it is tracked — a run directory is not.
The skill's checklist stays a checklist, points at the table instead of
doubling as it, and its misplaced behavioural entry moves out of the file list.

**It comes first because task 2 is built against it.** A tool that emits a
day's artifacts needs the inventory stated before it decides what to write,
not after. The table therefore records the layout as it stands, including the
part task 2 then changes: `day-1.json` and `day-1-with-visit.json` sit loose at
the run root, outside `plans/`, undocumented everywhere, and carried in the
manifest with the same standing as `plan-v1.json`. They are intermediate
`evaluate-day` payloads from walking the day by hand, and the table says so
rather than legitimising them. Task 2 either gives them a conventional home or
removes them, and updates the two rows. `route/profile-<track>.json` is
undocumented in all three places and needs no decision, only a row.

Deliberately not: per-artifact descriptions in `manifest.json`. That puts prose
in a machine record, written by whichever subcommand happened to create the
file, and the deferred `runs ls` would read the layout from the tracked
document anyway.

**2. Assemble a day, rather than hand-copying one.** The tool takes the day's
schedule response, its stops and its uncertainties, and emits the `DayPlan`.
It comes before the fixes below so each is exercised through it rather than
through a script, and it settles where a day's intermediate artifacts live.
The note is docs/plan/engineering.md § *Tooling gaps the slice-3 runs
exposed*; it is
deterministic code under the usual boundary — one JSON envelope, `--run`
required, no figure the inputs did not carry. `save-plan` validates a draft;
this is what builds one.

A second call for the same day writes the next version rather than replacing
the first: `plan-v1.json` is versioned because D-13 decided a plan's history
is part of the run, and a day is the same kind of artifact one step earlier.
Three things follow from it, and the first is why it is not optional — a tool
that overwrites its own output leaves the run unable to say which figures the
saved plan was built from. The other two are what the versions are *for*: a
day can be moved back to an earlier version when an adjustment turns out
worse, and two versions side by side are what a rider is actually looking at
when they ask why a day changed. That also settles the loose `day-1.json` and
`day-1-with-visit.json` pair task 1 records: they are two versions of one day
that happened to be named by hand.

**3. One reach budget replaces A-14 and A-15.** The rule, its three worked
costs and the town it recovers are in slice 4's write-up. The change is that
along-track distance becomes a term in the cost rather than a gate that runs
before it, so the candidate set is no longer narrowed by the measure the cost
exists to weigh. This supersedes both accepted assumptions rather than
amending either, so it needs its own entry in docs/specification.md and
A-14/A-15 marked spent.

**4. A candidate weight from the kept tags, used twice.** At km 10.54 a picnic
site and a shelter sat at the same kilometre and **7.6 metres of reach cost**
chose between them; in rain the shelter is far the better stop. `KEPT_TAGS`
already retains `shelter`, `covered` and `bench` so the discrimination can
happen at match time, and match time is exactly where it does not happen. One
weight per place, derived from its tags, feeding both the match tie-break and
the window score `density_scan` already carries at 1.0. It comes after task 2
because it is a term in the cost that task 3 defines.

**5. A stop states its criterion.** What placed it — the riding-time mark —
and the terrain it follows, so the rider can tell a decision from a
coincidence. Only the note: whether placement should consider terrain at all
is a change to the rest rule and so to A-12, and it is **not** in this slice.

**6. No figure reads as a recommendation it is not.** `duration_min:
13.785585942258145` is a remainder, `27.571 / 2`, and it reads as advice.
Round it, and have the stop say what it is.

**7. Two reports that describe what the run did, not what the code does.** A
service gap names which other categories cover it — slice 4 warned about
43.7 km of dry route while the rider passed 26 shops 43 m off the track at
km 38.2, because the gap finding never cross-references the other categories.
And the source register's OpenStreetMap rows come from a format string while
`CATEGORIES` carries human descriptions nothing uses. Lands in the gap report
in `places` and in `_overpass_source`.

**8. Run the slice.** Same track, same `example/request.single-day.json`,
closing one run directory someone can open.

## What tasks 1 and 2 settled

Built, not yet exercised in a run: the run of task 8 is what tests them.

- **The layout table is in docs/development.md § runs**, one row per path with
  its writer. Checked mechanically against all 16 run directories rather than
  by eye: every file in every run has a row, and against the slice-4 run no row
  matches nothing. It surfaced one path the table deliberately does not carry —
  a root-level `plan.json` in the very first run, written before `save-plan`
  and D-13 existed.
- **`assemble-day` builds the day** (D-30), reading every figure from the
  schedule response and the stop documents. `save-plan --day` takes a plan's
  days from what it wrote, so no figure is copied anywhere.
- **The check nothing could do before: the stops have to add up to the
  schedule's own stop time.** Slice 4's day is the case. Its three stops came
  from `match-stops` and its figures from a second evaluation that included a
  40-minute visit; assembling from those two documents alone is now an error,
  and adding the visit's own file reproduces the hand-built day **field for
  field**. That is both the fault and the proof the tool replaces the script
  rather than approximating it.
- **A day's documents live in `plans/`, named for the day**, and a rebuild
  writes `plans/day-<n>-v<N>.json` rather than replacing one. The loose
  `day-1.json` and `day-1-with-visit.json` are superseded: the table records
  them as from runs up to slice 4, and the skill now redirects `evaluate-day`
  to `plans/day-<n>-schedule.json`.
- **The judgement is a separate input.** `DayJudgement` carries the date,
  assumptions, uncertainties, overnight area and provisional state — what no
  tool can calculate — and rejects an unknown field rather than dropping it,
  so a misspelling cannot lose an uncertainty.

## What task 3 settled, and what it changed

**D-31: one reach budget, `0.2 x metres along + 2 x offset_m <= 1000`.** A-14
and A-15 are both spent. The budget of 1000 m is where the bounds it replaces
already stood — 500 m off the track, ridden out and back, was the most
expensive single thing they admitted — and it fixes the along-route reach at
five kilometres with no detour.

Re-running slice 4's own day against its own `places.json`, which needed no
live query, **three of three stops took a place where two did before**:

| Stop | Took | Offset | Along | Cost |
|---|---|---|---|---|
| rest, km 10.88 | picnic site (unnamed) | 43 m | −0.34 km | 155 |
| meal, km 21.87 | Restauracja "Koniuszy" | 18 m | +1.39 km | 314 |
| rest, km 36.32 | Bielawa Frankowskiego | 14 m | +2.07 km | 441 |

The third is the done-condition: the stop that stayed a bare position takes the
town the gate threw away, and it is the sheltered bus stop 14 m off the track
that slice 4 named. The viewpoint at 1470 m off still costs 2966 and is still
refused.

**Two changes nobody asked for, and the rider has to judge them in the run:**

- **The meal stop moved.** It was Dom pod twierdzą, 170 m off the track and
  20 m from the stop's position; it is now Restauracja "Koniuszy", 18 m off and
  1.4 km further on, which is 314 against 344. This is the rule working as
  written — a detour counts double, the route is ridden anyway — and it is the
  first case where the new weights change a match that the old rule got *a*
  answer for rather than no answer.
- **The named-place precedence is gone, and nothing has replaced it yet.** A-15
  ranked any named place ahead of any unnamed one and only then compared costs.
  Bounded by a 1 km gate that was a reasonable tie-break; unbounded it
  preferred a named village 2.1 km *back* along the route to an unnamed picnic
  site 340 m away, so it went with the gate. Until task 4's weight exists, an
  unnamed bench 10 m away beats a named café 300 m on. That is asserted in the
  suite rather than left implicit, so the gap is visible —
  `test_the_order_is_cost_alone_and_a_name_does_not_outrank_it`.

**What a refusal now records.** `StopSearch` carries the budget and both
weights, and every nearest candidate carries its own `reach_cost_m`, so a stop
that stayed a position says in cost terms why none qualified rather than
leaving a reader to re-weigh a distance.

## What task 4 settled

**D-32: one weight per candidate, from its own tags, used at both places a
candidate is weighed.** Base 1.0, plus `roofed` 0.5, `named` 0.5, `seating`
0.25, `documented` 0.25, `contactable` 0.25. The match orders by
`reach_cost_m / weight`; the density rule's window score becomes the sum of
its candidates' weights. `opening_hours` is worth nothing, because L-08
measured it as misleading twice over; `website` is the tag that paid.

**The case the slice named is answered.** At km 10.54 the shelter costs 163 to
reach and the picnic site 155 — 7.8 m apart, which is the noise slice 4
objected to. Weighted 1.50 for being roofed, the shelter ranks at 109 and
wins, and the stop's note says *"weighted by 1.50 for being roofed"* rather
than leaving a reader to infer it.

Re-matching slice 4's day offline, every stop moved to a candidate its tags
say more about:

| Stop | Took | Cost | Weight | Ordered by |
|---|---|---|---|---|
| rest, km 10.88 | shelter (unnamed) | 163 | 1.50 roofed | 109 |
| meal, km 21.87 | Stodoła | 337 | 1.75 named, contactable | 193 |
| rest, km 36.32 | Bielawa Plac Kościelny | 481 | 2.50 roofed, seating, named, contactable | 192 |

The meal stop is now a restaurant with a website rather than one without; the
km 36.32 rest is a named sheltered bus stop with a bench rather than the
unnamed platform 40 m cheaper to reach that task 3 had selected.

**On the window score this route does not discriminate, and that is the
finding.** Weighting raises km 63–65 from 193 to 248 and km 0–1 from 75 to 98
— mean weights 1.287 and 1.307 — so both windows keep their order and the
rule's output is unchanged. Same shape as A-16's core factor: only a second
route can tell the weight from a property of this one, which is why slice 8
carries it.

**A weight orders, it never admits.** Admissibility stays on the unweighted
cost against the budget and a window is still accepted on its raw count.
`bin_candidate_weights` derives the per-bin means where an area is read rather
than writing them into the shared bins table (D-23), and a bin with no
candidate has no weight rather than 1.0.

## What task 5 settled

**D-33: every derived stop states its criterion.** The riding-time mark that
placed it, the stretch since the previous stop, the climbing over that stretch
and its steepest leg, and `placement_reads_terrain: false`. The note opens
with the same thing in prose, because the note is what reaches the plan.

On the single-day route:

| Stop | Mark | Stretch | Climb | Steepest |
|---|---|---|---|---|
| rest | 1.0 h, km 10.88 | km 0–10 | 253 m | km 9–10, 76 m |
| meal | 2.0 h, km 21.87 | km 11–21 | 304 m | km 17–18, 71 m |
| rest | 3.0 h, km 36.32 | km 22–36 | 97 m | km 33–34, 23 m |

Both halves of slice 4's finding are now visible in the plan itself: the first
stop does follow the route's steepest kilometres and says the rule did not
read them, and the third says it follows 97 m over 14 km — the stop that
"looks forced to a distance, because it is".

**Terrain is stated, never used.** The rest rule still reads riding time
alone; whether placement should consider terrain is a change to A-12 and stays
out of this slice.

**Only whole legs inside the stretch count.** A leg straddling the stop
carries climbing from past it, and prorating it would assume the climbing
inside it is spread evenly. A day supplied as bare figures therefore reports
its terrain as unresolved rather than attributing the whole day's climbing to
its first stop, and an unmeasured leg makes the total unknown rather than
smaller.

**A matched stop keeps the criterion.** `match-stops` rewrites a stop whole,
and the note now opens with what placed it before saying what was found there.
`criterion` is dropped at assembly like `after_h`, so the plan carries it as
prose and the figures stay in the document they came from.

## What task 6 settled

**D-34: a derived figure is rounded to the precision the rule has.**
`duration_min: 13.785585942258145` is now **14**, and the stop's note says what
it is: *"Its 14 minutes is this day's 28-minute rest budget divided between 2
break(s) and rounded to the minute: a share of a budget, not a recommended
length for a break here."* A meal at the ceiling says that instead. A derived
position is rounded to the metre, since km 10.880017326017903 asserts a
precision GPS does not have.

**The day's stop time is now what its stops take** — 58 minutes on the
single-day route — while `derived_total_minutes` 57.571 and `rounding_min`
+0.429 keep the rule's derivation checkable. Leaving the two apart would put a
day at odds with the breaks inside it, and `hard_limits_respected` recomputes
the budget from the stops.

**A break that rounds to nothing is a finding**, `rest_stops_rounded_away`,
rather than a stop that quietly disappears. The meal floor is applied before
rounding, so rounding can only move a meal up.

**Measurements are not rounded.** Distance, ascent and riding time keep the
precision of the arithmetic that produced them; only figures the rule *chose*
are rounded, where the digits claimed a decision nobody made.

## What task 7 settled

**D-35: a report says what the run did, not what the code does.** Both halves
were written by the code's shape rather than by the run's findings.

**A gap in one category is not a gap in everything.** The water gap on slice
4's route now reads, from that run's own `places.json`:

| Covering category | In the stretch | Nearest the track |
|---|---|---|
| rest | 235 | km 32.6, on the track |
| attraction | 115 | km 19.9, 4 m off |
| supplies | 66 | km 58.9, 10 m off |
| food | 30 | km 39.9, 10 m off |

So the 43.7 km "dry route" warning can no longer be read as a stretch with
nothing in it, which is what it was while the rider passed 26 shops at km
38.2. A category whose query failed is reported as unknown inside the stretch
rather than counted as empty, and where nothing covers it the finding says so.

Every covering category is listed, not the largest few: a cap by count would
have dropped food and supplies, which are the two that matter for a gap in
water. The nearest candidate is the one nearest the **track**, since a gap has
no reference position inside it.

**The source register reads as prose.** `CATEGORIES` carried a description of
every category that nothing read, which is why a register row came out of a
format string. Rows now read *"Restaurants, cafes, bars, pubs and takeaways,
within 1.2 km of the route (OpenStreetMap)"*, and the `claim` from the same
description, so the OpenStreetMap rows read like the research rows beside them.
A description stays an enumeration; the caveats belong to the source's
`limitations`, where the licence and "presence is not verification" already
sit.

## Done when, all observable in the closed run

- **No figure in the plan was typed by hand.** The day came from the assembly
  tool and the call is in `events.jsonl`. No helper script appears in the run.
- **A rejected candidate is rejected on cost, not on raw Δkm.** The stop that
  stayed a bare position at km 36.32 either takes a candidate under the reach
  budget or says, in cost terms, why none qualified.
- **At equal reach cost the roofed place wins, visibly**, with the weight that
  decided it recorded rather than inferred.
- **Every stop says what placed it**, and no duration carries false precision.
- **A reported service gap names which other categories cover it**, or states
  that none do.
- **The source register reads as prose a rider can act on**, not as a format
  string.
- **Every path in the closed run has a row in the layout table**, and no row
  describes a path the run does not produce — the table written in task 1 and
  corrected by task 2 wherever task 2 moved something. The loose `day-1*.json`
  files are either in `plans/` with a stated purpose or gone.
- `validate-plan` exits `0` and the run closes `complete`.

## What the run established

`runs/20261104T165920Z-single-day`, closed `complete` with 36 artifacts,
`validate-plan` exit 0 with one warning — 64.7 km against a 60 km preference,
which is a preference with an explanation. Every done-condition above holds,
and three of them only because of this slice:

- **No figure in the plan was typed by hand.** Two `assemble-day` calls and one
  `save-plan --day` are in `events.jsonl`; no helper script appears in the run,
  against the ~150-line script both earlier runs needed.
- **All three derived breaks took a place**, where slice 4 left one as a bare
  position: an unnamed shelter at km 10.54, Stodoła at km 23.36, and Bielawa
  Plac Kościelny — a sheltered bus stop with a bench — at km 38.28, the stop
  that stayed a position before. No stop carries a search, so the check that
  warns about silence had nothing to warn about.
- **The roofed place won visibly.** The km 10.88 break reads *"weighted by 1.50
  for being roofed"*: the shelter costs 163 m to reach against the picnic
  site's 155 and is still the better stop. That is the 7.8 m of noise slice 4
  objected to, settled in the run.
- **Every stop says what placed it**, and the third break says it follows 97 m
  over km 22–36 — the stop that looks forced to a distance, because it is.
  Durations are 14, 30, 14 and 40 minutes; nothing reads as a recommendation.
- **The gap warning named its cover**, which is what decided that no service
  was researched at all: the 43.7 km with no water holds 66 shops and 30 food
  places, the nearest 10 m off the track, so the day turns on no single
  service. The whole research budget went to sights, and the register rows read
  as prose — *"Drinking water: public taps, fountains and water points, within
  400 m of the route (OpenStreetMap)"*.
- **Nothing left the machine.** All seven discovery chunks were cache hits, 24
  and 44 hours old, and the plan's source rows carry those retrieval dates
  rather than today's.

The research worker spent 18 of 18 retrievals on six of 406 attraction
candidates and settled the one the day needed: the Church of Peace publishes
hours for every month and states about 40 minutes, so it is the only candidate
on the route whose duration a source gives. Twierdza Srebrna Góra and an hour
in the Świdnica centre are nested as alternatives on that stop, not added
beside it — the three together would be 8.4 h against an 8 h hard limit.

## What the run exposed, for whichever slice takes it

Three defects, all found by the run and none by a test.

- **A researched visit forces the derived stop budget to be restated as
  stated.** `evaluate-day` takes a derived budget or `--stop-minutes`, not a
  derived budget plus an addition, so adding the 40-minute visit meant passing
  98 minutes and the day's own schedule block now reads "Stop time was stated
  by the caller, not derived" for a figure 58 minutes of which the rule
  derived. Nothing is wrong in the arithmetic and nothing was retyped, but a
  reader of the plan cannot see A-12's derivation without opening the first
  schedule response. Lands in `evaluate-day`: a derived budget needs to be able
  to carry an addition and say which part came from where. **Fixed**, as task 1
  of docs/plan/slice-6a.md and D-38: `--stop-addition` takes the stop document
  the visit is stated in, the budget keeps its own assumptions, and the day
  reports the budget, the additions and the total separately. The visit at
  km 64.651 that prompted it is now an after-ride activity rather than a break
  (D-39), so it no longer competes for the day limit either.
- **A gap's cross-reference reaches no artifact.** D-35's `covered_by` figures
  are in the response and in the report, and `places/places.json` carries
  radius, status and found per category with no gap at all, while
  `events.jsonl` records the issue code without its detail. A reader of the
  closed run can see that `long_service_gap` fired and cannot see what covered
  the stretch. True of the `longest_gap` figures before this slice too, so the
  cross-reference did not break it — it made it worth fixing. **Fixed:** the
  artifact now carries the whole per-category summary the response does, gaps
  and their cover included, beside the counts it is derived from.
- **Two of the day's own inputs were nearly lost.** The day judgement — the
  date, the assumptions, the uncertainties, everything no tool can calculate —
  was passed from a scratch path outside the run, so `assemble-day` recorded a
  path that would not exist the next day. Caught by checking the closed run
  against task 1's layout table, not by eye, which is the first thing that
  table has been good for. The judgement and the visit file are now in
  `plans/`, the day was reassembled from them as `day-1-v2.json` — identical
  field for field to v1, which is why the versioning mattered — and the table
  and the skill both gained the three rows they were missing. **Fixed in the
  code as well as in the instructions:** `assemble-day` now warns
  `day_input_outside_the_run`, naming every input the run does not hold. A
  warning and not a refusal, because the tool cannot tell a durable path
  outside the run from a temporary one, and a rule that had to would need a
  list of exceptions (D-28, D-30).

A fourth, smaller: the worker returned the cathedral's name ASCII-folded
(`Katedra sw.` for `Katedra św.`) although the brief said not to retype a name.
It reached no stop, so it cost nothing here; a name that had reached one would
have cited a place the discovery pass did not position under that spelling.

## Deliberately not in this slice

- **Whether stop placement should consider terrain** rather than only the
  riding-time budget. It changes the rest rule and A-12, it is the largest
  question slice 4 raised, and it deserves its own slice.
- **The density rule's background**, which is a mean of raw counts while every
  figure it reports is per kilometre. Recorded in slice 4; it changes no
  answer on this route.
- **Comparing or merging two versions of a day.** Task 2 keeps the versions so
  the question can be asked later; answering it is a tool that reads two of
  them and says what differs, and merging is a further step again. Recorded
  under § Observability and reuse in docs/plan/engineering.md.
- `rank-candidates` as a full ranking pass — task 3 takes the one weight the
  match needs and nothing more.
- Multi-day and `propose-stages`, still blocked on detour costing
  (docs/specification.md §6).
- The second worker (slice 6), the rider driving a run (slice 7), a second
  route (slice 8), the benchmark (slice 9), daylight, `render-report`, and the
  audit pass.

## Before it runs

Four of five categories and the whole of `rest` are cached under D-24, so the
slice needs no live retrieval for discovery. What it does need live is the §5
research for the sights, bounded as slice 4 bounded it.
