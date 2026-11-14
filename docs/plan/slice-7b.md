# Slice 7b — a break's position read against what is near it

**Status: built 2026-11-14 (D-65, package 0.3.0); the closing run is left.**
Proposed 2026-11-06 by the project owner; split 2026-11-09; refreshed
2026-11-14 after slice 7e built most of what it first asked for. PLAN.md
§ Slice order carries the sequence; the letter is identity, not sequence.

The design note is docs/plan/engineering.md § *A break's position and what is
near it*, and is not restated here. This file holds why it is a slice, what is
already built, what is left, and how a run shows it done.

## What it is for

**A rule-placed break takes the best place in reach of its riding-time mark,
and nothing compares that mark with a better stretch a little way off.** The
mark comes from riding time alone (A-12); placement (D-40) then chooses among
the places within D-31's reach budget of it. Where the mark lands in a desert
for the break's kind, the break becomes whatever is there.

The measurement, from the route-bins table of `example/single-day.gpx`: at the
16 km/h default the 2.0 h meal mark fell at km 23.26, inside km 22–24, which
holds 6 of the route's 113 food candidates over two flat, descending
kilometres; at the rider's stated 20 km/h (pass 1) it fell at km 27.08, in a
four-kilometre stretch (km 24–28) holding none, and the meal became a
convenience shop. The cluster was 3.6 km back along a descent, and the data
that says so was in the run.

It recurs. Slice 7e's run 2 (18 km/h) and closing run (17 km/h) both put the
meal break at the Dino supermarket at km 34–36; in the closing run it went away
only because the rider named their own lunch (D-63).

## What slice 7e already built, so this slice does not

- **Terrain beside the mark**: every rule-placed stop carries its `criterion` —
  the mark, the stretch's climbing, its steepest leg, and that terrain did not
  place it (D-33).
- **Density where a day is decided**: each variant day lists the D-27 windows
  it passes with their `peak_ratio` (D-58), and the area-based variant offers a
  break as a stretch with its options.
- **What a candidate is worth**: one weight from its tags, the run's research
  and its mapped hours at arrival (D-32, D-40).
- **Several readings without overwriting**: every tool document is numbered or
  versioned (D-43, D-44).
- **Day spans**: a variant states its boundaries (D-57), so a reading is per day.

## What is left

One reading and one action, both at the break:

- **The reading.** For each rule-placed break, the best stretch for its kind
  within a stated reach of the mark — its counts by category from the route
  table, its distance along the route, and what moving there costs in riding
  minutes at the trip's pace — beside the place the break took. Reported, never
  applied.
- **The action.** The agent may move a break to that stretch in §6, with the
  reason recorded, and the day is recomputed. D-31 stands: no rule moves a
  break; procedure §6 lets the agent.

## Design questions

All decided by the owner on 2026-11-14. **7b runs next** (owner, 2026-11-14), before
7f and slice 8.

1. **Report or score?** **Decided (owner, 2026-11-14): report.** D-23 keeps the table's
   dimensions separate, and a score would be a constant fitted to one route —
   docs/plan/slice-8.md's question. The reading names the better stretch and
   its cost; the agent judges.
2. **Who moves the break, and how?** **Decided (owner, 2026-11-14): the agent, through a third
   `adjust-variant` action beside `decline` and `settle`* — `move`, naming the
   break and the kilometre, recomputed by the same placement step (D-40), the
   day's budget unchanged (D-60). A move that pushes the day past a hard limit
   is reported, as any adjustment is.
3. **What reach does the reading search, and how far may a move go?**
   **Decided (owner, 2026-11-14): A-18's stretch, ±15 riding minutes** — the
   figure the area-based variant already uses, so no new constant enters. A
   move further than that changes where the day's time goes and is a request
   change, not an adjustment.
4. **Does a move shift the breaks after it?** **Decided for now (owner,
   2026-11-14; to be revisited): no.** The later breaks keep their riding-time
   marks and only the arrivals after the moved break are recomputed; resetting
   the riding clock at a stop is the alternative D-63 rejected.
5. **Does the rider's priority reach the reading?** docs/plan/engineering.md
   § *A meal break does not read the request's priority* is the same decision
   point. **Decided (owner, 2026-11-14): yes, here** — `interest_categories` orders the stretches
   the reading names and never excludes one (D-53). The kind term in the weight
   stays with docs/plan/slice-8.md, which fits it on a second route.
6. **Which variants carry the break reading?** **Decided (owner,
   2026-11-14): the named variants only.** The area-based variant already
   offers each break as a stretch with its options.
7. **A rider's stop: does the place serve the stop's purpose?** **Decided
   (owner, 2026-11-14).** A rider's line names a place *and* a
   purpose — "lunch close to Bielawa Lake" is a lake (`natural`) for a meal —
   and nothing checks that the one serves the other. *Recommended:* where the
   stop's kind targets categories the named place is not in (D-25's targets),
   the stop records the places that do serve the purpose within reach of the
   named place — names, kinds, distance, mapped hours read at arrival — and
   the agent asks the rider whether to pick one. Never a stretch elsewhere on
   the route: the rider chose where; this only fills in what is there. A pick
   completes the request (procedure, *Reading user input*) and lands as a
   stop-candidates revision naming the chosen place, the rider's minutes
   kept. A rider-named place that already serves the purpose — a restaurant
   for lunch — adds nothing.

## Progress

- [x] **The break reading** — `stops.break_reading`, on every rule-placed break
      of a named variant as a `StopAlternative` with a `span`, the rider's
      `interest_categories` first. Done 2026-11-14; a `StopNearby` type built
      first was dropped the same day for the existing `StopAlternative`
      (owner).
- [x] **The rider's stop read against its purpose** — `stops.purpose_reading`
      — the places serving the stop's kind within reach of the named place, as
      its alternatives. Done 2026-11-14.
- [x] **The move** — `adjust-variant`'s `move`, refused outside the day
      (`move_outside_the_day`) or beyond A-18's 15 riding minutes
      (`move_beyond_stretch`); later breaks keep their marks. Done 2026-11-14.
- [x] **The response** — `propose-stages` and `adjust-variant` list the
      readings to act on (`readings`). Done 2026-11-14.
- [x] **The layers** — D-65; D-25 and D-60 amended; procedure 1.4v §6; SKILL
      steps 4 and 6; package 0.3.0. Done 2026-11-14.
- [x] **Tests** — `tests/test_stages.py` § *a break's position read against
      what is near it* (the better kilometre, no reading on the area variant,
      priority ordering, the move at its own minutes with later arrivals kept,
      both refusals, the action's fields) and `tests/test_stops.py` § *a
      rider's stop* (a lake for lunch lists what serves it; a restaurant adds
      nothing). Done 2026-11-14.
- [ ] **The closing run**, as § Done when states.

## Deliberately not in this slice

- A rule that moves a break (D-31).
- The kind component in `candidate_weight` — docs/plan/slice-8.md § What it
  tests.
- `rank-candidates`; the selection rule stays open (docs/plan/engineering.md
  § *Systematic candidate selection*).
- Any new query: everything it reads is written by §2 and §3.

## Done when, observable in a closed run

- A run over `example/single-day.gpx` from pass 1's request
  (`example/single-day-tests/scenario-1.json`, the rider's 20 km/h as
  `rider.avg_speed_kmh`): the meal break's reading names the km 22–24 cluster against the
  km 24–28 desert, with the counts and the cost of moving.
- The agent's decision on it is recorded with its reason, and **the rider's
  meal is at a food place or the plan says why not** — the request-level
  outcome PLAN.md § Planning the next slice requires.
- The same reading at a second pace setting is a second numbered document; the
  first is not overwritten.
- `validate-plan` exits 0 and the run closes `complete`.
