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

**A draft is a file you write with the Write tool**, in `<run>/drafts/`
unless a step names another path, then a call of its own runs the command on
its path. Never `cat`, a heredoc or a redirect in the
command's call: a malformed one waits on input that never comes and holds the
call two minutes. **Copy a draft's shape from `schema --model <model>
--example`**, which every draft below has; read `schema --model <model>` only
for a field the example does not show.

**Read a response's rows with `--field`**, never a filter script: a `*` step
takes every item of a list, so `propose-stages` with `--field
'variants.0.days.*.stops.*.name' --field 'variants.0.days.*.stops.*.arrival'`
gives the first variant's stop names and arrivals, a list per day, in one call.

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

**Then start steps 2 and 3 at once, before step 1's read-back**: step 2's
`inspect-route` (seconds), and step 3's `find-places-along-route` in the
background, where a cold cache takes about two minutes. Read both responses
before step 3.1, and a discovery failure at once, even mid-question.

Another run's `plans/`, `report-v<N>.md`, `notes.md` and `workers/` are not
inputs (D-06d).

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
3. **Ask about the gaps that matter**, two or three questions, not a form.
   There is no default start time (R-03): a ride with no stated time is a
   question or a labelled assumption, never a silent 09:00.
4. **Save it**, and plan from what comes back:

```bash
uv run gpx-to-trip save-request <record.json> --run <run>
```

It writes `input/request-record-v<N>.json` and **refuses** a value nothing
accounts for (D-42): the fix is to ask the rider, never to invent the quote. It
also refuses a `track` that does not resolve, and reports the resolved path,
the track to pass to every later command that takes one.

After a saved version that is not a single day, or that names
`preferences.extra_categories`, run step 3's call again: it fetches only what
the version adds (`propose-stages` refuses a multi-day request whose pass has
no `overnight`, `overnight_not_searched`).

Each change they ask for is another `save-request`, with `--amend` and only
the changed fields and their words (`schema --model request-amendment
--example`), so the run holds the
version they corrected and the one it replaced. A `locked_decisions` line is
carried verbatim into every later version, unless the rider gives it up: then
it goes into `released` with their words. A version that drops a lock any
other way is refused (`request_lock_dropped`, D-72). A stop they lock is a
`locked_decisions` line identical to its stop line, read once as the stop; an
edit of that line needs the release (`request_locked_stop_edited`).

- **Quote, do not paraphrase.** `stated` and `quotes` carry their own words
  for each field. §1 records a constraint as given; a paraphrase is your reading of it.
  A pick among options you offered is quoted as their reply, the labels they
  chose included. Judgement; nothing checks it.
- **A list item has its own quotes** (D-99): `mandatory_stops`,
  `locked_decisions`, `start_time_overrides` (keyed by the day) and the
  `preferences.stop_preferences` and `preferences.interests` lists go in
  `quotes`, field to item verbatim to a list of the rider's words — never in
  `stated`. An amendment's `quotes` are the new words only, appended; an
  edited line names what it was, `replaces: [{field, line, replaces}]`, so
  its earlier words and its settled place carry over.
- **A stop line from an answer** takes procedure § Reading user input's form:
  `<line>; <rider's words>`, or `<proposal> (accepted: «<reply>»)`, with the
  question and the reply in that line's `quotes`.
- **A finish is a clock time** (D-74). "Finish 15:00 at latest" is
  `limits.max_finish_time` under `stated`; a soft one is
  `limits.preferred_finish_time`; a buffer they state, `limits.buffer_minutes`.
  Never turn a finish into `max_day_duration_h`, the riding day's hours.
- **A value you worked out is derived, not quoted.** "Train at 17:00, 30 min
  from the end" gives a 16:30 finish: that is `derived`, keyed
  `limits.max_finish_time`, with the quote in `from_words` and the step in
  `reasoning`, never under `stated` (D-69).
- **An assumption says why.** `assumed` is field to reason, and it has to reach
  the plan's `assumptions` as well — a record is not the plan.
- **A decision is never assumed.** `preferences` (every field of it),
  `rider`, `mandatory_stops`, `locked_decisions` and `notes`: ask, or leave the
  field empty and record the question (`save-request` refuses one assumed).
- **Each preference keeps its own quote**: `stated` takes a dotted key,
  `"preferences.resupply_every": "a shop every 25 km"`, as `derived` does.
- **A value the rider states that a tool computes with goes in its typed
  field, mapped by you; their words stay in `stated`.** The `request` part of
  `request-record`'s schema lists the fields and the values each accepts. *"Lakes and old
  churches"* is `preferences.interest_categories: ["natural", "attraction"]`,
  a priority and not an exclusion (D-53); *"nice viewpoints"* is
  `viewpoint`, a class inside `attraction`, and not `natural`, which is lakes,
  ponds and summits: on a pond-rich route `natural` first fills the ranking
  with ponds; *"historic places"*, *"palaces"* or *"old churches"* is
  `historic` (any `historic` tag), *"museums"* `museum`, and `attraction` names
  all three, so use it only where the rider means all of them; *"a shop at least every 25 km"* is
  `preferences.resupply_every: {"every": {"km": 25}}` and *"resupply about
  every 30 min as optional"* is `{"every": {"minutes": 30}}`, the rider's unit
  kept and no `minutes`, so the shops are backups, not stops; only *"stop to
  shop every 25 km, 10 min"* adds `"minutes": 10`, a stop of the rider's
  length. *"Snack breaks joined with resupply or viewpoint every 28km"* is
  `preferences.break_every: {"every": {"km": 28}, "prefer": ["supplies",
  "attraction"]}` with no `minutes`, the breaks' length the model's;
  only words about those breaks give it one (*"snack breaks every 28km, 5 min
  each"* adds `"minutes": 5`). A length said of other stops, *"quick 5min
  stops in interesting places"*, is the sights': their words in
  `stop_preferences`, never the breaks' `minutes`. In the read-back, a rhythm
  with no length says the model sizes it. *"Snack breaks at
  shops"* is `"prefer": ["supplies"]`: a stop's `prefer` replaces
  `interest_categories` for that stop (A-19), so it names only what the rider
  asked the stop to be. *"Lunch every three hours, 20 min"* is
  `preferences.meal_every: {"every": {"minutes": 180}, "minutes": 20}`, read
  as `break_every` is (D-81); *"half an hour of eating every two hours"* is
  `rider.food_minutes_per_hour: 15`. *"a major meal ~30min"*, with no place
  and no spacing, is the rider's words in `stop_preferences`, and at step 4.1
  a `meal` line at the model's meal stop with `minutes: 30`; a meal at a
  named place is a stop line. *"I ride about 20"* is `rider.avg_speed_kmh: 20`
  (D-54). Never assumed; an empty field means the
  project's default. *"water every 20 km"* or *"I'll need toilet stops"* is
  `preferences.extra_categories: ["water"]` or `["toilets"]` (D-84); water is
  otherwise answered from shops and food (D-35). *"murals"* or *"roadside
  shrines"* is `["artwork"]` or `["wayside_shrine"]` (with `wayside_cross`,
  `memorial`: memorials, monuments, tombs; `marker`: penance crosses, boundary
  stones; `exhibit`: guns, aircraft, rolling stock): the pass sets those kinds
  aside unless named, and a kept kind is ranked like any attraction. A rider who
  wants one first names it in `interest_categories` too (D-53).
- **`preferences.stop_preferences` is what the rider wants out of the stops**,
  in their own words; no tool reads it, `save-research-plan` echoes it. A
  break rhythm or length is `break_every`, a resupply rhythm `resupply_every`.
- **No start date means tomorrow, labelled as an assumption** (A-11), in the
  plan's `assumptions` and not only in the notes.
- **`stretches` holds the route's country and IANA zone**, one entry
  `{"country": "PL", "time_zone": "Europe/Warsaw"}` (A-03, D-75, D-101):
  `assumed` from where the route is, with the reason, unless the rider names
  them. Without the zone the days' sun times are unknown; without the country
  every shop a trading ban may close reads unknown.
- **An open question is carried, not answered**: `open_questions` travels into
  the plan.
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
plan's `route_summary_path`. Read the response's `issues`: recording gaps and
absent timestamps change what the plan can claim, and missing elevation is
considered flat, an assumption to tell the rider and put in the plan (D-09). A
route longer than a *daily* limit is simply a multi-day route (procedure §2).

### 3. Discover places along the route — §3

*Started at step 0 in the background, beside step 1.*

```bash
uv run gpx-to-trip find-places-along-route <track.gpx> --run <run>
```

It sends the track's coordinates and a category's tags to a public Overpass
server, and nothing the rider wrote (D-19); `prefetch-references` and
`save-research-plan` (step 5a) are the others that use the network, fetching
the candidates' own pages (D-80). A query already asked is served
from the local cache, its age in the source record and `cached` in
`events.jsonl`; `--refresh` is the deliberate re-ask.

- **The first pass is what step 0 starts**: food, supplies, rest, attraction,
  natural and settlement, before the request exists (D-84).
- **What the request adds is fetched by calling it again** once the request is
  saved, with the same arguments: `overnight` for a request that is not a
  single day, and `preferences.extra_categories`. It carries what the newest
  pass answered and fetches only what is missing, into a new pass.
- **Say what it left out, in one line, in your first summary**: the
  response's `left_out`, each category not searched and kind set aside with
  its `description`, never a list of your own.
- `status: not_searched` or a failure is **unknown, not empty**. `found: 0` is
  a negative result inside the radius, `found: null` a failed query, and
  `offset_m` a straight line, never a detour cost.
- Pass no `--query-budget`: the default is proven (D-24).
- **A second search is its own pass**, `places-002` beside the first (D-22).
  Say in a note which pass the plan was built from where a run holds more than
  one.
- **Ask the pass with `query-places`**, by category, stretch or point, name
  or tag, never with a script over `places-<NNN>.json`: the shops near a
  kilometre (`--at-km 48 --within-km 2`, each with its `detour_min`, D-86),
  the candidates for a brief with their tags and source id.
- An empty answer deserves one check before it is believed. The tool asks it
  again and fails the category where that gets no answer (D-20), and two
  empty answers can still be false: the public
  endpoint, when it is at capacity, returns HTTP 200 with no elements and no
  remark, which arrives as `found: 0`. If a category comes back empty, read
  `data.endpoint` with `/interpreter` replaced by `/status`: a busy server, a
  timeout or a 502 there means the count is unknown, not zero, and the run
  says so.
- A category given up on after HTTP 502, 503 or 504 is a **loaded server, not a
  bad query**: wait and ask again. Do not narrow the category, lower the
  budget, or drop it on one fault; one that still will not answer is
  `found: null`, and the day says which categories it could not see.

Note what was looked for, at what radius, and what came back:

```bash
uv run gpx-to-trip append-note --run <run> --phase discovery --text "..."
```

### 3.1 Resolve what the rider named — §3.1

Every `mandatory_stops` line, and every `locked_decisions` line that names a
place or a position, is read here — and only read: matching is the tool's, and
nothing is planned yet. Write `<run>/stops/readings.json` (`schema --model
stop-readings --example`): one reading per line, the line **named by its
`candidate_id`** from `save-request`'s `stop_lines` — never its words, which the
tool copies from the record — beside what it names — a `name`, a kilometre (`at_km`) **only where the rider gave
one**, or where the line names the route's start or end ("starting in
Bardo", "when the route finishes"): then `0` or the length `inspect-route`
measured, a number and never "start" or "end", which on a multi-day trip would
not say whose — a `category` from discovery's names where the words name a kind of
place, the `kind` of stop, one of `attraction`, `food`, `water`, `resupply`,
`rest`, `meal` and `other` (`meal` only for a meal, which with no minutes
takes the day's meal length; a stop the rider lengthened to be the meal is
`meal`, so the meal stays on it when the day is re-planned; a snack is
`food`, a shop `resupply`, a visit `attraction`, D-90), and `minutes` where
the line
states a length — with `minutes_source_ids` only where the figure is a source's the rider took
(step 5c); `resolve-stops` refuses an id the run does not hold (D-90).
A town the line names is its own field, `settlement`, never part of `name`:
*"snack in Żabka in Świdnica"* is `name: "Żabka", settlement: "Świdnica"`,
matched among Świdnica's places only; *"lunch in Bielawa"* is `settlement:
"Bielawa"` with `category: "food"` and no name, which resolves to Bielawa
itself, its food places listed for the choice (D-83).
Never estimate a position: a guessed kilometre becomes a stage boundary.

```json
{"readings": [
  {"candidate_id": "stop-lunch-at-zamek-grodno-an-9adec1",
   "name": "Zamek Grodno", "category": "attraction", "kind": "meal",
   "minutes": 60},
  {"candidate_id": "stop-after-30-km-a-15-minute-1de4df",
   "at_km": 30, "kind": "rest", "minutes": 15},
  {"candidate_id": "stop-lunch-in-bielawa-b468bf",
   "settlement": "Bielawa", "category": "food", "kind": "meal"}
]}
```

An id the request version does not hold is refused: a line edited since has a
new id, in the new version's `stop_lines`.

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

### 4. Propose stages and choose one — §4

```bash
uv run gpx-to-trip propose-stages --run <run>
```

- It reads the saved request, the route table and the pass it was built from,
  and the stop candidates `resolve-stops` wrote. Limits and pace come from the
  request; there are no flags for them (D-54, D-57).
- **The buffer**: the rider's where stated, `limits.buffer_minutes`, the flag
  then refused (D-74); else yours, `--buffer-minutes`, one figure for the trip,
  judged from the profile, missing elevation and how provisional the plan is.
- Every variant comes back, one breaking a limit included, compliant ones
  first. Each day is complete: its load, its clock times, its stops already
  placed (D-58), and in `day_characteristics` the figures it is compared by
  and its `settlements`. The route's density windows are the proposal's
  `windows`, stored once (D-94), each with its `peak_ratio` — how far its
  densest kilometre stands above the route. Read and quote a day from the
  response's `days` — clock times, durations as text, `daylight`, the day's
  `issues`, a row per stop — never by opening the document or converting a
  figure yourself. Read each day's `issues`: the envelope's own do not repeat
  them. `end_arrival` is
  buffer-free, as each stop's `arrival` is; `finish_time` and `day_end_time`
  include the buffer. Quote the one that matches the times beside it, and never
  add the buffer to either. Say a day with a deadline in procedure §9's one
  sentence, «must end by 16:40 (your 17:00 train less your 20 min); the plan
  ends 16:36, its 45 min buffer included», and call the buffer by that name
  alone; `spare_time`'s room is said as room.
- One variant is `area_based`: the first's split, each break a stretch with
  its best options.
- **A rider's stop whose place does not serve its purpose** is a `readings`
  entry with `rider_stop: true`, its `alternatives` the places that do (D-65):
  ask at step 4.1; a pick is `settle-stop` with the chosen place, then
  `propose-stages` again.
- **No variant meets the hard limits** — exit `3`, the closest miss named.
  Take it to the rider; a changed limit or day count is a new request version
  (`save-request`) and this call again. Never build on a violating variant.
- **Choose**, and record why: write `<run>/stages/selection-draft.json`
  (`schema --model stage-selection --example`) with the `variant_id`, your `reason`, and
  per other variant what it gives up, then

  ```bash
  uv run gpx-to-trip select-variant <run>/stages/selection-draft.json --run <run>
  ```

### 4.1 Ask the rider before research — §4.1

**One exchange**, after `select-variant` and before
`save-research-plan`. Each needs the days, and none may wait until research
has spent anything. **A choice that does not fit the question tool's options
is never cut to fit**: split it over two questions, or name what you left out
in the question itself (a recorded run: Żmigród dropped from a five-way choice
without a word). Judgement; nothing checks it.

**Open with each selected day's stops**, before any question: arrival, km,
name and minutes of every stop, read from the proposal's response as step 4
reads it, then the day's end against its deadline. The questions below are about these stops; a
recorded rider, told of "two 5 min breaks" of a day never shown, asked how
the figure was known before any stop was set.

- **What research spends on** (D-67), from step 5a's ranking and prefetch
  (run them first). Show the counts per category the ranking left, then the
  names you would take from its top, each with its prefetched `first_line`
  (`query-ranking` carries it once the prefetch is done) labelled *Wikipedia*, the claims it would settle and each claim's lead or
  *no lead*: a place the rider will only look at from the road needs
  `identity` alone, and the rider narrowing the claims ("no tours") is what
  keeps the quota for the stops the day rests on. Beside each sight, its `alternative` with its first line, the
  swap if the rider leaves it out; beside a cluster's representative, its
  `summary_tier` with first lines and the count of the rest (`name_only`),
  any of which the rider may add. For the services, name the ranking's `rider`, `meal` and
  `sole_backup` entries — the places research would check — and put each `readings` entry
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
  says what that room could go to. Where the rider deferred it and their
  words name stops and minutes ("many small stops, 5 min each"), do not ask:
  fill it now, before research (D-68) — the ranked places, knowing what the
  prefetch found, in a draft at their minutes (`fit-stops <draft> --run <run>`,
  its shape `schema --model stop-fit --example`); propose the first
  `fit_count` as request lines quoting their words, no `spare_time_taken`
  entry.
- **Each day whose `issues` carry `finish_after_dusk`** (info): tell it as
  D-75's hint from its figures, asking nothing. What the rider says about
  daylight goes to `notes` in their words, never a `limits` field.
- **Each day whose `issues` carry `stop_time_below_effort_floor`**: put it to
  the rider as D-14 says, from its `detail` (the day's
  `schedule.violations` entry; `issues` lists it without one). Say which of
  the shown stops its `break_minutes` are, by each stop's `kind` as D-14
  splits them: `meal`, `food`, `water` and `resupply` are food, every other
  kind a break; a meal holding the day's only break is the one stop in
  both. Name them as what is counted, never as stops to lengthen.
  More time is a stop line or
  `break_every.minutes`; other assumptions are `rider.rest_minutes_per_hour`
  or `rider.rest_minutes_per_climb_step`. Leaving it is their words in
  `stop_preferences`. `break_absorbed_by_rider_stop` alone asks nothing.
- **Each day whose `issues` carry `food_time_below_model`**: tell it in D-14's
  words from its `detail` — the first sentence from `meals`: the rider's
  length where `minutes_origin` is `rider`, the stop's name where its `kind`
  is not `meal` — and ask nothing. An answer the rider gives anyway is a
  stop line's minutes, `meal_every` or `rider.food_minutes_per_hour`.
- **A meal length the rider gave with no place** (in `stop_preferences`): a
  `meal` line at the model's meal stop at their minutes, in the same request
  version as the answers, so the plan holds their figure (D-90).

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
  `{day, minutes, stated}` with their words, no `stated` key of its own (D-68);
  a later agreement on the same day is a second entry, never merged into the first
  — and carry its minutes to the exchange right after the merge (step 5c).
  "Use 30 min of the buffer" also lowers `limits.buffer_minutes` (D-74).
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
`prefetch-references` fetches the pages of what each topic's research reads —
the sights' first ranks and the services' triggers — outside the quota
(D-80). **Run it in the background** — it takes up to a minute — and ask
§4.1's question meanwhile, then save the plan once it has finished. After a
re-rank, run it again: it fetches only what the run does not hold yet.
`save-research-plan` fetches whatever its candidates still lack (a rider's
addition at §4.1) before writing the briefs, so no brief names a page nobody
fetched. Select from the ranking and write the distribution
(`schema --model research-plan --example`):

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
- **An unnamed place is not a research candidate** (D-78,
  `research_candidate_unsearchable`). An unnamed viewpoint the rider wants is
  a stop line for §3.1.

- **Leave `retrieval_cap` and every `retrieval_quota` out**: the budget is the
  tool's (D-36), and a stated one is kept as a visible override.
- **A candidate is an OSM reference, its claims and a note** —
  `{"osm_type": "node", "osm_id": 11, "claims": ["identity"], "note": "..."}`.
  `claims` narrows the topic's list to what the day needs of that place, in
  the rider's terms from §4.1: a look from the road `identity` alone, a stop
  the rider visits every claim; left out, the topic's list. The `note` is the
  plan's record of why the place is there and does not reach the worker
  (D-79). Never retype a name or a position; the tool reads them from the pass.
- **`--budget test` only when the owner asks for a test run**; a plan a rider
  will ride is planned on the default. The plan records which.
- **Claims come from a fixed vocabulary** — `identity`, `access`,
  `visit_forms`, `hours`, `visit_minutes`, `water_available` (D-76); a
  candidate's are a subset of its topic's (refused otherwise). The worker
  reports the hours on the ride date; whether the rider arrives inside them is
  read by code after research. Two topics may research one place for
  different claims, never the same claim (refused).
- **The services' candidates are the ranking's triggers** (D-88). Each ranked
  service carries one: `rider`, a food or supplies place a stop line of the
  rider's took, the meal at a named restaurant among them (D-78); `meal`, the
  day's meal place or the best food in its window; `sole_backup`, the one option of a stretch between the day's stops
  (`thin_stretches` names it, and one with `found: 0` is a stretch with
  nothing to research, `stretch_without_backups`); `spread`, the rest. Take
  the `rider`, `meal` and `sole_backup` entries, and what the rider asked for at §4.1 as
  `selected_by: rider`. With none of them,
  the topic has no candidates — a legitimate, recorded outcome
  `save-research-plan` writes itself (`not_delegated`, D-70).
- **Read its `preferences` echo**: the rider's `interests` and
  `stop_preferences` verbatim; no tool matched them, that reading is yours.
- **A topic may list no
  more candidates than its quota** — each gets a turn in the first round, then
  at most the topic's `candidate_cap`, which the tool fills (D-77); a longer
  list is refused (`research_candidates_over_quota`).

#### 5b. Issue both briefs in one step

Delegate to `research-sights` and `research-services` **in the same message**
— each topic that has candidates. A topic in `save-research-plan`'s
`not_delegated` already has its result in the run and gets no brief.

`save-research-plan` wrote each brief (`data.briefs`, D-79), with the rider's
candidates first and an `order` of turns the worker takes: the delegation
names the worker and its brief's path, and nothing else. **Do not compose a
brief**, add to one or quote the rider in the prompt — a wrong brief is fixed
in the plan and saved again. The worker writes its result to the brief's
`output_path`, the run's inbox (`workers/inbox/`), which nothing reads as a
result until it is saved (D-17).

**While the workers run, ask the rider what does not depend on research**
(D-98): a fallback length for a visit no source may state, how the stops are
spread over the day, the choices they left open. Ask in the message that
delegates and end the turn there; the results arrive while the rider answers,
and an answer that changes the request is a `save-request` before the plan.

#### 5c. Take each result through the boundary, then merge

```bash
uv run gpx-to-trip save-worker-result <result.json> --run <run>
uv run gpx-to-trip merge-research --run <run>
```

- **One call per result**, from the inbox. The tool repairs what the run
  determines — a name, a kilometre, a kind, a status its sources do not
  support — and says each repair (D-96). What it refuses is yours: on a
  citation refusal fix the id or the brief — never have a worker write a
  source it did not consult, or restate a record it was handed (D-41).
- **Never edit a worker's file.** A repair of a refusal is a new file beside
  it, `<worker>-plan-<v>-repair-<k>.json`, saved in its place; the worker's
  file stays as it wrote it (D-96).
- It reports `retrievals_spent` against the topic's quota (D-36).
- `merge-research` writes `workers/merged-candidates-v<N>.json`, one candidate
  per place, from every pass's results (D-64). **Take a stop's name from
  there**, never from a worker's string: a place whose own article the
  prefetch reached is named by its title (D-41), and `resolve-stops` names
  its stop so. A refused result is repaired and saved
  again before it (D-71).
- **What research returned per candidate** (claims, `retrievals`, the
  failures naming it, the planned candidates no worker returned) is
  `query-research --run <run>`, narrowed with `--name`, `--ref` or
  `--status`. Quote the rider's summary and the report from it, never from a
  script over the merge and the results (D-94).

What the outcome obliges (procedure §5): a topic that returned nothing makes
the days resting on it `provisional`, the reason in `uncertainties` (D-15).
Candidates reach a day by settling a break to them (step 6), and their `Source`
records reach the plan through `save-plan`, not the draft. Note what the
artifacts cannot say: why these candidates, and what the two spends mean.

```bash
uv run gpx-to-trip append-note --run <run> --phase research --text "..."
```

**Then one message to the rider, before step 6** (procedure §5): what research
found, a contradiction of their interests first, and for a day they agreed to
fill, each stop by name and kilometre with its minutes, then the riding off
the route and the total as `fit-stops` prices them (D-68), never your sum.
A place the rider added at 4.1 that no stop takes comes back as a `readings`
entry with `reading: research_pick` in `fit-stops`' response (and
`adjust-variant`'s): put it in the same message with its `detour_min` and its
`minutes` (null is unknown: say it is not known, never a figure) — "Pałac w
Rudnicy, 12 min out and back, 30 min there; stop?" A yes is a request line, as
the fill's stops are (D-67).
Phrase it so "ok" is an answer. Their reply is a new request version
with each line in `mandatory_stops`, the reply in its `quotes`, and the lines named
in that day's `spare_time_taken.lines`, then
`resolve-stops`, `propose-stages` and `select-variant` again, before step 6's
adjustment (D-60, D-85). `save-plan` refuses a plan whose stops on those lines
hold fewer minutes than agreed (`spare_time_not_placed`); minutes the rider
gives up are `spare_time_taken.released`, in their words (D-72). A minute they
keep back stays room, recorded in `stop_preferences` with their words. **A visit's sourced duration** goes in the
same message ("the fortress states 90 min for the tour; plan it?"); a yes is a
line with those minutes, and its reading cites the `visit_minutes` finding's
`source_ids` as `minutes_source_ids`, so the stop's `minutes_origin` is
`source`, not `rider` (D-90). A visit with no figure is ridden past at zero:
ask, never fill it from the break budget.

### 6. Adjust the selected variant — §6

The variant arrives with its stops placed (procedure §6). Read each stop's
`placement`, `search` and `detour_min` rather than recomputing them (D-86); its
`minutes_origin` says whose its `duration_min` is (D-90), and `effort` is
quoted as a share of the budget, never as advice. Quote a stop with its
detour — "Zamek 15 min (5 min detour)".
`detour_exceeds_stop_time` is a decided stop whose ride out and back is longer
than the stop: put it to the rider; their yes keeps it with the time counted.

- **Merge research first** (`merge-research`, step 5): the adjustment reads
  the run's newest merged candidates.
- **Mapped hours are a lead.** `stop_place_mapped_shut_on_arrival` says the
  run's own data has the place shut when the rider arrives; settle another
  place, verify in §5, or keep it and say why. `validate-plan` reports the same
  as `stop_hours_allow_the_arrival`.
- **Read each break's `alternatives`** (D-65): a `span` near the mark holding
  more of what the break needs; the response's `readings` lists the ones to act
  on.
- **Three adjustments, the whole set each time** — write
  `<run>/stages/adjustment-draft.json` (`schema --model stage-adjustment --example`):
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
  `save-plan`, or undo it. A settle, like a move, reaches only A-18's window
  around the break's mark (`settle_beyond_stretch`): a place further off is a
  request line with its minutes, after the rider's yes (D-60).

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
- **A visit's minutes come from a source or from the rider** (procedure §6): a
  worker's figure is the merged candidate's `claims.visit_minutes`;
  `contradicted` means two findings disagree, each kept on `findings`.
- **Speed and stop pattern are the rider's**: a changed pace or a stated
  pattern is `rider.avg_speed_kmh`, `rider.rest_minutes_per_hour` or
  `rider.rest_minutes_per_climb_step` in a new
  request version, not an adjustment.
- **An area stop** carries its `span` and its options as `alternatives` (D-26);
  `area_stops_name_their_density` fails one without the measured count.

```bash
uv run gpx-to-trip append-note --run <run> --phase schedule --text "..."
```

The note says which breaks became places, which stayed positions and what was
searched for there, and what was asked of the rider.

### 7. Save the plan — §9

The plan's days are the selected variant's, adjusted where you adjusted it.
You write the part no tool can calculate — per day, a judgement: the overnight
area named for the rider, why the day ends where it does, the assumptions, the
uncertainties, whether it is provisional. **Write it from `schema --model
day-judgement --example`**, which holds every field a judgement takes, and
the plan's draft from `schema --model plan --example`.

**An `uncertainties` entry is about the world, never about the rider**
(procedure §6, D-04a): a preference or decision is asked, never filed as an
uncertainty or an open question.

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
  `sources`** (`schema --model plan --example`): the days come from the run's selection and its adjustment, the
  request from the record the plan answers, and every source a day cites —
  its stops, their alternatives, the backups, its overnight area — or a
  worker marked `conflicting` from the run's registers (`sources_filled`). `title` is yours; a source no
  register holds is yours to add, or `source_ids_resolve` fails.
- **One judgement per day, in riding order, or none**, written inside the run
  as `plans/day-<n>-judgement.json`.
  It cannot clear a day the variant marked provisional: an unresolved line is
  the reason, and it stays named.
- **`boundary_reason`** for every day more than a kilometre from the preferred
  distance, short or long, the last included — the climbing that pays for a
  short day, the overnight area a long one had to reach, the route's end.
  `off_preferred_days_give_a_reason` warns on one without it.
- **The overnight is an area**, never a property, a price or a booking.
- **A visit with no riding after it is not a break in the day** (D-39): its
  minutes are `off_ride_time_h`, and the day ends at `day_end_time`. Say in the
  day's note which it was.

Do not retype a figure anywhere in this step: neither `save-plan` nor
`validate-plan` can catch a consistently wrong one (D-13).

### 8. Validate — §8

```bash
uv run gpx-to-trip validate-plan <run>/plans/plan-v<N>.json --run <run>
```

Exit `3` means the checks ran and did not pass: fix the plan and validate
again. Exit `1` means the call itself failed. With `--run` the verdict is
recorded against that plan version (D-66). Never relax a hard limit or edit a
check to get to `0` (R-02).

- **`worker_findings_reach_the_plan`** unverifiable in a run that did research
  means the results were not where it looked (D-28).
- **`research_answered`** fails: a topic of a day's newest research plan has
  no saved result. Save it, or an empty result naming why the worker found
  nothing; never a placeholder claim (D-71).
- **`searched_categories_answered`**: a category's query failed in the plan's
  pass. It is unknown along the route: ask it again with
  `find-places-along-route` and plan from that pass, or name the unknown in
  the report (D-28, D-84).
- **`claims_verified_or_leads`**: carry a lead *as* a lead, with its
  verification task; never delete the stop or promote the lead (D-29).

Record the outcome:

```bash
uv run gpx-to-trip append-note --run <run> --phase validation --text "..."
```

### 9. Export and report — §9

```bash
uv run gpx-to-trip export-days <track.gpx> --run <run>
uv run gpx-to-trip save-report --run <run>
```

**Do not pass `--boundaries-km`**: `export-days` reads them from the run's
current plan version (D-93). Exported distances differ slightly from those
requested (D-07).

`save-report` assigns `report-v<N>.md` and writes it from the saved plan:
the experimental-use notice, a header naming the plan version, each day's
figures and stop table (arrivals buffer-free, the buffer stated once, sun
times, the provenance legend), the backups, the verified-or-lead marks, the
plan's assumptions, open questions and uncertainties, the sources it cites,
and the checklist from its `verification_tasks`. **None of it is yours to
retype, reword or recompute** (D-13): a figure in it that is wrong is a plan
to correct and save again, then `save-report` again.

**Two `TO WRITE` markers are left, for the prose no document holds**: why the
plan is what it is, under the stop table, and what was left out, under the
assumptions. Each says what it asks; replace both by editing the file in
place, with the Edit tool, in one call. Refer to a figure above, never retype
one. A check before riding or an assumption the plan lacks goes into the
plan's draft and `save-plan` before the report, not into the prose.

Weather is not checked (procedure § V1 boundaries): the plan's verification
tasks carry "check the forecast for <date>".

### 10. Ask the rider, then close the run — §10

**Ask the rider whether they accept the plan before closing.** A change they ask
for is §10 inside this run: a request change is a new `save-request`, then
whatever it reaches — `resolve-stops`, `propose-stages`, `select-variant`,
`adjust-variant` — and a new plan version, validated and reported again; the
previous version stays. A new `stop_time_below_effort_floor` is put to the
rider and a new `food_time_below_model` told, as at step 4.1. Before `select-variant`, read each variant's days for
the last saved plan's stops (D-89): `planned_place_reapplicable`,
`planned_place_out_of_reach` and `planned_stop_minutes_changed` are asked —
which planned stops they keep, with the break's options and a stop of their
own with minutes among them, and the question ends the turn; a
`planned_day_changed` is told. A change the rider has just stated is not
asked back. A kept re-applicable place is a `settle` on the break it names. Close only on their acceptance of the last saved plan, or as `abandoned`
saying where it stopped (procedure § Working notes). An «ok» or «close» given
before that `save-plan` does not cover it: present the saved plan and wait
(D-98).

First keep the session's dialogue in the run, then close, in two calls:

```bash
uv run python scripts/runtime/export_dialogue.py <run>
uv run gpx-to-trip close-run --run <run> --status complete
```

The export writes `dialogue.jsonl` into the run (D-97). Exit `1` means it
could not export: say so in a note, and close all the same. Before an
`abandoned` close run the export too.

`complete` is refused (`required_calls_missing`) while a required command has
no successful call in the event log. Use `abandoned` otherwise, and say in a
note where it stopped.

After closing, every call naming the run is refused (`run_closed`), reads
included, so make the last note before this call rather than after it.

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
- **No figure in the plan was typed by hand.** Every day came from the
  selected variant through `save-plan`. No helper script appears in the run.
- `<run>/plans/plan-v<N>.json` validates at exit `0`.
- `<run>/workers/` holds the research plan, **one validated result per
  topic** — a worker's, or `save-research-plan`'s not-delegated outcome for a
  topic with no candidates — and the merged candidate list, each result with
  its reported spend.
- `<run>/exports/` holds one GPX per riding day.
- `<run>/report-v<N>.md` carries the notice, the register, and the checklist,
  with every TO WRITE marker replaced.
- Anything a run taught about plan quality is a `lesson` note. It stays in the
  run until a person promotes it into docs/trip-planning/lessons.md.

And one thing to check in the plan rather than in the directory:

- **No stop in the plan is named by a string a worker typed**: every
  researched stop takes its name from the merged candidate list.
- **No stop claims nothing is known where something is**: every break is a
  discovered place or carries the search that found nothing.

## Report to the user

What the plan says, what it assumed, what it skipped, and the run directory.
The run directory is the deliverable — a reader who was not in the
conversation has to be able to tell from it what happened.
