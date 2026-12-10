# Slice 9f — multi-day preparation: the flow, and the skill against the procedure

**Status: designed, not started** (2026-12-10). Created 2026-12-09 (owner: "major gap here is
procedure and skill not updated to handle multiple days in transparent way, it
should be precondition. most questions have to be answered before coding to see
full picture. Also at same time alignment between skill and procedure has to
be checked"). Its place in the sequence is PLAN.md § Slice order's: after 9c,
before slice 10, whose design it prepares.

## Why it is a slice

Slice 10 builds multi-day, and its notes (docs/plan/slice-10.md, batches A–E)
are faults found by driving commands, each with a proposed fix. What none of
them states is how a multi-day run goes from the rider's request to a closed
run: what each procedure step does over several days, what the rider sees and
when, and which of those is the rider's choice. The procedure and the skill
were written and tested on one day. Designing slice 10's batches one by one
before that flow exists would settle each fix inside its own batch, and the
gaps between them would show first in the driven run, the costliest place to
find them.

The skill and the procedure have also drifted apart in places that matter for
multi-day, the largest being the trip-level review (§7), which the procedure
holds and the skill excludes.

It changes no code. Like a consolidation, it ends in no run (PLAN.md
§ Planning the next slice): its outcome is the flow, the alignment, and slice
10 restated against them.

## What the procedure and the skill say about more than one day (2026-12-09)

Read on procedure 1.9v and the skill at 0.57.0, from the steps' text only.
A starting point for A2–A4 and B1, not their result.

| Step | Procedure | Skill | Multi-day gap |
| --- | --- | --- | --- |
| §1 request | day dates derived from the start date; start-time overrides | no per-day handling | the buffer per day; the rider's margin counted twice; whether the day count is derived or asked |
| §3.1 named stops | a locked line is read as a stop | the same | a locked day end is not a boundary (MD-6) |
| §4 stages | "the choice between variants is not put to the user at this point"; the agent chooses | the agent chooses and records why (`select-variant`) | V1's bar is "selecting multi day variant" (owner, 2026-11-22): whose choice it is is decided nowhere |
| §4.1 questions | one message, before research | "open with each selected day's stops", one message | three days of stops and questions in one message: readable, or a day at a time |
| §5 research | per topic | `rank-candidates --day <n>`, no loop over days; one research plan, one set of briefs | the order across days is not stated; the command chain works only strictly day by day, which the skill does not say (MD-3, MD-4) |
| §6 adjust | per day | per selection | likely sound; to check |
| §7 trip as a whole | the step that judges a multi-day trip: effort across days, interests spread rather than crowded, the last day an arrival and not what remained, at most one restaging round | excluded: "§7 review the trip as a whole — needs a delegated audit pass" | the one step about the trip is not run |
| §9 report | one report | one report | how days and overnight areas are laid out (slice 11's § *To sync with slice 10*) |
| §10 correction | restaging, research inherited with its sources and times | re-runs from `resolve-stops` | the day-2 correction: what is kept, what is researched again, what the rider is told |

## Skill and procedure: mismatches seen so far (2026-12-09)

From the pass above only; A4 is the full check.

- **§7 is excluded by the skill** (its § *What this skill does not do*), so
  the skill does less than the procedure says a run does, on the step that
  matters most once a plan has more than one day.
- **Save and validate in a different order.** The skill's step 7 is "Save the
  plan — §9" and its step 8 "Validate — §8"; the procedure validates (§8)
  before it saves (§9). The skill's step 9 is "§9" again, so one procedure
  step maps to two skill steps.
- **The variant choice.** Procedure §4 keeps the choice from the rider; the
  skill follows it; V1's bar asks for selecting a multi-day variant.
- **What checks alignment today** is `tests/repo/test_procedure_index.py`:
  that a step citation resolves to the topic file holding it, not what the
  step does.

## Tasks

Four goals, the procedure and the skill kept apart in each: the procedure
says who decides what and in which order, whatever the harness; the skill
says what runs here today (docs/documentation.md § The documentation layers).
In the order that makes each next one safe: A, then B, then C; D's items
where each names its place.

### A. Single day: the procedure and the skill aligned

1. **How far the skill may interpret the procedure, initial rule** (owner,
   2026-12-10: "there can be certain room for interpreting procedure by skill
   to optimize user experience"). Today the layers allow none: the skill
   projects a step's *Done when* onto its artifacts and "must add no
   obligation of its own" (procedure § How to read a step), and where the two
   disagree the procedure wins. The initial rule is the owner's, read against
   docs/vision.md § Non-negotiables and § A valid plan is not a good trip.
   It sorts A4's differences and stays in this file until A5.
   - *Initial rule* (owner, 2026-12-10). The skill may choose how the rider
     meets a step: how its messages are grouped and when they are sent, the
     order of the agent's own actions inside the step, what is shown and in
     what form. It may not change who decides, the order of decisions across
     steps, or a step's *Done when*. Within that, it is free to:
     - **save time by running independent work in parallel**: work that
       does not depend on another's result runs beside it;
     - **keep the flow smooth for the rider**: the time a run takes, and the
       cadence of its status messages and questions;
     - **ask from options and evidence**: a question put to the rider offers
       the options and what each rests on, not a requirement the algorithm
       derived and the rider is asked to fill;
     - **ask in smaller groups, with work going on**: the owner's
       observation, 2026-12-10: "sometimes planner stops to ask me about 3-4
       things at same time but it feels like some of questions can be asked
       in smaller groups with other work in background". A question goes to
       the rider when what depends on it is next, and work that does not
       depend on it carries on while the rider answers.
     - **ask early rather than carry a vague assumption** (owner,
       2026-12-10: "better clarify/ask earlier in planning than going
       forward with vague assumptions"): an unclear point that later work
       would build on is asked as soon as it shows, not assumed and carried
       forward. With the item above: asked early, in a small group, with
       work that does not depend on it going on. What stays an assumption
       is a value the rider left unstated that the agent may fill, said and
       offered as theirs to change (D-60), not a point that is unclear.
   - What the last two need from the procedure is A2's: which later work
     depends on each answer. Whether a harness can run work in the
     background while the rider answers is the skill's.
2. **The procedure as a diagram, single day.** Its steps, each decision with
   its owner (code, agent, rider), each point where the rider is asked or
   told, and where a step loops or goes back. For each question to the rider,
   the later work that depends on its answer and the work that does not
   (A1's smaller groups, B2's parallel steps). Drawn from the procedure's
   text alone: it names no command, flag or file.
3. **The skill as a diagram, single day.** What the skill runs: the commands
   in their order, where a worker runs, the rider's messages in and out, the
   loops and retries. Each action tagged with the procedure step it serves.
   Drawn from SKILL.md as it stands, not from a run.
   - *Form, for A2 and A3:* an activity diagram with swimlanes (the rider,
     the coordinator, the commands, the workers; A2 has no command lane): one
     top-level diagram with a node per procedure step, the overview, and a
     detail diagram for a step with branches or loops. A sequence diagram
     where the calls matter: §5 (rank, prefetch, plan, workers, save, merge)
     and §10 (what a correction re-runs). A state diagram (running, awaiting
     the rider, failed, completed) only if B shows the run waiting on the
     rider at more places than one message can carry; else slice 10b.
   - *Format* (owner, 2026-12-10: "we can start with mermaid, but anything
     that is compact and can be rendered to images is ok", with no new
     tool). Mermaid first: `flowchart` with a `subgraph` per lane (Mermaid
     has no UML activity diagram), `sequenceDiagram` for a step's calls.
     GitHub and VS Code's preview render it; an image needs mermaid-cli,
     not installed (checked 2026-12-10), so a new tool. Graphviz `dot` is
     installed (2.43.0) and renders SVG and PNG, its clusters standing for
     lanes: the fallback where an image is needed. PlantUML needs a
     renderer and is not used.
   - *Home* (owner, 2026-12-10): docs/development/workflow/, an index and
     two documents read side by side, procedure.md and skill.md, each in its
     single-day and multi-day form. docs/development/ is never read by a planning run.
     The flow's rules go into the procedure (B3); their reasoning stays in
     this file until the slice closes.
4. **The two diagrams compared, step by step.** For each procedure step: its
   Takes, Gives, owner lines and *Done when* against what the skill runs for
   it. Each difference takes one of four outcomes:

   | Outcome | What changes |
   | --- | --- |
   | the skill is wrong | SKILL.md |
   | the procedure is incomplete or stale | the procedure |
   | an interpretation A1 allows | recorded once, in the skill |
   | the skill's way is better, whatever the harness | promoted: the procedure states it, and the skill only runs it |

   A promotion passes two tests: it holds without this harness (no command,
   flag or run path in the procedure, docs/documentation.md test 1), and a
   rejected alternative gets its `D-` entry (test 3). Precedent: the question
   on how to fill spare time and the days below the effort floor, both put to
   the rider before research, are in procedure §4.1 today (procedure
   research.md). Owner, 2026-12-10: "some changes in skill will have to be
   reflected in procedure as more effective approach that should be taken
   independent on harness".

   Known going in (§ *Skill and procedure: mismatches seen so far*): §7
   excluded by the skill; save before validate, forced by `validate-plan`
   reading a saved plan, while the procedure's §9 holds both save and report;
   the variant choice. And one seen while writing this task: procedure §4.1
   names `limits.buffer_minutes` and `spare_time_taken`, a model field in
   the procedure (test 1, unless the shared data contract is its subject).
   *Recommendation:* a one-off check now, the diagrams kept current after it;
   a test that repeats part of it is a candidate for slice 10a (its § *Found
   meanwhile*), proposed there, not built here.
5. **The interpretation rule, final.** A1 revised by what A4 found, then
   stated in the procedure's § How to read a step, beside "a harness may
   project these".
   *Done, 2026-12-10.* What A4 changed in A1: an adaptation that moved when
   a decision is taken (§4.1's rounds) went into the procedure, so a
   harness's latitude ends at the step's contract; and the four freedoms of
   A1 (parallel work, the rider's time, options with evidence, small groups,
   ask early) hold whatever the harness, so they are the procedure's rules of
   asking, not a skill's latitude. Written as: procedure § How to read a
   step, *What a harness may shape* (grouping and timing of messages, the
   order of its own actions, what runs beside what, what is shown; never who
   decides, a decision's place in the order of steps, or a *Done when*; a
   way that would serve any harness written into the step); user-input.md
   § *When to ask* (a question when what depends on it is next, the rest
   going on; small groups about what was shown; an unclear point asked
   early, an unstated value filled and offered, D-60; options with what each
   rests on); docs/documentation.md's layers paragraph (what the procedure
   lets a harness shape is no disagreement; a better way the skill finds is
   moved into the procedure).

The procedure's version (1.9v) is raised once, when the slice closes, for
everything A and B changed in it (owner, 2026-12-10).

### B. Multi-day: the procedure

1. **Each step over N days**, over docs/vision.md § Success's exchange
   (3 days, the day-2 correction): what the step does over several days,
   what the rider sees and in which message, which decision is the rider's,
   the agent's or code's. Harness-neutral: no command. Where the flow needs a
   figure, the figure is the code's (slice 10), never the flow's.
2. **The open questions, each a rule in a sentence** (PLAN.md § Planning
   levels, *Design*), with the slice 10 note it settles or reshapes:
   - who chooses the variant, and how the choice is put if it is the
     rider's (V1's bar: "selecting multi day variant", owner, 2026-11-22);
     *Owner's position, 2026-12-10, to design from:* "for multiple days
     rider will have to get options for overnight area first to pin staging
     variant with specific day split, then update days scope. Pushing over
     day limits either makes rider to approve staging variants change or
     suggest alternative solution. There is probably more edge cases like
     this to discover." So the rider pins the split by its overnight areas
     before the days are filled; a later addition that breaks a day's limit
     does not re-split silently, it is a conflict put to the rider: another
     variant, or another way out (a shorter stop, a stop on another day).
     B1 looks for the other cases of the kind, a step that would move a
     pinned boundary;
   - §4.1: one message for every day, or a day at a time;
   - the order of ranking, research plans and delegation across days;
   - a locked day end: kept as a boundary, or stated as a conflict (MD-6,
     open in PLAN.md § V1 scope's *Correction* row);
   - §7 for V1: excluded, with the plan and the report saying what that
     leaves unchecked across days, or the coordinator's own judgement over
     figures from code (the load per day, where the stops fall), with no
     delegated audit. *Recommendation:* the coordinator's judgement. A
     multi-day plan nobody judged as a trip falls short of acceptance's
     complete multi-day plan, and the delegated audit is no V1 need;
   - §10's day-2 correction: what is kept, what is re-researched, what the
     rider is told;
   - which steps depend only on their own day, so could run for every day at
     once (owner, 2026-12-09: a V2 optimisation, docs/plan/future/v2.md
     § *Multi-day: not in the basic version*). Marked, not designed.
3. **The procedure written.** The rules B2 settled, in the steps they
   belong to; a `D-` entry for each rule that rejected an alternative
   (docs/documentation.md test 3); the procedure's diagram in its multi-day
   form.

### C. Multi-day: the skill

1. **The skill's target diagram over N days**, drawn after B3: what it would
   run, where a step loops per day, where the workers run, how the messages
   fall, and which of these A5 allows the skill to shape (three days of stops
   in one message, or not).
2. **The gaps in the commands.** Each place C1 needs a behaviour the code
   lacks becomes a slice 10 note, or reshapes one. SKILL.md's multi-day text
   is written in slice 10 with the code it calls, so the skill never names a
   behaviour the code lacks; here SKILL.md changes only by A4.

   Known going in (owner, 2026-12-10: "multi-day stages not calculated and
   returned for multiple version at same time, request specific versions
   instead"):
   - **`propose-stages` assesses every variant in full.** Up to four day
     counts (`MAX_DAY_COUNTS`, `day_split.day_counts`), each by every split
     strategy, each with its stops, the readings put to the rider and its
     sun times. Route 1's single-day run (`20261209T160114Z-single-day`)
     wrote stages-v1 to v5 at 55 to 100 KB, two variants each; no recorded
     run has a multi-day proposal. *Proposed:* an overview of every day
     count and split (per day: distance, climbing, ride time, the area it
     ends in), which is what a choice is made from, and the full assessment
     only for the variants asked for, by day count or variant, or the one
     selected. Still one tool and one proposal. Its shape follows B2's
     answer on who chooses: the rider reads the overview, or the agent reads
     it and asks for one or two in full. *Evidence first:* a proposal's size
     and time on `example/multi-day-short.gpx`, from a scratch run
     (offline, no planner).
   - **`merge-research` joins every result in the run.** With research per
     day (MD-3, MD-4), a merge per day, its shape following B2's answer on
     the order across days.

   The other commands that could be more selective go to slice 11a
   (§ *The commands reviewed*), on slice 10's closing run's figures.

A promotion in A4 or a rule in B3 changes the procedure's and the skill's
diagrams in the same commit.

### D. The rest

1. **No recorded route's data in the runtime documents** (owner,
   2026-12-09: the new example tracks are to check "if skill and procedure is
   not leaking data"). Done in the same text pass as A4. The skill, the
   procedure and the worker definitions illustrate rules with route 1's and
   route 2's facts. On 2026-12-09:
   - the skill: Świdnica (2), Bielawa (3), Bardo, Żmigród, and «must end by
     16:40 (your 17:00 train less your 20 min)», route 1's request itself;
   - the procedure: Bielawa in user-input.md, the same 16:40 / 17:00 / 20 min
     sentence in validation.md, «whether 17:00 is firm» in stops.md;
   - research-worker.md and `.claude/agents/`: none of these names.

   *Done, 2026-12-10:* every mention replaced by an invented name or figure
   (Millbrook, Blue Door, Hill Castle, Hill Manor, Ridge viewpoint; a 12:20
   ferry less 30 min for the 17:00 train), and two the list missed: Zamek
   Grodno and Pałac w Rudnicy in the skill, Krzyżowa's tour length in
   research-sights.md. Żmigród's mention is kept as "a place".

   An example drawn from route 1 is the answer route 1's planner may copy:
   the margin counted twice in slice 9c's closing run (slice 10, batch B) was
   on the very request the example quotes. Read each mention as an
   illustration of a rule, or a figure or name that can steer; the second
   kind becomes a neutral example.
2. **Runs on the new example tracks**, which no runtime document names:
   `example/multi-day-alt.gpx` (Częstochowa–Kraków, 189.5 km, 1921 m),
   `example/multi-day-short.gpx` (Dolina Baryczy, 137.6 km, 432 m) and
   `example/single-day-alt-loop.gpx` (a 63.2 km loop, which also bears on
   future/v2.md's loop-track note). A planner run is a live cost and runs on
   the owner's go (*Recommendation:* D1 here, the runs when the owner calls
   them).
3. **What each step needs in context.** B1 marks, per step, what the step
   needs in the coordinator's context and what it leaves behind (§ *Not
   tasks yet*, *What can leave the planner's context mid-run*). Recorded,
   not designed.
4. **The diagram methods judged** by their use in A4, B and C (owner,
   2026-12-09). Where one proved useful, the development docs describe it:
   which diagram, when it is updated (a change to the skill or a procedure
   step updates it in the same commit), where it lives and its format, in
   docs/development/ beside the conventions (docs/development/index.md
   § Conventions) and on AGENTS.md's reading list for *Change the planning
   workflow*. Where one did not, this file says why, and nothing is added.
   *In part, 2026-12-10* (owner: "add self review step to sync skill <->
   procedure"): .claude/skills/dev/self-review.md has the step: a change to
   the skill or a procedure step reads the other for the same step, judges
   each difference with no default winner, and changes the workflow
   diagrams in the same commit. The diagrams' lanes were corrected the same
   day: the planner stands between the rider and code in every one.
5. **Slice 10 restated**, last, reading A–C. Its batches A–E reread: a note
   the flow settles is marked so; a note the flow reshapes is rewritten; a
   gap the flow or C2 shows becomes a note. Then, there:
   - its *Done when*, with the request-level outcome PLAN.md § Planning the
     next slice asks for (at least: the rider's locked boundary is in the plan
     or named as not served);
   - the scope of the items it marks *V1: to confirm* (its § *The notes'
     state on 0.57.0*), put to the owner;
   - its example request: docs/vision.md § Success's exchange with the daily
     limit its correction refers to and its request does not state (from slice
     9a, docs/plan/history.md).

## A4: the comparison (2026-12-10)

Procedure 1.9v against SKILL.md at 0.57.0, read off docs/development/workflow/
(procedure.md, skill.md) and checked against both texts.

**What counts as a difference** (owner, 2026-12-10, replacing a first
reading that took a procedure obligation the skill does not repeat as no
difference: "planner doesn't always reads procedure unfortunately"). Every
place the two say something different, or one says what the other does not,
is a difference, and none has a default winner. Each is assessed for why it
differs before anything is changed:

- the procedure is old: its step was last reviewed before the skill moved
  on, and a high-level decision or flow lives only in the skill;
- the skill implements the procedure differently for the rider's sake,
  within A1 (where and how the rider is asked, above all);
- the procedure promises what makes no sense to deliver, and the skill
  rightly does not;
- the skill misses what the procedure rightly asks.

Where the settled rule then goes follows docs/documentation.md's layer tests
(test 1, harness; test 2, slice): a decision or a flow that holds whatever
the harness is the procedure's, whichever document holds it now. "This
again suggest docs hierarchy understanding is important" (owner): A5's
final rule is where it is written down.

The rows below were read on the first reading, and are kept; the second pass
(*For the owner*, item 3) reads every step again on this one.

Steps where the two agree: §0's working notes and the close, §2, §3 (the
skill's server-status check is a planner's step slice 11a may move into the
tool), §3.1, §6, §9's report, §10.

| # | Step | Difference | Outcome |
| --- | --- | --- | --- |
| 1 | §4.1 | The procedure asks everything in one exchange (*Done when*: "in one exchange"): each day's stops, research's selection, the readings, the room, the floors. A1's initial rule asks for smaller groups with work going on. And an answer that picks a stop's place or names a meal makes the skill propose again (row 2), which re-ranks: the research selection shown in the same message is then stale. | promoted, the owner's to decide: see below |
| 2 | §4.1 | An answer that settles a stop's place or names a meal sends the skill back to §3.1 and §4 (`settle-stop` or `resolve-stops`, `propose-stages`, `select-variant`); the procedure's §4.1 sends its answers to §5 and names no new proposal. | procedure incomplete: §4.1 says an answer that changes a stop line makes §4 propose again and the choice is recorded again, before research |
| 3 | §4.1, §5 | The skill's 5a runs the prefetch "in the background" and asks §4.1 "meanwhile", while its 4.1 shows the prefetched first lines. | skill wrong: the message waits for the prefetch; the readings, the floors and `fit-stops` are prepared while it runs (A1: independent work in parallel) |
| 4 | §5, §6 | A line agreed after research (a fill, a longer visit, an added place) is a request version, and §4 proposes again, in both texts. The owner: "stages after research are outdated imho". The reason it is so: a line's minutes enter the day once, from the request (D-85), and §6 never adds time (D-60). What it costs: the whole proposal again, every variant assessed (route 1: five proposals, 55 to 100 KB each). | the owner's to decide: see below |
| 5 | §4 | The procedure's agent owns "the order and the recommendation, with the reason for both"; the skill's variants come back from code, compliant first, and the planner records the choice with its reason and what each other variant gives up (D-59). | procedure stale: the order is code's (compliant first), the agent's is the choice and its reason, as D-59 has it |
| 6 | §7 | Excluded by the skill ("needs a delegated audit pass"). On one day: whether the plan answers the request, the last stretch an arrival, the lessons; across days, B2. | B2 (§7 for V1), which decides it for one day too |
| 7 | §7, §8, §9 | The procedure has each day record the round that staged and researched it, a warning carried with the round it first appeared in, and the report say which round it comes from. No model or command records a round (checked 2026-12-10: none in `models/`). | procedure ahead of code: B2, with §10's day-2 correction, the case rounds are for |
| 8 | §8 | The procedure bounds the loop (one restaging from §7, one from §8) and ends in a pass, a stated conflict or a partial result naming its gaps. The skill's exit 3 is "fix the plan and validate again": no restaging, no bound, no partial result. | skill wrong: a check that cannot pass within the constraints is a conflict put to the rider; one restaging (another variant, `select-variant`), then a partial result |
| 9 | §8, §9 | The skill numbers save (7) before validate (8), the order procedure §9's *Takes* states itself ("a version is saved before §8 can validate it"). | none: numbering only; *Not decided*'s numbering question |
| 10 | — | The skill's opening lists the steps it walks as "§1, §2, §3, §3.1, §4, §5, §6, §8 and §9": §4.1 missing. | skill wrong: §4.1 added |
| 11 | §4.1 | The procedure names model fields: `limits.buffer_minutes`, `spare_time_taken` (procedure research.md, the day with room and the fill). | procedure wrong (docs/documentation.md test 1): said in words, the field names left to the skill, which has them |
| 12 | §1, §3.1, §6, §9, user input | A recorded route's facts as examples: in the skill Świdnica, Bielawa, Zamek Grodno, Bardo, Żmigród, «must end by 16:40 (your 17:00 train less your 20 min)», "train at 17:00, 30 min"; in the procedure Bielawa and Przełęcz Wilcza (user-input.md), the 16:40 sentence (validation.md), «whether 17:00 is firm» (stops.md). Zamek Grodno, Przełęcz Wilcza and the 17:00 train in §1 were not in D1's list. | D1 |

### For the owner

1. **§4.1 in two rounds instead of one exchange (row 1).**
   - *The problem.* §4.1 asks everything at once, the owner's "3-4 things
     at same time", and some answers re-propose the day, so research's
     selection asked in the same message can be stale before it is used.
   - *Options.* (a) Keep one exchange: no new case; the rider answers the
     day's shape and the research selection together, and a re-proposal
     after it re-ranks without the rider seeing the new selection. (b) Two
     rounds, both before research: first the day's shape (each day's stops,
     the readings, a meal in a food gap, an only shop, the floors, the room,
     dusk told); its answers re-proposed where they change a line; then
     research's selection on the final variant, the fill's places with it.
     Ranking and the prefetch run during the first round, again only for
     what changed (the prefetch fetches only what the run lacks). Adds one
     exchange where the first changes nothing; removes a selection shown on
     a variant that no longer holds.
   - *Evidence* (route 1, `20261209T160114Z-single-day`, its events and
     dialogue). 16:04, §4.1's message (3.3k characters): the day's table,
     then the finish time, a fill of 132 min with seven places, and what
     research spends on. 16:08, one reply to all of it: the finish, the
     seven places plus a rest at Przełęcz Wilcza, two sights declined.
     16:09–16:10, request v2, then `resolve-stops`, `settle-stop`,
     `propose-stages`, `select-variant`, `rank-candidates` and the prefetch
     again: the research selection the message had shown was replaced by
     the rider's eight stops. The new proposal moved the meal mark into a
     10 min stop, food under the model's: a question that did not exist at
     §4.1, asked at 16:11 while the workers ran and answered at 16:17 after
     the merge. That answer re-proposed again and cost a second research
     round: a second research plan and a services worker for the lunch
     place (16:18:56–16:19:55), and a second merge. Under (b) the question
     falls in the second round and the lunch place is in the first
     research plan.
   - *Files.* (b): procedure research.md §4.1 (*Gives*, *Done when*, the
     questions' order); D-67 (when the research question is asked) and
     D-68's rejected "a separate question per day (one exchange, §4.1)",
     reworded; SKILL.md 4.1 and 5a (two messages, the prefetch's timing);
     the workflow diagrams. No code: nothing checks one exchange (no test or
     module names it, checked 2026-12-10). (a): rows 2 and 3 only, in
     research.md §4.1 and SKILL.md 4.1 and 5a.
   - *Clarified with the owner, 2026-12-10* ("is this going to ask me how
     to fill time without showing candidates?"; "services are much shorter
     maybe two rounds help to address research results sooner and keep
     rider busy?"). Under (b) the fill is still asked with its candidates:
     ranking and the prefetch finish before the first round, as today. And
     the fill's places are what sights research spends on (route 1: "sights
     on your 8 stops"), while what services research needs (the meal, the
     backups between stops, the floors) moves whenever a stop does. So a
     third option splits by topic rather than by shape:
     (c) Round one, the sights and the meal: each day's stops, the limits
     asked, the meal's place and length (pinned as the rider's line, which a
     re-proposal keeps, D-85), the fill with its ranked and priced places,
     a rider's stop whose place does not serve, sights research's
     selection. Its answers re-propose where they change a line; the sights
     worker and the meal's services research start. Round two, while they
     run, on the final stops: the backups and an only shop (per stretch
     between stops, D-88, so they move with every stop), the floors (they
     count every stop), the rest of the services' selection, and D-98's
     questions research does not decide. Then that services research, then
     one merge. Services cannot go wholly first (owner, 2026-12-10: "any
     reason services can't go first?"): only the meal can, as the rider's
     line; the backups and the floors depend on where every stop ends.
     Route 1's timings: the sights worker about 2 min 50 s, services about
     1 min each time; the rider answered in 4 to 6 min. So the sights
     result is in before round two's answer, and the services worker adds
     about a minute after it. Route 1 had three exchanges before its first
     plan (§4.1, the lunch question during research, the merge); (c) keeps
     three and runs research once per topic.
     What (c) changes beyond (b): procedure §5's "both briefs in one step"
     and D-70's line citing it; a research plan per topic, which the code
     takes (route 1's research-plan-002 held services alone), with two open
     points for design: whether a plan naming one topic writes a
     not-delegated result for the other (D-70), and how the retrieval cap
     is split when the topics are planned apart (D-36).
   - *Owner, 2026-12-10, on (c):* "c suggest services running twice, I
     don't like it. Also it would keep meal and service together which is
     fine for me." Hence (d), sights then services, each researched once:
     (d) Round one, the sights: each day's stops, the limits asked, the fill
     with its ranked and priced places, a rider's stop whose place does not
     serve, sights research's selection. Its answers reach the request, the
     selected variant is recomputed (decision 2), and the sights worker
     starts. Round two, while it runs, the meal and the services on the
     day as it now stands: the meal's place and length (a food gap reading,
     the ranking's meal candidates), the supplies gaps and an only shop,
     and D-98's questions research does not decide. Its answers reach the
     request, the variant is recomputed once more, the services are ranked
     on it and their research plan takes the ranking's triggers (D-88: the
     rider's, the meal, a stretch's one backup), and the services worker
     runs, about a minute. One merge. The floors, which count every stop
     and so change with the meal, go into the message after the merge,
     which exists already (§5); a floor the meal settled is not asked.
     What it changes: procedure §4.1 and §5 (the rounds; the floors after
     the merge; "both briefs in one step"), D-67, D-68's rejected line, the
     D-70 line citing §5, D-14 where it names §4.1 for the floors; SKILL.md
     4.1, 5a–5c; the two open points of (c) (D-70's not-delegated result,
     the cap split, D-36). Route 1 under (d): the same three exchanges,
     lunch asked in round two and researched in the one services pass.
   - *Decided, owner, 2026-12-10:* (d). Promoted into the procedure with
     A1's rule, a question goes when what depends on it is next. Earlier
     candidates, kept for the record: (b) or (c),
     either promoted into the procedure with A1's rule, a question goes
     when what depends on it is next. Rider-visible.
2. **What a line agreed after research costs (row 4).**
   - *The problem.* A yes after research re-runs the whole proposal for a
     variant already chosen.
   - *Options.* (a) Keep it. (b) The line reaches the day as an adjustment
     (§6): reopens D-60 (§6 never adds time) and D-85 (minutes enter once,
     from the request), and the code that places a line. (c) Keep the rule,
     narrow the cost: the request line, then the selected variant
     recomputed alone rather than every variant proposed again, the same
     selective proposal C2 records for multi-day.
   - *Evidence* (the same run). Five proposals: the first, after §4.1's
     answers, after the merge's answers, and two corrections. Each took
     seconds (8 to 16 s from `propose-stages` to `select-variant`, planner
     included), and each stored every variant again, 55 to 100 KB. The
     costly part was not the proposal: it was the second research round
     above, which came from a question asked late, decision 1's.
   - *Files.* (c), in slice 10 with the code: `propose-stages` computing the
     selected variant alone (stage_proposal, variants, cli/stages), D-57 and
     D-59 amended, SKILL.md 5c, 6 and 10's commands; procedure research.md
     §5 and stops.md §6 reworded from "§4 proposes again" to the selected
     variant computed again, in the same change, so the procedure and the
     skill do not part in between. Here: C2's `propose-stages` note gains
     the single-day case. (b): D-60, D-85 and D-68 reopened; stops.md §6,
     research.md §5; stage_adjust and `adjust-variant`; SKILL.md 5c and 6.
   - *Owner, 2026-12-10:* on one day, "it has to be much more selective to
     address one day adjustments most likely": the selected day recomputed,
     not every variant. Across days, a pinned split (B2's first question).
   - *Settled, 2026-12-10:* (c), on the owner's "much more selective". The
     owner's earlier "outdated imho" was a remark on the A2 diagram, not a
     design claim: not pursued further.
   - *Recommendation:* (c). The rule that time enters a day only from the
     request stays one rule; the cost the owner sees is the proposal's
     breadth, which C2 already takes to slice 10. Not rider-visible: the
     rider sees the same day.

3. **A second pass, every step, §6–§10 the deepest** (owner, 2026-12-10:
   "so far I reviewed procedure until research part, then most changes got
   applied in skill. This way procedure is outdated in that area. Based on
   diagrams it look like steps 6 and later ones are not up to date and need
   work"; and: "it should be more gentle exercise to assess that before
   merge"). Read on § *What counts as a difference*, in both directions,
   and assessed before any text changes:
   - *What the procedure holds that nothing runs:* each statement on a
     *Code owns* line or in a *Done when* checked against a command or a
     model, then judged: a gap in the skill or the code, or a promise that
     makes no sense, dropped. Seen so far: rounds (row 7), restaging and its
     bound (row 8), §7 (row 6), and §6's reduced visit reported beside the
     full one "so a correction can swap them" (no model names a reduced
     visit, checked 2026-12-10).
   - *What the skill runs that the procedure lacks:* each skill rule that
     holds whatever the harness, a promotion candidate. Seen so far: a
     decided stop whose ride out and back is longer than the stop put to
     the rider (`detour_exceeds_stop_time`, absent from §6); one judgement
     per day at the save, naming its area and why it ends there; the
     report's two passages the planner writes (why the plan is what it is,
     what was left out).
   - *Where the rider is asked:* each question in either text, with whom it
     goes to, when and in which message, side by side; a difference here is
     the likeliest to be the skill's adaptation for the rider (A1), and the
     likeliest to need the owner.
   - *Output:* a list per step, each difference with its likely reason and
     a proposed outcome, put to the owner in batches; then the text, and
     the diagrams with it. What is multi-day (§7, rounds, restaging) waits
     for B2.

Rows 2, 3, 5, 8, 10 and 11 are text fixes within the go, made with A4's
other text, D1's row 12 among them.

## A4: the second pass (2026-12-10)

Every step, on § *What counts as a difference*: each difference with its
likely reason and a proposed outcome, nothing changed yet. Outcomes: **P**
the procedure changes, **S** the skill changes, **K** kept as the skill's
adaptation and recorded, **X** a procedure promise dropped, **B2** waits for
the multi-day answers, **O** the owner's to decide. Decided already: §4.1 and
§5 as (d), and a line agreed after research recomputing the selected variant
(decision 2's (c)); the first pass's rows 1–3 are theirs.

Evidence from route 1's last run (`20261209T160114Z-single-day`) where a
text was or was not followed: its dialogue and events.

**Applied, 2026-12-10** (owner: "all approved, go ahead with the edits"):
every P, S and X row below but those waiting for B2, with decisions 1 (d),
1.1 (b) and 6.2 (b), and D1. In the procedure: request.md §1, stages.md §4,
research.md §4.1 and §5, stops.md §6, user-input.md, validation.md; in the
specification: D-14, D-67, D-68's rejected line, D-70, D-80, D-98; SKILL.md
steps 1–4.1, 5a–5c, 8 and 10; research-sights.md; the workflow diagrams.
(d)'s two open points were settled by the code as it stands: a research
plan naming one topic writes nothing for the other (only a topic listed with
no candidates gets D-70's result), and each topic's quota comes from the
budget while the cap is the run's across its plans (D-36, D-64), so a
sights plan then a services plan allocate what one plan did. Batch 3 decided
and applied the same day (rows 1.2, 3.1, 9.3). Left: the B2 rows. The repository checks pass;
SKILL.md is 947 lines against its 917 budget and specification/research.md
976 against 974, both warnings.

### The run: working notes, completion, the close

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 0.1 | The procedure's *Completion* allows four endings: a plan with verification tasks, an area-level proposition, a partial result with its gaps, a question needed to continue. The skill closes `complete` or `abandoned`, and names no partial result. | skill misses | S: step 10 says a plan saved with its gaps stated is a partial result, closed `complete` on the rider's acceptance; a run stopped before a plan is `abandoned` with where it stopped |

Agree: a run before any call, every call recorded, notes and lessons, the
run's own evidence only, the close on acceptance of the last saved plan, the
dialogue kept, the notice.

### §1 the request

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 1.1 | Procedure §1 (*Done when*): "the rider has been told once what the planner can use", and what discovery leaves out "in the same opening". The skill reads the draft back and asks two or three gaps; what the planner can use is not in it, and what discovery leaves out is "in your first summary" (its step 3). Route 1: the request was saved 13 s after the planner wrote it, with no read-back, no hint and no left-out line; the rider's first message from the planner was §4.1's. | skill misses the hint; the run skipped the read-back the skill does ask | Decided (owner, 2026-12-10), P and S: a request with nothing open gets one line ("planning from: ..., tell me if anything is wrong") carrying what the planner can use and what discovery left out; a full read-back only where something is open |
| 1.2 | The skill caps the questions at "two or three, not a form"; the procedure has the planner judge each gap critical or an assumption. | the skill's adaptation for the rider | Decided (owner, 2026-12-10), S: the fixed count dropped, which A1's "ask early" contradicted; each gap later work builds on is asked, as few as the request needs, never a form, a small one a labelled assumption. Applied |

Agree: the words kept, preference or hard, no default start time, start
date tomorrow as an assumption, the country and zone, what the rider wants of
the stops, locks carried and released in the rider's words, a re-run of
discovery for what the request adds (D-84).

### §2 the route

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 2.1 | Procedure §2: the planner's verdict on the track, usable and plausibly the trip described (a loop the request calls one-way, a length nothing like the trip), raised as a question. The skill reads the findings and tells missing elevation; it gives no verdict and does not read the start-to-end distance `inspect-route` measures. | skill misses | S: one line, the verdict read from the length and the start-to-end distance against the request, a mismatch asked |

### §3 discovery

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 3.1 | The skill has the planner check an empty category against the server's status page, and ask again later after a 502–504. The procedure says only that unknown is not zero. | the skill's workaround for a tool gap | Decided (owner, 2026-12-10), K: kept in the skill until slice 11a's first item moves it into the tool; slice 10's closing run shows whether multi-day discovery needs it sooner |

Agree: the first pass beside §1, the request's kinds after it, nothing the
rider wrote sent, a pass per artifact, unknown against zero, offsets not
detours, the gaps and the density from the pass.

### §3.1 what the rider named

Agree, both ways: reading against matching, never a guessed position, the
planner settling one clearly meant and the rider choosing among several, a
line naming no place kept as a preference, an answer completing the request.

### §4 stages

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 4.1 | The procedure's agent orders the variants and recommends; code returns them compliant first, and the planner records its choice with what each other gives up (D-59). First pass, row 5. | procedure old | P |
| 4.2 | Procedure §4's *Done when*: every boundary off the preferred distance carries its reason at §4. The skill writes `boundary_reason` in the day's judgement at the save (its step 7), and `save-plan` warns without it. | the skill records later; on one day only the route's end | B2: with the pinned split, the reason is what the rider sees when choosing |
| 4.3 | The buffer stated as the rider's to change in the first proposal: procedure §6's *Agent owns* (set at §4); the skill's step 4. | procedure old: the rule sits in the step after the one it happens in | P: moved to §4 |
| 4.4 | The choice of variant is the planner's in both. | — | B2: the owner's position, the rider pins the split by its overnight areas |

Agree: the variants every hard limit checked, the area-based one, the
conflict to the rider with the closest miss and never planned on, the days
read from code, the variants not chosen kept.

### §4.1 and §5 before the merge

Rows 1–3 of the first pass are (d)'s text. Besides them:

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 5.1 | Procedure §5's *Code owns* includes "running the delegated research". Code writes the briefs; the planner delegates and the harness runs the workers. | procedure inaccurate | P: the delegation on the agent's line, the briefs on code's |
| 5.2 | The skill tells the rider what is at their rest stop (a saddle, a lake: the rest places at it, D-65's `rest_at_stop`); the procedure's §4.1 names D-65's readings of a stop that does not serve its purpose only. | procedure old | P: one clause in §4.1's readings |
| 5.3 | The skill: "a choice that does not fit the question tool's options is never cut to fit", split over two questions or the dropped one named (a recorded run dropped Żmigród from a five-way choice). The procedure has no such rule. | a harness-neutral rule about asking, in the skill | P: in § Reading user input, *The rider's turn*: a set of options put to the rider is whole, or names what it left out; the skill keeps the question tool |
| 5.4 | Procedure §4.1's field names (first pass, row 11). | procedure wrong (layer test 1) | P |

### §5 after the merge, §6 the schedule

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 6.1 | The skill puts to the rider a decided stop whose ride out and back is longer than the stop (`detour_exceeds_stop_time`), their yes keeping it with the time counted. Procedure §6 does not have it. | procedure old | P: in §6, beside the only shop and the longer visit |
| 6.2 | Procedure §6: a researched stop the day cannot afford in full is planned in its reduced form, and "both the reduced visit and the full one are reported, each with what it costs, so a correction can swap them". No model holds a reduced visit (checked 2026-12-10). The skill: a visit with no figure is ridden past at zero and asked. Route 1 did it as a question: the fortress "from outside", the church "20 min from outside". | a promise not built; the run handled it as a question | Decided (owner, 2026-12-10), P and X: the reduced form is a question to the rider, both forms named in it, its minutes sourced or theirs, and what it does not establish stated; reporting both forms is dropped. Rejected: both forms reported (a model and slice 11's report for a choice the rider already makes in the question) |
| 6.3 | The skill's day judgement at the save names each day's area for the rider, why the day ends there, its assumptions and uncertainties, provisional or not. The procedure spreads these over §4 (the reason), §6 (provisional, unresolved items) and R-04, and names no day's judgement. | procedure old | P: §6's *Gives* names the day's judgement, written before the save |
| 6.4 | Procedure §6's *Gives*: "an estimated finish time or range". Code gives one time; no range. | a promise not built | X: "or range" dropped |
| 6.5 | Procedure §5: research that undermines a stage boundary is put to the rider and the boundary kept. The skill's merge message has no such item. | one day has no boundary but the route's end | B2 |

Agree: the variant arriving placed, adjustments that never add time, a
settle within a break's reach and further off the rider's line, an only
shop and a longer visit asked, mapped hours a lead, the area stop with its
density, the merge's message with the fill priced by code, a sourced
duration cited.

### §7 the trip as a whole

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 7.1 | Not run by the skill (first pass, row 6). | excluded for a delegated audit no longer planned | B2 (§7 for V1, one day included) |

### §8 validation

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 8.1 | The procedure's loop ends in a pass, a conflict put to the rider, or a partial result; the skill's exit 3 is "fix and validate again", none of the three named (first pass, row 8). | skill misses | S: a check that cannot pass within the constraints goes to the rider; a plan that still fails is a partial result naming its gaps (0.1) |
| 8.2 | Restaging once from §7 and once from §8; rounds, a carried warning with the round it first appeared in (first pass, rows 7 and 8). No code records a round. | procedure ahead of the code, and multi-day in substance | B2; recommendation there: X for V1 but where §10's day-2 correction needs it |

### §9 the save and the report

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 9.1 | The report says which round it comes from, which days were restaged, which rest on inherited research. | as 8.2 | B2 |
| 9.2 | Procedure §9's *Done when*: nothing internal (a check code, an id, a path) in the report. The report's template is code's, and slice 11 is where V1's report drops internal paths, ids and codes (PLAN.md § V1 scope, *Report*). | the template's, not the skill's | none here: slice 11 |
| 9.3 | The skill's two passages the planner writes into the report (why the plan is what it is; what was left out); the procedure's "what the report foregrounds". | the skill's form of the procedure's line | Decided (owner, 2026-12-10), P: "procedure gets an update that clarify that code covers as much report as possible based on plan, then agent fills in details beyond serialized documents (it doesn't have to name specific sections)". §9's agent line now: code writes what the plan and the run's documents hold, the agent what no saved document holds, never over code's part. The skill's two markers stay its form of it; slice 11 redesigns them. Applied |

Agree: saved before validated (first pass, row 9), the template the
planner does not rewrite, a class where the value arises, one name for each
figure, the exports, the weather left to the rider's checklist.

### §10 corrections

| # | Difference | Likely reason | Outcome |
| --- | --- | --- | --- |
| 10.1 | Procedure §10's agent says what differs from the previous version (D-95). The skill's step 10 names the new version, validated and reported, not saying what changed. Route 1 did say it ("Replacement, not addition"). | skill misses | S: one line |

Agree: inside the run, re-entry at the earliest step the change reaches,
the planned stops compared and asked before the selection with the question
ending the turn, a new floor asked, the previous version kept, locks
released in the rider's words.

### Where the rider is asked, side by side

| Point | Procedure | Skill | Difference |
| --- | --- | --- | --- |
| The opening | §1: told what the planner can use and what discovery leaves out; critical gaps asked | step 1: the draft read back, two or three gaps; step 3: what discovery left out in the first summary | 1.1, 1.2 |
| The track | §2: a track unusable or not the trip, asked | none | 2.1 |
| A name | §3.1: where it is, or which of several | the same | none |
| The limits | §4: no variant meets them, the closest miss | the same | none |
| The buffer | §6 (set at §4): stated as theirs to change | step 4: the same, 0 where a stop before a fixed point gives way (D-60) | 4.3 |
| Before research | §4.1: one exchange | step 4.1: one message | decided: (d), two rounds |
| During research | §5: what research does not decide (D-98) | step 5b: the same, in the delegating message | (d) puts the meal and the services there |
| After the merge | §5: contradictions, the fill's proposal, an added place, an undermined boundary | step 5c: the same but the boundary, with sourced durations | 6.5; (d) adds the floors |
| The schedule | §6: an only shop, a longer visit, a dropped settle, a reduced visit unpriced | step 6: the same, and a detour longer than its stop; step 7: a dropped settle at the save | 6.1, 6.2 |
| The trip | §7: a conflict or a partial result | none | 7.1 |
| Validation | §8: a constraint that must change, or a partial result | none | 8.1 |
| The close | the saved plan presented, acceptance awaited | step 10: the same, each day's end in one sentence | none |
| A correction | §10: which stops to keep, before the selection; a new floor | step 10: the same | 10.1 |

## Not tasks yet

- **What can leave the planner's context mid-run** (owner, 2026-12-09:
  "is context compaction operation potential way to optimize planner
  context? does it represent harness neutral operation, in sense that is not
  claude specific?"; and, on a first answer that took it as resuming in a new
  session: "what I meant was methods to remove something from model
  context"). Recorded to analyse, not designed.
  - *Evidence.* 2 of 36 planner sessions under this project were compacted
    by the harness, on 2026-11-27 and 2026-12-09 (a grep of the transcripts
    for the `compact_boundary` event and the skill's launch, 2026-12-09).
    Both single-day; a multi-day run repeats ranking, research and the
    adjustment for each day.
  - *Harness-neutral?* The technique is general: dropping old tool results,
    trimming or summarising history exist in several harnesses and agent
    frameworks. The mechanism is each harness's own (Claude Code compacts by
    summary, automatically or on `/compact`; the Claude API offers its own
    context editing; what the Agent SDK and other harnesses expose is to be
    checked, not assumed). A summary is written by a model and loses detail.
  - *Who removes.* Only the harness, or the code that sends the requests,
    takes content out of a context. The model cannot: an instruction to
    forget or discard something leaves its tokens in place, read again on
    every turn. What removes content, and who acts:

    | Mechanism | Who acts | How it selects | Harness-neutral |
    | --- | --- | --- | --- |
    | Summary compaction (Claude Code, automatic or `/compact`) | the harness | a model rewrites the history; `/compact <instructions>` only steers what the summary keeps | no, and it loses detail |
    | Clearing old tool results (the Claude API's context editing) | the API, configured by the caller | by age, tool or token threshold, never by what a result says | the idea exists elsewhere; the configuration does not carry over |
    | A subagent | the harness | the subagent's whole context ends when it returns; only its result comes back | mostly: most agent harnesses have subagents |
    | Never putting it in | the repository | short responses, a large output written to the run and its path returned | yes |
    | A new session reading the run's documents | the repository and the harness | everything goes; the state comes from the documents | yes, but not what this note asks |

    Which harnesses clear by tool, and how the Agent SDK and Claude Code
    expose it, is to be checked, not assumed.
  - *What the repository can own, whatever the harness.*
    - **What enters the context.** The strongest lever and the neutral one,
      already in use: short responses by default (D-02b), `--field`, the
      `query-*` commands instead of opening a document (D-94).
    - **That clearing is safe.** A mechanism that selects by tool or age
      loses no state where every result it clears can be read again from the
      run: a response a run document holds and a command re-reads, a
      response a later version supersedes (an earlier stage proposal,
      ranking or merge), a document read once for a figure the plan now
      carries. The repository makes the clearing safe; it does not clear.
      Where a harness offers such a mechanism, it is configuration in
      `.claude/` (AGENTS.md § Code boundaries), and a harness without one
      loses nothing.
    - **Bulky work in a subagent.** The research workers already take their
      pages out of the coordinator's context; another bulky step could go
      the same way, a delegation decided on its own evidence.
  - *First measure.* For the 2026-12-09 compacted run: the share of the
    coordinator's context that is tool responses, and of those, how much a
    run document already holds or a later response superseded
    (`scripts/measure/transcript_stats.py` reads what the coordinator read). That share bounds what clearing could save; the
    rest shrinks only by less entering.
  - *Proposed home.* B1's flow marks, per step, what the step needs in
    context and what it leaves behind; slice 10's closing run measures the
    session load and compactions on three days. A design waits for those
    figures (optimised on evidence, not ahead of it), unless the multi-day run is
    compacted.

## What it deliberately leaves out

- Code, and the skill's commands and flags: slice 10.
- Tests, and a repeatable alignment check: slice 10a.
- A run: it ends in documents (a consolidation's exception, PLAN.md
  § Planning the next slice). D2's runs on the new tracks are the
  owner's call.
- Diagrams of the package's structure: slice 10b.
- The report's multi-day layout: slice 11, reading the flow.

## Done when

- The procedure and the skill are each a diagram, single day and multi-day,
  every skill action tagged with its procedure step.
- Every difference between them on one day has one of A4's four outcomes,
  §7's included, and the interpretation rule is stated in the procedure.
- Every procedure step has its multi-day behaviour, and each question in B2
  has an answer as a rule in a sentence, or is named as open with where it is
  decided; a rule that rejected an alternative has its `D-` entry.
- The skill's multi-day diagram is drawn, and each command gap it shows is a
  slice 10 note.
- Every mention of a recorded route's facts in the skill, the procedure and
  the worker definitions is an illustration or has been replaced.
- The diagram methods are judged (D4): described in docs/development/ where
  one proved useful, the reason here where one did not.
- Slice 10's file holds its batches restated, its *Done when*, and the
  scope of its *V1: to confirm* items as the owner decided it.
- The procedure's version is raised, and the repository checks pass
  (`uv run pytest -m repo`).

## Not decided

- Whether A4 finds enough to make the skill's step numbering
  follow the procedure's.
