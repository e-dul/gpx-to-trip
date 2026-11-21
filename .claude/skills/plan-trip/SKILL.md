---
name: plan-trip
description: Plan a cycling trip from a GPX track and a request file, producing a validated plan, daily GPX exports, and a report inside a recorded run directory. Use when asked to plan a trip from a GPX track, or to run /plan-trip.
---

# Plan a trip

This is the **spine**: one request, one track, one validated plan, one report,
all inside a run directory that shows what happened. It walks procedure steps
§1, §2, §3, §3.1, §4, §5, §6, §8 and §9 in that order, applies the rider's
corrections inside the run (§10), and closes on their acceptance.

Read docs/trip-planning/procedure/index.md before starting, and at each step
below the file its step table names for the § the step cites. The procedure is
the contract; this
file says which part of it runs today and with which commands. Where the two
disagree, the procedure wins and this file is wrong.

Read docs/vision.md § Non-negotiables. They are not negotiable here either.

## What this skill does not do

Not in this slice. Do not improvise them:

- **§7 review the trip as a whole** — needs a delegated audit pass.
- **A correction after the run is closed** — a closed run takes no writes and a
  new run cannot read its plan (D-47), so every correction happens before step
  10's close.

If the request needs any of these, say so plainly and plan what is left.

## Commands

Every call takes `--run <run dir>`, so the run records it. A call without it
goes unrecorded and did not happen as far as the run is concerned.

**One command per call, and a non-zero exit stops the step.** A command chained
after a refusal runs on whatever the refused one left on disk; repair the
refusal and run the step again. Research is guarded by the tools as well:
`merge-research` refuses a newest research plan with a topic no saved result
answers (`research_topic_unanswered`), and `adjust-variant` refuses research
planned and not merged (`research_not_merged`) (D-71).

Prefix each with `uv run`. If `uv` is missing,
`export PATH="$HOME/.local/bin:$PATH"`.

### 0. Open the run

```bash
uv run gpx-to-trip new-run --track <track.gpx>
```

The track is the one thing a rider always has. `--request <request.json>` is
for a rider who wrote one; most have not, and step 1 is where the request comes
from instead.

Take the run directory from `data.path` and use it for every later call. Do
this first: a call made before the run exists cannot be recorded into it.

**Then start steps 2 and 3 at once, before step 1's read-back.** Both read the
track and nothing the rider wrote (D-19, D-53), so nothing about the request
is waited for: run step 2's `inspect-route` (seconds), and step 3's
`find-places-along-route` in the background, where a cold cache takes about
two minutes. Step 1's conversation is what fills that wait. Read both
responses before step 3.1, and a discovery failure at once, even mid-question:
a category that could not be seen changes what the rest of the run can claim.

Everything the plan rests on goes into that directory, and comes from it.
Procedure § Working notes states the rule and D-06d the reason; here it names
paths: another run's `plans/`, `report-v<N>.md`, `notes.md` and `workers/` are not
inputs, because no field in the manifest could record that they were.

### 1. Establish the request — §1

**§1 takes the rider's own words, not a JSON file.** A rider arrives with a
track and a sentence — *"this one, Saturday, nothing over 70 km, I like
castles"* — and the request is what you build from that with them. Do not ask
them to write JSON, and do not refuse to start without a file.

**Draft it, show it, ask, then save it.** One pass, in that order:

1. **Draft** a `TripRequest` from what they said, inside the record you
   write: the request plus where each of its values came from. Copy the shape
   of `schema --model request-record --example`; open `schema --model
   request-record` only for a field the example does not show (it holds the
   `TripRequest` schema whole).
2. **Show them every field that carries a value**, and say for each one
   whether it is theirs, assumed, or still open. A table or a short list — the
   point is that they can correct it, which they cannot do if the request only
   exists inside your reasoning.
3. **Ask about the gaps that matter.** There is no default start time anywhere
   in this project (R-03), so a ride with no stated time is a question or a
   labelled assumption and never a silent 09:00. Suggest what else is worth
   stating rather than interrogating them: the limits they care about, whether
   a figure is a preference or a hard one, a date, anything that must be in the
   trip. Two or three questions, not a form.
4. **Save it**, and plan from what comes back:

```bash
uv run gpx-to-trip save-request <record.json> --run <run>
```

It writes `input/request-record-v<N>.json` and **refuses** a request carrying a
value nothing accounts for, because a limit you supplied and a limit the rider
stated are the same field in a `TripRequest` otherwise (D-42). The fix for a
refusal is to ask them, never to invent the quote. It also refuses a `track`
that does not resolve to a readable file — cheaper here than at §2, and far
cheaper than after a research pass — and reports the resolved path, which is
the track to pass to every later command that takes one.

After a saved version that is not a single day, or that names
`preferences.extra_categories`, run step 3's call again: it fetches only what
the version adds (`propose-stages` refuses a multi-day request whose pass has
no `overnight`, `overnight_not_searched`).

Each change they ask for is another `save-request`, with `--amend` and only
the changed fields and their words, so the run holds the
version they corrected and the one it replaced. A `locked_decisions` line is
carried verbatim into every later version, unless the rider gives it up: then
it goes into `released` with their words. A version that drops a lock any
other way is refused (`request_lock_dropped`, D-72).

- **Quote, do not paraphrase.** `stated` carries their own words for each
  field. §1 records a constraint as given; a paraphrase is your reading of it.
  A pick among options you offered is quoted as their reply, the labels they
  chose included, never as your option's description. Judgement; nothing
  checks it.
- **A stop line from an answer** takes procedure § Reading user input's form:
  `<line>; <rider's words>`, or `<proposal> (accepted: «<reply>»)`, with the
  question and the reply in `stated` under `mandatory_stops`.
- **A finish is a clock time** (D-74). "Finish 15:00 at latest" is
  `limits.max_finish_time` under `stated`; a soft one is
  `limits.preferred_finish_time`. Never turn a finish into
  `max_day_duration_h`: that field is the hours of the riding day.
- **A value you worked out is derived, not quoted.** "Train at 17:00, 30 min
  from the end" gives a 16:30 finish: that is `derived`, keyed
  `limits.max_finish_time`, with the quote in `from_words` and the step in
  `reasoning` — never under `stated`, which would make it the rider's own
  figure (D-69).
- **An assumption says why.** `assumed` is field to reason, and it has to reach
  the plan's `assumptions` as well — a record is not the plan.
- **A decision is never assumed.** `preferences` (every field of it),
  `rider`, `mandatory_stops`, `locked_decisions` and `notes` are the rider
  saying what the trip is for. Ask, or leave the field empty and record the
  question.
- **Each preference keeps its own quote**: `stated` takes a dotted key,
  `"preferences.interests": "castles would be nice"`, as `derived` does.
- **A value the rider states that a tool computes with goes in its typed
  field, mapped by you; their words stay in `stated`.** The `request` part of
  `request-record`'s schema lists the fields and the values each accepts. *"Lakes and old
  churches"* is `preferences.interest_categories: ["natural", "attraction"]`,
  a priority and not an exclusion (D-53); *"nice viewpoints"* is
  `attraction`, where `tourism=viewpoint` is searched, and not `natural`,
  which is lakes, ponds and summits: on a pond-rich route `natural` first
  fills the ranking with ponds; *"a shop at least every 25 km"* is
  `preferences.resupply_every: {"every": {"km": 25}}` and *"resupply about
  every 30 min as optional"* is `{"every": {"minutes": 30}}`, the rider's unit
  kept and no `minutes`, so the shops are backups, not stops; only *"stop to
  shop every 25 km, 10 min"* adds `"minutes": 10`, a stop of the rider's
  length. *"Snack breaks joined with resupply or viewpoint every 28km"* with
  *"quick 5min stops"* is `preferences.break_every: {"every": {"km": 28},
  "minutes": 5, "prefer": ["supplies", "attraction"]}`, and *"snack breaks at
  shops"* is `"prefer": ["supplies"]`: a stop's `prefer` replaces
  `interest_categories` for that stop (A-19), so it names only what the rider
  asked the stop to be. *"a major meal ~30min"*, with no place, is
  `rider.meal_minutes: 30`; a meal at a named place is a stop line. *"I ride
  about 20"* is `rider.avg_speed_kmh: 20` (D-54). Never assumed; an empty field means the
  project's default. *"water every 20 km"* or *"I'll need toilet stops"* is
  `preferences.extra_categories: ["water"]` or `["toilets"]`: what discovery
  fetches beside its first pass, the words in `stated`. Water is otherwise
  answered from shops and food (D-35), and a category nobody asked for reads
  *not searched*, never *none found*.
- **`preferences.stop_preferences` is what the rider wants out of the stops**,
  in their own words — long visits, or mostly riding along. Record it and plan
  nothing around it: no tool reads it, `save-research-plan` echoes it, and a
  silence is a rider with no preference. A break rhythm or a break's length
  is `break_every`, a resupply rhythm `resupply_every`, not a line here.
- **Distinguish preferred from max limits.** Never restate one as the other,
  and never relax a hard limit later to make a plan fit (R-02).
- **No start date means tomorrow, labelled as an assumption** (A-11), in the
  plan's `assumptions` and not only in the notes.
- **`time_zone` is the route's IANA zone** (A-03, D-75): `assumed` from the
  route's country, with the reason, unless the rider names one. Without it the
  days' sun times are unknown.
- **An open question is carried, not answered.** `open_questions` travels into
  the plan; planning may start with gaps open and may not close them itself.
- A rider who did hand you a file still gets the read-back in point 2,
  because `save-request` accounts a bare request to nobody and says so.

Note what the request left open:

```bash
uv run gpx-to-trip append-note --run <run> --phase request --text "..."
```

### 2. Inspect the route — §2

*Started at step 0, beside step 1.*

```bash
uv run gpx-to-trip inspect-route <track.gpx> --run <run>
```

The full-resolution profile is written inside the run; put its path in the
plan's `route_summary_path`. Read the response's `issues`: missing elevation,
recording gaps, and absent timestamps change what the plan can claim. An
unmeasured stretch reports unknown ascent, never zero (D-04).

Whether the request can be met on this route is not this step's question: a
route longer than a *daily* limit is simply a multi-day route, and whether any
split meets the limits is an outcome of step 4's variants (procedure §2, §4).
What this step judges is whether the track can carry a plan at all, and
whether it plausibly is the trip the request describes — a question for the
rider, not a finding to plan around.

### 3. Discover places along the route — §3

*Started at step 0 in the background, beside step 1.*

```bash
uv run gpx-to-trip find-places-along-route <track.gpx> --run <run>
```

**This is the only call in the run that leaves the machine**, and procedure §3
bounds what it may carry. Here that is the track's coordinates and a category's
tags, sent to a public Overpass server, and nothing else (D-19).

A query this track has already been asked is served from a local cache, so a
repeated or replanned run may send nothing at all. The age §3 requires is in
the source record, and `events.jsonl` marks the query `cached` with it.
`--refresh` is the deliberate re-ask.

- **The first pass is what step 0 starts**: food, supplies, rest,
  attraction, natural and settlement, before the request exists. Nothing the
  rider wrote narrows it — `interest_categories` orders later choices and never
  what is searched (D-53). `natural` is the only category that retrieves a
  feature itself — a lake, a summit — `settlement` names the stretches, and
  every break and meal rests on the rest.
- **What the request adds is fetched by calling it again** once the request is
  saved, with the same arguments: `overnight` for any request that is not a
  single day — what step 4 ends a day in — and the categories in
  `preferences.extra_categories` (water, toilets). The call carries every
  category the run's newest pass answered and fetches only what is missing,
  into a new pass. There is no flag for it: what is searched is the request's
  (D-84).
- A category not searched (`status: not_searched`) or failed is **unknown, not
  empty**, and stays
  visible: a break that could have been answered by it names it (D-25).
- How much route a request covers is derived, not chosen: a chunk holds at most
  `--query-budget` Overpass statements, one per exact tag value per vertex, and the
  default is proven. There is no chunk width to name (D-24). Pass nothing.
- The response makes §3's three distinctions as `found: 0` — a negative
  result inside the radius searched — `found: null`, a failed query, and
  `offset_m`, a straight line and never a detour cost.
- The run gains `places/places-<NNN>.json`, the exact query sent, the raw
  response, and one source record per query, each numbered with the pass: evidence that the query ran and what it
  returned, which is the standing §3 gives it and no more (D-11).
- **A second search is its own pass** (D-22). Every document a pass
  writes is numbered, so searching again writes `places-002` beside the first
  rather than over it, and each pass's parameters are in its manifest row —
  `fetched` and `carried_from` among them. Say in
  a note which pass the plan was built from where a run holds more than one;
  every tool's response names the pass it read.
- **Ask the pass with `query-places`**, by category, stretch or point, name
  or tag, never with a script over `places-<NNN>.json`: the shops near a
  kilometre (`--at-km 48 --within-km 2`, each with its `detour_min`, D-86),
  the candidates for a brief with their tags and source id.
- An empty answer deserves one check before it is believed. The public
  endpoint, when it is at capacity, returns HTTP 200 with no elements and no
  remark, which arrives as `found: 0` — a negative result — rather than as a
  failure. If a category comes back empty, read the status page of the endpoint
  the pass used — `data.endpoint` with `/interpreter` replaced by `/status`; a
  server reporting itself busy means the count is unknown, not zero, and the
  run has to say so. A status page that times out or returns a 502 is itself
  that answer: both happened while the interpreter beside it was answering.
- A category given up on after HTTP 502, 503 or 504 is a **loaded server, not a
  bad query**. The status page says so in those words when it happens, and the
  only remedy is to wait and ask again — the single retry is five seconds,
  which is far too soon for a queue that is full. Do not narrow the category,
  lower the budget, or drop it from the plan on one fault. A category that
  still will not answer is `found: null`, which is unknown, and the day says
  which categories it could not see.

Note what was looked for, at what radius, and what came back:

```bash
uv run gpx-to-trip append-note --run <run> --phase discovery --text "..."
```

### 3.1 Resolve what the rider named — §3.1

Every `mandatory_stops` line, and every `locked_decisions` line that names a
place or a position, is read here — and only read: matching is the tool's, and
nothing is planned yet. Write `<run>/stops/readings.json` (`schema --model
stop-readings`): one reading per line, the line **quoted verbatim**, beside
what it names — a `name`, a kilometre (`at_km`) **only where the rider gave
one**, or where the line names the route's start or end ("starting in
Bardo", "when the route finishes"): then `0` or the length `inspect-route`
measured, a number and never "start" or "end", which on a multi-day trip would
not say whose — a `category` from discovery's names where the words name a kind of
place, the `kind` of stop, and `minutes` where the line states a length —
with `minutes_source_ids` only where the figure is a source's the rider took
(step 5c); `resolve-stops` refuses an id the run does not hold (D-90).
A town the line names is its own field, `settlement`, never part of `name`:
*"snack in Żabka in Świdnica"* is `name: "Żabka", settlement: "Świdnica"`,
matched among Świdnica's places only; *"lunch in Bielawa"* is `settlement:
"Bielawa"` with `category: "food"` and no name, which resolves to Bielawa
itself, its food places listed for the choice (D-83).
Never estimate a position: a guessed kilometre becomes a stage boundary.

```json
{"readings": [
  {"field": "mandatory_stops", "line": "lunch at Zamek Grodno, an hour",
   "name": "Zamek Grodno", "category": "attraction", "kind": "meal",
   "minutes": 60},
  {"field": "mandatory_stops", "line": "after 30 km a 15-minute break",
   "at_km": 30, "kind": "rest", "minutes": 15},
  {"field": "mandatory_stops", "line": "lunch in Bielawa",
   "settlement": "Bielawa", "category": "food", "kind": "meal"}
]}
```

```bash
uv run gpx-to-trip resolve-stops <run>/stops/readings.json --run <run>
```

- It matches only where no judgement is needed (D-55): a name equal once
  folded, settled by a kilometre where one was given. Anything else comes back
  `unresolved` with the candidates it considered. It never breaks a tie and
  never matches a substring. A run with no stop lines still calls it: *nothing
  to resolve* is a recorded answer.
- **An unresolved line is yours or the rider's to settle.** Offer the
  considered candidates as options, or ask where the place is, and record the
  answer — the rider's choice or yours — with `settle-stop <candidate_id>
  --place TYPE/ID` (or `--position KM`). A better reading or a
  newer request is a new `resolve-stops` call instead; it keeps what you
  decided for a line read the same way, or edited only in its words or minutes
  (`carried`, `stop_decision_carried_across_edit`, D-55), and
  `stop_decision_not_carried` names a decision to make again with
  `settle-stop`.
- **A line that names no place** comes back unresolved like a name nothing
  matched. Decide what it is: a preference moves to `preferences.interests`
  (and `interest_categories` where it maps) in a new request version, the
  quote kept;
  a stop stays a named unresolved constraint, and step 4 marks every day it
  could fall in provisional.
- **An answer the rider gives here completes the request**, it does not
  correct a plan: it reaches the request record or the candidates, not only the
  conversation.

### 4. Propose stages and choose one — §4

Research (step 5) takes the chosen variant's days, so this comes first (§5).

```bash
uv run gpx-to-trip propose-stages --run <run>
```

- It reads the saved request, the route table and the pass it was built from,
  and the stop candidates `resolve-stops` wrote. Limits and pace come from the
  request; there are no flags for them (D-54, D-57).
- **The buffer is yours** (procedure §6): one figure for the whole trip,
  `--buffer-h`, judged from the profile, unmeasured climbing and how much of
  the plan is provisional. Omitted, the project default applies. Say why in
  the selection's reason; the figure itself is in the proposal's `pacing`.
- Every variant comes back, one breaking a limit included, compliant ones
  first. Each day is complete: its load, its clock times, its stops already
  placed (D-58), and in `day_characteristics` the figures it is compared by
  and its `settlements`. The route's density windows are the proposal's
  `windows`, stored once (D-94), each with its `peak_ratio` — how far its
  densest kilometre stands above the route. Read and quote a day from the
  response's `days` — clock times, durations as text, a row per stop — never
  by opening the document or converting a figure yourself. `end_arrival` is
  buffer-free, as each stop's `arrival` is; `finish_time` and `day_end_time`
  include the buffer. Quote the one that matches the times beside it, and never
  add the buffer to either.
- One variant is `area_based`: the same split as the first, each break offered
  as a stretch with its best options rather than a place. It leaves the most
  room for step 6.
- **A rider's stop whose place does not serve its purpose** — "lunch by the
  lake" names a lake — carries the places that do as its `alternatives`, and
  its note says so; the response's `readings` lists it (`rider_stop: true`). Ask the rider at step 4.1 whether to plan one; a pick
  completes the request: `settle-stop` with the chosen place, then
  `propose-stages` again. Never offer a place
  elsewhere on the route: the rider chose where.
- **No variant meets the hard limits** — exit `3`, the closest miss named.
  Take it to the rider; a changed limit or day count is a new request version
  (`save-request`) and this call again. Never build on a violating variant.
- **Choose**, and record why: write `<run>/stages/selection-draft.json`
  (`schema --model stage-selection`) with the `variant_id`, your `reason`, and
  per other variant what it gives up, then

  ```bash
  uv run gpx-to-trip select-variant <run>/stages/selection-draft.json --run <run>
  ```

  The other variants are not a question for the rider: they are what §7 and
  §8 reach for when this one does not hold (procedure §4).

### 4.1 Ask the rider before research — §4.1

**One exchange**, after `select-variant` and before
`save-research-plan`. Each needs the days, and none may wait until research
has spent anything. **A choice that does not fit the question tool's options
is never cut to fit**: split it over two questions, or name what you left out
in the question itself (a recorded run: Żmigród dropped from a five-way choice
without a word). Judgement; nothing checks it.

- **What research spends on** (D-67), from step 5a's ranking and prefetch
  (run them first). Show the counts per category the ranking left, then the
  names you would take from its top, each with its prefetched `first_line`
  labelled *Wikipedia*, the claims it would settle and each claim's lead or
  *no lead*. For the services, name the ranking's `meal` and `sole_backup`
  entries — the places research would check — and put each `readings` entry
  with `reading: supplies_gap` as its question ("km 5–50 has no shop; carry
  enough, or name a stop?"). With neither, there is no services question: the
  plan lists the day's backups (D-88). Read the request's `preferences` first;
  they are easy to lose in a long run. Then ask what to leave out and what to
  add.
- **Each `readings` entry with `rider_stop: true`** (D-65), as in step 4.
- **Each `readings` entry with `reading: meal_in_food_gap`** (D-88): the meal's
  window holds no food. Ask its time or place from the reading's
  `food_before`, `food_after` and `shops_in_window` — "a shop meal at Rabat,
  lunch early at Gospoda km 24.5, or late at km 81.1?" A named answer is a
  request line, then `resolve-stops` and `propose-stages` again.
- **Each `only_service_removed` in `propose-stages`' issues** (D-89): a rider's
  stop absorbed the break beside a stretch's only shop. Say which, and ask
  whether to stop there; a yes is a request line.
- **Each day whose `spare_time` outcome is `ask`** (D-68): it has at least one
  buffer of room before its deadline. Ask *whether* to fill it and with how
  many minutes, never where —
  where is your proposal at step 5c, from the entry's labelled `windows`, the
  one the day ends in first. `suggest` is not asked about; the report
  says what that room could go to. `unknown` is not asked about either.
- **Each day carrying `stop_time_below_effort_floor`** (D-85, A-12): its
  breaks and the rider's stops take fewer minutes than the effort model's
  budget for its riding and climbing, or a rider's meal is under the meal
  floor. Put its message as a proposal — "this day's climbing suggests about
  18 more minutes; lengthen the breaks at km 28 and 68?" — with the figures
  from its `detail`. It places nothing: a yes is the rider's minutes in a new
  request version (`break_every.minutes`, or a stop line), a no is their
  words in `stop_preferences`.

Where the answers go:

- A declined place: its OSM ref to `preferences.declined_places` in a new
  request version (`save-request --amend`), the rider's words quoted in
  `stated`; `save-research-plan` refuses a plan carrying it. A declined kind:
  the words to `preferences.interests`. Never to `locked_decisions`:
  `resolve-stops` reads those lines as stops.
- An added place: name it in the same new request version's
  `preferences.interests`, and carry it in the research plan as
  `selected_by: rider` — in the first plan, not a second pass.
- Every answer, including "keep it as it is" and a reason the rider gave:

  ```bash
  uv run gpx-to-trip append-note --run <run> --phase research --text "..."
  ```

- A day the rider wants filled: `spare_time_taken` in a new request version —
  `{day, minutes, stated}` with their words, no `stated` key of its own (D-68)
  — and carry its minutes to the exchange right after the merge (step 5c).
  That is where the minutes are placed, not a second question about where.

### 5. Research — §5

**Two topics, two workers, both briefs issued in one step**: `research-sights`
is the deep topic and `research-services` the shallow one, a quota each (§5).
Their shared contract is docs/trip-planning/research-worker.md and each
definition holds its own topic; do not restate either in a brief.

#### 5a. Distribute the budget before any of it is spent

Rank the day's candidates, then prefetch their references, before §4.1's
question — both are code, and the first lines help the rider decide. A
changed request (§4.1's answers) is a new rank:

```bash
uv run gpx-to-trip rank-candidates --run <run> --day <n>
uv run gpx-to-trip prefetch-references --run <run>
```

`rank-candidates` ranks the selected variant's day — its span, its meal and
its backups come from the selection, so it runs after `select-variant` and is
refused before it (D-88). It cuts and orders each topic (D-78); its response gives the
cut counts, the clusters, the top of each order and the pass-by list.
`prefetch-references` fetches the ranked candidates' Wikipedia summaries and
websites, outside the quota (D-80). **Run it in the background** — it takes
up to a minute — and ask §4.1's question meanwhile; `save-research-plan`
comes only once it has finished, or the briefs go out without its summaries
(`prefetch: not_run`). Re-ranking after it leaves them out too
(`research_prefetch_other_ranking`): prefetch again. Select from the ranking
and write the distribution (`schema --model research-plan`):

```bash
uv run gpx-to-trip save-research-plan <research-plan.json> --run <run>
```

- **Take the ranking's order.** A candidate out of order, cut, or inside a
  cluster another candidate stands for is a departure: its `note` says why,
  or the response warns (`research_departure_unexplained`). A plan with no
  ranking in the run is refused.
- **Past the response's top, ask the ranking**, never open it by script
  (D-94): `query-ranking --topic <worker> --from-rank <n> --run <run>` for
  the next ranks, when a reply like "fewer ponds" frees slots;
  `query-ranking --name <words> --run <run>` for a place the order does not
  show, which comes back with its `standing` and, if a cluster absorbed it,
  the member it is `represented_by`.
- **An unnamed place is not a research candidate**, the rider's included: it
  has nothing to search (`research_candidate_unsearchable`). An unnamed
  viewpoint the rider wants is a stop line for §3.1, not a candidate here.

- **Leave `retrieval_cap` and every `retrieval_quota` out.** The budget is the
  tool's (`RESEARCH_BUDGETS`, D-36) and the response says where each figure came
  from; a figure you type is one nothing measured, and a stated one is kept as a
  visible override.
- **A candidate is an OSM reference, nothing more** — `{"osm_type": "node",
  "osm_id": 11}` and an optional one-line `note` saying why it is in this topic.
  Never retype a name or a position; the tool reads them from the pass.
- **`--budget test` only when the owner asks for a test run**; a plan a rider
  will ride is planned on the default. The plan records which.
- **Claims come from a fixed vocabulary** — `identity`, `access`,
  `visit_forms`, `hours`, `visit_minutes`, `water_available` (`CLAIMS` in
  `models/research.py` gives each one's bar). What you want beyond them is the
  candidate's `note`. Two topics may research one place for different claims,
  never the same claim (refused).
- **The services' candidates are the ranking's triggers** (D-88). Each ranked
  service carries one: `meal`, the day's meal place or the best food in its
  window; `sole_backup`, the one option of a stretch between the day's stops
  (`thin_stretches` names it, and one with `found: 0` is a stretch with
  nothing to research, `stretch_without_backups`); `spread`, the rest. Take
  the `meal` and `sole_backup` entries, and what the rider asked for at §4.1 as
  `selected_by: rider`. With none of them,
  the topic has no candidates — a legitimate, recorded outcome
  `save-research-plan` writes itself (`not_delegated`, D-70).
- **Read its `preferences` echo**: the rider's `interests` and
  `stop_preferences` verbatim, beside the plan you just saved. No tool matched
  them to a candidate; that reading is yours.
- **A topic may list no
  more candidates than its quota** — each gets at least one retrieval, then at
  most the topic's `candidate_cap`, which the tool fills (D-77); a longer list
  is refused (`research_candidates_over_quota`).

#### 5b. Issue both briefs in one step

Delegate to `research-sights` and `research-services` **in the same message**
— each topic that has candidates. A topic in `save-research-plan`'s
`not_delegated` already has its result in the run and gets no brief.

`save-research-plan` wrote each brief (`data.briefs`, D-79), with the rider's
candidates first and a `first_round` the worker spends in order: the delegation
names the worker and its brief's path, and nothing else. **Do not compose a
brief**, add to one or quote the rider in the prompt — a wrong brief is fixed
in the plan and saved again. The worker writes its result to the brief's
`output_path`, outside the run.

#### 5c. Take each result through the boundary, then merge

```bash
uv run gpx-to-trip save-worker-result <result.json> --run <run>
uv run gpx-to-trip merge-research --run <run>
```

- **One call per result**; its path comes from the result's own `worker`.
  The boundary refuses citations that resolve nowhere and references or
  positions the run never discovered (D-37). A cited id may resolve in the
  run's discovery register (D-41), so never ask a worker to restate a record it
  was handed, and fix the id or the brief on a citation refusal — never have a
  worker write a source it did not consult.
- It reports `retrievals_spent` against the topic's quota (D-36); an unreported
  spend is unknown, not zero, and "neither worker borrowed" is a figure only
  once both reported.
- `merge-research` writes `workers/merged-candidates-v<N>.json`, one candidate
  per place, from every pass's results (D-64). **Take a stop's name from
  there**, never from a worker's string. It runs once every topic of the newest
  research plan has a saved result; a refused result is repaired and saved
  again first (D-71).
- **What research returned per candidate** (claims, `retrievals`, the
  failures naming it, the planned candidates no worker returned) is
  `query-research --run <run>`, narrowed with `--name`, `--ref` or
  `--status`. Quote the rider's summary and the report from it, never from a
  script over the merge and the results (D-94).

What the outcome obliges:

- **A worker that fails or returns nothing is its own outcome, named**, and a
  day resting on that topic is `provisional`, whatever the other returned.
- **Candidates with sources** reach a day by settling a break to them (step 6).
  Their `Source` records reach the plan through `save-plan` (step 7), with
  every source a worker marked `conflicting`; do not copy them into the draft.
  A stop from research is not `derived`.
- **Research that established nothing** leaves the day `provisional`, the reason
  in its `uncertainties` (D-15), the question carried into the plan; discovery
  finding candidates does not change that (D-11).
- **An `opening_hours` from discovery is verified or it is a lead**, and the
  plan says which. Never promote an unsourced candidate to a researched claim.
- Note what the artifacts cannot say: why these candidates, and what the two
  spends mean.

```bash
uv run gpx-to-trip append-note --run <run> --phase research --text "..."
```

**Then one message to the rider, before step 6** (procedure §5). It carries
what research found, a merged result contradicting their interests first, and
for a day they agreed to fill at step 4.1, **where you propose the minutes
go**: each stop by name and kilometre with its minutes, the minutes adding up
to theirs, first the dense stretch the day ends in. Phrase it so "ok" is an
answer. Their reply is the words the stop lines quote: a new request version
with each line in `mandatory_stops`, the reply in `stated`, and the lines named
in that day's `spare_time_taken.lines`, then
`resolve-stops`, `propose-stages` and `select-variant` again, before step 6's
adjustment (D-60, D-85). `save-plan` refuses a plan whose stops on those lines
hold fewer minutes than agreed (`spare_time_not_placed`); minutes the rider
gives up are `spare_time_taken.released`, in their words (D-72). A minute they
keep back stays room, recorded in `stop_preferences` with their words. **A visit's sourced duration** goes in the
same message ("the fortress states 90 min for the tour; plan it?"); a yes is a
line with those minutes, and its reading cites the `visit_minutes` finding's
`source_ids` as `minutes_source_ids`, so the stop's `minutes_origin` is
`source`, not `rider` (D-90). A visit with no figure from either is ridden past
at zero: ask, never fill it from the break budget.

### 6. Adjust the selected variant — §6

The variant arrives with its stops placed. A rule-placed break is a place in
the window around its riding-time mark whose detour fits its minutes, or a
position carrying what was searched for there and not found (D-25) and any
better place past that bound as an alternative, or — in the area-based
variant — a stretch with its options. Read each stop's `placement`, `search`
and `detour_min` rather than recomputing them (D-86): candidates are ordered by
what their tags and the run's research are worth (D-87), then the smaller
detour, and a stop's `duration_min` is a share of the day's budget or the
rider's figure (D-34, D-85), never a recommended length: its `minutes_origin`
says whose (D-90) — `effort` is quoted as a share of the budget, never as
advice. Quote a stop with its
detour — "Zamek 15 min (5 min detour)" — since the day's time holds both.
`detour_exceeds_stop_time` is a decided stop whose ride out and back is longer
than the stop: put it to the rider; their yes keeps it with the time counted.

- **Merge research first** (`merge-research`, step 5): the adjustment reads
  the run's newest merged candidates, which order what is already in reach and
  buy no reach. Research happened is not research was favourable: a finding
  that rules a place out is yours to act on.
- **Mapped hours are a lead.** `stop_place_mapped_shut_on_arrival` says the
  run's own data has the place shut when the rider arrives; settle another
  place, verify in §5, or keep it and say why. `validate-plan` reports the same
  as `stop_hours_allow_the_arrival`.
- **Read each break's `alternatives`** (D-65): in a named variant, a
  kilometre within reach of the mark holding more of what the break needs, as
  a `span`, its note giving the counts and the riding minutes to it. The
  response's `readings` lists the ones to act on. Moving there is your judgement, never a
  rule's (D-86).
- **Three adjustments, the whole set each time** — write
  `<run>/stages/adjustment-draft.json` (`schema --model stage-adjustment`):
  `decline` a place, and the break is placed again without it; `settle` a
  break — a place, an area, a researched visit — to a discovered place by its
  `osm_type` and `osm_id`; `move` a break to `at_km`, within 15 riding minutes
  of its mark, at its own minutes, the breaks after it keeping their marks.
  Name a break by its `break_id` (`d1-meal-2.00h`), as each response's `days`
  rows give it; `query-break --break <break_id>` lists what it could take with
  its cost, weight and hours. Each carries your reason.

  ```bash
  uv run gpx-to-trip adjust-variant <run>/stages/adjustment-draft.json --run <run>
  ```

  `only_service_removed` (warning, D-89) is a move or settle that took a break
  off a stretch's only shop or food place: put it to the rider before
  `save-plan`, or undo it.

- **Where a day's time is spent is yours; how much a day holds is the
  rider's** (D-60). A visit settled at a break takes the break's minutes. Give
  the visit's `minutes`: one longer than its break comes back as
  `visit_exceeds_break` with the extra minutes — ask the rider. Approved, it is
  a request line with its minutes (`save-request`), then `resolve-stops`,
  `propose-stages` and `select-variant` again: the minutes enter the day once,
  from the request, and the rule break beside the visit folds into it, the
  breaks after it counting from it (D-85) — so re-apply the run's other
  adjustments; one naming a break the new proposal no longer holds is refused
  (`break_not_found`).
- **A visit's minutes come from a source or from the rider, never from
  between them** (§6). A worker's figure arrives as the merged candidate's
  `claims.visit_minutes`, with the source that gave it; `contradicted` means
  two findings disagree and each keeps its own on `findings`. Where the reduced
  form was priced by nobody, ask rather than writing a number.
- **Speed and stop pattern are the rider's**: a changed pace or a stated
  pattern is `rider.avg_speed_kmh`, `rider.rest_minutes_per_hour` or
  `rider.rest_minutes_per_climb_step` in a new
  request version, not an adjustment.
- **An area stop** carries its `span` — count, stretch, `per_km`, sources —
  and its options as `alternatives`, whose time is outside the day's budget
  (D-26). `area_stops_name_their_density` fails one without the measured count.

```bash
uv run gpx-to-trip append-note --run <run> --phase schedule --text "..."
```

The note says which breaks became places, which stayed positions and what was
searched for there, and what was asked of the rider.

### 7. Save the plan — §9

The plan's days are the selected variant's, adjusted where you adjusted it.
You write the part no tool can calculate — per day, a judgement: the overnight
area named for the rider, why the day ends where it does, the assumptions, the
uncertainties, whether it is provisional.

**An `uncertainties` entry is about the world, never about the rider** (§6).
Three kinds of unknown, told apart by who can settle them: a **preference** the
rider has not stated and a **decision** that is theirs — hot meal or not, the
reduced visit or the full one, is 17:00 firm — are **asked**, and the rider
settles each in a sentence for nothing; a **fact about the world**, like
whether a site sells a non-guided ticket on the ride date, is **retrieved** in
step 5 or carried as a verification task. Never file a decision as an
uncertainty or an open question instead of asking it.

```bash
uv run gpx-to-trip save-plan <draft.json> \
  --judgement <run>/plans/day-1-judgement.json \
  --judgement <run>/plans/day-2-judgement.json --run <run>
```

- **`settle_not_carried`** (D-89): a settle you made against an earlier
  selection, which this plan does not apply. `info` — the rider's own line now
  holds the place, nothing to do; `warning` — no stop holds it: run
  `adjust-variant` against the current selection and save again, or tell the
  rider it was dropped.
- **The draft carries no `days`, `request` or discovery and worker
  `sources`**: the days come from the run's selection and its adjustment, the
  request from the record the plan answers, and every source a day cites or a
  worker marked `conflicting` from the run's registers (`sources_filled`). `title` is yours; a source no
  register holds is yours to add, or `source_ids_resolve` fails.
- **One judgement per day, in riding order, or none** (`schema --model
  day-judgement`), written inside the run as `plans/day-<n>-judgement.json`.
  It cannot clear a day the variant marked provisional: an unresolved line is
  the reason, and it stays named.
- **`boundary_reason`** for every day more than a kilometre from the preferred
  distance, short or long, the last included — the climbing that pays for a
  short day, the overnight area a long one had to reach, the route's end.
  `off_preferred_days_give_a_reason` warns on one without it.
- **The overnight is an area**, never a property, a price or a booking.
- **A visit with no riding after it is not a break in the day** (D-39): its
  minutes are `off_ride_time_h`, outside the riding day the limit bounds, and
  the rider's day ends at `day_end_time`. Say in the day's note which it was.

Do not retype a figure anywhere in this step. A number typed from memory is a
fabrication whatever its source felt like, and neither `save-plan` nor
`validate-plan` can catch it: one checks the structure, the other checks the
plan against itself, so a consistently wrong figure passes both.

### 8. Validate — §8

```bash
uv run gpx-to-trip validate-plan <run>/plans/plan-v<N>.json --run <run>
```

Exit `3` means the checks ran and did not pass: fix the plan and validate
again. Exit `1` means the call itself failed. With `--run` the verdict is
recorded against that plan version, and `save-report` warns
(`report_plan_unvalidated`) on a plan version without a passing one (D-66). Never relax a hard limit or edit
a check to get to `0` (R-02).

`--run` is what lets two of the checks see the research, and they are the two
worth reading closely:

- **`worker_findings_reach_the_plan`** compares the plan with what the workers
  recorded. A conflicting source of theirs missing from the plan's register, or
  unsuccessful searches against a plan carrying no uncertainty at all, is a
  dropped fact. Without the results it reports itself unverifiable — if that
  appears in a run that did research, the results were not where it looked.
- **`claims_verified_or_leads`** says which researched stops are not verified
  for the day they are planned for. A lead is a legitimate thing to carry; what
  it obliges is that the plan and the report carry it *as* a lead, with the
  verification task on it. Do not answer this check by deleting the stop or by
  promoting the lead.

Record the outcome:

```bash
uv run gpx-to-trip append-note --run <run> --phase validation --text "..."
```

### 9. Export and report — §9

```bash
uv run gpx-to-trip export-days <track.gpx> --run <run>
uv run gpx-to-trip save-report --run <run>
```

**Do not pass `--boundaries-km`.** The days were decided in the plan and
`export-days` reads the boundaries from the run's current plan version; the
response says which of the two it used. State them only for a track this run
holds no plan for — retyping them at the last step is how an export comes to
disagree with the plan it exports (D8). Boundaries snap to recorded track
points, so exported distances differ slightly from those requested (D-07).

`save-report` assigns `report-v<N>.md`, writes the experimental-use notice
verbatim, the sections §9 requires, and a header naming the plan version and
the documents that version was built from. **Edit that file in place**: the
prose is yours, the structure is not, and the notice is not yours to retype or
reword. The *Backups between stops* section is written whole from the
plan's `backups` (D-88): it has no marker, and a backup is not a stop to add.
So is *Verified and leads*, each researched stop marked by the verdict
`claims_verified_or_leads` reads (D-29): carry a lead in the prose as one.

**Each section's `TO WRITE` marker states what that section has to carry.**
Read them in the file rather than from here; they are the requirement, and
nothing about the report's contents is restated in this skill. Replace every
marker — a section left with one is a part of the report that was expected and
is missing.

Two of those requirements have cost a run a wrong figure, so they are worth
knowing before you start writing rather than at the marker: a statement is
labelled by where its value arose and not at report time, and **every time
published for a point inside the day is buffer-free** (§9). Each stop's
`arrival` is in the plan, written by the placement step: read it rather than
re-deriving it from a sub-span, and never estimate one by hand. A
table mixing the two conventions published an arrival an hour early with every
figure in it individually correct. A day's end is `end_arrival` without the
buffer and `finish_time` and `day_end_time` with it (step 4). The buffer's
meaning is said only on a day whose `spare_time` outcome is `suggest` (D-68):
the margin is smaller than the contingency.

**Sun times come from the plan, weather from nowhere yet.** Each day's
`schedule.daylight` holds sunrise, sunset and civil dusk (D-75): quote those,
with their method, and `finish_after_dusk` where a day has it. Where it is
`known: false`, say why and name no time. Weather is not checked (procedure
§ V1 boundaries): one verification task, "check the forecast for <date>".

### 10. Ask the rider, then close the run — §10

**Ask the rider whether they accept the plan before closing.** A change they ask
for is §10 inside this run: a request change is a new `save-request`, then
whatever it reaches — `resolve-stops`, `propose-stages`, `select-variant`,
`adjust-variant` — and a new plan version, validated and reported again; the
previous version stays. Close only on their acceptance, or as `abandoned`
saying where it stopped (procedure § Working notes).

```bash
uv run gpx-to-trip close-run --run <run> --status complete
```

`complete` means the spine ran end to end, and **the tool now checks it**: a
run with no successful `inspect-route`, `find-places-along-route`,
`resolve-stops`, `propose-stages`, `select-variant`, `save-plan`,
`validate-plan`, `save-report` or `export-days` in its event log is refused with
`required_calls_missing` naming what is absent. That is the rule that a call
made without `--run` did not happen, made checkable. Use `abandoned` otherwise,
and say in a note where it stopped.

After closing, every write into the run is refused (`run_closed`), so make the
last note before this call rather than after it.

## Done when

What each path in a run holds and which tool writes it is
docs/trip-planning/run-layout.md. This list is what a closed run has to *show*, not
an inventory of it.

- `<run>/manifest.json` has `status: "complete"`.
- `<run>/events.jsonl` holds the `save-request`, `inspect-route`,
  `find-places-along-route`,
  `resolve-stops`, `propose-stages`, `select-variant`, `rank-candidates`,
  `prefetch-references`, `save-research-plan`,
  `save-worker-result` (one per delegated worker), `merge-research`, `adjust-variant`
  where a day was adjusted, `save-plan`, `validate-plan`, and `export-days`
  calls, each
  with its
  `duration_ms` — plus one `overpass_query` event per category per chunk,
  carrying its statement count, its duration, and whether it was served from
  cache and at what age.
- `<run>/places/` holds a query, a raw response and a source record for every
  category chunk this run queried — nothing missing, and nothing from a
  category it did not query.
- `<run>/stages/` holds the proposal, the selection and any adjustment: every
  variant with its placed stops, and the route's density windows once.
- `<run>/notes.md` says why the plan looks the way it does, and what is
  unresolved.
- **`<run>/input/` holds the request the plan rests on, and where its values
  came from** — one `request-record-v<N>.json` per version the rider corrected.
  A plan whose request nothing accounts for is a plan built on values the
  rider may never have given.
- **No figure in the plan was typed by hand.** Every day came from the
  selected variant through `save-plan`, and the calls are in `events.jsonl`. No helper script appears in
  the run.
- `<run>/plans/plan-v<N>.json` validates at exit `0`.
- `<run>/workers/` holds the research plan, **one validated result per
  topic** — a worker's, or `save-research-plan`'s not-delegated outcome for a
  topic with no candidates — and the merged candidate list. Each result is attributable to the
  topic that asked for it although both workers ran at once, and the two
  reported spends show that neither topic's budget went on the other's purpose.
  A topic that returned nothing is named as such, not left to read as the
  other's answer.
- `<run>/exports/` holds one GPX per riding day.
- `<run>/report-v<N>.md` carries the notice, the register, and the checklist,
  with every TO WRITE marker replaced.
- Anything a run taught about plan quality is a `lesson` note. It stays in the
  run until a person promotes it into docs/trip-planning/lessons.md.

And one thing to check in the plan rather than in the directory:

- **No stop in the plan is named by a string a worker typed.** Every
  researched stop takes its name from the merged candidate list, which takes it
  from the discovery pass. Where both topics researched one place, the plan
  carries one candidate citing both and the run shows which claim each of them
  answered.
- **No stop claims nothing is known where something is.** Every break either
  became a discovered place in reach of its position, or carries the search
  that found nothing. A break that stayed a position is a correct outcome; one
  reading "nothing has been looked up here" after §3 ran is the failure this
  step exists to remove.

## Report to the user

What the plan says, what it assumed, what it skipped, and the run directory.
The run directory is the deliverable — a reader who was not in the
conversation has to be able to tell from it what happened.
