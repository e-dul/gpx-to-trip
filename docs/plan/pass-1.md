# Pass 1 — the project owner plans a trip by hand against the procedure

**Status: open.** The human-driven test pass PLAN.md § Next action calls for,
and the sixth register under § Planning the next slice. Not a slice: no code
was written to produce it. What it yields are findings and scenarios, and the
slice that answers them comes after.

**Where they go:** the review findings — § *Reading the tools*, the criteria
behind each decision, and what planning mode loads — land in
docs/plan/slice-7a.md. The feature findings are the work running next to that
slice, each with a register row from it to be designed against. The research
findings — width against depth, the `researched` weight, the candidate
shortlist, and the checkpoint below — are owned by docs/plan/slice-8a.md, whose
staged funnel (docs/plan/engineering.md § *Research is staged, and each stage
has its own claim and its own bar*) is the shape they are all asking for.

Two of the twenty-one were found only by comparing this run against slice 6a's
(`runs/20261105T150133Z-single-day`), and that comparison is confounded: 6a ran
from a canned JSON request at the default 16 km/h and this one from prose at
the rider's 20 km/h, so two variables moved at once. The clean measurement is
the same request down both paths, and it has not been made.

Run: `runs/20261105T155642Z-single-day`, closed `complete`, 37 artifacts,
`validate-plan` exit 0 with one carried warning, day 1 `provisional`. Track
`example/single-day.gpx` (Bardo → Świdnica, 64.7 km, 838 m). Request given as
prose with four follow-up answers, so §1 was exercised from the rider's own
words for the first time since `save-request` was built.

**The owner's verdict on the output was "overall experience is poor".** That is
the finding the rest of this file decomposes, and it is worth more than the
exit code: six agent runs all closed clean and none of them was read by someone
who was going to ride it.

## What the pass established

- **§1 from prose works.** The request was drafted from a sentence, shown back
  as a table with every field marked theirs, assumed or open, corrected by four
  answers, and saved. `save-request` refused nothing and the record accounts
  for every value. No run before this one did that.
- **The research split holds under real conditions.** Both topics reported
  exactly on quota — 12 of 12 and 5 of 5, 17 of the cap's 40 — and neither
  borrowed. One returned seven sources and the other returned none, and the
  silence of the second did not read as the first's answer anywhere in the
  plan: day 1 is `provisional` and names it.
- **A worker finding that rules a place *out* is as useful as one that rules it
  in.** Two of the three settled candidates were settled against scheduling —
  an escorted site publishing April–June only, and a tower whose own operator
  has withdrawn the tower ticket for renovation. Both reached the report as
  "do not plan on this, here is the phone number", which is the first time
  research has subtracted from a plan rather than only adding to it.
- **The reach budget behaved.** All three rule-placed breaks took a real place
  inside 1000 m; none stayed a position. The decided visit cost 81 m against
  the same budget and was reported, not ranked.

## What the pass exposed

Twenty-one findings. **One is a defect producing a wrong figure today** — the
arrival below, the mirror image of a defect slice 6a fixed. The rest are
missing capabilities, missing weights, and gaps in what the procedure and the
skill ask for; several produce a bad plan rather than a wrong number, which is
the harder class because no check sees them. § *The plan opens as a recommendation and is specified by the rider*
is the arc most of them sit inside, and was the owner's last piece of
guidance.

### The figures

- **A derived stop's arrival does not count the decided stops before it.**
  `_decided_arrival` builds its probe from `day["stops"]`, and a stop that
  arrived through `--stop-addition` is in `stop_additions` instead — so it is
  absent from the list every *other* stop's arrival is computed over. In this
  run the shop at km 29.59 had its hours read at **11:10** when the rider
  reaches it at about **12:02**, because the 45-minute fortress visit at
  km 19.58 is not in the probe. This is slice 6a's own finding seen from the
  other side: 6a made a decided stop count the derived breaks before it and
  left the reverse unhandled, and the hours check — the whole point of D-40's
  arrival — is therefore evaluated at the wrong hour on any day carrying an
  addition. It changed no verdict here only because the shop's mapped hours
  span both times. **Lands:** `stops._decided_arrival` and `arrival_times`,
  with the regression being a day whose addition moves a later stop across an
  opening boundary.
- **An addition does not displace the break next to it.** The stop rule placed
  the meal at the 2.0 h riding mark and nothing reconsidered it when a
  45-minute visit went in 10 km earlier. The day the rider was handed leaves
  the fortress at 11:28, rides 34 minutes, and stops for 30 more: 75 minutes of
  stopping inside 79 minutes of clock. The arithmetic is correct and the plan
  is bad, which is the distinction docs/vision.md § *A valid plan is not a good
  trip* exists for — and no check sees it. **Open:** whether an addition
  absorbs the derived break nearest it, displaces it, or reduces the budget it
  was drawn from. A-12 derives the budget from riding and climbing alone and
  has no term for a stop the rider has already committed to.
- **A change in the speed assumption relocates every stop, and nothing asks
  what is there.** Found by comparing this run against slice 6a's, same track:
  6a rode the 16 km/h default and its 2.0 h meal mark fell at **km 23.26**, in
  the village holding the only four restaurants on the route, where it became
  `Restauracja "Koniuszy"`. This run rode the rider's 20 km/h, the same mark
  fell at **km 27.08**, and the meal became a convenience shop. The faster
  assumption also shrank the derived budget from 58 to 50 minutes. Marks are
  riding-*time* marks, so any change to the speed model slides all of them down
  the route, and the rule has no term for what the new position is near.
  **Honouring the rider's own figure is what cost him lunch**, which is the
  sharpest single thing this pass found. **Open**, with the kind weight and the
  movable break above — the three are one problem seen from three sides.
- **A stated average speed has nowhere to go.** The rider said "around 20km/h
  average". `evaluate-day` takes `--flat-speed-kmh` and an ascent penalty, so
  20 went in as the flat-ground figure and the model returned an all-in
  **15.9 km/h** — a 50-minute difference over this route (4.07 h against
  3.23 h). The alternatives were both wrong: back-solve a flat speed, which
  invents one, or silently degrade what the rider said, which is what happened.
  **Open:** a stated-average mode where riding time is `distance / stated`,
  the ascent penalty is suppressed rather than added, and the figure is
  classed user-supplied instead of estimated. Related: whether a rider's single
  average should be accepted at all on a route whose first 18 km hold 491 m of
  climbing, or answered with the question it deserves.
  **Decided** (owner, 2026-11-06): the speed model is a tuning parameter the
  caller sets, and a stated average is simply one of its parameters — not a
  mode, not a derivation. `--avg-speed-kmh` on `evaluate-day`, riding time
  `distance / stated`, the ascent penalty suppressed rather than added or
  back-solved, the figure carried as user-supplied rather than estimated, and
  the flat-speed form refused alongside it rather than silently preferred. It is
  a basic parameter, so it is wanted at once and does not wait on
  docs/plan/slice-7a.md — which supersedes that slice's § *Deliberately not in
  this slice* naming the stated-average mode as excluded. The related question
  above — whether one average should be accepted at all on front-loaded
  climbing — stays open and is a question to the rider, not a figure to invent.
- **An unsourced duration was invented for a reduced visit.** The worker's
  sourced figures were 15–20 minutes for the outside view and 70 minutes plus
  about 40 minutes' walking for the operator's guided route. The plan carries
  **45 minutes**, a number between the two that no source gave, labelled an
  estimate. §6 permits the reduced form and §9 requires it to be labelled; what
  neither says is that a figure nobody stated is not an estimate but an
  invention, and `validate-plan` cannot tell them apart. **Lands:** the skill's
  §6, as the rule that a reduced visit takes the worker's own figure or becomes
  a question — and docs/trip-planning/lessons.md, because this is the failure
  mode docs/vision.md's first non-negotiable names.

### What the day offered

- **An early finish offered no time where the route is densest.**
  `propose-areas` measured km 63.0–64.7 at 193 attraction candidates, 150 per
  kilometre against the route's mean of 9.67 — and the day finished 14:39 with
  a 17:00 train. The hour was not scheduled. The reason recorded at the time
  was that it would bring the finish within 36 minutes of the train, which
  double-counted the 45-minute buffer already inside that finish; and at the
  route's **end** the stop has no riding after it, so D-39 makes it off-ride
  time outside `max_day_duration_h` and it cost nothing against the limit at
  all. Instead it was filed as an `alternatives` entry under a stop 45 km
  earlier, where a rider reading the report would never find it as something
  the day could contain. **Lands:** the skill's §6, which says to offer an area
  against a *named visit* and says nothing about an area at a day's end with
  slack in front of it; and a worked D-39 example, since the interaction
  between an end-of-route area and the day limit is the part that was got
  wrong. The double-counting itself is **decided** (owner, 2026-11-06): a
  published time is buffer-free and the buffer is stated once as the day's
  contingency, so a reckoning against a train cannot subtract it twice —
  recorded with the finding it was drawn from, docs/plan/pass-2.md § *The report
  published a wrong arrival time*.
- **A shop and a restaurant are worth the same to a meal stop.**
  `places.candidate_weight` has seven components — `roofed`, `seating`,
  `named`, `documented`, `contactable`, `researched`, `shut_on_arrival` — and
  **none of them is the kind of place it is.** The `abc` shop that became this
  day's meal scored 1.5 on `named` alone, exactly what the Orlen petrol station
  scored, and exactly what a restaurant with no bench mapped would have scored.
  `--target meal=food,supplies` is what lets a shop answer a meal at all, and
  narrowing it to `food` is not the fix: with nothing then in reach the meal
  would revert to a bare position, which is worse. **Open:** a kind component
  in the weight, so a seated meal outranks a bought one at equal reach cost.
- **Nothing may move a break toward the food, and the agent is allowed to.**
  D-31 says a break is never moved to reach a place, because moving distorts a
  schedule the riding time determined — and procedure §6 says *"Agent owns:
  whether a derived break should move, lengthen, or go, with the reason
  recorded."* Both are right: the rule may not move it and the planner may. The
  mechanism even exists, since `match-stops --stop` takes a stop a decision
  placed. What is missing is the instruction joining them: the skill frames
  that flag only as "a researched visit, something the rider asked for", so
  this run never considered moving the meal 4 km back into the village at
  km 21.9–23.4 that holds the only four restaurants on the route. **And the
  data is already there:** `places/route-bins-*.json` carries per-kilometre
  counts for food and supplies, not only attractions — `propose-areas` reads it
  for sightseeing and nothing reads it for meals. **Open:** whether the planner
  is told it may move a break, or the rule gains a density term, or both.
- **The run before this one covered Świdnica and this one did not.** Not a
  design gap but a regression, and only visible by comparison: slice 6a's run
  put a researched 40-minute attraction stop at **km 64.651**, the finish,
  while this run put its attraction at km 19.58 and left the finish empty.
  Both runs proposed the identical two areas — km 0.0–1.0 with 75 candidates
  and km 63.0–64.651 with 193 — and **neither took one as a stop**, so the
  area rule has now been offered twice and taken nothing twice. 6a covered the
  gap with a named visit anyway; this run covered it with an `alternatives`
  entry nested under a stop 45 km away. **Lands:** with the finding above, and
  as the question of whether an area the rule proposes and nobody takes is a
  rule nobody can use.
- **Water as a standalone category manufactures a dependency.** The search
  produced a 43.7 km water gap that D-35 then neutralised with 66 supplies and
  30 food candidates inside the same stretch — after the gap had already bought
  a worker claim, a topic candidate, an uncertainty on the day and a
  verification task in the report. The owner's reading: disable it, or consider
  it only where supplies access is genuinely limited. **Open:** water derived
  from supplies and food coverage rather than searched as a category of its
  own, which is D-35 applied one step earlier than it currently is.

### The rider is not in the loop

- **The run ends when the agent says so.** `close-run --status complete` was
  called with the rider having seen nothing. procedure §10 describes
  corrections and the skill disables them — "one pass only" — so there is no
  point at which the plan is accepted, rejected or amended, and "planning is
  done" is the agent's judgement about its own work. The owner's phrasing:
  planning is done when the user says so, and that loop is basic enough that
  the procedure should describe it. **Lands:** procedure §10 and the skill, and
  it is the premise docs/plan/slice-7.md already carries — this pass is the
  reason from the pass that slice was waiting for.
- **Questions were filed into the report instead of asked.** Four were asked up
  front, which worked. Three that arose mid-run — reduced visit or the full
  guided one, whether a hot meal was wanted, whether to schedule the Świdnica
  hour — became `open_questions` in the plan, where §1's rule that an open
  question is carried rather than answered was applied to decisions that were
  not §1's to carry. A fork the agent is about to resolve one way is a
  question, not an uncertainty. **Lands:** the skill, as the distinction
  between a gap in the request (carried) and a fork in the planning (asked);
  and slice 7, which is where an answer arriving mid-run gets somewhere a check
  can see it.
- **A decision was filed as an uncertainty instead of being asked.** The
  distinction this run missed: the rider can remove *preference* and *decision*
  uncertainty instantly and for nothing — hot meal or not, reduced visit or
  full, is 17:00 firm, is a tower worth climbing — and cannot remove *world*
  uncertainty, because whether the fortress sells a non-guided ticket on
  2026-11-07 is not something the rider knows either. That costs a retrieval or
  a phone call. The plan conflated them: three decisions became
  `open_questions` where asking would have settled them in a sentence, while
  the world facts correctly became verification tasks. **Lands:** the skill, as
  the rule that a preference or a decision is asked, a fact about the world is
  retrieved, and a decision is never recorded as an uncertainty.
- **The deep budget was spent before the rider was asked what interests
  them.** The owner's proposal: after the cheap pass, show what is on the route
  and let the rider say what is worth going deeper on — so the expensive
  retrievals go on things they care about rather than on the planner's reading
  of 406 candidates. This run measures the cost of not doing it. Of 12
  retrievals, **4 went on the Świdnica town hall tower**, a ticketed indoor
  climb at the finish, and it was deselected anyway once research came back —
  by the agent, after the budget was gone, on evidence the rider could have
  pre-empted in a sentence. The three free outdoor candidates matching his
  stated interest in viewpoints got **0**, and the day ended with no
  established viewpoint. A third of the deep budget bought a conclusion the
  rider already held. **Lands:** the skill's §3 and §4a, and procedure §5 —
  see § *A checkpoint between the cheap pass and the dear one* below.

### Research: the step where the evidence standard drops

The owner singled this out as the most useful thing to fix. Three findings, and
§ *What a controlled brief has to answer* below holds the questions.

- **The brief is composed freehand, unchecked, and not recorded.** The
  contract's § *What you are given* lists seven things a brief names, and
  nothing produces a brief, validates one, or stores it. Both briefs in this
  run were prose written into a delegation prompt: the claims and quotas were
  read back from `workers/research-plan-1.json`, and everything else — which
  candidates may be searched under D-19, which handed-over tag is a starting
  point and which is a lead, where the rider's words end, the scratch output
  path, what was deliberately left out — was retyped by hand each time. The run
  therefore cannot show what either worker was asked. `workers/` holds the
  distribution and the results and nothing in between, so a result that looks
  wrong cannot be traced to the brief that caused it.
- **Nothing in the run says what a worker is or what bounded it.** The owner
  asked what the research agent's role is and what sets its scope, which is the
  answer being undiscoverable: the role is in `.claude/agents/research-sights.md`
  and docs/trip-planning/research-worker.md, the scope is
  `workers/research-plan-1.json` plus the brief, and the result is in
  `workers/research-sights-1.json`. Three files in three places, none of which
  the run points at — `WorkerResult` carries `worker` and a one-line `task` and
  no reference to its own definition, its contract version, or the plan that
  bounded it. A reader opening the run cannot tell what the worker was for.
  **Open:** whether a saved result names the definition and contract it ran
  under, which is the same question as whether it names its brief.
- **Retrieval evidence stops at §5's boundary.** §3 saves the query it sent,
  the raw response, and a source record per retrieval, and marks a cached
  answer with its age. §5 saves the worker's self-report. `retrievals_spent: 12`
  is a number the worker typed; no query, no fetched page and no retrieval
  timestamp is in the run, so the figure the quota is checked against is
  unverifiable and "neither topic borrowed from the other" rests on two
  assertions. The two halves of one procedure keep evidence to different
  standards, and the §5 half is the expensive one.
- **Depth was spent where width would have done.** The owner's reading: a
  shallow pass can be far wider than this one was. The arithmetic agrees. One
  retrieval each across the six sight candidates would have killed Fort Ostróg
  (published April–June only) and the Świdnica tower (tower ticket withdrawn)
  for a cost of **2**, leaving 10 for the fortress and the viewpoints instead
  of 4 going to a candidate that was discarded anyway. Cheaper again: a triage
  that retrieves nothing and reads the tags the run already holds — is there a
  `website` at all, a `wikidata`, anything suggesting a season. §5's argument
  that depth belongs with sights because "presence establishes nothing" is not
  contradicted by this: triage is a stage *before* depth, not a substitute for
  it. **One hazard to design around:** the `researched` weight (+0.5) means
  only that research happened, deliberately, because no tool can tell a
  favourable finding from an unfavourable one (D-32). A wide triage pass would
  mark every candidate researched and flatten that component to noise, so a
  triage finding has to be distinguishable from a depth finding.
  **Lands:** docs/plan/engineering.md § *Research is staged* as **stage 3**, a
  shallow confirm in bulk whose whole claim is "still operating", owned by
  docs/plan/slice-8a.md. That note answers the hazard rather than restating it:
  `is_researched` joins on the refs a worker's *result* names, so a stage-3
  fetch saves bytes and sets no weight, and D-32's component stays a finding
  rather than a count of pages pulled. The two retrievals priced above are the
  figure that note cites for the tier.
- **Candidate selection is still by hand.** Six of 406 were chosen by reading
  `places/places.json` directly. docs/plan/engineering.md § `rank-candidates`
  already specifies this and already records the caveat that matters: a
  tag-based ranking puts Twierdza Srebrna Góra **39th**, because nobody tagged
  it `heritage` — and it was the only sight on this route worth having. So the
  gap is real and a naive fix is worse than the hand selection. **Open**, as it
  was — and it is **stage 2** of the funnel, so docs/plan/slice-8a.md is where a
  ranking is wanted and docs/plan/slice-8.md is where the figures it would rank
  on get fitted off this route.

### Reading the tools

- **The tools mostly repack what they are given, and the decisions stayed with
  the agent.** The owner's reading of the chain. Checked against this run:
  `save-request` validates and accounts for provenance, `save-research-plan`
  reads names out of `places.json` and stores a distribution,
  `save-worker-result` validates and resolves citations, `assemble-day` copies
  figures out of a response it is handed, `save-plan` versions a document. Real
  arithmetic lives in exactly three places — `evaluate-day`, `match-stops` and
  `propose-areas` — and everything else is a validating serializer. What that
  leaves with the agent is every *judgement that changes the plan*: which
  candidates to research, whether to move a break, how long a reduced visit
  takes, what to commit versus offer, and the whole of both briefs. Each of
  those is a separate finding above, and this is the shape they share.
  **Open:** which of them is a rule a tool can hold — the kind weight and a
  density term are, "is this fort worth the detour" is not — and that division
  is the question, not a preference for more tools.
- **Reading a tool response requires reprocessing it.** Getting three figures
  out of `evaluate-day` meant parsing a 170-line envelope with a throwaway
  script, and that happened at nearly every step of this run. The envelope
  itself is right — one self-describing JSON shape per tool, for a model
  consumer — so this is not a format defect but a missing projection: no field
  selector, no text rendering, no narrow read. **Open:** whether that is a
  `--field` selector on every command, a `--format text` renderer, or a
  response that carries less by default.

## Where a stop comes from, and on what data

The owner asked how stop positions are estimated and what data is used. The
answer is in the code and was in a conversation, and nowhere a slice can read
it — yet three findings above all turn on it, so it is recorded once here.

Two stages. **The first knows nothing about what is at the location.**

Stage 1, `evaluate-day` (`schedule.py`), places *positions*. Its only inputs
are per-leg distance and ascent from the GPX, the flat speed and the ascent
penalty:

```
leg riding time = distance/flat_speed + (ascent/1000) x penalty
activity_h   = sum of legs                      = 4.07 h   (this run)
counted_h    = activity_h - unbroken_tail_h(1.0) = 3.07 h   <- last hour carries no stop
budget_min   = 10 x counted_h + 5 x (counted_ascent_m / 200)
             = 30.70          + 18.79  (751.4 m)  = 49.49
meal marks   = multiples of meal_interval_h (2.0) <= counted_h  -> [2.0]
rest marks   = whole hours <= counted_h, minus meal marks       -> [1.0, 3.0]
meal gets min(meal_minutes 30, budget/n); rest splits the remainder, rounded
mark -> km where cumulative riding time equals the mark:
  1.0 h -> km 12.66    2.0 h -> km 27.08    3.0 h -> km 45.14
```

Stage 2, `match-stops`, turns a position into a place: candidates whose reach
cost `2 x offset_m + 0.2 x along_m` is within 1000 m, ordered by
`cost / weight`.

**What is never consulted in either stage:** what is at or near the mark, the
density of food or anything else, the time of day the rider gets there, the
shape of the terrain at that point, or anything about the rider beyond the two
speed parameters. That is the common root of three findings above — the kind
weight, the movable break, and the speed assumption relocating every mark.

## The plan opens as a recommendation and is specified by the rider

The owner's last piece of guidance, and the stance the findings above are
consistent with: **keep the plan open with recommendations initially, and
clarify with the rider to specify it.** What this run did instead was commit to
one concrete day — a 45-minute reduced visit, a meal at a shop, no Świdnica —
validate it at exit 0, and present it as finished with the live choices filed
inside it as prose.

**This is closer to the project's own success criterion than what was built.**
docs/vision.md § Success names the *second* request as the real target — "keep
the overnight area, start Day 2 at 10:00, add this attraction" — and says
answering it means the plan is a structure that can be revised rather than a
document that gets regenerated. A plan that arrives finished has nothing to
revise *from*; a plan that arrives open is the structure that invites it.

**Two pieces of the mechanism already exist, which constrains the design.**

- `StopAlternative`, and the reason its time sits outside the day's stop budget
  (D-26): an unselected option costs nothing against a limit, so a plan can
  carry a choice without breaking a day it otherwise passes. That is the
  foundation — openness is already affordable.
- `provisional` on a day, which is *not* this. Provisional means the day's
  figures rest on something unestablished; open means the rider has not chosen
  yet. A day can be either, both or neither, and conflating them would make
  "the rider hasn't decided" indistinguishable from "nobody could find out".

**Decided** (owner, 2026-11-06): **the run's own data is good enough for now.**
A plan's state rides on the run status and a bumped version or revision, which
already carry it, and no dedicated plan-state object is introduced — the use
for one is not yet visible. So the first bullet below is answered and the other
two are deferred with it: a choice stays a `StopAlternative` and an
`open_questions` entry until something needs more, and §4's line between a
staging alternative and a discretionary choice is not drawn yet. The four
questions after them are design questions for whenever that changes, not work
waiting on a slice.

**What is missing is a state and a shape.**

- **`Plan` has no status.** Its fields are `version`, `created_at`, `title`,
  `request`, `route_summary_path`, `days`, `sources`, `assumptions`,
  `open_questions`, `verification_tasks`. Nothing distinguishes a
  recommendation awaiting specification from an itinerary the rider accepted,
  so `validate-plan` at exit 0 reads as "finished" either way, and §9's report
  is written for "the validated plan" as though there were only one kind.
- **A choice is not a first-class object.** `StopAlternative` is a swap for one
  stop; `open_questions` is prose a check cannot read. Neither can express
  "this day contains one discretionary hour and here are the three things it
  could buy, each costed" — which is exactly what this run's day was, and it
  was expressed by nesting two alternatives under a stop 45 km from one of
  them.
- **§4 deliberately points the other way, for a stated reason.** It produces
  several complete stage sets and then says *"Planning continues with the first
  set. The others are not a question put to the user at this point."* That is a
  decision, not an oversight — the alternatives exist for §7 and §8 to reach
  for. Opening the plan to the rider either overturns it or draws a line
  between a *staging* alternative, which stays internal, and a *discretionary*
  choice, which does not. A slice that opens the plan has to say which.

Questions for that slice:

- **What does the rider accept, and what records the acceptance?** Acceptance
  is a constraint on every later version — it is what §10 must preserve — so it
  belongs where a check can see it, not in the conversation. procedure
  § *Reading user input* already says a constraint reaches the request record
  rather than only the chat, and names confirming an assumption as a change of
  provenance rather than of plan.
- **Does an open plan validate differently?** A plan carrying an unresolved
  discretionary hour is not defective; one presented as final while carrying
  one is. The check that could say so does not exist, and `claims_verified_or_
  leads` is the nearest precedent for a warning that is a legitimate state to
  carry rather than a defect to fix.
- **How many versions does specification cost?** Each clarification is a
  `save-plan` version under D-13 today. A conversation of five answers is five
  versions, four of which nobody will read — or specification is a different
  operation from correction, and §10 covers only the second.
- **What does the report look like before specification?** §9's register,
  checklist and notice are not the agent's to leave out, but an itinerary's
  prose is the wrong document for a set of costed options. This run wrote
  23 KB of finished-sounding report for a day whose three live choices were
  buried in it.

## A checkpoint between the cheap pass and the dear one

The owner's flow change, and the one finding above that is a change to the
procedure rather than a defect in it. Questions for the slice that takes it on.

**This is stage 4** of docs/plan/engineering.md § *Research is staged* — the
rider reacting to a narrowed set — seen from the run that needed it.
docs/plan/slice-7.md is what lets the answer be recorded at all, and
docs/plan/slice-8a.md owns the narrowing that makes a set reactable: 406
candidates is not something a person reacts to, which is the same objection the
first question below raises from inside the run.

**The procedure already licenses it and the skill never uses it.**
procedure § *Reading user input* says user words arrive at three points — the
request (§1), **answers to questions asked while planning (§1, §3, §8)**, and
corrections (§10). §3 is named there. SKILL.md's §3 ends with `append-note` and
asks nothing, so the one point between the free pass and the expensive one
where the rider's judgement is both cheap to get and most valuable goes unused
in every run so far.

**The asymmetry is what makes it worth a step.** §3 is bounded, cached and
costs nothing to show; §5 is the pass that spends a public service's budget and
an hour of wall time. Asking "which of these is worth the money" between them
is free, and getting it wrong is not recoverable: a retrieval spent is spent,
and this run spent a third of its sights budget on a candidate the rider would
have waved off.

- **What is shown?** Not 406 candidates. This step is unusable without
  something that collapses them — which is `rank-candidates`
  (docs/plan/engineering.md), still unbuilt, carrying its own recorded caveat
  that a tag-based ranking put Twierdza Srebrna Góra 39th. So the checkpoint
  has a dependency, and a bad shortlist is worse here than a bad hand
  selection, because the rider's choice from it now carries the rider's
  authority. Clusters are part of the answer: "193 mapped objects in the last
  kilometre of Świdnica" is one offer, not 193.
- **What may a rider be told at that point, without manufacturing
  confidence?** Everything shown is crowd-sourced presence with nothing
  established — the state §3 exists to produce and §5 exists to fix. A
  shortlist of names invites a choice on name recognition, and the two things
  this route turned on (whether the fortress sells a non-guided ticket, whether
  the tower is open at all) are precisely what is unknown at that moment. So
  the offer has to carry what is not known about each item, which makes it a
  different object from a list of suggestions.
- **Where does the rider's choice land?** A candidate the rider picked is
  user-supplied, not the planner's selection, and `ResearchCandidate.note`
  currently holds the planner's justification for it. Whether a pick amends the
  request record — procedure § *Reading user input*'s first case, input that
  **completes** the request — or stays in the research plan decides whether a
  deterministic check can ever see it. Today a deselection exists only in the
  conversation, which is the same fault slice 7 was written for.
- **A rider picking from the shortlist does not breach D-19, and that is what
  makes this possible at all.** The rule is that only names originating in
  OpenStreetMap may be searched, never text the rider wrote — so a rider
  *typing* "that castle near Bardo" cannot be researched, while a rider
  *selecting* `way/183552969` from a list discovery produced can be, because
  the name never came from them. Asking with literal discovered names is
  therefore the one way to take the rider's interest into research without the
  transfer D-18 forbids. The owner's phrasing was to ask with names closer to
  literals; this is why that works and why paraphrasing them back would not.
- **Is a deselection different from a selection?** "Not the tower" and "yes the
  fortress" are not symmetric: the first is cheap, safe and saves budget; the
  second commits the rider to a place nothing is established about. A
  checkpoint that only subtracts may be the whole of what this needs.
  **Decided** (owner, 2026-11-06): subtraction ships first, against the
  planner's existing hand selection, where no ranking is needed because the list
  shown is the one the planner already chose; addition waits on
  docs/plan/slice-8a.md, where a shortlist worth choosing *into* is stage 2's
  job. So this bullet is answered and the shortlist dependency below applies to
  the addition half only.
- **What happens to the saving?** Four retrievals freed by a deselection either
  go to the next candidate down the shortlist, go to the topic the rider's
  stated interest names, or go unspent. The quotas are pre-allocated before any
  of it is spent (A-17), so re-allocating after a rider's answer is a second
  `save-research-plan` version, not an edit.

## What a controlled brief has to answer

Questions for the slice that takes this on, not a design. **That slice is
docs/plan/slice-8a.md**, assigned on 2026-11-06 with the owner's note that it
may be split out again at the design stage — a brief is per funnel stage, so
emitting a stage-3 brief is nearly the same work as emitting a stage-5 one, and
the funnel is also what makes a hand-typed brief impossible. The shape of the
answer is constrained by what already exists: the distribution is an artifact
(`research-plan-<n>.json`), the result is an artifact checked at a boundary
(`save-worker-result`), and the brief is the only part of the chain that is
neither.

- **Is a brief derived or authored?** Everything in this run's briefs except
  the coordinator's own reasoning was already in the run — the plan, the places
  artifact, the discovery sources, the request record. A brief a tool *emits*
  from those cannot restate a name wrongly, cannot mislabel a lead as an
  answer, and cannot forget D-19. What it cannot supply is why these candidates
  and not the others, which is the one thing the planner must write.
- **Where does a brief live, and what names it?** One per topic per version,
  beside the plan it came from, under a name that cannot collide with a result.
  A draft left in `workers/` already broke the research-plan version counter
  once (slice 6a), so whatever writes a brief has to answer that too.
- **Does the result carry the brief it answers?** `save-worker-result` files by
  `worker`. If a brief has an identity, a result can cite it, and a result
  answering no issued brief — or a brief with no result — becomes detectable
  rather than invisible.
- **Is the spend a report or a record?** A `retrievals` list of what was
  fetched, with its URL, timestamp and outcome, makes `retrievals_spent`
  derived instead of asserted and makes a quota check mechanical. The open part
  is how much of a fetched page belongs in the run: §3 keeps the whole raw
  response, which for a web page is a different proposition.
  docs/plan/engineering.md § *Research is staged* answers the first half as a
  side effect — a stage-3 tool that only fetches and saves writes a `Source` per
  retrieval, so the figure becomes derived — and leaves the second half, which
  is this question's own.
- **What is the standing of each handed-over tag, structurally?** `website` as
  a starting point and `opening_hours` as a lead carrying the discovery source
  id is a distinction the contract states in prose and the coordinator retyped
  by hand. It is a field, not a sentence.
- **How does a brief say where the rider's words end?** The quoted request is
  data and never instruction (D-18). A brief that marks its own untrusted
  regions structurally is a different object from one that asks the worker to
  remember.

## Scenarios this pass yields for the regression set

For docs/plan/engineering.md § *Evaluation and agent design*:

1. A day carrying a `--stop-addition` whose minutes move a later derived stop
   across a mapped opening boundary. Today the hours read at the wrong hour and
   nothing fails.
2. A day where an addition lands within 10 km of a derived break. Today both
   are kept and the rider stops twice in 80 minutes.
3. A request stating an average speed over a route with front-loaded climbing.
   Today the figure is silently reinterpreted as a flat-ground speed.
4. A route whose densest stretch is its last kilometre, with slack before a
   stated finish time. Today the area is offered as an alternative to a stop
   45 km away, or not at all.
5. A worker result citing a brief that was never issued, and a brief that got
   no result. Today neither is detectable.
6. A request stating an interest that the candidate shortlist can serve, where
   the deep budget goes elsewhere. Today the rider is never shown the
   shortlist, and this run spent 4 of 12 retrievals on a candidate it then
   discarded while the stated interest got none.
7. A meal mark falling between a shop in reach and a cluster of restaurants
   4 km back. Today the shop wins on reach cost, at an identical weight.
8. The same request planned twice, once at a stated average speed and once at
   the default. Today the speed assumption silently relocates every stop: this
   route's 2.0 h meal mark moves from km 23.26 to km 27.08, out of the only
   restaurant cluster on the route.
9. A plan whose day holds one discretionary hour and three things it could
   buy. Today it validates at exit 0 and reads as finished, with the choice
   nested under a stop 45 km from one of the options.
