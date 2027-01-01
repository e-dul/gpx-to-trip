# Specification: The request

The rider's words as a typed, versioned record, and whose each value is. The
requirements, assumptions and open questions every topic reads, and the index
of decisions, are in [index.md](index.md).

### D-24 — A request is bounded by its statement count, not by a route length

**Rule.** The discovery pass splits a category's rectangles (D-11) into requests of
at most a query budget of Overpass statements, **420** by default. A query
holds one statement per exact tag filter per rectangle (D-51), so the
rectangles a request may carry are the budget divided by the filter count.
Rectangles are filled into requests in order. A budget too small to hold one
rectangle of a category's filters is refused. There is no per-category
setting: the cap belongs to the server, so one global budget expresses it, and
it stays the server's cap on one request's size. A category is one or more tag groups
at the category's radius and segment length, and each group is split into
requests from its own filter count.

**Why.** A chunk length in kilometres was the same limit in the wrong unit
while the circles' vertex spacing followed each category's radius and the
filter count varied from one to five: a single width of 50 km spanned 18
statements for `overnight` and 560 for `rest`, a 31-fold spread under one
number nothing could justify. Worse, the width is part of the cache key
(D-20), so a run naming categories cached at different widths re-queried the
mismatched ones live; that cost one abandoned run.

420 is the largest exact request measured as circles: `rest` over 60 vertices
at seven values, in 28 s on the default endpoint in the bench. Live runs are
slower: at 420 statements `rest` answered in 104 s and timed out at 121 s
(2026-11-18), so the declared 120 s stays where it is until a driven run
reads the rectangles' live times. A slower endpoint is not covered:
`overpass-api.de` was about 12× slower on one exact query.

**Since rectangles the statement count no longer predicts the time**
(owner, 2026-12-03). An exact `around` statement cost 0.05–0.075 s from 600
to 2000 m; a rectangle's cost follows its area and what it holds:
`overnight` at 4000 m took 30.9 s in 200 statements of 5 km rectangles and
5.4 s in 100 of 10 km. On both example routes every category is one request.
A failed request fails its whole category, so more requests bound each one's
time, not what a failure loses.

Rectangles are filled in order because both fillings take the same number of
requests, so equalising saves nothing.

**Rejected.** A chunk length in kilometres, for the reasons above. Rectangles
equalised in size across requests: it would change every query's text, and
with it every cache key.

**Rests on.** D-11, D-51.

**Detail.** At 10 km a rectangle, the budget carries 600 km of `rest`'s seven
filters and 420 km of `overnight`'s ten.

**The query unit is a tag group.** A group added to a category adds its own
requests and changes no other group's query text or request boundaries, and so
strands no cache entry. What the groups find is one category's
places, deduplicated. A category's first group is named after it, any other
`<category>-<what it adds>`, and that name is what the group's evidence files
and source ids carry.

**How a pass is asked** (owner, 2027-01-01). *Exact* is the rule above. *Broad*
asks a group of the first pass (D-84) in one request per chunk: a key two or more of its filters share is asked with any value, and
each category takes its own from the answer, by the same filters. `natural`
and `highway` are never asked so, since any value returns every tree and road.
A chunk spans what the group's exact filters would allow. A broad request the
server does not finish is asked again exactly, category by category; one it
refuses is not. On two whole tracks' recorded answers broad lost no place.
*Mixed*, the default, asks the first group broadly and every other category
exactly: on three whole tracks the first group took 0.56 of exact's time so,
and the second 1.31. A category asked alone is asked exactly in any form. A
pass's row names its form, none meaning exact.

### D-42 — A request is drafted from the rider's words, and every value says whose it is

**Rule.** The request a run plans from is drafted from the rider's words
(procedure §1, *Takes*), and every value in it says whose it is. `save-request`
is the boundary that turns the draft into an input: it validates a
`RequestRecord` — the `TripRequest` plus `stated`, the rider's own words per
field, `derived` (D-69), `assumed`, why anything else was supplied, and
`open_questions` — and writes `input/request-record-v<N>.json`, one version per
correction, a revision of the one before (D-44, D-45). Only `save-request`
writes one. A value no account names is refused
(`request_field_without_provenance`), and so is an assumed value standing where
the rider gave one (`request_assumption_over_rider`); the rider's words for an
assumed value replace the assumption.

**Why.** §1 takes the rider's own words, so the request a run plans from is
normally one the agent drafted for them: a rider arrives with a track and a
sentence and does not write JSON. One version per correction keeps both the
version the rider corrected and the one it replaced. A record named from
outside the run is, for instance, another run's, or a draft nothing reviewed.

A limit the planner supplied and a limit the rider stated are the same field
in a `TripRequest`, and §1's whole instruction is not to plan around a silence
— so without the record the distinction does not exist, and "the agent did not
invent a limit" is a promise rather than a check. A decision only the rider
can make recorded as an assumption would be an invented interest, a request
the rider never made, and a supposed preference plans a trip nobody asked for.
An assumption fills a silence, so where the rider has spoken it has nothing to
fill: a stated 25 min buffer was replaced by an assumed 10 with no issue.

The track check is there to stop a failure rather than to report one. A path
that resolves to nothing fails at §2, at §3, at every day placed on it and at
the export, and the cheapest place to catch it is before the run has spent a
query or a retrieval.

Measured: runs that each started from a hand-written request file never
exercised §1 from prose, and the first human-driven attempt hit it
immediately — the skill demanded a JSON file the procedure never asked for.

A recorded run made each correction by editing the previous record, and a
sentence the correction made false had to be scrubbed by hand.

**Rejected.** Dropping a day's assumed value by itself once the rider states the
trip's: the plan would change with no one told. For now, a per-value field naming the step a value arrived at,
because nothing reads it — a report or a check that needs it can compare
versions, and the field is added when one does.

**Rests on.** R-03, D-30, D-44, D-45.

**Detail.** Each version's row names the version it supersedes, and a consumer
reads the newest through the run; a record named from outside the run is
refused (D-30's severity rule).

**Input after §1 is another version too** (procedure, *Reading
user input*). An answer that completes the request is quoted into `stated`; a
confirmed assumption moves from `assumed` to `stated`, by an amendment giving
the words alone, the value not repeated; a change is a correction. **The version is the mark of having arrived later**: a value first
present in a later version arrived after §1, and nothing else records it.

**What it refuses**, besides a field without provenance: a field recorded as
both stated and assumed; a decision only the rider can make recorded as an
assumption — `preferences` and any field of it (D-81), `rider`,
`mandatory_stops`, `locked_decisions`, `notes`; a preferred limit past its own
maximum, which is one of the two read as the other (D-03); and a `track` that
does not resolve to a readable file. Nobody having checked the track is
reported as unknown rather than passed over (D-04). The rider's own spelling
of the path is kept — §1 records what they gave — and the resolved path is
reported beside it for later calls to use.

**Where the rider gave a value** is read by the longest key naming it, against
the version before and, for a day's value, against the trip's in the same
version (D-105). An unchanged value is refused as a changed one is, since the
rider's words would be lost. A choice the rider leaves to the planner ("you
pick") is their words, so `derived`. A value they cleared may be assumed.

An assumption recorded here is **not** discharged: it has to reach the plan's
own `assumptions`, where a reader meets it (R-03, A-11, D-05). An open question
travels into the plan the same way; planning may start with gaps open and may
not close them itself.

**A correction carries the words for what it changes.** An amendment, a
`request-amendment`, — the fields a correction changes, each with its
provenance — applies it to the run's newest version and carries everything
else verbatim. The previous provenance for a changed value is dropped, and a
changed value with no words of its own in the amendment is refused
(`amend_change_unaccounted`): an old quote never covers a new value. A field
whose entries each quote the rider, a day's `spare_time_taken` (D-68), brings
its words in them and takes no key of its own. A list field's items are quoted
one by one, and an edited line names the line it replaces (D-99).

### D-53 — The categories a rider prioritises are a request field of discovery's own names

**Rule.** `TripRequest.preferences.interest_categories` (D-81) lists what the
rider prioritises, in discovery's own names: those `constants.places.CATEGORIES`
holds and two levels below it. It is a priority, not an exclusion: a category
the rider named orders the options §3.1 offers when a name is ambiguous — it
never settles a match, which procedure §3.1 leaves to the rider — and what
research spends on first (§5); one left out is still searched and still
eligible. It does not steer discovery: procedure §3 searches its first pass
beside §1, what it fetches beyond that is `extra_categories`' (D-84), and it
sends nothing that came from the rider (D-19). A name outside the vocabulary,
or one named twice, is refused by the model; an assumed value is refused by
`save-request` with the other rider-only fields (D-42). Empty is the default
and means no priority.

**Why.** `interests` is free text with no relation to the categories, so what
the rider cares about reached matching and research only through the agent
reading it, and nothing could check either. An exclusion would answer a
different question — whether a run was deliberately narrow (§6) — and would
make a category the rider did not think to name unreachable, which a priority
does not.

**Rejected.** A field in the rider's own words, which is what `interests`
already is; and a priority that also narrows discovery, which procedure §3's
order forbids.

**Rests on.** D-42, D-81, D-84.

**Detail.** The vocabulary, two levels below `constants.places.CATEGORIES`
(owner, 2026-12-03): the classes inside `attraction` (`historic`: any
`historic` tag, a castle, a palace, a church, a fort; `viewpoint`; `museum`: a
museum, gallery, zoo, aquarium or theme park), which `attraction` still covers
all of, and the minor kinds (D-84), so a rider who wants a kind first names it
here as well as in `extra_categories`. The agent maps the rider's words onto the
vocabulary — *lakes* is `natural`, *historic places* is `historic` — and the
words stay in `stated`; code holds the vocabulary and the schema publishes it
as an enum.

One predicate reads it for every ordering (`place_rules.priority_rank`): the
ranking, §3.1's options, the weight's `priority` term, each place by its
category, its class and its kind.

### D-54 — Rider facts that a tool reads are typed, and grouped

**Rule.** `TripRequest.rider` is a typed group, as `limits` is, of what the
rider says about themselves that a tool computes with. A field joins it when
**the rider states it, a tool reads it, and neither the route nor the run can
derive it**. Every field is the rider's: `save-request` refuses one recorded as
assumed. Provenance is keyed by the group, as it is for `limits`. A tool reads
the field from the run's request record rather than having the value retyped
as a flag; a flag stays as an explicit override, and the response says which
of the two it used. A tool's own settings stay out of the group.

**Why.** An assumed rider fact is a figure nobody gave, and the project's own
model is already the default. The rider's average reached a run only as prose
in `stated`, retyped into every call that needed it, so nothing could check it
and a call that forgot it planned at the wrong speed without saying so. A
field per fact at the top of the request would grow it without bound; a
free-form map of parameters would lose what a typed model buys — an unknown
key refused, the accepted fields published by `schema`, provenance per field.
A tool's own settings are the agent's choices, recorded per call in the
document's row (D-45); repeating them here would give one value two homes.

**Rejected.** `custom_params`, a free-form map, for those reasons; and
mirroring every tool flag in the request, which makes it a second home for the
agent's settings.

**Rests on.** A-05a, A-12, D-14, D-45.

**Detail.** The fields. The first is `avg_speed_kmh`, the rider's own average
(A-05a); the second `rest_minutes_per_hour`, the minutes they say they stop for
each hour ridden, which replaces A-12's hourly figure; the third
`rest_minutes_per_climb_step`, which replaces its climbing figure. Either is
the breaks' alone: food is its own rate beside them (A-12). The fourth is
`food_minutes_per_hour`, the minutes of food the rider says each hour ridden
takes, which replaces A-12's fifteen (D-14): food follows the rest model, so
its rate is stateable as rest's is (owner, 2026-12-01). A meal's length is no
rider fact: with a place a stop line (D-90), with a spacing a meal rhythm
(D-81), with neither the rider's words in `stop_preferences` — as five runs
kept "a major meal ~30min" and placed it within a round or two. A record
carrying `meal_minutes` unset, as every one before 0.36.0 does, reads; a stated
one is refused.

**What stays out.** A tool's own settings — a reach budget, a core factor, a
query budget. A default the rider never states is an assumption in § 5, not
request data.

**How a tool uses it.** The reading command records the request version in its
row's `derived_from`, and the pacing says which figures were stated.

### D-62 — A preference that names no place lives in `interests`, and no tool matches it

**Rule.** A rider's preference that names no place — *point out anything worth
a look, as a reminder rather than a stop* — is `preferences.interests`, their
words in `stated`, and where it names kinds of place, `interest_categories`
too (D-53). A tool reads `interest_categories`, as an order and never a
filter: `resolve-stops` orders the options it offers by it. The free text is
the agent's to read and plan by; no tool matches it, and one shows it:
`save-research-plan` echoes `interests` and `stop_preferences` verbatim beside
the plan it saved. A `mandatory_stops` or `locked_decisions` line that names no
place comes back from `resolve-stops` unresolved, as a name nothing matched
does: the tool does not tell the two apart, and `StopCandidate` keeps its three
outcomes. No report section and no check reads whether a plan served an
interest, for now.

**Why.** An interest reached the plan and nothing read it, and a field per
kind of preference would grow the request without a tool to read it. Keeping
the free text the agent's, and the categories an order, is what D-53 already
decided for matching. An interest informs the agent's decisions and is not
dropped silently, but it may be impossible to serve on the route, so whether a
plan served it is not yet a decision a check or a report section can take.

**Rejected.** A field per kind of preference that no tool reads; matching free
text against discovered places; a check that each interest was served.

**Rests on.** D-42, D-53, D-81.

**Detail.** The agent decides what an unresolved line is — a preference moves
to `interests` in a new request version, the quote kept (D-42); a stop stays a
named unresolved constraint, which makes every day it could fall in
provisional (D-58).

**A preference field a tool reads is admitted** (D-81): `resupply_every` and
`declined_places` each have a reader, which is what this decision's reason
asked of a field.

### D-69 — A value worked out from the rider's words is derived, not stated

**Rule.** A `RequestRecord` has a third account beside `stated` and `assumed`:
`derived`, request field to the rider's words the value was worked out from
(`from_words`, each quoted) and how (`reasoning`). A key is a request field or
one level into `limits` or `rider` — `limits.max_day_duration_h` — so a value
worked out beside one the rider stated is accounted for on its own. A field is
accounted for when an account names it, or when `derived` names every one of
its subfields that carries a value. Refused: one key in `derived` and in
`stated` or `assumed` (`request_field_derived_and_quoted`). A dotted key naming
a value the request does not set warns (`request_derivation_names_no_value`).
`save-request` reports the count and the keys.

**Why.** A recorded run filed `max_day_duration_h: 8` under `stated`, with the
quote "starting around 9:00 … before train ~17:00h". The 8 is the agent's
arithmetic on two of the rider's statements: as a quote it reads as the
rider's own figure, as an assumption as the agent's guess, and D-42 had no
third place. A derived hard limit is the one a rider is most likely to want
read back, because it is the agent's reading of a constraint. Nothing
downstream reads `derived` yet — a report saying "from your words" rather than
"yours" is the reader it exists for.

**Rejected.** Dotted keys in `stated` and `assumed` too (no case yet, and a
quote covering a whole field is what both already hold); deeper nesting (no
request field has it).

**Rests on.** D-42.

**Detail.** A list field is quoted per item (D-99); a derivation or an
assumption naming one accounts for all its items.

### D-72 — A new request version keeps every lock, or names the rider's release

**Rule.** `save-request` compares the record it is given with the run's newest
request version. Every `locked_decisions` line there is either carried
verbatim or named in the new field `released`: the line, and the rider's own
words giving it up (`LockRelease`). A lock that is neither is refused, and
nothing is written (`request_lock_dropped`). So is a line both released and
still locked (`request_lock_released_and_kept`). A release that names no lock
of the previous version warns (`request_release_names_no_lock`). Lines compare
verbatim, so a reworded lock counts as a dropped one plus a new one, and the
release of the old wording is what shows that. The response names the version
the locks were checked against (`locks_checked_against`).

**Why.** R-06 had no check. Without it, a correction that relaxes a decision
the rider accepted reads exactly like one that keeps it.

**Rejected.** A check in `validate-plan`, because the plan copies one request
version and cannot see the one before it. A warning, because it exits 0, so a
dropped lock would still reach a plan. A lock matched by meaning, which would
be a paraphrase passing for the rider's decision.

**Rests on.** R-06, D-42.

**Detail.**

- **A lock on a stop line is that line** (owner, 2026-11-22): the rider's
  "exactly lock that" of a proposed stop is a `locked_decisions` line
  identical to its `mandatory_stops` line. It locks that stop, which
  `resolve-stops` reads once, from `mandatory_stops`: a reading of the lock in
  a readings draft is dropped (D-96), and a stored candidate reading it is
  refused (`stop_lock_read_twice`).
- A version that edits or drops the stop line while the lock stays is refused
  (`request_locked_stop_edited`): changing it needs the release, and the new
  line is locked again only on the rider's word.
- A locked line naming a place no stop line holds is read as a stop; a stop
  line with no minutes takes the length D-90 gives it, and D-85's lock case
  keeps a folded mark's minutes instead.

### D-74 — A finish the rider gives is a clock time, not a duration

**Rule.** `DailyLimits` holds `preferred_finish_time` and `max_finish_time`: the
clock time the rider's **whole** day ends by — riding, breaks, the buffer and
the time off the bike at either end (D-39). `max_day_duration_h` keeps its own
meaning, the hours of the riding day (D-39), and is not worked out from a
start and a finish. `day.load.check_finish` compares the whole day from the
day's start with the clock time — `max_finish_exceeded` an error,
`preferred_finish_exceeded` a warning — in each day's schedule and in
`validate-plan`'s `hard_limits_respected`. A finish at or before the start is
the next day's. A margin the rider keeps before a fixed point is their buffer,
`buffer_minutes`: the deadline is the fixed point, less only real time after
the ride (the ride to the station), and is never lowered by the margin, nor
offered lowered. The planner's own buffer goes in the same field, `assumed`.

**Why.** Route 2's run derived `max_day_duration_h` 6.67 from "finish 15:00"
and a riding start of 08:20, the riding day D-39 bounds, while D-68 read the
same figure from the day's start, 08:00: one field, two starts, and the room
before the train reported 20 minutes short (28 against 48), which turned `ask`
into `suggest`. A soft finish had no field at all and lived in `notes`.

An overrun is quoted past the limit so a day seconds past 16:40 never reads
"ends at 16:40, after 16:40". Six recorded plans were rechecked 1.7–14.4 min
short of their own day, and a day ending 16:47 passed a 16:15 maximum with its
buffer removed.

A run spent the rider's buffer through `--buffer-h 0.1667`, its 10 min turned
into hours by hand; a proposal without the flag went back to 45 min and said
nothing.

The margin reading is settled (owner, 2026-12-11: «when I set buffer 20min it
should set buffer to 20min, hard deadline 17:00 with 20min buffer gives
16:40»), and an offer the rider accepts counts the margin twice. A run derived
16:40 from the margin and kept it again as a 20 min buffer, the day ending
16:35 with its buffer, 45 min before the train against the rider's 20
(2026-12-09); a smoke run lowered 16:40 to 16:20 at the planner's own offer,
«the plan doesn't change either way», the 20 min buffer kept (2026-12-11). In a
planner trial on that rule, one reply of three recorded 16:40 and 20, then
asked «If you instead mean "leave Świdnica by 16:20 …", the deadline would move
earlier» (2026-12-11).

**Rejected.** A flag of the proposal's for the planner's own buffer: a second
place for one figure, which a later call that leaves it out loses. Amending
D-68 to count from the riding start — an after-ride
walk would then stop counting against a train it can miss; a duration worked
out by the agent, which is the arithmetic that was wrong. The deadline lowered
by the margin with a buffer of 0, the rider's buffer not where they said it (a
rider model answered «Buffer 0 is wrong»). Refined later if a case needs it
(owner, 2026-11-16).

**Rests on.** D-39, D-69, D-86.

**Detail.**

- **Examples**: "Finish 15:00 at latest" is `max_finish_time: "15:00"` under
  `stated`; "train at 17:00" is a finish the agent works out, under `derived`
  (D-69).
- **The check reads the whole day** (owner, 2026-11-22). The stops' detours
  count as riding (D-86). A missing buffer is not zero: past a hard time limit
  without it the day fails, and inside one the limit is unverifiable, a warning
  worded as one and never as a limit respected. A preferred finish is read the
  same way (`preferred_finish_unverifiable`, a warning): past it without the
  buffer the preference is exceeded, inside it the preference is unknown and
  never met (owner, 2026-11-30).
- **An overrun is quoted past the limit**: the day's end rounded up to the
  minute, with the overrun in whole minutes. Every clock time a day's
  schedule writes, a stop's arrival included, is rounded up the same way, so
  no field reads inside a finish its check says the day misses (owner,
  2026-12-23: 12-23's day 1 had `finish_time` 17:00 beside «ending 17:01
  against 17:00»), nor an after-ride stop before the riding ends (a walk
  «arrives 14:28» after «Riding ends 14:29», the same day's run). A finish miss is one
  `no_variant_meets_hard_limits` names as the closest, measured in hours from
  the day's start against the finish's window.
- **A buffer lives in the request** (owner, 2026-12-30), whoever's it is:
  `limits.buffer_minutes`, or a day's own in its `day_terms` entry (D-105). The
  rider's is quoted, a stated 0 a known zero; the planner's is `assumed`, with
  its reason, and never replaces the rider's (D-42). A day's own comes first,
  then the trip's, then the project's default. The proposal's pacing says whose
  the trip's is, `request`, `assumed` or `default`, and names each day whose
  own is assumed (`assumed_buffer_days`); a run from before reads its `flag`
  (D-48). A buffer bounds no day, so a request holding only one still warns
  that it states no limit. "Use 30 min of the buffer for stops" is one request
  version: the buffer lowered and a `spare_time_taken` entry on the day (D-68).
- **A margin the rider keeps before a fixed point is their buffer** (owner,
  2026-12-11), never put to them as a question on lowering the deadline:
  "Train at 17:00, with 20 min buffer" is `max_finish_time` 17:00 and
  `buffer_minutes` 20; the day's end with its buffer is then by 16:40.
- **The deadline `spare_time` reads** (D-68): the nearest of the preferred
  finish, the maximum finish and the duration limit.
- **The split and the fewest days** read day 1's start against
  `max_finish_time`, as an estimate; each day's own start is what its schedule
  checks.

### D-81 — The rider's preferences are one submodel, each field saying who reads it

**Rule.** `TripRequest.preferences: RiderPreferences`, beside `limits` and
`rider`. Its rule: the rider states it, and it shapes what the plan offers
rather than what the rider can ride (`limits`) or how they ride (`rider`,
D-54). Every field is the rider's: `save-request` refuses any of them assumed
(`request_decision_assumed`). **The three rhythms**: `break_every`,
`meal_every` and `resupply_every` are one shape, `StopRhythm {every, minutes,
prefer}` — the spacing, the length of each stop, and the categories it should
settle on. A rhythm's spacing is a `RouteInterval`, `km` or `minutes`, exactly
one: the unit the rider used, since the runs said both. A meal rhythm is read
as a break rhythm is (owner, 2026-12-01: meal and rest follow one handling, not
rules of their own). A provenance key may reach one level into `limits`,
`rider` or `preferences`, in `stated` and `assumed` as in `derived` (D-69).

**Why.** Three top-level fields read by different steps, two more that
research needed, and nothing saying which a tool reads. `resupply_every` was
the rider's "resupply about every 30 min" landing in `stop_preferences`, which
nothing reads; a decline lived in `interests` (D-67's experiment), which no
tool could enforce. A meal rhythm spaces the meals and leaves the food
owed as it is: "lunch every three hours" asks for fewer, longer meals, not
less food. A resupply rhythm's length is no stop at all because a stop is time
the rider did not assign and a shop stop's length is neither a break's nor the
effort budget's.

**Rejected.** The new fields at the top level (the request grows a field per
need with no grouping saying whose it is); `resupply_every` as one figure in
km (a rider in minutes would have the agent convert it, a figure nobody gave);
a declined place by name (a name matches several objects; the ref is what a
plan's candidate is).

**Rests on.** A-12, D-54, D-69.

**Detail.**

| Field | Read by |
| --- | --- |
| `interests` | the agent (D-62); echoed by `save-research-plan` |
| `interest_categories` | `resolve-stops`, `propose-stages`, `rank-candidates` (D-53) |
| `stop_preferences` | the agent; echoed by `save-research-plan` |
| `declined_places` | `save-research-plan`, which refuses a plan carrying one; stop placement, which never takes one; `resolve-stops` and `validate-plan`, which refuse one (D-67) |
| `resupply_every` | `query-places --stretches`, and whether `propose-stages` reads a supplies gap (D-88); with `minutes`, stop placement |
| `break_every` | stop placement, in place of the effort model's marks |
| `meal_every` | stop placement, in place of the effort model's meal marks |

`declined_places` holds OpenStreetMap refs (`way/123`), each once, read by the
agent from the rider's words, which stay in `stated`. A reader turns minutes
into a distance where it needs one and says at what speed.

A meal rhythm is read as a break rhythm is: its spacing, into the final hour,
no stop in the middle of a short day, its minutes each meal's (D-85). What an
unstated length means is the field's: a break rhythm's is the effort budget's
share, a meal rhythm's a share of the day's food (A-12); a resupply rhythm's is
no stop at all, the shops listed as backups between the plan's stops.

A provenance key, `"preferences.interests": "castles would be nice"`, keeps
each preference its own quote, and an amendment drops only the changed one's.
A day's own value is keyed by its path, `"day_terms.2.start_time": "start day 2
at 10:00"`, or by a day whole, `day_terms.2` (D-105).

### D-95 — What a correction changed is the agent's to state

**Rule.** Owner, 2026-11-22. After a correction the agent states what
changed and why, what was preserved and the conflict that remains (procedure
§10, R-06), to the rider. The report states no list of changes: the conflict
that remains is among its decisions and trade-offs, and its header names the
days the revision changed (D-16). No code compares two plan versions, so whether that statement is complete is judgement. What code says
about a single change as it is made (D-72, D-89) is the agent's evidence for
it.

**Why.** A comparison worth reading tells a decision from its effects, which a
list of changed figures does not, and the agent is the one that knows which
change the rider asked for.

**Rejected.** For this version, a list of changed stops in the report from
code, and a full comparison of two plans.

**Rests on.** R-06.

**Detail.** Amended 2026-12-19 (owner): until then the agent's statement was
also a section of the new version's report. It serves a comparison of plan
versions, not a plan read on its own, so the report keeps only the conflict
and the days changed.

### D-98 — The rider's turn comes before what it decides

**Rule.** Six rules, each the planner's judgement, with one test on the record
afterwards. The last saved plan is accepted before the close. A rider's
question about a proposal ends the turn. An open choice is offered, not taken.
What does not depend on research is asked while sights research runs. A result
that returns while a question is open waits for the answer. An answer that
changes a stop is a request version before the close, and an unclear one is
asked about rather than read one way.

**Why.** In three recorded runs a run was closed on a version the rider had
not seen («why run was closed with changes I didn't approve?»), a challenge
was answered and built past in one turn, an open «something interesting
close» was filled by the planner and clustered the stops, a research round
was spent afterwards on a tour length research had not found, and «keep fort,
otherise plan is ok» was taken as 18 minutes where the request said 10. Only
the first is checkable, and only after the run: no tool can read whether a
message accepts a plan, and a gate on the turn was wrong in a headless trial
whose transcript the export could not yet read (2026-11-24). The test on the
record found the first rule broken in 2 of 3 smoke runs against a rider model
(2026-11-27): asked «reply ok and I'll finish the plan», the rider accepted,
and the planner saved, exported and closed with no rider turn on the saved
plan. Building the plan from an accepted proposal can change its stops, which
is how the first run closed on a version the rider had not seen; so an early
word covers nothing, rather than covering a plan that matches what was shown,
which no record can check (owner, 2026-11-27).

**Rests on.** D-42, D-97.

**Detail.**

- **The last saved plan is accepted before the close.** The close is the
  planner's, on the rider's acceptance; `abandoned` needs no turn, and the
  rider's word to close is itself the turn. An acceptance or a word to close
  given before the last save covers nothing saved after it: the saved plan is
  presented and the rider's next turn awaited. Afterwards a grader reads the
  run's dialogue (D-97): a rider row must follow the run's last successful
  `save-plan` (`scripts/testing/grade_run.py`, `rider_turn_after_last_save`).
  It gates nothing. It is necessary and not sufficient: any turn passes it, and
  whether the turn accepts the plan is judgement.
- **A rider's question about a proposal ends the turn.** It is answered, and
  nothing is saved, chosen or built on it until they reply.
- **An open choice is offered, not taken.** A pick the rider left open, or one
  the rider will see, is put to them with the options before it is saved.
- **What does not depend on research is asked while sights research runs**,
  with §4.1's second round: a fallback length for a visit no source may state,
  how the stops are spread over the day, the choices the rider left open.
- **A result that returns while a question is open waits** (owner, 2026-12-30,
  for another day's; 2026-12-31, for any): it is saved, and merged where its
  day allows, and its finding opens the planner's next message. The turn ends
  with one line that points back to the open question and tells no finding:
  Claude Code accepts no turn without a message, and asked for one in two of
  three smoke runs (2026-12-31) whose planner had stayed silent, a turn lost
  each time. In a recorded run (2026-12-30) all four results that came back to
  an open question were each told in a message of their own. The cost is a
  finding that matters told one answer later. With nothing open it is told at
  once. Nothing checks it.
- **An answer that changes a stop is a request version before the close**, and
  an unclear one is asked about rather than read one way.

### D-99 — Each list item keeps its own quotes, and an edit names the line it replaces

**Rule.** A list field — `mandatory_stops`, `locked_decisions`,
`preferences.stop_preferences`, `preferences.interests` — is quoted item by
item in the record's `quotes`: field to item, verbatim, to the rider's words
for it in the order they were said, a question and its reply included. A
whole-field quote in `stated` is refused (`request_list_quoted_whole`), and an
item no quote accounts for is `request_field_without_provenance`, naming it.
`--amend` carries each item still held with its quotes, and appends the
amendment's `quotes` for it. **An edited line names the line it `replaces`**,
as a release names its lock (D-72), and takes that line's quotes before its
own; a new line, an edited one or a day whose time changed needs words of its
own (`amend_change_unaccounted`). A lock is never edited: a reworded lock is a
release and a new lock.

**Why.** (Owner, 2026-11-22; widened 2026-11-23.) One string per list field
could not be read back per line, and every amendment to any line dropped the
whole quote. In three recorded runs the amendments edited an existing stop
line 10 times; run 3's meal lost «(project default 30 min)» at v3 and two of
its three options at v4. Replayed on 0.27.0, "start Day 2 at 10:00" dropped
Day 1's quote and a second lock the first lock's. A line matched by its text
alone loses every edit.

**Rejected.** A line keyed by its index (an insertion moves every key); stop
lines as objects carrying their quotes (every reader of the lines changes); a
replacement inferred from similar text (a paraphrase passing for the line).

**Rests on.** D-42, D-69, D-72.

**Detail.** The record keeps `replaces`, so a later reader follows the edit:
D-55's decided stop does. Each entry is a line new in this version in place of
one the previous version held and this one does not, each named once, or it is
refused (`request_replacement_invalid`).

### D-105 — A limit stated for a day overrides the trip's on that day

**Rule.** Every limit has the trip's value and, where the rider states one for a
day, that day's: a distance, a climb, a duration, a finish time, the buffer, as
the start time already has. A day's value is checked as any limit is, on that
day. A request with no day's value reads as before, the trip's values on every
day. A day's own values are one entry per day, keyed by its number
(`day_terms`): its start time, its limits, the spare time agreed on it (D-68).
The entry holds only what the rider stated for that day; a field it leaves
unset is the trip's, for every field present and future, and every reader
takes a day's values resolved that way, never the entry itself. A day's words
are quoted at its path (`day_terms.2.limits.max_finish_time`). A day's assumed
value never overrides a trip's value the rider gave (D-42).

**Why.** The start time was the one limit with a value per day, which is why
"start Day 2 at 10:00" works; a buffer the rider spent on one day's stops
lowered every day's, without their saying so. One rule for every limit rather
than a rule per kind. A day's value was stated against the day count of its
time: "day 2 by 19:00" over three days names other road over two.

**Rejected.** A day's statement kept as a note the planner reasons with — "by
16:00 on day 3" checked by nothing is the deadline a rider most needs checked;
overrides for the time limits only — two rules, and "day 1 at most 40 km"
shapes the outline the rider pins from (D-104).

**Rests on.** D-42, D-81.

**Detail.** A request from before the entry existed is read into it; a new one
naming the old fields is refused, so one spelling lives on. "No limit on this
day" against a trip limit has no value yet (a later version's): the rider's
value goes on every other day instead.

An assumed day's value is refused beside the rider's trip value whichever came
first, and where the two are equal, since it would hold when the rider next
changes the trip's. The day is given null, or the rider's words for it.

A request version that changes a count the previous one held reads back each
day's entry it carries, kept in the rider's words at `day_terms.<day>` or
dropped, as a lock is (D-72); one carried without new words is refused. A count
first set reads back nothing: with no count before, the day's number was the
rider's own. A split reads only the days it has, and a day's entry no split
weighed has is named, so a value does not lapse unseen.
