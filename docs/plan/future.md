# Future versions

Proposed directions, not commitments. PLAN.md § Where the rest of the plan
lives says when this file is read: when a version reaches it, not before.

These are not prerequisites for the current milestone. Reprioritise them
based on experience with the working workflow and actual trips.

Do not implement future features unless they are part of the active task.

## V1.1 — Refine plans and learn from trips

### Rest days

- [ ] Represent rest days explicitly, rather than as short riding stages.
- [ ] Support user-selected rest dates or positions between riding days.
- [ ] Recalculate subsequent dates and schedules.
- [ ] Expose conflicts between trip duration, riding limits, and rest days.
- [ ] Keep optional local activities separate from required travel.
- [ ] Do not introduce relocation without an explicit decision.

### Feedback and preference memory

docs/trip-planning/lessons.md is the manual stand-in: an observation recorded
during a run becomes a rule only when a person promotes it. This section is
what would replace that with something automatic.

- [ ] Collect feedback after planning and after the trip.
- [ ] Distinguish the original plan, actual execution, user assessment,
      and proposed preference updates.
- [ ] Ask for approval before promoting inferred preferences into memory.
- [ ] Allow remembered preferences to be inspected, edited, deleted,
      or disabled.
- [ ] Keep explicit requirements for the current trip above historical
      preferences.
- [ ] Use feedback to improve time and effort estimates where appropriate.
- [ ] A rider's own pacing remembered across trips, as a seed for each trip's
      `TripPacing` that the rider confirms rather than an input it obeys. It
      is personal data kept beyond a run, so it needs the privacy decision
      AGENTS.md requires before it is built.

### Planner parameters are configured, not hardcoded

Today every planning figure is a module-level default in the package —
`DEFAULT_FLAT_SPEED_KMH`, `DEFAULT_ASCENT_PENALTY_H_PER_1000M`,
`DEFAULT_BUFFER_H` and the A-12 rest and meal parameters in
`src/gpx_to_trip/schedule.py`, the reach budget, cost weights, density
factors and `CANDIDATE_WEIGHTS` in `src/gpx_to_trip/places.py`,
`DEFAULT_STOP_TARGETS` in `src/gpx_to_trip/cli_places.py`, and
`DEFAULT_LOOK_MINUTES` and `DEFAULT_AREA_ALLOWANCE_MIN` in
`src/gpx_to_trip/cli_day.py`. A few are exposed
as flags; most are reachable only by editing the source. One rider's touring
pace, another's audax pace, and a loaded-bikepacking pace are the same code
with different numbers, and there is nowhere to say which.

The work is one uniform mechanism, built once and then migrated into. Not a
loader per module and not a flag per figure: one way a value is declared with
its default and its unit, one precedence order from code default to profile
to request, one record of what a run resolved, and one way a tool reads it.
Each group of constants then moves behind it as the group becomes worth
configuring, and nothing has to be redesigned when the next group follows.

- [ ] Build the mechanism: a declared parameter with a default, a unit, and a
      name stable enough to appear in a record. One precedence order, applied
      in one place, with an explicit request constraint always above a
      profile — a profile states a preference, the request states a
      requirement.
- [ ] Record what a run resolved, and from where, not only a profile's name.
      D-05 requires an estimate to carry its parameters, so a day planned
      under a profile has to show the figures it used, and two runs over the
      same track must be distinguishable by what they assumed.
- [ ] Reach the request record, so the deterministic checks validate against
      the parameters the plan was actually built from. This is the same
      problem docs/specification.md §6 states for input arriving after the
      request, and the answer there decides the shape here.
- [ ] Migrate the rider and activity style first, as a named profile: pace,
      ascent penalty, buffer, the rest and meal pattern, stop targets, what
      the rider wants a day to contain. These belong to the person and vary
      per trip, and A-12's pattern is the first thing a profile is for —
      § *Better scheduling and fallback options* below holds the measurement
      it waits on. Ship two or three profiles as examples, not a taxonomy,
      and let them be wrong.
- [ ] Migrate the route-fitted figures next, once something has tuned them:
      the reach budget, the along-route and offset cost weights, the density
      factors, the candidate weights (D-31, D-32). Moving them before
      slice 8 (docs/plan/history.md) has measured them only relocates an unjustified
      number, so the mechanism is built to take them and they follow.
- [ ] Separate the operator settings from the rider's while migrating: the
      Overpass endpoint, timeouts and query budget are configuration too, but
      not a profile and not the rider's to state.

Physical and protocol facts stay constants: the earth radius, the cache TTLs,
the exit codes. The real limit is not which figures become configurable —
most eventually should — but what configuration may do. It sets what a rider
prefers and what an operator runs against. It cannot turn a violation into a
pass, suppress a check, or raise the retrieval cap (A-17).

### Whether development instructions reach a planning worker

Deferred for future work on 2026-11-06. pass 2 (docs/plan/history.md) § *A worker's
starting context* named one thing it could not check: whether project
`CLAUDE.md`/`AGENTS.md` are injected into subagent context. If they are, every
research worker starts loaded with *development* instructions, which is the one
scope AGENTS.md § Scope explicitly separates from a planning worker's. Cheap to
establish and cheap to fix if true; it waits because no run has shown a worker
acting on them.

### The plan opens as a recommendation and is specified by the rider

Deferred on 2026-11-06 (pass 1, the owner's last guidance of that pass): keep
the plan open with recommendations at first, and clarify with the rider to
specify it, rather than committing to one concrete day and presenting it as
finished with the live choices filed as prose. docs/vision.md § Success names
the *second* request as the real target, and a plan that arrives finished has
nothing to revise from. Two pieces already exist: `StopAlternative`, whose time
sits outside the day's budget (D-26), and `provisional`, which is a different
state — the figures rest on something unestablished, not a choice the rider has
yet to make. **Decided then:** the run's own data carries a plan's state for
now (run status, plan version); a choice stays a `StopAlternative` and an
`open_questions` entry, and no plan-state object is introduced until a use for
one is visible. Revisit when something needs more. Full statement: pass 1 at
commit `2a69747` (docs/plan/history.md).

### Information refresh

- [ ] Recheck selected facts for an existing plan as a separate operation.
- [ ] Record new sources, retrieval times, and changes.
- [ ] Show unresolved questions and proposed alternatives.
- [ ] Preserve accepted routes, overnight areas, and other locked decisions
      unless the user approves a change.
- [ ] Check a place's identity across its sources. Slice 8's second route: the
      `wikidata` tag on the "Ruiny Kościoła Ewangelickiego" way (km 56.9) points
      to a Catholic church in Kuźniczysko, and the worker asked for the OSM
      geometry to be compared with the Wikidata coordinates. No tool can; a
      distance between the two positions over a threshold would be the
      check.

### Better scheduling and fallback options

- [ ] Research the rider's own place names, not only OSM-derived ones (D-19).
      Lifting the constraint needs three things, none of them optional: the
      rider's agreement to the transfer, recorded where a check can see it;
      disclosure in the report of what was sent to which service; and escaping
      for any user string that reaches a query language, since Overpass QL is
      built as text today and nothing user-supplied enters it yet.
- [ ] Harden the untrusted-input boundary beyond the structural cases D-18
      covers. The caps stop line breaks and runaway length; they do not stop a
      well-formed sentence that reads as an instruction. What would help, in
      order of value: quoting the rider's words in a brief so their boundary is
      unambiguous, keeping retrieved page text out of any position where it
      could be read as direction, and a worker that reports an apparent
      instruction rather than acting on it.
- [ ] Improve riding-time estimates and expose their assumptions.
- [ ] Refine the rest and meal rule (A-12). Ten minutes per hour plus five per
      200 m climbed, a meal every second hour, and nothing in the final hour is
      a starting figure settled without any ride data behind it. What it needs:
      real ride times to calibrate against, a way for a rider to state their
      own pattern rather than one `--stop-minutes` scalar that cannot say
      "longer lunch, fewer breaks" — the form that takes is § *Planner
      parameters are configured, not hardcoded* above — and a
      decision on whether a long climb should move a break rather than only
      lengthen it.
- [ ] Match a derived break to a real place once discovery has run, so a stop
      at a kilometre becomes a stop somewhere that exists (A-13).
- [ ] Add opening-hour and arrival-window checks.
- [ ] Integrate weather information with explicit forecast limitations.
- [ ] Improve fallback suggestions for unavailable stops or services.
- [ ] Revalidate affected days when new information changes feasibility.
- [ ] Support routes that cross a time-zone boundary: carry the zone with each
      day's times and say which zone a start or finish time is in. V1 declines
      such a route instead (procedure §1, A-03).

## V2 — Broader trip composition

### Multiple tracks and connections

- [ ] Accept multiple GPX tracks.
- [ ] Support selecting route sections and combining them.
- [ ] Calculate or research connectors between sections.
- [ ] Explain deviations from supplied tracks.
- [ ] Validate continuity and preserve the provenance of route sections.

### Outbound and return transport

- [ ] Include transport to the start and from the finish.
- [ ] Research relevant bicycle-carriage requirements and restrictions.
- [ ] Incorporate transport timing into the itinerary.
- [ ] Keep researched options separate from confirmed arrangements.

### Basic group planning

- [ ] Support one organiser and multiple participant profiles.
- [ ] Distinguish shared and individual constraints.
- [ ] Expose conflicts instead of silently averaging preferences.
- [ ] Record accepted group compromises.
- [ ] Define who may view participant information and approve changes.

## Later — Advanced collaboration and planning

- [ ] Support subgroups and different joining or departure points.
- [ ] Explore collaborative editing and decision approval.
- [ ] Consider optional monitoring of changes to relevant trip information.
- [ ] Explore more advanced stage selection and optimisation where simpler
      methods demonstrably fall short.
- [ ] Consider richer interfaces after the CLI or conversational workflow
      proves useful.

## Separate scope decisions

These require explicit product, data-provider, and implementation decisions.
They are not automatically included in the versions above.

- Specific accommodation offers, price comparisons, and budget optimisation.
- More extensive route-access and rideability checks.
- Booking, payment, or contacting providers on the user's behalf.

