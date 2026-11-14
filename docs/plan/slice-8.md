# Slice 8 — a second route, and the constants fitted to one

**Status: designed, not started. Needs one input only this project's owner can
supply.** Split out of the former slice 7, whose other half was closed
on 2026-11-11 into slice 7e (docs/plan/history.md) and D-42.

Every figure in this project was fitted to one 64.7 km track.

## What the slice is for

**Nothing yet distinguishes a rule from a property of Bardo–Świdnica.**

Slice 4 said it plainly about its own acceptance: the judgement was the
rider's, against their own knowledge of this route, and "it is not a method,
it does not scale past one route". The same is true of the constants. They
were each measured, honestly, on one route — which is exactly the condition
under which a measurement and a coincidence look identical.

## What it tests, named so the slice cannot quietly pass

Each of these is a figure or rule whose evidence is one route. The slice's
value is the list shrinking, whichever way each entry goes.

**Complete this list before choosing the route, against the constants
themselves rather than against memory.** There are 71 module-level constants in
`src/gpx_to_trip/`, 49 of them carrying their own provenance in a comment above
the line, and a figure nobody noticed cannot get a verdict. That is an hour's
reading, not a register: slice 7a (docs/plan/history.md) task 4 proposed one, and it was
dropped on 2026-11-09 because this list is it and a table would be a third copy
of a sentence already written at the constant and, for A-12, A-16 and A-17, in
docs/specification.md as well.

- **`DEFAULT_QUERY_BUDGET = 304`** — set from water's proven chunk on this
  route, as [overpass.py:60](../../src/gpx_to_trip/overpass.py#L60) records.
  A route of a different shape bounds a request differently.
- **The reach budget's weights** — `0.2` on along-route distance and `2 ×`
  on offset, fitted in slice 5 to three cases on this route.
- **The kind of place a candidate is, which `candidate_weight` has no term
  for.** Assigned here on 2026-11-06, and it is the one entry in this list
  that **adds** a component rather than judging one. The reason it is here:
  slice 7b (docs/plan/history.md) refuses it as belonging with the placement weights,
  and this is the slice that holds them. `places.candidate_weight` has seven
  components — `roofed`, `seating`, `named`, `documented`, `contactable`,
  `researched`, `shut_on_arrival` — and none is what the place *is*, so the
  `abc` shop that became pass 1's meal scored 1.5 on `named` alone, exactly
  what a petrol station scored and exactly what a restaurant with no mapped
  bench would have scored. A second route is where a kind component can be
  fitted without encoding this route twice, and narrowing `--target
  meal=food,supplies` to `food` is not the fix: with nothing then in reach the
  meal reverts to a bare position, which is worse.
  pass 1 (docs/plan/history.md) § *A shop and a restaurant are worth the same to a meal
  stop*.
- **A-16's factor of 2 and the background it is measured against.** Slice 4
  found factors of 2, 3 and 4 return the identical pair of windows, and
  recorded the honest caveat: "this route does not discriminate between that
  rule and the absolute `≥ 40`. Both pick the same two centres." A second
  route is the cheapest thing that can. Since slice 7e (docs/plan/history.md) task 9
  every window carries `peak_ratio`, the highest factor it survives, so the
  verdict is read off one run against the map rather than by re-running at
  several factors. Two questions go with it: whether the windows' score should
  carry weights, and whether windows across categories should combine (no
  need demonstrated yet).
- **A-18's ±15 riding minutes** — how far an area-based break's stretch runs
  either side of its derived mark (slice 7e (docs/plan/history.md) task 9), set at a
  quarter of A-12's hour between breaks so neighbouring stretches never share
  a candidate. Whether the options it offers are ones
  a rider would choose between is a question for the map.
- **A duration-balanced strategy — open, not decided (owner, 2026-11-13).**
  `preferred` and `balanced` aim at distances, so a rider's two-hour visit
  moves no boundary; it only loads its day. A strategy aiming at equal riding
  days in hours — riding, stops and the rider's additions — would shorten the
  day holding a visit by itself, a candidate steering the split through
  figures rather than a new input (slice 7e (docs/plan/history.md) task 15). Whether it
  earns a place beside the four is for a second route to show.
- **The `rest` extent, and "do not narrow".** Justified by 315 benches of 498
  and a longest gap of 8.6 km, both this route's numbers.
- **`DEFAULT_GAP_WARNING_KM = 30.0`** against a route whose dry stretch
  happened to be 43.7 km.
- **A-12's stop budget** — ten minutes per hour ridden plus five per 200 m
  climbed. No ride data supports or contradicts it (docs/specification.md §6),
  and one route's terrain cannot.
- **`PROFILE_PLACES_BIN_KM = 15.0`** and the 1 km row width, chosen because
  this route's clusters are visible at 1 km and hidden at 15.
- **`DEFAULT_BUFFER_H = 0.75`** — a day's contingency, flat whatever the day's
  length, with no ride behind it. Run 1 of slice 7e ended about three buffers
  short of its deadline. Whether the buffer should be flat at all is
  docs/plan/engineering.md § *A day well inside its deadline, and a buffer
  that speaks when it matters*.
- **A-17's research cap of 40 retrievals.** A guard set against one route's
  one run, which spent 21. A denser route with more candidates worth
  shortlisting is the first thing that can say whether the figure bounds
  anything real.

## The tasks

**1. A second single-day track, public-safe, in an area the rider knows.** The
knowing is not optional: it is what caught slice 3's three query faults when
no check could, and it is the only acceptance this project has until slice 9.
It goes in `example/` beside `single-day.gpx`, with its own request file.
Choose a route that differs in a way the list above would feel — flatter or
steeper, sparser or denser, a different country if the tagging culture
differs.

**2. Plan it, without reading the first route's figures across.** Same
commands, same procedure, nothing new built. The discovery pass runs live,
because the cache holds only the first track.

**3. The rider drives it**, using what slice 7e (docs/plan/history.md) and D-42 built:
an incomplete request, a constraint supplied mid-run, a scope the rider
narrows — and **one correction after the plan exists** (procedure §10, R-06),
which no run has exercised: a new plan version against an amended request,
with every accepted decision preserved, including the ones that arrived
mid-run. On an unfamiliar
route this is no longer only an exercise of the input path — it is how the
rider's knowledge of the area reaches a run whose figures nothing else
validates.

A check that a newer request version keeps every lock of the one before it,
or names the lock the rider released, lands here (from slice 7e (docs/plan/history.md)).

**4. Record, per entry in the list above, whether the figure held.** In the
run's notes as `lesson` notes, then promoted into this slice's own § *What the
second route taught* — because the run directory is not tracked and this is
the slice's entire output.

## Done when, all observable in the closed run

- **A second track and request are in `example/`**, and a run over them closed
  `complete` with `validate-plan` at exit 0.
- **Every entry in the list above has a verdict** — held, or did not hold with
  the figure the second route gives instead, or not exercised because this
  route could not discriminate either. The third is a real answer and has to
  be said rather than omitted.
- **Where the two routes disagree, the plan says which figure it used and
  why** — a constant that changed between routes without anything recording it
  is the fault this slice exists to find.
- **The rider's own knowledge of the area is in the run as findings**, not
  only in their reading of the report afterwards.

## Deliberately not in this slice

- **Fixing what the list exposes.** The slice measures; a figure that turns
  out to be route-specific becomes a lesson and a `D-` entry, and whoever
  changes it owns the next slice. Fixing on discovery would mean tuning two
  routes' worth of constants in a run whose job is to find them.
- **A third route, or any suite.** Milestone 5's instruction against designing
  a large evaluation suite before the workflow works still stands; the suite
  is slice 9's question.
- Multi-day beyond what slice 7e (docs/plan/history.md)'s variants state. Detour costing
  no longer blocks it (D-49); docs/plan/engineering.md § *Multi-day: what to settle
  before it is built* is to be read before it starts.
- A formal statement of what a good plan contains — that is slice 9.

## What it hands slice 9

The list above, with a verdict each. A benchmark cannot tell a rule from a
coincidence without it, which is why it comes after this slice and not before.

## The dependency this slice cannot resolve by itself

The second track. It has to be public-safe, since the repository is
future-public and AGENTS.md § Repository hygiene forbids private GPX, and it
has to be somewhere the rider can judge the answers. Nobody else can pick it.
