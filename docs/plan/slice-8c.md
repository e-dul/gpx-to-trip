# Slice 8c — the second consolidation: engineering.md triaged, the load trimmed, closed slices removed, and the code-structure items built

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-14) so the commitment survives the session that made it. It runs
before slice 9 (PLAN.md § Slice order), as the consolidation slice the cadence
in PLAN.md § Planning the next slice calls for; that section also
names the registers to read and the shape this file takes once it is designed.

## Why it is a slice

docs/plan/engineering.md is the largest plan file (1,806 lines on 2026-11-14)
and grows with its done items still in it. docs/plan/slice-7g.md consolidates
the other documents and leaves this one out, because triaging it means
deciding item by item, and some items are code rather than prose. The code is
refactoring that changes no product behaviour, which is why it was moved out of
7g's documentation slice and into this one.

## What it would hold

- **The triage.** Each item in docs/plan/engineering.md is deleted if done,
  sent to the slice that fixes it or to docs/plan/future.md if open, or kept
  as a design note with the slice that will need it named.
  Three notes are answered by slice 8d, which runs first (PLAN.md § Slice
  order): *"5 min per hour" became 3-minute breaks*, *A derived budget is a
  floor*, and *A rule-derived break is a proposal*. Slice 8d is closed
  (docs/plan/history.md): the first is closed by A-12 and D-85, the second by
  A-12 and L-11, the third for three of its four questions by D-85. The triage
  deletes what they close and keeps only P14's remainder, which engineering.md
  § *What slice 8d left out of stop placement* now holds.
- **The code-structure items**, in that file's § Code structure: *The handlers
  take the shape* (7g's former task 10, the 7e handlers included), then *The
  `cli_*` modules become a package*, and *`models` is one file — split it into
  a package by topic*.
- **The planning load trimmed further** (owner, 2026-11-14). docs/plan/slice-7g.md
  task 7.3 met a 100 KB target — SKILL.md and procedure.md at 96,535 bytes by
  7a's method — and stopped short of the first 70 KB target, because the rest is
  procedure §6 (14 KB) and §4 (8 KB), the contract text. Trimming resumes here
  without losing detail: the restatements of `D-` rules (cite the id), prose
  for steps the skill does not run (§7), what the tools already enforce. No §9
  obligation lost; re-measured by the same method.
- **Closed slice files removed** (owner, 2026-11-14): emptied by
  docs/documentation.md's rule and deleted, each leaving its line in
  docs/plan/history.md, as 7g did for thirteen. On 2026-11-14 that is
  docs/plan/slice-7g.md and docs/plan/slice-7.md, closed and not yet removed,
  and whichever slices close before this one starts.
- **PLAN.md reviewed again for smaller tasks** (owner, 2026-11-16). The
  milestone checklists hold open items too small to be a slice of their own —
  §3.5's interface pass (the naming convention, `command` on an unrecognised
  flag), and whatever else the review finds. Each is either picked up here,
  given to the slice that touches it, or named as left; PLAN.md's checklists
  are updated to say which.

## To consider (owner, 2026-11-18)

- **The specification and the procedure by topic, behind an index.** Both have
  grown back since 7g: docs/specification.md 3,434 lines (205 KB, 92 `D-`
  entries), docs/trip-planning/procedure.md 1,146 lines (69 KB), the skill 806
  lines (44 KB), measured 2026-11-18. Consolidate, or split into smaller
  documents by topic (stages, stops, research, request, validation) with an
  index, so the coordinator and the developer read the topic a step needs
  rather than the whole file. Extends *the planning load trimmed further* and
  the "reading the procedure by section" item under *The context a run spends*;
  docs/documentation.md's layering rules and the `D-` ids hold whichever shape
  is chosen, and the citation paths are rewritten with it.
- **The schemas the agents read are the verbose form.** `schema --model`
  returns pydantic's JSON Schema: `stage-adjustment` 50 KB as a response,
  `request-record` 21 KB, `worker-result` 17 KB, and
  `workers/contract/worker-brief.schema.json` 17 KB per run. About half is
  descriptions; the rest is `anyOf`-with-null, titles and `$ref` scaffolding.
  The owner's view: the code is the compact form, and after `models` is split
  by topic a worker could read its topic's module. Measured against that: the
  source of the classes behind `WorkerResult` is 14 KB against a 10 KB compact
  schema, and `StageAdjustment`'s 28 KB against 31 KB, because the source
  carries validators and docstrings a writer of the document does not need.
  The smaller form is likely neither: a rendering generated from the models —
  one line per field, type, required or not, one-line meaning — kept as the
  single source by being generated. Decide after the `models` split, measured
  by the same method on the same models.
- **The other documents a reader loads** (measured 2026-11-18, the worker
  inputs from that day's `single-day-alt` run). In the order to take them:
  1. **QuickStart.md § Commands generated.** QuickStart.md is 59 KB, and about
     1,050 of its lines describe the commands' responses by hand. Generate that
     section from the commands' help and schemas, and keep a short setup page.
     A generated reference cannot drift from the code, and it pairs with the
     generated schema rendering above.
  2. **docs/development.md § The package as a map.** 64 KB, mostly one section
     per module (about 800 lines) that restates the module docstrings. Reduce
     it to the dependency direction and one line per module, citing the
     docstrings. Do it with the `models` and `cli_*` splits, which change that
     section anyway.
  3. **What a research worker reads.** Every worker pays it again in every
     run: docs/trip-planning/research-worker.md (16 KB), its agent definition
     (3–5 KB), which repeats parts of that contract, the two contract schemas
     (17 + 15 KB, beside a 2 KB example), and a brief of 5–13 KB that embeds
     `contract`, `ranking`, `research_plan` and `sources`. Measure which brief
     fields a worker uses, whether it reads `prefetch-00N.json` and
     `merged-candidates` (about 22 KB each) whole or only its own candidates,
     and keep in the agent files only what belongs to their topic.
  - **The skill with the procedure.** SKILL.md (44 KB) restates steps of
    procedure.md. In the split by topic it keeps the order of the steps and
    links to each topic.
  - **lessons.md at review.** procedure.md § 896 reads it whole (17 KB). Each
    lesson already says where it must land, so the review could be given only
    the lessons that have not landed yet.
  - **The development session's fixed load.** CLAUDE.md § Orientation repeats
    AGENTS.md's reading list; keep one and cite it. docs/executive-summary.md
    (29 KB) predates docs/vision.md by AGENTS.md's own account; archive it or
    drop it from the reading list. PLAN.md (44 KB, of which Orientation and
    Next action are about 10 KB) is covered by *PLAN.md reviewed again* above.
    An active slice file holds its design and its working log (slice-8b.md
    reached 32 KB); what is done moves to docs/plan/history.md when the slice
    closes.

## Top priority: the tools slice 8's runs did without (owner, 2026-11-16) — **done**

**All five built 2026-11-17, package 0.6.0**, before 8a (owner), so 8a's run
measures research rather than hand arithmetic. Every run on the second route
had done these by ad hoc Python or by hand — a figure or a decision the agent
produced outside the tools, the class of fault the skill's "do not retype a
figure" names. Each response is described in QuickStart.md, and each design
note in docs/plan/engineering.md is ticked. **Not yet shown in a run:** that
8a's run opens no stage or adjustment document by script and quotes no figure
it worked out itself.

- [x] **A compact day in the stage responses.** `propose-stages` and
  `adjust-variant` return `days`: clock times, durations in minutes and as text
  to quote ("4 h 22 min"), and a row per stop — `break_id`, name, kind, km,
  arrival, minutes, who placed it, reach cost, `within_budget`, hours reading.
  A rule break is named by `break_id` (day, kind, riding-time mark), which
  holds when a rider stop absorbs an earlier break and replaces the break
  number adjustments used. Was: both runs read the 110 KB `stages-v<N>.json`
  with scripts and put "4 h 22 min", "~45–60 min of stops", "~10:25" in front
  of the rider by hand.
- [x] **The candidates in reach of a break.** `query-break --break <break_id>`:
  what the break could take, with reach cost, weight and hours at its arrival.
  `query-places` answers by stretch; this answers by break.
- [x] **`validate-plan`'s checks readable as returned.** Each check is
  `{check, outcome, message, detail}`. Was: keyed `code` and `status`, read by
  nobody, so the runs opened `validation/validation-00N.json`.
- [x] **A request correction as a delta.** `save-request --amend` with a
  `request-amendment`: only the changed fields, each with its words; a changed
  value without them is refused (D-42, amended). Was: request v2–v5 of the
  second run patched from the previous record.
- [x] **Settle one stop line.** `settle-stop <candidate_id> --place TYPE/ID`
  or `--position KM`, through `save-stop-candidates`' checks. Was: outcomes
  rewritten in the whole stop-candidates document three times.

## High priority, from slice 8's triage (owner, 2026-11-16)

Findings of the second route's runs that cost every run noise or context and
change no planning rule. Each is small; together they are why they are here
first rather than last.

- **Warnings carried every round.** `claims_have_sources` warns on a rider's
  own position stop — the Old Town walk, the Bardo and Świdnica walks, "1.5h
  to walk around Świdnica" in slice 7e's run 2 — which has nothing to cite by
  nature ([validate.py:545](../../src/gpx_to_trip/validate.py#L545)), and
  `claims_verified_or_leads` warned on 5–7 entries a plan because D-29 asks
  for an official source covering the ride date and no rural shop or sight on
  the second route publishes one. Both are true and both teach a reader to
  skip warnings. Exempting a rider's line by inference (a `candidate_id` and no
  discovered place) is one more assumption about what a stop is; to consider:
  a rider's line as a source of its own kind, against an exemption in the
  check (owner, 2026-11-14; moved here from slice 8a (docs/plan/history.md)).
- **A stop's name falls back to the request line or the reading.** The plan
  carried "5 min at the viewpoint at km 42.2", and "Zawonia" for a Dino.
- **A worker's sources carry `retrieved_at: null`, and Wikipedia is tier
  `unknown`**, where docs/plan/engineering.md § *Wikipedia as a funnel stage*
  has it `crowd_sourced`. The worker definitions say both, and
  `save-worker-result` warns on a missing `retrieved_at`.
- **The context a run spends.** The second route's second run reached about
  230k tokens: about 45k fixed (procedure.md read whole at 1138 lines, the
  skill, seven schema dumps), an unfiltered places dump of about 8k, stages
  and plan dumps of about 15k across three rounds, and about 25k for the
  correction. What grows with the route is discovery's bins and gaps, the
  places listing (`places-001.json` 411 KB for 1489 places), the stage
  document (`stages-v*.json` about 110 KB a day) and every correction round.
  `query-places` and D-73 cut the places side; what is left is reading the
  procedure by section, a plan summary in place of file dumps, and
  docs/plan/engineering.md § *Preprocess the run's large documents*.
  **There is no baseline yet**: the confirmation run on 0.5.0 could not
  measure the coordinator's context, because nothing in a run records it
  (docs/plan/engineering.md § *Profile where a run's tokens go*). Its two
  workers reported 65k and 41k tokens in their completion notices. The first
  task here is a figure a run can record — the harness's own session usage
  read at close, as a note — so the cuts have something to be measured
  against.

## From pass 8b-1 (owner, 2026-11-18)

Decided in the triage of run `20261118T172107Z-single-day`
(pass 8b-1, deleted 2026-11-18: docs/plan/history.md; each item restates its evidence).

- **Code and schema text cite the specification, never a slice** (P1-24, P1-25).
  165 references to a slice or `docs/plan/*` under `src/` against 385 to `D-`;
  `models.py` alone 29. They reach the runtime agent through `schema --model`
  (6 of 8 schemas checked: "slice 8a part 3", "slice 8b decision 8", "(task 7)"),
  and run artifacts carry internal numbering ("(stage 3)" in every prefetched
  source's `limitations`). A slice file is deleted when it closes, so the
  citation dies with it. **The rule** in docs/development.md § conventions:
  code and schema text cite `R-`/`A-`/`D-`/`L-` or a procedure section. **A
  test** fails on `slice[- ]?\d`, `docs/plan/` or an internal "stage N" anywhere
  under `src/`. **One sweep** of all of them; where a reference carries a reason
  no specification entry holds, the `D-` entry is written first. Matches *The
  specification and the procedure by topic* above, whose rewrite of citation
  paths this precedes.
- **The worker does not read the brief's schema** (P1-21 d). Its input is
  validated already; `worker-brief.schema.json` is 16.9 KB of a fixed load of
  about 78 KB per worker before the first retrieval (agent definition 5.4,
  `research-worker.md` 16.5, the two schemas 16.9 and 14.9, example 2, brief
  22.6). Part of *What a research worker reads* above.
- **Fields nobody reads are removed** (P1-22), each naming the reader it no
  longer needs. Brief candidates (12.7 KB of 22.6): `osm_type`/`osm_id` beside
  `ref`, `lat`/`lon`, `rank`, the same `source_ids` on every candidate,
  `prefetched.title`/`first_line`/`text`, cluster member lists (11 names for
  the fortress), the top-level `sources` copy of the prefetch records — about
  6 KB. Plan schedule (11 KB of 41 KB): `assumptions.pacing.rest` equals
  `assumptions.stops`, `assumptions.stop_additions.additions` equals
  `schedule.stop_additions` — about 4 KB. Stored shapes change: a minor version.
- **`plan_inputs_are_current` reads the fields a document used** (P1-14). It
  warns on every run that follows procedure §5, whose post-research reply is a
  new request version: the ranking and the research plan then read as built
  on superseded versions although v3 changed only `mandatory_stops`. Each
  document kind names the request fields it reads (ranking: `interests`,
  `interest_categories`, `resupply_every`, `declined_places`; research plan:
  `preferences`; stop candidates: `mandatory_stops`, `locked_decisions`), and
  a newer version makes it stale only where one of them changed. Beside
  *Warnings carried every round* above.
- **The form of a stop line made from an answer** (P1-23), stated once in
  procedure § Reading user input and one line in the skill: an answer that
  completes a line is appended as `; <rider's words>`; an accepted proposal is
  `<what was proposed> (accepted: «<reply>»)`; `stated` holds the question and
  the reply. Lines stay strings. The run composed three forms of its own.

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

Also from slice 8d's first run, for whoever reads the report: whether it notes
that the ascent depends on the filter, and that the track has straight-line
gaps (A-06, `DEFAULT_GAP_THRESHOLD_M`; not a priority, owner 2026-11-16).

## Not decided

Its order against slice 8, 8a and 8b. Whether the triage and the refactor
are one slice or two. Its *Done when*, which needs a request-level outcome
(PLAN.md § Planning the next slice) or a stated reason a refactor slice has
none.
