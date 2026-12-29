# After V1: the planner as a core to experiment around

The owner's direction for after V1, and the evidence gathered for it so far.
Read when V2 is scoped. It is a framing, not a list of items: the items it draws
on stay in their version's file (index.md) until scoping moves them.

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

## What it would pull in from v2.md

To be moved at scoping, each kept where it is until then:

- § *Runtime and integration*: *The command line is a large share of the
  work*, *A typed entry per command*, *A chat viewer on the Agent SDK*
- § *A harness-neutral planner*
- § *Testing below the command line*
- § *Test levels: from slice 10a's close*
- § *Cheaper models and further delegation*
- § *The procedure as a state machine*
- § *Planner dynamic UI*

## Proposed slices: a draft (2026-12-25)

**Superseded as the way in (owner, 2026-12-29):** slice 14
(docs/plan/slice-14.md) explores first, what needs a model, the
architecture and the page, and its last task replaces this draft with the
V2 scope proposal; its appendix holds the revised cut discussed that day.

**Draft, not complete and not approved.** A proposition drawn from the
experiments above and v2.md's eight categories, written down so it is not
lost; the owner postponed the rest of it (2026-12-25). Two decisions are
taken, listed at the end with the ones still open. The items stay in v2.md
until a slice is scoped.

| # | Slice | What it builds (v2.md sections) | Shown by |
|---|---|---|---|
| A | **Evidence: what the planner's turns do** | A script beside `transcript_stats.py` labels each planner turn of the recorded runs (mapping, running commands, judgement, research, relaying) and sums turns, tokens and time per label; the rider's messages of those runs become planner cases (§ *Test levels: from slice 10a's close*). The analysis § *A pipeline that builds its own tools* waits on is done here too. Offline, nothing in `src/`. | A table per label over the recorded runs: which steps need a model at all. |
| B | **One command as a typed core** | `propose-stages` as a function from a typed input to a `Result`, no file I/O, the command line and the run store adapters over it (§ *A typed entry per command*). The parameter mechanism is designed here (§ *Planner parameters are configured, not hardcoded*): a typed input is where code default, profile and request meet in one order. | Every scenario replays with no document changed; a first test calls the core with no run folder. |
| C | **The procedure as a state machine, steps with no model** | A graph over the typed core for route, discovery, the stage proposal, ranking and prefetch; the rider's choices scripted from recorded runs. LangGraph or another stack chosen on B's evidence, outside `src/` (§ *A harness-neutral planner*, § *The procedure as a state machine*). Further commands get a typed core as the graph needs them. | A recorded scenario runs through the graph and writes the documents its replay writes. |
| I | **Core improvements** | A slice of rule changes under one replay, as V1's 11a was, kept apart from B and C, which change structure only, so a replay tells their effects apart. Batches below. | Every scenario replayed, each document difference written before the change; a sweep per rule in batch 3; a closing run on a track with a named place outside the pass. |
| D | **First frontend: the run's questions as widgets** | A local page over the graph: the variant choice first, then accepting a plan and a stop's minutes. A click calls the same core function or writes a rider message, never a second path to the plan (D-97, D-98). Every day's draft shown before any day's questions (§ *Planner dynamic UI*, placed in V2 on 2026-12-21). | The owner chooses a variant and accepts a plan on the page, and the run records it as it would a typed answer. |
| E | **Free text mapped to a document** | The rider's text with the run's state, mapped to `request-amendment`, `stop-readings` or `stage-selection`, or `escalate` to the large model; a small hosted model, measured on replay against the recorded runs' decisions. D's page gains a text box. | The rate of confident wrong mappings on replay; a live trial on the owner's go. |
| F | **The plan as state: open choices and parameters** | A plan state, parameters with profiles, rest days, the request's day section (§ *The plan opens as a recommendation…*, § *Rest days*, § *Multi-day*). The plan-state object was deferred in 2026-11 «until a use for one is visible»: D's page is that use, a widget having to know which choices are open. | A plan with open choices shown on the page; one trip planned under two profiles, telling apart what each assumed. |
| G | **Judgement steps: the large model only where it judges** | §7's review, the report's prose and the audit agent (a context of its own, read-only) as graph steps; the audit's two blockers designed here (§ *Judging a whole trip*); whether a report writer with no conversation can say what the rider decided. | An audit catching the recorded cases: the hand-estimated passing time, the shop «just after» lunch 32 km later, the climb breaks absorbed. |
| H | **Research as tasks code issues** | A task list per topic, worked by one worker in order (§ *Research as a list of small tasks*, R2); the research cache's pilot (§ *Does the cache extend to research?*); the 2027 local facts for the chain-shop case. | Breadth first and the stop rule held by construction; `worker_trial.py` against today's baseline, on the owner's go. |

**Slice I's batches.**

| Batch | Items (v2.md) | Evidence they already have |
|---|---|---|
| 1. Places the pass misses | a rider-named place outside the pass; a city by the boundary the track enters; `query-places` by OSM id and by offset; a query shown without sending it | Okiennik Wielki (slice 11's closing run: a rider turn and an unresearched stop); Kraków in no register (slice 11a's run) |
| 2. Clusters and their order | a cluster's most notable member; a one-kilometre gap bridged; a cluster offered as an area | Zamek Ogrodzieniec ranked behind a chapel (slice 11's run); the fortress and Fort Ostróg two entries |
| 3. Where breaks fall and what a stop counts for | a gap check between breaks; the fold read again after a settle; a stop's minutes across purposes; a rider's rhythm met by its own kind of stop; the model's minutes rounded to 5 | the spacing sweep run (`sweep.py --case spacing`); breaks after climbs absorbed twice (slices 10 and 11); 57 min stopped in 2 km (slice 10) |
| 4. The cheap stop | the ranking's pass-by list reaching the rider as two-minute stops | `pass_by` built, unused |
| 5. Discovery's speed | one query for several categories: the bench, its adoption criteria fixed before the live run | 204–224 s a track; designed, no query sent |
| 6. Guards against regrowth | the logic review's step 4 (a test failing when the count of cases rises unannounced); a replay on the core functions, option (b) | needs B's typed entry |

Left out of I: the final and first hour (A-12 asks a real ride's evidence or
a rider's stated pattern first); a loop track, whose fixture
(`single-day-alt-loop.gpx`) goes with I's closing run as an optional second
track. Batch 1's lookup sends a rider's string to Overpass, which needs D-19's
three conditions (the rider's agreement recorded, the transfer disclosed, the
query escaped) or a lookup limited to names the pass holds: the batch's
design puts it to the owner. Batch 5 moves to D if I runs long, since a
rider watches discovery there.

**Order proposed:** A → B → C → I → D → E → F → G → H, with a consolidation
and a stabilisation slice after D and after F. A first: offline and cheap,
and it can change how much of C and E is needed. I after C: batch 6 needs
the typed core, and a rule changed on a typed core touches fewer call sites.
I before D: the first page shows the improved plan, and D's closing runs do
not re-find known faults. D before E: with widgets answering what the state
asks, most input is a click, and the mapping is aimed at the rest
(§ *A candidate architecture*). H last: research is about 2% of a run's cost
and works today; its gain is control. Effort, apart from the order: B small
to medium; C and D the largest (a stack and a page); A and E mostly scripts
and trials; F changes stored shapes, a minor version and a migration for
days keyed by number; I medium to large, batch 3 the most.

**Decided (owner, 2026-12-25).**

1. **The `/plan-trip` skill stays supported through V2.** It is the baseline
   each new path is measured against; each slice from B to G ends with
   today's replay unchanged.
2. **The frontend is a local page for one user**: no hosting, no API key, no
   new personal-data transfer. Map tiles stay a choice of their own (the
   page fetching them discloses the trip's location, V1's § 6.1 (PLAN.md at `4081d4a`)).

**Postponed (owner, 2026-12-25).**

3. *The chat viewer on the Agent SDK folded into D and E* rather than a
   slice: E's escalation is where a conversation with the large model
   remains, and the viewer's points to settle (clicks do not write, atomic
   writes, the login) are D's anyway. Recommended: fold.
4. *What of categories 4, 5 and 7 a slice takes up front.* Slice I now holds
   the items with run evidence, and F the request and plan items the page
   needs; the rest waits for a run through the new path. Recommended: as
   drafted.
