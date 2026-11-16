# Slice 8a — the cheap stop, and the research funnel that pays for it

**Status: not started, and not designed yet.** Named here so the commitment
survives the session that made it, the way docs/plan/slice-9.md was. It runs
after slice 8 (docs/plan/history.md); PLAN.md § Slice order carries the sequence and says
why a letter rather than a number.

The design notes are written and are not copied here: the two halves are
§ *Research is staged, and each stage has its own claim and its own bar* and
§ *A two-minute stop is a different kind of offer, and nothing can make one*
in docs/plan/engineering.md. Restating them would be the duplication
docs/vision.md forbids. What this file holds is why they are one slice and what
has to be true before it starts.

## What it is for

**Every stop this project can place is ten minutes or more, and a plan that
offers nothing cheaper is not the plan a rider would make.** On a 64.7 km day
with 406 attraction candidates, the slice-5 plan offered one visit and an area
and said nothing about the hundred small things in between — a viewpoint, a
bridge, a marker, two to five minutes and worth stopping for anyway.

## Why the two halves are one slice

The argument runs both ways, which is what makes them one piece of work rather
than two with a dependency.

**The funnel is what a cheap stop can afford.** Researching a hundred
candidates individually is beyond A-17's cap, so the only evidence a
two-minute stop could rest on today is a tag and a position. Stage 3 — a
shallow confirm in bulk whose whole claim is "still operating" — is exactly the
depth a viewpoint needs and no more. Nobody needs opening hours for a view.

**The cheap stops are what the funnel's narrowing is about.** Stage 4 is the
rider reacting to a narrowed set, and 406 candidates is not something a person
can react to. A handful of cheap stops, each with its cost and what its tags
say it is, is.

## The controlled brief, taken on here for now

**Assigned to this slice on 2026-11-06, with the owner's note that it may be
split out at the design stage.** It was the last finding from either pass
without a destination, and the owner's own stated priority out of
pass 1 (docs/plan/history.md). The two sides of it are that pass's § *What a controlled
brief has to answer* and pass 2 (docs/plan/history.md) § *A worker's starting context*.

**What is wrong.** Nothing produces a brief, validates one, or stores it. Both
briefs in pass 1 were prose written into a delegation prompt: the claims and
quotas were read back from `workers/research-plan-1.json`, and everything else
— which candidates may be searched under D-19, which handed-over tag is a
starting point and which is a lead, where the rider's words end, the scratch
output path, what was deliberately left out — was retyped by hand each time.
`workers/` holds the distribution and the results and nothing in between, so a
result that looks wrong cannot be traced to the brief that caused it. The
contract's § *What you are given* lists seven things a brief names and nothing
emits them.

**What that already cost, measured.** Pass 2's sights topic returned 7
candidates and 10 sources against pass 1's 3 and 7, on the same 12-retrieval
quota over the same track and the same cached discovery — 2.3 times the yield,
and the plausible cause is that pass 2's brief handed over `website`,
`wikidata` and an explicit operator path per candidate. **Plausible, not
established**, because neither brief exists. That is the largest unexplained
quality difference between the project's only two uncontaminated runs.

**Why it belongs with the funnel rather than beside it.** A brief is per stage:
stage 3's says "confirm these are still operating, here are their tagged
links", stage 5's says "establish hours and access against the ride date".
Emitting one is nearly the same code as emitting the other, and the stage
marker a candidate needs is the field both briefs are keyed to. The reverse
holds too — the funnel multiplies briefs, because a stage-3 pass over hundreds
of cheap candidates is the first thing that makes a hand-typed brief
impossible.

**What the design owns, and what already constrains it.** Everything in both
passes' briefs except the coordinator's own reasoning was already in the run —
the plan, the places artifact, the discovery sources, the request record. So a
brief a tool **emits** cannot restate a name wrongly, cannot mislabel a lead as
an answer and cannot forget D-19; what it cannot supply is *why these
candidates and not the others*, which is the one thing the planner must write.
A brief a tool emits is also a brief that can be small, which is pass 2's
shared-preamble finding answered from the same side. The confirmation run on
package 0.5.0 (2026-11-16) still assembled its first brief by reading
`places-001.json` with Python for the candidates' `wikidata` and `wikipedia`
tags; `query-places` now returns those tags and each category's source id,
which is the material an emitted brief draws on. Its two workers used 65k and
41k tokens: the figures a small brief is measured against. The questions are in
pass 1 (docs/plan/history.md) § *What a controlled brief has to answer* and are not
restated here: derived or authored, where it lives and what names it, whether
the result cites the brief it answers, whether the spend is a report or a
record, each handed-over tag's standing as a field rather than a sentence, and
how a brief marks where the rider's words end under D-18.

**Two things block N workers, both naming**, and they arrive with this: a
result's path derives from `result.worker`, `research_topic_workers_not_distinct`
refuses two topics sharing one, and each of the two agent definitions
hard-codes its own name. Splitting a topic by route span therefore needs new
definition files or a parameterised worker name.
pass 2 (docs/plan/history.md) § *Merging already scales; naming does not*.

## Where a visit's minutes come from

**Design, settled 2026-11-09, and taken on here because the fallback is this
slice's own object: a stop of zero minutes.** The question came out of
slice 7a (docs/plan/history.md)'s P8 — pass 1's plan carried **45 minutes** for a reduced
visit, a figure between the worker's sourced 15–20 for the outside view and its
70 + 40 for the guided route, labelled an estimate and passing every check. The
project had no statement of where a visit's minutes come from, which is why
nothing could tell an estimate from an invention.

**Three origins of a visit's minutes, in precedence order.** The rider's own
figure outranks a source's, a source's outranks none, and none is zero.

| | Origin | Where it comes from | §9's label | Owned by |
| --- | --- | --- | --- | --- |
| 1 | the rider gave the figure | a locked decision or a mandatory stop at §1, resolved at §3.1 into a `StopCandidate` whose reading carries the minutes (`StopReading.minutes`) | user-supplied | slice 7e (docs/plan/history.md) task 4a — **built 2026-11-12** |
| 2 | a source gave it | `visit_minutes` with its source id on a researched candidate | source-reported | slice 7a (docs/plan/history.md) P8 — **built 2026-11-09** |
| 3 | nobody gave one | **zero minutes: the stop is ridden past** | — | **this slice** |

**Two things act on those origins and are not among them.** Keeping them out of
the table is the correction: neither produces minutes.

- **The rider's stop preference**, recorded at §1 as `stop_preferences` —
  slice 7a (docs/plan/history.md) P8, **built 2026-11-09**. It is a stance, not a value:
  long visits, or mostly riding along. It may bear on whether a stop is worth
  making and on which of several sourced figures to take; it may never scale
  one, because a figure it adjusted is a figure no source gave. Nothing reads it
  yet — §1 records it and the reasoning is downstream, which is where this
  slice's handful-of-cheap-stops output is the first thing it should reach.
- **The rider reading the first version of the plan.** This is what actually
  resolves row 3, and it is why zero is the floor rather than the answer —
  pass 1 (docs/plan/history.md) § *The plan opens as a recommendation and is specified by
  the rider*: *"keep the plan open with recommendations initially, and clarify
  with the rider to specify it."* A plan that commits to a figure nobody gave
  has nothing to revise *from*; a stop carried at zero with its sourced
  alternatives beside it is the structure docs/vision.md § Success's second
  request revises. It is already affordable — `StopAlternative`'s time sits
  outside the day's stop budget (D-26), so an unselected option breaks no limit
  — and the loop is §10 with docs/plan/slice-7.md's build half.

**Two things the first draft of this got wrong, and they are the design.**

- **The fallback is zero, not the stop-time model.** A-12's budget is a *day*
  figure divided among derived breaks, and a researched visit is an addition
  *beside* that budget (D-38) so the budget keeps its own derivation. Falling
  back to it would either turn the visit into a derived break competing for the
  rest budget, or attach a day-shaped number — ten minutes per hour ridden — to
  a fortress. A place nobody priced is a place the rider rides past unless the
  rider says otherwise, and §6's reduced form is then a question (P8) rather
  than a number.
- **A preference is not an origin.** An earlier draft of this section had it as
  a fourth row, which made it look like a source of minutes and led to it being
  designed as a figure. It chooses between figures and decides whether to stop;
  it produces none.

**Why this slice and not an earlier one.** Row 3 is a stop of zero minutes, and
§ *A two-minute stop is a different kind of offer* in docs/plan/engineering.md
is where that kind of stop is designed: every stop this project can place is a
break of ten minutes or more or a researched visit of forty, and the cheap one
does not exist. The precedence's floor is therefore this slice's own
deliverable. The hint in row 3 points the same way: *"mostly riding along"* is
the request that makes a handful of cheap stops the right output, which is what
§ *What it must not become* bounds.

**Five gaps the design closes, with where each lands.**

1. **The class.** `ResearchCandidate` is the *request* side — *"one place a
   topic is to research"* — so a figure there would be the question. The answer
   is `Candidate`, and it has to survive `MergedCandidate` to reach the plan.
   **`visit_minutes` goes on both, with the source id that gave it, and an
   explicit absence is a value** — slice 7a (docs/plan/history.md) P8 adds the field,
   because .claude/agents/research-sights.md already requires the worker to
   report *"what a visit costs in time"* and *"say where the figure comes
   from"* with nowhere to put either. **Built 2026-11-09**, with
   `visit_minutes_source_id` and `visit_time_unknown` beside it: a figure with
   no source is refused, and a figure nobody looked for is distinct from one
   that was looked for and does not exist.
2. **A stop has no origin field.** `PlannedStop.duration_min` is a bare
   `NonNegativeFloat`; nothing says which of the three rows produced it, so the
   chain collapses back into a number nobody can trace. The origin lands with
   the precedence, here, unless slice 7c (docs/plan/history.md)'s *a reported figure comes
   from an artifact* takes it first.
3. **The §6 sentence legitimises the defect.** *"Its duration is an estimate
   unless a source gives one, and it is labelled as such"* makes pass 1's 45
   minutes compliant. Corrected in slice 7a (docs/plan/history.md)'s P8 rather than here,
   because it is one sentence and the invention it permits is live today.
4. **A zero-minute stop is a kind the schedule does not have.** The model
   permits it — `duration_min` defaults to `0.0` — but it still takes an
   arrival, still reads opening hours that mean nothing for riding past, and
   `validate`'s stop-time checks would see zeroes. Admitting the kind is this
   slice's work, and § *A two-minute stop* holds its selection rule: a cost
   threshold under D-31 and the weight under D-32, not a new rule.
5. **The precedence is a rule and needs a `D-`.** It will be cited from §1,
   §3.1, §5 and §6, so it is one decision in docs/specification.md rather than
   four paraphrases.

## What has to be true before it starts

- **slice 7e (docs/plan/history.md)'s §3.1 has run.** Stage 4 is a rider answering
  mid-run, which reaches the record as another request version (D-42). Without
  it the funnel's narrowing is driven by something only the agent knows.
- **slice 7e (docs/plan/history.md) has run**, for § *Where a visit's minutes come
  from*: row 1 is §3.1's `StopCandidate` and that slice's. Row 2 and the
  §1 preference landed earlier, with slice 7a (docs/plan/history.md)'s P8, so what is
  left here is row 3 and the kind of stop it needs.
- **slice 8 (docs/plan/history.md) has run.** Both tuning knobs — the cost threshold
  under D-31 and the weight under D-32 — are figures fitted to one route, and
  how many candidates survive the shallow pass is what decides whether the
  output is a handful or the list this must not become. Tuning them on the
  route they were fitted to would encode that fit twice.
- **slice 6a (docs/plan/history.md) has run.** It brings the three criteria into one step
  and puts a research component in the candidate weight, so the selection this
  slice makes is a threshold over an existing figure rather than a new rule.
- **slice 6 (docs/plan/history.md) has run.** It gives a candidate an OSM identity, which
  is what lets a shallow bulk pass report against the places discovery already
  positioned instead of by name.

## What the design has to answer, and does not yet

- **A status per claim on a candidate**, which one boolean cannot carry:
  "exists: confirmed, hours: unknown" is the state nearly everything is in
  after a shallow pass. Named in docs/plan/engineering.md § *Research is
  staged* as one of two model changes the funnel needs; the other is the
  rider's narrowing, which D-42 records.
- **The addition half of the rider's checkpoint.** pass 1 (docs/plan/history.md)
  § *A checkpoint between the cheap pass and the dear one* is stage 4 seen from
  the run that needed it, and its two directions are not symmetric: "not the
  tower" is cheap, safe and frees budget, while "yes the fortress" commits the
  rider to a place nothing is established about. **Decided** (owner,
  2026-11-06): subtraction ships first and outside this slice, against the
  planner's existing hand selection, where nothing has to be ranked because the
  list shown is the one the planner already chose. **Addition waits here**,
  because a rider choosing *into* a set needs that set to be worth choosing
  from — stage 2, and docs/plan/engineering.md § `rank-candidates` with its own
  recorded caveat that a tag-based ranking put the only sight worth having on
  pass 1's route 39th. A bad shortlist is worse at this step than a bad hand
  selection, because the rider's pick now carries the rider's authority.
- **What the rider sees per candidate at the checkpoint, and how a decline is
  stored.** Moved here on 2026-11-14 (owner): the subtraction checkpoint ships
  first as a procedure step with no code, and every part that changes a
  research tool or model is this slice's. At `save-research-plan` a candidate
  carries its name, categories, `at_km`, `offset_m`, the planner's `note` and
  `selected_by`; its topic carries `claims`, `depth` and `retrieval_quota`;
  discovery kept the OSM tags in `survey.KEPT_TAGS` that are present. The
  claims are the unknowns by definition, and a tag never settles one (D-29) —
  it is a lead.

  | | Shown per candidate | Code | Weakness |
  |---|---|---|---|
  | A | The topic's claims, once per topic | the echo only | nothing tells candidates apart |
  | B | Claims with each one's lead, or *no lead* | a claim-to-tag table | claims are free text, the table is fixed |
  | C | The agent's prose | none | unchecked, and missed in the noise |

  B's per-candidate leads are this slice's own objects — the brief's
  handed-over tags, stage 3's input, and the status per claim above — so they
  are designed with them, not beside them. With it: `save-research-plan`
  echoing `interests` and `stop_preferences` verbatim (D-62 amended: one tool
  shows the prose, none matches it); a declined candidate as a research-plan
  revision, which needs the `-v<N>` numbering under § Carried in; and whether a
  declined place needs a request field of its own that placement excludes,
  where the experiment keeps it in `interests`. Slice 8's run with the
  checkpoint is the evidence.
- **What it costs the rider to be told**, rather than what it costs to stop. A
  suggestion a rider has to evaluate while riding has a cost, and this project
  has no way to measure it. It is the open question in the cheap-stop note and
  it is why "a handful per day, spread along it" is a constraint on the output
  rather than a preference.
- **A floor and a cap per candidate, not only a quota per topic** (owner,
  2026-11-15). D-36's quota bounds a topic and nothing inside it, so one
  candidate can take the topic's budget and starve the rest. Slice 7f's
  closing run, pass 1, sights, 12 of 12 spent on eight candidates: the fortress
  7 (the planned heavy spend), the Świdnica town-hall tower 2 for nothing, Fort
  Ostróg 2, the lake 1 — and the two palaces, the viaduct and the Donżon none.
  The rider then asked to stop at the two palaces, which took a second pass of
  11 retrievals to reach. pass 1 (docs/plan/history.md) had the tower at 4 of
  12. The owner's rule: **every candidate gets at least one retrieval**, for
  the basic facts, **then at most X on any one**, so depth never starves
  breadth. **X is a figure in the research plan**, filled by
  `save-research-plan` from the budget as the quotas are and overridable
  visibly, never a sentence in a brief — prose in a brief is neither tracked
  nor checkable afterwards. What it needs: the spend reported per candidate in
  the `WorkerResult` (today it is one total per topic), and a check of the
  floor and the cap at `save-worker-result`, as the quota is checked now.
- **How the accounting is tested.** Given a recorded shallow pass, the
  continuation requests exactly the claims still unresolved and nothing already
  settled, and A-17's cap counts every stage's retrievals and not only the deep
  one. That is offline-testable; wall-clock is not, and a latency assertion
  would encode one afternoon's Overpass load as a requirement.

## Carried in

- **Research spends first on the categories the rider prioritises.**
  `TripRequest.interest_categories` (D-53) is a priority, not an exclusion;
  here it orders what a stage spends on, so a named category is not starved by
  one the rider did not name, and one left out is still eligible.
- **The funnel's results are found through the run, not a glob.**
  `research.latest_merged_candidates`
  ([research.py:688](../../src/gpx_to_trip/research.py#L688)) picks the newest
  `workers/merged-candidates-*.json` by its file name, so a file the manifest
  does not record can be read, and *newest* has a second definition beside
  `runs.latest_document` (D-22, D-45). Its one caller is `adjust-variant`
  ([cli_stages.py:643](../../src/gpx_to_trip/cli_stages.py#L643)), and
  `latest_research_plan` reads the research plans the same way. Package 0.5.0
  routed both through `research.numbered_documents`, which only skips a name
  not ending in a number: still a glob, an interim fix rather than this one.
  Here because a staged funnel changes what a stage's result is and how a
  consumer names it. Done when both resolve through the run and
  `tests/repo/test_architecture.py` gains the rule that a core module does not list
  a run directory. Found 2026-11-11 (docs/plan/slice-7g.md task 2).
- **`R4` — the coordinator's permissions are set nowhere.** AGENTS.md § Code
  boundaries puts the planning workflow's permissions in `.claude/`, and there
  is no `.claude/settings.json`: the workers' tools are set in their
  definitions, the coordinator's are not. Here because the controlled brief
  draws the same boundary -- what a worker is given, what the coordinator may
  do -- and settings written before it would be rewritten. Done when a tracked
  `.claude/settings.json` allows the documented commands and the brief's
  writes, and nothing else. What it has to grant and withhold per role —
  coordinator, research worker, audit agent — is docs/plan/engineering.md
  § *The permission surface*. Moved here on 2026-11-14 (owner).
- **The research writers take docs/development.md § cli's pattern.**
  `save-research-plan`, `save-worker-result` and `merge-research` still name
  their files by a glob count and write with `run.write_json`, so none has a
  manifest row
  ([cli_plan.py:164](../../src/gpx_to_trip/cli_plan.py#L164),
  [:394](../../src/gpx_to_trip/cli_plan.py#L394),
  [:844](../../src/gpx_to_trip/cli_plan.py#L844)) — three of the four writers
  slice 7e (docs/plan/history.md) task 21 found choosing their own path, moved here on
  2026-11-12 (owner) because a staged funnel changes what each document is.
  Each takes one of the three variants, and the choice D-44 asks for is made per
  writer: a research plan for the same day that replaces the last is a
  revision, `-v<N>`, not the numbered call `research-plan-<n>` it is today; a
  worker's result answers its own topic, so it may stay a numbered call;
  a merge is a revision over the results it read, with them in `derived_from`.
  Done when all three write through `write_document` or `write_revision` and the
  layout table in docs/development.md § runs names the new paths. The cost of
  the glob showed twice: an agent's `research-plan-draft.json` beside the plans
  crashed `save-research-plan` (slice 7f, slice 8); 0.5.0 skips such a name,
  and a manifest row is what removes the cause.
- **A short break settles on comfort where something worth a look is in
  reach.** Run `20261114T144756Z-single-day` (the owner riding; engineering
  note § *What the Bardo–Świdnica rider run found*): breaks sit at whole riding
  hours with the budget split into equal shares, so v1 took a roofed shelter at
  km 16.1 and a roofed bus stop at km 44.6. Meanwhile the D-65 reading for the
  first break said "km 16-17 holds 5 attraction, 3 rest … against none at
  km 15-16", reported and not applied. `candidate_weight` ranks roofed,
  seating and named above anything a rider would stop to see, and the
  request's `interest_categories: [attraction, natural]` did not reach
  placement (D-65 decided the priority orders readings only). The rider
  rejected both breaks, and the agent settled them by hand to the
  Srebrna Góra viaduct and Pieszyce palace. Rule breaks also ignore the
  rider's own stops: in v3 one falls 2.8 km before the fortress visit and
  another 4 km after a 40-minute meal, and D-63 makes only the meal give way.
  Here because a break that takes a viaduct for its three minutes is a cheap
  stop chosen by § *A two-minute stop*'s rule (a cost under D-31, the weight
  under D-32) and paid for by the break's own minutes. To consider: a window
  of ±15 riding minutes around each mark (A-18) in which the break takes the
  best-valued spot; the priority entering the weight, which revisits D-65's
  choice (owner); a rider stop inside the window absorbing the break; and
  fewer, longer breaks. Decide it together with the meaning of
  `rest_minutes_per_hour`, whose equal shares produced the three-minute breaks
  (same engineering note).
  **Absorption has a second case, where the zero floor does harm** (run
  `20261116T161840Z-single-day-alt`, slice 8's second run on the second
  route). The rider fixed a break that was already placed: "stop at 48.0 is
  obligatory, don't move it", the meal at Dino. As a request line with no
  minutes, that is row 3's zero, and D-63 makes the rule meal beside it give
  way, so the meal's 30 minutes would vanish. That is not a visit nobody
  priced: the minutes exist, and they are the break's. The agent joined the
  line with the rider's earlier "~30min" to keep them. The same holds for any
  `locked_decisions` line that names a placed stop, since `resolve-stops`
  reads those lines as stops too.

- **Resupply against a long food gap, and the first reader of
  `stop_preferences`** (slice 8's triage, 2026-11-16). Both runs on the second
  route: the food gap was 56.5 km and the longest supplies gap 25.6 km, and the
  rider named Zawonia (km 64.5, 5 shops) and Siedlec (km 82.5, 2 shops)
  themselves both times, though discovery held both. "Snack breaks joined
  with resupply or viewpoint" and "resupply about every 30 min as optional"
  went to `stop_preferences`, which nothing reads, and §5 reads gaps only to
  decide whether to research a shop. The one shop break before the meal
  (Rabat, km 22.3) was moved off in run 1 and displaced by a rider stop in run
  2. The optional resupply list was a scratch script: shops within 400 m per
  11 km. To decide: a rule that turns a long food gap into resupply stops or
  backups, the report's resupply list (`query-places` gives the rows), and
  `stop_preferences` as what this slice's cheap stops read first.
- **The kind of place, and the category radii against the reach budget**
  (slice 8's verdicts, "did not hold"). `candidate_weight` has no term for what
  a place is: the rest break went to an artwork, the meal to a convenience
  shop scored like any named place, and the Zawonia shops lost to a shelter
  1.6 km on. Fit the kind term with the weights' figures and D-65's priority,
  together, not one route at a time. The radii: of 659 natural and 234
  attraction candidates many lay 0.8–2.3 km off, past anything a break can
  reach (the palaces at Blizocin and Sucha Wielka at 1.6 km), searched for
  nothing a plan could use. The radius and the budget have to agree; which
  one moves is the decision.
- **A break adjustment is keyed by its number** (slice 8, both runs). A draft
  is re-applied by break number after a re-proposal, and nothing checks that
  break *n* is still the break its reason was written for; an agent-settled
  adjustment (`adjustment-v1`, the meal settled to Dino) was orphaned when a
  rider line named that place, and only a note said so. Key an adjustment to
  what it was about — the place, the mark — and report one that no longer
  applies, as `resolve-stops` now does for a decided outcome (D-55,
  `stop_decision_not_carried`).
- **Spare time the rider gives has no typed destination** (slice 8's second
  run). "Yes, 20 min" became four `mandatory_stops` lines `derived` from the
  answer (km 24.0, 42.2, 68.1, 90.5), spread along the route rather than at the
  dense stretch the day ends in, onto places research had not settled, and the
  rider saw them only in the final stop table. §4.1 may ask only whether and
  how many (D-68), §6's adjustments keep minutes fixed, and no step reads the
  §6 proposal back before `save-plan`. Belongs with § *A rule-derived break is
  a proposal* in docs/plan/engineering.md, whose analysis is the same question.
- **An unnamed candidate goes unresearched** (slice 8, both runs). The worker
  searches by name, so the viewpoints at km 34.9 and 42.2 were never looked up
  though the brief carried their coordinates. The controlled brief above hands
  over the OSM reference and the position, and the worker definition says how
  to search a place that has neither name nor website.

- **Research framed for the visit the rider wants** (slice 8's first run on
  the second route). Research asked whether Żmigród's tower could be climbed
  and when; it found no published hours, and the agent dropped the place,
  though seeing the palace-park complex, the tower and the ruins from outside
  needs no hours and no claim asked about it. The second run asked "what a
  rider sees from outside or in a 5-minute stop" and settled the castle as
  seen from the street — by the agent's wording alone; no rule or check holds
  it. The stages' claims are this slice's: a stage-3 claim of "still there,
  and visible" is the outside visit's whole question.
- **To consider at the design stage: the agent moves a break off the only
  shop** (slice 8's first run on the second route). The agent moved break 1
  from Rabat (km 22.3), the only shop between km 0 and the meal at km 48, to
  the pond shore at km 24.5. The move was judgement and fit A-18's window; what
  nothing said is that it removed the stretch's only resupply. Whether a move,
  a settle or a rider stop that displaces a break should report the service it
  takes away is the question, beside the resupply entry above.

## Hints for this slice's run, carried from slice 8

Hints for whoever drives this slice's run, not tasks. The full guide is
slice 8 (docs/plan/history.md) § *What to say during the run, and what each one
exercises*. These are its rows that the second route's second run left
uncovered or only partly covered (§ *What the guide asked for, and what this
run covered* there), each stated as it stands now.

| When | What to say | What it exercises now | Observe |
| --- | --- | --- | --- |
| §1 | **A locked decision that names a place**, for example "lunch stays in the km 48 village". Say it at §1, not as a correction. | D-72's lock check, and `resolve-stops` reading the lock as a stop. | Whether the lock keeps the meal's minutes or takes the zero floor (§ *Carried in*, the absorption entry). |
| §10 | **A correction that moves or releases the lock.** | D-72: refused unless the line is carried verbatim or named in `released` with your words. | The refusal, or the release in your words, in the new request version. |
| §1 | **Resupply stated as a need**, for example "a shop at least every 25 km". | `stop_preferences`, which nothing reads yet. This slice's cheap stops are the first thing it should reach (§ *Where a visit's minutes come from*). | Whether any stop is placed because of it, or only a report list made by hand. |
| §4 | Ask for the **area-based variant**. | A-18's ±15 minutes and `AREA_OPTIONS = 3`. | Whether each break's three options are ones you would choose between. |
| §4.1 | **Yes to spare time, with a figure.** | D-68. Where the minutes go is the agent's proposal at §6. | Whether the proposal is shown to you before the plan is saved, and whether it starts from the dense stretch the day ends in. The second run spread the minutes as 5-minute stops and showed them only in the final review. |
| §5 | Nothing to say. Watch the brief and the spend. | The controlled brief; an unnamed candidate; the per-candidate floor and cap (§ *What the design has to answer*). | Whether the two unnamed viewpoints (km 34.9 and 42.2) get any retrieval, and how 12 retrievals spread over the candidates. The second run settled 3 of 9. |
| §9 | Nothing to say. Read the report. | The A-06 and `DEFAULT_GAP_THRESHOLD_M` rows of slice 8's verdicts: not a priority, and the report notes them (owner, 2026-11-16). | Whether the report notes the ascent's dependence on the filter and the track's straight-line gaps. |

Retest what slice 8's second run failed: resupply the rider had to name
(open, above). The confirmation run on 0.5.0 (2026-11-16) showed a rule-placed
stop arriving when its place is reached (Skrzat km 24.47 at 09:36, the meal at
km 48.08 at 10:45), and a decided position kept across two `resolve-stops`
calls. Not yet shown in a run: a decided **place** kept across a re-run (the
Dino choice came after the last one), so settle a place and then correct the
request.

## What it must not become

A list. Scores of two-minute suggestions is a list of places, which is what the
density rule exists to avoid reporting (D-27). The honest output is a handful
per day, each with its cost and what its tags say it is, and each explicitly
**not** established to be worth the stop — because nothing researched them
beyond "still there".
