# Slice 14 — exploring V2: what needs a model, the architecture, the page

**Status: in progress (2026-12-29).** Agreed with the owner on
2026-12-29: one exploration slice before V2's scope is committed, three tasks
whose evidence the fourth turns into that scope. PLAN.md § Goal holds the
draft V2 vision it is measured against, and § Slice order its place.

| Task | State |
|---|---|
| 1 Evidence | **built** (2026-12-29): `scripts/measure/turn_labels.py`, 7 runs labelled, 79 cases written; the owner's look at the findings is left (§ Built, task 1) |
| 2 Architecture spike | next |
| 3 UI spike | after 2; its map and page can start beside it |
| 4 Scope proposal | last |

**To pick up:** the owner's look at task 1's findings (§ Built, task 1,
*What it shows*), then task 2 (§ Tasks, task 2), whose model node maps the
cases in `runs/turn-cases/`. The time box is the owner's, kept without a
figure (§ Design still open, item 1).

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

## Built

### Task 1: what the planner's turns do (2026-12-29)

**The script.** `scripts/measure/turn_labels.py SESSION.jsonl:RUN_ID [...]
[--cases DIR] [--json]`, beside `transcript_stats.py`, whose transcript
reading, run window and timing rule it reuses; tests in
`tests/scripts/test_turn_labels.py` (18). Rule-based (owner, 2026-12-29), no
model. A turn is one API call, labelled by what the model **authored** in
it, not by the command it ran: a draft written (Write, heredoc, `sed -i`,
Python `open(..., 'w')`, JSON echoed into a command) is labelled by its
document's path, so writing `stops/readings.json` is *mapping* and the later
`resolve-stops` call on it is *running commands*. The rules are the
script's docstring.

**The runs read.**

| Run | Rider | Days | Turns | Rider messages | Flagged beyond |
|---|---|---:|---:|---:|---:|
| `20261209T160114Z-single-day` (9c's closing run) | owner | 1 | 100 | 5 | 0 |
| `20261215T133834Z-multi-day` (10's closing run) | owner | 3 | 170 | 13 | 4 |
| `20261221T143734Z-multi-day-alt` (11's closing run) | owner | 3 | 239 | 21 | 8 |
| `20261223T082700Z-multi-day-alt` (11a's closing run) | owner | 3 | 173 | 16 | 6 |
| `20261226T205705Z-single-day` (12b, route 1 smoke) | model | 1 | 79 | 5 | 0 |
| `20261227T112718Z-multi-day-short` (12b's second closing) | model | 2 | 80 | 7 | 2 |
| `20261228T195705Z-multi-day` (13, the demo) | model | 3 | 138 | 12 | 2 |

Rider messages count those after the request. Turn counts and model time
agree with `transcript_stats.py` on 11a's run (173 turns; 19.7 min against
19 min 46 s).

**By label, all seven runs (979 coordinator turns).** Context is input plus
cache read and write summed over the turns, the driver of a turn's cost.

| Label | Turns | Output tokens | Context tokens | Model time |
|---|---:|---:|---:|---:|
| mapping | 151 (15%) | 163,102 (21%) | 27.05M (16%) | 21.6 min (20%) |
| judgement | 69 (7%) | 90,303 (12%) | 15.51M (9%) | 13.0 min (12%) |
| research | 67 (7%) | 55,905 (7%) | 13.23M (8%) | 8.4 min (8%) |
| running commands | 526 (54%) | 289,989 (37%) | 86.95M (50%) | 47.3 min (43%) |
| relaying | 166 (17%) | 178,200 (23%) | 31.79M (18%) | 20.4 min (18%) |
| **total** | 979 | 777,499 | 174.53M | 110.8 min |

Per run the shares hold within a band: *running commands* 41–59% of turns
(the lowest the 2-day smoke run), *mapping* 12–18%, *judgement* 5–11%,
*research* 3–11%, *relaying* 14–22%. The workers beside it: 37 agents, 415
turns, 633k output tokens, 49.6 min of model time over the seven runs.

**By step (turns).**

| Step | mapping | judgement | research | running commands | relaying |
|---|---:|---:|---:|---:|---:|
| §1 request (and its amendments) | 60 | | | 39 | |
| §3.1 named stops (readings, settles) | 71 | | | 30 | |
| §4 stages | 20 | | | 81 | |
| §4.1 the day's stops (fit drafts) | | 24 | | 11 | |
| §4.1 ranking, §5 prefetch | | | | 70 | |
| §5 research | | | 67 | 69 | |
| §6 adjust | | 11 | | 2 | |
| §7 plan, §9 report | | 34 | | 11 | |
| §0, §2, §3, §8, §9 export, §10 | | | | 72 | |
| a schema or a document looked up | | | | 66 | |
| no step: a saved response read or cut down | | | | 75 | |
| no call: text to the rider | | | | | 110 |
| working notes (`append-note`) | | | | | 56 |

**Rider messages beyond the question.** The rules flag 22 of 79 messages
(28%): *addition* 13, *unprompted* 10, *more items* 4. Checked by hand on the
three driven runs whose messages were read whole:

| Run | Messages | Beyond, by hand | Flagged | Flagged and right |
|---|---:|---:|---:|---:|
| 11a's (`20261223T082700Z`) | 16 | 8 | 6 | 6 |
| 10's (`20261215T133834Z`) | 13 | 9 | 4 | 4 |
| 9c's (`20261209T160114Z`) | 5 | 4 | 0 | 0 |
| **three runs** | 34 | 21 (62%) | 10 | 10 |

The flags are right where they fire (10 of 10) and find about half (10 of
21): the 28% is a lower bound. What they miss: a correction after «Do you
accept, or want changes?» («small corrections: at bielawa lake take another
10min rest afer meal»), an answer that is a question back («is there a
variant where night 2 is in Nowy sącz?»), a new constraint beside the
answer («B; make max distance 90km then»), a wish in words the planner had
used itself («add 15min stop to rest around 12km at wilcza przełęcz»).
Three rules were cut while checking 11a's run: «10 min» read as item 10,
«ok, add both» answering «Shall I add both?», and «request changed», since
naming a stop amends the request and the flag fired on answers. The smoke
runs' model rider goes beyond the question in 4 of 24 messages: it answers
what it is asked.

**Commands' time.** 757 calls over the seven runs, 2,079 s. The network
commands are 28 calls and 1,492 s, most of it in the background:
`find-places-along-route` 11 calls, 929 s; `prefetch-references` 17 calls,
563 s. The 729 offline calls take 588 s, about 0.8 s each whatever the
command (`append-note` 0.7 s, `propose-stages` 1.0 s): the process start of
`uv run` and the imports, not the work. Against that, 110.8 min of
coordinator model time and 49.6 min of the workers'.

**The cases.** `runs/turn-cases/<run-id>.jsonl`, untracked (they hold the
owner's words): per rider message after the request, the planner's message
before it, the rider's words, the flags, the turns' labels, and each call
that followed with its label, step and the document it wrote. 79 cases.

#### What it shows

1. **Half the planner's turns run commands** (54% of turns, 50% of the
   context, 43% of the model time). In a graph that runs the procedure in
   code, these turns go, not to a cheaper model: choosing the next
   command, reading its response, cutting it down (75 turns), looking up a
   schema (66).
2. **What needs a model is about a third**: mapping, judgement and
   research together are 29% of the turns, 32% of the context and 39% of
   the model time. Mapping is the largest part, and most of it is in two
   steps: the request and its amendments (60 turns) and the named stops'
   readings (71).
3. **Relaying is a sixth** (17% of turns, 23% of output). A page that
   shows the run's state takes most of it; what is left is prose about a
   trade-off.
4. **Judgement's largest share is the day's stops** (24 fit drafts), a
   ranking and a choice the procedure's table marks as mostly not needing
   a model (direction.md); §7 and the report are 34 turns.
5. **The owner's messages go beyond the question asked in about 60% of
   cases** (21 of 34, by hand), usually beside an answer a widget could
   give («1 sights are ok; 2. ok; 3. top3 with biggest gain; Also add post
   ride activity in Kraków 1h in old town»). So widgets answer most items
   of a message, and free text is needed in most messages: the flexibility
   the owner named is measured, and the mapping (direction.md's tier 3)
   carries more than the first draft assumed.
6. **The smoke runs understate it**: their rider goes beyond the question
   in 4 of 24 messages. A test of free text needs the owner's messages,
   which the cases hold, or a rider brief that adds as the owner does.
7. **Speed: the model is the time.** Commands are about 35 min of 160 min
   of model time over the seven runs, and 25 min of the commands' time is
   the network, mostly in the background. Per offline call, the 0.8 s is
   process start, which an in-process call in a graph removes (about 80 s a
   run); the Overpass query is the one command worth speeding for itself.

**The shares are an upper bound on the gain, not an estimate of it** (owner,
2026-12-29: relaying information to a model has an overhead of its own).
What eats into them:

- *A node's inputs are passed to it.* Today a turn rereads the cached
  conversation, 174.53M context tokens over 979 turns, about 178k a turn,
  mostly at the cache-read price. A node's call has a smaller context, but
  built for it: instructions, the document's schema, the run state it
  reads, each cached less or not at all.
- *What only the conversation holds.* A reason the rider gave only in chat
  has to be recorded where a node reads it, or carried in its input
  (v3.md § *What can leave the planner's context mid-run*).
- *Round trips.* A message that mixes answers with additions (finding 5) can
  take several calls, a mapping and then the fallback to the large model,
  where today it is one turn.
- *The orchestration is not free.* Code running the procedure costs no
  tokens, but the page that replaces relaying is build work, and the
  state passed between nodes is a design of its own.

Task 2 measures the figure that turns a share into a gain: one model node's
cost and time with its inputs passed, against the same decision as a turn
today.

**Seen and not built.** Finding the session that planned a run took a
search over every transcript (the `close-run` call naming it, or the
`/plan-trip` start and its `new-run`); a `--find` that does it is a
candidate for `turn_labels.py` or `transcript_stats.py`, needed once per
run read. The labels' second reading, by a model, for turns the rules place
doubtfully (8 *mixed* turns in 11's run), needs the owner's go, and the
hand check found the labels right on every turn of 11a's run that was read
in doubt (17 turns).

## Design still open

1. **The time box: the owner controls it, without a set figure** (owner,
   2026-12-29). A task ends when the owner says it has found enough; an
   overrun is itself a finding for task 4, a sign the slice it explores is
   larger. Live model calls still need the owner's go, costed first.
2. **Which runs task 1 reads.** Decided while building (§ Built, task 1):
   seven runs, four driven by the owner and three smoke runs, two of them
   single-day (the owner asked for at least one). More runs can be added to
   the same command; the partial planner trials are left out, being one
   decision each.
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
