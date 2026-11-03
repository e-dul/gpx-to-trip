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

### Information refresh

- [ ] Recheck selected facts for an existing plan as a separate operation.
- [ ] Record new sources, retrieval times, and changes.
- [ ] Show unresolved questions and proposed alternatives.
- [ ] Preserve accepted routes, overnight areas, and other locked decisions
      unless the user approves a change.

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
      "longer lunch, fewer breaks", and a decision on whether a long climb
      should move a break rather than only lengthen it.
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

