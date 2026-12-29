# Slice 14 — exploring V2: what needs a model, the architecture, the page

**Status: planned (2026-12-29), not started.** Agreed with the owner on
2026-12-29: one exploration slice before V2's scope is committed, three tasks
whose evidence the fourth turns into that scope. PLAN.md § Goal holds the
draft V2 vision it is measured against, and § Slice order its place.

**To pick up: task 1**, the evidence (§ Tasks, task 1). First § Design still
open, items 1 and 2: the time box and the runs read.

## Why it is a slice

V2's direction (docs/plan/future/direction.md) and the first draft of its
slices (A to I, direction.md § Proposed slices) assume answers that are not
yet measured: how much of the planner's work needs a model at all, which
framework the procedure runs on, and what a page over the run has to show.
Committing slices on those assumptions would plan the stack before the
evidence, and the page before knowing what it calls. This slice finds the
answers on recorded runs and two working prototypes, then proposes the scope.

One slice rather than three (owner, 2026-12-29): the three tasks produce one
output, the V2 scope, and each depends on the others. Which steps need a
model (task 1) sets which questions the page answers (task 3); what the page
calls sets what the backend exposes (task 2).

**Its *Done when* is the scope proposal, not a closed run** (owner,
2026-12-29). Like a consolidation slice it serves no request: PLAN.md
§ Planning the next slice's request-level outcome applies to the slices it
proposes.

## The questions, in the owner's words (2026-12-29)

- *What needs a model.* «what is really required to process by LLM or
  another decision model. I'm sure that UI could replace a lot of LLM
  activities but in some cases removed reasoning would make planner much less
  flexible, so as always it's something to balance.»
- *The architecture.* «Harness neutral planner methods — which framework and
  how to design that, what would have to be changed, hybrid arch with
  multiple models to optimize time and cost. Impact on potential planner
  tests. State machine vs other arch is also open for discussion.»
- *The page.* «Dynamic UI solution — key features and methods + design. OSM
  map with route overlay.»
- *Development tools.* «my experience from V1 shows that dev page would be
  more valuable earlier in development process, so tool for development
  shouldn't be just afterthought»; and on the vision: development tools come
  when they give the most impact, which does not mean always first.

## What is already known

- **The cost is running the procedure, not reading the rider**
  (direction.md § What the evidence says so far; slice 11a's closing run
  `20261223T082700Z-multi-day-alt`, 3 days, Sonnet 5.5 at high): 17 rider
  messages against 174 coordinator turns; model time 19 min 46 s against
  2 min 45 s of tools; $5.68 for the coordinator, $0.09 for the Haiku
  workers. Of 163 calls, 23 wrote a draft, 11 looked up a `schema`, 15 were
  `save-request`, about 40 cut a response down through `python3 -c`.
- **Where a model is needed, step by step, as estimated**: direction.md's
  table (no model for route, discovery, stages, ranking, prefetch; in part
  for the request, named stops and corrections; yes for research and §7).
  Task 1 measures it.
- **Where flexibility showed** (the same run; v2.md § *Planner dynamic UI*):
  the rider answered across two days in one message, «1 sights are ok; 2. ok;
  3. top3 with biggest gain; Also add post ride activity in Kraków 1h in old
  town», and questions from one day were carried into the next day's message.
  A widget answers the first three items; the fourth was asked by nobody.
- **The decisions V2 already has** (owner, 2026-12-25): the `/plan-trip`
  skill stays supported through V2 as the baseline; the front end is a local
  page for one user, no hosting, no API key, no new personal-data transfer.
  Hence every model call in a prototype runs on the installed Claude Code
  login (the Agent SDK or `claude -p`); Haiku is the small model there.
- **Exploring technologies is an aim of V2 in itself** (owner, 2026-12-29):
  task 2 chooses a framework deliberately, not only the smallest option.
- **What the time is spent on beyond the model**: discovery 204–224 s a
  track with no model (v2.md § *Discovery: one query for several
  categories*); a replay's profile in v2.md § *Testing below the command
  line* (`propose-stages` about 55%, the manifest rewrite about 11%, GPX
  parsing again per command about 10%).

## Tasks

### 1. Evidence: what the planner's turns do

A script beside `scripts/measure/transcript_stats.py` labels each
coordinator turn of the recorded runs and sums turns, output tokens and time
per label:

- *mapping*: the rider's words to a request change, a reading, a pin, a
  selection;
- *running commands*: choosing the next command and its arguments, reading
  and cutting down its response;
- *judgement*: §7's review, a recommendation, the report's prose;
- *research*: plans, briefs, reading results;
- *relaying*: telling the rider, nothing decided;
- *beyond the question* (added 2026-12-29): a rider message that answers
  outside what was asked, or adds what was not asked, and the turns that
  serve it. This is the measure of the flexibility a widget-only path loses.

It also writes, per rider message, a case: the run's state at that point
(the documents the next call read), the message, and what was decided
(the document or command that followed). These cases are the replay set for
any later mapping by a smaller model (direction.md's tier 3), and the first
planner cases of v2.md § *Test levels: from slice 10a's close*.

And it sums each command's wall time over the same runs, so the scope can
rank speed work across everything the package controls, the Overpass query
and its cache included (owner, 2026-12-29), next to the model's share.

How a turn is labelled (rules on the tool calls, a model reading the
transcript, or both) is the task's design. A model labelling transcripts is
a live model run: it needs the owner's go, costed first.

**Done when:** a table per label over the runs read, with turns, output
tokens and time, and the share of rider messages *beyond the question*; the
cases written as files a later task can load; each command's time summed.
Shown by the script's output on the runs, checked by hand on one run's turns.

### 2. Architecture spike: the procedure as a graph

A prototype, outside `src/` (AGENTS.md § Code boundaries), that runs two or
three steps of the procedure as nodes over a recorded run: for example the
route, `propose-stages`, the variant choice as a pause for the rider, and
`select-variant`. The rider's answer at the pause comes from the recording;
one node maps a recorded rider message to a `stage-selection` with the small
model, to see what a model node needs.

It answers:

- which framework (LangGraph is the one named in direction.md; others
  considered) and why, from the prototype: how a pause for the rider, the
  state's persistence and a resumed run map onto the run folder; how a node
  calls the core (a typed entry per command, v2.md § *A typed entry per
  command*, or the commands in-process as the replay does);
- state machine against the alternatives (the agent as today, a hybrid where
  the graph runs the procedure and a model is called per node), read against
  task 1's table;
- the hybrid of models: which node takes which model, and what one call
  costs and takes;
- what it changes in the tests: a node given its inputs as a test case, and
  where the replay (testing § 6) and the planner trial (testing § 5) stand;
- what has to change in the package for it, listed, nothing changed in
  `src/` by this task;
- how a developer sees the graph's state and traces a node.

**Done when:** the prototype runs its nodes on a recorded run and writes the
documents the replay writes for those steps; a written comparison of the
options above with the prototype's figures (time per node, the model call's
cost) and a recommendation. Live model calls need the owner's go, costed
first.

### 3. UI spike: a page over one recorded run

A local page over a recorded run of a public example track
(`example/multi-day.gpx` or `example/multi-day-alt.gpx`):

- the route on an OpenStreetMap map, with the days and the stops;
- one working question: the variant choice. A click calls the same core
  function or composes a rider message, never a second path to the plan
  (D-97, D-98), on a scratch copy of the run;
- the run's intermediate data as `scripts/inspect/dev_page.py` shows it,
  so the page is a development view as well as the rider's, if task 2's
  state makes that cheap.

It answers: the page's key features for V2 (from the console's problems,
v2.md § *Planner dynamic UI*, and task 1's table), the front-end
technology, how the page and the graph talk, and the tile source.

**Done when:** the page opens locally on the recorded run, draws the route
on the map and records a variant chosen by a click as the run would record a
typed answer; a written list of the page's features and technology with a
recommendation. Shown to the owner on the page.

### 4. The V2 scope proposal

From tasks 1 to 3: the slices after this one, each with its *Done when*;
PLAN.md § V2 scope's table, its milestones and § V2 acceptance; the draft
vision in PLAN.md § Goal revised by what the tasks found; direction.md
§ Proposed slices replaced by it. The first draft's slices (A to I) and the
revised cut discussed on 2026-12-29 are the starting points: the full
procedure as a graph answered from recordings first, a live path through the
page with one large-model fallback node, then a smaller model in front of it
(§ Appendix).

**Done when:** the owner approves the scope, or sends parts of it back.

## Design still open

1. **The time box.** Recommended: a limit per task, set at task 1's start,
   so a spike ends with what it found rather than grows into the slice it
   explores.
2. **Which runs task 1 reads.** The recorded runs with a transcript: the
   owner's driven runs and the smoke runs, single and multi-day, the closing
   runs of slices 10, 11, 11a, 12b and 13 at least. A run under an older
   procedure labels differently; the table shows its version.
3. **The tile source** (task 3). A page fetching tiles sends the map's area
   to the tile server (V1's § 6.1, PLAN.md at `4081d4a`), and
   OpenStreetMap's own tile servers have a usage policy. On a public example
   track nothing private is sent; the source for a rider's own track is the
   scope's choice. Fetching tiles in the spike needs the owner's go.
4. **Where the prototypes live** outside `src/`, and whether their
   dependencies (a framework, a front-end toolchain) enter `pyproject.toml`
   as a dependency group or stay in the prototype's folder.

## What it deliberately leaves out

- Any change to the product's behaviour, to `src/` or to the `/plan-trip`
  skill: the prototypes sit beside them.
- Rule changes with run evidence (direction.md, slice I's batches): they
  wait for the scope.
- Live smoke runs and trials; any live model call without the owner's go.
- A rider's own track on the page, and any new personal-data transfer.

## Appendix: the revised cut discussed (2026-12-29)

Recorded so task 4 starts from it; not approved, and task 1 to 3 may change
it.

| # | Slice | Ends with |
|---|---|---|
| A | Evidence: this slice's task 1 | — |
| B | One command as a typed core, the pattern for the rest settled | replay unchanged; a test calls the core with no run folder |
| C | The full procedure as a graph, every decision point answered from a recording (rider answers, judgement, research results) | a recorded scenario runs through the graph and its documents match its replay |
| — | consolidation | |
| I-1 | Places and clusters (direction.md batches 1, 2, 5) | a closing run |
| I-2 | Breaks and stop time (batches 3, 4, 6) | a sweep per rule, a closing run |
| D | The page: widgets answer what the run's state asks; everything else goes to one fallback node, the large model with the state (the chat viewer folded in) | the owner plans a trip live on the page; cost and turns against the skill on the same track |
| — | consolidation | |
| E | Free text mapped to a document by a smaller model in front of the fallback | confident wrong mappings on replay; the cost against D's run |
| G | Judgement nodes: §7's review and the report's prose | cost and quality against D |

After the line, not in V2 as discussed: F's parameters and profiles, rest
days and the request's day section; G's audit agent; H (research as tasks);
voice. Put to the owner with it: structure-only slices (B, C) closed on
«replay unchanged and the graph reproduces the documents».
