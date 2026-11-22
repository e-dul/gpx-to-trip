# Future versions

Proposed directions, not commitments. PLAN.md § Where the rest of the plan
lives says when this file is read: when a version reaches it, not before.

These are not prerequisites for the current milestone. Reprioritise them
based on experience with the working workflow and actual trips.

Do not implement future features unless they are part of the active task.

## V2 — Refine plans and learn from trips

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
`src/gpx_to_trip/schedule.py`, the reach budget, cost weights, density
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

Deferred for future work on 2026-11-06. pass 2 (docs/plan/history.md) § *A worker's
starting context* named one thing it could not check: whether project
`CLAUDE.md`/`AGENTS.md` are injected into subagent context. If they are, every
research worker starts loaded with *development* instructions, which is the one
scope AGENTS.md § Scope explicitly separates from a planning worker's. Cheap to
establish and cheap to fix if true; it waits because no run has shown a worker
acting on them.

### The plan opens as a recommendation and is specified by the rider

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
- [ ] Improve riding-time estimates and expose their assumptions.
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
      at a kilometre becomes a stop somewhere that exists (A-13).
- [ ] Add opening-hour and arrival-window checks.
- [ ] Integrate weather information with explicit forecast limitations.
- [ ] Improve fallback suggestions for unavailable stops or services.
- [ ] Revalidate affected days when new information changes feasibility.
- [ ] Support routes that cross a time-zone boundary: carry the zone with each
      day's times and say which zone a start or finish time is in. V1 declines
      such a route instead (procedure §1, A-03).

### The audit agent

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

## V3 — Broader trip composition

### Multiple tracks and connections

- [ ] Accept multiple GPX tracks.
- [ ] Support selecting route sections and combining them.
- [ ] Calculate or research connectors between sections.
- [ ] Explain deviations from supplied tracks.
- [ ] Validate continuity and preserve the provenance of route sections.

### Outbound and return transport

- [ ] Include transport to the start and from the finish.
- [ ] Research relevant bicycle-carriage requirements and restrictions.
- [ ] Incorporate transport timing into the itinerary.
- [ ] Keep researched options separate from confirmed arrangements.

### Basic group planning

- [ ] Support one organiser and multiple participant profiles.
- [ ] Distinguish shared and individual constraints.
- [ ] Expose conflicts instead of silently averaging preferences.
- [ ] Record accepted group compromises.
- [ ] Define who may view participant information and approve changes.

## Later — Advanced collaboration and planning

- [ ] Support subgroups and different joining or departure points.
- [ ] Explore collaborative editing and decision approval.
- [ ] Consider optional monitoring of changes to relevant trip information.
- [ ] Explore more advanced stage selection and optimisation where simpler
      methods demonstrably fall short.
- [ ] Consider richer interfaces after the CLI or conversational workflow
      proves useful.

## Separate scope decisions

These require explicit product, data-provider, and implementation decisions.
They are not automatically included in the versions above.

- Specific accommodation offers, price comparisons, and budget optimisation.
- More extensive route-access and rideability checks.
- Booking, payment, or contacting providers on the user's behalf.

## Engineering, not scheduled

Moved from docs/plan/engineering.md on 2026-11-20 (owner's triage): design
notes no slice before V1 needs. Each waits for a run or a need that names it.

### Reliability

- [ ] Improve handling of failed, interrupted, and partially completed runs.
- [ ] Add bounded retries and clearer recovery paths.
- [ ] Add restart/resume support where session continuity is insufficient.
- [ ] Re-derive only what a correction touches. Detection is built (D-56,
      `runs.superseded_inputs`): a plan names which of its inputs have been
      revised.

### Runs compared and grouped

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

### Discovery and Overpass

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

- [ ] **A local Overpass instance or a regional extract**, if cold-start
      latency ever matters beyond the first pass's two minutes (D-51, D-52):
      milliseconds per query, no policy question, no staleness — a real
      option for a project that only ever asks about one region. Not
      concurrency: Overpass's usage policy asks for minimal concurrency.

#### Rotating Overpass instances: what is left of the idea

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

### Places and data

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

#### The prefetch fetches one URL at a time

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

#### Wikipedia as a funnel stage: the MCP extension

Stage 3's fetch of an article is built (slice 8a, D-80). Left for stage 5's
depth: an MCP server such as <https://github.com/cyanheads/wikipedia-mcp-server>
fetches a summary, then more content where required. It waits on a hook that
records each MCP call into the run, since a call the run does not see has no
raw response, no `Source` and an asserted spend.

#### N workers on one topic

Parked from slice 8a (docs/plan/history.md) on 2026-11-17: nothing there needs it. A
result's path derives from `result.worker`, `research_topic_workers_not_distinct`
refuses two topics sharing one, and each agent definition hard-codes its own
name, so splitting one topic across workers in one research plan — by route
span, say — needs new definition files or a parameterised worker name (pass 2,
docs/plan/history.md, § *Merging already scales; naming does not*). Research
plans are per day (`ResearchPlan.day`) and a result carries its plan's version
(D-71), so a second day or a second pass does not collide.

### Stops and days

#### A two-minute stop is a different kind of offer, and nothing can make one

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

- [ ] **A place preference for the meal** (X-18; owner, 2026-11-22: not
  built). `break_every.prefer` covers breaks only, so "meal breaks at shops"
  went to `stop_preferences` in `20261121T184954Z-single-day-alt`. A `prefer`
  would have moved nothing there: neither meal position (km 31.9, later 40.0)
  had a shop or food in its window (km 22.3–48.0 had none). Waits for a run
  with a shop in the window that the meal misses.

- [ ] **A routed detour**: road distance from a routing engine in place of the
  straight line, an external service and a new data transfer; docs/plan/future.md
  if a run shows the lower bound misleads (D-86).

### External services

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
