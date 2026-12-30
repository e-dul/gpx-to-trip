# What the V2 exploration found

A summary of slice 14's measurements and prototypes, 2026-12-29 and -30: what
was tried, what it showed, and what it did not. The full record, with every
table, is slice 14's file, § Built, at the commit docs/plan/history.md names. The prototypes' code is on
the branch `prototypes_v2`, never merged.

## Short answers

| Question | Answer | Rests on |
|---|---|---|
| What needs a model? | About a third of the planner's turns: reading the rider, judging, research. Half only run commands. | 7 recorded runs, 979 turns |
| Can clicks replace the chat? | No. About 60% of the owner's messages say more than was asked. | 34 messages read by hand |
| Can a small model read the rider? | For one decision, yes: Haiku 21 of 21. A local 4B model got 5 of 7, and both misses looked valid. | 7 messages, all known to the prompt's author |
| Which framework? | Plain Python with Pydantic AI; LangGraph is the fallback. | five runners over the same steps |
| Who holds the run's position? | The run folder. An engine that holds it breaks when code or answers change. | crash, late-change and new-version tests |
| Can a page be drawn from a run alone? | Yes, at each of 135 moments of a 3-day run. | the page prototype, then `web/` |

## 1. What the planner's turns do

`scripts/measure/turn_labels.py` labels each turn by rules, with no model: four
runs the owner drove and three with a model as the rider.

| Label | Turns | Output tokens | Model time |
|---|---:|---:|---:|
| running commands | 54% | 37% | 43% |
| relaying to the rider | 17% | 23% | 18% |
| mapping the rider's words | 15% | 21% | 20% |
| judgement | 7% | 12% | 12% |
| research | 7% | 7% | 8% |

- **Mapping is mostly two steps**: request changes (60 turns) and readings of
  named stops (71), of 151.
- **The model is the time.** Commands took about 35 min against 160 min of
  model time, 25 of the 35 on the network. An offline call costs about 0.8 s,
  nearly all of it process start.
- **A model playing the rider understates free text**: it went beyond the
  question in 4 of 24 messages.
- **The rules find only half of such messages** (10 of 21, none wrongly), so
  the 60% is the hand count, on three runs.

These shares are the most that could be saved, not a forecast: inputs passed
to a separate call, and messages needing several calls, take some back.

**Cost and wait today**, on three 3-day runs with Sonnet 5.5 at high:

| | Per rider message | Range over the runs |
|---|---:|---|
| Planner turns | 11.6 | 10.8–13.1 |
| Planner cost, at API prices | $0.39 | $0.36–0.43 |
| Wait for an answer, median | 50 s | one in ten over 103 s |

| Run | Rider messages | Planner turns | Planner cost |
|---|---:|---:|---:|
| `20261215T133834Z-multi-day` | 13 | 170 | $5.53 |
| `20261221T143734Z-multi-day-alt` | 21 | 239 | $8.39 |
| `20261223T082700Z-multi-day-alt` | 16 | 173 | $5.68 |

The wait runs from a rider message to the next text that ends a planner turn,
and covers 44 of the 50 messages: the others were not matched in the
transcripts. 21 of the 44 were over a minute.

Compare runs per message, not per run: two runs on one track differed by 66
turns mainly because the rider wrote more in one of them. The first proposal is a wait of its
own: about 6 min on a track not in the cache, 5 min 25 s of it discovery (one
run).

## 2. Running the procedure in code

The steps around choosing the nights were run five ways over the same nodes,
on two recorded trips. All five wrote the documents the replay writes.

| | Plain loop | LangGraph Functional | DBOS, one long workflow | DBOS, one per rider turn |
|---|---|---|---|---|
| Runner's code, lines | 45 | 60 + the function | 119 + the function | 38 + the loop |
| One turn, whole process | 0.8–1.0 s | 1.4–1.6 s | 2.2–2.4 s | 1.4–1.5 s |
| Stored beside the run | nothing | 20 KB | 252 KB | 252 KB |
| Code changed during a pause | no effect | a finished step runs again, silently | the workflow fails | no effect |
| An earlier answer changed | redone from there | nothing happens | nothing happens | redone from there |

The fifth, LangGraph's graph API, matched the replay too and adds a drawing and
a history of states.

- **The shape matters more than the engine.** Riders change their minds over
  days, so the position belongs in the run folder, read from which document
  was made from which.
- **One gap in the run folder**: an answer given and not yet saved is lost in a
  crash. Saving the answer as a run document closes it.
- **A paid step has to look for its own result first.** With that check, only
  the call cut off is paid again, on every engine tried.
- **Research workers cut off halfway** are equal once each turn is saved, about
  12 lines of our own code. The workers were stand-ins.
- **Google's ADK 2 was read, not run**, and ruled out: its Claude classes need
  an API key or Google Cloud.

**Why plain Python with Pydantic AI** (owner, 2026-12-29): riders add and
change things at any point, and Claude runs on the installed login with no key.
LangGraph is ahead on crash recovery inside a cascade and has a head start for
a chat page. An API key accepted, or a chat pane plain Python cannot serve,
would reopen the choice.

## 3. Reading the rider with a smaller model

One decision: from the rider's message, which nights were chosen, what else was
said, or *escalate*. Code checks every answer and writes the documents.

| | Haiku 5.5 | `qwen3.5:4b`, on a laptop with no graphics card | The planner today |
|---|---|---|---|
| Right | 21 of 21 (7 messages, 3 times) | 5 of 7 | — |
| Time | 2.8–5.9 s | 46–66 s | 17–81 s |
| Cost | $0.0015 | none | $0.055–0.335 |

The planner's figures cover more than the reading: also the commands, and
replying to a question.

- **A confident wrong answer is the figure to watch, not accuracy.** The local
  model settled nights the rider was undecided about, and every check passed.
  So what was understood is shown to the rider before it is saved, whichever
  model reads it.
- **What is left over loses its meaning alone.** «nope ignore them» needs the
  planner's message beside it.
- **Pydantic AI and LangChain gave the same answers** with the same local model.
  They differ in Claude on the login and in asking again after a badly formed
  answer, both for Pydantic AI.
- The two models were not on equal terms: the local one had its thinking off.

**The boundary to keep**, whatever decides: a typed question in, a typed
decision or *escalate* out, candidates by id, the same checks for every
decider, and each decision recorded with its input and any later correction.
The record cannot be added afterwards, and it is what a trained classifier or
ranker would learn from (router-cascade.md).

## 4. The page, played back

A prototype page, then the first version of `web/`, step through a closed run:
the chat, the map, the reports and the planner's turns.

- **The core already serves a page.** Its maps and profiles drew from a chosen
  variant as they are, and one moment took at most 35 ms to compute.
- **A message is what ends a planner turn.** The texts between calls fold into
  one progress line, which cleans the chat; long messages stay long.
- **The map has something to show early**: the days at minute 5, against the
  first saved plan at minute 35.
- **Progress inside a command is not known**: a run records a command when it
  ends.
- **Older runs**: of 14 with a dialogue, 5 show fully, 7 without their days'
  route, and 2 do not open, their transcripts not being on the machine.

## What none of this shows

- The whole procedure run by code: five steps were tried, with one branch.
- A rate for any model on messages its prompt's author had not read.
- Request changes and stop readings on a small model: 131 of the 151 mapping
  turns.
- Real research workers resumed through the Claude Code login.
- A live page: streamed text, stopping, resuming, permission prompts.

What V2 does about each: ../v2.md § *The slices*.
