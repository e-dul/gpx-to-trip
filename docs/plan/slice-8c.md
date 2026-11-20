# Slice 8c — the second consolidation: a lighter development session, a lighter planning session, then the code structure

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-14) so the commitment survives the session that made it. It runs
before slice 9 (PLAN.md § Slice order), as the consolidation slice the cadence
in PLAN.md § Planning the next slice calls for; that section also
names the registers to read and the shape this file takes once it is designed.

## Why it is a slice

The documents both sessions load have grown back since slice 7g
(docs/plan/history.md) consolidated them, and docs/plan/engineering.md, which
7g left out, grew with its done items still in it. Triaging it means deciding
item by item, and some items are code: refactoring that changes no product
behaviour, which is why it was moved out of 7g's documentation slice and into
this one.

Measured 2026-11-20, in bytes with tokens as bytes ÷ 4:

| Document | Lines | Bytes | Was |
| --- | --- | --- | --- |
| docs/specification.md | 3,702 | 227 KB, 96 `D-` | 3,434, 205 KB, 92 `D-` (11-18) |
| docs/trip-planning/procedure.md | 1,198 | 72 KB | 1,146, 69 KB (11-18) |
| .claude/skills/plan-trip/SKILL.md | 893 | 50 KB | 806, 44 KB (11-18) |
| SKILL.md + procedure.md | | 122 KB | 96.5 KB at 7g's close, against its 100 KB target |
| docs/development.md | 1,008 | 65 KB | |
| QuickStart.md | 1,238 | 62 KB | |
| PLAN.md | 821 | 45 KB | |
| docs/executive-summary.md | — | deleted 2026-11-20 | 630, 29 KB |
| docs/plan/engineering.md | 1,506 | 93 KB | 2,052 before the first triage pass (11-20) |

## Order of the work (owner, 2026-11-20)

Three parts, in this order. The aim of parts 1 and 2 is selective reading:
each split leaves documents a reader takes one at a time, for the task at hand,
and a reading list says which task needs which — not smaller files still read
whole.

Two items were tied to part 3 and now come first. The architecture document
(1.7) is written from the modules as they are; its one-line-per-module list is
rewritten when the `models` and `cli_*` splits land (3.2). The compact schema
rendering (2.3) is generated from the models wherever they live, so it does not
wait for the split; only its comparison against reading a topic's module does.

## Part 1 — a development session lighter, and the documents

1. **The triage of docs/plan/engineering.md.** Each item is deleted if done,
   sent to the slice that fixes it or to docs/plan/future.md if open, or kept
   as a design note with the slice that will need it named. **First pass done
   2026-11-20**: the done items, the notes slice 8d closed (P14's remainder is
   in § *What slice 8d left out of stop placement*), the decided Overpass
   notes, the declined decision register, and the items duplicated in this
   file or in slice 9b deleted; 2,052 → 1,506 lines. **Second pass done
   2026-11-20** (the owner's marks, each `[DONE?]` checked against the code):
   1,506 → 873 lines. Done items deleted; open ones moved to
   docs/plan/future.md § Engineering, not scheduled; the evaluation register
   to slice 9; the audit agent and the report-prose check to slice 11; the
   runtime sketch's remainder and the documentation checklist dropped.
   **Triage done 2026-11-20.** Left in engineering.md: the open items, each
   checked against the code; the stale code-structure notes, which 3.1
   decides; the tools the coordinator still works around, in the tooling-gap
   sections. The next triage is the next consolidation's (PLAN.md § Slice
   order).
2. **PLAN.md reviewed again for smaller tasks** (owner, 2026-11-16). **Done
   2026-11-20** (the owner's marks): 822 → 564 lines; the completed milestones
   and the state-of-the-code section cut, the naming convention ticked
   (verb-first, kept), the open items of §4 and §5 given to slices 10, 11 and
   9, § Next action distilled. The next review of PLAN.md is 9a's and 9c's.
   The one task it left here: §3.5's `command` on an unrecognised flag, still
   `gpx-to-trip` (checked 2026-11-20).
3. **The development session's fixed load.** CLAUDE.md § Orientation repeats
   AGENTS.md's reading list; keep one and cite it. docs/executive-summary.md
   (29 KB) deleted 2026-11-20 (docs/plan/history.md), its overnight-suggestion
   contents moved into R-04. An active slice file holds its design and
   its working log (slice-8b.md reached 32 KB); what is done moves to
   docs/plan/history.md when the slice closes.
4. **Code and schema text cite the specification, never a slice** (P1-24,
   P1-25, pass 8b-1). 212 references to a slice or `docs/plan/` under `src/`
   against 439 to `D-` (2026-11-20; 165 against 385 on 11-18, so still
   growing). They reach the runtime agent through `schema --model` (6 of 8
   schemas checked on 11-18: "slice 8a part 3", "slice 8b decision 8", "(task
   7)"), and run artifacts carry internal numbering ("(stage 3)" in every
   prefetched source's `limitations`; `ranking.py`'s funnel comments). A slice
   file is deleted when it closes, so the citation dies with it. **The rule**
   in docs/development.md § conventions: code and schema text cite
   `R-`/`A-`/`D-`/`L-` or a procedure section. **A test** in `tests/repo/`
   fails on `slice[- ]?\d`, `docs/plan/` or an internal "stage N" anywhere
   under `src/`. **One sweep** of all of them (e.g. `_stop_name` in stages.py,
   citing "slice 8b task 2" and "(task 9)"). Seven of them — cli_stages.py,
   stops.py, four tests in `tests/cli/` and slice-11.md — cite this file's
   § *Top priority*, the 0.6.0 tools, deleted 2026-11-20 as done; their
   record is D-42 (amended 2026-11-17) and the `break_id` entry
   (specification.md, about line 2422). Where a reference carries a reason
   no specification entry holds, the `D-` entry is written first. Before 5,
   whose rewrite of citation paths it precedes.
5. **The specification by topic, behind an index.** Consolidate, or split into
   smaller documents by topic (stages, stops, research, request, validation)
   with an index, so the developer reads the topic a change needs.
   docs/documentation.md's layering rules and the `D-` ids hold whichever shape
   is chosen, and the citation paths are rewritten with it. The procedure takes
   the same topics in 2.2, so the two are split to one list of topics.
6. **QuickStart.md split: a tools manual takes the commands.** About 1,090 of
   QuickStart.md's lines (§ Commands, 70–1162) describe the commands' responses
   by hand. They move to a tools manual of their own (e.g. docs/tools.md): the
   response envelope, then one section per command, generated from the
   commands' help and schemas so it cannot drift from the code, and paired with
   the generated schema rendering (2.3). QuickStart.md keeps requirements,
   install, verify, the example input and one run end to end. The manual also
   takes what docs/development.md says per command — § cli (742–870) and the
   command half of § Adding a tool — so development.md cites it. Neither the
   skill nor the procedure cites QuickStart.md (2026-11-20); the runtime agent
   reads `--help` and `schema`, which the manual is generated from.
7. **An architecture document that organises what is already written.**
   docs/development.md is mostly one section per module (about 800 lines) that
   restates the module docstrings; the rest of the architecture is spread over
   procedure.md, QuickStart.md and the specification. A new
   docs/architecture.md gathers it and cites each source rather than restating
   it: the dependency direction, one line per module citing its docstring. Its
   one addition (owner, 2026-11-20) is **the flow of a run** as a chain of
   blocks of two kinds — a tool (the command, the modules behind it) and an
   *LLM decision* (the procedure step, cited, not restated) — each naming the
   data it is derived from and the document it writes, with a rough size for
   each, so the chain shows where the coordinator's and the workers' context
   is built. The sizes come from the run statistics tool (2.1), measured on
   named runs; until it exists, from 8d's closing run by hand.
   docs/development.md keeps how to work on the code: layout, conventions,
   adding a tool, testing. docs/documentation.md's layers name the new
   document.

## Part 2 — a planning and research session lighter

1. **A baseline first: what a run holds and what it spent.** Nothing yet
   records either, so no cut can be measured. The second route's second run
   reached about 230k tokens: about 45k fixed (procedure.md read whole, the
   skill, seven schema dumps), an unfiltered places dump of about 8k, stages
   and plan dumps of about 15k across three rounds, and about 25k for the
   correction; the confirmation run on 0.5.0 could not measure the
   coordinator's context at all, and its two workers reported 65k and 41k
   tokens in their completion notices. What grows with the route is
   discovery's bins and gaps, the places listing (`places-001.json` 411 KB for
   1489 places), the stage document (`stages-v*.json` about 110 KB a day) and
   every correction round. Two figures:
   - **What it spent:** the harness's own session usage, read at close and
     recorded as a note (docs/plan/engineering.md § *Profile where a run's
     tokens go*).
   - **What there was to spend it on: a run statistics tool** (owner,
     2026-11-20). Given a run directory or a list of them, the size of each
     data layer — per document kind (request, places, ranking, briefs, worker
     results, merged candidates, stages, plan, validation), per version, in
     bytes and as bytes ÷ 4 — and which were read by the coordinator or a
     worker, where the event log can say so. It justifies a cut by figures
     across runs rather than one run's measurement, gives the architecture
     document its sizes, and re-measures after each change. A development
     script beside `scripts/state_summary.py`, not a package command: the
     runtime agent has no use for it (assumption, to revisit if a run should
     record it). It takes in the event log's aggregate — calls per command,
     durations, response sizes, recurring issue codes — which
     docs/plan/engineering.md carried as its own item until 2026-11-20.
2. **The procedure and the skill by topic.** The planning load is 122 KB
   against the 100 KB 7g met (96.5 KB at its close) and the first 70 KB target
   it stopped short of, because the rest was procedure §6 (14 KB) and §4
   (8 KB), the contract text. The procedure is split to the topics of 1.5 with
   an index; the skill, which restates steps of the procedure, keeps the order
   of the steps and links to each topic, so the coordinator reads the topic a
   step needs. Trimming without losing detail: the restatements of `D-` rules
   (cite the id), prose for steps the skill does not run (§7), what the tools
   already enforce. No §9 obligation lost; re-measured by the same method.
3. **A compact schema rendering.** `schema --model` returns pydantic's JSON
   Schema: `stage-adjustment` 50 KB as a response, `request-record` 21 KB,
   `worker-result` 17 KB, and `workers/contract/worker-brief.schema.json`
   17 KB per run (11-18). About half is descriptions; the rest is
   `anyOf`-with-null, titles and `$ref` scaffolding. The owner's view: the code
   is the compact form, and after `models` is split by topic a worker could
   read its topic's module. Measured against that: the source of the classes
   behind `WorkerResult` is 14 KB against a 10 KB compact schema, and
   `StageAdjustment`'s 28 KB against 31 KB, because the source carries
   validators and docstrings a writer of the document does not need. The
   smaller form is likely neither: a rendering generated from the models — one
   line per field, type, required or not, one-line meaning — kept as the single
   source by being generated. Built here; compared against a topic's module
   once 3.1's split exists, by the same method on the same models.
4. **What a research worker reads.** Every worker pays it again in every run:
   docs/trip-planning/research-worker.md (16 KB), its agent definition (3–5 KB),
   which repeats parts of that contract, the two contract schemas (17 + 15 KB,
   beside a 2 KB example), and a brief that embeds `contract`, `ranking`,
   `research_plan` and `sources` — 78 KB before the first retrieval in pass
   8b-1's run, the brief 22.6 KB of it. Measure which brief fields a worker
   uses, whether it reads `prefetch-00N.json` and `merged-candidates` (about
   22 KB each) whole or only its own candidates, and keep in the agent files
   only what belongs to their topic. Say in the contract what a brief
   deliberately leaves out: the category gaps touching the span (the services
   worker reads them from `places/places.json` by its own definition) and the
   limits bearing on a stop's duration (the coordinator's to apply) — never
   decided, noted when the runtime sketch was retired. **The writing side**
   (moved from docs/plan/engineering.md): composing the result costs more
   than reading the brief — the result-writing turn was 33k of 56k output
   tokens for sights on slice 8a's first run, and 36k of 58k on its second
   after 0.10.0's worked example and checklist, the schema still read; 0.11.0
   names the example in the brief (D-79). docs/plan/slice-9.md § *A benchmark
   for the research workers* measures it; 2.1 supplies the figures. **The
   brief's schema** (P1-21 d):
   research-worker.md already says to open it only where a field is unclear;
   what is left is whether `prepare-briefs` still writes it to every run
   (`BRIEF_CONTRACT`, cli_plan.py) and whether workers open it — 2.1 says.
5. **Derived data generated when asked, not always serialised** (owner,
   2026-11-20; to consider). Each run writes versioned data at every step, and
   part of it is redundant: derivable from the inputs and the earlier versions,
   and pushed into context by every response or every read. The trade-off, per
   data layer: store and return it every time, or keep only what cannot be
   derived and compute the rest when a step asks for it (`query-break` and
   `query-places` are that shape). What decides it is what a run must keep to
   be checked and replayed (the decisions and the inputs they read) against
   what is only a view of them. 2.1 shows which layers are large and
   redundant; docs/plan/engineering.md § *Tooling gaps the 8a run exposed* and
   § *Preprocess the run's large documents in the tools* hold cases already
   measured. **The first two views** (moved from docs/plan/engineering.md
   § *Tooling gaps the 8a run exposed*, run `20261118T073335Z-single-day-alt`),
   ordered by what 2.1 shows:
   - **A ranking view.** `rank-candidates` returns the top 15 of each topic.
     Finding ranks 16–29 to refill the slots the rider's "fewer ponds" freed,
     and why a named viewpoint (Platforma widokowa) was absent, took two
     scripts over `ranking-v1.json`: it sat in cluster `cluster-km-24-25`,
     represented by the museum. Wanted: the whole order per topic, and per ref
     its rank, cut reason, cluster and representative. `query-places` already
     has the shape (`--name`, `--tag`, `--field`).
   - **What research returned, per candidate.** `merge-research` and
     `save-worker-result` return counts. Each candidate's claim statuses, the
     workers' `failed_research`, `not_researched` and the per-candidate spend
     were read out of `merged-candidates-v1.json` and both results by script,
     for the rider's summary and the report. Per candidate: name, km, each
     claim's status and value, sources, and the failures naming it.

   **Stored once, not per day or per variant** (moved from
   docs/plan/engineering.md § *Preprocess the run's large documents in the
   tools*, measured on slice 7e's run 2, `stages-v3.json` 254 KB):
   - **The pacing is copied into every day.** Each day's
     `schedule.assumptions.pacing` equals the document's top-level `pacing`,
     2.2–3.6 KB a day, eleven copies in that run's v3 beside the one at the
     top; still written per day on 2026-11-20 (`schedule.py`). One pacing per
     trip is what §6 says it is; a day can reference it.
   - **Density windows are route facts stored per variant.** Each variant's
     `day_characteristics` carries the windows its days span
     (`DayCharacteristics.windows`), so a window appears once per variant
     reaching it: `1d-preferred` and `1d-area-based` held identical copies
     (5.2 KB each). The route-level bins are already the document's `view`;
     the windows belong beside them, and a day names the ones it passes.

   **The first cases, decided** (P1-22, pass 8b-1): fields nobody
   reads are removed, each naming the reader it no longer needs. Brief
   candidates (12.7 KB of 22.6): `osm_type`/`osm_id` beside `ref`,
   `lat`/`lon`, `rank`, the same `source_ids` on every candidate,
   `prefetched.title`/`first_line`/`text`, cluster member lists (11 names for
   the fortress), the top-level `sources` copy of the prefetch records — about
   6 KB. Plan schedule (11 KB of 41 KB): `assumptions.pacing.rest` equals
   `assumptions.stops`, `assumptions.stop_additions.additions` equals
   `schedule.stop_additions` — about 4 KB. Stored shapes change: a minor
   version.
6. **lessons.md at review.** procedure.md §7 (Review the trip as a whole) cites lessons.md (17 KB)
   without saying what to read of it; whether a run reads it whole is 2.1's to
   show. Each lesson already says where it must land, so the review could be
   given only the lessons that have not landed yet.
7. **Warnings that teach a reader to skip warnings.**
   - **Carried every round.** `claims_verified_or_leads` warns in every run,
     because D-29 asks for an official source covering the ride date and no
     rural shop or sight publishes one: 5–7 entries a plan on the second route,
     and 3 of 4 stops in slice 8d's closing run
     (`20261120T075846Z-single-day-alt`, every one `crowd_sourced`).
     `claims_have_sources` can still warn on a rider's own position stop — the
     Old Town walk, the Bardo and Świdnica walks, "1.5h to walk around
     Świdnica" in slice 7e's run 2 — which has nothing to cite by nature: it
     exempts only a `derived` stop and kind `other`
     ([validate.py:565](../../src/gpx_to_trip/validate.py#L565)); 8d's closing
     run carried no such stop and passed it. Exempting a rider's line by
     inference (a `candidate_id` and no discovered place) is one more
     assumption about what a stop is; to consider: a rider's line as a source
     of its own kind, against an exemption in the check (owner, 2026-11-14).
   - **`plan_inputs_are_current` reads the fields a document used** (P1-14).
     It warns on every run that follows procedure §5, whose post-research
     reply is a new request version: the ranking and the research plan then
     read as built on superseded versions although v3 changed only
     `mandatory_stops`. `superseded_inputs` (runs.py) walks `derived_from`
     alone (checked 2026-11-20). Each document kind names the request fields it
     reads (ranking: `interests`, `interest_categories`, `resupply_every`,
     `declined_places`; research plan: `preferences`; stop candidates:
     `mandatory_stops`, `locked_decisions`), and a newer version makes it stale
     only where one of them changed.

## Part 3 — the code organisation, and what is left

1. **The code-structure items**, in docs/plan/engineering.md § Code
   structure: *The handlers take the shape* (7g's former task 10, the 7e
   handlers included), then *The `cli_*` modules become a package*, and
   *`models` is one file — split it into a package by topic*. Those notes are
   stale; checked 2026-11-20, to decide and clean up when this part is
   designed, the notes rewritten to the new figures or deleted:
   - **Handlers:** 36 functions over `HANDLER_LINES` (60), against 17 on
     11-14 — `_handle_find_places` 239, `_handle_save_worker_result` 203,
     `_handle_rank_candidates` 193, `_handle_save_plan` 185,
     `_handle_prefetch` 181. `_worker_result_issues` and
     `_candidate_reference_issues` are still in `cli_plan`. R7 is not in
     `tests/repo/test_architecture.py`; its named violations moved to
     `stops.py` 501 and 526–528, and `research`, `ranking`, `prefetch` and
     `overpass` also read or write files — which of those R7 allows is to
     decide.
   - **The `cli/` package:** six `cli_*` modules and `cli_support`, not five;
     6,697 of 27,723 package lines (24%, unchanged since 11-13).
   - **`models`:** 3,451 lines, 70 classes, imported from 43 files — the note
     says 2,131, 36 and 27. Its split table predates research, stages and
     settlements, so `StageAdjustment`, `StopReadings`, `Prefetch` and the
     ranking types have no module in it; the table is redrawn.
   - **The order against the stop and place outlook** (docs/plan/engineering.md
     § *Stop and place models — the outlook*, kept there): the split is to come
     with or before the outlook's place reference, and its precondition, 7e
     task 11, is met in name only — `evaluate-day` and `match-stops` are gone,
     but `StopMatch`, `DecidedStop`, `StopPosition`, `StopAddition` and
     `StopPlan` remain. Decide whether the leftover lifecycle types collapse
     before the split, and whether the place reference lands with it.
2. **The architecture document's module list rewritten** for the new
   packages (1.7), and 2.3's comparison against a topic's module made.
3. **The form of a stop line made from an answer** (P1-23, pass 8b-1; not yet
   in the procedure, checked 2026-11-20), stated once in procedure § Reading
   user input and one line in the skill: an answer that completes a line is
   appended as `; <rider's words>`; an accepted proposal is `<what was
   proposed> (accepted: «<reply>»)`; `stated` holds the question and the reply.
   Lines stay strings. The run composed three forms of its own. Written with
   2.2's split if that lands first.
4. **What parts 1 and 2 named as left.**

## Checks for the next test run, carried from slice 8d (owner, 2026-11-20)

Slice 8d closed on its first closing run (`20261120T075846Z-single-day-alt`,
route 2, docs/plan/history.md), which left these unexercised. They are checks
for whichever run comes next, not tasks of this slice: each says what to say
or set up, and what to observe. Package 0.16.0 or later.

| Built in | What to do in the run | Observe |
| --- | --- | --- |
| D-68 (spare time's typed record) | At §4.1, on a day whose `spare_time` outcome is `ask`, answer **yes with a figure** ("yes, 20 min"). A deadline far enough from the day's end gets `ask`, not `suggest`. | The §5 message proposes where the minutes go, starting from the dense stretch the day ends in, before the plan is saved. The request carries `spare_time_taken` with the lines. `save-plan` refuses a plan that places fewer minutes (`spare_time_not_placed`). |
| D-55 (a decision carried across an edited line) | `settle-stop` a line to a place, then correct only that line's minutes in a new request version. | `resolve-stops` keeps the place (`stop_decision_carried_across_edit`, info). Changing the line's town drops it (`stop_decision_not_carried`). |
| D-72 (a lock) | At §1, state **a locked decision naming a place** ("lunch stays in the km 48 village"), not as a correction. | `resolve-stops` reads the lock as a stop, and the meal keeps its 30 minutes rather than the zero floor (D-85's lock case). |
| D-72 (a release) | At §10, **move or release the lock**. | The refusal (`request_lock_dropped`), or the release in your words in `released`. |
| A-18 | Ask for the **area-based variant**. | Whether each break's three options are ones you would choose between. |
| D-90 | Accept a researched visit's **sourced duration** at §5 ("the fortress states 90 min; plan it?"). | The stop's `minutes_origin` is `source`, citing the `visit_minutes` finding. A researched visit with no figure is ridden past at zero (`none`), not given the effort share. |
| D-89 | Move or settle a break off a stretch's only shop; or settle a break, then add a rider line naming that place. | `only_service_removed` (warning), and `settle_not_carried` (`info` where the rider's stop holds the place, `warning` where none does). |
| A-20 | Read the report's *Backups between stops*. | Whether three backups by detour read as a choice. |
| A-12 | A day with no stated stop pattern. | A default day is longer by its meal's 30 min than before 0.14.0. Whether ten minutes an hour still holds. |
| D-67, D-86 (0.15.0) | Decline a place a break would take; quote a day's times. | The break takes another place. `end_arrival` is quoted beside stop arrivals and `finish_time` with the buffer, never the buffer added twice. Arrivals after a detour are later by it. |
| A-19, D-54 (0.16.0) | Say "snack breaks at shops" and "a meal of about 40 min" with no place. | `prefer: [supplies]` takes a shop for the break where one is in reach. `rider.meal_minutes: 40` times the effort model's meal, with `minutes_origin: rider`. |
| 0.6.0's compact responses (`days`, `query-break`, `settle-stop`, `--amend`) | Plan a day through a correction round. | The coordinator opens no stage or adjustment document by script and quotes no figure it worked out itself. |

Also from slice 8d's first run, for whoever reads the report: whether it notes
that the ascent depends on the filter, and that the track has straight-line
gaps (A-06, `DEFAULT_GAP_THRESHOLD_M`; not a priority, owner 2026-11-16).

## Not decided

Whether the three parts are one slice or three. Its *Done when* takes the
consolidation's form in PLAN.md § Planning the next slice; the figures it is
measured against are this file's 2026-11-20 table. Whether the checks above stay here or move to slice 9,
whose benchmark run is the next one planned.
