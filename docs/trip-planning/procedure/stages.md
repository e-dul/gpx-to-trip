# Procedure — Stages

A topic of the trip-planning procedure; [index.md](index.md) holds what every step
needs and the table of steps.

## 4. Propose stages

- **Takes:** the elevation profile (§2); the candidates, gaps, density and
  derived views of the discovery pass in use (§3); the stop candidates and
  unresolved constraints (§3.1); the limits and preferences; and the day count
  where the request fixed one.
- **Gives:** several complete variants — a candidate set per variant, which is
  what §7 and §8 call them — ordered best first with the reason for that order.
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
- **Agent owns:** the order and the recommendation, with the reason for both,
  and the choice of the variant planning continues with, recorded with its
  reason and with what each other variant gives up (D-59);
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
  ordered with the reason for the order, and one of them area-based throughout.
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
distance and ascent alone hides it. So the placement that decides a stop's
position, what reaching a place costs and what the candidate is worth happens
here, over each variant. §6 then takes the chosen variant and adjusts where a
day's time is spent rather than placing every stop for the first time. What
would change a day's load — a different pace, a stated stop pattern, a visit
longer than its break — is the rider's, arrives as a new request version, and
is proposed again here (D-60).

An area is a complete answer, not a fallback for a failed one. Where no single
place has been established, a stretch with food, water, somewhere to sleep or a
concentration of things to see is what the day is honestly planned against, and
the area-based variant exists so that a plan at that granularity is a
proposition to refine rather than a plan that is missing something.

**The division with §6.** This step owns everything that sets a day's load:
the boundaries, each day's riding, its stop budget and the rider's own
additions, and the first placement of every stop (D-40, D-57, D-58). §6 owns
where the day's time is spent among the places in reach — a place declined, a
break settled to another — and never how much of it there is, or where a day
ends. A different split is another variant, chosen again, or a new request and
a new proposal.

How many days the route needs is derived, not judged: the length and climbing
against the hard limits give the permitted counts, the preferred distance gives
the natural one, and a locked boundary or a placed mandatory stop can force a
particular span. Where the request fixes the day count, that count is a
constraint and the variants say whether it is satisfiable. Where no variant
meets every hard limit, take the conflict to the user with the variants that
come closest — a two-kilometre miss and a three-hundred-metre one ask different
questions — and do not build a plan around it: a variant that breaks a limit is
evidence for the user's decision, not a plan.

Produce more than one complete set of stage boundaries, not a single answer.
How many follows from the same derivation — the permitted day counts and the
distinct overnight options they allow — rather than from a preference for a
number of alternatives. Each set covers the whole route and is assessable
against the others side by side: its days' distance, ascent, and riding time,
which service gaps it leaves inside a day, and what it gives up.

This is also where the elevation profile is read for what it means rather than
what it measures. A claim about the profile is made against specific
boundaries — this day is short because the climbing sits in its second half —
so that it can be checked against the set it describes instead of standing as
an impression formed before any day existed.

Planning continues with the first set. The others are not a question put to the
user and do not wait for a choice: they are the alternatives §7 and §8 reach
for when the first set does not hold, and the alternatives to reconsider when
the user supplies new input. A rejected set is part of the proposal, not a
working note — R-04 requires the alternatives and their trade-offs to reach
the overnight suggestion, so they have to survive
this step.

Consider distance, ascent, riding time, stops, and the total daily budget
together. Distance alone does not set the day's load: undershoot a preferred
distance where the profile shows the climbing to pay for it, overshoot it where
no overnight area sits nearer the target, and record the reason with the
boundary either way (R-07). A hard limit binds either way.

Include the effects of detours.

Preserve fixed locations and locked decisions. Never silently relax a hard
constraint. A locked decision with a position binds every candidate set: a
locked stage end is a boundary each set keeps, and a mandatory stop falls
inside the day whose span contains it, with its visit time in that day's budget
(§6). Where a constraint stayed unresolved in §3.1, no variant may assume a position
for it. Say which days are provisional for that reason, and name the constraint
the plan could not place; a plan that quietly ignores a lock is worse than one
that reports it unplaced.

An overnight-area suggestion does not establish accommodation availability.
R-04 says what such a suggestion contains.
