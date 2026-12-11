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
everything A and B changed in it (owner, 2026-12-10). The renumbering by
tens approved on 2026-12-11 was dropped the same day (§ *Open after the
drawings*, item 1): the procedure's index says a number names a step and
*Takes* gives the order.

### B. Multi-day: the procedure

1. *Done, 2026-12-11: § B1.* **Each step over N days**, over docs/vision.md § Success's exchange
   (3 days, the day-2 correction): what the step does over several days,
   what the rider sees and in which message, which decision is the rider's,
   the agent's or code's. Harness-neutral: no command. Where the flow needs a
   figure, the figure is the code's (slice 10), never the flow's.
2. *Done, 2026-12-11: § B2: the decisions.* **The open questions, each a rule in a sentence** (PLAN.md § Planning
   levels, *Design*), with the slice 10 note it settles or reshapes:
   - *Decided, 2026-12-11 (§ B2: the decisions, batch 1).* who chooses the variant, and how the choice is put if it is the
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
   - *Decided, 2026-12-11 (batch 2, items 8 and 9).* §4.1: one message for every day, or a day at a time;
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
   - a detour to an overnight area: split half and half between the day
     that ends there and the day that starts there, each counting the ride
     between the area and the route (owner, 2026-12-11);
   - which researched stops belong to which day (procedure §6's *Agent
     owns*): on one day the variant has placed them; across days, a stop near
     an overnight area can end day N or start day N+1 (owner, 2026-12-11:
     the line kept, updated with the multi-day rules);
   - which steps depend only on their own day, so could run for every day at
     once (owner, 2026-12-09: a V2 optimisation, docs/plan/future/v2.md
     § *Multi-day: not in the basic version*). Marked, not designed.
3. *Done, 2026-12-11: § B3.* **The procedure written.** The rules B2 settled, in the steps they
   belong to; a `D-` entry for each rule that rejected an alternative
   (docs/documentation.md test 3); the procedure's diagram in its multi-day
   form.

### C. Multi-day: the skill

1. *Done, 2026-12-11: docs/development/workflow/skill.md § Over several days: the target, its gaps G1–G12 for C2.* **The skill's target diagram over N days**, drawn after B3: what it would
   run, where a step loops per day, where the workers run, how the messages
   fall, and which of these A5 allows the skill to shape (three days of stops
   in one message, or not).
2. *Done, 2026-12-11: § C2, notes 1–16.* **The gaps in the commands.** Each place C1 needs a behaviour the code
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
     (no planner). *Taken 2026-12-11: § C2, note 1; discovery was live.*
   - **`merge-research` joins every result in the run**, keyed by place,
     and refuses while any day's newest plan has a topic unanswered (D-71).
     *Decided (B2, batch 4, D-109):* not a merge per day but the trip's one
     store, each merge joining every plan answered in full; findings for
     different dates kept apart; a re-check asked for replacing what it
     names. C1's G7 and G12.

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
2. *Moved, 2026-12-11* (owner: "not sure if D2 is really worth it now, multi
   day tracks are not going to work anyway"): a multi-day run would repeat
   slice 10's known notes (MD-1 to MD-6) at a live cost; its offline part was
   taken in C2 (note 1). The runs go to § *To sync with other slices*. The
   failing `test_the_example_result_names_no_real_place`, from the new
   tracks' waypoint names, was fixed the same day (the test reads "Park" as
   generic and matches whole words). **Runs on the new example tracks**, which no runtime document names:
   `example/multi-day-alt.gpx` (Częstochowa–Kraków, 189.5 km, 1921 m),
   `example/multi-day-short.gpx` (Dolina Baryczy, 137.6 km, 432 m) and
   `example/single-day-alt-loop.gpx` (a 63.2 km loop, which also bears on
   future/v2.md's loop-track note). A planner run is a live cost and runs on
   the owner's go (*Recommendation:* D1 here, the runs when the owner calls
   them).
3. *Done, 2026-12-11: § B1, What each step needs in context (D3), measured.* **What each step needs in context.** B1 marks, per step, what the step
   needs in the coordinator's context and what it leaves behind (§ *Not
   tasks yet*, *What can leave the planner's context mid-run*). Recorded,
   not designed.
4. *Done, 2026-12-11: § D4.* **The diagram methods judged** by their use in A4, B and C (owner,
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
5. *Done, 2026-12-11, the owner's answers recorded in slice 10:* slice 10 rewritten to
   stand alone (its rules, gaps G1–G12 as notes in batches A–E, the skill
   rule by rule, a proposed *Done when* and example request); the
   *V1: to confirm* items and those two put to the owner. **Slice 10 restated**, last, reading A–C. Its batches A–E reread: a note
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

## The owner's notes in the procedure (2026-12-11)

Notes the owner left in the procedure's text, read against the specification
and sorted. The rows settled for one day were applied the same day; the
notes for B2 were moved here from the procedure, which a planning run reads,
in the owner's words:

- stages.md §4, at "take the conflict to the user with the variants that come
  closest": "should user get alternatives at this point or wait until more
  data is provided?" (row 8)
- stages.md §4, after the locks: "imho before going to next steps initial
  number of days and start/end should be known" (row 6)
- stages.md §4, at the end: "there is a potential multi step decision
  (probably placing stops has similar logic, planning brings in more user
  decisions that "fix" plan and refine final one), when user expects to get
  route split in set number of days it is simpler, than when this number has
  to be derived from limit and overnight areas. Where is this going to
  happen?" (row 6)
- research.md, before §4.1: "besides research quota, this should scale
  reasonably well with multiple days. On the other hand it can overwhelm user
  with mixed information about multiple days, similar story as user placing
  stops for day. How to organize work and communication: resolve days fully
  (depth first) or allow parallel research (breadth first)? Both have pros and
  cons. btw. I think clamping all days into one question is not best idea,
  I'm sure you can run some tests on that." (row 7)
- validation.md §7, at its heading: "not sure, how skill addressed it now?
  but in practice this should show user draft plan and comments. It's
  possible that it makes more sense after validation or overlaps validation
  to some degree. Either it didn't happen at all or in test runs it was a
  stage when rider is asked to accept or adjust plan." (row 9)
- validation.md §7's *Agent owns*, after "whether the plan answers the
  request that was made": "part of that can be in code" (row 9)
- validation.md §8, at its heading: "it suggests 7 could be parallel? not
  sure about impact" (row 9)

| # | Note | Finding | Outcome |
| --- | --- | --- | --- |
| 1 | stages.md §4: "a straight-line offset is never reported as a detour cost", against detours priced as time | Stale wording: a detour is twice the straight-line offset (D-49), in minutes, summed into the day and labelled a lower bound (D-86). The invariant's intent, never the offset itself as the cost, holds | Applied: the cost of an off-route place is time, out and back, a lower bound said to be one (D-49, D-86); unknown where not derived. Multi-day: an overnight area's detour split half and half between its two days (owner), B2 |
| 2 | stages.md §4's *Done when*: "more than the route table's bin", what it means | 1 km: the route table has a row per kilometre, and `off_preferred_days_give_a_reason` warns past one row (specification stages.md, D-59). Proposed: "more than a kilometre" | Owner: neither; the figure is the specification's. Applied: "by more than the specification allows (D-59)" |
| 3 | stops.md §6's *Agent owns*: "which researched stops belong to which day", when the variant already placed them | On one day the variant decides it; the agent's choices are keep, decline, settle | Owner: kept, updated with the multi-day rules: B2 (a stop near an overnight area) |
| 4 | stops.md: time in a dense area a better stop, "is that a spec?" | The checkable part is: D-25 (an area stop names its measured density, and a check fails without it) and A-18 (an area break's window). The judgement that an area beats one visit stays the procedure's | Applied: D-25 cited at "measured and reported, not asserted" |
| 5 | validation.md §7's *Takes*: "why are lessons relevant?" | lessons.md holds one lesson, L-08, about research sources; §6 and the research worker cite it already. Nothing in it judges a trip | Applied: lessons dropped from §7's *Takes*; lessons.md's "the review reads the lessons here" became: a step or entry resting on a lesson cites it where it applies |
| 6 | stages.md: the day count and each day's start and end known before the next steps; a fixed day count against one derived from the limits and the overnight areas | The owner's position of 2026-12-10, a two-step decision at §4: the split pinned by the rider, then the days filled | B2 (who chooses the variant) |
| 7 | research.md: depth first or breadth first across days; all days in one question not the best idea, to test | No multi-day run is recorded, so a planner trial has nothing to restart from; a D2 run on `multi-day-short.gpx` would give one, on the owner's go. Proposed: the skeleton breadth first (count, split, areas), the days depth first, the next day's ranking and prefetch running while the rider answers; the retrieval cap per run today (D-36) to settle per day or per trip | B2 (§4.1 per day; the order across days) |
| 8 | stages.md: alternatives when no variant meets the limits, now or once more is known | A distance or climbing miss is final at §4; a time miss moves with the stops. Proposed: both at §4, a time miss said to rest on assumed stops | B2 |
| 9 | validation.md §7: what the skill does with it; a draft plan with comments for the rider, maybe after validation or overlapping it; part of it can be code; §7 and §8 in parallel | The skill excludes §7; in the runs the close, where the rider accepts or adjusts, stood in for it. Proposed: code computes the figures across days, the planner judges on them beside §8's checks on the same saved plan, one message gives the draft, the verdicts and the judgement | B2 (§7 for V1) |
| 10 | validation.md §8: the path where a hard limit fails was never exercised | True of every recorded run | Approved: a slice 10 note (§ *To sync with other slices*) |
| 11 | validation.md §9: what only the agent writes limits a report generated wholly by code | — | Approved: slice 11 (§ *To sync with other slices*) |
| 12 | index.md: steps numbered by tens, a number prefix in the file names | — | Approved, then dropped (owner, 2026-12-11: "yes drop it"): the index says a number names a step and *Takes* gives the order (§ *Open after the drawings*, item 1) |

## B1: each step over several days (2026-12-11)

Procedure 1.9v walked over two trips, harness-neutral: no command, flag or
file. It describes a flow and changes no procedure text; what it cannot settle
goes to B2 (§ *What the walk leaves to B2*). A figure the flow needs is
code's (slice 10), never the flow's.

### The working rules the walk starts from

To be confirmed or replaced in B2; each is where the walk would break without
one.

- **W1. The rider pins the split before any day is filled** (owner,
  2026-12-10: "rider will have to get options for overnight area first to pin
  staging variant with specific day split, then update days scope").
- **W2. The outline breadth first, the days depth first.** The day count, the
  split and the overnight areas are one decision about the whole trip. Each
  day's rounds, research and schedule then follow one day at a time, the next
  day's work that needs no answer (its ranking, its prefetch) running while
  the rider answers about the current one (procedure § How to read a step,
  *What a harness may shape*; user-input.md § *When to ask*).
- **W3. A pinned boundary is not moved by a step.** A later step whose result
  would move one puts the conflict to the rider: another split, or a way out
  inside the day (owner, 2026-12-10: "pushing over day limits either makes
  rider to approve staging variants change or suggest alternative solution").

### Walk 1: the day count stated

docs/vision.md § Success's exchange. The request: «Plan this track over three
days. Start at 09:00, except on Day 1 when I can leave at 11:00. Prefer
around 70 km per day, never exceed 90 km, and leave time for historic
sites.» The correction, against the plan: «Keep the overnight area, start
Day 2 at 10:00, add this attraction, and stay within the daily time limit.»

**What the rider sees, in order.** One line is one message from the planner
and the rider's answer to it.

1. **The opening (§1, beside §2 and §3).** What planning starts from: three
   days, starts 11:00 / 09:00 / 09:00, 70 km preferred and 90 km max, historic
   sites, the start date assumed tomorrow; what the planner can use; what
   discovery left out. No time limit and no latest finish are stated, and the
   correction will name "the daily time limit": a gap §4's split builds on,
   asked here (*When to ask*: an unclear point asked early).
2. **The outline (§4).** The 3-day splits, each day with its distance,
   climbing, riding time and finish against its own start, the area it ends
   in and what the area offers, a boundary's reason where it misses 70 km,
   the limits each breaks, and how many historic sites the ranking holds per
   day. One recommended, with why and what the others give up (D-59). The
   rider pins one, or names another area.
3. **Day 1, the sights** (§4.1, first round): day 1's stops, the sights
   selection, the readings about the rider's stops, the room and the fill
   («leave time for historic sites» is the rider's word for it), dusk told.
4. **Day 1, the meal and the services** (§4.1, second round), while day 1's
   sights research runs.
5. **Day 1, after its merge** (§5): contradictions, the fill's proposal,
   an added place, the effort floor, a pinned boundary research undermined.
6. to 11. **Days 2 and 3**, the same three messages each.
12. **The plan** (§6 judgements, §7, §8, §9): the saved plan, its checks'
    outcome, the judgement of the trip, each day's end in a sentence. The
    rider accepts or corrects.
13. **The day-2 correction** (§10), and the messages it needs (below).

Twelve answers before the plan, against route 1's four or five on one day.
The count is B2's (Q6).

**Each step.**

| Step | Over N days | The rider sees | Decides | A pinned boundary |
| --- | --- | --- | --- | --- |
| §0 the run | One run for the trip | — | — | — |
| §1 the request | Once for the trip. Day dates from the start date; a start time per day; the limits trip-wide, the buffer and a margin before a fixed point too today (slice 10, batch B) | Message 1 | Code: dates and start times. Agent: hard or preference, the gaps. Rider: the gaps asked. A stated day count is the rider's; whether hard or a preference is open (Q2) | Not yet pinned. A locked day end ("Day 2 ends in X") is recorded in the rider's words |
| §2 the route | Once. Its verdict reads the length against the trip described; whether three days can cover it is §4's (D-57) | Only a mismatch | Agent | — |
| §3 discovery | Once, the whole route: gaps and density measured once and only assigned to days later (as the procedure has it). More than one day asks for the overnight kind | Nothing but message 1's left-out line | Code | — |
| §3.1 what the rider named | Once, every line. A line can name a day ("on day 2", "Day 2 ends in X") | Where-is questions, trip-wide, before the outline | Code matches; agent reads; rider chooses among several | A locked day end is a boundary constraint for §4, not a stop (MD-6) |
| §4 stages | Twice. **The outline**: every split of the stated count, per day what a choice is made from (C2's overview). **The days**: the pinned split computed in full, its stops placed | Message 2 | Code: the splits, each day's load against its own start (MD-2), the limits broken, the overnight detour (owner: half to each of the two days). Agent: recommendation and reason; the buffer, stated as the rider's. **Rider: the pin** (W1; today the agent's, procedure §4) | Pinned here |
| §4.1 before research | Per day, two rounds each (decision 1 (d)). A trip-wide answer («historic sites» filling the room) covers every day it fits, and a later day's round tells what it gave rather than asks again (Q5) | Messages 3–4, 6–7, 9–10 | As on one day | A fill or an added stop that breaks the day's limit: W3 |
| §5 research | Per day and topic: a research plan, briefs and a merge per day (MD-3), within a cap per day (MD-4). Day N+1's ranking and prefetch run while the rider answers about day N | Messages 5, 8, 11 | As on one day | Research that undermines the area: told, boundary kept, restaging the rider's (procedure §5 already) |
| §6 the schedule | Per day, after its merge. A day's judgement names its area and why it ends there: the reason the rider saw at the pin (A4 row 4.2) | A question only (an only shop, a longer visit, a detour longer than its stop) | As on one day | A visit asking for more than its break recomputes that day under the pin; breaking the limit: W3. A stop near a boundary: whose day (Q10) |
| §7 the trip | Once, after every day. Code: load per day, stops and interests per day, the last day's length. Agent: the judgement on them | Message 12 | Agent judges; **restaging becomes the rider's** (Q7) | Restaging moves the pin: proposed to the rider |
| §8 validation | Once, every day's checks and the trip's | Message 12 | Code | A hard limit failing on a day: W3, then a partial result |
| §9 save and report | One plan, one report, an export per day | Message 12 | Code, agent's part | — |
| §10 correction | Re-entry at the earliest step the change reaches, for the days it reaches | Below | Below | Below |

**The day-2 correction.**

- *Reading it.* "Keep the overnight area": day 2 has two, its start (day 1's
  end) and its end. Read against the plan; asked if it could be either
  (user-input.md). Under W1 both are already pinned, so it confirms what
  holds and asks nothing. "Start Day 2 at 10:00": a start override, an hour
  less on day 2. "Add this attraction": a request line, its day the one whose
  span holds it, asked where it lies near a boundary (Q10). "Stay within the
  daily time limit": the request states none; message 1 should have found it
  (D5's flag on the example).
- *What re-runs.* §1, a request version; §3.1 for the attraction; §4 for
  day 2 alone, under the pin (decision 2 (c)); the comparison with the last
  plan (D-89): day 2's stops lost or changed put to the rider before the
  selection; §4.1's sights round for day 2, the attraction only; §5 for day 2,
  the attraction researched as the rider's; §6 for day 2; §7 and §8 for the
  trip; §9, a new version saying what differs (D-95).
- *What is kept.* Days 1 and 3 as they were, their research inherited with
  its sources and retrieval times (procedure §7's *Done when*).
- *If day 2 now breaks its time limit.* W3, with the re-pin excluded by the
  rider's own words: a shorter visit (its reduced form, §6), a stop dropped,
  the buffer spent, or the attraction on another day where its position
  allows. The procedure has no rule that a rider's "keep" removes an option
  from a conflict (Q9).
- *The rider sees.* The comparison's question where a stop is lost, the
  attraction's research question, the merge if research found a
  contradiction, the new plan saying day 2 changed and days 1 and 3 did not.
  Three to four messages.

### Walk 2: the day count derived

`example/multi-day-short.gpx` (137.6 km, 432 m), a request stating no count:
«about 60 km a day, never more than 80, start 09:00». One day is over 80 km;
two days are 68.8 km each, about 9 km over the preference; three are 45.9 km,
about 14 short. Both are within the max; which counts are permitted, four days among them or not, is code's (§4).

What changes against walk 1 is only §4's outline, the owner's "multi step
decision" (note row 6):

- The outline shows a count and a split at once: per count, the splits and
  their areas, the areas of two days and of three sharing none. The rider
  pins both in one answer, or answers the count first and sees that count's
  splits in a second message (Q3).
- A preference missed either way is a boundary reason on every day of both
  counts; what decides is what the areas offer and what the rider wants of
  the trip, which the outline has to show (Q3).
- Once the count and the split are pinned, the walk is walk 1's.

A count stated in §1 and one the rider picks at §4 end in the same pinned
split. Nothing after §4 needs to know which it was.

### Where a pinned boundary would move

Every point in the walk whose result would move a pinned day end, each a
conflict under W3. The owner asked for the edge cases of the kind (B2's first
question):

| Where | What moves it | Ways out, besides another split |
| --- | --- | --- |
| §4.1 | A fill or an added stop the day cannot hold | Fewer minutes; the stop on another day; declined |
| §5 | Research finds the area without what a night needs | Told, kept (procedure §5); a re-pin as a correction |
| §6 | A visit asking for more than its break | Its reduced form (§6); another stop shortened |
| §7 | The judgement finds the trip badly spread | Proposed to the rider, never applied |
| §8 | A hard limit fails on a day | A constraint changed by the rider; a partial result |
| §10 | A later start, an added stop, a limit stated late | As §4.1 and §6; the re-pin only where the rider did not keep the area |
| §1 after the pin | A limit or a day count changed | The outline again: every pin is reopened, or only the days the change reaches (Q8) |

### What the walk leaves to B2

Each with the place it came up. They join B2's list; B2 puts them in batches
with a recommendation each. Q1–Q3, Q7, Q8 and Q12 decided: § B2: the
decisions, batch 1; Q4–Q6 and the order across days, batch 2; Q9–Q11, batch 3. Q13 marked only.

1. **The pin's record.** Recorded as the rider's locked day ends, in their
   words, every later proposal keeps them, and "keep the overnight area" is
   already true. That is MD-6's mechanism: a locked day end kept as a
   boundary becomes a precondition of W1, not a V1 option (§4, §10).
2. **A stated day count, hard or preference** (§1). Hard, a route three days
   cannot cover is a conflict at the outline; a preference, the outline may
   offer another count.
3. **The outline** (§4): what it shows per day (the table's §4 row: load
   against its own start, area and what it offers, the boundary's reason,
   the limits broken, the interests the day holds), and with a derived count,
   one message or two (walk 2). It is the shape of C2's overview.
4. **Limits per day beyond the start time** (§1): a latest finish or a buffer
   for one day, as slice 10's batch B proposes for the buffer; asked at §1
   where the rider names a day.
5. **A trip-wide answer covering several days** (§4.1): one answer about the
   fill, the meal pattern or a kind of stop applied to every day it fits, a
   later day told what it gave.
6. **The number of exchanges** (§4.1, §5): twelve before the plan in walk 1.
   Alternatives: day N's merge and day N+1's first round in one message,
   under two headings, ten; or a topic across days, which the owner's note
   advises against ("I think clamping all days into one question is not best
   idea"). Evidence: a D2 run on `multi-day-short.gpx`, on the owner's go.
7. **Restaging is the rider's** (§7, §8). With the split pinned by the
   rider, "take another candidate set from §4" is a proposal to them, entered
   as a correction. Then §7–§9's rounds (A4 rows 7, 8.2, 9.1) may reduce to
   request versions and the research a day inherited.
8. **A change to the request after the pin** (§1, §10): every pin reopened,
   or only the days the change reaches.
9. **A rider's "keep" in a conflict** (§10): a boundary the rider just said
   to keep is not offered back as a way out.
10. **A stop near a boundary** (§4.1, §6, §10): the end of day N or the start
    of day N+1, with procedure §6's "which researched stops belong to which
    day" (owner, 2026-12-11).
11. **The overnight area's services** (§5): the area's evening is day N's,
    its morning day N+1's; which day's services research covers it, with the
    overnight detour split half and half (owner, 2026-12-11).
12. **Interests spread across days** (§4, §7): shown at the outline, so the
    pin weighs it, rather than found by §7 after every day is filled.
13. **Days independent after the pin** (§4.1–§6): once the split is pinned, a
    day's rounds, research and schedule read only its own span, the start
    time and the trip-wide answers. Marked, not designed: future/v2.md's
    days planned in parallel.

And for the code, to C2: the outline as `propose-stages`' overview; each day
against its own start (MD-2) and the rider's stops (MD-1) in the split; the
locked day end (MD-6); research per day (MD-3, MD-4); a day recomputed alone
under the pin; the overnight detour per day.

### The outline built from overnight areas (owner, 2026-12-11)

The direction for Q3 (the outline) and Q12 (interests across days). The
owner: "Area and density information could help to give initial guess, for
example 2 days trip overnight options at x km, y km, z km, where x km is
closest to limit based split or 50% of route, but small number of options,
y km has more options + gives options for activities after ride but requires
2 km detour and makes 2nd day much shorter, z km average options + single
store to resupply but load per day (km + elevation gain) suggest reasonable
split. This can be another decision funnel discussed with user considering
preferences - even load vs bigger settlement overnight etc."

So the split is built from the candidate overnight areas, not from distance
with an area looked up at each day's end, and the rider pins it by its areas
(W1). Settled with the owner:

1. **Code states each overnight area's facts and weighs no preference.** Per
   area: its km and how far it lies from the even or limit-based split; both
   days' loads with it (distance, climbing, riding time against each day's
   own start) and the limits they break; the mapped overnight places in it;
   food and a shop for the evening and the next morning; the density of
   things to see near it; its detour as time, half on each day. A weighting of
   even load against a bigger settlement would choose for the rider.
2. **The agent states each area in the rider's terms and recommends one**,
   against the preferences the request states, saying which (D-59).
3. **A starting split, refined with the rider, as stops are** (owner: "as
   with stop placement there is starting point which rider refines with
   planner. imho propose stages needs capability to calculate more specific
   variants instead of multiple generic propositions"). Code proposes one
   split and, per day end, the other overnight areas within reach with their
   facts. The rider moves a day end to one of them; code computes that split
   alone, the following days' loads and their areas with it. Where the rider
   weighs alternatives, code may give two or three splits recomputed side by
   side, to track them; it does not set out to enumerate splits, nor splits
   for other day counts (owner, 2026-12-11: "it can provide 2-3 recalculated
   splits if required to track alternatives, but shouldn't focus on
   calculating splits for different day count").
4. **An area is what is proposed** (docs/vision.md § Non-negotiables,
   *Overnight means an area*; R-04). A count of mapped overnight places says
   that places are mapped there, never that a bed is available, and the
   outline says so.
5. **Things to see near an area are a density, nothing checked** (owner): a
   cluster with a significant count, unresearched. The day's plan takes it
   as a stop after the ride, or ranking takes candidates near the area; their
   research in depth is V2's (future/v2.md, extended research).

Open:

- **How many overnight areas a day end offers.** The owner's first take, not
  settled ("I'm not 100% sure yet"): the starting split from the limits and
  the effort model, then one or two other areas per day end, and the rider
  adjusts. A starting figure, as A-20's three backups are, checked on a run.
- **The day count, where the request states none** (walk 2). The owner: the
  decision "should be simple considering limits and basic question to answer
  to narrow down planning scenario". Proposed as a starting point (owner:
  "a is fair starting point"): one message, a line per permitted count with
  its starting split, the other areas for the recommended count only, so the
  count is a simple question answered with the nights in view. Two things to
  check: a stated assumption may already rule a count out (three days of
  46 km against a 60 km preference), so the message holds fewer counts; and
  on a long trip (five days) the message may be too much, and the count
  asked alone first.

For C2, the code side: the overnight area a candidate of its own with the
facts above; `propose-stages` proposing one split and computing a split the
rider asked for (decision 2 (c) and C2's overview, both narrowed to this);
slice 10 batch C's open "a new command or a variant property" for the area.

### What each step needs in context (D3)

Recorded, not designed (§ *Not tasks yet*).

- **§1–§3.1**: the request, the route's summary, discovery's figures. Kept
  for the run.
- **§4**: the outline, small; the full variants only for the pinned split.
- **Day N, §4.1–§6**: its ranking, rounds, research and merge. Once its
  judgement is saved, its documents hold it, and nothing of it is read again
  until §7 and §8 read the day's summary. The boundary between days is where
  a harness's clearing would lose least.
- **§7, §8**: each day's summary and code's figures across days.
- **§10**: the days the change reaches; the others by their summary.

So the coordinator's load grows with the day in hand, not with the trip,
where a harness clears between days.

**Measured, 2026-12-11 (D3).** The 2026-12-09 planner session (run
`20261209T160114Z-single-day`, one day, Sonnet 5.5), by
`scripts/measure/transcript_stats.py`:

| What | Size |
| --- | --- |
| Context at the first call | 42k tokens: the harness 29k, the skill 12.6k |
| Context at its largest | 218k tokens, 100 turns |
| Every tool result, summed | 214 KB, about 55k tokens over 112 calls |
| The model's own output, summed | 78k tokens |
| Procedure documents read | 43 KB, about 11k tokens, 5 reads |

- *Tool results are at most a quarter of the peak*, and every large one can
  be read again from the run or the repository: `schema` (18 KB, one call
  piped to `grep`), procedure files (research.md 13 KB, validation.md
  10 KB), `report-v1.md` (12 KB), `rank-candidates` (9.5 KB, its ranking
  document), `merge-research` (7.5 KB), `propose-stages` (7 KB). Clearing
  old tool results would lose no state and save at most about 55k tokens of
  218k; the larger share is the model's own output, which no tool-result
  clearing touches.
- *One waste found:* `append-note` returned 9.1 KB for one call, its note
  echoed back. To slice 11a (§ *The commands reviewed*): a write command
  returns what it wrote by path and size, not the text it was sent.
- *Over three days, an estimate, not a measure:* per day, the ranking,
  queries, merge, prefetch, research plans, worker saves and adjustment came
  to about 45 KB (12k tokens) of tool results on route 1, and the outline's
  `propose-stages` response is 34 KB with 3 days stated (§ C2, note 1)
  against route 1's 7 KB. So a 3-day run adds roughly 2 × (12k + the day's
  own output) to the peak: some 300k tokens, measured at slice 10's closing
  run.
- *Correction to § Not tasks yet, What can leave the planner's context:*
  the 2026-12-09 planner session shows no `compact_boundary`. The sessions
  compacted that week are development sessions (`/dev`, 2026-12-03 and
  2026-12-09). Which planner sessions were ever compacted is rechecked
  before a design rests on it.
- *What it leaves to slice 10's closing run:* the same table on three days;
  whether the boundary between days is where the load falls; whether the
  harness compacts. A design waits for those figures, as the note says.

## B2: the decisions

Each a rule in a sentence, with the case and what it settles. Written into
the procedure in B3, with a `D-` entry where a rule rejected an alternative.

### Batch 1: the pin (2026-12-11, all approved by the owner)

1. **The pin is the rider's locked day end** (B1, Q1; B2's "who chooses the
   variant"). *Rule:* the rider pins the split by its overnight areas, and
   each night they pick is a locked line in the request, in their words ("Day
   1 ends in Ashford"), which every later proposal keeps as a boundary.
   - *What it settles.* The variant's choice moves from the agent to the
     rider for the split (A4 row 4.4); a correction's "keep the overnight
     area" is already true; a pin leaves only in the rider's words (D-72).
     MD-6, a locked day end kept as a boundary, becomes a precondition of
     multi-day rather than a V1 option.
   - *How it would be built* (for slice 10, a direction, not a design):

     | Piece | Today | With the pin |
     | --- | --- | --- |
     | The record | `locked_decisions` holds the rider's lines; a request version carries them, a dropped one is released in the rider's words (D-72, `request_versions.py`) | The agent writes the rider's pick as a locked line quoting them, a new request version. No new field |
     | The reading (§3.1) | A locked line is read only as a stop: "Day 2 ends in X" a 0–36 min stop, no boundary moved (MD-6's replay) | A day-end reading: a day number and the overnight area it names, resolved to one of discovery's areas (`StageArea`); unresolved, it is reported as today (`stage_constraint_unplaced`) |
     | The split (§4) | `day_split.split_days` picks each end by strategy from `day_ends` | A resolved day end is fixed; the split runs only between fixed ends, and with every end pinned code computes the days. A pinned day breaking a hard limit is returned flagged, never moved: the conflict (W3) |
     | The outline's alternatives | `_nearest_end` keeps one area per target, ties to the larger count | Per day end, the areas within reach with their facts (§ *The outline built from overnight areas*): a new view over `day_ends` |
     | The overnight detour | Left out of the day's limit recheck (slice 10, batch B) | Half on each day: the ride out ends day N, the ride back starts day N+1 |
     | The check | None | Each pinned day end is the plan's boundary or reported as not served: MD-6's `test_a_locked_day_end_is_a_boundary_or_is_reported` |

2. **A stated day count is a lock** (Q2). *Rule:* a day count is the
   rider's, like a locked decision, not a limit: only the rider changes it,
   and the planner offers another count only where the hard limits cannot be
   met with it, as a conflict with the closest splits (procedure §4). How
   firm it is follows the rider's words: "over three days" is a lock; "two or
   three days" narrows the outline to those counts; "about three days" is a
   preference, and the outline may show two or four beside three. A count
   picked at the outline (walk 2) is recorded the same way.
   - *Why not a limit.* A limit describes a day, and a preferred one may be
     missed with a reason; the count describes the trip, and a planner
     changing it remakes the trip. The owner's case: "preference/limit like
     60 km per day example, it can be changed when rider wants, on the other
     hand it's also like locked decision to same degree".
3. **The outline** (Q3, Q12): § *The outline built from overnight areas*.
   Open there: how many areas a day end offers; the day count's question
   with a derived count.
4. **Restaging is proposed to the rider and applied as a correction** (Q7;
   A4 rows 7, 8.2, 9.1; B2's §7 question in part).
   - *The case.* Three days, nights pinned at km 70 and km 120 of 145. Every
     day filled and saved; §7 finds day 3 25 km with nothing on it, and the
     four historic sites the rider kept all on day 1: the last day is what
     remained. Today the agent takes another variant from §4 (km 55 and 105),
     runs §6 again, keeps the research the new days reach, and records a
     round: the day ends change without the rider. With the pin, the agent
     proposes: "moving night 2 to the town at km 105 makes days 2 and 3 about
     40 km each and puts the castle on day 3; the area at km 105 has not been
     researched." The rider's yes is a correction: the old lock released in
     their words, the new one locked, a request version; days 2 and 3
     recomputed, their moved stops asked before the selection (D-89), only
     what is new researched.
   - *Rule:* a restaging from §7 or §8 is the agent's proposal, never
     applied; the rider's yes enters as a correction (§10).
   - *What it leaves of the rounds.* The request and plan versions say what
     changed and when; the one fact left is per day: the plan version its
     research was inherited from, with its sources and retrieval times. Kept;
     the round counter and the bound (one restaging from §7, one from §8)
     dropped, the rider's decision standing in for the bound. A4 rows 8.2 and
     9.1 follow: X for the rounds, the inherited research kept.
5. **A change after the pin keeps the pins** (Q8). *Rule:* every pin holds
   until the rider releases it; the change reaches what its kind reaches, and
   a re-pin is offered, never applied:

   | Change | Reaches | The rider asked |
   | --- | --- | --- |
   | One day: a start time, a stop, a limit for that day | That day, under its pins | Only on a conflict: a way out inside the day, or a re-pin |
   | The trip's pacing: the average speed, the buffer | Every day, under the pins | The planner says how it applied it ("keeping your nights; day 2 becomes 7 h 10 against your 7 h"); asked where a day breaks a limit, or where the pins now give clearly uneven days, a re-pin offered |
   | The trip's frame: the day count, the track | The outline again | The old pins released in the rider's words, then pinned again |

   The owner's case: "change in avg speed can influence deadline per day and
   kms but user may want to keep pinned variant": the middle row.

### Batch 2: how the days are worked through (2026-12-11, approved by the owner)

6. **A limit stated for a day overrides the trip's on that day** (Q4).
   *Rule:* every limit has the trip's value and, where the rider states one
   for a day, that day's, as the start time has today; a day's limit is
   checked like any other. Asked at §1 where the rider names a day, and at
   §10.
   - *The case.* Slice 10 batch B: a buffer the rider spends on day 1's
     stops is lowered on every day. "Start Day 2 at 10:00" (docs/vision.md)
     works only because the start time is the one limit with a value per day.
   - *Rejected:* a per-day statement kept as a note the planner reasons with
     (a "by 16:00 on day 3" nothing checks is the deadline a rider most needs
     checked); overrides for the time limits only (two rules, and "day 1 at
     most 40 km" shapes the outline before the pin).
   - *Backward compatible* (owner): the trip's values stay where they are; a
     request with no day's value reads as today.
   - *Effort:* a request field and the per-day lookup the start time has;
     slice 10, batch B.
7. **An answer worded for the trip covers every day it fits** (Q5). *Rule:*
   the planner reads whether an answer is about one day or the trip and says
   which; a trip's answer applies to every day it fits, and a later day is
   told what it gave and asked only what it left. A fill answered for the trip
   carries a figure that applies per day ("all of the room", "half", "about
   an hour") against each day's room as code computes it, since a yes without
   minutes cannot reach a day (D-68).
   - *The case.* Walk 1's «leave time for historic sites»: without the rule,
     days 2 and 3 are each asked the same fill question.
   - *Rejected:* every day asking its own (the same question three times);
     trip-wide questions at the outline (asked before the stops they are about,
     and before what depends on them is next).
   - Owner: "good enough for start".
8. **The order across days is the procedure's; the grouping of messages is
   the harness's** (Q6). *Rule:* day by day, each day's two rounds then its
   merge, each question asked when what depends on it is next; a round with
   nothing to ask is told in the next message, not given a turn of its own.
   Whether day N's merge and day N+1's first round share a message is the
   skill's to shape (procedure § How to read a step, *What a harness may
   shape*).
   - *The case.* Walk 1: twelve answers before the plan, strictly a day per
     message; ten with the join; fewer with item 7, where days 2 and 3 have
     little left to ask. Route 1's timings: the rider answered in 4–6 min,
     the sights worker about 2 min 50 s, services about 1 min.
   - *Rejected:* a topic across every day in one message (owner's note: "I
     think clamping all days into one question is not best idea").
   - *To measure* (owner: "it needs experiments and data collection to take
     better decision"): below.
9. **Ranking and the prefetch for every day once the split is pinned;
   research per day as each day is answered** (the order across days). *Rule:*
   once the split is pinned, every day's ranking and prefetch run, since they
   read only the pinned spans; a day's research plan and workers follow its
   rounds, one day's workers may run beside another's, and each day has its
   merge. A ranking computed early is computed again only where a later answer
   changes what it reads (a trip's decline of a kind, a re-pin).
   - *Rejected:* strictly sequential (the rider waits on ranking and the
     prefetch every day); every day's research after every day's rounds (day
     1's research waits for day 3's answers).
   - *Needs:* MD-3 (a research plan per day, standing together) and the cap
     per day (MD-4), both slice 10's.
   - Owner: "prefetch and ranking for sure, next activities may be too much
     mixed info at once but lets start this way, again need some
     experiments".

**To measure, for items 8 and 9.** The first multi-day runs (D2's on
`multi-day-short.gpx`, on the owner's go; slice 10's closing run) record, per
run: the rider's answers before the first plan, and how many were questions
and how many only told; the time the rider waited for each message, and on
what (a worker, the merge, ranking); where one message held two days, and
whether the rider's answer mixed them up or asked what a figure belonged to;
the workers that ran beside one another. What a run review needs to read
these from a run (its dialogue and events) is checked with the first run, and
a tool proposed only where reading them by hand repeats.

### Batch 3: the edges of a day (2026-12-11)

10. **A rider's "keep" in a conflict** (Q9; approved). *Rule:* where the
    ways out inside a day fall short, moving a night the rider asked to keep
    is offered last, said as going against their words ("you asked to keep
    Millbrook; the only way within 7 h is to move it"), never left out.
    - *The case.* Walk 1's correction: day 2 an hour later and the
      attraction added; a shorter visit and a dropped stop still leave it
      over its time limit.
    - *Rejected:* never offering it after a keep: the rider would not learn
      the one option that fits, and a set of options put to the rider is
      whole or names what it left out (user-input.md, A4 row 5.3).
    - Owner: "overall overnight options sort of expands buffer and give more
      flexibility in planning": the other areas near a pinned night are a
      reserve the day can draw on, put to the rider as such.
11. **A stop in the area a day ends in is the evening of the day that
    arrives** (Q10; approved). *Rule:* a stop inside the pinned overnight
    area is the arriving day's, after the ride, counted as time off the bike
    at the day's end, outside its riding limit and inside the rider's day
    (D-39); the next morning only where the rider states it ("before we ride
    on"), as their line. Asked only where it matters: hours that suit the
    morning, an evening past dusk.
    - *The case.* Night 1 pinned at Ashford, km 74, its old centre a cluster
      of sights. Today a stop at a day's end is the next morning's (MD-8,
      a known V2 issue), so an evening visit lands on the wrong day.
    - *Rejected:* the next morning as a V1 known issue; asking the rider
      every time.
    - *Effort:* placement, slice 10; it brings MD-8's evening half into V1.
    - Procedure §6's "which researched stops belong to which day" takes this
      rule (owner, 2026-12-11, note row 3).

12. **The overnight area's services: the rider's ask in V1** (Q11;
    approved). *Rule:* a sight in the area is a stop of the day it falls on
    (item 11) and researched with it; the next morning's shop is day N+1's
    first stretch, under D-88's backups; the evening's food and any other
    service at the area are researched where the rider asks for them (D-88's
    "or where the rider asked for one"), and otherwise told as the area's
    mapped counts. No trigger of its own in V1.
    - *The case.* The owner: "it was already triggered manually in previous
      runs when requested both end of day and morning supplies, maybe that
      is why more specific version is marked V2".
    - *The gap left.* No evening meal is modelled; a trigger for the
      arriving day's evening food, where the area holds one food place or
      none, is V2's, with R-04's nearby services (slice 10 batch C, MD-7).
      The morning shop's opening hour against day N+1's start is a claim its
      brief already carries where the shop is researched.
13. **§7 in V1: code's table across days and the planner's judgement, shown
    with the plan** (B2's §7 question; approved, the owner: "agree with
    smaller V1 scope, and V2 tasks to track wider audit"). *Rule:* code
    gives per day the load (distance, climbing, riding time against its
    start), the rider's interests and stops kept, and where it ends; the
    planner records a judgement on it (the effort across days, interests
    spread or crowded, the last day an arrival, the request answered) and
    either changes nothing, saying so, or proposes a change the rider decides
    (item 4). §7 and §8 both read the saved plan and may run together; the
    rider gets one message: the plan, the checks' outcome, the judgement,
    each day's end in a sentence. On one day: whether the plan gives what the
    request asked, and whether the ride ends in an arrival.
    - *The case* (figures invented): days of 72, 68 and 25 km, 900, 400 and
      100 m, 4, 1 and 0 sights kept, day 1 starting latest; "the hardest day
      is the first, which also starts latest; day 3 is a short ride to your
      train with nothing on it; moving night 2 to Hill Manor would give day 3
      the castle and an hour less on day 1. Shall I?"
    - *Rejected:* §7 left out with the report naming it (a trip nobody
      judged falls short of acceptance's complete multi-day plan); a
      delegated audit (V2: § *To sync with other slices*).
    - *Effort:* the figures across days, slice 10; the skill drops its
      exclusion of §7.
14. **The day-2 correction changes what it reaches** (B2's §10 question;
    approved, the owner: "b focus on what was really changed (most likely
    day scope not full planning)"). *Rule:* a correction re-enters at the
    earliest step it reaches for the days it reaches, under the pins (items 1
    and 5); the days it does not reach are kept with their research
    inherited (item 4).
    - *The case,* the vision's «Keep the overnight area, start Day 2 at
      10:00, add this attraction, and stay within the daily time limit»: the
      reading said back once ("keeping your nights at Ashford and Millbrook;
      day 2 starts at 10:00; adding the castle to day 2"); day 2 alone
      recomputed; a stop day 2 loses asked before the selection (D-89); the
      attraction researched as the rider's, with no question (D-67); a limit
      broken goes as item 10; the new plan says day 2 changed and days 1
      and 3 did not. Two to four messages.
    - *Rejected:* planning the trip again from the amended request (docs/
      vision.md § Success: "a structure that can be revised … not a document
      that gets regenerated").
    - The example's missing time limit stays D5's.

### Batch 4: research belongs to the place (2026-12-11, approved by the owner)

15. **Research is one store for the trip, keyed by place, read by each day
    through its span** (D-109). Corrects B3's "a merge per day".
    - *The case.* A re-pin or a correction changes a day's span; research
      filed by day no longer matches its days. The owner: "after plan is
      shifted and day span changes then research organized by day is no
      longer valid. Potentially research should be merged into one per trip
      source then shared/queried."
    - *Today.* `merge-research` already joins every result keyed by place
      (D-37); what ties it to days is D-71's refusal while any day's newest
      plan is unanswered, which holds day 1's merge for day 2's workers.
    - *Rule:* each merge joins every plan answered in full and names one
      still being answered. A stop names the date and plan version its
      research was done for (replaces B3's "a day names the plan version its
      research was inherited from").
16. **A place near a pinned night is researched once** (owner's note: "sights
    close to end will be duplicated close to start"; the owner: "yes"). One
    brief, its hours asked for both dates; its day is D-107's; a later day's
    ranking marks it as held. Whether today's ranking can put one place on
    two days is checked in C2.
17. **A later pass may update an entry** (owner: "next research iteration
    can also update existing entry on technical level"; recommendation
    approved). Findings for different dates are not compared ("open on
    Saturday", "closed on Sunday": both true); a re-check the brief asks for
    replaces the finding it names, kept in the record; two passes that
    disagree without one asking stay a contradiction for the rider (D-76).
    - *Rejected:* a newer finding always replacing an older one: an accidental
      disagreement would be settled in silence.
18. **A date-bound claim says whether it holds for a date or a period**
    (owner: "when possible assess when facts in wider time window 'open
    tomorrow' vs 'open mon-fri' etc."; approved). A schedule a source gives
    is asked for and kept in a form code reads (the opening-hours reader
    already reads weekdays, months, holidays); a place moved to another date
    is read again from it, not researched again. A one-date claim, or a date
    outside the period, is unknown on the new date until re-checked; a
    schedule code cannot read is unknown (D-04). Helps one day too: a
    correction moving the ride date keeps what still holds.

Written 2026-12-11: D-109 (specification research.md), D-71 and D-76 marked
amended, D-106 and stages.md's D-103 lines reworded; procedure research.md
§4.1 and §5, validation.md §7 and §9, corrections.md §10; both workflow
diagrams (the skill's G7 reworded, G12 added).

B2 is decided but Q13 (days planned in parallel), marked only: once the
split is pinned, a day's rounds, research and schedule read only its own
span, the start time and the trip's answers (future/v2.md, *Days planned in
parallel*).

## B3: the procedure written (2026-12-11)

B2's rules in the procedure's steps, six `D-` entries, and the procedure's
diagram in its multi-day form. Decided before writing (owner, 2026-12-11):

1. **Entries describing today's code** (D-57's variants, D-59's choice,
   D-64's one budget): each carries one line, "amended by D-x, not built
   yet", which goes when the code is built, the entry rewritten with it
   (owner: "mark for removal when code is updated"). Rejected: rewriting them
   now, ahead of the code; leaving the specification to contradict itself.
2. **§7 on one day waits for slice 10** with the rest (owner: "same case as
   3 below; code should still handle as much as possible, even just
   gathering information at this point"): the code gathers §7's figures, on
   one day too, and the skill runs §7 on them. Until then D-108 says the
   judgement reads the plan and says so.
3. **The procedure now, the rest in slice 10** (owner: "keep enough info so
   skill update is smooth and has less open questions then"): the table
   below.

**Written.**

| Where | What |
| --- | --- |
| procedure request.md §1 | a limit tied to a day; the day count's firmness |
| procedure stages.md §4 | the outline, the pin, its facts from code, a pinned end never moved by a step, the variants not chosen as proposals |
| procedure research.md §4.1, §5 | days in order, a trip's answer covering later days, a round with nothing to ask told; every day's cut, order and prefetch once pinned; a cap per day, a merge per day (corrected by batch 4: the trip's one store, D-109) |
| procedure stops.md §6 | a stop in the area a day ends in is its evening; the area's services the rider's ask |
| procedure validation.md §7–§9 | §7 on code's figures, beside §8, a change proposed; rounds and the restaging bound gone, a day naming the version its research came from |
| procedure corrections.md §10 | the days a change reaches, under the pins, by its kind; a proposed change entering here |
| procedure user-input.md | a night just kept offered last; a day's answer or the trip's, said back |
| specification | D-103 the split is the rider's (stages.md); D-104 the outline from the overnight areas (stages.md); D-105 a day's own limits (request.md); D-106 the days in order (research.md); D-107 the evening at an overnight area (stops.md); D-108 §7 (validation.md); D-57, D-59, D-64 marked amended |
| docs/development/workflow/procedure.md | one day: §7 beside §8, no restaging loop; *Over several days*: the overview, where a pinned end would move, what waits on each answer |

The skill's diagram is unchanged: the skill is (C1 draws its multi-day
target). specification/research.md is 1016 lines against 974, a warning.

**For slice 10: the skill and the code, rule by rule.** What SKILL.md needs
with the code that runs it, so its multi-day text starts with the questions
answered. Proposed as slice 10's notes in D5.

| Rule | The code | The skill |
| --- | --- | --- |
| D-103 the pin | §3.1 reads a locked day end as a day number and an area (MD-6); the split between pinned ends; a pinned day over a hard limit flagged, never moved; a check that each pinned end is the plan's boundary or reported | §4: the outline message, the rider's pick written as locked lines quoting them (a request version), the pin before §4.1; a conflict message listing the ways out with another split last where a night was kept |
| D-103 restaging | none new: a correction's request version | §7 and §8: a change proposed, never applied; a yes run as §10 |
| D-103 a change after the pin | recompute one day, or every day under the pins | §10: the table of what each kind of change reaches; telling how a pace change was applied |
| D-103 the day count | none new | §1: reading "over three days", "two or three", "about three" |
| D-104 the outline | the overnight area as an item of its own with its facts; a starting split; a split the rider asks for computed alone, or two or three side by side (C2's `propose-stages` note) | §4: the outline's message, the recommendation and its reason; a derived count asked first, simply |
| D-105 a day's limits | a per-day value for every limit, read as the start time is (batch B's buffer per day) | §1: a limit tied to a day recorded as that day's |
| D-106 the order | research plans per day standing together (MD-3), a cap per day (MD-4), the trip's one research store (D-109, batch 4); ranking and the prefetch for every day after the pin | §4.1–§5 as a loop over days; a trip's answer applied to later days and told; the grouping of messages, to be measured |
| D-107 the evening | placement puts a stop inside the area a day ends in at that day's end (D-39), MD-8's evening half | §6: asking only where hours or dusk make it matter; the area's services researched on the rider's ask |
| D-108 §7 | figures per day across the trip: load against its start, interests and stops held, where it ends; on one day too | §7 run beside §8, one message with the plan; the exclusion of §7 dropped, with its reason "needs a delegated audit pass" |
| amended entries | D-57, D-59, D-64 rewritten with the code, their "not built yet" lines removed | — |

**To measure on the first multi-day runs** (D-106): § B2, batch 2's list.

## C2: the gaps in the commands (2026-12-11)

C1's gaps (docs/development/workflow/skill.md § *What the code lacks*), and
every other command and the development tools read for what more than one day
asks of them (owner: "consider other tools as well"). Each is a note for
slice 10 with its proposed batch; D5 moves them, restating a note slice 10
already holds rather than adding a second. Read on 0.57.0's code; nothing
was changed.

### The commands C1 needs changed

1. **`propose-stages`: the outline** (G1; D-103, D-104). Batch A, with MD-1
   and MD-2, and batch C's R-04 (the area proposed by code from discovery).
   - *Today.* Every day count up to `MAX_DAY_COUNTS` by every split strategy,
     each assessed in full: its stops, the readings, its sun times. Route 1's
     single-day run wrote stages-v1 to v5 at 55 to 100 KB.
   - *Needed.* The outline: per night the areas within reach with their facts
     (distance, climbing, riding time against the day's own start, the
     services and sights counted), a starting split from the limits; a split
     the rider names computed alone, or two or three side by side; the full
     assessment only for the pinned split. With no stated count, a line per
     permitted count first.
   - *Evidence* (2026-12-11, owner's go for the live discovery pass): a
     scratch run on `example/multi-day-short.gpx` (137.6 km), no planner,
     the request «about 60 km a day, never more than 80, 18 km/h, start
     09:00», package 0.57.0. Discovery: 143 s, 756 places, 34 overnight.

     | Request | Variants | Response | Document | Time |
     | --- | --- | --- | --- | --- |
     | 3 days stated | 5, all within the hard limits | 34 KB | 208 KB | 0.4 s |
     | no count | 9 over 2, 3, 4 days | 58 KB | 325 KB | 0.4 s |

     The cost is size, not time: each variant is 27 to 36 KB of the
     document, its stops, readings and windows; the `areas` list the
     outline needs is a few hundred bytes.
   - *What the areas give.* 15 overnight areas, each with its km span, a
     candidate count, isolated or not, and the nearest offset: one cluster
     (km 37–43, 12 candidates), the rest one to four candidates, and none
     between km 77 and 111 or after 112. So per night the outline's "one or
     two other areas" is often one or none here, and a night at km 112 is
     4.8 km off the route. The area's name, its services and sights counted,
     and each day's climbing are not in the list: batch C's R-04 and the
     outline's facts.
   - *Two defects found*, for batch A:
     - **A one-kilometre day is offered.** `3d-short-first` ends day 1 at
       km 1.0, the area at the start (2 km off the route): day 1 is 17 min of
       riding, day 3 79.6 km, and the variant "meets every hard limit" with
       one preference breach. A day ending in the area it starts in is no
       day; the outline would show it as a choice. Test, proposed:
       `test_no_day_ends_where_it_starts`.
     - **Two variants, one split.** With 3 days stated, `3d-preferred` and
       `3d-area-based` are both strategy `preferred` with ends at km 58 and
       112; with no count stated they are merged. Read twice by the planner
       and, in an outline, shown twice.
2. **The pin read and kept** (G2, G11; MD-6). Batch A; MD-6's *left to
   design* ("whether a locked day end … is inside the basic version") is
   answered: yes, a precondition (D-103).
   - `resolve-stops` reads "Day 2 ends in X" as a day number and an
     overnight area, not a stop; `propose-stages` splits only between pinned
     ends and returns a pinned day over a hard limit flagged, never moved;
     `validate-plan` checks each pinned end is the plan's boundary or
     reports it. MD-6's test stands:
     `test_a_locked_day_end_is_a_boundary_or_is_reported`.
3. **`select-variant` once every night is pinned** (G3). Batch A. With every
   end pinned there is one split, and the choice it records is the rider's.
   *To settle with MD-6:* whether it stays the step that fixes the selection
   (the ranking, the briefs and `fit-stops` read the selection), with the
   rider's pin as its reason, or the pin's request version becomes the
   selection. *Recommended:* it stays, recording the pin as its reason: every
   later command reads a selection today.
4. **A day's own limits** (G4; D-105). Batch B, beside "one buffer for every
   day": every limit with a day's value over the trip's, read as
   `start_time_for(day)` is; a request without one reads as today.
5. **Research plans per day standing together, a cap per day** (G6; MD-3,
   MD-4). Batch D as it stands, MD-3's three forms and MD-4's figures, now
   under D-106's order.
6. **`merge-research`: the trip's one store** (G7; D-109). Batch D. Each
   merge joins every plan answered in full and names one still being
   answered, instead of D-71's refusal; findings for different dates kept
   apart; a re-check asked for replaces what it names. Replaces slice 10's
   «the research merge per day through the commands is not verified»: the
   trip-wide merge with a day's plan still being answered, verified through
   the commands. Test, proposed:
   `test_a_day_merges_while_another_day_is_researched`.
7. **The ranking and the briefs over the trip's store** (G12; D-107, D-109).
   Batch D.
   - *Found.* The ranking keeps a day's candidates by
     `from_km <= at_km <= to_km` (ranking.py), so by kilometre a place falls
     on one day; only a place exactly at the boundary falls on both. The
     duplication the owner names comes from the overnight area instead: an
     area at km 70 with sights at km 69 and 71 is split across days 1 and 2
     by kilometre, while D-107 makes all of it day 1's evening. And after a
     re-pin a place moves to a day that has not researched it, though the
     store holds it.
   - *Needed.* The ranking assigns a pinned area's places to the arriving
     day; marks a place the store already holds, briefed again only for its
     new date; a place near a night briefed once, its hours for both dates.
   - *The brief and the worker.* A schedule asked for where a source gives
     one, and kept in the claim in a form `hours` reads (D-109): a change to
     the claim's value shape (D-76) and to research-worker.md's contract,
     with the worker trials (testing § 7) run on it.
8. **`query-research` by span** (new). Batch D. It filters by `--name`,
   `--ref`, `--status` only; with one store, a day reads its research by its
   span, as `query-places` does (`--from-km`, `--to-km`). Test, proposed:
   `test_query_research_reads_a_days_span`.
9. **Placement at a night** (G8; D-107, the owner's half-and-half detour).
   Batch B for the detour (its note "the limit recheck reads a day without
   its overnight detour", restated: half on each day); batch A or E for the
   evening, with MD-8's evening half (already a row in § *To sync with other
   slices*).
10. **§7's figures** (G9; D-108). Batch E. Per day: the load against its own
    start, the interests and stops kept, where it ends; on one day too.
    *Where:* `validate-plan`'s response, since §7 and §8 read the same saved
    plan and run together, as data beside the checks, no verdict.
    *Rejected:* a command of its own (one more call for figures the check
    already computes); `save-plan` (§7 judges what was saved, after it).
11. **A correction for the days it reaches** (G10; D-103's change table).
    Batch E, with "the day-2 correction" and the D-89 comparison listed as
    not verified on multi-day. `propose-stages` recomputing only the days
    reached under the pins, the comparison per day, the others kept.
12. **`save-report`: what a stop's research was done for** (G10; D-109,
    procedure §9's *Done when*). Batch E. The report marks each researched stop
    by D-29's verdict (`researched_stops`), not the date or plan version its
    research was done for: per stop, research done for another date or an
    earlier version, or none, and which days a revision changed.

### The commands that need nothing new

Read against the target, each already works per day or for the trip:
`rank-candidates --day N`; `prefetch-references --ranking` (one day's
ranking); `fit-stops` (the draft names its day); `query-break` (a break id
names its day); `adjust-variant` (every day of the selection);
`export-days` (one GPX per day); `save-plan --judgement` (a judgement per
day); `save-request --amend` (the pins as locked lines, a trip's answer
applied by the planner); `find-places-along-route` (the overnight kind on a
multi-day request); `query-places` (by span). Called once per day, as the
skill's target draws; a call for every day at once only if the first runs
show the calls cost.

### The development tools

13. **The dialogue's measures** (B2's *To measure*). `dialogue.jsonl` holds
    each message's time and role, so the answers before the plan, the
    rider's wait per message, and the messages holding two days can be read
    from it. *Tool candidate, not built* (B2: "a tool proposed only where
    reading them by hand repeats"): `scripts/measure/dialogue_stats.py`,
    proposed after the first multi-day run is read by hand. Home: slice 10's
    closing run, or `review-run`'s figures.
14. **`grade_run.py`: the pin kept.** `lock_is_kept` checks a locked line
    stays in every request version and reaches the plan; not that a locked
    day end is the plan's boundary. *Proposed:* the property extended, or a
    second, `locked_day_end_is_a_boundary`. Home: slice 10a, with the
    multi-day scenario.
15. **`run_stats.py`, `transcript_stats.py`: no day dimension.** Neither
    reads which day a call or a worker served, so research spend and the
    workers that ran beside one another (B2's *To measure*) are not per day.
    *Proposed:* only where the first multi-day run's review needs it; the
    calls' `--day` and the research plans' `day` are recorded already.
16. **The multi-day scenario** stays batch E's (Y-8), now with the pin in
    its request and the D-109 store in its fixtures.

## D4: the diagram methods judged (2026-12-11)

What each kind of drawing in docs/development/workflow/ did in A4, B and C.

| Kind | Used for | Verdict |
| --- | --- | --- |
| The overview, a flowchart in lanes (rider, planner, code) | A4: the procedure and the skill side by side showed the skill without §7 and the restaging loop nobody took; B: the multi-day loop and the pin drawn before the rules were written; C1: the target over days | Useful: kept, for one day and over several |
| The sequence diagram (rider, planner, commands, workers) | §5's research and §10's correction on one day; C1's three-day messages, which counted twelve answers down to nine and showed the rider never waiting on a worker but the last | Useful wherever work runs beside the rider: kept |
| The tables: *What waits on each answer*, *Where a pinned day end would move*, *What the skill may shape*, *What the code lacks* | B1, B2 and C2 were argued from them; C2's notes are G1–G12 | The most used, the cheapest to keep: kept |
| The per-step flowcharts (§0–§3.1, §4–§4.1, §6–§9) | A4's row-by-row comparison; not drawn for several days, where B1's table per step did the work | Kept for one day, where A4 rests on them; not drawn for several days. A change to a step updates them, which is their cost |

**Written** (the task's "where one proved useful, the development docs
describe it"):

- docs/development/workflow/index.md: what each kind is for, when one is
  drawn, and that a change to a procedure step or the skill updates its
  diagrams in the same commit; its slice citation removed.
- docs/development/index.md § Conventions: one line naming the rule.
- AGENTS.md's reading list, *Change the planning workflow*: the workflow's
  diagrams for the step.
- The self-review step (2026-12-10) already holds the same-commit rule.

## Open after the drawings (2026-12-11)

Moved from the *Still open after A4* sections of
docs/development/workflow/procedure.md and skill.md, which are gone (owner:
"I don't like to have that sections between diagrams, move to 9f to
resolve them"), with what B to D left open. Grouped by what changes; an item
already a note elsewhere is named, not repeated.

### The procedure

1. *Decided, 2026-12-11 (owner: "yes drop it"): dropped; the procedure's
   index has the sentence.* **The step numbers do not follow the order.** Two places: §9's *Takes*
   saves a version before §8 validates it; §5's first stages (the cut, the
   order, the prefetch) run before §4.1. Approved earlier (note row 12, § B):
   renumbered by tens at the close, about 1,100 `§` citations in 147 files.
   Reconsidered (owner: "is this required … maybe really obsolete?").
   - *Proposed:* dropped. The numbers are the steps' ids, and the order is
     each step's *Takes* and the drawings; one sentence in the procedure's
     index says so. B added no step: several days reuse the steps per day,
     so the free numbers the renumbering buys are not needed, and the two
     inversions read plainly from *Takes*. Rejected: renumbering by tens (a
     pass over every `D-` entry and docstring citing a step, for two
     inversions); renaming the two steps (§5's first stages to §4.2) — a
     smaller churn with the same gain.
   - If accepted: note row 12 and § B's paragraph say so, and the close
     raises the procedure's version only.
2. *Decided, 2026-12-11 (owner: "ok", as discussed in § The outline built
   from overnight areas).* **How many areas a night offers in the outline** (B2 item 3, left open;
   C2 note 1: on `multi-day-short.gpx` often one or none). *Proposed:* every
   area within reach of the night's target, up to two besides the starting
   split's, and a night with none said so: the rider then pins the split's
   or moves the night by distance. Settled with the outline's code in
   slice 10; the skill's message follows it (item 6).
3. **Days planned in parallel** (Q13): V2, marked only (future/v2.md).

*Settled since A4*, the record kept here: §4.1's one exchange became two
rounds; a line agreed after research recomputes the selected variant
(slice 10); §7 (D-108) with no restaging loop of the agent's own (D-103);
who sees a new selection, over several days the rider (D-103), on one day
the planner (D-59).

### The skill

4. **§7 not run, with a stale reason.** SKILL.md's exclusion still says
   "needs a delegated audit pass", which D-108 contradicts on purpose until
   slice 10 builds the figures: B3's table, row D-108, which now also names
   the reason line to drop.
5. **What a stop's research was done for** (D-109): the report names no
   date or plan version; on one day too, once a correction moves the ride
   date. C2 note 12.
6. **The outline's message**, with one area or none for a night: follows
   item 2.
7. **`select-variant` once every night is pinned** (G3): C2 note 3.
8. **The grouping of messages over days**: the nine-message starting form
   and whether the outline and a derived count's question share a message,
   both the skill's to shape, measured on the first multi-day runs (B2 item
   8's *To measure*).

### Both drawings

9. *Done, 2026-12-11 (owner: "now").* **Slice and task citations in the drawings** (11 lines: "slice 9f's A4
   changes", "its second pass", "slice 9f's B3 table", "C2 turns into slice
   10 notes", "slice 10"). Slice files are deleted at their close, and these
   then point nowhere; no test reads docs/development/workflow/.
   *Proposed:* rewritten now with dates and ids ("updated 2026-12-10 with the
   procedure's changes to §1, §4.1, §5 and §6", "D-103 to D-109", "not built
   yet"), as workflow/index.md already was. *Or* at the close, beside the
   procedure's version.

All three put to the owner were decided on 2026-12-11; the rest are notes
already.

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

- Whether the skill's step numbering (0–10) follows the procedure's: with
  the renumbering dropped, it stays its own, each skill step naming the
  procedure step it serves, as now.

## To sync with other slices

Each row names where it goes.

Rows marked *moved* were carried into slice 10 by D5 (2026-12-11).

| Item | Goes to |
| --- | --- |
| The failure path where a hard limit cannot be met (§8: a conflict to the rider, one restaging, a partial result) has run in no recorded run: an offline replay scenario, or a case in the closing run (owner's note, 2026-12-11) | *moved* (slice 10, a note; D5 restates slice 10 with it) |
| What only the planner writes in the report (§9's agent line) bounds a report generated wholly by code, with the planner reviewing it (owner's note, 2026-12-11) | slice 11, beside its redesign of the planner's passages |
| A wider audit of the trip than V1's §7 (B2 item 13): a delegated pass judging the trip, beyond code's table and the planner's judgement (owner, 2026-12-11: "V2 tasks to track wider audit") | future/v2.md |
| A trigger for the arriving day's evening food where the overnight area holds one food place or none, with R-04's nearby services (B2 item 12) | future/v2.md, beside MD-7 |
| A stop in the overnight area is the arriving day's evening (B2 item 11): MD-8's evening half moves into V1 | *moved* (slice 10, batch A or E, with MD-8) |
| The skill and the code for D-103 to D-108, rule by rule, and the rewrite of D-57, D-59 and D-64 (§ B3's table) | *moved* (slice 10, restated in D5) |
| C2's notes 1–16 (§ C2), each to its batch; note 6 replaces «the research merge per day through the commands is not verified», note 2 answers MD-6's *left to design* | *moved* (slice 10, restated in D5) |
| The multi-day runs on `example/multi-day-short.gpx` and `example/multi-day-alt.gpx` (D2, moved): the first runs once batch A (the split, the pin) is built, beside the closing run on `multi-day.gpx` | *moved* (slice 10, batch E) |
| A single-day run on `example/single-day-alt-loop.gpx` (D2, moved): whether the planner copies the example names into a real plan, and a loop track's behaviour (future/v2.md's loop-track note) | the next slice with a single-day closing run, as an optional second track |
| `append-note` echoes the note it saved: 9.1 KB for one call in the 2026-12-09 planner session (§ B1, D3's measure). A write command returns what it wrote by path and size | slice 11a, § *The commands reviewed* |
| The trip's one research store (D-109, § *B2, batch 4*): the code and the skill, and the rewrite of D-71 and D-76. Slice 10's «the research merge per day through the commands is not verified» becomes the trip-wide merge with a day's plan still being answered, verified through the commands | *moved* (slice 10, with MD-3; restated in D5) |
