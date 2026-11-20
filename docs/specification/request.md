# Specification: The request

The rider's words as a typed, versioned record, and whose each value is. The
requirements, assumptions and open questions every topic reads, and the index
of decisions, are in [index.md](index.md).

### D-24 — A request is bounded by its statement count, not by a route length

`find-places-along-route` splits a category's thinned corridor into chunks of
at most `--query-budget` Overpass statements, default **420**. A query holds one
`around` per exact tag filter per vertex (D-51), so the vertices a chunk may
carry are `budget // filter_count(category)` and the route length per request is
derived from that and the category's own spacing. There is no per-category setting: the cap
belongs to the server, so one global budget expresses it.

Reason: a chunk length in kilometres is the same limit in the wrong unit. Vertex
spacing is already derived per category from its radius (`vertex_spacing_for`),
and the filter count varies from one to five, so a single width of 50 km spanned
18 statements for `overnight` and 560 for `rest` — a 31-fold spread under one
number nothing could justify. Worse, the width is part of the cache key (D-20),
so a run naming categories cached at different widths re-queried the mismatched
ones live; that cost one abandoned run.

420 is the largest exact request measured: `rest` over 60 vertices at seven
values, in 28 s on the default endpoint, a quarter of the declared timeout. It
replaced 304, which was counted in regex statements; the regex, not the radius,
was what made per-statement cost vary tenfold (docs/plan/future.md
§ *Query cost*). An exact statement cost 0.05–0.075 s from 600 to 2000 m, so the
statement count is now a fair predictor. A slower endpoint is not covered:
`overpass-api.de` was about 12× slower on one exact query.

Chunks are filled in order rather than equalised in size. Both take
`ceil((n - 1) / (max_vertices - 1))` requests, so equalising saves nothing and
would change every query's text — and with it every cache key.

A budget too small to hold two vertices of a category's filters is refused
rather than quietly sending a single circle, which is not a corridor.

**The query unit is a tag group** (amended 2026-11-18, slice 8b decision 6). A
category is one or more `places.TagGroup`s at the category's radius and
spacing, and each group is chunked from its own filter count
(`overpass.group_queries`), so `filter_count` above is the group's. A group
added to a category adds its own requests and changes no other group's query
text or chunk boundaries, and so strands no cache entry; what the groups find
is one category's places, merged by `survey.dedupe`. A category's first group
is named after it, any other `<category>-<what it adds>`, and that name is what
the group's evidence files and source ids carry. Every category existing at the
amendment is one group with its filters as before, so its queries are
byte-identical and no entry was stranded.

### D-42 — A request is drafted from the rider's words, and every value says whose it is

§1 takes the rider's own words (procedure §1, *Takes*), so the request a run
plans from is normally one the agent drafted for them: a rider arrives with a
track and a sentence and does not write JSON. `save-request` is the boundary
that turns the draft into an input. It validates a `RequestRecord` — the
`TripRequest` plus `stated`, the rider's own words per field, `derived` (D-69),
`assumed`, why anything else was supplied, and `open_questions` — and writes
`input/request-record-v<N>.json`, one version per correction so the version the
rider corrected and the one it replaced both survive. Each is a revision with a
manifest row naming the version it supersedes (D-44, D-45), and a consumer
reads the newest through the run. Only `save-request` writes one, so a record
named from outside the run — another run's, or a draft nothing reviewed — is
refused (`request` in `runs.TOOL_WRITTEN_ROLES`, D-30's severity rule).

**Input after §1 is another version too** (procedure, *Reading user input*). An
answer that completes the request is quoted into `stated`; a confirmed
assumption moves from `assumed` to `stated`; a change is a correction. **The
version is the mark of having arrived later**: a value first present in a
later version arrived after §1, and nothing else records it. Rejected for now:
a per-value field naming the step a value arrived at, because nothing reads
it — a report or a check that needs it can compare versions, and the field is
added when one does.

**What it refuses, and why that is the point.** A request field carrying a
value that neither `stated`, `derived` nor `assumed` accounts for
(`request_field_without_provenance`). A limit the planner supplied and a limit
the rider stated are the same field in a `TripRequest`, and §1's whole
instruction is not to plan around a silence — so without the record the
distinction does not exist, and "the agent did not invent a limit" is a promise
rather than a check. Also refused: a field recorded as both stated and assumed;
a decision only the rider can make recorded as an assumption — `preferences`
and any field of it (D-81), `rider`, `mandatory_stops`, `locked_decisions`,
`notes`, because an
invented interest is a request the rider never made and a supposed preference
plans a trip nobody asked for; a preferred limit past its own maximum, which
is one of the two read as the other (D-03); and a `track` that does not resolve
to a readable file.

The track check is there to stop a failure rather than to report one. A path
that resolves to nothing fails at §2, at §3, at every day placed on it and at
the export, and the cheapest place to catch it is before the run has spent a
query or a retrieval. Whether it resolves is decided by the command line and
passed in, so `request` stays off the filesystem; nobody having checked is
reported as unknown rather than passed over (D-04). The rider's own spelling of
the path is kept — §1 records what they gave — and the resolved path is
reported beside it for later calls to use.

An assumption recorded here is **not** discharged: it has to reach the plan's
own `assumptions`, where a reader meets it (R-03, A-11, D-05). An open question
travels into the plan the same way; planning may start with gaps open and may
not close them itself.

Reason, measured: six slices each ran from `example/request.single-day.json`,
so no run ever exercised §1 from prose, and the first human-driven attempt hit
it immediately — the skill demanded a JSON file the procedure never asked for.
The runtime sketch had predicted exactly this gap and carried `read-request`
as *not built*, with the verdict "§1 cannot start from prose".
This is that step, under the name the rest of the boundary tools use.

**Amended 2026-11-17 (package 0.6.0): a correction carries the words for what
it changes.** `save-request --amend` takes a `request-amendment` — the fields a
correction changes, each with its provenance — applies it to the run's newest
version and carries everything else verbatim. The previous provenance for a
changed value is dropped, and a changed value with no words of its own in the
amendment is refused (`amend_change_unaccounted`): an old quote never covers a
new value. Reason: slice 7e's run 2 made each correction by editing the
previous record, and a sentence the correction made false had to be scrubbed
by hand.

### D-53 — The categories a rider prioritises are a request field of discovery's own names

`TripRequest.preferences.interest_categories` (D-81) lists the place categories the rider
prioritises, as `places.CATEGORIES` names them. The agent maps the rider's
words onto the vocabulary — *lakes* is `natural` — and the words stay in
`stated`; code holds the vocabulary and the schema publishes it as an enum. A
name outside it, or one named twice, is refused by the model; an assumed value
is refused by `save-request` with the other rider-only fields (D-42). Empty is
the default and means no priority.

**A priority, not an exclusion.** A category the rider named orders the options
§3.1 offers when a name is ambiguous — it never settles a match, which
procedure §3.1 leaves to the rider — and what research spends on first (§5);
one left out is still searched and still eligible. **It does not steer discovery**:
procedure §3 searches its first pass beside §1, what it fetches beyond that is
`extra_categories`' (amended 2026-11-18, D-84), and it sends nothing that came
from the rider (D-19).

Reason: `interests` is free text with no relation to the categories, so what
the rider cares about reached matching and research only through the agent
reading it, and nothing could check either. An exclusion would answer a
different question — whether a run was deliberately narrow (§6) — and would
make a category the rider did not think to name unreachable, which a priority
does not.

Rejected: a field in the rider's own words, which is what `interests` already
is; and a priority that also narrows discovery, which procedure §3's order
forbids.

### D-54 — Rider facts that a tool reads are typed, and grouped

`TripRequest.rider` is a typed group, as `limits` is, of what the rider says
about themselves that a tool computes with. A field joins it when **the rider
states it, a tool reads it, and neither the route nor the run can derive it**.
The first is `avg_speed_kmh`, the rider's own average (A-05a); the second
`rest_minutes_per_hour`, the minutes they say they stop for each hour ridden,
which replaces A-12's hourly figure (slice 7e task 11); the third
`rest_minutes_per_climb_step`, which replaces its climbing figure (slice 8d
decision 1). Either is the breaks' alone: the meal sits beside them (A-12). The
fourth is `meal_minutes`, a meal's length stated with no place ("a major meal
~30min"), which replaces A-12's 30 for the effort model's meal (amended
2026-11-20, 0.16.0, slice 8d closing run 1; a meal at a named place stays a
stop line, decision 1). Every field is
the rider's: `save-request` refuses one recorded as assumed, because an assumed
rider fact is a figure nobody gave and the project's own model is already the
default. Provenance is keyed by the group, as it is for `limits`.

**What stays out.** A tool's own settings — a reach budget, a core factor, a
query budget — are the agent's choices, recorded per call in the manifest
(D-45); repeating them here would give one value two homes. A default the
rider never states is an assumption in § 5, not request data.

**How a tool uses it.** It reads the field from the run's request record
rather than having the value retyped as a flag; a flag stays as an explicit
override, and the response says which of the two it used. `propose-stages` reads
it through `pacing.trip_pacing` and records the request version in its row's
`derived_from`; the day's `assumptions.pacing` says which figures were stated.

Reason: the rider's average reached a run only as prose in `stated`, retyped
into every call that needed it, so nothing could check it and a call that
forgot it planned at the wrong speed without saying so. A field per fact at
the top of the request would grow it without bound; a free-form map of
parameters would lose what a typed model buys — an unknown key refused, the
accepted fields published by `schema`, provenance per field.

Rejected: `custom_params`, a free-form map, for those reasons; and mirroring
every tool flag in the request, which makes it a second home for the agent's
settings.

### D-62 — A preference that names no place lives in `interests`, and no tool matches it

A rider's preference — *point out anything worth a look, as a reminder rather
than a stop* — is `preferences.interests`, their words in `stated`, and where
it names kinds of place, `interest_categories` too (D-53). A tool reads
`interest_categories`, as an order and never a filter: `resolve-stops` orders
the options it offers by it. The free text is the agent's to read and plan by;
no tool matches it, and one shows it: `save-research-plan` echoes `interests`
and `stop_preferences` verbatim beside the plan it saved (amended
2026-11-17, slice 8a).

A `mandatory_stops` or `locked_decisions` line that names no place comes back
from `resolve-stops` unresolved, as a name nothing matched does: the tool does
not tell the two apart, and `StopCandidate` keeps its three outcomes. The agent
decides what the line is — a preference moves to `interests` in a new request
version, the quote kept (D-42); a stop stays a named unresolved constraint,
which makes every day it could fall in provisional (D-58).

**Not in the report and no check, for now.** An interest informs the agent's
decisions and is not dropped silently, but it may be impossible to serve on
the route, so whether a plan served it is not yet a decision a check or a
report section can take. `propose-stages` does not read `interest_categories`
yet: ordering an area break's options by it is the obvious first use, and is
not built.

Reason: an interest reached the plan and nothing read it (the slice-7a map (docs/plan/history.md) D2),
and a field per kind of preference would grow the request without a tool to
read it. Keeping the free text the agent's, and the categories an order, is
what D-53 already decided for matching.

**A preference field a tool reads is admitted** (amended 2026-11-17, D-81):
`resupply_every` and `declined_places` each have a reader, which is what this
decision's reason asked of a field.

Rejected: a field per kind of preference that no tool reads; matching free
text against discovered places; a check that each interest was served.

### D-69 — A value worked out from the rider's words is derived, not stated

Amends D-42. A `RequestRecord` has a third account beside `stated` and
`assumed`: `derived`, request field to the rider's words the value was worked
out from (`from_words`, each quoted) and how (`reasoning`). A key is a request
field or one level into `limits` or `rider` — `limits.max_day_duration_h` — so
a value worked out beside one the rider stated is accounted for on its own. A
field is accounted for when an account names it, or when `derived` names every
one of its subfields that carries a value. Refused: one key in `derived` and
in `stated` or `assumed` (`request_field_derived_and_quoted`). A dotted key
naming a value the request does not set warns
(`request_derivation_names_no_value`). `save-request` reports the count and the
keys; package 0.3.4.

Reason: slice 7f's closing run filed `max_day_duration_h: 8` under `stated`,
with the quote "starting around 9:00 … before train ~17:00h". The 8 is the
agent's arithmetic on two of the rider's statements: as a quote it reads as the
rider's own figure, as an assumption as the agent's guess, and D-42 had no
third place. A derived hard limit is the one a rider is most likely to want
read back, because it is the agent's reading of a constraint.

Rejected: dotted keys in `stated` and `assumed` too (no case yet, and a quote
covering a whole field is what both already hold); deeper nesting (no request
field has it). Not built: nothing downstream reads `derived` yet — a report
saying "from your words" rather than "yours" is the reader it exists for.

### D-72 — A new request version keeps every lock, or names the rider's release

`save-request` compares the record it is given with the run's newest request
version. Every `locked_decisions` line there is either carried verbatim or named
in the new field `released`: the line, and the rider's own words giving it up
(`LockRelease`). A lock that is neither is refused, and nothing is written
(`request_lock_dropped`). So is a line both released and still locked
(`request_lock_released_and_kept`). A release that names no lock of the
previous version warns (`request_release_names_no_lock`). Lines compare
verbatim, so a reworded lock counts as a dropped one plus a new one, and the
release of the old wording is what shows that. The response names the version
the locks were checked against (`locks_checked_against`). Package 0.5.0.

Reason: R-06 had no check. Slice 7e named the gap, and slice 8's task 3 is
where it lands. Without the check, a correction that relaxes a decision the
rider accepted reads exactly like one that keeps it.

Rejected: a check in `validate-plan`, because the plan copies one request
version and cannot see the one before it. A warning, because it exits 0, so a
dropped lock would still reach a plan. A lock matched by meaning, which would
be a paraphrase passing for the rider's decision.

Not settled here: a lock on a stop that is already placed. A locked line naming
a place is read as a stop, and a stop line with no minutes takes the
zero floor; D-85's lock case keeps a folded mark's minutes instead.

### D-74 — A finish the rider gives is a clock time, not a duration

`DailyLimits` holds `preferred_finish_time` and `max_finish_time`: the clock
time the rider's **whole** day ends by — riding, breaks, the buffer and the time
off the bike at either end (D-39). "Finish 15:00 at latest" is
`max_finish_time: "15:00"` under `stated`; "train at 17:00" is a finish the
agent works out, under `derived` (D-69). `max_day_duration_h` keeps its own
meaning, the hours of the riding day (D-39), and is no longer worked out from
a start and a finish.

- **Checked against the day's end**: `schedule.check_finish` compares the whole
  day from the day's start with the clock time — `max_finish_exceeded` an
  error, `preferred_finish_exceeded` a warning — in each day's schedule and in
  `validate-plan`'s `hard_limits_respected`. A finish at or before the start is
  the next day's.
- **The deadline `spare_time` reads** (D-68 amended): the finish time where one
  is set, the nearer of it and the duration limit where both are.
- **The split and the fewest days** read day 1's start against
  `max_finish_time`, as an estimate; each day's own start is what its schedule
  checks.

Reason: slice 8's second route derived `max_day_duration_h` 6.67 from "finish
15:00" and a riding start of 08:20, the riding day D-39 bounds, while D-68 read
the same figure from the day's start, 08:00: one field, two starts, and the
room before the train reported 20 minutes short (28 against 48), which turned
`ask` into `suggest`. A soft finish had no field at all and lived in `notes`.

Rejected: amending D-68 to count from the riding start — an after-ride walk
would then stop counting against a train it can miss; a duration worked out by
the agent, which is the arithmetic that was wrong. Refined later if a case
needs it (owner, 2026-11-16).

### D-81 — The rider's preferences are one submodel, each field saying who reads it

`TripRequest.preferences: RiderPreferences`, beside `limits` and `rider`. Its
rule: the rider states it, and it shapes what the plan offers rather than what
the rider can ride (`limits`) or how they ride (`rider`, D-54).

| Field | Read by |
| --- | --- |
| `interests` | the agent (D-62); echoed by `save-research-plan` |
| `interest_categories` | `resolve-stops`, `propose-stages`, `rank-candidates` (D-53) |
| `stop_preferences` | the agent; echoed by `save-research-plan` |
| `declined_places` | `save-research-plan`, which refuses a plan carrying one; stop placement, which never takes one; `resolve-stops` and `validate-plan`, which refuse one (D-67) |
| `resupply_every` | `query-places --stretches`, and whether `propose-stages` reads a supplies gap (D-88); with `minutes`, stop placement (slice 8d) |
| `break_every` | stop placement, in place of the effort model's marks (slice 8d) |

`declined_places` holds OpenStreetMap refs (`way/123`), each once, read by the
agent from the rider's words, which stay in `stated`. A rhythm's spacing is a
`RouteInterval`, `km` or `minutes`, exactly one: the unit the rider used, since the runs said
both; a reader turns minutes into a distance where it needs one and says at
what speed. **The two rhythms** (amended 2026-11-19, slice 8d decision 2):
`break_every` and `resupply_every` are one shape, `StopRhythm {every, minutes,
prefer}` — the spacing, the length of each stop, and the categories it should
settle on. What an unstated length means is the field's: a break rhythm's is
the effort budget's share (A-12); a resupply rhythm's is no stop at all, the
shops listed as backups between the plan's stops, because a stop is time the
rider did not assign and a shop stop's length is neither a break's nor the
effort budget's. A record written before 0.14.0 holds the bare interval as
`resupply_every` and reads as `{every: <interval>}`, backups, what it meant
then. Every field is the rider's: `save-request` refuses any of them
assumed (`request_decision_assumed`).

**A provenance key may reach one level into `limits`, `rider` or
`preferences`** in `stated` and `assumed` as it already could in `derived`
(D-69): `"preferences.interests": "castles would be nice"`, so each preference
keeps its own quote and an amendment drops only the changed one's.

Requests in run directories are not migrated: a run recorded before 0.9.0
reads under its own `tool_version`.

Reason: three top-level fields read by different steps, two more that slice 8a
needed, and nothing saying which a tool reads. `resupply_every` was the rider's
"resupply about every 30 min" landing in `stop_preferences`, which nothing
reads; a decline lived in `interests` (D-67's experiment), which no tool could
enforce.

Rejected: the new fields at the top level (the request grows a field per
need with no grouping saying whose it is); `resupply_every` as one figure in
km (a rider in minutes would have the agent convert it, a figure nobody gave);
a declined place by name (a name matches several objects; the ref is what a
plan's candidate is).
