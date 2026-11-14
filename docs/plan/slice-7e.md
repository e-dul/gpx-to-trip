# Slice 7e — §3.1 resolves what the rider named, and §4 proposes stages

**Status: closed 2026-11-14**: task 21's closing run,
`runs/20261114T110140Z-single-day`, was read by this slice, docs/plan/slice-7a.md
and docs/plan/slice-7d.md. Created 2026-11-09, on the project owner's
decision, after docs/trip-planning/procedure.md was revised to 1.2v. The second of the two
alignment slices: docs/plan/slice-7d.md is the alignment that is a rename and a
path, this one is the two steps the revision added that have no tool behind
them. It runs after 7d, whose naming mechanism its artifacts adopt.
PLAN.md § Slice order carries the sequence. **It ends in the run that closes
three slices** (task 21, decided 2026-11-10): 7d's closing run was dropped
because the skill it would have run does not contain §3.1 or §4, and this slice
is where it does.

Its entries were gathered in docs/plan/slice-x.md (§1, §3.1, §4, §6) and are
cited there rather than restated, which is docs/documentation.md's rule.

**While this slice is open, check SKILL.md against the procedure before relying
on it.** The skill predates procedure 1.2v and is migrated only by task 19, so
a passage may describe the old step order or an obligation 1.2v replaced —
§3's request-keyed category list is one, found on 2026-11-11. Where the two
disagree the procedure wins (docs/documentation.md), and the disagreement is
added to task 19's list rather than worked around in the task that met it.

## What it is for

**The procedure describes two steps the code cannot run.** §3.1 resolves what
the rider named against what §3 collected — three of pass 2's five named places
reached the plan because the coordinator read `places.json` and recognised them
(docs/plan/pass-2.md § *Resolving a name the rider wrote*). §4 proposes stage
variants, and nothing chooses a stage boundary today: the rider states them, or
the agent does.

**It is where the §4 / §6 division is reorganised rather than left implied.**
The revision's §4 proposes variants that carry their days' stops, one of them
area-based throughout, and §6 adjusts a variant instead of placing stops for the
first time. The engineering note written against the division this replaces
was deleted with task 17.

## What has to be true before it starts

- **docs/plan/slice-7d.md has landed its naming mechanism — met 2026-11-10.**
  `Run.write_document` and `write_revision` name, write and record a document
  and hand back the path; `Run.documents` and `latest_document` read the rows;
  `runs.document_read` resolves *the one named, or the run's newest of this
  kind*; `cli_support.call_parameters` turns a `Namespace` into the row's
  parameter mapping. So a variant artifact and a §3.1 artifact are named by
  what distinguishes them without this slice deciding how, and each costs two
  lines of adoption. The policy is D-43 to D-45, D-48 is why no existing run is
  an input, and D-46 puts the run id in every response.

  **One line this slice owes the mechanism**: `runs.TOOL_WRITTEN_ROLES` is the
  severity rule for an input taken from outside the run (D-30), and a role
  absent from it is a warning rather than a refusal. **A variant and the §3.1
  match document both go in it as errors** (owner, 2026-11-10): only a tool
  writes either, so a foreign one is a provenance break and the call writes
  nothing. Where an option carries a hand-written document as well, it keeps
  its own role and stays a warning — that is why `stops` is not in the set.

  What 7d no longer hands over is a measurement of what §3.1 and §4 cost an
  agent performing them by hand: that run was dropped on 2026-11-10, so the
  design input for whether §4 needs a tool at all is docs/plan/pass-2.md's
  record of the coordinator doing it, not a fresh figure.
- **The register answers have a source — settled 2026-11-10 (owner): there is
  no register, and each answer is a `D-` row.** docs/plan/slice-7a.md task 3
  deferred the decision register and docs/plan/engineering.md § *The decision
  register, and why it is not a document* already concluded it is a pass with
  four landings rather than an artifact, one of which is *an `A-` or `D-` in
  docs/specification.md*. That is the landing for all of these: a row per
  answer beside the rule it binds, with docs/specification.md §6's question
  index pointing at it, which is how every other settled question here is
  recorded and what D-49 cost — eight lines and no new format.

  Of the five entries that were register answers, **detour costing is answered
  (D-49)** and **four are owed as rows by task 19**: the §3.1 match rule
  (task 5), D-40's scope (task 12), D-25 against §6's three verbs (task 16),
  and where a placeless preference lives (task 7). A row is what keeps the
  tool's own message and the procedure's step citing one id instead of
  restating a rule — the drift task 5 exists to prevent.
- **Detour costing is resolved — met 2026-11-10 (owner), as D-49.** A detour
  is twice the straight-line offset, out and back, which is the figure
  `stops.reach_cost_m` already applies; no routing is introduced, so nothing
  here is blocked. Procedure §4's invariant is satisfied by a derived figure
  rather than by a null. What a router would change, and what it would cost, is
  a V1.1+ note in docs/plan/engineering.md § *A gap between the procedure
  and the code*; this slice may not spend on it.

## Order

Decided 2026-11-11. Two tracks meet at task 9: §3.1 feeds §4 its candidates,
and §6 needs both. Pick up at the first unticked line.

**A new or rewritten command takes the shape docs/development.md § cli
states**: a handler that parses, resolves through `runs`, calls one core
function taking values, and wraps the result. That covers §3.1's tool,
`propose-stages`, and whatever task 11 makes of `evaluate-day`, `match-stops`
and `propose-areas`. The commands this slice does not touch are thinned in
docs/plan/slice-7g.md task 10, after it.

**A tool that reads the request names the version it read.** It resolves the
record through `runs.document_read` and lists it in its row's `derived_from`,
so after a correction a document built on an earlier version can be seen to be
stale instead of being treated as current. It does not refuse that document:
noticing a newer version and re-running is the agent's judgement (task 4).
Covers `resolve-stops`, `propose-stages`, and every caller of
`trip_pacing`; each one's test asserts the row. The version comes by a
`--request` flag, never inside the agent's draft (docs/development.md § *How a
command takes the agent's judgement*).

**A decision lands with the task that implements it**, as its `D-` row (task
19's half), not ahead of it: a rule fixed before its tool exists gets
rewritten when the tool does. Attached below as *+ n*.

Revised 2026-11-11.

- [x] **1. §3.1** — done 2026-11-12: 4, 4a, 4b (D-55, D-56); task 1's reader with 4.
- [x] **2. §4 groundwork** — done 2026-11-12: 8a; 13 merged into 8.
- [x] **3. §4** — done 2026-11-13: 9 (+ 12) → 10.
- [x] **4. §6** — done 2026-11-13: 15 → 11 → 17, 16, 18.
- [x] **5. Close** — done 2026-11-14: 21, the closing run read by 7a, 7d and 7e. (19 done 2026-11-13.)
- **Done:** 19, the documents and SKILL.md mapped onto procedure 1.3v (D-62), 2026-11-13. 18, the report states the plan's granularity and puts an area's choices to the rider, 2026-11-13. 16, §6's *Agent owns* narrowed and the buffer as `propose-stages --buffer-h`, 2026-11-13. 17, procedure 1.3v's §4 / §6 division, 2026-11-13. 11, the day-level commands retired and one chain left (D-61, 0.2.0), 2026-11-13. 15, `adjust-variant` and a visit counted once (D-60), 2026-11-13. 10, `select-variant`, `save-plan` from the selection, `boundary_reason` and its check (D-59), 2026-11-13. 9 with 12, a variant's stops, the area-based variant and the days' windows (D-58, A-18, D-40 amended), 2026-11-13. 8, `propose-stages` (D-57), 2026-11-12. 14, discovery times nothing and `route_view` reads it at the trip's pace (D-23 amended), 2026-11-12. 8's design, 2026-11-12. 13 merged into 8, 2026-11-12. 8a, `places` split into four modules, 2026-11-12. 4b, a plan answers its request (D-56), 2026-11-12. 4a, `StopReading.minutes`, 2026-11-12. 4, `resolve-stops` and `save-stop-candidates` with 5's rules and 1's reader, 2026-11-12 (D-55). 3, both contracts, 2026-11-12. 7 decided, 2026-11-12. 0, 2026-11-12 — request versions through `write_revision` (task
  21's adoption of `save-request`), and `pacing` with `TripPacing` (task 11's
  first half); its third part moved into 14. 2; 6 decided; 1's field (D-53); 13's loop figure and `rider`
  group (D-54); procedure §2, §3.1 and §4 amended. **Deferred:** 20 to
  docs/plan/slice-8b.md.

## The tasks

### §1 and §3.1 — what the rider named

**1. The request's place-kind field, with provenance — scope decided
2026-11-11 (owner); the field is built (D-53, `TripRequest.interest_categories`),
its reader is not.** The reader lands with task 5's category agreement, and
the task is not done until it does. D-42 moves the derivation from code to the agent and
keeps code holding the vocabulary, so the request needs a field of
`places.CATEGORIES` names; `interests` is free text with no relation to it
today. The agent maps the rider's words onto it (*lakes* → `natural`) and the
rider's quote stays in `stated`.

- **It says what the rider prioritises**, not what is excluded: a kind named
  there orders the options §3.1 offers the rider and what research spends on
  first, and a kind left out is still searched and still eligible. So it does not answer
  docs/specification.md §6's *How does a rider narrow a run in a form a check
  can read?*, which stays with the research plan (D-36) and
  docs/plan/slice-8a.md.
- **Its first reader is §3.1**: the category agreement of task 5's fourth
  sub-decision, where it orders the options and never settles a match. Its use in research is docs/plan/slice-8a.md's, and it ships
  with this reader rather than as a field nothing reads.
- **Empty means no priority**, and every behaviour stays as it is today.
- **It does not steer discovery.** Procedure §3 starts beside §1 with the whole
  vocabulary and sends nothing that came from the rider. A further pass for a
  kind the default left out stays the agent's call, as §3 allows.
- **It is not `stop_preferences`**, which is how much the rider wants to stop
  (D-42's list, docs/plan/slice-8a.md row 1's neighbour). One says which kinds
  of place, the other how long; neither becomes the other.

**2. The time-zone refusal goes — done 2026-11-10.** Nothing in `request`,
`validate` or the skill ever refused or warned on it, and procedure §1 already
assumes the track does not cross a boundary; A-03 was the one document still
saying V1 declines such a route, and it now states the assumption instead
(owner's reading: the path is within one time zone). Nothing to build.

**3. `StopCandidate`.** One model: a matched place or a position along the
route, the words it came from, and what it is for. **Shape decided 2026-11-11
(owner):** the rider's words are the request line verbatim — `mandatory_stops`
and `locked_decisions` are flat lists recorded as given (§1), and nothing
reads them before this step — beside the agent's reading of that line: a
name, an optional kilometre, an optional category, and the purpose. The
outcome is one of three: a place (its OSM reference, with discovery's own
label and position, D-37), a position, or unresolved with the alternatives
considered. **Two contracts, both published by `schema`** (owner, 2026-11-11):
the reading the agent writes as the tool's input — one per request line, the
line quoted verbatim, no outcome — and the candidate the tool writes, which is
that reading plus its outcome, so the agent learns what to write from the
schema rather than from a refusal.

- **The purpose is a `StopKind`** (`attraction`, `food`, `water`, `resupply`,
  `rest`, `meal`, `other`), not a new list. It connects to the request's
  `interest_categories` through the kind-to-category map that today is
  `DEFAULT_STOP_TARGETS` in `cli_places` — a policy in the CLI layer, which
  moves into the core when task 11 replaces `match-stops`.
- **A kind with a position and no name** (*a café around km 30*) is the
  agent's to resolve; the tool reports the position and never chooses a place.
- **A candidate id** is assigned by `resolve-stops` and never by the agent,
  and kept by every later version, so a plan stop, 4b's check and
  `propose-stages` can say which candidate they answer without matching names.

**Decided 2026-11-12 (owner):**

- **The id is a function of the line alone**: `stop-<slug>-<hash6>`, the slug
  from the verbatim line, cut to about 24 characters
  (`stop-lunch-in-bielawa-3f9a1c`), the hash `hashlib`'s over the request field
  and the line, so it is stable across processes and a test locks that down.
  Replaces 2026-11-11's slug from the first reading, which needed the previous
  version to keep it still: an unchanged line keeps its id with no lookup, an
  edited line is a new candidate, and a line that names no place has one too.
- **A line repeated within one field is refused by `RequestRecord`**, with the
  fix to ask the rider. Two equal lines would otherwise share an id, and an
  index in the hash would move every id when lines are reordered.
- **A reading may carry neither a name nor a kilometre.** Since task 7 such a
  line comes back unresolved and the agent decides what it is; refusing the
  reading would make it invent one to get past the check.
- **The outcome is a discriminated union on `resolution`** — `place`,
  `position`, `unresolved` — each variant's fields required, so the schema
  cannot describe a place without an `osm_id`. `kind` stays the purpose, as on
  `PlannedStop`.
- **`category` is a `places.CATEGORIES` name**, an enum as D-53's
  `interest_categories` is. The kind-to-category map is not needed here: the
  reading carries its category. Noted for task 11: `DEFAULT_STOP_TARGETS` maps
  only `rest` and `meal`, and `StopKind`'s `resupply` is the category
  `supplies`.
- **An unresolved outcome lists what it considered**, in a type of its own:
  the OSM reference, discovery's label, `at_km`, `offset_m`, the distance from
  the position implied, and why it was not taken. `StopAlternative` is a
  planned stop's substitute, with no reference and no distance.
- **The input is a document, `StopReadings`**, so `schema` publishes a
  top-level shape rather than a bare list. The output document is task 4's,
  and so, since 2026-11-12, is the request version: it comes by flag, not
  inside the readings (task 4).
- **The place outcome uses `Place`'s field names** (`osm_type`, `osm_id`,
  `category`, `name`, `at_km`, `offset_m`), so the `PlaceRef` extraction in
  docs/plan/engineering.md § *Stop and place models — the outlook* is a move
  and not a rename. The docstring names `ResearchCandidate` as the closest type
  and the invariant it cannot hold: the rider's line verbatim, and an outcome
  that may be no place at all.
- **It is the compute-then-revise variant** of docs/development.md § cli,
  *How a command takes the agent's judgement*: `resolve-stops` computes,
  `save-stop-candidates` revises through the same check (task 4).

**Built 2026-11-12:** `StopReading`, `StopReadings`, `StopCandidate` with
`PlaceResolution`, `PositionResolution`, `UnresolvedResolution` and
`ConsideredPlace` in `models`, published as `stop-reading`, `stop-readings` and
`stop-candidate`; `models.candidate_id`, checked by `StopCandidate` and stable
across processes (tests/test_stop_candidate.py); `TripRequest` refuses a line
repeated within `mandatory_stops` or `locked_decisions`. No command.

**4. The matching tool, `resolve-stops`, and the artifact §3.1 writes**
(name decided 2026-11-11, owner). Named the way 7d names
every document a tool writes, with the call's parameters and `derived_from` in
its manifest row (D-43, D-45). **A revision, not a numbered call** (owner,
2026-11-11, replacing 2026-11-10's numbered call): the agent improves the
matching — the option the rider chose, a better reading of a name the tool
left unresolved — so a later document supersedes the earlier, which is D-44's
`-v<N>`. **One batch per request version** (owner, 2026-11-11): the tool takes the
agent's readings for every request line at once and writes the whole
document, `-v1`, so it can report a `mandatory_stops` line with no reading —
a `locked_decisions` line the agent did not read as a stop ("start at 8") is
simply left out, and only the ones it read are checked (owner, 2026-11-11) —
and two lines resolving to the same place — the early form of task
15's *a visit contributes once*. The agent's refinement — the option the rider
chose, a better reading — goes through `save-stop-candidates`, which edits entries,
re-checks every place against the discovery pass by its OSM reference, keeps
every line's words, and writes `stops/stop-candidates-v<N>.json` from `-v2` onward; a re-run of the tool after a new
request version or another pass writes the next version too. The manifest row
says which wrote each version and what it was derived from — the request
record, the pass, the version it supersedes — so a tool match and an agent
refinement stay distinguishable. Consumers read the latest version, through
`runs`.

- **The pass is the run's latest** unless `--places` names another, and the
  response and the row say which (owner, 2026-11-11).
- **Two lines on one place is a warning**, not an error: lunch and a visit in
  the same town may both be meant, and task 15 decides the minutes.
- **No discovery pass in the run is an input error** naming the step to run.
The document holds the candidates and the names that stayed unresolved. The
tool reports a failure as its own outcome: which candidates were considered, how
far each was from the position implied, why none was taken. It is what replaces
the coordinator's eye, which is neither cheap nor reproducible
(docs/plan/slice-7c.md, *§3 matches a rider-named mandatory stop locally*,
whose step is now §3.1).

**Decided 2026-11-12 (owner)**, closing 2026-11-11's open question on the flow
when the request changes and where the readings live:

- **The request version comes by flag, not inside the draft.**
  `resolve-stops --request`, default the run's newest record, one from outside
  the run refused — the pattern every command follows, stated once in
  docs/development.md § *How a command takes the agent's judgement*.
  `StopReadings.request_record` is removed (task 3's 2026-11-12 shape, in
  part); the version read is in the document, its row's `derived_from` and the
  response. A stale set of readings is still caught: an edited line is no
  longer in the record. A newer record than the one read is a warning.
- **A newer request means `resolve-stops` again**, writing the next version
  against it. Noticing is the agent's judgement; the readings live in the
  candidates document they produced, and the draft stays outside the run as
  `save-request`'s does.
- **A reading's line is the rider's, verbatim**, and one not in the record's
  field is an error listing the record's lines. A tolerant folded match of the
  line, or a second paraphrased form of it beside the reading, is **not
  adopted**: one source for the text, one id per line. Reconsidered if a run
  shows the agent refused repeatedly for drift.
- **A `mandatory_stops` line with no reading is an error**, and the message
  names the fix: a reading with no name, which comes back unresolved (task 7).
- **`save-stop-candidates` revises outcomes, not readings.** The draft is the
  version revised, edited and handed back whole — one contract,
  `stop-candidates`, for both directions (owner, 2026-11-12, over a separate
  revision draft of three types). A changed reading, a candidate left out, or a
  request version or pass other than the revised version's is refused; a place
  is refilled from that pass by its OSM reference, whatever the draft retyped,
  and one the pass does not hold is refused. The agent may discard any outcome the tool gave — a place
  outside the alternatives listed, a position, or unresolved with its reason.
  A better reading goes back through `resolve-stops`. It runs the structural
  checks the creation runs (lines in the record, every mandatory line present,
  every place in the pass, two lines on one place), not the match rule, whose
  whole point is that it does not choose between alternatives.
- **`resolve-stops` is a required call** (`runs.REQUIRED_FOR_COMPLETE`), and a
  request with no stop lines writes an empty document: *nothing to resolve* is
  then a recorded answer rather than a skipped step.
- **A pass written before the alternative-name tags is read as it is.**
  Discovery can be refreshed from the cache when a match needs them.

**4b. A check reads the request.** `validate-plan` gains a check that every
mandatory stop, and every locked decision §3.1 read as a stop, in the run's
request record reaches the
plan or is reported unresolved by name, reading what task 4's artifact
resolved. It is the deterministic half of *the closing plan answers its
request* in § Done when, and it is the first check that reads a constraint
given in conversation (closed docs/plan/slice-7.md, task 4). The request
record is passed in by the caller, as worker results are, so `validate` stays
off the filesystem.

**A plan version names the request version it answers.** `save-plan` lists
the request record in its row's `derived_from`. It refuses a draft whose
`request` differs from that record, since a hand copy is a retyped figure
(SKILL §7). `validate-plan` checks against that version and warns when the
run holds a newer one: the plan answers a request the rider has since
changed, and only §10 can say whether that is a correction.

**Decided and built 2026-11-12 (owner), as D-56.** `PlannedStop.candidate_id`
(written by the agent in the stop document) and `Plan.unresolved_stops`
(`{candidate_id, reason}`) are the join; `request_reaches_the_plan` and
`plan_inputs_are_current` are the checks, reading what the plan's row names.
`save-plan` takes `--request` and `--candidates` (default newest), refuses a
run with no request record (the older `new-run --request` path goes through
`save-request`, which accepts the rider's file), a request mismatch, and
candidates from another request version. Deferred: filling the plan's request
from the record instead of refusing a mismatch; the place-and-position check
(task 15); and `close-run` refusing `complete` on a superseded plan.

**4a. A `StopCandidate` carries the time the rider gave it**, where the rider
gave one. Assigned 2026-11-09: it is row 1 of docs/plan/slice-8a.md
§ *Where a visit's minutes come from*, the origin that outranks every other —
*"two hours at the fortress"* is the rider's figure and no source's, and
nothing may adjust it. **Its input channel already exists**: a stated visit
length arrives at §1 as a locked decision or a mandatory stop, which §3.1's
*Done when* already requires to resolve into a stop candidate carrying a place
or a position; what is new is the minutes travelling with it, and R-06 then
preserves the figure across a correction. The other origins are elsewhere: the
sourced figure and the §1 `stop_preferences` landed with docs/plan/slice-7a.md's
P8 on 2026-11-09, and the zero-minute floor is 8a's own.

**Decided and built 2026-11-12 (owner).** `StopReading.minutes`: the agent's
reading of the figure in the line's own words, beside `name` and `at_km`, so it
travels into every candidate version and a revision changing it is refused
(`stop_reading_changed`). `NonNegativeFloat | None`, as `Candidate.visit_minutes`
is: None is no figure, 0 only the rider's *ride past*. A figure said elsewhere
reaches the request as words first. **A range is not read** — the agent asks
for one figure, and a tolerance the rider adds (*about two hours, flexible*)
stays in the line's words. Whether such a tolerance is a span or a visit length
with slack is §6's to read when it consumes the figure (task 15), not a field
here.

**5. The rule for a match that needs no judgement**, stated in
docs/specification.md rather than in the procedure, so the tool and the step
cannot drift. **It is not one sentence**: four sub-decisions have to be stated
or the tool and §3.1 will each hold their own, which is what the rows are for
(precondition 2). **Decided 2026-11-11 (owner)**, the agent extracting the name
from the rider's line (task 3) and the tool matching only that —

- **a name matches when it is equal once case and diacritics are folded**
  (NFKD), against discovery's own names — `name`, and `alt_name`,
  `official_name` and `short_name`, which `KEPT_TAGS` gains: they are in the
  Overpass answer already, so keeping them changes no query and no cache
  entry, and the response says which one matched. Anything looser is the
  agent's: it tries another reading, and the tool never matches a substring. An
  ASCII-folded name was already a fault in the slice-5 run;
- **a position the rider gives is bounded by the reach budget that already
  exists** (D-31, `stops.DEFAULT_REACH_BUDGET_M`), and a name with no position
  is searched along the whole route;
- **one candidate is a match; more is a judgement**: the tool reports the
  similar alternatives with what separates them, and the agent reasons about
  them or asks the rider. An alternative is drawn from what the data offers —
  a place within reach of a position the reading gives, a name that partly
  matches — ordered by `interest_categories` and offered, never matched; the
  definition is a first one, refined when runs show what it misses — two objects answering *Bielawa* reach the rider
  instead of being settled by a tie-break;
- **a town is unresolved until docs/plan/slice-8b.md** gives discovery a
  settlement category, and is reported as such;
- **a category disqualifies only where the agent's reading states one** — a
  rider's *lake* read as `natural` does not match a restaurant of the same name,
  which docs/plan/slice-7d.md task 13's vocabulary makes answerable — and
  **`TripRequest.interest_categories` (D-53) only orders the alternatives**, as
  a priority and never an exclusion. This is task 1's reader: `resolve-stops` reads the
  field and a test shows a prioritised category **ordering the options a rider
  is offered**, never turning several plausible candidates into a match —
  procedure §3.1's *code never settles a doubtful one*. Task 1 closes with this
  sub-decision.

**Refined 2026-11-12 (owner)** — the rule as built, and the D-55 row it lands
as:

- **Folding is `casefold`, NFKD, combining marks stripped, and a table** for
  the letters NFKD does not decompose (ł, ø, đ, ß, æ, œ, þ): NFKD alone turns
  *Łódź* into *odz*, so on this project's routes it would never equal a rider's
  *Lodz*.
- **A match is counted by OSM object**, `(osm_type, osm_id)`. Discovery stores
  one object once per category it matched (`way 257197366`, *Restauracja
  Wieża*, is `attraction` and `food` in every 2026-11-05 pass), so one object
  is one match: the reading's category picks the entry, and where the reading
  states none and the object has several, the line is unresolved — the
  outcome's category is the agent's call. Several objects (three *Biedronka*
  nodes at km 64.2–64.6) are the judgement case.
- **A kilometre settles a match, it never excludes one.** One object answering
  the name is a match when the reading gives no kilometre, or when it is within
  D-31's reach budget of it. Otherwise the line is unresolved and every option
  is offered — the name's matches and the partial ones — sorted by
  `distance_from_implied_km`: *Zamek Grodno at km 30* with Grodno at km 38
  offers *Zamek ABC* at 31.2 before *Zamek Grodno* at 38, and the agent or the
  rider decides. **Several objects of the name stay unresolved even when one
  alone is within reach** (owner, 2026-11-12): the nearest is offered first,
  with `stop_unresolved`, rather than code settling it — a misremembered
  kilometre beside a same-named place would otherwise pick the wrong one
  silently (a castle *Zamek Grodno* at km 38, a restaurant of that name at km
  30.4, the rider saying km 30). A reading with a kilometre and no name is a `position`, with
  the places of its category within reach listed and never chosen. **Known
  refinement:** one score combining name similarity with distance, rather than
  distance alone.
- **An alternative**, first version: a place whose folded name shares a whole
  word (three letters or more) with the reading's name, or a place of the
  reading's category within reach of its kilometre. Ordered by distance from
  the kilometre where one is given, then by `interest_categories`, then along
  the route, then by name; at most five, with the total reported.
- **A town**: the agent reads a facility in a town as the facility's category
  with the town as `name` (*lunch in Bielawa* → `food`, *Bielawa*), so the
  category disqualifies a shop of the town's name, and an unresolved line's
  reason points at docs/plan/slice-8b.md, which carries this case.

**6. A clarification reaches the request record — decided 2026-11-11**, as
another `save-request` version (D-42; the version is the mark of having arrived
later, and no field records it). The code already does it
(`tests/test_cli_run.py:364`). What is left is the skill's §3.1 step — quote the
answer into `stated`, move a confirmed assumption out of `assumed` — which
lands with task 19's mapping. Where a constraint applies along the route stays
docs/specification.md §6's, and is task 4's to answer for a named stop.

**7. Where a preference that names no place lives — decided 2026-11-12
(owner).** Half of docs/plan/slice-7a-map.md D2: a rider's `interests` reach
the plan and no check reads them.

- **It lives in `interests`**, the rider's words in `stated`, and where it
  names kinds of place, in `interest_categories` as well (D-53). No new field.
- **A tool reads only `interest_categories`**, as an order and never a
  filter: `resolve-stops` orders the options it offers (task 5), and
  `propose-stages` the options it considers. The free text is the agent's to
  read along the way and to adjust by; no tool matches it.
- **A line in `mandatory_stops` or `locked_decisions` that names no place**
  comes back from `resolve-stops` as an unresolved candidate, like a name
  nothing matched: the tool does not tell the two apart, and `StopCandidate`
  keeps its three outcomes (task 3). The agent decides what the line is. A
  preference moves to `interests` (and `interest_categories` where it maps)
  in a new request version, the quote kept (D-42); a stop stays a named
  unresolved constraint.
- **Not in the report, and no check, for now.** An interest is not dropped
  silently — it informs the agent's decisions — but it may be impossible to
  serve on the route, so whether a plan served it is not yet a decision a
  check or a report section can take. The `D-` row says so (task 19).

### §4 — propose stages

**8a. The `places` split, decided before `propose-stages` consumes it.**
Assigned here 2026-11-09, out of docs/plan/slice-7a.md task 1's measurement.
`propose-stages` reads what a candidate is worth and the route table — clusters
B and C of that measurement — so building it first means building against the
shape the split moves. The letter says it runs **before** task 8, as PLAN.md
§ Slice order's convention allows. The measurement, the verdict (three modules
over one leaf, acyclic without a compatibility shim) and the six names that move
were in docs/plan/engineering.md § *Is `places` one module or three*; what was
open was only whether the split lands before task 8 or is deliberately declined.

**Built 2026-11-12 (owner: split now — easier to reason about while §4 is still
being designed).** Measured 2026-11-09: partitioning `places`' names by consumer
gave three clusters with 14 cross-references, 11 of them to two value types, and
moving those types into a leaf left one edge. As built:

- **`places`** — the leaf: `Category`, `CATEGORIES`, `TagFilter`, `Place`,
  `CategoryResult`, `SHELTER_TAGS`, `is_sheltered`; it imports nothing in the
  package. Kept the name so `places.Place` and `places.CATEGORIES` stand.
- **`survey`** — the discovery pass, `KEPT_TAGS`, radius and spacing, dedup,
  what a place is called, gaps, `PlaceSurvey`.
- **`weights`** — candidate weighting and research, with the one remaining
  edge: `bin_candidate_weights` reads `route_table.DensityBin`.
- **`route_table`** — the per-kilometre table and the density rule. Named for
  what it builds rather than *bins*, the agreed name, because `bins` is a local
  variable 42 times in the package, a JSON key and a run-document role.

The code moved unchanged and without a re-export; `tests/test_places.py` was
split the same way into `test_survey`, `test_weights` and `test_route_table`
over a shared `place_helpers`, with every test unchanged (928 before and
after). `density_windows`, called only from tests, moved with the rest and is
**kept** (owner, 2026-11-09 and 2026-11-12): deleting it means moving its
assertions onto `density_scan` first. No `D-` row — no architecture rule
changed; the shape is docs/development.md § The package and PLAN.md.

**8. `propose-stages` exists.** Permitted day counts from the route and the
limits, variant enumeration, each day's load, the day's stops placed within a
variant, and every variant checked against the recorded limits. It reuses
`evaluate-day`'s arithmetic rather than duplicating it.

**Feasibility is an outcome of the variants, not a phase before them —
decided 2026-11-12 (owner), merging task 13.** Every variant is returned,
including one that breaks a limit: a violation is evidence for the agent and
the rider, and the violations that recur across variants hint at the criteria
worth a check. *800 m of climbing over two days at a 300 m limit* says three
days or another limit; *82 km against an 80 km limit, with good stop placement*
says the rider's limit may be looser than written — which a refusal hides.

- **Inside each variant**, every day carries `check_limits`' issues with their
  figures: a hard limit an error and a preference a warning (D-03), an unknown
  ascent `max_ascent_unverifiable`, never a pass (D-04). Variants meeting
  every hard limit are ordered first.
- **One summary issue in the envelope**, so the status answers *can this
  request be staged within its hard limits?* rather than averaging candidates:
  none where every variant complies; a warning (*n of m variants break a hard
  limit*, exit 0) where some do; an error (*no variant meets the hard limits*,
  naming the closest miss and its figure, exit 3) where none does — every
  variant still in `data`, the agent asks the rider, the answer is a new
  request version (D-42), and the call runs again.
- **A violating variant is a proposal, not a plan.** It becomes one only on the
  rider's decision recorded as a request version; `validate-plan`'s
  `hard_limits_respected` and `plan_inputs_are_current` (D-56) are the
  backstop. Hard limits do not bend (docs/vision.md).
- **What does not depend on a split** is a warning in the same response: first,
  a mandatory stop §3.1 left unresolved. Later, each when its input exists:
  start time plus the day's duration against daylight (docs/plan/engineering.md
  § *Daylight*), and locked decisions that conflict. The minimum day count per
  limit is reported as a figure where it falls out of the enumeration.
- **What the arithmetic can and cannot say, stated in the response.** From an
  even split, distance and ascent give true lower bounds; duration is an
  estimate, since A-12 excludes each day's final hour and a meal has a floor;
  and meeting each limit apart is necessary, not sufficient — a concentrated
  climb can break the three together. **Refinement:** a greedy walk over the
  route table, each day ended at the furthest bin that still fits every limit,
  is the exact minimum at bin resolution and handles the joint case; the
  duration counts riding, A-12's budget and the buffer, what `check_limits`
  counts everywhere else.
- **Tests come from the edge cases**: a route shorter than one day, a fixed
  `days` too small, unmeasured elevation under an ascent limit, a limit no
  single day can meet, and the near miss.

**Design note: it reads the rider's facts from the request** (D-54), the first
tool to do so, rather than taking them as flags: `rider.avg_speed_kmh` sets
every variant's riding time, so every stop's position and every limit verdict.
A flag stays as an override, the response says which
it used, and the model is named (D-05). It reads the record that task 0 made
resolvable. A variant and a re-evaluated day cannot silently run at two
speeds: since task 0 `evaluate-day` paces from the same request through
`trip_pacing`, and a flag that replaces the stated average warns
(`pacing_flag_overrides_request`).

**Clarified 2026-11-12 (owner).**

- **Time is `TripPacing`'s**, built by `pacing.trip_pacing` from the request:
  the speed model (the rider's average where stated, D-54, else A-05), A-12's
  rest model, and the buffer — the same call `evaluate-day` uses.
- **A day's stops start from the rest model.** Task 8 counts
  `derive_stop_plan`'s budget in each day's duration; task 9 matches its
  derived positions to places (D-40) and adds the rider's resolved candidates.
- **An unresolved candidate is carried, not placed**: a warning on the call,
  and the days it could fall in provisional and naming it. A `place` or
  `position` outcome is placed — a kilometre the rider gave is not an
  assumption.
- **Limits come from the request record only**, by `--request` (D-56). No
  limit flags: a rider's limit changes through a new request version, never a
  call parameter. The rule generalises — fewer hand-picked tool parameters,
  more of the run's own data models. `evaluate-day`'s limit flags are task 11's.

**Design — decided 2026-11-12 (owner).**

- **A day ends at an overnight option**: a route-table bin holding at least one
  `overnight` candidate, with its count and its nearest candidate's offset,
  costed as a detour (D-49). Among options, closeness to the preferred distance
  decides and density breaks a near tie — preferred 60 km and max 80 km, an
  area at 58–62 km beats a denser one at 40 km; with no preferred distance the
  target is the even split. An option that breaks a hard limit stays listed
  with its violation.
- **A few strategies per day count**, each tagged on the variant: `preferred`,
  `balanced` (nearest the even split), `long-first` (furthest option that
  fits), `short-first`. Identical splits are one variant with both tags. A
  day's reason is the agent's sentence, written from `day_characteristics`
  (task 10's `boundary_reason`); no reason is generated (struck 2026-11-13).
- **Day counts** run from the hard minimum to the natural count plus one,
  about four at most; a fixed `days` is the base (build decisions below).
- **A day's load**: distance and ascent from the view (task 14) plus the
  overnight detour; time from `evaluate_day` at `TripPacing`, the rider's
  resolved candidates in the day as stop additions with their minutes (4a),
  zero where none were given (slice 8a's floor) and saying so.
- **Code supplies comparable figures** — longest day, spread from the
  preferred distance, preference breaches, detour metres — and orders
  compliant variants first; the order and the recommendation are the agent's.
- **A single-day route has no overnight and no boundary choice**: one boundary
  set over the whole route, `overnight` None; its variants differ by stops
  (task 9), the area-based one among them.
- **The document records what the variants were computed from**: the overnight
  options per bin with the cumulative distance, ascent and riding time at each,
  the minimum days per limit, and each strategy's choices — for the agent and
  for debugging. `stages-v<N>`, **a revision** (D-44: a new proposal replaces
  the current one; replaces task 10's 2026-11-10 numbered call), so D-56's
  `plan_inputs_are_current` sees a plan built on an earlier one; `derived_from`
  the request record, the stop candidates, the pass and the view.
- **Models**: a variant's day **is a `DayPlan`** — boundaries, load,
  `overnight` (`OvernightArea`), `schedule` (`DaySchedule.to_dict()`, with its
  `violations`), `provisional` — so a variant's days become the plan's with no
  conversion. New: `StageVariant` (closest: `Plan`; holds a candidate split
  that may break a limit and stands beside alternatives) and `StageProposal`
  (closest: `StopCandidates`; holds the inputs and intermediate figures a set
  of variants was computed from).
- **Code**: a core module `stages` (options, strategies, enumeration, day
  evaluation through `schedule.evaluate_day`, figures, the summary issue),
  pure, over `models`, `pacing`, `schedule`, `route_table`, `places`, `result`,
  and `stops` with task 9; task 14's view in `route_table`; the command in a
  new **`cli_stages`** group — `cli_day` holds one-day §6 tools
  (`evaluate-day`, `assemble-day`, `propose-areas`), and the density logic both
  read stays in `route_table`.
- **`propose-stages` joins `runs.REQUIRED_FOR_COMPLETE`**, single-day runs
  included.
- **One variant is area-based throughout** (task 9): the boundaries of a
  named-places variant, every stop an area (D-27, `StopSpan`), every overnight
  an `OvernightArea`, tagged `area-based`.

**Where task 8 stands, for resuming (2026-11-12).** Settled: feasibility as an
outcome of the variants (task 13 merged), the clarifications, and the design
above. **The view is merged into it** (owner, 2026-11-12): it is data —
per-kilometre terrain, counts, riding time at the trip's pace, overnight
offsets — and `propose-stages` is the decision made from it, so the view is its
first internal step and its rows go into `stages-v<N>` as intermediate data,
with no document of its own; a report that needs them reads the stage
document. Task 14 keeps the discovery cleanup, which builds the view's
function. **Open, deferred by the owner: which discovery pass is current.**
Passes are numbered calls (D-22) while every consumer reads the newest by
number, so a second pass of one category would become *the* pass for
`resolve-stops`, `match-stops` and `propose-stages`, and a full re-run that
replaces the first is invisible to D-56's supersession check. Options: a
revision when a pass replaces the last and a call when it adds a category; or
*newest* meaning the newest pass covering every searched category; or passes
cumulative. Next: build task 8 on task 14's view.

**Build decisions — 2026-11-12 (owner).**

- **The day's load is one function in `schedule`**, extracted from
  `evaluate_day` — riding time, A-12's budget, the additions, the buffer, the
  riding day and `check_limits` — which `evaluate_day` and `stages` both call;
  `stages` never calls `evaluate_day` itself. The even split per limit goes
  through it too.
- **The natural day count is `ceil(total / preferred)`.** A request with no
  limit at all tries 1 to 3 days, with a warning that nothing bounds the count.
- **A fixed `days` is the base, not the only count**: *plan it for 2 days*
  reaches the request as `days: 2` with the rider's words (D-42), its variants
  come first, and where none of them meets the hard limits the smallest count
  that does is added as the evidence the rider needs.
- **An overnight area is a run of adjacent bins** each holding an `overnight`
  candidate; a day ends in an area, at its bin nearest the day's target.
  Between areas closeness decides, and a difference of one bin or less is a
  tie the larger count wins — at 1 km bins, half a kilometre is noise. A
  one-bin area stays an option, flagged *isolated* with its count.
- **Reasons are figures the code can establish**, not prose, and a day can
  miss the preferred distance either way — short where the climbing pays for
  it, long where no overnight area sits nearer the target. **Where each lives**
  (owner, 2026-11-12): `StageVariant.day_characteristics`, **one typed entry
  for every day**, written by `propose-stages` into `stages-v<N>` — `day`,
  `preferred_delta_km` (signed; None where no preferred distance is stated),
  the day's ascent against the route's mean per day (None where unmeasured),
  the km range of its steepest stretch, and its overnight area: count,
  *isolated* or not, detour metres, and for a long day the nearest area before
  the target. No threshold decides whether an entry exists, and the comparable
  figures come from these. The variant's `DayPlan`s stay unchanged. The
  sentence is the agent's, in a new `DayPlan.boundary_reason` written in the
  day's judgement when a variant becomes the plan, which `save-plan` lays over
  the variant's day (task 10). `validate-plan` warns on a day more than one bin off the
  preferred distance, short or long, with no `boundary_reason`: procedure §4's
  reason rule made a check, and the explanation `preferred_distance_exceeded`
  already asks for, made checkable. The SKILL line is task 19's.
- **A locked boundary is deferred** to docs/plan/engineering.md § *Multi-day:
  what to settle before it is built*: carried as an unplaced constraint with a
  warning.

**Built so far (increment 1 of 3, 2026-11-12).** `schedule.day_load`, extracted
from `evaluate_day` with no change in behaviour; the models `StageArea`,
`DayCharacteristics`, `StageVariant` and `StageProposal` (`schema --model
stage-proposal`) — `StageArea` beyond the two the design named, so an area is
figures rather than a name; and `stages`: `overnight_areas`, `minimum_days`,
`day_counts` and `propose_variants`, the four strategies' splits with each day's
`DayPlan` and characteristics (tests/test_stages.py). **Increment 2 built 2026-11-12**: each day through `day_load` with A-12's plan
over its legs, the overnight detour folded in (D-49) and the rider's resolved
candidates in the day as additions at their minutes, zero and said so where
none were given; its `schedule` is `DayLoad.to_dict()` plus the stop plan,
carrying the pacing `validate` reads. A variant's `meets_hard_limits` is False,
None (a limit unverifiable — unmeasured climbing leaves A-12's surcharge
unknown under any model, so a duration over it is never a pass) or True, with
the comparable figures; variants are ordered by that verdict, then day count
and strategy. `summary_issues`: `no_stage_variant`,
`no_variant_meets_hard_limits` naming the closest miss, `variants_break_hard_limits`,
`day_count_unbounded`, `stage_constraint_unplaced`. **Increment 3 built 2026-11-12, and task 8 with it (D-57)**: `propose-stages`
in a new `cli_stages` group, reading `--request`, `--bins`, `--places` (default:
the pass the route table was built from, so a later one-category pass cannot
stand in for it) and `--candidates`; it writes `stages/stages-v<N>.json` with
the view rows, joins `REQUIRED_FOR_COMPLETE`, and warns on missing or stale
candidates. **Not done in task 8**: stops placed in a variant and the
area-based variant (task 9), the variant as the plan's source with
`boundary_reason` (task 10), the SKILL step (task 19).

**9. A variant carries its days' stops** — a place where one is established, an
area where none is — and one variant is area-based throughout.

**Built 2026-11-13** as designed below (D-58, A-18; D-40 amended for task 12).
`place_day_stops` takes a `day` mapping for its stops, additions and start
beside the legs as values, rather than every field apart: those three are the
schedule's own record, which `place_stops` already read. Left for task 21: the
`stages-v<N>` size.

**Design — decided 2026-11-13 (owner).** What task 8 left: a
variant day's derived breaks sit as dicts in `schedule["stops"]`, `DayPlan.stops`
is empty, the rider's resolved candidates count only as `StopAddition` minutes,
and `stage_constraint_unplaced` warns without marking a day provisional
(against task 8's clarification above).

- **One placement core (task 12).** `stops.place_stops` reads a day in
  `evaluate-day`'s shape and rebuilds its legs from `span.gpx`
  ([stops.py:410](../../src/gpx_to_trip/stops.py#L410)); a stage day has no
  such span, so passed as it is it would fall back to hour marks. It splits: a
  core taking values — the stops, the legs and their riding times, the start,
  the date — and the present dict-reading entry as `match-stops`' adapter until
  task 11 removes it. `stages` passes the legs it built from the view
  (`Span.legs()`). `DEFAULT_STOP_TARGETS` moves from `cli_places` into `stops`
  so a core caller can read it; its adequacy is judged later.
- **Named variants commit to places.** Each day's derived breaks go through
  the core: a place where one is in reach (D-25, D-31, D-32), a position with
  its `search` where none is. The rider's candidates become `PlannedStop`s
  with their `candidate_id`: a `place` outcome through `place_decided`
  (reported, not re-ranked), a `position` outcome at the rider's kilometre.
- **The area-based variant commits to a stretch only.** The boundaries of the
  first-ordered variant (best verdict, fewest days, `preferred`), id
  `<n>d-area-based`, one per proposal. An area is **a break offered with its
  options and a rough time**, for the rider or §6 to settle — the variant that
  leaves the agent most room. It needs no new type: a `PlannedStop` with
  `span: StopSpan` (the stretch, the category, the count), `duration_min` from
  the rest rule, `at_km` the derived mark, `arrival` at that mark, and
  `alternatives` the top candidates in the stretch by D-32's weight (their
  time outside the budget, as `StopAlternative` already says). The overnights
  are `OvernightArea`s in every variant, so the variants differ by stops only;
  a town's name is docs/plan/slice-8b.md's.
- **The stretch is ±15 riding minutes about the derived mark**, clipped to
  the day — **A-18, provisional, landing with the code** (*A decision lands
  with the task that implements it*). Why that figure: breaks fall an hour
  apart (A-12), so half an hour either side is the most before two breaks
  share a candidate; ±15 leaves a gap between neighbouring stretches as wide
  as each, and at A-05's 16 km/h it is ±4 km, an 8 km choice. Minutes, not
  kilometres, so the length follows the trip's pace (`TripPacing`). Measured in
  task 21; judged in docs/plan/slice-8.md. Breaks take their options from this
  stretch, not from D-27: on `runs/20261105T200405Z-single-day` every window
  at factor 2 is a start or end town, where no break falls.
- **Each day lists where stopping makes sense** — the D-27 windows inside it,
  per category, as figures with no time, on the variant's
  `DayCharacteristics` and not on `DayPlan`. Every window above the
  background is kept, each with **`peak_ratio`**: the densest kilometre's
  count over the background. Measured 2026-11-13 on that run's route-bins: the
  core factor never changes a window, only which are accepted, because a
  window is a maximal run of kilometres at or above the background and the
  factor tests its peak ([route_table.py:213](../../src/gpx_to_trip/route_table.py#L213))
  — so `peak_ratio` is the highest factor the window survives, and every
  setting arrives in one response without a parameter. Food at factor 1.01
  gave km 0–1, 39–40, 63–64.7; at 1.5 and above, only 63–64.7. 2.0 stays
  `propose-areas`' default acceptance; `min_candidates` stays fixed, being the
  hour's allowance (A-16). A test pins the invariance.
- **An unresolved candidate makes every day provisional**, naming it in
  `uncertainties` — with no kilometre, every day is one it could fall in —
  and `stage_constraint_unplaced` stays.
- **Inputs.** The hours reading's date is `request.start_date` plus the day
  index, unknown where none is stated. `researched` is empty: §4 runs before
  §5, and the D- row says so.
- **The unknown-bin question** is settled: an uncounted kilometre cannot seed
  or extend a window and is recorded in `unknown_km`, which
  `test_a_window_bounded_by_an_uncounted_kilometre_records_it` already pins.
- **The document's size.** Full placements on every variant's stops; the
  `stages-v<N>` size is measured on task 21's route and recorded here, trimmed
  only if the measurement says so.

**Deferred, each recorded where it lands:** a window's time budget (*an hour
in town*) — docs/plan/slice-8b.md; which window or option answers a break —
§6's adjust (tasks 15 and 11), through D-40's one step; window weights,
`peak_ratio` and A-18 against a map, and windows across categories —
docs/plan/slice-8.md.

**Build order:** the core split and the targets' move, `match-stops`' tests
unchanged → named variants' stops and provisional days → `peak_ratio` and the
days' windows → the area-based variant → D-40 amended (task 12), A-18, and
task 9's D- row.

**10. The agent's choice of variant is recorded, and the plan is built from
it.** Replaces 2026-11-10's form of this task (each variant its own artifact,
`save-plan` resolving the newest one): since task 8 one `stages-v<N>`
revision holds every variant, so naming a document no longer names a variant,
and procedure §4 has the agent pick one *before* §5 and §6 read it — the
choice cannot wait for `save-plan`.

**Built 2026-11-13** as designed below (D-59). Two refusals are input errors
(exit 1), not failed checks: the draft is what is wrong. A variant breaking a
hard limit is refused outright — no request field records a rider's acceptance
of a violation, and D-57's route for one is a changed limit, so a new proposal.
Added beside the design: `stages_stale` where the proposal answers an older
request than the run's newest, and `alternative_not_in_proposal`. Whether
`select-variant` joins `runs.REQUIRED_FOR_COMPLETE` is task 21's list.

**Design — decided 2026-11-13 (owner).**

- **The selection is a run document**, `stages/selection-v<N>`, a revision
  written at the end of §4: the variant id, the agent's reason, and what the
  other variants give up — they survive for §7, §8 and the report
  (procedure §4). A tool reads the current selection; none takes the choice as
  a flag. A rider's correction (§10) writes a new selection. The model is
  `StageSelection` (closest: `DayJudgement`; it cannot hold **one decision over
  the whole trip, naming the proposal it chose from, beside what it
  rejected**). Its fields are a first cut, refined in use.
- **`select-variant <draft>`** writes it, one input: the agent's judgement
  arrives as a draft document, as the request record and a day judgement do.
  It validates the draft, records the stages document in `derived_from`, and
  refuses `variant_not_found`, listing the ids the newest proposal holds — an
  id from an older one is the stale case. A variant breaking a hard limit is
  refused unless the newest request version records the rider's decision
  (D-57), the refusal naming its violations.
- **`save-plan` with no `--day` builds from the current selection**: that
  variant's `DayPlan`s are the plan's days. `--judgement FILE`, repeatable in
  riding order as `--day` is, lays the agent's day judgement over each;
  optional, since a variant day is complete, and a count other than the
  variant's day count is refused. `--day` and a selection are exclusive within
  one call. Its row's `derived_from` names the selection, which names the
  stages document, so `plan_inputs_are_current` already sees a plan built on a
  superseded selection or proposal (`runs.superseded_inputs` walks
  transitively); its response names the selection and the variant. No field on
  `Plan`: the row states it. `assemble-day` stays for the `evaluate-day` path
  until task 11 decides whether either survives.
- **A judgement over a variant day**, one function in `assemble`: a given
  `overnight` replaces the variant's `km a-b` area; `uncertainties` are joined,
  so the unresolved-line notes stay; `provisional` is true where either says
  so, and a judgement cannot clear it — the unresolved line is the reason
  (D-15).
- **`boundary_reason`**: `DayPlan.boundary_reason: str | None`, written
  through `DayJudgement.boundary_reason` (task 8's decision).
- **`validate-plan`'s `off_preferred_days_give_a_reason`** (warning): every
  day more than `BOUNDARY_TOLERANCE_KM = 1.0` — the route-bins table's width,
  D-23 — from the preferred distance, short or long, with no
  `boundary_reason`, named with its difference. **Every day, the last
  included** (owner): one rule rather than an exception for the day the route
  ends; a rider's own boundary or the route's end is a reason like any other.
  The procedure §4 rule (R-07) made a check. Where no preferred distance is
  stated it passes, saying so, so not-applicable reads apart from checked. The
  tolerance is a constant and not read from the stages document, which a plan
  on the rider's own boundaries does not have.
- **Not here**: §5's research plan and §6's adjust reading the selection —
  tasks 15 and 11; the SKILL step — task 19.

**Landed as** D-59; QuickStart (`select-variant`, `save-plan`,
`validate-plan`), docs/development.md's artifact table.

**11. `evaluate-day`'s existence is justified or it is refactored.** Its `--max-*` limit flags go with it: limits are read from the request record (task 8, 2026-11-12). **A gap D-56 left** (2026-11-12) — a plan built on `stops-001` not warned when `match-stops` wrote `stops-002` — goes with `match-stops`: selection, adjustment and proposal are revisions, which the check follows (2026-11-13). Either it
becomes the §6 adjust path over a variant, or the shared arithmetic moves into
`schedule` and `stops` and both subcommands are thin callers. **Direction decided 2026-11-11 (owner): this slice replaces both
`evaluate-day` and `match-stops`.** `propose-stages` evaluates and places each
variant's days, and §6's adjust re-evaluates a changed day, both through core
functions in `schedule` and `stops` (task 12's one placement rule).
`resolve-stops` does not replace `match-stops` — §3.1 says what a named thing
is, and which place answers a break is "settled later" by the reach cost, the
weight and the hours at arrival (D-25, D-31, D-32, D-40) — but it takes over
`match-stops`' `--stop` input, the hand-written visit document. What goes with
them: their places in `runs.REQUIRED_FOR_COMPLETE` (task 21's list), their
SKILL steps (task 19), and the `--avg-speed-kmh` flag, the replacement reading
`rider` from the request (D-54).

**`TripPacing` is built with the replacement** (owner, 2026-11-11): one core
value in `pacing.py` holding how this trip's time is paced — `speed`
(`SpeedModel`, A-05/A-05a), `rest` (`RestModel`, A-12) and `buffer_h` — built
by `trip_pacing(request_record)`, where a value stated in `request.rider`
overrides the project's default and every parameter records which it is.
It replaces the five places a `SpeedModel` is built today; `propose-stages`,
§6's adjust and `validate` take it, discovery's route-bins table uses the
default one and names it (task 14), and each day's `assumptions` records it in
place of the two model records. Trip-scoped, not rider-scoped: the same rider
paces a loaded tour differently from a day ride, and nothing persists across
trips — a rider-level seed is docs/plan/future.md's preference memory.
**Dependency direction** (owner, 2026-11-11): `SpeedModel` and `RestModel`
move out of `schedule` into `pacing` with their `DEFAULT_*` constants — they
use nothing else of `schedule` — so `pacing` imports `models` only and
`schedule` imports `pacing`. Every pacing assumption (A-05, A-05a, A-12, the
buffer) then lives in one module, and `schedule`'s functions take a
`TripPacing` instead of three separate arguments. **Built 2026-11-12**, with
`evaluate-day` reading the run's request and a day recording
`assumptions.pacing`. What the replacement still removes: a derived stop
plan's own rest record under `assumptions.stops`, which duplicates
`pacing.rest`. The reach budget is not in it until docs/plan/slice-8.md
judges whether D-31's figure is the rider's or the planner's. The standing
of `propose-areas` and `match-stops` is the same decision: whether a day's areas
and a day's stops are artifacts of their own once a variant carries both.

**Recommendation, 2026-11-13 — the owner's expectation is a single tool that
gives the propositions.** Task 9 made a variant carry both, so `propose-areas`
goes with `match-stops`:

- **What it computed is already in the variant.** Both call
  `route_table.density_scan` over the same route-bins table; `propose-stages`
  covers every category at the background, with `peak_ratio`, in each day's
  `day_characteristics.windows` (D-58), where `propose-areas` covers one at
  `--core-factor`.
- **What only it has goes elsewhere.** Its `--allowance-min`, a window's time
  budget, is docs/plan/slice-8b.md's *time in the area*. Its research-weighted
  score matters only after §5, so §6's adjust adds the research component when
  it turns a window into a stop through `place_day_stops`, as D-40 already
  weighs a matched place.
- **What leaves with it**: the subcommand, its `cli_day` handler and tests, its
  QuickStart section, its SKILL mention (task 19), and D-27's naming of it as
  the tool, which is amended to name `propose-stages`. The density rule itself
  stays in `route_table`.

So `propose-stages` proposes, and §6's adjust changes one proposal; no second
tool proposes stops or areas beside it.

**Built 2026-11-13** as designed below (D-61). Beside the design:
variant days are built through `schedule.evaluate_day` itself rather than
`day_load` plus clock times, so a plan's day keeps the whole schedule record
(budget derivation, additions, off-ride time) and `evaluate_day` stays live
core; `save-plan --day` went too, since only `assemble-day` wrote its input;
and the `day` module went, `track_span` having no other caller.

**Design — decided 2026-11-13 (owner).** Tasks 9, 10 and 15 built
the chain that replaces these commands: propose → select → adjust →
`save-plan`. What is left is removing the old one without losing what only it
did.

- **Clock times first — a prerequisite.** A variant day's schedule carries no
  `riding_start_time`, `finish_time` or `day_end_time`; only `evaluate-day`
  computes them, and the report template requires `finish_time` and
  `day_end_time` ([report.py:52](../../src/gpx_to_trip/report.py#L52)).
  `stages` computes them for every variant day from the day's load and the
  request's start time for that day, through the existing `schedule` code, so a
  variant-built plan is complete before anything is deleted.
- **A stop pattern the rider states is a request fact**: `rider.rest_minutes_per_hour`,
  overriding A-12's hourly figure in `trip_pacing` and recorded as stated, as
  `avg_speed_kmh` is; the climbing component stays A-12's. It replaces
  `evaluate-day --stop-minutes` and makes D-60's *speed and stop pattern are
  rider facts* true — the `rider` group held only the speed (D-54).
- **What goes**: `evaluate-day`, `match-stops`, `assemble-day`,
  `propose-areas`, and the module `cli_day` with them; `assemble_day`,
  `schedule_payload` and the stop collection only they used (`assemble` keeps
  `judge_variant_day` and `SCHEDULE_ONLY_STOP_FIELDS`); `stops.place_stops`
  and `day_legs`; the `day` module if `track_span` has no other caller;
  `weights.bin_candidate_weights`. Their tests go with them; a rule that
  survives in core code keeps a core test.
- **What their flags did, and why it is not kept**: `--target` and
  `--reach-budget-m` are project defaults slice 8 judges; `--date` is the
  request's; `--allowance-min` is docs/plan/slice-8b.md's; `--core-factor`
  became `peak_ratio` (D-58). Recorded in the D- row's *Rejected*.
- **`runs.REQUIRED_FOR_COMPLETE`** loses `evaluate-day`, `match-stops` and
  `assemble-day`, and gains `select-variant`; not `adjust-variant`, since a
  plan may need none.
- **test_traceability's fixture is rebuilt through the new chain**, its
  assertions kept: report → plan → selection and adjustment → proposal → pass.
  It is docs/plan/slice-7d.md's traceability criterion.
- **SKILL.md's command lines** for §6 and §7 name the new chain here, since a
  skill naming commands that do not exist is a defect; the full mapping and the
  size measurement stay task 19's.
- **The specification**: every `D-` row naming a removed command — D-25, D-27,
  D-38, D-39, D-40 and any other — keeps its decision and has its mechanism
  text replaced by what took its place, the replaced lines deleted.
- **Lessons** (owner): a lesson naming a removed command is rewritten for the
  new chain, or at least kept as a hint pointing at where the question now
  lives — L-07's `finish_time` first, which the clock times above answer.
- **The break is a version** (owner): the package goes to 0.2.0, so a run
  written by 0.1 and one by 0.2 are told apart by the version. No run data is
  removed or migrated (D-48); old runs stay readable as they are.

**Order:** clock times → the rider field → removals and their tests, the
traceability fixture rebuilt → required steps → SKILL lines → the
specification, lessons and docs → the version.

**12. D-40 is restated as one rule wherever placement runs**, not one step.
Without it, §6's adjustment is a second placement contradicting the decision. **Done 2026-11-13 with task 9**: D-40 names
`stops.place_day_stops` as the step every caller uses, §6's adjust included.

**13. Merged into task 8 — decided 2026-11-12 (owner).** It was a preflight:
a phase of `propose-stages` checking the request against the route totals
before any variant was enumerated, and returning findings in place of
variants. Dropped, because the same arithmetic run on the variants says more:
a real split meets the real profile, which an even-split preflight can only
approximate, and a variant that breaks a limit is evidence for the rider where
a refusal is not. What it settled stays settled and is task 8's now: the
boundary with `inspect-route` (the GPX alone; `start_end_distance_m`, built
2026-11-11), the request's `rider` group (D-54, built 2026-11-11, with its
three landings), the duration counted as `check_limits` counts it, and the
checks that do not depend on a split. Procedure §4's *Done when* was amended
with it.

**14. The terrain-and-density view `propose-stages` reads.**
docs/plan/slice-7b.md's reporting half, moved here on 2026-11-09: §4's
area-based variant rests on the density figure for a whole trip rather than for
one stop, so the fused view is an input to this slice rather than an addition
after it. The scoring half stays with docs/plan/slice-8.md, as that file already
states, and a weight is handed there rather than fitted here.

**Discovery's table drops its pacing columns — decided 2026-11-11 (owner).**
`find-places-along-route` builds a `SpeedModel` and a `RestModel` only to fill
`riding_min`, `rest_min_accrued` and `rest_min_cumulative` in the route-bins
table (D-23), at A-05's defaults hard-coded
([cli_places.py:427](../../src/gpx_to_trip/cli_places.py#L427)) — wrong for
any rider with a stated pace (D-54), and read by no code. Discovery runs beside
§1, often before the request exists, so it cannot have the trip's pacing; it
should not have a pacing at all. So:

- the three columns and the `riding_minutes` / `rest_minutes` callables
  `places.route_bins` takes are removed, and discovery imports neither model;
- the table keeps terrain and candidate counts, which is the join D-23 is
  for — *flat and dense is a stop*;
- **this view adds the stop accrual**, at the trip's `TripPacing` (task 11),
  where `propose-stages` reads it;
- D-23 is amended with the code, not before it: *terrain and candidate
  density share one table*, the accrual moving here; the route-bins tests that
  assert the columns, and QuickStart's and the skill's mentions, change with it.

**Split and built 2026-11-12 (owner).** Task 14 is the discovery cleanup, and
it builds the view's function; the view itself is task 8's first step, with no
document of its own (see task 8). As built: the three columns, the callables
and the table's pacing `assumptions` are gone from `route_bins`, `RouteBin` and
`cli_places`, which imports no pacing — defect 4, **discovery paced at the
project default**, gone with them. `route_table.route_view(rows, speed,
overnight)` gives each bin its riding time at the trip's `SpeedModel` and its
nearest overnight offset. Defect 1 (A-12 written twice) is gone because **the
stop accrual is dropped, not moved** (owner's fewer-things rule, replacing
2026-11-11's *this view adds the stop accrual*; confirmed 2026-11-12): no code read it, and a day's
budget is `derive_stop_plan`'s over the day. Defect 2 is fixed by
`SpeedModel.reads_ascent`: an unmeasured bin is unknown only under a model that
reads the climbing. Defect 3: the running total went with the columns, so its
test is retired and replaced by the view's unknown-bin tests — nothing
accumulates, and one gap no longer blanks every later bin. D-23 amended.
Noticed, not changed: `SpeedModel.riding_time_h` reads an unknown ascent as
none (`if ascent_m:`) — task 8's day load has to pass `None` through
`reads_ascent` rather than rely on it.

**Done after task 8's design, not before it** (owner, 2026-11-12): the columns
are removed and the accrual is placed in one change, once `propose-stages`
says what it reads. Until then discovery fills them at `TripPacing()`, the
project's default. Three findings that change should carry:

- **The A-12 formula is written twice**: the rest closure in
  `cli_places._write_route_bins` restates `derive_stop_plan`'s budget
  arithmetic. The move leaves one copy, used by both.
- **The riding closure is wrong for a stated average**: it reports an
  unmeasured bin's riding time as `None` even where the model does not read the
  ascent (A-05a). It is rebuilt, not moved.
- **The running total that stops at the first unmeasured bin** is D-23's rule,
  and `places.route_bins`' tests of it move with it rather than being dropped.

A running total does not give a day's stop budget by subtraction: A-12
excludes each day's final hour, so per-day figures stay `derive_stop_plan`'s
and `evaluate_day`'s over the day's legs, which task 8 reuses.

### §6, §9 and the documents

**15. §6 takes a variant whose stops are already placed** and adjusts: a stop
declined, a researched visit added, the placement run again under a different
assumption about speed or stop time.

**Built 2026-11-13** as designed below (D-60). A decline takes the place out of
the whole day's candidates rather than one break's, so no other break of the
day takes it instead. A settled place need only be in the pass, not in the
break's targets or reach: the decision named it, and its placement reports the
cost (D-40). The regression test is
`test_an_approved_visit_counts_once_through_proposal_and_adjustment`.

**Design — decided 2026-11-13 (owner).** Nothing yet changes a
selected variant's days; the only way to change a day is the chain task 11
retires (`evaluate-day` → `match-stops` → `assemble-day`), which is where a
visit is counted twice.

- **An adjustment is a run document**, `stages/adjustment-v<N>`, a revision
  derived from the current selection and the research merge it read. It holds
  the adjusted variant's recomputed days. `save-plan` builds from the newest
  adjustment of the current selection where there is one, else from the
  selection; a newer selection makes the adjustment stale, which
  `plan_inputs_are_current` already reports.
- **The whole set each time.** A draft lists every adjustment to the selected
  variant and the tool recomputes from the variant; a new draft replaces the
  last, so nothing stacks and the document says everything that changed.
- **Two operations, neither changing a day's time.**
  - **Decline** a place, with a reason: the break is placed again without it —
    the next candidate in reach, or a position with its search. Its minutes
    are unchanged: the rider still rests. Removing a break or merging it into
    a visit is *move, lengthen, or go*, task 16's.
  - **Settle** a break — an area or a place — to a chosen place: one of its
    options, another discovered place in its stretch, or a researched visit.
    The break takes it at its own minutes.
- **Where a day's time is spent is the agent's; how much a day holds is the
  rider's** (owner). Procedure §6 stands — the agent proposes which researched
  stops belong in which day and how long to allow. A visit whose stated
  minutes fit the break planned at its position is settled there. One longer
  than that break is a D-38 addition beside the budget, which the rider
  decides: the break still takes the place at its own minutes, and
  `visit_exceeds_break` names the extra minutes as the question to put. Once
  approved it is a request line with its minutes; §3.1 resolves it,
  `propose-stages` counts it in the day's load, and the plan is built again
  from the new proposal.
- **Speed and stop pattern are not adjustments.** They are rider facts in the
  request's `rider` group (D-54): a change is a request version and a new
  proposal, and the stale chain marks everything built on the old one. This
  replaces the task's *placement run again under a different assumption about
  speed or stop time*.
- **A visit contributes once by construction.** Extra time has one way in —
  request line → candidate → day load and decided stop, from the same
  candidate — and a settled visit spends only its break's minutes. The
  regression test traces both: a visit inside its break leaves the day's time
  unchanged; an approved longer one appears once in `stop_addition_minutes`
  and once in `stops`. No duplicate-stop check in `validate-plan`: after task
  11 nothing can produce one.
- **An adjustment never breaks a hard limit**, since it never adds time; an
  approved addition can, through a new proposal, where `select-variant`
  already refuses a violating variant.
- **No boundary moves.** Re-staging is choosing another proposed variant
  (procedure §4: the other sets are what §7 and §8 reach for), or a request
  version and a new proposal. A boundary aimed at a candidate is the deferred
  locked boundary (docs/plan/engineering.md § *Multi-day: what to settle
  before it is built*); a duration-balanced strategy, letting a candidate's
  minutes move a boundary, is open in docs/plan/slice-8.md.
- **Research weighting.** The adjustment reads the run's newest merged
  candidates, as `match-stops` does, and names them in its row, so a newer
  merge makes it stale.
- **Code.** One core function in `stages` — the selected variant's days, the
  adjustments, the view rebuilt from the proposal's rows, the stop context —
  through `place_day_stops` (D-40); `adjust-variant <draft>` in `cli_stages`,
  one input. A new model `StageAdjustment` for the draft (closest:
  `StageSelection`; it cannot hold **changes to days the selection only
  names**).
- **Split with task 11.** This task builds the adjust path and its test; task
  11 deletes `evaluate-day`, `match-stops`, `propose-areas` and
  `assemble-day` (which reads `evaluate-day`'s output), the research-visit
  `--stop` documents with them, their `runs.REQUIRED_FOR_COMPLETE` entries and
  SKILL steps — leaving propose → select → adjust → save-plan.

**Landed as** D-60, recording that D-38's additions
now come from the request (its mechanism, `--stop-addition` and the stop
document read twice, retires with task 11); QuickStart and
docs/development.md. Procedure §6 needs no change.

**A visit contributes once**, which is this task's acceptance condition and not
a separate task. **It is analysed and tested after `propose-stages` and §3.1
land, not before** (owner, 2026-11-10): both change which command places a
decided stop, so a fix written against today's three commands would be written
against a shape this slice replaces. What the task owes is therefore a
deliberate pass at the end — trace one visit document through the rewritten
chain, assert its minutes reach the day exactly once, and leave a regression
test on that path. Today it does not hold and nothing sees it: the help at
[cli_day.py:111](../../src/gpx_to_trip/cli_day.py#L111) sends the visit document
to `assemble-day --stops` as well, SKILL § 6 forbids exactly that because
`match-stops --stop` already placed it, and neither `assemble` nor `validate`
has a duplicate-stop check — so following both documents double-counts the
minutes the document exists to state once. S5 in docs/plan/slice-x.md was left
unreconciled for this reason: the two commands the conflict is between are the
ones task 11 decides the standing of, and the rewrite is where the obligation
lands rather than the prose.

**16. §6's *move, lengthen, or go* is reconciled with D-25.** **Done
2026-11-13 (owner)**: §6's *Agent owns* narrows to what D-25 leaves — keep,
decline, or settle a break's place, never its position or length; a visit
longer than its break is put to the rider (D-60); a rider wanting fewer or
shorter breaks states `rest_minutes_per_hour`. The same line's *what buffer this
trip warrants* had lost its mechanism with `evaluate-day`: it is
`propose-stages --buffer-h`, one figure for the trip, the agent's setting
recorded in each day's pacing (D-54's split; D-57 amended), which
`adjust-variant` keeps by reading the proposal's pacing. Not a request field
(not the rider's) and not per day (it decides which variants meet a duration
limit before any day exists, and adding it later would add time, D-60).
Original statement: The revision
settles which document changes — the verbs now describe an adjustment to a
variant rather than to a derived break in isolation — so what is left is the
text. docs/plan/slice-7c.md, *§6's "move, lengthen, or go" is reconciled with
D-25*, which states the two readings and asks for no flag.

**17. The §4 / §6 division is reorganised** in docs/trip-planning/procedure.md
and docs/plan/engineering.md, and the older note written against the replaced
division is rewritten rather than left standing. **Done 2026-11-13**: procedure
1.3v — §4 records the choice and gains *The division with §6* (§4 sets a day's
load and first placement; §6 changes where its time is spent, never how much,
nor a boundary); §6's *Takes*, *Code owns*, *Not settled here* and its
adjustment paragraph say what D-60 built; the status line no longer says the
specification lags. engineering.md's *§4 and §6 both price days* and
*`propose-stages` — the open questions* were deleted — every question in the
second is answered (D-40, D-49, D-57 to D-61) — with the citations in
slice-x.md and here. §6's *Agent owns* line is task 16's.

**18. An area-granularity recommendation is a supported ending.** **Done
2026-11-13** (owner: as recommended, to be revisited on seeing a real report;
not a priority): `report.StopCounts` reads the saved plan's stops — a place, an
area (`span`), a position (`derived`), a rider's own place (`candidate_id`) —
and `save-report`'s header states them; where every stop the planner placed is
an area or a position and one is an area, it says the plan is an area-level
recommendation to refine (procedure § Completion). A plan holding any area gets
*To refine with the rider*. "The plan" section's instructions say an area is
presented as what it offers, a position as what was searched. No check: whether
prose reads as committed is judgement (D-28). Procedure §9 *Code owns*, L-10's
landing and D-16's status say so. Original statement: Procedure
§ Completion and L-10 allow it; the report has to present one as a proposition
to refine and not as a specific plan with the specifics missing.

**19. The documents.** **Done 2026-11-13.** The specification rows landed
with their tasks (D-55 for task 5's sub-decisions, D-40 and D-25 for tasks 12
and 16, D-53 for the category field), and task 7's is D-62. docs/development.md
was kept current task by task. `.claude/skills/plan-trip/SKILL.md` now walks
1.3v in its order: its opening names §1–§6, §8, §9 and the rider's acceptance;
*What this skill does not do* drops §4 and keeps §7 and a correction after the
close; §2 no longer reports a route over a daily limit as a contradiction (§4's
variants answer feasibility); §3 searches the whole vocabulary, overnight
included, nothing narrowed by the request (D-53); a new §3.1 step writes the
readings — one per line, verbatim, a kilometre only where given, a worked
example — and says what an unresolved line becomes; stage proposal and the
choice are step 4, before research (step 5, its candidates within the chosen
days); step 10 asks the rider before closing and treats a change as §10 inside
the run. **Re-measured** by slice-7a task 5's method (SKILL.md, procedure.md,
vision.md § Non-negotiables; the specification excluded): 107,691 bytes,
≈ 26.9k tokens, against 101,859. SKILL.md is 39,147 bytes against 39,175 —
the steps it now runs replaced the old chain's prose; procedure.md is 67,191
against 61,331, 1.2v and 1.3v's revisions. The cut slice-7a deferred is
docs/plan/slice-7g.md task 7's, with this figure as its baseline.
Original statement: docs/specification.md — the §3.1 match rule (task 5's
four sub-decisions, a row each), D-40's wording, where a placeless preference
lives (task 7), D-25 against §6's three verbs (task 16), and the request's
category field. These are the register answers, landing as rows because there
is no register (precondition 2). **Three of the original six are already
written** (2026-11-10): D-22 now states that a discovery pass is a numbered
call, with the refused alternative in a line, the manifest mapping
is D-45 beside D-43, D-44, D-46, D-47 and D-48, and §6's detour entry is
answered by D-49. A rule this slice adds cites those rather than restating
them.
docs/development.md — the module table for
whatever `propose-stages` adds, and `stops`'s standing once placement runs in
two steps. `.claude/skills/plan-trip/SKILL.md` — §3.1 does not exist in it, its
line 10 declares which steps it implements, and its §4 entry says nothing
chooses stage boundaries. Its §3 is written for the old order and contradicts
procedure §3 three times: the categories are keyed to the request's
`interests` where §3 defaults to the whole vocabulary beside §1 and §2; the
reason given, *keyed to the day rather than to completeness*, is the reverse
of §3's default; and `overnight` is held back because nothing chooses a stage
boundary, which `propose-stages` now does. It has no §3.1 section, so preparing
the readings has nowhere to be told: one entry per `mandatory_stops` and
`locked_decisions` line, the line quoted verbatim, the name extracted, a
kilometre only where the rider gave one, a kind from the category names, and
no position ever estimated, with one short worked example; and what the agent
does with an unresolved line that names no place — moved to `interests` in a
new request version, or kept as a named unresolved stop (task 7). Its §2 treats a route total over a
hard limit as a contradiction to report there: procedure §2 no longer owns
that check (it is §4's, an outcome of the variants since task 8 took task 13),
and a multi-day route over a
*daily* limit is not a conflict at all. Its §10 close step closes without
asking: it has to ask the rider whether they accept the plan first, and treat
a change they ask for as §10 inside the run (procedure § Working notes,
amended 2026-11-12). Every other disagreement found
while the slice is open is added here. **This slice maps the 1.2v procedure onto SKILL.md,
and the distillation follows it rather than preceding it** (decided
2026-11-09): docs/plan/slice-7a.md task 5 measured the baseline — 101,859
bytes, ≈ 25.5k tokens — and found that only 3.6 kB of it is duplication, while
14.9 kB is procedure prose for steps the skill does not run, 10.1 kB of which
§3.1 and §4 make live here. A cut made before this task would be made twice,
so what this task owes is the mapping, and the cut is re-measured after it.

**20. The settlement as a decision's unit — deferred to
docs/plan/slice-8b.md, explicitly** (owner, 2026-11-10). Both halves stay
there, the category included: it is a tag filter and could have been taken here
beside docs/plan/slice-7d.md task 13's natural features, and it was
deliberately not, because the slice that owns the settlement owns the whole of
it.

What the deferral costs this slice: **an area-based variant names kilometre
marks rather than towns**, which is a reporting weakness in task 18's ending
and not a blocker — the variant rests on D-27's measured density either way,
and nothing in §4 needs a settlement to exist.

The reasoning behind the deferral is in docs/plan/slice-8b.md § *What
2026-11-10 settled about it, without moving it*: three of its four design
points are already answered by docs/trip-planning/procedure.md §6's *time in
the area* rule, and what is left is one choice — a settlement as a label on the
density window `propose-areas` already finds, or a spatial object of its own.
This file does not restate it.
**21. The closing run, read by three slices.** It runs the skill task 19
mapped, so §3.1 and §4 are executed by the tools this slice built rather than
by hand. Three readings, none restating another, each written once in its
reader's file. Rewritten 2026-11-13 after tasks 9–19 changed the chain.

**Two runs, then one closing run** (owner, 2026-11-14; replaces 2026-11-13's
*a few runs*). Runs 1 and 2 over `example/single-day.gpx` already carried the
owner's feedback. The fixes below land, and then one test run checks the
experience. The readings below come from that run, and a finding from an
earlier run is fixed rather than carried.

**It is the first run that can find a bug, and it should be read that way.**
docs/plan/slice-6a.md's run found two defects in its own slice's code, both
having passed the whole suite, both fixed in the run with a regression test
each. This is the first time the new chain — propose, select, adjust, save —
runs end to end on a real track, and the first time 7d's chain does: until now
both were checked over fixture runs. **A defect a run finds is fixed then, with
a regression test**, not carried to the next slice, unless it is a design
question rather than a fault.

- **How to run it.**
  - [x] A fresh run per request through `/plan-trip`, every call with `--run`;
        the track `example/single-day.gpx`; requests stating no day boundaries,
        varied — a stated pace or stop pattern, a rider-named stop, a limit the
        route tests.
  - [x] Package 0.2.2 once the fixes below land, so the closing run's
        `tool_version` separates it from runs 1 and 2 (0.2.0, 0.2.1; D-48,
        D-61, D-64). Owner, 2026-11-14, in place of 0.3.0.
- **The runs, in order.** One line per run: its id, its request, how it
  closed, and each defect it found with the fix and its regression test. A
  design question it raised goes to the slice that owns it and is named here.
  example/single-day-tests/'s two scenarios are the starting requests; their
  `flat_speed_note` predates D-54 — the pace is now `rider.avg_speed_kmh` in
  the request, not a flag.
  1. Scenario 1's rider words (pass 1: a finish time, three interests, no
     stop named, 20 km/h stated), so `propose-stages` chooses every stop.
     `20261113T184740Z-single-day`, closed `complete` 2026-11-13, plan v2,
     `validate-plan` exit 0 with one warning. Two changes inside the run:
     the fortress visit approved at §6 (`visit_exceeds_break`, request v2)
     and 90 minutes in Świdnica after the ride, asked for by the owner on
     plan v1 (request v3, research pass 2). Defects, each to be fixed with a
     regression test before run 2:
     - **A decided visit does not absorb the rule's break.** Twierdza Srebrna
       Góra (km 19.6, 60 min, 09:58) is followed by the 1 h rest at Fort
       Rogowy, 400 m on inside the same fortress. **Fixed 2026-11-13, D-63**:
       a rider stop at least as long, within A-18's stretch, takes the rest
       break's place, and a meal break only a meal's;
       `test_a_rider_visit_takes_the_place_of_the_rest_break_beside_it` and
       four `absorb_breaks` tests in `tests/test_schedule.py`.
     - **Research sources do not reach a decided stop.** The fortress and the
       church carry only `osm-attraction-1` though their merged candidates
       cite `official` sources, so `claims_verified_or_leads` reads both
       verified visits as leads. **Fixed 2026-11-13, D-64**:
       `test_a_stop_research_settled_cites_the_research_sources`. Only
       `adjust-variant` reads research, so a plan saved from a selection with
       no adjustment still cites none.
     - **The research cap is per plan when saved and per run when merged.**
       Plan 2 got a fresh 10 on the test budget; `merge-research` then
       reported 11 of 10 spent. The schema calls the cap the run's. **Fixed
       2026-11-13, D-64**: a later plan's cap is what the earlier ones left;
       three tests in `tests/test_cli_plan.py`.
     - **`merge-research` mixes plans.** After plan 2 it merged plan 1's
       services result and warned `merged_worker_without_topic`. **Fixed
       2026-11-13, D-64**: the merge reads every plan and joins a result by
       worker and candidates;
       `test_the_merge_joins_each_result_to_its_own_plans_topic`.
     - Smaller: a research-verified opening reads `hours: unknown` on the
       stop (only mapped `opening_hours` is read); a `StopReadings` refusal
       says "the plan file" (`cli.py:57`); `plans/` does not exist when
       SKILL step 7 says to write the judgement there; `save-plan`'s message
       names the selection, not the adjustment it built from (the row is
       right). The services worker spent one of its two retrievals on a
       malformed search.
     - Plan quality: the pacing model left the day three hours short of the
       rider's hard finish (13:54 against 17:00); the rider, not the plan,
       filled it. Tracked in docs/plan/engineering.md § *A day well inside its
       deadline, and a buffer that speaks when it matters* (2026-11-14).
     - **The owner's reading, 2026-11-13.** A better experience than pass 1
       and 2, the rider more involved. Overpass answered much faster without
       a cache (eight categories, 5–32 s a query). **Cost is the blocker**:
       the planner's context stood at about 180k tokens when the run closed,
       before any development in the same session (about 290k after it), and
       each of the three worker calls took about 50k. It spends the owner's
       limits too fast. This is 7a's load reading, against task 19's 107,691
       bytes of instructions.
     - **Workers read `src/gpx_to_trip/models.py` (90.7 KB) for a 8.4 KB
       contract.** docs/trip-planning/research-worker.md § *What you return*
       sends them there for `WorkerResult`, `Candidate` and `Source`, because
       they have no shell to run `schema`; it also has them read
       procedure.md §5 and § Source records (the file is 67 KB). Proposed:
       `save-research-plan` writes `schema --model worker-result` into the run
       as `workers/contract/worker-result.schema.json` (a subdirectory, since
       `merge-research` reads every `workers/*.json` as a result), and the brief
       names it. The contract still comes from the code, at a tenth of the
       size, and the run records which contract the workers were held to. Not
       pasted into the brief: the planner would pay it per brief and retype it.
       **Built 2026-11-13, D-64**:
       `test_a_research_plan_writes_the_worker_contract_into_the_run`.
     - **Every worker loaded the development instructions.** All three
       transcripts open with CLAUDE.md and its imports — AGENTS.md, both
       `.claude/rules/` files — and the owner's MEMORY.md index: about 13 KB a
       call, rules AGENTS.md says are not for agents executing trip planning.
       The owner added `omitClaudeMd: true` to both worker definitions. It
       is a documented subagent field (code.claude.com/docs/en/sub-agents,
       Claude Code ≥ 2.1.271; this machine runs 2.1.311) dropping user,
       project and local CLAUDE.md with their `@` imports and rules. The docs
       say auto memory never reaches a subagent, yet run 1's workers carried
       MEMORY.md in the same startup block, so whether the field drops it too
       is run 2's to show: grep a worker transcript for the AGENTS.md heading
       and a MEMORY.md line. Nothing the workers need is in CLAUDE.md — their
       definitions send them to research-worker.md.
     Measurements: `stages-v<N>.json` 78 / 84 / 94 KB for one day and two
     variants, each day holding both the placed `stops` and the unplaced
     `schedule.stops` reading "Nothing has been looked up here yet". Area
     breaks: three options from 86 rest and 29 meal candidates. Buffer 1.0 h:
     a hard train and an unmeasured ride to the station. Place sets against
     `20261105T200405Z-single-day`: nothing lost; food, supplies, water
     identical; rest +201, attraction +3; natural, overnight and toilets new.
  2. The track alone, the request from four multiple-choice answers (10:00,
     finish ~17:00 as a preference, "a proper lunch", "mostly riding along",
     default pace), test budget. `20261113T203317Z-single-day`, closed
     `complete` 2026-11-13, plan v2, `validate-plan` exit 0 with three
     warnings. One change inside the run: 18 km/h stated, then a 90-minute
     walk and a 10-minute Żabka stop in Świdnica after the ride (requests v2
     and v3, research pass 2). Its findings are the run's `lesson` notes.
     - **Cost, the owner's reading.** The planner's context about 190k tokens
       at close (run 1: about 180k). The three worker calls about 20–25k each,
       nearer 20k (run 1: about 50k each). Between the runs the workers
       gained `omitClaudeMd: true` and the run-local 8.4 KB contract in place
       of `models.py`; which of the two accounts for how much is not
       measured: no worker transcript was grepped. The planner, not the
       workers, is now the cost. **Accepted (owner, 2026-11-14)**: the drop is
       taken as mostly `omitClaudeMd`'s and is not measured further.
     Measurements: `stages-v<N>.json` 227 / 212 / 254 KB for one day and six
     variants (1–3 days: no limit bounds the count) — too large to read whole;
     the planner read it through filtered queries. Buffer: the 0.75 h default,
     reason in `selection-v1.json`. `tool_version` 0.2.1, not 0.3.0.
  3. The closing run. Rider words in conversation: Saturday, 09:30, "nothing
     over 70 km", castles, the Srebrna Góra fortress as a must, lunch near
     Bielawa Lake, 17 km/h; test budget. `20261114T110140Z-single-day`,
     closed `complete` 2026-11-14, plan v2, `validate-plan` exit 0 with two
     warnings. Requests v1–v3: the fortress "recomended tour time + 15min",
     rounded by the rider to 90 min once research gave a 70-minute tour (a
     lead), lunch 30 min, then after report v1 a 1 h walk and a 10-minute
     Żabka stop in Świdnica, and the Dino stop removed.
     - **A rider meal outside A-18's stretch left the rule meal in place.**
       The lake lunch (km 40.7) fell 0.39 h past the rule's meal mark, so the
       day held a second lunch at a supermarket 6.5 km earlier, and the rider
       asked for it to go. **Fixed 2026-11-14, D-63 amended**: a meal break
       goes to a rider meal anywhere in the day, meal breaks matched first;
       `test_a_rider_meal_far_from_the_meal_mark_still_takes_its_place`,
       `test_a_rider_meal_beside_a_rest_break_goes_to_the_meal_break`. No
       version bump (owner, 2026-11-14), so this run's `tool_version` 0.2.2
       does not tell it apart from code without the fix.
     - **Carried, D-64's known limit**: a plan saved from a selection with no
       adjustment cites no research, so the fortress reads as a lead in
       `claims_verified_or_leads` beside the operator's official hours in
       the plan's sources. This finding and the run's smaller ones are in
       docs/plan/engineering.md § *What the closing run of slice 7e found*.
     - The sights worker spent 6 of its 5 retrievals, having lost count over
       parallel calls; recorded as `worker_over_its_quota`.
       `claims_have_sources` warns on the rider's own walk, a position at the
       route's end that has nothing to cite.
     - **Cost, the owner's reading.** The planner's context about 185k tokens
       at close, an estimate from a few readings during planning (run 2:
       about 190k). Worker calls by the harness's count: services 17.6k
       tokens, 7 tool calls, 23 s; sights 25.7k, 11 tool calls, 79 s (run 2:
       20–25k each). The owner: services cheaper than before, so the
       baseline dropped, but more research.
     - **Compact output (`output.JSON_INDENT = None`) and the run's size.**
       Tool-written JSON is 970 KB on disk, against 1,575 KB for the same
       content at indent 2 (−38%); excluding the raw Overpass responses,
       which are stored as received (513 KB in both runs). Per document:
       `stages-v<N>` 105–127 KB against 186–220 KB at indent 2 (−43%; five
       variants, run 2 had six), `places-001` 374 against 584 KB (−36%),
       `plan-v<N>` 18–21 against 24–27 KB (−24%). The planner's context did not
       follow: about 185k against 190k, within the estimate's error. No large
       document was read whole in either run; the planner filtered each
       through a script, and responses through `head` or a script. The
       smaller documents do not reach the context; the instructions it reads
       whole do, and trimming them is docs/plan/slice-7g.md's.
- **Fixes before the closing run** (owner, 2026-11-14). Each fix comes with a
  regression test. Runs 1 and 2 found these; the design questions they raised
  are in docs/plan/engineering.md and are not listed here.
  - [x] **A research-verified opening reads `hours: unknown`** on the stop:
        only mapped `opening_hours` is read (`stops.py:308`). Run 1. **Done
        2026-11-14**: `StopHours` stays the mapped reading; the note says
        "mapped" and names the stop's research sources;
        `test_a_decided_stop_s_note_keeps_mapped_hours_apart_from_its_research`.
  - [x] **The `ValidationError` refusal says "The plan file"** whatever file
        was given (`cli.py:57`). Run 1. **Done 2026-11-14**: "The input";
        `test_save_worker_result_rejects_an_unknown_field`.
  - [x] **`plans/` does not exist** when SKILL step 7 says to write
        `plans/day-<n>-judgement.json`. Run 1. **Done 2026-11-14**:
        `create_run` makes it;
        `test_a_new_run_has_plans_for_the_agents_day_judgements`.
  - [x] **`save-plan`'s message names the selection**, not the adjustment
        it was built from. The manifest row is right. Run 1. **Done
        2026-11-14**, asserted in
        `test_adjust_variant_writes_the_adjusted_variant_and_save_plan_builds_from_it`.
  - [x] **`claims_verified_or_leads` reads an inconclusive official source
        as verified.** The cause: `Source.covers` read the ISO date inside
        `applies_to`'s "…does not cover 2026-11-14…" as the period, and
        `verifies` never reads `status`. A source whose `status` is not `used`
        is a lead (owner, 2026-11-14), and the contract's `applies_to` asks for
        the period alone. Run 2: Sowia Spiżarnia passed on a menu page with no
        hours. **Done 2026-11-14**, D-29 amended;
        `test_an_official_source_that_did_not_establish_the_claim_is_a_lead`.
  - [x] **`plan_inputs_are_current` warns about a revision the plan already
        replaced.** It flags `stop-candidates-v3` reached only through v4's
        own `derived_from`; a superseded document whose superseder is among
        the plan's inputs is not stale. Every run that settles a stop line
        hits it. Run 2. **Done 2026-11-14**: the revision edge is not reported
        and the walk continues through it, D-56 amended;
        `test_a_revision_the_plan_already_replaced_is_not_stale`.
  - **`claims_have_sources` asks a rider's own stop for a source** — moved to
    docs/plan/slice-8a.md § *Carried in* (owner, 2026-11-14).
  - [x] **The report header counts a position stop as a place** ("4
        place(s), 0 position(s)" with the Świdnica walk a position;
        `report.StopCounts`, task 18). Run 2. **Stored, not inferred**
        (owner, 2026-11-14): inference from a `candidate_id` with no
        discovered place would count an unresolved named place as a position.
        **Done 2026-11-14**: `propose-stages` copies §3.1's
        `outcome.resolution` onto the rider's stop as `PlannedStop.resolution`
        (`place` or `position`; an unresolved line places no stop), and
        `StopCounts` reads it;
        `test_a_riders_line_resolved_to_a_position_counts_as_a_position`.
  - [x] **`resolve-stops` offers the first five matches from the route
        start.** For "Żabka in Świdnica" it listed five at km 0–38 and none of
        the twenty at km 62–64.7. Run 2. **Two caps** (owner, 2026-11-14): the
        overall cap grows from 5 as a compromise against document size, and a
        smaller cap applies where the line gives no km. Where options are left
        out, the response counts them per stretch, so the agent sees the
        cluster without opening the places file. That does not match the
        town: "in Świdnica" is no rider kilometre (D-55 unchanged), and
        matching by settlement is docs/plan/slice-8b.md's, which carries this
        case. **Done 2026-11-14**: `MAX_ALTERNATIVES` 10,
        `MAX_ALTERNATIVES_WITHOUT_KM` 5, the rest counted per 10 km in the
        reason;
        `test_a_line_with_no_km_lists_fewer_and_counts_the_rest_by_stretch`.
  - [x] **A stop settled away from its break keeps the break's arrival**:
        12:15 at km 36.0 for a place at km 39.4. The arrival is the place's
        along-route position. Run 2; docs/plan/engineering.md § *Tooling gaps
        run 2 of slice 7e exposed* names it where `save-report` retypes it.
        **Done 2026-11-14** for a settled break, its place's hours read at
        that arrival; a rule match stays within the reach budget and keeps
        the mark's arrival as before;
        `test_a_break_settled_past_its_mark_arrives_when_its_place_is_reached`.
  - [x] **A shorter worker contract.** `workers/contract/worker-result.schema.json`
        is 12.2 KB: 4.7 KB of descriptions carrying design history, about
        4 KB of indentation, and three fields the tools fill (`runtime_s`,
        `elapsed_since_plan_s`, `tokens`). **One model, simplified** (owner,
        2026-11-14; no intermediate type):
        - `tokens` goes: nothing fills it and nothing can.
        - `runtime_s` goes, with `--runtime-s`, `--started-at` and
          `worker_runtime_unreported`. Run 2 measured both figures for every
          worker, and they agree within 3 s (56 / 59, 46 / 45, 109 / 112), so
          the clock reads cost the planner work for no information.
          `elapsed_since_plan_s` stays: code computes it at no cost.
        - `elapsed_since_plan_s` is left out of the worker's schema, and
          `save-worker-result` fills it.
        - Written with the indent below. Descriptions stay whole: most of
          what follows a first paragraph is a rule the worker acts on, and
          the history in them is about 0.6 KB.
        Measured on run 2's file: 12.2 → 6.5 KB. **Done 2026-11-14**, D-36
        amended; `elapsed_since_plan_s` is `SkipJsonSchema`, and a value a
        worker writes is replaced;
        `test_a_result_stating_a_retired_cost_field_is_refused`,
        `test_a_duration_the_worker_wrote_is_replaced_by_the_tools`.
  - [x] **One JSON indent for every writer** (owner, 2026-11-14).
        `runs.write_json`, `cli_support.emit` and `cli_route.py:170` write
        through one function whose indent defaults to one constant, and a
        call may override it. The constant can be changed to measure the
        effect. Run 2 at indent 2 / 1 / compact: `stages-v3` 254 / 207 /
        148 KB, `places-001` 583 / 502 / 373 KB. The structural cuts (pacing
        once, windows once) stay in docs/plan/engineering.md § *Preprocess the
        run's large documents in the tools*. **Done 2026-11-14**:
        `output.JSON_INDENT`, compact (`None`) to start, through
        `output.dumps`; `tests/test_output.py`.
- **What must hold to close `complete`.**
  - [x] Each of `runs.REQUIRED_FOR_COMPLETE` has a successful call:
        `inspect-route`, `find-places-along-route`, `resolve-stops`,
        `propose-stages`, `select-variant`, `save-plan`, `validate-plan`,
        `save-report`, `export-days` (D-61).
  - [x] `validate-plan` exits `0`; the report has every `TO WRITE` marker
        replaced.
  - [x] The rider was asked and accepted before `close-run`, with any change
        made inside the run (procedure § Working notes; SKILL step 10).
- **What to measure**, recorded here until the slice closes.
  - [x] The size of `stages/stages-v<N>.json` (task 9, Q7): whether every
        variant's placed stops make it too large to read.
  - [x] Whether A-18's ±15 riding minutes give an area break a real choice of
        options (task 9), for docs/plan/slice-8.md.
  - [x] The buffer the agent set with `--buffer-h`, and the reason it gave
        (task 16).
  - [x] The report's granularity header and *To refine with the rider*, read
        by the owner on a real plan (task 18). Owner, 2026-11-14: overall fine.
        The report needs a major redesign, which is not in this slice.
  - [x] The place sets of this run and `runs/20261105T200405Z-single-day`,
        diffed before any stop difference is read as `propose-stages`':
        that run was discovered with regex filters and 0.75 × r spacing, this
        one with D-51 and D-52.
- **The three readings.**
  - [x] **7e's comparison**: the plan over a request stating no boundaries
        against `runs/20261105T200405Z-single-day`'s on the rider's own,
        including the honest outcome where the variant-based plan is worse; and
        *the closing plan answers its request* (§ Done when). **Read
        2026-11-14** on run 3 (`20261114T110140Z-single-day`, 0.2.2) against
        `20261105T200405Z-single-day` (0.1.0). The rider words differ but
        the ride is the same: fortress, lake, Świdnica walk.
        - **The boundaries are no test here.** At 64.7 km the track is one
          day under any limit stated, so both plans are one day ending in
          Świdnica. Of run 3's five variants, three are two-day splits at km
          1, 27 and 64; two of those are degenerate, ruled out in the
          selection in a sentence each. Whether variants beat the rider's own
          boundaries is docs/plan/slice-8.md's second route.
        - **What the chain added.** Every stop carries an arrival
          (10:39 / 13:23 / 15:18); the older plan has none. The rider's
          places are positioned by a tool: two by name, one a position, one
          chosen by the agent of 26. The rule's rest and meal breaks give way
          to the rider's stops (D-63) rather than sit beside them. The
          fortress's November hours are an official source. The older plan's
          lake stop read "no established place".
        - **Where it is worse.** The rider had to give two stop lengths a
          second time: a line without minutes counts 0, so the visit and the
          lunch were asked after the first proposal. The fortress still reads
          as a lead beside its official hours (D-64's limit, run 3 above). And
          the rider removed a second lunch the rule had placed (fixed in run 3).
        - **The closing plan answers its request** — met: the four
          `mandatory_stops` lines of `request-record-v3.json` are the four
          stops of `plan-v2.json`, each once, by `candidate_id`, and
          `unresolved_stops` is empty. No locked decisions were stated.
  - [x] **7d's traceability**: no output overwritten, every consumer naming the
        pass it read, a foreign run document refused, the report versioned, and
        a published figure re-derived from the artifact its row names — shown
        over a fixture by `tests/test_traceability.py`, here over a real run.
        The four writers still choosing their own path — `save-research-plan`,
        `save-worker-result`, `merge-research` (docs/plan/slice-8a.md
        § *Carried in*) and `inspect-route`'s profile — are adopted or recorded
        as deliberate. **Read 2026-11-14**, in docs/plan/slice-7d.md
        § *The closing run's reading*.
  - [x] **7a's load and §9 obligations** (docs/plan/slice-7a.md task 8): what
        the planner had to load against task 19's 107,691 bytes, whether each
        decision traces to a recorded criterion, and whether a §9 obligation
        was lost. **Read 2026-11-14**, in docs/plan/slice-7a.md § *The
        closing run's reading*.

## Done when

- **A rider-named place is positioned by a tool or reported unresolved by
  name**, with no coordinator reading `places.json` to do it, and a failure
  names the candidates it considered.
- **A clarification given after the request is in the run** as a request-record
  version, with no plan version created.
- **`propose-stages` proposes variants for a request that states no day
  boundaries**, each variant carrying its days' stops, one area-based
  throughout, every one checked against the recorded limits.
- **A plan version names the variant it came from.**
- **A request no variant can stage within its hard limits is reported as such** —
  every variant returned with its violations and figures, exit 3 — and no plan
  is built on a violating variant without the rider's decision.
- **§6 adjusts a variant** — a stop declined, a visit added, a different speed
  assumption — and no step places a stop twice.
- **A detour cost is derived or reported unknown**, never an offset reported as
  a cost.
- **procedure §6 and D-25 state the same ownership of a derived break.**
- **An area-granularity ending reads as a proposition to refine.**
- **The closing plan answers its request**, read off the run and not off
  `validate-plan`'s exit code: every mandatory stop and locked decision in the
  request record is in the plan exactly once or reported unresolved by name.
  Whether a stated interest was served is not read here (task 7). Pass 1 closed `complete` at exit 0 and was judged poor by the rider,
  which is the gap this criterion exists for (docs/plan/slice-7g.md task 6).
- **The closing run plans a request that states no day boundaries**, over the
  same track, through the mapped skill rather than by hand, and is compared
  against `runs/20261105T200405Z-single-day` — including the honest outcome if
  a variant-based plan is worse than the one the rider's own boundaries
  produced. It closes `complete` with `validate-plan` at exit 0, and
  docs/plan/slice-7a.md's and docs/plan/slice-7d.md's criteria are read on the
  same run (task 21). **A defect the run exposes is fixed inside it with a
  regression test**, which is docs/plan/slice-6a.md's discipline and the reason
  this slice ends in a run at all.

## Deliberately not in this slice

- **The stop and place models' consolidation**, beyond what task 11's
  replacement removes: docs/plan/engineering.md § *Stop and place models — the
  outlook*. This slice adds `StopCandidate` in a shape that extraction can
  move.
- **The `places` split** — three modules over one leaf, measured in
  docs/plan/slice-7a-map.md Part 2. `propose-stages` consumes two of the three
  clusters, so the ordering is a decision this slice records and
  docs/plan/engineering.md § *Code structure* owns.
- **A scoring weight over the fused view** — docs/plan/slice-8.md.
- **Multi-day beyond what a variant states.** What is shared between days
  (places, research, route bins) and what the per-day loop costs is undrawn
  (docs/plan/slice-7a-map.md R8), and a second route is docs/plan/slice-8.md.
  A loop track's double positions go with it: docs/plan/engineering.md
  § *Multi-day: what to settle before it is built*, with a day-relative
  position the rider gives.
- **The subtraction checkpoint and the end-of-day activity** —
  docs/plan/slice-7f.md.
- **Locks across request versions.** A version that drops or edits a
  `locked_decisions` line passes unchecked, against R-06. This is §10's work
  and goes to docs/plan/slice-8.md task 3, the first correction a run
  exercises.

## What it hands the slices after it

docs/plan/slice-8.md gets a request whose place kinds a check can read, for
the run its rider drives. docs/plan/slice-7b.md gets its scoring question separated from the
reporting view this slice consumes. docs/plan/slice-8.md gets `propose-stages`'
own constants, which belong in that slice's § *What it tests* — the register
docs/plan/slice-7a.md task 4 would have cut them from is dropped with it. docs/plan/slice-8a.md gets the stage boundaries stated rather than
inferred, which docs/plan/slice-7a.md § *What it hands the slices after it*
already promised it.
