# Slice 8b — the categories discovery does not query, and the settlement as a decision's unit

**Status: proposed, not designed; split 2026-11-09.** Runs after
docs/plan/slice-8.md and docs/plan/slice-8a.md.

**The split, and what it leaves here.** The natural-feature categories moved to
docs/plan/slice-7d.md task 13 — a tag filter with no rider text sent anywhere,
the cheapest finding in either pass, and the one that made a day `provisional`,
so it is not waiting behind a second route. **The settlement as a decision's
unit became load-bearing** with the procedure's 1.2v revision, which proposes a
variant that is area-based throughout: an area-based variant with no settlement
names produces kilometre marks for a whole trip. That half is
docs/plan/slice-7e.md task 20, decided there or deferred explicitly. What
remains this slice's own is the settlement **category** — the query, the
membership radius and the design questions below — because the radius is a
constant fitted to one track and docs/plan/slice-8.md is where a second route
judges one. A letter rather than a number for the reason the other
letters carry: the numbers are identity and are cited across the specification,
docs/plan/engineering.md and the other slice files; PLAN.md § Next action
carries the state; § Slice order carries the sequence.

**This was slice 6b and was moved, on the project owner's decision, because it
is not critical.** The one thing that made it run before docs/plan/slice-7.md
was that the single placement step and the hours weight would otherwise be
written twice — and both are now built, in D-40, so that reason is spent.
Nothing else depended on it: slice 7 puts a rider in a run and needs no
settlement to do it, and this slice's premise rests on the project owner's
reading rather than on anything a run measured, which PLAN.md § Planning the
next slice makes the weaker kind of candidate.

Moving it past docs/plan/slice-8.md also answers the one objection its own
design note raised. The settlement work introduces a membership radius, and a
constant fitted to one track is exactly what slice 8 exists to test; arriving
after it means the radius is chosen with a second route in hand instead of
being fitted to the first and then re-examined.

This file is a placeholder with a premise, not a brief. A slice's file is
written as the work starts and records what the slice turned out to be; what is
here is the proposal and the questions a design step has to answer. The detail
is under *A settlement is a category, and may be the unit a decision is stated
in* in docs/plan/engineering.md, which this file deliberately does not restate.

## What the slice is for

**OpenStreetMap maps `place=city|town|village|hamlet` and nothing in this
project queries it, while two documents assume it does.** `places`'s own
docstring and docs/specification.md §3 both say the discovery pass locates
settlements; `CATEGORIES` (src/gpx_to_trip/places.py:53) has `overnight`,
`water`, `food`, `supplies`, `attraction`, `rest` and `toilets`. A settlement
is inferred from the density of the other categories' candidates (D-27) and
never found.

**The settlement is not the only category missing, and this slice took the
others on 2026-11-06**, moved here from docs/plan/slice-7a.md's proposition
list because they are the same work: a tag filter added to `CATEGORIES`, with
no rider text sent anywhere, so nothing about D-18 or D-19 is touched.

- **A natural feature — `natural=water`, `landuse=reservoir`, `natural=peak`,
  `natural=beach`. Moved to docs/plan/slice-7d.md task 13 on 2026-11-09**; the
  finding stays stated here. docs/plan/pass-2.md § *A rider-named natural
  feature cannot be positioned at all*: the request said "next stop lake in Bielawa
  ~20min", discovery retrieved no water body anywhere on the route, and the
  only object that could be placed at that reservoir was a campsite 15 m off
  the track which established nothing about it. **Day 1 was `provisional` on
  exactly this.** It is the cheapest finding in either pass and the only one
  that made a day provisional — which is why it went to the alignment slice
  rather than staying first among the categories here.
- **`toilets`, which is defined and has never been queried by any run.** Seven
  categories exist and pass 2 searched five; a six-and-a-half-hour day with two
  town walks and a 43.7 km stretch holding no mapped tap never asked for it.
  The owner deferred it on 2026-11-06 as not needed — recorded at
  docs/plan/pass-2.md § *`toilets` is defined and no run has ever queried it* —
  so it is named here as the one category this slice deliberately leaves alone,
  not as work. If that changes, this is where it lands, and the skill's §3
  category list is the thing to change rather than `CATEGORIES`.

**And a decision may read better over a settlement than over one place inside
it.** *Srebrna Góra — three mapped food options, X, Y and Z* rather than a meal
stop committed to one café; *Bielawa* rather than km 41.2; a mapped `place=town`
naming the overnight area D-27's density already selected. Whether the category
and the unit are one slice or two is a design question, not a settled one.

## What is already built, and what the proposal must not do

D-26's `alternatives` and D-27's measured area are the shape this needs, and
`StopSpan` already models a stop covering kilometres — so offering three cafés
in one town cannot inflate a day without anything new. What is missing is the
settlement's name.

The bound on it: three mapped restaurants are three mapped restaurants. A
sentence promising the rider will find food asserts a place is open and trading
on the ride date, which D-11, D-29 and L-08 refuse to infer from a tag. The
honest form names what is mapped and what is unknown, and sharpens only as far
as slice 6a's hours check reaches.

## The questions a design step owns

Stated in docs/plan/engineering.md, listed here so this file is not a
redirection on its own: membership of a node-shaped settlement, what a stop's
reach cost is measured to, what an hours check means over a settlement that is
never shut, why a settlement stop's duration must not grow with the town, the
query cost against D-24, and the empty hamlet as a result in its own right.

## Deliberately not in this slice

- **The day summary naming the towns along the way.** That is `render-report`,
  still deferred. This slice emits the data; the prose is later.
- **Tuning the settlement radius on this route.** A radius scaled by `place`
  rank is a fitted constant and docs/plan/slice-8.md is where constants fitted
  to one track meet a second one.
- **`rank-candidates`.** A settlement is a candidate generator's input, not the
  ranking rule, which stays in docs/plan/engineering.md.

## What it would hand the slices after it

docs/plan/slice-7.md gets names a rider can use in conversation — *stop in
Bielawa* — rather than kilometre marks. docs/plan/slice-8a.md gets a
settlement-level test for procedure §5's "research a service only where the day
turns on it", which is the filter a shallow pass over hundreds of cheap
candidates needs.
