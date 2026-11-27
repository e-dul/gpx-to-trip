# Slice 9d — the open findings of slice 8e and its closing runs

**Status: not started, not designed** (owner, 2026-11-23). Renamed from
slice-8xx.md, the holding file for findings with no slice. Its entries are the
ones the triage of 2026-11-23 left here: local fixes, and rules to design
before they are built. An entry says what goes wrong, a case, what it costs,
the fix's size and its home. Its place in the sequence is not decided.

Entries keep their numbers, since they are cited. Moved out the same day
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
- **Fix.** Local: a declined place is cut, counted under its own reason.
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

### 14. The report's inputs have no query command

- **What happens.** The report's prose needs the plan's stop rows, the
  source register and the workers' `failed_research`; no command returns
  them, so the coordinator reads `plans/plan-v1.json`,
  `places/sources-001.json` and the worker results by script, against D-94.
- **Case.** Four such reads in this run, about 17 KB.
- **Cost.** The rule the skill states is broken by the step that needs it,
  and the figures the report quotes pass through the agent's script.
- **Fix.** Local: `query-plan` (day rows, stops, sources), or `save-report`
  writing the register rows itself.
- **Proposed home.** This slice, if a read command is enough; a wider change goes to the slice that builds it.

### 16. What the closing run did not exercise

- **What happens.** Slice 8e's *Done when* asks for a change of speed; the
  rider stated 19 km/h once, at §1. Tasks 3 (an amendment of
  `spare_time_taken`: the rider gave no figure), 10 (a lock on a stop line),
  14 to 17 (nothing failed, all from cache, both topics had candidates) and
  19 (no call after the close) did not occur.
- **Cost.** 8e's *Done when* does not hold as written; the slice cannot close
  on this run alone.
- **Fix.** A replay of this run with a request v6 changing
  `rider.avg_speed_kmh`, on a scratch copy, or a second driven run; tasks 3,
  10 and 14 to 19 rest on their tests.
- **Proposed home.** Slice 8e's close: the owner decides which.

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

### 25. What the second closing run did not exercise

- **What happens.** The speed changed at §4.1, before any `save-plan`, so task
  11's comparison with the last saved plan (`planned_place_*`) never ran.
  There was no correction after the last save, the rider never mentioned dusk
  (no `finish_after_dusk`, ride ends 14:45, sunset 15:53), and tasks 9 (a meal
  line without minutes), 10, 14 to 17 and 19 did not occur.
- **Exercised here and not in the first run:** task 3 (`spare_time_taken`
  amended without `stated`, twice), task 13's `replaces` (two edits, a
  decision carried across one), task 12's `ask` (125 min at v1) and task 18
  (walk 14:45, then meal 15:40). Also a message during research and one queued
  mid-turn, both rider rows in the dialogue.
- **Cost.** Neither driven run changed the speed or corrected after a saved
  plan. The first covers dusk; the replay below covers the other two.
- **Replayed 2026-11-23** on two scratch copies of this run, each reopened. On
  each, a request v6 changing only `rider.avg_speed_kmh` after plan v1, then
  `resolve-stops` and `propose-stages --buffer-h 0.1667`, as recorded:

  | Copy | Proposal | Against plan v1 | Then |
  |---|---|---|---|
  | 22 km/h | both variants meet the hard limits; riding 3 h 1 min, day end 16:01, `spare_time` `ask` 39 min | `planned_day_changed` (info) alone: every stop is a rider line with unchanged minutes, so nothing is asked | `select-variant`, `save-plan` v2 (all 11 stops `minutes_origin: rider`), `validate-plan` exit 0, 21 of 22 (slice 9's `plan_inputs_are_current` warning, 8 documents), `export-days`, `close-run complete`; a `query-research` after it refused `run_closed`, the log ending on the close's own `tool_call` |
  | 16 km/h | exit 3, no variant meets: day end 17:09 against 16:40 | `planned_day_changed`; the meal mark moves off the lake stop (entry 27) | stops, as a rider's limit would be asked |

  The speed change after a saved plan and a correction after the last save
  are exercised. Task 11's ask cases (`planned_place_reapplicable`,
  `planned_place_out_of_reach`, `planned_stop_minutes_changed`) cannot arise
  on this run, which has no rule break settled to a place; they rest on their
  tests and on the first closing run.
- **Proposed home.** Slice 8e's close, with entry 16: with this replay, 8e's
  *Done when* lacks only what the two driven runs show between them.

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
- **Proposed home.** This slice, as a rule designed before it is built: the rule in a sentence and a sweep over its inputs first (AGENTS.md § Working approach).

## From the Overpass review (2026-11-26)

### 28. Discovery queries circles where boxes answer faster and miss less

- **What happens.** A category's corridor is a union of one `around` per
  thinned vertex per exact filter (D-11, D-51), bounded by statements per
  request (D-24). The server's cost follows the statement count, and above
  the query floor the vertices are spaced at 0.75 × radius, which leaves part
  of the radius uncovered (D-52's known limitation).
- **Case.** Benched on both example tracks (below): padded bounding boxes over
  5 km of track returned every object the circles did, in 25 comparisons out
  of 25. They also found places within the radius that the circles missed:
  `attraction` 12 on route 1 and 27 on route 2, `food` 9 and `overnight` 5 on
  route 1. They answered 1.3–5× faster for every category except
  `overnight` on route 1.
- **Cost.** Of a whole pass. The circles' figures are the package's own
  query construction; the times are the cold passes' live seconds per
  category, scaled by each category's measured box-to-circle ratio. Where a
  category was not benched, the ratio is that of the closest benched one:
  `toilets` as `water`, `supplies` as `food`, `natural` as `attraction`.

  | Route | Length | Circles: requests, statements, live s | Boxes 5 km: requests, statements, estimated s |
  | --- | --- | --- | --- |
  | route 1 (`single-day.gpx`, 2026-11-13) | 64.7 km | 10, 1970, 121 | 9, 630, ≈ 50 |
  | route 2 (`single-day-alt.gpx`, 2026-11-16) | 96.2 km | 11, 3051, 171 | 9, 900, ≈ 50 |

  `rest`, the slowest category, needs two requests today on both routes and
  one as boxes: it took 49 s and 69 s live, ≈ 11 and 15 s estimated. The
  saving grows with route length, which is what slice 10's multi-day routes
  multiply.
- **Fix.** A rule to design, not a local fix: it restates D-11 (the geometry),
  D-24 (the request bound becomes a box count, or an area), and D-52 (the query
  floor and its spacing go, since a box padded by the query radius covers it
  on any track shape). The open questions:
  - the segment length: fixed (5 km measured best overall; 10 km faster but
    up to 60% of the answer discarded), or derived from the radius;
    `overnight` at 4000 m is where a box's area outgrows its statements;
  - the local filter: an element kept by its centre's distance to the track,
    against D-52's centre tolerance; *centre outside*, an object the circles
    matched by a part, was 1 in all runs;
  - `discovery`'s check that the endpoint returned nothing outside what was
    asked: with boxes, places outside the radius are expected, so the check
    reads the box rather than the circle;
  - the request bound and the failure unit: one request per category is
    fewer failure points, but a larger loss when one fails;
  - every query's text changes, so every cache key does (D-20): one cold pass
    per track after the change.

  The declared timeout stays at 120 s (owner, 2026-11-26). It is decided
  after this, from live box durations: a full `rest` request took 104 s live
  against 28 s in the bench, and nothing is known yet of the box form's live
  factor.
- **Done when.** A discovery pass on each example route returns every place
  the circles' pass returned within each category's radius, plus those the
  circles missed. The pass's Overpass time falls on both routes, measured in a
  driven run's `overpass_query` events, not in the bench. `replay_versions.py`
  shows the differences in the places documents, and each one is a gained
  place.
- **Proposed home.** This slice, as a rule designed before it is built
  (AGENTS.md § Working approach): the rule in a sentence, a sweep over segment
  length and radius on both tracks, then a replay.

**Measured 2026-11-26.** `scripts/measure/bench_endpoints.py --geometry-form
around --geometry-form bbox --bbox-km KM`: the circles' first chunk at the budget, and boxes over the
same route span, each padded by the radius, one exact statement per filter
per box. `water` and `rest` at 1200 m (what D-52 sends them at), the rest at
their own radius. One reading each.

| Category @ m | single-day: circles s (statements) / 2 km / 5 km | single-day-alt: circles / 5 km / 10 km | Gained within radius (run 1 / run 2) |
| --- | --- | --- | --- |
| water @ 1200 | 20.8 (168) / 10.8 / 3.9 | 10.8 (267) / 2.5 / 1.4 | 0 / 0 |
| rest @ 1200 | 63.4 (336) / 32.9 / 14.8 | 30.9 (420) / 6.7 / 4.0 | 18 / 11 |
| food @ 1200 | 43.3 (280) / 26.9 / 12.8 | 27.5 (420) / 6.0 / 6.6 | 9 / 0 |
| attraction @ 2500 | 15.7 (135) / 15.1 / 7.1 | 18.5 (210) / 6.5 / 4.1 | 12 / 27 |
| overnight @ 4000 | 7.8 (170) / 16.9 / 14.6 | 12.5 (270) / 9.6 / 6.4 | 5 / 0 |

| Finding | Evidence |
| --- | --- |
| Boxes lose nothing the circles find | *missed* 0 in all 25 comparisons, both tracks |
| 5 km boxes are faster but for the widest radius on one track | 1.3–5× on both tracks; `overnight` @ 4000 slower on single-day (7.8 → 14.6 s), faster on single-day-alt (12.5 → 9.6 s) |
| Boxes find places within the radius the circles miss | `attraction` 12 and 27, `food` 9, `overnight` 5: the D-52 gap at 0.75 × r spacing. `rest` and `water` gains are within 1200 m, not their own radius |
| The cost is transfer, discarded locally | at 5 km, 0–28% of an answer outside the radius (`overnight` single-day-alt 39 of 67); at 10 km up to 60% |
| Cost no longer follows statements | 10 km beat 5 km except `food`; `overnight` @ 4000 ran slower in fewer statements than the circles: area and density, not statement count |
| `overpass-api.de` is 6–9× slower, boxes too, same objects | 140-statement budget: `rest` circles 9.6 / 58.0 s, boxes 3.9 / 36.0 s; `attraction` boxes 7.2 / 55.2 s; circles 502. Equal digests on every pair answered |
| `ovp.dresel.systems` lags | `timestamp_osm_base` 2026-11-24T21:21:23Z against `overpass-api.de`'s 2026-11-26T13:15:02Z |

### 29. A draft written through the shell hung a save for 120 s

- **What happens.** The coordinator writes its drafts (`plans/plan-draft.json`,
  `stages/selection-draft.json` and the like) with `cat` and heredocs inside
  the same Bash call that runs the command. Nothing in the skill says how a
  draft is written.
- **Case.** Route 1's closing run (`20261123T204155Z-single-day`, 21:07:26):
  the call began `cat > $R/plans/../plan-draft.json 2>/dev/null;`, a `cat`
  with no heredoc, which waits on a stdin the harness never closes. The Bash
  tool moved it to the background at its 120 s limit, and the coordinator
  stopped it and sent the call again. The benchmark read it as `save-plan`
  taking 120.5 s over 2 calls, and the rider's reply took 311 s.
- **Cost.** Two minutes of the rider waiting for nothing, and a false figure
  in the benchmark. Any malformed heredoc or redirect can do the same.
- **Fix.** Local: the skill says a draft is written with the Write tool, then
  the command is run on its path in a call of its own. The heredoc stops being
  the way a file is made, rather than one malformed case being guarded.
- **Proposed home.** This slice (owner, 2026-11-26). Accepting the draft on
  stdin instead is slice 11's (owner, 2026-11-26).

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
- **Proposed home.** This slice (owner, 2026-11-24).
