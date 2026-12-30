# Slice 14 — exploring V2: what needs a model, the architecture, the page

**Status: all four tasks done (2026-12-30), waiting to be closed.** Agreed with the owner on
2026-12-29: one exploration slice before V2's scope is committed, three tasks
whose evidence the fourth turns into that scope. The
scope is docs/plan/future/v2.md § *V2's scope*, PLAN.md § V2 scope its index.

| Task | State |
|---|---|
| 1 Evidence | **built** (2026-12-29): `scripts/measure/turn_labels.py`, 7 runs labelled, 79 cases written; the owner's look at the findings is left (§ Built, task 1) |
| 2 Architecture spike | **done** (2026-12-29): plain Python with Pydantic AI, LangGraph the fallback when required (owner; § Built, *Task 2: the comparison and the decision*) |
| 3 UI spike | **built** (2026-12-29): the prototype `prototypes/page/`, seen and accepted by the owner, then iteration 0 from it, the start of `web/` (§ Built, task 3 and *Iteration 0*) |
| 4 Scope proposal | **done** (2026-12-30): approved and moved to PLAN.md and docs/plan/future/v2.md (§ Built, task 4) |

**To pick up:** the slice's close, on the owner's word: the measurements a
decision rests on moved into it, the row in docs/plan/history.md, slice 15's
file started. The owner's look at task 1's findings is still open (§ Built,
task 1, *What it shows*). The time box is the owner's, kept without a figure
(§ Design still open, item 1).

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
one node maps a recorded rider message to the nights chosen, what the message
says beyond them, or `escalate`, with the small model, to see what a model
node needs (not to a `stage-selection`: § Built, task 2).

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

### 3. UI spike: a demo of the page, played back from a recorded run

**Scoped with the owner, 2026-12-29.** A prototype of iteration 1's page
(task 4, *The page's iterations*), with no planner and no model behind it: it
opens a closed run and plays it back, as the demo GIF shows one, but stepped
through by hand. It replaces the first scope, one variant chosen by a click:
clicks are iteration 3. It lives in `prototypes/`, on `prototypes_v2`;
iteration 1 is built afterwards as a slice of its own.

The run is slice 11a's, `20261223T082700Z-multi-day-alt`, on the public
`example/multi-day-alt.gpx`.

- **Playback.** The dialogue, the events and each document's `written_at` are
  all timestamped, so what the page shows at time T is a function of what the
  run held at T. Forward and back by rider message and by step.
- **The chat, cleaner than the console.** The text that ends a planner turn is
  a message; the texts between its calls fold into one progress line. In this
  run 16 of 39 planner texts were the last before the rider's reply, 21 of 89
  in slice 11's, 5 of 43 in slice 9c's. Days mixed inside one message stay as
  they are: that is the planner's wording (iteration 2a).
- **The pane beside it.** The track and its height profile when the GPX is
  loaded; settlements after discovery; the nights and days once a variant is
  chosen; the stops as they are taken; then a switch between the map and the
  report's versions. The days and stops are drawn from the newest stage
  proposal and its selection, not from the plan: in this run the proposals
  held stops from minute 5, and the first saved plan came at minute 35.
  `report.map.report_maps` takes a plan, so the prototype needs its own
  reading of a proposal.
- **The map** on OpenStreetMap tiles, on by default, with a switch (§ Design
  still open, item 3).
- **The debug view.** Per rider message: the turns and their labels, the
  calls, tokens, time and the documents written, from `turn_labels.py` and
  `transcript_stats.py`. Which transcript belongs to the run is given by hand
  here; iteration 1 records the session id with the run.

It answers: whether the layout and the folded chat read better than the
console; what the debug view needs; the front-end technology; how the page
gets its state; which features iteration 1 takes.

**Done when:** the page opens locally on the recorded run and is stepped from
the GPX loaded to the final report, the pane changing as listed above; a test
without a browser compares the page's state at chosen moments with the run's
documents; a written list of iteration 1's features and technology with a
recommendation. Shown to the owner on the page, who judges the layout.

**Not shown by it:** text streamed as it is written, interrupting, resuming,
permission prompts. They need a live session: iteration 1.

#### Questions task 2 leaves

**Status (owner, 2026-12-29): each has its place, and none blocks task 4.**
The spike answered 7 in part; the rest are design questions for the slice that
builds the iteration named, and task 4 carries each into its slice. The
evidence is in § Built, task 2.

| Question | Status | Settled in |
|---|---|---|
| 1 what was understood | decided that it is shown, and corrected, before it is saved; how is open | 2b |
| 2 the other wishes | open | 2b |
| 3 one path for chat and map | decided for V2: everything through the chat; how a click joins it is open | 3 |
| 4 the chat pane's needs | open: the spike had no live text. To settle early, the first place the LangGraph fallback could be needed | 1 |
| 5 the model declines | open | 2b |
| 6 an old answer refused | open; an id per question and one turn at a time are the likely rule | 1, again with clicks in 3 |
| 7 what the rider sees during long work | answered in part: one folded progress line, the research running named below the chat (§ Built, task 3). Progress inside a command is iteration 1's to decide, in its own slice | 1 |
| 8 what a change redoes | open | 2b |
| 9 what a click skips | open | 3 |

The questions as task 2 left them:

1. *What did you understand?* A model can answer confidently and wrongly, and
   every check passes (2 of 7 messages on the local model). How does the page
   show the nights it understood, and how does the rider correct them before
   they are saved?
2. *Where do the other wishes go?* About 60% of the owner's messages say more
   than was asked. The model returns the rest in the rider's words, and nothing
   reads it yet. Shown as a list to confirm, sent on as its own question, or
   kept in the chat?
3. *How do chat and map share one path?* The owner wants a chat, or something
   like it, in the dynamic UI. A typed message and a click should lead to the
   same saved change.
4. *Does the chat pane need more than plain Python gives?* Text shown as it is
   written: Pydantic AI's two chat adapters and LangGraph's client were found,
   not run. This is the first place the fallback could be called for.
5. *What does the page do when the model declines?* Today the question is only
   asked again, with the reason. Who takes it next: a larger model, or the rider?
6. *How is an old click refused?* Every runner took an answer sent to an earlier
   question. Each question needs an id, and a run one turn at a time.
7. *What does the rider see during long work?* Up to four research workers ran
   at once, 0.5–4.9 min each. The run's documents and each worker's steps can
   both be followed.
8. *What does changing an earlier choice redo?* It worked in the plain loop
   after the selection. The page has to say what will be redone before it is.
9. *What does a click skip?* A click on a listed night needs no model. Which
   questions can be answered by clicks alone?

### 4. The V2 scope proposal

From tasks 1 to 3: the slices after this one, each with its *Done when*;
PLAN.md § V2 scope's table, its milestones and § V2 acceptance; the draft
vision in PLAN.md § Goal revised by what the tasks found; direction.md
§ Proposed slices replaced by it. The first draft's slices (A to I) and the
revised cut discussed on 2026-12-29 are the starting points: the full
procedure as a graph answered from recordings first, a live path through the
page with one large-model fallback node, then a smaller model in front of it.

**The page's iterations** (the owner's proposal, 2026-12-29, as agreed the same
day). Faster and cheaper planning goes before a nicer page: it makes the
development itself faster.

| Iteration | Version | Holds | Shown by |
|---|---|---|---|
| 0. Replay and debug tool | this slice | the start of `web/` (D-111): the prototype's functions and look, on a server and a React client of their own, opening every run with a transcript | recorded runs of the current version play through |
| 1. Rich planner console | V2 | chat with today's planner, the map, profile and report pane, simple progress, the debug view | playback of a recorded run, then a live trip |
| 2a. Cheaper planner, same control | V2 | the fixed chain of commands after an answer in one call; responses that need no cutting down; fewer schema lookups; the map and profile of the day being discussed; one day per message; what the runs on iteration 1 showed | turns and cost against iteration 1 |
| 2b. Code runs the procedure | V2 | plain Python with Pydantic AI, a Claude model per decision; what was understood shown, and corrected, before it is saved | the replay's documents, then a live trip |
| 3. Planner context in the page | V3 | elements that follow the planner's context, such as choosing the overnight variant | — |
| 4. Rich UI | V3 | more elements to simplify the flow; nice to have | — |

- **Iteration 0 is the start of `web/`**, not a prototype (owner, 2026-12-29:
  «I don't want it in prototypes, from me it should be start for web dir»; «it
  should have same functionality as prototype, next iteration will keep similar
  UI style(at least initially) and rebuild backend»). It serves the planner's
  debugging while iterations 1 and 2 change the planner, and the owner's look
  at task 1's findings. Built: § Built, *Iteration 0*.
- **Iteration 1 keeps its look, at least at first, and rebuilds the backend
  under it** for a live session. Playback stays, as the way to compare the two
  on the same runs. CI keeps checking that it starts (owner, 2026-12-29).
- *Why 2 is split.* In 2a the model still picks each command; in 2b code does,
  the largest change in V2. 2a saves early and stands if 2b runs long. The
  chain after an answer (`save-request`, `resolve-stops`, `propose-stages`,
  `select-variant`, `rank-candidates`) took about 98 of 627 turns in the four
  driven runs, counted from the cases' shortened command lines, so
  approximate; its single call is later 2b's own step. Cutting responses down
  and schema lookups were 141 of 979 turns over all seven (§ Built, task 1).
- *Why showing what was understood is not left to 3.* The local model was
  wrong on 2 of 7 messages and every check passed (§ Built, task 2).
- *Iteration 1 is kept thin.* The page knows three things: the open question,
  an answer, what is new in the run. 2b then replaces the planner behind it.
- *Tests grow with the page.* What the page shows at time T is tested without
  a browser, with a few browser checks beside it. A tracked test needs a
  dialogue written for it: the recorded ones hold the owner's words.
- **The core's own fixes are a separate track** (owner, 2026-12-29: «it's
  connected to core functionality, maybe later impact UI in meaningful way.
  Also UI is not going to decide on core tasks»): direction.md's slice I,
  places, clusters and breaks. Chosen on their own evidence, the page showing
  what the core gives; this task only places them in the order, not in one
  slice with 2a or 2b, so a difference can be traced to its change.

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

### Task 2: the graph and its control (2026-12-29)

**Settled with the owner before building (2026-12-29).**

- *The model node returns the nights, not a `stage-selection`.* In 11a's run
  the rider's «Recommended is fine» answered a proposal of areas with no
  variant in it (`stages-v1.json`). The planner locked the nights in the
  request, resolved and proposed again, and then chose between two variants
  with the same nights, in its own words. The rider decides the nights; code
  can write the amendment and the readings from them.
- *LangGraph against a plain Python loop as the control*, both making the
  model call through the Claude Agent SDK, as the smoke runs and trials do.
- *Nodes run the commands in-process, which is the wrong way to do it*,
  accepted for a prototype only; the right one is a typed entry per command.

**What is built.** `prototypes/graph/`: five nodes (`propose`, `ask`,
`save_request`, `resolve`, `select`) shared by `graph_runner.py` and
`loop_runner.py`. The run up to the first proposal is replayed from the
scenario; the rider's answers and the selection's prose are the recorded
drafts. No model, no request sent, `src/` unchanged.

**Shown by** `uv run pytest` in the prototype's folder (20 tests), each
comparing the run with the scenario's replay to the same step: every JSON
document's content, the document rows with their `derived_from`, and the
commands called.

| | LangGraph 1.3.6 | Plain loop |
|---|---|---|
| `multi-day-alt` (steps 18–22), a process per rider turn | same as the replay | same |
| `multi-day` (steps 19–36, five splits looping back to the pause) | same | same |
| Crash before or after each of the 4 command nodes, then resumed | same documents | same documents, one answer lost (below) |
| Where the position is kept | `checkpoints.sqlite` beside the run | nowhere: read from the run's `derived_from` rows |
| The nights' turn, the whole process | 1.4 s | 1.7 s |

One measurement each, so the times do not separate the two: the same `propose`
took 266 ms and 453 ms. In the graph's turn the commands take 420 ms
(`propose` 266, `resolve` 136, `save_request` 8, `select` 10); the rest is
process start and imports, which a process kept running pays once.

**What it shows so far.**

1. **The run folder already holds the position.** The loop finds the next
   step from which newest document was derived from which, and stores nothing.
   LangGraph's checkpoint is a second record of the same thing.
2. **The one thing the run does not hold is an answer given and not yet
   saved.** A crash between the two makes the loop ask again; LangGraph keeps
   the answer. Recording the rider's answer as a run document would close it.
3. **The two records can disagree.** After a crash between a command and its
   checkpoint, LangGraph runs the command again. No document changed, only
   because an equal revision is not written twice; the call is recorded
   twice. A node that costs money or time (research, a model call, the
   prefetch) would be paid again unless it first checks the run. The loop did
   not repeat a call that had finished.
4. **The state passed between nodes is small**: the rider's last answer.
   Everything else is read from the run.
5. **What LangGraph gives beyond the loop**: the graph drawn from the code
   (`spike.py mermaid`), a history of the state at every step (`spike.py
   history`), and a named pause. Its cost: 32–57 KB of checkpoints, a
   dependency tree that includes LangSmith (its tracing is switched off in
   the runner, since it would send the run out), and three rules to know: a
   paused node runs again from its first line, checkpoints are ordered by the
   clock, and the default durability writes them late.

This is five steps with one branch. Parallel work (days researched at once,
asking while workers run) is where a framework may earn more, and is not
tried here.

**Decided while building.** `multi-day` starts at its first proposal (step
19) rather than step 33, to exercise the loop back to the pause; in the
recorded run several of those splits were the planner's own tries, not one
rider message each. The selection reuses the recorded prose.

**The model node (2026-12-29).** `mapper.py`: the
planner's last message, the proposal's areas and the rider's message go in;
the nights as `area_id`s, a `leftover` in the rider's own words, and
`escalate` come out. The id rather than the name, since two areas can share
one (Gródek nad Dunajcem at km 130 and 132). Code then checks the answer
(listed areas, their count against the days, route order, each night pinnable
by its name, every leftover a copy of the rider's words) and treats any
failure as an escalation. Code writes the amendment and the pins' readings. An
escalation returns to the pause with its reason: the large model that would
take it is not in the prototype. The leftover is kept in the answer and not
acted on.

*Shown by* 23 offline tests with a stand-in for the model, both runners: from
the nights of «Recommended is fine» alone, code reaches the replay's
selection with one difference, the quote (the recorded planner put its own
question into it); an escalation changes no document. So the three drafts the
planner wrote there need one answer from a model, not three.

*The cases* (`cases.py`), four agreed and three harder ones from the same
decision; the words stay in `runs/turn-cases/`. Slice 13's run is no longer on
disk, so its case takes the areas of the `multi-day` scenario, the same track.

| Case | Expected | The same decision today: turns, model time, cost |
|---|---|---|
| `recommended` (11a's 2) | both nights | 9, 24 s, $0.130 |
| `option-a` (13's 3) | both nights, «extras» kept | 5, 27 s, $0.125 |
| `nights-and-wishes` (10's 5) | both nights, six wishes kept | 14, 81 s, $0.335 |
| `question-back` (10's 4) | escalate | 2, 22 s, $0.055 |
| `second-night` (11's 3) | both nights, one settled a message earlier | 9, 32 s, $0.171 |
| `half-settled` (11's 2) | escalate | 7, 25 s, $0.119 |
| `variant-question` (10's 3) | escalate | 4, 17 s, $0.083 |

Today's figures are the coordinator's turns from the rider's message to
`select-variant`, or to the end of the reply where none followed, at the
prices of `session_cost.py` with every cache write at the 1-hour rate. They
cover more than the mapping: the commands run between, the reply to a
question, and in `nights-and-wishes` the wishes acted on.

*An outcome* is `right`; `cautious`, an escalation where the rider had chosen;
`lost`, a wish missing from the leftover; or `wrong`, nights the rider did not
choose. Only the last two are silent.

*A gap in the package, found while building.* A night can be pinned only by the
name of a place inside its area (`pins.resolve_day_end`). A pick such as «near
Rdziostów», which the planner offers, has no name to pin, and the node
escalates it. A pin by area id would close it: for the write-up's list of
changes `src/` needs.

*The live trial* (2026-12-29, `model_spike.py --live --trials 3`, Haiku 5.5
through the Agent SDK, the owner's go): **21 of 21 right**, none cautious,
lost or wrong; the leftovers read whole, not only by the judge's key words,
and no wish was missing.

| | Model node | Planner today (the table above) |
|---|---|---|
| Cost of a call | $0.0015 the first time, $0.0007 with the prompt cached | $0.055–0.335 a decision |
| Time | 2.8–5.9 s, median 4.7 s | 17–81 s of model time |
| Tokens | about 5.1k in, 0.2k out for `recommended` | |

The whole trial cost $0.02. The cached price is a repeat of the same prompt,
which a real run does not have: $0.0015 is the figure to use.

*What it does not show.*

- **The cases are not unseen.** The prompt was written with the seven messages
  read, and names their shapes (an option's letter, «maybe», a night settled
  earlier). Seven messages from two riders, one of them a model, on two tracks:
  evidence that the mapping can work, not a rate. A measure needs messages the
  prompt's author has not read.
- **One decision, the easiest to check**: a pick from a list. The request's
  amendments and the stops' readings (131 of the 151 *mapping* turns of task
  1) have no such list.
- **A leftover loses what it points to.** «nope ignore them» and «a castle also
  20min there» are copied exactly and mean nothing alone. Whatever acts on a
  leftover needs the planner's message and the rider's whole message with it,
  so a mixed message costs a second reading (task 1, *Round trips*).

### Task 2: the comparison and the decision (2026-12-29)

**Decided (owner, 2026-12-29): plain Python with Pydantic AI, falling back to
LangGraph when required.** Later decisions may change it. The owner's reason not
to weigh it longer: much of the work should port easily between the two, and the
biggest step is moving towards either of them. What ports is what sits behind
the three boundaries (item 1 below); the step runner is what would be rewritten.

The stacks compared are the
owner's three: plain Python with Pydantic AI and DBOS, LangGraph, Google ADK 2.
The owner then named two main competitors, LangGraph's Functional API and plain
Python with Pydantic AI and DBOS, and asked how each fits a future page: both
were built and run (*The two main competitors, run*, below). ADK was read in
its documentation on 2026-12-29 and not run. Pydantic AI ran with a stand-in
for the model, then live on a local one and on Haiku, once per recorded message.

**What was decided on.**

1. **Three boundaries of our own come first, whatever the stack**: typed
   entries to the core, a *decision* boundary with no prompt in it, and the
   run folder as the only record of where a run stands.
2. **The procedure in plain Python**, the next step read from the run's
   documents, as `loop_runner.py` does.
3. **Pydantic AI behind the decision boundary**, for the decisions a language
   model makes.
4. **DBOS when a named need arrives, and then one short workflow per rider
   turn**, never one that waits for the rider. Several days researched at once
   is not that need by itself: a check of our own saved as much there.
5. **LangGraph is the fallback**, its Functional API before its graph API. What
   would call for it is in the summary below, *What would change it*.
6. **Not ADK 2.**

#### Summary: both candidates, for and against

**A** is plain Python with Pydantic AI, DBOS added when needed. **B** is
LangGraph with LangChain. The parts can be mixed: Pydantic AI also runs inside
LangGraph. Each was read against task 1's findings and the owner's research
note (future/research/router-cascade.md); the cascade was tried on both
with stand-ins for the tiers, in a scratch script that was not kept.

*Against what task 1 found.*

| Task 1's finding | A: plain Python + Pydantic AI | B: LangGraph + LangChain | Better |
|---|---|---|---|
| 54% of turns run commands | code runs them (run) | the same (run) | equal |
| 15% map the rider's words, mostly request changes and stop readings | a typed answer, checked by code; tried on the nights only | the same, with the same answers from the same model (run) | equal |
| 17% relay what the run holds | the page reads the run | the same, and a stream of steps in the process that runs them (run) | B, slightly |
| 7% judge, most of it the day's stops | any function: a ranking, a learned ranker, a model | the same | equal |
| About 60% of the owner's messages go beyond the question | the wish becomes a document, and the next step follows from it: a change after the selection was redone (run) | each place a wish can arrive needs an edge, or a new run of the function: the same change did nothing (run) | **A** |
| The model is the time, and each command's start 0.8 s | commands called in the process | the same | equal |

So most of what task 1 promises comes from code running the procedure, not from
the framework. The finding that separates them is the riders who say more than
they were asked.

*Against the router and cascade.*

| What the note brings | A | B | Better |
|---|---|---|---|
| Tiers: rule, classifier, small model, large model | an ordered list of deciders, a short loop (run) | a node per tier, `Command` to the next, as the note sketches (run) | equal; B draws it |
| Crash while the large model answers | the tiers before it run again (run), unless each decision is saved as a run document | goes on at the large model (run) | B |
| An answer our check refuses | the library tells the model why and asks again (run) | the second try is ours | A |
| Haiku, then a larger Claude, on the login | its own provider for both (Haiku run, the larger one not) | an API key or a community wrapper | **A** |
| Answers held to a schema | yes (run on the local model) | yes (run on the local model) | equal |
| Embedding router, SetFit, GLiNER | a separate library behind the boundary | the same | equal |
| A log of tier, confidence and correction | the decision as a run document, ours to build | the state's history holds the tier; the correction is ours. Our own types must be registered to be stored | equal |
| Replaying the log to set thresholds | ours, from the cases | ours; LangSmith's evaluation would send the riders' words out | equal |

*What the note adds whichever is chosen.*

- **A confident wrong answer is the figure to watch, not accuracy.** The local
  model showed it: 2 of 7, both passing every check. The note's remedy, show
  what was understood and let the rider confirm, is the page's first step.
- **The first tier is the page.** A click is exact and costs nothing. The
  tiers after it take the free text beside it, about 60% of the owner's
  messages, so they are needed too.
- **A reason before the choice.** The note advises it; `Mapped` asks for the
  nights first and `escalate` last. Not tried; it may help a small model.
- **No classifier yet.** 79 cases are too few to train or calibrate one: a
  rule, then Haiku, then a larger model, with each decision recorded.

*For and against.*

| | For | Against |
|---|---|---|
| **A** | the position is the run folder's, so late changes and new versions during a pause work; Claude on the owner's login; a refused answer is asked again with the reason; the least code to run the steps (45 lines) and nothing stored beside the run | no drawing, history or stream of steps unless built; a crash repeats finished calls unless results, and a worker's turns, are saved by our code (about 12 lines, run); parallel work is ours to write; an online update check to switch off |
| **B** | drawing, history and stream of steps; goes on at the tier or task it had reached; parallel tasks built in; a head start for a chat page; one family for steps and model calls, widely used | a second record of the position, which can disagree with the run; as built, a late change does nothing and a changed procedure may repeat steps silently; Claude needs a key or a community wrapper; LangSmith to keep switched off; 59 packages before LangChain, against 38 |

**A was recommended, and chosen**, for two reasons that come from the owner's own
use: riders change and add things at any point, and Claude runs without a key.
The second was run: the seven messages once each to Haiku through Pydantic AI,
on the login: 7 of 7 right, the nights the same as through the Agent SDK, 2.2–5.6 s
a message, 3.0–3.8k tokens in against about 5.1k. It reports tokens and no
cost. One copied wish in an escalated answer had lost two of the rider's words:
the check for exact copies is skipped once the model has escalated.
Where B is ahead, crash recovery inside a cascade is worth about $0.0015 for a
Haiku call, and saving each decision as a run document (*What `src/` needs*,
item 4) gives A the same.

**What would change it.** An API key accepted would remove one of A's two
reasons. Two more conditions were named, and the owner answered that both are
partly here already (2026-12-29):

- **Chat.** «chat(or similar style iteraction) will be part of dynamic UI». A
  chat pane beside the map is planned, so it is a requirement, not a condition.
  It needs text shown as it is written, and the pane's messages taken by the
  same path as a click. LangGraph has a client library for its own server,
  Pydantic AI adapters for two chat protocols; neither was run. Task 3 tries
  the pane.
- **Paid steps at once.** «like research we currently do for multiple days
  independently». The seven runs of task 1 started 2–11 research workers each,
  up to 4 at the same time (one 3-day run had no overlap), each 0.5–4.9 min
  and 5–18 turns. Tried on both (`research.py`, below): once each turn is
  saved, neither repeats more than the call a worker was in. This no longer
  separates the two.

*Research workers cut off halfway.* Four workers at once, each an agent of 4–11
turns with a paid search, a stand-in for the model; the program ended inside
worker 3, then started again. 58 calls in a whole run.

| Calls paid again, cut at worker 3's turn | 2 | 6 | 9 |
|---|---:|---:|---:|
| A, finished results saved | 12 | 33 | 34 |
| A, each turn saved too | 4 | 2 | 2 |
| B, LangChain's agent with its checkpoints | 3 | 3 | 2 |

- **What B has built in took A about 12 lines**: the worker's messages written
  to a file after each step, and given back at the start.
- **Progress is equal**: both report each worker's step as it happens.
- **Not shown**: a real worker. The model is a stand-in, and going on from saved
  messages through the Claude Code login was not tried, nor its web search.
  Limits and retries for real calls were not compared.

The tiers sit behind our own boundary, so they would move to B unchanged.

#### What is the same work on every stack

Most of the work does not depend on the choice, which is why the choice can
wait and the boundaries cannot:

| Work | Why no stack does it |
|---|---|
| Typed entries per command | every stack calls a function; the package offers a command line |
| Checking a decision, and escalating | what makes nights valid is ours. Pydantic AI's `FallbackModel` moves on when a call fails, or when a function of ours rejects the raw response; it covers language models only, so a cascade with a rule or a classifier in it is ours |
| Not paying twice after a crash | all three may run an interrupted step again (table below), so a step that costs money checks the run first |
| The rider's answer as a run document | the one gap the prototype found in the run folder |
| Replay from recordings, and the cases | they compare our documents |
| The page's questions | what is asked follows from the run's state |

#### The two main competitors, run

The first comparison ran LangGraph's graph API only, and undersold LangGraph:
its Functional API takes the procedure as an ordinary function. That function
(`procedure.py`, 40 lines) is shared here by LangGraph and DBOS. DBOS was
built twice, because its first shape did badly:

- **one long workflow**, which waits for the rider's answers inside DBOS;
- **one short workflow per rider turn** around the plain loop, with the
  position read from the run's documents.

| | Plain loop | LangGraph Functional | DBOS, one long workflow | DBOS, one per turn |
|---|---|---|---|---|
| Both recorded runs, a process per turn | same as the replay | same | same | same |
| Runner's own code, lines | 45 | 60 + the function | 119 + the function | 38 + the loop, sharing the long one's start-up |
| The nights' turn, the whole process (3 runs) | 0.8–1.0 s | 1.4–1.6 s | 2.2–2.4 s | 1.4–1.5 s |
| Stored beside the run | nothing | 20 KB | 252 KB | 252 KB |
| Crash before or after each command, resumed | same documents; an answer not yet saved is lost | same documents; an answer lost in 5 of 8 tries (below) | same documents | same documents |
| A step added to the code during a pause | no effect | **no error: a finished step runs again** | **the workflow ends in an error** | no effect |
| The same pause under a new version number | no effect | has none | **never resumed; the question still shown, the answer taken and unused** | no effect |
| Night 1 changed after the selection | redone from the change | nothing happens: the function has ended | nothing happens | redone from the change |
| Three paid calls at once, crash as the second saved its result: calls paid twice | 3 | 2 | 2 | not run; as the long one |
| The same, each call looking for its saved result first | 1 | 1 | 1 | not run |

What this shows:

1. **The shape decides more than the engine.** Where the engine holds the
   pause, a new version or a late change breaks it; a trip is planned over
   days, and riders change their minds. Where the run folder holds it,
   neither matters. A LangGraph function per turn should gain the same; not
   tried.
2. **The check for a saved result earns more than either engine.** With it,
   only the call cut off halfway is paid again, on all three. An engine
   without it repeats a call that had finished and not yet reported.
3. **LangGraph's Functional API can lose the rider's answer**, though asked to
   save before going on (`durability="sync"`): it writes the answer in the
   background, and a crash within the first moments came first. The question
   stays open, so the rider is asked again.
4. **DBOS's waiting workflow holds a thread** for as long as the rider thinks,
   and keeps its process from ending. Parking it is a feature of DBOS's paid
   licence; it was not enabled. A workflow per turn needs neither.
5. **What DBOS adds over the loop, per turn**, is the answer kept through a
   crash and a finished step not run again. The rider's answer as a run
   document (*What `src/` needs*, item 3) gives the first without it.

#### How each fits a future page

| What a page needs | Plain loop | LangGraph Functional | DBOS, per turn |
|---|---|---|---|
| The open question, read by another process | from the run | from its database; still shown while an answer is being worked on | from the run |
| Progress while a turn runs | the run's documents appear one by one | the same; also a stream of steps, inside the process that runs them | the same; also the steps done, read from any process |
| An answer clicked in an old tab | taken as the answer to the current question | the same | the same; a turn's id can stop a double send |
| An earlier answer changed | works | does not, once the function has ended | works |
| A page upgraded during a pause | works | may repeat steps silently | works |
| Ready parts for a chat page | none | a client library, made for LangGraph's own server | none from DBOS |

- **None shuts out a kind of page.** Each is a Python library behind whatever
  serves it. The page should talk to our own three calls (the open question,
  an answer, what is new in the run), so an engine can change behind it.
- **The easiest to fit is the one whose question lives in the run folder.** A
  map page mostly shows documents, and changes to an earlier choice are its
  everyday case. For a chat page LangGraph has a head start.
- **Pydantic AI ships adapters for two chat-page protocols** (AG-UI and
  Vercel's AI SDK), usable for a chat pane whatever runs the steps. Seen in
  the installed package, not run.
- **Ours to add on any of them:** an id on each question, refused when stale;
  and one turn at a time per run. The prototype's nodes change the process's
  folder and output, so two turns in one server would mix: typed entries
  remove that (*What `src/` needs*, item 1).

#### The model call: Pydantic AI and LangChain

Pydantic AI was first compared with LangGraph alone, which was not a fair
match: LangGraph runs steps, and LangChain is its usual partner for calling a
model. LangChain was added behind the same boundary (`deciders.py`). Both ran
the same tests on a stand-in for the model.

| | Pydantic AI | LangChain 1.7 |
|---|---|---|
| A typed answer from the model | yes | yes |
| An answer in the wrong shape | asked again by the library | handed back as an error; the second try is ours |
| Claude on the Claude Code login | its own provider | API key; community wrappers only for the login |
| Another model | a name, or a model object | a name, or a model object, a package per provider |
| Added packages | 8 over the Agent SDK alone | 1 over LangGraph, plus the provider's |

- **Neither choice ties the steps to a model library.** Either runs behind the
  boundary whatever runs the steps, so this does not separate LangGraph from
  plain Python.
- **The model call can do without Claude Code.** The seven recorded messages
  went once each to `qwen3.5:4b` on the owner's laptop, through Pydantic AI and
  Ollama 0.40.26, with the same prompt and checks and no key.
- **That model is not good enough as it is: 5 of 7 right, 2 `wrong`**, where
  Haiku had 21 of 21. Both wrong ones are the worst kind: the rider was
  undecided (`question-back`, `half-settled`) and the model locked the
  planner's recommendation. Every check passed, since the nights were listed
  ones; the doubt was copied into the leftover, which nothing reads. So the
  nights understood are shown to the rider before they are saved, whoever
  decides. Its thinking was switched off for speed and Haiku's was not, so the
  two were not tried on equal terms.
- **It was slow there: 46–66 s a message**, against 2.8–5.9 s for Haiku. 38–52
  s went on reading 1,750–2,397 tokens, the rest on the answer: processor only,
  no graphics card. Nothing of the prompt was reused between messages, though
  each starts with the same instructions. An exact repeat was reused.
- **LangChain gave the same seven answers**, word for word, with the same model
  and settings (`langchain-ollama`): 47–65 s a message against 46–66 s, the
  same token counts, about 20 lines to connect it. For a local model the two
  libraries do not differ. What is left between them is Claude on the login,
  the second try, and LangSmith coming with LangChain.
- **One whole LangGraph run with that model inside** (`multi-day-alt`, the
  `recommended` message, through LangChain): the replay's documents, but for
  the quote, which holds the message sent. Its model call took 5 s, not 59:
  Ollama still held that exact prompt from earlier.
- **Pydantic AI checks online for updates daily** unless told not to; the
  prototype turns it off.

#### The three stacks

| | Plain Python + Pydantic AI + DBOS | LangGraph 1.3 | Google ADK 2 (2.17) |
|---|---|---|---|
| Steps with no model | any function; DBOS marks it a step | any function | function nodes, documented as «without AI» |
| Pause for the rider | the loop returns; DBOS: a workflow waits in `recv` (both run here) | `interrupt` (run here) | `RequestInput`, with a schema for the reply |
| Where the position is kept | the run folder; with DBOS, a SQLite or Postgres database too | checkpoint database (run here) | session database |
| A step cut off by a crash | runs again (run here); DBOS: «at least once», never after it completed | runs again (run here) | tools «at least once» |
| A pause that outlives a code change | the run folder does not mind; a DBOS workflow recovers only on compatible code, by a version or a patch (run here) | graph API not tested; the Functional API repeats a finished step (run here) | changing a stopped workflow before resuming is not supported |
| Parallel steps | `asyncio` or threads; DBOS: steps started in a fixed order, or queues (run here) | tasks (run here); `Send`, nodes of one super-step | parallel nodes |
| Claude on the installed login, no API key | yes, a `claude-agent` provider over the Agent SDK | through our own Agent SDK call (run here) | its Claude classes take an API key or Google Cloud; ours would be a function node |
| A local model | Ollama, its output held to a schema | our own call, or LangChain's classes | Ollama, vLLM and others |
| A model that is not a language model | any function; Pydantic AI is not involved | any function | any function; an experimental classifier node, whose own classifier wraps a language model |
| Packages installed, the Agent SDK included | 38; 47 with DBOS | 59, LangSmith among them | 56, a web server and Google's client among them |

The Agent SDK alone is 30 packages. Every stack can host the design; they
differ in what they add and what they assume.

- **DBOS** is the best fit of the three if durability is needed, used per
  rider turn: 38 lines around the plain loop, which stays as it is, so it can
  be adopted later or dropped.
- **LangGraph** works. Its graph API brought a drawing and a history; its
  Functional API takes ordinary code, with the least stored and a stream of
  steps. Its costs here are the silent repeat after a code change and a
  position that ends with the function.
- **ADK 2** has the most built in, and the most that is Google's: the
  Claude classes ask for the key the owner ruled out (2026-12-25), so its
  agents, sessions and evaluation would be bypassed for our own call.
- **Pydantic AI** earns its place at the second provider, a local model
  beside Claude, and with its test models. For one Claude call the prototype's
  own function does the same. Its `claude-agent` provider is documented as for
  one's own use, not for a product offered to others: that holds for a local
  page for one user, each on their own login. It ignores the temperature.

*What would bring a durable engine in*: paid steps that must go on by
themselves after a restart; waits the page does not drive; or retries and
rate limits written by hand twice. None holds in the steps built here.

#### When the model is not a language model

The owner's condition: a choice made now must not shut this out. What could
sit at each decision later, from direction.md, router-cascade.md and
route.md:

| Decision | Today | Could become | What it reads |
|---|---|---|---|
| What a message is about | language model | an embedding router or a small trained classifier | text, and the question asked |
| Which listed item is meant (a night, a place, a variant) | language model | similarity over the list | text, and the candidates by id |
| Which climbs the rider means (D-110: the tool orders, the planner says which) | language model | a classifier choosing an order and a count | text, and the climbs' figures |
| Which stops a day takes | language model over a ranking | a ranker learned from accepted plans | figures only, no text |
| How long a kilometre takes this rider | the speed model | a regression on the rider's past rides | the route table's rows |
| Prose, trade-offs, §7 | large language model | stays one | the plan |

Two of these, the day's stops and the rider's speed, take **figures, not text**. A stack whose unit is
an agent with a prompt and messages has no place for them; one whose unit is a
function does. So:

- **The boundary is a typed question in and a typed decision out**, one per
  kind of decision, with `escalate` always possible. Prompts, messages and
  tokens stay behind it. In the prototype: the message, the areas and the day
  counts in (`NightsQuestion`), the nights or an escalation out (`Decision`).
  Four deciders stand behind it unchanged: the Agent SDK, Pydantic AI,
  LangChain, and a stand-in with no model.
- **Candidates go in by id and come back by id**, as the nights do. The same
  shape serves a language model, a similarity search and a click.
- **A decision says who made it**: kind, name, version, and a confidence where
  the decider has a real one. None where it has not: a language model's own
  estimate is not a calibrated probability.
- **The checks are the same for every decider**, and sit outside it.
- **A cascade is an ordered list of deciders**, each allowed to pass on.
- **Every decision is recorded, with its input and what the rider corrected
  later.** This is the one part that cannot be added afterwards: it is the
  training and test data any of these models needs. direction.md left the
  classifiers out because about a hundred messages train neither.
- **The features stay raw.** The route table keeps terrain and density apart
  and carries no time and no score (D-23). A model reads it as it is.
- **A predicted figure is a different thing from a decision.** A learned
  riding time would enter the core as one replaceable function, since every
  time and limit reads one figure (D-09), shown as modelled and approved as a
  specification entry first. It never comes from a decider.
- **The backend is a process that keeps running.** A local model is loaded
  once, not at each command.

#### State machine, or something else

| | Against task 1's table |
|---|---|
| The agent as today | 54% of turns choose and run commands. Most flexible; stays as the baseline |
| A fixed graph | removes those turns; each new path is an edge, and a correction can arrive anywhere |
| **The next step from the documents** (recommended) | removes the same turns; a changed request makes what was derived from it stale, and the loop redoes that. No position to keep in step |

It is still a state machine: its state is the run folder rather than a node's
name. *Not shown*: a correction after the selection (§10), and whether every
later step leaves a document the rule can read. That is the first thing for
the slice that builds it to check, on a full recorded run.

A message no small model can take goes to the large one with the state
(docs/plan/future/v2.md, slice 20).

#### Which model at which node

| Node | Model | Evidence |
|---|---|---|
| Every command, the next step, the drafts | none | the prototype |
| The nights from free text | Haiku 5.5 | 21 of 21, about $0.0015 and 5 s a message, on cases its author had read |
| Request changes, stop readings | Haiku 5.5 first, checked the same way | none yet: 131 of 151 mapping turns |
| Variant or its area-based copy | none: the variant with named places | 134 of 138 recorded selections took it, all but one of 29 runs throughout. That run's planner wanted no detour the rider had not chosen; the page can offer it |
| Research | Haiku 5.5, as today | about 2% of a run |
| §7, the report's prose, what is escalated | Sonnet 5.5 | as today |

#### What it changes in the tests

- **A node is tested alone**: given documents, a stand-in for the decider,
  compared documents. 88 tests run in the prototype, DBOS left out, the page's needs and
  the code changes among them.
- **The replay** (testing § 6) stays the reference, and could call the typed
  entries instead of the command line.
- **The decision cases are a new level**: a message, the state and the
  expected decision, scored `right`, `cautious`, `lost` or `wrong`, for
  any decider. A set held back from the prompt's author comes first.
- **The planner trial** (testing § 5) shrinks to the judgement nodes; **the
  smoke run** still shows the whole.

#### What `src/` needs

In order. The core is closer than expected: `variants.propose` and
`resolve_stops` already take values and return values, and only their handlers
touch the run.

1. **Typed entries**, starting with `propose-stages`: read the inputs, call
   the core, write the document, return the `Result`, with no `argparse`. The
   command becomes a thin caller. There are 31 handlers; they move as a node
   needs them.
2. **The call recorded below the command line.** A run's `tool_call` events
   are written in `cli/app.py`, so a node calling a typed entry would leave
   none.
3. **The rider's answer as a run document**, written before anything acts on
   it.
4. **The decision as a run document**: input, outcome, decider, correction.
5. **The next step as a function** over a run's documents.
6. **A pin by area id**, for a night with no place inside it.
7. **A paid step that looks for its own result first.**

3, 4 and 6 change stored shapes, so each needs a specification entry.

#### How a developer sees it

The prototype writes one line per node: name, process, time, status. With
items 2 to 4 the run folder holds the same and more, and `dev_page.py` can
show it: what ran, who decided, what was escalated and why. Pydantic AI and
DBOS can both emit OpenTelemetry; kept local, it adds timings and no
second truth.

#### Sources

Read 2026-12-29: Pydantic AI
([claude-agent](https://pydantic.dev/docs/ai/models/claude-agent/),
[DBOS](https://pydantic.dev/docs/ai/capabilities/durable_execution/dbos/),
[models](https://pydantic.dev/docs/ai/models/overview/),
[Ollama](https://pydantic.dev/docs/ai/models/ollama/),
[testing](https://pydantic.dev/docs/ai/guides/testing/)); DBOS
([workflows](https://docs.dbos.dev/python/tutorials/workflow-tutorial),
[communication](https://docs.dbos.dev/python/tutorials/workflow-communication),
[recovery](https://docs.dbos.dev/production/workflow-recovery),
[architecture](https://docs.dbos.dev/architecture)); ADK
([graphs](https://adk.dev/graphs/),
[human input](https://adk.dev/graphs/human-input/),
[resume](https://adk.dev/runtime/resume/),
[Claude](https://adk.dev/agents/models/anthropic/),
[classifiers](https://adk.dev/agents/models/classifiers/)); LangGraph
([graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)).
Package counts: `uv pip compile` for Python 3.12.

### Task 3: the page, played back (2026-12-29)

**What is built.** `prototypes/page/`, with its own environment: a FastAPI
server and a plain HTML and JavaScript page with Leaflet, no build step. How to
open it: docs/development/ui.md. The conversation is on the left, with the
planner's texts between calls folded into one progress line and the workers
out named below; the route, the report's versions and the debug view are on
the right. Key design decisions: D-111 to D-118, docs/specification/web-ui.md (owner, 2026-12-29:
FastAPI, «If not major issues will be discovered lets make that also a design
decision»; none was).

**Shown by** `uv run pytest` in its folder: 8 tests, 3 of them on slice 11a's
run where its folder and transcript are given. At each of its 135 moments the
map's stops and nights equal the newest selection's or plan's, and the four
stages come in order (track, proposed, chosen, planned). Driven in a browser:
stepping, a day's view, a stop's details, the reports, the debug view, going
back, play. One moment takes at most 35 ms to compute.

**What it shows.**

1. **The core already serves the page.** A chosen variant's days are the
   plan's own type, so `report_maps` and `profile_svg` drew both; `report_maps`
   asks for a `Plan` and reads only its days, a signature to widen when the
   page is built.
2. **The map moves with the conversation**: 6 stops when the variant is
   chosen, then more after most answers, to 28 in the last plan.
3. **A message is what ends a turn, not the last text before a reply.** Five
   of this run's 21 are not followed by a reply, «Day 2 is settled and research
   is running» among them. Only the transcript says where a turn ended, so
   iteration 1 records it with the message, and the session id with the run.
4. **Folding cleans the chat; long messages stay long.** What is left to read
   is the planner's tables and lists, much of which the map now shows. Their
   length and the days mixed in them are the planner's wording: 2a.
5. **Progress is known only when a command ends**, since a run records a
   command at its end. Between two, and while the model writes, the page can
   only say «working».
6. **The debug view is mostly the existing scripts**: all 173 turns of the run
   fall under a rider message. It has no cost, which `turn_labels.py` cannot
   give, summing cache reads and writes into one figure.

**Recommended for iteration 1:** all of the above, live, plus text streamed as
it is written, stop and resume. Left out until asked for: the profile and the
map pointing at the same place.

**The owner's look (2026-12-29):** «very nice for 1st iteration, good
fundation to extend later». The front end for iteration 1 is React with
TypeScript (D-114), and the page lives in `web/` (D-111; owner, 2026-12-29).
The transcript reading loaded from `scripts/measure/` by file path moves into
`debug/` in iteration 1, the scripts calling it there.

### Iteration 0: `web/` (2026-12-29)

**What is built.** `web/server/` (package `gpx_to_trip_web`, a uv workspace
member: `api/`, `view/`, `debug/`) and `web/client/` (React, TypeScript, Vite,
Leaflet). The prototype's functions and look, and beside them: a run opened by
its id, the newest without one; its transcript found by the time of the
dialogue's first message; the documents read from both places runs list them.
A list in the header switches runs without a restart (owner, 2026-12-29), and
every address names its run: at first a report's did not, and Firefox showed
one run's drawings in the next run's report. `uv sync` still installs no web package. How to run it: docs/development/ui.md.

**Shown on every run with a dialogue** (14; every moment and every rider
message's debug view computed):

| Runs | Result |
|---|---|
| 5 of versions 0.78.0 to 0.104.0 | all shown: chat, route, reports, debug |
| 7 of 0.35.0 to 0.62.2 | chat, reports (they had no drawings yet) and debug; the route keeps to the track once days are chosen, their stored shape being older |
| 2 of 0.31.0 | not opened: no transcript is on this machine |

`vision-1-20261228T182036Z-multi-day` failed in the prototype because its
dialogue holds the harness's summary of a compacted context as a rider's
message; such a message is now left out, by the transcript's own mark.

**Tests and CI.** The server's tests replay the tracked scenario
`multi-day-short` with a dialogue and transcript written for it, so they need no
private run. A CI job of its own builds and tests the client, then the server;
one test starts the real command and asks it for the client and the run.

**Versions.** The machine and CI use Node 18, so Vite is 6, Vitest 3 and jsdom
26, not the newest. `npm audit` names 5 findings, all in the test tools and
fixed only in versions that need a newer Node; none in what the browser gets.

**For task 4:** docs/specification/index.md §4.5 still says «Do not introduce
an Agent SDK application or LangGraph initially». Iteration 1 is one, so the
scope's approval changes that line.

### Task 4: the V2 scope (2026-12-30)

**Status: approved** (owner, 2026-12-30: «all decisions ok, vision ok»), and
moved: the index to PLAN.md, the full description to
docs/plan/future/v2.md § *V2's scope*, what leaves V2 to v3.md;
direction.md's draft slices are deleted and docs/specification/index.md §4.5
rewritten.

#### The baseline the targets are measured from

The three 3-day runs the owner drove, on Sonnet 5.5 at high (`turn_labels.py`,
`session_cost.py`; the wait by a scratch script, not kept):

| Run | Rider messages | Planner turns | Turns a message | Planner cost | Cost a message |
|---|---:|---:|---:|---:|---:|
| 10's (`20261215T133834Z`) | 13 | 170 | 13.1 | $5.53 | $0.43 |
| 11's (`20261221T143734Z`) | 21 | 239 | 11.4 | $8.39 | $0.40 |
| 11a's (`20261223T082700Z`) | 16 | 173 | 10.8 | $5.68 | $0.36 |
| **together** | 50 | 582 | **11.6** | $19.60 | **$0.39** |

**Targets are set a rider message, not a run.** 11's and 11a's runs are the
same track two days apart, and differ by 66 turns with five rider messages
between them; a message, they differ by 0.6. A run's total would show how much
the rider wrote before it showed any saving.

**The wait**, from a rider message to the next text that ends a planner turn:
median 50 s, one in ten over 103 s, 21 of 44 over a minute (6 of the 50
messages were not matched in the transcripts, so left out).

The targets set from it, the slices and the scope by topic are
docs/plan/future/v2.md § *V2's scope*; the index and the acceptance, PLAN.md
§ V2 scope.

#### Decided by the owner (2026-12-30)

1. **The nine slices in this order**, 22 being the one that moves to V3 if the
   work on 19 to 21 runs long.
2. **Slice 19 may close without an outcome about the request**: its evidence is
   that code alone writes the documents the replays write. Turned down: 19 and
   20 as one slice.
3. **The targets**: 9 turns and $0.30 a rider message after 16, $0.20 and a
   25 s median wait after 21, the first proposal within 3 min after
   17, missed ones reported and not blocking.

#### Checked against v2.md and direction.md (2026-12-30)

Every section of both was read against the draft. The first draft had named
four things as leaving V2; more were left out, some placed in V2 by the owner.
Added, each now in its slice: the 2027 facts, the first proposal's
target, a stop serving several needs, two places priced as one detour, a local
model compared, the geosearch review, the evidence pilot, reasons given only
in chat, text marked as data, and three small items (one query over several
days, shorter stop notes, chat advice in the report).

Leaving V2 against an earlier placement, by the owner's word of 2026-12-30:

| What | Placed before | Now |
|---|---|---|
| The audit agent | V2 (2026-12-11) | V3; slice 20 takes the check of distances and order in the prose |
| The full logic review | V2 (2026-12-21) | V3, its guards against regrowth with it (direction.md's batch 6; its replay on the core functions is largely slice 19's); each rule changed in 17 and 22 has its table of cases |
| Research as small tasks | «probably V2» (2026-12-15) | V3: research is about 2% of a run's cost |

The rest that leaves is the scope table's *Not in V2* column: moved to v3.md
§ *Left out of V2*, but for the MCP server and declarative commands, dropped
and deleted.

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
3. **The tile source** (task 3). Decided (owner, 2026-12-29): tiles on by
   default, for any track, with a setting that turns them off; tests run
   without them. A page fetching tiles shows the tile server the area on
   screen and the rider's IP address, one more recipient beside the Overpass
   server, which already gets the route's search areas. README.md § *What is
   shared with external services* names each recipient (owner, 2026-12-29), the
   tile server among them since iteration 0.
4. **Where the prototypes live.** Decided for task 2 (owner, 2026-12-29):
   `prototypes/graph/`, with its own `pyproject.toml` and lock file, so the
   framework stays out of the package's. **Prototypes are kept on their own
   branch, not deleted** (owner, 2026-12-29): `prototypes_v2`, never merged.
   Task 3's is `prototypes/page/`, in plain HTML and JavaScript; the web UI
   itself is React with TypeScript in `web/` (D-111, D-114).

## What it deliberately leaves out

- Any change to the product's behaviour, to `src/` or to the `/plan-trip`
  skill: the prototypes sit beside them.
- Rule changes with run evidence (direction.md, slice I's batches): they
  wait for the scope.
- Live smoke runs and trials; any live model call without the owner's go.
- A rider's own track on the page, and any new personal-data transfer but the
  map tiles (§ Design still open, item 3).
