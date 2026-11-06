# Pass 2 — the same track, planned from a heavily constrained request

**Status: open.** The second human-driven test pass, following
docs/plan/pass-1.md. Not a slice: no code was written to produce it. What it
yields are findings and scenarios, and the slice that answers them comes after.

**Where they go:** the review findings land in docs/plan/slice-7a.md, which is
the slice the two passes together argued for; the feature findings run next to
it rather than inside it. The research findings land in docs/plan/slice-8a.md,
whose staged funnel (docs/plan/engineering.md § *Research is staged, and each
stage has its own claim and its own bar*) is the shape this pass's
width-against-depth figures were asking for.

Run: `runs/20261105T200405Z-single-day`, closed `complete`, `validate-plan`
exit 0 with one carried warning, day 1 `provisional`. The manifest records 43
artifacts; 42 remain, because one was a stray stderr file removed after
closing. Track `example/single-day.gpx` (Bardo → Świdnica, 64.7 km, 838 m),
the same track as pass 1. Request given as prose with three follow-up answers.

**The owner's verdict: "overall this plan is better most likely because my
instructions provided a lot of constraints comparing to
`20261105T155642Z-single-day`".** That attribution is what this file is
organised around, and it is a harder finding than any single defect below: the
output improved because the rider over-specified, not because the system did
more of its own work.

The comparison is confounded again, differently from pass 1's. Both runs took
prose over the same track at the rider's stated 20 km/h, so pass 1's confound
is gone — but two new variables moved. Pass 1's rider stated one stop; this one
stated five with five durations, which changed which code path ran at all. And
the two runs resolved the stated-average speed in **opposite** directions. The
clean measurement is still the same request down both paths, and it still has
not been made.

## What this pass resolved

Three findings pass 1 left open that this run answers.

- **An area is takeable, and both were taken.** Pass 1: "the area rule has now
  been offered twice and taken nothing twice." This run took both windows as
  stops — Bardo km 0.0–1.0 (75 attraction candidates, 98.0 per occupied
  kilometre) for 30 minutes, and Świdnica km 63.0–64.651 (193, 150.42) for 60 —
  each carrying its measured count, span, `per_km`, `per_km2` and source id, so
  `area_stops_name_their_density` passed rather than warning. Both windows were
  accepted at the stricter 60-minute allowance. The rider had asked for a walk
  in each town, which is the easiest case; the rule has still never been taken
  where the rider did not ask.
- **An end-of-route area with slack in front of it is schedulable, and D-39 is
  the reason.** Pass 1 left the Świdnica hour unscheduled on a reckoning that
  double-counted the 45-minute buffer. This run placed it at km 64.651, where
  it has no riding after it, so D-39 moved its 60 minutes out of the riding day
  into `off_ride_time_h`: riding day 5.07 h ending 14:33, the rider's own day
  ending 15:33, against a stated 17:00 train. It cost nothing against the day
  limit, exactly as pass 1 predicted it would not.
- **The density rule's refusal is informative, not merely strict.** Srebrna
  Góra was deliberately not an area: its best kilometre (km 19) reaches 1.55
  times background against the 2.0 the rule requires, because the fortress is
  one enormous object rather than a cluster of small ones. So the fortress is a
  named place and the two towns are areas, which is the right division, and the
  rule drew it without being told.

## What this pass exposed

### The figures

- **`match-stops` cannot place a day whose stops the rider stated.** It refused
  with `day_has_no_stops`: `--stop` only *adds* a decided stop to a day that
  already holds rule-placed ones, and `--stop-minutes` suppresses placement
  altogether. So the one case where a rider arrives having decided his whole
  day — five stops with five durations, which is what this rider did — receives
  none of D-40's arithmetic. No reach cost against the budget, no candidate
  weight, and **no reading of any candidate's mapped `opening_hours` against
  the hour of arrival**, which is the check slice 6a added precisely because a
  run had given a midday meal to a restaurant its own tags said was shut. It
  was survivable here only because the fortress's hours came from the operator
  instead, which is stronger evidence than any mapped value. **Lands:**
  `match-stops`, which should accept a day with a stated stop budget and place
  its `--stop` documents — each already carries `at_km` and an OSM reference,
  and nothing in the reach-cost or hours arithmetic depends on the budget
  having been derived. Until it does, a stated-stops day either loses the check
  or has it hand-written, and hand-writing it is what the tool exists to
  prevent.
- **The report published a wrong arrival time, and the run held nothing to
  check it against.** The km 10.5 stop was published as arriving "~10:25"; the
  tool says **10:11**. Worse than the error is why it was possible: the table
  mixed two conventions, because the intermediate arrivals (10:11, 11:04,
  12:27) are buffer-free while "ride ends 14:33" and "day ends 15:33" include
  the whole 45-minute contingency buffer — buffer-free the rider reaches
  Świdnica at **13:48** and finishes at **14:48**. No artifact in the run
  carries a per-stop arrival. `evaluate-day` returns stop positions and a
  single finish time, so each arrival had to be obtained by re-running the tool
  on a sub-span with the buffer zeroed, and the one figure that was estimated
  by hand instead is the one that was wrong. **Lands:** a per-stop arrival in
  the day's own response or in `assemble-day`'s day; and pass 1's § *Reading a
  tool response requires reprocessing it*, which is this finding's root and is
  here producing a wrong published figure rather than only friction.
  **Decided** (owner, 2026-11-06), in two parts. An arrival is always a rough
  estimate, so an **approximate** per-stop arrival carried on the stop is the
  right object — the plan's contingency buffer is what absorbs the difference
  between the estimate and the day, and no precision requirement is added. What
  the buffer cannot absorb is a table that mixes conventions, which is this
  finding's actual defect and cost pass 1 a free hour
  (docs/plan/pass-1.md § *An early finish offered no time where the route is
  densest*): **a published time is buffer-free, and the buffer is stated once as
  the day's contingency.** That is a §6 rule, not a figure.
- **A stated average speed still has nowhere to go, and this run took the other
  wrong branch.** Pass 1 named both options and called them both wrong: degrade
  the figure silently, or back-solve a flat speed, "which invents one". Pass 1
  degraded, putting 20 in as the flat-ground figure and returning an all-in
  15.9 km/h. This run back-solved: flat speed 26.996 km/h, so that the model's
  1.0 h per 1000 m penalty over 838 m returns exactly the 20.0 km/h overall the
  rider stated. The derivation is recorded, and the alternative's 50-minute
  cost is reported to the rider, so this branch is traceable rather than
  silent. It is still a figure no rider stated, now carried as the assumption
  the whole day rests on. **Open**, unchanged, and now with two runs
  demonstrating that neither branch is acceptable. Pass 1's proposal stands: a
  stated-average mode where riding time is `distance / stated`, the ascent
  penalty suppressed rather than added, and the figure classed user-supplied
  rather than estimated. **Decided** (owner, 2026-11-06) as a tuning parameter
  rather than a mode, and wanted at once — the decision and its flag are
  recorded with pass 1's finding, docs/plan/pass-1.md § *A stated average speed
  has nowhere to go*. This run's back-solved 26.996 km/h is what the parameter
  removes the need for.

### What the categories cannot hold

- **A rider-named natural feature cannot be positioned at all.** The request
  said "next stop lake in Bielawa ~20min". `CATEGORIES` holds no
  `natural=water`, no `landuse=reservoir`, no `natural=peak` and no
  `natural=beach`, so discovery retrieved no water body anywhere on the route.
  The only object it could place at that reservoir was `Bielawa Camping Sudety`
  (node 6119436832, km 39.744, 15 m off the track), which fixed the stop's
  position and established nothing about it. **Day 1 is `provisional` on
  exactly this.** **Lands:** the category table. These are tag filters, nothing
  about D-18 or D-19 is touched because no rider text is sent, and this is the
  cheapest finding in the pass — it is also the one that made a day
  provisional.
- **`toilets` is defined and no run has ever queried it.** Seven categories
  exist; this run searched five. A six-and-a-half-hour day with two town walks
  and a 43.7 km stretch holding no mapped tap never asked for it. **Lands:**
  the skill's §3, whose category list is keyed to what the day turns on and
  omits it. **Deferred** (owner, 2026-11-06): not needed. The category stays
  defined and unqueried, and this finding now records that as deliberate rather
  than as an omission waiting to be fixed.
- **There is no settlement category, so no brief can say where the rider is.**
  Nothing retrieves `place=city`, `town`, `village` or `hamlet`, so the run
  never held "the route passes Srebrna Góra at km 19, Bielawa at km 38,
  Krzyżowa at km 56, Świdnica at km 64". Three costs in this run: the services
  worker searched object names with no town to anchor them and found nothing;
  "lake in Bielawa" could not be tied to Bielawa; and the report's
  passing-places table is fourteen objects with no settlement context at all.
  **Open:** whether this is a category or a derived summary of one. Either way
  "the route passes X at km N" is the most useful thing a brief can carry after
  `website`.
- **`website` is the tag that pays and nothing establishes it points at its
  own subject.** L-08 built the handover around it, and the brief hands it over
  as a starting point — the one handed-over tag that is explicitly *not* a
  lead. The campsite's mapped `website` is `https://zpgsa.bielawa.pl/`, which
  turns out to be ZPGSA Dzierżoniów, a **public bus operator**, carrying
  nothing about the campsite, its season or its hours. A retrieval was spent
  discovering that the starting point did not exist. **Open:** no deterministic
  check can verify that a tag points at its subject, so the question is the
  tag's standing — whether `website` is handed over as an established operator
  address or as a lead about who the operator is. It is
  docs/plan/slice-8a.md's to settle, because stage 3 fetches exactly these
  tagged links: `KEPT_TAGS` holds `website`, so the URL came from OpenStreetMap
  and D-19 is not in play, and a stage that saves the page without asserting
  what it is about is the shape this campsite's bus-operator address argues for.

### Research: width, not depth

The owner's points 2 and 3, and the second independent measurement of pass 1's
§ *Depth was spent where width would have done*.

- **The sights topic spent 12 of 12 and bought one verified claim.** That claim
  is the fortress being open — November to March, daily 10:00–17:00, from the
  operator's own hours page, `official` tier, `applies_to` covering the ride
  date — and it is the one claim a closed door would have wrecked, so the
  deep/shallow split earned its keep. The *shape* was wrong. Twelve retrievals
  across twelve candidates is about one each: too thin to verify anything and
  too thick to be cheap. **Four candidates received zero** — Krzyżowa's
  memorial circle and palace, the Grodziszcze pavilion with its lookout tower,
  and the Bielawa energy centre — and the first of those is the place the
  coordinator then told the rider was the single thing on the route worth five
  minutes. A third tier that retrieves nothing and reports from tags alone
  would have covered them honestly — which is **stage 3** of the funnel in
  docs/plan/engineering.md § *Research is staged*, owned by
  docs/plan/slice-8a.md.
- **The services topic researched three candidates and should have been given
  more.** The owner's reading, and the figures support it: 4 of 5 retrievals
  spent, **zero verified**. No operator page, no phone number and no aggregator
  hours for any of Srebrna Cafe, Dom pod twierdzą or Sklep "Dorota". The brief
  was written to D-35's instruction not to research a service the day does not
  turn on, and that instruction was applied correctly — the 43.7 km tap gap
  holds 66 mapped shops and is not a dependency. But the consequence is a topic
  that bought nothing at all while the day's one real service dependency, the
  snack the rider asked for at the fortress, stayed open. Width would have cost
  the same quota: that village holds four restaurants and two shops and only
  three objects were put to the worker. **Open:** whether a shallow topic's
  unit is the candidate or the dependency, and whether a topic that established
  nothing about three candidates should have been handed ten. **Lands:**
  docs/plan/slice-8a.md with the triage tier below — a stage whose whole claim
  is "still operating" makes the candidate the unit and makes ten affordable,
  and leaves D-35's instruction governing the *deep* stage where it belongs.
- **A triage tier is what both topics needed, and the `researched` weight is
  why it is not free.** The component (+0.5) says only that research happened,
  deliberately, because no tool can distinguish a favourable finding from an
  unfavourable one (D-32). A wide one-retrieval-each pass would mark every
  candidate `researched` and flatten the component to noise. **Lands:**
  docs/plan/slice-8a.md, as stage 3 of docs/plan/engineering.md § *Research is
  staged*, which settles the hazard rather than carrying it — a stage-3 tool
  only fetches and saves, `is_researched` joins on the refs a worker's *result*
  names, so saving bytes sets no weight and width stops being unsafe. The
  distinguishing both passes asked for is a status per claim on the candidate,
  which that note names as one of its two unbuilt model changes.
- **A worker reports one axis of its cost and the two that bound the run are
  unrecorded.** `WorkerResult` carries `retrievals_spent` and nothing else: no
  wall time, no token figure, no count of tool calls. The harness knew all
  three for this run — sights 72,295 tokens over 19 tool calls in 6 min 40 s,
  services 44,384 tokens over 8 tool calls in 1 min 34 s — and **none of it is
  in the run**, so the only cost the run can show is the single axis A-17 caps.
  That matters at two points. The two workers ran in parallel and together took
  about 6.7 minutes, **31% of the whole run's 21.7**, which makes research the
  only step where wall time is real — and a worker can sit comfortably inside
  a 12-retrieval quota while spending 400 seconds and 72,000 tokens. And the
  moment there are more than two workers, the shared preamble each one re-reads
  (§ *A worker's starting context* below) is paid in exactly the two units
  nobody counts. **Lands:** `WorkerResult`, as a runtime and a token figure
  beside `retrievals_spent`, reported by the worker the same way and for the
  same reason — an unreported spend is unknown, not zero, and pass 1's
  § *Is the spend a report or a record?* asks the same question of the
  retrievals. **Open:** whether a quota should bind either of them. A-17 caps
  retrievals because that is what spends a public service's goodwill; tokens
  and seconds are what spend the rider's patience, and they are a different
  budget with a different owner. **Decided** (owner, 2026-11-06): **no cap on
  either.** The reason A-17 caps retrievals is that the cost falls on a third
  party — Overpass, an operator's server — and the project does not get to
  decide how much of a stranger's goodwill it spends. Tokens and wall time fall
  on the project's own side, where the want is understanding the process
  internals rather than bounding them. So both are **recorded and enforced
  nowhere**: a figure beside `retrievals_spent`, unreported meaning unknown
  rather than zero, and no check that fails on either.

### The contract does not state what it enforces

- **Both passes were refused for exceeding a limit no schema mentions.**
  `MAX_LINE_CHARS = 300` bounds free text across several models, and
  **`maxLength` appears nowhere in the output of `schema --model`** — zero
  occurrences for `request-record` and zero for `research-plan`. The skill
  calls that output the contract ("`schema --model trip-request` is the
  contract"), and it omits the one constraint both independent passes violated
  on their first attempt: pass 1 on `open_questions[0]`, pass 2 on a
  candidate's `note`. A bound discoverable only by being refused is not a
  contract. **Lands:** the JSON Schema the models emit, so the limit travels
  with the field it binds.
- **A tool's own reported route length cannot be handed back to it.**
  `inspect-route` reports `distance_km: 64.65071032188085`. Rounding that to
  three decimals and passing it to `evaluate-day --to-km` produces the
  **byte-identical refusal in both passes**: "--to-km (64.651) is past the
  track length of 64.6507 km". Two agents hit it independently on first use,
  which makes it a trap rather than a mistake, and the skill's own example
  invites it by writing `--to-km <end>`. **Open:** whether `--to-km` clamps to
  the track length or the span default is simply used.

### Evidence the run does not hold

- **Two figures published in the report came from tool calls whose responses
  were never saved.** Because `match-stops` refused, the arrival times in the
  report — 11:04 at the fortress and 12:27 at the Bielawa shore — were
  obtained by re-running `evaluate-day` on the sub-spans km 0-19.576 and
  km 0-39.744 with the buffer zeroed. `evaluate-day` writes nothing, and those
  two calls were redirected nowhere. The event log records that each call
  happened and how many bytes came back; **it does not record the response.**
  So the run cannot show where two figures in the rider's report came from.
  Pass 1 has no such gap, because its arrivals came from `match-stops`'s saved
  `placement` block. **Lands:** the skill's §6, as the rule that a figure
  reaching the report comes from an artifact — and § *`match-stops` cannot
  place a day whose stops the rider stated* above, since the refusal is what
  forced the workaround.
- **Pass 2 overwrote its own schedule where pass 1 versioned it.** Pass 1's run
  holds `plans/day-1-schedule.json` *and* `plans/day-1-schedule-v2.json`. Pass
  2 holds one, because the skill names a fixed redirect path and the day was
  re-evaluated to that same name after a stop document changed: the first
  schedule is gone. Same class as the `propose-areas` overwrite below, and the
  same remedy. **Lands:** the skill's §6.
- **A closed run's artifact list is a claim nothing re-checks.** `plans/.err`,
  a stray stderr file, was removed after `close-run`, so the manifest lists 43
  artifacts of which 42 exist. **Open:** whether the list is worth verifying,
  or whether nothing should be removable from a closed run at all — the second
  is the stronger answer and needs no code.

### A worker's starting context

The owner's point 5: with more agents, each one's starting context has to be
smaller and better defined. Today it is neither. **Lands:**
docs/plan/slice-8a.md, assigned on 2026-11-06 with pass 1's § *What a
controlled brief has to answer* — the two are one question from two sides, and
a brief a tool emits is also a brief that can be small.

- **Merging already scales; naming does not.** `merge_worker_results` iterates
  every result in the run, joins topics to results by worker name, keys
  candidates on the OSM reference and reports `workers_without_topic`. It
  handles N today. Two things block N workers, both naming:
  `save-worker-result` derives a result's path from `result.worker`, and
  `research_topic_workers_not_distinct` refuses two topics sharing one, so N
  parallel topics need N distinct worker names; and only two agent definitions
  exist, each hard-coding its own ("Your `worker` name is `research-sights`").
  Splitting a topic by route span therefore needs new definition files, or a
  parameterised worker name.
- **The shared preamble is paid once per worker and most of it is not the
  worker's topic.** Each worker starts from its own definition plus the
  coordinator's freehand brief, and is then *instructed to read*
  docs/trip-planning/research-worker.md in full and the `WorkerResult`,
  `Candidate` and `Source` models from source. With two workers that is
  tolerable; with six it is the dominant cost and the dominant source of drift.
  **Open:** which part of the contract a worker must read and which the brief
  should carry as *fields*. The handover standing of each tag, the D-19 search
  boundary, the output path, the quota, and the untrusted regions of the quoted
  request are all enumerable, and pass 1's § *What a controlled brief has to
  answer* is this same question approached from the other side — a brief a tool
  emits is also a brief that can be small.
- **One thing to check that this pass could not:** whether project
  `CLAUDE.md`/`AGENTS.md` are injected into subagent context. If they are,
  every research worker starts loaded with *development* instructions, which is
  the one scope AGENTS.md § Scope explicitly separates from a planning worker's.

### Resolving a name the rider wrote

The owner's point 8: the report did match some places, but it could be easier.

- **The matching worked, by a route that only works by luck.** Three of the
  rider's five named places reached the plan carrying discovery's own names:
  Twierdza Srebrna Góra, Bardo, Świdnica. **None was matched by a tool.** The
  coordinator read `places/places.json` directly and recognised them. D-19
  forbids searching text the rider wrote, and the run stayed inside it because
  discovery had independently retrieved objects carrying those names, so what
  reached a search was OpenStreetMap's string and not his — the same reasoning
  pass 1 recorded for a rider *selecting* from a shortlist. That dodge works
  only where discovery happens to have matched. The fourth name, "lake in
  Bielawa", is where it failed; the fifth was a position rather than a name,
  and is still an open question in the plan.
- **§3 already owns this and it is unbuilt.** "Place the mandatory stops and
  locked decisions from §1 on the route in this pass... Match a named place
  against what this pass found and take its position from there. A name nothing
  matches stays unresolved." **Lands:** §3, as a local-only match of each
  `mandatory_stops` entry against the names discovery already holds, reporting
  an unresolved constraint by name when nothing matches. No text leaves the
  machine, so it is inside D-19 — and this is what "easier" means: a fuzzy
  match is cheap and reproducible, and the coordinator's eye is neither.

### The rider is still not in the loop

- **Up-front questions work; nothing after them does.** Three were asked before
  planning — the ride date, whether the 17:00 train was hard, whether 80 km was
  a ceiling — and all three changed the plan: the date became user-provided
  rather than A-11's assumption, no `max_day_duration_h` was recorded because
  the train is a preference, and 80 km became a hard limit. §1 from prose plus
  up-front questions is now twice demonstrated. But nothing was asked
  afterwards; the two forks that arose mid-run — which fortress visit, and
  whether to keep the Bielawa stop at all — became `open_questions` in the
  plan; and `close-run --status complete` was called with the rider having seen
  nothing. Pass 1's finding stands unchanged, and slice 7 is still where it
  lands.
- **The output's quality tracked how much the rider over-specified.** The
  owner's own attribution and the pass's headline. This plan is better than
  pass 1's largely because the request carried five stops with five durations,
  a stated average, a hard ceiling and a stated interest. A planner that is
  good when told everything and poor when told a little is inverted, because
  the work the project exists to do is the part the rider has *not* specified.
  **Open**, and it is the frame for pass 1's § *The plan opens as a
  recommendation and is specified by the rider* rather than a finding beside it.

### Smaller things

- **`propose-areas` overwrites its artifact per call.** The file is named by
  category alone (`plans/areas-attraction.json`), so running the 30-minute
  allowance after the 60-minute one silently replaced it and the run cannot
  show both. A parameter sweep is what the owner asked for and is already
  possible — `--core-factor` and `--look-min` are existing flags — but it has
  nowhere to land. Measured on this run's own bins: at `--core-factor 1.5` the
  fortress's km 19 becomes a core kilometre, the window extends while
  neighbours stay above background (km 18 at 0.0, km 20 at 0.72, both below),
  giving a km 19–20 window holding 15 candidates, which clears the 3 needed to
  fill 30 minutes. So a sweep would have offered the fortress approach as an
  area *as well as* a named place, which is the "offer both and let the rider
  choose" shape §6 asks for. **Lands:** the artifact's name, and the skill's
  §6, which says to run the tool once.
- **A request record needed a second version to clear a warning about content
  that was correct.** `request_provenance_names_no_value` fired because `title`
  and `track` were given provenance entries, and those are
  `HANDED_OVER_FIELDS` which need none. The message offers two explanations —
  "the value was lost on the way in, or the note belongs in `open_questions`" —
  and the actual answer is neither. The cost was one extra `save-request`
  version that reads like a rider correction and was not one. **Lands:** the
  message.

## What the two runs measure against each other

Both passes planned the same track, and **the discovery pass was
byte-identical**: the same seven Overpass statements (56, 304, 50, 88, 300,
285, 54), every one served from the local cache in both runs. The evidence base
was therefore the same and every difference below is downstream of it, which
makes this the one comparison between the two runs that is not confounded.

**Wall clock says nothing.** Pass 1 took 2 h 58 m 43 s and pass 2 took
21 m 44 s, but pass 1's figure is a single 160.2-minute gap between
`evaluate-day` and `match-stops` — a pause, not work. Excluding it, inter-call
idle was 18.5 minutes in pass 1 against 21.7 in pass 2. **Pass 2 was not
faster.** Tool compute was 2.5 s against 2.6 s: about 0.2% of either run is the
deterministic code the whole project is organised around.

**Pass 1 narrated and pass 2 computed.** 46 tool calls against 35 — but 25 of
pass 1's were `append-note`, 54% of its run, against 6 in pass 2. Excluding
notes it is **21 substantive calls against 29**. Pass 2 reached a near-identical
`notes.md` (11.2 KiB against 12.9) in a quarter of the calls and spent the
difference on the tools that calculate: `evaluate-day` 6 against 4,
`propose-areas` 3 against 1, `validate-plan` 3 against 1, and two versions each
of `assemble-day` and `save-plan` against one.

**Fewer calls, more bytes.** 466 KiB of response read in pass 2 against 401 KiB
in pass 1, on 24% fewer calls. The cause is identifiable: a decided stop's prose
`notes` is echoed back as `stop_additions[].placed_by`, so the long notes
written in pass 2 round-trip into every later response and grew the largest
`evaluate-day` reply to 19,188 B against pass 1's 8,466 B. Three
`propose-areas` calls then re-read about 35 KiB of near-identical `scored_bins`.
Pass 1's § *Reading a tool response requires reprocessing it* is this finding
without the figure.

**Where the two days differ, in what the artifacts hold.**

| | pass 1 | pass 2 |
|---|---|---|
| stops / stop minutes | 4 / 95 | 5 / 155 |
| stops carrying `placement` figures | 4 of 4 | **0 of 5** |
| stops carrying a measured `span` | 0 | **2** |
| plan versions / day versions | 1 / 2 | 2 / 2 |
| sources / assumptions / open questions / verification tasks | 14 / 7 / 6 / 9 | 16 / 9 / 5 / 8 |

The placement row is § *`match-stops` cannot place a day whose stops the rider
stated* with a number on it: pass 1 got reach cost, candidate weight and
hours-against-arrival on every stop, and pass 2 got them on none. The span row
is the converse — pass 2 took both dense areas and pass 1 took neither.

**Same sights quota, 2.3 times the yield.** Both spent 12 of 12; pass 1
returned 3 candidates with 7 sources against pass 2's 7 with 10. The plausible
cause is the brief, since pass 2's handed over `website`, `wikidata` and an
explicit operator path per candidate. On the services side pass 1 spent its
**entire** 5-retrieval quota for **zero** candidates while pass 2 spent 4 for 2
and deliberately left the fifth — and neither verified anything, which is
§ *The services topic researched three candidates and should have been given
more* measured twice.

## Scenarios this pass yields for the regression set

Continuing pass 1's numbering, for docs/plan/engineering.md § *Evaluation and
agent design*:

10. A day every one of whose stops the rider stated, with durations. Today
    `match-stops` refuses it and no stop carries a reach cost, a candidate
    weight, or an hours-against-arrival check.
11. A request naming a natural feature — a lake, a summit, a beach. Today
    discovery retrieves no such object and the stop has no established place,
    while a campsite beside it is the only thing that can be positioned.
12. The same request planned twice, once with a stated average back-solved into
    a flat speed and once degraded into one. Today both are wrong in opposite
    directions and only the second is silent.
13. A report publishing a per-stop timetable. Today per-stop arrivals exist
    nowhere in the run and must be re-derived one sub-span at a time with the
    buffer zeroed, and the one estimated by hand was wrong.
14. A `propose-areas` sweep over two or more `--core-factor` values on one run.
    Today the second call overwrites the first call's artifact.
15. A mandatory stop whose name discovery holds, beside one whose name it does
    not. Today both are resolved or not resolved by the coordinator's eye, and
    §3's own rule is unbuilt.
16. More than two research topics in one plan. Today merging handles it and
    worker naming does not.
17. A service topic whose day turns on one dependency with six mapped
    candidates. Today three were briefed, four retrievals bought nothing
    verified, and the dependency stayed open.
18. A caller passing a tool's own reported route length back to that tool.
    Today `inspect-route`'s `distance_km` rounded to three decimals is refused
    by `evaluate-day --to-km`, identically in both passes.
19. A caller writing a free-text field longer than 300 characters. Today the
    bound is enforced by a validator, absent from the published schema, and
    both passes were refused by it.
20. A figure published in a report whose tool response was never saved. Today
    the event log carries the call and its byte count and not the response.
21. A worker whose wall time or token spend is the binding cost. Today only
    `retrievals_spent` exists, and a worker can spend 400 seconds and 72,000
    tokens inside a 12-retrieval quota.

## What this pass did not test

The skill runs §1, §2, §3, §5, §6, §8 and §9 only, so §4 staging, §7's
whole-trip review and §10's corrections were not exercised, as in pass 1. No
multi-day request has been planned from prose. And the discovery pass was
served entirely from the local Overpass cache — all seven queries, answers
retrieved 2026-11-03 — so nothing in this run measures the network path.
