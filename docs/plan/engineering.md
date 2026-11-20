# Engineering improvements

Design notes for work not yet begun, each waiting for the slice that needs it.
Reference material, not a reading list. PLAN.md § Where the rest of the plan
lives says when this file is read.

A note here is deleted once the work is built and the reasoning has become a
`D-` entry in docs/specification.md. Restating it afterwards is the
duplication docs/vision.md forbids.

Prioritise these when they solve problems encountered during real runs,
rather than building them all in advance.

## Reliability

- [ ] Improve handling of failed, interrupted, and partially completed runs.
- [ ] Add bounded retries and clearer recovery paths.
- [ ] Reject stale worker results after requirements change.
- [ ] Improve dependency tracking for local plan corrections. *Detection is
      built (D-56, `runs.superseded_inputs`): a plan names which of its inputs
      have been revised. Re-deriving only what a correction touches is not.*
- [ ] Add restart/resume support where session continuity is insufficient.

### Multi-day: what to settle before it is built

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

- [ ] Aggregate the event log: calls per command, durations, response sizes,
      and recurring issue codes. Deferred until there are real runs to
      aggregate; the raw log is readable in the meantime.
- [x] Cache the Overpass lookups along a track (D-20), with a per-query event
      in the run log (D-21). Only the lookups are cached: deterministic
      recalculation is cheap and reproducible, so caching a tool's output would
      add staleness risk for no gain.
- [ ] Reuse a previous run's worker results when replanning the same track,
      rather than researching again. Needs `derived_from` in the manifest and a
      freshness policy, so a reused finding is not presented as newly verified.
      Until both exist, D-06d forbids the interim version: a run does not read
      another run's output at all, because nothing could record that it had.
      Harder than it reads: see *Does the cache extend to research?* below, where
      the slice-3 runs show the freshness policy has to be per claim rather than
      per retrieval, because one page carries both a description that never
      changes and an opening time that changes without notice.
- [ ] **Compare two versions of a day or a plan, and say what differs.** Slice
      5 makes a day versioned rather than overwritten (D-13's rule one step
      earlier), which is what makes the question askable; nothing answers it.
      The reader today is a person diffing two JSON files, which shows every
      changed figure and none of the reasons. What a comparison has to say is
      which stop moved, which place a stop took instead, and which figure
      changed as a consequence — the last being derived, so a comparison that
      lists it beside the others invites reading an effect as a decision.
      Merging two versions is a further step and waits on this one: nothing
      can merge what it cannot describe.
- [ ] **The manifest says which documents produced a plan version and a
      report.** Proposed by the project's owner, 2026-11-09, as the general
      form of the artifact-naming defect rather than a fix to it. Today the
      manifest is a flat artifact list with no relations
      (`run_id`, `created_at`, `tool_version`, `source_commit`, `status`,
      `inputs`, `artifacts`, `closed_at`), plans are versioned
      (`plans/plan-v1.json`, `-v2`) and **the report is not** — one
      `report.md` at a fixed path, overwritten by the next one — so a run
      holding two plan versions cannot say which plan the report describes,
      let alone which places pass, schedule or worker result each version was
      built from. `propose-areas` overwriting its artifact per call
      (pass 2 (docs/plan/history.md) § *Smaller things*) is one instance of the same
      absence.

      The decision: every tool call's output is addressable and nothing is
      overwritten; the manifest carries the mapping from those documents to
      the plan version built from them, and from a plan version to the report
      that reports on it; the report is versioned with it. A planner decision
      log is attached to the same mapping later, so a past iteration can be
      opened and read as what was decided from which data. Procedure
      § *Working notes* states the obligation; this entry is the mechanism.

      What it unblocks, which is why it is not cosmetic: discovery may then run
      several times with different parameters and D-22's refusal can go; a §9
      figure traces to a saved artifact
      (slice 7c (docs/plan/history.md)); and a §10 correction can show what differed
      between two iterations rather than between two files that happen to be
      on disk.

      Open: the keying scheme — per-call sequence against a digest of the
      call's parameters — and whether this is the same `derived_from` the
      cross-run reuse item above needs or a second relation beside it. Cost of
      repeated passes is deliberately deferred.
- [ ] Group runs above the run directory when more than one trip is planned at
      a time. A-08 assumes one; until that breaks, the timestamped run id and
      the manifest status are enough.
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
- [x] **Bound a request by its statement count** — done, D-24, and the
      per-category chunk width it was first written as is not needed: with the
      budget global and the width derived, there is no per-category parameter
      left. It cost `food` and `rest` their cached entries and kept
      `attraction`, `supplies` and `water`, the budget having been set to
      water's proven 304.

- [ ] **The cache location follows the run, which makes a cold cache silent.**
      `_places_cache` derives `.cache/overpass` from `run.path.parent`, so a run
      created under a different `--runs-dir` — a scratch directory, a second
      checkout — shares nothing with the warm cache and re-queries every
      category live, with no indication beyond the timings that it is doing so.
      That cost about four minutes of needless querying on 2026-11-03. The
      sharing rule is right and the default is right; what is missing is that
      a miss on a query some *other* cache root holds is invisible. Options: an
      `--cache-dir` default anchored to the repository rather than to the runs
      directory, or a line on stderr naming the cache root at the start of a
      call, which is the cheaper half and would have caught this immediately.

- [ ] **Back off properly on a gateway fault.** `DEFAULT_RETRY_AFTER_S` is 5,
      and a 502 or 504 from the public endpoint means its queue is full — the
      server's own status page asks for exponential backoff, doubling. A retry
      five seconds later hits the same full queue and then the whole category
      is given up on, which on 2026-11-03 cost three attempts at `rest` chunk 2
      and left the category unusable while the query itself was fine. 429 is
      different: it carries `Retry-After` and that is already honoured. What
      this wants is a longer, doubling delay for the gateway statuses, and
      probably more than one retry, since the cost of waiting is far below the
      cost of re-querying a category from scratch.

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
- [x] **`save-plan` fills `request` and `sources` from the run.** Built in
      slice 8: D-56's amendment *What the run holds is filled, not retyped*
      (`sources_filled`, 0.5.0). The draft's
      request was copied from the newest request record and its sources
      merged by script from the discovery register and every worker result —
      the helper script the skill forbids, with nothing checking it is
      complete: plan v2 needed round 2's worker sources added by hand. The
      draft would then carry only `title`, `assumptions`, `open_questions` and
      `verification_tasks`.
- [x] **The candidates in reach of a break, from code.** Built in 0.6.0 as
      `query-break` (slice 8c § *Top priority*). When the faster pace
      moved the meal break to km 36, the agent scanned the places file and
      computed D-31's reach cost itself (Tkalnia 1150 by hand, 1149.6 by the
      tool). The area-based variant holds each break's options, but nothing
      returns them for a break of the selected variant. Either `adjust-variant`
      reports per break the candidates in reach with cost, weight and hours
      reading, or a read-only view by day and break does.

#### Responses too thin to act on

- [x] **A compact day in `propose-stages` and `adjust-variant` responses.**
      Built in 0.6.0: each response's `days`; `within_budget: false` was
      already the warning `decided_stop_beyond_reach_budget` (0.5.0).
      `propose-stages` returns per-variant figures only, so the day's stops
      were read out of `stages-v<N>.json` (227–254 KB, six variants, three of
      them degenerate) in four scripts; `adjust-variant` returns one line, so
      the adjusted day was read out of `adjustment-v<N>.json`. Per day: stop
      name, kind, km, arrival, minutes, reach cost, hours reading — and
      `within_budget: false` as an issue (Tkalnia's overrun was silent).
- [x] **`validate-plan`'s check list is unreadable as returned.** Built in
      0.6.0: each check is `{check, outcome, message, detail}`. A script
      reading `data.checks` printed nothing for any check's name or outcome;
      only `issues` was read. Shape it `[{check, outcome}]` or document it in
      `schema`.
- [ ] **The discovery source id per category in `find-places-along-route`'s
      response.** The briefs needed `osm-food-1` and `osm-attraction-1`, read
      from `sources-<NNN>.json`. A research plan could also carry it per
      candidate, as it already fills name and kilometre.

Querying discovery by stretch, category, tag or OSM id is the item *Query what
discovery found* above. This run needed it four times: research candidates,
food near the moved break, the twenty Żabkas in Świdnica the five
`resolve-stops` offered left out, and one place's tags and cache age.

#### Writes that take a whole document

- [x] **A request correction as a delta.** Built in 0.6.0 as
      `save-request --amend` (`request-amendment`). v2 and v3 were made by loading v1,
      editing `rider`, `mandatory_stops`, `notes` and `stated`, and saving;
      `notes` grew by concatenation and a sentence made false by the
      correction had to be scrubbed by hand. `save-request --amend` taking the
      changed fields with their quotes would leave a stale quote visible
      rather than edited away. Separately, "finish ~17:00, preference" had no
      field and lived in `notes`, where nothing reads it — a model gap, not a
      tool gap.
- [x] **Settle one stop line.** Built in 0.6.0 as `settle-stop`. Two unresolved lines were settled by editing
      `outcome` in the whole `stop-candidates-v<N>` document, building a full
      `PlaceResolution` the tool then refills from the pass.
      `settle-stop <candidate_id> --place node/ID` or `--position KM`.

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
      would close it.
- [ ] **A draft a tool reads is overwritten at its fixed path.** The rows
      record `stops/readings.json`, `stages/selection-draft.json` and
      `plans/day-1-judgement.json` as parameters, and each was rewritten
      between versions. The content survives in each tool's output, but
      `plan-v1`'s row and `report-v1`'s header name a judgement file that now
      holds plan v2's. A tool could copy the draft it read into its own
      versioned name, or number the draft.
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
- [ ] **`claims_have_sources` warns on a rider's own position stop** — the
      1 h walk at the route's end has nothing to cite. A stop whose candidate
      is a rider position is user-provided, not an unsourced claim.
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

- [ ] **Research ran before the rider chose; funnel it.** The sights worker
      spent 12 of 12 retrievals on six candidates the agent picked. The rider
      then chose differently: the Church of Peace dropped out, and the
      fortress became 10 minutes outside, which needed no research. The v3
      meal at Bielawa lake rests on food nobody researched, and a correction
      that creates a new dependency has no cheap path back into §5. The first
      stage costs nothing: `heritage`, `wikidata` and density windows alone
      produce the same list (fortress, Church of Peace, Krzyżowa, Bardo).
      What is new beyond § *Research is staged* (stages 2 and 4) and
      § *Systematic candidate selection* (`rank-candidates`): the ranked list
      is a rider-facing recommendation list. It has to read
      `interest_categories` and not only tag prominence: this rider's "time
      outside and activity" points at viewpoints, trails and lakes, which are
      tagged less richly than monuments. *Owner's observation.*
- [ ] **Ask before the expensive pass, plan cheap steps on defaults.** The
      date (a non-trading Sunday) and the time the rider gives to visits
      changed what research was worth; both were asked after it. Procedure §6
      says to put such a question before the expensive pass, but the skill
      goes from `select-variant` straight to the briefs. Proposal: inspection,
      discovery, staging and resolving stops run on labelled assumptions; at
      most three questions, each carrying its default so "ok" is an answer,
      wait only in front of §5 and only where the answer changes what is
      retrieved or the day's shape. Combined with the item above, the first
      message after discovery is the recommendation list plus those
      questions. That would have collapsed v1 → v3 into about one version.
      *Owner's observation: borderline, since asking for everything up front
      annoys.*
- [x] **The break model makes average decisions.** Answered by slice 8d
      (D-85–D-90, docs/plan/history.md). *Owner's observation.*
- [ ] **"5 min per hour" became 3-minute breaks.** The budget was
      3.31 counted h × 5 = 16.6 min, plus a climbing surcharge of about
      19 min, for 36; the 30-minute meal came out of it, leaving 6, split
      2 × 3 (src/gpx_to_trip/schedule.py:140-164). The rider stated a
      pattern, not a rate for the meal to draw on. The pacing also
      contradicts itself: the speed side charges no climbing for a rider's
      own average ("already contains it"), while the rest side adds the
      surcharge on top of the rider's own rate. Decide what
      `rest_minutes_per_hour` means, together with § *A derived budget is a
      floor* (L-11).
- [ ] **A country's trading rules are invisible to the hours reading.**
      2026-11-15 is a non-trading Sunday in Poland. The placement reading
      marked the abc at km 29.6 open from its mapped `Su 10:00-17:00`, and
      Dino at km 34.1 is mapped `Mo-Su 06:00-23:00` against the law. Only the
      agent's background knowledge raised it, and settling the date cost
      5 retrievals. Where it lands is open: a check on a Sunday-dependent
      stop, or a table of trading Sundays per year. Beside
      § *A settlement is a category*'s petrol station item: the Orlen at
      km 45.2 was found through its `shop=convenience` tag.
- [x] **A places query, recorded in the run.** Built: `query-places`, 0.5.0.
      Per break remains: docs/plan/slice-8c.md.
- [ ] **A correction rewrites `readings.json` in full.** Per round the
      readings were retyped, lines the correction did not touch included;
      nothing carries a reading forward between request versions. Re-reading
      after a correction is partly intended — a reading is the agent's
      interpretation of one request version — so what is open is carrying an
      unchanged line's reading, not skipping the re-read. The rest of what
      this run re-entered by hand has a home: stop decisions are kept by
      `resolve-stops` (D-55, `stop_decision_not_carried`); break adjustments
      keyed by number are answered by `break_id` and D-89's
      `settle_not_carried`; the request patched from
      the previous record is § *A request correction as a delta*, in
      docs/plan/slice-8c.md.

#### Medium: extra work or noise, plan unchanged

- [ ] **A name plus an exact kilometre does not match.** "abc" at
      `at_km: 29.59` came back unresolved among six abc shops, though only one
      is within D-31 reach of that kilometre; "Pałac" at 56.491 went the same
      way. This is D-55 as written (src/gpx_to_trip/resolve.py:244 reads the
      kilometre only for a single object with the name). Consider amending
      D-55: one same-named object within reach of a given kilometre is a
      match, since the rider has already done the judging.
- [ ] **Two warnings carried every round.** `claims_have_sources` flags the
      rider's own Bardo and Świdnica walks, positions with nothing to cite;
      `claims_verified_or_leads` flags 3-minute rule breaks at a viaduct or a
      palace. Both are true, and both teach a reader to skip warnings. Exempt
      rider-given positions, and rule breaks carrying no time-critical claim.
- [x] **Daylight, again.** On 15 November the plan's riding ends at 15:44
      including the buffer, and the plan could only carry "check sunset".
      Built: D-75 (§ *Daylight*).
- [ ] **State the ride date's weekday.** The agent computed it by hand, and
      it is what exposed the Sunday problem. A-11's derived date could carry
      its weekday in the request response and the plan.
- [ ] **Nothing checks report prose against the plan.** A hand-estimated
      passing time reached v1 and was caught only on rereading. The register,
      hand-written in v1 and copied into v2 and v3, is slice 11's
      (§ *Code-owned work the agent did by hand*); a day table emitted from
      the plan there would keep a retyped time out, and whatever prose is
      left unchecked after it is this item. The sources half is built
      (D-56, `sources_filled`).
- [ ] **No command renders a research brief.** The skill says a brief is read
      back from the research plan; both were assembled by hand from the
      places tags (website, mapped hours, source id).
- [ ] **No note phase for acceptance or close.** Skill step 10 wants a last
      note before `close-run`, and no `--phase` fits; `acceptance` was
      rejected by argparse outside the event log, so the failure left no
      trace and the run closed without its acceptance note. The corrections
      were also filed under `schedule` though a `correction` phase exists.
- [ ] **The purpose reading was not put to the rider.** For the v3 meal at
      Jezioro Bielawskie (a lake for a meal), `propose-stages` listed
      Przystań. Tu, Tkalnia and Spóźniona Kawa with `rider_stop: true`; skill
      step 4 says to ask the rider which to plan before research. The agent
      carried them as a verification task instead. Nothing fails when the
      step is skipped: either a check (a rider stop with purpose alternatives
      and no stop-candidates revision after it) or the step stays judgement.
- [x] **Towns stay positions.** The Bardo and Świdnica walks resolved as km 0
      and the track's end. Built: a town line resolves to the town (D-83),
      0.12.0, and a kilometre beside it wins, 0.13.0.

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

- [ ] **A ranking view.** `rank-candidates` returns the top 15 of each topic.
      Finding ranks 16–29 to refill the slots the rider's "fewer ponds" freed,
      and why a named viewpoint (Platforma widokowa) was absent, took two
      scripts over `ranking-v1.json`: it sat in cluster `cluster-km-24-25`,
      represented by the museum. Wanted: the whole order per topic, and per
      ref its rank, cut reason, cluster and representative. `query-places`
      already has the shape (`--name`, `--tag`, `--field`).
- [ ] **What research returned, per candidate.** `merge-research` and
      `save-worker-result` return counts. Each candidate's claim statuses,
      the workers' `failed_research`, `not_researched` and the per-candidate
      spend were read out of `merged-candidates-v1.json` and both results by
      script, for the rider's summary and the report. Per candidate: name,
      km, each claim's status and value, sources, and the failures naming it.
- [ ] **`plan_inputs_are_current` names a root, not the path.** It flagged
      request v1 and v3 against a plan on v4. Finding that `ranking-v1` (on
      v1) and the stop-candidate lineage (through v3) were the cause took a
      script over `manifest.json`. And a recorded reason cannot clear the
      warning, so it carried into round 2. It belongs with § *Two warnings
      carried every round*, in § *What the Bardo–Świdnica rider run found*.
      Wanted: the chain from the plan to each stale document, and a check that
      a revision changed a field the stale document's tool reads
      (`rank-candidates` reads `interest_categories` and `resupply_every`, not
      `interests`). Repeated in `20261118T111127Z-single-day-alt`: request v4
      changed only one stop line's minutes, and plan v2 still carried the
      warning against request v1 and v3.
- [ ] **`save-request --amend` compares raw values.** It refused
      `default_start_time: "08:00"` against the stored `"08:00:00"`, and
      `resupply_every: {"km": 28}` against `{"km": 28.0, "minutes": null}`, as
      changes needing a quote. Compare the validated values instead.
- [ ] **A list field has one quote.** `stated` is a string per field, so each
      amendment to `stop_preferences`, `interests` or `mandatory_stops`
      re-quoted the previous version's words joined with " / ", built by
      script. Which quote stands for which item is lost. Options: a quote per
      item, or `--amend` appending to a list field's quote.
- [ ] **The worker's result is expensive to compose, not the brief to read.**
      The example and the checklist are built (0.10.0, D-79 amended); absent
      claims as `not_found` was decided against on the second run's figures
      (0.8 KB of an 18.9 KB result).
      Measured on slice 8a's first run: the
      result-writing turn alone is 33k of 56k output tokens for sights. Both
      directions it named are built in 0.10.0 — a short worked example in
      place of the 16.6 KB JSON schema, and the rules a worker broke as a
      checklist — and the second run measured no reduction: 36k of 58k, with
      the schema still read. 0.11.0 names the example in the brief (D-79);
      docs/plan/slice-9.md § *A benchmark for the research workers* measures
      it. With § *Profile where a run's tokens go*.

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

- [ ] **The pacing is copied into every day.** Each day's
      `schedule.assumptions.pacing` equals the document's top-level `pacing`
      (checked), 2.2–3.6 KB a day, eleven copies in run 2's v3 beside the one
      at the top. One pacing per trip is what §6 says it is; a day can
      reference it.
- [ ] **Density windows are route facts stored per variant.** Each variant's
      `day_characteristics` carries the windows its days span, so a window
      appears once per variant reaching it: `1d-preferred` and `1d-area-based`
      hold identical copies (5.2 KB each, checked). The route-level bins are
      already the document's `view`; the windows belong beside them, and a day
      names the ones it passes.
- [ ] **Flag a variant no rider would choose, in the response.** With no limit
      and no day count stated, run 2 got six variants over one to three days,
      three of them an overnight 1 km after the start or 650 m before the end,
      each 22–23 KB, each read and ruled out by hand in the selection. A
      figure in the response — the shortest day of each variant — lets the
      planner skip them without opening the document. Whether such variants
      should be proposed at all is a design question (a minimum day, or only
      the natural day count when the request fixes none) and stays one.

#### Larger: a change in what a document holds

- [ ] **A stop's `notes` restate its `placement`.** About 930 bytes of prose a
      stop, against about 400 for the `placement` it describes, and most of
      the prose is the same sentences on every stop: "which the rule did not
      read: a riding-time mark is the whole of what placed this stop…", "That
      is the normal case and not a sign the place is shut…", "Mapped in
      OpenStreetMap, which is not verification…". Every figure in it is a
      field already. Keep `notes` for what no field holds, and render the rest
      from `placement` where a person reads it — the report.
- [ ] **The places pass is read as a whole to answer a narrow question.**
      `places-001.json` is 584 KB, 373 KB compact, 1984 places; the tags are
      68 KB of it and the rest is the same eight keys repeated per object.
      Run 2 filtered it four times (*Query what discovery found* above). 765
      of the 1984 — 39% — are unnamed benches (414) and unnamed ponds (351):
      they count towards density and a bench can win a rest break, but no
      question the planner asked of the pass wanted them listed. A query view
      that returns named places by stretch and the unnamed minor objects as a
      count per kind answers what was asked without changing what placement
      can choose from.

### The first run on a track waits about two minutes, and the wait is usable

What a cold cache costs before the agent has anything to plan with, over the
65 km `example/single-day.gpx`:

| When | Setup | Typical five (`water`, `food`, `supplies`, `rest`, `attraction`) | All eight |
| --- | --- | --- | --- |
| 2026-11-03, measured | `overpass-api.de`, regex filters | ~5 min (60–90 s per category) | `natural` never answered |
| 2026-11-11, estimated | `ovp.dresel.systems`, regex | ~2 min | ~4.5 min, `natural` fails at 120 s |
| 2026-11-11, estimated | `ovp.dresel.systems`, exact filters, query floor (D-51, D-52) | **~1.5 min** | **~2 min**, `natural` ~8 s |

The estimates add per-category first-chunk bench medians (§ *Query cost*), not
a run; the first cold run's `overpass_query` durations replace them. Of the
~90 s, `rest` is ~45 s (two chunks of seven values) and `food` ~17 s; the
other three are under 10 s each. A fallback to `overpass-api.de` would cost
several times as much.

The cache makes this a once-per-track cost, which is why this is a sequencing
item and not a performance one. Nothing here is an argument for parallel
queries: Overpass's usage policy asks for minimal concurrency against the
public endpoint, this repository commits to respecting third-party service
terms, and the saving would now be under a minute once per track.

- [ ] **Say what is happening, and never imply work that is not.** Per-chunk
      progress on stderr already states the category, the chunk, the vertex
      count and the radius, which is a true statement about a call in flight.
      What it should add is the cache's age on a hit, because that is the figure
      the rider's trust rests on. A spinner implying work the run is not doing
      is the one interface move this project cannot make, given that its whole
      posture is that unknown is reported as unknown.

The interleaving and a failure surfaced mid-conversation are SKILL.md step 0
(2026-11-18). The cache-age line is `cli_places`. If cold-start latency ever genuinely matters beyond
this, the answer is a local Overpass instance or a regional extract, not
concurrency — milliseconds per query, no policy question, no staleness. That is
a real option for a project that only ever asks about one region.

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

- [x] `rank-candidates` (built, D-78) — a subcommand of its own, reading a run's
      `places/places.json` and writing the ranking back into the run. Not part
      of `find-places-along-route`: the query is the expensive, rate-limited
      part and the ranking is pure computation over its output, so re-ranking
      with a different priority or a different span must not cost a live query.
      As its own call it also lands in `events.jsonl` with its parameters,
      which is what makes the ranking a brief rests on reproducible. The name
      says the boundary: code **ranks**, the agent still **selects**, and a
      selection that departs from the ranking states why.
- [ ] **Spread by a shallow pass rather than by spans.** D-78
      starts with equal spans filled round-robin. The improvement (owner,
      2026-11-17): a shallow research pass over many candidates at once,
      excluding the ones the deep pass covers, so spread is decided by what
      each place is rather than where it falls.
- [x] Detect clusters (built, D-78), and treat this as part of the ranking
      rather than a later tidy-up. Not built: bridging a one-kilometre gap
      between dense runs, which leaves route 1's fortress and Fort Ostróg
      (km 16–17) two entries. 80 wayside chapels in the first 1.5 km around Bardo and
      about 200 objects in the last kilometre in Świdnica each say one thing,
      not hundreds; a ranked list that does not recognise them is as unusable
      as an unranked one.
- [x] **Bin the candidate counts at the profile's resolution, and persist
      them.** This is what makes cluster detection mechanical instead of a
      judgement, and it is the original intent behind the name
      `PROFILE_PLACES_BIN_KM`. The per-bin counts exist only in the response,
      at a 15 km default chosen for D-10's stage-boundary question — "is there
      somewhere to stay in this stretch" is a coarse question, and "where do I
      spend an hour" is not. On the slice-3 route 15 km bins report
      "km 60–75: 200" and hide that 178 of them are inside one kilometre, and
      "km 0–15: 89" while 75 are in the first. At 1 km the same data names four
      clusters outright: km 0–1 (75, Bardo), km 19–20 (15, the fortress
      complex), km 56–57 (14, Krzyżowa) and km 63–65 (193, Świdnica).
      `inspect-route` already has the right shape — a coarse profile in the
      response, every bin at 1 km in the saved artifact. `find-places-along-route`
      has the coarse summary and nothing binned in its artifact at all.
- [x] Decide where the joined view lives, and do not join it by mutating
      `route/profile-*.json`. Terrain and density together is the view §6
      wants — flat and dense is a stop, steep and empty is not — but §2 writes
      the profile before any place is known, so §3 would have to go back and
      edit another step's artifact — the same fault as L-09, one step out.
      The density belongs in its own artifact beside the places, or in whatever
      `rank-candidates` emits, with the profile left as §2 wrote it.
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

**Those two are answered, and the answer is bigger than the ranking they were
written for.** `find-places-along-route` writes `places/route-bins-<track>.json`
(`_write_route_bins`, src/gpx_to_trip/cli_places.py:349, `route_bins` in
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

**A petrol station fetched on demand: not built.** Slice 8b decision 7 left
`amenity=fuel` out of the first pass: a station with a shop is already in
`supplies` through its `shop` tag (the Orlen at km 45.2 in
`20261114T144756Z-single-day`), and the bare tag is a group fetched only when
a line or the rider names a station, through
`RiderPreferences.extra_categories` (D-84). What it needs: a `fuel` tag group
or on-demand category, its place in `places.ON_DEMAND`, and a reading that
maps "the Orlen station" or "fuel stop" onto it. Nothing reads a station from a
line yet, and no run has asked for one (owner, 2026-11-18). Revisit when a
request names a station `supplies` did not find.

### A meal break does not read the request's priority

Run 2 of slice 7e (`20261113T203317Z-single-day`, lesson note): at 18 km/h the
riding-time rule moved the meal break to km 36 and placed it at Dino, a
supermarket (`shop=supermarket`), for a rider whose request says "a proper
lunch" and whose `interest_categories` is `food`. The planner settled it to a
restaurant by hand.

Two gaps meet here. `candidate_weight` has no term for what a place *is*, so a
shop and a restaurant score alike — docs/plan/slice-9.md § *What slice 8's second route judged*
holds that entry. And D-53's `interest_categories` is read by §3.1 only, to
order options; placement never sees it, so a rider's stated priority cannot
tip a meal between two candidates in reach.

- [x] *Decided 2026-11-14 (D-65): the priority orders slice 7b's readings,
      not placement's weight.* Decide whether the request's priority reaches placement, and how: a
      weight term for a prioritised category, or a tie-break among the
      candidates in reach. D-53 says a category left out stays eligible, so
      this can order candidates and never exclude one.
- [ ] Decide it together with slice 8's kind term, since both change what
      `place_day_stops` picks for a meal, and one weight should not be fitted
      twice.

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
- [ ] **Weather as an optional external service** (owner, 2026-11-16). A step
      with the procedure's shape: it takes the days' spans and the date and
      gives a `conditions` run document, per day a forecast with each figure
      a `Source` carrying `retrieved_at`, `applies_to` and a forecast tier.
      Code owns `save-conditions`, which validates and stores what the agent
      hands it, as `save-worker-result` does; the agent owns the call. The
      service is an MCP server declared in `.claude/`, and the step is
      optional by its presence: absent, or the date past the forecast horizon,
      it records `conditions_not_available` once and the plan carries the
      verification task. The package never calls it (AGENTS.md § Code
      boundaries). It sends coordinates and a date to a new third party, so it
      needs the owner's authorisation and a decision like D-19 naming the
      service; Open-Meteo is a candidate (no key, 16 days, sun times too).

### The ascent figure a GPX input carries

- [ ] Read the ascent figure the GPX's creator states, where it states one
      (for example VeloPlanner), and use it to calibrate A-06's threshold:
      adjust the threshold until `inspect-route`'s ascent matches it. The
      figure is never taken as the ascent itself, because per-day and per-bin
      ascents would no longer add up to it. Until then, the report notes the
      discrepancy. Slice 8's second route: 241 m at the 3 m threshold, 342 m
      with none (owner, 2026-11-16; not a priority).

### Does the cache extend to research?

Partly, and the part that does is not the part that looks obvious. Three things
get conflated under "cache web research", and they have different answers.

**Search result lists — no.** A search is not a source at all (§ Source
records: "A search that found nothing is not a source"), the result list is
volatile, and it is the cheapest unit in the budget. Nothing to gain.

**Fetched pages, replayed as current fact — no**, and this is where research
differs from Overpass. The Overpass cache is defensible because OSM facts are
comparatively stable and an entry can be dated and labelled. What §5 establishes
is the volatile class by definition: opening hours, seasonal closures, ticket
prices, whether a place can be entered. Replaying those would manufacture the
exact failure this project exists to prevent — a confident claim whose basis
expired silently. For the Overpass cache, "distinguishable from a fresh answer"
is a sufficient safeguard; for an opening time it is not, because a stale hour
is not merely old, it is wrong.

Two measurements from the slice-3 runs, rather than a supposition:

- OpenStreetMap's own `opening_hours` for Kościół Pokoju covered April to
  October. The real November hours are 09:00-16:30, two and a half hours
  shorter in the afternoon. A cached value, served confidently, would have put
  a rider at a closed door.
- `spitzberg.pl` for Fort Ostróg **was** a stale cache, served by the open web:
  a page last updated in November 2022, publishing an April-to-June season. The
  correct behaviour was to refuse to plan on it and say why. Any cache we build
  must make that refusal possible, which means the age has to be as visible as
  the content.

The cost case is weak anyway. L-03 is about lookups that repeat along a track
and across replans of one route; research runs once per plan, ten to twelve
retrievals, a few minutes. That is not the expensive part relative to what it
buys.

**Fetched content kept as evidence, never replayed — yes, and there is a real
gap.** Note the asymmetry the slice-3 runs make visible: §3 keeps the exact
query *and* the unmodified response body, while §5 keeps a `Source` record with
a URL and the worker's paraphrase. So the step whose claims are most
contestable is the one where nothing preserves what the source actually said.
If `forty.pl` changes its timetable, "guided entries at 10:20, 11:00, 12:00" is
unfalsifiable. R-05, D-12 and "disclose when an original source could not be
inspected" all point the same way.

- [ ] Snapshot what a research retrieval returned, as audit evidence that is
      never read back as fact. Extracted text with a content hash and
      `retrieved_at`, not a mirror of the page — proportionate to the audit and
      consistent with respecting third-party licences. `runs/` is git-ignored,
      so snapshots stay local; committing them would be a licensing problem,
      keeping them is not.
- [ ] Decide where it lives. It cannot go in `src/`: the fetch happens in a
      tool the package does not own, and core logic has to work without an
      agent framework. The package can define the format; the harness layer has
      to write it. This is the first thing in the project wanting to persist
      evidence from outside the package, and it is worth deciding deliberately
      rather than by accident.
- [ ] Cheapest version first, available with no infrastructure at all: require
      the decisive line verbatim in each `Source`'s `claim` or `limitations` —
      "listopad - marzec 10:00-17:00, guided entries to 15:50". That captures
      most of the audit value for the cost of a sentence in the worker's
      definition, and `save-worker-result` already validates the records.

**If a reuse cache is ever built, its granularity is the claim and not the
page.** One page carries both "an 18th-century Prussian mountain fortress",
which does not change, and "58 zł, last entry 15:50", which changes without
notice. A per-URL expiry cannot tell them apart, so it would either discard
stable description or serve stale hours. That makes the existing item above —
reusing a previous run's worker results, with `derived_from` and a freshness
policy — a per-claim problem rather than a per-fetch one, and the reason it is
harder than it looks.

**Replaying our own recorded responses is a different thing and is safe.** The
slice-3 fix to the per-bin counts was verified against the real 407-element
answer with no live query, by replaying the run's stored body through the
parser. Re-testing our own parsing against kept evidence is not replaying that
evidence as current fact; only the second is unsafe. See the tooling-gaps item
for re-deriving `places.json` offline.

### An Overpass remark is a failure the pass records as a zero

**Measured 2026-11-10**, by `scripts/bench_endpoints.py` (§ *Rotating Overpass
instances*, third run). Not a design idea: a defect with a reproduction.

A query the server could not finish does not fail. Overpass answers **HTTP 200
with `"elements": []` and `remark: "runtime error: Query timed out"`** — the
`natural` category's first chunk does it on both instances, every attempt,
after 122-163 s. What the package does with that:

- `_parse` raises only when `elements` is **absent**
  ([overpass.py](../../src/gpx_to_trip/overpass.py)). A present-but-empty list
  with a remark beside it is accepted as an answer.
- `_confirm_empty` asks once more, which is the right instinct for the fault it
  was written against — a server at capacity returning an empty list *with no
  remark* — and the wrong one here: the second attempt times out identically,
  so the empty answer stands by design.
- The pass therefore records **`natural`: 0 places**, derives its gap figures
  from that zero, and `fetch_cached` writes the empty answer into the cache,
  where it persists across runs.

A zero that means "the server gave up" is reported as "there is no lake within
2.5 km of this route". That is the one direction this project states it must
not be wrong in — unknown is unknown, never zero (AGENTS.md § Code boundaries,
and `fetch`'s own docstring names the false negative it exists to prevent).

**Where it lands:** `overpass._parse`, as a refusal. A remark with no elements
is an `OverpassError` and the category is given up on — which `cli_places`
already handles, reporting the category as failed rather than empty, exactly as
it does for a 502. A remark *with* elements is a different case and worth its
own treatment: that is a truncated answer, and it should not be cached or
reported as complete. Both sides are data in the response, so the check needs
no list of exceptions (D-28).

**Checked, 2026-11-10:** `runs/.cache/overpass` holds 14 entries, none with a
remark and none with an empty element list, so nothing in the cache is poisoned
today.

**Landed 2026-11-11 as D-50**, stricter than proposed above: a remark *with*
elements is refused too, not kept. `OverpassIncomplete` carries the remark and
the count discarded, and the `overpass_query` event logs both as `remark` and
`rejected_elements`, so a run shows whether truncated answers occur before any
softer rule is considered. A cached body with a remark is now a miss.

**Second question the measurement raises — answered 2026-11-11:** the regex tag filter, not the geometry. On the same 10 vertices
`natural` took 52 s as a regex and 3 s as exact matches, with identical
objects. The guesses below are superseded; see § *Query cost: the regex, the
radius, the budget*. The original question was why the query is
unanswerable at all. 54 statements is a fifth of what `water` answers at
`DEFAULT_QUERY_BUDGET`, so the statement budget is not the bound —
`natural=water` at a 2500 m radius pulls lake ways and relations whose geometry
`out center` has to resolve. Candidates: a per-category budget, a narrower tag
list, or `out ids center` for that category. The defect above is worth fixing
whatever the answer here, because the next category to outgrow its budget will
fail the same silent way.

### Rotating Overpass instances: measured, and what is left of the idea

**Owner's proposal, 2026-11-10:** rotate the discovery pass over several
instances to optimise the calls, in three forms — distribute the calls, fall
back when one fails, run queries in parallel. Benched with
`scripts/bench_endpoints.py` (QuickStart.md § Benchmarks) before any of it was
built, because only one of the three turns on latency.

**Measured, three runs on `example/single-day.gpx`, query budget 304, the
second and third interleaved round by round with `--repeats 3`:**

| Query | overpass-api.de | ovp.dresel.systems | Same objects? |
| --- | --- | --- | --- |
| `water`, 304 statements | 92-98 s | **37-39 s** | yes, `fe61d2c60f91` |
| `attraction`, 54 statements | 56-70 s | **15-30 s** | yes, `e75aa4d1098e` |
| `food`, 56 statements | 41-43 s | **6-15 s** | yes, `a0713fde6c6e` |
| `overnight`, 17 statements | 42-57 s | **6-9 s** | yes, `b99418c315c3` |
| `natural`, 54 statements | 0 elements + remark | 0 elements + remark | neither answers |

`overpass.private.coffee` answered nothing at all — six queries and its status
page, every one a timeout — and is out.

Four facts the runs establish, each of which decided something:

- **The two instances return the same objects.** Equal digests of the sorted
  `(osm_type, osm_id)` set on every query both answered, in two runs two hours
  apart. Parity by identity, not by element count.
- **`ovp.dresel.systems` is 2.2x to 6.8x faster**, consistently, across
  categories and runs.
- **It is not sturdier.** Third run: 5 of 15 attempts refused, against 6 of 15
  on `overpass-api.de`. Its refusals are HTML error pages returned in
  0.5-0.7 s; the other's are 502s and 504s. Neither host announced a `429`, and
  both reported slots free at the start. The failures are **not correlated** —
  each answered where the other refused in several rounds.
- **Its snapshot is older and did not move.** `timestamp_osm_base` was
  `2026-11-08T21:21:00Z` on every answer in both runs, unchanged to the second,
  while `overpass-api.de` advanced minute by minute. Same objects today; an
  instance whose base does not advance will drift.

**Decided 2026-11-10: `DEFAULT_ENDPOINT` is `ovp.dresel.systems`.** One
constant, one cache namespace, nothing new to test, and most of a discovery
pass's wall time. The figures and the caveat live at the constant
([overpass.py](../../src/gpx_to_trip/overpass.py)). Re-read
`timestamp_osm_base` on the next bench run: still `2026-11-08T21:21:00Z` days
later is a different fact about the instance, and the reason to go back.

**Nothing rotates, and the remaining three forms wait on figures rather than on
taste.** `overpass_cache.cache_key` hashes the endpoint, so any form that
spreads one pass across instances either splits the cache — losing the free
re-run D-20 bought — or takes the endpoint out of the key, which parity now
permits but which also stops a cache entry recording who answered it.

1. **Fallback on failure.** Try a second instance only where the first returned
   one of `overpass.RETRYABLE_STATUSES` or timed out. It leaves the common path
   and its cache untouched — a fallback writes under its own key — and it turns
   a category given up on into a retry elsewhere, which matters because
   `cli_places` abandons a whole category on its first failed chunk. **This is
   the form the measurements now argue for:** uncorrelated failures on both
   hosts, and a run would have lost two or three categories on either alone.
   The honest caveat is that three repeats back to back may be what provoked
   both hosts; a real pass sends each chunk once.
2. **Distribute calls across instances.** The only form that reduces one pass's
   exposure to a single instance's rate limit. **Waits on a rate limit
   appearing in a run at all** — none of the three benches reached one, so this
   is still machinery for a fault the runs do not show. Parity, its other
   precondition, is now met.
3. **Run queries in parallel.** The largest available win — seven categories
   are queried in sequence, and the faster instance still spends 38 s on one
   `water` chunk. Two different things hide under one word: *parallel against
   one instance* spends several of the slots it grants one IP (four were
   reported), which is the fair-use question and the likeliest way to earn a
   block; *parallel across instances* is form 2 plus concurrency and inherits
   its cache question. Either way it changes what a failure costs, because
   `cli_places` decides to abandon a category while other requests are still in
   flight — so the progress line, the per-chunk event log and the cache write
   order all stop being sequential. **Waits on forms 1-2 and on a stated policy
   for concurrent slots per instance.**

The bench's own finding about this project rather than about an instance is
§ *An Overpass remark is a failure the pass records as a zero*, and it is worth
more than any of the three.

### Query cost: the regex, the radius, the budget — measured 2026-11-11

Owner's idea: query a rounded-up radius and filter locally. Seven benches with
`scripts/bench_endpoints.py` (`--radius`, `--filter-form`), `ovp.dresel.systems`,
`example/single-day.gpx`, first chunk, 3 rounds interleaved, medians. Every
pair compared returned the same `(osm_type, osm_id)` set unless stated.

| Finding | Evidence |
| --- | --- |
| A regex tag filter is the dominant cost | `natural` 52 s → 3.0 s exact (same 10 vertices); `supplies` @ 2000 64.5 → 7.5 s; `food` @ 2000 30.8 → 9.4 s |
| Even a one-value regex costs | `toilets`, same 116 statements: 13.0 s regex, 5.7 s exact |
| Regex cost jumps with radius, exact does not | regex 0.11 → 0.95 s/statement from 1200 to 2000 m; exact 0.05–0.075 s/statement from 600 to 2000 m |
| Exact loses only with many values on few vertices | `overnight` 5.6 → 7.2 s, `food` @ 1200 6.3 → 16.9 s |
| A wider radius pays once cost per statement is flat | exact, floor 1200 m: `water` 0.30 → 0.13 s/km, `rest` 0.80 → 0.44, `toilets` 0.09 → 0.05 |
| The 0.75 × r spacing can miss places inside r | `attraction` @ 3000 missed 5 objects `attraction` @ 2500 found (winding track) |
| `overpass-api.de` shows the same direction, smaller | `natural` regex ~100 s, exact 36 s (one reading; 3 of 6 requests 502) |

Superseded: "`natural` is geometry-bound", and D-24's "per-statement cost rises
with the radius" — both were the regex. Rounding every radius up to whole
kilometres, as first proposed, is rejected: under the regex it made `food` and
`supplies` 4–5× slower, and above 1200 m exact filters gain little from it.

**Decided 2026-11-11:** exact filters everywhere (D-51); the budget counted in
exact statements, 420, `rest`'s proven request at 28 s (D-24); a 1200 m query
floor with R − r spacing for categories it does not make denser — `water`,
`rest`, `toilets` (D-52). Every cache entry is stranded once by the new query
text.

**Effect on a cold pass** (estimated, typical five categories): ~5 min on
`overpass-api.de` with regex filters → ~2 min from the endpoint change alone
→ ~1.5 min with these three; `natural` goes from failing to ~8 s. Per category
and per setup in § *The first run on a track waits about two minutes*.

**Left open:** the categories at or above 1200 m keep 0.75 × r spacing and so
the coverage gap; closing it needs R > r for them too (e.g. R = 1.5 r), which is
unmeasured in exact form. `overpass-api.de` was ~12× slower than
`ovp.dresel.systems` on exact `natural`, so a fallback endpoint would need its
own budget margin.

### Research is staged, and each stage has its own claim and its own bar

Waiting on slice 7e (docs/plan/history.md)'s §3.1, and not before: stage 4 below is a
rider answering mid-run, which reaches the record as another request version
(D-42). The
rest of the staging has no value without it — the narrowing is what makes the
deep pass affordable. Built in slice 8a (D-76–D-80; docs/plan/history.md),
its thresholds kept as starting figures (D-78).

D-10 already separates cheap discovery from deep research, and D-29 sets what
verification means per claim. What neither says is that the path between them
has more than two steps. Five, and the claim being made changes at each:

| Stage | Produces | The claim | What satisfies it |
|---|---|---|---|
| 1. Discovery | candidates | exists, position, category | nothing — `crowd_sourced`, presentable as an initial result and never as an answer |
| 2. Weighting | ranked candidates | none; a derived figure | deterministic code, reproducible |
| 3. Shallow confirm | a live set | still operating | any current independent mention; cheap, in bulk |
| 4. The rider reacts | a narrowed set | — | the rider's own input is the filter |
| 5. Deep research | the shortlist | hours, access, operator, closure | `official`, with `applies_to` covering the ride date |

Two consequences for the models, neither built:

- **A candidate needs a stage marker and a status per claim, not a verified
  flag.** One boolean cannot say "exists: confirmed, hours: unknown", which is
  the state nearly everything is in after stage 3 and the state most of a plan
  will ship in.
- **A rider's narrowing at stage 4 has to be recorded where a check can read
  it**, or the whole funnel is driven by something only the agent knows. This
  is the same gap D-28 names from the other end.

**What stage 3 is for.** The shallow confirm looks like the least useful stage
until something wants a cheap claim in bulk, and § *A two-minute stop is a
different kind of offer* below is that something: a viewpoint worth two minutes
needs "still there" and nothing else. Worth designing the two together — the
cheap stop is what makes stage 3 pay, and stage 3 is the only evidence a cheap
stop can afford.

**A candidate's own tagged links are what stage 3 could fetch, and the tool
that does it only fetches and saves.** `KEPT_TAGS` already retains `website`,
`wikidata`, `wikipedia`, `ref:nid` and `heritage`, so the URL came from
OpenStreetMap and D-19 is not in play. The contract is the one `overpass`
already has -- take the URLs, save the raw response and a `Source` per
retrieval, return the paths -- and it asserts nothing about what the page says:
the operator's identity and whether its hours cover the ride date stay the
worker's claim under D-11, D-29 and L-08. That is the tier both human-driven
passes asked for, with their figures: four of twelve sights candidates got
nothing in pass 2 (docs/plan/history.md), and pass 1 (docs/plan/history.md) priced two candidate
deaths at 2 retrievals that cost 4. It also makes `retrievals_spent` derived
rather than asserted, which answers pass 1 § *Is the spend a report or a
record?* as a side effect. Two conditions:

- **Bounded and monitored, not counted against A-17** (owner, 2026-11-17,
  D-80). A fetch spends a stranger's server rather
  than Overpass, so it carries the usual rate limit and user agent, a timeout
  and a limit per call; and it is code, as discovery is, so A-17's cap stays
  the agents'. Its fetches, failures and elapsed time are recorded beside the
  workers' spend, since an external service is where a run's time goes.
- **A fetch is not a finding.** `is_researched` joins on the refs a worker's
  result names, so saving bytes sets no weight -- and it must stay that way, or
  a wide pass marks everything `researched` and flattens D-32's component to
  noise, which is what both passes name as the blocker on width.

What is testable offline is the **accounting**: given a recorded shallow pass,
the continuation requests exactly the claims still unresolved and nothing
already settled, and the cap of A-17 counts every worker retrieval while a
code prefetch is reported beside it. What is not testable is wall-clock. Live Overpass ran 54-88
seconds per chunk with three gateway failures on 2026-11-03
(slice 4 (docs/plan/history.md)), so a latency assertion would encode one afternoon's
load as a requirement. The honest form is accounting tests plus a cost figure
measured per run and copied into the slice file.

### The prefetch fetches one URL at a time

Measured 2026-11-17 (slice 8a, part 2): a live prefetch of 12
route-2 candidates made 8 fetches in 50 s, about 10 s of it one chain store
locator (marketdino.pl) timing out. `prefetch.prefetch` fetches in order with
a 1 s pause between any two fetches, whatever their hosts. It already runs in
the background beside §4.1's question, so the wait is usable; two changes
would shorten it, neither built:

- **Concurrent across hosts, polite per host.** Wikipedia, a chain's site and
  an operator's page share no server, so the pause belongs per host: a small
  thread pool keyed by host brings a call near its slowest host's time. The
  transport is already a parameter, so the accounting stays testable offline.
- **A shorter timeout for websites than for Wikipedia** (about 5 s against
  10 s): the slow ones are chain locators, which slice 8a's runs show settle
  nothing.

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

### Wikipedia as a funnel stage, not a deep retrieval

Raised 2026-11-15 (owner: "a funneled research topic"; tool undecided), for
§ *Research is staged* above, built in slice 8a.

Discovery keeps `wikipedia` and `wikidata` (`survey.KEPT_TAGS`), so an article
is reached by the reference OpenStreetMap holds and D-19 is not in play. What
it can settle is stage 3's and the cheap stop's claim — what a place is,
whether it is a ruin — at a source tier of `crowd_sourced`, never hours or
access on the ride date (D-29). Slice 7f's closing run, pass 2, spent 11
retrievals to learn from two Wikipedia articles and one study that both palaces
are ruins, which is the claim a structured lookup could make for nothing.
**Decided in slice 8a** (stage 3, 2026-11-17, D-80): a fetch by the
stage-3 CLI command, with a switch back to the worker retrieving it. What stays
here is the MCP extension, for stage 5's depth: a server such as
<https://github.com/cyanheads/wikipedia-mcp-server> fetches a summary, then more
content where required. It waits on a hook that records each MCP call into the
run, since a call the run does not see has no raw response, no `Source` and an
asserted spend.

### N workers on one topic

Parked from slice 8a (docs/plan/history.md) on 2026-11-17: nothing there needs it. A
result's path derives from `result.worker`, `research_topic_workers_not_distinct`
refuses two topics sharing one, and each agent definition hard-codes its own
name, so splitting one topic across workers in one research plan — by route
span, say — needs new definition files or a parameterised worker name (pass 2,
docs/plan/history.md, § *Merging already scales; naming does not*). Research
plans are per day (`ResearchPlan.day`) and a result carries its plan's version
(D-71), so a second day or a second pass does not collide.

## What a day's stop time may contain

Four things belong together here, and the first is not in this file: a
derived stop budget could not take an addition without restating itself as
stated, which is recorded under § *What the run exposed* in
slice 5 (docs/plan/history.md). That one is **built** — task 1 of slice 6a (docs/plan/history.md),
now D-38 — and the three notes below are what is left. The first two came from
the rider reading the same run's report; the third arrived later, from the
rider reading the rule itself and from pass 1's run. All four are the same
question asked from different sides — what a day's stop time is for, and what
may be counted inside it — so whichever slice takes one should read the others
before deciding.

### A stop at the very start or end of a route is not a break in the day

**Built, as D-39 — task 2 of slice 6a (docs/plan/history.md). The note stays for the
measurement it rests on; the four questions below were answered as it says.**

From the rider reading the slice-5 report. The planned visit sat at km 64.651,
which **is** the end of the track, and the run treated it as a stop inside the
riding day: its 40 minutes went into the day's stop budget, so it competed for
the 8 h limit against the fortress at km 19.6 and against an hour's wandering.

The observation is that it should not have to. A stop at km 0.x or at the final
kilometre is a before- or after-ride activity. It is done off the bike, with
the bike parked, at either end of the day rather than during it — and spending
the *rest* budget on it is the wrong trade, because the rest budget exists to
break up riding and there is no riding on either side of it to break up.

What this would change, and why none of it is obvious yet:

- **Where the time goes.** An activity outside the ride is still time the
  rider spends, so it cannot simply vanish from the day. The candidate shape
  is a figure of its own beside riding, stops and buffer — not a fourth
  element of the same budget, because `max_day_duration_h` is a limit on the
  day the rider rides.
- **What counts as "at the end".** The honest boundary is not a distance but
  whether any riding follows: a stop with no riding after it is at the end,
  whatever its kilometre. That makes it checkable from the plan's own figures.
- **What it does to A-12.** The rest rule already excludes the final hour of
  riding from the budget it derives, for a related reason. A stop beyond the
  last metre of riding is the same thought carried to the edge, so the two
  should be decided together rather than one being bolted on.
- **What it does not change.** The visit still has to be possible: the church
  closing at 16:30 bounds it whether its time is inside the ride or after it,
  and moving the figure out of the budget must not quietly remove the arrival
  time the opening hours are checked against.

Both went into slice 6a (docs/plan/history.md) together, as D-38 and D-39: the time is a
figure of its own (`off_ride_time_h`) outside the riding day the limit bounds,
the boundary is whether any riding follows, A-12 was decided with it rather
than bolted onto it, and the three clock times are reported so the arrival an
opening hour is checked against survives.

### A two-minute stop is a different kind of offer, and nothing can make one

Also from the rider reading the slice-5 report. Every stop this project can
place is a break of ten minutes or more, or a researched visit of forty. What
is missing is the cheap one: a viewpoint, a bridge, a marker — something a few
metres off the route that costs two to five minutes and is worth stopping for
anyway. On a 64.7 km day with 406 attraction candidates, the plan offered one
visit and an area, and said nothing about the hundred small things in between.

Why it is not just a shorter stop:

- **The cost model already exists and is the right one.** `reach_cost_m` says
  what a candidate costs in metres of equivalent riding (D-31), and a
  two-minute stop is exactly a candidate whose cost is near zero: on the route,
  no detour, nothing to lock in. The selection is a cost threshold, not a new
  rule.
- **The weight already exists too.** `candidate_weight` (D-32) says what a
  candidate's tags are worth, and a `tourism=viewpoint` or a `historic=*` with
  a wikipedia article is the shape of thing that pays for two minutes. What is
  missing is any use of that weight outside the match tie-break and the density
  score. The research component is **built** — `researched` +0.5 in D-32, task
  3 of slice 6a (docs/plan/history.md) — so this note already inherits a weight that
  knows what research established; that slice's task 4 brings the three
  criteria into one step.
- **It reuses research rather than spending more.** This is the rider's own
  point and the strongest argument: the slice-5 worker spent 18 retrievals on
  six candidates and what it learned about a route — that a palace is a 1945
  ruin, that three forts are undocumented — bears on candidates nobody asked
  about. A cheap-stop list is where discovery's breadth and research's depth
  meet without a third budget.
- **It must not become a list.** Scores of two-minute suggestions is a list of
  places, which is what the density rule exists to avoid reporting (D-27). The
  honest output is a handful per day, spread along it, each with its cost and
  what its tags say it is — and explicitly not established to be worth the
  stop, since nothing researched them.

The open question is what it costs the rider to be *told* rather than what it
costs to stop: a suggestion the rider has to evaluate while riding has a cost
too, and this project has no way to measure that yet.

**When it becomes affordable, and why it should be taken with the staged
research.** The rider's observation, and it decides the ordering. Today the
only evidence a cheap stop could rest on is the discovery pass — a tag and a
position — because researching a hundred candidates individually is beyond any
budget the project has (A-17, and L-08's measurement of what a retrieval
buys). § *Research is staged* above is what changes that: its **stage 3**, a
shallow confirm in bulk whose whole claim is "still operating", is exactly the
depth a two-minute stop needs. Nobody needs opening hours for a viewpoint;
they need to know it is still there. So the cheap stop is the first thing
stage 3's output is actually *for*.

It runs the other way too, which is the better argument for pairing them. The
funnel's stage 4 is the rider reacting to a narrowed set, and a list of 406
candidates is not something a person can react to. A handful of cheap stops,
each with its cost and what its tags say, is — so B gives stage 4 something to
be about, and stage 3 gives B evidence it cannot otherwise afford.

The tuning the rider names lives in stages 2 and 3: the cost threshold under
D-31 and the weight under D-32 decide which candidates reach the shallow pass
at all, and how many survive it decides whether the output is a handful or the
list this note refuses to become. Both are figures fitted to one route, so
slice 8 (docs/plan/history.md) has to run before either is worth tuning.

**The dependency this inherits:** stage 4 waits on slice 7e (docs/plan/history.md)'s §3.1, so a cheap-stop
pass that rests on the rider narrowing anything waits with it. The
deterministic half is built: the ranking's pass-by list (D-78), offered with
no research behind it. Whether and how it reaches the rider, and what it
costs the rider to be told while riding, is open here: D-90 deferred a
zero-minute stop as a kind of its own.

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
- **A routed detour**: road distance from a routing engine in place of the
  straight line, an external service and a new data transfer; docs/plan/future.md
  if a run shows the lower bound misleads (D-86).
- **The overnight area's detour** stays `0.2 × along + 2 × offset` (D-49).

### A derived budget is a floor, and a rider's own times go above it

From the rider reading A-12 itself rather than a report, and recorded as L-11
in docs/trip-planning/lessons.md. The rule derives a reasonable minimum for an
average person, so a rider wanting longer breaks is the normal case and the
times they state for their own stops will commonly exceed what the rule
derived. Nothing in what is built reads the figure that way: A-12 calls it the
day's *whole* budget, `--stop-minutes` replaces the derivation rather than
being measured against it, and no check reports the two figures against each
other.

What this would change, and why none of it is obvious yet:

- **Which direction is a defect.** As a total, the budget is wrong in either
  direction and a falsifying ride could come from either side. As a minimum it
  is asymmetric: too high is a defect in the rule, too low is a floor the rider
  raises. The asymmetry is D-04's own — a day that over-rests reads as a long
  day, one that under-rests reads as a short one, and the second is the worse
  failure — but nothing has established that it holds here, and no ride data
  supports a floor any more than it supports the current parameters.
- **What the override is.** Three modes exist: derived, a stated scalar that
  suppresses the derivation, and a derived budget with named additions beside
  it (D-38). The "a few stops" case is already the third and already works.
  What has no mode is the enumerated one — these are the day's stops, here are
  their times — because stating them as additions leaves the rule's own breaks
  in place beside them and `--stop-minutes` discards the figure they would be
  checked against. A fourth mode is the candidate shape; what it does to D-14's
  *"a caller who states a budget has decided"* is the decision, not the
  plumbing.
- **Whether a stop the rider asked for satisfies the floor.** D-14 already
  rules that *"eating is resting"* and takes the meal out of the budget instead
  of adding to it, which is the same argument applied to a researched visit: it
  is time off the bike too. That cuts toward a rider's own stop discharging the
  floor at least in part, and it is the same question pass 1 (docs/plan/history.md) §
  *An addition does not displace the break next to it* leaves open from the
  other end. Deciding one decides the other.
- **Whether spacing is a rule of its own.** pass 1's day stopped 75 minutes
  inside 79 minutes of clock: the total was defensible and the day was not.
  Marks are riding-time marks (A-12) and nothing holds a minimum of riding
  between a derived break and a stop the rider committed to, so no floor on the
  total would have caught it. Treating this as a budget question is the way to
  get the wrong check.
- **Where the rider's figure lives.** `DailyLimits` is `preferred_*` and
  `max_*` — every bound a ceiling — and a floor is a third kind. The words
  arrive in `stop_preferences`, which is deliberately barred from becoming a
  figure, so the raise needs a structured field; a rider who states it mid-run
  then needs §6's open question on post-request input answered as well.
- **What it does to the unverifiable-ascent finding.** Where the counted
  climbing is unmeasured the budget holds only its hourly part and
  `rest_time_ascent_unverifiable` says it understates the day. An understated
  total is a weak estimate; an understated minimum is not a minimum, which is
  an argument for that finding's severity that only exists under this reading.
- **What it does not change.** A floor is a reading of the figure, not evidence
  about it. The parameters stay uncalibrated either way, and §6's first half —
  whether ten minutes an hour and five per 200 m are right at all — is
  untouched by deciding which side of them is a defect.

### A buffer per day, flat whatever the day's length

Raised 2026-11-14 (owner), from runs 1 and 2 of slice 7e. When the room before
a deadline is put to the rider, and when the buffer is named in the report, is
D-68's spare-time rule, which carries that evidence. What is left is the
buffer's shape, and where the buffer is stated.

`DEFAULT_BUFFER_H = 0.75` (src/gpx_to_trip/pacing.py:30) is a flat figure per
day, set by the agent with `propose-stages --buffer-h` (D-57); run 1 used
1.0 h. A 2-hour day and an 8-hour day get the same contingency.

- [ ] Whether a flat buffer per day is the right shape. The figure itself is
      tested in docs/plan/slice-9.md § *What slice 8's second route judged*; the shape is decided
      here. Slice 7f's rule uses the buffer as its threshold, so a change of
      shape changes when the rider is asked.
- [ ] Whether the buffer is stated only where it changes something. D-68 states
      it once per day, because `finish_time` and `day_end_time` include it and
      an unstated buffer is an hour the reader cannot see. Leaving it out on a
      day where it changes nothing needs an end time without the buffer from
      code (moved from slice 7f, 2026-11-16).
- [ ] Where a buffer the rider states lives. Raised 2026-11-15 from slice 7f's
      closing run: the rider said "keep 20min buffer", and D-54 makes the
      buffer the planner's setting (`--buffer-h`), not a request field, so the
      rider's figure survives only as the stage selection's reason and a note.
      Pacing's `sources` reads `buffer_h: flag`, so a reader of the run cannot
      tell it from a figure the agent chose. Two shapes: a rider fact,
      `rider.buffer_h`, read by `propose-stages` with the flag as an override
      (amends D-54); or the flag kept and its origin recorded — `sources`
      gaining `rider` beside `request`, `flag` and `default`, the quote in the
      selection. The second is smaller; the first lets `save-request` account
      for it under D-42.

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

### A rule-derived break is a proposal to the rider, not a placed stop

Raised 2026-11-15 (owner), from slice 7f's closing run, and **its own task for
focused analysis**: the owner expects it to change a lot about planning, so it
is not to be settled in passing by a slice that touches A-12, D-63 or §4.1.

What the run showed. The rider named every stop of the day, and the rule's
breaks still landed beside them:

- Read as a meal ("have a snack"), the fortress stop took the meal break under
  D-63, and the 11-minute rest break stayed at km 20.0, 0.4 km after a
  30-minute stop at km 19.6, because a rider stop takes at most one break.
- Read as a visit, the fortress took the rest break and the 30-minute meal
  break came back at km 39.9, 0.7 km before the rider's 20-minute lake stop at
  km 40.7. The rider: "close together and almost same place, could be merged".
  Nothing expresses that: D-63 absorbs a meal break only into a `meal` or
  `food` stop at least as long as it, 20 < 30, so the merge was made by
  dropping the lake line and settling the meal break on the restaurant at the
  shore. The merged stop's 30 minutes are the rule's, not the rider's, and the
  lake is no longer a request line.

The owner's reading: a break derived from `TripPacing` (A-12), and a meal it
reserves, are **propositions** — "you will want a rest around km 20; your
fortress stop is right there, is that it?" — rather than assumptions the plan is
built on and the rider corrects afterwards. Where a rider has stated their
stops, the rule's job is to say what the day lacks against them, not to add its
own beside them.

What the analysis has to answer, together:

- **Where the proposition is put**: §4.1's exchange already holds the D-65
  readings and the spare-time question; a derived break within reach of a
  rider's stop is the same kind of question and the same point in the run.
- **What a merge is in the model**: two stops at one place with two purposes
  (eat, look at the lake) and one length, and whose minutes those are when the
  rider gave one of the two. D-63's "at least as long as the break" is the rule
  a merge has to replace or extend.
- **What it does to the budget**: L-11 and § *A derived budget is a floor*
  above — whether a rider's stated stops discharge the floor, and whether
  spacing is a rule of its own. Deciding this decides part of that.
- **What stays derived**: a day the rider said nothing about still needs its
  breaks placed, so the proposition form applies where the rider stated stops,
  or everywhere with the rule's placement as the default answer.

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

### A slice before slice 9: triage this file and build its code-structure items

Owner, 2026-11-14, from the review of docs/plan/slice-7g.md. This file is the
largest plan file (1,806 lines that day) and keeps growing with its done items
still in it, and the code-structure work below is refactoring that does not
belong in a documentation slice. A dedicated slice, placed before slice 9,
triages the file — done items deleted, each open item sent to its slice or to
docs/plan/future.md — and builds the three items of this section: the handlers
take the shape, the `cli_*` package, the `models` split. It is
docs/plan/slice-8c.md, a placeholder until it is designed.

### The handlers take the shape docs/development.md § cli states

Moved here from docs/plan/slice-7g.md task 10 (owner, 2026-11-14). Every
handler becomes parse, resolve, call, wrap, **7e's included**: its rewrite did
not hold the budget. Measured 2026-11-14, 17 functions over 60 lines in the
`cli_*` modules — `_handle_find_places` 200, `_handle_save_plan` 175,
`_handle_propose_stages` 141, `_handle_adjust_variant` 138,
`_handle_save_worker_result` 126, `_handle_select_variant` 125,
`_handle_merge_research` 119, `_worker_result_issues` 107,
`_handle_save_research_plan` 102. Re-measured when the slice starts, not taken
from this list.

- Checks in the CLI layer move to the core: `cli_plan._worker_result_issues`
  and `_candidate_reference_issues` belong with `research` or `validate`.
- **R7, the core does no file input or output** outside `runs`, `gpx_io` and
  `overpass_cache`, added to `tests/repo/test_architecture.py`. Its violations on
  2026-11-11: `stops.py:381` and `:406`, which read a places document and find
  its sources by renaming the file. `research.numbered_documents`, the third,
  went with slice 8a part 1; `test_only_runs_lists_a_run_directory` holds the
  listing half of the rule.
- A handler budget of about 60 lines, in docs/plan/slice-7g.md task 5's
  warnings.

### The `cli_*` modules become a package, once their core logic is out

Owner, 2026-11-13. Once *The handlers take the shape* above has moved what
the handlers still compute into core modules, the five `cli_*` modules and
`cli_support` move into a `gpx_to_trip/cli/` package — `cli/stages.py`,
`cli/places.py` and so on — so the package reads as core modules beside one
folder of command-line adapters. Not before: moving a handler that still holds
checks moves the checks with it, and the move is only cheap once each handler
is parse, resolve, call, wrap. The architecture test's rules name modules, so
they change with it.

### `models` is one file of 2,131 lines (1,768 on 2026-11-12) — split it into a package by topic

Measured 2026-11-12: 36 classes, imported from 27 places. One file hides the
coupling between them — any class uses any other without an import, so
`Plan` → `PlannedStop` → `StopPlacement` is free and nowhere stated — and every
slice edits the same file. Agreed (owner, 2026-11-12) as a split, not in
slice 7e (docs/plan/history.md).

| Module | Classes |
|---|---|
| `base` | `StrictModel`, the text bounds and their validators, `StopKind`, `OsmType`, `CategoryName` |
| `request` | `DailyLimits`, `RiderFacts`, `TripRequest`, `RequestRecord` |
| `sources` | `Source` |
| `stops` | `NearestCandidate`, the `Stop*` components, `StopAlternative`, `PlannedStop`, §3.1's contracts |
| `plan` | `OvernightArea`, `DayPlan`, `Plan`, `DayJudgement` |
| `research` | `ResearchBudget`, `Candidate`, `CandidateFinding`, `MergedCandidate(s)`, `ResearchCandidate`, `ResearchTopic`, `ResearchPlan`, `WorkerResult` |
| `manifest` | `ManifestDocument`, `RunManifest` |

- **The direction is one-way**: `base` ← `request`, `sources`, `stops` ←
  `plan`, `research`; `manifest` needs only `base`. Unverified field by field —
  a cycle found while moving is resolved by moving the class, not by a
  `TYPE_CHECKING` import.
- **A pure move.** `models/__init__.py` re-exports the public names and holds
  `MODELS`, so no import site changes and `schema` publishes the same set.
- **Done when** `tests/repo/test_architecture.py` asserts that `models.base`
  imports no sibling and that the submodules form no cycle, and
  docs/development.md § The package and § models name the submodules.
- **When: after slice 7e (docs/plan/history.md) task 11**, which removes the stop types
  `evaluate-day` and `match-stops` exist for — so the `stops` group is moved
  once, in its final shape — and with or before § *Stop and place models — the
  outlook*'s place reference, which lands in it.

## Evaluation and agent design

**Where the scenarios come from: a human-driven pass.** The project owner
planning a trip by hand against docs/trip-planning/procedure.md is now the
first source of test scenarios, ahead of another agent run. The reason is
measured: six slices have each closed a run over the same track, and the sixth
produced a plan of much the same quality as the fifth, so an agent run is
telling us about the machinery and not about the plan. A person doing it finds
what a check cannot — which figure they did not believe, which sentence they
had to re-read, what they would have asked for and could not.

What that pass produces is a scenario, and a scenario belongs in the suite as
an offline fixture rather than in prose: the inputs, the call, and the
assertion that states what was wrong. That is the regression set below, and it
is the one register PLAN.md § Planning the next slice gained after 6a.

- [ ] Grow a small regression set from actual failures, the human-driven pass
      above included.
- [ ] Compare planning on fixed evidence with end-to-end live research.
- [ ] Measure constraint violations, source traceability, correction stability,
      latency, and cost.
- [ ] Compare the multi-agent workflow with a single-agent baseline.
- [ ] Refine worker responsibilities and context boundaries using results.
- [ ] Add parallel execution where it provides practical value.

### Options declared more than once

**Measured 2026-11-09, out of slice 7a (docs/plan/history.md) task 6.** That task added
`--field` once for every subcommand rather than as an entry per command
(D-02e), on the owner's rule that multiplying a common option into per-command
entries is obsolete. The same reading found four other flags already
multiplied:

| Flag | Declared in | What repeats |
| --- | --- | --- |
| `--places` | `cli_day`, `cli_places`, `cli_plan` (3 commands) | the flag, `default=None`, and *"a places.json from find-places-along-route (default: the run's own)"*; each help then states why that command reads it |
| `--ascent-threshold-m` | `cli_day`, `cli_places`, `cli_route` | the flag and its default |
| `--day` | `cli_day`, `cli_plan` | the flag and its default |
| `--bin-km` | `cli_places`, `cli_route` | the flag and its default |

`--run` is the counter-example and the pattern to copy: one
`cli_support.add_run_option(parser, required=...)`, five call sites, one
sentence of help with the required/optional half chosen by the argument.

**What it would be: `add_places_option(parser, why)` and its three siblings** —
the flag, the default and the shared clause in `cli_support`, the per-command
reason passed in, because that reason is genuinely the command's and is the
reason these were not shared in the first place. It ends in no run, so it is
not slice work; it is PLAN.md § 3.5's *"review tool names, descriptions,
inputs, outputs and error messages"*, which is still unticked and is the sweep
this belongs to.

### The decision register, and why it is not a document

**Status: declined 2026-11-10 (owner), after being deferred out of
slice 7a (docs/plan/history.md) on 2026-11-09, the day it was shaped.** The decision it
was raised against was slice 7e (docs/plan/history.md)'s precondition — whether its five
register answers had anywhere to live — and the answer is the last landing in
the table below: each is a `D-` row in docs/specification.md beside the rule it
binds, with §6's question index pointing at it. D-49 is the worked example, at
eight lines and no new format. What is below stands as the reasoning; what is
settled is that no document is built.

slice 7a (docs/plan/history.md)'s task 3 asked for a register of every judgement that
changes the plan; the owner was not convinced it earns its place, and nothing
downstream still claims it — 7a's two
register Done-when items are dropped and slice 7b (docs/plan/history.md)'s precondition
is lifted. This note is what the task turned out to be once its inputs were
read, kept because the shape kept being rediscovered.

**Almost all of its content already exists, scattered.**
the slice-7a map (docs/plan/history.md) Part 6 carries an **Agent decides** row per procedure
step which already states each judgement's criterion or records that there is
none — §1's *whether the request is coherent enough to proceed*, §5's *when
evidence is strong enough to plan on*, §6's *how long to allow for a researched
stop* (P8), and `close-run --status` outside the ten steps. That is `D6` and
`D7`. The findings also already name where each lands: `D1`'s seven **Code
owns** clauses with no code and `D5`'s §6-against-D-25 conflict both resolve by
one of two documents changing, not by a table.

**So it is a pass, not an artifact.** Its output is the division
pass 1 (docs/plan/history.md) § *Reading the tools* asks for — *"which of them is a rule
a tool can hold … that division is the question, not a preference for more
tools"* — and then four landings, each in a document that already exists:

| What a row turns out to be | Where it lands |
| --- | --- |
| the owner is wrong in one of the two documents | procedure.md's **Code owns** / **Agent owns** line |
| a criterion that can be decided from the plan's own data | a check in `validate`, and docs/specification.md records it |
| a criterion that needs judgement | that step's criteria line in procedure.md |
| a criterion that constrains rather than describes | an `A-` or `D-` in docs/specification.md |
| nobody will decide one now | **recorded as having none** — the result, not a gap to fill with a plausible rule |

That is lessons.md's own discipline applied to criteria rather than
observations, and AGENTS.md already enforces it: a lesson takes effect only
where the lesson says it must land.

**No new file, and specifically not these three.** Not a fifth behaviour
document next to docs/trip-planning/lessons.md: it would be loaded by planning
mode, which slice 7a (docs/plan/history.md) task 5 measured at 101,859 bytes and whose
cut follows slice 7e (docs/plan/history.md). Not a tracked inventory of
its own: it would go stale with nothing checking it, which is the slice-7a map (docs/plan/history.md)'s
own fate and `M1`'s finding. Not in a run: runs are untracked. The collected
list belongs in the slice file that settled it, which is where this repository
already puts a slice's decisions and where slice 7b (docs/plan/history.md) already waits
for this one.

**What it would be good for, stated so it can be judged rather than assumed.**
Three readers, and each would otherwise re-read the code: slice 7b (docs/plan/history.md)
needs the division before it can hold the kind weight and a density term;
slice 8 (docs/plan/history.md) needs each constant's criterion before a second route can
give it a verdict; docs/plan/slice-9.md needs a written statement of what a
decision was supposed to be made on, or a benchmark measures agreement with the
last run. **What it is not good for**: it produces no better plan by itself,
and three of the rows it would hold are already being fixed as P8, P9 and D4
without it. If those land and nothing else wanted a row, that is the evidence
it was not needed.

**One thing it would measure that nothing else does.** A column for *where a
run shows this judgement was applied*. `events.jsonl` records tool calls, not
judgements; `notes.md` is prose that procedure.md § Working notes deliberately
keeps non-load-bearing (*"notes explain the planning; they do not hold it"*);
and map `S8` records that neither is read inside the package. So a judgement
taken between two tool calls reaches the plan with no trace of what it rested
on — which is the mechanism behind the 45-minute visit nobody stated
(pass 1 (docs/plan/history.md)) and pass 2's hand-estimated arrival. Per judgement, that
column is a measurement; as a general complaint it is already recorded and has
changed nothing.

## What the runtime sketch held, and nothing else did

docs/trip-planning/runtime-sketch.md was milestone 3.1's design, kept as the
record of what was predicted. It is deleted; this section is what was only
there. Everything else it carried is either implemented and specified, or was
already recorded elsewhere — its §5 run layout by docs/development.md § runs
(which also corrects the sketch's claim that only `new-run` and `close-run`
refresh the manifest), its cache-and-run-copy argument by D-20, its §1 passes
by D-10, and its tool verdicts by PLAN.md 4.1.

### The audit agent

**Status: designed in the sketch, never built, and it needs a procedure
sign-off before it can be.** D-16 records *that* the audit pass is judgement
rather than a check and why; what follows is the part D-16 does not carry.

**Why it is a separate context, which is the whole point of the role.** It
reads the saved plan and the run directory, not the planning transcript.
Procedure §7 warns that revision biases the evidence toward the set researched
first; an auditor that watched the plan being built inherits that bias, and one
reading only what the run recorded is what makes the warning operable rather
than a sentence in a document.

**Pass 1, at §7.** In: the assembled plan, the request it answers, the run
directory, and docs/trip-planning/lessons.md. Out: the assessment §7 requires —
what was examined, what it found, what it changed, what it deliberately left —
plus one of §7's three outcomes.

**Pass 2, after §9.** In: the same, plus the persisted plan version and the
rendered report. It audits the report against the plan and the request: does
the report describe the plan it came from; are the notice, the source register
and the verification checklist present; does each figure carry the provenance
class it was assigned where it arose; does the report say which round the plan
comes from and which days rest on inherited research or on none. The purpose is
to catch there what would otherwise return as a §10 correction.

**Pass 2 is bounded, and the bound is load-bearing.** Its outcome is either
"the report stands" or discrepancies recorded against the plan for the rider to
see. It never re-enters §4. §7 and §8 already permit at most one restaging
round each, and a third loop after the plan is saved would break that bound.

**Pass 2 has no home in procedure.md, and that is the blocker.** §9 ends at
save-and-report and §10 begins at the rider's correction. Adding a review pass
after §9 changes the procedure's structure and the ownership of §9 — and the
procedure was signed off on 2026-11-01 as the ten-step version with its
per-step contract, so a structural change of this kind needs a fresh sign-off
rather than an edit. It blocks nothing current: the pass is PLAN.md 4.1 work.

**Where the assessment is persisted is unsettled, and it has to be settled
before the auditor can do more than advise.** `append-note` writes prose and
D-06c forbids prose holding state the coordinator then acts on. Nothing in
`models.py` fits: `Plan` carries `open_questions` and `verification_tasks` but
no assessment, and `WorkerResult` is shaped for candidates and sources. Either
a model gains an assessment record or the audit result becomes an artifact of
its own with a model behind it.

### The permission surface

What each role has to be granted and withheld, and two of the three rows are restrictions rather than grants. That
is the load-bearing part: a worker that can write a plan, or an auditor that
can fix what it found, removes the boundary its role exists to create.

| Component | Needs | Must not have |
|---|---|---|
| Coordinator | `Bash(uv run gpx-to-trip …)`; read and write inside `runs/` | web access — research is delegated, and a coordinator that can search will |
| Research worker | web search and fetch; write only its own result file | any subcommand that writes the plan; read access to another worker's result, which would make two briefs one |
| Audit agent | read `runs/`; the deterministic checks | any write path to the plan, the request, or the report it is judging |

The research row is enforced in the two worker definitions: `tools:` grants
`Read`, `Write`, `WebSearch` and `WebFetch` and no shell, and a `PreToolUse`
hook (`.claude/hooks/worker-paths.py`) narrows `Read` and `Write` to the brief,
the contract, the shared documents and the worker's own result (slice 8a R4).
The other two rows are unenforced. The coordinator's cannot be a settings
deny: a project settings file binds development sessions too, and a session
deny on the web tools would most likely reach the workers it delegates to.

### A gap between the procedure and the code, recorded nowhere else

- **The sketch recorded an amendment to the detour-costing open question that
  was never applied, and docs/specification.md §6 still reads the other way.**
  §6 calls detour costing "the only remaining blocker on `propose-stages`". The
  sketch's verdict was that it must not block the step: `propose-stages` prices
  days along the track only, and an overnight candidate's `offset_m` is
  reported *beside* the day it belongs to, uncosted, never folded into that
  day's distance or budget — which leaves a day's real load understated by that
  detour, shown as uncosted rather than omitted. It also recorded, as
  provisional, that the magnitude of the understatement is acceptable for V1,
  to be revisited when a real route puts an overnight candidate kilometres off
  the track. **Decided 2026-11-10 (owner): neither read is needed, because the
  cost is derived.** A detour is twice the straight-line offset — the figure
  `reach_cost_m` already applies — so `propose-stages` is not blocked and an
  overnight candidate's detour is folded into the day it belongs to as a costed
  figure rather than reported beside it uncosted. docs/specification.md § D-49
  carries the rule and §6's question is closed.

  **What a future version would change, and what it would cost.** The straight
  line is a lower bound on the road distance, so every detour cost under D-49
  understates a real one, by more in hilly or river-split terrain where the
  road goes round. Correcting it means route finding: a routing service, a key,
  a per-detour network call at the step the project keeps cheap (D-20), and a
  cache with its own freshness rule. That is a V1.1+ question, not a defect of
  D-49 — and the figure to watch is a candidate whose straight-line offset is
  small while the only road to it is long, which is the case a second route is
  most likely to produce.

### Two things a brief does not carry, and the sketch assumed it would

The worker's context contract was the sketch's §3 and is now
docs/trip-planning/research-worker.md. Two items in the sketch's version never
reached a brief: the category gaps that touch the span, and the hard and
preferred limits that bear on a stop's duration. A worker today is given
candidates, a span, its claims and its quota, so it cannot tell how long a stop
it recommends may run, and the services worker reads the gap figures out of
`places/places.json` by its own definition rather than being handed them. Both
may be right as they stand — the limits are the coordinator's to apply, and the
gap figures are more honest read from the artifact than paraphrased into a
brief — but neither was decided, and the contract should say which it is.

## Runtime and integration

### The command line is a large share of the work

Owner's observation, 2026-11-13: the CLI feels like a burden next to a graph
runtime such as LangGraph. Measured the same day: the `cli_*` modules are 4,324
of the package's 17,979 lines, 24%, and every new step pays for a parser, a
handler, a response envelope, `--run` recording and containment before any of
its logic runs. What it buys is what docs/specification.md §4.5 and AGENTS.md
require — core logic usable without an LLM or an agent framework, every call
recorded in the run, the harness swappable — and §4.6 sets the bar for
changing runtime: a concrete limitation, the behaviour required, the smallest
alternative tested. Not a decision; a candidate for when one of those is
named. Two cheaper steps come first and reduce the share either way:
*The handlers take the shape* (§ Code structure) and docs/plan/slice-7g.md
task 9 (command sections generated from `--help`).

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
  asks. The cheapest of the three, and a natural end state for task 10's thin
  handlers.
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

## Documentation and demonstrations

- [ ] Update setup instructions and known limitations as behavior changes.
- [ ] Add representative examples for new capabilities.
- [ ] Refresh the demo GIF when the user-visible workflow changes materially.
- [ ] Keep runtime procedures aligned with implemented behavior.
