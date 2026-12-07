# Future versions

[NOTE: future docs with index and per version org]

[NOTE: V2 country specific knowledge base for planning
  - extract-local-facts model and effort configs were ignored when run via VSCode -> /dev is switching it to opus medium
  - e.... is fetching PH ect from scractch why? why not check what is already in stored?
  - local-facts-proposals/PL-003.json suggested minor update just for 1 sunday or it's going to carry over to multiple trading sundays?
  - finished run could suggest to update knowledge base]

Proposed directions, not commitments. PLAN.md § Where the rest of the plan
lives says when this file is read: when a version reaches it, not before.

These are not prerequisites for the current milestone. Reprioritise them
based on experience with the working workflow and actual trips.

Do not implement future features unless they are part of the active task.

## V2 — Refine plans and learn from trips [NOTE: update title when scope is set]

### Rest days

- [ ] Represent rest days explicitly, rather than as short riding stages.
- [ ] Support user-selected rest dates or positions between riding days.
- [ ] Recalculate subsequent dates and schedules.
- [ ] Expose conflicts between trip duration, riding limits, and rest days.
- [ ] Keep optional local activities separate from required travel.
- [ ] Do not introduce relocation without an explicit decision.

### Feedback and preference memory

docs/trip-planning/lessons.md is the manual stand-in: an observation recorded
during a run becomes a rule only when a person promotes it. This section is
what would replace that with something automatic.

- [ ] Collect feedback after planning and after the trip.
- [ ] Distinguish the original plan, actual execution, user assessment,
      and proposed preference updates.
- [ ] Ask for approval before promoting inferred preferences into memory.
- [ ] Allow remembered preferences to be inspected, edited, deleted,
      or disabled.
- [ ] Keep explicit requirements for the current trip above historical
      preferences.
- [ ] Use feedback to improve time and effort estimates where appropriate.
- [ ] A rider's own pacing remembered across trips, as a seed for each trip's
      `TripPacing` that the rider confirms rather than an input it obeys. It
      is personal data kept beyond a run, so it needs the privacy decision
      AGENTS.md requires before it is built.

### Planner parameters are configured, not hardcoded

Today every planning figure is a module-level default in the package —
`DEFAULT_FLAT_SPEED_KMH`, `DEFAULT_ASCENT_PENALTY_H_PER_1000M`,
`DEFAULT_BUFFER_H` and the A-12 rest and meal parameters in
`src/gpx_to_trip/day_load.py`, the reach budget, cost weights, density
factors and `CANDIDATE_WEIGHTS` in `src/gpx_to_trip/places.py`,
`DEFAULT_STOP_TARGETS` in `src/gpx_to_trip/cli/places.py`, and
`DEFAULT_LOOK_MINUTES` and `DEFAULT_AREA_ALLOWANCE_MIN` in
`src/gpx_to_trip/cli_day.py`. A few are exposed
as flags; most are reachable only by editing the source. One rider's touring
pace, another's audax pace, and a loaded-bikepacking pace are the same code
with different numbers, and there is nowhere to say which.

The work is one uniform mechanism, built once and then migrated into. Not a
loader per module and not a flag per figure: one way a value is declared with
its default and its unit, one precedence order from code default to profile
to request, one record of what a run resolved, and one way a tool reads it.
Each group of constants then moves behind it as the group becomes worth
configuring, and nothing has to be redesigned when the next group follows.

- [ ] Build the mechanism: a declared parameter with a default, a unit, and a
      name stable enough to appear in a record. One precedence order, applied
      in one place, with an explicit request constraint always above a
      profile — a profile states a preference, the request states a
      requirement.
- [ ] Record what a run resolved, and from where, not only a profile's name.
      D-05 requires an estimate to carry its parameters, so a day planned
      under a profile has to show the figures it used, and two runs over the
      same track must be distinguishable by what they assumed.
- [ ] Reach the request record, so the deterministic checks validate against
      the parameters the plan was actually built from. This is the same
      problem docs/specification/index.md §6 states for input arriving after the
      request, and the answer there decides the shape here.
- [ ] Migrate the rider and activity style first, as a named profile: pace,
      ascent penalty, buffer, the rest and meal pattern, stop targets, what
      the rider wants a day to contain. These belong to the person and vary
      per trip, and A-12's pattern is the first thing a profile is for —
      § *Better scheduling and fallback options* below holds the measurement
      it waits on. Ship two or three profiles as examples, not a taxonomy,
      and let them be wrong.
- [ ] Migrate the route-fitted figures next, once something has tuned them:
      the reach budget, the along-route and offset cost weights, the density
      factors, the candidate weights (D-31, D-32). Moving them before
      slice 8 (docs/plan/history.md) has measured them only relocates an unjustified
      number, so the mechanism is built to take them and they follow.
- [ ] Separate the operator settings from the rider's while migrating: the
      Overpass endpoint, timeouts and query budget are configuration too, but
      not a profile and not the rider's to state.

Physical and protocol facts stay constants: the earth radius, the cache TTLs,
the exit codes. The real limit is not which figures become configurable —
most eventually should — but what configuration may do. It sets what a rider
prefers and what an operator runs against. It cannot turn a violation into a
pass, suppress a check, or raise the retrieval cap (A-17).

### Whether development instructions reach a planning worker
[DONE?]
Deferred for future work on 2026-11-06. pass 2 (docs/plan/history.md) § *A worker's
starting context* named one thing it could not check: whether project
`CLAUDE.md`/`AGENTS.md` are injected into subagent context. If they are, every
research worker starts loaded with *development* instructions, which is the one
scope AGENTS.md § Scope explicitly separates from a planning worker's. Cheap to
establish and cheap to fix if true; it waits because no run has shown a worker
acting on them.

### The plan opens as a recommendation and is specified by the rider
[DONE?]
Deferred on 2026-11-06 (pass 1, the owner's last guidance of that pass): keep
the plan open with recommendations at first, and clarify with the rider to
specify it, rather than committing to one concrete day and presenting it as
finished with the live choices filed as prose. docs/vision.md § Success names
the *second* request as the real target, and a plan that arrives finished has
nothing to revise from. Two pieces already exist: `StopAlternative`, whose time
sits outside the day's budget (D-26), and `provisional`, which is a different
state — the figures rest on something unestablished, not a choice the rider has
yet to make. **Decided then:** the run's own data carries a plan's state for
now (run status, plan version); a choice stays a `StopAlternative` and an
`open_questions` entry, and no plan-state object is introduced until a use for
one is visible. Revisit when something needs more. Full statement: pass 1 at
commit `2a69747` (docs/plan/history.md).

### Information refresh
[V3]
- [ ] Recheck selected facts for an existing plan as a separate operation.
- [ ] Record new sources, retrieval times, and changes.
- [ ] Show unresolved questions and proposed alternatives.
- [ ] Preserve accepted routes, overnight areas, and other locked decisions
      unless the user approves a change.
- [ ] Check a place's identity across its sources. Slice 8's second route: the
      `wikidata` tag on the "Ruiny Kościoła Ewangelickiego" way (km 56.9) points
      to a Catholic church in Kuźniczysko, and the worker asked for the OSM
      geometry to be compared with the Wikidata coordinates. No tool can; a
      distance between the two positions over a threshold would be the
      check.

### Better scheduling and fallback options

- [ ] Research the rider's own place names, not only OSM-derived ones (D-19).
      Lifting the constraint needs three things, none of them optional: the
      rider's agreement to the transfer, recorded where a check can see it;
      disclosure in the report of what was sent to which service; and escaping
      for any user string that reaches a query language, since Overpass QL is
      built as text today and nothing user-supplied enters it yet.
- [ ] Harden the untrusted-input boundary beyond the structural cases D-18
      covers. The caps stop line breaks and runaway length; they do not stop a
      well-formed sentence that reads as an instruction. What would help, in
      order of value: quoting the rider's words in a brief so their boundary is
      unambiguous, keeping retrieved page text out of any position where it
      could be read as direction, and a worker that reports an apparent
      instruction rather than acting on it.
- [ ] Improve riding-time estimates and expose their assumptions. [DONE?]
- [ ] Refine the rest and meal rule (A-12). Ten minutes per hour plus five per
      200 m climbed, a meal every second hour, and nothing in the final hour is
      a starting figure settled without any ride data behind it. What it needs:
      real ride times to calibrate against, a way for a rider to state their
      own pattern rather than one `--stop-minutes` scalar that cannot say
      "longer lunch, fewer breaks" — the form that takes is § *Planner
      parameters are configured, not hardcoded* above — and a
      decision on whether a long climb should move a break rather than only
      lengthen it.
- [ ] Match a derived break to a real place once discovery has run, so a stop
      at a kilometre becomes a stop somewhere that exists (A-13).[DONE?]
- [ ] Add opening-hour and arrival-window checks.[DONE?]
- [ ] Integrate weather information with explicit forecast limitations. [V3]
- [ ] Improve fallback suggestions for unavailable stops or services.
- [ ] Revalidate affected days when new information changes feasibility.
- [ ] Support routes that cross a time-zone boundary: carry the zone with each
      day's times and say which zone a start or finish time is in. V1 declines
      such a route instead (procedure §1, A-03). [V3]

### The audit agent
[NOTE: analyze and rewrite]
Moved from docs/plan/engineering.md § *What the runtime sketch held* on
2026-11-20 (owner's triage), the rest of that section dropped, and from slice
11 on 2026-11-22.

**V2** (owner, 2026-11-22): the audit's input is then the agent's edits to the
report (slice 11) beside the plan and the run's artifacts, and it checks what
they state for correctness against both. Its case: in
`20261114T144756Z-single-day` a hand-estimated passing time reached report v1
and was caught only on rereading.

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
`models` fits: `Plan` carries `open_questions` and `verification_tasks` but
no assessment, and `WorkerResult` is shaped for candidates and sources. Either
a model gains an assessment record or the audit result becomes an artifact of
its own with a model behind it.

**Its permissions** (the sketch's permission surface): read `runs/` and the
deterministic checks; no write path to the plan, the request, or the report
it is judging — an auditor that can fix what it found removes the boundary
its role exists to create.

## V2 — Engineering notes

Moved from docs/plan/engineering.md on 2026-11-22: what PLAN.md § V1 scope
leaves out, by name or by listing nothing for it. The text is as it stood
there. Slice 9c's review of the planning-rule notes below (settlement, a day's
stop time) is V1; the changes it suggests are mostly not.

### Multi-day: not in the basic version

- **A loop track gives a place two positions.** On a track that returns to its start
  (`inspect-route`'s `start_end_distance_m` near zero), a place near the start is
  also near the end, so it has two valid positions along the route: km 0 and
  the last kilometre. Nothing has checked what projection keeps, whether a
  service gap or a density window across the start counts the place once,
  twice or at the wrong end, or whether a day ending at the start can reach
  it. All three example tracks are one-way (38–86 km start to end), so no
  run could have shown it. Done when a loop track in a test fixture shows each
  of those three, and each is either correct or fixed with a regression test.
- **A position the rider gives relative to a day** — *on day 2, after 30 km*.
  §3.1 runs before day boundaries exist, so `resolve-stops` takes route
  kilometres only and the agent carries such a line unresolved, naming that it
  needs the day boundaries. What resolves it after §4 — the agent re-reading
  it against the chosen variant, or a tool converting it — is undecided, and
  converting it must never put a guessed position into a boundary.
- **Time near the overnight area** (owner, 2026-11-14). On a multi-day trip the
  buffer matters less — a day's contingency is absorbed by the evening — but a
  day should leave time for an activity near its overnight area. Slice 7f's
  spare-time rule asks about slack against the day's deadline with the buffer
  as its threshold; whether multi-day is that rule with the overnight area as
  the stretch the day ends in, or a rule of its own, is undecided.

### Observability and reuse

The run event log (D-06a) is the evidence these need. Build them when the
figures in it, or a real replanning session, show the need.

- [ ] Reuse a previous run's worker results when replanning the same track,
      rather than researching again. Needs `derived_from` in the manifest and a
      freshness policy, so a reused finding is not presented as newly verified.
      Until both exist, D-06d forbids the interim version: a run does not read
      another run's output at all, because nothing could record that it had.
      Harder than it reads: see § *Does the cache extend to research?* below, where
      the slice-3 runs show the freshness policy has to be per claim rather than
      per retrieval, because one page carries both a description that never
      changes and an opening time that changes without notice.
      **Evidence from three driven runs on 0.23.7** (2026-11-21, owner's
      observation: "some things are constant or can be assumed constant for
      the next 7 days"):
      - *Stable claims recur.* `20261121T181202Z-single-day` and
        `20261121T192906Z-single-day`, on the same track, both researched
        Twierdza Srebrna Góra and Kościół Pokoju from scratch. The second
        confirmed `identity` for the Bardo basilica, Pałac w Krzyżowej and
        Pałac w Ostroszowicach (a ruin since 1945): facts that hold for years.
      - *Negative results cost the most.* Sights spent 6 of 12 retrievals on
        searches that found nothing in `20261121T184954Z-single-day-alt`, and
        6 of 12 candidates found nothing in `20261121T192906Z-single-day` (a
        pond, a viewpoint pavilion, an energy centre). A dated "searched,
        nothing found" would free quota for the stops the day turns on.
      - *Some facts are about no single place.* The year's trading-Sunday
        calendar (22 Nov 2026 is a non-trading Sunday, so OSM's Mon–Sun hours
        for a Dino read open on a day the law closes it), and a chain's
        corporate site, which says nothing about one shop: marketdino.pl
        (815 KB) was fetched in two runs, twice in one of them.
      - *A per-claim maximum age* is the shape this suggests: years for
        `identity` and a negative result, a week at most for `visit_forms`,
        and none for `hours` across a season boundary (the Kościół Pokoju
        April–October hours in November are the counter-example in
        that section). D-06d is amended first: a run would read evidence it did
        not gather, recorded as such with its age, as discovery's cache is
        (D-22). Not decided. [DONE?]
- [ ] **Profile where a run's tokens go, before trying to spend fewer.**
      `scripts/measure/transcript_stats.py` gives context and output per agent, and
      `scripts/measure/run_stats.py` duration and response bytes per command. Left:
      both axes per procedure phase, kept with the run. They diverge sharply:
      the `rest` probe cost 224 s and almost no tokens, while hand-assembling
      a day cost many tokens and no wall clock, so slow work and expensive
      work are told apart only side by side.

      Tokens are spent by the harness, not by the package, so nothing in
      `src/` measures this and nothing in it should try. The figures land in
      the run directory, where this project keeps its evidence — a usage record
      beside `events.jsonl`, written by harness configuration. Keyed by
      procedure phase, the vocabulary `append-note --phase` already defines,
      because "what did discovery cost" is the question and "what did message
      14 cost" is not.

      Four counters: fresh input, cache creation, cache read, output. The
      script sums the three inputs into one context figure. Prompt caching
      makes re-reading the docs at session start nearly free, so that sum
      reports startup as a major cost centre and prompts exactly the wrong
      edit: trimming the documentation a session needs.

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
      quantitative argument for D-78's cut.

      Recorded as profiling, never as a budget, and the intent stated next to
      the numbers. A target would push toward reading fewer artifacts, which is
      backwards for a project whose thesis is that figures come from evidence
      rather than memory.
      [DONE?]
- [ ] **Review the prefetch's geosearch, its stability and its matches**
      (owner, 2026-12-04, slice 9b's batch C, rule 5: "I'm mainly concerned
      with geo search stability … without real tests I'm not able to confirm
      workarounds are required. We can accept that as intermediate and V2
      should review and potentially improve"). V1 geosearches a linkless
      sight among the sights' first ranks (the quota) and accepts the
      nearest article within 300 m whose title shares a word of its name
      (D-80), one retry the only workaround (after the server's
      `Retry-After`, at most 5 s). Each run's prefetch record keeps, per
      geosearch,
      every attempt with its status, error code and time, every article
      returned with its distance and verdict, and the outcome (`accepted`,
      `no_match`, `empty`, `failed`); `run_stats.py` counts them. The review
      reads those records:
      - *Stability*: refused calls, retries, calls failed after the retry,
        per run and per hour. In the design sweep (2026-12-04, about 55
        calls, 4 s apart) about 10 were refused with
        `cirrussearch-too-busy-error`; geosearch runs on Wikipedia's search
        service, the REST summaries do not.
      - *Accuracy*: what the name rule accepted and rejected, judged
        afterwards with no new call. In the sweep it accepted Przełęcz
        Wilcza, Pałac Pieszyce → *Zamek w Pieszycach*, Pałac w Suchej
        Wielkiej and Fort "Ostróg" → *Ostróg (góra)* (the fort's hill), and
        rejected Wiszący wiadukt → *Przełęcz Srebrna* 28 m, Lapidarium → a
        church 20 m and Baszta → *Zamek w Żmigrodzie* 40 m (a member of the
        castle, a right relation the rule cannot see).
      - *A reviewed store of a place's article* (owner's question: "how
        about saving mappings into local facts store? cooridnates + OSM
        name + link?"): per OSM reference its name and coordinate and the
        article it maps to, or a reviewed "no article", in the local facts
        store (D-101), read after the tag and before geosearch. For it: it
        corrects what the name rule cannot (Baszta → *Zamek w Żmigrodzie*;
        Wiszący wiadukt "none", so not searched again); a stored place needs
        no geosearch, so no refused call and a replay that does not move;
        the summary is still fetched in the run, a source the run holds
        (D-06d), the store only naming the reference as an OSM tag does.
        Against it: a second source of a reference, read in order (tag,
        store, geosearch); an entry per place that goes stale when OSM
        renames or moves the place (the stored name and coordinate are how a
        stale one is found); the extraction skill grows a kind of fact; and
        it covers only the places of runs already extracted, so a new route,
        the usual case, gets geosearch alone. A privacy limit: a run's
        mapped places together trace its track, and the store is in a
        future-public repository, so only the tracked example routes'
        places, or a rider's on their go. The prefetch records already hold
        each run's accepted and rejected mappings, so the store can be built
        from them.
      - *Upstream*: a reviewed mapping belongs in OSM as a `wikipedia` tag,
        where the next discovery pass carries it to every route; an
        external write, the owner's by hand.
      - *Live API practice* (owner, 2026-12-04, from a review of the API's
        usual practice, unchecked against its docs):
        - *A User-Agent with contact details*: Wikimedia's policy asks for a
          URL or an email address; the agent today names the tool and its
          version only, to Overpass and the summaries as well. Which contact
          is published is the owner's to name, the repository's URL once it
          is public.
        - *Cache and batch*: a geosearch answer cached by rounded coordinate
          or tile across runs, so a route planned again sends no search
          (the cache within one run, across its re-ranks, is slice 9b's
          next batch, with task 10); the accepted articles' summaries in one
          `prop=extracts` call by page id.
        - Not taken, with the reason: `maxlag` (it guards replication lag
          for writing bots; the refusals were the search service's);
          sampling the track every few km (that makes Wikipedia a discovery
          source, § *Wikipedia as a funnel stage*); `en` beside `pl` (minor
          Polish sights rarely have an English article, and it doubles the
          calls).

### Tooling gaps and run findings

#### From the slice-3 runs
[DONE?]
- [ ] **Read a run's notes back by phase.** Calls, durations, documents and
      research have their readers (`scripts/measure/run_stats.py`, `query-research`).
      The notes by phase are still `cat` and a script.
- [ ] **Show the query without sending it.** Diagnosing the `around` fault
      meant reading a query out of a closed run directory, because there is no
      way to see what `find-places-along-route` would send. A dry run would
      have shortened that investigation and costs nothing to the server.
- [ ] **What `query-places` cannot yet be asked**: a place by its OSM id,
      places within an offset of the track, one place's cache age (run 2 of
      slice 7e read it by script), and counts per tag where the list is not
      cut.

#### From the closing run of slice 7e

`runs/20261114T110140Z-single-day`, read 2026-11-14.

- [ ] **A draft a tool reads is overwritten at its fixed path.** The rows
      record `stops/readings.json`, `stages/selection-draft.json` and
      `plans/day-1-judgement.json` as parameters, and each was rewritten
      between versions. The content survives in each tool's output, but
      `plan-v1`'s row and `report-v1`'s header name a judgement file that now
      holds plan v2's. A tool could copy the draft it read into its own
      versioned name, or number the draft. Open: the drafts are still
      parameters at the agent's path (checked 2026-11-20).[DONE?]
- [ ] **A stop's choice has nowhere to carry its reason.** `settle-stop` and
      `save-stop-candidates` take none, for the agent's choice of one Żabka
      of 26.[DONE?]
- [ ] **A worker overran its quota on parallel calls**: sights spent 6 of 5,
      having lost count. `worker_over_its_quota` recorded it; the worker
      definition could say to count before each batch.[DONE?]
- [ ] **A line without minutes is not asked about before the first proposal.**
      A `meal` line takes the meal's length and any other 0 before the merge
      (D-90), so the fortress visit was asked after the first proposal and the
      stages were proposed twice. §1 asking a length for every named stop, or
      `resolve-stops` reporting a line with no minutes, puts the question
      before the first proposal. V2 (owner, 2026-12-05; moved from
      engineering.md): it costs a proposal round, and no row of PLAN.md § V1
      scope holds it.

#### From the Bardo–Świdnica rider run

`runs/20261114T144756Z-single-day`, read 2026-11-14. The run is untracked.

- [ ] **State the ride date's weekday.** The agent computed it by hand, and
      it is what exposed the Sunday problem. A-11's derived date could carry
      its weekday in the request response and the plan. Today only the moment
      a place's mapped hours are read at carries one (`hours._moment_text`). [DONE?]
- [ ] **No note phase for acceptance or close.** Skill step 10 wants a last
      note before `close-run`, and no `--phase` fits; `acceptance` was
      rejected by argparse outside the event log, so the failure left no
      trace and the run closed without its acceptance note. The corrections
      were also filed under `schedule` though a `correction` phase exists.
- [ ] Year-less operator pages count as verified: forty.pl's "Nov–Mar" was
      given an `applies_to` covering the ride date. A D-29 policy question. [V3]

#### From the 8a run

`runs/20261118T073335Z-single-day-alt`, slice 8a's first run, read 2026-11-18.

- [ ] **`save-request --amend` compares raw values.** It refused
      `default_start_time: "08:00"` against the stored `"08:00:00"`, and
      `resupply_every: {"km": 28}` against `{"km": 28.0, "minutes": null}`, as
      changes needing a quote. Compare the validated values instead: the
      amendment's raw JSON is compared with the stored request dumped, before
      validation, so a value written in another form is a change, and the
      refusal comes before D-44's unchanged revision is reached (reproduced
      2026-12-05 on 0.46.0: `"09:00"` against `"09:00:00"`,
      `amend_change_unaccounted`). V2 (owner, 2026-12-05; moved from
      engineering.md): it costs a refused call, seen once in the recorded
      runs.

Not a tool gap, recorded so it is not re-found: `find-places-along-route`
prints progress on stderr, and the run's one unreadable response was the
coordinator merging the two streams.

#### From the run's large documents

Measured 2026-11-13 on runs 1 and 2 of slice 7e.

- [ ] **A stop's `notes` restate its `placement`.** About 930 bytes of prose a
      stop, against about 400 for the `placement` it describes, and most of
      the prose is the same sentences on every stop: "which the rule did not
      read: a riding-time mark is the whole of what placed this stop…", "That
      is the normal case and not a sign the place is shut…", "Mapped in
      OpenStreetMap, which is not verification…". Every figure in it is a
      field already. Keep `notes` for what no field holds, and render the rest
      from `placement` where a person reads it — the report. V2 (owner,
      2026-11-22). Still open on 2026-11-20: the repeated sentences are in
      `stop_marks.py` (the riding-time mark) and `stops.py` (the mapped-hours
      and OpenStreetMap sentences). A stored shape changes: a minor version.[DONE?]

### Systematic candidate selection

**The rule is D-78's**, built in slice 8a: the cut, cluster collapse, then an
order by the rider's `interest_categories` (D-53) and spread along the route,
per topic. Not a score on the kept tags: `heritage`, `ref:nid`, `wikidata` and
`wikipedia` measure how completely a place is mapped (D-78's Reason), and
stay for the prefetch's lookup and the brief.

- [ ] **Spread by a shallow pass rather than by spans.** D-78
      starts with equal spans filled round-robin. The improvement (owner,
      2026-11-17): a shallow research pass over many candidates at once,
      excluding the ones the deep pass covers, so spread is decided by what
      each place is rather than where it falls.
- [ ] **Bridge a one-kilometre gap between dense runs** in D-78's cluster
      detection, which leaves route 1's fortress and Fort Ostróg (km 16–17)
      two entries.
- [ ] **Offer a cluster beside its members, and as a stop.** A cluster is
      ranked, briefed and researched as an area, by its representative
      (D-78). Left: its other members are not ranked beside it, and nothing
      carries its span and count into a planned stop's `StopSpan`, though
      procedure §6 prefers an hour in a dense centre over one place inside
      it. This is the overnight rule (R-04) applied to sightseeing.
- [ ] **A cluster as an area: a natural one, and a town for a large one**
      (owner, 2026-12-05, slice 9b batch D's design). The density counts
      `natural` places in reach, so route 1's km 10–11 run of 43 peaks and
      saddles is a cluster with no attraction in it. The owner sees value
      in that: a natural cluster says the area may be worth seeing — a
      national park, a range with a few distinctive places — and is offered
      as an area, not a list of peaks. Likewise a large cluster may be
      represented by its town or city (a town position, D-83) rather than
      by one member; a position is no research candidate, so this is stop
      placement's and the town query's (slice 9b task 19), not research's.
      Not V1: slice 9b keeps the clusters as they are.
- [ ] **Which member of a cluster is the most notable** (owner,
      2026-12-05, slice 9b batch D). V1 orders a cluster's members by the
      rider's priority, a reference, a name, `heritage=1`, then the
      distance. A refined notability: the number of language editions
      (Wikidata sitelinks, one batched call per cluster), the article's
      length, page views, or the town's own page naming its top sights
      (Świdnica's naming Kościół Pokoju). Ties to the cluster as an area
      above.

### A settlement: what slice 8b left out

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
`considered` list is the named places by the rider's priority, then offset
(D-55), minor kinds included: replayed offline on 0.27.0, Świdnica's walk
lists *Tomasz Stańko* and *Uczestnikom walk o wolność…* ahead of the fort
ruins.

### Services research for small shops
[DONE?]
Moved from slice 8a (docs/plan/history.md) on 2026-11-18 (owner). Web search for a small
shop's hours buys almost nothing: across slice 8a's 14 measured runs only a
chain's standard hours and the Sunday-trading calendar settled anything, and
its second run settled none of 5 services candidates. About 24k output tokens and 5 retrievals bought one chain-level
lead, and that lead came from the prefetch, not from a search. When the topic
is delegated is D-88's. To decide, for funnel B:

- whether a chain's published standard hours, taken by the prefetch, settle
  `hours` as a lead with no worker retrieval;
- whether an unnamed or unchained shop gets any web retrieval at all, or goes
  straight to a verification task.

The worker benchmark (docs/development/testing/, § 7 *The worker benchmark,
live*) is how a change here would be measured.

#### A chain shop researched for what the brief already holds (slice 9b's item 7)

Moved from slice 9b (owner, 2026-12-07: «item #7 is going to fail now move
to future V2»), kept as filed:

The owner's question (2026-12-07: «why dino/zabka with confirmed hours and identity
should be researched again?»). *Problem*: by the run's rules neither
claim is settled before research, so a branded shop takes a retrieval
that returns what the brief carried. *Example*: the smoke run on F
(ride date Sat 2027-06-12), Dino `way/488569479`: OSM `shop=supermarket`,
`brand=Dino`, `brand:wikidata=Q11694239`, mapped `Mo-Sa 06:00-22:30; Su
08:30-20:00`; two chain facts from the store with the same standard
hours; `trading_day`: «Whether a trading ban closes shops in PL on Sat
2027-06-12 is unknown (no complete list of PL's 2027 public holidays; no
complete list of PL's 2027 early closings), so its mapped hours may not
hold: settle its hours on the date.» Claims `identity`, `hours`; nothing
prefetched. The worker fetched marketdino.pl and saved `hours` a `lead`
(«chain standard hours Mon-Sat 06:00-22:30») and `identity` `not_found`:
one retrieval of five, nothing beyond the brief. The recorded runs show
the same (slice 9b § *What the recorded runs show*: 11 of 12 services `hours`
citations on Dino's homepage, a `lead` restating the chain standard).
*Why each claim stays open*: `identity` — the prefetch settles it only
from a Wikipedia summary reached by the place's own `wikipedia` or
`wikidata` tag (D-80); `brand:wikidata` is the chain's, not the shop's.
`hours` — the store holds no complete 2027 list, so the date is unknown
and the mapped hours "may not hold" (D-101 §3); chain facts are leads,
never verified (D-101 §5). 2027-06-12 is an ordinary Saturday, no Sunday
ban and no public holiday: only the store's missing year makes it
unknown.
*Options*:
(a) the store's 2027 year added (`extract-local-facts`, D-101 §7): the
date reads known, the mapped hours hold, `trading_day` drops from the
brief; no rule change;
(b) a branded shop's `identity` settled by code from OSM (`brand` with
`brand:wikidata` and a `shop` kind), as the Wikipedia summary settles it;
amends D-80; adds a source kind for identity with no page read;
(c) a chain shop leaves the brief where its mapped hours match the
chain's standard and the date is placed, as task 13's filter leaves a
candidate its prefetch settles; removes most chain shops from services
research; the risk kept is the chain's own «selected markets open
shorter hours», which the homepage does not resolve either;
(d) unchanged: the worker re-reads the chain page and writes a lead.
*Recommended*: (a) first, since it is data and no rule; then (b) and (c)
decided together, each changing what research is asked (the owner's).
*Bears on*: T5 (store against homepage), which asks the same question by
trial and rests on real pages in the trial states (slice 9b item 1).

### What a day's stop time may contain

#### What slice 8d left out of stop placement
[DONE?]
Each needs a run that shows it matters before it is designed.

- **A meal stated by the clock alone** ("lunch around 13:00"). A meal's length
  alone is `rider.meal_minutes` (D-54) and a meal at a place is a stop line;
  a time has no field.
- **How many meals a day holds.** The effort model puts one every two counted
  hours (A-12), so a rider's "a **single** stop for a major meal" holds only on
  a day of four counted hours or less (slice 8d's closing run, route 2).

#### A break rhythm dropped where the rider's own stops are close

From slice 9c (owner, 2026-12-07: V2). From slice 9d's closing runs
(2026-12-03).


- **What happens.** The smoke run (`smoke-route-1-baseline-20261203T083007Z`,
  0.41.0, planner Sonnet 5.5 at high) opened with «snack breaks at shops
  every ~25 km, 5 min» (A-19: a break rhythm's `prefer`). The first
  proposal said «the 5 min shop breaks every ~25 km add no separate stop.
  Your own stops are never more than 24 km apart, so none is needed». The
  rider repeated «I still want the 5 min shop snack breaks every ~25 km»;
  the planner then settled abc (km 29.6) and Dino (km 51.0), and the day
  ended 16:32 against 16:40.
- **The question.** Whether a rhythm the rider states is met by any stop
  inside its interval (today's merge of marks, D-85) or by a stop of its
  own kind (a shop), the rider's `prefer` saying which. A rule question,
  not a bug (owner, 2026-12-03).

#### A stop serving several needs

From slice 9d (owner, 2026-12-01, § Design, round 4, item 12). A stop can
hold rest and resupply (a resupply mark folded into a break), rest and the
meal, or a visit holding the meal; its minutes count once. V1 credits them
to one purpose, the one heading the stop by D-85's precedence (rider stop >
meal > break > resupply; a rider stop holding the meal counts as food), and
`meal_part`'s split goes. One pair takes both shares in V1: a short day's
middle meal holding the day's only break, each share to its own floor (slice
9d, Q-F1). V2: a stop's minutes divided between the rest floor and the food
floor by what each of its purposes is owed. Needs a run where crediting one
purpose misleads a rider before it is designed.

#### The final hour's rules are to be reviewed together

Raised 2026-11-12 (owner), while designing `propose-stages`, which applies them
once per day. Today A-12 excludes each day's final hour of riding from the stop
budget, excludes the climbing inside it with it, and the effort model places
no break in it (`RestModel.unbroken_tail_h`, `derive_stop_plan`, D-14); only
the rider's own stops and rhythm fall there (D-85). D-39 reads the same thought at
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
- **Whether the budget and the placement stay one rule.** Today the effort
  model gives the excluded hour neither budget nor break; a late break with no
  budget behind it would take time from earlier breaks or exceed the budget.
- **What else bears on it**: a final climb (the excluded hour's climbing is
  exactly what a late break would rest), the day's finish against daylight
  (a hint, never a limit: D-75), and D-85 — the budget is a floor, so a late break the rider
  wants is already allowed above it.
- **What it changes**: every day's budget and finish time, and so every limit
  verdict in `propose-stages` and `validate-plan`; D-14, D-39, A-12 and the
  `derived_stop_outside_the_ride` warning move together.

**The first hour is the same question from the other end** (slice 8's second
route, both runs). The effort model's hourly mark places nothing before the
first riding hour however dense the start is, and the second route's densest stretch was its
first 3 km — Żmigród castle and park, `peak_ratio` rest 7.68 and natural 7.59 —
offered to nobody; the rider added a before-ride walk themselves in the second
run. A review of the final hour reviews the first with it: what places a break
should be what the stretch holds and what has accrued, not a fixed mark at
either end.

A-12 is provisional and this is a reason of the kind its trigger names. It is
not decided here: the review needs a real ride's evidence or a rider's stated
pattern, and until then the rule stands as built.

### The interface

#### Options declared more than once
[NOTE: review and update]
**Found 2026-11-09 by slice 7a (docs/plan/history.md) task 6, re-counted
2026-11-22.** That task added `--field` once for every subcommand rather than
as an entry per command (D-02e), on the owner's rule that multiplying a common
option into per-command entries is obsolete. Of the flags it found multiplied,
three still are:

| Flag | Declared in | What repeats |
| --- | --- | --- |
| `--places` | `cli.places`, `cli.plan`, `cli.research`, `cli.stages` (7 commands) | the flag, `default=None`, and a help saying it is the run's own pass by default; most then state why that command reads it |
| `--ascent-threshold-m` | `cli.places`, `cli.route` | the flag and its default |
| `--bin-km` | `cli.places`, `cli.route` | the flag and its default |

`--run` is the pattern to copy: one
`cli.support.add_run_option(parser, required=...)`, used by 20 of the 24
commands that take it, the required/optional half of the help chosen by the
argument. Four commands in `cli.plan` still declare their own.

**What it would be: `add_places_option(parser, why)` and its two siblings** —
the flag, the default and the shared clause in `cli.support`, the per-command
reason passed in, because that reason is genuinely the command's and is the
reason these were not shared in the first place. It ends in no run, so it is
not slice work; it is PLAN.md § 3.5's *"review tool names, descriptions,
inputs, outputs and error messages"*, which is V2 and the sweep this belongs
to.

### Runtime and integration

#### Where an installation keeps its working data
[V3]
Owner, 2026-12-02 (slice 9d, batch D2). Everything assumes the package runs
from a checkout. `runs/` and the Overpass cache under it resolve against the
current directory (`DEFAULT_RUNS_DIR = "runs"`, `--runs-dir` to move it), so an
installed wheel scatters runs wherever a command starts; nothing fails.
`merge-local-facts` writes the store of local facts, package data, which in a
wheel is site-packages: not writable, or lost on the next install, so it
refuses there. One question covers all three: where an installation keeps
its working data. Candidates: a configured home (an environment variable or
the user's data directory) for runs, the cache and pending fact proposals,
the reviewed store staying package data that only a checkout changes. Nothing
in V1 needs it: every session runs from the repository.

#### The command line is a large share of the work
[NOTE: consider MCPFS]
Owner's observation, 2026-11-13: the CLI feels like a burden next to a graph
runtime such as LangGraph. Measured 2026-11-22: `cli/` is 5,831 of the
package's 30,113 lines, 19%, and every new step pays for a parser, a
handler, a response envelope, `--run` recording and containment before any of
its logic runs. What it buys is what docs/specification/index.md §4.5 and AGENTS.md
require — core logic usable without an LLM or an agent framework, every call
recorded in the run, the harness swappable — and §4.6 sets the bar for
changing runtime: a concrete limitation, the behaviour required, the smallest
alternative tested. Not a decision; a candidate for when one of those is
named.

**Where the cost actually is, and two alternatives aimed at it.** A graph
runtime would replace the orchestration — today the skill and the harness —
not the tool boundary: a graph still needs typed inputs per step and a record
of each one, so the envelope and the recording would be rebuilt as nodes and
checkpoints. That share is per-command plumbing, and two changes target that
directly, both reusing everything below the command line:

- **Declarative commands.** One decorator per command, generating its parser,
  `--run` handling, containment and envelope from the core function's
  signature and its models, so a new step is its core function plus a line.
  It stays harness-agnostic and keeps every call recorded, which is what §4.5
  asks. The cheapest of the three, and a natural end state for the thin
  handlers (slice 8c, docs/plan/history.md, part 3 item 1 d, done).
- **An MCP server over the same core.** The tools' input schemas come from the
  pydantic models the core already has, with no argparse; the harness still
  orchestrates; the run recording moves into the server's call wrapper. It is
  what D-01 names to revisit if sharing the tools across clients makes it
  worthwhile, and it would make the CLI one client among others rather than
  the only door.

Neither is chosen. The bar is §4.6's: name the concrete limitation first —
the share of new-step work spent on plumbing is the measurable one — then try
the smallest of these against it.

#### A worker bound to its own run
[DONE?]
Owner, 2026-11-23, from slice 8e's N-2. The workers' path hook confines a
worker to the open runs of the project, not to the run that started it: the
hook is given the tool call, the working directory and the session's
transcript path, never the brief the worker was launched with. So while two
runs are open, a worker of one can write its result into the other. Nothing
reads that file as a result, since only `save-worker-result` takes one in, but
the other run's manifest lists it. Two bindings were set aside for V1:
refusing while more than one run is open (two runs are `in_progress` today,
and an interrupted run would block every later run's workers), and finding
the run in the worker's transcript (a harness-internal format the project
does not own). The candidate is the run named to the worker by the harness
itself, when one passes it to a subagent's hooks.

A related limit (owner, 2026-11-23, from slice 8e's leftovers): the hook
anchors to the project directory (`CLAUDE_PROJECT_DIR`, else the working
directory), so a run created with `new-run --runs-dir` outside the project
refuses every worker write. Nothing hits it today: `/plan-trip` always uses
the project's `runs/`, and only a developer replaying into a scratch
directory with workers would. Binding a worker to its run, above, removes it
too: the run's own path, not the project's, is the bound.

#### A chat viewer on the Agent SDK

Owner, 2026-11-25, after slice 9's headless trial (testing § 11): a local
page that holds the conversation with the planner and a view of the run that
updates as the planner writes, started through the Claude Agent SDK instead
of the CLI in an editor. V2, not V1: PLAN.md § 6.1 keeps the views a file
with no server and no second interface to the tools, and § V1 scope defers a
polished UI.

**What it would be.** A thin layer over slice 9 task 8's runner, which
already starts a session with the trial's flag set, the sandbox and the
dialogue record. A local server holds one SDK client per run and streams its
messages to the page, the workers' nested under the call that started them. A
`PostToolUse` hook on the `gpx-to-trip` commands that write re-renders slice
12's rider and dev pages from the run documents (D-94). It lives outside
`src/`: the package keeps the file renderer and stays usable with no agent
framework (AGENTS.md § Code boundaries).

**What it would gain, measured 2026-11-24.**

- *Context:* the first call drops from 53.0k (a VS Code session) to 29.6k
  (set C). The flag set gives that saving, not the SDK: `claude -p` and the
  SDK matched to within 2 tokens, so a terminal session with set C's flags
  gets it without a viewer. Most of a session's spend is its turns (set C:
  3.16M summed over 41 turns), which a viewer does not change.
- *Recording:* the runner writes the dialogue itself (no transcript parsing),
  the tool set is fixed, the sandbox is on, and no editor or account shows on
  screen.

**What it has to settle first.**

- *Clicks do not write.* A click on a candidate or a day composes a rider
  message, so every input still reaches the planner as a rider message
  (D-97, D-98) and one tool still proposes. A click that writes a plan is a
  second interface to the tools.
- *What the CLI gives for free:* permission prompts (`can_use_tool` routed
  to the page), stop and interrupt, resuming a session after a reload or a
  server restart, the display of tool calls.
- *The login:* the SDK runs on the installed CLI's subscription login
  (`apiKeySource: none`), which covers one person on their own machine. A
  hosted or multi-user viewer needs an API key and billing, and that changes
  cost and privacy (AGENTS.md: ask first). The consumer terms are checked
  before anything is offered to others.
- *The sandbox depends on the machine:* it ran only once the bubblewrap
  AppArmor profile was in (slice 9, finding 4), and `failIfUnavailable`
  stops the viewer on stock Ubuntu. macOS's sandbox is untested.
- *Version drift:* SDK 0.2.x is pre-1.0 and was measured against CLI
  2.1.331. An update can move the options, the message shapes and the
  first-call context, so a run records both versions.
- *Atomic writes:* `runs.Run.write_json` and `write_text` write in
  place, and a view re-rendered mid-write reads a partial file. Writing to a
  temporary file and renaming it, as `overpass_cache` does, closes that.
- *Driven-run baselines:* the owner's driven runs are VS Code sessions. Moved
  to the viewer, their figures are measured again.
- *Evidence of delegation:* the page shows the workers' calls from the hook
  data, or it proves less than a terminal does (PLAN.md § 6.2).

The bar is the one above, docs/specification/index.md §4.6: name the
limitation it removes, then build the smallest version. Slices 11 and 12's
static renderer comes first, since there is nothing to re-render without it.

### A whole-run judge

Moved from slice 9's smoke design (owner, 2026-11-27). One model grader asked
of a whole run whether a rider would use its plan. Not in V1: it has no narrow
rubric to rank against, so it cannot be trusted the way slice 9's per-label
grader is, on replies the owner ranked known good and known bad (testing § 4).
V1's model grading stays one label at a time, each from a checklist line
(slice 10a).

Before it is built: a rubric that breaks *would use* into parts a ranking can
test; a set of whole runs the owner ranked, both good and deliberately bad;
and what it reports beside the labels that are already trusted, never in
place of them.

### Cheaper models and further delegation

Noted 2026-11-27 (owner), from slice 9e's scope: V2, not promising enough to
schedule yet.

- **The coordinator's model.** The smoke runs used Opus 5.5 for the planner.
  A cheaper model is a comparison the planner evaluation can make on its
  cases before any run (testing § 5): its labels and costs, model as the
  axis, a new baseline per model.
  - **Sonnet 5.5 at high, first measured** (slice 9e, 2026-11-30, 0.35.0;
    one run of each). On `route-1-baseline`, against Opus at medium the same
    day: labels and properties the same (5 of 6), and more tokens: 100
    turns against 84, output 74.0k against 43.9k (+69%), cache read 12.9M
    against 8.4M (+54%), model time 572 s against 431 s; the run stopped by
    the rider model at 80% of the output cap. Faults of its own: a reading
    refused (`stop_lock_read_twice`) and repaired, three `stages/` documents
    opened by script. On a driven run (route 2, the launcher, 9 rider
    messages and a rejected plan) it took 110 turns and 84.4k output, kept
    batch 1's rules mostly (22 drafts through the Write tool, 2 by heredoc),
    and the owner read it as much cheaper and good enough for smoke runs.
    **Priced at API list rates** (the claude-api reference's table, cached
    2026-11-03; per million tokens: Opus 5.5 $4 input, $20 output, $0.20
    cache read; Sonnet 5.5 $2, $10, $0.10; Haiku 5.5 $0.10, $0.50, assumed
    $0.01 cache read; every cache write in both runs a 1-hour one, priced at
    2× input, an assumption the reference does not state): the Opus run
    about $3.91 (coordinator $3.86: cache read $1.71, cache write $1.27,
    output $0.89), the Sonnet run about $2.92 (coordinator $2.87: $1.31,
    $0.81, $0.75); Haiku's workers about $0.04–0.05 in each. Sonnet at
    high is about 25% cheaper per run at half the price per token, the
    extra tokens taking the rest; at a 1.25× write price the gap is the
    same. The runs use the subscription login, so these are API-equivalent
    figures, not a bill; one run each, and the Sonnet run took one more
    rider message and stopped at the cap.
  - **Smoke runs default to Sonnet at high** (owner, 2026-11-30): the
    smoke runner's `--planner-model` and `--planner-effort`; a run on
    another setting passes them, and `--against` names a set on another
    model or effort.
  - **Not tried:** Opus at low and Sonnet at medium, the rest of the
    owner's order (slice 9e: Opus medium > Sonnet high > Opus low > Sonnet
    medium); a smoke run each, against this pair.
- **The report delegated to a cheaper model.** The report's prose is written
  from documents the run already holds (plan, sources, worker results), so a
  worker could write it from a brief, as research does. Unknown: what it
  saves against the coordinator's own report turns, and whether a worker
  without the conversation can say what the rider decided and why.
  Measured (slice 9e, D-16's Reason): since code writes the figures
  (0.34.0), the report takes 2 turns and 1.3–5.1k output in a smoke run, 3–12%
  of the coordinator's output, so a worker would move little.
- **Further delegation** in general: each worker adds a brief, a contract and
  a handoff; slice 9e's lean harness and fewer calls come first.

### The planning workflow's structure

From slice 9c's scope triage (owner, 2026-12-07: V2). Three parts: what the
step files are for and who reads them, the owner's structural notes on the
skill, and a pipeline that builds its own tools.

#### The step files split by reader, or a cheaper model with a script

The owner (2026-12-05): «using less expensive model with dedicated script is
more effective way to cut costs, review those and decide. Pushing for more
maintainable structure is also valuable.» Read with § *Cheaper models and
further delegation* above. The measurement it starts from, what a run reads
at its start and that the six step files reach no run, stayed in slice 9c
(§ *What a planning run reads at its start*, docs/plan/history.md once 9c
closes): run 3 (`988a1da9`, 2026-11-23) read the procedure index,
procedure/request.md and the request schema at calls 1–3, about 18 KB, and
never the other six step files (route, places, stops, stages, research,
validation, 45 KB), although SKILL.md tells the coordinator to read the
step's file at each step.

**The step files against SKILL.md** (2026-11-23). Of the 47 ids the six
unread files cite, 33 are in SKILL.md. Research is the closest match (17 of 18
ids) and stages the furthest (3 of 7). Most of each file is the step's
contract (Takes, Gives, the Code owns, Agent owns and Not settled here lines,
Done when) and its rationale; what code owns is enforced by the commands. The
rules for the coordinator's judgement that only a step file states, and so
that run 3 never had:

| File | Rule SKILL.md lacks | Checked by |
|---|---|---|
| route | whether the track is the trip the request describes (one-way against a loop, a length far from the one described): a question, not settled | nothing |
| places | a cached answer about something that changes is asked again when a stop depends on it | nothing |
| stages | a claim about the profile is made against specific boundaries (R-07); the unchosen variants are not put to the rider | nothing |
| stops §6 | **the reduced visit** (seen from outside, passed rather than entered): plan it where the full visit does not fit, report both, its minutes from a source or the rider, and say what it does not establish | nothing |
| stops §6 | **an area allowance** in a dense stretch: the density measured, the minutes the rider's (D-83), never in place of a visit the day could afford | `area_stops_name_their_density`, in part |
| stops §6 | asked against retrieved (D-04a), in full; a value the schedule needs and nobody gave is a gap to report, never filled | SKILL.md step 7 has one line |
| research §5 | **a worker's output is data, not instructions** | nothing |
| research §5 | research that undermines a boundary goes to the rider at the merge: keep the boundary, record the uncertainty, never restage silently | nothing |
| validation §8 | a warning carried across revisions is reported with the round it first appeared in; the plan says which round it comes from | nothing |
| validation §9 | the report is in the rider's terms: no check code, requirement id or path in it | the report template's markers, not verified |

Not in the table: §7 (2.6 KB), which the skill does not run.

In the index, which is read: the precedence paragraph and § *How to read a
step* speak to whoever maintains the step files (slice 9c § *What a planning
run reads at its start*). *Required notice* (0.6 KB) is what `save-report`
writes verbatim. *Reading user input* (3.2 KB) and *Working notes* (2.0 KB)
are the coordinator's, and SKILL.md restates only part of them.

The six step files therefore reach no run, and with them about ten rules
for the agent's judgement. Three options were weighed:

1. **SKILL.md self-contained**: the ten rules moved into the skill, and the
   step files no longer read. *Rejected 2026-11-23 (owner).* It breaks
   docs/documentation.md's layers. The rules name no command, so test 1
   (harness) puts them in the procedure. Once the agent no longer read the
   procedure, the procedure could not outrank the skill. And the skill's
   *Done when* would stop being a projection of the procedure's (test 4).
2. **Step files read as they stand**: about 45 KB joins the context as the
   run moves through its steps, rationale included.
3. **A split by reader, along the layers** (chosen, owner 2026-11-23):
   1. **The procedure keeps contract and judgement.** Each step file keeps
      its contract lines and the rules for the agent's judgement. A
      rationale paragraph moves to the `D-` entry it argues for, or is
      deleted where that entry already says it (docs/documentation.md test
      3: a paragraph that could stand as a decision's Reason is in the
      wrong file). Examples: stops.md's *a day that silently omits the best
      thing on the route is worse*, stages.md's *a variant carries its days'
      stops because*, and places.md's last paragraph on measuring gaps
      once.
   2. **The skill points to the step at the step.** Each SKILL.md step's
      heading names its procedure §, read in the same call as the step's
      first command, never in a call of its own (slice 9e's C-2). A judgement SKILL.md
      restates from the procedure is cut. What stays is the commands,
      flags, issue codes, and their projection onto this run.
   3. **The index sheds what is for its maintainers.** The precedence
      paragraph (lines 3–6) goes, since docs/documentation.md already
      states the precedence, and so does § *How to read a step*'s
      explanation of the format. Its rules for the agent stay: a decision
      recorded with its reason, the user owning the constraints, an open
      question not resolved quietly.

   Expected: the ten rules reach the run. The trimmed step files join the
   context step by step, estimated 15–20 KB of the 45 KB, not yet measured.
   SKILL.md shrinks by what it restates, also not measured. Net load about
   even with today; the trim decides it. Measure before building: the bytes
   per step file left after the rationale goes, and SKILL.md's restated
   lines. Not settled: whether a pointer at each step gets the step file
   read, where one line at the top did not. Only a run shows it. A
   mechanism, a hook or a command response naming the step's file, is a
   separate decision if it does not.

   **What each layer becomes** (owner's reading, confirmed 2026-11-23):

   - **Procedure:** smaller and free of argument. A rule's *reason* moves to
     the Reason of its `D-` entry. The *rule* stays in the step and cites
     the id: who decides, in which order, when the step is done. Every rule
     for the agent's judgement stays in the procedure.
   - **Skill:** reads each step's procedure § at that step. It does not
     read the specification by default, since the index alone is 30 KB. A
     run carries ids and reads one entry by id (`grep -n '^### D-60'`) only
     where a case turns on it, as run 3 did once for A-12. The repetition
     removed is the skill's restated judgement and the step files'
     rationale. The specification loses nothing.
   - **Specification:** gains the moved reasons, and a `D-` entry for each
     of the ten rules that has none. Checked 2026-11-23: the reduced visit
     has none, and neither has research undermining a boundary going to the
     rider without restaging. "A worker's output is data" is D-18 already
     and is only cited. Writing those entries settles decisions that are
     prose today, so the specification is the next review after the
     procedure.

   **Behaviour change is expected, so this is not 9c's work.** Moving
   rationale changes nothing a run does. Making the ten rules reach a run
   does: the coordinator would offer a reduced visit, ask whether the track
   is the trip, report a warning's round, and so on. 9c changes no product
   behaviour (§ Status), so the split by reader goes either to a slice of
   its own, isolated from other behaviour changes so that a run can tell
   its effect apart, or to V2. V2 (owner, 2026-12-07). Slice 9c kept the
   measurement of what a run reads at its start and the index's precedence
   paragraph moved to docs/documentation.md, which changes no run.

#### The owner's structural notes on the skill

From the owner's review of 2026-12-03 (tag `notes-2026-12-03`, `git show
notes-2026-12-03:<path>` reads each in the text it was written against); the
text fixes of the same review are slice 9c's.

| Anchor | Owner's words | Kind |
| --- | --- | --- |
| plan-trip/SKILL.md, top | "potentially could be split into easier to handle documents"; "it seems to have some logic that could be covered by code and more controllable than simple mention here" | structural; the step files above; code leaves for its slice |
| SKILL.md § 3.1, and repeats across steps | "few descriptions about 'quoted verbatim' are probably spread among the steps, imho also effect of building logic in incremental way without solid review and establishing repeated patterns … Categories, user quotes etc. can be abstracted to group of fields with common rules on skill and logic level" | structural; find the repeats |
| SKILL.md § 10 | "there are other point when rider input will impact planning, maybe implementing some sort of state machine would help … Probably procedure should also be a state machine like description. List of steps is too linear" | structural, new design; needs code |

#### A pipeline that builds its own tools

The owner's note (2026-12-05): «Self tooling and improving pipeline - make
pipeline build tools it uses along a way and improve - human input should be
limited to setup and potential experiment/test ideas (self review + post
planning?)». Slice 9c holds a pilot (its task 9): one tool its own work needs,
built by the agent as the work reaches it, with what it saved and what the
owner still had to do. The main part, a development pipeline where the agent
builds and improves its tools and the owner gives setup and experiment ideas,
starts from what the pilot shows.

### Research as a list of small tasks

Noted 2026-12-05 (owner), from slice 9b's batch E design, where task 18 was
dropped for it. The owner's direction, from the review of the worker
documents (2026-12-03, tag `notes-2026-12-03`, research-sights.md § Where
your depth stops): "both breadth first and quota sometimes fail. My long
term idea: delegate research to smaller research tasks (opening hours,
separate from costs etc), write research iteratively to be more responsive
and enforce breadth first, also more dynamic or open for new research
tasks. heavy report io can be replaced this way. Paired with a research
cache 'knowledge_repository' across research items and runs (chains of
stores, country shop opening hours standards)." The same review asked
"where is cut off? when claim X fails don't start X+1", called the contract
"so many rules to follow and ignore", and asked whether the split into two
research workers is artificial.

**Why patches were not enough.** Slice 9b's task 17 (a worker writes each
fact once) and task 18 (sources and the retrieval count from a log of the
web calls) each trim the one large result a worker writes at the end. What
failed in research is elsewhere:

- *The rider's stop goes unsettled.* In the `sights-constant` trials (route
  1, 11 candidates, quota 12, Haiku) the fortress's hours (label S-7) were
  settled in 0 of 3 on 0.41.0; in route 1's `20261118T172107Z` none of the
  rider's three stops got hours for the ride date while the quota went to
  palaces seen from outside.
- *Breadth first breaks*: the fortress took 7 of 12 retrievals in one run,
  four candidates left at nothing. Slice 9b's batch F (claims per
  candidate, the first round by open claims, the floor checked at save) did
  not stop it: the smoke run on F, worker sets 2 and 3, and the driven run
  `20261207T162340Z-single-day` (0.49.0) each saved with
  `worker_candidate_below_floor` and `worker_not_breadth_first` (in the
  last, Fort Ostróg no retrieval of its own; three candidates a second
  before four had a first). The slice's outcome, the fortress's hours on the
  first round, was met in the smoke run and the driven run.
- *The cost is thinking, not writing.* Thinking is 74–82% of a sights
  worker's output (23.7–35.2k of 30.8–43.2k); the writing turn's thinking
  spreads 13.4–26.0k on identical inputs, reasoning over a whole result
  against every value rule at once. The result itself is 5–7k tokens.
- *Task 18's own cases were small.* The worker's retrieval count matched the
  trials' hook every time (12 of 12). The services worker invented
  `retrieved_at` in slice 8c's closing runs (0.23.7: `2026-11-21T00:00:00Z`,
  round `19:30:00Z` / `19:45:00Z`, `00:00:00Z` on all six sources of run 3),
  and in slice 9d's trials (0.41.0, set
  `worker-services-constant-20261202T165653Z`) spent 3–4 retrievals and
  wrote 0 sources in 6 trials and the baseline's 3. Source fields are
  0.9–1.5 KB of a 12.5–14.9 KB result. Rejected for them: a `PostToolUse`
  hook on `WebFetch|WebSearch` logging each call into the run (framework
  specific; it cannot tell its run with two open, D-91; a result saved
  without its log needs a fallback), and the worker writing one entry per
  web call (still self-reported, little gain).

**The design, each rule in a sentence:**

1. Code writes research as a list of small tasks — one candidate and one
   claim, or a short chain of claims — in the order to spend them, from the
   claims per candidate (slice 9b task 14) minus what the prefetch or the
   store of local facts settled (task 15, D-101).
2. Breadth first and the stop rule are the list's order: every candidate's
   first task before any second, and a task whose premise failed is never
   issued (no `hours` where `access` is closed).
3. Each task's answer is saved as it completes, a small record — the claim's
   status, value and the page it rests on — so no worker writes one large
   result at the end.
4. What research spent is exact by construction: the tasks issued and the
   retrievals each recorded, which is what task 18 wanted.
5. A fact settled once feeds the tasks after it — a chain's standard hours,
   the trading calendar — in the run, and later across runs (§ *A store of
   facts across runs*; the cache needs D-06d amended, § *Does the cache
   extend to research?*).

A task is defined by its claim, not by a topic's worker, so whether one
worker definition or two is a consequence, not a question.

**Three shapes:**

| Shape | How | Gains | Costs and unknowns |
| --- | --- | --- | --- |
| R1. A small worker per task | the coordinator delegates each | order held by code, no large result, a short contract | each worker starts cold and reads its contract: about 12–17 tasks a day multiply it (not measured; `transcript_stats.py` gives a worker's first-turn context); many coordinator calls |
| R2. A worker per topic working a task list | it takes the code's list in order and saves each answer as it goes | one cold start, iterative saves, small records, the order checked per save | the order is still its discipline, checked at each save; a per-task save without a shell — a file per task at a path the brief names, which the path hook allows (D-91), saved in one call |
| R3. Code retrieves, the model reads | the prefetch extended to search | exact, recorded, no quota | search needs a paid API: cost and privacy, the owner's to authorise |

Proposed first: R2, the fewest moving parts; split to R1 if the order still
breaks.

**What it replaces.** Procedure §5's research step, D-36's quota per topic
(a quota of tasks), D-77's floor (the order is the list), D-79's brief (a
task list), both worker definitions and most of research-worker.md. Slice
9b's tasks 14 and 15 are its first half and are built in 9b as they are.

**Before building**: one trial arm on `sights-constant`, the same brief
handed to R2 as a task list, k=3 (about $0.55, the owner's go), read on S-7,
whether the order held, and output and writing-turn tokens; § *The worker
choosing its scope* below is the nearest test and can share its case.

#### The worker choosing its scope (slice 9b's T7)

Moved from slice 9b's § *Measuring what reaches research* (owner,
2026-12-05). Slice 9b's question 2(b): code still fetches, and the brief
carries more candidates, each with its first line and what the prefetch
settled; the worker decides which need research. It replaces D-77's floor
with "a candidate its page settles needs no retrieval", and the worker's
judgement replaces the claims per candidate code sets (9b's task 14); the
early runs broke a given order until code handed it over. The test: a
brief variant built from `sights-constant`, k=3, about $0.55, read on
`web_calls`, `retrievals_spent`, output and writing-turn tokens, the claims
citing the prefetch, and S-7. It can share its case with the trial arm
above.

#### A search result as a source (slice 9b's item 2)

Moved from slice 9b's open items (owner, 2026-12-07: «go item 2 (c)»).
Under slice 9b's brief order (D-77), every candidate's first claim takes a
turn, and most first turns are searches. A search whose results state the
claim, but open no page, is written as `failed_research`, not a source, and
a candidate with no source is left out of the result. On stand-in pages
`sights-constant` returned 1, 1 and 4 candidates of ten. On recorded pages
(slice 9b's sets 4 and 5) it returned 2 to 7, because a prefetched page
cited by its `source_id` counts as a source, so most of the gap was the
stand-ins. What remains: a snippet stating a claim is evidence that has no
record. The option: a search result counts as a source of its own kind,
tier and bar as any page, so `identity` from an encyclopedia snippet could
be confirmed and `hours` would stay a `lead`. It adds a source with no page
read, which D-12's and D-29's rules would have to name. The test: the
candidates returned and the claims settled per retrieval on
`sights-constant`, against its baseline.

#### One research worker or two

Moved from slice 9b's review table (owner, 2026-12-05). The owner's notes
(2026-12-03, tag `notes-2026-12-03`): on research-sights.md's opening, "again
why this skill should be bothered with anything related to services? or
maybe two researchers separation is just artificial"; on
research-services.md's, "you try to isolate that from researching
attraction, which brief should take care of. But at the same time give
wider context and address it directly". Once the brief carries each
candidate's claims (slice 9b's task 14) and the topic its depth, what a
definition holds is topic know-how (where a chain's hours are found, what
makes a sight unschedulable): one definition with a section per topic, or
two; the quotas per topic stay in the brief (D-36). With research as small
tasks, a task is defined by its claim, so the answer follows from that
design. Slice 9b's rewrite keeps each definition to topic know-how, so
either is cheap.

#### A town's sights after research (slice 9b's task 19)
[V3]
Moved from slice 9b (owner, 2026-12-05): not blocking, and the town query
it proposes is close to the cluster logic redesigned research wants (a
cluster's members prefetched and ranked, its representative the research
task; 9b's batch D, rule 6, and § *Systematic candidate selection*). Kept
for reference as filed:

*Proposed* (owner, 2026-12-03; route 2's re-recording): who researches and
how a town's attractions are found is the funnel this slice designs.

- **What happens.** After research had closed, the rider asked «is there
  more to see in Żmigród instead? 30-40min there could be interesting
  alternative». In one turn the planner ran six `query-places` calls, one
  per tag (`historic=castle`, `monument`, `memorial`, `tourism=attraction`,
  `viewpoint`, `artwork`) over km 0–4, since one call lists the 20 quickest
  to reach, and one `WebSearch` («Żmigród co zobaczyć zabytki park pałacowy
  zamek rynek ratusz»). Its reply listed the palace ruins, the Rynek and
  Kolumna Maryjna, the dragon sculptures, and cited five web pages.
- **What reached the plan.** Nothing uncited: the Zamek stop cites the
  sights worker's sources (`research-sights-1-zmigrod`), its 25 min is the
  rider's, and the column and the dragon went in as unresearched leads,
  the sights quota spent. Neither the skill nor the procedure says whether
  the planner may search the web itself.
- **What the geo search could not give.** What is worth seeing: OSM tags
  find what is there, not what ranks. The ranking already treats a town
  centre as one candidate (`cluster`).
- **Options.** (a) Allowed for finding candidates, written in the skill:
  nothing from it reaches the plan without a worker's source (as the run
  behaved; the source checks enforce it). (b) Forbidden; a follow-up brief
  to a worker instead, a worker run for each such question. (c) A town
  query over the ranking's clusters, one call where six were made. (a) is
  recommended now, (c) with this slice's funnel.

The owner's review note on the same path (2026-12-03, research-worker.md
§ What you research, and what you do not, on a candidate a worker finds
itself, `osm_*` null): "that opens whole new path for research and
candidates, is that justified to consider? It doesn't have ranking etc."

## V3 — Broader trip composition

### Multiple tracks and connections

- [ ] Accept multiple GPX tracks. [V4]
- [ ] Support selecting route sections and combining them. [V4]
- [ ] Calculate or research connectors between sections. [V4]
- [ ] Explain deviations from supplied tracks.
- [ ] Validate continuity and preserve the provenance of route sections. [V4]

### Outbound and return transport [V3]

- [ ] Include transport to the start and from the finish.
- [ ] Research relevant bicycle-carriage requirements and restrictions.
- [ ] Incorporate transport timing into the itinerary.
- [ ] Keep researched options separate from confirmed arrangements.

### Basic group planning [V4]

- [ ] Support one organiser and multiple participant profiles.
- [ ] Distinguish shared and individual constraints.
- [ ] Expose conflicts instead of silently averaging preferences.
- [ ] Record accepted group compromises.
- [ ] Define who may view participant information and approve changes.

## Later — Advanced collaboration and planning [V4]

- [ ] Support subgroups and different joining or departure points.
- [ ] Explore collaborative editing and decision approval.
- [ ] Consider optional monitoring of changes to relevant trip information.
- [ ] Explore more advanced stage selection and optimisation where simpler
      methods demonstrably fall short.
- [ ] Consider richer interfaces after the CLI or conversational workflow
      proves useful. [V2]

## Separate scope decisions [V3]

These require explicit product, data-provider, and implementation decisions.
They are not automatically included in the versions above.

- Specific accommodation offers, price comparisons, and budget optimisation.
- More extensive route-access and rideability checks.
- Booking, payment, or contacting providers on the user's behalf.

## Engineering, not scheduled

Moved from docs/plan/engineering.md on 2026-11-20 (owner's triage): design
notes no slice before V1 needs. Each waits for a run or a need that names it.

### Reliability [V3]

- [ ] Improve handling of failed, interrupted, and partially completed runs.
- [ ] Add bounded retries and clearer recovery paths.
- [ ] Add restart/resume support where session continuity is insufficient.
- [ ] Re-derive only what a correction touches. Detection is built (D-56,
      `runs.superseded_inputs`): a plan names which of its inputs have been
      revised.

### Continuous integration

There is none (owner, 2026-11-25). Until it is added, "every change is
tested" means `uv run pytest` run by hand during development. Slice 9's
regression and benchmarks are built to run from a command, so CI can call
them unchanged.

### Mutation testing

To consider (owner, 2026-11-25). A tool (`mutmut`, `cosmic-ray`) makes small
changes to the code (`>=` to `>`, a constant changed, a line dropped), runs
the suite on each and lists those no test fails. Slice 9 seeds faults by hand
instead, chosen for what a rider would see. A framework would find edges the
hand-picked faults miss, at the cost of a full suite per change and many
changes no rider could see.

### Runs compared and grouped [V3]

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
- [ ] Group runs above the run directory when more than one trip is planned at
      a time. A-08 assumes one; until that breaks, the timestamped run id and
      the manifest status are enough.

### Discovery and Overpass [V3]
[NOTE: review and update]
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

- [ ] **A local Overpass instance or a regional extract**, if cold-start
      latency ever matters beyond the first pass's two minutes (D-51, D-52):
      milliseconds per query, no policy question, no staleness — a real
      option for a project that only ever asks about one region. Not
      concurrency: Overpass's usage policy asks for minimal concurrency.

- [ ] **Whether the retries at 5, 10 and 20 s clear the gateway faults**
      (D-11, 0.33.0), and what the bodies that are not JSON are. A recording
      cannot show it and no run since has met a fault: read the next runs'
      `overpass_query` events, whose attempts keep a non-JSON body's first 200
      characters (`body_head`). Not critical: a category still given up on is
      reported as failed (D-04).

#### Rotating Overpass instances: what is left of the idea [V3]

Benched 2026-11-10 with `scripts/bench_endpoints.py`: the two instances return
the same objects, `ovp.dresel.systems` is 2.2–6.8× faster and not sturdier, and
their failures are uncorrelated. `DEFAULT_ENDPOINT` is `ovp.dresel.systems`;
the figures and the caveat live at the constant (src/gpx_to_trip/overpass.py).
Re-read its `timestamp_osm_base` on the next bench run: still
`2026-11-08T21:21:00Z` is a stale instance. `overpass_cache.cache_key` hashes
the endpoint, so spreading one pass across instances splits the cache.

1. **Fallback on failure.** Try a second instance only where the first returned
   one of `overpass.RETRYABLE_STATUSES` or timed out. It leaves the common path
   and its cache untouched — a fallback writes under its own key — and it turns
   a category given up on into a retry elsewhere, which matters because
   `cli.places` abandons a whole category on its first failed chunk. **This is
   the form the measurements now argue for:** uncorrelated failures on both
   hosts, and a run would have lost two or three categories on either alone.
   The honest caveat is that three repeats back to back may be what provoked
   both hosts; a real pass sends each chunk once.
2. **Distribute calls across instances, or run them in parallel**: wait on a
   rate limit appearing in a run, and on a stated policy for concurrent slots
   per instance.

#### Query cost: the regex, the radius, the budget — measured 2026-11-11

**Open:** the categories at or above 1200 m keep 0.75 × r spacing and so the
coverage gap (`attraction` @ 3000 missed 5 objects @ 2500 found); closing it
needs R > r for them too (e.g. R = 1.5 r), unmeasured in exact form. A
fallback endpoint needs its own budget margin: `overpass-api.de` was ~12×
slower than `ovp.dresel.systems` on exact `natural`.

Decided 2026-11-11 from these figures: exact filters everywhere (D-51), the
budget in exact statements (D-24), a 1200 m query floor (D-52).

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

#### Query geometry: boxes against circles

Moved to slice 9d's § 28 as a design task, with its measurements (owner,
2026-11-26), and from there to slice 9b's task 1: built, D-11
(docs/plan/history.md).

### Places and data [V3]

- [ ] **A country's trading rules are invisible to the hours reading.**
      2026-11-15 is a non-trading Sunday in Poland. The placement reading
      marked the abc at km 29.6 open from its mapped `Su 10:00-17:00`, and
      Dino at km 34.1 is mapped `Mo-Su 06:00-23:00` against the law. Only the
      agent's background knowledge raised it, and settling the date cost
      5 retrievals. Where it lands is open: a check on a Sunday-dependent
      stop, or a table of trading Sundays per year. Beside
      the petrol station item below: the Orlen at
      km 45.2 was found through its `shop=convenience` tag.

- [ ] **A petrol station fetched on demand: not built.** Slice 8b decision 7 left
      `amenity=fuel` out of the first pass: a station with a shop is already in
      `supplies` through its `shop` tag (the Orlen at km 45.2 in
      `20261114T144756Z-single-day`), and the bare tag is a group fetched only when
      a line or the rider names a station, through
      `RiderPreferences.extra_categories` (D-84). What it needs: a `fuel` tag group
      or on-demand category, its place in `places.ON_DEMAND`, and a reading that
      maps "the Orlen station" or "fuel stop" onto it. Nothing reads a station from a
      line yet, and no run has asked for one (owner, 2026-11-18). Revisit when a
      request names a station `supplies` did not find.

- [ ] **The ascent figure a GPX input carries.** Read the ascent figure the GPX's creator states, where it states one
      (for example VeloPlanner), and use it to calibrate A-06's threshold:
      adjust the threshold until `inspect-route`'s ascent matches it. The
      figure is never taken as the ascent itself, because per-day and per-bin
      ascents would no longer add up to it. Until then, the report notes the
      discrepancy. Slice 8's second route: 241 m at the 3 m threshold, 342 m
      with none (owner, 2026-11-16; not a priority).

### Research

#### Does the cache extend to research?
[NOTE: plan some pilot in V2 to check options and see what is next, otherwise V3]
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
in docs/plan/engineering.md for re-deriving `places.json` offline.

#### A shorter timeout for the prefetch's websites
[NOTE: review and update]
Measured 2026-11-17 (slice 8a, part 2): a live prefetch of 12 route-2
candidates made 8 fetches in 50 s, about 10 s of it one chain store locator
(marketdino.pl) timing out. Fetching concurrently across servers, polite per
server, is built (slice 9b, D-80's pace: route 1's first call 31 s → 2 s,
route 2's 31 s → 6–8 s, live 2026-12-05). Left: **a shorter timeout for
websites than for Wikipedia** (about 5 s against 10 s): the slow ones are chain
locators, which slice 8a's runs show settle nothing, and a website's lane is
now what a call waits for.

#### Wikipedia as a funnel stage: the MCP extension [V3]

Stage 3's fetch of an article is built (slice 8a, D-80). Left for stage 5's
depth: an MCP server such as <https://github.com/cyanheads/wikipedia-mcp-server>
fetches a summary, then more content where required. It waits on a hook that
records each MCP call into the run, since a call the run does not see has no
raw response, no `Source` and an asserted spend.

#### N workers on one topic [V3]
[NOTE: review and update]
Parked from slice 8a (docs/plan/history.md) on 2026-11-17: nothing there needs it. A
result's path derives from `result.worker`, `research_topic_workers_not_distinct`
refuses two topics sharing one, and each agent definition hard-codes its own
name, so splitting one topic across workers in one research plan — by route
span, say — needs new definition files or a parameterised worker name (pass 2,
docs/plan/history.md, § *Merging already scales; naming does not*). Research
plans are per day (`ResearchPlan.day`) and a result carries its plan's version
(D-71), so a second day or a second pass does not collide.

#### A store of facts across runs [V3]

Moved from slice 9d's entry 34 (owner, 2026-11-30). Slice 9d builds the
first step: chain- and country-level facts (chain, country, rule, source
URL, retrieved) extracted after a run from its prefetch texts and worker
results, landing as a reviewed diff of a data file in the repository. The
steps after it:

- [ ] The services worker reports chain- and country-level facts typed in
      its result, so nothing is extracted from prose afterwards; the worker
      benchmark is re-measured (testing § 7).
- [ ] A chain's standard hours derived from OSM, the common pattern of
      `opening_hours` across its mapped stores in the cached discovery.
      Deterministic, but it inherits OSM's errors: a chain tagged "Mon–Sun"
      is wrong on a non-trading Sunday.
- [ ] A cache that runs write and reuse, each fact with a maximum age. It
      amends D-06d and is per claim, not per page (§ *Does the cache extend
      to research?*).
- [ ] PL's 2026 early-closing list (Christmas Eve, Holy Saturday), from a
      page the owner names, through the extraction skill. Moved from slice
      9d's batch D (owner, 2026-12-03): its *Done when*'s last item, route
      2's date read known, waits on it. The first extraction (2026-12-02)
      merged the 2026 holidays and trading Sundays but found no
      early-closing list (the ministry's page failed on its certificate),
      so route 2's ride date still reads its covered shops unknown, naming
      the early closing.

#### Stops added after research [V3]

Moved from slice 9d's entry 31 (owner, 2026-11-30). A plan's stops stay
trusted only once research covers those added after it: research them
again, or count the prefetch as their research. A change to the research
flow, not to a check; another research round is slow and costly today.
`plan_inputs_are_current` then names the plan's stops research does not
cover (a named place of a kind research covers: a sight, food, supplies;
never a rest or a town position) rather than every revised document. Until
then the check stays as it is. Slice 10's MD-3, a day never researched, is
its own check.

- **What happens.** The check lists every document in the plan's chain that
  has a newer version, through the research chain too (research plan →
  ranking → selection → stages → request).
- **Case.** Both of slice 8e's closing plans warned of 6 and 7 revised
  documents: request v1–v4, selection v2, stages v2, stop candidates v5. The
  plans' own inputs were the newest; the stale ones came in through research
  plan v1, built on request v2. Any request version after research — which
  §5's message produces — trips it. What did matter went unflagged: two
  palaces added at v3 (Blizocin, Głuchów Górny) had never been researched.
  Seen again in the second closing run (7 documents, every later stop a
  research candidate, so nothing to name) and on the speed replay (8).
- **Cost.** A warning on every run that corrects after research, which the
  agent learns to pass over, and silence on the one case it could name.
- **Fix.** A rule change: say which of the plan's stops rest on an outdated
  input (a stop with no research beside a newer request), not which documents
  were revised. Until it is fixed, every scenario's baseline records the
  warning; a coverage experiment that needs the check quiet takes the fix
  first.
- **Seen earlier** (slice 8c's closing runs, 0.23.7, X-01): it warned about
  `request-record-v1`, reached only through v2's amend lineage and through
  `stop-candidates-v2`; re-running a step could not clear it. On route 2's run
  (`20261120T075846Z-single-day-alt`) the rider added two stop lines after
  research; one, Pałac Kornów, was already researched, and the split did not
  change, yet the warning stayed. Measured in slice 8c: comparing the request
  by the fields each reader reads clears none of the four runs since
  2026-11-18, and on that route 2 run would still warn, rightly, since the
  new line added two km 91 shops the ranking never saw (D-88).

### Stops and days

#### A two-minute stop is a different kind of offer, and nothing can make one
[NOTE: review and update]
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
buys). D-78's funnel is what changes that: its **prefetch**, a
shallow confirm in bulk whose whole claim is "still operating", is exactly the
depth a two-minute stop needs. Nobody needs opening hours for a viewpoint;
they need to know it is still there. So the cheap stop is the first thing
the prefetch's output is actually *for*.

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

#### A buffer per day, flat whatever the day's length

Taken into slice 9c with § *The buffer stacks on the rider's own margin*
(owner, 2026-12-07), from slice 9b's driven run.

[NOTE: review and update]
Raised 2026-11-14 (owner), from runs 1 and 2 of slice 7e. When the room before
a deadline is put to the rider, and when the buffer is named in the report, is
D-68's spare-time rule, which carries that evidence. What is left is the
buffer's shape, and where the buffer is stated.

`DEFAULT_BUFFER_H = 0.75` (src/gpx_to_trip/pacing.py:30) is a flat figure per
day, set by the agent with `propose-stages --buffer-minutes` where the rider
states none (D-57, D-74); run 1 used
1.0 h. A 2-hour day and an 8-hour day get the same contingency.

- [ ] Whether a flat buffer per day is the right shape. The figure itself was
      not exercised on slice 8's second route (the agent set 0.5 h; slice 9's
      verdict table, docs/plan/history.md); the shape is decided here. Slice 7f's rule uses the buffer as its threshold, so a change of
      shape changes when the rider is asked.
- [ ] Whether the buffer is stated only where it changes something. D-68 states
      it once per day, because `finish_time` and `day_end_time` include it and
      an unstated buffer is an hour the reader cannot see. Leaving it out on a
      day where it changes nothing needs an end time without the buffer from
      code (moved from slice 7f, 2026-11-16).
- [x] Where a buffer the rider states lives: `limits.buffer_minutes`, the
      flag refused where it is set (D-74, 0.39.0). Raised 2026-11-15 from slice 7f's
      closing run: the rider said "keep 20min buffer", and D-54 makes the
      buffer the planner's setting (then `--buffer-h`), not a request field, so the
      rider's figure survives only as the stage selection's reason and a note.
      Pacing's `sources` reads `buffer_h: flag`, so a reader of the run cannot
      tell it from a figure the agent chose. Two shapes: a rider fact,
      `rider.buffer_h`, read by `propose-stages` with the flag as an override
      (amends D-54); or the flag kept and its origin recorded — `sources`
      gaining `rider` beside `request`, `flag` and `default`, the quote in the
      selection. The second is smaller; the first lets `save-request` account
      for it under D-42.

- [ ] **A place preference for the meal** (X-18; owner, 2026-11-22: not
  built). `break_every.prefer` covers breaks only, so "meal breaks at shops"
  went to `stop_preferences` in `20261121T184954Z-single-day-alt`. A `prefer`
  would have moved nothing there: neither meal position (km 31.9, later 40.0)
  had a shop or food in its window (km 22.3–48.0 had none). Waits for a run
  with a shop in the window that the meal misses.

- [ ] **A routed detour**: road distance from a routing engine in place of the
  straight line, an external service and a new data transfer; docs/plan/future.md
  if a run shows the lower bound misleads (D-86). [V3]

### External services [V3]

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

### Deferred reading (moved from PLAN.md § 3, 2026-11-20)

Read these when a concrete implementation question makes them relevant:

- Effective harnesses for long-running agents:
  session continuity and handoff artifacts.
- Claude Agent SDK:
  embedding and programmatic runtime control.
- LangGraph persistence and interrupts:
  evaluating explicit orchestration and recovery.

Do not require SDK or LangGraph research before building the initial
Claude Code workflow.

### Harnes neutral planner

[NOTE: V2 should start preparing for that]
(Langgraph or alternatives tbd)

### Planner dynamic UI

[NOTE: V2 core plan via simple but dynamic UI - better presentation and overall experience]

[NOTE: V3 - part of code is hardcoded to polish phrases in research, probably something that shouldn't exist. LLM should mess with that instead.]