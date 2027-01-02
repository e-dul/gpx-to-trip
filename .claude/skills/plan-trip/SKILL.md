---
name: plan-trip
description: Plan a cycling trip from a GPX track and a request file, producing a validated plan, daily GPX exports, and a report inside a recorded run directory. Use when asked to plan a trip from a GPX track, or to run /plan-trip.
---

# Plan a trip

This is the **spine**: one request, one track, one validated plan, one report,
all inside a run directory that shows what happened. It walks procedure steps
§1 to §9 in the order of the steps below, which is not always the numbers'
(procedure index § Procedure), applies the rider's corrections inside the
run (§10), and closes on their acceptance.

Read docs/trip-planning/procedure/index.md before starting, and at each step
below the file its step table names for the § the step cites. The procedure is
the contract; this file says which part of it runs today and with which
commands. Where the two disagree, the procedure wins and this file is wrong.

Read docs/vision.md § Non-negotiables. They are not negotiable here either.
Before the first question to the rider, read procedure § Reading user input,
which the index names: how an answer is read, the rider's turn, and when to
ask.

## What this skill does not do

**A correction after the run is closed**: a closed run takes no writes and a
new run cannot read its plan (D-47), so every correction happens before step
10's close. Where a request needs it, say so plainly and plan what is left.

## Every call

Every call takes `--run <run dir>`, so the run records it. A call without it
goes unrecorded and did not happen as far as the run is concerned.

**Read only this run.** Another run's `plans/`, `report/`, `notes.md`
and `workers/` are never inputs, however close its track (D-06d).

**One command per call, and a non-zero exit stops the step.** A command chained
after a refusal runs on whatever the refused one left on disk; repair the
refusal and run the step again.

**A draft is a file you write with the Write tool**, in `<run>/drafts/` unless a
step names another path, and a call of its own runs the command on its path,
**both in one turn, the Write first**. Never `cat`, a heredoc or a redirect in
the command's call: a malformed one waits on input that never comes and holds
the call two minutes. **Copy a draft's shape from its example.** One call, made
at step 0, shows them all, each under its model's name; make it again only where
your context no longer holds them:

```bash
uv run gpx-to-trip schema --example --model request-record \
  --model request-change --model asked-splits --model stage-selection \
  --model stop-fit --model research-plan --model stage-adjustment \
  --model day-judgement --model plan --model report-prose --run <run>
```

Read `schema --model <model>` only for a field the example does not show: it
answers one line a field, by the field's path in the document
(`request.limits.max_distance_km: number|null`), with its type and what to
write.

**Read a response as it comes, a query's first of all**: it is short by default
and holds what the step needs, so do not narrow a first call, since coming back
for another field costs a turn. `omitted` names, by path, what was left out, and
`--field <path>` on a query reads any of it, never a filter script nor python
over a saved response. A `*` takes every item of a list as rows (`query-places
--field 'places.*.name' --field 'places.*.tags'`), and a path that does not
resolve lists the keys at that level.

**A day's stops are shown in one form: the response's `day_view`**, quoted as
is, a day's block whole — `select-variant`'s and `adjust-variant`'s for the
variant (`apply-change` returns the first), `fit-stops`' for the day placed with
its draft, `save-plan`'s for the plan; the report's timeline is the same table.
Never a list of your own or its rows retyped.

Prefix each with `uv run`. If `uv` is missing,
`export PATH="$HOME/.local/bin:$PATH"`.

**Note as you go**: what a step left open, what was looked for and what came
back, why one option was taken over another. Each step below names its phase. A
note is a call of its own, never chained to the command it records: a recorded
run chained one to a refused save and noted «report saved». **It goes in the
same turn as your next call, before it**, never in a turn alone; where a message
to the rider comes first, beside the first call after their answer.

```bash
uv run gpx-to-trip append-note --run <run> --phase <phase> --text "..."
```

### A change of the request is one call

Once discovery has answered, the first readings, the pinned nights, every answer
and every correction go through one draft and one call:

```bash
uv run gpx-to-trip apply-change <run>/drafts/change-<k>.json --run <run>
```

It saves the request, resolves and settles the stops, proposes the stages,
selects the variant and ranks, each only where it is due (D-122); never run
those commands one by one. The draft (`request-change`) holds only the parts the
change has:

- `amendment`: the changed fields and their words, as step 1 says.
- `readings`: a reading for each line added or changed (step 3.1), the line
  named by its `field` and its words exactly as the amended request holds them.
  Every other line keeps its reading.
- `settled`: a line and its `place` (`TYPE/ID`) or `position` (km), chosen from
  the candidates a call listed.
- `selection`: your choice of variant (step 4), only where the call asked for
  it. A choice nothing touched is repeated by the call.
- `rank_days`: the days whose research plan comes next (step 4.1).

Then read how it went:

- **Refused, with no data**: nothing was written. Mend what it names and send
  the whole draft again.
- **`change_stopped`**: what ran is kept. Send only the parts `to_send` names,
  in a new draft. `no_choice`, `variant_gone` or `days_moved` is yours to choose
  (step 4), or the nights are the rider's to pin; `breaks_hard_limits` goes to
  the rider (step 4); `stop_minutes_to_ask` is asked, and ends the turn (step
  10).
- **Nothing stopped**: the response is what your reply needs, each day's
  `issues` and the `readings` with it. A `planned_day_changed` is told.
- **A step waits on something outside the call** (the pass lacks `overnight`):
  do that, then send an empty draft, `{}`, which goes on from there.

**The call leaves your adjustments behind**: where the run holds one, run
`adjust-variant` on it again after the call (step 6).

## The steps

### 0. Open the run

```bash
uv run gpx-to-trip new-run --track <track.gpx>
```

The track is the one thing a rider always has. `--request <request.json>` is
for a rider who wrote one; most have not, and step 1 is where the request comes
from instead.

Take the run directory from `data.path` and use it for every later call. Do this
first: a call made before the run exists cannot be recorded into it.

**Then start step 3's search at once, in the background, before the request is
read or saved**, and beside it the examples' call (§ *Every call*) and step 2's
`inspect-route` (seconds). On a cold cache the search takes minutes, so it is
asked in two parts: `find-places-along-route … --first-group` now, what the
nights are chosen from; then, in the turn that reads its answer, the same call
without `--first-group`, again in the background, which adds the rest. Where the
rider's words say a single day, make the one call without `--first-group`.
**Step 1's opening waits for nothing**: the read-back goes out as text of
its own as soon as the request is saved, or drafted where a gap is open, even
where discovery has already answered. A gap that is asked ends the turn.
With none, the opening is step 1's "planning from: …" line with what the
planner can use. **While the search runs, it is the turn's last message, with no
call after it**: save the request, append the note and read what the next steps
need first, then write it and end the turn. Text written before a call may not
reach the rider, so never take it as said. "The search is running" may follow
the opening, and is never the whole message. Where the search has answered, go
on to the nights in the same turn, and begin the message that shows them with
the same line. The harness tells you when the
background call ends, so no polling, `sleep` or wait loop. Read step 2's
response and the first search's before step 3.1, and a discovery failure at
once, even mid-question.

### 1. Establish the request — §1

**§1 takes the rider's own words, not a JSON file.** A rider arrives with a
track and a sentence — *"this one, Saturday, nothing over 70 km, I like
castles"* — and the request is what you build from that with them. Do not ask
them to write JSON, and do not refuse to start without a file.

**Draft it, show it, ask, then save it.** One pass, in that order:

1. **Draft** a `TripRequest` from what they said, inside the record you write
   (`request-record`): the request plus where each of its values came from.
2. **Show them every field that carries a value**, and say for each one
   whether it is theirs, assumed, or still open. A table or a short list — the
   point is that they can correct it, which they cannot do if the request only
   exists inside your reasoning. **Where nothing is open**, one line instead:
   "planning from: …, tell me if anything is wrong", with what the planner can
   use (procedure §1). Either way, say once what the planner can use — daily
   distance, start time, a date, interests, mandatory stops — and what each
   changes. Where a question asks for one, that question is where it is said;
   a second list of the same things is not added. What discovery left out goes
   in the first message after it returns (step 3).
3. **Ask about each gap later work would build on**, as few as the request
   needs, never a form; a small gap is a labelled assumption (procedure §1).
   **One question asks one thing**: "how many days, or how far per day … and a
   deadline, such as a train?" is three. Over several days, **the daily time
   frame is a question of its own** where neither the trip nor a day states one
   — a finish, or hours in the saddle (D-105). There is no default start time
   (R-03): a ride with no stated time is a question or a labelled assumption,
   never a silent 09:00.
4. **Save it**, and plan from what comes back:

```bash
uv run gpx-to-trip save-request <record.json> --run <run>
```

It writes `input/request-record-v<N>.json` and **refuses** a value nothing
accounts for (D-42), the fix to ask the rider, never to invent the quote, and a
`track` that does not resolve; the resolved path is the track every later
command takes. `query-request [--version N]` repeats the answer, saving nothing.

After a saved version that adds what the pass did not search for — more than one
day where no request said so when discovery started, or new
`preferences.extra_categories` — run step 3's call again before you go on with
`apply-change`: it fetches only what the version adds.

Each change they ask for is an amendment, only the changed fields and their
words, so the run holds the version they corrected and the one it replaced: the
`amendment` of an `apply-change` draft, or, before discovery has answered and
for another track, a file of its own to `save-request --amend`. A
`locked_decisions` line is carried verbatim into every later version, unless the
rider gives it up: then it goes into `released` with their words. A version that
drops a lock any other way is refused (`request_lock_dropped`, D-72). A stop
they lock is a `locked_decisions` line identical to its stop line; an edit of it
needs the release (`request_locked_stop_edited`).

- **Their words, per field** (procedure § Reading user input): `stated` takes a
  dotted key per value, `"preferences.resupply_every": "a shop every 25 km"`, a
  day's own value by its path, `"day_terms.2.start_time": "start day 2 at
  10:00"`; a pick among options you offered is quoted as their reply, the labels
  included.
- **A list item has its own quotes** (D-99): `mandatory_stops`,
  `locked_decisions` and the `preferences.stop_preferences` and `preferences.interests` lists go in
  `quotes`, field to item verbatim to a list of the rider's words — never in
  `stated`. An amendment's `quotes` are the new words only, appended; an
  edited line names what it was, `replaces: [{field, line, replaces}]`, so
  its earlier words and its settled place carry over.
- **A stop line from an answer** takes procedure § Reading user input's form,
  the question and the reply in that line's `quotes`.
- **A finish is a clock time** (D-74). "Finish 15:00 at latest" is
  `limits.max_finish_time` under `stated`; a soft one is
  `limits.preferred_finish_time`; a buffer they state, `limits.buffer_minutes`.
  Never turn a finish into `max_day_duration_h`, the riding day's hours. **A
  finish given for the ride beside an evening activity** («ride should end
  ~17:00», then «walk around town ~1h») is the whole day's end (D-74): the
  finish plus the activity, 18:00 here, `derived` with both quotes, and read
  back as such.
- **A day's own values go in its entry** (D-105): `day_terms: {"2":
  {"start_time": "10:00", "limits": {"max_finish_time": "19:00"}}}`, each
  quoted at its path (`"day_terms.2.limits.max_finish_time": "day 2 ~19:00"`)
  or the day's whole (`"day_terms.2"`). A field a day leaves out is the
  trip's; any limit can be a day's, a finish, a distance, a climb, a
  duration, a buffer. **"No limit on day 2"** against a trip limit has no
  field yet: with the count known, put the value on every other day and none
  on the trip; with it unknown, the trip's value stands, and say so.
- **A day count the rider has not settled is not `days`** (D-103): «3 days I
  think, but assess 2 as well», «two or three», «about three». Leave `days`
  out, their words in `notes`; in the outline, show the counts they named and
  say which they leaned to. Their pick is `days`, fixed. «Over three days» is
  a fixed 3.
- **A changed day count reads back each day's own values**
  (`request_day_terms_unconfirmed`, error): "day 2 by 19:00" over three days
  is other road over two. Read each named day back to the rider; kept, their
  words at `day_terms.<day>` in the amendment; dropped, the day given
  `null`. Never re-quote their earlier words to pass it.
- **A value you worked out is `derived`** (D-69): "ferry at 12:20, 30 min from
  the end" is `limits.max_finish_time` 11:50, the quote in `from_words` and the
  step in `reasoning`. A margin they keep before it is their buffer (D-74):
  "train at 17:00, with 20 min buffer" is `max_finish_time` 17:00 and
  `limits.buffer_minutes` 20. Never lower the deadline by the margin: 16:40 with
  a 20 min buffer counts it twice. Nor ask the rider about that reading: they
  change it by saying so.
- **`assumed` is field to reason**, and reaches the plan's `assumptions` too.
  `save-request` refuses an assumed `preferences` field, `rider`,
  `mandatory_stops`, `locked_decisions` or `notes`: ask, or leave it empty and
  record the question. It refuses an assumed value where the rider gave one,
  a day's over the trip's included (`request_assumption_over_rider`): keep
  theirs, or give their words; "you pick" is `derived`. When they confirm an
  assumed value, amend with their words in `stated` and an empty `request`.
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
  otherwise answered from shops and food (D-35). A kind the pass set aside
  (*"murals"*, *"roadside shrines"*) goes in `extra_categories` by its
  `left_out` entry's `name`; kept, it is ranked like any attraction, and a
  rider who wants one first names it in `interest_categories` too (D-53).
- **`preferences.stop_preferences` is what the rider wants out of the stops**,
  in their own words; no tool reads it, `save-research-plan` echoes it. A
  break rhythm or length is `break_every`, a resupply rhythm `resupply_every`.
  Words tied to climbs (*"after bigger climbs"*) read `inspect-route --climbs
  --from-km --to-km` per day; say which listed climbs they were taken as (D-110),
  each rest a stop named by its climb (step 3.1).
- **Daylight is not a limit here** (D-75): do not raise or ask about it at
  §1. What the rider says of it («home before dark») goes to `notes` in
  their words, never `limits.max_finish_time`; step 4.1 tells it from the
  days' sun times.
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

Note (`request`) what the request left open.

### 2. Inspect the route — §2

*Started at step 0.*

```bash
uv run gpx-to-trip inspect-route <track.gpx> --run <run>
```

The full-resolution profile is written inside the run; put its path in the
plan's `route_summary_path`. Read the response's `issues`: recording gaps and
absent timestamps change what the plan can claim, and missing elevation is
considered flat, an assumption to tell the rider and put in the plan (D-09). A
route longer than a *daily* limit is simply a multi-day route (procedure §2).
**Give the track a verdict** (procedure §2): its `distance_km` and
`start_end_distance_m` against the request — a one-way track for a requested
loop, or a length unlike the trip described, is a question for the rider,
never planned around.

### 3. Discover places along the route — §3

*Started at step 0 in the background, beside step 1.*

```bash
uv run gpx-to-trip find-places-along-route <track.gpx> --run <run> --first-group
uv run gpx-to-trip find-places-along-route <track.gpx> --run <run>
```

It sends the track's coordinates and a category's tags to a public Overpass
server, and nothing the rider wrote (D-19); `prefetch-references` and
`save-research-plan` (step 5a) are the others that use the network, fetching
the candidates' own pages (D-80), and `look-up-place` (step 3.1), which sends a
place's name (D-123). The session's settings hold which hosts a
command may reach, so pass no `allowed_domains` to Bash. A query already asked is served
from the local cache, its age in the source record and `cached` in
`events.jsonl`; `--refresh` is the deliberate re-ask.

- **Two searches, one after the other** (D-84). `--first-group` is places to
  stay, settlements, food, shops and sights; the call after it adds `natural`
  and `rest`, and what a request saved by then adds.
- **While the second is out, go on**: resolve the stops (step 3.1) and show the
  nights (step 4), their finish times said to be approximate until the breaks
  are placed. A lake, a peak or a shelter not matched yet is «still searching»,
  never not found (`stops_still_searching`). Breaks wait for it
  (`breaks_still_searching`): with every night pinned, show the `outline`'s days
  and say the places for breaks are still being looked up; once it is in, an
  empty `apply-change` draft brings the variants. An answer that comes meanwhile
  is saved as usual.
- **Then search Wikipedia early, once, in the background**: when the whole map
  search is in and, over several days, an outline is saved (a single day: the
  request), in the turn the later of them came:

  ```bash
  uv run gpx-to-trip prefetch-references --early --run <run>
  ```

  It looks up the sights without an article link that day 1 is likely to show,
  so step 5a's prefetch finds them answered (D-80c). Nothing waits for it and
  nothing of it is told; what it fails to get, the prefetch asks again. Leave it
  out where the selection is saved in that same turn.
- **A second search that fails holds nothing up**: say what is unknown (lakes
  and peaks, or shelters and parks) and plan on.
- **What a later request adds is fetched by calling it again**, with the same
  arguments: `overnight` for a request that is not a
  single day, and `preferences.extra_categories`. It carries what the newest
  pass answered and fetches only what is missing, into a new pass.
- **Say what it left out, once, in your first message after the first search
  returns** (step 0), from the response's `left_out`, never a list of your own: what the kinds are
  to a rider, each by its `description` with its `count`, why they are left out,
  and that «none» is a safe answer. Not the pass's terms, «set aside», «rank»,
  but: «The route passes thousands of small roadside things that I haven't
  searched for, because they would flood the list of sights. Along this route
  they include wayside shrines (356), wayside crosses (199), memorials (519) and
  artwork or murals (236). … The castles, historic buildings and viewpoints are
  already included. Do you want me to also include any of these roadside kinds?
  If you're not sure, "none" is fine, and you can add one later.»
- `status: not_searched` or a failure is **unknown, not empty**. `found: 0` is
  a negative result inside the radius, `found: null` a failed query, and
  `offset_m` a straight line, never a detour cost.
- Pass no `--query-budget`: the default is proven (D-24).
- **A second search is its own pass**, `places-002` beside the first (D-22). Say
  in a note which pass the plan was built from where a run holds more than one.
- **Ask the pass with `query-places`**, by category, stretch or point, name
  or tag, never with a script over `places-<NNN>.json`: the shops near a
  kilometre (`--at-km 48 --within-km 2`, each with its `detour_min`, D-86),
  the candidates for a brief with their tags and source id. Several places
  by name are one call: `--name` repeated, a place matching any. One place by
  its id is `--ref node/123`, and what lies around a coordinate
  `--near LAT,LON --within-km 0.5`, each with its `from_near_m`.
- **A category given up on after HTTP 502, 503 or 504 is a loaded server**:
  ask again later, never narrowed, with a lower budget, or dropped. One that
  still fails is `found: null`, and the day names it.

Note (`discovery`) what was looked for, at what radius, and what came back.

### 3.1 Resolve what the rider named — §3.1

Every `mandatory_stops` line, and every `locked_decisions` line that names a
place or a position, is read here — and only read: matching is the tool's, and
nothing is planned yet. Write the `readings` of an `apply-change` draft: one
reading per line, the line **named by its `field` and its words** as the request
holds them — beside what it names — a `name`, a kilometre (`at_km`) **only where
the rider gave one**, or where the line names the route's start or end
("starting in Millbrook", "when the route finishes"): then `0` or the length
`inspect-route` measured, a number and never "start" or "end", which on a
multi-day trip would not say whose — a `category` from discovery's names where
the words name a kind of place, the `kind` of stop, one of `attraction`, `food`,
`water`, `resupply`, `rest`, `meal` and `other` (`meal` only for a meal, which
with no minutes takes the day's meal length; a stop the rider lengthened to be
the meal is `meal`, so the meal stays on it when the day is re-planned; a snack
is `food`, a shop `resupply`, a visit `attraction`, D-90), and `minutes` where
the line states a length — with `minutes_source_ids` only where the figure is a
source's the rider took (step 5c), an id the run holds (D-90). **`day_part` and,
off the ride, `day` are your reading of the rider's words or the conversation**:
`after_ride` for «walk around town after the ride» or «evening meal»,
`before_ride` for «before we ride on», `ride` for «on the way»; otherwise leave
the part out and the stop is on the ride. An off-ride part names its `day` —
«day 1 post ride activity» is `day: 1`, «after we arrive in Olkusz» the day
ending there, «before we set off on day 2» `day: 2` — and the tool places it on
that day whatever its kilometre: no area or kilometre decides it (D-107). Never
give `day` with `ride`. The part says which time the stop counts in: a ride
stop's detour counts as riding; an off-ride item is off the bike, with no
detour, a before-ride one moving the day's start and an after-ride one arriving
when the riding ends. A town the line names is its own field, `settlement`,
never part of `name`: *"coffee at Blue Door in Millbrook"* is `name: "Blue
Door", settlement: "Millbrook"`, matched among Millbrook's places only; *"lunch
in Millbrook"* is `settlement: "Millbrook"` with `category: "food"` and no name,
which resolves to Millbrook itself, its food places listed for the choice
(D-83).

**Sights the rider wants during one stop** are its `places`, in their order:
*"1 h in Millbrook: the castle, Smiths' Tower"* is the town's reading with
`places: [{"ref": "way/12", "called": "Castle"}, {"ref": null, "called":
"Smiths' Tower"}]`. `ref` is the id discovery or the ranking gave, `null` where
the pass holds none, and never one guessed (`stop_place_not_in_pass`); `called`
is the rider's word, or the map's name translated into their language. Sights
agreed later in the conversation are the same line's reading sent again. They
take no minutes and no lines of their own. On a stop that is itself a place,
`called` on the reading is the rider's word where the map's name is in another
language; leave it out for a shop or a restaurant.

**Time in a dense area the rider took** (step 4.1) is a reading with `dense_area`,
the `ref` of its `cluster_area`: *"1 h in the old town of Millbrook"* is
`{"dense_area": "way/12", "kind": "attraction", "minutes": 60}`, with no `at_km`,
`settlement` or `category`, a `name` only where the area's `settlement` is null,
and `places` for the sights they picked there.

**Sightseeing time in a town with no sight named** (*"1 h of attractions in
Millbrook after the ride"*) is the town's reading, and `stop_without_places`
(info, D-83) then gives the town's group of sights: its figures and its first
`places`. Offer those in the first message that shows that day, none marked as
your pick, and say they may pick any or none. Their picks are the line's reading
sent again with `places`. With none picked the report lists the first ones as
the map's. Ask once: the issue comes back with every later reading.

After a correction write only the lines that changed: an unchanged line keeps
its reading, and a replaced line's is dropped (D-96). The first readings are a
draft with nothing else, which also proposes the stages (step 4); with no line
to read it is `{}`.

- The call matches only where no judgement is needed (D-55): a name equal once
  folded, settled by a kilometre where one was given. Anything else comes back
  `unresolved` with the candidates it considered. It never breaks a tie and
  never matches a substring. *Nothing to resolve* is a recorded answer.
- **A named place the pass lacks is looked up**, once the second search is in
  and before you ask the rider about it (D-123):

  ```bash
  uv run gpx-to-trip look-up-place --name "<the place's name>" --run <run>
  ```

  Send the name alone, as the country spells it: never the rider's sentence, a
  home, a private address or a person. Add `--at-km` where the rider said where
  it is. It can take a minute where Wikipedia has no article. Then, by
  `outcome`: `added` or `held`, send the line's reading again in an
  `apply-change` draft with the name as the place has it (an option with
  `set_aside` is ranked and researched only once that kind is in
  `preferences.extra_categories` and step 3's call is run again); `choose`, take one with
  `--ref` where the rider's words make it clear, else offer them as options;
  `not_found`, ask the rider where it is; `unknown`, a service did not answer, so
  say so and try once more later. A `ref` of `wikipedia/<id>` is a place only an
  article holds: plan and research it as any other.
- **An unresolved line**: yours to settle where the request read against the
  route makes one candidate clearly the one meant; the rider's where several
  stay plausible (offer them as options) or the lookup found none (ask where it is)
  (procedure §3.1, D-98). Either is a `settled` entry of the next draft. A
  position keeps the reading's `name`, and the plan calls the stop by it: read
  *"Window Rock at Millbrook"* as `name: "Window Rock", settlement: "Millbrook"`
  even where the pass holds no such place, never as the town alone, which names
  the stop «Sightseeing in Millbrook». A rest after a climb takes `name: "Rest
  after the climb to km 72"`, `kind: "rest"`, and in the same draft a `settled`
  entry with the climb's top as its `position`; unnamed, it reads «Break at km
  72». A better reading is a `readings` entry instead. The call keeps what you
  decided for a line read the same way, or edited only in its words or minutes
  (`carried`, `stop_decision_carried_across_edit`, D-55), and
  `stop_decision_not_carried` names a decision to make again.
- **A line that names no place** comes back unresolved like a name nothing
  matched. Decide what it is: a preference moves to `preferences.interests`
  (and `interest_categories` where it maps) in a new request version, the
  quote kept; a stop stays a named unresolved constraint, and step 4 marks
  every day it could fall in provisional.

### 4. Propose stages and choose one — §4

The first readings' call proposes them, and stops for the nights or the choice.

**Over more than one day the rider pins the split first** (procedure §4,
D-103, D-104), before step 4.1. Until every night is pinned there are no
variants (`split_to_pin`): `outline` holds a line per day count offered,
its days as rows (`distance_km`, `ascent_m`, `riding`, `finish_time`,
`breaks` the hard limits broken, `misses` the preferred ones) and, per night,
the nearest other area `before` and `after` with the two days each changes
(`null`: none between the neighbouring nights); `outline_areas` holds each
area once by id — `label`, `night_km`, `night_offset_m`, `candidates` (places
to stay mapped), `mapped` (food, supplies, attractions).

- **Show it in one message.** Where the request fixes no count, ask that
  first, simply: a line per count, its days' distances. Then per night the
  area by its `label`, both days' loads, what is mapped there as counts
  («10 places to stay mapped, 7 food places, 3 shops», never a bed, R-04)
  and its detour; its other areas the same way, a side with none said so.
  Recommend one split against the preferences the request states and say
  why; an even load against a bigger place is the rider's to weigh.
- **A split the rider weighs** («what if day 1 ends in Lesnica?») is code's to
  compute, never yours: write `<run>/stages/splits.json` (`asked-splits`), up to
  three, each a `day_count` and the nights named by the rider's word as `place`
  («Kroczyce»), never your guess at its area, or by `area_id` where they picked
  an area from the outline; call `propose-stages --run <run> --splits
  <run>/stages/splits.json`. `asked_splits` holds each as an outline line;
  `asked_split_not_weighed` says why one is not, a place not found among them;
  `asked_night_nearest_area` that no area holds their place and the nearest was
  weighed: tell them.
- **Their pick is their pins**: a `locked_decisions` line per night in their
  words («Day 1 ends in Lesnica»), quoted, in the `amendment`, and a reading per
  line in the same draft: its `day`, and `settlement` the area's `label` where
  it is `named_by: inside`, else `at_km` its `night_km`. A pin resolves to an
  `area`, a `position` (no area holds the place: say no place to stay is mapped
  there), or `unresolved` with its reason, put to the rider. A pinned night
  moves only as a new locked line, the old one released in their words.
- **`day_terms_beyond_split`** (warning): a day's own values that a count
  shown has no day for. Say it with that count's line — kept for a longer
  split, or dropped (the day given `null`) — never silently.
- **No split meets the hard limits** (`no_split_meets_hard_limits`, exit
  `3`): each line is the closest miss, its days' `breaks` the figures. Put the
  ways out to the rider — a buffer they did not state first, a limit, the day
  count, a night moved — and where they asked to keep a night, another split
  last, said as such.

With every night pinned the variants come back: the split and its `area_based`
copy, each break a stretch with its best options. Choose between them as below.

- Limits and pace come from the saved request; there are no flags for them
  (D-54, D-57).
- **The buffer** is the request's, `limits.buffer_minutes` or a day's own
  (D-74), the project's default where it holds none: the response's
  `pacing` names the buffer applied and its source, each day's `buffer` says it
  in minutes. Your first proposal states that figure as the rider's to change;
  their answer is `limits.buffer_minutes`, a new request version (D-60). Where
  the day ends in a stop the rider can shorten before a fixed point (time in
  town before a train), the figure you state is 0 and that stop is what gives
  way: say so. A figure of your own, for a reason you say with it, goes in the
  same field under `assumed`, saved before you propose.
- Every variant comes back, one breaking a limit included, compliant ones first,
  with its `readings` and a row per day: its span, `distance_km`, `ascent_m`,
  `finish_time`, `night`, `spare_time_outcome`, `issues` and `counts.stops`.
  Each day is complete in the proposal: its load, its clock times, its stops
  already placed (D-58), its `settlements`. A day whole — clock times, durations
  as text, `daylight`, its `issues`, a row per stop, its `spare_time` entry and
  readings — is `query-stages --variant <id> --day <n> --run <run>`, as
  `variant` cut to that day; the variant whole, without `--day`; an older
  proposal, `--version <n>`. Read and quote a day from it, never by opening the
  document or converting a figure yourself. A day's `issues` are in
  `apply-change`'s response and there; the envelope's own do not repeat them.
  The route's density windows are the proposal's `windows`, stored once (D-94),
  each with its `peak_ratio` — how far its densest kilometre stands above the
  route. `end_arrival` is buffer-free, as each stop's `arrival` is;
  `finish_time` and `day_end_time` include the buffer. Quote the one that
  matches the times beside it, and never add the buffer to either. Say a day
  with a deadline in procedure §9's one sentence, «must end by 11:50 (your 12:20
  ferry less your 30 min); the plan ends 11:41, its buffer included», the
  buffer's figure the day's `buffer`, and call the buffer by that name alone;
  `spare_time`'s room is said as room.
- **A rider's stop whose place does not serve its purpose** is a `readings`
  entry with `rider_stop: true`, its `alternatives` the places that do (D-65):
  ask at step 4.1; a pick is a `settled` entry with the chosen place.
- **`stop_without_minutes`** (warning, D-90): the rider's stops nothing gave a
  length, each `line` with its `day`, counted as 0. Ask in the first message
  that shows that day, with a length you suggest and say is yours: «Your shop
  snack has no time yet: 10 min at Dino?». Never wait for research, and never
  put a figure in the plan unasked. The answer, "you pick" included, is the line
  with those minutes in the `amendment` and its reading's `minutes`; 0 where
  they only ride past.
- **A rider's rest at a natural place** (a saddle, a lake) also has a
  `readings` entry `reading: rest_at_stop`: the rest places at it, by kind and
  distance, in `facilities` (D-65). Tell the rider what is at their stop from
  it, never from a search by name. Where it lists one, the stop serves its
  rest: its `stop` entry's alternatives are not put to the rider. An empty
  list says nothing to rest at was found within `within_m`.
- **No variant meets the hard limits** — exit `3`, the closest miss named. Take
  it to the rider with the ways out, in order: a buffer they did not state
  (D-60), their own stops' minutes, another split, a changed limit or day count
  last; each but the split an `amendment`. A selection refuses a violating
  variant (`variant_breaks_hard_limits`) unless the rider keeps it after hearing
  them: then quote their words in the selection's `over_limit_accepted`; it is
  saved with `selection_over_hard_limit`, and the plan built on it is a partial
  result (D-57). Never fill those words in yourself.
- **Choose** by what procedure §4 has you weigh, and record why: the choice is a
  run document every later step reads (D-59). It is a draft's `selection`
  (`stage-selection`): the `variant_id`, your `reason`, and per other variant
  what it gives up, with `rank_days` naming every day, so step 4.1's ranking
  comes back in the same call.

### 4.1 Ask the rider before research — §4.1

**Over more than one day, one day at a time** (procedure §4.1, D-106), once
every night is pinned and the selection saved:

1. **Rank and prefetch every day first** (step 5a): the first choice's
   `rank_days` names every day, then both parts of `prefetch-references
   --day <n>` for each, in the background. They read only the pinned spans, so
   after day 1 the rider never waits on code.
2. **Then each day in order through steps 4.1 to 6**, day 1 first: the
   message confirming the pinned nights says which day comes next. A
   request about a later day ("make a shortlist for day 2") never reorders
   the days: it is answered in that day's own message, and the rider is told
   so in one line. Then: its first round; its
   sights plan, delegated in the message that asks its second round; its
   services plan and worker; each result saved as it arrives, then
   `merge-research`, which merges what is saved and names a day still being
   researched rather than waiting for it (D-109); what its research found
   (step 5c); its adjustment (step 6). Every call that reads a ranking or the
   research takes the day: `--day <n>` on `prefetch-references`,
   `query-ranking` and `query-research`, and the research plan's `day`.
3. **The next day goes on while a day's workers run**: once day N's services
   are delegated, the next message is day N+1's first round.
4. **One day per message.** A message is about one day. What another day's
   research found that asks nothing is one line at the head of the next
   message ("Day 1's research: the fortress is open 10:00-17:00, nothing to
   decide"); what asks something is its own message, before the next day's
   round.
5. **An answer for the trip covers every day it fits**: say which days it
   covers; a later day is told what it gave and asked only what it left,
   and a round left with nothing to ask is a line in the next message, not a
   turn of its own.
6. **`rank_days` names a day again only where an answer changed what it reads**:
   a stop line or a declined place, the day that holds it; an interest or a
   declined kind, every day not yet researched. A day already researched keeps
   its research.
7. **The plan is saved once**, every day researched and adjusted (step 7).

**Two rounds, each before the research it bears on** (procedure §4.1): the
sights first, then the meal and the services, in the message that delegates
sights research (step 5b). Each needs the days, and neither may wait until its
research has spent anything. A follow-up a round's answers raise is settled in
that round. **A choice that does not fit the question tool's options is never
cut to fit**: split it over two questions, or name what you left out in the
question itself (procedure § Reading user input, *The rider's turn*).

**The first round goes once both parts of its day's `prefetch-references` have
ended.** Read the readings meanwhile, and once `picks` has ended
`query-ranking`, and price a fill. Just before suggesting sights, with
`alternatives` ended too, run `query-ranking` again: only then are the
alternatives' lines there.

**Open each round with each selected day's stops**, before any question: the
day's block of the newest `day_view` (`apply-change`'s, or `adjust-variant`'s
once one ran), then the day's end against its deadline. The questions below are
about these stops.

#### The first round: the sights

- **What sights research spends on** (D-67), from step 5a's ranking and prefetch
  (run them first): how many places the ranking left (`counts`) and cut (`cut`),
  then the names you would take from its top, each with its prefetched
  `first_line` (`query-ranking` carries it once the prefetch is done) labelled
  *Wikipedia*, the claims it would settle and each claim's lead or *no lead*.
  Beside each sight its `alternative` with its first line. Where there is no
  line, `article_search` says why: `none`, no article of its own was found near it;
  `failed`, it could not be asked, so say it could not be looked up, never that
  there is no article; null, say nothing of an article. **An entry with
  `cluster_places` stands for a group of sights**: offer the group as one, its
  places listed in the order given, each with its first line where it has one,
  then how many more there are (`cluster_more`); mark none as your pick, and ask
  which interest them (D-78a). **Suggest time there too**, where its first ranks
  hold one, in the order ranked: `cluster_area` has its `settlement`, `from_km` to
  `to_km`, its `sights` and how far off it is (`offset_m`): «Millbrook's old town
  holds 23 named sights close together, km 41.2–42.0: would you like time there,
  say an hour, or any of these?» The minutes are always asked, yours said as a
  suggestion, and it is in the plan only on their yes (D-83). Read the request's `preferences` first: they
  are easy to lose in a long run. Then ask what to leave out and what to add.
- **As in step 4**: each `readings` entry with `rider_stop: true` and each stop
  of the day in `stop_without_minutes` asked, each `reading: rest_at_stop` told.
- **Each day whose `spare_time_outcome` is `ask`** (D-68): it has at least one
  buffer of room before its deadline; its entry, with the room and the
  `windows`, is `query-stages --variant <id> --day <n>`'s `variant.spare_time`.
  Ask *whether* to fill it and with how many minutes, with a proposal: the
  ranked places in the entry's labelled `windows`, the one the day ends in
  first, or time in a dense area (its `cluster_area.ref` as the draft's `place`),
  in a draft at the rider's minutes where their words give them, else a
  length you state as yours, priced by `fit-stops <draft> --run <run>`
  (`stop-fit`): quote its `spare_time`, the day placed with them (`adds_min`
  under `cost_min`: a break taken in, or a stop the day held). Say each place's
  cost and that none is researched yet; where the time finally goes is step 5c's
  proposal. `suggest` is not asked about; the report says what that room could
  go to. `none` has no room, the limit checks speaking of the overrun.
  **`no_deadline` is not no room**: the rider stated no finish or duration for
  that day, so its room is unknown. Ask the day's time frame (D-105) as a
  question of its own, never the tail of another: give the day's `day_end_time`
  (its buffer included) as a starting figure, and say what an answer changes:
  «Day 1 ends about 15:03 as planned, buffer included. A later finish of yours
  gives room for more stops; without one I leave the day as it is.» Never record
  the starting figure as the day's limit: only the rider's own finish goes into
  `day_terms`. Never say the day has no time to fill. An entry's `agreed` is
  time already given: never ask for those minutes again. `deadline_source` says
  whose deadline it is (`day` or `trip`). `stages_stale` on `fit-stops` or
  `adjust-variant` means the figures are an older request's: `apply-change` with
  `{}` first. Where the rider deferred it and their words name stops and minutes
  ("many small stops, 5 min each"), do not ask: fill it now, before research
  (D-68) — the ranked places, knowing what the prefetch found, in a draft at
  their minutes, priced as above; propose the first `fit_count` as request lines
  quoting their words, no `spare_time_taken` entry.
- **Each day whose `issues` carry `finish_after_dusk`** (info): tell it as
  D-75's hint from its figures, asking nothing. What the rider says about
  daylight goes to `notes` in their words, never a `limits` field.
- **Each day whose `issues` carry `day_end_after_dusk`** (info): the riding
  ends in light, the evening after it does not. Ask, from its figures,
  whether the evening stays as it is (D-107).
- **The services at a night's area** — the evening's food, anything for the
  night — are researched only where the rider asks; otherwise tell the area's
  mapped counts (D-107).

#### The second round: the meal and the services

The first round's answers go in one draft (*Where the answers go*, below) whose
`rank_days` holds the day: the stretches between stops have moved with the
stops. Then, in the message that delegates sights research:

- **Each `readings` entry with `reading: meal_choice`** (D-88): a meal of the
  ride whose place the rider has not picked. List its `food` by name, km and
  `detour_min` (`found` the window's count), say none is researched, and ask
  where they eat. Where the window holds none, `meal_in_food_gap`: ask the
  meal's time or place from its `food_before`, `food_after` and
  `shops_in_window`. A pick is a stop line in their words («Meal at Stodoła, 30
  min»), or a `settled` entry with its `place` where the meal is their line
  already, and research takes it as `rider`. «Anything is fine» keeps the meal
  unresearched: say so.
- **A meal length the rider gave with no place** (in `stop_preferences`): a
  `meal` line at the model's meal stop at their minutes, in the same request
  version as the answers, so the plan holds their figure (D-90).
- **What services research spends on** (D-67, D-88): the ranking's `rider`
  and `sole_backup` entries, and each `readings` entry with `reading:
  supplies_gap` as its question; with neither, no services question (D-88).
- **Each `only_service_removed` in the proposal's issues** (D-89): say which
  shop, and ask whether to stop there; a yes is a request line.
- **What does not depend on research** (step 5b, D-98).

The floors are not asked in either round: `stop_time_below_effort_floor` and
`food_time_below_model` go in the message after the merge (step 5c), on the
day as both rounds left it.

Where the answers go, a round's all in one draft:

- A declined place: its OSM ref to `preferences.declined_places` in the
  `amendment`, the rider's words quoted in `stated`, never `locked_decisions`
  (D-67); `save-research-plan` refuses a plan carrying it. A declined kind: the
  words to `preferences.interests`.
- An added place: name it in the same new request version's
  `preferences.interests`, and carry it in the research plan as
  `selected_by: rider`.
- Time in a dense area: a stop line with their minutes, read with `dense_area`
  (step 3.1), the sights they picked its `places`; ranked again, those are the
  ranking's `rider` entries.
- A group's places (`cluster_places`) without time there: each one picked, a
  place past the list too, is an added place, as above, and the group's first is researched only
  where it is among them. "None of these" leaves the group out of the day's
  research plan, with a note, and declines no place. No answer: its first is
  researched.
- Every answer, including "keep it as it is" and a reason the rider gave, is
  a note (`research`).
- An answer that changes a stop line — a stop's place picked, a meal named, the
  fill's lines — is the line and its reading, or a `settled` entry, sent before
  that round's research plan.
- **A yes to an evening meal** at a night's town («2 yes» to «a day 1 evening
  meal?»): a `mandatory_stops` line in their words, in the same request version
  as the round's other answers — «Evening meal in Żmigród», quoted with your
  question and their reply — read as `kind: meal`, `settlement` the town,
  `day_part: after_ride`, `day` the day arriving there, `minutes` only where
  they gave one; no `spare_time_taken` entry. Its place is their pick from the
  town's food places the call lists, or left open.
- A day the rider wants filled: the day's `spare_time_taken` in a new request
  version — `day_terms: {"<day>": {spare_time_taken: [{minutes, stated,
  lines}]}}` with their words, no `stated` key of its own (D-68); `minutes`
  is the rider's own figure as they said it («up to 30 min» is 30), never
  the lines' sum, and left out where their yes names none («ok»);
  a later agreement on the same day is a second entry, never merged into the first
  — and carry its minutes to the exchange right after the merge (step 5c).
  "Use 30 min of the buffer" also lowers `limits.buffer_minutes` (D-74).
  

### 5. Research — §5

Two workers, `research-sights` and `research-services`, one per topic;
`save-research-plan` writes their briefs, **one topic per plan**: the sights'
after §4.1's first round, the services' after its second (procedure §5).

#### 5a. Distribute the budget before any of it is spent

Rank and prefetch before §4.1's first round, when and for which days as step 4.1
says: the ranking by a draft's `rank_days`, then

```bash
uv run gpx-to-trip prefetch-references --run <run> --day <n> --part picks
uv run gpx-to-trip prefetch-references --run <run> --day <n> --part alternatives
```

A ranking is of the selected variant's day, its span, its stops and its backups
(D-88), each day its own. It cuts and orders each topic (D-78), and the call
gives the counts and the top of each order by name; `query-ranking` has the
rest: first lines, a cluster's other sights and the pass-by list.
`prefetch-references` fetches the pages of what each topic's research reads —
the sights' first ranks and the services' triggers — outside the quota (D-80).
**Start both parts at once, each a background call of its own**: `picks` is what
the planner waits for, some seconds; `alternatives`, up to a minute or two, is
the alternatives Wikipedia has to be searched for, and gives way to `picks`
(step 4.1). After a re-rank, run both again: they fetch only what the run does
not hold yet. `save-research-plan`
fetches whatever its candidates still lack (a rider's addition at §4.1) before
writing the briefs, so no brief names a page nobody fetched. Select from the
ranking and write the distribution (`research-plan`):

```bash
uv run gpx-to-trip save-research-plan <research-plan.json> --run <run>
```

- **Take the ranking's order.** A candidate of yours out of order, cut, or
  inside a cluster another candidate stands for is a departure: its `note`
  says why, or the response warns (`research_departure_unexplained`). A plan
  with no ranking in the run is refused.
- **Past the response's top, ask the ranking**, never open it by script
  (D-94): `query-ranking --day <n> --topic <worker> --from-rank <n> --run <run>` for
  the next ranks, when a reply like "fewer ponds" frees slots;
  `query-ranking --day <n> --name <words> --run <run>` for a place the order does not
  show, which comes back with its `standing` and, if a cluster absorbed it,
  the member it is `represented_by`. `--name` and `--day` repeat in one call,
  each day under `days` with its `pass_by` list.
- **An unnamed place the rider wants** is a stop line for §3.1, never a
  candidate (`research_candidate_unsearchable`, D-78).
- **Leave `retrieval_cap` and every `retrieval_quota` out**: the budget is the
  tool's (D-36), and a stated one is kept as a visible override. The cap is
  the day's across its plans (D-64): the services' plan takes its quota from
  what the same day's sights' plan left.
- **A candidate is an OSM reference, its claims and a note** —
  `{"osm_type": "node", "osm_id": 11, "claims": ["identity"], "note": "..."}`.
  `claims` narrows the topic's list to what the day needs of that place, in
  the rider's terms from §4.1: a look from the road `identity` alone, a stop
  the rider visits every claim; left out, the topic's list. The `note` is the
  plan's record of why the place is there and does not reach the worker
  (D-79). Never retype a name or a position; the tool reads them from the pass.
- **Claims come from a fixed vocabulary** — `identity`, `access`,
  `visit_forms`, `hours`, `visit_minutes`, `water_available` (D-76); a
  candidate's are a subset of its topic's (refused otherwise). The worker
  reports the hours on the ride date; whether the rider arrives inside them is
  read by code after research. Two topics may research one place for
  different claims, never the same claim (refused).
- **The services' candidates are the ranking's triggers** (D-88). Each ranked
  service carries one: `rider`, a food or supplies place a stop line of the
  rider's took, the meal they picked among them (D-78); `sole_backup`, the one
  option of a stretch between the day's stops (`thin_stretches` names it, and
  one with `found: 0` is a stretch with nothing to research,
  `stretch_without_backups`); `spread`, the rest. Take the `rider` and
  `sole_backup` entries, and what the rider asked for at §4.1 as `selected_by:
  rider`. With none of them, the topic has no candidates — a legitimate,
  recorded outcome `save-research-plan` writes itself (`not_delegated`, D-70).
- **Read its `preferences` echo**: the rider's `interests` and
  `stop_preferences` verbatim; no tool matched them, that reading is yours.
- **A topic may list no more candidates than its quota** — each gets a turn in
  the first round, then at most the topic's `candidate_cap`, which the tool
  fills (D-77); a longer list is refused (`research_candidates_over_quota`).

#### 5b. Issue each brief once its round is answered

Delegate to `research-sights` once the sights' plan is saved, **in the
message that asks §4.1's second round**, and to `research-services` once the
services' plan is saved after it. A topic in `save-research-plan`'s
`not_delegated` already has its result in the run and gets no brief.

`save-research-plan` wrote each brief (`data.briefs`, D-79), with the rider's
candidates first and an `order` of turns the worker takes: the delegation
names the worker and its brief's path, and nothing else. **Do not compose a
brief**, add to one or quote the rider in the prompt. A new plan of the day
listing a place of a brief again replaces it, its result refused; one listing
other places adds to the day (D-71). The worker writes its result to the
brief's `output_path`, the run's inbox (`workers/inbox/`), which nothing reads
as a result until it is saved (D-17).

**While the sights worker runs, ask the second round and what does not depend on
research** (D-98): a fallback length for a visit no source may state, how the
stops are spread over the day, the choices they left open. End the turn there;
an answer that changes the request goes in before the services' plan.

#### 5c. Take each result through the boundary, then merge

```bash
uv run gpx-to-trip save-worker-result <result.json> --run <run>
uv run gpx-to-trip merge-research --run <run>
```

- **A result that returns while a question of yours is open with the rider
  waits** (D-98), whichever day it is about: save it, merge it where the next
  point lets you, and end the turn with one line that points back to the open
  question and tells no finding («Day 1's check is in; the lunch question above
  is still yours»). The finding opens your next message. With no question open,
  tell it at once.
- **One call per result**, from the inbox, as each arrives; `merge-research`
  once both topics' results are saved — over more than one day, once the day's
  are, whatever another day's workers are doing: its response names a day
  still being researched in `open` (D-109). The tool repairs what the run
  determines — a name, a kilometre, a kind, a status its sources do not
  support — and says each repair (D-96). What it refuses is yours: on a
  citation refusal fix the id or the brief — never have a worker write a
  source it did not consult, or restate a record it was handed (D-41). It
  reports `retrievals_spent` against the topic's quota (D-36).
- **Never edit a worker's file.** A repair of a refusal is a new file beside
  it, `<worker>-plan-<v>-repair-<k>.json`, saved in its place; the worker's
  file stays as it wrote it (D-96).
- `merge-research` writes `workers/merged-candidates-v<N>.json`, one candidate
  per place, from every pass's results (D-64). **Take a stop's name from
  there**, never from a worker's string: a place whose own article the prefetch
  reached is named by its title (D-41), and so is its stop.
- **What research returned per candidate** (claims; `access`, `hours` and
  `water_available` under `claims_on`, by the date they were asked for; `retrievals`, the
  failures naming it, the planned candidates no worker returned) is
  `query-research --run <run>`, narrowed with `--day`, `--name` (repeatable,
  a candidate matching any), `--ref` or `--status`; `--day <n>` keeps the places that day holds, its night's area
  included (D-107). Quote the rider's summary and the report from it, never from a
  script over the merge and the results (D-94).

What the outcome obliges (procedure §5): a topic that returned nothing makes
the days resting on it `provisional`, the reason in `uncertainties` (D-15).
Candidates reach a day by settling a break to them (step 6), and their `Source`
records reach the plan through `save-plan`, not the draft. Note what the
artifacts cannot say (`research`): why these candidates, and what the two
spends mean.

**Then one message to the rider, before step 6** (procedure §5): what research
found, a contradiction of their interests first — a visit the day cannot afford
in full asked with both forms, the reduced one and the full one, each with its
minutes from a source or from the rider and what the reduced form does not
establish (procedure §6) — and for a day they agreed to fill, its stops as
`fit-stops`' `day_view` gives them, then the riding off the route and the total
as `fit-stops` prices them (D-68), never your sum. A place the rider added at
4.1 that no stop takes comes back as a `readings` entry with `reading:
research_pick` in `fit-stops`' response (and `adjust-variant`'s): put it in the
same message with its `detour_min` and its `minutes` (null is unknown: say it is
not known, never a figure) — "Hill Manor, 12 min out and back, 30 min there;
stop?" A yes is a request line, as the fill's stops are (D-67). Phrase it so
"ok" is an answer. Their reply is a new request version with each line in
`mandatory_stops`, the reply in its `quotes`, and the lines named in that day's
`spare_time_taken.lines`, one draft with their readings, before step 6's
adjustment (D-60, D-85). The entry's `minutes` stays the rider's figure: never
rewrite it to what the stops hold. `save-plan` refuses a plan where a line the
rider said yes to is not a stop of that day, or where the entry names no line
yet (`spare_time_not_placed`); an agreement the rider gives up is that entry's
`released`, in their words (D-72). A minute they keep back stays room, recorded
in `stop_preferences` with their words. **A visit's sourced duration** goes in
the same message ("the fortress states 90 min for the tour; plan it?"); a yes is
a line with those minutes, and its reading cites the `visit_minutes` finding's
`source_ids` as `minutes_source_ids`, so the stop's `minutes_origin` is
`source`, not `rider` (D-90). **Research that weakens a pinned night** — nothing
near its area confirmed for the evening or the morning — goes in the same
message: the night stays, what was found is an uncertainty on that day and in
its overnight suggestion, and moving it is the rider's correction (step 10,
procedure §5).

**The floors go in the same message**, read from the newest proposal's days,
after both rounds and research placed the stops (procedure §5, D-14):

- **Each day whose `issues` carry `stop_time_below_effort_floor`**: put it to
  the rider in its `message`, as given, then the three choices: more time,
  other assumptions, or leaving it, a changed day recomputed (D-14a). Its
  figures are in `detail` (the day's `schedule.violations` entry; `issues`
  lists it without one). Say which of the shown stops its `break_minutes` are,
  by each stop's `kind` as D-14 splits them: `meal`, `food`, `water` and
  `resupply` are food, every other kind a break; a meal holding the day's only
  break is the one stop in both. Name them as what is counted, never as stops
  to lengthen. More time is a stop line or `break_every.minutes`; other
  assumptions are `rider.rest_minutes_per_hour` or
  `rider.rest_minutes_per_climb_step`. Leaving it is their words in
  `stop_preferences`. `break_absorbed_by_rider_stop` alone asks nothing.
- **Each day whose `issues` carry `food_time_below_model`**: tell it in its
  `message`, after a first sentence from `detail.meals`: the rider's length
  where `minutes_origin` is `rider`, the stop's name where its `kind` is not
  `meal` — and ask nothing. A shortfall of 5 min or less is no issue: never
  compare the figures yourself. An answer the rider gives anyway is a
  stop line's minutes, `meal_every` or `rider.food_minutes_per_hour`.

### 6. Adjust the selected variant — §6

The variant arrives with its stops placed (procedure §6). Read each stop's
`placement`, `search` and `detour_min` rather than recomputing them (D-86); its
`minutes_origin` says where its `minutes` came from — `rider`, `source`,
`effort` (the model's share) or `none` (ridden past at zero) (D-90); `effort` is
quoted as a share of the budget, never as advice. Quote a stop with its
detour — "Zamek 15 min (5 min detour)".
`detour_exceeds_stop_time` is a decided stop whose ride out and back is longer
than the stop: put it to the rider; their yes keeps it with the time counted.

- **Mapped hours are a lead.** `stop_place_mapped_shut_on_arrival` says the
  run's own data has the place shut when the rider arrives; settle another
  place, verify in §5, or keep it and say why.
- **Act on each entry of the response's `readings`** (D-65): a break with a
  `span` among its `alternatives`, near its mark and holding more of what the
  break needs — a `move` there, or keep it and note why.
- **Three kinds of adjustment, every one in one draft each time** — write
  `<run>/stages/adjustment-draft.json` (`stage-adjustment`): `decline` a place,
  and the break is placed again without it; `settle` a break — a place, an area,
  a researched visit — to a discovered place by its `osm_type` and `osm_id`;
  `move` a break to `at_km`, within 15 riding minutes of its mark, at its own
  minutes, the breaks after it keeping their marks. Over more than one day,
  adjust a day once its research is merged, and keep the earlier days'
  adjustments in the draft: each call applies the draft whole. It is refused
  while a saved result is not merged, or for a day whose research plan is still
  being answered (D-71): merge first. Name a break by its `break_id`
  (`d1-meal-2.00h`), as each response's `days` rows give it; `query-break
  --break <break_id>` lists what it could take with its cost, weight and hours.
  Each carries your reason.

  ```bash
  uv run gpx-to-trip adjust-variant <run>/stages/adjustment-draft.json --run <run>
  ```

  `only_service_removed` (warning, D-89) is a move or settle that took a break
  off a stretch's only shop or food place: put it to the rider before
  `save-plan`, or undo it. A settle, like a move, reaches only A-18's window
  around the break's mark (`settle_beyond_stretch`): a place further off is a
  request line with its minutes, after the rider's yes (D-60).

- **The rider's facts set how much a day holds; you fill only what they left
  unstated, say so, and offer it as theirs to change. Where the time goes within
  that is yours** (D-60). A visit settled at a break takes the break's minutes.
  Give the visit's `minutes`: one longer than its break comes back as
  `visit_exceeds_break` with the extra minutes — ask the rider. Approved, it is
  a request line with its minutes and its reading: the minutes enter the day
  once, from the request, and the rule break beside the visit folds into it, the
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

The note (`schedule`) says which breaks became places, which stayed positions and what was
searched for there, and what was asked of the rider.

### 7. Save the plan — §9

The plan's days are the selected variant's, adjusted where you adjusted it. You
write the part no tool can calculate — per day, a judgement: the overnight area
named for the rider, why the day ends where it does, the assumptions, the
uncertainties, whether it is provisional. The area's kilometre, offset and
discovery sources are the proposal's, never retyped: give `overnight` its
`area`, `rationale` and `uncertainties`, and in `source_ids` only what research
adds (D-59). The last day takes no `overnight`. The `day-judgement` example
holds every field a judgement takes.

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
- **The draft carries no `days`, `request` or discovery and worker `sources`**:
  the days come from the run's selection and its adjustment, the request from
  the record the plan answers, and every source a day cites — its stops, their
  alternatives, the backups, its overnight area — or a worker marked
  `conflicting` from the run's registers (`sources_filled`). `title` is yours; a
  source no register holds is yours to add, or `source_ids_resolve` fails.
- **One judgement per day, in riding order, or none**, written inside the run
  as `plans/day-<n>-judgement.json`. It cannot clear a day the variant marked
  provisional: an unresolved line is the reason, and it stays named.
- **`boundary_reason`** for every day more than a kilometre from the preferred
  distance, short or long, the last included — the climbing that pays for a
  short day, the overnight area a long one had to reach, the route's end.
  `off_preferred_days_give_a_reason` warns on one without it.
- **`verification_tasks` are items, each with its `day` and the `stop` it is
  about** by its name in the day's plan, or none for the trip or the day as a
  whole; `checklist_stop_unknown` refuses a stop the day does not hold. The
  report orders them and writes the stop's arrival beside each, so an item's
  `text` names no time or distance the schedule holds, nor does an open question
  or an uncertainty: name the stop or the limit («before your finish limit», not
  the latest end time). Each item is something to do: no item only lists a sight,
  which is one of its stop's `places` (step 3.1). A day's assumption goes in its day's judgement, never in
  the plan's own as well. A revised plan's draft is written again whole, not
  appended to.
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
again. A check that cannot pass without changing one of the rider's
constraints is not fixed: put the conflict to the rider (procedure §8). A
plan that still fails is a partial result naming its gaps, reported as one
(step 10). A plan on a split the rider kept over a hard limit
(`over_limit_accepted`, step 4) fails `hard_limits_respected` by design: do
not revise it back, go on to step 9, whose report opens by naming each day and
limit it breaks. Exit `1` means the call itself failed. With `--run` the verdict is
recorded against that plan version (D-66). Never relax a hard limit or edit a
check to get to `0` (R-02).

- **`worker_findings_reach_the_plan`** unverifiable in a run that did research
  means the results were not where it looked (D-28).
- **`research_answered`** fails: a topic still owed (each worker's newest
  brief of its day) has no saved result that researched it. Run the worker and save its result;
  a result with no finding and no retrieval spent answers nothing, so never write one in the
  worker's place, nor a placeholder claim (D-71). Where the worker cannot be run, or
  failed again, offer the rider both in one message: the research run again, now or in
  another session, or the plan without it, saved as a partial result naming the topic.
  Never put it that the research must run before they can have a plan. It warns with
  `never_researched`: a day
  with stops has no research plan. Plan and answer that day's research; where the
  rider declined it, say so in the report (D-109).
- **`searched_categories_answered`**: a category's query failed in the plan's
  pass. It is unknown along the route: ask it again with
  `find-places-along-route` and plan from that pass, or name the unknown in
  the report (D-28, D-84).
- **`claims_verified_or_leads`**: carry a lead *as* a lead, with its
  verification task; never delete the stop or promote the lead (D-29).

Note the outcome (`validation`).

### 8.1 Review the trip as a whole — §7

Run beside step 8, on the same call (D-108). Its `days` give, per day, the load
against the day's own start and limits, the rider's lines it keeps and those
placed on it that no stop keeps (`lines_on_no_day` holds the rest), its
stops by kind with their minutes, and where it ends. They are code's: judge
from them, never recompute one. Judge the days as a sequence: whether the
effort is spread across the trip and not only within each day; whether the
rider's stops and interests are spread or crowded into one day; whether the
last day arrives somewhere or is what remained; whether the plan answers
what was asked. On one day the judgement is short: what was asked, and
whether the ride ends in an arrival. Where nothing needs changing, say so. A
change you find (another split, a stop on another day) is proposed to the
rider with what it gains and costs, never applied; their yes is a correction
(step 10). A pinned night is not moved, a limit is not revisited.

Tell the rider the plan, the checks' outcome and the judgement in one message,
each day's end in a sentence as step 4 says it (at `day_end_time`, the buffer
named once, a visit after the ride named as such, D-39). The judgement is
recorded in the report's prose (step 9).

### 9. Export and report — §9

```bash
uv run gpx-to-trip export-days <track.gpx> --run <run>
uv run gpx-to-trip save-report --prose <run>/report/report-prose.json --run <run>
```

`export-days` takes the days' boundaries from the run's current plan version
(D-93). Exported distances differ slightly from those requested (D-07).

`save-report` writes `report/report-v<N>.md` whole from the saved plan: the
experimental-use notice; per day §7's figures, its terms (start, limits,
finish, buffer), the longest stretch with no shop and with no food, and its
timeline (whose stop each is, arrivals buffer-free, the day's end once, sun
times, the provenance legend); each researched stop's verdict, hours, access
and what its research was done for (D-109), with what was found on each of its
`places`; the checklist from
`verification_tasks`; the assumptions, open questions and uncertainties; the
backups; what was not searched; the source register; the metadata (the plan
version, a revision's changed days); and a map and height profile of the trip
and of each day in `report/report-v<N>/`, embedded (`maps`). **None of it is
yours to retype, reword or recompute** (D-13): a wrong figure is a plan to
correct and save again, then `save-report` again. `report-v<N>.html` beside it
is the same report as a web page: name both to the rider, read neither (D-16).

**Your part is the prose no document holds**, written before `save-report` to
`<run>/report/report-prose.json` for the newest plan version (`report-prose`):
`intro`, the trip in two or three lines; `decisions`, a list, each item one
choice that shaped the plan and why in about 60 words, a conflict a correction
left included, and each wish of the rider's the plan holds only as an assumption
named as not served (a stop after each climb, read as the model's rest per climb
and no stop of its own); `judgement`, step 8.1's; `left_out`, what was
considered and left out, a line each. Write plain text: paragraphs, line breaks
and `- ` or `1.` lists are kept, other markup is taken out
(`report_prose_unmarked`). Each is optional and capped: one over its cap is
refused, naming it, and you shorten it.

**You write the prose before the report exists, so you do not see what it
shows: everything above.** The prose says why, never what. Name a term or a
stop, not its figure («your day-3 finish limit», not «14:00»; «the meal you
asked for at the lake», not «30 min»). Carry over no table's rows (the
stops with their times, owners or verdicts, the hours, the sources), and
repeat no check or warning the checklist holds (a holiday, the forecast). What is yours: the places of the
trip named, how the stops and the effort spread over the days, an
assessment of what the figures show (the hardest day, a thin buffer, food
under the model), and the finding that was the reason for a decision or for
leaving something out. A
check before riding or an assumption the plan lacks goes into the plan's
draft and `save-plan`, not into the prose. The report file is never edited:
a change is new prose or a new plan, then `save-report` again.

Weather is not checked (procedure § V1 boundaries): the plan's verification
tasks carry "check the forecast for <date>".

### 10. Ask the rider, then close the run — §10

**Ask the rider whether they accept the plan before closing.** A change they ask
for is §10 inside this run: a request change is one `apply-change`, then
`adjust-variant` where the run holds an adjustment, and a new plan version,
validated, exported (`export-days`) and reported again, its prose written again
for it (`save-report` refuses prose for another version); the previous version stays. Tell the rider
what changed, what was kept as it was, and what the change exposed (D-95). Over
more than one day, the proposal's `reach` says it, compared with the previous
proposal: each field changed and the days it reaches, the days that differ and
those kept (D-103); say "day 2 changed, days 1 and 3 as they were" from it,
never from your own reading. A `day_changed_outside_reach` is a day that moved
though no change of the request reaches it: tell the rider what changed on it.
An `outline_again` (the count or the track changed) is the outline, pinned
again. A new floor issue goes to the rider as step 5c says. Against the last
saved plan's stops (D-89), a `planned_stop_minutes_changed` stops the call
before the selection and is asked — which minutes their stop keeps — and the
question ends the turn; a `planned_day_changed` is told, a place the plan held
and the variant does not among its lines. A change the rider has just stated is
not asked back. A rider who wants a told place back says so: their line, or a
`settle` on the break whose window holds it. Close only on their acceptance of
the last saved plan, or as `abandoned` saying where it stopped (procedure §
Working notes). A plan saved and reported with its gaps stated — a check it
could not pass, a conflict left to the rider — is a partial result (procedure §
Completion): present it as one, and close it `complete` on their acceptance; a
run stopped before any plan is `abandoned`. An «ok» or «close» given before that
`save-plan` does not cover it: present the saved plan, its days as `save-plan`'s
`day_view`, each day's end as step 8.1 says, and wait (D-98).

First keep the session's dialogue in the run, then close, in two calls:

```bash
uv run python scripts/runtime/export_dialogue.py <run>
uv run gpx-to-trip close-run --run <run> --status complete
```

The export writes `dialogue.jsonl` into the run (D-97). Exit `1` means it
could not export: say so in a note, and close all the same. Before an
`abandoned` close run the export too.

`complete` is refused (`required_calls_missing`) while a required command has
no successful call in the event log, and (`export_of_another_plan`) while the
newest export is not of the newest plan: call `export-days` again, then close.

After closing, every call naming the run is refused (`run_closed`), reads
included, so make the last note before this call rather than after it.

## Done when

What a closed run has to *show*; what each path holds is
docs/trip-planning/run-layout.md.

- `<run>/manifest.json` has `status: "complete"`.
- `<run>/notes.md` says why the plan looks the way it does, and what is
  unresolved.
- **No figure in the plan, or put to the rider, was typed by hand**: each came
  from a call. A script of yours may inform a judgement, never a figure.
- `<run>/plans/plan-v<N>.json` validates at exit `0`, or is a partial result
  reported as one, each check it fails named in the report (step 8).
- `<run>/workers/` holds the research plan, **one validated result per topic**,
  a not-delegated one included, and the merged candidate list.
- `<run>/report/report-v<N>.md` names the agent's prose it was written with
  (`report/report-prose-v<N>.json`).
- Anything a run taught about plan quality is a `lesson` note. It stays in the
  run until a person promotes it into docs/trip-planning/lessons.md.
- **No stop in the plan is named by a string a worker typed** (step 5c).
- **No stop claims nothing is known where something is**: every break is a
  discovered place or carries the search that found nothing.

## Report to the user

What the plan says, what it assumed, what it skipped, and the run directory.
The run directory is the deliverable — a reader who was not in the
conversation has to be able to tell from it what happened.
