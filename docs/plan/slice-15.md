# Slice 15 — the live console over today's planner

**Status: not started (2026-12-30).** The first slice of V2's scope, approved
by the owner on 2026-12-30: docs/plan/future/v2.md § *V2's scope*.

**To pick up:** its design. Read § What is already known and § Open, for the
design, with v2.md § *A chat viewer on the Agent SDK* and § *Planner dynamic
UI*, whose items move here; then docs/specification/web-ui.md and
docs/development/ui.md for what `web/` does today. The tasks are not written
yet.

## What it is for

A trip planned live on the page: today's planner and its skill, unchanged,
behind the page that so far plays back closed runs. Every later slice of V2 is
judged on it. The look stays as it is, at least at first (owner, 2026-12-29).

## What it holds

- `session/` over the Agent SDK with today's planner and skill
- Text streamed, stop, resume after a reload and a server restart, permission
  prompts on the page
- One turn at a time, each question with an id
- The session id and the turn's end recorded with the run
- Run documents written to a temporary file and renamed
- The rider's wait added to `transcript_stats.py`, which the targets need from
  16 on
- What the page shows during a long command, discovery above all, decided in
  the slice

## Done when

- The owner plans a 3-day trip on the page from the request to an accepted
  plan, every wish in the plan or named as not served
- The server is restarted once on the way and the run goes on
- The closed run plays back the same
- The terminal's `/plan-trip` still works

## What is already known

- **`web/` plays back a closed run**: chat, route, reports, the planner's
  turns, on a FastAPI server and a React client (D-111 to D-118). There is no
  `session/` yet.
- **Only the transcript says where a planner turn ended**, and which session
  planned a run is found by the time of its first message. So both are recorded
  with the run here.
- **Progress is known only when a command ends**, since a run records a command
  at its end. Discovery took 5 min 25 s on a track not in the cache (slice
  10's run).
- **The debug view has no cost**, and loads the transcript measures from
  `scripts/measure/` by file path; they move into `debug/`, the scripts calling
  them there (owner, 2026-12-29).
- **The page stays thin**: it knows the open question, an answer, and what is
  new in the run, so slices 19 and 20 can replace the planner behind it.
- **A tracked test needs a dialogue written for it**: the recorded ones hold the
  owner's words.
- **Pydantic AI has adapters for two chat-page protocols** (AG-UI and Vercel's
  AI SDK), seen in the package and not run.

## Open, for the design

1. Whether the chat pane needs more than plain Python gives for text shown as it
   is written: the first place the LangGraph fallback could be called for.
2. How an old answer is refused: an id per question and one turn at a time per
   run are the likely rule.
3. What the rider sees during a long command, discovery above all.

## What it deliberately leaves out

- Any change to what the planner does: slice 16.
- Clicks that answer a question: V3.
- Hosting, accounts, an API key.

## Before the closing run

Poland's 2027 holidays and trading days in the shipped local facts, which hold
2026 only: to be fetched later (owner, 2026-12-30). Without them a ride date in
2027 has unknown shop days.
