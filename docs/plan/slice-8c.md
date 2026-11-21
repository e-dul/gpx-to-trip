# Slice 8c — the second consolidation: a lighter development session, a lighter planning session, then the code structure

**Status: ready to close, waiting for the closing test runs** (2026-11-21,
package 0.23.7). Parts 1, 2 and 3 are done, 3.4 a–e included. What is left is
the owner's runs on both single-day samples (`example/single-day.gpx`,
`example/single-day-alt.gpx`), which exercise § *Checks for the next test run*,
and then the close itself (3.4, *Before the slice closes*). Opened as a
placeholder (owner, 2026-11-14). It runs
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

Three parts, in this order, in one slice (owner, 2026-11-20). The aim of parts 1 and 2 is selective reading:
each split leaves documents a reader takes one at a time, for the task at hand,
and a reading list says which task needs which — not smaller files still read
whole.

Two items were tied to part 3 and now come first. The architecture document
(1.7) is written from the modules as they are; its one-line-per-module list is
rewritten when the `models` and `cli_*` splits land (3.2). The schema
examples (2.3) are generated from the models wherever they live, so they do
not wait for the split.

## Part 1 — a development session lighter, and the documents

**Designed 2026-11-20** (the owner's answers). The items keep their numbers,
which other documents cite, and run in this order: 1.3's two cleanups, 1.4,
1.5, 1.6, then 2.1 (pulled ahead), 1.7, and last 1.3's reading list, which
names what the others produce.

**The shape of a split** (owner): a document split by topic becomes a
directory, with an `index.md` holding what every topic needs plus a table from
id or topic to file, then one file per topic. This applies to
`docs/specification/` (1.5), `docs/development/` (1.6, 1.7) and
`docs/trip-planning/procedure/` (2.2). A split moves text verbatim in one
commit. Trimming is a commit of its own, limited to what another layer already
states, so that the move stays reviewable.

1. **The triage of docs/plan/engineering.md.** **Done 2026-11-20**, in two
   passes: 2,052 → 1,506 lines (the done items, the notes slice 8d closed, the
   decided Overpass notes, the declined decision register, and the duplicates
   of this file or slice 9b), then 1,506 → 873 lines (the owner's marks, each
   `[DONE?]` checked against the code). The open items went to
   docs/plan/future.md § Engineering, not scheduled. The evaluation register
   went to slice 9, the audit agent and the report-prose check to slice 11. The
   runtime sketch's remainder and the documentation checklist were dropped.
   What is left are the open items, each checked against the code; the stale
   code-structure notes, which 3.1 decides; and the tooling-gap sections. The
   next triage belongs to the next consolidation.
2. **PLAN.md reviewed again for smaller tasks** (owner, 2026-11-16). **Done
   2026-11-20**: 822 → 564 lines. The completed milestones and the
   state-of-the-code section were cut. The naming convention is kept
   (verb-first). The open items of §4 and §5 went to slices 10, 11 and 9, and
   § Next action was distilled. The next review is 9a's and 9c's. The one task
   it left here, §3.5's `command` on an unrecognised flag, is 1.6's.
3. **The development session's fixed load.**
   - **First, two cleanups.** **Done 2026-11-20.**
     - CLAUDE.md § Orientation is deleted, and CLAUDE.md cites AGENTS.md's
       reading list, which is harness-neutral.
     - docs/documentation.md § How a document stays current states the rule
       for a slice file: one file holds the design and the working log, and
       what is done moves to docs/plan/history.md when the slice closes. There
       is no separate log file; `SLICE_LINES` warns.
     - docs/executive-summary.md (29 KB) is already deleted (2026-11-20). Its
       overnight-suggestion contents are in R-04.
   - **Last, the reading list by task.** AGENTS.md's list becomes a table from
     task to documents, for example: always; changing a command; stages and
     stops; research; adding or amending a `D-`; tests; documentation. Each
     row names the topic files of 1.5–1.7, not whole documents. *Done when*
     measures its rows. **Done 2026-11-20**: AGENTS.md § Project context.
     The default is PLAN.md's two sections and the active slice file: 2.3 +
     35.4 KB beside the 13.8 KB loaded automatically. vision.md and README
     are no longer read by default, only for a product change and for setup.
     Then ten task rows. Measured against the pre-session documents (commit
     `c52e028`: specification 222 KB, development.md 63 KB, QuickStart 60 KB):

     | Task | Now, KB | Before, KB |
     |---|---|---|
     | Change a command | 25–30 | 124 (QuickStart and development.md whole) |
     | Add a command | 35–40 | 124 |
     | Change product behaviour | 35–90 (index §1–8 21 KB, a topic file 6–47 KB, a procedure section 3–15 KB) | about 230 (the whole specification) |
     | Add or amend a decision | 45–90 | about 230 |
     | Tests | 20 | 21 |
     | The planning workflow | 15–45 | not separated |

     The largest default item is now the active slice file (35 KB, 431 lines
     against `SLICE_LINES` 250).
4. **Code and schema text cite the specification, never a slice** (P1-24,
   P1-25, pass 8b-1). **Done 2026-11-20, package 0.17.0.** About 500 references
   swept across `src/`, `tests/`, `.claude/` and `docs/trip-planning/`. Each
   slice decision or task became its `D-` id, and a run's provenance became "a
   recorded run" or its route. The funnel's steps are named in D-78's new table
   (the cut, the order, the prefetch, the research question, the selection), and
   `ClaimRule.stage` became `asked_by`. D-91 was written for the research
   workers' path hook, which no entry held, and engineering.md § *Research is
   staged* was deleted (built; its table is D-78's). The test is
   `tests/repo/test_plan_citations.py`, which also catches task, decision and
   review-finding numbers. All 31 `schema --model` outputs were checked clean.
   On 2026-11-20, `src/` held 212 references to a slice or
   `docs/plan/` and 33 to an internal "stage N", against 439 to `D-` (on 11-18
   it was 165 against 385, so the count is still growing; `models.py` alone
   holds 43). They reach the runtime agent through `schema --model` ("slice 8a
   part 3", "slice 8b decision 8", "(task 7)") and through run artifacts
   ("(stage 3)" in every prefetched source's `limitations`). A slice file is
   deleted when its slice closes, so a citation of it dies with it.
   - **The rule** (owner), in docs/development's conventions: code implements
     the specification and holds none of it. Each reference is sorted by its
     level:
     - A decision above the code (what a tool does and why) is a `D-` entry,
       new or amended, and the code cites its id.
     - A detail at the level of the code (how this function does it) stays in
       the docstring, and the reference is dropped.

     Code and schema text cite `R-`, `A-`, `D-`, `L-` or a procedure section.
   - **The funnel's steps take descriptive names** in place of "stage N"
     (owner): `ranking.py`'s comments and the prefetched sources'
     `limitations`.
   - **A test** in `tests/repo/` fails on `slice[- ]?\d`, on `docs/plan/` and
     on `\bstage \d`. It covers `src/`, `tests/` (four tests in `tests/cli/`
     cite a deleted section), `.claude/` and `docs/trip-planning/`. A trip's
     stage is a domain word, so the pattern is checked for false hits before
     the test lands.
   - **One sweep** of all of them (e.g. `_stop_name` in stages.py, citing
     "slice 8b task 2" and "(task 9)"). Seven of them cite this file's former
     § *Top priority*: cli_stages.py, stops.py, four tests in `tests/cli/` and
     slice-11.md. Their record is D-42 (amended 2026-11-17) and the `break_id`
     entry.
   - **The self-review checklist** (.claude/rules/self-review.md, which every
     session loads) gains one line citing the rule and the test rather than
     restating them: code, tests and runtime documents cite an id, never a
     slice or `docs/plan/`, and a decision above the code is a `D-` entry
     first.
   - **A minor version**: the text of `schema --model` and the `limitations` a
     run records both change.
5. **The specification by topic, behind an index.** **Done 2026-11-20.**
   The file was moved with `git mv` to `docs/specification/index.md`, and its 97
   `D-` entries went verbatim into nine topic files, sorted by id. The only lines
   lost are §9's two intro lines, now the topic and id tables; a line count
   against the old file checked it. Topic sizes: research 774 lines, stops 749,
   places 446, index 434, stages 398, request 360, validation 260, runs 194,
   tools 180, route 102. `tests/repo/test_specification_index.py` checks that
   each id is held by one file and that the index lists each where it is.
   `test_documentation.py` and `test_doc_budget.py` read the directory, and the
   budgets are per file. The citations that named the file were rewritten: §N
   to `index.md`, the whole document to the directory; slice measurements and
   history.md were left as written. docs/documentation.md states the shape of a
   split. No package change.
   - `docs/specification/index.md` holds §1–8 as they are (target, inputs and
     outputs, `R-`, architecture constraints, `A-`, open questions, acceptance
     examples, out of scope), since every topic reads them. It also holds the
     table from each `D-` id to its file.
   - Nine topic files of `D-` entries (owner): tools and the envelope (D-01,
     D-02*), runs (D-06*, D-43–48), route and terrain, places and discovery,
     research, request, stages and schedule, stops, validation and report.
     The first commit assigns each id to its file. The procedure is split to
     the same list (2.2).
   - Ids stay as they are, and every document cites a bare id, as `src/`
     already does. A test in `tests/repo/` checks that each cited id resolves
     in exactly one topic file and that the index lists every id, so a later
     move breaks no citation. The references that name docs/specification.md
     are rewritten to the index or to a topic file.
   - `KEY_DOCUMENT_LINES` in `tests/repo/test_doc_budget.py` holds
     docs/specification.md at 2,682 lines against 3,702, so it warns on every
     run. It gets one entry per topic file, set at the size measured after the
     split. The files of 1.6 and 1.7 get the same.
   - Trimming the entries over `DECISION_LINES` is a later commit.
6. **QuickStart.md split: the commands move to docs/development/tools.md.**
   **Done 2026-11-20, package 0.17.2.**
   - QuickStart.md went from 1,238 to 159 lines and keeps a pointer and the
     network notice. docs/development.md went from 1,008 to 877 lines: § cli is
     a pointer, and § Adding a tool keeps steps 1, 2 and 7.
   - The manual (1,058 lines, most of it generated help) has § The response
     with the envelope, `--field`, recording and outside inputs moved verbatim.
     Then one section per command with a Reads/Writes/Decisions row and its
     `--help`, generated by `scripts/tools_manual.py`. Last, § How a command is
     built, moved from § cli, with a stale `save-plan --day` and `7d-6`
     corrected.
   - `tests/repo/test_tools_manual.py` checks the command set against the CLI,
     the three row labels, and the generated help.
   - The prose was checked against the specification by its distinctive terms
     (37) and by reading. It found three decisions no entry held, now written:
     D-92 (what `schema` publishes), D-93 (`export-days` into the run, at the
     plan's boundaries), and D-02b's cap of twenty. The rest was a cited entry
     or code-level detail that the help or a docstring carries.
   - The `command` fix: `main` parses with `parse_known_args`, and a test was
     added; PLAN.md §3.5 is ticked. `7d-N` task ids (slice 7d → D-43–D-48,
     D-06d, D-16) were swept from `src/` and `tests/`, and the citation test
     now catches that form.
   - Only § Commands (lines 70–1162) moves. What QuickStart.md keeps is looked
     at afterwards (owner).
   - **The manual restates no behaviour.** § Commands mostly restates `D-`
     entries: `propose-stages`' 60 lines cite D-57, D-58, D-65, D-68, D-88 and
     D-89. Each command gets two things (option B, owner; adjusted if it falls
     short):
     - Its usage and help, generated from argparse. This is what the runtime
       agent already reads. A script beside `scripts/state_summary.py`
       regenerates it.
     - A short hand-written row: the documents it reads and their defaults,
       the documents it writes (each by its model, `schema --model …`; the
       compact rendering is 2.3's), and the `D-` ids it implements.

     The response envelope (§ The response, `--field`) keeps its prose, since
     every command shares it.
   - A paragraph holding something no `D-` entry holds is written to the
     specification first (1.4's rule), then deleted.
   - A test fails where the generated part is stale, where the manual's
     commands differ from the CLI's, or where an id does not resolve.
   - What docs/development.md says per command moves into the manual: § cli
     (742–870) and the command half of § Adding a tool.
   - §3.5's `command` on an unrecognised flag (PLAN.md) is fixed here, since
     the manual documents the envelope. Still `gpx-to-trip`, checked
     2026-11-20.
7. **An architecture document that organises what is already written.**
   **Done 2026-11-20.** `git mv` moved docs/development.md to
   `docs/development/index.md` (109 lines, a table of the documents and what
   each is for) and docs/testing.md to `docs/development/testing.md`, which
   gains the suite's layout as §10.
   - `architecture.md` (201 lines) has the package table, one line per module,
     its notes, the dependencies, **the flow of a run** and the layout of a
     run.
   - The run-flow table has 27 blocks, tool or LLM decision. Each has its reads,
     its writes, the size written and the response, from 8d's closing run via
     `scripts/run_stats.py`.
   - `adding-a-tool.md` has steps 1, 2 and 4.
   - The 19 per-module sections (about 600 lines) went into the module
     docstrings, minus what a docstring already said. Stale names were dropped
     (`bin_candidate_weights`, `match_cost_m`, `day_legs`, an assemble note
     about stop documents). Two wrong docstrings were corrected: `stops` put
     weighting in `places`, and `overpass` called itself the only network
     module.
   - References were repointed across the repository (AGENTS.md, the
     self-review checklist, SKILL.md § runs, the specification, the procedure,
     vision, README, five repo tests, a `models` docstring). The layer test
     covers the new files, and the budgets name them.
   - `runs.py` is now 814 lines against the 800-line module budget because of
     its docstring: part 3's review.
   - docs/development.md becomes `docs/development/`: `index.md` (layout,
     conventions including 1.4's rule, working on the code), `adding-a-tool.md`,
     `testing.md` (docs/testing.md moves in, owner), `tools.md` (1.6) and
     `architecture.md`. docs/documentation.md's layers name them.
   - **About 800 lines of sections, one per module**: each section is compared
     against its module's docstring. What the docstring lacks moves into it if
     it is a code-level detail, or into the specification if it sits above the
     code (1.4's rule). Then the section is deleted. `architecture.md` keeps
     the dependency direction and one line per module citing its docstring;
     3.2 rewrites that list for the new packages.
   - **The flow of a run** (owner, 2026-11-20), as a plain table that agents
     read as text. Each block is either a tool (the command and the modules
     behind it) or an *LLM decision* (the procedure step, cited, not
     restated). Each names its inputs, the document it writes and a rough
     size, so the chain shows where the coordinator's and the workers'
     context is built. The sizes come from 2.1, which is pulled ahead of this
     item, measured on named runs.

**Done when** (part 1):
- No code, test, skill or runtime document cites a slice, `docs/plan/` or a
  numbered funnel stage, and 1.4's test passes.
- The specification and docs/development are directories with an index, every
  cited `D-` resolves in exactly one file, and the budgets name the new files.
- QuickStart.md holds no command section, and docs/development/tools.md lists
  every CLI command with its drift test passing.
- AGENTS.md's reading list is by task, and each row's load is measured in KB
  against this file's 2026-11-20 table, recorded here. There is no fixed
  percentage target.

**Part 1 met its *Done when* on 2026-11-20** (package 0.17.3). Left for
later: trimming the specification entries over `DECISION_LINES` (a commit of
its own), and `runs.py` over its module budget (part 3).

## Part 2 — a planning and research session lighter

1. **A baseline first: what a run holds and what it spent.** **The run
   statistics script done 2026-11-20** (pulled ahead of 1.7):
   `scripts/run_stats.py RUN ...`, with `--json` and `--files`, tested in
   `tests/scripts/test_run_stats.py`. Per run it gives every file's layer, its
   bytes and bytes ÷ 4, the files the agent wrote, how many documents name each
   in `derived_from`, and the event log per command: calls, statuses, response
   bytes, largest response, seconds, recurring issue codes, Overpass queries
   and cache hits. An agent's file reads are reported as unknown, because the
   event log records tool calls only. **The transcript statistics script done
   2026-11-20**: `scripts/transcript_stats.py SESSION.jsonl [--run RUN_ID]`,
   tested in `tests/scripts/test_transcript_stats.py`, reads what was read and
   spent from the harness transcript. Per agent (the coordinator, then each
   worker from `subagents/`): turns, context at the first and the largest turn,
   output tokens, and every tool result's bytes by class (a command, piped or
   not; a read of a run file, a runtime document, code, a development
   document; web), with the files read. **Baseline**, 8d's closing run
   (`20261120T075846Z-single-day-alt`, package 0.14.0):
   - 103 files, 6.1 MB on disk.
   - Tool responses 141.6 KB (≈36k tokens), led by `propose-stages` 22.0,
     `rank-candidates` 21.2, `prefetch-references` 14.1 and `query-break`
     12.5 KB.
   - Layers: prefetch 2,989 KB (raw pages, never read whole by a model),
     ranking 1,148 (`ranking-v1` 574 KB), raw answers 427, discovery 405
     (`places-001` 353 KB), stages 386 (`stages-v2` 197 KB), selection and
     adjustment 154, plan 40, worker results 35, worker contract 33, briefs 27.

   **What the transcript showed** (8d's closing session, `b8c1a905`, which
   also held development work, so the coordinator's figures are not a clean
   baseline): the coordinator made 370 shell calls and no read-tool call. It
   reads files with `cat`, `sed`, `jq` and inline Python, and piped most
   responses through `jq`, so `response_bytes` overstates what entered its
   context where a call was piped (`propose-stages` 1.6 KB seen, 11 KB
   logged). `schema` dumps were 51 KB over 12 calls. Context 60k tokens at the
   first turn, 400k at the largest, 133k output over 208 turns. The workers:
   services 7 turns, context 5k → 33k, 13k output, 33 KB of results
   (research-worker.md 17 KB of it); sights 7 turns, 6k → 77k, 40k output,
   70 KB (web 35 KB, the brief 12 KB).

   **The responses were indented** (`JSON_INDENT = 2` in `output.py`, against
   its own comment), so stdout was about twice the logged figure and every run
   document about half again. **Compact from 0.18.0** (2026-11-20), and
   `response_bytes` now measures what is printed. Re-measured on a scratch
   copy of 8d's closing run:

   | Command | stdout 0.17.3 | stdout 0.18.0 | Document 0.17.3 | Document 0.18.0 |
   |---|---|---|---|---|
   | `propose-stages` | 23.1 KB | 11.1 KB | 202 KB | 95 KB |
   | `rank-candidates` | 19.6 KB | 10.0 KB | 588 KB | 303 KB |
   | `merge-research` | 5.3 KB | 3.5 KB | 13.7 KB | 10.2 KB |

   What a response copies from its document: `propose-stages`' `pacing`
   (1.5 KB, 100%) and 39% of its variants, `rank-candidates`' topics 61%,
   `merge-research`'s `results` and `research_plan`. The rest is a
   projection. The parts every response repeats went to slice 9c.

   On 8a's second run (`20261118T172107Z-single-day`) the ranking was 1,452 KB
   and the stages 815 KB over four versions. Nothing yet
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
   - **What it spent:** the harness's own session usage, read from the
     transcript by `scripts/transcript_stats.py`.
   - **What there was to spend it on: a run statistics tool** (owner,
     2026-11-20; pulled ahead of 1.7, which takes its sizes). Given a run directory or a list of them, the size of each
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
2. **The procedure and the skill by topic.**
   - **First, the code names out of the procedure** (owner, 2026-11-20;
     before the split's main part, so the split moves clean text). 25 lines
     break docs/documentation.md § What belongs where test 1: issue codes and
     response keys in §4.1 (535–583: `supplies_gap`, `spare_time`,
     `meal_in_food_gap`, `only_service_removed`,
     `stop_time_below_effort_floor`, `spare_time_taken`, four commands named),
     §5–6 (683–755: `spare_time_taken.lines`, `spare_time_not_placed`,
     `visit_minutes`, `minutes_origin`, `settle_not_carried`) and §8
     (1091–1095: `end_arrival`, `finish_time`, `day_end_time`). Almost all came
     with the D-68, D-85, D-88 and D-89 work. Each mapping from a concept to a
     key moves to the skill's step, and the procedure keeps the concept and
     its id. A test in `tests/repo/` fails where the procedure or
     research-worker.md names an issue code (the set read from `src/`), a CLI
     command or a `--flag`; response keys cannot be listed mechanically and
     stay review. The self-review checklist has the line (2026-11-20).
     **Done 2026-11-21:** the procedure keeps the concepts and their ids, the
     skill gained the two mappings it lacked (`minutes_origin: effort` as a
     share; §9's buffer wording on a `suggest` day), and
     `tests/repo/test_procedure_names_no_code.py` holds the check. Beyond the
     list: line 19 (`stop_time_below_effort_floor`), `save-research-plan` in
     §5, `report.SECTIONS` in §9 and `minutes_source_ids` in §1.
   - The planning load is 122 KB
   against the 100 KB 7g met (96.5 KB at its close) and the first 70 KB target
   it stopped short of, because the rest was procedure §6 (14 KB) and §4
   (8 KB), the contract text. The procedure is split to the topics of 1.5 with
   an index; the skill, which restates steps of the procedure, keeps the order
   of the steps and links to each topic, so the coordinator reads the topic a
   step needs. Trimming without losing detail: the restatements of `D-` rules
   (cite the id), prose for steps the skill does not run (§7), what the tools
   already enforce. No §9 obligation lost; re-measured by the same method.
   **Split done 2026-11-21, trimming not started.** `git mv` to
   `docs/trip-planning/procedure/index.md`, then the steps verbatim into
   request (§1, §10), route (§2), places (§3), stops (§3.1, §6), stages (§4),
   research (§4.1, §5) and validation (§7–9); a step's heading is one level
   up, nothing else changed (a line multiset against the old file checked
   it). Sizes: index 12.2 KB (shared sections, step table, notice), stops
   18.8, research 11.1, validation 9.7, stages 8.5, request 5.8, places 5.2,
   route 2.3. As with the specification, a step is cited as `procedure §n` or
   by the index, never by a topic file's path: the skill reads the index and
   its step headings carry the §; `tests/repo/test_procedure_index.py` checks
   the table, the files, the skill's § and that no document or `src/` names a
   topic file. The index's preamble (version history, "this document") is left
   for the trimming commit.
3. **What the coordinator reads to write a draft.** **Done 2026-11-21,
   package 0.19.0.** Reassessed
   with 2.4, after 0.18.0's compact output. The generated one-line-per-field
   rendering is dropped: what made the schemas large was structure the writer
   never writes, not the JSON form. Measured with `schema --model` on 0.18.1:
   the seven models the skill named came to 85 KB, 54 KB of it descriptions,
   and 8d's closing run spent 51 KB on 12 `schema` calls (some of
   `request-record` piped in pieces).
   - **Done 2026-11-21, package 0.19.0.** `stage-adjustment.variant`, which
     `adjust-variant` computes and refuses in a draft, is `SkipJsonSchema`, as
     `WorkerResult`'s tool-filled fields already were: 35.4 → 3.2 KB.
     `research-plan`'s `ranking` and `ranking_version` likewise (8.0 → 7.5 KB).
     The skill names `request-record` only, which holds `trip-request` whole
     (it named both, 14.5 KB read twice). The stop-candidate fields marked
     "never written" stay: `candidate_id` is required, and no step reads that
     schema. Left: about 38 KB, `request-record` 19.4 of it.
   - **`schema --model X --example`** (owner: generated, so it cannot drift as
     hand-written templates would): `request-record` (1.0 KB against its
     19.4 KB schema, `request.example_record`) and `worker-result`
     (`brief.example_result`, the run's example file); another model is
     refused (`no_example`). Each is built from the models and validated by
     `tests/cli/test_cli_route.py`, the request's against `save-request`'s
     review. D-92 states it; the skill's §1 copies the example and opens the
     schema only for a field it does not show. **Carried:** examples for the
     other drafts, if the next run shows the coordinator still reads their
     schemas whole (checks table); the descriptions, after 2.5's removals.
4. **What a research worker reads.** **Done 2026-11-21, package 0.19.0.**
   Reassessed over six worker
   transcripts (8a's two runs, 8d's closing run; `scripts/transcript_stats.py`).
   - **The contract schemas stopped being read** once the brief named the
     example (D-79): opened by 2 of 2 workers on 8a's first run, 1 of 2 on its
     second, 0 of 2 on 8d's. `worker-brief.schema.json` was opened by none.
     **Done 2026-11-21, package 0.19.0:** it is no longer written (D-79,
     research-worker.md, run-layout.md); `worker-result.schema.json` stays as
     the fallback.
   - **The fixed load is about 30 KB, not 78.** The brief's `contract`,
     `ranking` and `research_plan` are paths; only `candidates` and `sources`
     carry content, 2.5–8 KB compact. research-worker.md 16.5, source-records.md
     3, the agent definition 3–5 (topic-specific, a two-line pointer to the
     contract), the example 2. No worker read `prefetch-00N.json` or
     `merged-candidates`; two read one prefetched page text each (about 6 KB).
     What is left of the brief is 2.5's removals (about 3 of the sights
     brief's 7.8 KB).
   - **The writing turn is reasoning.** Sights: 32.9k of 55.6k output tokens
     for a 17 KB result, 37.4k of 54.9k for 18 KB, 22.8k of 39.6k for 13 KB;
     the result is about a fifth of the turn. No schema change reaches it:
     docs/plan/slice-9.md § *A benchmark for the research workers*.
   - **What a brief leaves out, said in the contract** (research-worker.md
     § What you are given): where the route has no shop or water, read before
     the brief and the reason a service candidate is in it (D-88), and the
     limits a stop's length must fit, the coordinator's (D-60). The note that
     the services worker reads the gaps from `places/places.json` was stale:
     the path hook refuses the discovery files to every worker.
5. **Derived data generated when asked, not always serialised** (owner,
   2026-11-20; scope decided 2026-11-21). **Done 2026-11-21, packages
   0.20.0–0.21.0**; what a driven run has still to show is in § *Checks for
   the next test run*. **The criterion:** a run stores the
   decisions and the inputs they read, which is what checking and replaying it
   needs; the rest is a view, computed when a step asks (`query-break` and
   `query-places` are that shape). It is D-94, which cites the cases below,
   not a survey of every layer. 2.1 has already
   answered most of that survey: no model reads the prefetch, ranking or stages
   documents whole. The coordinator reads them through a response or `jq`, so
   redundancy in them costs disk and replay size, not context. The cost to
   context is in the responses (slice 9c) and in the brief, which every worker
   reads whole. The brief stays stored although it is derived, because a
   worker has no shell to ask for a view. One minor version for 1–4 (the
   stored shapes change), with a test per removed field. Figures are from 8d's
   closing run (`20261120T075846Z-single-day-alt`), re-serialised compact,
   unless named otherwise.
   **1–4 done 2026-11-21, package 0.20.0** (D-94 states the criterion and the
   cases; D-60 amended). Replayed offline on scratch copies of 8d's closing
   run, `propose-stages` → `select-variant` → `adjust-variant` → `save-plan`
   → `validate-plan`, against the same chain on HEAD's code: the plan's days
   are identical but for the removed fields and one reworded `basis`; the
   plan's `pacing` equals the per-day copy it replaces; validation gives the
   same two warnings. Compact sizes, HEAD → 0.20.0:

   | Document | HEAD | 0.20.0 |
   |---|---|---|
   | `stages-v3` | 93.6 KB | 72.3 KB (34 windows, once) |
   | `adjustment-v3` | 37.4 KB | 0.6 KB |
   | `plan-v2` | 26.0 KB | 25.4 KB |
   | sights brief (8d's v2, fields stripped) | 7.5 KB | 5.4 KB |
   | services brief | 2.4 KB | 1.5 KB |

   Where the code differed from P1-22's list, its reader decided:
   - **Kept** (P1-22 said nobody reads them):
     - `prefetched.text` is the path of the page text that research-worker.md
       §3 tells the worker to read.
     - `cluster.members` is read by research-sights.md ("the span and members
       it names").
     - `source_ids` differs by category (a services brief mixes food, water
       and supplies), at about 25 B a candidate.
   - **Removed:**
     - The brief's `osm_type`, `osm_id`, `lat`, `lon`, `rank`, and
       `prefetched.title` and `first_line`. The worker splits `ref`
       (research-worker.md).
     - The brief's `sources`. `save-worker-result` reads the records from the
       brief's `prefetch_document`.
   - **Not added:** a day naming the windows it passes. The overlap with its
     kilometres already says which they are (D-94).
   - **Moved:**
     - `adjust-variant`, `query-break` and `save-plan` apply an adjustment
       through one function, `cli_support.apply_adjustments` /
       `current_variant`.
     - `track_locator` moved to `cli_support` with them.
   - **Left by D-48:** older runs' adjustments carry `variant` and no longer
     read.
   **5 and 6 done 2026-11-21, package 0.21.0** (D-94's last case):
   `query-ranking` (cli_research, `ranking.query_ranking`) and
   `query-research` (cli_plan, `research.query_research`), and the skill says
   when to call each one at §5. On a scratch copy of 8d's closing run,
   `query-ranking --name platforma` answers 8a's question in one call: the
   viewpoint is `absorbed` into `cluster-km-24-25`, `represented_by` the
   museum. `--topic research-sights --from-rank 16` lists ranks 16–35 of 77
   and `next_rank: 36`, in a 4.8 KB response. `query-research` lists 4
   candidates with their claims, retrievals and failures, plus 6 planned
   candidates no worker returned, in 6.4 KB.
   5. **A ranking view** (run `20261118T073335Z-single-day-alt`).
      `rank-candidates` returns the top 15 of each topic. Finding ranks 16–29
      to refill the slots the rider's "fewer ponds" freed, and finding why a
      named viewpoint (Platforma widokowa) was absent, took two scripts over
      `ranking-v1.json`: the viewpoint sat in cluster `cluster-km-24-25`,
      represented by the museum. Wanted: the whole order per topic, and for
      each ref its rank, cut reason, cluster and representative, in
      `query-places`' shape (`--name`, `--tag`, `--field`).
   6. **What research returned, per candidate.** `merge-research` and
      `save-worker-result` return only counts. Each candidate's claim
      statuses, the workers' `failed_research` and `not_researched`, and the
      per-candidate spend were read out of `merged-candidates-v1.json` and
      both results by script, for the rider's summary and the report. Wanted
      for each candidate: name, km, each claim's status and value, its
      sources, and the failures that name it.

   **Done when:** the brief and the plan carry none of 1's fields;
   `stages-v*` holds one `pacing` and one copy of each window; the adjustment
   stores no `variant`; the two views answer 5's and 6's questions without a
   script; the `D-` entry states the criterion and cites 1–6.
6. **lessons.md at review.** procedure.md §7 (Review the trip as a whole) cites lessons.md (17 KB)
   without saying what to read of it; whether a run reads it whole is 2.1's to
   show. Each lesson already says where it must land, so the review could be
   given only the lessons that have not landed yet. **Done 2026-11-21** (owner):
   - lessons.md is an inbox: a lesson leaves it when it lands, and its id is
     retired in specification/index.md § 10 naming the entry. 17 KB → about
     3 KB, holding L-08 alone.
   - Eleven ids were retired and their live citations repointed:
     - L-01 → R-01; L-02 → procedure §7;
     - L-03 and L-04 → D-20; L-05 → D-11; L-06 → D-75; L-07 → D-39;
     - L-09 → D-22; L-10 → D-16; L-11 → D-85; L-12 → procedure §4.1.
   - What only a lesson held moved into its entry:
     - L-04's limitation (an empty body cannot tell a true zero) into D-20.
     - L-05's failure into D-11. Its open class (a known-answer probe) went to
       slice-9.md's scope.
     - L-07's three ends of a day (`end_arrival` buffer-free, `finish_time`,
       `day_end_time`) into D-39, which no entry had specified.
     - L-09's observed failure into D-22's reason.
   - L-06's and L-11's open parts were already in docs/plan/engineering.md
     (§ *Daylight*; *A gap check between breaks*).
   - Procedure §7 takes the lessons in the file, which are only those no
     other layer states.
7. **Warnings that teach a reader to skip warnings.**
   Every validation since 11-18 warns on `claims_verified_or_leads` and
   `plan_inputs_are_current`; `20261118T172107Z` on `claims_have_sources` too.
   **Done 2026-11-21, package 0.22.0** (scope owner, 2026-11-21; D-29
   amended):
   - **a. `claims_have_sources` exempts a position stop** (`resolution:
     position`), beside a `derived` one: it names no place to cite. Replayed,
     `20261118T172107Z`'s warning on the Bardo and Świdnica walks passes. A
     rider's line as a source record of its own was rejected (D-12).
   - **b. The report marks each researched stop** verified, lead, untestable
     or unsourced (*Verified and leads*, written by `save-report`) from
     `Plan.researched_stops`, the verdict `claims_verified_or_leads` reads; the
     check passes on leads and warns only on an untestable period. Replayed on
     `20261120T075846Z-single-day-alt`: pass, "3 researched entries rest on
     leads", and the section lists the four stops.
   - **c. `plan_inputs_are_current`: the message only.** "Or record why the
     revision does not change this plan" is removed: nothing reads such a
     record. The request filter (each kind names the request fields it reads)
     was built, replayed and reverted: it cleared nothing in any of the four
     recorded runs since 11-18. In 8d's closing run `request-record-v1` is
     also read by `stages-v1` and `stop-candidates-v1`, which read the whole
     request and which v3's `mandatory_stops` line rightly made stale; the
     other three runs list only request versions, read the same way. P1-14
     moves to slice-9b.md item 9.

## Part 3 — the code organisation, and what is left

1. **The code-structure items**, in docs/plan/engineering.md § Code
   structure, in this order, each its own change. Decided 2026-11-21 (owner),
   on figures checked that day; each engineering.md note is deleted when its
   step lands, and the outlook note is rewritten for slice-9c.md item 7, which
   takes the lifecycle collapse and the place reference; d takes its place
   here (owner, 2026-11-21).
   - **a. Checks out of the handlers, and R7.** `_worker_result_issues`
     (107 lines) and `_candidate_reference_issues` (75) move from `cli_plan`
     to `research`. R7 enters `tests/repo/test_architecture.py`: only `runs`,
     `gpx_io` and `overpass_cache` read or write files; the network is
     `test_only_overpass_and_prefetch_touch_the_network`'s. Its three
     violations go: `research.researched_from` (842) and
     `ranking.read_ranking` (647) are one-liners whose callers read the file
     and pass the model; `stops.py` 503 splits parsing from reading, and its
     sources path (530, found by renaming `places-` to `sources-`) becomes
     required. The other handlers are d's.
     **Done 2026-11-21:** `research.worker_result_issues`; the rule is
     `test_only_runs_gpx_io_and_the_cache_read_or_write_files`. The register
     is the `sources` row whose `derived_from` names the pass
     (`cli_support.discovery_register`), not the renamed file, so `stops`'s
     `sources_path` went rather than became required, and `_carried`'s copy of
     the rename went with it. A pass outside the run has no register: its
     categories carry no source ids, beside the `input_not_in_the_run`
     warning it already raised. Package 0.22.1, a patch: no command, artifact or
     run record changed. Over `HANDLER_LINES`: 24. The engineering.md note
     *The handlers take the shape* stays, rewritten to what a left, until d
     lands.
   - **b. The `cli/` package**, after a, not after every handler is thin: once
     the checks are out the move is mechanical. `cli.py`, `cli_support` and
     the six `cli_*` modules, 7,266 of 28,599 package lines (25%).
     `test_the_deterministic_layer_does_not_import_the_cli` and
     `test_the_cli_is_a_layer_and_not_a_level` change with it.
     **Done 2026-11-21:** `cli/app.py` (was `cli.py`), `cli/support.py` and
     `cli/<group>.py`; `cli/__init__.py` re-exports `main`, so the entry point
     stays `gpx_to_trip.cli:main`. The module is `app`, not `main`, so the
     package attribute `cli.main` is not both a module and a function.
     `test_architecture.py`, `test_suite_layout.py`, `test_doc_budget.py` and
     `state_summary.py` read the subpackage by dotted name; `test_cli.py` is
     `test_cli_app.py`. architecture.md's names are renamed in place; its
     module list is still 3.2's to rewrite. Package 0.22.2, a patch: no command,
     artifact or run record changed.
   - **c. `models` split by topic**, a pure move: `models/__init__.py`
     re-exports, the schema is unchanged, no version bump. 3,512 lines, 70
     classes, imported from 46 files. The table, redrawn from the 11-12 one
     (the classes it adds; `ClaimRule`, `ResearchBudget` and `ClaimFinding`
     placed by name and file order, unverified field by field — a cycle is
     resolved by moving the class):

     | Module | Adds to the 11-12 table |
     |---|---|
     | `base` | — |
     | `request` | `ClaimRule`, `RouteInterval`, `StopRhythm`, `RiderPreferences`, `SpareTimeTaken`, `Derivation`, `LockRelease`, `RequestAmendment`, `ResearchBudget` (from `research`) |
     | `sources` | — |
     | `stops` | `NearbyPlaces`, `SettlementGroup`, `StopReading(s)`, `ConsideredPlace`, `PlaceResolution`, `PositionResolution`, `UnresolvedResolution`, `StopCandidate(s)` |
     | `stages` (new) | `StageArea`, `DayCharacteristics`, `StageVariant`, `StageProposal`, `BreakAdjustment`, `StageAdjustment`, `StageSelection` |
     | `plan` | `StretchBackups`, `UnresolvedStop`, `ClaimFinding` |
     | `research` | `FailedResearch`, `NotResearched`, `BriefCluster`, `BriefPrefetched`, `BriefCandidate`, `WorkerBrief` |
     | `ranking` (new) | `RankedPlace`, `RankedCluster`, `ClusterBin`, `TopicRanking`, `CandidateRanking`, `PrefetchedReference`, `Prefetch` |
     | `manifest` | — |

     Its former precondition, 7e task 11, is dropped: the lifecycle types are
     outside `models`, so they do not block the split.
     **Done 2026-11-21:** `src/gpx_to_trip/models/`, the nine modules above
     and `__init__.py` re-exporting every public name and holding `MODELS`;
     `schema` output for every published model is byte-identical to the one
     file's, compared against HEAD. The name dependencies moved four classes
     from the table: `ResearchBudget`, `ClaimRule` and `ClaimFinding` are
     `research`'s (nothing in `request` or `plan` names them), and
     `StretchBackups` is `stops`', so `ranking` does not import `plan`.
     `test_the_models_submodules_run_one_way` holds the direction beside
     `test_no_import_cycle`; `test_suite_layout.py` counts `models` as one
     module, tested by `test_models.py`. `models/stops.py` (892) and
     `models/research.py` (860) are over `MODULE_LINES` (800), where the one
     file was 3,512. Package 0.22.3, a patch: the unbudgeted-topic message
     names `models/research.py`; no command, artifact or run record changed.
   - **d. The handlers take the shape** docs/development/tools.md § How a
     command is built states: parse, resolve, call, wrap. Done when no handler
     holds a check or a calculation, each moved one tested in its core
     module's test file; the budget stays a warning (24 functions over
     `HANDLER_LINES` on 2026-11-21). One group's module a change.
     **Done 2026-11-21, packages 0.22.4 to 0.22.7**, one group a change, each
     replayed on `20261120T075846Z-single-day-alt` against the commit before
     it, responses and written documents identical but for wall-clock
     figures:
     - **places** (20 calls): `discovery` (new) and `resolve`; a core
       function refuses through `result.Refusal`, which `main` turns into the
       same `input_error`.
     - **plan** (25 calls, 17 documents): `research.review_worker_result`,
       `assemble` (saving a plan, `export-days`' boundaries), `report`,
       `TripRequest.date_of`.
     - **research** (12 calls, 46 documents, the prefetch answered from the
       run's recorded raws): `ranking`, `prefetch`, `stages.merge_window_km`.
     - **stages** (17 calls then 9, 10 documents): `variants` (new), starting
       from a fresh `propose-stages`, which reached `rank-candidates` and
       `save-plan` from the selection that the 0.14.0 proposal had blocked.
     - **run** (6 calls, 4 documents): `request.drafted_record`,
       `save_issues`, `refusal_reason`.
     20 functions in `cli/` are still over `HANDLER_LINES`, led by
     `_handle_find_places` 228 (the fetch, the writes and the event log:
     I/O the core may not do, and `cli.places` alone imports `overpass`).
     What they keep is reads, writes and the response. A count or a number
     a message or a document name rests on stays where it is (`passed` in
     `validate-plan`'s message, a report's version).
   - **e. Old-version reading dropped, at a minor version** (owner,
     2026-11-21). D-48 says no run is migrated, yet the package still reads
     pre-0.14.0 documents while c041f8d's later removals added nothing, so a
     0.14.0 proposal no longer reads (the 8c 3.1 d replay). The rule, amended
     into D-48: a reader accepts the documents of its own compatibility line --
     0.y before 1.0, where any minor may break it as semantic versioning
     allows, and X.* from 1.0, where only a major does -- and the version
     that breaks the line drops every shim. Counted 2026-11-21: seven
     `mode="before"` validators (`TopicRanking`, `CandidateRanking`,
     `NearestCandidate`, `StopSearch`, `StopPlacement`, `StopCandidates`,
     `StopRhythm`), seven fallbacks for a value an old document lacks
     (`stops.py` 596, `pacing.py` 452, `cli/stages.py` 322 and 890, and the
     pre-0.14.0 half of `ranking_without_backups`, `report.py` 162 and
     `cli/plan.py` 1647's older-plan case), and eight schema descriptions
     naming pre-0.14.0 data. Each goes, or keeps only its current reason.
     Package 0.23.0: what reads a recorded run changes. After d, so the
     replays of d still run against the previous commit on the same run.
     **Done 2026-11-21, package 0.23.0;** D-48 amended. Dropped: eight
     `mode="before"` validators (the seven counted and `RankedPlace`'s D-82
     triggers), the `out_of_reach` cut value nothing writes, `query-break`'s
     default detour speed (every placement records one), the report's
     tolerance of a plan an older package saved, and every pre-0.14.0 clause
     of a schema description, a message and the specification (`stops.md`,
     `request.md`). Kept, each for its current reason only:
     `ranking_without_backups` and the report's *not computed* line (a day
     placed without a discovery pass), `pacing._recorded_rhythm`'s None (a
     request that states no rhythm), and a stop with no `rule` read as the
     effort model's, which today's fixtures still build. Three tests of the
     shims went with them; two resolve fixtures named the dropped
     `reach_budget_m`. testing.md § 6 states the line as a replay limit and
     the against-the-previous-commit method d used.
2. **The architecture document's module list rewritten** for the new
   packages (1.7), and 2.3's comparison against a topic's module made.
   **Done 2026-11-21, package 0.23.1**, a patch: no command, artifact or run
   record changed.
   - The table's rows were renamed in place by 3.1 b–d; what had drifted was
     its order. `route_table` imports `pacing` and `variants` imports
     `ranking`, both listed below them; each moved under what it imports.
     `test_the_package_table_lists_each_module_below_what_it_imports` now
     holds the order and that every module has a row (a `models` submodule
     under `models`, a group under `cli.<group>`). The flow table names the
     modules 3.1 d moved logic into: `discovery`, `variants`, and `assemble`
     for `export-days`.
   - **The comparison** (2.3's method, 0.23.1): the source of the classes
     behind each draft the skill names, against `schema --model` compact.
     `request-record` 24.8 KB of source (10 classes) against a 19.5 KB schema
     and a 1.3 KB example; `worker-result` 14.0 against 9.9 and 1.7;
     `research-plan` 9.0 against 7.5; `stage-adjustment` 3.4 against 3.2;
     `day-judgement` 3.3 against 3.0; `stage-selection` 1.1 against 1.5. The
     topic's whole module, which a reader would open, is 10–34 KB
     (`models/request.py` 28.7, `research.py` 33.6). Reading a topic's module
     is never the lighter form: the schema, and the example where there is
     one, stay what a writer reads (D-92).
3. **The form of a stop line made from an answer** (P1-23, pass 8b-1; not yet
   in the procedure, checked 2026-11-20), stated once in procedure § Reading
   user input and one line in the skill: an answer that completes a line is
   appended as `; <rider's words>`; an accepted proposal is `<what was
   proposed> (accepted: «<reply>»)`; `stated` holds the question and the reply.
   Lines stay strings. The run composed three forms of its own. Written with
   2.2's split if that lands first.
   **Done 2026-11-21, package 0.23.2**, a patch: no command, artifact or run
   record changed. The form is a paragraph of procedure § Reading user input
   (index.md), with no field name, as test 1 requires; the skill's §1 has the
   one line naming `stated` under `mandatory_stops`. Judgement: no check reads
   a line's form, as the lines stay strings.
4. **What parts 1 and 2 named as left.** Listed 2026-11-21 (owner), each its
   own commit, in the order below; figures from `uv run pytest tests/repo
   -rw` and `wc` that day.
   - **a. `runs.py` under `MODULE_LINES`** (part 1's close, 1.7): 814 against
     800, from its docstring. A detail above the code moves to its `D-` entry
     (1.4's rule), the rest stays. First, as the cheapest. `models/research.py`
     (860) and `models/stops.py` (851), 3.1 c's, are not in it.
     **Done 2026-11-21, package 0.23.3**, a patch: 798 lines. The docstring's
     first three paragraphs restated D-06, D-06a, D-06c, D-43 and D-44, and
     the kinds-as-data sentence D-45; they are one paragraph citing those ids.
     Nothing moved to the specification: every dropped sentence was already in
     its entry. The containment paragraph cites D-06d.
   - **b. The specification trimmed** (part 1's close): every entry, not only
     the 11 over `DECISION_LINES` (60) — D-55 100, D-40 97, D-36 92, D-78 84,
     D-83 80, D-42 70, D-29 68, D-27 66, D-79 65, D-35 64, D-23 61 — limited to
     what another layer already states (§ *The shape of a split*). One commit
     of its own, before c and d, so they cite the entries as trimmed.
     **Done 2026-11-21, package 0.23.4**, a patch: no command, artifact or run
     record changed. 250.8 → 234.2 KB, 4,036 → 3,825 lines, every file
     smaller. Removed, each because git, another entry, the procedure, a
     docstring or docs/development/tools.md already states it: amendment
     history (*amended <date>, slice …*, *package 0.x*, *Run 1 of slice 7e*,
     a run id), slice and task numbers and docs/plan/history.md citations;
     flags, constants and function names that name the code rather than the
     rule (`--query-budget`, `--refresh`, `place_day_stops`, `CLAIMS`, the
     error-code list); and inventories (D-92's model list, D-22's consumers).
     A run named by its slice became "a recorded run" or its route; the
     evidence stays. The index's answered open questions moved to its
     *Settled since* line. **Stale text corrected, since a trim cannot keep
     it:** D-40 still described D-31's reach budget and
     `decided_stop_beyond_reach_budget` (D-86 replaced both); D-62 said
     `propose-stages` reads no `interest_categories` (D-87's weight does);
     D-79 listed a brief's `lat`/`lon` and rank, which D-94 removed, and D-94
     said no position where `at_km` stays; D-10 and D-11 still called the
     data source and detour costing open (D-11, D-49); D-37 deferred a claim
     status that D-76 built; index §4.1 named one network module, not two
     (D-80); D-78 still kept the 500 m reach cut that D-86 dropped. Over
     `DECISION_LINES`: 8, from 11 (D-40 94, D-55 93, D-36 90, D-78 76, D-29
     67, D-83 67, D-42 65, D-27 64; D-23, D-35, D-79 now under). What keeps
     them over is the decision itself, not a restatement.
   - **c. The procedure trimmed** (2.2, not started): the restatements of `D-`
     rules (cite the id), prose for steps the skill does not run, what the
     tools already enforce, and the index's preamble. No §9 obligation lost.
     A commit of its own. Today: procedure and skill 125.4 KB together, against
     122 on 11-20 and 7g's 100 KB; the index 233 lines against 226.
     **Done 2026-11-21, package 0.23.5**, a patch: no command, artifact or run
     record changed. 74.1 → 60.9 KB (stops 18.9 → 12.6, stages 8.5 → 6.6,
     index 12.6 → 10.9, the rest 0.1–1.1 each); with the skill's 51.4, 112.3
     KB. Every step's contract lines (*Takes* to *Done when*) and §9 are as
     they were. Removed: the index's version history (git holds it); prose
     restating a step's own contract lines (§7, §8, §10, §1); restatements of
     D-25, D-40, D-86, D-87, D-04a and D-15 in §6, and of D-36, D-37, D-68,
     D-71 in §5, each now its id. Stale text corrected: §6 called an area's
     duration the agent's estimate (D-83: a window's time is the rider's
     only); §4 said planning continues with the first variant (D-59: the
     agent chooses and records it); §2 said §4 checks satisfiability before
     any variant (D-57 rejected that preflight); §3.1's minutes sentence sat
     inside its outcome list.
   - **d. The skill trimmed** (2.2), a commit apart from c: it keeps the order
     of the steps and links to each topic, and restates no procedure step.
     917 lines against 717. Re-measured with c by 2.2's method.
     **Done 2026-11-21, package 0.23.6**, a patch: no command, artifact or run
     record changed. 51.3 → 41.3 KB, 917 → 775 lines (still over 717). With
     c's procedure, the planning load is 102.2 KB, against 122 on 11-20 and
     7g's 100 KB at its close. Every step, command block, flag, issue code and
     response key the skill maps a concept to is kept, in the same order.
     Removed: the reasons behind a rule, now its id (D-04a, D-06d, D-13, D-42,
     D-69, D-93); prose repeating a procedure step (§2's satisfiability, §4's
     unchosen variants, §5's obligations, §6's placement rule, §9's buffer
     history, §3.1's completing answer); what a tool enforces and says in its
     own refusal (`required_calls_missing`'s list, `save-worker-result`'s
     boundary). Stale text corrected: step 3 called discovery the run's only
     call off the machine (`prefetch-references` is the other, D-80); step 9
     cited a slice decision (D8) for what D-93 states.
   - **e. The schema descriptions shortened** (2.3, carried until 2.5's
     removals, which are done): after d, so a description the skill no longer
     relies on can go. `request-record` 19.5 KB.
     **Done 2026-11-21, package 0.23.7**, a patch: no command or run record
     changed; the worker contract a run writes carries the shorter text.
     Two thirds of the bytes were class docstrings, which pydantic publishes
     whole: `StrictModel`'s `json_schema_extra` now publishes the first
     paragraph only, the maintainer's closest-type note staying in the code
     (D-92 amended, `test_a_published_model_is_described_by_its_docstring_summary`).
     Then the 18 longest field descriptions of `request-record`,
     `research-plan` and `worker-result` cut to what to write and the id.
     `schema --model`, HEAD → 0.23.7: `request-record` 19.5 → 13.6 KB,
     `worker-result` 9.9 → 7.1, `research-plan` 7.5 → 5.4, `stop-readings`
     4.5 → 3.5, `stage-adjustment` 3.2 → 2.3, `day-judgement` 3.0 → 2.4,
     `stage-selection` 1.5 → 1.0; the seven 49.1 → 35.3 KB.
   - **Kept as it is:** what QuickStart.md keeps (1.6, owner, 2026-11-21:
     nothing to do now).
   - **Then the closing test runs** (owner, 2026-11-21): when a–e are closed,
     the owner runs both single-day samples (`example/single-day.gpx`,
     `example/single-day-alt.gpx`), which also exercise § *Checks for the
     next test run* and 2.3's carried examples for the other drafts.
   - **Before the slice closes:** the status line and § *Not decided* brought
     current; the slice's *Done when* in PLAN.md § Planning the next slice's
     form, re-measured against the 11-20 table; engineering.md's citations of
     this file (2.4, 2.5, 3.1 a and d) repointed before it moves to
     history.md.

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
| 0.19.0's schemas and examples (2.3) | Plan a day through §1, §4 and §6 from the skill. | Whether the coordinator copies `request-record --example` and opens a full schema only for a field; which other drafts' schemas it still reads whole, and their size. |
| 0.6.0's compact responses (`days`, `query-break`, `settle-stop`, `--amend`) | Plan a day through a correction round. | The coordinator opens no stage or adjustment document by script and quotes no figure it worked out itself. |
| D-94, the brief by `ref` (0.20.0) | Research a day with both workers. | Each result's candidates carry `osm_type` and `osm_id` split from the brief's `ref`, with no `worker_candidate_not_discovered` refusal; a prefetched citation resolves (`carried_sources`). |
| D-94, the views (0.21.0) | Ask for fewer of a kind at §4.1, ask why a place you named is missing, then read the research summary at §5. | The coordinator calls `query-ranking` (`--from-rank`, `--name`) and `query-research`, and opens no ranking, merge or worker result by script. |

Also from slice 8d's first run, for whoever reads the report: whether it notes
that the ascent depends on the filter, and that the track has straight-line
gaps (A-06, `DEFAULT_GAP_THRESHOLD_M`; not a priority, owner 2026-11-16).

## Left for the close

The checks above stay in this file (owner, 2026-11-20); the closing test runs
close them. The slice's *Done when* takes the consolidation's form in PLAN.md
§ Planning the next slice, measured against this file's 2026-11-20 table, and is
written at the close; part 1's is above.
