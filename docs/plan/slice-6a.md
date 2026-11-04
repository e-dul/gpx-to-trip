# Slice 6a — what a day's stop time may contain

**Status: designed, not started. Runs after docs/plan/slice-6.md and before
docs/plan/slice-7.md.** A letter rather than a number because the numbers are
identity and are cited from docs/specification.md, docs/plan/engineering.md and
four other slice files; PLAN.md § Next action carries the order.

## What the slice is for

**A day's stop time has one shape and has to carry three kinds of thing.**

The defect is measured, not anticipated. `evaluate_day` takes a derived budget
or a stated one and not a derived budget plus an addition, so the slice-5 run
adding a 40-minute visit had to pass 98 minutes and the day's schedule block
then read "Stop time was stated by the caller, not derived" for a figure 58
minutes of which the rule derived. Nothing was retyped and no arithmetic is
wrong; what is lost is the provenance D-05 requires an estimate to carry, and
no check sees it because every check recomputes the budget from the plan's own
stops. The function's own docstring records it for whoever edits it.

Three sides of one question, filed in three places on purpose so a later
session meets it whichever way it comes:

- docs/specification.md §6, *What may a day's stop time contain?*
- docs/plan/engineering.md § *What a day's stop time may contain* — a stop at
  the very start or end of a route is a before- or after-ride activity rather
  than a break in the day.
- docs/plan/slice-5.md § *What the run exposed* — the measurement above.

Whichever slice took one had to read all three. This is that slice.

## Why it comes before the rider drives a run

Slice 6 exists to produce more researched visits — two workers, two purposes,
a deep bound for the sights. Slice 7 then puts a rider in the run who can ask
for one. Every such day restates its whole stop budget as stated, so the figure
a reader most wants the derivation of is the figure that loses it, and the
frequency rises with each of the next two slices rather than falling.

It also needs what slice 6 produces. The matching step below weighs what
research established about a candidate, and before the OSM-keyed merge there is
nothing to weigh: a worker's finding joins to a discovered place by name.

And the half of this question that is blocked waits on slice 7 rather than on
this slice — the two-minute stop needs the staged funnel's shallow pass and a
rider to react to it, which is docs/plan/slice-8a.md. The deterministic half
could ship alone, which docs/plan/engineering.md says in those words.

## The tasks

**1. A derived budget takes a named addition and says which part came from
where.** `evaluate_day` gains the third mode it does not have: a `StopPlan`
plus additions, each named, each carrying what placed it. The day's
`stop_budget` assumptions survive — counted hours, counted ascent, the
excluded tail, the rounding — and the addition sits beside them rather than
replacing them. A caller who states a whole budget still overrides, because a
caller who states one has decided; what stops being the only way to add
anything is that override.

**2. A stop with no riding after it is not a break in the day.** The honest
boundary is not a distance but whether any riding follows, which makes it
checkable from the plan's own figures. Where the time goes is the decision: the
candidate shape is a figure of its own beside riding, stops and buffer, because
`max_day_duration_h` is a limit on the day the rider rides. It must not vanish
— an activity outside the ride is still time the rider spends — and it must not
quietly remove the arrival time an opening hour is checked against: the church
closing at 16:30 bounds the visit whether its minutes sit inside the ride or
after it.

A-12 is decided with it rather than after it. The rest rule already excludes
the final hour of riding from the budget it derives, for the same reason a stop
beyond the last metre is not a break; bolting one onto the other would leave
two rules disagreeing about the same edge.

**3. Research becomes a weight component, not reach.** A candidate the workers
established something about should order the candidates within reach and must
not become reachable: admissibility stays on the unweighted cost, the same
argument D-32 already makes for the tag weight — letting a weight buy reach
would make the budget mean something different for a place carrying more of
them. So it is one more component beside `named`, `documented` and
`contactable`, and a researched café three kilometres off-route is still three
kilometres off-route.

**4. One step places a stop against all three criteria.** Position from the
riding time, reach cost in metres, and the weight that now knows what research
established — `min(reach_cost_m / weight)` inside the budget, with the research
component inside the weight. Today the three are in three places: the rule
places a position, `match-stops` resolves it on geometry alone, and a
researched visit is chosen by hand and enters as a stop document. The single
step is what makes the choice inspectable and the arithmetic happen once.

The research plan slice 6 writes is what makes this honest in the other
direction: the derived stop positions exist before research runs, since
`plan_stops` needs only the day's distance, ascent and speed model, all fixed
once the stages are chosen. So a topic can carry the breaks its candidates are
in reach of, and procedure §5's "research a service only where the day turns on
it" becomes a reach test over a measured gap rather than the agent's eye.

**5. Settle where a stop lives, while rewriting it.** Stop matching is 206
lines in `places` and 294 in `day`, on a line the dependency order drew rather
than the concern, and candidate weighting is a concept two consumers need and
neither owns. docs/plan/engineering.md § *Code structure* has the measurement
and the arithmetic of what a split would buy. It goes here because this slice
rewrites those same five hundred lines: settling it while rewriting them is
nearly free, and doing it separately means touching them twice. The larger
question — whether `places` is one module or three — is not this slice's and
waits for the window between slices 8 and 9.

**6. Run the slice**, same day, same request, same track.

## Done when, all observable in the closed run

- **A day with a researched visit carries both the derivation and the
  addition.** The plan shows A-12's counted hours and ascent, the derived
  total, and the visit as a named addition with what placed it — and a reader
  can see which minutes came from the rule without opening an earlier schedule
  response.
- **A stop with no riding after it is outside the riding day's budget**, is
  still counted as time the rider spends, and the arrival time its opening
  hours were checked against is unchanged.
- **One call places every stop**, and the plan records the cost, the weight and
  the weight's components for each — including the research component, so a
  stop taken because research established something says so.
- **A researched place did not buy reach.** Demonstrable from a case in the
  run, or stated as not exercised on this route, which is a real answer.
- `validate-plan` exits `0`, the run closes `complete`, and
  docs/specification.md §6's *What may a day's stop time contain?* is answered
  with a `D-` entry rather than still open.

## Deliberately not in this slice

- **The two-minute cheap stop and the staged research funnel** —
  docs/plan/slice-8a.md. Its stage 4 is a rider reacting to a narrowed set,
  which waits on slice 7, and its two thresholds are figures fitted to one
  route, which waits on slice 8.
- **Tuning the reach budget, the cost weights or the candidate weights.** This
  slice adds a component and a mode; what the figures should be is slice 8's
  question, and tuning them on the one route they were fitted to would encode
  that fit twice.
- **Whether `places` is one module or three.** The window for that is between
  slices 8 and 9.
- Multi-day and `propose-stages`, still blocked on detour costing.
- Daylight, `render-report`, and the audit pass.

## What it hands the slices after it

docs/plan/slice-7.md gets a day whose figures keep their provenance when the
rider asks for a visit mid-run, which is the first run where someone can.
docs/plan/slice-8a.md gets the cost threshold and the weight it selects cheap
stops with, as one step rather than three.
