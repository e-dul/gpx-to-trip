# Procedure — Review, validation and the report

A topic of the trip-planning procedure; [index.md](index.md) holds what every step
needs and the table of steps.

## 7. Review the trip as a whole

- **Takes:** the saved plan and the request it answers.
- **Gives:** a recorded assessment — what was examined, what it found, and what
  it deliberately left — and one of three outcomes: nothing to change, said
  so; a change proposed to the rider; or the conflict stated.
- **Code owns:** continuity along the supplied track, and the figures the
  judgement reads, per day — the load against the day's start, the rider's
  interests and stops it holds, where it ends (D-108).
- **Agent owns:** the judgement itself, and saying that it is one: whether
  effort is sensibly distributed across the trip and not only within each day;
  whether interests and mandatory stops are spread rather than crowded into one
  day; whether the trip has somewhere to arrive, or the last day is merely what
  remained; whether the plan answers the request that was made. A change it
  finds — another split, a stop on another day — is proposed to the rider,
  with what it gains and what it costs, never applied (D-103).
- **Not settled here:** the recorded constraints are not revisited, a pinned
  day end is not moved, and a judgement is never presented as a calculation.
- **Done when:** the assessment is recorded, including where it found
  nothing to change, and its judgements are stated as judgements. A change it
  found was put to the rider, and their yes entered as a correction (§10).
  A stop whose research was done for another date or an earlier plan
  version names them, and the research keeps its original sources and
  retrieval times (D-109).

A plan of sound days is not automatically a sound trip. Assess the itinerary as
a sequence. On one day the review is short: whether the plan gives what the
request asked, and whether the ride ends in an arrival rather than where the
riding ran out.

This step and §8 both read the saved plan and may run together: the rider
hears the plan, the checks' outcome and the judgement in one message, each
day's end in a sentence (D-108).

A change to the days this step or §8 finds is the rider's to make (D-103).
Propose it with what it moves — the days it changes, the stops that go to
another day, the research the new days lack — preferring a split §4 already
holds over boundaries made afresh. On the rider's yes it enters as a
correction (§10), which recomputes the days it reaches and keeps the others
with their research. A plan that still does not hold is a partial result with
the conflict stated (§8).

Revision biases the evidence, which is why a stop names the date and plan
version its research was done for (*Done when*): without it a revised plan is judged with
dense evidence around the boundaries of the set it replaced and thin evidence
around its own, and the review drifts back toward the first set for a reason
that has nothing to do with the trip. A new boundary whose surroundings were
never researched is unknown, not unproblematic, and the review says so.

## 8. Validate

- **Takes:** the assembled plan, with the constraints and decisions it records.
- **Gives:** an outcome per check and the issues behind it, then either a
  revised plan or a stated conflict for the user to settle.
- **Code owns:** the checks and the verdict. Whether the plan passes is not the
  agent's assessment to make or to summarise differently.
- **Agent owns:** how to revise within the existing constraints; when a
  conflict cannot be resolved without changing a constraint, which is the
  user's call; when to stop and report a partial result. A revision that
  would move a pinned day end is proposed to the rider (§7).
- **Not settled here:** a check is never weakened, reinterpreted, or reported
  as something other than what it returned.
- **Done when:** every check has an outcome, reported as the check returned
  it, and the verdict is the one code gave. A warning that survived a
  revision is reported as carried, with the plan version it first appeared
  in. The step ends in a plan that passes
  or in a stated conflict, and a partial result names its gaps rather than
  reading as complete: a plan on a split the user kept over a hard limit
  (§4) fails here, and is reported with each day and limit it breaks.

What must hold is stated once, as the behavioral requirements in
docs/specification/index.md §3: explicit start times and complete day budgets (R-03),
an unbroken journey along the supplied track (R-01), hard limits and locked
decisions respected (R-02, R-06), material claims linked to source records
(R-05), and overnight recommendations that stay area-based (R-04). Run the
checks the deterministic layer provides and read their issues; restating the
requirements here would let the two copies drift. A partial result with
explicit gaps is acceptable; a complete-looking plan that is not is fabricated.

A carried warning is reported with the version it first appeared in because checks do not weaken
across rounds but a reader who has seen the same warning three times does, and
a persistent warning is a finding in itself: it has survived an attempt to fix
it.

These checks confirm that a plan agrees with its own recorded data. They do not
confirm that it agrees with the world, and each revision replaces more
request-derived input with input the plan itself produced — so a pass after
several revisions attests to more self-consistency and no more reality than
the first one did. Say which days the validated version changed.

## 9. Save and report

- **Takes:** two things, and not at the same point. **Persistence takes the
  assembled plan**: a version is saved before §8 can validate it, because
  validation reads a saved plan and saving checks structure, not truth. **The
  report takes the validated plan**, the sources behind it, the decisions taken,
  and the inputs its calculations used.
- **Gives:** a persisted plan version outside conversation history; the
  readable report, its source register, the preparation and verification
  checklist, the required notice, and the supported exports.
- **Code owns:** persistence and versioning; the report's template — the
  notice, a partial result's gaps at the top, the sections in the rider's
  order and what each must carry, the text quoted from the plan, the rider
  and sources escaped, the metadata last (the plan version, its verdict, the
  days a revision changed, the documents it was built from), an
  area stop written
  whole with the choice it puts to the rider, the maps and height profiles —
  the exports, so none of them can
  be omitted or paraphrased away, and whether the plan version the report names
  has a verdict that passed (D-66). Where a statement came from is derived from
  where its value sits in the plan, not asserted after the fact.
- **Agent owns:** what no saved document holds — an introduction, the
  decisions and trade-offs behind the plan, the judgement of the trip as a
  whole and what it left out — written as a document of its own for the plan
  version it is about, which code checks, caps and renders beside what code
  wrote, never over it. Code writes as much of the report as the plan and the
  run's documents hold, so a figure or a fact reaches it from where it was
  saved and not from a second telling. The agent's part is written for the
  rider — the only output that is — in their terms: a check code, a
  requirement id, or an internal path belongs in the run, not in the report.
  The rendered report is not the agent's to review or edit: a change is new
  prose or a new plan, and the report written again.
- **Not settled here:** the notice, the register, and the checklist are not the
  agent's to rewrite, shorten, or leave out.
- **Done when:** the plan version is persisted outside conversation history,
  and every material claim in the report carries the class assigned where its
  value arose. The notice, the source register and the checklist are present
  as they stand, every section of code's is written, an agent's section not
  written is left out and named in the closing metadata, and the
  supported exports are emitted, one per riding day. Where the plan was
  revised, the report says which days the revision changed, and which stops
  rest on research done for another date or an earlier version, or on none. Nothing internal
  to the project — a check code, a requirement id, a path — appears in the
  report outside its closing metadata.

What each section carries is stated once: code's sections by the template,
written from the plan and the run's documents, and the agent's by the model
of its prose document, which caps each; this step states the
obligations and the template the detail. These have cost a run a
wrong figure or a misread plan, and are why the template says what it says:

- **A class is assigned where the value arises**, not at report time: a bare
  figure no longer remembers whether it was measured, estimated or suggested.
  The classes are source-reported, calculated, estimated, model recommendation,
  unverified, and user-provided.
- **A question for the rider is not an uncertainty about the world** (§6): an
  unanswered preference or decision is presented as the question it is, with
  the answer's consequence; an unsettled fact is a verification task naming
  what would settle it.
- **A verification task names its day and the stop it is about, and no time
  the schedule holds**: code orders the checklist by day and stop and writes
  the stop's arrival beside it (D-16). Written as text, a revised plan's
  checklist put each correction's tasks last and carried arrivals of an
  earlier version; a day's assumption likewise belongs to its day.
- **A wish the plan holds only as an assumption is named as not served** in
  the decisions and trade-offs: a rider's short stop after each climb, read
  as the model's default rest, changed nothing, and the report said so only
  in an assumption.
- **A published time is buffer-free, and the buffer is stated once**, beside
  the end of the day it bounds. A table mixing the two conventions published an
  arrival an hour early with every figure in it individually correct. A day's
  end carries both: its arrival without the buffer, beside each stop's
  arrival, and its finish and the end of the rider's day with it (a run added
  the buffer to the finish a second time). **What
  the buffer means is said only where it bears on a deadline**: on a day whose
  room is under one buffer (D-68) say the room left is smaller than the
  buffer; on a day with more room, "fits with the buffer included" tells the
  rider nothing and is not said.
- **One name for each of the day's figures**, in the report and in every
  message before it. The planner's contingency is *the buffer*, never a
  margin or a safety margin. The time the rider keeps before a fixed point,
  their minutes to the station (D-69), is theirs and said as theirs. The time
  left before the deadline is *room*. A day with a deadline is said in one
  sentence: what it must end by and why, when the plan ends, and the buffer
  inside that, as in «must end by 11:50 (your 12:20 ferry less your 30 min);
  the plan ends 11:41, its buffer included», the buffer's figure read from the
  day, never from an example. A rider who heard the
  buffer called margin, safety margin and buffer across turns took the
  planner's 45 min for their own 20 min to the station, and a question
  round went to what the figures meant.
