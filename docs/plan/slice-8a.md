# Slice 8a — research that spends where it pays

**Status: not started, and not designed yet.** It runs after slice 8
(docs/plan/history.md); PLAN.md § Slice order carries the sequence. Refocused
on 2026-11-17 (owner): the slice is about research effectiveness, and every
item that changes where a stop is placed or how long it is went to
docs/plan/slice-8b.md § *Stop placement, taken from 8a*.

The design notes are written and are not copied here:
docs/plan/engineering.md § *Research is staged, and each stage has its own
claim and its own bar*, § *Systematic candidate selection*, § *Wikipedia as a
funnel stage* and § *A two-minute stop is a different kind of offer*. What this
file holds is what the runs measured, what the design has to answer, and what
was carried in.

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
2. **Stage 2, `rank-candidates`: taken on here.** engineering.md
   § *Systematic candidate selection* plans it and no slice owned it. Stage 1's
   cut is its first rule; cluster detection is its second, so a town centre
   reaches the brief as one candidate and the worker's *A cluster is not one
   candidate each* (`.claude/agents/research-sights.md`) is settled at
   planning instead of inside the quota. Its recorded caveat binds: a tag-based
   ranking put the fortress 39th, so the ranking is read, never trusted, and the
   planner's departure from it is stated rather than refused.
3. **Stage 3, the shallow confirm.** The claim is "still there, and what it
   is". Candidates: fetching a candidate's own tagged links (engineering.md
   § *Research is staged*) or a Wikipedia lookup by the tag OpenStreetMap holds
   (§ *Wikipedia as a funnel stage*). Slice 7f's closing run spent 11
   retrievals learning from Wikipedia that two palaces are ruins. Which tool is
   the design's.
4. **Stage 4, the rider's checkpoint.** Subtraction shipped as procedure §4.1's
   first question (D-67), and slice 8's verdict is that it **held**
   (docs/plan/slice-9.md, row *D-67 checkpoint*). That verdict also says the
   heavy spend was framed as entry questions and both returned nothing, so the
   checkpoint confirmed what research would ask, not whether that was the
   right question. **Addition is this slice's**: the four rider-added second
   passes above are what it would move before research. Shown per category, not
   per candidate: what stage 1 and 2 left, against `interests` and
   `interest_categories`. For what is shown per candidate the options are:

   | | Shown per candidate | Code | Weakness |
   | --- | --- | --- | --- |
   | A | The topic's claims, once per topic | the echo only | nothing tells candidates apart |
   | B | Claims with each one's lead, or *no lead* | a claim-to-tag table | claims are free text, the table is fixed |
   | C | The agent's prose | none | unchecked, and missed in the noise |

   B's leads are the brief's handed-over tags and the status per claim below,
   so they are designed with them. With it: `save-research-plan` echoing
   `interests` and `stop_preferences` verbatim (D-62 amended: one tool shows the
   prose, none matches it), and whether a declined place needs a request field
   of its own, where the experiment keeps it in `interests`.
5. **Stage 5, deep research**, bounded per candidate (below).

**Funnel B is shaped by the rider's need, not by the gaps.** Today a service is
researched only where a day turns on it (procedure §5, the services worker's
*The trigger is data*). Slice 8's runs on the second route say otherwise: the
rider named Zawonia (km 64.5, 5 shops) and Siedlec (km 82.5, 2 shops) both
times, though discovery held both, and "resupply about every 30 min as
optional" went to `stop_preferences`, which nothing reads. To decide:

- **The trigger order.** The rider's stated need is the default trigger and a
  long gap the safety one; water is an addition beside shops, not the base.
- **What the rider is shown.** The per-category counts exist per kilometre in
  `places/route-bins-<n>.json` (D-23); what is missing is a rollup by stretch
  for the rider — *km 0–30: 4 shops in 2 villages; km 30–64: none* — read at
  stage 4 together with `stop_preferences`. A settlement as the unit of that
  rollup is docs/plan/slice-8b.md's.
- **What a retrieval buys.** By the table above, web search for a small shop's
  hours buys almost nothing. A chain's published standard hours and the
  Sunday-trading calendar are the sources that settled something; a wider
  recommendation — a stretch, a second shop — is what covers the exception.
- **Services around the main stops and between them** (owner, 2026-11-17).
  Two questions the rider is offered at stage 4, as an extension of the
  experimental checkpoint: what food and supplies are near each main stop (a
  sight, the meal), and where to resupply between main stops. Earlier runs
  already found that food in the middle of a route is scarce and that shops
  carry it. The rider says how far to take each, and the answer shapes the
  services topic's candidates before anything is spent.

Turning a food gap into resupply stops, and the report's resupply list, are
placement: docs/plan/slice-8b.md.

## A floor and a cap per candidate

**Owner, 2026-11-15; built first** (owner, 2026-11-17: simple, and what
stabilises research). D-36's quota bounds a topic and nothing inside it, so one
candidate can take the topic's budget and starve the rest — the table above, in
every run. Slice 7f's closing run, pass 1, sights, 12 of 12 on eight
candidates: the fortress 7, the Świdnica town-hall tower 2 for nothing, Fort
Ostróg 2, the lake 1, and the two palaces, the viaduct and the Donżon none. The
rider then asked for the two palaces, which took a second pass of 11
retrievals.

The rule: **every candidate gets at least one retrieval**, for the basic facts,
**then at most X on any one**. X is a figure in the research plan, filled by
`save-research-plan` from the budget as the quotas are and overridable
visibly, never a sentence in a brief. What it needs:

- **More candidates than the quota cannot meet the floor**, so
  `save-research-plan` refuses or warns on it. That makes stages 1 and 2 a
  precondition of the deep pass rather than an option.
- **The spend reported per candidate** in the `WorkerResult`, where today it is
  one total per topic. A candidate left at zero carries its reason — the quota
  ran out, or nothing was searchable — which is what the worker contract's
  `budget_note` cannot say traceably.
- **A check of the floor and the cap at `save-worker-result`**, as the quota is
  checked now.

## A status per claim

One boolean cannot say "exists: confirmed, hours: unknown", the state nearly
everything is in after a shallow pass (engineering.md § *Research is staged*;
the merged candidate's docstring, D-36 *Deliberately not built*). The values
to design include one the sights worker's runs keep meeting: **no hours apply**
— a park, a ruin seen from the road, a place open without limit — which is
neither verified nor a lead. Stage 3's claim and stage 5's claims are both
carried in it, and the floor's per-candidate spend is keyed to the same
candidate.

## The controlled brief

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

**The questions to answer** (pass 1 § *What a controlled brief has to answer*,
not restated): derived or authored, where it lives and what names it, whether
the spend is a report or a record, each handed-over tag's standing as a field
rather than a sentence, and how it marks where the rider's words end under
D-18. *Whether the result cites the brief* is half answered: `save-worker-result`
stamps each result with `research_plan_version` (D-71), so a result cites its
plan; citing the brief itself arises only once a brief is an artifact. One more,
from the worker contract: `interests` mixes general interests and named
places, so the brief separates the two — a named place is a rider candidate
(`selected_by: rider`) and, under D-18, not searchable text.

## The runtime texts this slice rewrites

**From the owner's review notes of 2026-11-17**, taken out of the runtime
files because a worker reads its definition and the contract on every run.
Each text is rewritten with the code that makes it true, not before: it
describes fields — per-candidate spend, a status per claim, the emitted brief
— that do not exist yet.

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
2. **The services worker follows the rider's need.** Its *The trigger is data*
   section takes funnel B's order: the rider's stated need, then a long gap,
   with water as an addition. "Usually you research nothing at all" holds only
   where the rider stated no need. Sources follow the table in § *What it is
   for*: a chain's standard hours and the Sunday-trading calendar first, the
   exception covered by a wider recommendation rather than a single shop.
   *Done when:* `.claude/agents/research-services.md` states that order, and a
   brief carrying a rider-stated rhythm ("a shop every 25 km") is researched
   without a gap to trigger it.
3. **The sights worker and the contract follow the stages.**
   - "What it is" is stage 3's claim, settled from the tags and Wikipedia
     before any search.
   - "No hours apply" is a status of its own (§ *A status per claim*), for a
     place not open to the public or open without limit. A sight's hours are
     as hard to find by web search as a shop's, so the worker's sources widen
     the same way the services worker's do (task 2).
   - *A cluster is not one candidate each* shrinks to how to research a cluster
     candidate `rank-candidates` emits: what the centre offers, or one
     representative.
   - The contract's *What you are given* separates the rider's general
     interests from the places the rider named (§ *The controlled brief*).
   - *Nothing found is not nothing there* stays as it is: stage 1 keeps the
     places where nothing would be found from reaching a worker.
   - `budget_note` loses what the per-candidate spend records, including that
     the quota stopped the work.

   *Done when:* `.claude/agents/research-sights.md` and
   docs/trip-planning/research-worker.md describe the fields the result now
   carries, and nothing in them restates a rule the brief or the code holds.

## Carried in

- **Research spends first on the categories the rider prioritises.**
  `TripRequest.interest_categories` (D-53) is a priority, not an exclusion;
  here it orders what each stage spends on, so a named category is not starved
  by one the rider did not name, and one left out is still eligible.
- **Research framed for the visit the rider wants** (slice 8's first run on the
  second route). Research asked whether Żmigród's tower could be climbed, found
  no published hours, and the agent dropped the place, though the palace-park
  complex seen from outside needs no hours. The second run asked "what a rider
  sees from outside or in a 5-minute stop" by the agent's wording alone. The
  sights worker now reports the forms of visit a place offers; the stages'
  claims make it a rule rather than a wording.
- **The funnel's results are found through the run, not a glob.**
  `latest_merged_candidates` and `latest_research_plan` list `workers/` through
  `research.numbered_documents`
  ([research.py:636](../../src/gpx_to_trip/research.py#L636)), a second
  *newest* beside `runs.latest_document` (D-22, D-45). Done when both resolve
  through the run and `tests/repo/test_architecture.py` gains the rule that a
  core module does not list a run directory.
- **The research writers take docs/development.md § cli's pattern.**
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
- **`R4` — the coordinator's permissions are set nowhere.** There is no
  `.claude/settings.json`: the workers' tools are set in their definitions, the
  coordinator's are not. Here because the brief draws the same boundary. Done
  when a tracked `.claude/settings.json` allows the documented commands and the
  brief's writes, and nothing else; what each role is granted and withheld is
  docs/plan/engineering.md § *The permission surface*. **It also withholds the
  heavy documents** (owner, 2026-11-17): no agent reads `places/raw-*`,
  `places/places-*.json` or other large run documents directly — the
  coordinator goes through `query-places`, a worker through its brief. In
  `20261115T075629Z-single-day` a services worker spent effort trying to read
  the places artifact. The run's research folder, the documentation and the
  agent definitions are what an agent reads.

## How the accounting is tested

Given a recorded shallow pass, the continuation requests exactly the claims
still unresolved and nothing already settled; A-17's cap counts every stage's
retrievals and not only the deep one; the floor and the cap are checked per
candidate. All offline. Wall-clock is not tested: a latency assertion would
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
- **A research budget per day of a multi-day trip.** Moved to
  docs/plan/slice-9a.md § *Not decided*, with the figures it rests on.

## Hints for this slice's run

Hints for whoever drives the run, not tasks. The full guide is slice 8
(docs/plan/history.md) § *What to say during the run, and what each one
exercises*; the rows that belong to placement are in docs/plan/slice-8b.md.

| When | What to say | What it exercises | Observe |
| --- | --- | --- | --- |
| §1 | **Resupply stated as a need**, for example "a shop at least every 25 km". | Funnel B's trigger. | Whether the stage-4 question shows the stretch rollup and the research plan follows the need rather than the gaps. |
| §4.1 | **Add a place** to the shown set. | Stage 4's addition half. | Whether the addition lands in the first research plan rather than a second pass. |
| §5 | Nothing to say. Watch the brief and the spend. | The emitted brief, the floor and the cap. | How 12 retrievals spread over the candidates (the second run settled 3 of 9), and whether the unnamed viewpoints (km 34.9 and 42.2) are pass-by items rather than research targets. |

## What it must not become

A list. The pass-by output is a handful per day, each explicitly not
established to be worth the stop (D-27); the funnel narrows, it does not
enumerate.
