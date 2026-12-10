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
