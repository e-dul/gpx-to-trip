# Slice 9e — cut the planner's and the research workers' cost

**Status: the first batch built and measured (0.34.0); the second, the last,
built and verified offline (0.35.0, § *Second batch*), not yet measured**
(2026-11-30).
Its place in the sequence is PLAN.md § Slice order: before 9d, so that the
cost measured at its close is the baseline the fixes after it run on.

## Why it is a slice

A run costs about 80–87 coordinator calls, 45–69k coordinator output and
8–12M tokens of context re-read to the close (slice 8c's runs, § *Cost
factors*), and route 1's 0.31.0 run 85 turns and 59.7k output. The first
call is 50.9k and 54.0k in VS Code (the run benchmark, testing § 4). A
research worker's cost is its writing turn: sights 30–42k output on Haiku in
the live benchmark (testing § 7), most of it the turn that writes the
result. Output costs more per token than re-read context, which is mostly
cache reads, so fewer calls and less output count for more than a smaller
context.

## What it would hold

Built in batches, each measured once after it lands against the baseline
below (§ *First batch*; owner, 2026-11-28: the token budget is tight).

1. **A lean harness for a planning run** (C-1 step 2, below). Headless with
   project settings only, the first call is 32.0k, 29.6k with the tools cut
   to the 8 planning uses (testing § 11), against 53k in VS Code: about 21k
   less on each of about 85 calls. It changes how a run is started, from a
   terminal with flags rather than the VS Code chat: the owner's call at
   design. It also settles the transcript reads (C-1 step 2, *Open*) by its
   deny rules.
2. **Fewer calls: the tool gaps** (§ *Tool gaps*): G-1 the schema read in
   pieces (with the two refusals it causes, X-22 and the readings' kinds,
   below), G-5 lines copied by script, G-6 the per-stop projection, G-7 the
   prefetch's first lines, and 29 below, drafts written through the shell.
   About 25–30 scripted calls a run, each re-reading 100–200k. G-3 and G-8
   are item 5's; G-4 goes with slice 9d § 31's fix.
3. **Moved back to slice 9b** (owner, 2026-11-30): a worker writes each
   fact once, slice 9b's item 7. Measured against the trials with `Edit`,
   what the tool could derive is 16–22% of a result and about 3% of the
   writing turn's output, below what one trial shows; it is designed in 9b
   with the `notes` cap and the sources from a log of the web calls, one
   change of the WorkerResult contract. The two findings on values outside
   the contract stay here: batch 1's row 5 fixed them.
4. **Moved back to slice 9b** (owner, 2026-11-30): research spent where the
   day turns, slice 9b's items 2, 3 and 10. With a fixed retrieval quota
   they change which pages are read, not what research costs, and they
   depend on the funnel 9b designs.
5. **The report written by code, an intermediate version** (owner,
   2026-11-28; § *The report's cost*, below). `save-report` writes the
   report's figures, so the coordinator writes only prose. It is slice 11's
   design starting point, built in part and not yet meant to be good: the
   savings start before slice 11, which refines it (§ *To sync with slice
   11*).
   As much as the run's documents hold goes to code (owner, 2026-11-28);
   slice 11 decides the rest on the reports this version produces.
   - **Code writes:**
     - each day's figures: distance, ascent, start, riding time, stop
       minutes, arrival, finish and day end with the buffer stated once,
       the hard limit, sun times from `schedule.daylight`, the day's
       `boundary_reason`;
     - the stop table (arrival, km, stop, minutes, detour) from the plan,
       never recomputed, its note column the stop's research verdict and
       source kind (verified or lead, official, Wikipedia, OSM);
     - the plan's `assumptions`, `open_questions` and `verification_tasks`,
       and each day's `uncertainties`, as they are: a late item goes into
       the plan before `save-plan` (RP-2 at its starting point);
     - what research could not settle, from the results' `uncertainties`
       (from slice 9b's item 7 once it lands, as written until then);
     - the sources: fixed attribution for OpenStreetMap (© OpenStreetMap
       contributors, ODbL) and Wikipedia, then each of the plan's `sources`
       on one line (title, publisher, tier, retrieval date, URL) as the
       plan holds it, with the not-searched rows as today. §9's register
       is then code's and complete for what the plan cites; the register
       over every retrieval (RP-1) is slice 11's.
     - The notice, the backups and the verified-or-lead lines stay as they
       are.
   - **The coordinator writes** two `TO WRITE` markers, edited in place: why
     the plan is what it is (under the stop table), and places left out
     with anything the plan lacks (under the assumptions). `report_issues`
     still counts a marker left.
   - **Built as slice 11's content core:** the rows and figures are data,
     with a provenance class each, and a Markdown layout renders them, so
     slice 11 adds the edits file, the map and HTML on it rather than
     rewriting it.
   - **Choices it makes early**, slice 11's starting points: provenance as
     a legend plus exceptions; a stop after the end of riding listed after
     the arrival (RP-6); checklist items from `verification_tasks` (RP-2).
   - **Not in it:** a register row per retrieval and source (RP-1), the map, images, HTML, the
     edits file, the catalogue (RP-4), backups a rider can choose between
     (X-12: the backups stay as code writes them today), a multi-day loop
     past what the plan's days give. No run id, run path, requirement or
     decision id in what code writes (§9); the base is the structure of
     `runs/20261123T204155Z-single-day/report-v1.md`, not those lines of
     it.
   - **Monitored:** `run_benchmark.py` records the report window as its own
     figures (calls, output, context read), the window as § *The report's
     cost* defines it.
6. **A script that bumps the version** (owner, 2026-11-30): `pyproject.toml`
   holds it, and `__init__.py` reads it through `importlib.metadata`; the
   script sets it.

## First batch

Owner, 2026-11-28. The fixes that need no design, with item 5, built
together and measured by one smoke run and one worker set. G-6's form and
the worker fix's place are taken at the recommendation.

**State (2026-11-28):** rows 1–9 built and verified offline (0.34.0,
§ *As built*); the smoke run measured, and three follow-ups from it built:
the `request-record` example shows `break_every`, the skill writes the day
judgement from its example (which now holds `provisional`), and
research-worker.md names a source's `tier`. `sights-constant` × 6 run
(2026-11-30, § *As built*): 3 before workers got `Edit`, 3 with it. Batch 1
is measured.

| # | What | Fix |
| --- | --- | --- |
| 1 | Drafts written through the shell (29, below) | The skill: a draft is written with the Write tool, then its command runs on the path in a call of its own |
| 2 | The readings' kinds (below) | The `kind` enum in the skill's step 3.1 |
| 3 | G-1, the schema read in pieces | `schema --model <model> --example` for `stop-readings`, `stage-selection`, `stage-adjustment`, `research-plan`, `day-judgement`, `plan` and `request-amendment`, each example validated by its model |
| 4 | X-22 (below) | The `request-record` example shows `stop_preferences` and `notes`, and `DailyLimits`, `RiderFacts`, `RiderPreferences` and `SpareTimeTaken` |
| 5 | A worker's kind outside the vocabulary, text where a number goes (below) | The worker definitions name the kind enum and the claims that take a number; the contract's example unchanged |
| 6 | G-7, the prefetch's first lines | `rank-candidates` or `query-ranking` carries each name's prefetched `first_line` |
| 7 | G-6, the per-stop projection | `--field` takes a wildcard over a list (`days[*].stops[*].name`) |
| 8 | Item 5, the report written by code | As item 5 says; a minor version |
| 9 | Item 5's monitoring | `run_benchmark.py` records the report window |

**Not in it:** G-5 (a reading names its line by index: a stored shape,
the owner's call); items 1, 3 and 4 (design first); G-4 (with slice 9d
§ 31).

**Measured by** (live; the owner's go first):

- one smoke run of `route-1-baseline`, read with `run_benchmark.py
  --recorded --session` and `--against` the smoke sets below; it also shows
  whether a worker's kind is still refused (smoke run 2 refused `shop`);
- `worker_trial.py` on `sights-constant`, `--trials 5`, against its
  2026-11-26 set: no before set is run, and the web's drift since then is
  accepted. The `instructions` digest moves with row 5, the `brief` digest
  does not.

**Done when:** on the smoke run the coordinator's turns, output and cache
read fall against the smoke sets, labels and properties no worse; no
refused save from G-1, X-22, the readings' kinds or a worker's kind; the
report window's calls and output fall against § *The report's cost*, and
no figure in the report's code-written parts is retyped by the coordinator;
on `sights-constant` no refused save in 5 trials (1 of 3 before). The
figures go in the as-built record.

### As built (0.34.0, 2026-11-28)

**Verified offline:** `uv run pytest` passes and ruff is clean.
`replay_versions.py` over the 12 scenarios: no document differs from HEAD.
No scenario replays `save-report`, so the report was checked on a scratch
copy of route 1's run: written from `plan-v1.json` with 2 markers, the
graders all pass. `report_window` on the three baseline transcripts gives
§ *The report's cost*'s figures exactly.

**Decided while building:**

- Row 3: the examples are one module, `examples.py`. The `plan` example is
  the draft `save-plan` takes (no days, request or sources), and the
  amendment example is tested by applying it to the request record's.
- Row 5: the kind enum and the value shapes went into `research-worker.md`,
  the contract both workers read, instead of the two definitions: one rule
  in one place. The `instructions` digest moves with it.
- Row 6: `query-ranking` carries `first_line` only from a prefetch of the
  same ranking (`prefetch`: `used`, `other_ranking`, `not_run`).
- Row 7: `*` maps over a list only; on an object it is a field name.
- Row 8: the header and the backup and verified-or-lead lines are unchanged,
  with their run id, paths and decision ids (slice 11's). Research per stop
  is the D-29 verdict and the cited tiers; an official page with no period
  reads "period not stated". The day's `uncertainties` stand for what
  research could not settle until item 3 lands.
- Row 9: the window runs from the first call naming `save-report` or a
  `report-v<N>.md` to the last, the turns between counted whole.

**Seen, not built:** what the code-written report loses against route 1's
hand-written one, recorded for slice 11 (slice-11.md § *From slice 9e's
intermediate report*).

**Only a live run shows:** whether the coordinator uses the examples, the
wildcard and the first lines instead of scripts; whether it fills both
markers without retyping a figure; whether a worker still writes a kind
outside the vocabulary.

**The smoke run** (2026-11-28, `smoke-route-1-baseline-20261128T101342Z`,
run `20261128T101614Z`, 0.34.0 on `8e6eb94` with the batch copied in):

| Run | Turns | Output | Cache read | Report window: turns, output, context | Workers' output | Wall |
| --- | --- | --- | --- | --- | --- | --- |
| baseline run 1 (old accept rule) | 74 | 43.5k | 6.9M | 6, 4.3k, 0.86M | 48.2k | 14.1 min |
| baseline run 2 | 80 | 49.0k | 8.0M | 7, 6.8k, 1.05M | 53.7k | 16.2 min |
| after batch 1 | 80 | 46.7k | 8.1M | 2, 5.1k, 0.30M | 53.1k | 13.8 min |

- **Used as meant:** every draft through the Write tool, no heredoc; the
  `stop-readings`, `stage-selection` and `request-amendment` examples;
  `propose-stages` read with `*` (4 calls); the report read once and edited
  once, both markers filled, no projection of the plan for it.
- **Not used:** `request-record` read as a schema in 4 calls for
  `break_every` and `StopRhythm`, which its example does not show (the
  rider asked for a snack every 25 km); `day-judgement` read as a schema
  although the skill names its example; `query-ranking`'s first lines not
  read (the prefetch read by `head`).
- **Other calls:** 5 tracing `plan_inputs_are_current` through the manifest
  (G-4, slice 9d § 31); 4 reading D-85 in docs/specification/ for whether a
  rider's snack stop folds into a break, which the procedure does not say.
- **Refused:** none of row 1–5's. Two others: `amend_change_unaccounted`
  on an amendment, repaired; the sights result with a source's `tier` null
  (`invalid_plan`), repaired by the coordinator: a value outside the
  contract that row 5 did not name.
- **Labels and properties:** properties as before; `lake-in-plan` 0 of 1
  (1 of 1 before): the lake line was settled to the bathing place on the
  lake's shore, not the lake, a choice among `query-places` candidates.
- **Against *Done when*:** the report window's calls and context fell
  (2 against 5–7 turns, 0.30M against 0.73–1.05M) and its output did not
  (5.1k: the prose is longer than before). Turns and cache read did not fall
  against either run, output only against run 2. One run each: inside the
  runs' spread.

**The worker set** (2026-11-30, `sights-constant` × 3,
`worker-sights-constant-20261130T080120Z.json` in the trial directory;
0.34.0 on `197f253` with the working tree copied in: the three follow-ups
and the direct imports from `models.*`, `dirty` true). Median, min–max:

| Measure | 2026-11-26 set | This set |
| --- | --- | --- |
| refused saves | 1 of 3 | 0 of 3 |
| S-7, the fortress's hours page | 0 of 3 | 2 of 3 |
| output | 32.7k (30.8–42.4k) | 43.2k (39.8–45.2k) |
| writing turn's output (the last write's) | 20.5k (18.5–32.9k) | 5.8k (5.5–29.1k) |
| turns | 6 (6–7) | 12 (8–13) |
| peak context | 64k (63–77k) | 76k (76–86k) |
| web calls, retrievals | 12, 12 | 12, 12 |
| worker time | 175 s | 221 s |

- **No value outside the contract**: no kind, number or `tier` refused.
- **Output rose from rewrites, not from the follow-ups.** Trials 1 and 3
  wrote the result, read it back and wrote it whole again: trial 1 four
  times (the first write left out three researched candidates; the third
  dropped the viaduct; the fourth restored `budget_note`), trial 3 twice (a
  candidate named as two churches at once). Each tried `Edit`, which the
  worker does not have, then rewrote the whole 12–13 KB file, 5.5–6.1k
  output a write. The first write's turn was 18.1k and 22.5k output, as
  before; `writing_turn_output_tokens` reads the last write's turn, so its
  median of 5.8k is a rewrite and not a fall (trial 2, one write, 29.1k).
  The reasoning is redacted in the transcript: why it revised is read from
  what changed between the writes.
- **S-7** rose with the brief unchanged: the web's drift, not the batch.
- One read refused: trial 2 read `workers/prefetch-003.json`, outside the
  worker's paths.
- **Fix, built** (owner, 2026-11-30): both workers are granted `Edit`, which
  their path hook already narrowed to the brief's `output_path` (D-91), and
  research-worker.md says a correction is an edit, never the whole file
  written again. `test_worker_hook.py` allows an Edit of the worker's own
  result and checks every file tool a definition grants is one the hook
  narrows. Item 3 would also shrink what a first write carries.
- **Checked live** (`sights-constant` × 1,
  `worker-sights-constant-20261130T082054Z.json`): one Write (14.4 KB, its
  turn 23.9k output), then one Edit of 482 output tokens removing
  `"tools": null`, no read back, no refused call or save; 39.9k output, 8
  turns, 194 s; S-7 0 of 1.
- **Two more** (`worker-sights-constant-20261130T082904Z.json`): one Write
  each (14.6 KB and 17.7 KB); one trial then made five Edits in a single
  1.3k turn, each shortening a candidate's `uncertainty`, the other none.
  The three trials with `Edit`, median (min–max) against the 2026-11-26
  set: output 38.2k (37.9–39.9k) against 32.7k, turns 7 (7–8) against 6,
  the writing turn 27.5k (23.9–28.6k) against 20.5k, worker time 186 s
  against 175 s; no refused save; S-7 1 of 3. A new save code,
  `worker_candidate_without_source` (a warning), in one trial.
- **Against *Done when*:** no refused save in 6 trials (3 before `Edit`, 3
  with it), against 1 of 3 on 2026-11-26. Output is above the 2026-11-26
  set in all 6: the first write is larger (14–18 KB; 15.0–15.7 KB in
  slice 8c's runs), the result's content, which item 3
  addresses.
- **The before, on today's web** (`879c756`, 0.33.5, clean; one trial,
  `worker-sights-constant-20261130T083728Z.json` in its own trial
  directory): 34.6k output, 6 turns, the writing turn 24.1k, 177 s, one
  Write, no refusal, S-7 0 of 1; a 11.4 KB result with 3 candidates, 4
  sources and 8 `failed_research`. The three trials with `Edit` wrote
  14.4–17.7 KB with 5–10 candidates and 6–7 sources. Output per KB of
  result is about the same (3.0k before, 2.1–2.8k after): the rise is the
  result carrying more, not the writing. One trial before: whether the
  batch makes it carry more, or the trials' spread does, is not shown
  (2026-11-26's set: 3–6 candidates).
- **Seen, not fixed:** what the trials show about what reaches research
  (candidates no search identifies, prefetched candidates skipped, a brief
  naming a file the worker may not read) is slice-9b.md § *From slice 9e's
  worker trials*.

**The baseline is measured already** (owner, 2026-11-27: no run before the
slice). The coordinator, from the run benchmark's record of route 1's driven
run (`tests/fixtures/scenarios/route-1/benchmark.json`) and the smoke draft's
sets (untracked, `~/gpx-trial-smoke/results/`, for `--against`):

| Run | Package, harness | Turns | Output | Cache read | First call | Peak | Workers' output | Wall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| route 1, driven (`20261123T204155Z`) | 0.31.0, VS Code | 85 | 59.7k | 10.5M | 50.9k | 193k | — | 31 min |
| smoke `route-1-baseline`, run 1 (old accept rule) | 0.33.5, SDK, project settings | 74 | 43.5k | 6.9M | 35.0k | 147k | 48.2k | 14.1 min |
| smoke `route-1-baseline`, run 2 | the same | 80 | 49.0k | 8.0M | 35.3k | 159k | 53.7k | 16.2 min |
| smoke `route-1-lake-edit` | the same | 77 | 47.6k | 7.4M | 35.3k | 154k | 58.4k | 14.6 min |

The workers: the four cases' `benchmark.json` in `tests/fixtures/workers/`
(testing § 7), first set 2026-11-26.

**Measures after.**
- Item 1: the smoke runner already starts the planner headless with project
  settings, so its 35k first call is item 1's outcome without the tool cut;
  the driven run's 50.9k is the before. The after is the launch a rider will
  use, read at its first call (a few calls, no whole run).
- Item 5: the report window's calls, output and context read, against
  § *The report's cost*; the report's figures equal to the plan's.
- The first batch: § *First batch*.

**Measured by** (owner, 2026-11-30), after the second batch: the owner's
driven run started by the launcher; one smoke run of `route-1-baseline`;
`worker_trial.py` once each on `sights-constant` and `services-constant`.
Live runs, the owner's go first.

**Done when**: a rider's launch starts below the driven run's first call;
on `route-1-baseline` the coordinator's turns, output and cache read fall
against both runs above, its labels and properties no worse; on the
constant worker cases no refused save, the workers on Haiku at medium
effort; the report window's calls and output fall, no figure in the report's
code-written parts retyped by the coordinator; the figures measured once,
in the as-built record. One run of each: a fall inside the spread batch 1
showed is recorded as such.

## Second batch

Owner, 2026-11-30. The last batch: built together, measured as § *Measured
by* above says.

| # | What | Fix |
| --- | --- | --- |
| 1 | Item 6, the version | `__init__.py` reads `importlib.metadata.version("gpx-to-trip")`, so `pyproject.toml` is the one source. The script sets it and runs `uv sync` so an editable install reports it (the as-built check dropped, owner, 2026-11-30). `replay_versions.py --ref` puts a ref's source first on `sys.path` while the version comes from the installed package: a ref made after this change replays stamped with HEAD's version. Accepted |
| 2 | Item 1, the launcher | `scripts/runtime/plan_trip.sh` starts interactive `claude` from the repository root with `--setting-sources project --strict-mcp-config`, the tools the smoke runner gives (`smoke_run.TOOLS`: the 7 planning tools, `Agent`, `WebSearch`, `WebFetch`), and its live sandbox settings (Overpass, Wikidata and Wikipedia allowed; the denied paths settle the transcript reads, testing § 12). `--model` and `--effort` pass through, today's (Opus, medium) the default. The first message stays `/plan-trip`. Expected first call: the smoke runs' 35k |
| 3 | The planner's model and effort, recorded | `run_benchmark.py` reads both from the transcript, where every call carries them; the launcher hands them to `create_run` through the environment, and `run.json` carries them beside `tool_version`, null for a run it did not start. That the variables reach a command run through the sandboxed Bash is checked at the launcher's first run |
| 4 | G-5, a reading names its line by id | A stop reading names its request line by `candidate_id(field, line)`, which `save-request`'s response and the `request-record` example list per line. The tool writes the verbatim `line` into the stored reading from the request version named by flag: the stored shape is unchanged. An id holds across versions where an index would shift; an edited line has a new id, and a reading naming the old one is refused. Amendments are unchanged: a field named is replaced whole (owner, 2026-11-30). The scenarios' recorded readings (5 files) are converted to ids once, by script |
| 5 | Batch 1's loose ends | The skill's day-judgement step names its example, §4.1's names `query-ranking`'s `first_line`. After the owner's review of batch 1. Whether a rider's snack stop folds into a break is slice 9d #27's rule question (owner, 2026-11-30) |
| 6 | The workers' effort, pinned | `effort: medium` in both worker definitions, so the launcher's `--effort` moves the coordinator only and the worker trials' sets stay comparable. The model is pinned there already (`claude-haiku-5-5`). Checked on one worker's transcript at the launcher's first run |

**Not in it:** item 3, a worker writes each fact once, with the `notes` cap
and the sources from a log of the worker's web calls: slice 9b (owner,
2026-11-30).

### As built (0.35.0, 2026-11-30)

**Verified offline:** `uv run pytest` passes (1815) and ruff is clean. The
12 scenarios replay as recorded through `test_workflow_regression` on their
converted readings. `replay_versions.py` against HEAD was not run: HEAD's
`resolve-stops` refuses a draft naming lines by id, so every scenario would
differ by construction.

**Decided while building:**

- Row 1: `bump_version.py` takes `X.Y.Z` or `major`, `minor`, `patch`, sets
  it and runs `uv sync`, nothing else: the check that the active slice's
  as-built record names the version is dropped (owner, 2026-11-30: a bump is
  an independent, simple operation). The dev skill's commands and
  self-review's version item name it.
- Row 2: the tools, domains and sandbox settings moved from the trial runners
  into `scripts/runtime/planner_session.py`, which `planner_trial.py`,
  `smoke_run.py` and the launcher read: one source, so a smoke run measures
  the session a rider gets. Denied at launch: every other project's transcript
  folder and scratch, and, in the repository's own, every transcript, session
  folder and `memory/` already there (383 paths on this machine, 69 KB of
  settings), each to Bash by the sandbox and to Read, Grep and Glob by a
  permission rule. The repository is readable, `tests/` and `docs/plan/`
  included: a rider's route is not a fixture. `--permission-mode
  acceptEdits`, as the smoke runner. README and QuickStart start a run with
  the launcher; `/plan-trip` in any session still works.
- Row 3: the manifest's `planner_model` and `planner_effort` take
  `GPX_TO_TRIP_PLANNER_MODEL` and `GPX_TO_TRIP_PLANNER_EFFORT`, null where
  unset. `transcript_stats` lists each agent's `models` and `efforts` as its
  calls carried them, each once; `run_benchmark` keeps them per agent in
  *session* and the manifest's two in *recorded*.
- Row 4: the draft is `StopReadings` of `LineReading` (`candidate_id` and the
  reading); the stored `StopReading` keeps `field` and `line`, written by
  `resolve-stops` from the request version (`resolve.read_lines`). Both share
  `LineReadingParts`, so a stored reading's keys now serialise with `field`
  and `line` last; the keys are unchanged. An unknown id is
  `stop_line_not_in_request`, its message listing the version's ids and
  lines. `save-request` answers `stop_lines` (id, field, line, both fields);
  `schema --model request-record --example` shows the example's beside it as
  `response`, and the `stop-readings` example's ids are its four lines'.
  D-55 amended. Converted by script: 12 scenario readings files and the
  multi-day dry run's cases, 97 readings, not the 5 files the row counted;
  `extract_scenario.py` writes ids from now on.
- Row 5: both lines were in the skill from batch 1's follow-ups; nothing
  added.
- Row 6: `effort: medium` beside `model` in both definitions; the worker
  benchmark's `instructions` digest moves with it.

**The worker trials** (2026-11-30, one each, 0.35.0 on `05c2630` with the
working tree copied in, all 59 pending paths, `dirty` true;
`worker-sights-constant-20261130T113726Z.json` and
`worker-services-constant-20261130T113821Z.json` in the trial directory),
against the 2026-11-26 sets, median (min–max):

| Measure | sights 2026-11-26 | sights | services 2026-11-26 | services |
| --- | --- | --- | --- | --- |
| refused saves | 1 of 3 | 0 | 0 of 3 | 0 |
| output | 32.7k (30.8–42.4k) | 42.9k | 7.8k (6.1–9.3k) | 8.8k |
| writing turn | 20.5k (18.5–32.9k) | 31.0k | 3.4k (1.3–4.8k) | 6.2k |
| turns | 6 (6–7) | 7 | 7 (6–8) | 6 |
| peak context | 64k (63–77k) | 77k | 26k (23–29k) | 27k |
| candidates, sources | 4.5, 6.5 | 5, 8 | 0, 0 | 2, 0 |
| worker time | 175 s | 207 s | 49 s | 50 s |
| label | S-7 0 of 3 | 0 of 1 | S-11 2 of 3 | 1 of 1 |

- **Row 6 checked:** both workers' transcripts carry `claude-haiku-5-5` and
  `effort: medium` on every call.
- No refused save or call, no schema read. Sights wrote once (no rewrite);
  its output, 42.9k, is just above the 2026-11-26 set's top (42.4k).
  Services wrote two candidates where the 2026-11-26 set wrote 0–1, which
  its larger writing turn follows. One trial each: no fall in output.

**Where a sights worker's output goes** (2026-11-30, offline, every
`sights-constant` trial whose result and transcript are on disk: the
2026-11-26 set, 0.33.5 on today's web, batch 1's six, 0.35.0's one). The
thinking tokens are the transcript's `output_tokens_details`; the result
split by part with a scratch script.

| Trial | Output | Thinking | Writing turn: output, thinking | Result KB | Candidates | Notes KB | Sources KB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 11-26 t1 (save refused) | 32.7k | 25.2k | 18.5k, 13.4k | — | — | — | — |
| 11-26 t2 | 42.4k | 33.2k | 32.9k, 26.0k | 16.6 | 6 | 2.5 | 5.7 |
| 11-26 t3 | 30.8k | 23.7k | 20.5k, 15.6k | 11.6 | 3 | 1.6 | 3.2 |
| 0.33.5, today's web | 34.6k | 27.5k | 24.1k, 19.4k | 11.9 | 3 | 2.2 | 3.4 |
| batch 1, one write | 43.2k | 35.0k | 29.1k, 23.2k | 13.6 | 5 | 2.3 | 4.7 |
| batch 1 + `Edit` t1 | 39.9k | 31.2k | 23.9k, 17.7k | 14.1 | 5 | 2.6 | 4.3 |
| batch 1 + `Edit` t2 | 38.2k | 28.0k | 27.5k, 21.3k | 14.3 | 5 | 3.1 | 4.2 |
| batch 1 + `Edit` t3 | 37.9k | 28.3k | 28.6k, 21.2k | 18.1 | 10 | 3.3 | 4.2 |
| 0.35.0 | 42.9k | 35.2k | 31.0k, 25.4k | 13.5 | 5 | 1.6 | 5.2 |

(Batch 1's two trials that rewrote their result are left out: their
writing turns are rewrites.)

- **Three quarters of a sights worker's output is thinking**, 74–82% in
  every trial; the result itself is 5–7k tokens of the writing turn. The
  thinking is redacted, so what it weighs is not read.
- **The result did not grow.** 11.6–16.6 KB before, 13.5–18.1 KB after,
  candidates 3–6 against 5–10, notes and sources inside the same range.
  Batch 1's record above read the rise as the result carrying more; on all
  trials it is not.
- **The writing turn's thinking rose a little:** 13.4–26.0k before (median
  17.5k), 17.7–25.4k after (median 21.3k), on identical inputs. The spread
  across identical trials (13k) is larger than the shift (4k): with 4 trials
  before and 5 after it is a lean, not shown. It would fit the new rules
  each value is checked against before the write (the kind enum, a bare
  number, 300 characters, a `tier`, "refused and nothing saved"), which the
  redacted thinking cannot confirm.
- **For slice 9b:** the cost of a sights worker is its thinking before the
  write, so item 3 (each fact written once) moves the 5–7k it writes, not
  the 18–26k it thinks. The worker's effort (medium, pinned by row 6) is the
  lever on the thinking, and a measure of it would need its own trials.

**The smoke run** (2026-11-30, `smoke-route-1-baseline-20261130T114651Z`,
run `20261130T115157Z`, 0.35.0 on `05c2630` with the 59 pending paths copied
in), against § *The baseline is measured already* and batch 1's run:

| Run | Turns | Output | Cache read | First call | Report window: turns, output, context | Workers' output | Wall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline run 1 (old accept rule) | 74 | 43.5k | 6.9M | 35.0k | 6, 4.3k, 0.86M | 48.2k | 14.1 min |
| baseline run 2 | 80 | 49.0k | 8.0M | 35.3k | 7, 6.8k, 1.05M | 53.7k | 16.2 min |
| batch 1 | 80 | 46.7k | 8.1M | 35.8k | 2, 5.1k, 0.30M | 53.1k | 13.8 min |
| batch 2 | 84 | 43.9k | 8.4M | 36.7k | 2, 1.3k, 0.30M | 45.7k | 12.9 min |

- **Against *Done when*:** output fell against run 2 and batch 1, level with
  run 1; turns and cache read did not fall against any. The report window
  held batch 1's 2 turns and 0.30M and its output fell (1.3k against
  4.3–6.8k). Properties as before; labels as batch 1, `lake-in-plan` 0 of 1
  again (1 of 1 in run 2). One run: inside the spread.
- **Planner and workers:** the coordinator on `claude-opus-5-5`, both workers
  on `claude-haiku-5-5`, every call at `effort: medium`, as the transcript
  records them (row 3's reading, row 6's pin).
- **Where the time went** (the event log, 764 s from `new-run` to
  `close-run`): every command but two took 0.8 s in all. Discovery
  (`find-places-along-route`) 219 s, 7 Overpass queries in series, none
  cached (42, 31, 28, 54, 16, 16 and 31 s), run in the background while the
  request was settled; the research window, from `save-research-plan` to the
  last worker's save, 205 s, the sights worker 190 s of it (services 40 s);
  `prefetch-references` 22 s, run twice (the §4.1 answer changed the request,
  so the ranking and the prefetch ran again). The rest is the coordinator's
  turns: 431 s of model time in its transcript, 54% of the session. Across the
  five smoke runs discovery took 95–219 s on the same 7 uncached queries
  (the slowest query 31–56 s), research 188–298 s, prefetch 21–22 s each
  time, run twice in all five.

**The owner's driven run** (2026-11-30, run
`20261130T123033Z-single-day-alt`, route 2, started by
`plan_trip.sh --model sonnet --effort high`; 0.35.0 on `ac18954`, dirty):
closed, plan v2 accepted after 9 rider messages, 7 request versions and one
rejected plan.

| Run | Coordinator | Turns | Output | Cache read | First call | Peak | Workers' output | Wall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| route 2, driven (`benchmark.json`, 0.33.2, VS Code) | Opus, medium | 73 | 55.9k | 8.9M | 54.0k | 192k | — | 29 min |
| this run (launcher) | Sonnet, high | 110 | 84.4k | 15.3M | 39.7k | 234k | 56.5k | 39 min |

- **The launcher works as built:** the session started; its first call was
  39.7k, below the VS Code run's 54.0k (14.3k less, 28.0k of it the harness);
  the manifest holds `planner_model: sonnet`, `planner_effort: high`, so the
  variables reach `new-run` through the sandboxed Bash; the close exported
  the dialogue. The interactive first call is about 3k above the smoke
  runs' 35–37k.
- **Not comparable on cost:** a different route's driven run, with more
  rounds (a rejected plan and 7 request versions), on another model. Turns
  and output are higher, and the price per token is Sonnet's: the owner's
  reading is that Sonnet at high is much cheaper and good enough for smoke
  runs, which a smoke run per setting would measure (§ *What it leaves
  out*).
- **Batch 1's rules held on Sonnet, mostly:** 22 drafts through the Write
  tool and 2 through a heredoc (selection drafts); 6 examples read, 3
  schemas read whole (`trip-request`, `request-amendment`, and one for an
  unknown model). One wait for the background prefetch by `pgrep` and
  `tail --pid`, 150 s.
- **Workers** on Haiku at medium, as pinned: sights 35.9k output, 6 turns,
  175 s; services 20.6k, 6 turns, 110 s.

**Found: the sandbox prompts for every website the prefetch opens.** The
owner was asked to allow each web connection. `prefetch-references` fetches
each ranked candidate's Wikipedia summary and its `website` (D-80), from
Bash, so each website's domain is outside the sandbox's allowed domains
(Overpass, Wikidata, Wikipedia). Interactive, Claude Code asks per domain:
this run's first prefetch took 66.7 s, 7 of 15 failed, and the fetched pages
include shop websites (Dino, Biedronka, Żabka, Lewiatan). Headless, nobody
answers, so the fetch fails silently: every smoke run's two prefetches failed
14 of 20 references (`prefetch_failed`), the websites, and the workers got
Wikipedia summaries only. The smoke runs have measured a prefetch without
websites from the start.

**Fix, built** (owner, 2026-11-30): the planner's Bash may reach any host,
the files denied as before. `planner_session.DOMAINS` is `["*"]`, which the
launcher and the smoke runner's `live` take; the planner evaluation stays
offline. Checked on Claude Code 2.1.332 by one headless Haiku call per
setting, `curl` from the sandboxed Bash: `["*"]` reached biedronka.pl (302)
and example.com (200), with `example.com` in `deniedDomains` refused under
`"*"` too, so the filter stays on; `["*.*"]` allowed nothing; today's list
refused both and reached Wikipedia. The CLI's own settings text names a bare
`"*"` only for `deniedDomains`: a CLI update can move this, so the next
smoke run's prefetch (no `prefetch_failed` for a website) is its check. No
package change, so no version: the smoke figures before it measured the
prefetch without websites.

**A smoke run at Sonnet, high** (2026-11-30,
`smoke-route-1-baseline-20261130T132143Z`, run `20261130T132422Z`; 0.35.0 on
`ac18954` with the pending paths copied in, the any-host sandbox included;
`smoke_run.py --planner-model sonnet --planner-effort high`, new flags that
reach the manifest as the launcher's do), against the same day's Opus-at-medium
run:

| Run | Turns | Output | Cache read | First call | Peak | Workers' output | Rider messages | Wall | Stop |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Opus, medium | 84 | 43.9k | 8.4M | 36.7k | 158k | 45.7k | 6 | 12.9 min | closed |
| Sonnet, high | 100 | 74.0k | 12.9M | 36.9k | 201k | 52.5k | 7 | 16.5 min | wrapped up at 80% of the output cap |

- **Sonnet at high spends more tokens on one scenario:** output +69%,
  cache read +54%, turns +19%, model time 572 s against 431 s. Whether it
  is cheaper is its lower price per token against this; one run each.
- **Labels and properties the same** as Opus's (5 of 6, `lake-in-plan` 0
  of 1 in both); the run stopped by the rider model at 80% of the output cap
  rather than closing on an accepted plan.
- **Its own faults:** a reading refused (`stop_lock_read_twice`: a lock line
  read beside the identical stop line, D-72), repaired; three calls that
  opened a `stages/` document by script (`stages_opened` 3, Opus 0); the
  report window ran 23 turns, 18.5k output, because the rider asked a change
  after the first report and the window runs to the last report call.
- **The sights worker** (Haiku, medium, as pinned) wrote all 8 candidates
  without `name`: `save-worker-result` refused twice (`invalid_plan`) and
  the coordinator filled the names from the brief by script. A value
  outside the contract batch 1 did not name; one trial.
- **The prefetch reaches the websites:** 5 of 20 references failed, against
  14 in every earlier smoke run, and each failure is the site's own (404,
  two 502s, two Wikidata entities with no Polish article). The any-host fix
  holds.
- **Overpass:** the first query failed once (`SSL: UNEXPECTED_EOF`) and its
  retry answered; discovery complete, 162 s.
- **Smoke runs default to Sonnet at high** (owner, 2026-11-30;
  `smoke_run.PLANNER_MODEL`, `PLANNER_EFFORT`), and `route-1-baseline`'s
  output cap is 110k (74k, 1.5× the Opus draft's runs), so a Sonnet run
  closes rather than wrapping up at 80%; `route-1-lake-edit`'s too (72k),
  its Opus runs' output (47.6k) close to the baseline's. The price comparison is future.md § *Cheaper models and
  further delegation*.

**Seen, moved to slice 9d #35 (the spare time) and slice 9b (*Unnamed
places reach the plan as stops*): the first plan left the spare time
unused.**
The rider asked for "many small stops", 5 minutes each, and deferred the
spare-time question until after the first plan (2 h 13 min of room). Plan
v1 held 5 stops, 54 min, the day done by 14:34 against a 17:00 limit; the
rider rejected it ("too many interesting stops are omitted along the way")
and named the stops for v2: 11 stops, 1 h 40 min, done by 15:24. Two of v2's
stops are unnamed OSM places ("attraction at km 34.9", "attraction at km
42.2"), and every stop's research reads "lead, not verified".

## What it leaves out

- The split of the procedure by reader (slice 9c): it changes what a run
  does, so a run could not tell its effect apart from the cost.
- The planner's model, and delegating more (the report to a cheaper model):
  V2, docs/plan/future.md § *Cheaper models and further delegation*. The
  owner's next driven run tries a lower-cost coordinator setting (owner,
  2026-11-30; the order Opus medium, today's, > Sonnet high > Opus low >
  Sonnet medium), to feel the difference before smoke runs measure it: a
  smoke run per setting only if that run calls for one.
- A re-rank reusing the prefetch (slice 9d #22): time and storage, no tokens.
- The report's map, edits file, catalogue and HTML, and its open questions
  past item 5's choices: slices 11 and 12.

## Measured before design

Moved from slice 9c (owner, 2026-11-27), as they were measured.

### Cost factors (coordinator)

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
| C-3 | **A worker's reasoning before it writes.** A worker's input is cheap: it makes few calls and starts at about 5k. Its fixed load is the contract (`research-worker.md` 17.4 KB, `source-records.md` 3.1, the example 1.5), the brief (2.4–7.7 KB), a prefetched page (6–12 KB) and the web (7–30 KB). The cost is the turn that writes the result. | Sights: 6 calls, 5.6k → 76k, 0.20M summed, 41k output, 31.6k of it in one turn for a 15.5 KB result (about 27k reasoning). Services: 9 calls, 4.9k → 43k, 0.22M summed, 16k output, 11.5k of it in the writing turns. | Sights: 7 calls, 5.6k → 88k, 0.28M summed, 50k output, 21.9k of it in the writing call for a 15.7 KB result (about 18k reasoning), and 23.0k in the two calls before it. Services: 7 calls, 4.9k → 41k, 0.17M summed, 16k output, 5.3k of it in the writing call for a 6.4 KB result (about 3.7k reasoning). | Sights: 6 calls, 5.6k → 73k, 0.20M summed, 42k output, 25.6k of it in the writing call for a 15.0 KB result (about 22k reasoning), and 12.9k in the two calls before it. Services: 7 calls, 4.9k → 44k, 0.15M summed, 23k output, 15.1k of it in the writing call for an 8.2 KB result (about 13k reasoning). | Output costs well above cached input, so this turn outweighs every input item. Across runs 1–3 the writing call is 44–77% of sights' output (77, 44, 60) and 33–72% of services' (72 over its writing calls, 33, 66). Method (runs 2, 3): a call is a unique assistant message id in `subagents/agent-*.jsonl`; context is input plus cache read plus cache creation, summed per call; the result is the `Write` content's bytes; reasoning is the writing call's output minus the result at bytes ÷ 4. Halving `research-worker.md` would save about 15–20k of input per worker. Measured by testing § 4, *The run benchmark*, and § 7, *The worker benchmark, live*. Naming the example did not stop the schema reads (T-5, moved from slice 9, 2026-11-22): 3 of the 6 workers read `worker-result.schema.json` (6.8 KB), services in runs 1 and 2 and sights in run 2, the same pattern as G-1. Closed by the run benchmark's `schema_read` (testing § 4), after the change. |

### C-1's plan: a lean default session (owner, 2026-11-23)

The owner chose to make the default session lean and load development on
demand, instead of the separate planner environment proposed in C-1's note.
There are two steps. Planning keeps plain `/plan-trip` as its only entry point.

1. **Development instructions on demand (built 2026-11-23).** CLAUDE.md is now
   a three-line pointer. The commands and the reading order moved into a `dev`
   skill (`.claude/skills/dev/SKILL.md`). `communication-style.md` and
   `self-review.md` moved beside it from `.claude/rules/`, which Claude Code
   auto-loads. Auto-memory is off for the project (`.claude/settings.json`,
   `autoMemoryEnabled: false`), and the dev skill carries the memory's
   location, format and rules in its place. A planning run therefore drops
   CLAUDE.md's imports (AGENTS.md, both rules files) and the memory index,
   about 7–8k of the 59k. It still carries the pointer and the dev skill's
   one-line listing, about 0.2k. Expected saving: 7–8k × 68–87 calls, about
   0.5–0.7M tokens per run (5–6%). Not yet verified:
   - that a development session invokes `dev` without being told, from its
     description and CLAUDE.md's pointer;
   - that the skill's text survives compaction in a long development session;
   - that `autoMemoryEnabled: false` still lets the Write tool write to the
     memory directory;
   - that a planning run starts at about 48–49k instead of 59k: *measured*
     by the run benchmark on slice 8e's closing runs (0.31.0, VS Code): the
     coordinator's first call 50.9k and 54.0k, SKILL.md 11.3k and 11.2k of
     it. Step 1 is closed.

   **Measured 2026-11-23** on two development sessions with the same CLI
   (2.1.311), each at its first call. With the old setup the context was
   45.2k, and the instructions attachment was 18.7 KB (CLAUDE.md, its
   imports and the memory index). With the new setup it was 38.9k, of which
   the `dev` skill's text is about 1k and CLAUDE.md is 0.6 KB. The default
   load fell by about 7.3k, to about 37.9k. AGENTS.md was not loaded on its
   own: the CLI falls back to it only where a project has no CLAUDE.md.
   That session also read self-review.md late or not at all, so the skill
   now has it read before a change is reported, not at the start. What is
   left of the default, by bytes ÷ 4: tool definitions about 26–27k, the
   skills list 4.6k, the system prompt 2.6k (0.9k of it VS Code context),
   the agent list 1.3k, and the rest about 2.5k. Step 2's target.

   **A planning session, 2026-11-23** (run `20261123T080032Z-single-day`,
   abandoned by the owner at step 1 after 7 calls): first call **53.0k**,
   against 58.8–58.9k for runs 1–3, so 5.9k less. The planning skill's
   message is 43.3 KB (SKILL.md 41.8 KB). Subtracting the new default
   (37.5–37.9k) from 53.0k gives about 15k tokens for the skill, not the
   10k (bytes ÷ 4) that C-1 and the trimming estimate assume. Its text is
   about 2.9 bytes a token. On that figure the skill is 1.0–1.3M per run
   (10–12%), and the harness's remainder is closer to 25k than 30–35k. The
   run was too short to measure growth or a close.
2. **The harness (open).** About 30–35k of the 59k: the Artifact and Docs tool
   texts, the claude.ai connectors and their instructions, the plugin skills
   list, the IDE context. Step 1 cannot reach it. Two candidates: project
   settings (tool deny rules, `enabledPlugins` off), which also trims
   development sessions; or a launcher running `claude` with `--tools`,
   `--strict-mcp-config` and `--setting-sources project` from the repository
   root, which leaves `$CLAUDE_PROJECT_DIR`, SKILL.md's relative paths and
   `worker-paths.py`'s patterns unchanged. A probe decides between them: one
   `-p` call per flag set, the first call's context read from its `.jsonl`,
   and a check that `/plan-trip`, both workers and their hooks still load.
   `--bare` would also drop CLAUDE.md, but it refuses OAuth and needs an API
   key. That is a billing change and the owner's to make.
   *The probe has run* (slice 9's headless trial, 2026-11-24): the first
   call's context per flag set is testing § 11, *What it loads*, the same
   through `claude -p` and the SDK to within 2 tokens; the flag set chosen is
   one the trial passed. *Open, from the same trial*: with nothing in its run
   to answer from, a planning session searched `~/.claude/projects/` and read
   a development session's transcript. A real run reaches every session's
   transcript and scratchpad on the machine, which permission rules alone
   did not stop (testing § 12): the lean environment's deny rules decide it.

**Trimming the skill itself**, for comparison. SKILL.md is 42 KB, about 15k
tokens (measured by subtraction, 2026-11-23). Each 1k tokens cut from it saves 68–87k per run, and the whole skill
is 1.0–1.3M per run (10–12%). Splitting it into step files read on demand saves
less than it looks: every step is walked, and §10's rounds go back over the
late ones, so most sections end up in context anyway. Each read that is a call
of its own re-reads a context of 100–200k, so a handful of extra reads cancels
the saving (C-2). What counts is text deleted, or a step file read in the same
call as that step's command. Beside it, the skill listing that setting
sources cannot remove is about 2.7k tokens, about 18% of SKILL.md, re-read
every call (testing § 11, 2026-11-24).

### Tool gaps (filters the coordinator wrote)

Run 1 measured from the transcript: 29 scripted calls returned 76 KB of the
300 KB all shell results returned. Their bytes are small, because each script
already filtered. What they cost is turns: each one is an extra turn
re-reading a context of 100k–190k tokens.

| Gap | Calls, KB (run 1) | Run 2 | Run 3 | Why kept |
|---|---|---|---|---|
| G-1 `schema` read in pieces: no `--example` for `stage-selection`, `stop-readings`, `research-plan`, `day-judgement`, `plan`, `request-amendment`; and the parts of `request-record` its example does not show (`DailyLimits`, `RiderFacts`, `RiderPreferences`, `SpareTimeTaken`) | 9, 22.8 KB (corrected 2026-11-21 from "10, about 20–25" to the *tool schema* count) | 11, 22.2 KB (`stage-selection`, `research-plan`, `stop-readings`, `stage-adjustment`, `plan`, `day-judgement`, `request-amendment`, and `request-record`'s `DailyLimits`, `RiderFacts`, `RiderPreferences`, `TripRequest`) | 8, 19.8 KB (`request-record`'s four classes, `stop-readings`, `stage-selection` after `--example` was refused with `no_example`, `research-plan`, `plan`, `day-judgement`) | The heaviest. Fix with examples for every draft, or `schema --def <Class>`. |
| G-3 *The plan* section of the report is written from `plan-v*.json` by hand: arrivals, minutes, daylight | 1, 3.1 | 1, 12.5 (`plan-v1.json` projected for the report). The *The plan* section was written by hand three times, once per report version | 1, 3.9 (`plan-v1.json` projected). Written by hand twice, by a Python script with the figures typed in, and reused for v2's other sections | Correctness: a figure copied by hand is what D-13 says no check catches. `save-report` could write the table, as it writes *Backups*. |
| G-4 Lineage traced through `manifest.json` to explain `plan_inputs_are_current` | 5, 15.7 | 1, 2.9 (`validation-001.json`'s detail) | 0; `validation-002.json` (1.7 KB) and `validate.py` read for X-25 instead | Gone with X-01, or the check's `detail` names the path it followed. |
| G-5 `mandatory_stops` lines copied verbatim by script into the readings and the amendment | 3, under 11.5 | 4: the lines were rebuilt by script from `request-record-v5` and `v6` for amend-5 and amend-6, and the readings edited by script | 2: the readings for v4 and the amendment and readings for v5 rebuilt by script from `request-record-v4`'s lines | Correctness risk, not cost: a retyped line drifts. A reading could name its line by index. |
| G-6 The `days[*].stops[*]` projection that `--field` cannot express (dropped after run 1, repeated) | 1, 2.4 | 10, about 30: every `propose-stages` and `adjust-variant` response saved to a scratch file and projected to one row per stop | 6, about 20: all five `propose-stages` responses saved to scratch and projected, plus `plan-v2`'s stops for the report | The most frequent filter of runs 2 and 3. `--field` with a wildcard, or the response's `days` rows as a compact table |
| G-7 Prefetch `first_line` joined to the ranking (dropped after run 1, repeated) | 1, 2.6 | 2, 15.7 (`prefetch-001.json` read whole) | 2, 3.9: the saved `prefetch-references` response walked for `first_line`s | §4.1's question needs a first line for each name. `rank-candidates` or `query-ranking` could carry it |
| G-8 Worker sources for the report's register (dropped after run 1, repeated) | 1, 2.8 | 1, about 3 | 2, about 3 (`sources-001.json` and both worker results) | `save-report` could write the register's research rows, as it writes *Verified and leads* |

Still dropped: the 1 km route profile (2.4 KB), not read in run 2.

### The report's cost (2026-11-28)

**Method:** the smoke runs' coordinator transcripts, main chain, a call a
unique assistant message id as in § *Cost factors*. The report window runs
from the call that reads `report-v1.md` (the skeleton with its `TO WRITE`
markers) to the check that none is left, before `close-run`; the closing
message to the rider is not in it.

| Run | Calls | Output | Share of output | Context read | Share of cache read |
| --- | --- | --- | --- | --- | --- |
| `route-1-baseline`, run 1 | 6 (68–73) | 4.3k | 10% of 43.5k | 0.86M | 12% of 6.9M |
| `route-1-baseline`, run 2 | 7 (71–77) | 6.8k | 14% of 49.0k | 1.05M | 13% of 8.0M |
| `route-1-lake-edit` | 5 (72–76) | 6.7k | 14% of 47.6k | 0.73M | 10% of 7.4M |

In each: 1–2 writing turns (2.7k, 5.2k, 5.0k output), 2–3 projections of
the plan and the sources for the report (G-3, G-8) at about 145k context
each and under 0.5k output, and the skeleton's read and the marker check.
Each smoke run wrote one report version; slice 8c's runs wrote it up to
three times over their §10 rounds. The driven run's transcript was not
found, so it has no row.

*Estimate*, not measured: code writing the figures (item 5) removes the
projections and most of the writing turns' output, about half the window,
5–7% of a run's coordinator cost. Delegating the prose to a cheaper model on
top of it would move only 3–5k output, less a brief and a handoff
(future.md § *Cheaper models and further delegation*).

## The items moved in

### From slice 9b: a worker writes a kind outside the vocabulary

- **What happens.** A worker's result is validated only by
  `save-worker-result`, after the worker has finished; the contract's schema
  in `workers/contract/` is not applied when the worker writes.
- **Case.** research-services wrote `kind: "shop"` for three candidates;
  `save-worker-result` refused, and the coordinator saved a repair
  (`research-services-plan-1-repair-1.json`, `shop` → `resupply`) beside it.
- **Cost.** One refused call and a repair each time, and the coordinator
  editing a worker's claim set by its own reading of the vocabulary.
- **Seen earlier**: route 2's run (`20261120T075846Z-single-day-alt`) wrote
  `kind: "shop"` and the worker rewrote it; slice 8c's run 3 (X-26) wrote
  `restaurant` and `shop`, and the coordinator relabelled them by `sed`.
  `worker-result.example.json` shows only an `attraction` candidate. Item
  7(c) removes the error class, since the tool would then fill `kind` from
  the pass.
- **Fix.** Local: the worker definition names the enum, or the contract's
  example carries one of each kind.
- **Measure** (testing § 7, *The worker benchmark, live*): `refused_saves` and
  `save_codes`. Route 1's services brief holds a café and a restaurant, no
  shop, so it cannot show this fault: a services case from route 2's brief is
  needed first (§ 7, *Adding a case*).

### From slice 9b: a worker writes text where the contract allows a number

- **What happens.** The same gap as the kind above: the contract's schema is
  applied only at `save-worker-result`.
- **Case.** The first live sights trial of slice 9's worker benchmark
  (`sights-constant`, 2026-11-26): a claim's `value` held a sentence where
  the schema allows a number, and the save was refused (`invalid_plan`).
- **Cost.** In a run, a refused call and a repair, the coordinator editing a
  worker's claim.
- **Fix.** With the kind above: the worker definition or the contract's
  example says which claims take a number.
- **Measure** (testing § 7, *The worker benchmark, live*): `sights-constant`'s
  `refused_saves` and `save_codes`.

### From slice 9d: 29. A draft written through the shell hung a save for 120 s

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
- **Home.** This slice (owner, 2026-11-27; from 9d, owner 2026-11-26). Accepting the draft on
  stdin instead is slice 11's (owner, 2026-11-26).

### From slice 9c: `save-request` refused a draft over list-or-string shapes (X-22)

- **What happens.** `stop_preferences` is a list and `notes` a string, and
  the coordinator had them the other way round; the example shows neither
  field.
- **Case.** Slice 8c's closing runs 2 and 3 (0.23.7): in run 3
  `stop_preferences` was written as a string and refused.
- **Fix.** With G-1: a `request-record` example that shows both fields.

### From slice 9c: the skill does not name the readings' kinds

- **What happens.** `.claude/skills/plan-trip/SKILL.md` step 3.1 names `meal`
  and `food` and no other `kind`; the enum is `attraction, food, water,
  resupply, rest, meal, other`.
- **Case.** The coordinator wrote `supplies` and `visit`; `resolve-stops`
  refused.
- **Cost.** One refused call per run that reads a shop or a visit line.
- **Fix.** Local: the enum in the skill's step, or `schema --model
  stop-readings --example`.
  With G-1: a `stop-readings` example.

## Not decided

Nothing (owner, 2026-11-30). How a run is started is § *Second batch*'s
row 2; item 2's order is moot, G-5 its only gap left (row 4); item 5's
legend and layout of a day are as built in 0.34.0, slice 11's to revise.
Items 3 and 4 went to slice 9b; the workers' effort is pinned (row 6).

## To sync with slice 11

Item 5 builds part of slice 11 early (owner, 2026-11-28). Slice 11 takes
these when it is designed:

- The content core starts from item 5's data: day figures, stop rows,
  register rows, each with its provenance class. Slice 11 extends it with
  the overnight area, the catalogue and the map, and does not replace it.
- Item 5's coordinator edits `TO WRITE` markers in place. Slice 11's edits
  file (`omit`, `add`) replaces that, and the skill's report step with it.
- RP-2 and RP-6 are taken at their starting points by item 5; the
  provenance legend's form is item 5's first version. RP-1 is not: item 5
  writes fixed attribution for OpenStreetMap and Wikipedia and lists the
  plan's `sources`; the register over every retrieval, grouped by source,
  is slice 11's. `report.SECTIONS`' "one row per retrieval" is read against
  slice 11's RP-1 then.
- G-3, G-8 and slice 9d #14 (the report's inputs have no query command) are
  closed by item 5 if its smoke run shows no projection for the report;
  slice 11's *Why it is a slice* then reads them as done.
- future.md § *Cheaper models and further delegation*: its "measure first"
  is § *The report's cost* here.
