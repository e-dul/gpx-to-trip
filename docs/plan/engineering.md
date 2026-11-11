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
- [ ] Improve dependency tracking for local plan corrections.
- [ ] Add restart/resume support where session continuity is insufficient.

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
      (docs/plan/pass-2.md § *Smaller things*) is one instance of the same
      absence.

      The decision: every tool call's output is addressable and nothing is
      overwritten; the manifest carries the mapping from those documents to
      the plan version built from them, and from a plan version to the report
      that reports on it; the report is versioned with it. A planner decision
      log is attached to the same mapping later, so a past iteration can be
      opened and read as what was decided from which data. Procedure
      § *Working notes* states the obligation; this entry is the mechanism.

      What it unblocks, which is why it is not cosmetic: discovery may then run
      several times with different parameters and D-22's refusal can go
      (*`propose-stages` — the open questions* below, which names the three
      path and glob sites); a §9 figure traces to a saved artifact
      (docs/plan/slice-7c.md); and a §10 correction can show what differed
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

- [ ] **Start discovery before §1 finishes, and spend the wait on the
      request.** Discovery needs the track, which §0 has. It needs the category
      list, which depends on the rider's interests — but only for `attraction`.
      A riding day turns on `food`, `water`, `supplies` and `rest` whatever the
      rider is interested in, so those four can be sent on the track alone
      while §1 establishes the interests that decide the fifth. At current
      figures the four take ~80 s and `attraction` ~10 s, so the data would
      usually be in before §1's questions are answered. The wait is
      spent on the conversation that was going to happen anyway, no query is
      wasted, and the ordering is forced by the data rather than chosen for the
      interface. The mechanism is a background call; no new infrastructure.
- [ ] **Define what happens when a query fails mid-conversation.** The cost of
      interleaving: Overpass failing on chunk 2 of 3 while the rider is
      answering a question about preferred daily distance. Surface it
      immediately rather than finishing the question first — a failed category
      changes what the rest of the run can claim, and a run that buries that
      under a conversation ends with a gap nobody noticed.
- [ ] **Say what is happening, and never imply work that is not.** Per-chunk
      progress on stderr already states the category, the chunk, the vertex
      count and the radius, which is a true statement about a call in flight.
      What it should add is the cache's age on a hit, because that is the figure
      the rider's trust rests on. A spinner implying work the run is not doing
      is the one interface move this project cannot make, given that its whole
      posture is that unknown is reported as unknown.

Where this lands: the interleaving is a step-ordering change in
docs/trip-planning/procedure.md §3 and in the skill, not a code change. The
cache-age line is `cli_places`. If cold-start latency ever genuinely matters beyond
this, the answer is a local Overpass instance or a regional extract, not
concurrency — milliseconds per query, no policy question, no staleness. That is
a real option for a project that only ever asks about one region.

### Systematic candidate selection

Discovery positions hundreds of candidates and a research brief can afford a
handful. Slice 3 chose six of 406 by hand, on criteria stated in prose, with
nothing able to check them — the selection is the least inspectable step in the
whole workflow, and it decides what the plan can possibly know.

The data to decide it deterministically is now kept: `heritage` and `ref:nid`
give listing status, `wikidata` and `wikipedia` give a prominence signal, and
`name` separates a mapped object from an anonymous one. What is missing is the
rule.

- [ ] `rank-candidates` — a subcommand of its own, reading a run's
      `places/places.json` and writing the ranking back into the run. Not part
      of `find-places-along-route`: the query is the expensive, rate-limited
      part and the ranking is pure computation over its output, so re-ranking
      with different weights or a different span must not cost a live query.
      As its own call it also lands in `events.jsonl` with its parameters,
      which is what makes the ranking a brief rests on reproducible. The name
      says the boundary: code **ranks**, the agent still **selects**, and a
      selection that departs from the ranking states why.
- [ ] Rank from the kept tags and the geometry: listing status, whether the
      object is named, distance from the track, and the span it falls in.
- [ ] Detect clusters, and treat this as part of the ranking rather than a
      later tidy-up. 80 wayside chapels in the first 1.5 km around Bardo and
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
- [ ] Pass `website` and `opening_hours` into the brief where discovery already
      has them, so a worker's budget goes on what is not already known.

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
an error to be designed out.

Not a prerequisite for anything: a hand-built brief works, it is just not
reproducible. This matters when a run has to be defended or repeated.

**Half of that argument is answered, so a later session does not re-derive
it.** docs/plan/slice-6.md makes the research plan a run artifact — the topics,
their quotas and the candidate list each one was given, by OSM id — so *which
candidates were selected* is recorded and auditable without a ranking. What
stays unanswered here is the *rule*: a selection nobody can reproduce from the
data is still one person's reading of 406 candidates, and that is what
`rank-candidates` would fix.

### `suggest-stops` — the fused view exists and the placement step does not read it

**Status: proposed by the project's owner after reading docs/plan/pass-1.md and
docs/plan/pass-2.md, and named as a tool rather than designed.** The slice is
docs/plan/slice-7b.md. What is below is the argument, the one measurement it
rests on, and the questions a design step has to answer — not answers.

**The gap in one sentence.** `places/route-bins-<track>.json` already holds
terrain and candidate density per kilometre, and the step that decides where a
stop goes reads none of it: `evaluate-day` places positions from per-leg
distance and ascent, the flat speed and the ascent penalty alone
(docs/plan/pass-1.md § *Where a stop comes from, and on what data*), and
`match-stops` then matches candidates to whatever position came out.
`propose-areas` is the only reader of the bins and it reads **one category's
counts** (`--category`, default `attraction`, src/gpx_to_trip/cli_day.py:502)
and none of the terrain columns. So the fusion is an artifact nobody consults
at the moment of the decision.

**What three findings turn out to be one finding.** pass 1 names them
separately and says so: the kind weight, the movable break, and a change in the
speed assumption relocating every mark. All three are the same absence — a
riding-time mark is computed without reference to what is at the kilometre it
lands on.

**The measurement, from this run's own bins** (`20261105T200405Z-single-day`,
`bin_km: 1.0`; the bins' `riding_min` is the 16 km/h default model, so the
cumulative hours below are the bins' own and not the day's):

```
km 21-22  asc   0.0  desc  92.2   food 1  sup 0  att  0  rest  2   cum 2.01 h
km 22-23  asc   0.0  desc 122.6   food 3  sup 1  att  7  rest 13   cum 2.07 h
km 23-24  asc   0.0  desc  27.1   food 3  sup 1  att  5  rest  2   cum 2.14 h
km 24-25  asc   0.0  desc  20.8   food 0  sup 0  att  3  rest  1   cum 2.20 h
km 25-26  asc  12.7  desc   4.4   food 0  sup 0  att  0  rest  0   cum 2.27 h
km 26-27  asc   0.0  desc  27.1   food 0  sup 0  att  1  rest  0   cum 2.34 h
km 27-28  asc   0.0  desc  19.5   food 0  sup 0  att  0  rest  0   cum 2.40 h
km 28-29  asc   0.0  desc  19.0   food 0  sup 0  att  1  rest  0   cum 2.47 h
```

Slice 6a's run took the 16 km/h default and its 2.0 h meal mark fell at
km 23.26 — inside
km 22–24, which holds **6 of the route's 113 mapped food candidates and 15 of
its rest objects across two flat, descending kilometres**. Pass 1 rode the rider's stated
20 km/h and the same mark fell at km 27.08, in a **four-kilometre
stretch (km 24–28) holding no food candidate at all** and one attraction; the
meal became a convenience shop. The route's mean is 6.28 food candidates per
occupied kilometre over 18 occupied kilometres, so km 22–24 is not marginally
better than km 27 — it is the difference between a cluster and a desert, and it
is 3.6 km back along a descent. **The data that says so was in the run, in one
file, in both passes.** That is the whole of the argument for this tool.

**What it must not be.** Not a placer. `evaluate-day` owns the schedule and
D-31 says a derived break is never moved by a *rule* to reach a place, because
moving distorts a schedule the riding time determined; procedure §6 says the
**agent** may move one with the reason recorded. A tool that relocated marks
would overturn D-31 by the back door. The output is therefore a *reading* of
positions the schedule already produced, carrying what the agent needs in order
to exercise the judgement §6 says is theirs — which is also what makes a first
version free of any new fitted constant, and so independent of
docs/plan/slice-8.md.

Questions a design step has to answer:

- **What is the unit of the answer?** Per derived mark, "here is your
  kilometre, here is the terrain, here are the counts by category, and here is
  the nearest kilometre within ±N that is better and what moving there costs in
  riding minutes" — against a route-wide reading that names every stretch worth
  a stop whether or not a mark is near it. The first is an annotation of a
  schedule and the second is a candidate generator; they are different tools
  and only the first is cheap.
- **Does it score, or does it report?** **D-23 already answers this for the
  table** — "The dimensions stay separate. No combined score: collapsing them
  decides in advance which question is being asked" — so a scoring version is
  an argument against a recorded decision, not a free choice, and it would also
  be a constant fitted to one route (docs/plan/slice-8.md). Reporting the
  columns costs nothing and is consistent with D-23; the counter-argument is
  that an unweighted table is exactly what the agent already has and ignores,
  which makes the open question what a *projection* adds over the artifact —
  the marks, the spans between them, and the cost of moving, none of which the
  bins carry.
- **Where does the kind of place enter?** `candidate_weight` has no term for
  what kind of place a candidate is (D-32, pass 1), so a shop and a restaurant
  are worth the same to a meal. A kind component in the weight and a per-kind
  count in this tool's output are two different fixes to that, and they may
  both be wanted: the weight orders what is in reach, this orders where to look.
- **Several readings, or one?** The owner's second ask is variants to reason
  about. `propose-areas` overwrites its artifact per call
  (docs/plan/pass-2.md § *Smaller things*), which is the same fault one step
  over, so a tool whose point is to be run at several parameter settings has to
  name its artifact by its parameters before anything else.
- **What does it do on a multi-day route?** The bins are route-wide and
  cumulative from the route start with no day boundary applied, which the
  artifact's own `note` states. A day's marks are day-relative, so the join is
  arithmetic the tool must do rather than assume — and the stage boundary moves
  it, which is `propose-stages` (PLAN.md §4.1) and unbuilt. A first version is
  per-day over a span given to it, and must not silently assume one day.
- **Does it read `places.json` as well as the bins?** Counts answer "where",
  names answer "what". `propose-areas` already takes both (`--places`, for the
  weight of what is in a window rather than only how many), and it reports the
  difference rather than presenting an unweighted figure as a weighted one —
  the precedent to follow.
- **Is this the projection pass 1 asked for, or a tool beside it?** pass 1
  § *Reading a tool response requires reprocessing it* wants a narrow read of a
  response that already exists. This is a narrow read of an artifact two steps
  earlier. If one `--field` selector answers both, this tool is smaller than it
  looks.

### A settlement is a category, and may be the unit a decision is stated in

**Status: proposed by the project's owner, not designed.** The details below
are the questions a design step has to answer, not answers. Two things are
proposed together and a design step may well keep them together or split
them; neither is settled here.

**The category.** OpenStreetMap carries `place=city|town|village|hamlet` as
mapped objects, and nothing in this project queries them. `places` opens by
saying a discovery pass exists because "a boundary picked without knowing where
the next settlement lies cannot become an overnight area" (D-10), and
docs/specification.md §3 says the pass "locates candidate settlements, water,
and resupply" — so a settlement category is assumed by the text in two places
and absent from `CATEGORIES` (src/gpx_to_trip/places.py:53). Today a settlement
is only ever inferred from the density of other categories' candidates (D-27).

**The unit.** The proposal is that a decision reads better stated over a
settlement than over one place inside it: *Srebrna Góra — three mapped food
options, X, Y and Z* rather than a meal stop committed to one café, and
*Bielawa* rather than km 41.2. The same for an overnight area, where a mapped
`place=town` names what D-27's density already selected.

**What already exists, so a design step does not rebuild it.** D-26's
`alternatives` is this shape: stops a stop could be replaced by, never taken as
well, their time outside the day's budget — so offering three cafés in one town
cannot inflate the day, and the exclusion is structural rather than a rule each
check remembers. D-27 is the same idea one scale up: a stretch dense enough to
spend an allowance *in* rather than to visit one place in, with `StopSpan`
already modelling a stop that covers kilometres. What neither has is the
settlement's **name**, which is the whole of what makes the decision readable.

**The non-negotiable, stated first because the value of the proposal is one
sentence and the sentence is one word from a fabricated claim.** Three mapped
restaurants are three mapped restaurants. "You will find something to eat in
Srebrna Góra" is a claim about availability that nothing in the run
establishes: it asserts a place is open and trading on the ride date, which is
exactly the verification D-11, D-29 and L-08 refuse to assume from a mapped
tag. The honest form names what is mapped and what is unknown — *three mapped
food options, hours unknown* — and sharpens only as far as the data goes once
docs/plan/slice-6a.md's hours check exists: *two of three mapped as open at
12:40, one unmapped*. A design step that cannot keep the wording inside that
bound has not finished.

**The questions, in the order a design step meets them.**

- **Membership.** `place=*` is a node, not a polygon. Which discovered places
  belong to a settlement is the first thing the proposal needs and the thing
  OSM makes least available cheaply: administrative boundaries are relations
  and expensive to query, `addr:city` is sparsely tagged, and a fixed radius
  around the node makes a hamlet and a city the same size. A radius scaled by
  the node's own `place` rank is the cheap candidate, and it is a new fitted
  constant of the kind D-27's factor was — so it needs the same treatment: a
  measurement over a real route, and a check of whether the ranking is
  load-bearing over the plausible range.
- **Does a stop take a settlement, or a place in it?** D-25 has a stop take a
  place in reach of its position, with the reach cost in metres. A settlement
  stop has to say what the cost is measured to — the node, the nearest member,
  or the member finally chosen — and the three differ by more than the budget.
- **What the hours check means over a settlement.** A settlement is never
  shut. slice-6a's task 6 checks a matched place against its mapped
  `opening_hours`; over a settlement the honest claim weakens to *at least one
  member plausibly open*, which is both softer and more defensible than the
  per-place form, and is a different check.
- **Duration.** A settlement stop's time is not the sum of its members, and
  must not grow because the town is large. It stays A-12's derived break or
  D-27's stated allowance — the same reason D-25 leaves `duration_min`
  unchanged on a match, so that a successful match cannot inflate a day.
- **Query cost.** A category's vertex spacing derives at 0.75 of its own radius
  (`places.vertex_spacing_for`), so a large radius is cheap in statements; what
  needs checking is the whole request against D-24's budget, and whether four
  `place` values want one category or several.
- **The empty settlement is a result.** A `place=hamlet` carrying no amenity at
  all is the honest *nothing here*, and today it is indistinguishable from
  unmapped road. This is the one case where the category adds information that
  no density measure can.

**What it would buy, in the order the proposal puts it.**

1. A stop stated as a settlement with named options, which is a decision a
   rider can act on rather than a committed guess.
2. An overnight area that names the town D-27's density already found.
3. A day's summary that lists the places along the way including the towns —
   which is `render-report`'s, and still deferred. The slice that adds the
   category emits the data; the prose is later.
4. **Research direction, which is the strongest of the four.** One topic for
   the food question in a settlement instead of eight independent cafés: fewer
   retrievals against A-17's cap, and procedure §5's "research a service only
   where the day turns on it" becomes a test over a settlement rather than over
   a candidate. It is also what a shallow pass over hundreds of cheap
   candidates needs (§ *Research is staged*).

Where it lands: docs/plan/slice-8b.md, after docs/plan/slice-8.md and
docs/plan/slice-8a.md. It was 6b, between 6a and 7, and was moved on the
project owner's decision because nothing makes it critical: the one dependency
— the placement step and the hours weight being written twice — went when both
were built as D-40, and the premise rests on a reading of the code rather than
on a run's measurement.

The argument that pulled it earlier, that a rider driving a run wants to say
*stop in Bielawa*, is real and is not a dependency: slice 7 keeps its route and
its figures fixed, so a rider naming a settlement is a thing that slice can
leave undone. The argument that pushed it later is stronger than it looked.
The settlement work introduces a membership radius, and slice 8 is where a
constant fitted to one track meets a second one — so arriving after 8 means
choosing that radius with a second route in hand rather than fitting it to the
first and re-examining it immediately.

### A petrol station is a supplies place

`supplies` matches `shop=supermarket|convenience|bakery|greengrocer` and
`amenity=marketplace` (src/gpx_to_trip/places.py:85). A petrol station is none
of those: it is `amenity=fuel`, and on a back road it is often the only thing
open on a Sunday, late in the evening, or in a village with no shop at all.
Its forecourt shop carries water, food and basic supplies, which is exactly
what the category is asked for.

- [ ] Add `amenity=fuel` to the `supplies` tags, and say so in the category
      description — the description is what a source register row reads as
      (D-35), so a station found under "supermarkets, convenience shops,
      bakeries, greengrocers and markets" would be unexplained.
- [ ] Decide whether a station is a `supplies` match or its own category.
      Against its own: a rider asking "where can I restock" does not care
      which it is, and a category costs a live Overpass query per run. For
      the distinction: not every station has a shop, and `shop=convenience`
      on the fuel node is the tag that says it does, so the kept tags have to
      carry it or the answer overstates what is there. Same shape as `rest`
      and the roofed bus stop — the category admits the match and the answer
      says which kind it is.

Where this lands: the tags in `CATEGORIES`, plus `KEPT_TAGS` if the shop
distinction is kept. Not a procedure change.

### Daylight

- [ ] Decide whether a riding day has to end in daylight, and make it
      checkable. The slice-3 plan finishes at 16:17 on 3 November at 50.8°N and
      passes every check, including an 8 h limit it uses 7.3 h of; it would be
      ridden to its end after dusk. The figures confirm the day fits its stated
      limits and say nothing about the light, because the project has no notion
      of sunset.
- [ ] Choose where it lands before building it: a check in `validate` that
      needs a date and a location for the day, a field on the request, or a
      stated non-goal that leaves it to the rider. The first two change what
      counts as a feasible day, so this is not a reporting change.
- [ ] Until then, say it in the report. The slice-3 report foregrounds the
      finish time and states that no daylight check exists, which is the most
      the procedure can do without a model.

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

Waiting on slice 7, and not before: stage 4 below is a rider answering
mid-run, which `TripRequest` cannot record (docs/specification.md §6). The
rest of the staging has no value without it — the narrowing is what makes the
deep pass affordable. Owned by **docs/plan/slice-8a.md**, which runs after
slice 8 rather than straight after 7, because both of its thresholds are
figures fitted to one route.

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
nothing in docs/plan/pass-2.md, and docs/plan/pass-1.md priced two candidate
deaths at 2 retrievals that cost 4. It also makes `retrievals_spent` derived
rather than asserted, which answers pass 1 § *Is the spend a report or a
record?* as a side effect. Two conditions:

- **Counted, not free.** A fetch spends a stranger's server rather than
  Overpass, and code doing it changes nothing; each one counts against A-17,
  with the usual rate limit and user agent.
- **A fetch is not a finding.** `is_researched` joins on the refs a worker's
  result names, so saving bytes sets no weight -- and it must stay that way, or
  a wide pass marks everything `researched` and flattens D-32's component to
  noise, which is what both passes name as the blocker on width.

What is testable offline is the **accounting**: given a recorded shallow pass,
the continuation requests exactly the claims still unresolved and nothing
already settled, and the cap of A-17 counts every stage's retrievals and not
only the deep one. What is not testable is wall-clock. Live Overpass ran 54-88
seconds per chunk with three gateway failures on 2026-11-03
(docs/plan/slice-4.md), so a latency assertion would encode one afternoon's
load as a requirement. The honest form is accounting tests plus a cost figure
measured per run and copied into the slice file.

## What a day's stop time may contain

Four things belong together here, and the first is not in this file: a
derived stop budget could not take an addition without restating itself as
stated, which is recorded under § *What the run exposed* in
docs/plan/slice-5.md. That one is **built** — task 1 of docs/plan/slice-6a.md,
now D-38 — and the three notes below are what is left. The first two came from
the rider reading the same run's report; the third arrived later, from the
rider reading the rule itself and from pass 1's run. All four are the same
question asked from different sides — what a day's stop time is for, and what
may be counted inside it — so whichever slice takes one should read the others
before deciding.

### A stop at the very start or end of a route is not a break in the day

**Built, as D-39 — task 2 of docs/plan/slice-6a.md. The note stays for the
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

Both went into docs/plan/slice-6a.md together, as D-38 and D-39: the time is a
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
  3 of docs/plan/slice-6a.md — so this note already inherits a weight that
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
docs/plan/slice-8.md has to run before either is worth tuning.

**The dependency this inherits:** stage 4 waits on slice 7, so a cheap-stop
pass that rests on the rider narrowing anything waits with it. Both halves are
now docs/plan/slice-8a.md. What does not wait is the deterministic half — a cost threshold and a weight over what
discovery already found, offered with no research behind it and labelled as
such. That half could ship alone, and would be worth having.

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
  floor at least in part, and it is the same question docs/plan/pass-1.md §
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

## Code structure

### Is `places` one module or three

Measured 2026-11-04, after `cli.py` was split into `cli_support` plus five
`cli_<group>` modules. **The other half of this note is built and gone:** where
a stop lives was settled with docs/plan/slice-6a.md task 5 and is D-40 --
placement is `stops`, `day` is the span module, candidate weighting and what a
place is called stay in `places`. What is left is the question that had no
measured defect behind it.

Of `places`' lines before the stop seam moved out, eight groups, three of them
about the route rather than about places:

| lines | group |
|---|---|
| 245 | density: `DensityWindow`, `DensityScan`, `density_scan` (95), `density_windows` |
| 171 | route bins: `RouteBin`, `RouteBinTable`, `route_bins`, `is_sheltered` |
| 135 | `PlaceSurvey` -- a response payload, below the CLI layer |
| 129 | categories and tag filters: `CATEGORIES`, `KEPT_TAGS`, `vertex_spacing_for` |
| 124 | place and extraction: `Place`, `place_from_element`, `within_radius`, `dedupe` |
| 103 | service gaps: `Gap`, `GapCoverage`, `gap_coverage`, `gaps` |
| 86 | candidate weighting: `CANDIDATE_WEIGHTS`, `candidate_weight`, `is_researched`, `bin_candidate_weights` |

Moving the stop seam took `places` to about 1140 lines and still the largest
file in the package. Density is the largest single seam left at 245; density,
weighting and the bins together would take it to `schedule`'s size. The
arithmetic is here so it does not have to be redone.

**When.** This has no run behind it, only a reading of the file, which by
PLAN.md § Planning the next slice makes it the weaker candidate. It is also not
slice work -- it ends in no run -- and not milestone work. It belongs where the
`cli.py` split and the `stops` split went: between slices, recorded in PLAN.md
§ *The state of the code a session will not guess* and in docs/development.md
§ The package. The one window where it is worth doing deliberately is after
docs/plan/slice-8.md, which gives every constant fitted to one track a verdict
and so is the last slice that changes what they mean, and before
docs/plan/slice-9.md, the benchmark, which is the first thing that depends on
the shape not moving. If that window closes and nothing has gone wrong, that is
evidence it was not needed.

**Measured 2026-11-09, and the window moved.** docs/plan/slice-7a.md task 1
answered the question this note could not answer by reading the file:
partitioning `places`' 46 top-level names by the consumer that needs them gives
three clusters — the category vocabulary and the survey (466 lines), what a
candidate is worth (178), the route table and the density rule (377) — with
**14 cross-cluster references, 11 of them to two value types**. Moving `Place`,
`Category`, `CATEGORIES`, `TagFilter`, `CategoryResult` and
`is_sheltered`/`SHELTER_TAGS` into a types leaf removes 12 of the 14, leaving
`bin_candidate_weights`→`DensityBin` as the only ordering question, and it has
one consumer. **The split is acyclic without a compatibility shim**, which is
what this note could not establish. The verdict is three modules over one leaf:
not one module, and not three.

**It is docs/plan/slice-7e.md task 8a**, decided 2026-11-09, rather than the
slice-8-to-slice-9 window above: `propose-stages` consumes clusters B and C, so
building it first means building against the shape the split moves. The
ordering decision belongs to the slice that consumes them.

**One line to check later, from the same measurement**: `density_windows`
([places.py:776](../../src/gpx_to_trip/places.py#L776)) has no caller in
`src/` — it is the pre-`density_scan` form of the same rule, exercised only by
eight references in `tests/test_places.py`, including the `core_factor=0.0`
refusal. **Kept for now** (owner, 2026-11-09): deleting it drops those
assertions unless they move to `density_scan`, which is the actual work and has
no demand behind it yet.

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

**Measured 2026-11-09, out of docs/plan/slice-7a.md task 6.** That task added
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
docs/plan/slice-7a.md on 2026-11-09, the day it was shaped.** The decision it
was raised against was docs/plan/slice-7e.md's precondition — whether its five
register answers had anywhere to live — and the answer is the last landing in
the table below: each is a `D-` row in docs/specification.md beside the rule it
binds, with §6's question index pointing at it. D-49 is the worked example, at
eight lines and no new format. What is below stands as the reasoning; what is
settled is that no document is built.

docs/plan/slice-7a.md's task 3 asked for a register of every judgement that
changes the plan; the owner was not convinced it earns its place, and nothing
downstream still claims it — 7a's two
register Done-when items are dropped and docs/plan/slice-7b.md's precondition
is lifted. This note is what the task turned out to be once its inputs were
read, kept because the shape kept being rediscovered.

**Almost all of its content already exists, scattered.**
docs/plan/slice-7a-map.md Part 6 carries an **Agent decides** row per procedure
step which already states each judgement's criterion or records that there is
none — §1's *whether the request is coherent enough to proceed*, §5's *when
evidence is strong enough to plan on*, §6's *how long to allow for a researched
stop* (P8), and `close-run --status` outside the ten steps. That is `D6` and
`D7`. The findings also already name where each lands: `D1`'s seven **Code
owns** clauses with no code and `D5`'s §6-against-D-25 conflict both resolve by
one of two documents changing, not by a table.

**So it is a pass, not an artifact.** Its output is the division
docs/plan/pass-1.md § *Reading the tools* asks for — *"which of them is a rule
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
mode, which docs/plan/slice-7a.md task 5 measured at 101,859 bytes and whose
cut follows docs/plan/slice-7e.md. Not a tracked inventory of
its own: it would go stale with nothing checking it, which is docs/plan/slice-7a-map.md's
own fate and `M1`'s finding. Not in a run: runs are untracked. The collected
list belongs in the slice file that settled it, which is where this repository
already puts a slice's decisions and where docs/plan/slice-7b.md already waits
for this one.

**What it would be good for, stated so it can be judged rather than assumed.**
Three readers, and each would otherwise re-read the code: docs/plan/slice-7b.md
needs the division before it can hold the kind weight and a density term;
docs/plan/slice-8.md needs each constant's criterion before a second route can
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
(docs/plan/pass-1.md) and pass 2's hand-estimated arrival. Per judgement, that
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

No settings file exists yet; when one is written, this is what it has to
express, and two of the three rows are restrictions rather than grants. That
is the load-bearing part: a worker that can write a plan, or an auditor that
can fix what it found, removes the boundary its role exists to create.

| Component | Needs | Must not have |
|---|---|---|
| Coordinator | `Bash(uv run gpx-to-trip …)`; read and write inside `runs/` | web access — research is delegated, and a coordinator that can search will |
| Research worker | web search and fetch; write only its own result file | any subcommand that writes the plan; read access to another worker's result, which would make two briefs one |
| Audit agent | read `runs/`; the deterministic checks | any write path to the plan, the request, or the report it is judging |

The research row is already enforced by the two worker definitions' `tools:`
frontmatter, which grants `Read`, `Write`, `WebSearch` and `WebFetch` and no
shell. The other two rows are unenforced.

### §4 and §6 both price days, with different inputs

Worth knowing before `propose-stages` is built, because the two look like one
tool. `propose-stages` would price *candidate* spans from the track alone —
distance, ascent, estimated riding time — in order to compare whole boundary
sets before any stop exists. `evaluate-day` builds the *actual* day budget at
§6, with the stops' durations and the buffer, which only exist once §5 has run.
The same `schedule` arithmetic answers two different questions, and neither
call substitutes for the other.

### `propose-stages` — the open questions the procedure's 1.2v revision leaves

procedure.md 1.2v moves stop placement into §4: a variant carries its days'
stops because the stops are part of what distinguishes one variant from
another, and §6 adjusts the chosen variant rather than placing every stop for
the first time. The owner's instruction, 2026-11-09: the tool is created now,
reusing `evaluate-day`'s arithmetic rather than duplicating it, and these
questions are tracked rather than answered first. The section above — *§4 and
§6 both price days* — is written against the older division and is one of the
things this list reopens.

- **Does `evaluate-day` survive as its own subcommand, and on which side?**
  Its existence has to be justified against a `propose-stages` that prices
  spans and places stops. Either it becomes the §6 adjust path over a variant
  the earlier step produced, or the shared arithmetic moves into `schedule`
  and `stops` and both subcommands are thin callers. The second reading is
  what "reuse part of `evaluate-day`" points at.
- **Where the placement code lives, given D-40.** D-40 says one step places
  every stop against the position, the reach cost and the weight. The revision
  keeps the three criteria and moves the first placement earlier, so D-40's
  *one step* has to be restated as *one rule, wherever it runs* — or §6's
  adjustment is a second placement contradicting it. `stops` is already the
  module that holds it (D-40), which makes the code move small and the
  specification change the real work.
- **Detour costing.** The owner's note is that it will be resolved before
  implementation. The two readings are in the bullet below; procedure §4 now
  states the weaker invariant that holds under either — an offset is never
  reported as a cost, and an underived cost is unknown rather than zero or
  omitted.
- **What replaces D-22.** Discovery may now run several times with different
  parameters, so the refusal goes and the identity of each pass takes its
  place: `places/places.json` is a fixed path a second pass overwrites
  ([cli_places.py:323](../../src/gpx_to_trip/cli_places.py#L323)),
  `route-bins-<track>.json` is keyed by track rather than by parameters
  ([:410](../../src/gpx_to_trip/cli_places.py#L410)), and `_route_bins` takes
  `sorted(glob)[0]` ([cli_day.py:809](../../src/gpx_to_trip/cli_day.py#L809)).
  The manifest grows the mapping (§ *Observability and reuse*, *The manifest
  says which documents produced a plan version and a report*), and every
  consumer names the pass it read.
- **`StopCandidate`.** §3.1 writes a file of them and the class is new; the
  broader cleanup of the seven Stop-shaped models
  (`StopSearch`, `StopWeight`, `StopHours`, `StopPlacement`, `StopSpan`,
  `StopAlternative`, `PlannedStop`) is the owner's near-future item and not
  this tool's.
- **What makes the area-based variant honest.** It leans on D-27's measured
  density and therefore inherits the unknown-bin coercion fixed in
  docs/plan/slice-7d.md task 11 (stated in docs/plan/slice-7c.md): a window
  spanning a bin that was never retrieved must not report a count. An
  area-based variant built on that figure would state a desert as a cluster
  across a whole trip rather than at one stop.
- **How many variants, and whether each is its own artifact.** The procedure
  says the number follows from the permitted day counts and the distinct
  overnight options; the artifact rule says each one is addressable and the
  plan version names the one it came from.

### Two gaps between the procedure and the code, recorded nowhere else

- **§2's contradiction check is not in code.** Procedure §2 puts the
  route-total-against-recorded-limits check there, so an infeasible request is
  found before the research budget is spent, and §2's *Done when* now requires
  it. `schedule.check_limits` checks one day, not a route against a permitted
  day count. Until `propose-stages` derives the permitted counts, the conflict
  surfaces at §4 instead — later than the procedure intends, though still
  before any research, which is the part that matters.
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

### The documentation layers, and the cleanup they imply

**Status: the rule is written (docs/documentation.md, action 1 below); the
moves it implies are not made.** Raised by the
project owner after slice 7's passes: procedure.md reads as under-specified,
SKILL.md compensates for it with support from specification.md, and the
direction needs recalibrating before procedure can be improved deliberately.

**The diagnosis, which is not "procedure is thin."** All three documents carry
all three levels, so each is read for the wrong thing.

- **Procedure states a contract with no acceptance criterion.** Every step has
  Takes / Gives / Code owns / Agent owns / Not settled here, and none says what
  must be observably true when the step is finished. SKILL.md § *Done when*
  filled that hole harness-side, where a V1 skill covering seven of ten steps
  cannot speak for the other three.
- **Mechanism leaks up and rationale leaks down, measurably.** procedure.md
  names three CLI subcommands (`validate-plan` twice, `save-worker-result`,
  `find-places-along-route`) and, in §5, two worker-result fields
  (`retrievals_spent`, `failed_research`) to explain a rule that is not about
  the fields. SKILL.md § 6 re-argues procedure §6 nearly
  paragraph-for-paragraph — D-25, duration-unchanged on a match, the "nothing
  has been looked up here" failure — rather than citing it.

  Two things first counted as leaks are not. `opening_hours` is an
  OpenStreetMap tag, so it is the source data's vocabulary rather than ours.
  `source_ids`, `retrieved_at` and `applies_to` are model fields in
  § Source records, whose subject *is* the shared data contract — and the
  models are in the package rather than the harness, so every worker reads
  them whatever runs it. Test 1 was refined to say so.
- **Specification is doing procedure's job in places.** Where procedure is
  vague, a `D-` entry's Reason carries the operative rule (D-40, D-31, D-25,
  D-36), so one rule is learned by triangulating three files. At 1903 lines the
  decision log is the bulk of the document.
- **Two spec sections are inventory, not constraint.** §4.1's module table and
  §4.2's dependency table are current structure, which development.md and
  `pyproject.toml` already own, and nothing fails when they drift. The
  constraining halves — no LLM, harness or provider dependency in the package,
  and why `gpxpy`, `pydantic`, `urllib` and a hand-rolled geodesic — stay.

**The moves, SKILL to procedure.** Contract that exists only harness-side:

| What | From | To |
|---|---|---|
| The reach budget as a rule: one budget and one cost, admissibility and ranking on the same figure, the stop never moved to reach a place | SKILL § 6 | §6, citing D-31/D-32; the formula and the 1000 m stay skill-side |
| Unknown hours are the normal case and never a closure; a mapped closure is a lead worth half a weight | SKILL § 6 | §6, which states this only in part |
| No stop is named by a string a worker typed; results join on OSM identity | SKILL § Done when | §5 *Done when* |
| No stop claims nothing is known where something is | SKILL § Done when | §6 *Done when* |
| No evidence crosses a run boundary | SKILL § 0 | § Working notes, citing D-06d |
| One call leaves the machine, and nothing the rider wrote goes with it | SKILL § 3 | §3, citing D-19 |

**The moves, procedure to skill.** Keep the rule, drop the identifier:
`retrievals_spent` and `failed_research` in §5, `save-worker-result` and D-41's
citation-resolution mechanics, and `validate-plan` by name — which becomes
"the deterministic checks".

**The moves, specification outward.** §4.1's table and §4.2's table to
development.md § The package. Where a `D-` Reason has become the primary
statement of a planning rule, the rule moves to procedure and the Reason
shrinks to why this way and not the alternative; the id does not change.

- [x] **Write the layer rule down** — docs/documentation.md (written into
      development.md, moved out to its own file on 2026-11-09): the four
      layers, the placement tests, and the citation direction. Nothing else here can be checked until this exists, which is
      why it went first.
- [x] **Add *Done when* to all ten procedure steps**, observable and
      harness-independent — done, and § *How to read a step* now describes the
      sixth contract line and what separates it from *Gives*. Two of the moves
      below were absorbed into it: §5's line carries "no stop is named by a
      string a worker typed" and §6's carries "none says nothing is known where
      the discovery pass found something", so those two rows of the first table
      are closed.
- [x] Run the two move tables above, §1 to §10 — done. §3 gained the network
      and privacy boundary (D-19), §6 the one-budget-one-cost reach rule
      (D-31/D-32), and § Working notes the run-evidence boundary (D-06d). §5's
      spend rule lost the two field names and SKILL.md gained them at the call
      that reports them; the D-41 citation mechanics shrank to the rule, the
      skill already carrying the rest; `validate-plan` became "the
      deterministic checks" in §6 and §8. The hours row closed without an
      edit: §6 already stated unknown-is-not-closure and the mapped closure as
      a lead, and only the half-weight and the issue code — both mechanism —
      were skill-side.
- [x] Strip SKILL.md's re-argued rationale to `§`/`D-` references — done
      across steps 3, 4, 6 and 9. **The 150–250 lines predicted did not
      exist**: SKILL.md went 761 to 732 over actions 3 and 4 together, 29
      lines net. Sixteen passages were re-argument and are now citations; the
      rest of the file's bulk is mechanism with no procedure counterpart —
      the chunking budget, the Overpass status page and the gateway statuses,
      the one-search-per-run refusal, `assemble-day`'s inputs, the issue
      codes, and § *Done when*'s artifact inventory. The estimate was made
      from section sizes rather than from reading them, and section size
      turned out to be a poor proxy for duplication.
- [x] Lift the specification's two inventory tables into development.md —
      done, and the drift the rule predicted had already happened: §4.1 listed
      twelve modules while the package has twenty-two, missing `hours`,
      `request`, `day`, `stops`, `research`, `overpass_cache`, `cli_support`
      and the `cli_<group>` layer, and carrying no dependency direction.
      development.md § The package already held the better table, so nothing
      was lifted there — the stale copy was deleted. §4.1 is now § The
      deterministic layer and constrains the shape; §4.2 keeps why
      dependencies are few and D-08's rule, and development.md § Dependencies
      gained the inventory. §4.5's "avoid duplicate copies of workflow
      instructions" now points at the layer rule, which is what implements
      it.
- [x] Add the layer check to .claude/rules/self-review.md: a rule is stated at
      one layer and cited from the others — done, with a second clause, that a
      new acceptance criterion belongs in a step's *Done when* rather than in
      prose downstream, which is the failure this whole note started from.
- [x] Apply the same tests to the second pair,
      docs/trip-planning/research-worker.md against .claude/agents/ — done.
      The pair started in better shape than the first: each definition already
      said it adds only what is specific to its topic and pointed at the
      shared contract, so the layers were right and only the contents moved.
      Six re-argued passages became citations — the shared pot, the
      ages-well/does-not asymmetry, one-record-per-retrieval, the
      count-as-you-go reason, and each definition's deep/shallow argument, all
      of them procedure §5's or § Source records'. Two test-1 leaks: the
      shared contract asserted "you have no shell", which is a grant its two
      definitions' `tools:` frontmatter actually makes and would have drifted
      the moment one gained a shell, and it named `save-worker-result` twice,
      now the boundary rule and D-17. And the contract had no acceptance
      criterion, so it gained a *Done when* of seven items observable in the
      result a worker wrote, whoever reads it — the same addition action 2
      made to the procedure, one layer down.

Where this lands: documentation only, no code. The first two items are the
recalibration; the rest is mechanical once they are done. Deleting this note
needs the last item closed, not the first.
