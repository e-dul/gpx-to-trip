# Review of run `20261209T160114Z-single-day`

Slice 9c's closing run (driven, route 1), reviewed 2026-12-09 with the
`review-run` skill. Input to triage: each finding leaves for its home, then
this file is deleted (docs/documentation.md § A finding lives in one place).

## 1. The run

- **Id**: `20261209T160114Z-single-day`; route 1, `example/single-day.gpx`,
  Bardo → Świdnica, 64.7 km, 838 m up.
- **Package**: 0.57.0, source `1f4a025`, dirty.
- **Models**: planner `claude-sonnet-5-5` at `high`; workers
  `claude-haiku-5-5` at `medium` (research-sights ×1, research-services ×2).
- **Outcome**: `complete`; plan v3 accepted («accepted, plan looks ok,
  thanks»), report-v3.md. Graders: 9 pass, 1 skip
  (`source_minutes_cite_a_finding`: no stop's minutes are a source's).
- **What the rider asked**: a full day, 09:00 start, 20 km/h, castles and
  viewpoints, time outside over guided tours, finish ~16:00 in Świdnica for
  the 17:00 train «with 20min buffer». The same request as
  `20261207T162340Z-single-day` (slice 9c § Batch C, the closing run).

## 2. Observed issues

1. **The rider's 20 min is counted twice.** Moved (owner, 2026-12-09): slice-10.md § *From slice 9c's closing run*, *The rider's margin counted twice*.
2. **The rider's arrival time is used as the day's preferred finish.** Moved (owner, 2026-12-09): held; its second case added to slice-10.md § *The rider's margin counted twice*, *Related*.
3. **The meal is planned through research, not offered as a choice.** Moved (owner, 2026-12-09): slice-11a.md § *From slice 9c's closing run*, *The meal offered as a choice*.
4. **A correction read as a replacement.** Moved (owner, 2026-12-09): slice-11a.md, *A correction adds unless it says it replaces*.
5. **The report's stop names repeat the rider's line.** Moved (owner, 2026-12-09): slice-11.md § *From slice 9c's closing run*, *A stop's name repeats the rider's line*.
6. **The report's day line gives three end times, two of them with the
   buffer.** Moved (owner, 2026-12-09): slice-11.md, *The day line gives three end times*.
7. **`plan_inputs_are_current` warns on every plan of a run with more than
   one round.** Moved (owner, 2026-12-09): slice-10.md, *`plan_inputs_are_current` on a single day's rounds*.
8. **The wrong weekday shown to the rider.** The first message said «Fri
   10 Dec»; 2026-12-10 is a Thursday. The planner wrote the date itself, and
   later messages say Thursday without a correction. *Held*:
   docs/plan/future/v2.md § *From the Bardo–Świdnica rider run*, «State the
   ride date's weekday in the request response and the plan».
9. **The model's minutes as odd figures.** «Rest at Fort Ostróg 41», «Meal
   … 33», beside the planner's 10s and 15s. *Held*: docs/plan/future/v2.md
   § *The model's minutes: round figures that hold*.
10. **`--field` changes shape with nesting and with the number of paths.** Moved (owner, 2026-12-09): slice-11a.md, *`--field` rows over nested lists*.
11. **One ranking list has two names.** Moved (owner, 2026-12-09): slice-11a.md, *One name for a ranking's list*.
12. **A place reference has two shapes.** `query-ranking` gives `ref`,
    while `query-places` gives `osm_type` and `osm_id`. `places.*.ref` gave
    `field_unknown` (turn 23). *Held*: slice-10b.md § *From slice 9c*, «One
    place reference».
13. **The second services worker never read its contract.** Moved (owner, 2026-12-09): slice-11a.md, *A brief's paths all absolute, or all run-relative*.
14. **The planner read source code to learn what `close-run` requires.** Moved (owner, 2026-12-09): slice-11a.md, *What `close-run` requires, before the call*.
15. **The console is busy.** Moved (owner, 2026-12-09): docs/plan/future/v2.md § *Planner dynamic UI*.

## 3. Coverage of the slice

Slice 9c, the active one (docs/plan/slice-9c.md § Tasks). Tasks 1–5, 8, 11,
16, 17 and 19 change nothing a run shows. They are not listed.

| Task | What it built | What in this run reads it | Outcome |
|---|---|---|---|
| 12, the short view | default `data` per command, `omitted` paths | Responses 384.9 KB over 64 logged calls, against route 1's run's 443 KB. Of the planner's `gpx-to-trip` calls, 16 were read whole (31.7 KB, `propose-stages` 11.0, `rank-candidates` 9.5) and 48 piped. `propose-stages` was still filtered by script three times (`> $TMPDIR/stages3.json; python3 …`) | partial: smaller, but the planner still filtered `propose-stages` |
| 12, rows | several paths under one `*` as rows | turns 46–55: nested `*` paths came back as parallel lists, and a single path in a different shape | partial (§ 2 issue 10) |
| 12, the `*` error | names the item and how many hold the key | turns 17, 18, 23: each error listed the keys at that level, and each retry worked first time | met |
| 12, `duration_min` | one name for a stop's minutes | the planner's filters read `duration_min` from the plan and the stages (turn 152) | met |
| 12, `--verbose` decision | decided at this run: added if the planner fetched most omitted paths one by one | its `--field` calls narrowed the short view to fewer keys. None followed an `omitted` list to fetch a path the view left out | met: the evidence says don't add it |
| 12, the first reply after the answers | measured again | *Replies*: first text 15 s and end 125 s after the rider's answers, against 145 s to the first words in route 1's run. No repeated rider message | met |
| 13, the buffer | stated as the rider's, 0 before a shortenable last stop, no figure to copy, flag only with a reason | The planner passed no `--buffer-minutes` (`pacing.sources.buffer_h: request`), and no document quoted a figure. The first proposal stated the buffer, which was the rider's. Before the shortenable old-town walk the buffer stood at 20, on top of the rider's own 20 | partial (§ 2 issue 1) |
| 13, the day's end said once | step 10's message in one sentence | plan messages v1–v3: «The plan ends 16:35, its buffer included». The report still gives three (§ 2 issue 6) | met for the message |
| 14, rest at a rider's stop | `stop_backups.rest_at_stop` | «A picnic site and a shelter are within 31 m» (Wilcza); «with picnic sites within 80 m» (Jezioro Bielawskie). The bus stop 1.7 km back wasn't offered | met |
| 15 (b), the room's question with places | §4.1 asks with ranked places priced by `fit-stops` | The first message had seven places priced (108.9 min against 132 min of room). The rider: «I like your suggestions so far». The owner: «initial propositions instead few questions are much better». Two rider turns to the first saved plan, against seven exchanges before the first proposal in route 1's run | met |
| 15 (c), the floor past 5 min | `food_time_below_model` said only past 5 min, in its own message | «the day has only 10 min of food against about 33 min the model expects» (16:11). No floor was mentioned below the threshold | met |
| 18, a worker's own record | write it only where the reading differs | sights: 2 records under its own ids and 0 under the brief's 10 ids. Services: none | met (the case never came up) |
| 6, the skill's text | SKILL.md § 10's closed-run list removed | the planner read `REQUIRED_FOR_COMPLETE` from the source (§ 2 issue 14) | partial |
| 7, command discovery | grouped `--help`, `--help --verbose` | `query-places --help` and `settle-stop --help`, once each. No failed call came from a misnamed command or flag | met |
| 9 (b), the review skill | this review | this file | met |
| 10, the load | transcript figures at the closing run | § 5 | met |

## 4. The owner's feedback

- Better handling of spare time: proposing places up front is much better
  than asking a few questions (task 15, met).
- The buffer was confusing at first, but the question gave a chance to
  clarify it. The plan still counts the 20 min twice (§ 2 issues 1 and 2).
- Meal stops get mixed into the research scope. They should probably be
  separate, and again come with proposed locations and alternatives to
  guide the choice (§ 2 issue 3).
- A nice experience overall. The console is a bit busy, but that is out of
  scope for now (§ 2 issue 15).
- No new error noticed in the CLI. The transcript has five failed planner
  calls and two refused worker reads (§ 6). The rider saw only one of them,
  in a line: «That plan write failed on a stray parameter I included».

## 5. Transcript stats

From `transcript_stats.py` and `run_stats.py`. The last reviewed run is
`20261207T162340Z-single-day` (route 1, 0.49.0, the same models), from
slice-9c.md § *The load in 9c*, column *Today*. That column gives the
context at `close-run`. Here the session ends at the close, so the peak is
the same figure.

| Figure | This run | Route 1's last run |
|---|---|---|
| Coordinator turns | 100 | — |
| Coordinator tool calls | 112 | 158 to `close-run` |
| First call | 42,183 | 42.6k |
| Context at turn 4 | 62,836 | 56.7k |
| Peak (at the close) | 218,107 | 303.1k |
| Output tokens | 78,315 | 85.2k |
| Cache read | 14,125,348 | — |
| Wall time | 31 min 57 s: model 9:40, tools 1:59, idle 20:18 | — |
| research-sights | 8 turns, 18 calls (12 web), 5.1k → 76.2k, 31.7k out; 2:56 | 19 calls, 5.1k → 86.6k, 41.1k |
| research-services, plan 1 | 9 turns, 10 calls (5 web), 4.6k → 26.4k, 9.2k out; 1:08 | 9 calls, 4.6k → 24.4k, 7.5k |
| research-services, plan 2 | 9 turns, 11 calls (5 web, 2 refused), 4.6k → 23.9k, 6.3k out; 0:55 | — |
| Run files, bytes | 139, 5776 KB | 146, 5451 KB |
| Tool responses | 384.9 KB | 443 KB |

The first call is 42.2k: the skill is 12.6k, the harness 29.4k.

Largest results (coordinator): `schema --model request-record | grep …`
18.1 KB; research.md 13.2; report-v1.md 11.9; validation.md 10.1;
`rank-candidates` 9.5; an `append-note` 9.1 (two notes and a response
echoed); procedure/index.md 8.4; `merge-research` 7.5; `propose-stages` 7.1.
Workers: the sights worker's prefetched page `prefetch-text-website-1-11-001.md`
21.0 KB, and research-worker.md 15.6 KB in each worker.

The slowest call was `prefetch-references`: 55.1 s, run in the foreground
inside the first reply (173 s end to end).

## 6. Errors during execution

| Call | Error | Retried, and how it ended | Judgement |
|---|---|---|---|
| `query-ranking --field 'topics.*.top.*.name'` (turn 14) | `field_unknown`: `top` is `rank-candidates`' key | yes, with `entries`; ok | tool-preventable: § 2 issue 11 |
| `query-ranking --field 'entries.*.first_line'` (turn 17) | `field_unknown` | yes; ok at turn 19 | tool-preventable: followed the single-path shape's `KeyError`, § 2 issue 10 |
| `query-ranking --field 'topics.*.entries.*.claims'` (turn 18) | `field_unknown`: claims are the research plan's, not the ranking's | yes, without it; ok | worked as designed: the error listed the keys |
| `query-places --field 'places.*.ref'` (turn 23) | `field_unknown` | yes, with `osm_type`/`osm_id`; ok | tool-preventable, held: § 2 issue 12 |
| `Write drafts/plan.json` (turn 64) | harness: unexpected parameter `title_note` | yes; ok | the model's slip, not a tool's |
| research-services (plan 2), `Read workers/contract/worker-result.example.json` and `.schema.json` | worker-paths hook refused (path resolved against the project) | once, refused again. The worker went on without the contract, and its result validated | tool-preventable: § 2 issue 13 |
| `resolve-stops` | warning `stop_unresolved` (Wilcza Przełęcz, word order) | settled with `settle-stop`; ok | worked as designed |
| `prefetch-references` ×2 | warning `prefetch_failed` (8 failed, 6 refused by a server) | no | worked as designed |
| `find-places-along-route` | warning `places_outside_radius` ×4 | no | worked as designed |
| `save-worker-result` (services, plan 1) | warning `worker_claim_never_reached`, `worker_citation_resolved_from_the_run`, `worker_rider_candidate_unresearched` | no; the last led to research plan 2 | worked as designed |
| `validate-plan` ×3 | warning `plan_inputs_are_current` on all three; `hard_limits_respected` (preferred finish) on v2 and v3 | carried, and explained to the rider | `plan_inputs_are_current`: § 2 issue 7; the preferred finish: § 2 issue 2 |

## 7. Missing tools

- **What `close-run` requires, before the call.** Once, 3 calls, about
  5 KB of source read (§ 2 issue 14). The tool would replace reading
  `REQUIRED_FOR_COMPLETE` from the code: a check that names the missing
  calls without closing the run, or `validate-plan`'s response naming them.
- **Whether a plan holds the newest inputs.** Once per plan version, 4
  calls on plan v1: Python over plan-v1.json and validation-001.json, and
  report-v1's header read. The tool would replace that hand check. It is
  `plan_inputs_are_current` answering for the plan's own inputs (§ 2
  issue 7).
- **A view of `propose-stages` readings and spare time.** 3 times
  (stages-v3/v4/v5): the response went to a file and Python printed
  `readings`, `spare_time` and each day's end times. A `--field` call with
  rows over nested lists would replace it (§ 2 issue 10).
- **The request's current limits and preferences.** Once (turn 68): Python
  over request-record-v2.json to check that the amendment kept the earlier
  fields. `save-request`'s response says what changed but not what it
  kept. No `query-request` exists. This review didn't check whether
  `--field` on `save-request` would have answered.
- **By this review, by hand:**
  - the share of `gpx-to-trip` calls read whole, and their bytes, summed
    from `transcript_stats`' class rows. A `transcript_stats.py` figure
    could do it: piped against whole per command.
  - a worker's records under brief-given ids, counted by a scratch script.
    Held: slice-9c.md task 18's tool candidate, `worker_trial.py`.
  - the weekday of the ride date. Held: § 2 issue 8.
