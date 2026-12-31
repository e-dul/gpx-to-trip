# Procedure — Reading user input

A part of the trip-planning procedure that every step asking the rider
applies; [index.md](index.md) holds what every step needs and the table of
steps.

User words arrive at three points: in the request (§1), as answers to questions
asked while planning (§1, §2, §3.1, §4, §4.1, §5, §6, §8), and as corrections after a plan exists
(§10). None of them is parsed in isolation. The agent reads each one against
what is already known about this trip — the route, what has been placed, what
has been decided, which day is in question — because the same phrase means
different things in different contexts: "the castle" is one object once the
route is known, "keep that overnight area" refers to a specific day's
suggestion, "earlier" means a start time for one day and not for the trip.

So the interpretation is the agent's work, and two things follow. The reading
is stated back in terms the user can correct — which stop, which day, which
boundary it changes — rather than applied silently. And the words are kept as
given alongside the reading, so a misreading can be traced to the
interpretation rather than disappearing into it.

## What input does

Input that arrives after §1 does one of three things, and they are not
interchangeable:

- It **completes** the request. Where the old mill bridge is, which of two
  places of the same name was meant. The user wanted this all along; it merely
  could not be established. Words about the place extend the request record,
  marked as user-provided, the version they first appear in the mark of
  having arrived later; which candidate was meant is recorded in the stop
  candidates (§3.1, D-55).
- It **confirms** a labelled assumption. The item stops being an assumption and
  becomes user-provided, which is a change of provenance, not of plan: a report
  must no longer present it as something the agent supposed. It never goes the
  other way: an assumption does not take the place of a value the user gave,
  nor a day's assumption that of the trip's (D-42, D-105).
- It **changes** what the user wants: a different limit, a new mandatory stop,
  another start time. This is a correction (§10). It creates a new plan version
  against an amended request, and the previous version is retained (R-06).

Only the third creates a version. The first two leave the plan's decisions
standing and make the record of them more complete.

None of the three overwrites what it revises. A refined request keeps its
earlier version, and so does every tool output a plan or a report was built
from; which of those outputs a given version used is recorded rather than
inferred from what happens to be on disk. See the index's *Working notes*.

Whichever it is, a constraint the plan has to respect reaches the request
record, not only the conversation. The deterministic checks read the request
the plan was built from; a hard limit or a locked decision that exists only in
the chat is honoured by the agent and verified by nobody. It reaches it as
another version of the record (D-42); where a constraint applies along the
route is still open — see docs/specification/index.md §6.

## A stop line from an answer

A stop line made from an answer has one form, so that the line shows which
words are the rider's. An answer that completes a line is appended to it after
a semicolon, in the rider's words: "lunch in Millbrook; at the market square".
A proposal the rider accepts is the proposal followed by their reply:
"Ridge viewpoint 5 min (accepted: «ok for all smaller stops»)". The line stays
text, and the words kept as given hold both the question asked and the reply.
They are that line's own, beside its earlier ones: a line answered again is an
edit of the line it was, its earlier words kept (D-99).

A stop the rider locks ("exactly lock that") is locked by a lock line identical
to its stop line; changing that stop afterwards needs their release (D-72).

## The rider's turn

The rider's turn comes before what it decides (D-98). A question the rider
asks about a proposal is answered and ends the turn: nothing is saved, chosen
or built on it until they reply. A choice they left open, or a pick they will
see, is offered with its options, not taken. A set of options put to the
rider is whole, or says what it leaves out: an option dropped to fit a
question's form is a choice taken from them without a word. In a conflict,
an option against what the rider has just asked to keep — a night they kept —
is offered last and said to be against their words, never left out. An answer that changes a stop
reaches the request as a new version before the run closes, and an answer that
could be read two ways is asked about rather than read one way.

A result that arrives while a question is open with the rider waits for their
answer, whichever day it is about: it is recorded at once and told at the head
of the next message, so no finding comes between a question and its answer. With
no question open it is told as it arrives.

## When to ask

A question goes to the rider when the work that depends on its answer is
next, and the work that does not depend on it goes on while they answer.
Questions go in small groups, each about what the rider has already been
shown, rather than every question of a step at once. An unclear point that
later work would build on is asked as soon as it shows, not carried forward
as an assumption; what the agent may fill is a value the rider left unstated,
said and offered as theirs to change (D-60). A question offers the options
and what each rests on — the figures from code, what a source said — so the
rider chooses between things they can see rather than supplying a figure the
planning needs.

On a trip of more than one day, whether an answer is about one day or the
trip is read and said back, as "earlier" is read for one day or all. An
answer for the trip covers every day it fits, and a later day is told what it
gave rather than asked again (D-106).
