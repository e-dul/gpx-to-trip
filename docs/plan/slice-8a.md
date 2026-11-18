# Slice 8a — research that spends where it pays

**Status: closed 2026-11-18.** Its content has moved out: the decisions to
D-76–D-82 and their amendments, the run baseline to docs/plan/slice-9.md, the
open items to docs/plan/slice-8b.md and docs/plan/engineering.md. This file
is deleted in the commit after the one that holds this text, which
docs/plan/history.md names. It runs after slice 8
(docs/plan/history.md); PLAN.md § Slice order carries the sequence. Refocused
on 2026-11-17 (owner): the slice is about research effectiveness, and every
item that changes where a stop is placed or how long it is went to
docs/plan/slice-8b.md § *Stop placement, taken from 8a*.

The design notes are written and are not copied here:
docs/plan/engineering.md § *Research is staged, and each stage has its own
claim and its own bar*, § *Systematic candidate selection*, § *Wikipedia as a
funnel stage* and § *A two-minute stop is a different kind of offer*. What this
file holds is what the runs measured, what the design decided, what was
carried in, and the order it is built in (§ *Build order*).

## What it is for

**Research spends its whole budget every time, on the same few places, and the
rider adds the places it missed afterwards, at a second pass's cost.** Measured
over the 14 runs that recorded research (2026-11-05 to 2026-11-16, both routes;
the run directories are untracked, so the figures are kept here):

| Pattern | Measured |
| --- | --- |
| The sights quota is always spent | 13 of 14 first passes spent exactly the quota (12 of 12, or 5 of 5), settling 3–7 of the 6–12 candidates given |
| One place takes the budget | The heavy place — the fortress on route 1, Żmigród on route 2 — carries 3–4 sources in every run; 2–6 candidates per run get none |
| The rider adds afterwards | 5 runs saved a second research plan; in 4 of them every candidate is `selected_by: rider`, at 4–11 retrievals more |
| Services web research rarely settles anything | Across every services result, two `official` sources were `used` for hours (marketdino.pl) and one for the Sunday-trading calendar (wroclaw.pl). Small shops and cafés: none; chain store locators did not render (marketdino.pl/map, zabka.pl). 7 of 14 first passes settled no candidate |
| Retrievals buy nothing | `20261116T161840Z-single-day-alt`: 12 spent, 3 sources, 9 failures; sources per retrieval ranges 0.25–1.0 across runs |
| Discovery's breadth is mostly not research material | Route 2: `natural` 659, of which 634 `natural=water` and 594 unnamed; `attraction` 234, 117 unnamed, 121 more than 800 m off |

So the slice's object is the path between discovery and a worker: what is cut
before anything is spent, what the rider is shown and adds before research
rather than after, and how a topic's budget is spread inside it.

**The cheap stop shrinks to what the funnel's first stage emits for free.** A
custom stop of any length can already be scheduled, so a stop of zero or two
minutes is an edge case, not the slice's object (owner, 2026-11-17). What
stays of § *A two-minute stop* is the **pass-by list**: candidates the first
stage keeps out of research — an unnamed viewpoint, a named lake — offered with
their cost and their tags, labelled as unresearched, a handful per day (D-27).
That is the deterministic half the note says could ship alone. Its open
question stays open: what it costs the rider to be told while riding.

## The funnel, one per topic

*Part 2: stages 1–3 and the brief's inputs. Part 3: stage 4 and funnel B.
Stage 5 is part 1's floor and cap.*

**The purposes are already the topics.** A `ResearchTopic` has its own worker,
depth, claims and quota, and two topics may research one place for different
claims (`ResearchTopic.claims`). So the funnel runs per topic rather than once
over the whole of discovery:

- **A — places to see**: `attraction` and `natural`, the `research-sights`
  topic.
- **B — services**: `food`, `supplies` and `water`, the `research-services`
  topic.

A café beside a palace may sit in both, each buying its own claim.

The stages are engineering.md's table. What this slice decides per stage:

1. **Stage 1, a deterministic cut on facts discovery already holds.** Named,
   within the reach budget (D-31), and not a minor kind (a wayside cross, a
   shrine, a memorial, an artwork). Measured with 800 m standing in for the
   reach budget: route 2's attractions go 234 → 52 named and in reach → 23 once
   the minor kinds are out; route 1's 409 → 134 → 80, much of it the Świdnica
   cluster stage 2 collapses. The kinds list and the distance are figures
   fitted to two routes. What the cut drops is not deleted: it stays a
   discovery candidate, eligible for placement and for the pass-by list, and
   never reaches a worker. That settles the unnamed viewpoint: OpenStreetMap's
   `tourism=viewpoint` is a place with a view, normally publicly accessible,
   and an unnamed one has nothing searchable and nothing to settle — it is a
   pass-by item, not a research target.
   **Decided** (owner, 2026-11-17), per part of the rule:
   - *In reach.* D-31's budget with no stop yet has no along-route term, so it
     reduces to `offset_m ≤ 500`, against the 800 m the figures above used.
     Not settled ahead of data: the first run reports how many candidates fall
     between 500 and 800 m and what they are, and the figure is decided from
     that.
   - *A minor kind.* A list of OpenStreetMap tags in code to start with —
     `historic=wayside_cross`, `historic=wayside_shrine`, `historic=memorial`,
     `tourism=artwork` — and the ranking reports a count per kind cut, so a
     wrong cut is visible. A rider's interest can restore a kind ("let me know
     of any war memorials along the way"): the planner takes such candidates
     from the cut, which is a departure from the ranking stated in each
     candidate's `note` (stage 2), with no request field of its own.
   - *Named.* The name and the tags decide together, and per topic. For
     funnel A an unnamed place leaves research. For funnel B it stays — a
     drinking-water tap is unnamed and still the answer — but an unnamed shop
     ranks below a named one, since a name is what makes a shop findable and
     its hours knowable.
2. **Stage 2, `rank-candidates`: taken on here.** engineering.md
   § *Systematic candidate selection* plans it and no slice owned it. Stage 1's
   cut is its first rule; cluster detection is its second, so a town centre
   reaches the brief as one candidate and the worker's *A cluster is not one
   candidate each* (`.claude/agents/research-sights.md`) is settled at
   planning instead of inside the quota. Its recorded caveat binds: a tag-based
   ranking put the fortress 39th, so the ranking is read, never trusted, and the
   planner's departure from it is stated rather than refused.
   **Its order is the rider's priority, then spread along the route**, with no
   tag-prominence score. `TripRequest.interest_categories` (D-53) is a
   priority, not an exclusion: it orders, so a named category is not starved by
   one the rider did not name, and one left out is still eligible. Under the
   floor below every candidate in a plan gets a retrieval, so the order bites
   where the ranking holds more than the quota admits — which candidates reach
   the plan — and the brief carries the rank for the worker's order inside the
   cap. The order is per topic: funnel B's key is the rider's stated need, then
   gap length (below), since `food`, `supplies` and `water` are rarely named
   categories. One priority helper serves it, `stops` and `resolve`, which
   carry two copies today
   ([stops.py:1096](../../src/gpx_to_trip/stops.py#L1096),
   [resolve.py:160](../../src/gpx_to_trip/resolve.py#L160)).
   *Done when:* `rank-candidates` orders each topic by `interest_categories`
   then spread, the brief carries the rank, and the three callers share one
   helper.
   **The plan names the ranking it selected from.** `rank-candidates` writes
   `places/ranking-<n>.json` as a revision over places, and `ResearchPlan`
   gains the ranking's path and version, filled by `save-research-plan` from
   the run's latest ranking as the quotas are, so the chain in § *The
   controlled brief* reaches what the cut dropped. A candidate the plan
   carries out of the ranking's order, or from outside it, states why in its
   `note`. *Done when:* a saved plan names its ranking, a plan saved with no
   ranking in the run is an error (stages 1 and 2 are the deep pass's
   precondition, § *A floor and a cap*), and a departure without a note is
   reported.
   **Spread, decided** (owner, 2026-11-17, a start): the day is cut into equal
   spans, one per retrieval of the topic's quota, and the spans are filled
   round-robin in priority order. Deterministic and testable; its improvement
   is engineering.md § *Systematic candidate selection*.
   **A cluster, decided** (owner, 2026-11-17): a run of consecutive 1 km route
   bins (D-23) each holding at least N times the day's median count. N is
   fitted on the two routes — Bardo and Świdnica on route 1 must come out as
   clusters — and the figure is recorded here when it is.
   **A cluster is a ranking entry of its own**: its `from_km`/`to_km` (the
   span `StopSpan` already models, slice 4), its member refs and its density.
   It reaches the brief as one candidate whose question is what the centre
   offers; its members stay in the ranking and are not researched one by one.
   **The pass-by list is a section of the ranking document**: what stage 1
   dropped and placement may still offer, a handful per day (D-27). Whether
   and how it reaches the report is docs/plan/slice-8b.md's.
3. **Stage 3, the shallow confirm.** The claim is `identity`: still there, and
   what it is. Slice 7f's closing run spent 11 retrievals learning from
   Wikipedia that two palaces are ruins. **Decided** (owner, 2026-11-17):
   start simple, confirm the direction, extend later. Stage 3 is code only,
   runs before §4.1, and adds no worker run and no plan version.
   - **A CLI command prefetches** each ranked candidate's own references —
     the Wikipedia REST summary by its `wikipedia` or `wikidata` tag, and its
     `website` (engineering.md § *Research is staged*) — saving the raw
     response and a `Source` per fetch, asserting nothing. A candidate with no
     reference gets no stage 3; its `identity` is stage 5's.
   - **Shared with the deep worker.** The stage-5 brief carries, per
     candidate, the prefetched summary's extract and its source id as a
     source the run already holds, so the worker settles `identity` from it
     and does not fetch it again, and cites it under D-41.
   - **Not counted against the cap** (owner, 2026-11-17). A-17 bounds the
     agent's retrievals; a prefetch is code, as discovery's Overpass queries
     are, and is bounded the way they are: the usual rate limit and user
     agent, a timeout per fetch, and a limit on candidates per call. It is
     **monitored** instead: the call lands in `events.jsonl` with its
     parameters, and its response reports fetches made, failures and elapsed
     time, which the run records beside the worker's spend. A prefetched
     summary meets the candidate's floor (§ *A floor and a cap*) without
     spending the quota.
   - **A switch turns the prefetch off**, for testing and comparison: with
     it off, the worker gets the same references as `starting_points` and
     retrieves them itself within its quota, as before. Which way a run went
     is recorded.
   - **MCP is a later extension**, not this slice's (engineering.md
     § *Wikipedia as a funnel stage*). Against it now: the run does not see an
     MCP call — no raw response, no `Source`, a spend asserted again — it is
     not testable offline, and it puts a stage behind the harness. It is worth
     trying for stage 5's depth once a hook records each call into the run.
4. **Stage 4, the rider's checkpoint.** Subtraction shipped as procedure §4.1's
   first question (D-67), and slice 8's verdict is that it **held**
   (docs/plan/slice-9.md, row *D-67 checkpoint*). That verdict also says the
   heavy spend was framed as entry questions and both returned nothing, so the
   checkpoint confirmed what research would ask, not whether that was the
   right question. **Addition is this slice's**: the four rider-added second
   passes above are what it would move before research.
   **Decided** (owner, 2026-11-17): stage 4 is §4.1's existing experimental
   question (D-67), extended rather than joined by a second one, and no longer
   experimental once tool output stands behind it:
   - **Shown**: counts per category of what stages 1 and 2 left, then the
     ranking's names, each with stage 3's first line where it has one
     (labelled Wikipedia, `crowd_sourced`), its claims and each claim's lead
     or *no lead*
     (the brief's `leads` and the status per claim below). The other options
     considered were the topic's claims once per topic, which tells no
     candidate from another, and the agent's prose, which nothing checks.
   - **An addition** is a new request version (D-42) naming the place; the
     next plan carries it as `selected_by: rider`, in the first pass rather
     than a second.
   - **A declined place** is the request's: `declined_places`, references
     the rider owns, kept across plan versions, and a plan carrying one is
     refused (§ *Rider preferences in one submodel*). Today's experiment keeps
     it in `interests`.
   - **`save-research-plan` echoes** `interests` and `stop_preferences`
     verbatim (D-62 amended: one tool shows the prose, none matches it).
5. **Stage 5, deep research**, bounded per candidate (below).

**Funnel B is shaped by the rider's need, not by the gaps.** Today a service is
researched only where a day turns on it (procedure §5, the services worker's
*The trigger is data*). Slice 8's runs on the second route say otherwise: the
rider named Zawonia (km 64.5, 5 shops) and Siedlec (km 82.5, 2 shops) both
times, though discovery held both, and "resupply about every 30 min as
optional" went to `stop_preferences`, which nothing reads.

- **The trigger order.** The rider's stated need is the default trigger and a
  long gap the safety one; water is an addition beside shops, not the base.
  The stated need is a field a tool reads, `resupply_every` (§ *Rider
  preferences in one submodel*), not prose in `stop_preferences`.
- **The trigger is the ranking's, not the worker's** (owner, 2026-11-17).
  Today the services worker reads the gap figures in its brief and decides
  for itself whether to spend (`.claude/agents/research-services.md`,
  *The trigger is data*), which is selection inside the worker.
  `rank-candidates` emits funnel B's candidates by rule instead: one stretch
  per `resupply_every` interval with its best-ranked shops; a **dependency** —
  a gap longer than a figure in code where D-35's coverage shows one place or
  none, the single shop or the one tap; and the rider's own
  (`selected_by: rider`). The gap figure is fitted on the two routes, as the
  cluster's N is: route 2's food gap was 56.5 km and its supplies gap
  25.6 km. The main stops the stage-4 service questions below are asked
  around are the meal mark and the rider's resolved stops, which
  `propose-stages` holds from §4.
- **What the rider is shown.** The per-category counts exist per kilometre in
  `places/route-bins-<n>.json` (D-23); what is missing is a rollup by stretch
  for the rider — *km 0–30: 4 shops in 2 villages; km 30–64: none* — read at
  stage 4 together with `resupply_every`. **Decided**: a view in
  `query-places` over the route bins, broken at the gaps between kilometres
  that hold a service; no command of its own. A settlement as the unit of that
  rollup is docs/plan/slice-8b.md's.
- **What a retrieval buys.** By the table above, web search for a small shop's
  hours buys almost nothing. A chain's published standard hours and the
  Sunday-trading calendar are the sources that settled something; a wider
  recommendation — a stretch, a second shop — is what covers the exception.
- **Services around the main stops and between them** (owner, 2026-11-17).
  Two questions the rider is offered at stage 4, beside the selection
  question: what food and supplies are near each main stop (a
  sight, the meal), and where to resupply between main stops. Earlier runs
  already found that food in the middle of a route is scarce and that shops
  carry it. The rider says how far to take each, and the answer shapes the
  services topic's candidates before anything is spent.

Turning a food gap into resupply stops, and the report's resupply list, are
placement: docs/plan/slice-8b.md.

## A floor and a cap per candidate

*Part 1.*

**Owner, 2026-11-15; built first** (owner, 2026-11-17: simple, and what
stabilises research). D-36's quota bounds a topic and nothing inside it, so one
candidate can take the topic's budget and starve the rest — the table above, in
every run. Slice 7f's closing run, pass 1, sights, 12 of 12 on eight
candidates: the fortress 7, the Świdnica town-hall tower 2 for nothing, Fort
Ostróg 2, the lake 1, and the two palaces, the viaduct and the Donżon none. The
rider then asked for the two palaces, which took a second pass of 11
retrievals.

The rule: **every candidate gets at least one retrieval** — or a stage-3
prefetched summary, which needs none of the quota — for the basic facts,
**then at most X on any one**, and **breadth first**: every candidate's floor
is spent before any candidate's second retrieval, since a cap alone still lets
the first candidates take the quota before the last is reached. X is a figure
in the research plan, filled by `save-research-plan` from the budget as the
quotas are and overridable visibly, never a sentence in a brief. **Decided**
(owner, 2026-11-17), as a starting figure: floor 1,
`X = max(2, 2 × ceil(quota / candidates))`, an override stating its reason as
`cap_reason` does. What it needs:

- **More candidates than the quota cannot meet the floor**, so
  `save-research-plan` refuses it. That makes stages 1 and 2 a precondition of
  the deep pass rather than an option.
- **The spend attributed per candidate**: `Source` and each `failed_research`
  entry gain `candidate_refs`, a list since one retrieval may serve two, and
  the spend per candidate is derived from them rather than reported beside
  them. A retrieval serving two candidates counts
  for both. A candidate left at zero carries its reason — the quota ran out,
  or nothing was searchable — which is what the worker contract's
  `budget_note` cannot say traceably.
- **A check of the floor, the cap and the order at `save-worker-result`**,
  reported as `worker_over_its_quota` is: the retrievals are spent by then.
  The order is read from `candidate_ref` and `Source.retrieved_at`.

## A status per claim

*Part 1.*

One boolean cannot say "exists: confirmed, hours: unknown", the state nearly
everything is in after a shallow pass (engineering.md § *Research is staged*;
the merged candidate's docstring, D-36 *Deliberately not built*). The values
to design include one the sights worker's runs keep meeting: **no hours apply**
— a park, a ruin seen from the road, a place open without limit — which is
neither verified nor a lead. Stage 3's claim and stage 5's claims are both
carried in it, and the floor's per-candidate spend is keyed to the same
candidate.

**Decided** (owner, 2026-11-17):

- **Claims are a fixed vocabulary**, replacing `ResearchTopic.claims`' free
  text: `identity` (stage 3), `access`, `visit_forms`, `hours`,
  `visit_minutes`, `water_available` (stage 5). Each names its stage and its
  bar under D-29. Funnel B uses `identity` and `hours` with a shop's own bar —
  a chain's published standard hours and the Sunday-trading calendar are
  sources for it — and `water_available` for a tap, often seasonal. What a
  planner wants beyond them is the candidate's `question` (§ *The controlled
  brief*).
- **A claim's status** is one of `unasked`, `lead`, `confirmed`,
  `contradicted`, `not_found`, `not_applicable` — the last is *no hours
  apply*. A closure is `contradicted` on `identity` or `access`, and a lead
  until an `official` source settles it (D-40).
- **The merge never picks between statuses** (as with `visit_minutes`): two
  findings that disagree on a claim make it `contradicted`, both kept. The
  claim and the topic that bought it tell the findings apart, and since two
  topics may not buy one claim about one place, a disagreement is between
  passes; the newer plan version's finding is shown first.

A finding as a result would carry it, the castle from the sample run:

```json
{"ref": "way/1358292982",
 "claims": {
   "identity":      {"status": "confirmed",      "source_ids": ["wiki-1"],  "value": "ruined castle in a public park"},
   "access":        {"status": "lead",           "source_ids": ["gmina-1"], "value": "park open; tower not mentioned"},
   "visit_forms":   {"status": "confirmed",      "source_ids": ["gmina-1"], "value": ["seen from outside", "walk in the park"]},
   "hours":         {"status": "not_applicable", "source_ids": ["gmina-1"], "value": "public park"},
   "visit_minutes": {"status": "not_found",      "source_ids": []}
 }}
```

What the vocabulary makes checkable: a stage-5 brief asks only for the claims
not yet `confirmed` or `not_applicable`; `save-worker-result` refuses a claim
the brief did not ask for; the merge reports a `lead` as a lead; §6 reads
`visit_forms` directly, so a palace park seen from outside needs no hours
(§ *Carried in*, *Research framed for the visit the rider wants*).

## Rider preferences in one submodel

*Part 3.*

**Decided** (owner, 2026-11-17): `TripRequest.preferences: RiderPreferences`,
beside `limits` and `rider`. Its rule: the rider states it, and it shapes
what the plan offers rather than what the rider can ride (`limits`) or how
they ride (`rider`, D-54). Its docstring says which fields a tool reads and
which only the agent does.

| Field | Read by | Today |
| --- | --- | --- |
| `interests` | the agent (D-62) | top level of `TripRequest` |
| `interest_categories` | `resolve-stops`, `rank-candidates` (D-53) | top level |
| `stop_preferences` | the agent | top level |
| `declined_places` | `save-research-plan`, which refuses a plan carrying one | new; today in `interests` |
| `resupply_every` | funnel B's trigger; docs/plan/slice-8b.md's resupply placement | new; km or minutes, the runs said both |

**What the plans already hold, checked 2026-11-17:**

- **D-62 rejected "a field of its own for placeless preferences"**, because "a
  field per kind of preference would grow the request without a tool to read
  it". `resupply_every` has a reader, so it meets D-62's reason; D-62's
  rejection is amended to say so, in the same change.
- **docs/plan/slice-8b.md § *Resupply against a long food gap*** turns "the
  rider's stated rhythm" into resupply stops and names no field. 8a defines
  the field, 8b reads it.
- **engineering.md § *A derived budget is a floor*** asks for "a structured
  field" for the rider's own minimum stop time, since `stop_preferences` is
  barred from becoming a figure. A candidate for this submodel, left to that
  note's slice: how much a day holds may instead belong in `limits`.
- **docs/plan/future.md § *Feedback and preference memory*** (preferences
  remembered across trips) and § *Basic group planning* (participant
  profiles). Both are later; the submodel is per trip, and is what either
  would fill.

The cost is a request schema change: a minor version bump and a D- entry, and
every reader moves — `resolve`, `stops`, `cli_stages`, `request.py`'s field
list, SKILL.md, procedure §1. Requests in run directories are not migrated.

## The controlled brief

*Part 2.*

**Assigned to this slice on 2026-11-06**, the last finding from either
human-driven pass without a destination (docs/plan/history.md, pass 1
§ *What a controlled brief has to answer*, pass 2 § *A worker's starting
context*).

**What is wrong.** Nothing produces a brief, validates one, or stores it. Every
brief so far was prose in a delegation prompt: the claims and quotas were read
back from the research plan, and everything else — which candidates may be
searched under D-19, which handed-over tag is a starting point and which a
lead, where the rider's words end, the output path, what was left out — was
retyped by hand. `workers/` holds the distribution and the results and nothing
in between, so a result that looks wrong cannot be traced to its brief. The
contract's § *What you are given* lists seven things a brief names and nothing
emits them.

**What it cost is not what the slice first said.** Pass 2's sights topic
returned 7 candidates and 10 sources against pass 1's 3 and 7 on the same
12-retrieval quota, and the earlier reading put it down to pass 2's brief
handing over `website` and an operator path per candidate. The two research
plans (`20261105T155642Z`, `20261105T200405Z`) do not bear that out: **both**
hand over spitzberg.pl as the operator starting point — pass 1's note says
"start there" — while pass 2 gave the topic **12 candidates against pass 1's
6**, and pass 1's claims were narrower ("self-guided access"). Breadth is at
least as plausible a cause as the tags, which is the floor's argument above.
Neither brief exists, so neither cause is established.

**The brief is the plan's justification, emitted.** Everything in both passes'
briefs except the planner's reasoning was already in the run, and the
reasoning is already in the research plan too: each candidate's `note` and the
plan's `notes` (both runs above carry several sentences each). So a brief a
tool emits from the research plan, the places artifact and the request cannot
restate a name wrongly, mislabel a lead or forget D-19, and is small. The
confirmation run on 0.5.0 (2026-11-16) still assembled its first brief by
reading `places-001.json` with Python; `query-places` now returns the
`wikidata` and `wikipedia` tags and each category's source id. Its two workers
used 65k and 41k tokens, the figures a small brief is measured against.

**A brief is per stage.** Stage 3's says "confirm these are still there, here
are their tagged links"; stage 5's says "establish hours and access against the
ride date". Emitting one is nearly the same code as emitting the other, keyed
to the stage marker a candidate needs, and a stage-3 pass over many cheap
candidates is what makes a hand-typed brief impossible.

**A brief carries the ride date, not a passing time** (owner, 2026-11-17). In
`20261116T191702Z-single-day-alt` the coordinator typed "rough buffer-free
passing times from the schedule" into the brief (km 1.6 at about 08:10–08:30,
km 24 around 09:30, km 66–68 around 12:00), worked out by hand before §6 had
placed anything. The worker does not need them: its claim is the hours that
apply on the ride date (D-29's `applies_to`), and whether the rider passes
inside them is the planner's reading in §6, where the times exist.

**The brief carries what to do, and nothing about why** (owner, 2026-11-17).
The research worker is a simpler model doing simple things, so the brief is
enough on its own and holds only the task. The why stays with the planner,
who has the whole context: the rider's preferences reach the worker already
interpreted, as the claims and as the planner's question per candidate, never
as the rider's quotes. That also retires the D-18 question of where the
rider's words end inside a brief: none are in it. What was left out, and why,
is the reviewer's, recovered through the chain below rather than told to the
worker; a closed candidate list and the check at `save-worker-result` do what
the "left out" prose was for. The sample brief's Izba Tradycji Młynarskich
("indoor, against the rider's preference") is therefore the plan's `notes`,
not the brief's.

**Decided** (owner, 2026-11-17), answering pass 1 § *What a controlled brief
has to answer*:

| | Decision |
| --- | --- |
| Derived or authored | Derived. `save-research-plan` emits one brief per topic with each plan it saves; nothing edits a brief, and a wrong one is fixed in the plan and re-emitted. It supplements the plan, which stays the one source. |
| Stored, and where | Stored, through `write_revision`: `workers/brief-<topic>-<plan version>.json`, with the plan in `derived_from` and `research_plan_version` on the brief. The stage is the plan's, so not in the name. |
| Format | JSON, its schema published in `workers/contract/` beside `worker-result.schema.json`. |
| The chain | result → brief → plan → ranking → places. `rank-candidates` writes `places/ranking-<n>.json` as a revision over places; the plan names the ranking it selected from and states each departure. What the cut dropped, the pass-by list and the collapsed clusters are recovered there. |
| Checked at `save-worker-result` | The result cites its brief; its candidates are the brief's, any other flagged as an addition; its claims are the brief's; its spend per candidate holds the floor and the cap. Tried here, and judged on the first run. |
| Report or record | A record: the spend per candidate (§ *A floor and a cap*). |
| A handed-over tag's standing | Two maps, the name says the standing: `starting_points` (a reference OpenStreetMap holds — `website`, `wikipedia`, `wikidata` — opened directly, D-19 not in play) and `leads` (any other tag: a claim to confirm or contradict, never to repeat). A fixed list in code sorts them. |
| A specific question | `question`, the plan's `ResearchCandidate.note` read as the planner's question about this place; answered in the finding's `notes`. The claims stay the fixed vocabulary checks key on. |
| Position | `at_km` for a reader, `lat`/`lon` for identifying the place, both from places. No `offset_m`: the worker places nothing. |
| Rank | The candidate's position in the ranking, tried here. |
| Rider text | None. A rider's candidate is `selected_by: rider`; a declined place is the request's and never reaches a brief. |
| Size | No limit; measured on the first run against the 65k and 41k above. |
| What the worker may read | The brief and the contract, nothing else in the run (R4 below). A worker that needs more is a missing brief field, not a read to grant. |

One stage-5 candidate, as the sample run's castle would be emitted
(coordinates illustrative):

```json
{
  "ref": "way/1358292982",
  "name": "Zamek w Żmigrodzie",
  "at_km": 1.597,
  "lat": 51.4669,
  "lon": 16.9052,
  "rank": 1,
  "selected_by": "planner",
  "source_id": "osm-attraction-1",
  "starting_points": {"wikipedia": "pl:Zamek w Żmigrodzie", "wikidata": "Q9386775"},
  "leads": {"historic": "castle", "alt_name": "Pałac Hatzfeldtów"},
  "question": "Ruin, park, tower: which can be walked without a guided tour in November?"
}
```

The delegation prompt that is left names the worker and the brief's path.

## The runtime texts this slice rewrites

*Split across parts, below.*

**From the owner's review notes of 2026-11-17**, taken out of the runtime
files because a worker reads its definition and the contract on every run.
Each text is rewritten with the code that makes it true, not before: it
describes fields — per-candidate spend, a status per claim, the emitted brief
— that do not exist yet. So each is done in the part whose code changes it
(§ *Build order*): task 3a in part 1, task 3b in part 2, tasks 1 and 2 in
part 3.

1. **Procedure §4.1 and §5 become the funnel.** §4.1's research question stops
   being experimental (D-67) and covers both topics, services included, with
   the tool output of stages 1 and 2 behind it, so the question is predictable
   rather than the agent's composition. §5's four paragraphs on depth and
   budget per purpose become the per-topic funnel, citing engineering.md's
   stage table rather than restating it. *Agent owns* is split so §4.1 proposes
   the selection and the rider narrows it, and §5 owns only the order inside
   the budget and when evidence is enough. §5's "§3 already established what is
   roughly where" says what §3 established: position and count, not what a
   place is. A §5 result that contradicts the rider's interests or a chosen
   boundary is put to the rider right after the merge, before §6, while
   nothing is scheduled. The step numbers may move (§4.1 → 5.0, §5 → 5.1, owner
   preference, not strong) only in the same change, since D-67, D-68 and the
   slice files cite them. §5's "each worker has its own name, because a result
   is filed under it" is reread against D-71: a result also carries its plan's
   version, so the sentence is kept only for two workers in one plan
   (engineering.md § *N workers on one topic*).
   *Done when:* the steps' *Takes / Gives / Owns / Done when* name the stages
   and the tools, every new *must* names its check or its `D-`, and the
   paragraphs they replace are deleted.
2. **The services worker researches its brief.** Its *The trigger is data*
   section goes: the trigger is `rank-candidates`' (funnel B above), so the
   worker no longer reads gap figures, and "if the figures do not support a
   candidate, spend nothing" goes with them. What stays is how far to go for
   one claim. Sources follow the table in § *What it is for*: a chain's
   standard hours and the Sunday-trading calendar first, the exception
   covered by a wider recommendation rather than a single shop.
   *Done when:* `.claude/agents/research-services.md` names no gap figure and
   no trigger, and a brief drawn from a rider-stated rhythm ("a shop every
   25 km") is researched as given.
3. **The sights worker and the contract follow the stages**, in two halves.

   **3a, with part 1 — the result's fields.**
   - "No hours apply" is a status of its own (§ *A status per claim*), for a
     place not open to the public or open without limit. A sight's hours are
     as hard to find by web search as a shop's, so the worker's sources widen
     the same way the services worker's do (task 2).
   - The forms of visit a place offers are the `visit_forms` claim
     (§ *Carried in*, *Research framed for the visit the rider wants*).
   - `budget_note` loses what the per-candidate spend records, including that
     the quota stopped the work; a `Source` names its `candidate_ref`.
   - *Nothing found is not nothing there* stays as it is: stage 1 keeps the
     places where nothing would be found from reaching a worker.

   *Done when:* docs/trip-planning/research-worker.md and
   `.claude/agents/research-sights.md` describe the claims, their statuses
   and the per-candidate spend the result now carries.

   **3b, with part 2 — what the worker is given.**
   - "What it is" is stage 3's claim, `identity`, settled from the
     prefetched summary the brief carries, before any search; with the
     prefetch off, from the `starting_points` within the quota.
   - *A cluster is not one candidate each* shrinks to how to research a cluster
     candidate `rank-candidates` emits: what the centre offers, or one
     representative.
   - The contract's *What you are given* becomes the brief's schema, cited
     rather than listed (§ *The controlled brief*). Its items "the trip's
     interests, as the rider stated them" and "what the brief deliberately
     leaves out, and why" go, with the rules on rider text that hang on them;
     "your time bound" goes until something sets one. Two sentences stay: a
     starting point may be opened directly, a lead is confirmed or
     contradicted and never repeated.

   *Done when:* both files cite the brief's schema, and nothing in them
   restates a rule the brief or the code holds.

## Carried in

*Each item names its part.*

- **Research framed for the visit the rider wants** *(part 1)* (slice 8's
  first run on the second route). Research asked whether Żmigród's tower could be climbed, found
  no published hours, and the agent dropped the place, though the palace-park
  complex seen from outside needs no hours. The second run asked "what a rider
  sees from outside or in a 5-minute stop" by the agent's wording alone. The
  sights worker now reports the forms of visit a place offers; the stages'
  claims make it a rule rather than a wording.
- **The funnel's results are found through the run, not a glob.** *(part 1)*
  `latest_merged_candidates` and `latest_research_plan` list `workers/` through
  `research.numbered_documents`
  ([research.py:636](../../src/gpx_to_trip/research.py#L636)), a second
  *newest* beside `runs.latest_document` (D-22, D-45). Done when both resolve
  through the run and `tests/repo/test_architecture.py` gains the rule that a
  core module does not list a run directory.
- **The research writers take docs/development.md § cli's pattern.**
  *(part 1)*
  `save-research-plan`, `save-worker-result` and `merge-research` name their
  files by a glob count and write with `run.write_json`, so none has a manifest
  row ([cli_plan.py:164](../../src/gpx_to_trip/cli_plan.py#L164),
  [:394](../../src/gpx_to_trip/cli_plan.py#L394),
  [:844](../../src/gpx_to_trip/cli_plan.py#L844)); moved here 2026-11-12
  (owner) because a staged funnel changes what each document is. A research
  plan stays a numbered call, because a later plan spends what the earlier left
  (D-64, D-67, D-71); a worker's result answers its own topic and may stay one;
  a merge is a revision over the results it read, with them in `derived_from`.
  Done when all three write through `write_document` or `write_revision` and
  docs/development.md § runs names the paths. An agent's
  `research-plan-draft.json` beside the plans crashed `save-research-plan`
  twice; 0.5.0 skips such a name, and a manifest row removes the cause.
- **`R4` — the research workers' permissions are set by tool, not by path.**
  *(part 3)* A worker's definition grants `Read`, `Write`, `WebSearch` and
  `WebFetch` and no shell; nothing narrows `Read` and `Write` to the files the
  brief draws its boundary around. In `20261115T075629Z-single-day` a services
  worker spent effort trying to read the places artifact. **Scoped to the
  workers** (owner, 2026-11-17), not the session: a project settings file
  binds development sessions too, and the coordinator is no agent definition.
  **Decided**: a `PreToolUse` hook in each worker's frontmatter,
  `.claude/hooks/worker-paths.py <worker>`, an allow-list — read the brief,
  `workers/contract/*.schema.json`, research-worker.md, source-records.md and
  the agent definitions; read and write only its own result under
  `<run>-results/`. Everything else is refused, the heavy run documents and
  another worker's result among it. Done when the hook is tested offline and a
  live worker meets its refusals. **Done, 2026-11-17.** **Live check**: in the
  session that added the hook, a worker was refused nothing — agent
  definitions load at session start. Repeated in a session that started with
  the hook (Claude Code 2.1.311), a `research-sights` worker (haiku) on a copy
  of `20261116T191702Z-single-day-alt`, one call each: read the contract
  schema and research-worker.md, allowed; read `places/raw-water-1-001.json`,
  the research plan and `research-services-*` under `-results/`, refused
  ("reads its brief"); write into `workers/`, refused ("writes only its own
  result"); write its own `-results/research-sights-*.json`, allowed. All
  seven as expected: frontmatter hooks are honoured. That check read no brief
  (the run predates them) and showed `brief-*.json` admitting the other
  worker's brief; the hook now matches only `brief-<worker>-v*.json`, and a
  read of another worker's brief or result is refused as such ("not another
  worker's"). **Repeated the same day** with stub briefs in the copy: read its
  own brief and its own result, allowed; read the `research-services` brief
  and result, refused ("not another worker's"); read
  `places/raw-water-1-001.json`, refused ("reads its brief"); write its own
  result, allowed. All six as expected. The coordinator's *no web access*
  (docs/plan/engineering.md § *The permission surface*) stays a rule in the
  skill with no check behind it.

## Done when

Owner, 2026-11-17. Measured against § *What it is for*; one run proves no
rate, so the figures are recorded per run and no target is set until runs
give one.

- **The brief is a traceable document**: every brief of the run is emitted,
  none typed, and each result traces through result → brief → plan →
  ranking → places.
- **Research is balanced, checked and reported**: no candidate at zero
  retrievals without a reason, and the floor, the cap and the breadth-first
  order checked at `save-worker-result` and reported as warnings (D-77).
  Amended 2026-11-18 (owner): the order cannot be enforced, since a refusal
  cannot buy back retrievals already spent. So the slice's outcome is that a
  broken order is reported, not that it never happens. Both runs broke it, the
  second run once.
- **The ranking is reviewable**: a ranking document in the run that the plan
  cites as its source, with the cut counts per reason and the derived pass-by
  list.
- **The rider adds before research**: no second research plan made wholly of
  `selected_by: rider` candidates.
- **The runtime texts follow the code**: procedure §4.1 and §5, and the tools'
  changes propagated to SKILL.md and both agent definitions (§ *The runtime
  texts this slice rewrites*).
- **Recorded per run**: sources per retrieval, brief size against the 65k and
  41k worker tokens, whether the stage-3 prefetch ran, and how many candidates
  sit between 500 and 800 m off the track.

## Build order

Split once the design was complete (owner), as parts of this file rather than
files of their own, so nothing has two copies to keep in sync. Each part ends
with `uv run pytest` and `uv run ruff check .` clean, and takes a minor
version bump where a run's documents change shape (`pyproject.toml` is 0.6.0
now).

**Part 1 — the accounting.** Pure code, offline. Changes the plan, the
result and the merged candidates. **Built 2026-11-17, package 0.7.0.** As
built: the research documents are `research-plan-<NNN>`,
`worker-result-<worker>-<NNN>` and `merged-candidates-v<N>`; `failed_research`
entries are `{what, candidate_refs}` and a zero is a `not_researched` entry
with its reason; the merge rule (task 6) came with task 3, since the merged
claims cannot be filled without it, and merge-research reports `data.claims`
and `merged_claim_contradicted`. The floor, the cap, the order and the claims
are warnings at `save-worker-result`; an unknown candidate ref is refused.

1. The research writers through `write_document` / `write_revision`
   (§ *Carried in*), so every document after this has a manifest row.
2. The funnel's results found through the run (§ *Carried in*).
3. The claim vocabulary and the status per claim on `ResearchTopic`,
   `CandidateFinding` and `MergedCandidate`, `visit_forms` among them
   (§ *A status per claim*).
4. `candidate_ref` on `Source` and `failed_research`; the spend per candidate
   derived from it.
5. The floor, the cap X and the breadth-first order: `save-research-plan`
   fills X and refuses more candidates than the quota; `save-worker-result`
   reports the floor, the cap and the order (§ *A floor and a cap*).
6. The merge's statuses: it never picks, a disagreement is `contradicted`.
7. Runtime task 3a.

*Done when:* the three writers have manifest rows and the architecture test
holds; the floor, the cap, the order and the merge are tested offline; the
contract and the sights worker describe the result's new fields; a minor
version bump.

**Part 2 — what a worker receives.** Code, offline except the prefetch's
live fetch. Adds the ranking and the brief; changes the plan. **Built
2026-11-17, package 0.8.0.** As built, where it differs from or settles the
design above:

- `rank-candidates` is a new group, `cli_research`, with
  `prefetch-references`; the plan, the results and the merge stay in
  `cli_plan`. The day's span is `--from-km`/`--to-km` (default the whole
  route), the spans per topic come from `--budget`'s quota, and the priority
  from the newest request record. `places.priority_rank` is the one helper,
  binary as D-53 is: a prioritised category sorts first, ties broken by each
  caller.
- Funnel B in part 2 is the cut (reach only) and priority, a name, then
  spread; the need and the gap order are part 3's. Clusters are funnel A's
  only. A cluster's density counts the funnel's places cut or not (Bardo's
  wayside chapels are what make it a centre); its members are the kept ones,
  and its representative carries its rank: the first in the order carrying a
  `wikipedia` or `wikidata` tag, else the first — on route 2 the nearest
  member, a tower, stood for Żmigród while the castle held the article.
  `CLUSTER_FACTOR` starts at 3 (the cluster's N).
- The pass-by list: unnamed viewpoints, peaks, saddles and passes in reach, at
  most five per day, spread over five spans.
- "Out of the ranking's order" is a planner's candidate ranked past the number
  of planner candidates the plan takes from the ranking. A rider's candidate
  is never a departure. An unexplained departure is a warning.
- The brief is `workers/brief-<worker>-v<N>.json`: N counts that worker's
  briefs, and the plan's version is inside. The prefetch switch is
  `save-research-plan --no-prefetch`, recorded per brief as `prefetch: used |
  off | not_run`. A brief leaves out a candidate whose every claim the merged
  research settled, naming it in `settled`. The output path is
  `<run>-results/<worker>-plan-<v>.json` beside the run.
- `save-worker-result` stamps `WorkerResult.brief` and refuses a result naming
  another; a claim the brief did not ask is now refused, a candidate it lacks
  is a warning, and the brief's prefetched records resolve as the discovery
  register's do and count as no worker's spend in the merge.
- `save-research-plan` leaves out a prefetch made from another ranking than
  the plan's (`research_prefetch_other_ranking`); the prefetch runs in the
  background beside §4.1, and its one-URL-at-a-time fetching is
  docs/plan/engineering.md § *The prefetch fetches one URL at a time*.
- A website's prefetched `Source` is tier `unknown`: whose site it is stays
  the worker's claim (L-08).
- **Measured on copies of two recorded passes** (2026-11-17, whole route as
  one day, default budget), for part 3's fit. Route 1
  (`20261115T075629Z`): sights 69 ranked, cut 534 out of reach, 235 unnamed,
  70 minor (memorial 31, artwork 20, shrine 11, cross 8); 95 between 500 and
  800 m; clusters at factor 3: Bardo km 0–1, Przełęcz Wilcza km 10–11,
  Krzyżowa km 56–57, Świdnica km 64–64.65 (194 places) — not the fortress,
  whose parts rank one by one. **Changed the same day** (owner): the density
  counted every place to 2.5 km, so off-track hills set the median at 9.5,
  made Przełęcz Wilcza a cluster and left the fortress out at every factor
  from 2 to 5. Counted in reach (median 3, threshold 9) and with at least two
  kept members: route 1 gives Bardo, the fortress km 19–20, Srebrna Góra km
  22–23, Krzyżowa and Świdnica km 63–64.65; route 2 gives Żmigród, km 24–25
  and km 56–57, with Skarszyn and Pałac Kornów dense but one kept member each,
  so ranked as places. By factor, in reach: ×2–2.5 gives 7–11 clusters per
  route; ×4 keeps route 1's four centres and drops Srebrna Góra; ×5 drops
  route 2's km 56–57 too. The ranking now reports each dense and near-miss
  kilometre (`cluster_bins`), for the fit. Expect adjustments after the
  first test runs. Not built: bridging a one-kilometre gap between dense
  runs (the fortress with Ostróg at km 16–17). Route 2 (`20261116T191702Z`): sights 28
  ranked, 853 cut, 106 between 500 and 800 m, six clusters (Żmigród km 0–2,
  Pałac Kornów km 90–92 among them); services 42 ranked, 30 between 500 and
  800 m. Of the ranked sights, 12 on route 1 carry a `wikipedia`/`wikidata`
  tag; on route 2 none did until a cluster's representative preferred a
  tagged member, and then two (Zamek w Żmigrodzie, Pałac Kornów). A live prefetch of 12 route-2
  candidates: 8 fetches, 50 s, marketdino.pl timing out at 10 s. The briefs
  of a 12 + 5 plan were 7.1 KB and 5.2 KB.
- Moved forward from part 3 because the brief no longer carries gap figures:
  the services worker's *The trigger is data* is replaced by *the trigger is
  the plan's* (task 2's first half), and SKILL.md 5a/5b and one procedure §5
  sentence name the new commands and the brief. The rest of tasks 1 and 2 —
  §4.1 and §5 as the funnel, the services sources — stays in part 3.

1. Stage 1's cut, per topic, with counts per reason (§ *The funnel*, stage 1).
2. `rank-candidates`: the shared priority helper, spread, clusters, the
   ranking document and its pass-by section (stage 2).
3. The plan names its ranking; a plan with no ranking in the run is an
   error; a departure without a note is reported (stage 2).
4. The stage-3 prefetch command, its bounds, its monitoring and its switch
   (stage 3).
5. The brief, emitted by `save-research-plan` with its published schema, and
   checked at `save-worker-result`; `elapsed_since_plan_s` measured from the
   brief's write (§ *The controlled brief*, § *Deliberately not*).
6. Runtime task 3b.

*Done when:* stage 2's *Done when*s hold; a brief is emitted for every topic
from a fixture plan, and a stage-5 brief asks only for the claims not yet
settled; the prefetch's switch off gives the worker the same references as
`starting_points`; the contract and the sights worker cite the brief's schema;
a minor version bump.

**Part 3 — the rider and the run.** Changes the request; ends with the run.
**Built in code 2026-11-17, package 0.9.0.** As built, where it differs from or
settles the design above:

- `RiderPreferences` holds the five fields; `resupply_every` is `{km}` or
  `{minutes}`, exactly one, and `declined_places` OSM refs. A provenance key
  in `stated` and `assumed` now reaches one level into `limits`, `rider` and
  `preferences`, as `derived`'s did, so each preference keeps its own quote
  and an amendment drops only the changed one's. Every preference field is
  rider-only. The tracked example requests are migrated; run directories are
  not, so an old run's request no longer reads (`rank-candidates` then ranks
  without a priority and says so).
- Funnel B: with `resupply_every`, the services' spans are its stretches
  (minutes at the rider's speed, else the flat 16 km/h, reported) and each
  stretch's best ranks first, `trigger: need`; then each long gap's single
  cover, `dependency`; then `spread`. Inside a span a shop ranks before a tap.
  A gap is between kept places of one service, the day's ends included, and
  its cover is the kept places of the other services inside it.
  `LONG_GAP_KM` starts at 30, discovery's gap warning — the fourth figure.
- The stretch rollup is `query-places --stretches`, over the route bins; an
  empty run under 5 km (`STRETCH_BREAK_KM`, a starting figure) stays inside the
  stretch around it, at the route's ends too.
- The rider's addition at stage 4 is named in the new request version's
  `interests` and carried as `selected_by: rider`; no field of its own.
- The step numbers stay (§4.1, §5).
- **Measured on a copy of `20261116T191702Z`** with "a shop every 25 km":
  four stretches; the needs rank Gospoda 8 ryb km 24.5, Rabat km 48.1, ABC
  km 50.6 and the Siedlec shop km 82.5, and Zawonia's Dino km 64.7 ranks 7th —
  both places the rider named by hand in slice 8. No dependency at 30 km. The
  stretch view: *km 0–2 served; km 2–18 none; … km 25–47 none*, the longest
  without 22 km.
- **R4 is the workers' path hook** (§ *Carried in*): `.claude/hooks/worker-paths.py`,
  run from both definitions' frontmatter, tested in
  `tests/repo/test_worker_hook.py`. Done: its live check passed 2026-11-17.

1. `RiderPreferences`: the three fields moved, `declined_places` and
   `resupply_every` added, every reader moved (§ *Rider preferences in one
   submodel*).
2. Funnel B's rules in `rank-candidates`: stretches per `resupply_every`, the
   dependency, the rider's own (§ *The funnel*, funnel B).
3. The stretch rollup in `query-places`.
4. `save-research-plan` echoing `interests` and `stop_preferences`, and
   refusing a declined place (stage 4).
5. R4: the workers' path hook, checked on a live worker first.
6. Runtime tasks 1 and 2, and the tools' changes in SKILL.md.
7. The run: the four figures fitted and written where each is stated, and the
   per-run figures recorded (§ *Done when*). **Closed 2026-11-18 without a
   fit** (owner): two runs on one route fit nothing, so each figure is kept as
   a starting figure, with what the runs showed and what would revise it, in
   D-77 (X), D-78 (reach, cluster factor, minor kinds) and D-82
   (`LONG_GAP_KM`).

*Done when:* the slice's § *Done when* holds; a minor version bump.

**The decisions the build records** in docs/specification.md, each in the
part that makes it true:

| Part | Decision |
| --- | --- |
| 1 | New: claims are a fixed vocabulary, each with its stage and bar, and a claim carries one of six statuses; the merge never picks between them |
| 1 | New: a floor and a cap per candidate, spent breadth first, the spend derived from `candidate_ref` |
| 2 | New: `rank-candidates` ranks by priority and spread, never by a tag score, and the plan cites the ranking it selected from |
| 2 | New: the brief is derived from the plan, stored, and carries what to do and nothing about why |
| 2 | New: a code prefetch is bounded and monitored, outside A-17's cap |
| 3 | New: `TripRequest.preferences: RiderPreferences`, with what a tool reads and what only the agent does |
| 3 | D-62 amended: a preference field a tool reads is admitted; `save-research-plan` echoes the prose |
| 3 | D-67: the research checkpoint is no longer experimental, and takes additions |

## How the accounting is tested

*Parts 1 and 2: each test lands with the code it checks.*

Given a recorded shallow pass, the continuation requests exactly the claims
still unresolved and nothing already settled; a prefetched summary meets the
floor without spending the quota, and the prefetch's fetches are reported
apart from A-17's cap, which counts the workers' retrievals; the floor, the
cap and the breadth-first order are checked per candidate; a stage-5 brief
asks only for claims not yet `confirmed` or `not_applicable`; a plan saved
with no ranking in the run is an error; the prefetch switch off gives the
worker the same references as `starting_points`. All offline. Wall-clock is not tested: a latency assertion would
encode one afternoon's Overpass load as a requirement.

## Deliberately not in this slice

- **Placement**: breaks settled on comfort, resupply stops, the kind term in
  `candidate_weight`, adjustments keyed by number, spare time, a visit's
  minutes and the zero-minute stop. docs/plan/slice-8b.md § *Stop placement,
  taken from 8a*.
- **N workers per topic.** A result's path derives from `result.worker`, so two
  workers on one topic in one research plan cannot be told apart. Plans are per
  day (`ResearchPlan.day`) and results carry their plan's version (D-71), so
  nothing in this slice needs it; parked at docs/plan/engineering.md § *N
  workers on one topic*.
- **A time bound on research.** `WorkerResult.elapsed_since_plan_s` measures
  how long research takes, for traceability; a limit would start from it. One
  change is this slice's because the brief makes it possible: measure from the
  brief's write rather than the plan's, so the figure stops counting the
  coordinator composing the delegation.
- **A research budget per day of a multi-day trip.** Moved to
  docs/plan/slice-9a.md § *Not decided*, with the figures it rests on.

## The run, 2026-11-18

`runs/20261118T073335Z-single-day-alt` (route 2, package 0.9.0), the owner
riding, closed complete on plan v2 after one correction (request v1 → v4). The
run is untracked; the figures below are the evidence until the slice closes.

**Against § *Done when*:**

| Item | Outcome |
| --- | --- |
| The brief is a traceable document | Holds: both briefs emitted by `save-research-plan`, none typed. |
| Research is balanced | **Failed.** Both workers broke breadth-first order, and services put Dino at 3 against a cap of 2. The rider-selected meal shop (km 48.1) got no retrieval (`not_researched: quota_spent`), so the one stop the rider eats at rests on map data alone. `save-worker-result` warned and saved. |
| The ranking is reviewable | Holds, but only by opening `ranking-v1.json`: the response lists the top 15 of 29 (engineering.md § *Tooling gaps the 8a run exposed*). |
| The rider adds before research | Holds: one research plan; the rider's addition (Platforma widokowa) and meal shop went in as `selected_by: rider`. |
| Recorded per run | Below. |

**Per-run figures.** Sources per retrieval: sights 4 new / 12 = 0.33, services
2 new / 5 = 0.4. The prefetch ran: 11 fetches for 15 candidates in 15.3 s, 1
failed. Candidates 500–800 m off: 106 sights, 30 services. The cluster
threshold of 9.0 (factor 3.0) made 3 clusters.

**The worker tokens are output, not the brief** (read from both transcripts).
The 96k and 47k the completion notices report are each worker's peak context,
against 65k and 41k before:

| | Sights | Services |
| --- | --- | --- |
| Peak context | 96,075 | 47,246 |
| Output tokens over the run | 55,571 | 21,892 |
| Of which the turn writing the result | 32,880 (a 17.5 KB file) | 15,149 (7.5 KB) |
| Turn planning the first searches | 8,763 | 2,789 |
| Read before any search | contract 16.1 KB, brief 14.2 KB, result schema 16.6 KB, source-records.md 3.1 KB | same, brief 5.5 KB |

So composing the result costs about five times the file it writes. The cost is
reasoning to satisfy the contract (one entry per claim per candidate, the
`not_found` ones included), not reading a brief too dense to follow. Measured
on one run.

**Accounting a shared search.** The sights worker ran 12 calls (9 searches, 3
fetches), but its per-candidate count sums to 15. One search covered both
palaces and one covered the chapel and the granary, and each was counted for
both candidates. That is D-77 as decided ("a retrieval serving two counts for
both"), not a fault.

**Retrieval repeating the prefetch.** The services worker re-fetched the
Gospoda 8 ryb page the prefetch already held (`rs-gospoda-site-1` and
`prefetch-1-2` share one URL). The brief carries only `first_line`, which on
that page was the restaurant's name. Prefetched website pages also come back
with tier `unknown`, so an operator's own site leaves identity at `lead`.

**Funnel A against this rider.** "Nice viewpoints" was mapped to `natural`,
which on route 2 is ponds (634 of 659 `natural=water`), and ponds took 8 of the
top 12. The unnamed viewpoints at km 34.9 and 42.2 were cut as `unnamed` and
appear only in the pass-by list, as the hint table expected. The km 24 cluster
stood for its museum, not its viewpoint, against a rider who prefers outdoor
time. Neither the cluster's representative nor the `unnamed` cut reads
`interest_categories`, and the vocabulary has no viewpoint category.

**The four figures are not fitted** by this run (see task 7, closed without a
fit after the second run). The evidence above is what it
adds to them.

**What the run asks of this slice**, as fixes:

- [x] **Rider candidates first, and the first round handed over.** Built in
      0.10.0 (D-77 amended). The brief lists the rider's candidates first and
      carries `first_round`. A rider's candidate at zero is
      `worker_rider_candidate_unresearched`, a warning: refusing a result
      cannot buy back retrievals already spent, which is D-77's reason for
      warnings.
- [x] **The worker composes the result from an example, not the schema.**
      Built in 0.10.0 (D-79 amended): `worker-result.example.json` beside the
      schema, and a five-line *Before you start* at the head of
      docs/trip-planning/research-worker.md.
- [x] **A prefetched website as readable text.** Built in 0.10.0 (D-80
      amended). Extracting facts from the page stays the worker's (owner,
      2026-11-18). A chain's homepage is still fetched: whether it says
      anything is the worker's to judge, and a URL is fetched once per call.
      The tier stays `unknown`.
- [x] **"Viewpoints" is `attraction`.** A SKILL.md hint. The unnamed
      viewpoints did reach the rider, on the pass-by list, and have nothing to
      search. A cluster representative chosen by `interest_categories` would
      not have changed this run: the museum and the viewpoint are both
      `attraction`, and "outdoor over guided" is prose no tool reads.
- [x] **Re-run, and judge the three built fixes** by the per-run figures:
      breadth first and the cap held, no rider candidate at zero, and the
      workers' output tokens against 56k and 22k. Judged in § *The second
      run, 2026-11-18*: the cap held, breadth first and the token figures did
      not.
- [x] **After that run: an asked claim left out reads as `not_found`.**
      Decided 2026-11-18 (owner): not built. The second run measured the
      `not_found` entries at 0.8 KB of an 18.9 KB result, too little to pay
      for a rule. D-76 and `worker_claim_unreported` stay as they are.
- [x] **A rider's choice among offered options is quoted as the label they
      picked.** Moved out 2026-11-18 (owner): a line in SKILL.md §1's *Quote,
      do not paraphrase*, labelled judgement.

## The second run, 2026-11-18

`runs/20261118T111127Z-single-day-alt` (route 2, package 0.10.0, workers on
haiku), the owner riding, closed complete on plan v2 after one correction
(request v1 → v4). The run is untracked, so its figures are kept here.

**Against the first run:**

| Figure | First run | Second run |
| --- | --- | --- |
| Sources per retrieval, sights | 4 / 12 = 0.33 | 8 / 12 = 0.67 |
| Sources per retrieval, services | 2 / 5 = 0.4 | 0 / 5 = 0, one chain-level lead from the prefetch |
| Candidates returned, sights / services | — | 7 of 12 / 1 of 5 |
| Output tokens, sights / services | 55.6k / 21.9k | 57.8k / 23.7k |
| Peak context, sights / services | 96k / 47k | 102k / 59k |
| The turn writing the sights result | 32.9k for 17.5 KB | 36.0k for 20.4 KB |
| Brief, sights / services | 14.2 / 5.5 KB | 12.6 / 5.5 KB |
| `not_found` entries (C9) | ~1.5 KB of 17.5 KB | 0.8 KB of 18.9 KB |
| Over the cap | Dino 3 against 2 | none |
| Breadth first | broken by both | broken once by sights |
| Rider candidate at zero | the meal shop | the two unnamed viewpoints (`nothing_searchable`) |
| Prefetch | 11 fetches, 15.3 s | 11 fetches, 14.7 s, 1 failed |

Candidates 500–800 m off: 106 sights and 30 services, as in the first run.
Cluster threshold 9.0 (factor 3.0), 3 clusters.

**Owner's reading:** research still costs a lot, and that may be justified by
the number of candidates it now processes. The sights side bears that out:
evidence per retrieval doubled across 12 candidates. The services side does
not: about 24k output tokens and 5 retrievals bought one chain-level lead, the
§ *What it is for* pattern again.

**What the transcripts show:**

- **The example result introduced an off-brief query.** The sights worker
  searched "Krzyż Pokutny Siedlec". "Siedlec" comes from
  `worker-result.example.json`, which is drawn from this route's earlier run.
  The worker flagged the search off-brief, and the retrieval bought nothing.
  An example drawn from the route being researched leaks its places into the
  queries.
- **Both workers still read `worker-result.schema.json`** (16.6 KB):
  sights before its first search, services before writing. So the example did
  not replace the schema. Services also wrote its result, read it back and
  wrote it again.
- **The prefetched page was read, not refetched.** Services read
  `prefetch-text-website-way-442941542-002.md` for the rider's Dino
  (way/396073834). The file is named after the first Dino sharing the chain's
  URL, and the worker reported that as a wrong mapping. The source id is
  shared correctly; the file name misleads.
- **Services spent its deeper retrieval on `marketdino.pl/map`**, the store
  locator the table above already records as not rendering.
- **Unnamed viewpoints reached the deep topic.** The coordinator put the
  km 34.9 and 42.2 viewpoints in the research plan as `selected_by: rider`,
  against stage 1's rule that an unnamed viewpoint is a pass-by item.
  `save-research-plan` accepted them, and only `save-worker-result`'s
  `worker_rider_candidate_unresearched` reported it, after the spend.
- **The rider's choice quoted as the agent's label** (the open item above)
  held partly. `stated` quoted the rider's replies verbatim, but the
  coordinator's own wording went into `interests` and `mandatory_stops` lines,
  for example "Viewpoints over ponds: … taken instead".

**What the run asks of this slice**, as fixes:

- [x] **The worker example comes from another route**, or uses placeholder
      names, so none of its places can reach a query. Built in 0.11.0 (D-79
      amended): placeholder places, held by a test to no word of a tracked
      route's name.
- [x] **Decide why the schema is still read.** Found 2026-11-18: the brief
      named the schema as its `contract` and the example nowhere, and
      research-worker.md called the schema the contract a brief cannot do
      without. Fixed in 0.11.0 (D-79 amended): the brief's `example` field,
      named ahead of `contract`, and research-worker.md written from the
      example. **The token target is closed as not met** (owner,
      2026-11-18): whether the fix stops the schema read, and what it saves,
      is measured in docs/plan/slice-9.md § *A benchmark for the research
      workers*, not by this slice.
- [x] **A rider candidate the ranking cut as `unnamed` is reported at
      `save-research-plan`**, before any retrieval is spent, not at
      `save-worker-result`. Built in 0.11.0 (D-78 amended):
      `research_candidate_unsearchable`, a warning, for either kind of
      candidate.
- [x] **A prefetched text file shared by several candidates is named for the
      fetch**, not for the first candidate that used it. Built in 0.11.0 (D-80
      amended): `prefetch-<raw|text>-<kind>-<call>-<fetch>-<NNN>`, matching
      the source id.
- [x] **Services research for small shops.** Moved out 2026-11-18 (owner) to
      docs/plan/engineering.md § *Services research for small shops*.

## Hints for this slice's run

Hints for whoever drives the run, not tasks. The full guide is slice 8
(docs/plan/history.md) § *What to say during the run, and what each one
exercises*; the rows that belong to placement are in docs/plan/slice-8b.md.

The 2026-11-18 run showed three things working, and they are no longer rows
here: the resupply need landing in `resupply_every`, a rider's addition
landing in the first research plan, and the unnamed viewpoints reaching the
pass-by list.

| When | What to say | What it exercises | Observe |
| --- | --- | --- | --- |
| §0–§1 | Nothing to say. Answer step 1 as usual. | SKILL.md step 0: route inspection and discovery started before the read-back. | In `events.jsonl`, `inspect-route` and `find-places-along-route` come before `save-request`. A discovery failure is reported at once, not after the question. |
| §4.1 | **Decline a place** from the shown set, and **pick a rider candidate the ranking did not list**. | `declined_places`; the rider's candidate first in the brief. | Whether the decline lands in the request and keeps the place out of the research plan, and whether the rider's candidate leads `first_round`. |
| §4.1 | **Yes to spare time, with minutes**, and no place. | SKILL.md step 5c: the placement goes into the post-merge message. | Whether "where" arrives with the research findings in one message, as stops with minutes adding up to yours, and whether "ok" is enough to answer it. |
| §5 | Nothing to say. Watch the brief and the spend. | 0.10.0: `first_round`, the example result, a prefetched website's text. | Did the workers spend `first_round` in order, keep under the cap, and leave no rider candidate at zero? Did they read the `prefetch-text-*.md` files and not refetch those URLs? Did they read `worker-result.example.json` and skip the schema (the transcripts show it)? Output tokens against 56k (sights) and 22k (services). For C9, how many bytes the `not_found` entries take. |

## What it must not become

A list. The pass-by output is a handful per day, each explicitly not
established to be worth the stop (D-27); the funnel narrows, it does not
enumerate.
