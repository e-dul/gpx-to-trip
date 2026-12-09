# Slice 9f — multi-day preparation: the flow, and the skill against the procedure

**Status: not started.** Created 2026-12-09 (owner: "major gap here is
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
A starting point for task 1, not its result.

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

From the pass above only; task 2 is the full check.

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

In the order that makes each next one safe.

1. **The skill's run as a diagram, single day first** (owner, 2026-12-09).
   How the skill carries out the procedure: which tool is called when, where
   the rider is asked and answered, where a worker runs, where a step loops
   or goes back. An activity diagram with swimlanes (the rider, the
   coordinator, the commands, the workers), each action tagged with the
   procedure step it serves, and the rider's messages in and out marked. An
   interaction overview over it where a step's detail needs its own diagram
   (task 2's list). Drawn from the skill's text as it stands, not from a run.
   Two uses:
   - **The alignment check (task 3) reads it**: a procedure step with no
     action, or actions in another order than the procedure's, shows on the
     diagram.
   - **It tracks the sync afterwards**: a change to the skill or a procedure
     step changes the diagram in the same commit, and a diff of the diagram
     shows what moved.

   *Recommendation:* Mermaid, which GitHub renders and needs no new tool: a
   `flowchart` with one `subgraph` per lane (Mermaid has no UML activity
   diagram, and lanes as subgraphs are the usual stand-in), `sequenceDiagram`
   for a step's detail. PlantUML draws true swimlanes but needs a renderer.
   The file is a development document (docs/development/), never one a
   planning run reads.
2. **Other diagrams, where each would earn its place.** The owner's list
   (2026-12-09), with a proposed home for each. Not every type is drawn here:

   | What it shows | Type | Proposed home |
   | --- | --- | --- |
   | How the procedure runs, with decisions, retries and clarification | activity diagram with swimlanes | here, task 1 |
   | Which tool is called when, with what input, and how its result is handled | sequence diagram | here, for the steps whose calls the activity diagram cannot show: §5 (rank, prefetch, plan, workers, save, merge) and §10 (what a correction re-runs) |
   | How a run pauses and resumes over its life (running, awaiting the rider, failed, completed) | state machine diagram | here if task 4's flow needs it (a multi-day run waits on the rider more often); else slice 10b, beside its structure diagrams |
   | A large workflow whose steps have detailed diagrams | interaction overview diagram | here, task 1, linking the sequence diagrams |

   Slice 10b's structure diagrams (pyreverse, the definition map) are
   about the package, not the workflow, and stay there.
3. **The skill against the procedure, step by step**, read off task 1's
   diagram. For each procedure step: its Takes, Gives, owner lines and *Done
   when* against the skill step that runs it. Each mismatch is fixed in the
   text, or recorded with its reason. Covers the three above.
   *Recommendation:* a one-off check now, the diagram kept current after it;
   a test that repeats part of it is a candidate for slice 10a (its § *Found
   meanwhile*), proposed there, not built here.
4. **The multi-day flow**: task 1's diagram extended over several days, over
   docs/vision.md § Success's exchange (3 days, the day-2 correction). Per
   step: what it does over N days, what the rider sees and in which message,
   which decision is the rider's, the agent's or code's. It answers before
   any code:
   - who chooses the variant, and how the choice is put if it is the rider's;
   - §4.1: one message for every day, or a day at a time;
   - §5: the order of ranking, research plans and delegation across days;
   - a locked day end: kept as a boundary, or stated as a conflict (MD-6,
     open in PLAN.md § V1 scope's *Correction* row);
   - §10's day-2 correction: what is kept, what is re-researched, what is told;
   - which steps depend only on their own day, so they could run for every
     day at once (owner, 2026-12-09: days planned in parallel, a V2
     optimisation, docs/plan/future/v2.md § *Multi-day: not in the basic
     version*). Marked, not designed: it costs V1 nothing and is the input
     that note needs.

   Each answer is a rule in a sentence (PLAN.md § Planning levels, *Design*),
   with the slice 10 note it settles or reshapes. Where the flow needs a
   figure, the figure is the code's (slice 10), never the flow's.
5. **§7 for V1.** Either it stays excluded, and the plan and the report say
   what that leaves unchecked across days, or it runs as the coordinator's own
   judgement over figures from code (the load per day, where the stops fall),
   with no delegated audit. *Recommendation:* the coordinator's judgement. A
   multi-day plan nobody judged as a trip falls short of acceptance's
   complete multi-day plan, and the delegated audit is no V1 need.
6. **No recorded route's data leaks into the runtime documents** (owner,
   2026-12-09: the new example tracks are to check "if skill and procedure is
   not leaking data"). The skill, the procedure and the worker definitions
   illustrate rules with route 1's and route 2's facts. On 2026-12-09:
   - the skill: Świdnica (2), Bielawa (3), Bardo, Żmigród, and «must end by
     16:40 (your 17:00 train less your 20 min)», route 1's request itself;
   - the procedure: Bielawa in user-input.md, the same 16:40 / 17:00 / 20 min
     sentence in validation.md, «whether 17:00 is firm» in stops.md;
   - research-worker.md and `.claude/agents/`: none of these names.

   An example drawn from route 1 is the answer route 1's planner may copy:
   the margin counted twice in slice 9c's closing run (slice 10, batch B) was
   on the very request the example quotes. Read each mention as an
   illustration of a rule, or a figure or name that can steer; the second kind
   becomes a neutral example. Then the check on runs: the new example tracks,
   which no runtime document names, are `example/multi-day-alt.gpx`
   (Częstochowa–Kraków, 189.5 km, 1921 m), `example/multi-day-short.gpx`
   (Dolina Baryczy, 137.6 km, 432 m) and `example/single-day-alt-loop.gpx`
   (a 63.2 km loop, which also bears on future/v2.md's loop-track note). A
   planner run on them is a live cost and runs on the owner's go
   (*Recommendation:* the text pass here, the runs when the owner calls them).
7. **The procedure's multi-day rules written.** What task 4 settled that holds
   whatever the code does: who decides, in which message, in what order. The
   skill's commands are not changed here: they change in slice 10 with the
   code they call, so the skill never names a behaviour the code lacks. The
   diagram's multi-day form is updated with it.
8. **Slice 10 restated against the flow.** Its batches A–E reread against
   tasks 3–7: a note the flow settles is marked so; a note the flow reshapes is
   rewritten; a gap the flow shows becomes a note. Then, there:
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
  - *Proposed home.* Task 4's flow marks, per step, what the step needs in
    context and what it leaves behind; slice 10's closing run measures the
    session load and compactions on three days. A design waits for those
    figures (optimised on evidence, not ahead of it), unless the multi-day run is
    compacted.

## What it deliberately leaves out

- Code, and the skill's commands and flags: slice 10.
- Tests, and a repeatable alignment check: slice 10a.
- A run: it ends in documents (a consolidation's exception, PLAN.md
  § Planning the next slice). Task 6's runs on the new tracks are the
  owner's call.
- Diagrams of the package's structure: slice 10b.
- The report's multi-day layout: slice 11, reading the flow.

## Done when

- The skill's run is a diagram, each action tagged with its procedure step,
  and its multi-day form drawn from task 4's answers.
- The flow is written: every procedure step has its multi-day behaviour, and
  each question in task 4 has an answer as a rule in a sentence, or is named
  as open with where it is decided.
- Every row of the skill-against-procedure table is fixed or justified, §7's
  included.
- Every mention of a recorded route's facts in the skill, the procedure and
  the worker definitions is an illustration or has been replaced.
- The diagram methods are judged by their use in tasks 3 and 4 (owner,
  2026-12-09). Where one proved useful, the development docs describe it:
  which diagram, when it is updated (a change to the skill or a procedure
  step updates it in the same commit), where it lives and its format, in
  docs/development/ beside the conventions (docs/development/index.md
  § Conventions) and on AGENTS.md's reading list for *Change the planning
  workflow*. Where one did not, this file says why, and nothing is added.
- The procedure states the multi-day rules task 7 names, and the repository
  checks pass (`uv run pytest -m repo`).
- Slice 10's file holds its batches restated, its *Done when*, and the
  scope of its *V1: to confirm* items as the owner decided it.

## Not decided

- Whether the flow stays in this file at close or becomes its own document
  (docs/documentation.md decides where it is read), and where the diagrams
  live, so a planning run never loads them.
- The diagrams' format: Mermaid recommended (task 1).
- Whether task 2's table finds enough to make the skill's step numbering
  follow the procedure's.
