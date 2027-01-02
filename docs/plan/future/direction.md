# After V1: the planner as a core to experiment around

The owner's direction for after V1, and the evidence gathered for it so far.
A framing kept for its reasons; the scope cut from it is v2.md § *V2's scope*.

## The direction (owner, 2026-12-24)

Deliver a usable and stable V1 first. Then shift the focus toward technical
experiments, with the planner as the core they are built around. These are
thoughts, not decisions; scoping V2 settles them. V2's title and its
categories follow this direction (owner, 2026-12-25).

The questions behind it, in the owner's words:

- «is LLM really required for what it currently does in planning? → analyze
  tools usage and reasoning pattern, then in harness neutral env»
- «which steps are currently easy to replace by ui elements»
- «turn toward tech project → explore technologies using developed backend»
- «different perspective on project — core backend for planning with different
  integration layers, from LLM based agent to more traditional UI»

## What the evidence says so far

Measured 2026-12-24 on slice 11a's closing run
(`20261223T082700Z-multi-day-alt`, 3 days, planner Sonnet 5.5 at high,
`transcript_stats.py` and `session_cost.py`):

- **The cost is orchestration, not interpreting the rider.** 17 rider messages
  against 174 coordinator turns; model time 19 min 46 s against 2 min 45 s of
  tools; $5.68 for the coordinator (cache read $3.19 of it) and $0.09 for the
  Haiku workers. Of the coordinator's 163 calls, 23 wrote a draft, 11 looked up
  a `schema`, 15 were `save-request` (16 request versions), and about 40 piped a
  response through `python3 -c` to cut it down.
- **What the rider writes.** 109 rider messages over 10 planning sessions,
  mostly numbered compound answers to the planner's own questions: «1. ok;
  2. Dino is ok 20min; 3. take 15min at palac kronwo», «1. drop 6-9 and 11,
  take ones below top 12 you mention; 2. take both rabat at 22 and 48». What
  a message means is set by the question asked, which the run's state holds.

Where a model is needed, step by step (procedure step numbers):

| Step | What happens | Model needed |
|---|---|---|
| §1 request | the rider's text to a request record | in part: limits, dates, start, pace and rhythm are form fields; a free wish («breaks after climbs») needs mapping |
| §2–3 route, discovery | fixed calls | no |
| §3.1 named stops | the rider's names to places | in part: a pick from the run's places; a model for a fuzzy name |
| §4 stages, variant | code proposes, the rider chooses | no |
| §5 ranking, prefetch | fixed calls | no |
| §5 research | reading web pages | yes (Haiku today, about 2% of a run's cost) |
| §6 adjusting the day | fit and settle | mostly no: a ranking and a choice |
| §7 review, report prose | judgement and writing | yes |
| §10 corrections | the rider's text to an amendment | in part: most are direct edits |

## A candidate architecture

From the router and cascade research note (research/router-cascade.md), read
against the evidence above. Its tiers reordered:

1. **Orchestration as a state machine, no model.** Code runs the procedure as
   a graph over the typed core; the owner's note on SKILL.md § 10 asked for
   the same (v2.md § *The procedure as a state machine*). This is
   where the turns above go away.
2. **Tier 0, input the state asks for.** At each point the run waits on the
   rider, the state knows what was asked (a variant, a stop's minutes, accept
   or not) and a UI element answers it. A click composes a rider message or
   calls the same core function, never a second path to the plan (D-97,
   D-98).
3. **Tier 3, free text mapped under a schema.** The rider's free text to one
   document the core already validates (`request-amendment`, `stop-readings`,
   `stage-selection`) or `escalate`. A hosted small model first; a local one
   once a replay shows the mapping holds.
4. **Tier 4, the large model for judgement only**: §7, trade-offs explained,
   the report's prose, what tier 3 escalates.

Left out for now: the note's tiers 1–2 (an embedding router, a SetFit
classifier). About a hundred rider messages train neither, and with tier 0
most of what they would classify is a click. Revisit when logs hold enough
free text. The research workers stay as they are.

## Experiments, in order

Each the cheapest that can change the next:

1. **What the planner's turns do.** Label each turn of the recorded
   transcripts as mapping, running commands, judgement, research or relaying,
   and sum turns, tokens and time per label: v2.md § *Test levels: from slice
   10a's close*, *Planner cases as exploratory tests*. Offline.
2. **One command as a typed core**, `propose-stages` end to end: v2.md
   § *A typed entry per command*, option (a). The first graph node, and the
   backend's first API.
3. **Tier 3 on replay.** (state, rider message) to an amendment, judged
   against the recorded runs' decisions; the measure is the rate of
   confident wrong mappings, an escalation costing only money. A live trial
   needs the owner's go.
4. **The orchestration stack** (LangGraph or another), chosen once 2 and 3
   show what a node needs; outside `src/` (AGENTS.md § Code boundaries).
5. **One frontend without a model**: the variant choice as a page over the
   typed core.

## More of the owner's thoughts (2026-12-24)

Each with what the plan files already answer and what is left.

### A simpler model for the simpler steps

«agent using sonet model to fill report template + process plans/results from
research — simpler procedure could be handled by simpler model»

- *Answered in part.* The coordinator already runs on Sonnet 5.5 at high in
  the smoke runs and in the closing run above (v2.md § *Cheaper models and
  further delegation*: about 25% cheaper per run than Opus). The report
  delegated to its own worker was measured there: since code writes the
  figures, the report takes 2 turns and 3–12% of the coordinator's output, so
  a worker would move little. Merging research results is code
  (`merge-research`); the workers run on Haiku.
- *Left.* With the state machine, the model is chosen per node rather than
  per run: the report's prose, reading research results, the tier-3 mapping,
  each on the cheapest model that holds. Most of the coordinator's turns are
  orchestration, which the state machine removes rather than moves to a
  cheaper model; experiment 1 tells the two apart. Whether a report writer
  with no conversation can say what the rider decided and why (the request's
  versions and the dialogue record hold it) is what a trial would show.

### What the planner needs in its context

«does planning agent need all context of data along a planning process? —
tbd»

- *Analysed, not designed* (v3.md § *What can leave the planner's context
  mid-run*). The peaks measured: 218k tokens for one day, 264k for two, and
  303k in the 3-day closing run above; one planner decision in a trial about
  90k. Each procedure step's *Takes* names its inputs, and a day already
  reads only its span, the start time and the trip's answers (D-106).
- *Left.* In a state machine a node is given its step's inputs, not the
  history, so the question turns into: what does the conversation carry that
  no run document does (a reason the rider gave only in chat, a preference
  never put into the request)? Each such item is either recorded where it is
  read or a reason the history stays. v3.md § *Profile where a run's tokens
  go* is the measurement; its one figure that would change a design is
  context spent on evidence that never reached the plan.

### A voice interface

«voice interface». In no plan file before this.

- *Where it fits.* Speech-to-text in front of tier 3: the same mapping to
  a document the core validates, from spoken rather than typed text. The
  rider's answers are short, and with tier 0 the state knows the question
  being answered, so one question at a time suits voice better than today's
  numbered batches.
- *What it has to settle.*
  - Place names: Polish names in English speech. A name is matched against
    the run's own places, never taken as transcribed.
  - Privacy: audio sent to a speech service is a new personal-data transfer
    (AGENTS.md § Repository hygiene: the owner authorises it). A local
    speech-to-text model is the alternative to measure.
  - The answer back: the report is long, so a spoken reply needs a short
    form per day, written by code from the plan.
- *When.* A frontend experiment once tier 3 holds on replay. Use during
  the ride is closer to v3.md § *Information refresh*.

## What came of it

Slice 14 measured and tried it, and V2's scope was approved from that
(owner, 2026-12-30): v2.md § *V2's scope*, with PLAN.md § V2 scope its index.
What was found: research/v2-exploration.md. The first draft of the slices (A
to I) is this file at `9c13cb8`.
