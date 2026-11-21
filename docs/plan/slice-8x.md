# Slice 8x — observed issues from driven runs (temporary)

**Status: open, accumulating** (opened 2026-11-21, owner). This is a register,
not a slice of work. Each driven planning run adds its figures and what it
showed. An issue is triaged out of here into the slice that fixes it, and this
file is deleted once it is empty. What a run should exercise is
docs/plan/slice-9.md § *Run checks carried from slice 8c* (moved there when 8c
closed, 2026-11-21); this file records what the runs actually showed.

## How a run is added

1. Add a row to § Runs, with the package version and the session id.
2. Add a row to § Tokens, from
   `uv run python scripts/transcript_stats.py <session>.jsonl --run <run-id>`,
   and the file and response totals from
   `uv run python scripts/run_stats.py runs/<run>`.
3. For each issue in § Issues, add the run to its *Runs* column if the run saw
   it again. Give a new issue the next `X-` number. An issue that does not
   recur keeps its single run.
4. Add the run's column to § Coverage of the run checks.
5. Add the run's figures to § Cost factors: the context at the first call and
   at the close, the number of calls, and the context summed over them, read
   from the transcript's `usage` per API call.

## Runs

| # | Run | Package | Route | Session | Shape |
|---|---|---|---|---|---|
| 1 | `20261121T181202Z-single-day` | 0.23.7 | `example/single-day.gpx`, 64.7 km, 838 m | `30483ac8` | One day, six rider stops, no rule breaks, no adjustment. Request v1 → v2 at §4.1, research plan v1 → v2 (departure notes only). Plan v1 validates at exit 0, 19 of 20 checks pass. Closed complete. |
| 2 | `20261121T184954Z-single-day-alt` | 0.23.7 | `example/single-day-alt.gpx`, 96.2 km, 241 m | `3e77d866` | One day. Seven request versions, the last three §10 corrections: the rider's speed, two then five rider visits added, the visits' minutes changed. Research plan v1 only, built on request v4. Three plans, each validating at exit 0 with 18 of 20 checks passing. Closed complete on v3 before the rider had seen it (X-15). |
| 3 | `20261121T192906Z-single-day` | 0.23.7 | `example/single-day.gpx`, 64.7 km, 838 m | `988a1da9` | One day, Sunday 22 Nov (a non-trading Sunday in Poland, sunset 15:59). Five request versions: v2 a worked-out dusk finish, v3 the meal place at §4.1, v4 the tour minutes and an added stop at §5, v5 one §10 correction (stops spread along the route, a 60-min walk after arrival). Research plan v1 only, built on request v3. Two plans: v1 validates 19 of 20, v2 18 of 20, both with warnings. Closed complete on v2 after the rider accepted it («keep fort, otherise plan is ok»). |

## Tokens

Coordinator: calls to `close-run`, context at the first call → at
`close-run` (the session's peak), output to `close-run` (the session's). Each
worker: calls, context at the first and the largest call, output. The method
is § Cost factors'.

**Changed 2026-11-21:** the coordinator column used to give `transcript_stats`'
turns and its "largest" context, which include the review turns after the
close and which were read at different moments of each review: run 1's 194k was
neither its value at the close nor its peak. All three runs were recomputed
from their transcripts on one basis. Only the value at `close-run` compares
across runs; the peak grows with whatever development discussion follows. The
8d baseline is left as recorded (turns and peak), since its session mixed
development and planning throughout.

| # | Coordinator | research-sights | research-services | Files / responses |
|---|---|---|---|---|
| 8d baseline | 208 turns, 60k → 400k peak, 133k out (the session also held development work) | 7, 6k → 77k, 40k | 7, 5k → 33k, 13k | 103 files, 6.1 MB; responses 141.6 KB |
| 1 | 68 calls, 59k → 167k (237k), 44.5k out (73.8k) | 6, 5.6k → 76k, 41k | 9, 4.9k → 43k, 16k | 105 files, 8.7 MB (prefetch 6.35 MB); responses 207 KB |
| 2 | 87 calls, 59k → 215k (276k), 68.8k out (88.5k) | 7, 5.6k → 88k, 50k | 7, 4.9k → 41k, 16k | 137 files, 6.2 MB (prefetch 3.2 MB, the marketdino.pl page 815 KB); responses 359 KB |
| 3 | 81 calls, 59k → 188k (277k so far), 62.9k out (102.6k so far) | 6, 5.6k → 73k, 42k | 7, 4.9k → 44k, 23k | 119 files, 8.8 MB (prefetch 6.1 MB, the marketdino.pl page stored twice, 1.6 MB: X-32); responses 229 KB |

What run 1 showed:
- **The coordinator came out lighter.** Its session peak fell from 400k to
  237k, and its session output from 133k to 74k: both are whole-session
  figures, as the baseline's are. It stood at 167k at `close-run`. `schema` reads came to 22.8 KB over 9 calls,
  against 51 KB over 12.
- **The workers are unchanged.**
  - `research-worker.md` is the largest fixed item, 17.4 KB per worker.
  - Services also read `worker-result.schema.json` (6.8 KB) even though it had
    the example.
  - Sights spent its tokens on web results (30 KB) and on the writing turn.

What run 2 showed:
- **The coordinator grew with the corrections**, not with the route.
  - Three §10 rounds brought 7 `propose-stages` calls (85 KB) and 8 `query-break` calls (43.5 KB). The total response bytes rose from 207 to 359 KB.
  - At `close-run` its context was 215k; its session peak, 276k, came during the review turns after the close.
- **The workers repeat run 1.**
  - Both ran on `claude-haiku-5-5`.
  - `research-worker.md` was again 17.4 KB per worker.
  - Services again read `worker-result.schema.json` (6.8 KB) even though it had the example.
  - Sights' web results came to 33.9 KB.

What run 3 showed:

- **The coordinator sits between runs 1 and 2.** One §10 round: 188k at `close-run`, against 167k and 215k. Its `schema` reads came to 19.8 KB over 8 calls. The session peak, 277k so far, again comes from the review turns after the close.
- **The workers repeat runs 1 and 2.**
  - Both ran on `claude-haiku-5-5`.
  - `research-worker.md` was 17.4 KB per worker.
  - Services did not read `worker-result.schema.json` this time.
  - Sights' web results came to 24.8 KB; 6 of its 12 candidates found nothing.
- **The coordinator was idle for the whole research wait**: about 2 min for services, 3.3 min for sights (X-29).

## Issues

| Id | Issue | Runs | Note |
|---|---|---|---|
| X-01 | `plan_inputs_are_current` warns about `request-record-v1`. It reaches v1 only through v2's amend lineage and through `stop-candidates-v2`, an ancestor of the current v4. Re-running a step cannot clear it. | 1, 2, 3 | Fires on every run amended at §4.1. Known as P1-14, slice 9b item 9. In run 2 it warned on all three validations: the research plan was built on selection-v2 and request v4, and v5–v7 added only stop lines taken from that research, a speed and some minutes. In run 3 it warned on both plans, for the same reason: research was built on v3, and v4 and v5 added only stop lines and minutes. |
| X-02 | The skill says `spare_time_taken` has "no `stated` key of its own". `save-request --amend` refuses one without it (`amend_change_unaccounted`). | 1 | The skill or the tool is wrong. |
| X-03 | Research does not reach the rider's own stops. Twierdza and Tkalnia carry the researched OSM refs, yet show `researched: false`. The plan's `sources` hold only the 5 discovery records, and *Verified and leads* calls both stops "a lead, cites crowd_sourced". `worker_findings_reach_the_plan` passed regardless. | 1, 3 | A rider stop at a researched ref takes no findings without a settle. **Not repeated in run 2**: its rider stops were added after the merge, and both researched refs (Zamek, Pałac) carry `researched: true` and the worker sources. **Repeated in run 3, which rules that difference out.** Four rider stops sit at researched refs: Twierdza (operator site), Przystań. Tu, Pałac w Krzyżowej (settled by `settle-stop --place` after the merge) and Kościół Pokoju (added after the merge). All four cite only `osm-*`, and plan v2's `sources` are `osm-attraction-1` and `osm-food-1` alone. `worker_findings_reach_the_plan` passed. **Cause found and fixed, package 0.24.0** (2026-11-21): research reached a stop only through `adjust-variant` (`apply_adjustments`). With no adjustment, `save-plan` took the selected variant, proposed before research, unchanged. That is what separates the runs: run 2 adjusted, and runs 1 and 3 did not. The bug predates 8c: at 0.19.0, `_selected_days` already returned the selected variant when there was no adjustment. Fix: `save-plan` cites the newest merge on every stop by the place it took (`assemble.cite_research`), moving nothing; `worker_findings_reach_the_plan` warns on a stop at a researched place that cites none of it; the cited ids are the answered claims' only (D-64), since a candidate-level trading-Sunday calendar had "verified" Przystań. Tu. Replayed on scratch copies: runs 1 and 3 now cite research, and `claims_verified_or_leads` warns there on official pages with no testable period (Twierdza, Kościół Pokoju, Tkalnia), which HEAD hid. In run 2, Platforma widokowa and Pałac drop one source each, cited only beside `not_found` claims. |
| X-04 | The path hook refused the services worker's read of `workers/prefetch-002.json`, although the brief names it as the prefetch document. | 1 | D-91 allows only the page texts. Not seen in run 2: services read only a page text. |
| X-05 | The research cap fell from 40 to 23 between research plan v1 and v2, with nothing spent: "17 of 23 retrievals allocated". | 1 | Plan 1's allocation looks counted against plan 2. Not yet checked in code. |
| X-06 | Both workers got `worker_not_breadth_first`, and sights got `worker_claim_below_bar`. | 1, 2, 3 | In run 2 only sights got it: the castle had a second retrieval while 6 candidates had none. No `worker_claim_below_bar`. In run 3 both workers got it: sights deepened the fortress before 7 candidates had one retrieval, services Przystań. Tu before abc. |
| X-07 | The services worker set `retrieved_at` to `2026-11-21T00:00:00Z` because it had no clock time. | 1, 2, 3 | An invented time where unknown belongs (D-04). In run 2 both workers wrote round times (`19:30:00Z`, `19:45:00Z`) and said in their reports that they were approximate. In run 3 sights wrote `00:00:00Z` on all six of its sources and services wrote `19:44` and `19:45`. |
| X-08 | `rank-candidates` on a request carrying `declined_places` still ranks them (Sitarz stays #2). They are refused only at `save-research-plan`. | 1 | — |
| X-09 | A rider's meal line with no minutes took 14 min of effort share and raised `stop_time_below_effort_floor` (the floor is 20). An empty `rider.meal_minutes` means A-12's 30 elsewhere. | 1 | D-85 / A-12: which one a rider-placed meal takes. |
| X-10 | The rider said "exactly lock that" of a proposed stop. A matching `locked_decisions` line would make §3.1 read the same stop twice, so the lock was held as the stop line's quoted reply. | 1, 2 | How a lock on a stop line is written. In run 2 the rider said "lock that plan in" of the whole plan. No lock was written; it was taken as acceptance (X-15). |
| X-11 | Worker results are written outside the run, to `<run>-results/` (D-17, D-91, `.claude/hooks/worker-paths.py`). The directory outlives `close-run`, and neither the manifest nor a copy of the run carries it. | 1 | Proposed, not decided: an inbox inside the run, `workers/inbox/`, that the hook allows, the manifest leaves out, and `save-worker-result` deletes once it has validated a result. Run 2: `20261121T184954Z-single-day-alt-results/` again. Run 3: `20261121T192906Z-single-day-results/` again. |
| X-12 | Every backup in the report's *Backups between stops* reads "0 min out and back", which does not help a rider choose between them. | 1, 2, 3 | A-20. In run 2 nearly every backup reads 0–2 min. In run 3 all read 0–2 min, and most are unnamed (`shop=convenience`, `amenity=bar`). |
| X-13 | The coordinator opened `stages-v1.json` by script (for issue codes), `manifest.json` (4 times, tracing X-01) and both worker results (for the report's register). It also quoted a rough timing it worked out itself at §1. | 1, 2, 3 | The compact-response and D-94 view checks. Run 2 opened `prefetch-001.json` (15.7 KB, for the `first_line`s), `plan-v1.json` (12.5 KB, for the report), `stages-v1.json` (for `daylight`) and `validation-001.json` by script. It gave a sunset of "around 16:00" from memory at §1, before `propose-stages` computed one (D-75), and it worked out "the last 28 minutes after sunset" in plan v1's judgement (D-13). Run 3 grepped `stages-v1.json` for `daylight` (G-2) and read `plan-v1.json`, `sources-001.json` and both worker results for the report (G-3, G-8). It quoted figures it worked out itself: "sunset around 15:50" from memory at §1, "roughly a 7-hour day", "about 1 h 38 min" of room at §4.1, "about 40 minutes" freed at §5, km 32.3 for "half point", and "53 min before dusk" in report v1, which was removed before the rider saw it. |
| X-14 | The sights worker never fetched the fortress's hours page, although the operator's home page linked to it. It spent retrievals on low-value places (Lapidarium, Miejsce Hrabiowskie), and the rider's key question stayed open. Both workers ran on `claude-haiku-5-5`. Whether that is the model or the brief (nothing marks which claim matters most) is not established. | 1, 2 | To be checked by slice 9's controlled research-worker tests, with the model as an axis. Not to be decided from a driven run. In run 2 (Haiku again) sights spent 6 of 12 retrievals on searches that found nothing, and Pałac Kornów got none (`quota_spent`). No candidate got hours or a visit length. Run 3 (Haiku again): the fortress operator's page gave the tour forms and a booking link, but no Sunday times or length. 6 of 12 sights found nothing (a pond, a viewpoint pavilion and an energy centre among them), and Jezioro Bielawskie got no retrieval (`quota_spent`). |
| X-15 | **The run was closed on a version the rider had not seen.** The rider wrote "make 5min stops into 10min, and propose something at end of route. Other than that lock that plan in", then picked the Żabka over the proposal. The coordinator then built v3 (its own choice of Żabka, new times, Zawonia at 22 min) and validated, exported and closed it in one turn without asking. The owner's words: "why run was closed with changes I didn't approve?" | 2 | The skill's §10 asks for acceptance before closing; nothing checks it. Proposed, not decided: the last `save-plan` before `close-run` is shown and accepted again, and a test fails where `close-run` follows a `save-plan` with no rider turn between them. **Not repeated in run 3**: plan v2 was shown with its open question, and the run was closed on the rider's reply. X-27 is the same failure one step earlier. **Left out of slice 8c** (owner, 2026-11-21): not consolidation, and fixed with the other skill items here (X-15, X-27, X-28, X-29). |
| X-16 | **A rider's stop absorbs the rule break beside it (D-85), and the place that break was settled to goes without a word.** In v2, three settled places (shelter km 19.5, bus stop km 48.0, Dwór w Siedlcu km 82.7) were dropped. In v1, the coordinator's §5 message offered Skarszyn and Kornów as break places, and in the same message proposed two visits whose lines moved those breaks out of reach. Only `save-plan`'s `settle_not_carried` reports it, 6 times over the run. The rider was told afterwards. | 2 | Recorded as a lesson in the run's notes. `propose-stages` could name the settles a new line makes unreachable before the rider is asked. |
| X-17 | **`spare_time` was empty in every proposal**, although v2 and v3 ended 1 h 46 min and 1 h 29 min before the rider's soft 17:00 (`preferred_finish_time`). So the D-68 question was never asked; the coordinator offered the room in prose. | 2, 3 | Not checked in code: whether D-68 reads only `max_finish_time`. Run 3: empty in all five proposals, with a soft 16:36 against finishes of 14:58 to 15:47. |
| X-18 | **"Meal breaks at shops" has no typed field.** `break_every.prefer` covers the breaks, not the meal. The words went to `stop_preferences`, and the meal at km 31.9 stayed a position in a 26 km stretch with no shop. | 2 | A-19 / D-88: whether a meal takes a `prefer`. |
| X-19 | **"Finish before dusk" has no field** (D-75 leaves a daylight rule undecided). The coordinator made it a worked-out `preferred_finish_time` of 16:32 from the computed civil dusk. The rider then said "I said soft 17:00 nothing about dusk, so ignore dusk", although their reply had read "soft 17:00, finish before dusk". The question had offered the two as alternatives. | 2, 3 | Partly the question's wording, partly D-75's open daylight rule. Run 3: «Before dusk, but not a hard requirement» took a request version of its own (v2), worked out to 16:36 from `stages-v1`'s civil dusk, which had to be read by script (G-2). |
| X-20 | **A rider stop's minutes were replaced without asking.** The line "then also Dino in Zawonia" was read at 15 min. After the fold it became 20 min (the meal mark), then 22 min at `minutes_origin: effort` once the rest mark folded in too. The rider did not see that the stop had changed. | 2, 3 | D-85: the longer length wins. Related to X-09. Run 3: the rider's «Allocate 10min for Twierdza and Fort each» gave Fort Ostróg 18 min (`minutes_origin: effort`), because the 1-h rest mark folded into it. No issue was raised. The coordinator noticed and asked, and the rider kept 18, but the request line still says 10. |
| X-21 | **A reading's minutes were taken from a line that does not state them.** "then also Dino in Zawonia" holds no figure; 15 came from the line before ("plan stop for supply 15min in Dino in Żmirod"). `StopReading.minutes` says "read from this line's own words", and nothing checks it. | 2 | With G-5: a reading that names its line by index could also say that its minutes come from another line. |
| X-22 | **`save-request` refused a draft over list-or-string shapes**: `stop_preferences` is a list and `notes` a string, and the coordinator had them the other way round. The example shows neither field. | 2, 3 | G-1. Run 3: `stop_preferences` written as a string, refused. |
| X-23 | **The ranking hid what the rider asked for.** The rider's must-see, Twierdza Srebrna Góra, ranked 103 of 164. Kościół Pokoju w Świdnicy (UNESCO) was absorbed into `cluster-km-64-64.651`, represented by Stara synagoga. Both reached research only as departures the coordinator wrote. The top 12 held an unnamed-kind natural spot (Sitarz), a penance cross and two minor OSM objects with no web presence. | 3 | D-78 / D-87: a `mandatory_stops` place is not lifted by the ranking, and a cluster's representative is not its most notable member. |
| X-24 | **A town read as a `settlement`-category place, and the refusal did not say why.** The coordinator wrote `name: "Srebrna Góra", category: "settlement"`. The skill and D-83 put a town in the reading's `settlement`, and the resolver leaves label categories out of the match on purpose. The reason "No place in the pass is called 'Srebrna Góra' as settlement" read as a failed match, so the coordinator settled it by hand. | 3 | A coordinator error, first recorded as a matching bug. **Message fixed, package 0.24.0**: a label category's unresolved reason now says the label is no stop's match and where a town goes (D-83). Replayed on run 3's v4 readings: same outcome, new reason; runs 1 and 2 unchanged. Separately and as specified: "Pałac w Krzyżowej" did not match the pass's "Pałac" (no substring match). |
| X-25 | **`validate-plan` and the plan disagree on the day's end.** `hard_limits_respected` puts the end at 16:39; plan v2's `day_end_time` is 16:47. `validate.py` recomputes `riding_time_h` from the speed model without the stops' `detour_min`, about 7.8 min here, which `propose-stages` counts (D-86). | 3 | One of the two is wrong. A check that recomputes a figure the plan carries can disagree with the plan it passes. |
| X-26 | **The services result was refused** over `candidates[*].kind` (`restaurant`, `shop`), which is outside the vocabulary (`food`, `resupply`, …). The coordinator relabelled it by `sed` and saved it again. | 3 | A worker-written field fixed by the coordinator. The example or the contract should show the vocabulary. |
| X-27 | **The coordinator answered the rider's challenge and went on in the same turn.** The rider asked «"Ride past everything else on the way" why this is a suggestion?». The coordinator answered, then saved v4 with its own pick and built and reported plan v1 before the rider could react (owner: "got answer but no option to react"). | 3 | A rider's question about a proposal ends the turn, with the options laid out. Neither the procedure nor the skill says so. The same shape as X-15, earlier in the run. **Left out of slice 8c** (owner, 2026-11-21): not consolidation, and fixed with the other skill items here (X-15, X-27, X-28, X-29). |
| X-28 | **The coordinator filled an open choice itself, and the proposal clustered the stops.** For «+20 for something interesting close» it picked Srebrna Góra village. With the 1-h rest break placed at Fort Ostróg (km 17.8), 1.7 km before the rider's fortress stop (km 19.6), the mark did not fold, being outside A-18's 15-min window. Plan v1 held three of four stops in km 17.8–22.8. The rider corrected it: «most stops are planned in first ~22km, this is not right». | 3 | A rider-visible pick is asked or offered, not taken. Whether a rule mark should fold into a rider stop just beyond its window is D-85's. |
| X-29 | **Nothing happens while research runs** (owner: "what can happen while waiting for research results?"). Run 3 spent a §5 round afterwards asking the tour length that research did not find, and the stop pattern question came only at §10. | 3 | Proposed: a §5 step "while the workers run", asking what does not depend on research: a fallback length for a visit no source may state, how the stops are spread over the day, and the choices the rider left open. |
| X-30 | **The date's trading rules are unknown to the code.** 22 Nov 2026 is a non-trading Sunday. OSM maps the Dino at km 34.1 as open Mon–Sun 06:00–23:00. The services worker established the closure from zielonalinia.gov.pl, but only for the three candidates it was given. | 3 | `hours` from OSM reads open on a day when the law closes most shops. |
| X-31 | **`stated.mandatory_stops` is one string for every line.** With five lines, each with its question and reply, the quotes are joined by `\|` in one string, which cannot be read back per line. | 3 | Related to G-5: a line could be keyed by index. |
| X-32 | **A re-rank refetches the whole prefetch, and a chain store's page is stored whole each time.** The re-rank after §4.1 required a second `prefetch-references` (`research_prefetch_other_ranking`), which fetched all 20 references again. marketdino.pl, linked from a Dino shop candidate, is stored twice at 834,554 bytes (`prefetch-raw-website-1-9-001.html`, `2-9-001.html`): 1.6 MB of the 6.1 MB prefetch layer, and about 25 of its 50 s. Run 2 holds the same page once. | 2, 3 | A cache across prefetch passes, as discovery has across runs, would answer the second pass. A chain's corporate site says nothing about one shop. |

## Cost factors (coordinator)

**Method** (all three runs, recomputed 2026-11-21): from the session's
`.jsonl`, main chain only (`isSidechain` false), a call is a unique assistant
message id. Its context is `input_tokens` + `cache_read_input_tokens` +
`cache_creation_input_tokens`. The close is the first call whose tool use
holds `close-run`. Growth per call is (context at the close − at the first) ÷
(calls − 1). Schema reads are `transcript_stats`' *tool schema* classes, piped
or not; a combined command counts whole, so each run's figure includes the one
call that also printed procedure/request.md (5.8 KB).

Run 1: 58.9k tokens at the first call and 167k at `close-run` (call 68),
growing about 1.6k a call. Summed over the 68 calls to the close it read 8.0M
tokens of context, mostly from cache, and 44.5k tokens of output. **Corrected
2026-11-21:** this paragraph said 194k at the close (call about 70) and 1.9k a
call; the transcript holds 167k at call 68. Its split of the growth, half tool
results and half the coordinator's own output, was not recomputed.

Run 2: 58.8k tokens at the first call and 215k at `close-run` (call 87),
growing about 1.8k a call. Summed over the 87 calls to the close it read
12.0M tokens of context, and 68.8k tokens of output. It ran inside the
development session again, so no comparison without the development
instructions.

Run 3: 58.9k tokens at the first call and 188k at `close-run` (call 81),
growing about 1.6k a call. Summed over the 81 calls to the close it read
10.2M tokens of context, and 62.9k tokens of output. Again inside the
development session.

| Id | Factor | Run 1 | Run 2 | Run 3 | Note |
|---|---|---|---|---|---|
| C-1 | **The fixed load.** It is re-read on every call. Most of it is not planning: the harness's system prompt and tool definitions (the Artifact and Docs tool texts, the MCP instructions, the skills list), the development instructions (CLAUDE.md, AGENTS.md, communication-style.md, self-review.md, the memory index, about 7k), and the skill (about 10k). | 59k × 68 calls ≈ 4.0M, about half of 8.0M | 59k × 87 ≈ 5.1M, about 43% of 12.0M | 59k × 81 ≈ 4.8M, about 47% of 10.2M | `/plan-trip` runs inside the development session. To try: an entry point that loads no development instructions. **A planner environment** (owner, 2026-11-21): the development instructions are the small part of the 59k (about 7k; the skill about 10k). The rest is the harness: the Artifact and Docs tools, the MCP instructions, the skills list, memory, the IDE context. An environment of its own would drop all of that: development rules, memory, connectors, unrelated skills, and the Artifact and Docs tools if the report stays a file. At a fixed load of about 20k instead of 59k, runs 1–3 would each read about 2.6–3.4M tokens less to the close. The workers (4.9–5.6k at the start) would gain too, if they carry the development instructions (future.md § *Whether development instructions reach a planning worker*). It is harness configuration in `.claude/` (AGENTS.md § Code boundaries), never `src/`. Two shapes: a `planner/` working directory with its own CLAUDE.md and settings and no MCP servers, running the same package; or an Agent SDK entry point. Measure first: one run in it, against these three. |
| C-2 | **The number of calls.** Each re-reads everything accumulated so far. One command per call, plus the filter scripts (§ Tool gaps). | 68 calls to the close | 87 calls to the close. Three §10 rounds, each a `save-request` → `resolve-stops` → `propose-stages` → `select-variant` → `adjust-variant` → `save-plan` → `validate-plan` → `export-days` → `save-report` chain of about 10 calls | 81 calls to the close. Four request rounds after v1 (dusk, §4.1, §5, one §10), each a `save-request` → `resolve-stops` → (`settle-stop`) → `propose-stages` → `select-variant` chain; one §10 round through `save-report` | Folding calls saves more than shrinking a response. Schemas, for comparison, came to about 6k tokens carried for the rest of the run, about 0.3M (4%). |
| C-3 | **A worker's reasoning before it writes.** A worker's input is cheap: it makes few calls and starts at about 5k. Its fixed load is the contract (`research-worker.md` 17.4 KB, `source-records.md` 3.1, the example 1.5), the brief (2.4–7.7 KB), a prefetched page (6–12 KB) and the web (7–30 KB). The cost is the turn that writes the result. | Sights: 6 calls, 5.6k → 76k, 0.20M summed, 41k output, 31.6k of it in one turn for a 15.5 KB result (about 27k reasoning). Services: 9 calls, 4.9k → 43k, 0.22M summed, 16k output, 11.5k of it in the writing turns. | Sights: 7 calls, 5.6k → 88k, 0.28M summed, 50k output, 21.9k of it in the writing call for a 15.7 KB result (about 18k reasoning), and 23.0k in the two calls before it. Services: 7 calls, 4.9k → 41k, 0.17M summed, 16k output, 5.3k of it in the writing call for a 6.4 KB result (about 3.7k reasoning). | Sights: 6 calls, 5.6k → 73k, 0.20M summed, 42k output, 25.6k of it in the writing call for a 15.0 KB result (about 22k reasoning), and 12.9k in the two calls before it. Services: 7 calls, 4.9k → 44k, 0.15M summed, 23k output, 15.1k of it in the writing call for an 8.2 KB result (about 13k reasoning). | Output costs well above cached input, so this turn outweighs every input item. Across runs 1–3 the writing call is 44–77% of sights' output (77, 44, 60) and 33–72% of services' (72 over its writing calls, 33, 66). Method (runs 2, 3): a call is a unique assistant message id in `subagents/agent-*.jsonl`; context is input plus cache read plus cache creation, summed per call; the result is the `Write` content's bytes; reasoning is the writing call's output minus the result at bytes ÷ 4. Halving `research-worker.md` would save about 15–20k of input per worker. Tracked as slice 9 § *A benchmark for the research workers*. Services also read `worker-result.schema.json` (6.8 KB) despite the example, the same pattern as G-1. |

**The next run measures these.** For each one, record:

- the context at the first call, split into harness, development instructions and skill where the transcript can say so;
- the calls to close, and the context summed over them;
- the growth per call.

If it can be arranged, run once with the development instructions out of the
session for comparison.

## Tool gaps (filters the coordinator wrote)

Run 1 measured from the transcript: 29 scripted calls returned 76 KB of the
300 KB all shell results returned. Their bytes are small, because each script
already filtered. What they cost is turns: each one is an extra turn
re-reading a context of 100k–190k tokens.

| Gap | Calls, KB (run 1) | Run 2 | Run 3 | Why kept |
|---|---|---|---|---|
| G-1 `schema` read in pieces: no `--example` for `stage-selection`, `stop-readings`, `research-plan`, `day-judgement`, `plan`, `request-amendment`; and the parts of `request-record` its example does not show (`DailyLimits`, `RiderFacts`, `RiderPreferences`, `SpareTimeTaken`) | 9, 22.8 KB (corrected 2026-11-21 from "10, about 20–25" to the *tool schema* count) | 11, 22.2 KB (`stage-selection`, `research-plan`, `stop-readings`, `stage-adjustment`, `plan`, `day-judgement`, `request-amendment`, and `request-record`'s `DailyLimits`, `RiderFacts`, `RiderPreferences`, `TripRequest`) | 8, 19.8 KB (`request-record`'s four classes, `stop-readings`, `stage-selection` after `--example` was refused with `no_example`, `research-plan`, `plan`, `day-judgement`) | The heaviest. Fix with examples for every draft, or `schema --def <Class>`. |
| G-2 Per-day issues (`stop_time_below_effort_floor`, `break_absorbed_by_rider_stop`) are only in `stages-v*.json`, not in `propose-stages`' response | 2, 4.9 | 1, 4.1. `stages-v1.json` was opened for `schedule.daylight` (the response's days carry `sunset` only, not sunrise or civil dusk), for `spare_time` and for the issues | 1, grep of `stages-v1.json` for `daylight`, to derive the «before dusk» finish (X-19) | Correctness: a §4.1 question is missed unless the coordinator goes looking for it. |
| G-3 *The plan* section of the report is written from `plan-v*.json` by hand: arrivals, minutes, daylight | 1, 3.1 | 1, 12.5 (`plan-v1.json` projected for the report). The *The plan* section was written by hand three times, once per report version | 1, 3.9 (`plan-v1.json` projected). Written by hand twice, by a Python script with the figures typed in, and reused for v2's other sections | Correctness: a figure copied by hand is what D-13 says no check catches. `save-report` could write the table, as it writes *Backups*. |
| G-4 Lineage traced through `manifest.json` to explain `plan_inputs_are_current` | 5, 15.7 | 1, 2.9 (`validation-001.json`'s detail) | 0; `validation-002.json` (1.7 KB) and `validate.py` read for X-25 instead | Gone with X-01, or the check's `detail` names the path it followed. |
| G-5 `mandatory_stops` lines copied verbatim by script into the readings and the amendment | 3, under 11.5 | 4: the lines were rebuilt by script from `request-record-v5` and `v6` for amend-5 and amend-6, and the readings edited by script | 2: the readings for v4 and the amendment and readings for v5 rebuilt by script from `request-record-v4`'s lines | Correctness risk, not cost: a retyped line drifts. A reading could name its line by index. |

| G-6 The `days[*].stops[*]` projection that `--field` cannot express (dropped after run 1, repeated) | 1, 2.4 | 10, about 30: every `propose-stages` and `adjust-variant` response saved to a scratch file and projected to one row per stop | 6, about 20: all five `propose-stages` responses saved to scratch and projected, plus `plan-v2`'s stops for the report | The most frequent filter of runs 2 and 3. `--field` with a wildcard, or the response's `days` rows as a compact table |
| G-7 Prefetch `first_line` joined to the ranking (dropped after run 1, repeated) | 1, 2.6 | 2, 15.7 (`prefetch-001.json` read whole) | 2, 3.9: the saved `prefetch-references` response walked for `first_line`s | §4.1's question needs a first line for each name. `rank-candidates` or `query-ranking` could carry it |
| G-8 Worker sources for the report's register (dropped after run 1, repeated) | 1, 2.8 | 1, about 3 | 2, about 3 (`sources-001.json` and both worker results) | `save-report` could write the register's research rows, as it writes *Verified and leads* |

Still dropped: the 1 km route profile (2.4 KB), not read in run 2.

## Coverage of the run checks

Legend: ✓ exercised, ½ partly exercised, — not reached.

| Check | 1 | 2 | 3 |
|---|---|---|---|
| D-68 spare time | ✓ `ask` answered with figures and places. No §5 proposal of where the minutes go, and `spare_time_not_placed` not triggered. | — `spare_time` empty throughout (X-17). | — `spare_time` empty throughout (X-17). |
| D-55 carry across an edit | ½ Negative branch only (`stop_decision_not_carried`). | ½ The Dino Żmigród settle was carried (`carried`) across v3 → v7. The edited palace lines re-matched by name, so `stop_decision_carried_across_edit` did not fire. | ½ A position settle carried v1 → v2, where the line was unchanged. Every edit appended words to a line, so `stop_decision_not_carried` fired twice, as specified for a changed line. |
| D-72 lock / release | — (X-10). | — (X-10, X-15). | — |
| A-18 area-based | — | ½ Selected three times, its stretches judged through `query-break`, never put to the rider as a choice. | — Produced in all five proposals, never selected or offered. |
| D-90 sourced duration | — (no `visit_minutes` found). | — (no `visit_minutes` found). | ½ No `visit_minutes` found. A researched visit with no figure was ridden past at 0 (`minutes_origin: none`) in v1–v3; the rider then gave the minutes. |
| D-89 | ½ `only_service_removed` only. | ✓ `only_service_removed` (the Dino at km 65.1) and `settle_not_carried` at `warning` (X-16). | — No settle by adjustment. The 2-h break at Pałac w Rudnicy folded into rider stops in v4 without a word (X-16's shape, no issue to raise). |
| A-20 backups | ½ (X-12). | ½ (X-12). | ½ (X-12). |
| A-12 default day | ½ (X-09). | ½ The rider set the rhythm ("Stop for rest about every 1h") and kept the effort model's lengths. Rests came out at 12, 15 and 22 min as rider stops absorbed the others. | ½ The rider set 5 min/h with climbing on top (A-12's 5 per 200 m). Breaks came out at 18 min; a rider stop of 10 took 18 (X-20). |
| D-67, D-86 | ½ Declined places were research candidates, not breaks. The day's three ends were quoted correctly. | ½ The tower was declined through `declined_places` and the break settled elsewhere, not through the `decline` adjustment. `end_arrival`, `finish_time` and `day_end_time` were quoted correctly, the Żabka after the ride included (D-39). | ½ No decline. The three ends were quoted correctly, the Świdnica walk as off-ride time (D-39); detours were visible (Kościół Pokoju 5 min). X-25 disputes the end. |
| A-19, D-54 | — | ½ `rider.meal_minutes: 20` with `minutes_origin: rider` ✓; `prefer: [supplies]` not reached (X-18). | ½ `rider.avg_speed_kmh` and `rest_minutes_per_hour` stated; the meal was a stop line, so no `meal_minutes` and no `prefer`. |
| 0.19.0 examples | ✓ `request-record --example` copied. The other drafts' schemas were read in piped pieces, about 18 KB. | ✓ `request-record --example` copied; the other drafts' schemas read in pieces, 22 KB (G-1). | ✓ `request-record --example` copied; `stage-selection --example` refused (`no_example`); the other drafts read in pieces, about 20 KB (G-1). |
| Compact responses | ½ (X-13). | ½ (X-13). | ½ (X-13). |
| D-94 brief by `ref` | ✓ | ✓ No refusal; the prefetched citations resolved from the run (`worker_citation_resolved_from_the_run`). | ✓ No refusal; prefetched citations resolved from the run. A new refusal on `kind` (X-26). |
| D-94 views | ✓ `query-ranking` and `query-research` used, though the register was built by script. | ✓ `query-ranking --name` (11 calls) and `query-research` used; `--from-rank` not used. The register was built by script again (G-8). | ✓ `query-ranking --name` (12 calls) and `query-research` used; `--from-rank` not used. The register was built by script again (G-8). |
| Report: ascent filter, straight-line gaps | — | — | — Neither mentioned in the report. |
