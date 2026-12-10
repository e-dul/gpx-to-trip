# Procedure — Stages

A topic of the trip-planning procedure; [index.md](index.md) holds what every step
needs and the table of steps.

## 4. Propose stages

- **Takes:** the elevation profile (§2); the candidates, gaps, density and
  derived views of the discovery pass in use (§3); the stop candidates and
  unresolved constraints (§3.1); the limits and preferences; and the day count
  where the request fixed one.
- **Gives:** several complete variants — a candidate set per variant, which is
  what §7 and §8 call them — ordered by code, those meeting every hard limit
  first.
  Each variant covers the whole route and carries, per day: the stage boundary,
  the day's distance, ascent and riding time, an overnight area at its end, and
  the day's stops, each one a place where a place is established and an area
  where none is. One variant is area-based throughout, so there is something to
  refine with the rider when no set of named places is worth committing to. The
  reason is recorded with any boundary that misses a preferred distance, short
  for terrain or long for want of a nearer overnight area, and a day that is provisional because a constraint could not be
  placed names that constraint.
- **Code owns:** the permitted day counts, derived from the route's length and
  climbing against the limits and the placed constraints; enumerating the variants those day counts and the distinct
  overnight options allow; each candidate day's load; placing the day's stops
  within a variant, against the position, the cost of reaching a place and what
  the candidate is worth; and checking every variant against the recorded
  limits — every variant returned with its violations and their figures, those
  meeting every hard limit first, and the conflict stated when none does.
- **Agent owns:** the choice of the variant planning continues with, recorded
  with its reason and with what each other variant gives up (D-59); the
  buffer where the rider states none, one figure for the whole trip, recorded
  once in the trip's pacing (D-94, D-74): the project's default, read from the
  proposal, unless the agent has a reason of its own, said with it; and
  stated in the first proposal as the rider's to change (D-60);
  the trade of distance against climbing on a particular boundary and the reason
  recorded with it; which candidate becomes the proposed overnight area; what
  the profile's shape means for these variants — where the climbing sits, which
  stretches are flat, which day falls short of the preferred distance because of
  it; and whether a conflict has to go to the user rather than be planned
  around.
- **Not settled here:** a hard limit is never relaxed to make a variant work —
  a variant that breaks one is returned flagged, not adjusted;
  the choice between variants is not put to the user at this point; no variant
  establishes that accommodation exists; and a straight-line offset is never
  reported as a detour cost — where the cost of reaching an off-route place is
  not derived, it is unknown, and the variant says so rather than dropping the
  place or pricing it.
- **Done when:** more than one complete variant covers the whole route, each
  with its days' distance, ascent and riding time and each day's stops or areas,
  ordered by code, and one of them area-based throughout.
  Every variant that breaks a hard limit carries the limit and the figure that
  breaks it. Where no variant meets every hard limit, the conflict went to the
  user with those variants as its figures, and no plan was built on a violating
  variant without the user's decision recorded as a new request version. The
  permitted day counts are derived from the route and the limits. Every boundary
  that misses a preferred distance by more than the route table's bin, short or
  long, carries its reason recorded with it. No variant assumes a position for a constraint §3.1 left unresolved, and
  the days that are provisional for that reason name the constraint. The
  variants not chosen survive the step, and the chosen one is recorded with
  its reason before §5 or §6 reads it.

A variant carries its days' stops because the stops are part of what makes one
variant better than another: a boundary reaching a village with food is not the
same proposal as one reaching a shelter with none, and comparing the two on
distance and ascent alone hides it. So every stop is first placed here, over
each variant (D-40, D-58).

**The division with §6.** This step owns everything that sets a day's load:
the boundaries, each day's riding, its stop budget and the rider's own
additions, and the first placement of every stop (D-57, D-58). §6 owns where
the day's time is spent among the places in reach, never how much of it there
is, or where a day ends. A different pace, a stated stop pattern or a visit
longer than its break is the rider's, arrives as a new request version, and is
proposed again here (D-60).

An area is a complete answer, not a fallback for a failed one. Where no single
place has been established, a stretch with food, water, somewhere to sleep or a
concentration of things to see is what the day is honestly planned against, and
the area-based variant exists so that a plan at that granularity is a
proposition to refine rather than a plan that is missing something.

Where no variant meets every hard limit, take the conflict to the user with the
variants that come closest — a two-kilometre miss and a three-hundred-metre one
ask different questions — and do not build a plan around it: a variant that
breaks a limit is evidence for the user's decision, not a plan.

This is also where the elevation profile is read for what it means rather than
what it measures. A claim about the profile is made against specific
boundaries — this day is short because the climbing sits in its second half —
so that it can be checked against the set it describes instead of standing as
an impression formed before any day existed. Distance alone does not set the
day's load (R-07).

The variants not chosen are not a question put to the user: they are the
alternatives §7 and §8 reach for when the chosen one does not hold, and those
to reconsider when the user supplies new input. A rejected set is part of the
proposal, not a working note — R-04 requires the alternatives and their
trade-offs to reach the overnight suggestion.

A locked decision with a position binds every variant: a locked stage end is a
boundary each keeps, and a mandatory stop falls inside the day whose span
contains it, with its visit time in that day's budget (§6). A plan that quietly
ignores a lock is worse than one that reports it unplaced.

An overnight-area suggestion does not establish accommodation availability.
R-04 says what such a suggestion contains.
