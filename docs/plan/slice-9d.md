# Slice 9d — the open findings of slice 8e and its closing runs

**Status: not started, not designed** (owner, 2026-11-23). Renamed from
slice-8xx.md, the holding file for findings with no slice. Its entries are the
ones the triage of 2026-11-23 left here: local fixes, and rules to design
before they are built. An entry says what goes wrong, a case, what it costs,
the fix's size and its home. Its place in the sequence is not decided.

**Order** (owner, 2026-11-27): the local fixes first, as one batch under the
regression (1, 2, 3, 11, 12, 19, 20, 21, 22, 24, 26, 30); then the rules,
each a sentence and a sweep before the owner decides (4, 13, 17, 18, 27, 31,
32, 33, 34).

Entries keep their numbers, since they are cited; 16 and 25, inputs to slice
8e's close, were dropped when it closed; 29 moved to slice 9e, 28 to slice
9b and 14 to slice 11 (owner, 2026-11-27). Moved out the same day
(owner), each under its slice's § *From slice 8e's closing runs*, by its
title: 6 and 8 to slice-9.md; 7, 9, 15 and 23 to slice-9b.md; 5 and 10 to
slice-9c.md.

## From slice 8e

### 1. A soft finish over an unknown buffer passes as met

- **What happens.** A plan's buffer can be unknown. Since 8e, `validate-plan`
  reports a hard time limit against it as unverifiable
  (`max_day_duration_unverifiable`, `src/gpx_to_trip/validate.py`); a preferred
  finish (`limits.preferred_finish_time`) is still compared as if the buffer
  were zero.
- **Case.** The rider prefers to be done by 16:00 and the plan ends at 15:55
  before any buffer: the preference reads as met, though a 15-min buffer
  breaks it.
- **Cost.** The report tells the rider a preference holds when it is unknown.
  Nothing is refused: a preferred limit only warns (D-03).
- **Fix.** Local: a soft time limit over an unknown buffer gets the same
  unverifiable outcome, at warning severity (D-04).
- **Proposed home.** This slice: a local fix, under test.

### 2. The stretch view counts a failed category as unserved

- **What happens.** `query-places`' stretch view (`StretchView`,
  `src/gpx_to_trip/discovery.py`) rolls the route bins into served and
  unserved stretches, and `longest_without` reports the longest gap. A
  category the pass never searched is left out and named (`not_searched`,
  D-84); a category whose query failed is counted as having no places,
  beside the `unknown` the same response reports for it.
- **Case.** On route 2 (`20261121T184954Z-single-day-alt`) `food` answered
  empty and then 504. Failed, it reads as no food along the whole route, and
  `stretch_longer_than_resupply_every` can fire on it.
- **Cost.** The agent sees "40 km with no shop" where the truth is "shops not
  found", and may add a resupply stop or warn the rider of a gap that is not
  there.
- **Fix.** Local: a failed category is left out of the counts and named, as
  a not-searched one is.
- **Proposed home.** This slice: a local fix, under test.

### 3. `--field` hides why a call was refused

- **What happens.** `--field PATH` projects a response onto the fields asked
  for. A refused call carries no data, so `src/gpx_to_trip/cli/app.py`
  replaces the whole response with a new `field_unknown` error, and the
  original code is lost. It predates 8e.
- **Case.** `query-ranking --field ...` on a closed run returns "check the
  field path" instead of `run_closed`.
- **Cost.** The agent retries with other paths instead of stopping, each a
  wasted call.
- **Fix.** Local: a refused call with no data is returned unprojected, or
  keeps its issues beside the `field_unknown` note.
- **Proposed home.** This slice: a local fix, under test.

### 4. A stop's hours are read before the earlier detours

- **What happens.** `arrival_times` (`src/gpx_to_trip/stops.py`) times each
  stop from the riding start, the riding hours before it and the earlier
  breaks and visits. It leaves out the detours to earlier off-route stops
  (`detour_min`), which D-86 accepts as "a few minutes earlier".
- **Case.** In run 2 the Żabka near the end was read at 14:47 for an arrival
  of 14:58, 11 min on. Against a 15:00 closing that reads as 13 min to spare
  where 2 are left.
- **Cost.** Only near a closing time, which is the case the hours check
  exists for.
- **Fix.** A rule change, not a local fix: slice 8e's task 1 made the limit
  recheck count the stops' detours, and counting them in the arrivals too is
  one rule for the day's spent time. It reopens D-86's accepted
  approximation, so a sweep over detours and closing times comes first and
  the owner decides.
- **Proposed home.** This slice, as a rule designed before it is built: the rule in a sentence and a sweep over its inputs first (AGENTS.md § Working approach).

## From slice 8e's closing run

The run is `20261123T200022Z-single-day-alt` (package 0.31.0, route 2, session
`339e6fde`): one day, request v1 to v5 (v2 the §4.1 answers, v3 the reply
after research, v4 the long detours dropped, v5 one §10 correction), research
plan v1 on request v2, plans v1 and v2 each 21 of 22 checks, closed `complete`
on v2 after «accepted, thanks», its dialogue inside and no `-results/`
beside it. Owner's verdict: the interactive session, the dusk hint and the
end-of-route supply stop were good; the stops' kinds were not (slice 9b, *A grave or a stone cross weighs as a
palace*).

### 11. One unread rule makes a shop's mapped hours unknown

- **What happens.** `hours.evaluate` (`src/gpx_to_trip/hours.py`) returns
  `unknown` for a whole `opening_hours` value with any rule it does not read.
- **Case.** Auchan at the route's end, `Mo-Sa 08:00-22:00; Su 09:00-21:00;
  PH off`: unknown at Fri 15:27. Without `PH off`, `open`.
- **Cost.** A common chain tag loses a verdict it holds for every day but a
  holiday; the stop reads `hours: unknown`.
- **Fix.** Local: `PH` rules are unknown on a public holiday alone; a day the
  code cannot place as a holiday or not stays unknown (D-04).
- **Proposed home.** This slice: a local fix, under test.

### 12. The ranking keeps a declined place

- **What happens.** `rank-candidates` does not read
  `preferences.declined_places`; `save-research-plan` refuses a plan carrying
  one.
- **Case.** Ranking v2, built on request v2 which declines Grób, still lists
  it at rank 3 in the response's top.
- **Cost.** A slot the agent must skip by hand, and a departure note the
  ranking's order then asks for.
- **Seen earlier** (route 2, `20261120T075846Z-single-day-alt`, and slice 8c's
  run 1, X-08): three sights declined at §4.1 were ranked 4, 6 and 7 again;
  `save-research-plan` took the next nine, and `research_departure_unexplained`
  fired on ranks 11 and 12, taken only because the declined three were
  skipped. A re-rank after a decline should cut them, not repeat the fetch.
- **Fix.** Local: a declined place is cut, counted under its own reason, and
  the departure check counts from the ranking without it.
- **Proposed home.** This slice: a local fix, under test.

### 13. Two meals on a five-hour day

- **What happens.** A-12's `meal_interval_h` 2.0 owes a meal every two hours
  of riding.
- **Case.** Stages v1, 5 h 10 min of riding: meals at km 38.0 (a position,
  nothing in reach) and km 72.5, 30 min each. The rider answered with one
  shop meal at km 48.
- **Cost.** A §4.1 question about a meal the rider did not expect, the first
  of them placed where nothing serves it.
- **Fix.** A rule question for A-12: whether a day of this length owes one
  meal or two.
- **Proposed home.** This slice, as a rule designed before it is built: the rule in a sentence and a sweep over its inputs first (AGENTS.md § Working approach).

## From slice 8e's second closing run

The run is `20261123T204155Z-single-day` (package 0.31.0, route 1, session
`9b121df2`): one day, request v1 to v5 (v2 the §4.1 answers with the speed
corrected from 29 to 19 km/h, v3 the lake stop at 30 min, v4 five short stops
taking 30 min of the buffer, v5 the Świdnica walk at 55 min), research plan v1
on request v3, plan v1 at 21 of 22 checks, closed `complete` on v1 after
«accept, close the run», its dialogue inside (30 rows, 10 the rider's) and no
`-results/` beside it. Owner's verdict: confused by the buffer figures; the
re-plan after the speed change was fine; the short stops along the way were
good, "most places I would pick without strange propositions".

Seen again from the first closing run: the
`plan_inputs_are_current` item (§ 31: 7 documents listed, all
through research plan v1; this time every stop added later had been a research
candidate, so the warning had nothing to name), entry 12 (the declined Krzyż
pokutny kept rank 10 in rankings v2 and v3) and slice 9b's
breadth-first item (the fortress deepened while four candidates had no
retrieval).

### 17. A buffer the rider sets has no field

- **What happens.** The skill makes the buffer the agent's (§4: "The buffer
  is yours", `propose-stages --buffer-h`). Once the room is small, the rider
  takes it as theirs and spends it. Their figure then lives only in a CLI flag
  and in the selection's `reason`.
- **Case.** «use 30min of buffers to allocate to stops along way», then «2 + 3»
  (buffer down to about 10 min): stages v4 and v5 were built with
  `--buffer-h 0.25` and `0.1667`. Nothing in the request holds it. A later
  `propose-stages` without the flag goes back to 45 min with no warning, and
  no check reads the rider's figure.
- **Checked 2026-11-23** on a scratch copy at request v6 (16 km/h):
  `propose-stages` without the flag gives `buffer` 45 min and a day ending
  17:44 instead of 17:09. Its issues are the same codes as with the flag, and
  `planned_day_changed` names the end time, not the buffer. The proposal's
  `pacing` holds no `buffer` key.
- **Cost.** A decision of the rider's that no check can see, against D-60
  ("how much a day holds is the rider's") and D-54/D-57 (no flags for
  rider-owned facts).
- **Fix.** A rule change: a buffer the rider states is a request field in
  minutes, quoted, with `--buffer-h` only the agent's default where the field
  is empty; the selection's reason no longer carries it.
- **Proposed home.** This slice, as a rule designed before it is built: the rule in a sentence and a sweep over its inputs first (AGENTS.md § Working approach).

### 18. The day's three end times and two margins confuse the rider

- **What happens.** Each read-back carried `end_arrival` (no buffer),
  `finish_time` and `day_end_time` (with it), the buffer, and the deadline,
  which already had the rider's own margin to the train taken off (D-69).
  D-68's `room_minutes` is measured after the buffer.
- **Case.** The coordinator wrote "with the 45-min margin the day ends at
  16:36, against your 16:40 limit". The rider replied «it means buffer is 20
  min before 17:00 as we discussed before, so ~45min to spend. at least 30min
  for safety», mixing up their own 20 min to the station with the planner's
  45-min buffer. That took a question round, and stages v3 showed 3 min of room
  beside 45 min of buffer. The coordinator also called the buffer "margin",
  "safety margin" and "buffer" across turns, and quoted it on every day,
  against the skill's rule to say what it means only where the outcome is
  `suggest`.
- **Cost.** A §4.1 round spent on what the figures mean, and a rider's
  decision (entry 17) taken on a misreading.
- **Fix.** Wording, procedure §9 and skill §4.1: one name, «buffer»; one
  sentence per day, «must end by X (your train Y less your Z min), the plan
  ends W, B min of buffer included»; the room stated as room. No code.
- **Proposed home.** This slice, as a rule designed before it is built: the rule in a sentence and a sweep over its inputs first (AGENTS.md § Working approach).

### 19. The brief carries a field meant for code, and a worker opens it

- **What happens.** `brief.py` writes `prefetch_document`
  (`workers/prefetch-<NNN>.json`) into each brief. It is code's pointer:
  `save-worker-result` reads it (`_brief_prefetch_sources`,
  `src/gpx_to_trip/cli/plan.py`) to resolve a cited prefetch record, which
  this run reported as `worker_citation_resolved_from_the_run`. The worker
  gets nothing from it: each candidate's `prefetched` entries already carry
  their source id, URL and extract, and the document is the whole run's, 21
  references, other topics' among them. The hook refuses the read, rightly
  (`RUN_READABLE`, `.claude/hooks/worker-paths.py`). Neither research-worker.md
  nor the field's model says who reads it.
- **Case.** The services worker tried `workers/prefetch-003.json`, was
  refused, and reported it as a brief fault. The extract it needed was in the
  brief. Checked 2026-11-23: all 5 prefetched entries across both briefs carry
  their extract.
- **Cost.** One wasted call per worker, and a false «brief fault» in a
  result. Nothing was lost.
- **Seen earlier** (slice 8c's run 1, X-04): the same refused read of
  `workers/prefetch-002.json`.
- **Fix.** Local: keep the pointer out of the worker's view (on the research
  plan's brief row rather than in the brief), or give the field a description
  saying the worker does not read it. The hook stays as it is.
- **Measure** (testing § 7, *The worker benchmark, live*): `services-constant`'s `refused_calls`
  and `refused`. Route 1's recorded trace counts this read (`benchmark.json`,
  `/workers/research-services/trace/refused`); none of the six live constant
  trials of 2026-11-26 made it.
- **Proposed home.** This slice: a local fix, under test.

### 20. A finish seconds past the limit reads "16:40, after 16:40"

- **What happens.** `check_finish` (`src/gpx_to_trip/schedule.py`) compares
  hours exactly and prints both times truncated to the minute.
- **Case.** Stages v4: `max_finish_exceeded`, "The day ends at 16:40, after the
  hard finish of 16:40." The rider was shown a day ending on their limit
  and told it broke it.
- **Cost.** A refusal that reads as wrong. The coordinator had to explain it
  as "exactly on your limit" with no figure to show.
- **Fix.** Local wording: print the end rounded up to the minute, or the
  overrun in minutes from `detail.whole_day_h`.
- **Proposed home.** This slice: a local fix, under test.

### 21. A second agreement on one day's spare time is merged by hand

- **What happens.** `spare_time_taken` holds one entry per day
  (`models/request.py`, "holds a day more than once"). The skill says what an
  entry holds and not what happens when the rider agrees twice.
- **Case.** The 40-min meal (v2) and then the 30 min for short stops (v4): the
  first save of v4, with two entries for day 1, was refused (`amend_invalid`).
  The coordinator merged them into one entry of 70 min, with both quotes in
  one `stated` and all six lines.
- **Cost.** One refusal, and a `stated` that joins two answers in one string,
  the shape D-99 removed from the stop lines.
- **Fix.** Local: either the skill names the merge, or an entry per agreement
  is allowed and summed by day. The second keeps each quote whole.
- **Proposed home.** This slice: a local fix, under test.

### 22. Every re-rank fetches the same references again

- **What happens.** A changed request means a new rank (skill §5a), and a new
  rank means a new `prefetch-references` (`research_prefetch_other_ranking`),
  even where the candidates are the same.
- **Case.** Three rankings and three prefetches, 20 candidates each, 78 s of
  the run's ~82 s of tool time. The prefetch layer is 66 files and 9.0 MB of
  the run's 12.0 MB (one raw Dino page 799 KB), nearly all of it never read by
  an agent.
- **Cost.** About 25 s per request version before research, and the largest
  layer of every run.
- **Fix.** Local: carry a reference already fetched in the run into the new
  prefetch, by candidate and URL, as discovery carries a pass. Keep the text
  extract and not the raw HTML, or cap its size.
- **Seen earlier** (slice 8c's runs, X-32): the re-rank after §4.1 refetched
  all 20 references, marketdino.pl's 834,554-byte page stored twice, 1.6 MB of
  a 6.1 MB prefetch layer and about 25 of its 50 s. A chain's corporate site
  says nothing about one shop. A cross-run research cache by claim with a
  maximum age needs D-06d amended (docs/plan/engineering.md, *Reuse a
  previous run's worker results*) and is not this fix.
- **Proposed home.** This slice: a local fix, under test.

### 24. Two readings that ask nothing, on every proposal

- **What happens.** Two outputs repeat on every proposal and never lead to
  a question.
- **Case.**
  - `decided_stop_place_not_discovered` (info) fired for Bardo and
    Świdnica, ×3, in every proposal from stages v1 to v5: a town walk at a
    route end is a position by design (D-83).
  - The `rider_stop` readings offered, as alternatives for a 15-min rest at
    Przełęcz Wilcza, an unnamed viewpoint, an unnamed boundary stone and an
    unnamed manor; and restaurants for the Świdnica walk.
  - The rider kept both stops («keep Wilcza»).
- **Cost.** Reading noise each round. The skill asks the alternatives at
  §4.1, so a question round goes to them.
- **Fix.** Local: no `decided_stop_place_not_discovered` for a position the
  line names as a route end. Leave unnamed places out of a rider stop's
  alternatives (an unnamed place is not a candidate either, D-94).
- **Proposed home.** This slice: a local fix, under test.

### 26. No variant meets a finish time, and the closest miss is not named

- **What happens.** `_closest_miss` (`src/gpx_to_trip/stages.py`) reads only
  the codes in `_LIMIT_FIELDS`: distance, ascent and day duration.
  `max_finish_exceeded`, whose `detail` holds clock times, is skipped.
- **Case.** The 16 km/h replay (entry 25): both variants end 17:09 against
  16:40, and `no_variant_meets_hard_limits` carries `closest: null` with no
  miss in its message. The skill says that exit 3 names the closest miss.
- **Cost.** The coordinator has to dig the overrun out of the day's issues
  before it can ask the rider which limit to change. A finish time is the
  hard limit a train makes, the commonest in the recorded runs.
- **Fix.** Local: measure a finish miss in hours from `detail.whole_day_h`
  against the window, as `check_finish` does, and add it to `_LIMIT_FIELDS`'
  reading.
- **Proposed home.** This slice: a local fix, under test.

### 27. A speed change moves the meal off the stop the rider lengthened for it

- **What happens.** A-12's meal mark is placed by riding time. A change of
  speed moves it along the route, and it folds into whichever rider stop is
  now in its window.
- **Case.** At 19 km/h the mark folded into Jezioro Bielawskie (km 40.7). The
  rider made that stop 30 min for it at §4.1 («30min», request v3). At 16
  km/h, in the replay, the mark (2.15 h riding) folds into Pałac w
  Ostroszowicach (km 34.4, 5 min): `stop_time_below_effort_floor`, "a stop
  holding the meal is 5 min against a meal's 30", reappears, while the lake
  keeps its 30 min with no meal. The re-plan's comparison says only
  `planned_day_changed`: task 11 pairs places and minutes, not which stop
  holds the meal.
- **Cost.** The rider's answer to one floor question is undone by the next
  speed change, and the second question reads as new. The earlier answer is
  in the request's quotes, so the coordinator can catch it, but nothing points
  there.
- **Fix.** A rule question for D-85 and D-14, not a local fix: whether a stop
  the rider lengthened to hold the meal keeps the meal across a re-plan. That
  is a second case beside the fold. Or whether the re-plan comparison tells
  which stop the meal moved to (`planned_*`), which keeps one rule and adds a
  told line. Belongs with engineering.md § *Where the day's breaks fall*.
- **A third case: a rider's snack stop against a break** (from slice 9e,
  owner, 2026-11-30). In slice 9e's smoke run (2026-11-28,
  `smoke-route-1-baseline-20261128T101342Z`) the rider asked for a snack
  every 25 km (`break_every`). The coordinator spent 4 calls reading D-85
  in docs/specification/ for whether a snack stop folds into a break; the
  procedure does not say. The rule this item designs answers it, and the
  procedure then states it in a sentence, so a run does not look it up.
- **Proposed home.** This slice, as a rule designed before it is built: the rule in a sentence and a sweep over its inputs first (AGENTS.md § Working approach).

## From slice 9 (2026-11-27)

### 30. A plan cites ids its own register does not hold

- **What happens.** A stop's `alternatives` cite the discovery register
  (`osm-food-1`), and a backup's `source_id` is an OSM element
  (`osm-node-1792412995`) no source record holds. `validate-plan`'s
  `source_ids_resolve` reads neither.
- **Case.** 28 and 27 such ids in the two 0.31.0 plans. Each resolves inside
  the run, which the shared grader's `ids_resolve` checks (testing § 4), but
  not by the plan's own sources.
- **Cost.** A citation the plan's checks cannot follow, in the one check whose
  subject is citations.
- **Fix.** Either the plan copies what it cites, or the check names the run's
  registers as what a citation resolves against.

### 31. `plan_inputs_are_current` warns on the normal flow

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
- **Proposed home.** This slice (owner, 2026-11-24).

## From slice 9b (2026-11-27)

Slice 8c's closing runs are `20261121T181202Z-single-day` (run 1),
`20261121T184954Z-single-day-alt` (run 2) and `20261121T192906Z-single-day`
(run 3).

### 32. The research cap falls with nothing spent

- **What happens.** The research cap fell from 40 to 23 between research plan v1 and v2, with nothing spent: "17 of 23 retrievals allocated".
- **Case.** Slice 8c's closing runs (1; 0.23.7, X-05). Checked 2026-11-22: as D-64 specifies, every saved plan's allocation counts, delegated or not, so the fix amends D-64.
- **Fix.** D-64 amended: an allocation counts once it is delegated, not when a plan is saved. A rule, designed before it is built.
- **Proposed home.** This slice (owner, 2026-11-27, from slice 9b).

### 33. A worker invents a retrieval time

- **What happens.** The services worker set `retrieved_at` to `2026-11-21T00:00:00Z` because it had no clock time.
- **Case.** Slice 8c's closing runs (1, 2, 3; 0.23.7, X-07). An invented time where unknown belongs (D-04). In run 2 both workers wrote round times (`19:30:00Z`, `19:45:00Z`) and said in their reports that they were approximate. In run 3 sights wrote `00:00:00Z` on all six of its sources and services wrote `19:44` and `19:45`.
- **Fix.** A rule: who supplies a time the worker has no clock for. The save
  stamps it from when the result was written, or the field may be unknown
  and the order of retrievals read another way; never a rounded time (D-04).
  Designed before it is built.
- **Proposed home.** This slice (owner, 2026-11-27, from slice 9b).

### 34. The ride date's trading rules are unknown to the code

- **What happens.** 22 Nov 2026 is a non-trading Sunday. OSM maps the Dino at km 34.1 as open Mon–Sun 06:00–23:00. The services worker established the closure from zielonalinia.gov.pl, but only for the three candidates it was given.
- **Case.** Slice 8c's closing runs (3; 0.23.7, X-30). `hours` from OSM reads open on a day when the law closes most shops.
- **Fix.** A rule beside #11: a non-trading day reads shops' mapped hours as unknown, or closed where the law closes them; the calendar's source to choose. Designed before it is built.
- **Proposed home.** This slice (owner, 2026-11-27, from slice 9b).

## From slice 9e's closing runs (2026-11-30)

### 35. A spare-time answer deferred leaves the first plan sparse

- **What happens.** D-68 puts a day's room before its deadline to the
  rider. When the rider defers the answer, the plan is built with the room
  unused, and nothing fills it on the rider's stated wish.
- **Case.** Run `20261130T123033Z-single-day-alt` (route 2, 0.35.0, Sonnet
  at high): the rider asked for "many small stops for attractions", 5
  minutes each, and at §4.1 deferred spare time "until the initial plan is
  ready" (2 h 13 min of room, recorded in `stop_preferences`). Plan v1 held
  5 stops, 54 min, the day done by 14:34 against a 17:00 hard finish; the
  rider rejected it ("too many interesting stops are omitted along the
  way") and named the stops for v2: 11 stops, 1 h 40 min, done by 15:24.
- **Cost.** A rejected plan and a round of request versions (7 in the run),
  where the rider's opening words already said what to do with the room.
- **Bears on** D-68 (the ask, its threshold) and on how a stated preference
  for short stops is read: whether a deferred or standing answer fills the
  room with ranked places at the rider's minutes before the first plan, or
  is asked again with the plan. A rule with interacting inputs: designed
  and swept before it is built.
- **Proposed home.** This slice (from slice 9e's as-built record).

### 36. The plan's sources read by script before `save-plan`

- **What happens.** Before saving the plan, the coordinator opened the
  discovery register by script to find source ids, against D-94.
- **Case.** Smoke run `20261130T115157Z` (route 1, 0.35.0, Opus at medium),
  turn 77: `python3 -c` over `places/sources-001.json`, just before
  `save-plan`, which fills the plan's discovery and worker sources itself
  (`sources_filled`).
- **Cost.** One call re-reading about 150k of context, for ids the command
  fills.
- **Fix.** Local: find what the coordinator was looking for (a day
  judgement citing a source, or the plan's own `sources`) and whether the
  skill's step 7 says the ids it may cite come from `query-research` or
  `query-places`.
- **Proposed home.** This slice (from slice 9e's close).
