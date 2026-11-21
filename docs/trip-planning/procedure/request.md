# Procedure — The request and its corrections

A topic of the trip-planning procedure; [index.md](index.md) holds what every step
needs and the table of steps.

## 1. Establish the request

- **Takes:** the user's own words — the track, dates, daily limits,
  preferences, interests, mandatory stops, decisions already taken, and what
  the rider says about themselves that a later step computes with.
- **Gives:** a request fit to plan from: every limit marked preference or hard,
  a start time for every riding day, a date for every day, constraints recorded
  verbatim, labelled assumptions, and the questions that must be answered
  before planning can start.
- **Code owns:** reading and validating the request, resolving each day's start
  time from the default and its overrides, deriving day dates from the start
  date, holding the vocabulary of place kinds discovery can query, and refusing
  what it cannot read.
- **Agent owns:** which statements are preferences and which are hard limits;
  which kinds of place the request implies, mapped onto that vocabulary and
  recorded with the words that implied them; what is missing, and whether a gap
  is critical enough to ask about or small enough to carry a labelled
  assumption; whether the request is coherent enough to proceed at all.
- **Not settled here:** where a named stop or a locked decision sits on the
  route (§3.1), and the day count — whether it is derived here or whether a count
  the request fixed can be satisfied at all (§4).
- **Done when:** every limit is marked preference or hard, every riding day
  has a start time and a date, every mandatory stop and locked decision is
  recorded in the user's own words, each kind of place the request implies is
  recorded against the vocabulary discovery can query, and every gap the
  request left is either answered by the user or carried as a labelled
  assumption. No silence has been planned around. The rider has been told once
  what the planner can use, and was not required to supply it. The words stay
  as given: turning them into something a tool can match is §3.1's work.

Say what the planner can use, once. A rider who knows that daily distance,
start time, a date, interests and mandatory stops are what shape a plan can
supply them; a rider who does not will under-specify the trip and receive the
plan that follows from it. So open by naming what helps and what each thing
changes, invite more, and then plan with whatever arrived. It is a hint, not a
form: an unanswered one is a labelled assumption or an open question, never a
reason to wait.

Distinguish soft preferences from hard constraints. Ask for missing critical
information or propose explicitly labelled assumptions; do not plan around a
silence.

Every time is the route's local time. A route crossing a time-zone boundary is
out of scope in this version (*V1 boundaries*): assume the track does not cross
one, and do not plan around the possibility.

Record the mandatory stops and locked decisions as given, in the user's own
words, whether or not their positions along the route can be established yet.
§3.1 resolves them; §4 plans around them.

Record what the rider wants out of the stops themselves the same way — long
visits, or mostly riding along. It is a preference and not a constraint: it
names no place, so nothing here resolves it and no step reasons about it yet.
What it may later do is bear on whether a stop is worth making and on which of
several sourced durations to take; what it may never do is scale one, because a
figure it adjusted is a figure no source gave. A stop's minutes come from the
rider, a source the rider agreed to, the effort model, or nowhere, and each stop
says which (D-90).

Day dates follow from the start date. Where the request gives none, assume the
trip starts tomorrow, label that as an assumption, and state that a different
start date shifts every day's date and nothing else (A-11).

Whether the request is satisfiable at all is not decided here. It falls out of
§4's variants, from the same arithmetic: a request no variant can stage within
its hard limits is a conflict §4 takes to the user, with the variants as the
figures that show it, rather than a plan built around it.

## 10. Handle corrections

- **Takes:** the user's requested change and the current plan version.
- **Gives:** a new plan version; what changed and why; what was preserved; the
  conflicts the change exposed; and revalidation of everything it affected.
- **Code owns:** versioning rather than overwriting, revalidating affected
  results, and showing what differs between versions.
- **Agent owns:** what the change means, which parts of the plan it touches,
  how far back to re-enter the procedure, and what can be preserved as it was.
- **Not settled here:** a lock or hard constraint is never overridden to make a
  requested change fit; the conflict is exposed instead, and the user decides.
- **Done when:** a new plan version exists and the previous one is retained.
  What changed, what was preserved as it was, and what the change exposed
  are stated, and everything the change affected has been revalidated. No
  lock or hard constraint was overridden to make the change fit, and every
  lock the amended request no longer carries was released in the rider's
  words (D-72).

Interpret the requested change and identify affected parts of the plan.

Preserve accepted decisions where possible. If a change conflicts with a
lock or hard constraint, expose the conflict instead of overriding it.

Create a new plan version, revalidate affected results, and explain what
changed and what remains unresolved.

Rerun previous steps with different input and data to produce new version that address corrections.
