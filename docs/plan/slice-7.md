# Slice 7 — a second route, and the rider driving

**Status: designed, not started. Needs one input only this project's owner can
supply.**

Every figure in this project was fitted to one 64.7 km track, and every run so
far was an agent walking a procedure with the rider reviewing afterwards. This
slice changes both at once, because each is cheap and neither has been done.

## What the slice is for

**Nothing yet distinguishes a rule from a property of Bardo–Świdnica.**

Slice 4 said it plainly about its own acceptance: the judgement was the
rider's, against their own knowledge of this route, and "it is not a method, it
does not scale past one route". The same is true of the constants. They were
each measured, honestly, on one route — which is exactly the condition under
which a measurement and a coincidence look identical.

**And the skill has never been used, only walked.** procedure § *Reading user
input* says words arrive at three points — in the request, as answers to
questions asked while planning, and as corrections after a plan exists — and
that the interpretation is the agent's work, stated back in terms the user can
correct. No run has exercised the second of those three. Every request so far
was a complete file written before the run began.

## What it tests, named so the slice cannot quietly pass

Each of these is a figure or rule whose evidence is one route. The slice's
value is the list shrinking, whichever way each entry goes.

- **`DEFAULT_QUERY_BUDGET = 304`** — set from water's proven chunk on this
  route, as [overpass.py:60](../../src/gpx_to_trip/overpass.py#L60) records.
  A route of a different shape bounds a request differently.
- **The reach budget's weights** — `0.2` on along-route distance and `2 ×`
  on offset, fitted in slice 5 to three cases on this route.
- **A-16's factor of 2 and the background it is measured against.** Slice 4
  found factors of 2, 3 and 4 return the identical pair of windows, and
  recorded the honest caveat: "this route does not discriminate between that
  rule and the absolute `≥ 40`. Both pick the same two centres." A second
  route is the cheapest thing that can.
- **The `rest` extent, and "do not narrow".** Justified by 315 benches of 498
  and a longest gap of 8.6 km, both this route's numbers.
- **`DEFAULT_GAP_WARNING_KM = 30.0`** against a route whose dry stretch
  happened to be 43.7 km.
- **A-12's stop budget** — ten minutes per hour ridden plus five per 200 m
  climbed. No ride data supports or contradicts it (docs/specification.md §6),
  and one route's terrain cannot.
- **`PROFILE_PLACES_BIN_KM = 15.0`** and the 1 km row width, chosen because
  this route's clusters are visible at 1 km and hidden at 15.

## The tasks

**1. A second single-day track, public-safe, in an area the rider knows.** The
knowing is not optional: it is what caught slice 3's three query faults when no
check could, and it is the only acceptance this project has until slice 8. It
goes in `example/` beside `single-day.gpx`, with its own request file. Choose a
route that differs in a way the list above would feel — flatter or steeper,
sparser or denser, a different country if the tagging culture differs.

**2. Plan it, without reading the first route's figures across.** Same
commands, same procedure, nothing new built. The discovery pass runs live,
because the cache holds only the first track.

**3. The rider drives §1 and §3, conversationally.** An incomplete request, so
the agent has to ask; a constraint supplied mid-run rather than in the file; at
least one ambiguous phrase the agent has to state its reading of. This is the
path procedure § *Reading user input* describes and no run has walked.

**4. Record, per entry in the list above, whether the figure held.** In the
run's notes as `lesson` notes, then promoted into the slice's own § *What the
second route taught* — because the run directory is not tracked and this is
the slice's entire output.

**5. One correction after the plan exists**, which is milestone 5's correction
clause exercised on a route the plan was not tuned for.

## Done when, all observable in the closed run

- **A second track and request are in `example/`**, and a run over them closed
  `complete` with `validate-plan` at exit 0.
- **Every entry in the list above has a verdict** — held, or did not hold with
  the figure the second route gives instead, or not exercised because this
  route could not discriminate either. The third is a real answer and has to be
  said rather than omitted.
- **At least one constraint reached the plan from the conversation**, not from
  the request file, and the run record shows how it got there and that a check
  read it. If it cannot, that is this slice's finding and it is
  docs/specification.md §6's open question about post-request input made
  concrete.
- **At least one ambiguous phrase was stated back** in terms the rider could
  correct, and the statement is in the run.
- **Where the two routes disagree, the plan says which figure it used and
  why** — a constant that changed between routes without anything recording it
  is the fault this slice exists to find.

## Deliberately not in this slice

- **Fixing what the list exposes.** The slice measures; a figure that turns out
  to be route-specific becomes a lesson and a `D-` entry, and whoever changes
  it owns the next slice. Fixing on discovery would mean tuning two routes'
  worth of constants in a run whose job is to find them.
- **A third route, or any suite.** Milestone 5's instruction against designing
  a large evaluation suite before the workflow works still stands; the suite is
  slice 8's question.
- Multi-day, still blocked on detour costing.
- A formal statement of what a good plan contains — that is slice 8.
- **Isolating a run from the ones before it.** D-06d forbids reading another
  run's output, and nothing enforces it. Building that habit is not this
  slice's work: every run until the rider drives one was an agent walking one
  procedure over one track, where the earlier answer and the current one are
  the same answer and there is no judgement to protect. It starts to matter
  where this slice ends — a rider's answers mid-run are the first input a
  previous run could not have supplied.

## What it hands slice 8

The list above, with a verdict each. A benchmark cannot tell a rule from a
coincidence without it, which is why it comes after this slice and not before.

## The dependency this slice cannot resolve by itself

The second track. It has to be public-safe, since the repository is
future-public and AGENTS.md § Repository hygiene forbids private GPX, and it
has to be somewhere the rider can judge the answers. Nobody else can pick it.
