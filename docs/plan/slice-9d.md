# Slice 9d — the open findings of slice 8e and its closing runs

**Status: in progress** (owner, 2026-11-30; updated 2026-12-02): batches
A (0.35.1), B (0.35.2), C (0.35.3), F (0.36.0), D1 (0.37.0) and D2 (0.38.0)
built and committed, D2's store holding PL from its first extraction; E
built and committed (0.39.0, 44708d3). Added 2026-12-02 from the owner's
run of that day: batches H (37–39, local; built, 0.40.0) and I (40, a
rule; decided and built, 0.41.0), committed (7e6a49e). Closing runs
(§ Closing runs): the worker trials and the smoke run done, route 2
re-recorded and its scenarios extracted again (2026-12-03). G
moved to V2. The design rounds that decided D to F are kept
below: round 2's open items, round 3 (D, S-1 (b) and S-2 strict after its
sweep), round 4 and § Sweep, batch F (E and F). Renamed from
slice-8xx.md, the holding file for findings with no slice. Its entries are the
ones the triage of 2026-11-23 left here: local fixes, and rules to design
before they are built. An entry says what goes wrong, a case, what it costs,
the fix's size and its home. Its place in the sequence is not decided.

**Order** (owner, 2026-11-27; batched 2026-11-30): the local fixes first,
then the rules, each a sentence and a sweep before the owner decides. Both
are split into batches, each tested and delivered on its own: its tests, a
replay as verification, a version bump where its output changed, and its
lines in the as-built record. See § Batches.

## Batches (owner, 2026-11-30)

Every entry is in one batch. A to C are local fixes, in any order, A first
(what the rider is shown). D to G are rules; E comes after A, which names
the buffer.

### Local fixes

| Batch | Entries | Touches | Verified on |
|---|---|---|---|
| **A. Finish time and the buffer** | 1, 20, 26, 18 | `schedule.check_finish`, `stages._closest_miss`, `validate`'s hard-limits check; skill §4.1, procedure validation.md | slice 8e's second closing run and its 16 km/h replay |
| **B. What reaches research** | 2, 12, 19 | `discovery.stretch_view`, `ranking`, `brief` and its model | route 2's runs: `food` failed, Grób and Krzyż pokutny declined |
| **C. Responses and records** | 3, 21, 24, 30 | `cli/app.py`'s projection, `models/request.py`, `stops`, `validate`'s `source_ids_resolve` | the two-version replay over every scenario (testing § 6) |
| **H. What the rider and the planner are told** (2026-12-02) | 37, 38, 39 | skill and procedure §4.1, skill §1, `cli/app.py`'s projection, tools.md | run `20261202T151921Z-single-day-alt`, on a scratch copy |

*Done when*, by batch:

- **A.** A preferred finish over an unknown buffer reads unverifiable, at
  warning severity; a finish past the limit never prints the limit's own
  minute; `no_variant_meets_hard_limits` names a finish miss as it names a
  distance one; the skill and the procedure call the buffer by one name and
  state a day's end in one sentence.
- **B.** A failed category is left out of the stretch counts and named, as
  a not-searched one is; a declined place is not in a ranking, is counted
  under its own reason, and no departure note counts it; a worker's brief
  holds nothing the worker may not read, and no worker reports a brief
  fault for it.
- **C.** A refused call under `--field` keeps its own code; two agreements
  on one day's spare time save without a hand merge, each quote whole; a
  route-end position and an unnamed place raise no reading; every id a plan
  cites resolves against what the check names as its sources.
  Two choices are the owner's before C is built, since each changes what is
  stored: 21's (the skill names the merge, or an entry per agreement summed
  by day) and 30's (the plan copies what it cites, or the check reads the
  run's registers).
- **H.** §4.1 shows the selected day's stops before it asks about the
  effort floor, and the shortfall says which shown stops count as rest; a
  rhythm's minutes come only from words about that rhythm; a call that ran
  and wrote keeps its message and issues beside `field_unknown`, and a path
  naming an envelope key says so.

### Rules

| Batch | Entries | The decision they share |
|---|---|---|
| **D. Opening hours at arrival** | 4, 34 | when and against what a stop's mapped hours are read: D-86's accepted approximation, and the calendar's source |
| **E. The buffer and the room** | 17, 35 | what of the day's time the rider owns (D-60, D-68); after A |
| **F. Meals** | 13, 27 | A-12's meal interval and D-85's fold across a re-plan |
| **G. Stale inputs** | 31 | moved to V2 (owner, 2026-11-30, § Design, round 1) |
| **I. Revisions that change nothing** (2026-12-02) | 40 | whether a revision equal to the current one is written (D-44, `Run.write_revision`) |

*Done when*, for each: the rule in a sentence, swept over its inputs and
replayed on the recorded runs its entries name, decided by the owner; then
built, replayed again, and its as-built record written.

### Closing runs (owner, 2026-11-30)

Once, at the slice's end, after the last batch: route 2 re-recorded under
batch F's food rule, its two scenarios extracted again (cut at step 71 in
batch F); the worker benchmark's live trials (testing § 7: `sights-constant` and `services-constant`, read for
`refused_calls`, `refused` and the `brief` digest), then a smoke run
(testing § 13). They show what no replay can: whether a worker still tries
a read the brief no longer points to (19), and the day's end and the buffer
as a rider is told them (18). No batch runs them on its own.

**Smoke scenarios updated** (2026-12-02). Both labels `meal-40-minutes`
read `request.rider.meal_minutes`, which 0.36.0 removed (batch F), so they
could not be met. Each now judges `stop_line_minutes` (`meal`, 40, D-90).
Route 1's recorded run now meets it from «In Świdnica plan 40min for a meal
in town center», and its test asserts that. Both loaders (`smoke_run`,
`planner_trial`) now refuse a `request_value` path the request record's
schema lacks (`planner_trial.request_path_problem`), so a removed field
fails the offline tests. The ride date, 2027-06-12, stays: Zielona Linia
has no 2027 pages yet (404), so the store holds no 2027 holidays and the
covered shops' hours read unknown on it; a run reads that as expected.

**Worker trials, done** (2026-12-02, 0.41.0 at 7e6a49e, nothing copied in;
3 trials each, sets `worker-sights-constant-20261202T165401Z` and
`worker-services-constant-20261202T165653Z` in `~/gpx-trial-workers/results/`).
No trial refused a call (`refused_calls` 0 in 6, `refused` empty). The
baselines predate that measure. So no worker tried a read the brief no
longer points to (19). No save was refused, and no worker read the schema.
Every other measure is inside the baseline's min–max but for a turn more at
the most (sights 8 against 7) and the services' writing turn (median 4.7k
against 3.4k, max 6.4k against 4.8k). Labels: S-7 0 of 3, as before; S-11
2 of 3, as before. The brief's digest differs from the baseline's, as batch
B meant. Seen, not new: no services trial wrote a source (0 in 6, and 0 in
the baseline's 3) though each spent 3–4 retrievals. Both sets are the
cases' baselines (owner, 2026-12-02; `--set … --write-baseline`), replacing
2026-11-26's: the brief and instruction digests had moved (testing § 7, *The
comparison*). The empty cases were not run and keep theirs.

**Smoke run, done** (2026-12-03, 0.41.0 at 7e6a49e, the smoke scenario
updates above copied in; planner Sonnet 5.5 at high; set
`smoke-route-1-baseline-20261203T083007Z` in `~/gpx-trial-smoke/results/`).
The planner closed the run itself; the run was reliable. Labels 6 of 6,
`meal-40-minutes` met under its new judge. No property failed;
`source_minutes_cite_a_finding` was skipped, as before. 71.2k planner output,
43.0k workers, peak context 195k, 99 turns, 5 rider messages, 891 s, all
within the caps. Against 2026-11-30's set: 74.0k, 52.5k, 201k, 100 turns,
7 messages, 988 s; `lake-in-plan` 0 → 1. One run each, and the package,
instructions and scenario differ.

What only a driven run shows:

- 18 shown: «The day must end by 16:40 (your 17:00 train less 20 min). The
  plan ends 15:16, its 30 min buffer included.»
- H, the order shown: the day's stops come before the effort-floor question.
- H, the shortfall partly shown: «your stops hold 20 min of food against the
  effort model's 36 min» names no stop.
- H, «the call itself ran» not shown: no `field_unknown` came up.
- E shown: the 83 min fill was asked at §4.1; the 5 min looks were priced
  before the re-proposal (ends 16:32 against 16:40).

Seen:

- The ~25 km shop breaks were dropped from the first proposal because the
  rider's own stops are at most 24 km apart; they were settled only after the
  rider repeated them.
- Discovery's background start was cut off with its wrapper and restarted.
- `plan_inputs_are_current` warned on request v1–v3: entry 31, V2.

**Route 2 re-recorded** (2026-12-03, the owner driving, 0.41.0, planner
Sonnet 5.5 at high; run `20261203T090048Z-single-day-alt`, session
`e4872a9f`). Closed on «plan accepted» after 7 rider messages; 88.2k planner
output over 91 turns, peak context 218k. The meal line «make supply stop at
48km as meal» was answered «40min is enough» (Rabat), the exchange batch F
expected. Its calls' faults, each placed (§ Appendix):

- 11 `field_unknown` of about 105 calls, each a retry turn. 5: a `*` over
  items of different keys (`resolve-stops`' `outcome.*` by resolution,
  `query-places`' `tags.*`), the error listing one item's keys without its
  index. 1: the skill's `trigger`, which `rank-candidates`' `top` lacks;
  §6's `duration_min` is `minutes` in `propose-stages`' response. 5:
  guessed paths (`stops.*.km`, `days.*.spare_time`, `variants.0.issues`,
  `exports.*.path`, `*`), twice `--field 'nothing'` to get the key list.
  To slice 9c.
- `save-research-plan` refused a `note` past 300 characters that the
  published schema allowed to 4000: fixed, § As built, *The research plan's
  note* (0.41.1).
- The planner ran one web search of its own, after research, on «is there
  more to see in Żmigród instead?», beside six `query-places` calls by tag;
  nothing from it reached the plan uncited. To slice 9b.

What only a driven run shows, read from its dialogue:

- F shown: the first proposal sized the km-48 meal at the day's 57 min,
  and the rider answered «make that shorter 40min is enough».
- H, the shortfall shown: «The rests total 40 min against the effort
  model's 43 min. The four 10 min rests (km 24, 37, 71 and 85) count as the
  breaks, and the km-48 meal counts as food», after the day's stops.
- H, the rhythm's minutes: the planner asked rests and small stops in one
  question («How long should each rest be, and how long each small
  attraction stop?»), so «lets start with 10min stops» set both; nothing
  else became the break length.
- H, «the call itself ran»: the planner called again after each
  `field_unknown` rather than reading the document it was told was written;
  batch I made the repeats write nothing (`revision_unchanged` 7).
- 18, seen once wrong: until the last message the day's end was one
  sentence («the day ends 16:08 with the 20 min buffer»); the final plan's
  read «riding is done by 16:07 and the day ends 16:22, both including the
  20 min buffer», two end times, the buffer in both, and the Żabka stop
  after the ride between them. To slice 9c (§ Appendix).
- E shown: the fill priced by the tool (7 stops, 89 min with detours; the
  Żmigród visit, 33 min) before the rider chose.

**Route 2's scenarios extracted again** (2026-12-03, 0.41.1, offline).
The recordings are unchanged: the run was served from cache, and its 8
answers equal the committed ones, so only their notes differed and they
were kept. `route-2` holds the run's 45 steps; one is left out, the
refused `save-research-plan` (seq 47), whose input was overwritten by its
retry. Replayed `--against` the run: every step's status as recorded, every
document equal but the prefetch's stand-ins and `retrieved_at`. Three
gaps in `extract_scenario.py` were fixed for it, each with a test: a call
that wrote nothing under batch I (`revision_unchanged`) is rebuilt from the
version it left current; a research plan drafted outside the run is
rebuilt from the saved one, less what the command fills; `fit-stops`'
draft is a file input. `route-2-finish-by-detours` is rebuilt on the new
base: the run's last readings and selection, its 20 min buffer, and a hard
finish of 16:10. The day ends 16:22 with 23.5 min of detours, so
`propose-stages` meets no variant and `select-variant` refuses
(`variant_breaks_hard_limits`, D-59); at 16:30 both pass (tried). The
baselines and route 2's `benchmark.json` are rewritten; the benchmark's
fields that `assertions.md` did not define (the planner's model and
effort, each agent's models and efforts, the report's window) are defined
there. The fixtures hold the owner's words: the owner approves them before
the commit (testing § 6).

**Scope review** (owner, 2026-11-30, at 0.35.0): every entry was checked
against the code and found still open. 33 dropped: slice 9b's web-call log
fills `retrieved_at` (*A worker writes its sources and counts its retrievals
by hand*, its case added there). 32 moved to slice-10.md beside MD-4, the
cap per day, which amends the same D-64. 22 moved to slice-9b.md, designed
with its item 1, the prefetch's top-up. 11 merged into 34: its fix needs the
holiday calendar 34 chooses. 18 moved into the local batch: wording, no rule.
36 moved to slice-10.md beside MD-5: its look-up was for an overnight
area's source, checked in the run's transcript. 19 kept here, slice 9b's
duplicate (*The brief names a prefetch file the worker may not read*)
folded into it; 24 and 9b's *Unnamed places reach the plan as stops* cite
each other.

Entries keep their numbers, since they are cited; 16 and 25, inputs to slice
8e's close, were dropped when it closed; 29 moved to slice 9e, 28 to slice
9b and 14 to slice 11 (owner, 2026-11-27). Moved out the same day
(owner), each under its slice's § *From slice 8e's closing runs*, by its
title: 6 and 8 to slice-9.md; 7, 9, 15 and 23 to slice-9b.md; 5 and 10 to
slice-9c.md.

### Design, round 1 (owner, 2026-11-30)

Decided; D to F are designed before they are built, and their sweeps are
still to run.

- **D, entry 4.** One arrival per stop, the earlier stops' detours counted,
  read by the hours check and published alike (option a). The riding mark
  (`after_h`) stays free of detours: it is a position along the route, which
  the rest and meal clocks and the merge window read. Only the arrival, a
  clock time, counts them.
- **D, entry 34.** A trading ban reads a shop's mapped hours as unknown,
  with a reading naming the ban, never closed. Chain- and country-level
  facts (chain, country, rule, source URL, retrieved) are extracted after a
  run by a script or agent from its prefetch texts and worker results, and
  land as a diff of a data file in the repository, reviewed, never written
  by hand (option a). A run reads it as package data, so D-06d stands.
  Workers reporting such facts typed, a chain's hours derived from OSM, and
  a cache runs write go to V2 (docs/plan/future.md § Research, *A store of
  facts across runs*). The calendar of holidays and trading bans comes from
  the same extraction; a date no extracted fact covers stays unknown (D-04).
  Rejected: a calendar computed from the statute's rule, a rule kept by hand.
- **E, entry 17.** A buffer the rider states is `limits.buffer_minutes`,
  quoted. Where it is set, `propose-stages` and `adjust-variant` read it and
  refuse `--buffer-h`; where it is empty, the flag is the agent's figure,
  else the default. The proposal's `pacing` carries `buffer_h` and its
  origin. "Use 30 min of the buffer for stops" is one request version: the
  buffer lowered and a `spare_time_taken` entry.
- **E, D-68's threshold.** The buffer the day carries, the rider's where
  stated, is also the threshold of `ask` (option a): one figure.
- **E, entry 35.** Where the rider's words name stops and their minutes, a
  deferred spare-time answer is read as "fill the room": the first plan
  fills it with ranked places at those minutes, the buffer kept. A deferral
  without such words is asked again with the plan.
- **F, entry 27.** Mostly as recommended: a stop the rider lengthens to
  answer the meal question is recorded with kind `meal`, so it holds the meal
  across a re-plan (D-85), no new rule. A rider's snack stop holds a break
  (D-85), stated in the procedure.
- **F, entry 13 and the food time: the proposal to sweep.** Rest and food
  are two models, each a rate per counted hour of riding and a floor read on
  the day's totals (D-14); a minute counts once. The food rate is meal
  minutes over the meal interval, the model's (30 min / 2 h) or the rider's,
  both stateable as the pacing's figures are. Food time is a meal and the
  stops of kind food, water and resupply, the rider's lines and a resupply
  rhythm alike, so resupply minutes leave the rest floor. Meal marks fall at
  the interval and take the food budget the rider's food stops left, as rest
  marks split the rest budget. The final hour stays as it is: the model's
  marks out of it, a rider's rhythm into it (owner, option a): a rhythm
  promises the gaps between stops, which the finish only ends, and the
  model's exclusion is its own assumption. The procedure states the
  rhythm's case in a sentence. The sweep: riding
  2 to 9 h × nothing stated, a rest rate, a meal, a snack or resupply
  rhythm, a meal line; replayed on entry 13's and 27's days (19 and 16 km/h)
  and the runs with a rhythm; read for food and rest minutes and stops per
  day. A kind `food` line stays: eating at a café that is not the day's
  meal, counted as food time like a resupply.
- **G, entry 31.** Moved to V2 (option a): stops added after research are
  trusted only once research covers them, by researching them again or by
  counting the prefetch as their research, a change to the research flow
  and not to a check. The check stays as it is; batch G closes empty. Slice
  10's MD-3 is its own check and is unaffected. Had it been built, a stop
  would have been named only where it has a named place of a kind research
  covers (a sight, food, supplies), never a rest or a town position.
- **Seen in batch C, not built.** The town position offered restaurants as
  alternatives moved to slice-9b.md, *Unnamed places reach the plan as
  stops*.

### Design, round 2: open items (2026-11-30)

A review of D to F against the code, looking for major components the
design does not yet state. None reopens a round 1 decision. Each item
stands alone: the problem, the case or the code, the options with the cases
each adds or removes, a recommendation. None is decided; they are picked up
before the sweeps. Item 2 was approved in round 1 and is recorded here.
D's items 1 to 7 are decided in § Design, round 3; E's and F's in §
Design, round 4.

**D. Opening hours at arrival**

1. **A stop's place is chosen before the earlier detours are known.**
   `place_day_stops` (`src/gpx_to_trip/stops.py`, around line 1245) chooses
   every stop's place in one pass, ranking candidates on hours read at the
   riding mark ("the only time it has before it has chosen"), then re-reads
   each arrival over the placed stops. Counting the earlier stops' detours
   in that re-read (round 1) turns more places that read open at the choice
   closed at their real arrival. The design does not say what happens then.
   - (a) The re-read verdict is published and the agent puts it to the
     rider. No new rule; more questions near closing times.
   - (b) Placement goes in order along the day, so each stop's earlier
     detours are fixed before it is chosen, and the choice and its verdict
     read one arrival. Removes the two readings; placement becomes a
     sequence instead of one pass.
   - *Recommended:* (b). It removes the difference rather than reporting
     it, and it is the premise round 1's option (a) rested on, which the
     code does not yet have.
2. **A candidate's own ride out counts before its arrival** (approved in
   round 1, "3 ok"). D-86 counts a stop's own detour after its arrival, so a
   place 2 km off has its hours read about 4 min before the rider reaches
   it. Each candidate is read at its own arrival: the earlier detours plus
   half its own. It changes the same reading as item 1 and is built with
   it.
3. **The ride date's country.** A holiday or a trading ban belongs to a
   country, and nothing in the code knows one: no `country` or
   `addr:country` anywhere in `src/`.
   - (a) A country the request states (`trip.country`, quoted); none
     stated, every holiday and ban reading stays unknown (D-04). One
     request field.
   - (b) From OSM's administrative boundaries: a new Overpass query and a
     new data layer; a border route needs a country per position.
   - *Recommended:* (a). Border routes are out of scope.
4. **Extraction may never cover the date it is needed for.** The case 34
   exists to fix is Auchan's `Mo-Sa 08:00-22:00; Su 09:00-21:00; PH off`,
   "closed on public holidays", which reads unknown on an ordinary Friday.
   To read it, the store has to know that the date is *not* a holiday, which
   takes a complete list for the year, not one fact per date a worker
   happened to research. The workers in the recorded runs established one
   date each (22 Nov 2026 from zielonalinia.gov.pl, for three candidates).
   Without a complete year, 34's `PH` case stays unknown, its main fix.
   - Missing: the store marks a year as complete only where its source
     lists the whole year (a holiday list, the government's list of trading
     Sundays), and a date in a complete year is known either way; the
     extraction keeps such whole-year lists when a run has fetched one.
   - *Recommended:* both, tested first on the recorded runs. If no run holds
     a whole-year list, the store starts empty and 34's `PH` case stays
     unknown until one does; a single list fetched once is then the
     smallest step, and the owner's call (round 1 rejected a calendar kept
     by hand).
5. **Nothing reads the chain facts yet.** Round 1 says how "Dino opens
   Sundays 10–16 in Poland" reaches the store, not which step uses it or as
   what. A chain's standard hours are a lead about one shop, not its
   verified hours (D-04a, R-05).
   - *Recommended:* a lead, read for a shop with no mapped hours and on a
     trading-ban day; never a verified claim; shown with its source and the
     date it was retrieved.
6. **What a trading ban covers.** Restaurants are not banned; petrol
   stations and some bakeries are exempt; a franchise owner may open a
   Żabka.
   - *Recommended:* the `supplies` category only (supermarket,
     convenience, bakery, greengrocer, `src/gpx_to_trip/places.py`); food
     places are not touched; unknown, as decided, already covers the
     exemptions.
7. **The extraction runs a model.** It reads prose, so it is an LLM step.
   *Recommended:* it lives in `scripts/` (agent behaviour stays out of
   `src/`, AGENTS.md § Code boundaries), and each run of it needs the
   owner's go, as other costly validation does.

**E. The buffer and the room**

8. **The fill lands before research, or its stops are not researched.**
   Entry 35's fill takes "ranked places at the rider's minutes". Filled
   after research, plan v1 holds stops nothing researched: entry 31's case
   (the palaces at Blizocin and Głuchów Górny, added at request v3 and never
   researched), which round 1 moved to V2.
   - *Recommended:* the fill lands at §4.1, before the research plan: propose,
     select, rank, fill, research, so research covers the added stops. As
     D-60 requires, it arrives as request lines and a `spare_time_taken`
     entry. That entry quotes the rider's opening words ("many small stops,
     5 min each"), not a §4.1 answer: a new kind of agreement, so what a
     stored entry means changes.
9. **How many stops the fill takes.** Run `20261130T123033Z` left 2 h 13 min
   of room; the rider named 11 stops of about 5 min each for v2, 1 h 40 min.
   - *Recommended:* as many as fit the room after the buffer, each counted
     as its minutes plus its detour (D-86), in ranking order; the procedure
     states it in a sentence.
10. **One buffer for every day.** `TripRequest.limits` is trip-wide
    (`src/gpx_to_trip/models/request.py`, line 339), so a buffer the rider
    lowers to spend on day 1 is lowered on every day.
    - *Recommended:* accepted while plans are one day; a row for slice 10
      (multi-day) when this slice syncs. A stated 0 is a known zero, not an
      unknown (D-74).

**F. Meals**

11. **The meal's length where the rider stated one.** Under round 1's rate
    model, the model's meal marks share the food budget, so a meal's length
    varies by day: a 4 h 50 day counts 3 h 50, owes about 57 min of food at
    today's default (30 min per 2 h, 15 min per counted hour) and has one
    meal mark, so one 57-min meal. Applied to a rider's "30 min lunch"
    (`meal_minutes`), the rule would override their figure.
    - *Recommended:* as rest already works: a meal length the rider stated
      is each meal's length, as a rhythm's stated minutes are the breaks'
      (D-85); only the model splits its budget. The sweep shows the model's
      lengths.
    - Rejected while reviewing: every meal keeps `meal_minutes` and the rate
      is only a floor on totals. Mark counts and the rate disagree on most
      day lengths (4 h 50: one 30-min meal against a 57-min floor), so a
      shortfall question would come up on most days.
12. **A stop serving two needs.** A stop can hold rest and resupply (a
    resupply mark folds into a break), rest and the meal, or a visit holding
    the meal. Its minutes count once, and the design does not say how they
    divide between the rest floor and the food floor. Today the meal's share
    comes first (`meal_part` in `_check_breaks`,
    `src/gpx_to_trip/schedule.py`).
    - *Recommended:* food first, up to what the stop's food purposes are
      owed; the rest to rest. Swept with the folds.
    - Since resupply minutes now leave the rest floor (round 1), a rider
      with a resupply rhythm can newly show a rest shortfall: the sweep
      counts how often.
13. **A food shortfall as the rider hears it.** D-14 has an approved form for
    short breaks and a short meal ("Your breaks total 35 min. The model
    suggests about 41 …"). A food floor needs its own reading and wording,
    which the rider sees.
    - *Recommended:* the same form as D-14's: the minutes held, the model's
      figure and where it comes from, then three choices (add time, review
      the assumptions, leave it), with a changed day recomputed. The wording
      is the owner's.
14. **The meal interval field.** Stating an interval is a new request field.
    - *Recommended:* `rider.meal_interval_h` beside `meal_minutes`, as the
      rest figures (`rest_minutes_per_hour`, `rest_minutes_per_climb_step`)
      are kept; a stored shape, the owner's.
15. **Order between the batches.** F changes stop lengths, and D's arrivals
    are read over them; E's buffer changes the room, not the stops.
    - *Recommended:* F before D, so D's replay measures the final lengths;
      E's buffer field (17) is independent of both.

Smaller, no decision needed: amendments to A-12, D-14, D-85, D-54, D-60,
D-68 and D-74; a food term in `stop_budget`'s `total = derived + rounding −
absorbed`; the skill and procedure sentences for entry 27 (record the
lengthened stop as kind `meal`), entry 35 (the fill) and the snack case
(a rider's snack stop holds a break).

### Design, round 3: batch D (owner, 2026-12-01)

**Checked against the code and the runs before deciding (2026-12-01).**

- A stop's hours are read at three times today. `match_stops` ranks the
  candidates on hours read at the riding mark (`stops.py`, the `readings`
  in `match_stops`); `place_day_stops` reads the chosen place again at the
  arrival over the placed breaks; `_count_earlier_detours` then shifts the
  *published* arrival by the earlier detours, after both readings. D-86
  point 2 already counts the earlier detours in the published arrival; only
  the hours lag it.
- Run `20261114T144756Z-single-day` holds a whole-year list of trading
  Sundays: source `svc-wroclaw-niedziele-2026` (wroclaw.pl, `applies_to`
  2026-01-01 to 2026-12-31, "25 Jan, 29 Mar, 26 Apr, 28 Jun, 30 Aug,
  6/13/20 Dec"). No run holds a whole-year list of public holidays: the
  workers established single dates ("the ride date is none of these" for
  Good Friday, All Saints', Christmas Eve).
- `PH` in mapped hours: supplies 4 of 41 with hours on route 1
  (`20261123T204155Z`), 2 of 23 on route 2 (`20261123T200022Z`); food 1 of
  37. Few, but the chains: Dino ×2 (`Mo-Su 06:00-23:00; PH off`, read open
  on a non-trading Sunday), Żabka (`Mo-Sa 06:00-23:00; PH,Su 10:00-21:00`),
  Intermarché, Auchan, Biedronka (`Mo-Sa 06:00-23:00; Su, PH off`). 66 of
  141 supplies on route 1 and 25 of 56 on route 2 carry a `brand` tag.
- `TripRequest.time_zone` is already filled "from the route's country
  unless the rider names it" (`models/request.py`).

**Decided.**

1. **Stops are placed in the order they are reached** (round 2's (b)).
   The rule: a candidate's arrival is the riding time to its own position,
   plus the minutes and detours of every stop before it, plus half its own
   detour (item 2); the place chosen is read and published at that one
   arrival. It removes the reading at the mark, the re-read before the
   shift and D-86's "read a few minutes earlier". It adds the decided and
   settled stops to the pass, each adding its minutes and detour as it is
   passed; an area break (no place) adds its minutes alone. The sweep
   counts the case the rule may not settle: a break taking a place in its
   window past the next stop's position. Found, it comes back as a rule
   question, not a fix.
2. **A candidate's own detour** counts half before its arrival (approved in
   round 1). D-86 point 2's "own detour comes after its arrival" goes.
3. **The ride's country** (a): a country beside the time zone, filled as
   the time zone is, from the route's country unless the rider names it;
   none, and every holiday and ban reading stays unknown (D-04). The owner
   asks that country and time zone become one small object that can grow
   to several for a multi-country route: its shape is open item R3-1.
   Rejected: OSM's boundaries (a new query and data layer); the country
   derived from the zone (Europe/Berlin covers DE, DK, NO and SE in
   zone1970.tab).
4. **Not a calendar: a store of country facts** (owner). Both parts of
   round 2's item 4: a year's dates are complete only where the source
   lists the whole year, and a date in a complete year is known either way;
   the extraction also takes a page the owner names (a government list of
   the year's holidays), its output the same reviewed diff. Days of early
   closing (Holy Saturday, about 14:00; 24 Dec is a holiday from 2025, to
   be confirmed by the extraction's source: § Sweep, batch D) read as restricted, so
   unknown, as a ban day: no rule of their own. The store also holds facts
   about store chains, so research starts from what is known about a chain
   (owner): what reads them is open item R3-3. Its shape is open item R3-2.
5. **Chain facts are a lead**, read for a shop with no mapped hours and on
   a ban day, matched on OSM's `brand`; never a verified claim; shown with
   their source and retrieval date; the reading stays unknown and weighs
   nothing.
6. **A trading ban covers the shops the country's rule names**, as stated
   in round 2 (supermarket, convenience, bakery, greengrocer, marketplace;
   food places untouched; unknown covers the exemptions). The rule is a
   stored fact of the country, not code (owner): which places it covers,
   which days, its exceptions, its source. A holiday applies to a `PH` rule
   in every category.
7. **The extraction is a skill** (owner: a skill keeps the task easier to
   follow than code mixed with a model call): a development skill under
   `.claude/skills/`, invoked by the owner, never by `/plan-trip`. It reads
   a run's prefetch texts and worker results, or a page the owner names,
   and proposes a diff of the store; the store's model and a test check the
   file. Each run of it needs the owner's go.
8. **A plan cites a country fact** as a day assumption carrying the fact's
   source URL and retrieval date, and the hours reading names it (a). Not
   in the run's sources register: no run retrieved it (D-06d, R-05).

**The sweep, before building.** Arrivals: detours 0, 2, 5 and 15 min × the
stop's distance from a closing time (−10 to +15 min) × 1 to 5 stops mixing
breaks, rider stops and settled stops; replayed on route 2's Żabka (read
14:47, arrival 14:58) and Pałac Kornów; read for verdicts that change and
for order swaps (item 1). Country facts: an ordinary weekday, an ordinary
Sunday, a non-trading Sunday, a trading Sunday, a holiday, an early-closing
day, a year without a complete list, no country × no `PH`, `PH off`,
`PH,Su …`, `Su off`, no mapped hours × supplies, food, attraction.

**Open, the owner's (stored shapes).**

- **R3-1. Where country and time zone live.** Decided (owner, 2026-12-01):
  as proposed, named `trip.stretches`. Proposed: a list from the
  start, `trip.stretches: [{country, time_zone}]`, one entry in V1; a border
  route later adds `from_km` to the entries after the first. Readers ask
  the stretch at a kilometre from day one, so several countries change the
  data, not the readers. `time_zone` moves into it; recorded requests carry
  the old field, read into a one-entry list. Against: one object now and a
  list later, a second migration.
  *Owner, 2026-12-01: the list can repeat a country; is that ok?* Yes: an
  entry is a stretch of the route, not a country, so PL → CZ → PL is three
  entries, two of them PL, and a zone change inside one country is a new
  entry too. The model checks `from_km` ascending, none on the first entry,
  and two neighbours never equal (they would be one stretch).
- **R3-4. A query command for the store** (owner, 2026-12-01: "a mini tool
  for query could be useful"). Decided (owner, 2026-12-01): as the
  proposal after the owner's question below. Proposed: `query-country-facts`, read-only,
  the usual envelope. In a run it reads the request's stretches and date
  (no flags for rider-owned facts, D-54/D-57) and answers, per day and
  stretch: holiday, ban, early closing or an ordinary day, or unknown and
  why (no country, a year not complete); `--brand` adds that chain's
  facts. Without a run, `--country` and `--year` list what the store holds,
  which the extraction skill reads before it proposes a fact already
  known.
  *Owner, 2026-12-01: ok, but each argument narrows the data, down to a
  date, perhaps as a dotted string: `poland.general_facts`,
  `poland.zabka`, `poland.2026.MM-DD`.* The narrowing exists already:
  every command takes `--field <dotted path>` (tools.md § Reading one
  figure), so the store's own tree is the path. Proposed:
  `query-country-facts PL` (everything), `--field rules`,
  `--field chains.Żabka`, `--field years.2026`; `--date 2026-11-22` the
  day's reading; `--run <run>` each day and stretch of the run. A date is
  not a key of the file but a reading derived from the rules and the
  year's lists (holiday, ban, early closing, ordinary, unknown and why,
  with sources), so it is an argument, not a path step: a path step that
  is sometimes a key and sometimes computed would be the exception. The
  sections stay explicit (`rules`, `chains`, `years`), so a brand never
  reads as a year; the country is its ISO code, as the request's
  stretches hold it; a full ISO date, not a year and an `MM-DD`. Rejected:
  a second path syntax beside `--field`.
- **R3-2. The store's shape.** Decided (owner, 2026-12-01): as proposed,
  in the repository. Proposed: one file per country,
  `src/gpx_to_trip/data/country-facts/<CC>.json`, every fact carrying its
  source (URL, title, retrieved) and the run or page it was extracted from:
  `rules` (the trading ban: the OSM tags it covers, the days, its
  exceptions), `years.<YYYY>` (`public_holidays`, `trading_sundays`,
  `early_closing`, each dated, with `complete` and its source), `chains`
  keyed by brand (matched on `brand`, and `brand:wikidata` where mapped:
  standard hours, Sunday and holiday policy).
  *Owner, 2026-12-01: why not beside the cache in the runs directory?*
  `runs/.cache/overpass` holds raw service answers: machine-written,
  expiring, git-ignored, each an unchanged copy with its age. The facts are
  extracted by a model and reviewed, last for years (a country's rules),
  and are the same for anyone who checks the repository out. Under `runs/`
  they would be unreviewed and unversioned: `replay_versions.py` could not
  reproduce a reading under two versions, a fresh checkout would read every
  holiday as unknown, and D-06d lets only what a person promoted cross
  runs. Round 1 chose the reviewed diff for that reason and moved a store
  runs write to V2. Recommended: in the repository, as proposed.
- **R3-3 (decided, owner, 2026-12-01).** What reads the chain facts.** Proposed: the hours reading (item
  5), and the services brief, which carries a candidate's chain facts as
  leads with their source and date, so the worker verifies rather than
  searches. The brief is the worker's view, so this changes what a worker
  is given.

### Sweep, batch D (2026-12-01)

A prototype in a session scratchpad (not kept), over scratch copies of the
runs, offline; nothing in `src/` changed. The rule as prototyped: stops taken
in the order reached, by riding mark; a candidate's arrival is the riding
time to its own position, plus everything spent at the stops before it (a
rider or settled stop its minutes and detour, an area break or an addition
its minutes), plus half its own detour; the chosen place read and published
at that arrival.

**Arrivals, the recorded runs.** Every scenario replayed (route 1
`20261123T204155Z`, route 2 `20261123T200022Z`): 132 placement calls, 53
distinct, 333 stop readings (303 rider stops, 30 rule breaks).

| Measure | Count |
|---|---|
| Place chosen differently | 0 |
| Verdict changed against today's three readings | 0 |
| Order swaps | 0 |
| Published arrival moved | 247 of 333 |
| Readings not unknown | 36, all `open`, all rider stops, none near a closing |

- The published arrival moves later by half the stop's own detour, plus
  rounding: 0 min (86 stops), +1 (173), +2 (44), +3 (16), +4 (2), +6 (8),
  +7 (2), +8 (2). The largest are route 2's long-detour palaces: Głuchów
  Górny 14:36 → 14:43 on a 14.3-min detour.
- Against the time hours are read today, the rule's arrival is 0 to +50
  min later; a break whose place lies before its mark reads 6 to 9 min
  earlier than at the mark (route 2, km 34.565: mark 10:20, re-read 10:09,
  rule 10:14).
- No flip is possible on the runs: every place with mapped hours in the
  replays is a shop open all day, and no rule break's place has mapped
  hours.
- **Żabka** (run `20261121T184954Z-single-day-alt`, plan v3, a rider stop at
  km 96.198, 2.7-min detour): read 14:47 and published 14:58 today, the
  gap the seven earlier detours (0.2 + 1.3 + 1.4 + 1.5 + 5.6 + 0.5 + 1.2 =
  11.7 min); the rule reads and publishes 15:00 (14:47 + 11.7 + 1.35). Its
  `Mo-Sa 06:00-23:00` reads open either way; against a 15:00 closing it
  would read shut, where today it reads open with 13 min to spare.
- **Pałac Kornów** (same run, plans v1 and v2): no mapped hours, unknown
  under every rule; its arrival moves by half its 1.2-min detour.

**Arrivals, synthetic.** The last of n stops, each with detour d, a closing
Δ min after today's reading. Every stop kind gives the same result, one
rule: the arrival moves by d × (n − 1) + d/2. The Δ range that flips open to
shut ("15+": past the sweep's +15):

| Detour \ stops | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 2 min | 1 | 1–3 | 1–5 | 1–7 | 1–9 |
| 5 min | 1–2 | 1–7 | 1–12 | 1–15+ | 1–15+ |
| 15 min | 1–7 | 1–15+ | 1–15+ | 1–15+ | 1–15+ |

Of 37,752 combinations 13,593 flip open → shut, none the other way; today's
readings call all 13,593 open. A break can now choose another place where
two candidates close at different times; no recorded break candidate has
mapped hours, so it is not measured.

**Country facts.** Prototype store: PL 2026 trading Sundays from
`svc-wroclaw-niedziele-2026` (run `20261114T144756Z`), complete; public
holidays incomplete, as no run holds the year, and a hypothetical complete
list for contrast; Holy Saturday (4 Apr) early closing. `PH` reads as the
day's weekday on a holiday and is dropped on a known non-holiday; supplies on
a ban or early-closing day read unknown; a fact covers its own year only.

Values at 12:00, holidays complete. Supplies columns: no `PH` / `PH off` /
`PH,Su 10–21` / `Su, PH off` / no mapped hours.

| Date | Supplies | Food and attraction |
|---|---|---|
| Ordinary weekday | open / open / open / open / unknown | same |
| Non-trading Sunday | all unknown (ban) | open / open / open / shut / unknown |
| Trading Sunday | open / open / open / shut / unknown | same |
| Holiday (Wed 11 Nov) | all unknown (ban) | open / shut / open / shut / unknown |
| Holy Saturday | all unknown (early closing) | open ×4 / unknown |
| A 2027 date (no list) | open / unknown ×4 | same |
| No country | as today: open / unknown ×4 | as today |

Today every row reads open / unknown / unknown / unknown / unknown. With
holidays incomplete (what the runs hold), every `PH` value stays unknown on
every date; a non-trading Sunday still reads all supplies unknown, the
Sunday list being complete; a holiday reads supplies without `PH` open.

On the routes' discovered places with mapped hours (route 1: 41 supplies,
37 food, 13 attractions; route 2: 23, 7, 1), the same at 12:00 and 15:00:

| Date | Holidays incomplete | Holidays complete | Incomplete, strict (question 2) |
|---|---|---|---|
| Route 1 ride date, Sat 28 Nov | no change | supplies unknown → open 4, food unknown → open 1 | 37 supplies → unknown |
| Route 2 ride date, Fri 27 Nov | no change | supplies unknown → open 2 (Auchan, Biedronka) | 21 supplies → unknown |
| Non-trading Sun 22 Nov | supplies → unknown: route 1 37 (24 had read open), route 2 21 (18 open) | same, and route 1 food unknown → shut 1 | same |
| Trading Sun 13 Dec | no change | route 1 supplies → open 4, food → shut 1; route 2 → open 1, → shut 1 | no change |
| Holiday Wed 11 Nov | no change (read as an ordinary day) | supplies → unknown: route 1 37 (and food → shut 1), route 2 21 | as complete |

The ban works on the data the runs hold; the `PH` fix needs the year's
holidays (5 places on route 1's ride date, 2 on route 2's, from unknown to a
verdict).

**Questions the design does not answer** (open, the owner's):

- **S-1. Order swaps.** At 20 km/h a break's window is ±5 km, so a break
  marked at km 30 could take a place at km 34, past a stop at km 32. By
  mark, the later stop's arrival counts the break's minutes and detour
  though the rider reaches it first, and the break's misses the stop's.
  Checked against D-85: a rider stop up to a quarter hour after a rule mark
  takes the mark (the fold), and one before it resets the clock, so a break
  never passes a rider stop. What is left: two rule breaks under 30 min of
  riding apart (a rhythm that dense), a resupply mark, and a settled or
  moved break, whose place a decision fixed. Options: (a) order by mark and
  accept the residue, a second reading where it happens; (b) cut a rule
  break's window at its neighbours (a fixed place where one is fixed, else
  the neighbour's mark), so the order holds by construction, one reading,
  no new constant; (c) re-read both stops after a swap, the two readings
  item 1 removed. *Recommended:* (b). **Decided (owner, 2026-12-01): (b).**
- **S-2. A day whose holiday status is unknown.** On a holiday the ban
  closes shops whatever they map. Read as mapped where the year's holidays
  are not complete, a holiday reads shops open (route 1: 37, route 2: 21 on
  11 Nov). Read strictly, unknown wherever the ban status is unknown, every
  shop on both ride dates turns unknown until a list exists (37 and 21), and
  round 3's "no country" reads the same. *Recommended:* strict, as D-04
  reads it, with the year's holidays for PL 2026 and 2027 the extraction's
  first input (a page the owner names, round 3 item 4), so the strict
  reading costs nothing on any date the store covers. The country is filled
  as the time zone is, so "no country" is the rare case. **Decided (owner,
  2026-12-01): strict.**
- **S-3. 24 December.** Round 3 named it early closing. Poland made it a
  public holiday from 2025, with three trading Sundays before Christmas,
  which the stored 2026 list (6/13/20 Dec) agrees with: a ban day. The
  facts settle it, not the rule; the extraction's source confirms it.
- **S-4. A mapped Sunday closure on a trading Sunday** (route 2's Biedronka,
  `Su, PH off`) reads shut: the mapped value read as designed; a chain fact
  (item 5) is the lead that could say otherwise. Noted, no decision.

### Design, round 4: batches E and F (owner, 2026-12-01)

Round 2's items 8 to 15, and a new 16, put to the owner on 2026-12-01.

- **8. The fill lands before research** (a). Order: propose, select,
  rank, fill, research, so research covers the added stops. The prefetch
  has run by §4.1 (research.md: "the cut, the order, the prefetch and the
  research question (§4.1) have run by now"), so the agent proposes the
  fill knowing what the prefetch found about each candidate: the owner asks
  that the procedure (§4.1) and the skill say so. Rejected: the fill at §6
  among researched places only, which makes the research plan guess how
  many places the room will take.
  - *Owner: why is `spare_time_taken` needed as a field?* Checked: every
    `mandatory_stops` line already has to reach the plan as a stop or be
    reported unresolved (`request_reaches_the_plan`, `validate.py`;
    `candidates_dropped` fails it), and each line carries its own minutes.
    What the entry adds is the total the rider agreed, kept apart from the
    lines that place it, for an answer with a figure ("yes, 20 min") the
    agent then spreads over lines (D-68's case: four lines from one "20
    min"). The fill has no such figure: the rider said "many small stops, 5
    min each" and the count is the room's. *Recommended:* the fill makes no
    `spare_time_taken` entry; its lines are added like any line, the request
    version quoting the rider's opening words, and the line check guards
    them. This removes round 2's "a new kind of agreement". The field stays
    for an answer with a figure. **Decided (owner, 2026-12-01): as
    recommended.**
- **9. How many stops the fill takes.** As many as fit the room after the
  buffer, each counted as its minutes plus its detour (D-86), in ranking
  order; and whatever more the rider asks for, the consequences theirs and
  told (the limit verdicts, D-68's "a conflict a filled hour causes is
  reported when it happens"). The procedure states it in a sentence.
- **10. One buffer for every day.** Accepted while plans are one day; a
  row for slice 10 (§ Appendix). A stated 0 is a known zero (D-74).
- **16. The fill and the research cap.** Moved to slice 9b (§ Appendix):
  a filter that takes out a candidate whose prefetch already confirms what
  its stop needs (that it exists and can be reached), so it needs no
  further research and costs the cap nothing. Batch E's fill stops enter
  the research plan as any candidate, the cap unchanged, until 9b builds
  it.
- **11. A meal length the rider stated** is each meal's length, as a
  rhythm's stated minutes are each break's (D-85); only the model splits
  its food budget over its meal marks. Rejected: every meal keeps
  `meal_minutes` and the rate is a floor on totals (mark counts and the
  rate disagree on most day lengths: 4 h 50, one 30-min meal against a
  57-min floor).
- **12. A stop serving two needs** (owner: V1 simplified). A stop's
  minutes count once, to one purpose: the one heading it by D-85's
  precedence (rider stop > meal > break > resupply), the purposes it folded
  named but not credited. `meal_part`'s split in `_check_breaks`
  (`schedule.py`) goes. A stop serving several needs, its minutes divided,
  is V2 (§ Appendix). The sweep still counts the days a resupply rhythm
  newly shows a rest shortfall, since resupply minutes leave the rest floor
  (round 1).
- **13. A food shortfall as the rider hears it.** D-14's form: the minutes
  held, the model's figure and its source, then add time / review the
  assumptions / leave it, a changed day recomputed. The wording is the
  owner's, put with the sweep's figures.
- **14. The meal interval field.** `rider.meal_interval_h` beside
  `meal_minutes`, stated by the rider, as the rest figures are; None is
  A-12's 2 h (`pacing.DEFAULT_MEAL_INTERVAL_H`).
- **15. Order between the batches.** F, then D; E's buffer field (17) is
  independent of both. D's sweep above ran on today's stop lengths: its
  findings on the rule stand, and its replay figures are measured again
  after F.

Nothing open in E. F's sweep is next, as round 1 states it, with 11 and 12 as
decided here.

### Sweep, batch F (2026-12-01)

A prototype in a session scratchpad (not kept), offline, nothing in `src/`
changed. The model as prototyped: rest and food two rate models over the
counted riding hours (the final hour excluded); the food rate meal minutes
over the meal interval; food time the meal and the food, water and
resupply stops; the model's meal marks splitting what the rider's food
stops leave of the food budget; a stated meal length each meal's; a stop's
minutes counted once, to the purpose heading it (round 4, 12). Meal and
break marks fall where they fall today.

**Synthetic.** Riding 2 to 9 h in half-hour steps, 20 km/h, flat and 10
m/km, 9 variants, 270 cells.

| Variant | Days short on food | Meal length (min) | Newly short on rest |
|---|---|---|---|
| nothing stated | 4/30 (under 3 h) | 30–52 | 0 |
| rest rate 5/h | 4/30 | 30–52 | 0 |
| meal length 30 stated | 22/30 | 30 | 0 |
| meal length 45 stated | 22/30 | 45 | 0 |
| meal interval 3 h | 8/30 | 30–55 | 0 |
| snack rhythm 5 min / 25 km | 4/30 | 30–52 | 0 (short on rest today already) |
| resupply rhythm 10 min / 30 km | 4/30 | 18–42 | 0 |
| meal line 45 min | 6/30 | 30–60 | 0 |
| food line 20 min | 8/30 | 10–46 | 3/30 |

- A resupply rhythm newly short on rest: 0 of 15 days with the model's
  breaks or a rhythm taking the budget's share; with a rhythm of stated
  break minutes, 20 min / 27 km gives 5 of 15 (5 h: 0 → 20 min short), and
  5 min / 25 km, short on most days already, grows by about 5–20 min. No
  recorded run has a resupply rhythm with minutes (`20261118T073335Z`,
  `20261118T111127Z`: 28 km, no minutes).
- Meal length with nothing stated is a sawtooth: 30 min at 3 h, 52 at 4.5
  h, back to 2 × 30 at 5 h. Recorded days: `20261130T123033Z` v7 (4.81 h)
  one 57-min meal, today 30; `20261120T075846Z` v3 (4.37 h) 51 min; route
  1 at 16 km/h (4.04 h) 46, at 19 km/h (3.40 h) 36.

**Replays.** Scenarios route-1, route-1-speed-16, route-1-speed-22, route-2,
route-2-finish-by-detours: 35 distinct days; the recorded requests with a
rhythm or a stated meal length on route 2's legs.

- **Entry 13's day** (route 2, 5.06 h, the rider's 10-min hourly rhythm):
  still two meals, at 2 h and 4 h, 30 + 30; the food floor of 61 min met;
  rest 15.5 min short, as today. With the rider's lines (a 30-min meal, two
  10-min resupply stops): food 50 against 61, a new 11 min short; rest from
  70 to 50 against 46, met.
- **Entry 27's day** (route 1, the rider's stops): the meal folds into the
  lake at 19 km/h (30 min, kind attraction) and into Pałac w Ostroszowicach
  at 16 km/h (5 min, attraction). Under round 4's 12 both count as rest,
  the day holds no food: 36 and 46 min short; every route 1 proposal with
  the rider's stops reads the same (29 short at 22 km/h). Today
  `meal_part` credits the holding stop up to 30 min. With the lake recorded
  as kind `meal` (round 1, entry 27): 30 against 36, 6 short.
- **A stated meal length** (`20261121T184954Z`, 20 min): v3 (6.25 h) two
  20-min meals against a floor of 52.5, 12.5 short; v7 (4.81 h) one against
  38, 18 short. Today neither is short.

**What the design does not answer.**

1. Entry 13 stays open: the rate changes meal lengths, never their number;
   marks still fall every 2 h, so a 5-h day keeps two meals.
2. Short days: under about 3 h no meal mark falls, but the floor owes 15–29
   min of food, so every such day reads short (route 1 at 29 km/h: 18 min;
   at 22 km/h: 29). Today nothing is reported.
3. A stated meal length against the floor: round 2's rejected case comes
   back for every rider who states one (22 of 30 days; 12.5 and 18 min
   short on `20261121T184954Z`); a meal line on 6 of 30.
4. A meal folded into a stop that is not a food stop leaves the day with no
   food time (route 1's lake and palace: 36, 46 min short).
5. Food stops shrink the meal: a 10-min resupply rhythm leaves meals of
   18–42 min (18 at 3.5 h); a 20-min food line at 3 h a 10-min meal.

Limits: evenly spaced synthetic legs; a rider line with no stated length
keeps today's merged minutes; only floors and shortfalls are compared, the
raw rows' "today" meal count including stops off the ride.

**Checked against the rest model** (owner, 2026-12-01: "why is the
behaviour so different, when it assumed the rest model's logic?"). Today's
`derive_stop_plan` was run with meal parameters: a meal model (every 2 h, 30
min, final hour excluded) on a day of T hours is the rest model (every 1 h,
30 min an hour, `unbroken_tail_h` 0.5, ascent 0, meals off) on a day of T/2
hours, the minutes the same. From 3 to 9 h it gives the prototype's marks
and lengths exactly (3 h: one of 30; 4.5 h: one of 52; 5 h: 2 × 30; 7.5 h:
3 × 32; 9 h: 4 × 30): the sawtooth is the rest model's own, at twice the
scale and three times the minutes. The differences come from four places,
none from the shared logic:

- **The prototype left out a rest rule.** Under one interval of counted
  riding the rest model places one mark in the middle, owed the budget
  ("the break is still owed; it goes in the middle"): 2 h gives one of 15
  min, 2.5 h one of 22. The prototype placed none, which is case 2.
- **Item 11 departs from the rest model.** A rider's rest figure is a rate
  (`rest_minutes_per_hour`) the breaks split; a stated minutes per stop
  exists only on a rhythm, and there the floor already reads short today
  (a 5-min snack rhythm). Taking `meal_minutes` as each meal's length is
  the rhythm's reading, which gives case 3.
- **Round 1's "meal marks take the food budget the rider's food stops
  left"** departs from it too: rest marks split the whole budget
  (`budget / rest_count` in `derive_stop_plan`), and a rider stop that
  holds no break adds to the day's total without shortening them. That
  gives case 5.
- **Item 12 as the prototype read it.** A rider stop heads by precedence,
  and the prototype credited its kind (an attraction, so rest), not the
  meal folded into it. The rest model counts a rider stop holding a break
  as rest (`rest_count`), so its counterpart counts a rider stop holding
  the meal as food. That gives case 4.

Case 1, entry 13, is the interval, a parameter either way.

**F-1, decided (owner, 2026-12-01): (a), food follows the rest model
exactly.** Meals owed at the meal rate (30 min per 2 h counted, the final
hour out), a meal at each interval, the owed total shared between them; a
day under one interval gets one meal in the middle; a rider stop holding
the meal counts as food; the rider's food, water and resupply stops add to
the day's food time and shorten no meal. The owner: the model gives a
proposal, and the rider adjusts it to use the time better. Meal lengths it
gives (flat, 20 km/h, today's `derive_stop_plan` run with meal
parameters):

| Riding | 2 h | 2.5 h | 3 h | 3.5 h | 4 h | 4.5 h | 4.81 h | 5.06 h | 6 h | 7 h | 9 h |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Meals | 1 × 15 | 1 × 22 | 1 × 30 | 1 × 38 | 1 × 45 | 1 × 52 | 1 × 57 | 2 × 30 | 2 × 38 | 3 × 30 | 4 × 30 |

Rejected: (b) whole meals of a fixed length, food a count while rest is a
rate. This replaces round 1's "meal marks take the food budget the rider's
food stops left" and round 4's 11 (a stated length is each meal's), which
F-2 reopens.

**F-3, decided (owner, 2026-12-01): the interval stays 2 h; entry 13 is
closed.** Following the rest model shares a meal's minutes and does not
count meals, so a 5-h day still gets 2 × 30. Entry 13's own day is already
answered by the rules: the rider's one meal line resets the meal clock
(D-85), the next meal would fall in the final hour, and the day has one
meal (the sweep: one 30-min meal with the rider's line). The 2 h is A-12's
uncalibrated starting figure, adjustable later; a rider who wants fewer
meals states `rider.meal_interval_h` (round 4, 14).

**F-2, decided (owner, 2026-12-01): a stated meal length is the first meal
stop's; what is left of the model's food goes to the meals after it.**

How riders state a meal, every request record and dialogue across the
runs (25 runs):

| Way of saying it | Examples (run) | How often | Where it ends up |
|---|---|---|---|
| With a place, usually a length | "grab lunch close to Bielawa Lake, 30 min" (`20261114T110140Z`); "40min meal at bieleawa lake or rynek" (`20261114T144756Z`); "In Świdnica plan 40min for a meal in town center" (`20261123T204155Z`); "major meal 30 min at Dino, km 48.0" (`20261116T161840Z`); "make supply stop at 48km as meal" (`20261123T200022Z`) | most, about 12 runs | a stop line, its length the line's (D-90) |
| No place, said up front about the day's meal | "I would expect single stop for a major meal ~30min" (6 route-2 runs); "later 30min meal break is also ok" (`20261114T144756Z`); "meal breaks at shops, but shorter 20min ones" (`20261121T184954Z`) | 8 runs | placed by the rider at §4.1 or at review, a line ("major meal 30 min at Dino, km 48.0") |
| No meal stop: food carried, shops instead | "I will have food until Bielawa"; "food from the start; stops at stores … instead of a meal stop"; "I will bring my food" | 3 runs | supply lines ("10 min at Rabat at km 48, supplies and the meal there") |
| Meal joined with a sight or supplies | "snack at the fortress ~30min"; "merge [the meal] with Jezioro Bielawskie stop"; "make stop meal 30min, still a resupply" | 4 runs | a line holding several purposes; entry 27's kind `meal` |

No rider stated a rate. A length without a place is singular in practice
("a/single major meal"; one plural, "shorter 20min ones") and temporary:
the rider placed the meal within a round or two.

The rule:

- **With context** (a place or a position), "a 30-min meal" is a stop line,
  its length its own (D-90, as today).
- **Without context**, the day's first meal stop takes the stated length.
  It is not "every meal is 30 min" nor "30 min of meals per hour", and the
  rhythm is untouched. Where the stop falls is a separate question.
- **The rider is not asked about it**: they stated the time. No shortfall
  reading for that meal.
- **A meal stop after it with no stated length takes what is left** of the
  model's food owed for the day (F-1's rate), shared between those meals.
- **At the day's end**, where the day's meal time totals less than the
  model's, the plan may suggest it, told and not asked (as D-68's
  `suggest`).
- `rider.meal_minutes` stays, its meaning narrowed to the length of the
  rider's meal stop; a meal line with a place and no length takes it (D-90),
  the moment the preference becomes a line (`20261116T161840Z`: "a major
  meal ~30min", then "major meal 30 min at Dino, km 48.0").

For a stated 30 under F-1 (a), the model's first-meal share and what a day
would have read short on, had it been asked: 3.5 h 38 (8), 4 h 45 (15),
4.5 h 52 (22), 4.81 h 57 (27), 5.06 h 30 (0), 5.5 h 34 (4), 6 h 38 (8),
6.5 h 41 (11), 7 h 30 (0), 8 h 35 (5).

Rejected: (a) told in D-14's form, on most days the rider stated a length,
about the length they had just stated; (b) the stated length the meal's
floor, the other meals at their own shares, which leaves the model's
remainder unspent. Replaces round 4's 11. Seen, not part of F-2: "no meal
stop, I carry food" (3 runs), answered today at §4.1 with supply lines.

### Sweep, batch F, re-run on the decided model (2026-12-01)

A prototype in a session scratchpad (not kept), offline, nothing in `src/`
changed. Its food engine was checked first against today's
`derive_stop_plan` run with meal parameters: 15 day lengths, 2 to 9 h, the
middle meal on short days included, 0 mismatches.

**Synthetic** (20 km/h, flat and 10 m/km, 2–9 h; the climb changes no
count).

- Nothing stated: 1×15 (2 h), 1×22, 1×30, 1×38, 1×45, 1×52, 2×30 (5 h),
  2×34, 2×38, 2×41, 3×30 (7 h) … 4×30 (9 h). Food always meets what is
  owed; no suggestion.
- A stated length, the first meal takes it and later ones share what is
  left:

  | Stated | Riding | Meals (min) |
  |---|---|---|
  | 20 | 6 h | 20, 55 |
  | 30 | 6 h | 30, 45 |
  | 30 | 7 h | 30, 30, 30 |
  | 45 | 7 h | 45, 22, 22 |
  | 60 | 5 h | 60, 0 |
  | 60 | 5.5 h | 60, 8 |
  | 60 | 6 h | 60, 15 |

  A suggestion appears only on one-meal days: stated 30 gives 7.5 / 15 /
  22.5 min at 3.5 / 4 / 4.5 h; stated 20, 2.5–32.5 min at 2.5–4.5 h; stated
  45, 7.5 min at 4.5 h. Read on meals alone or all food, the same figure.
- A stated interval of 3 h, the rate read as 30 min per 3 h: 1×10 at 2 h,
  1×40 at 5 h, 1×55 at 6.5 h, 2×30 at 7 h; a 6-h day owes 50 min against 75.
- A rider stop holding the meal: a 30-min attraction gives a suggestion on
  12 of 12 day lengths (3.5–30 min), none today; a 5-min one, 28–55 min.
- A rider meal line of 45 min at mid-day: later meals take an equal share,
  not what is left: 6 h 45 + 38 = 83 against 75 owed; 9 h 125 against 120.
- Rest: totals as today but at 2.5 h, where every variant newly reads 15
  min short (question 1). The snack rhythm's shortfall is today's. A
  resupply rhythm of 10 min / 30 km adds 10–30 min of food and changes no
  rest figure; with stated break minutes, 20 min / 27 km and the resupply
  rhythm is newly short on 5 of 15 days (3.5 h 0 → 5, 5 h 0 → 20, 7 h 20 →
  40), and 5 min / 25 km with it is 10 min shorter from 5 h up (resupply
  leaving the rest floor, round 1).

**Replays** (route-1, route-1-speed-16, route-1-speed-22, route-2,
route-2-finish-by-detours: 35 days).

| Case | Today | New |
|---|---|---|
| Entry 13 (route 2, 5.06 h, 10-min hourly rhythm), model only | 2 × 30, rest 15.5 short | the same |
| Entry 13 with the rider's lines ("make supply stop at 48km as meal", Rabat, no figure; two 10-min Dino stops) | Rabat 30 | Rabat 61 (the only meal takes all 60.9 owed); food 81; no suggestion; rest met |
| Entry 27, 19 km/h, the lake (attraction) holding the meal | no reading at 30 | suggestion 16 min at 20, 6 at 30 |
| Entry 27, 16 km/h, Pałac w Ostroszowicach (5 min) holding it | the meal holds the palace | suggestion 40.6 min |
| Entry 27, the lake as kind `meal` (round 1) | — | at 16 km/h the meal stays on the lake (2.54 h), suggestion 15.6 |
| route-1-speed-22 (2.94 h), model only | rest met | rest 33.2 min short (question 1) |
| `20261121T184954Z` v3 (6.25 h, stated 20) | 20, 20 | 20, 59 (58.8 left) |
| `20261121T184954Z` v6 (4.81 h, stated 20) | 20 | 20, suggestion 37 |
| `20261130T123033Z` v1 (4.81 h) | 30 | 57 |
| "single stop for a major meal ~30min" (`20261116T120150Z`, `…161840Z`, `…191702Z`, `20261118T073335Z`, `…111127Z`; 22 km/h, 4.37 h) | 30 | 51; recorded as `meal_minutes` 30: 30 and a 20.6-min suggestion |

In the last row the "~30" sits in `stop_preferences`, not `meal_minutes`.
The older records no longer validate, so their speeds and rhythms were read
from the JSON; the 28-km resupply rhythm has no minutes and places no stop.

**Questions it left, decided (owner, 2026-12-01).** The owner's principle
for all four: the model is a strong general proposal, and the rider's input
customises it; a rule per rider need is not the aim.

- **Q-F1. On a short day the meal takes the day's only break.** Both fall
  in the middle under one interval, the break folds into the meal (D-85),
  and under round 4's 12 the stop's minutes all go to food: 2.5 h newly 15
  min short on rest, route-1-speed-22 (2.94 h) 33.2 min; today both met.
  Longer days are unaffected (the other breaks take the folded share).
  Decided (a): a stop holding the meal and the day's only break takes both
  shares, each counted to its own floor; one longer stop in the middle (the
  owner: doing nothing more is fine here). Rejected: (b) told as a rest
  shortfall on every short day; (c) no middle meal, the food owed told,
  against F-1.
- **Q-F2. What is left for a later meal can be nothing or a few minutes.**
  A stated 60 leaves 0 at 5 h and 8 at 5.5 h; a stated 45, 15 at 5 h.
  Decided, as the rest model: a later meal whose share rounds to 0 is no
  stop, told (`meal_stops_rounded_away`, as `rest_stops_rounded_away`); a
  small one stays. The rider wants a long meal and the planner adapts; a
  further meal the rider asks for is added as a line.
- **Q-F3. "What is left" after the rider's own meal line.** A line with its
  own figure ("lunch in Bielawa 45 min") is a stated length too; today's
  shares give 6 h 45 + 38 = 83 against 75, 9 h 125 against 120. Decided:
  one rule, a meal whose length the rider gave keeps it, a line or
  `meal_minutes` alike, and meals without one share what is left (6 h: 45 +
  30 = 75).
- **Q-F4. A stated meal interval.** Decided (b), as a break rhythm leaves
  the rest rate alone: the rate stays 15 min per counted hour and the
  interval only spaces the meals (3 h: fewer, longer meals, one of 75 min on
  a 6-h day). Rejected: (a) 30 min per interval, a third less food owed.

Noted, no decision: a placed meal line with no figure takes the whole share
(entry 13's "make supply stop at 48km as meal": 61 min, today 30), which the
rider adjusts; the procedure says a meal length stated without a place goes
to `meal_minutes` (the five "single stop for a major meal ~30min" runs kept
"~30" in `stop_preferences`: 51 min, where `meal_minutes` 30 gives 30 and a
20.6-min suggestion). A meal folded into a sight leaves a suggestion (lake
6–16 min, palace 40.6; the lake as kind `meal`, 15.6), told. A rhythm of
stated break minutes with a resupply rhythm is newly short on rest on 5 of
15 day lengths, round 1's resupply leaving the rest floor; no recorded run
has one.

**Batch F's design is complete.** Built first (round 4, 15), then D, then E.

### Batch F, as decided (draft, 2026-12-01)

The decisions above, gathered as the rules the build implements, with what
each replaces, checked against the session that decided them (owner,
2026-12-01). The food suggestion's code and wording decided at the end;
the rider's food fields revised while building (§ *Revised while
building*, below), rules 1 to 3 and 8 stated as revised.

**The rules**

1. **The food floor.** A day owes 15 min of food per counted hour of
   riding: A-12's 30 min per 2 h, the final hour out, or
   `rider.food_minutes_per_hour` where the rider states it, as
   `rest_minutes_per_hour` replaces the breaks' figure. A meal rhythm
   spaces the meals and changes no rate (F-1, Q-F4). Replaces round 1's
   "the food rate is meal minutes over the meal interval".
2. **The meal marks.** Without a rhythm, a meal mark falls every 2 h of
   counted riding (A-12), counted from the last meal (D-85), out of the
   final hour; a day under one interval gets one in the middle, as a break
   does (F-1). With `preferences.meal_every`, a `StopRhythm`, the meals are
   placed as `break_every` places the breaks: at its spacing in km or
   minutes, into the final hour, no middle meal on a short day (D-81,
   D-85). The meal clock still counts from the last meal (F-3).
3. **The meal lengths.** A meal whose length the rider gave keeps it: a
   meal line's figure, or `meal_every.minutes`, each meal's as a rhythm's
   minutes are each stop's. The meals without one share equally what the
   floor leaves (the owner: "at the next meal stop placed without time
   specification use what left from model"); a share that rounds to 0 is
   no stop, reported as `meal_stops_rounded_away` (F-2, Q-F2, Q-F3). A
   placed meal line with no figure takes a share (entry 13's "make supply
   stop at 48km as meal": 61 min). Replaces round 4's 11, and amends D-90,
   under which a `meal` line with no minutes takes `meal_minutes`.
4. **Food time.** Food time is the meal stops plus the rider's stops of
   kind `food`, `water` and `resupply` and a resupply rhythm's stops. Those
   add to food time, shorten no meal, and leave the rest floor (round 1,
   F-1). Replaces round 1's "meal marks take the food budget the rider's
   food stops left".
5. **A stop's minutes count once.** A rider stop counts to the purpose
   heading it (D-85's precedence), and a meal it holds makes it a food stop
   (round 4, 12, as F-1 corrects it); `meal_part` in `_check_breaks`
   (`schedule.py`) goes. A break folded into the meal gives its share to
   the day's other breaks, as today; where none stands, on a day under one
   interval, the stop keeps both shares, each counted to its own floor
   (Q-F1: one longer stop in the middle). It is V1's one split; future.md §
   *A stop serving several needs* records it.
6. **Food time below the floor** is told at the day's end as a
   suggestion, never asked (F-2; the owner: "rider clearly stated time
   don't bother him about that … at end of day you could suggest if total
   meals time < model"). One reading for every cause: a stated length, a
   meal folded into a sight. Its own code, `food_time_below_model`, warning
   severity, so `stop_time_below_effort_floor` is the rest floor's alone and
   keeps D-14's question; D-14's "a short meal takes the same form" goes.
   Replaces round 4's 13 (D-14's three choices for food), which F-2 left
   with no case.
7. **The final hour.** The model's marks stay out of it; a rider's rhythm
   runs into it (round 1).
8. **What the agent records.** A stop the rider lengthens to answer the
   meal question is recorded with kind `meal` (entry 27); a rider's snack
   stop holds a break; a meal length stated without a place stays in
   `stop_preferences`, in the rider's words, and at §4.1 becomes a meal
   line at the model's meal position at the rider's minutes, so a tool
   reads it. A procedure step, not a check: skipped, the rider sees the
   model's share at review (the re-run's five "single stop for a major meal
   ~30min" runs: 51 min) and corrects it, one exchange.

**What changes outside the day's figures**

| Change | Where | Kind |
|---|---|---|
| `rider.food_minutes_per_hour`, quoted, as the rest figures | `models/request.py`, `pacing.py` | stored shape |
| `preferences.meal_every`, a `StopRhythm` read as `break_every` | `models/request.py`, `pacing.py`, `_merge_marks` | stored shape; replaces round 4's 14 |
| `rider.meal_minutes` removed; recorded requests carrying it no longer validate, not migrated | `models/request.py`, `RestModel` | stored shape (one run: `20261121T184954Z` v3 to v7) |
| The food floor beside `break_budget_minutes` in `stop_budget` | `schedule.py`, the day's `assumptions` | response field |
| `meal_stops_rounded_away`, as `rest_stops_rounded_away` | `derive_stop_plan` | new `Issue` code (decided, Q-F2) |
| `food_time_below_model`, told at the day's end | `_check_breaks`, skill's day section | new `Issue` code, what the rider is told |
| Spec: A-12, D-14, D-54, D-81, D-85, D-90 | docs/specification/ | amendments (D-60, D-68 and D-74 are batch E's) |
| Procedure and skill: rule 8's three sentences, rule 7's rhythm sentence, rule 6's telling | procedure §4.1, §10; skill §4.1 and the day's section | workflow |

**Done when**

- With nothing stated, every day's food time meets its floor, its meals
  sharing it; a day under one meal interval has one meal in the middle.
- A short day's middle stop, holding the meal and the only break, reads
  short on neither floor (Q-F1).
- A meal length the rider gave is that meal's on every day length, and
  nothing asks the rider about it; the meals without one share what is left;
  a share that rounds to 0 places no stop and raises
  `meal_stops_rounded_away`.
- Food time below the floor raises `food_time_below_model`, told and never
  asked; a rest shortfall is still put to the rider as D-14 says.
- A rider's food, water or resupply stop and a resupply rhythm's stop count
  as food time, shorten no meal, and count nothing to the rest floor.
- A rider stop holding the meal counts as food, and `meal_part` is gone.
- A stated `food_minutes_per_hour` replaces the floor's rate; a
  `meal_every` places the meals as `break_every` places the breaks (its
  spacing in km or minutes, into the final hour, no middle meal), its
  `minutes` each meal's, and changes no floor.
- Entry 27: a stop recorded as kind `meal` holds the meal at 16 and 19
  km/h. Entry 13's day, with the rider's lines, has one meal.
- The replay over the five scenarios (35 days) and the recorded requests in
  the re-run's table: each difference from today is one the re-run's table
  lists, or a consequence of the rules above; none unexpected. Records that
  no longer validate are read from their JSON, as in the re-run.
- The spec amendments and the procedure and skill sentences above are
  written; a minor version bump (request fields added and removed, a
  response field and two codes change what a run records); the as-built
  record holds the measured figures.

**Decided (owner, 2026-12-01): the food suggestion, (a).** Its own code,
`food_time_below_model`, as rule 6 says; rejected: kept inside
`stop_time_below_effort_floor`, which the skill would have to tell in part
and ask in part. The wording as drafted below, no edit given.

What the rider is told under rule 6. Proposed, in D-14's form without its
three choices, on `20261121T184954Z` v6 (4.81 h, 20 min stated, 37 below):

> Your meal is 20 min, as you asked. For a day like this the model plans
> about 57 min of food stops: 15 min for each of the 3 h 49 min of riding
> it counts, leaving out the last hour. A longer meal or a snack stop would
> cover the other 37, if you want them.

For a meal folded into a sight, the first sentence names the stop: "The
meal falls at Pałac w Ostroszowicach, a 5-min stop." (16 km/h, 40.6 below.)

**Revised while building (owner, 2026-12-01).** The rider's food fields,
put to the owner when the build reached `RiderFacts`:

- **A food rate the rider states**, `rider.food_minutes_per_hour`, added.
  The owner: no rider stated one because the option did not exist, and no
  rider stated `rest_minutes_per_climb_step` either (0 of 53 runs; the
  hourly rest figure 2). Food follows the rest model, so its rate is
  stateable as rest's is.
- **The meal spacing is a rhythm**, `preferences.meal_every`, not
  `rider.meal_interval_h`: a spacing is what `break_every` and
  `resupply_every` hold (D-81), and the owner asked that meal and rest
  follow one handling rather than new rules. Read as `break_every` is: its
  spacing through the same function, into the final hour, no middle meal
  on a short day, its `minutes` each meal's, without them a share of the
  food owed. **Reverses round 4's 14** (`rider.meal_interval_h`, "14 ok");
  amends F-3 (fewer meals are a `meal_every`). Q-F4 holds.
- **`rider.meal_minutes` removed.** A meal length is a preference or a
  stop line, not a rider fact: one run of 53 set it (`20261121T184954Z`,
  "meal breaks at shops, but shorter 20min ones", a per-meal length, now a
  `meal_every` with `minutes`); the five "single stop for a major meal
  ~30min" runs kept it in `stop_preferences`, and every rider placed the
  meal as a line within a round or two. Replaces F-2's "the field stays,
  narrowed", and with it the first-meal rule and its edge cases. No
  migration (owner): that run's five request versions stop validating,
  as older records already do; no fixture carries the field.

**Decided while building (2026-12-01).**

- **A record from before 0.36.0 reads.** Every request record written while
  `rider.meal_minutes` existed carries it, almost always `null`; removed
  outright, every fixture and recorded run failed to load (the sweep, the
  variant derivation, the trial scripts). An unset one is dropped on read; a
  stated one (one run, `20261121T184954Z`) is still refused (owner: keep
  it). A pacing recorded before the rate reads back at A-12's rate.
- **Two faults the new rule exposed, fixed.** A meal line with a figure of
  its own and no stated origin was resized to the share; a meal line left
  without a length entered the merge at 0 minutes, was read as a stop nobody
  rests at, reset no meal clock, and a second meal was placed beside it.
- **Route 2 cut at step 71** (owner). Its meal line «make supply stop at
  48km as meal» gives no length; the opening request records the length as
  asked and not answered. It takes the day's food: 96 km at 19 km/h is 5.06
  h, 4.06 counted, × 15 = 61 min, the day's one meal (the next would fall in
  the final hour). With the rider's 40 min of shop stops, which shorten no
  meal (F-1), the day ends 17:09 against the firm 17:00, and the recorded
  rider's later turns no longer follow: `route-2` keeps steps to 71,
  `route-2-finish-by-detours` its 2001 to 2004, the rest listed in
  `left_out`. Under the rule the rider is told the 61 and corrects it, one
  exchange more. **Route 2 is re-recorded at the slice's close** (§ Closing
  runs).
- **The multi-day dry run's split case**, `stops-before-the-split`: 6.5 h
  days held no feasible split once meals take the day's food; at 7 h, 14 of
  325 splits fit and no variant offered meets the limits, the xfail's fault
  kept (owner: keep it alive).
- **Two planner trials reworded, not redesigned**: the lake case's premise
  holds (the rider's «1. 30min» still fits the lake stop alone, now told as
  20 of the model's 36); the speed re-plan's judge already reads "told, not
  asked". Their next live trials are the closing ones.
- **Every scenario's baseline rewritten**: route 1 and its variants move
  the short-meal reading from `stop_time_below_effort_floor` to
  `food_time_below_model` and gain it at one step; no route 1 plan figure
  moves (the rider's lake stop holds the meal); route 2's two differ by the
  cut alone.

### Batch D, as decided (draft, 2026-12-01)

Round 1's D items, round 2's 1 to 7 as round 3 decided them, R3-1 to R3-4
and S-1 to S-4, gathered as the rules the build implements and checked
against the session that decided them (owner, 2026-12-01). Built after F,
whose stop lengths its arrivals read (round 4, 15). Its three open points
decided at the end: built as D1 (rules 1, 2) and D2 (rules 3 to 9).

**The rules: arrivals (entry 4)**

1. **Stops are placed in the order they are reached.** A candidate's
   arrival is the riding time to its own position, plus the minutes and
   detours of every stop before it, plus half its own detour; the place
   chosen is read and published at that one arrival (round 3, 1 and 2). A
   rider stop and a settled stop add their minutes and detour as they are
   passed; an area break (no place) adds its minutes. Removes the reading
   at the riding mark (`match_stops`), the re-read before the shift
   (`place_day_stops`) and the later shift (`_count_earlier_detours`);
   amends D-86 point 2 ("own detour comes after its arrival", "read a few
   minutes earlier"). The riding mark stays free of detours: the rest and
   meal clocks and the merge window read it (round 1).
2. **A rule break's window is cut at its neighbours**: at a fixed place
   where one is fixed, else at the neighbour's mark, so the order holds by
   construction and each stop has one reading (S-1 (b)). Amends D-25.

**The rules: the ride's country and its facts (entry 34)**

3. **`trip.stretches`**, a list of `{country, time_zone}`, one entry in V1;
   an entry after the first will carry `from_km`, ascending, and two
   neighbours are never equal; a country may repeat (PL → CZ → PL is three
   entries). `time_zone` moves into it; a recorded request's `time_zone` is
   read into a one-entry list with no country. The agent fills the country
   as it fills the zone today, from the route's country unless the rider
   names it; readers ask for the stretch at a kilometre (R3-1; A-03, D-75).
4. **A store of country facts, not a calendar**: one file per country,
   `src/gpx_to_trip/data/country-facts/<CC>.json`, package data in the
   repository, every fact carrying its source (URL, title, retrieved) and
   the run or page it was extracted from. `rules`: the trading ban, the OSM
   tags it covers, its days, its exceptions. `years.<YYYY>`:
   `public_holidays`, `trading_sundays`, `early_closing`, each dated, with
   `complete` and its source. `chains`, keyed by brand. A model and a test
   check the files (round 3, 4 and 6; R3-2).
5. **How a date reads.** A year's list is complete only where its source
   lists the whole year; in a complete year a date is known either way. On
   a holiday a `PH` rule applies in every category; on a known non-holiday
   `PH` is dropped. The places the ban covers read unknown on a ban day and
   on an early-closing day, the reading naming the ban; food places and
   attractions are untouched. Strict: wherever the ban status is unknown
   (no country, a year not complete), the places the ban covers read
   unknown (S-2, D-04). A fact covers its own year. 24 December is a ban
   day by the facts, not by a rule (S-3). A mapped Sunday closure on a
   trading Sunday reads shut, as mapped (S-4).
6. **Chain facts are a lead**, matched on `brand` (and `brand:wikidata`
   where mapped), read for a shop with no mapped hours and on a ban day:
   never a verified claim, weighing nothing, the reading still unknown,
   shown with its source and retrieval date. The services brief carries a
   candidate's chain facts the same way, so the worker verifies rather than
   searches (round 3, 5; R3-3).
7. **A plan cites a country fact** as a day assumption carrying its source
   URL and retrieval date, and the hours reading names it; it is not in the
   run's sources register, since no run retrieved it (round 3, 8; D-06d,
   R-05).
8. **`query-country-facts`**, read-only, the usual envelope: `<CC>` the
   country's file, narrowed by `--field` (`rules`, `chains.Żabka`,
   `years.2026`); `--date <ISO date>` that day's reading (holiday, ban,
   early closing, ordinary, or unknown and why, with sources); `--run
   <run>` each day and stretch of the run, read from its request (R3-4).
9. **The extraction is a development skill** under `.claude/skills/`,
   invoked by the owner and never by `/plan-trip`. It reads a run's
   prefetch texts and worker results, or a page the owner names, reads the
   store through `query-country-facts` first, and proposes a diff of the
   store, reviewed before it lands. Each run of it needs the owner's go
   (round 3, 7).

**What changes outside the readings**

| Change | Where | Kind |
|---|---|---|
| `trip.stretches`, `time_zone` moved into it, the old field migrated | `models/request.py`, readers of `time_zone` | stored shape (decided, R3-1) |
| The country-facts files and their model | `src/gpx_to_trip/data/country-facts/`, `models/` | package data (decided, R3-2) |
| Arrivals read once, in order; the break window cut | `stops.py` | behaviour |
| Readings naming a ban, an early closing, an unknown status and why | `hours.py`, `stops.py` | response, what the rider is told |
| Chain facts in the services brief | `brief.py` and its model | what a worker is given (decided, R3-3) |
| A country fact as a day assumption | the plan's day `assumptions` | stored shape (decided, round 3, 8) |
| `query-country-facts` | `cli/`, tools.md | new command (decided, R3-4) |
| The extraction skill | `.claude/skills/` | development workflow (decided, round 3, 7) |
| Spec: D-86, D-25, A-03 and D-75, D-04, D-06d; a new D- entry for the store and how a date reads | docs/specification/ | amendments |
| Procedure and skill: the country filled at §1 with the zone; research-worker.md: a chain fact is a lead to verify | docs/trip-planning/, `.claude/` | workflow |

**Done when**

- Each stop is read once, at the arrival it is published with, which
  counts every earlier stop's minutes and detour and half its own.
- No stop's arrival counts a stop the rider reaches after it.
- The replay over every scenario changes no chosen place and no verdict on
  the recorded runs, as the sweep found; each published arrival moves by
  half its own detour, the sweep's figures measured again after F.
- Every row of the sweep's country-facts table reads as its "holidays
  complete" column on the dates the store covers, and unknown, naming why,
  where it does not.
- A non-trading Sunday reads the covered shops unknown, naming the ban; a
  trading Sunday reads them as mapped.
- A chain fact appears as a lead in the hours reading and the services
  brief, never as a verified claim and never in the sources register.
- `query-country-facts` answers the four forms above.
- A date the store does not cover reads unknown, naming why, and the
  services brief says so for the shops it covers; the extraction skill,
  run with the owner's go on a run whose research established the date,
  proposes the fact, and a replay of that run reads the date known.
- The spec amendments and the workflow sentences are written; a minor
  version bump; the as-built record holds the measured figures.

**Decided (owner, 2026-12-01)**

1. **One batch or two.** Decided: (a), D1 then D2. D holds two rules that share no code: the
   arrivals (entry 4: `stops.py`, verified by a replay, no data) and the
   country facts (entry 34: a request field, package data, a command, a
   skill, the brief, verified on dates the store covers and only after the
   extraction's first run). Built as one, the arrivals wait on the data.
   - (a) D1, the arrivals (rules 1 and 2), right after F; D2, the country
     facts (rules 3 to 9), after it. Two versions, two replays.
   - (b) One batch, as round 1 sized it.
   - *Recommended:* (a). Each delivers on its own (§ Batches), and D1 is
     verified by the replay alone.
2. **The strict reading ships with its data.** Under S-2, a country with
   no complete list for the year reads every covered shop unknown on every
   date: on the routes' ride dates 37 shops (route 1) and 21 (route 2) that
   read today. The store starts empty, and no run holds a whole-year list
   of public holidays (round 3). S-2 makes the PL 2026 and 2027 holidays
   the extraction's first input, from a page the owner names.
   - *Recommended:* D2's reading ships in the same version as those lists,
     so no date the store covers reads worse than today. Needed from the
     owner: the page (a government list of the year's holidays) and the go
     for the extraction's first run.
   - **Decided:** neither. A date the store does not cover reads unknown,
     as the store says, so it needs research in the run, and the next run
     reads it clearly (owner: "unknown according to that service so need
     research and next time it should be clear"). No list is fetched ahead
     of a run. In the run: the services brief names the unknown ban status
     for each covered shop, and the worker verifies the shop's hours on the
     date, as it does for any shop with unknown hours; the code's reading
     stays unknown and the plan cites the worker's finding. After the run:
     the extraction proposes what the research established, a whole year
     where the source lists one.
3. **Requests with no country.** The sweep's "No country: as today" row
   ran before S-2; under strict, a request with no country reads every
   covered shop unknown (round 3, 3: "every holiday and ban reading stays
   unknown"). Every recorded request and both scenario request records
   carry a zone and no country (route 1, route 2: "Europe/Warsaw"), so a
   replay would show every shop's hours unknown and hide the rule's own
   differences.
   - (a) The scenario fixtures' request records gain `country: "PL"`, as
     the agent would fill it; the migration leaves a recorded request's
     country empty, and a recorded run replayed reads unknown, an expected
     difference.
   - (b) The migration derives the country from the zone where zone1970.tab
     lists one country for it (Europe/Warsaw → PL). Round 3 rejected the
     zone as a country's source (Europe/Berlin covers DE, DK, NO and SE).
   - (c) No country reads as today. An exception to S-2's one reading.
   - *Recommended:* (a): one rule, the fixtures say what a current run
     records, and no source round 3 rejected comes back.
   - **Decided:** country and time zone are in the request, filled as the
     time zone is today (owner: "country and time zone defaults should be
     in request, don't invent another problem"). The scenario fixtures'
     request records carry the country; no derivation and no exception.

### Batch E, as decided (draft, 2026-12-01)

Round 1's E items and round 2's 8 to 10 as round 4 decided them, gathered
and checked against the session that decided them (owner, 2026-12-01).
After A, which named the buffer (0.35.1); independent of F and D. Its open
point, how stops are counted against the room, decided at the end and
stated as rules 10 and 11.

**The rules: the buffer (entry 17)**

1. **A buffer the rider states is `limits.buffer_minutes`**, quoted, a
   stated 0 a known zero (D-74). Where it is set, `propose-stages` and
   `adjust-variant` read it and refuse `--buffer-h`; where it is empty, the
   flag is the agent's figure, else the default (`DEFAULT_BUFFER_H`). The
   selection's `reason` no longer carries it (round 1, entry 17).
2. **The proposal's `pacing` carries `buffer_h` and its origin**, rider,
   agent or default, as the other pacing figures carry theirs (round 1).
3. **The buffer is D-68's threshold**, one figure: the day's buffer, the
   rider's where stated (round 1). The code already compares the room with
   the day's buffer (`stages.py`, the `spare_time` entry's `outcome`); the
   field makes it the rider's.
4. **"Use 30 min of the buffer for stops"** is one request version: the
   buffer lowered and a `spare_time_taken` entry (round 1). The entry stays
   for an answer with a figure (round 4, 8).
5. **One buffer for every day** while plans are one day; slice 10 holds the
   rest (round 4, 10, moved).

**The rules: the room filled (entry 35)**

6. **A deferred spare-time answer whose words name stops and their
   minutes fills the room**, before research: propose, select, rank, fill,
   research, so research covers the added stops. A deferral without such
   words is asked again with the plan (round 1; round 4, 8). Amends D-68's
   "the question is whether, not where; where is the agent's at §6": for
   the fill, where is chosen at §4.1.
7. **The fill takes as many ranked places as fit the room after the
   buffer**, each counted as its minutes plus its detour (D-86), in ranking
   order, as the pricing call (rule 10) counts them; whatever more the
   rider asks for is added, its consequences theirs and told by the limit
   checks (round 4, 9).
8. **The fill's stops are request lines** like any, the request version
   quoting the rider's opening words; no `spare_time_taken` entry; the line
   check guards them (round 4, 8). They enter the research plan as any
   candidate, the cap unchanged, until slice 9b's filter (round 4, 16,
   moved).
9. **The agent proposes the fill knowing what the prefetch found** about
   each candidate, which procedure §4.1 and the skill state (owner, round
   4, 8).

**The rules: stops counted against the room (decided at the end)**

10. **The code prices a draft before the rider sees it.** The agent writes
    the stops it means to propose to a draft file, not a request version,
    as `resolve-stops` reads its readings draft (`_read_draft`,
    `cli/places.py`). A read-only call returns each stop's minutes, detour
    and cost (the two summed), the total, the minutes agreed and how far
    the total is over them, and the room left after the buffer; for the
    fill, how many of the draft's stops fit, in order. The agent proposes
    from those figures and never sums by hand. One call serves a figure
    the rider agreed and the fill alike; the command's name is chosen at
    the build (the example below calls it `fit-stops`).
11. **An agreed figure is day time, detours included.** A
    `spare_time_taken` entry's minutes are what the day spends on its
    lines: their minutes plus their detours (D-86, "a stop's detour is
    time"). `spare_time_not_placed` sums both; the proposal to the rider
    says both ("Palace A 10 min, Church B 5 min, Viewpoint C 5 min, plus
    about 11 min riding off the route, about 31 min in all"). Amends D-68;
    the skill's "adding up to theirs" becomes "as the pricing call totals
    it".

**What changes**

| Change | Where | Kind |
|---|---|---|
| `limits.buffer_minutes`, quoted | `models/request.py`, `pacing.py` | stored shape (decided, round 1) |
| `--buffer-h` refused where the field is set | `cli/stages.py`, `variants.py` | new refusal code |
| `buffer_h` and its origin in the proposal's `pacing` | `pacing.py` | response field |
| The pricing call over an agent's draft (rule 10) | `cli/`, a module beside `stops.py`; tools.md | new command, read-only |
| `spare_time_not_placed` counts detours (rule 11) | `request.py`, `spare_time_issues` | check, what is refused |
| The fill at §4.1; the buffer the rider's; the reason without it; proposals priced by the call, said as minutes plus detours | procedure §4.1, §5, §6; skill §4 ("The buffer is yours") and step 5 | workflow, what the rider is told |
| Spec: D-60, D-68, D-74 | docs/specification/ | amendments |

**Done when**

- Entry 17's case, on a scratch copy at request v6 of the 16 km/h replay
  with the rider's buffer recorded: `propose-stages` without the flag uses
  the rider's buffer, the proposal's `pacing` names it as the rider's, and
  `--buffer-h` is refused.
- With no buffer stated, the flag and the default behave as today.
- A `spare_time` entry's outcome compares the room with the rider's buffer
  where one is stated.
- The procedure and the skill state the fill (rules 6 to 9) and its order
  before research, and the skill no longer calls the buffer the agent's.
- The pricing call gives, for a draft, each stop's minutes, detour and
  cost, the total, what is over the agreed figure and the room left; for
  the fill, how many fit in order. No step of the skill sums minutes by
  hand.
- `spare_time_not_placed` counts each line's detour with its minutes. The
  recorded runs with `spare_time_taken`, replayed: each plan the check now
  refuses, or passes where it refused, is listed with its detours, the
  evidence of how much day time the minutes-only figure left out.
- The replay over every scenario shows no difference where no buffer is
  stated; a minor version bump; the as-built record. The fill is shown only
  by a driven run: the smoke run at the slice's close (§ Closing runs).

**Decided (owner, 2026-12-01): (a) and (b), rules 10 and 11.** The
problem: an agreed figure was proposed by a sum the agent did by hand, over
the stops' own minutes, before any request version held them, so the day
spent more than the rider approved (their detours, out of the buffer,
reported only past the deadline), a sum under the figure was caught only at
`save-plan` after the rider's yes, and one over it never; entry 35's fill
would have inherited both. Rejected: the fill re-proposing and dropping its
last line until the day has room (no code, but the hand sum and the
detour gap stay for a figure the rider agrees); a response field for the
fill alone. The owner: more complexity, and in return control and better
evidence.

An example, figures made up. Room 75 min, buffer 30; the rider: "yes, 30
min".

1. The agent drafts Palace A 10, Church B 5, Viewpoint C 10.
2. The pricing call: detours 4.2, 0.8, 6.0; cost 14.2, 5.8, 16.0; total
   36.0, 6.0 over the agreed 30; 39 min of room left.
3. The agent shortens Viewpoint C to 5 and prices again: total 31.0.
4. To the rider: "Palace A 10 min, Church B 5 min, Viewpoint C 5 min, plus
   about 11 min riding off the route, about 31 min in all."
5. The yes is a request version, the lines named in `spare_time_taken`, as
   today; `save-plan`'s check sums minutes and detours, 31 against 30.

The fill: the draft is the ranked places in order at the rider's minutes,
and the call says how many fit after the buffer.

### Design, batch I: revisions that change nothing (2026-12-02)

Entry 40. For the owner's decision; nothing is built.

**The rule in a sentence.** A revision whose document and whose inputs
equal the current version's is not written: the call answers with the
current version and says so. The document is compared less its own `version`
and `created_at`. The inputs are its row's `derived_from`, less the version
it revises.

**Where.** `Run.write_revision`, the one function every revision goes
through: request record, stop candidates, ranking, stages, selection,
adjustment, brief, merged candidates, plan and report. D-44 is amended:
`-v<N>` still means a document superseded an earlier one, and a call that
would supersede nothing writes nothing.

**The sweep** (every run under runs/ at 2026-12-02, 321 consecutive version
pairs; script in the session's scratchpad, not kept):

| Kind | Pairs | Content equal (less `version`, `created_at`) | Skipped by the rule | Content equal, inputs moved: written |
|---|---|---|---|---|
| stages | 58 | 4 | 4 | 0 |
| stop candidates | 96 | 2 | 2 | 0 |
| ranking | 12 | 3 | 1 | 2 |
| adjustment | 16 | 2 | 1 | 1 |
| selection | 43 | 1 | 0 | 1 |
| merged candidates | 1 | 1 | 1 | 0 |
| request record, plan, report, brief | 95 | 0 | 0 | 0 |
| **all** | **321** | **13** | **9** | **4** |

- The 9 skipped: today's run, stages v2–v4 onto v1 and stop candidates v7
  onto v6; `20261130T123033Z`, merged candidates v2, adjustment v2 and stop
  candidates v10; `20261118T165839Z`, stages v2; `20261120T075846Z`,
  ranking v2. A skipped document's later readers are mapped onto the
  version it equals, so a selection made from a skipped proposal compares
  as made from the one kept.
- The 4 written: two rankings (`20261118T111127Z`, `20261118T172107Z`) whose
  request moved from v1 to v2 and whose content did not; a selection
  (`20261116T191702Z`) made from a new proposal; an adjustment
  (`20261121T184954Z`) over a new selection.
- `version` sits inside the document for plan, ranking, merged candidates
  and brief, always equal to the name's number. `created_at` sits in the
  same four. Without excluding both, no version of those kinds could ever
  equal another.

**The options, each with the cases it adds and removes.**

1. **Content and inputs equal (recommended).** Removes 9 of 321 versions
   in the recorded runs: re-calls to read, and retries. Adds one comparison
   in `write_revision`, and a response that can say "unchanged". The 4
   versions whose inputs moved stay, so each row still names the inputs
   that are current, and `plan_inputs_are_current` (D-56) sees what it sees
   today.
2. **Content alone.** Skips all 13. Adds a false stale warning: the two
   rankings above would keep rows naming request v1 while the run holds v2,
   and a plan built on them would warn `plan_inputs_are_current`. That is
   the false alarm entry 31 already moved to V2. Mending it means rewriting
   the kept row's `derived_from`, which D-43 forbids (no output is
   overwritten). Rejected.
3. **No rule, a read command for proposals.** Removes the stages re-reads
   only. The retries (gone since batch H) and the other kinds' duplicates
   stay. Adds a command. Set aside 2026-12-02 for a rule in the revision
   tools (entry 40).

**Scope: all ten kinds, or not the rider's.** The recorded runs hold no
equal pair of request record, plan, report or brief, so including them
changes no recorded run. Recommended: all ten, one rule (the owner's
standing preference: one rule, no exceptions). A plan saved again unchanged then
answers "plan v1 is current", which is true. A report the planner already
edited in place differs from its template, so `save-report` writes a new
version as it does today.

**What the response says** (recommended). The call's message names the
current version in place of "Written to …" ("Unchanged: stages/stages-v1.json
is current"), and an info issue, `revision_unchanged`, carries the path.
Only the code reaches the event log, so the case can be counted across
runs. Neither is an error: nothing failed.

**Built with it.**

- The four callers that put the version inside the document (plan,
  ranking, merged candidates, brief) compute it with `next_number` before
  writing, and report it from their own object: `save-plan` says "Saved
  version {plan.version}". On a skipped write that would name a version
  that does not exist. They report the version of the document
  `write_revision` returns.
- Comparison is on the JSON as it would be written, against the current
  version's file, so a float or a tuple does not read as a difference.
- The manifest gets no row for a skipped call; `events.jsonl` records the
  call with its code, as any call.

**Done when.** A call whose revision and inputs equal the current version's
writes no file and no manifest row, answers with the current version's path
and number, and carries `revision_unchanged`. A call with changed content,
or the same content over moved inputs, writes as today. No caller reports a
version it did not write. D-44 states the rule.

**Expected differences in the replays.** None in the 12 scenarios: their
two source runs (`20261123T204155Z`, `20261123T200022Z`) hold no case. On a
scratch copy of `20261202T151921Z-single-day-alt` with its calls replayed:
stages v2–v4 and stop candidates v7 not written, and every later version
number of those two kinds lower. Any other difference reopens the design.

## Appendix: to sync into other slices

Moved (owner, 2026-12-01), each under its destination's § *From slice 9d
(2026-12-01)* by its title:

- round 4, item 16 → slice-9b.md, *A candidate the prefetch already
  settles still takes research*;
- round 4, item 10 → slice-10.md, *One buffer for every day*;
- round 4, item 12's V2 → docs/plan/future.md § *What a day's stop time may
  contain*, *A stop serving several needs*.

Moved (owner, 2026-12-03), from route 2's recording (§ Closing runs), each
with its evidence:

- slice-9c.md § *From slice 9d (2026-12-03)* (9c takes the smaller bugs; a
  row that does not fit its scope moves again): *`--field` over list items
  of different keys*, *One name for a stop's minutes*, *Finding a
  response's shape costs a failed call*, *The final plan states two end
  times again* (entry 18 seen in the final message);
- slice-9b.md § *From slice 9d (2026-12-03)*: *A ranking's triggers are not
  in its response*, *A question after research: the planner searches on
  its own*;
- batch D's open item, route 2's date read known → docs/plan/future.md
  § *A store of facts across runs*, PL's 2026 early-closing list.

## As built

### The research plan's note (0.41.1, 2026-12-03)

`ResearchCandidate.note` was typed `BoundedText` (schema `maxLength` 4000)
and validated by `_one_line` (300), so a planner writing to `schema --model
research-plan` had its plan refused (route 2's recording). Typed `OneLine`,
as the skill's «one-line `note`» and the brief's `question` read it.
`test_every_validator_accepts_the_length_its_schema_publishes` sweeps every
model reachable from `MODELS`: a single-line string at the published length
must pass the field's validators. It failed on this field alone before the
change. Patch version: validation is unchanged, the published schema is not.

### Batch I — revisions that change nothing (0.41.0, 2026-12-02)

Decided (owner, 2026-12-02): 1 (a), content and inputs; 2, all ten kinds,
architecture.md saying so; 3, the message and `revision_unchanged`. Built to
§ Design, batch I; not committed.

- **The rule** (`runs.py`): `_write_document` asks `_unchanged_revision`
  before it numbers a revision. The current version, `-v<N-1>`, is kept
  where its row exists, its inputs equal the call's (each less the version
  revised), and its file equals the call's: text as is, JSON less top-level
  `version` and `created_at` (`_CALL_FIELDS`), compared as written
  (`dumps`). Then the current `Document` comes back with `written` false,
  no file and no row are written, and a closed run still refuses.
  `Document.stated` is "Written to <path>" or "Unchanged: <path> is current,
  so nothing was written".
- **The callers** (`cli/`): `revision_unchanged(*documents)`
  (`cli/support.py`) gives the info issue, `detail` `{current, version}`.
  It is added by propose-stages, select-variant, adjust-variant,
  resolve-stops, save-request, save-plan, rank-candidates and
  merge-research, each message using `stated`. `save-plan` and
  `rank-candidates` read the held document back where nothing was written,
  so their response's `version` is the one the run holds. merge-research
  already reported the document's number.
- **Decided while building.** A report never matches (its text's first
  line is "# Trip report — version N"), so `save-report` is unchanged and
  architecture.md and D-44 say so. Briefs carry their research plan's
  output path, which changes with every research plan; their response
  already names the document returned, so `save-research-plan` is
  unchanged. `save-stop-candidates` and `settle-stop` share resolve-stops'
  write (`cli/stop_candidates.py`).
- **Tests whose premise was a duplicate save**, made real or turned to the
  rule (11). A second request or plan now differs (`source`, `assumptions`;
  `_record_request` takes a `source`). A re-rank after the prefetch uses
  `--budget test`, and §10's re-proposal another buffer. The second
  propose-stages, merge-research and resolve-stops after a kept decision now
  assert the current version and `revision_unchanged`. Added: the rule in
  `test_runs.py` (an equal revision, moved content or inputs, a chained
  revision's own predecessor ignored, text), an unchanged `save-request` at
  the CLI, and an identical re-rank keeping the prefetch `used`.
- **Verified.** `uv run pytest`: 1969 passed, 8 xfailed; ruff clean.
  `replay_versions.py --ref HEAD`: the route 1 scenarios hold every
  document. Route 2's two differ only in local facts (3 → 4 items) and chain
  facts (1 → 2), from the store's staged PL.json, not this batch; no
  scenario lost or renumbered a document. On a scratch copy of
  `20261202T151921Z-single-day-alt`: propose-stages wrote v8 (today's code
  over the new facts), then answered v8 unchanged; resolve-stops twice left
  v9 current, `revision_unchanged` each time.
- **Shown only by a driven run.** Whether the planner, told "unchanged",
  reads on rather than calling again.

### Batch H — what the rider and the planner are told (0.40.0, 2026-12-02)

Built to entries 37–39; not committed.

- **37, the day before the floor.** Procedure research.md §4.1: the
  questions follow each selected day's stops, shown first; *Done when*
  adds the stops, and which of them the breaks are. The skill's §4.1 opens
  with the day's stop table, read from the proposal's response as step 4
  reads it. The floor bullet says which shown stops the `break_minutes`
  are, by `kind` (`meal`, `food`, `water`, `resupply` food, every other kind
  a break). It names them as counted, never as stops to lengthen, and says
  where the `detail` is: the day's `schedule.violations`, since `issues`
  lists the code without it. D-14 amended: the words follow the shown stops
  and say which are the breaks, still naming no stop *to change*.
- **38, a rhythm's minutes.** The skill's §1 example was the source: it
  mapped *"snack breaks … every 28km"* with *"quick 5min stops"* to
  `"minutes": 5`, and the run's rider wrote exactly those phrases. Earlier
  route 2 runs given the same text (`20261116T120150Z`,
  `20261116T191702Z`, `20261118T073335Z`, `20261118T111127Z`) left
  `break_every` without the minutes; the example arrived in 8e8a1d7. Now
  the rhythm has no `minutes` unless words about those breaks give one; a
  length said of other stops goes to `stop_preferences`; the read-back says
  the model sizes a rhythm with no length.
- **39, a failed view.** `_projected` (`cli/app.py`): a call with data and
  a path that does not resolve is still `error`, exit 1, `data: null`, its
  message the path's, then "The call itself ran (<status>): <its message>",
  and its issues kept with `field_unknown` added. `_resolve`
  (`cli/support.py`): a first step naming an envelope key (`ENVELOPE_KEYS`)
  adds that it is in every response's envelope. tools.md § `--field`.
- **Decided while building.** A `rest_stops` list in the floor's `detail`
  was built and reverted. The floor is computed before placement, so it
  named the rule's marks ("Rest stop", km 27 and 71) where the rider is
  shown the placed stops (Platforma widokowa km 24.0, lamus dworski km
  75.0). Each placed stop's `kind` already carries D-14's split. The skill
  names the food kinds once, and `tests/repo/test_skill_food_kinds.py`
  fails if they drift from `stop_plan._FOOD_KINDS`.
- **Verified.** `uv run pytest`: 1964 passed, 8 xfailed; ruff clean. Added:
  a failed view keeps the call's message and issues, and a writing call
  (`new-run`) says it ran and leaves its run; an envelope key is named as
  such and a deeper `message` step is not; the food-kinds sync test.
  Changed: the unresolved-path test asserts `field_unknown` among the
  call's own issues. On a scratch copy of `20261202T151921Z-single-day-alt`,
  request v1 saved again with its empty readings: the floor reads 10 of 38
  min. The day's stops are Platforma widokowa (km 24.0, 5, `rest`), Dino
  (48.0, 51, `meal`) and lamus dworski (75.0, 5, `rest`), so the two `rest`
  stops are its 10. `propose-stages --field days`, the run's 15:21:56 call,
  now reads "The call itself ran (ok): … Written to stages/stages-v9.json"
  where it read only the path error. `query-places --field message` names
  the envelope. No stored document changed, so no scenario replay.
- **Shown only by a driven run.** §4.1 opening with the day's stops, and the
  shortfall worded from them; whether a planner told "the call itself ran"
  stops calling again. Both are for the smoke run at the slice's close.

### Batch E — the buffer and the room (0.39.0, 2026-12-02)

Built to § Batch E, as decided, rules 1 to 11; not committed.

- **The rider's buffer** (rules 1–5, D-74): `limits.buffer_minutes`, quoted
  like any limit, 0 a known zero. `trip_pacing` reads it with source
  `request`; `propose-stages` refuses its flag where it is set
  (`buffer_stated_by_rider`, `variants.check_buffer`). The flag is renamed
  `--buffer-h` → `--buffer-minutes` (owner, 2026-12-02): one unit at the
  boundary, field and flag both reaching `trip_pacing` as `buffer_minutes`,
  turned into the pacing's `buffer_h` there alone; the stored `buffer_h`
  stays. The scenario scripts' `0.1667` and `0.25` became `10` and `15`. The proposal's
  `pacing` already carried `buffer_h` and its source (flag/default), so rule
  2 is the third origin. `spare_time`'s threshold is the day's
  `schedule.buffer_h`, now the rider's where stated: no code change (rule 3).
- **Detours in the agreed minutes** (rule 11): `spare_time_issues` sums each
  answering stop's `duration_min` and `detour_min`; the issue's `detail`
  gains `detour_minutes`. A stop with no place taken has no detour.
- **`fit-stops`** (rule 10, `stop_fit.py`, `cli/stages.py`): read-only. The
  draft (`StopFit`, `schema --model stop-fit --example`) holds the day, the
  agreed minutes or none for the fill, and the stops in order, each a place
  of the selection's pass (TYPE/ID) or a kilometre. Read against the
  selection as its newest adjustment leaves it, as `query-break` reads it;
  the room is `spare_time` recomputed on that variant, the detour speed the
  proposal's. Returns per stop minutes, detour, cost and running total; the
  total, `over_agreed_min` (signed), `room_minutes`, `room_left_min` and
  `fit_count`. Refuses a place not in the pass, a stop outside the day and a
  day the variant does not hold; a day with no `spare_time` entry is
  `fit_room_unknown` (info) and `fit_count` null, never 0.
- **Documents.** D-74 (the buffer), D-68 (threshold, the fill, priced by
  code, detours counted), D-60 (the buffer a rider fact); procedure §4.1 (the
  spent buffer, the fill, code owns the price), §5 (the proposal priced), §6
  (the agent's buffer only where the rider states none); the skill's §1
  field, §4 buffer, §4.1 fill with the call, step 5c's priced message;
  tools.md section; architecture.md rows; `example/request.full.json`.
- **Decided while building (by recommendation).** `adjust-variant` has no
  buffer flag and reads the proposal's pacing, which holds the rider's
  buffer since `propose-stages` read it; a changed buffer is a new request
  version and proposal (D-60), so no refusal is needed there. A draft stop
  is a place or a kilometre, not a request line: the draft precedes the
  lines. `over_agreed_min` is signed, so under the figure reads negative.
- **Verified.** `uv run pytest`: 1961 passed, 8 xfailed; ruff clean. Added:
  the rider's buffer read and the flag refused, a stated 0, the pacing's
  source and read-back; 15 min 1.5 km off the route holding a 20-min
  agreement, and a short one refused naming its detour; `fit-stops` through
  `main` (prices, the room, the count in order, three refusals) and its pure
  module. `replay_versions.py` against `681c634` (0.38.0), before the
  rename: every scenario holds under both, the only difference
  `limits.buffer_minutes: null` in each request and plan — no buffer is
  stated in any. After it (0.38.0 cannot read the new flag), each scenario
  replayed by HEAD on HEAD's scripts and by the worktree on the new ones:
  no difference past 1e-3 in any document; `buffer_h` 0.1667 → 0.16667, every
  clock time the same.
- **Entry 17's case**, a scratch replay of `route-1-speed-16` (request v6, 16
  km/h) amended to v7 with the rider's 10 min (`buffer_minutes`, «use 30min
  of buffers…», «2 + 3»): `propose-stages` without the flag paces at 10 min
  from `request` and the day ends 17:09, as `--buffer-h 0.1667` gave (17:44
  without it before); with the flag, `buffer_stated_by_rider`.
- **The recorded `spare_time_taken` plans**, minutes alone against minutes
  and detours: `20261121T181202Z` plan v1 (40 agreed, 100 + 0.1) and
  `20261123T204155Z` plan v1 and route-1's replay (70 agreed, 70 + 3.4) pass
  both ways. No plan's outcome changes; the evidence is the 3.4 min of
  riding off the route the rider's 70 never counted, taken from the buffer.
- **Budgets** (warnings): `models/request.py` 910 (900, 901 before).
- **Shown only by a driven run**: the fill at §4.1 and the priced proposal
  as the rider hears them — the smoke run at the slice's close.

### Batch D2 — the ride's country and its facts (0.38.0, 2026-12-02)

Built to § Batch D, as decided, rules 3 to 9, with the decisions of the build
session below; committed (owner, `681c634`). D-101.

- **`stretches`** (`models/request.py`, `Stretch`): `{country, time_zone,
  from_km}`, ordered, no neighbour repeated; `stretch_at(km)`. A recorded
  `time_zone`, and a record's `stated`/`assumed`/`derived` key for it, read
  as one stretch with no country. The daylight reading takes each end's
  zone. The example and both scenario request records carry
  `{"country": "PL", "time_zone": "Europe/Warsaw"}` (decision 3).
- **The store** (`models/country_facts.py`, `local_facts_store.py`): one file per
  country under `src/gpx_to_trip/data/local-facts/`, package data, empty;
  `local_facts_store` is the one module reading it, added to the architecture
  tests' file modules.
- **How a date reads** (`local_facts.py`, `hours.py`): `day_facts` gives a
  date's holiday, ban and early-closing status, each unknown where no
  complete list says; `PH` parsed, read on a known status and unknown where
  it decides; `read_place` reads a covered place unknown, naming why, on a
  ban day, an early closing, or an unknown status. Every hours reader goes
  through it (`stop_match`, `stops`, `stop_decided`, `stop_readings`,
  `reach`, `query-break`).
- **Decided while building (owner, 2026-12-02).** Where no rule is stored —
  no country, no file, no `rules` — a ban may cover the supplies category
  (option a, D-101 point 4). The reader is `LocalFacts`, not a calendar
  (owner's name). A day holds each fact once (`DayPlan.local_facts`, with
  an id derived from the fact) and a stop's hours cite ids, not copies
  (owner: once per day); the report lists them among the assumptions.
  Naming (owner): `CountryFacts` only for the store's models
  (`models/country_facts.py`); the rest is *local facts* — `LocalFacts`,
  `local_facts.py`, `local_facts_store.py`, `data/local-facts/`,
  `query-local-facts`, `extract-local-facts`, the `local_facts` fields and
  one cited type, `LocalFactCited` (ids `lf-…`). The extraction checks a
  closed run's request (owner): its stretches' countries and ride dates, from
  the run's research and then the authority's pages fetched for what it left
  unknown (D-101 point 8 amended).
- **Save and merge** (owner, 2026-12-02). The extraction writes a draft,
  never the store: `save-local-facts <draft>` validates it against
  `CountryFacts` (now in `MODELS`, with a placeholder example), refuses a
  fact without the page's words (`FactSource.quote`), labels each fact
  `new`, `held` or `conflict` against the store and writes
  `local-facts-proposals/<CC>-<NNN>.json` (git-ignored); after review,
  `merge-local-facts <proposal>` labels it again and adds the new facts,
  refused while any conflicts and outside a checkout. Both are denied to a
  planning session (`planner_session.py`, `DEVELOPMENT_COMMANDS`). The store's
  shape changed for it: each date carries its own `source`, and a list is
  complete exactly where `complete_source` names the whole year's page, so
  two runs' partial lists merge with both citations. The skill ends at the
  saved proposal. Where an installation keeps runs, the cache and proposals
  is a note in docs/plan/future.md.
- **The first extraction** (owner's go, 2026-12-02), on route 2's closing run
  with PL named (a run recorded before `stretches`): PL-001, the 2026 public
  holidays (14, complete) and trading Sundays (8, complete) and the trading
  ban, from zielonalinia.gov.pl; PL-002, Dino's and Biedronka's chain facts
  from the run's own prefetched pages; both merged. No 2026 early-closing
  list was established (the ministry's page failed on its certificate), so
  under the strict reading route 2's Fri 27 Nov still reads its shops
  unknown, now naming the early closing.
- **Found by its replay, fixed.** Discovery dropped `brand` and
  `brand:wikidata` (`survey.KEPT_TAGS`), so no chain fact could match a place:
  both kept now, in the Overpass answer already. A covered shop's reason named
  the trading ban where the ban was known clear and the early closing was not:
  it names what is unknown now. The scenarios replayed with and without the
  store: no reading changes; route 2's day cites three facts (not a holiday,
  the ban's rule, Dino's chain hours), its Dino stops carry the chain lead,
  Auchan's `PH off` reads against a known non-holiday, and the services
  brief carries Dino's facts.
- **Budgets** (warnings, kept): tools.md 1272 lines (1211), the three
  commands' sections; `models/stops.py` 944 (900), `models/request.py` 901
  (900).
- **Decided while building (by recommendation).** A chain's facts are added
  to a reading where the shop maps no hours or its mapped hours do not hold
  that day, which covers rule 6's ban day and the unknown status the brief
  names. The services brief carries `trading_day` and `chain_facts` per
  candidate.
- **`query-local-facts`** (`cli/local_facts.py`): a country's file, `--date`,
  `--run`; tools.md section.
- **The extraction skill**: `.claude/skills/extract-local-facts/SKILL.md`.
- **Documents.** D-101 new; A-03, D-75, D-06d amended; procedure request.md,
  the skill's request reading, research-worker.md's brief fields;
  architecture.md.
- **Verified.** `uv run pytest`: 1945 passed, 8 xfailed. Added: each merge
  rule (two partial lists from two pages, a whole-year list completing a
  partial one, the three date conflicts, the trading rule, a chain fact held,
  an unquoted fact), save and merge through `main`, the planning session's
  deny rules; and the sweep's
  country-facts table row by row on a fixture store (ordinary weekday,
  non-trading and trading Sunday, holiday, Holy Saturday, a year with no
  list), no country, a country with no file, a ban day citing its facts, a
  chain lead matched on brand and wikidata, the store's model and files, the
  command's four forms through `main`, the brief's trading day and chain
  facts, a fact two stops rest on held once on the day, the recorded
  `time_zone` migration and the stretches' order. `replay_versions.py`
  against 0.37.0 (`13feb09`), on the scenarios' pre-D2 request records
  (0.37.0 cannot read `stretches`): every scenario holds under both; the
  documents gain `local_facts` (empty), `trading_day` and `chain_facts`,
  the requests move `time_zone` into `stretches`; 34 hours readings move
  open → unknown, every one a supplies stop (route 1's `Mo-Sa 06:00-22:30`
  shop and the like), decision 2's priced cost; no `PH` value changes, no
  holiday list being held. On the new records route 2's services brief
  names the unknown ban status for Dino, Rabat and the other shops.
- **Open.** The *Done when*'s last item, route 2's date read known, waits
  on a 2026 early-closing list for PL (a page the owner names, through the
  extraction skill); the worker trials and smoke run are the slice's
  closing runs.

### Batch D1 — arrivals (0.37.0, 2026-12-02)

Built to § Batch D, as decided, rules 1 and 2; not committed.

- **One pass in the order reached.** `place_day_stops` (`stops.py`) walks
  the day's stops once: the visits before the ride, the breaks and the
  rider's stops on it by the riding hour of their position (a settled
  break's place, else its mark; a break first at one position, the rider's
  lines in the documents' order), then the visits after it. `DayClock`
  (`arrivals.py`) is the running total: a break adds its minutes and
  detour, a rider's stop its detour (its minutes are the day's additions,
  counted where strictly earlier, as before), an area break its minutes.
  Each candidate is read at the riding time to its own position plus that
  total plus half its own detour (`match_stop`'s `arrival`), and the place
  taken is published at that arrival. Gone: `arrival_times`,
  `decided_arrival`, `day_start`, `_count_earlier_detours`, the re-read.
- **The window cut.** A rule break's window starts at the place the stop
  before it took and ends at the next stop's fixed place (settled, a
  rider's stop), else its mark (`_next_km`).
- **`match_stop`** split out of `match_stops` (`stop_match.py`), which
  stays a loop over it; `decided_place` public in `stop_decided.py`.
- **Decided while building.** A rider's stop keeps its stated kilometre
  for its order and for which additions are earlier, as before: with its
  place's, a place past the stated position would count its own minutes.
- **Documents.** D-86 point 2 and D-25 amended. No procedure or skill text
  described the reading.
- **Verified.** `uv run pytest`: all pass. Tests changed to the rule: a
  break's own arrival is half its detour later (`test_stage_adjust`, the far
  meal +16 min; `test_stop_decided`, 14:50 → 14:52); an after-ride visit
  follows a museum by 36 min, not 42; a test whose rider stop sat 0.06 km
  before the break's mark (a day the merge cannot produce, D-85) moved the
  mark before it; the traceability re-derivation walks the plan's stops
  through `DayClock`, within the minute; `test_arrivals` through
  `DayClock`, one added (the earlier detours and half its own).
  `replay_versions.py` over every scenario: both versions hold; no chosen
  place, name, position, verdict or issue changes; published arrivals move
  later, +1 min (491), +2 (157), +3 (15), +4 (2), +6 (8), +7 (2), +8 (2),
  stages and plans counted together; the hours' `checked_at` and the
  notes' and alternatives' clock times move with them (route 2 by up to
  +23 min where the hours were read at the mark, as the sweep found:
  13:25 → 13:48), every other word unchanged.
- **Not shown by a recorded run.** A flip from open to shut near a closing
  time, and a break choosing another place because of it: no recorded
  candidate near a mark has mapped hours that close in the window (the
  sweep's synthetic table stands).

### Batch F — meals (0.36.0, 2026-12-01)

Built to § Batch F, as decided, with its § *Revised while building* and §
*Decided while building*; not committed.

- **Food is a rate.** `RestModel.food_minutes_per_hour`, A-12's 15 per
  counted hour, or `rider.food_minutes_per_hour` stated; the day's food
  floor in `stop_budget.food_floor_minutes`. Meals share it, a meal whose
  length the rider gave keeping it; a day under one interval gets its meal in
  the middle, the stop keeping the only break's share beside it.
- **`preferences.meal_every`**, read through the break rhythm's path in
  `_merge_marks` (`due_after`, into the final hour, no middle meal), its
  `minutes` each meal's, its `prefer` the meal stop's.
- **`rider.meal_minutes` and `meal_interval_h` gone**; an unset
  `meal_minutes` in a record reads, a stated one is refused.
- **Two readings.** `stop_time_below_effort_floor` is the rest floor's
  alone, its `meals` detail gone; `food_time_below_model` (warning) carries
  the food floor, the minutes held, the counted riding and each stop
  holding the meal with its origin and kind. `meal_stops_rounded_away`
  reads the share. `meal_part` gone.
- **A meal line with no figure** leaves `_line_length` at 0, origin
  `effort`, and the merge sizes it; its note says "takes the day's meal
  length, N minutes". Off the ride it keeps A-12's 30, or the rhythm's.
- **A meal folded into a stated stop** is reported with the model's
  per-meal figure (a regression the two-version replay showed: the lake's
  fold had stopped being reported, which `only_service_removed` reads).
- **Documents.** A-12, D-14 (food below its floor told, its wording), D-34,
  D-54, D-81, D-85, D-90; procedure §3's stop reading, §4.1, §10; the skill's
  request reading, step 4.1 and §10.
- **Verified.** `uv run pytest`: 1838 passed, 8 xfailed. The tests pinning
  the old meal model rewritten to the rules (schedule 22, stages 3, pacing
  2, the lake trial's summary, a request fixture's expected copy); 12 added
  (the rest model's shape, the stated rate, the meal rhythm in the merge and
  through the pacing, food stops off the rest floor, what is left after a
  long meal line, a later meal rounded away, a meal line on and off the
  ride, a fold into a stated stop, a pre-0.36 pacing and request read). `replay_versions.py` over every scenario: each holds
  under the working tree; plan figures move on route 2 alone (plan v1:
  additions 120 → 151 min, Rabat 30 → 61) and in route 1's fold accounting
  (`absorbed_minutes` 30 → 36, the lake's folded meal); readings move from
  `stop_time_below_effort_floor` to `food_time_below_model`, and route 1's
  first proposal, at the rider's first 29 km/h (1.26 h counted), gains the
  middle meal folded into the fortress. Synthetic, flat 20 km/h: the
  decided table holds (2 h: one stop of 25, 15 food and 10 rest; 4.81 h:
  57; 5.06 h: 2 × 30; 9 h: 4 × 30); a stated 60 at 5 h rounds the second
  meal away; a 3-h rhythm gives one of 75 at 6 h.
- **Budgets.** D-14 79 lines (budget 70, was 59), request.md 464 (460),
  the skill 858 (817, over before); kept, being decided text.
- **Not shown by a recorded run.** A stated food rate and a meal rhythm (no
  run has either); the agent turning a meal length with no place into a
  line, and telling `food_time_below_model`: the closing runs.

### Batch A — finish time and the buffer (0.35.1, 2026-11-30)

- **1.** `validate-plan`'s `hard_limits_respected` gives
  `preferred_finish_unverifiable` (warning) for a day with no recorded
  buffer whose preferred finish it does not pass without one; the entry
  goes to `unverifiable_limits`, and the message counts hard limit and
  preference checks apart. Past the preference without the buffer it stays
  `preferred_finish_exceeded`. D-74 amended.
- **20.** `check_finish` quotes the end rounded up to the minute and the
  overrun in whole minutes ("ends at 16:41, 1 min after the hard finish of
  16:40"); its `detail` gains `over_min` and `window_h`, and `actual` is the
  rounded-up end.
- **26.** `max_finish_exceeded` is read by `_closest_miss`, measured as hours
  past the finish's window from the day's start; `closest` keeps the
  violation's clock times as `limit` and `actual`, with `over_min`, and the
  message says "ending 17:45 against 16:40, 65 min over".
- **18.** Procedure §9 (validation.md) states one name per figure (the
  buffer, the rider's own minutes, room) and the day's deadline in one
  sentence; skill step 4 cites it. "Margin" is gone from both.
- **Decided while building.** A sub-microminute float difference is not a
  minute (`_ceil_minutes` rounds to 1e-6 first); the comparison itself is
  unchanged, so a day seconds past its finish still breaches it.
- **Verified.** `uv run pytest`: 1818 passed, with 5 new unit tests (the
  seconds-past case, a finish miss named as closest, a preferred finish
  unverifiable, exceeded, and decided by a recorded buffer). Every
  scenario's baseline unchanged. `replay_versions.py --ref HEAD`: the only
  differences are finish violations' `actual` rounded up (route 1's stages
  v4 `16:40 → 16:41`, entry 20's case; the 16 km/h replay's stages v6
  `17:09 → 17:10`; route 2's `17:18 → 17:19` and `16:37 → 16:38`) and the
  two new detail keys. On a scratch copy of the 16 km/h replay,
  `propose-stages` named the finish as the closest miss, where it had
  given `closest: null`.
- **Not shown by a recorded run.** No recorded plan lacks a buffer, so 1
  is shown by the unit tests alone; 18 is wording, shown by the smoke run
  at the slice's close (§ Closing runs).

### Batch B — what reaches research (0.35.2, 2026-11-30)

- **2.** `stretch_view` leaves a failed category out of the roll-up and
  names it (`failed`, beside `not_searched`), and with nothing left to roll
  up it returns no stretches rather than one unserved route. `query-places
  --stretches` carries `failed` and says "Failed, so unknown rather than
  absent".
- **12.** `rank-candidates` cuts a place in the selection's request's
  `declined_places` under its own reason, `declined`, checked before the
  others; it takes no rank, is counted in `cut_counts`, and is in no
  pass-by list, so `save-research-plan`'s departures count from the order
  without it. D-67 amended.
- **19.** `WorkerBrief` loses `prefetch_document`. `save-worker-result`
  finds the prefetch a brief's citations resolve against in the brief's own
  manifest row (`derived_from`), which already named it.
- **Decided while building.** The ranking reads declines from the request
  the selection was proposed from, the request its priority comes from, so a
  ranking has one request behind it; `save-research-plan` still refuses
  against the newest request.
- **Verified.** `uv run pytest`: 1822 passed, with 4 new unit tests (a
  failed category left out; nothing left to roll up; a declined place cut
  and offered nowhere; no departure after a declined place). Every
  scenario's baseline unchanged, `worker_citation_resolved_from_the_run`
  included. `replay_versions.py --ref HEAD`, besides batch A's: rankings
  gain `cut_counts.declined` with the ranks after it one up; Krzyż pokutny
  (route 1, rankings v2 and v3) and Grób Powstańca Wielkopolskiego (route
  2) cut as `declined`, entry 12's cases; every brief loses
  `prefetch_document`; each prefetch skips one place fewer. On a scratch
  copy of `route-1-discovery-faults` (`food` failed), `query-places
  --stretches --category food` read "km 0-64.651: none" at HEAD and now
  names `food` as failed, with no stretch.
- **Not shown by a recorded run.** 19's refused read is a worker's; whether
  it is gone shows on the worker benchmark's live trials (testing § 7),
  run at the slice's close (§ Closing runs).

### Batch C — responses and records (0.35.3, 2026-11-30)

The owner chose 21 (b) and 30 (a), 2026-11-30.

- **3.** A call that carries no data, a refusal, is returned unprojected
  under `--field`, its own code and exit status kept (`cli/app.py`); a
  path that does not resolve on a call with data is still `field_unknown`.
  tools.md says so.
- **21 (b).** `spare_time_taken` holds one entry per agreement: the
  one-per-day rule is gone, and a request is refused only where one line
  places two entries' minutes. `spare_time_issues` already checked each
  entry on its own lines, so it is unchanged. D-68 amended; the skill says
  a later agreement is a second entry.
- **24.** `decided_stop_place_not_discovered` fires only where a stop names
  an OSM reference the run did not discover: a stop naming none, a town
  walk, is a position by design (D-83) and keeps its `unknown` placement
  without the reading. A rider stop's alternatives offer no unnamed place;
  the note still counts it. stops.md's decided-stop paragraph and D-65
  amended.
- **30 (a).** `DayPlan.cited_source_ids` lists every citation a day makes:
  stops and their spans, alternatives and theirs, the nearest candidates of
  a position's search, the backups, the overnight area. `save-plan`'s fill
  copies each from the run's registers and `source_ids_resolve` checks
  each. `NearestCandidate` (a backup, a nearest candidate) loses
  `source_id: "osm-node-…"` for `osm_type` and `osm_id`, its join, and
  `source_ids`, its category's discovery records; ranking's sole-backup
  join reads the pair. The grader keeps reading `source_id` for recorded
  runs. Spec validation.md amended.
- **Decided while building.** 30's backup became the OSM pair plus a list
  of register ids, not one register id in `source_id`: the old id was also
  ranking's join to the place, and a category's discovery can span several
  records, which a stop and an alternative already cite as a list. A
  rider stop with no named place in its window keeps its reading ("in the
  window: nothing"), the alternatives empty.
- **Verified.** `uv run pytest`: 1828 passed, with 8 new or changed unit
  tests. Baselines: the 9 route 1 scenarios lose only
  `decided_stop_place_not_discovered` (Bardo, the Świdnica walk and meal, on
  every proposal), rewritten after review. `replay_versions.py --ref HEAD`:
  the alternative "Viewpoint (unnamed, OSM node/8016357404)" becomes Św.
  Mikołaj in every route 1 proposal, one stop's 3 alternatives become 2,
  the stored placement issues drop the same reading, and every backup
  gains `osm_type`/`osm_id` for `source_id`. Replayed plans of route 1,
  route 2 (v1, v2) and `route-1-research-faults`: every alternative's and
  backup's id (`osm-food-1`, `osm-supplies-1`, …) is in the plan's own
  sources, and `source_ids_resolve` passes.
- **Seen, not built.** The Świdnica walk, a town position, is still offered
  restaurants as alternatives: whether a town position gets a purpose
  reading at all is a rule, not this fix.

## From slice 8e

### 1. A soft finish over an unknown buffer passes as met

- **What happens.** A plan's buffer can be unknown. Since 8e, `validate-plan`
  reports a hard time limit against it as unverifiable
  (`max_day_duration_unverifiable`, `src/gpx_to_trip/validate.py`); a preferred
  finish (`limits.preferred_finish_time`) is still compared as if the buffer
  were zero.
- **Case.** The rider prefers to be done by 16:00 and the plan ends at 15:55
  before any buffer: the preference reads as met, though a 15-min buffer
  breaks it.
- **Cost.** The report tells the rider a preference holds when it is unknown.
  Nothing is refused: a preferred limit only warns (D-03).
- **Fix.** Local: a soft time limit over an unknown buffer gets the same
  unverifiable outcome, at warning severity (D-04).
- **Proposed home.** This slice: a local fix, under test.

### 2. The stretch view counts a failed category as unserved

- **What happens.** `query-places`' stretch view (`StretchView`,
  `src/gpx_to_trip/discovery.py`) rolls the route bins into served and
  unserved stretches, and `longest_without` reports the longest gap. A
  category the pass never searched is left out and named (`not_searched`,
  D-84); a category whose query failed is counted as having no places,
  beside the `unknown` the same response reports for it.
- **Case.** On route 2 (`20261121T184954Z-single-day-alt`) `food` answered
  empty and then 504. Failed, it reads as no food along the whole route, and
  `stretch_longer_than_resupply_every` can fire on it.
- **Cost.** The agent sees "40 km with no shop" where the truth is "shops not
  found", and may add a resupply stop or warn the rider of a gap that is not
  there.
- **Fix.** Local: a failed category is left out of the counts and named, as
  a not-searched one is.
- **Proposed home.** This slice: a local fix, under test.

### 3. `--field` hides why a call was refused

- **What happens.** `--field PATH` projects a response onto the fields asked
  for. A refused call carries no data, so `src/gpx_to_trip/cli/app.py`
  replaces the whole response with a new `field_unknown` error, and the
  original code is lost. It predates 8e.
- **Case.** `query-ranking --field ...` on a closed run returns "check the
  field path" instead of `run_closed`.
- **Cost.** The agent retries with other paths instead of stopping, each a
  wasted call.
- **Fix.** Local: a refused call with no data is returned unprojected, or
  keeps its issues beside the `field_unknown` note.
- **Proposed home.** This slice: a local fix, under test.

### 4. A stop's hours are read before the earlier detours

- **What happens.** `arrival_times` (`src/gpx_to_trip/stops.py`) times each
  stop from the riding start, the riding hours before it and the earlier
  breaks and visits. It leaves out the detours to earlier off-route stops
  (`detour_min`), which D-86 accepts as "a few minutes earlier".
- **Case.** In run 2 the Żabka near the end was read at 14:47 for an arrival
  of 14:58, 11 min on. Against a 15:00 closing that reads as 13 min to spare
  where 2 are left.
- **Cost.** Only near a closing time, which is the case the hours check
  exists for.
- **Fix.** A rule change, not a local fix: slice 8e's task 1 made the limit
  recheck count the stops' detours, and counting them in the arrivals too is
  one rule for the day's spent time. It reopens D-86's accepted
  approximation, so a sweep over detours and closing times comes first and
  the owner decides.
- **Proposed home.** This slice, as a rule designed before it is built: the rule in a sentence and a sweep over its inputs first (AGENTS.md § Working approach).

## From slice 8e's closing run

The run is `20261123T200022Z-single-day-alt` (package 0.31.0, route 2, session
`339e6fde`): one day, request v1 to v5 (v2 the §4.1 answers, v3 the reply
after research, v4 the long detours dropped, v5 one §10 correction), research
plan v1 on request v2, plans v1 and v2 each 21 of 22 checks, closed `complete`
on v2 after «accepted, thanks», its dialogue inside and no `-results/`
beside it. Owner's verdict: the interactive session, the dusk hint and the
end-of-route supply stop were good; the stops' kinds were not (slice 9b, *A grave or a stone cross weighs as a
palace*).

### 12. The ranking keeps a declined place

- **What happens.** `rank-candidates` does not read
  `preferences.declined_places`; `save-research-plan` refuses a plan carrying
  one.
- **Case.** Ranking v2, built on request v2 which declines Grób, still lists
  it at rank 3 in the response's top.
- **Cost.** A slot the agent must skip by hand, and a departure note the
  ranking's order then asks for.
- **Seen earlier** (route 2, `20261120T075846Z-single-day-alt`, and slice 8c's
  run 1, X-08): three sights declined at §4.1 were ranked 4, 6 and 7 again;
  `save-research-plan` took the next nine, and `research_departure_unexplained`
  fired on ranks 11 and 12, taken only because the declined three were
  skipped. A re-rank after a decline should cut them, not repeat the fetch.
- **Fix.** Local: a declined place is cut, counted under its own reason, and
  the departure check counts from the ranking without it.
- **Proposed home.** This slice: a local fix, under test.

### 13. Two meals on a five-hour day

- **What happens.** A-12's `meal_interval_h` 2.0 owes a meal every two hours
  of riding.
- **Case.** Stages v1, 5 h 10 min of riding: meals at km 38.0 (a position,
  nothing in reach) and km 72.5, 30 min each. The rider answered with one
  shop meal at km 48.
- **Cost.** A §4.1 question about a meal the rider did not expect, the first
  of them placed where nothing serves it.
- **Fix.** A rule question for A-12: whether a day of this length owes one
  meal or two.
- **Proposed home.** This slice, as a rule designed before it is built: the rule in a sentence and a sweep over its inputs first (AGENTS.md § Working approach).

## From slice 8e's second closing run

The run is `20261123T204155Z-single-day` (package 0.31.0, route 1, session
`9b121df2`): one day, request v1 to v5 (v2 the §4.1 answers with the speed
corrected from 29 to 19 km/h, v3 the lake stop at 30 min, v4 five short stops
taking 30 min of the buffer, v5 the Świdnica walk at 55 min), research plan v1
on request v3, plan v1 at 21 of 22 checks, closed `complete` on v1 after
«accept, close the run», its dialogue inside (30 rows, 10 the rider's) and no
`-results/` beside it. Owner's verdict: confused by the buffer figures; the
re-plan after the speed change was fine; the short stops along the way were
good, "most places I would pick without strange propositions".

Seen again from the first closing run: the
`plan_inputs_are_current` item (§ 31: 7 documents listed, all
through research plan v1; this time every stop added later had been a research
candidate, so the warning had nothing to name), entry 12 (the declined Krzyż
pokutny kept rank 10 in rankings v2 and v3) and slice 9b's
breadth-first item (the fortress deepened while four candidates had no
retrieval).

### 17. A buffer the rider sets has no field

- **What happens.** The skill makes the buffer the agent's (§4: "The buffer
  is yours", `propose-stages --buffer-h`). Once the room is small, the rider
  takes it as theirs and spends it. Their figure then lives only in a CLI flag
  and in the selection's `reason`.
- **Case.** «use 30min of buffers to allocate to stops along way», then «2 + 3»
  (buffer down to about 10 min): stages v4 and v5 were built with
  `--buffer-h 0.25` and `0.1667`. Nothing in the request holds it. A later
  `propose-stages` without the flag goes back to 45 min with no warning, and
  no check reads the rider's figure.
- **Checked 2026-11-23** on a scratch copy at request v6 (16 km/h):
  `propose-stages` without the flag gives `buffer` 45 min and a day ending
  17:44 instead of 17:09. Its issues are the same codes as with the flag, and
  `planned_day_changed` names the end time, not the buffer. The proposal's
  `pacing` holds no `buffer` key.
- **Cost.** A decision of the rider's that no check can see, against D-60
  ("how much a day holds is the rider's") and D-54/D-57 (no flags for
  rider-owned facts).
- **Fix.** A rule change: a buffer the rider states is a request field in
  minutes, quoted, with `--buffer-h` only the agent's default where the field
  is empty; the selection's reason no longer carries it.
- **Proposed home.** This slice, as a rule designed before it is built: the rule in a sentence and a sweep over its inputs first (AGENTS.md § Working approach).

### 18. The day's three end times and two margins confuse the rider

- **What happens.** Each read-back carried `end_arrival` (no buffer),
  `finish_time` and `day_end_time` (with it), the buffer, and the deadline,
  which already had the rider's own margin to the train taken off (D-69).
  D-68's `room_minutes` is measured after the buffer.
- **Case.** The coordinator wrote "with the 45-min margin the day ends at
  16:36, against your 16:40 limit". The rider replied «it means buffer is 20
  min before 17:00 as we discussed before, so ~45min to spend. at least 30min
  for safety», mixing up their own 20 min to the station with the planner's
  45-min buffer. That took a question round, and stages v3 showed 3 min of room
  beside 45 min of buffer. The coordinator also called the buffer "margin",
  "safety margin" and "buffer" across turns, and quoted it on every day,
  against the skill's rule to say what it means only where the outcome is
  `suggest`.
- **Cost.** A §4.1 round spent on what the figures mean, and a rider's
  decision (entry 17) taken on a misreading.
- **Fix.** Wording, procedure §9 and skill §4.1: one name, «buffer»; one
  sentence per day, «must end by X (your train Y less your Z min), the plan
  ends W, B min of buffer included»; the room stated as room. No code.
  Part of it holds at 0.35.0: the skill says which end time to quote and
  never to add the buffer twice (SKILL.md § 4.1); procedure validation.md
  still says "margin".
- **Proposed home.** This slice: a local fix, wording told and never asked
  (owner, 2026-11-30; it was filed as a rule).

### 19. The brief carries a field meant for code, and a worker opens it

- **What happens.** `brief.py` writes `prefetch_document`
  (`workers/prefetch-<NNN>.json`) into each brief. It is code's pointer:
  `save-worker-result` reads it (`_brief_prefetch_sources`,
  `src/gpx_to_trip/cli/plan.py`) to resolve a cited prefetch record, which
  this run reported as `worker_citation_resolved_from_the_run`. The worker
  gets nothing from it: each candidate's `prefetched` entries already carry
  their source id, URL and extract, and the document is the whole run's, 21
  references, other topics' among them. The hook refuses the read, rightly
  (`RUN_READABLE`, `.claude/hooks/worker-paths.py`). Neither research-worker.md
  nor the field's model says who reads it.
- **Case.** The services worker tried `workers/prefetch-003.json`, was
  refused, and reported it as a brief fault. The extract it needed was in the
  brief. Checked 2026-11-23: all 5 prefetched entries across both briefs carry
  their extract.
- **Cost.** One wasted call per worker, and a false «brief fault» in a
  result. Nothing was lost.
- **Seen earlier** (slice 8c's run 1, X-04): the same refused read of
  `workers/prefetch-002.json`.
- **Fix.** Local: keep the pointer out of the worker's view (on the research
  plan's brief row rather than in the brief), or give the field a description
  saying the worker does not read it. The hook stays as it is.
- **Measure** (testing § 7, *The worker benchmark, live*): `services-constant`'s `refused_calls`
  and `refused`. Route 1's recorded trace counts this read (`benchmark.json`,
  `/workers/research-services/trace/refused`); none of the six live constant
  trials of 2026-11-26 made it.
- **Seen again** (slice 9e's worker trials, 2026-11-30, filed in slice 9b
  and folded in here): in 2 of 7 live `sights-constant` trials the worker
  read the brief's `workers/prefetch-003.json` and was refused; the hook
  allows only `workers/prefetch/prefetch-text-*.md` (D-91). 9b proposed the
  same fix, the brief dropping the field, or the hook allowing that one
  file; the first keeps the hook's rule.
- **Proposed home.** This slice: a local fix, under test.

### 20. A finish seconds past the limit reads "16:40, after 16:40"

- **What happens.** `check_finish` (`src/gpx_to_trip/schedule.py`) compares
  hours exactly and prints both times truncated to the minute.
- **Case.** Stages v4: `max_finish_exceeded`, "The day ends at 16:40, after the
  hard finish of 16:40." The rider was shown a day ending on their limit
  and told it broke it.
- **Cost.** A refusal that reads as wrong. The coordinator had to explain it
  as "exactly on your limit" with no figure to show.
- **Fix.** Local wording: print the end rounded up to the minute, or the
  overrun in minutes from `detail.whole_day_h`.
- **Proposed home.** This slice: a local fix, under test.

### 21. A second agreement on one day's spare time is merged by hand

- **What happens.** `spare_time_taken` holds one entry per day
  (`models/request.py`, "holds a day more than once"). The skill says what an
  entry holds and not what happens when the rider agrees twice.
- **Case.** The 40-min meal (v2) and then the 30 min for short stops (v4): the
  first save of v4, with two entries for day 1, was refused (`amend_invalid`).
  The coordinator merged them into one entry of 70 min, with both quotes in
  one `stated` and all six lines.
- **Cost.** One refusal, and a `stated` that joins two answers in one string,
  the shape D-99 removed from the stop lines.
- **Fix.** Local: either the skill names the merge, or an entry per agreement
  is allowed and summed by day. The second keeps each quote whole.
- **Proposed home.** This slice: a local fix, under test.

### 24. Two readings that ask nothing, on every proposal

- **What happens.** Two outputs repeat on every proposal and never lead to
  a question.
- **Case.**
  - `decided_stop_place_not_discovered` (info) fired for Bardo and
    Świdnica, ×3, in every proposal from stages v1 to v5: a town walk at a
    route end is a position by design (D-83).
  - The `rider_stop` readings offered, as alternatives for a 15-min rest at
    Przełęcz Wilcza, an unnamed viewpoint, an unnamed boundary stone and an
    unnamed manor; and restaurants for the Świdnica walk.
  - The rider kept both stops («keep Wilcza»).
- **Cost.** Reading noise each round. The skill asks the alternatives at
  §4.1, so a question round goes to them.
- **Fix.** Local: no `decided_stop_place_not_discovered` for a position the
  line names as a route end. Leave unnamed places out of a rider stop's
  alternatives (an unnamed place is not a candidate either, D-94).
- **Related.** Slice 9b's *Unnamed places reach the plan as stops*: the
  same unnamed places reach the plan as stops, a ranking question there;
  here only the alternatives a reading offers.
- **Proposed home.** This slice: a local fix, under test.

### 26. No variant meets a finish time, and the closest miss is not named

- **What happens.** `_closest_miss` (`src/gpx_to_trip/stages.py`) reads only
  the codes in `_LIMIT_FIELDS`: distance, ascent and day duration.
  `max_finish_exceeded`, whose `detail` holds clock times, is skipped.
- **Case.** The 16 km/h replay (entry 25): both variants end 17:09 against
  16:40, and `no_variant_meets_hard_limits` carries `closest: null` with no
  miss in its message. The skill says that exit 3 names the closest miss.
- **Cost.** The coordinator has to dig the overrun out of the day's issues
  before it can ask the rider which limit to change. A finish time is the
  hard limit a train makes, the commonest in the recorded runs.
- **Fix.** Local: measure a finish miss in hours from `detail.whole_day_h`
  against the window, as `check_finish` does, and add it to `_LIMIT_FIELDS`'
  reading.
- **Proposed home.** This slice: a local fix, under test.

### 27. A speed change moves the meal off the stop the rider lengthened for it

- **What happens.** A-12's meal mark is placed by riding time. A change of
  speed moves it along the route, and it folds into whichever rider stop is
  now in its window.
- **Case.** At 19 km/h the mark folded into Jezioro Bielawskie (km 40.7). The
  rider made that stop 30 min for it at §4.1 («30min», request v3). At 16
  km/h, in the replay, the mark (2.15 h riding) folds into Pałac w
  Ostroszowicach (km 34.4, 5 min): `stop_time_below_effort_floor`, "a stop
  holding the meal is 5 min against a meal's 30", reappears, while the lake
  keeps its 30 min with no meal. The re-plan's comparison says only
  `planned_day_changed`: task 11 pairs places and minutes, not which stop
  holds the meal.
- **Cost.** The rider's answer to one floor question is undone by the next
  speed change, and the second question reads as new. The earlier answer is
  in the request's quotes, so the coordinator can catch it, but nothing points
  there.
- **Fix.** A rule question for D-85 and D-14, not a local fix: whether a stop
  the rider lengthened to hold the meal keeps the meal across a re-plan. That
  is a second case beside the fold. Or whether the re-plan comparison tells
  which stop the meal moved to (`planned_*`), which keeps one rule and adds a
  told line. Belongs with engineering.md § *Where the day's breaks fall*.
- **A third case: a rider's snack stop against a break** (from slice 9e,
  owner, 2026-11-30). In slice 9e's smoke run (2026-11-28,
  `smoke-route-1-baseline-20261128T101342Z`) the rider asked for a snack
  every 25 km (`break_every`). The coordinator spent 4 calls reading D-85
  in docs/specification/ for whether a snack stop folds into a break; the
  procedure does not say. The rule this item designs answers it, and the
  procedure then states it in a sentence, so a run does not look it up.
- **Proposed home.** This slice, as a rule designed before it is built: the rule in a sentence and a sweep over its inputs first (AGENTS.md § Working approach).

## From slice 9 (2026-11-27)

### 30. A plan cites ids its own register does not hold

- **What happens.** A stop's `alternatives` cite the discovery register
  (`osm-food-1`), and a backup's `source_id` is an OSM element
  (`osm-node-1792412995`) no source record holds. `validate-plan`'s
  `source_ids_resolve` reads neither.
- **Case.** 28 and 27 such ids in the two 0.31.0 plans. Each resolves inside
  the run, which the shared grader's `ids_resolve` checks (testing § 4), but
  not by the plan's own sources.
- **Cost.** A citation the plan's checks cannot follow, in the one check whose
  subject is citations.
- **Fix.** Either the plan copies what it cites, or the check names the run's
  registers as what a citation resolves against.

### 31. `plan_inputs_are_current` warns on the normal flow

Moved to docs/plan/future.md § Research, *Stops added after research*
(owner, 2026-11-30): § Design, round 1.

## From slice 9b (2026-11-27)

Slice 8c's closing runs are `20261121T181202Z-single-day` (run 1),
`20261121T184954Z-single-day-alt` (run 2) and `20261121T192906Z-single-day`
(run 3).

### 34. A shop's mapped hours on a special day: holidays and trading bans

Holds former entry 11 (owner, 2026-11-30): both need the code to know what
a ride date is, from one calendar.

- **What happens.** `hours.evaluate` (`src/gpx_to_trip/hours.py`) knows no
  calendar. A value with a `PH` rule is unknown on every day, since any rule
  it does not read makes the whole value unknown; a value without one is
  read as on any other day, a trading ban included.
- **Case, a trading ban.** 22 Nov 2026 is a non-trading Sunday. OSM maps the
  Dino at km 34.1 as open Mon–Sun 06:00–23:00. The services worker
  established the closure from zielonalinia.gov.pl, but only for the three
  candidates it was given (slice 8c's closing runs, 3; 0.23.7, X-30).
  `hours` from OSM reads open on a day when the law closes most shops.
- **Case, `PH off`** (former 11, slice 8e's closing run). Auchan at the
  route's end, `Mo-Sa 08:00-22:00; Su 09:00-21:00; PH off`: unknown at Fri
  15:27. Without `PH off`, `open`. Reproduced at 0.35.0. A common chain tag
  loses a verdict it holds for every day but a holiday; the stop reads
  `hours: unknown`.
- **Fix.** A rule: a ride date's public holidays and trading bans come from
  one calendar, its source to choose. A `PH` rule is then read on a holiday
  alone, and a non-trading day reads shops' mapped hours as unknown, or
  closed where the law closes them. A day the calendar cannot place stays
  unknown (D-04). Designed before it is built.
- **Proposed home.** This slice (owner, 2026-11-27, from slice 9b; 11
  merged in 2026-11-30).

## From slice 9e's closing runs (2026-11-30)

### 35. A spare-time answer deferred leaves the first plan sparse

- **What happens.** D-68 puts a day's room before its deadline to the
  rider. When the rider defers the answer, the plan is built with the room
  unused, and nothing fills it on the rider's stated wish.
- **Case.** Run `20261130T123033Z-single-day-alt` (route 2, 0.35.0, Sonnet
  at high): the rider asked for "many small stops for attractions", 5
  minutes each, and at §4.1 deferred spare time "until the initial plan is
  ready" (2 h 13 min of room, recorded in `stop_preferences`). Plan v1 held
  5 stops, 54 min, the day done by 14:34 against a 17:00 hard finish; the
  rider rejected it ("too many interesting stops are omitted along the
  way") and named the stops for v2: 11 stops, 1 h 40 min, done by 15:24.
- **Cost.** A rejected plan and a round of request versions (7 in the run),
  where the rider's opening words already said what to do with the room.
- **Bears on** D-68 (the ask, its threshold) and on how a stated preference
  for short stops is read: whether a deferred or standing answer fills the
  room with ranked places at the rider's minutes before the first plan, or
  is asked again with the plan. A rule with interacting inputs: designed
  and swept before it is built.
- **Proposed home.** This slice (from slice 9e's as-built record).

## From the run of 2026-12-02 (0.39.0)

Run `20261202T151921Z-single-day-alt` (route 2, driven by the owner, plan
v1 accepted at its first version). The owner asked for all four here
(2026-12-02).

### 37. The rest-time shortfall is put before the rider has seen the day

- **What happens.** Procedure §4.1 puts a day below the effort floor
  (`stop_time_below_effort_floor`, D-14) to the rider in the same exchange
  as the research question. Neither the procedure nor the skill has the
  planner show the selected day's stops first. So the shortfall names
  breaks the rider has never been shown.
- **Case.** At 15:23 the planner said only "the day as selected runs 10:00
  to 15:27", then "your plan has only 10 min, from two 5 min breaks"
  against the model's 38. The rider asked: "how you get that witout setting
  any stops yet?" Answering it took a second explanation at 15:30. The
  rider's 15 + 20 min shop stops count as food under D-14, so they left the
  shortfall where it was, which the rider was not told until then.
- **Cost.** A question the rider cannot read, one exchange spent
  explaining it, and the floor's rule (food stops are not rest) learnt
  only after the rider's answer did not move it.
- **Fix.** Local (owner, 2026-12-02: the stop table first, not moving the
  question after research): §4.1 shows the selected day's stop table
  (arrival, km, stop, minutes, kind) before its questions, and the
  shortfall's words say which of the shown stops count as rest. Procedure
  research.md §4.1 *Done when* and the skill's §4.1.
- **Proposed home.** This slice, batch H.

### 38. A stop length said about sights becomes the break length

- **What happens.** At §1 the planner read a minutes figure the rider gave
  for one kind of stop as the length of the rule's breaks.
- **Case.** The rider wrote "quick 5min stops in interesting places" and,
  separately, "snack breaks joined with resupply or viewpoint every 27km",
  with no length for the snack breaks. Request v1 set `break_every` to 27
  km at 5 min, quoting both phrases. Two 5-min breaks gave the 10 min that
  fell 28 short of the floor (entry 37).
- **Cost.** A shortfall the rider did not set up, put back to them as
  their own. A snack break left without a length is A-12's to size.
- **Fix.** Local: the skill's §1 says a rhythm's minutes come only from
  words about that rhythm. Otherwise the length is left unset for the model
  and the request's table says so.
- **Proposed home.** This slice, batch H.

### 39. A failed `--field` view hides a write that succeeded

- **What happens.** `_projected` (`src/gpx_to_trip/cli/app.py`) projects
  after the call has run and been recorded. A path that does not resolve
  replaces the whole response with `field_unknown`, `data: null` and exit
  1. On a writing command the write has already happened, but the reply
  says error and drops the message that names what was written. Batch C
  (entry 3) kept a refused call's own code. A call that ran is still
  replaced.
- **Case.** Seven `field_unknown` in the run, on paths the planner guessed
  (`days`, `variants.*.reason`, `issues`, `mandatory_stops`, `message` ×5
  in one call, `candidates.*.outcome.name`, `exports`). Six were on
  writing commands, and each wrote anyway: stages v2 and v3, stop
  candidates v6, request v3, a prefetch and the day GPX. Stages v1–v4 are
  identical but for their number, and so are stop candidates v6 and v7. At
  15:30 the planner read `events.jsonl` to learn whether the prefetch had
  run. The planner's own notes record the same lesson (notes.md, lines 20
  and 32).
- **Cost.** Duplicate versions from retries, a run log that reads `ok`
  where the reply said `error`, and calls spent learning what happened.
- **Fix.** Local: a call that returned data and has a path that does not
  resolve keeps its own message and issues, with `field_unknown` added
  beside them. The status and exit stay those of an error, so a typo is
  never silent. `field_unknown` on `message`, `status` or `issues` adds
  that they are in every response's envelope, not in `data`. tools.md
  § `--field` states both.
- **Proposed home.** This slice, batch H.

### 40. Reading a proposal again writes a new version

- **What happens.** `propose-stages` has no read view: `query-ranking`,
  `query-research` and `query-break` read their documents, and nothing
  reads a stage proposal. To see another part of the response, the planner
  calls `propose-stages` again, which writes a new version identical to the
  current one. Every document `Run.write_revision` writes is written on
  every call: request record, stop candidates, ranking, stages, selection,
  adjustment, brief, merged candidates, plan and report.
- **Case.** In the run, stages v4 (15:22:08) was a re-call with other
  fields after v1, identical to it, and v4 is what selection-v1 names. With
  entry 39's two retries, four versions held one proposal.
- **Cost.** Version numbers that count calls rather than changes, against
  D-44: `-v<N>` means a document superseded an earlier one. A reader
  following `derived_from` meets a version that differs from its
  predecessor in nothing.
- **Fix.** A rule (owner, 2026-12-02: a revision tool's own rule, not a new
  read command): a revision tool whose result equals its current version
  writes nothing and returns that version, its path and number. Every such
  tool writes through `Run.write_revision`, so the rule has one place and
  D-44 is amended. To sweep:
  what "equal" compares, the content alone or the content and
  `derived_from` (a proposal from request v3 identical to one from v2),
  every revision tool's inputs, and whether the documents a rider is shown
  or answers (request record, plan, report) take the rule at all. A replay
  of every scenario, expecting only fewer versions.
- **Proposed home.** This slice, batch I. Designed in § Design, batch I.
