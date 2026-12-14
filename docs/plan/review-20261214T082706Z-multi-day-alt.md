# Run review — `20261214T082706Z-multi-day-alt`

## 1. The run

- **Run:** `20261214T082706Z-multi-day-alt`, driven.
- **Route:** `example/multi-day-alt.gpx`, 189.5 km, 1,921 m, Częstochowa to
  Kraków.
- **Package:** 0.62.2, source commit `c1ae408` with uncommitted changes.
- **Models:** planner `claude-sonnet-5-5` at high; four workers
  `claude-haiku-5-5` at medium.
- **Outcome:** `complete`, plan v1 accepted, 22 of 23 checks (the warning is
  leads and untestable periods). Graders: 9 pass, 1 skip.
- **The rider asked:** three days (two to be assessed) from 5 July 2027, 21
  then 19 km/h, day 1 from 10:00 and days 2–3 from 09:00, done by 17:00,
  about 80 km and at most 100 a day, castles and history.

## 2. Observed issues

1. **The overnight search ran after the rider answered** (owner's feedback).
   The first pass started before any request existed, so it left `overnight`
   out (D-84), although the rider's first message said «multi day trip». It
   took 336 s for six categories and returned 3 s after the rider's answers.
   `overnight` was then fetched alone, 69 s, 08:33:16–08:34:26, with the rider
   waiting: 70 of the 150 s from their answers to the outline. The planner's
   message just before said «The place search has also finished». In one pass
   the outline would have come about 30 s sooner here (the queries run one
   after another), more where the rider answers later.
   *Held* in part: slice-10.md § *To sync with other slices*, «Discovery over
   several days: overnight and settlement first», future/v2.md. *New:* that
   `overnight` is not in the first pass of a request known to be multi-day.
   Ways: the request is saved before step 3 where the rider's words already
   say more than one day, or `overnight` is always in the first pass (one more
   background query on a single day). [triage: 10]
2. **Three days at once is hard to follow** (owner's feedback). Message [11]
   was 2.7 KB, three tables and two questions; [16] and [21] each held all
   three days with their questions. *Held:* slice-10.md § D (D-106, the days
   worked through in order; the skill's loop is batch D's) and the first
   run's record. Second run to show it.
3. **A castle offered on day 2 moved to day 1 once accepted.** Bąkowiec (km
   71.8) is 0.8 km into day 2 by kilometre, where the ranking offered it, and
   inside the night's area (km 69–73), so D-107 made it day 1's evening. The
   planner gave it `day_part: before_ride` to bring it back, though no words
   of the rider place it (the skill says only then). The plan now has day 2
   arrive at km 71.8 at 09:00, riding from km 71 at 09:15, and the report
   says «It opens with Bąkowiec before you set off». *Held:* the ranking
   reading a place's scope is batch D's. *New:* a stop in the night's area
   the rider wants on the next day's ride has no way to be said; `before_ride`
   counts it off the bike before the ride. [triage: 10, batch D]
4. **Suggested stops recorded as accepted without an answer.** [11] asked
   «"ok" takes both as they are»; the rider replied with additions only. Every
   suggested castle became a `mandatory_stops` line, quoting the planner's
   question and an unrelated rider line, and the report says their lengths are
   ones «the rider accepted». *New.* [triage: 11a]
5. **A lunch promised and not computed.** [21]: cutting Tenczyn to 15 min
   would give «a separate lunch break back». It did not; the planner said so
   after the rider's «ok» and added a 37-min line. *Held:* the absorbed meal,
   slice-11a.md § the meal offered as a choice. *New:* the outcome was stated
   before `propose-stages` computed it. [triage: 11a]
6. **The services worker was refused its brief's example and contract** and
   wrote no result after 4 retrievals; the coordinator saved an empty one, and
   meal hours stayed unknown. *Held:* slice-11a.md § *A brief's paths all
   absolute, or all run-relative* (fourth time seen).
7. **The research budget ran out.** Sights took 12 a day, 36 of 40, leaving 4
   for services; the rider was told other food hours stay unchecked. *Held:*
   slice-10.md § D, MD-4, 40 a day.
8. **A research plan refused for another day's ranking**
   (`research_ranking_other_day`); day 1 ranked again. *Held:* slice-10.md
   § D.
9. **Stop names repeat their prefix:** «Meal in Meal close to Ogrodzieniec
   Castle, 40 min», «Break in Short stop after the climb, km 102, 10 min»,
   «Meal in Walk and meal in Kraków after the ride, 1 h». *Held:* slice-11.md
   § *A stop's name repeats the rider's line*.
10. **The ride out to a night is counted and not said.** The outline gave days
    1 and 2 as 72.9 and 55.1 km ([8]), the plan and report 71.0 and 53.0 with
    no line for the 1.9 km out to the night and back, though the times
    include it. The judgement's uncertainty saying so (and Rabsztyn's «one
    place to stay») is not in the report. *New;* the area's row is slice 11's.
    [triage: 11]
11. **The better night was the rider's find.** The outline recommended
    Kostkowice (3 places to stay, no shop); the rider asked for Kroczyce (25,
    6 food, 3 shops, 93 attractions), 6 km on. The outline shows only the
    nearest area each side. *Held:* future/v2.md, a ranking of a night's
    options by several criteria.
12. **The opening said its questions twice:** five «what else you can tell me»
    bullets, then three questions over the same things; daily distance was in
    the bullets only. *New.* [triage: 10]
13. **A `--field` path one item lacks fails the call** (`resolve-stops`,
    `candidates.*.outcome.at_km`, the unresolved line has none): exit 1 after
    the command had run. *New;* beside slice-11a.md § *`--field` rows over
    nested lists*. [triage: 11a]

## 3. Coverage of the slice

slice-10.md, batches 0 to C; D and E are not built.

| Task | What reads it here | Outcome |
| --- | --- | --- |
| 0: the margin | no buffer stated; 45 min said to be the rider's to change ([6]) | not exercised |
| 0: a result against its own brief | 4 results over plans 1–4, none refused | met |
| 0: inputs current | no `plan_inputs_are_current` warning over 6 request versions | met |
| A: the outline and pin | 2, 3 and 4 days; `--splits` for Kroczyce; 3 locks kept | met |
| A: detour half on each day | day 1 72.9 km scheduled for 71.0 of track | met (said badly: issue 10) |
| B: the opening | first message at 29 s, discovery at 337 s, no wait loop | met |
| B: one thing per question | [2] | partial (issue 12) |
| B: a day's own values | day 1 start 10:00 in `day_terms.1` | met for a start; a day's limit not exercised |
| B: a count change read back | the count never changed | not exercised |
| B: `spare_time` for every day | room per day offered ([11]) | met; `no_deadline` not exercised |
| B: the evening at an area | Rabsztyn castle `after_ride` | met; see issue 3 |
| B: a finish beside an evening activity | 17:00 read as the whole day, read back ([16]) | met |
| B: a yes to an evening meal | the rider wanted none | not exercised |
| B: an evening past dusk | none | not exercised |
| C: no area warnings | `overnight_is_area`, `claims_have_sources` pass | met |
| C: no figure retyped | judgements give area, rationale, uncertainties; the plan keeps kilometre, offset and 5 sources | met |
| C: none on the last day | day 3's judgement has `overnight: null` | met |
| C: area services on ask | counts told ([16]), nothing researched | met |

## 4. The owner's feedback

- overnight discovery was delayed? when I added request details other overpass
  tasks were completed → issue 1
- multiple days to plan at same day can be overwhelming → issue 2
- this multi-day plan was easier than the previous one, also a shorter
  planning session → § 5's wall time, 34:30 against 94:52; no issue

## 5. Transcript stats

Beside each, the first multi-day run (`20261212T153038Z-multi-day-short`, two
days), from slice-10.md § E.

| Figure | This run (3 days) | First run (2 days) |
| --- | --- | --- |
| Turns | 89 | 192 |
| Context, first / largest | 47,021 / 334,293 | 44,658 / 366,612 |
| Output tokens | 86,561 | 188,112 |
| Tool results | 434.5 KB (≈111k tokens) | 306.7 KB |
| Cache read | 17,388,922 | — |
| Wall / model / tools / idle | 34:30 / 10:50 / 2:51 / 20:49 | 94:52 / 31:10 / 7:37 / 56:05 |
| Largest `propose-stages` response | 39.3 KB | 34.6 KB |

| Worker | Turns | Context first / largest | Output | Wall | Retrievals |
| --- | --- | --- | --- | --- | --- |
| sights, day 1 | 16 | 5,095 / 64,947 | 35,266 | 4:06 | 12 |
| sights, day 2 | 16 | 5,095 / 70,338 | 32,328 | 3:51 | 12 |
| sights, day 3 | 11 | 5,095 / 81,675 | 34,724 | 3:22 | 12 |
| services, day 2 | 8 | 4,591 / 21,684 | 5,193 | 0:47 | 4 |

- **Largest results:** `propose-stages` 25.9 KB, the report read back 21.9 KB,
  `schema --model request-record` 18.6 KB.
- **The rider's turns** (slice-10.md § E): 7 rider messages before the plan,
  counting the request, 1 after. The longest waits: 150 s to the outline, 175 s
  and 171 s to the day messages after [12] and [17].
- **Beside one another:** the three sights workers.

## 6. Errors during execution

| Call | Error | Retried, outcome |
| --- | --- | --- |
| `save-research-plan`, day 1 | `research_ranking_other_day` | ranked day 1 again, saved (issue 8) |
| `resolve-stops --field` | `field_unknown` | the run had happened; went on (issue 13) |
| services worker, two reads | refused by `worker-paths.py` | not retried; no result (issue 6) |
| day 3 sights worker, `krzeszowice.pl` | certificate mismatch | another source |
| `find-places-along-route`, first pass | warnings only (`places_outside_radius`, a service gap) | as designed |
| `prefetch-references` | 8 of 120 fetches failed, 3 refused by a server | as designed |

## 7. Missing tools

- **The day's bigger climbs** (once): the planner read the route profile file,
  asked `inspect-route` for every 1 km bin and searched the bins to choose km
  102, 119 and 175. A list of a day's climbs would replace it. [triage: 11a]
- **An overnight area by a village's name** (once): `query-places`, two
  searches of the proposal for area ids, then a guessed `--field` per id, to
  write the split for «maybe kroczyce». [triage: 10]
- **How to record a count the rider is unsure of** (once): the planner read
  `day_split.py`, searched `src/` and the specification during the run. A line
  in the skill's §1 would replace it. [triage: 10]
- **This review, by hand:** the planner's calls listed from the transcript in
  time order (once; `transcript_stats.py` gives classes and the slowest), and a
  plan's days and stops printed (twice). [triage: ?]
