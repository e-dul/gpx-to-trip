# Slice 9d — the open findings of slice 8e and its closing runs

**Status: in progress** (owner, 2026-11-30): batches A (0.35.1), B
(0.35.2) and C (0.35.3) built and committed; D to F designed, their
review's open items in § Design, round 2; D decided in § Design, round 3
(2026-12-01), S-1 (b) and S-2 strict after its sweep; E decided in §
Design, round 4; F in round 4 and § Sweep, batch F (F-1 to F-3, Q-F1 to
Q-F4). D, E and F designed; to build F, then D, then E. G moved to V2. Renamed from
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

### Rules

| Batch | Entries | The decision they share |
|---|---|---|
| **D. Opening hours at arrival** | 4, 34 | when and against what a stop's mapped hours are read: D-86's accepted approximation, and the calendar's source |
| **E. The buffer and the room** | 17, 35 | what of the day's time the rider owns (D-60, D-68); after A |
| **F. Meals** | 13, 27 | A-12's meal interval and D-85's fold across a re-plan |
| **G. Stale inputs** | 31 | moved to V2 (owner, 2026-11-30, § Design, round 1) |

*Done when*, for each: the rule in a sentence, swept over its inputs and
replayed on the recorded runs its entries name, decided by the owner; then
built, replayed again, and its as-built record written.

### Closing runs (owner, 2026-11-30)

Once, at the slice's end, after the last batch: the worker benchmark's live
trials (testing § 7: `sights-constant` and `services-constant`, read for
`refused_calls`, `refused` and the `brief` digest), then a smoke run
(testing § 13). They show what no replay can: whether a worker still tries
a read the brief no longer points to (19), and the day's end and the buffer
as a rider is told them (18). No batch runs them on its own.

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

## Appendix: to sync into other slices

Moved (owner, 2026-12-01), each under its destination's § *From slice 9d
(2026-12-01)* by its title:

- round 4, item 16 → slice-9b.md, *A candidate the prefetch already
  settles still takes research*;
- round 4, item 10 → slice-10.md, *One buffer for every day*;
- round 4, item 12's V2 → docs/plan/future.md § *What a day's stop time may
  contain*, *A stop serving several needs*.

## As built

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
