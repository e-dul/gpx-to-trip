# Engineering improvements

Design notes for work not yet begun, each waiting for the slice that needs it.
Reference material, not a reading list. PLAN.md § Where the rest of the plan
lives says when this file is read.

A note here is deleted once the work is built and the reasoning has become a
`D-` entry (docs/specification/index.md §9 lists them). Restating it afterwards is the
duplication docs/vision.md forbids.

Prioritise these when they solve problems encountered during real runs,
rather than building them all in advance.

## Multi-day: what to settle before it is built

For the slice that plans multi-day. Each entry was noted 2026-11-11 and is
unverified; none blocks single-day planning.

- **A loop track gives a place two positions.** On a track that returns to its start
(`inspect-route`'s `start_end_distance_m` near zero), a place near the start is
  also near the end, so it has two valid positions along the route: km 0 and
  the last kilometre. Nothing has checked what projection keeps, whether a
  service gap or a density window across the start counts the place once,
  twice or at the wrong end, or whether a day ending at the start can reach
  it. Both example tracks are one-way (41 km and 86 km start to end), so no
  run could have shown it. Done when a loop track in a test fixture shows each
  of those three, and each is either correct or fixed with a regression test.
- **A position the rider gives relative to a day** — *on day 2, after 30 km*.
  §3.1 runs before day boundaries exist, so `resolve-stops` takes route
  kilometres only and the agent carries such a line unresolved, naming that it
  needs the day boundaries. What resolves it after §4 — the agent re-reading
  it against the chosen variant, or a tool converting it — is undecided, and
  converting it must never put a guessed position into a boundary.
- **A locked boundary** — *day 2 ends in Nowy Sacz* (example/request.full.json).
  §3.1 reads a locked line only as a stop, and a boundary is not one; and a town
  resolves since D-83 gave discovery a settlement, as a position. The
  owner's idea (2026-11-12): read it as a stop candidate of category
  `overnight` that stands for an *area*, and let `propose-stages` treat a
  resolved one as a fixed day end. Until this is settled, `propose-stages`
  carries such a line as an unplaced constraint with a warning
  (slice 7e (docs/plan/history.md) task 8).
- **Time near the overnight area** (owner, 2026-11-14). On a multi-day trip the
  buffer matters less — a day's contingency is absorbed by the evening — but a
  day should leave time for an activity near its overnight area. Slice 7f's
  spare-time rule asks about slack against the day's deadline with the buffer
  as its threshold; whether multi-day is that rule with the overnight area as
  the stretch the day ends in, or a rule of its own, is undecided.

## Observability and reuse

The run event log exists (D-06a) and is the evidence these items need. Build
them when the figures in it, or a real replanning session, show the need.

- [ ] Reuse a previous run's worker results when replanning the same track,
      rather than researching again. Needs `derived_from` in the manifest and a
      freshness policy, so a reused finding is not presented as newly verified.
      Until both exist, D-06d forbids the interim version: a run does not read
      another run's output at all, because nothing could record that it had.
      Harder than it reads: see docs/plan/future.md § *Does the cache extend to research?*, where
      the slice-3 runs show the freshness policy has to be per claim rather than
      per retrieval, because one page carries both a description that never
      changes and an opening time that changes without notice.
- [ ] **Profile where a run's tokens go, before trying to spend fewer.** The
      event log records duration per call and nothing records context cost, so
      the two resources this project actually spends are half measured. They
      diverge sharply: the `rest` probe cost 224 s and almost no tokens, while
      hand-assembling a day costs many tokens and no wall clock. A profile that
      shows both axes separates the slow work from the expensive work, and they
      are not the same work.

      Tokens are spent by the harness, not by the package, so nothing in
      `src/` measures this and nothing in it should try. The figures land in
      the run directory, where this project keeps its evidence — a usage record
      beside `events.jsonl`, written by harness configuration. Keyed by
      procedure phase, the vocabulary `append-note --phase` already defines,
      because "what did discovery cost" is the question and "what did message
      14 cost" is not.

      Four counters, not one: fresh input, cache creation, cache read, output.
      Prompt caching makes re-reading the docs at session start nearly free, so
      a single total would report startup as a major cost centre and prompt
      exactly the wrong edit — trimming the documentation a session needs.

      Per-call attribution is not available and the record has to say so: a
      tool result's cost appears in the following request, so the honest unit
      is a turn, and a per-call figure is an approximation from diffing
      cumulative usage. Good enough to find waste, not good enough to cite.

      The figure worth having is comparative, not a breakdown. A single run's
      split across prompt, docs and tool results is guessable. The same phase
      measured across runs says whether discovery is inherently expensive or
      whether one run read something it should not have. The one absolute
      number that would change a design decision is **context spent on evidence
      that did not reach the plan**: slice 3 put 406 candidates through
      discovery and six into the brief, and the cost of that discard is the
      quantitative argument for `rank-candidates` below that this file
      currently makes in prose.

      Recorded as profiling, never as a budget, and the intent stated next to
      the numbers. A target would push toward reading fewer artifacts, which is
      backwards for a project whose thesis is that figures come from evidence
      rather than memory.

### Tooling gaps the slice-3 runs exposed

Every ad-hoc script a planning run needs is a tool that should exist. Slice 3
was walked twice and needed four scripts plus a dozen one-line readers of the
run's own files; each is listed here with what it stood in for. The test for
whether one matters is not how awkward it was: **a figure that reaches the plan
or the report has to come from a tool, and a figure that only informs the
agent's judgement may come from a script but is never cited as evidence.** The
prominence ranking in the second run was the latter and is recorded as such.
The plan assembly below was the former, which is why it comes first.

- [ ] **Assemble a day, rather than hand-copying one.** Nothing between an
      `evaluate-day` response and a valid `Plan` is a tool. The skill forbids
      retyping a figure and says why — "neither `save-plan` nor `validate-plan`
      can catch it: one checks the structure, the other checks the plan against
      itself, so a consistently wrong figure passes both" — and that leaves
      hand-assembly as the single place in the whole workflow where a wrong
      number passes every check. Both runs used a ~150-line script to copy
      values across, which mitigates the risk without removing it. A tool
      taking the day's schedule response, its stops and its uncertainties, and
      emitting the `DayPlan`, removes the class of fault entirely. `save-plan`
      validates a draft; this is what would build one.
- [ ] **Re-derive `places.json` from a run's recorded raw responses, offline.**
      This is how the per-bin counting fix was verified against the real
      407-element answer without a live query, and it needed a script that
      monkey-patched `fetch`. It is also the honest half of the caching
      question: replaying recorded evidence to re-test our own parsing is not
      the same as replaying it as current fact, and only the first is safe.
- [ ] **Read a run back.** The run directory is the project's deliverable and
      no tool inspects it. Listing the tool calls with their durations, the
      notes by phase, the worker results and the plan versions was done three
      times with inline Python. Related to the event-log aggregation item
      above, but smaller and needed sooner: this is `cat` and `jq` today.
- [ ] **Show the query without sending it.** Diagnosing the `around` fault
      meant reading a query out of a closed run directory, because there is no
      way to see what `find-places-along-route` would send. A dry run would
      have shortened that investigation and costs nothing to the server.
- [ ] **Query what discovery found.** Named candidates within a radius of the
      track, candidates inside a span, counts per tag — all needed repeatedly
      to build a brief, all done by hand. `rank-candidates` below covers the
      ranking; this is the plainer need underneath it.
### Tooling gaps run 2 of slice 7e exposed

`20261113T203317Z-single-day` needed 24 ad-hoc scripts, read back
2026-11-13 against the rule above. They fall into three kinds: work the
procedure gives to code done by the agent, a response too thin to act on so a
large artifact was opened instead, and a write that takes a whole document to
change one field. The first kind comes first because its figures reached the
plan or the report; the second is the context cost behind the owner's 190k
token reading (slice 7e (docs/plan/history.md) task 21, run 2). Listed in the order
they would pay.

#### Code-owned work the agent did by hand

- [ ] **`save-report` emits the register, the checklist and the day table.**
      §9 says code emits the register and the checklist "so none of them can
      be omitted or paraphrased away"; `save-report` leaves both as `TO WRITE`
      markers, and the run's were typed from `plan.sources` and
      `plan.verification_tasks`. The day's figures and stop arrivals were
      pulled by script and retyped, hours converted to "h min" by hand. Emit
      one register row per `Source` (tier, status, `applies_to`) plus the
      workers' `failed_research`; one checklist line per verification task;
      and per day a figures table, each figure with its class from the
      pacing's `sources`, arrivals buffer-free and the buffer once. The prose
      frames them and does not restate them. Retyping is also where the
      run's arrival defect surfaced: a stop settled 3.4 km past its break
      keeps the break's arrival (run 2's lesson notes).
Querying discovery by stretch, category, tag or OSM id is the item *Query what
discovery found* above. This run needed it four times: research candidates,
food near the moved break, the twenty Żabkas in Świdnica the five
`resolve-stops` offered left out, and one place's tags and cache age.

The judgement drafts — research plan, selection, adjustment — are the right
shape and need nothing. Clock reads and provenance greps are bookkeeping.

### What the closing run of slice 7e found

`runs/20261114T110140Z-single-day`, read 2026-11-14 (slice 7e (docs/plan/history.md)
task 21, run 3; slice 7a (docs/plan/history.md) and slice 7d (docs/plan/history.md) § *The closing
run's reading*). The defect it found was fixed in the run (D-63 amended); these
are what it left.

- [ ] **Research does not reach a stop placed by decision unless a break is
      adjusted.** D-64 copies a merged candidate's sources onto a stop only in
      `adjust-variant`, so with no adjustment the fortress cites
      `osm-attraction-1` alone, and `claims_verified_or_leads` reads it as a
      lead beside the operator's hours in the plan's own sources.
      `propose-stages` reading the newest merged candidates for decided stops
      would close it. Open: `propose-stages` reads no merged candidates
      (checked 2026-11-20).
- [ ] **A draft a tool reads is overwritten at its fixed path.** The rows
      record `stops/readings.json`, `stages/selection-draft.json` and
      `plans/day-1-judgement.json` as parameters, and each was rewritten
      between versions. The content survives in each tool's output, but
      `plan-v1`'s row and `report-v1`'s header name a judgement file that now
      holds plan v2's. A tool could copy the draft it read into its own
      versioned name, or number the draft. Open: the drafts are still
      parameters at the agent's path (checked 2026-11-20).
- [ ] **A rider stop without minutes counts 0**, so the fortress visit and
      the lunch were asked after the first proposal and the stages were
      proposed twice. §1 asking a length for every named stop, or
      `resolve-stops` reporting a line with no minutes, puts the question
      before the first proposal.
- [ ] **A stated value has nowhere to carry its reading.** "Saturday" became
      2026-11-21. `save-request` refuses a field that is both stated and
      assumed, so the reading lives only in the plan's assumptions. Likewise
      `save-stop-candidates` takes no reason for the agent's choice of one
      Żabka of 26.
- [ ] **`save-report`'s header puts internal paths and the run id in the
      rider's report**, which §9 forbids. Belongs to the report redesign the
      owner deferred (slice 7e (docs/plan/history.md) task 21).
- [ ] **A worker overran its quota on parallel calls**: sights spent 6 of 5,
      having lost count. `worker_over_its_quota` recorded it; the worker
      definition could say to count before each batch.

### What the Bardo–Świdnica rider run found

`runs/20261114T144756Z-single-day`, a /plan-trip run driven by the owner as
rider, closed complete on plan v3 after two corrections (request v1 → v3),
read 2026-11-14. The run is untracked; the figures below are the evidence
until each item lands. Grouped by impact as first read, neither triaged nor
designed: an item is a finding, and where it may land is a proposal.

#### High: changed the plan or cost the rider a round

- [ ] **A correction rewrites `readings.json` in full.** Per round the
      readings were retyped, lines the correction did not touch included;
      nothing carries a reading forward between request versions. Re-reading
      after a correction is partly intended — a reading is the agent's
      interpretation of one request version — so what is open is carrying an
      unchanged line's reading, not skipping the re-read. The rest of what
      this run re-entered by hand has a home: stop decisions are kept by
      `resolve-stops` (D-55, `stop_decision_not_carried`); break adjustments
      keyed by number are answered by `break_id` and D-89's
      `settle_not_carried`; the request patched from the previous record is
      `save-request --amend` (D-42, amended 2026-11-17).

#### Medium: extra work or noise, plan unchanged

- [ ] **State the ride date's weekday.** The agent computed it by hand, and
      it is what exposed the Sunday problem. A-11's derived date could carry
      its weekday in the request response and the plan. Open: nothing in
      `src/` states a weekday (checked 2026-11-20).
- [ ] **No note phase for acceptance or close.** Skill step 10 wants a last
      note before `close-run`, and no `--phase` fits; `acceptance` was
      rejected by argparse outside the event log, so the failure left no
      trace and the run closed without its acceptance note. The corrections
      were also filed under `schedule` though a `correction` phase exists.

#### Low: friction

- [ ] The `propose-stages` and `adjust-variant` responses were read through
      ad-hoc summarising scripts; `--field` needs the paths in advance. A
      compact per-day stop table view would do (§ *Preprocess the run's large
      documents in the tools*).
- [ ] A before-ride visit's `arrival` is the riding start (09:20, the end of
      the Bardo walk), not the day's start (09:00).
- [ ] `day.stops` is not ordered by arrival: in stages-v2 the rule meal
      (11:43) is listed before the rider's resupply (11:31) at the same place.
- [ ] Year-less operator pages count as verified: forty.pl's "Nov–Mar" was
      given an `applies_to` covering the ride date. A D-29 policy question.
- [ ] Budget data point for A-17 and D-36: sights exhausted 12 of 12,
      services 5 of 5, and 23 of the 40-retrieval cap went unallocated.

What worked: the rule meal gave way to the rider's meal cleanly (D-63), and
the versioning kept three requests, five stop-candidate revisions and three
plans traceable.

### Tooling gaps the 8a run exposed

`runs/20261118T073335Z-single-day-alt`, slice 8a's first run
(docs/plan/history.md), read 2026-11-18. These are the ad hoc scripts the
coordinator wrote that no item above covers. The ones already covered gained
evidence and stay where they are:

- `save-report`'s register, checklist and day table (§ *Code-owned work the
  agent did by hand*): both reports' registers and checklists were typed, and
  v2's prose was patched from v1's by script.
- The places pass read as a whole (§ *Preprocess the run's large documents*).
- The ranking view and the research view: docs/plan/slice-8c.md 2.5. The
  worker result's cost: slice 8c 2.4, measured by docs/plan/slice-9.md
  § *A benchmark for the research workers*.

- [ ] **`save-request --amend` compares raw values.** It refused
      `default_start_time: "08:00"` against the stored `"08:00:00"`, and
      `resupply_every: {"km": 28}` against `{"km": 28.0, "minutes": null}`, as
      changes needing a quote. Compare the validated values instead.
- [ ] **A list field has one quote.** `stated` is a string per field, so each
      amendment to `stop_preferences`, `interests` or `mandatory_stops`
      re-quoted the previous version's words joined with " / ", built by
      script. Which quote stands for which item is lost. Options: a quote per
      item, or `--amend` appending to a list field's quote.

Not a tool gap, recorded so it is not re-found: `find-places-along-route`
prints progress on stderr, and the run's one unreadable response was the
coordinator merging the two streams.

### Preprocess the run's large documents in the tools

Measured 2026-11-13 on runs 1 and 2 of slice 7e. The run's large documents are
where the planner did its own preprocessing: it opened a 254 KB stage document
or a 584 KB places pass, filtered it with an ad-hoc script, and read the
result. Each script is work redone every run and a reading that can differ
from one run to the next. The aim is for the tool that writes a document to
hand back the preprocessed view, so the planner reads what it needs and reads
it the same way every time. The views themselves are in *Tooling gaps run 2 of
slice 7e exposed* above; this is what makes the documents behind them
expensive, and which fixes are cheap. Run 2's `stages-v3.json` is the reference
stage document: 254 KB on disk, 148 KB compact, 131 KB of it six variants.

#### Cheap: a change in the writer, nothing downstream decides on it

- The pacing copied into every day and the density windows stored per
  variant: docs/plan/slice-8c.md 2.5.
- [ ] **Flag a variant no rider would choose, in the response.** With no limit
      and no day count stated, run 2 got six variants over one to three days,
      three of them an overnight 1 km after the start or 650 m before the end,
      each 22–23 KB, each read and ruled out by hand in the selection. Since
      0.6.0 the `propose-stages` response carries each variant's
      `boundaries_km` and its compact `days`, so such a day is visible without
      opening the document (checked 2026-11-20). Left: a `shortest_day_km`
      beside `longest_day_km`, small; and whether such variants should be
      proposed at all — a minimum day, or only the natural day count when the
      request fixes none — a design question that stays one.

#### Larger: a change in what a document holds

- [ ] **A stop's `notes` restate its `placement`.** About 930 bytes of prose a
      stop, against about 400 for the `placement` it describes, and most of
      the prose is the same sentences on every stop: "which the rule did not
      read: a riding-time mark is the whole of what placed this stop…", "That
      is the normal case and not a sign the place is shut…", "Mapped in
      OpenStreetMap, which is not verification…". Every figure in it is a
      field already. Keep `notes` for what no field holds, and render the rest
      from `placement` where a person reads it — the report (slice 11). Still
      open on 2026-11-20: the repeated sentences are generated in
      `schedule.py` (the riding-time mark) and `stops.py` (the mapped-hours
      and OpenStreetMap sentences). A stored shape changes: a minor version.

### Systematic candidate selection

Discovery positions hundreds of candidates and a research brief can afford a
handful. Slice 3 chose six of 406 by hand, on criteria stated in prose, with
nothing able to check them — the selection is the least inspectable step in the
whole workflow, and it decides what the plan can possibly know.

**The rule is D-78's**, built in slice 8a: the stage-1
cut, cluster collapse, then an order by the rider's `interest_categories`
(D-53) and spread along the route, per topic. Not a score on the kept tags:
`heritage`, `ref:nid`, `wikidata` and `wikipedia` measure how completely a
place is mapped (measured below), and stay for stage 3's lookup and the brief.

- [ ] **Spread by a shallow pass rather than by spans.** D-78
      starts with equal spans filled round-robin. The improvement (owner,
      2026-11-17): a shallow research pass over many candidates at once,
      excluding the ones the deep pass covers, so spread is decided by what
      each place is rather than where it falls.
- [ ] **Bridge a one-kilometre gap between dense runs** in D-78's cluster
      detection, which leaves route 1's fortress and Fort Ostróg (km 16–17)
      two entries.
- [ ] Report a cluster as a candidate in its own right, not merely collapse it.
      A dense historic centre is an area worth an hour, which procedure §6 now
      prefers over committing the day to one place inside it, so the ranking
      has to be able to emit the area alongside the individual candidates and
      carry its measured density. This is the overnight rule (R-04) applied to
      sightseeing, and it needs a modelling decision first: `PlannedStop.at_km`
      is a point, an area spans kilometres, and there is no `from_km`/`to_km`
      on a stop. For a cluster at the route's end a point is adequate; for a
      town mid-route it is not. Slice 4 answers the modelling half with a
      `StopSpan` submodel; what stays open here is the ranking *emitting* the
      area alongside the individual candidates.

**The binned, joined view exists** (D-23). `find-places-along-route` writes `places/route-bins-<track>.json`
(`_write_route_bins`, src/gpx_to_trip/cli/places.py:349, `route_bins` in
src/gpx_to_trip/places.py:987): one row per kilometre carrying `ascent_m`,
`descent_m`, `net_m`, `min_elevation_m`, `max_elevation_m`,
`elevation_coverage`, per-category `counts` including `rest_sheltered`,
`riding_min`, and `rest_min_accrued`. Terrain and density are already joined,
in their own artifact beside the places, with `route/profile-*.json` left as §2
wrote it — and the join is a recorded decision, **D-23**, taken for exactly the
reason §6 needs it: "the reading a day is made from is terrain and density
together... Two files would leave that join to whoever read them.". So the view procedure §6 wants exists — and the next section is about
the fact that almost nothing reads it.

What a first ranking must not do, measured on the slice-3 re-run rather than
supposed. Scoring 406 candidates on `heritage`, `ref:nid`, `wikidata`,
`wikipedia` and `website` put Kościół Pokoju first — it holds the only
`heritage=1` on the route — and Fort Ostróg seventh, which is right. It also
put **Twierdza Srebrna Góra 39th**, the largest and most visitable site
anywhere on the track, because nobody has tagged it `heritage` or `ref:nid`;
and seven of its top ten sat in Świdnica at km 64.65. So the tags measure how
completely an object is mapped, which correlates with significance and is not
the same thing. A ranking is a candidate generator to be read, never an
ordering to be trusted: spread along the route and cluster collapsing have to
bind it, and the agent's departure from it is a legitimate outcome rather than
an error to be designed out. That is why slice 8a orders by priority and spread
and drops the score.

**Half of the reproducibility argument is answered, so a later session does
not re-derive it.** slice 6 (docs/plan/history.md) makes the research plan a run artifact — the topics,
their quotas and the candidate list each one was given, by OSM id — so *which
candidates were selected* is recorded and auditable without a ranking. What
stays unanswered here is the *rule*: a selection nobody can reproduce from the
data is still one person's reading of 406 candidates, and that is what
`rank-candidates` would fix.

### A settlement is a category, and may be the unit a decision is stated in

**Status: built in slice 8b** (closed 2026-11-18, docs/plan/history.md; D-83,
D-84). Kept here are the bound on its wording, because every slice that names
a place over an area answers to it, and what it left out.

**Three mapped restaurants are three mapped restaurants.** "You will find
something to eat in Srebrna Góra" is a claim about availability that nothing in
the run establishes: it asserts a place is open and trading on the ride date,
which is exactly the verification D-11, D-29 and L-08 refuse to assume from a
mapped tag. The honest form names what is mapped and what is unknown — *three
mapped food options, hours unknown* — and sharpens only as far as the data goes
with slice 6a (docs/plan/history.md)'s hours check: *two of three mapped as
open at 12:40, one unmapped*. A design that cannot keep the wording inside that
bound has not finished.

**A radius per `place` rank, for a town with no window: deferred.** Where a
town carries no D-27 window, slice 8b takes its facilities as those within
1.5 km of its node (decision 5), so a hamlet and a city take the same radius.
A radius per rank (city > town > village > hamlet) would fit their sizes, at
four fitted constants of the kind the label was chosen to avoid. Revisit when
a run shows the fallback admitting a neighbouring village's shop for a hamlet,
or leaving out a city's for a city.

**Administrative boundaries as membership: deferred, not rejected.** Slice 8b
takes a settlement as a label: a window's span says where the town is as the
route sees it, and a facility "in Świdnica" is one inside the spans labelled
Świdnica, or within 1.5 km of the node where the town has no window
(D-83). A boundary would replace both
approximations with the town's own extent.

- **What it would give.** Exact membership for "Żabka in Świdnica", whatever
  the town's size, with no radius standing in for a hamlet and a city alike.
  A locked day end — *day 2 ends in Nowy Sącz* (docs/plan/slice-10.md) —
  checked against the area the rider named rather than a point near it. And an
  overnight area named by the municipality it lies in.
- **What it costs.**
  - A boundary is a relation, and an Overpass area query over it is far
    dearer than the `around` statements D-24 budgets. It is also a second
    query shape beside them, with its own cost to measure.
  - The `admin_level` to ask is country-specific. In Poland a town and the
    rural gmina around it often share a name — gmina Świdnica holds villages
    that are not Świdnica — so a match on the name alone would admit them.
  - `addr:city` is no substitute: sparsely tagged, and on rural addresses it
    names the post town rather than the village.
- **When to revisit.** A run where span-or-radius membership puts a facility
  in the wrong town, or leaves one out that the rider meant. Or multi-day
  (slice 10), if a locked boundary needs the town's extent and the node is too
  far from the track to stand for it.

**A stop's label by the node radius, not the window: kept, watched.** Slice 8b
decision 2 labels a planned stop with the nearest `place` node within 1.5 km.
In run `20261118T172107Z-single-day` the lunch at Przystań. Tu (km 39.94) lies
inside the Bielawa window (km 36–40) but 1.7 km from the node, so it carries
no label though the rider wrote "lunch in Bielawa"; Twierdza Srebrna Góra
likewise (node at km 22.75). Kept as it is (owner, 2026-11-18,
pass 8b-1 P1-09): span-first labelling may cost more later. Revisit
when a run's report or a rider correction turns on a stop missing the town
the rider named.

**Minor kinds in a town itinerary: low priority, or on the rider's request.**
Slice 8b task 15 leaves D-78's minor kinds — memorials, wayside crosses and
shrines, artwork — out of the names beside a stop, and `rank-candidates`
cuts them from research. When the rider asks what to see in a town ("some
hints about things to see in bardo", "1h to walk around" in Świdnica), they
are part of the answer: listed after the ranked sights at low priority, or
first where the rider asks for them (a memorial, a statue). Evidence: run
`20261118T172107Z-single-day`, where Świdnica's attraction names were
memorials and the walk's suggestions came from the agent reading the pass by
hand; pass 8b-1 P1-10 (owner, 2026-11-18). Needs a home for
"what to see in this town" first. Today a town walk is a position whose
`considered` list is every category's named places by offset, minor kinds
included: replayed offline on 0.13.0, Świdnica's walk lists *Tomasz Stańko* and
*Uczestnikom walk o wolność…* ahead of the fort ruins.

### Daylight

Each day carries sunrise, sunset and civil dusk at its ends on its date, and
riding that ends after civil dusk is `finish_after_dusk`, a warning (D-75,
`clock.sun_times`). What is left:

- [ ] Decide whether a riding day has to end in daylight. The slice-3 plan
      finishes at 16:17 on 3 November at 50.8°N and passes every check; D-75
      now says so, as a warning in the day's schedule. A hard limit, a request
      field (a rider who carries lights), or the warning as the whole answer
      — the first two change what counts as a feasible day. Whichever it is,
      `validate-plan` re-checks it from the plan's own figures, as
      `hard_limits_respected` does: today the warning is only in the stage
      documents the plan was built from.

### Services research for small shops

Moved from slice 8a (docs/plan/history.md) on 2026-11-18 (owner). Web search for a small
shop's hours buys almost nothing: across slice 8a's 14 measured runs only a
chain's standard hours and the Sunday-trading calendar settled anything, and
its second run settled none of 5 services candidates. About 24k output tokens and 5 retrievals bought one chain-level
lead, and that lead came from the prefetch, not from a search. To decide,
for funnel B:

- whether a chain's published standard hours, taken by the prefetch, settle
  `hours` as a lead with no worker retrieval;
- whether an unnamed or unchained shop gets any web retrieval at all, or goes
  straight to a verification task;
- whether the services topic is delegated only where a day turns on a single
  shop (a `dependency`), and the rest is the stretch rollup.

docs/plan/slice-9.md § *A benchmark for the research workers* is how a
change here would be measured.

## What a day's stop time may contain

What a day's stop time is for, and what may be counted inside it. D-38, D-39
and slice 8d's D-85–D-90 answer most of it; the notes below are what is
left, and a slice taking one reads the others first. The two-minute stop, the
buffer's shape and the routed detour are in docs/plan/future.md § Engineering,
not scheduled.

### What slice 8d left out of stop placement

Slice 8d (docs/plan/history.md) built the rider's rhythm, one merge of marks
and the detour as time, and left these out. Each needs a run that shows it
matters before it is designed.

- **A meal stated by the clock alone** ("lunch around 13:00"). A meal's length
  alone is `rider.meal_minutes` (D-54) and a meal at a place is a stop line;
  a time has no field.
- **How many meals a day holds.** The effort model puts one every two counted
  hours (A-12), so a rider's "a **single** stop for a major meal" holds only on
  a day of four counted hours or less (slice 8d's closing run, route 2).
- **A gap check between breaks** against the effort model: totals only for now
  (L-11).
- **A rule break put to the rider as a question** rather than placed (P14): the
  merge folds it, and the floor's shortfall is the one proposition (D-85).
- **The overnight area's detour** stays `0.2 × along + 2 × offset` (D-49).

### The final hour's rules are to be reviewed together

Raised 2026-11-12 (owner), while designing `propose-stages`, which applies them
once per day. Today A-12 excludes each day's final hour of riding from the stop
budget, excludes the climbing inside it with it, and places no break in it:
breaks fall only at hour marks inside the counted stretch (`RestModel.
unbroken_tail_h`, `derive_stop_plan`, D-14), and D-39 reads the same thought at
the day's edges. The owner's reading: **a break near the end can be the one that
matters.** A rider who has ridden three hours without a stop and has an hour to
go is not safe to send on because the last hour is "unbroken" by rule —
fatigue, light, weather and a long climb before the finish all make a late break
necessary. So whether a break is placed should depend on how much riding and
climbing has accrued since the last one, not on a fixed tail.

What a review has to settle, together rather than one rule at a time:

- **The condition for a late break.** Riding time or climbing accrued since the
  previous break, against a threshold; or the hour marks kept and the tail
  shortened; or the tail kept for the budget and dropped for placement.
- **Whether the budget and the placement stay one rule.** Today the excluded
  hour carries neither budget nor break; a late break with no budget behind it
  would take time from earlier breaks or exceed the budget.
- **What else bears on it**: a final climb (the excluded hour's climbing is
  exactly what a late break would rest), the day's finish against daylight
  (§ *Daylight*), and L-11 — the budget is a floor, so a late break the rider
  wants is already allowed above it.
- **What it changes**: every day's budget and finish time, and so every limit
  verdict in `propose-stages` and `validate-plan`; D-14, D-39, A-12 and the
  `derived_stop_outside_the_ride` warning move together.

**The first hour is the same question from the other end** (slice 8's second
route, both runs). The hourly mark places nothing before the first riding hour
however dense the start is, and the second route's densest stretch was its
first 3 km — Żmigród castle and park, `peak_ratio` rest 7.68 and natural 7.59 —
offered to nobody; the rider added a before-ride walk themselves in the second
run. A review of the final hour reviews the first with it: what places a break
should be what the stretch holds and what has accrued, not a fixed mark at
either end.

A-12 is provisional and this is a reason of the kind its trigger names. It is
not decided here: the review needs a real ride's evidence or a rider's stated
pattern, and until then the rule stands as built.

## Code structure

### Stop and place models — the outlook

Counted 2026-11-12. **Twelve stop classes and six that identify a place**, each
added by the slice that needed it:

| Layer | Classes |
|---|---|
| `models`, on the wire | `PlannedStop`, `StopAlternative`, and its components `StopSearch`, `StopWeight`, `StopHours`, `StopPlacement`, `StopSpan` |
| `schedule` and `stops`, internal | `StopPlan` (its stops are bare `dict`s), `StopAddition`, `StopPosition`, `StopMatch`, `DecidedStop` |
| place identity | `Place`, `Candidate`, `CandidateFinding`, `MergedCandidate`, `ResearchCandidate`, `NearestCandidate` |

slice 7e (docs/plan/history.md) task 3 adds `StopReading`, `StopCandidate`, its three
outcomes and the alternative it considered.

**What is not the problem.** `StopSearch`, `StopWeight`, `StopHours`,
`StopPlacement` and `StopSpan` are components of a `PlannedStop`; composition
is the right shape.

**What is.** Two tangles:

- **One fact, six shapes.** The OSM reference is required in some place
  classes, optional in others, absent from `NearestCandidate`; a position is
  filled by code in some and accepted from the caller in others
  (the slice-7a map (docs/plan/history.md) C3).
- **One stop's lifecycle, stage by stage, in parallel types.** A rule-derived
  `dict`, then `StopPosition` / `StopMatch`, then `DecidedStop`, then
  `PlannedStop` or `StopAddition` — a dataclass and a pydantic model for the
  same stage beside each other.

**The outlook, in the order it can land:**

1. **The stop lifecycle collapses with slice 7e (docs/plan/history.md) task 11.**
   `StopMatch`, `DecidedStop`, `StopAddition` and the `dict` stops exist for
   `evaluate-day` and `match-stops`, which that task replaces. What is left: a
   `StopCandidate` on the request side, a `PlannedStop` with optional
   components on the plan side, joined by `candidate_id`.
2. **One place reference, as its own slice after 7e**, once every consumer
   exists: a `PlaceRef` (`osm_type`, `osm_id`, `category`) and a resolved
   `PlaceOnRoute` (label, `at_km`, `offset_m`, always filled by code from the
   pass), carried by `Candidate`, `ResearchCandidate`, `MergedCandidate`,
   `StopCandidate`'s place outcome and `PlannedStop`'s join fields. It removes
   C3.
3. **Until then, a new place-carrying model uses `Place`'s field names**, so
   the extraction is a move and not a rename. `StopCandidate` is the first.

### The handlers take the shape docs/development/tools.md § How a command is built states

Owner, 2026-11-14; scheduled as slice 8c Part 3 item 1 d, for what 1 a
left. Every handler becomes
parse, resolve, call, wrap: a check or a calculation a handler holds moves to
the core module it is about, and the handler keeps the parser, the run reads,
the call and the envelope. 1 a moved `research.worker_result_issues` out of
`cli/plan.py` and made the core's file input and output a test; the rest is
here. Measured 2026-11-21, 24 functions in `cli/` over `HANDLER_LINES` (60):

- **Logic in the command line**, the first to move: `cli/places.py`
  `_service_stretches` 105 and `_place_issues` 63; `cli/plan.py`
  `_write_briefs` 101.
- **Handlers that still compute**, longest first: `_handle_find_places` 239,
  `_handle_save_worker_result` 204, `_handle_rank_candidates` 193,
  `_handle_save_plan` 185, `_handle_prefetch` 181, `_handle_propose_stages`
  172, `_handle_save_research_plan` 168, `_handle_merge_research` 161,
  `_handle_select_variant` 125, `_handle_save_request` 117,
  `_handle_query_places` 116, `_handle_save_report` 115; ten more between 61
  and 85.
- **Parsers and writers** (`_add_find_places` 97, `_log_query` 62,
  `_write_route_bins` 61) can stay long: declaring options and writing a
  document is the command line's job.

**Done when** no handler holds a check or a calculation, each moved one tested
in its core module's test file. The budget stays a warning, not the measure.
Re-measured when the work starts, not taken from this list.

**Progress.** `cli/places.py`, 2026-11-21: its checks, policies and
arithmetic are `discovery` (new) and `resolve`; a core function refuses an
input by raising `result.Refusal`, which `main` turns into the same
`input_error`. `_handle_find_places` (242) is what is left of it: the fetch,
the writes and the event log, an orchestration of I/O the core may not do
(the file rule, and `cli.places` alone imports `overpass`). Next: `cli/plan.py`,
then `research`, `stages`, `run`. Package 0.22.4, a patch; a replay of
`20261120T075846Z-single-day-alt` against the previous commit gave identical
responses and documents for every places command (20 calls).

`cli/plan.py`, 2026-11-21: a worker result's review is
`research.review_worker_result`, with the prefetch a brief takes and the
merge's counts; what saving a plan computes, and `export-days`' boundaries,
are `assemble`; the report's issues and sections are `report`;
`TripRequest.date_of` is a day's date. A replay of the same run against the
places commit (25 calls, 17 documents written) matched but for wall-clock
figures. It could not reach `save-plan`'s selection path: the run's 0.14.0
proposal carries a field the models no longer accept, so the settles and the
judgements are covered by unit tests only. What the plan handlers keep is
reads, writes and the response: `_handle_save_research_plan` 168,
`_handle_save_plan` 161, `_handle_merge_research` 156,
`_handle_save_worker_result` 148.

`cli/research.py`, 2026-11-21: the day a ranking is for, its issues and
`query-ranking`'s checks are `ranking`; which candidates a prefetch fetches,
each fetch's source record and entries and the failed-fetch issue are
`prefetch`; the merge window is `stages.merge_window_km`, which the stops'
fold already computed the same way. A replay against the plan commit (12
calls, 46 documents) matched but for elapsed times, `prefetch-references`
answered from the run's 22 recorded raw responses. `rank-candidates` stopped
at the 0.14.0 selection, as `save-plan` did.

`cli/stages.py`, 2026-11-21: what the stage commands decide is `variants`
(new): the proposal's checks and figures (`propose`), §4.1's readings, a
selection's checks, the research an adjustment waits for, a break and its
reach; a proposal's pacing is `variants.proposal_pacing`, which three modules
repeated, and `stages` dates its days through `TripRequest.date_of`. A replay
against 07a0364 that started from a fresh `propose-stages` reached what the
0.14.0 proposal had blocked -- `select-variant`, `adjust-variant`,
`query-break`, `rank-candidates` and `save-plan` built from the selection and
its adjustment: 17 calls and 10 documents, identical but for `created_at`.
Package 0.22.5. Then the response's views of a variant, its summary and its
day rows with their quoted durations, moved to `variants` too (0.22.6; the
stage chain replayed again, 9 calls, identical). Left: the run group.

## The interface

### Options declared more than once

**Measured 2026-11-09, out of slice 7a (docs/plan/history.md) task 6.** That task added
`--field` once for every subcommand rather than as an entry per command
(D-02e), on the owner's rule that multiplying a common option into per-command
entries is obsolete. The same reading found four other flags already
multiplied:

| Flag | Declared in | What repeats |
| --- | --- | --- |
| `--places` | `cli_day`, `cli.places`, `cli.plan` (3 commands) | the flag, `default=None`, and *"a places.json from find-places-along-route (default: the run's own)"*; each help then states why that command reads it |
| `--ascent-threshold-m` | `cli_day`, `cli.places`, `cli.route` | the flag and its default |
| `--day` | `cli_day`, `cli.plan` | the flag and its default |
| `--bin-km` | `cli.places`, `cli.route` | the flag and its default |

`--run` is the counter-example and the pattern to copy: one
`cli.support.add_run_option(parser, required=...)`, five call sites, one
sentence of help with the required/optional half chosen by the argument.

**What it would be: `add_places_option(parser, why)` and its three siblings** —
the flag, the default and the shared clause in `cli.support`, the per-command
reason passed in, because that reason is genuinely the command's and is the
reason these were not shared in the first place. It ends in no run, so it is
not slice work; it is PLAN.md § 3.5's *"review tool names, descriptions,
inputs, outputs and error messages"*, which is still unticked and is the sweep
this belongs to.

## Runtime and integration

### The command line is a large share of the work

Owner's observation, 2026-11-13: the CLI feels like a burden next to a graph
runtime such as LangGraph. Measured the same day: the `cli_*` modules are 4,324
of the package's 17,979 lines, 24%, and every new step pays for a parser, a
handler, a response envelope, `--run` recording and containment before any of
its logic runs. What it buys is what docs/specification/index.md §4.5 and AGENTS.md
require — core logic usable without an LLM or an agent framework, every call
recorded in the run, the harness swappable — and §4.6 sets the bar for
changing runtime: a concrete limitation, the behaviour required, the smallest
alternative tested. Not a decision; a candidate for when one of those is
named. Two cheaper steps come first and reduce the share either way:
the checks out of the handlers (docs/plan/slice-8c.md Part 3 item 1 a, done) and the command reference
generated from `--help` (docs/plan/slice-8c.md, the tools manual).

**Where the cost actually is, and two alternatives aimed at it.** A graph
runtime would replace the orchestration — today the skill and the harness —
not the tool boundary: a graph still needs typed inputs per step and a record
of each one, so the envelope and the recording would be rebuilt as nodes and
checkpoints. The 24% is per-command plumbing, and two changes target that
directly, both reusing everything below the command line:

- **Declarative commands.** One decorator per command, generating its parser,
  `--run` handling, containment and envelope from the core function's
  signature and its models, so a new step is its core function plus a line.
  It stays harness-agnostic and keeps every call recorded, which is what §4.5
  asks. The cheapest of the three, and a natural end state for the thin
  handlers (§ *The handlers take the shape*).
- **An MCP server over the same core.** The tools' input schemas come from the
  pydantic models the core already has, with no argparse; the harness still
  orchestrates; the run recording moves into the server's call wrapper. It is
  the step §4.6's *Consider MCP when sharing domain tools across clients*
  already names, and it would make the CLI one client among others rather than
  the only door.

Neither is chosen. The bar is §4.6's: name the concrete limitation first —
the share of new-step work spent on plumbing is the measurable one — then try
the smallest of these against it.

- [ ] Evaluate Agent SDK or explicit graph orchestration if the initial
      harness becomes limiting.
- [ ] Consider MCP when sharing domain tools across clients becomes useful.
- [ ] Add provider adapters when a second provider is actually needed.
- [ ] Improve structured logging while protecting private trip data.
- [ ] Add packaging or deployment options when someone needs to run the
      project outside the initial development environment.

