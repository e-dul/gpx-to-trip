# Procedure — Corrections

A topic of the trip-planning procedure; [index.md](index.md) holds what every step
needs and the table of steps. A correction can reach every other step, so it is
a topic of its own rather than the request's.

## 10. Handle corrections

- **Takes:** the user's requested change and the current plan version.
- **Gives:** a new plan version; what changed and why; what was preserved; the
  conflicts the change exposed; and revalidation of everything it affected.
- **Code owns:** versioning rather than overwriting, revalidating affected
  results, and comparing a new proposal with the last saved plan stop by
  stop: which places it no longer holds and whether a break still reaches
  each, which of the rider's stops hold other minutes, and the rest (D-89).
- **Agent owns:** what the change means, which parts of the plan it touches,
  how far back to re-enter the procedure, what can be preserved as it was, and
  saying what differs from the previous version (D-95); a day the change
  leaves under a floor, its breaks put to the rider and its food told, as
  §4.1 does (D-14).
  Before a selection, asking which planned stops the rider keeps where a place
  the plan held is lost or out of reach, or a stop of theirs changed its
  minutes, with the alternatives — a stop of their own with minutes among
  them — and telling the rest. A change the rider has just stated is not
  asked back, and the question ends the turn.
- **Not settled here:** a lock or hard constraint is never overridden to make a
  requested change fit; the conflict is exposed instead, and the user decides.
- **Done when:** a new plan version exists and the previous one is retained.
  What changed, what was preserved as it was, and what the change exposed
  are stated; every place the last plan held that the new proposal does not,
  and every stop of the rider's whose minutes it changed, was put to the rider
  before a selection; and everything the change affected has been revalidated. No
  lock or hard constraint was overridden to make the change fit, and every
  lock the amended request no longer carries was released in the rider's
  words (D-72).

Re-enter the procedure at the earliest step the change affects, with the
amended request, and carry forward what the change does not touch (R-06).

Over more than one day, re-enter for the days the change reaches, under the
day ends the rider pinned, and keep the other days as they were, their
research inherited (D-103). A recomputed day reads the trip's research for
its new span, and a stop now on another date is read again for it (D-109).
The pins hold until the rider releases them, and
what a change reaches follows its kind:

| Change | Reaches | The rider is asked |
| --- | --- | --- |
| One day's: a start time, a stop, a limit for that day | That day | Only on a conflict: the ways out inside the day, then another split |
| The trip's pace: the average speed, the buffer | Every day, under the pins | Told how it was applied; asked where a day breaks a limit, or where the pins now give clearly uneven days, another split offered, never applied |
| The trip's frame: the day count, the track | The outline again (§4) | The old pins released in the rider's words, then pinned again |

A change §7 or §8 proposed enters here on the rider's yes: the day end they
release in their words, the new one locked, the days it moves recomputed.
