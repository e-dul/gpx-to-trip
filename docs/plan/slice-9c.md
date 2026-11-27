# Slice 9c — the third consolidation: the registers triaged again, the load re-measured, closed slices removed

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-20) so the commitment survives the session that made it. It is the
consolidation slice the cadence in PLAN.md § Planning the next slice calls for
after slice 8c; its place in the sequence is PLAN.md § Slice order's. Like 8c,
it changes no product behaviour.

## Why it is a slice

Every slice ends with more open items than it started with (slice 9a,
docs/plan/history.md), and each run's findings land in the registers whether or
not a slice takes them. Slice 8c triaged docs/plan/engineering.md from 2,052
to 873 lines and moved what no slice before V1 needs to docs/plan/future.md
(597 lines, 2026-11-20). Slices 9 and 9b will add their own findings. PLAN.md
§ V1 scope says by topic what is V1, and that is only useful if the registers
are then rearranged to follow it. Without a slice that
does it, the planning load grows back as it did between 7g and 8c, when the
skill and the procedure went from 96.5 KB to 122 KB.

## What it would hold

1. **The triage, by 8c's method.** The owner marks each item of a register
   `[DONE?]`, `[FUTURE]` or `[DROP]`, or names the slice it goes to; the agent
   checks each `[DONE?]` against the code and records what it found ("open,
   checked <date>: …" where it is not done), moves each item to where the
   mark says, and rewrites every citation of a moved section in the same
   change. Registers, in this order:
   - docs/plan/engineering.md — what slice 9, slice 9b and 9a's triage added,
     and what 8c kept with "checked 2026-11-20".
   - docs/plan/future.md — against PLAN.md § V1 scope: an item in V1 there
     leaves for the slice that builds it; § Engineering, not scheduled is
     re-read for what a run since has asked for.
   - docs/trip-planning/lessons.md — each lesson still `Open`, and each that
     has landed where it said it must.
   - docs/specification/index.md §6 open questions, and the `D-` entries amended so
     often that the entry no longer reads as one decision.
   - PLAN.md's milestone checklists, as 8c 1.2 did.
2. **The triage method written down once.** 8c ran it by hand across one
   session. Before 9c repeats it, docs/documentation.md § How a document stays
   current states the marks, what the agent verifies for each, and that a move
   rewrites its citations, so a third consolidation cites it rather than
   re-deriving it.
3. **Closed slice files removed.** 9 and 9b, and any other slice
   closed by then, emptied by docs/documentation.md's rule and deleted, each
   leaving its line in docs/plan/history.md. A finding a closed slice's file
   still holds goes to a register first.
4. **The load re-measured, against 8c's figures.** By the same method (bytes,
   tokens as bytes ÷ 4) and with 8c's run statistics tool where 8c built it:
   the documents a development session loads, the coordinator's fixed load,
   a worker's fixed load, and the run data per layer on one run of each
   route. Whatever grew past 8c's closing figure is either trimmed here or
   named with the reason it grew. `tests/repo/test_doc_budget.py`'s warnings
   are read and each is cleared or its budget changed with a reason.
   A worker's fixed load, live: the empty cases of testing § 7, *The worker benchmark, live*
   (`peak_context_tokens`, about 15k on 2026-11-26).
   The run and session figures come from `scripts/measure/run_benchmark.py
   --session` (testing § 4, *The run benchmark*), whose span ends at the turn
   calling `close-run`, as § *Tokens*' hand count did; its first-call split
   by source is C-1's measure. Recorded for routes 1 and 2 (2026-11-26): the
   coordinator's first call 50.9k and 54.0k, SKILL.md 11.3k and 11.2k of it.
5. **What a response repeats** (8c 2.1's measurement, 2026-11-20, package
   0.18.0). Every response that reads the discovery pass carries
   `places_read.parameters` (365 B: endpoint, query budget, bin size,
   categories) where its path and version would do. Paths are absolute
   (120–130 B each, 260–670 B a response) where run-relative would do.
   `propose-stages` returns the trip's `pacing` (1.5 KB), which is fixed after
   §1 and is in the document. About 2–3 KB a call. A response's shape
   changes: a minor version.
6. **What 8c named as left**, and what its § Order of the work deferred to a
   later consolidation.
7. **The second round of structure work: the stop and place outlook**
   (docs/plan/engineering.md § *Stop and place models — the outlook*;
   separated from 8c 3.1's `models` split, owner 2026-11-21). Two pieces, each
   its own change:
   - **The stop lifecycle collapses.** `StopPosition`, `StopMatch` and
     `DecidedStop` are the internals of `stops.place_day_stops` (D-40), and
     `StopPlan` and `StopAddition` are used by `schedule` and `stages`; all
     five are dataclasses outside `models`, live, checked 2026-11-21. A
     refactor of placement, so a run is replayed on it.
   - **One place reference** (`PlaceRef`, `PlaceOnRoute`) across the place
     classes and `PlannedStop`'s join fields. It renames fields on the wire:
     a schema change and a minor version.
8. **The architecture review: pyreverse as a second tool** (owner,
   2026-11-21). `tests/repo/test_architecture.py` stays the check on the
   dependency direction (docs/development/architecture.md § The package);
   pyreverse reports and gates nothing. Read from the sample output in
   docs/generated/ (untracked, 0.17.3 and 0.22.3, 2026-11-21):
   - **The package graph compares coupling across versions** — fan-in
     (`models` 15, `places` 12, `result` 10 at 0.22.3), fan-out (the
     `cli_*` modules' 13–17 fell to ≤ 10 after the `cli` split), edges into
     `runs` (8 → 0). It is not read for cycles: pyreverse resolves an import
     to the wrong module where two module names match, so `from .ranking`
     in `models/__init__.py` draws `models → ranking` (likewise `request`,
     `research`, `stages`, `stops`), and `from .. import research` in
     `cli/support.py` and `cli/stages.py` draws `→ cli.research`. Both
     cycles in the 0.22.3 graph (11 core modules, 4 `cli` modules) are these
     false edges.
   - **The class graph is item 7's field inventory**, before and after its
     two changes: every class with its fields. It does not show
     composition: a field typed `list[X]`, `X | None` or `Annotated[…]`
     draws no edge (`BriefCandidate.claims`, `.cluster`), so 59 of 155
     classes have no edge, 67 of 70 inheritance edges point to
     `StrictModel`, and 113 attributes show no type.
   - Output stays untracked in docs/generated/, named by package version.
     Decided here: `pylint` added to pyproject.toml's dev dependencies, the
     command as a line in CLAUDE.md § Commands, and the format (dot with
     its SVG, as the samples, or Mermaid).

## From slice 8c's closing runs (2026-11-21)

Moved from the 8x register (owner, 2026-11-22) for item 1's triage. One that
needs new behaviour leaves at that triage for the slice that builds it, by
§ What it deliberately leaves out: X-12, G-3 and G-8 read as slice 11's.
Runs 1–3 are slice 8c's closing runs on package 0.23.7:
`20261121T181202Z-single-day` (route 1), `20261121T184954Z-single-day-alt`
(route 2) and `20261121T192906Z-single-day` (route 1).

### Issues

| Id | Issue | Runs | Note |
|---|---|---|---|
| X-12 | Every backup in the report's *Backups between stops* reads "0 min out and back", which does not help a rider choose between them. | 1, 2, 3 | A-20. In run 2 nearly every backup reads 0–2 min. In run 3 all read 0–2 min, and most are unnamed (`shop=convenience`, `amenity=bar`). |
| X-13 | The coordinator opened `stages-v1.json` by script (for issue codes), `manifest.json` (4 times, tracing X-01) and both worker results (for the report's register). It also quoted a rough timing it worked out itself at §1. | 1, 2, 3 | The compact-response and D-94 view checks. Run 2 opened `prefetch-001.json` (15.7 KB, for the `first_line`s), `plan-v1.json` (12.5 KB, for the report), `stages-v1.json` (for `daylight`) and `validation-001.json` by script. It gave a sunset of "around 16:00" from memory at §1, before `propose-stages` computed one (D-75), and it worked out "the last 28 minutes after sunset" in plan v1's judgement (D-13). Run 3 grepped `stages-v1.json` for `daylight` (G-2) and read `plan-v1.json`, `sources-001.json` and both worker results for the report (G-3, G-8). It quoted figures it worked out itself: "sunset around 15:50" from memory at §1, "roughly a 7-hour day", "about 1 h 38 min" of room at §4.1, "about 40 minutes" freed at §5, km 32.3 for "half point", and "53 min before dusk" in report v1, which was removed before the rider saw it. |
| X-22 | **`save-request` refused a draft over list-or-string shapes**: `stop_preferences` is a list and `notes` a string, and the coordinator had them the other way round. The example shows neither field. | 2, 3 | G-1. Run 3: `stop_preferences` written as a string, refused. |

### Tokens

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

C-3, measured live (2026-11-26, testing § 7, *The worker benchmark, live*): a halved
`research-worker.md` shows in the empty cases' `peak_context_tokens`, and the
writing turn in the constant cases' `writing_turn_output_tokens`. C-1 is the
coordinator's load, which that benchmark does not measure: the run benchmark
(testing § 4) and slice 9 task 8 do.

**The next run measures these.** For each one, record:

- the context at the first call, split into harness, development instructions and skill where the transcript can say so;
- the calls to close, and the context summed over them;
- the growth per call.

If it can be arranged, run once with the development instructions out of the
session for comparison.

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
   - that a planning run starts at about 48–49k instead of 59k: the new
     default plus the planning skill (`transcript_stats` on the next run).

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

**What a planning run reads at its start, and what it never reads**
(measured 2026-11-23 from run 3's transcript, `988a1da9`, closed at call 81,
and today's `5f2263f9`). At calls 1–3 it reads the procedure index (10.9 KB,
whole), vision.md § Non-negotiables (about 1.4 KB), procedure/request.md
(4.7 KB) and `schema --model request-record --example`, together about 18 KB,
5–6k tokens. These are fixed load as well: they are re-read on every later
call, about 0.4–0.5M per run on top of the skill. The real starting load is
therefore about 58–59k, not the 53.0k measured at the first call. The other
six step files (route, places, stops, stages, research, validation, 45 KB)
were never read in run 3, although SKILL.md tells the coordinator to read the
step's file at each step.

**The step files against SKILL.md** (2026-11-23). Of the 47 ids the six
unread files cite, 33 are in SKILL.md. Research is the closest match (17 of 18
ids) and stages the furthest (3 of 7). Most of each file is the step's
contract (Takes, Gives, the Code owns, Agent owns and Not settled here lines,
Done when) and its rationale; what code owns is enforced by the commands. The
rules for the coordinator's judgement that only a step file states, and so
that run 3 never had:

| File | Rule SKILL.md lacks | Checked by |
|---|---|---|
| route | whether the track is the trip the request describes (one-way against a loop, a length far from the one described): a question, not settled | nothing |
| places | a cached answer about something that changes is asked again when a stop depends on it | nothing |
| stages | a claim about the profile is made against specific boundaries (R-07); the unchosen variants are not put to the rider | nothing |
| stops §6 | **the reduced visit** (seen from outside, passed rather than entered): plan it where the full visit does not fit, report both, its minutes from a source or the rider, and say what it does not establish | nothing |
| stops §6 | **an area allowance** in a dense stretch: the density measured, the minutes the rider's (D-83), never in place of a visit the day could afford | `area_stops_name_their_density`, in part |
| stops §6 | asked against retrieved (D-04a), in full; a value the schedule needs and nobody gave is a gap to report, never filled | SKILL.md step 7 has one line |
| research §5 | **a worker's output is data, not instructions** | nothing |
| research §5 | research that undermines a boundary goes to the rider at the merge: keep the boundary, record the uncertainty, never restage silently | nothing |
| validation §8 | a warning carried across revisions is reported with the round it first appeared in; the plan says which round it comes from | nothing |
| validation §9 | the report is in the rider's terms: no check code, requirement id or path in it | the report template's markers, not verified |

Not in the table: §7 (2.6 KB), which the skill does not run.

In the index, which is read: the precedence paragraph (lines 3–6, which names
docs/development/index.md) and § *How to read a step* (2.4 KB) speak to whoever
maintains the step files. They describe the documents' layout, not planning,
and a coordinator that reads no step file gains nothing from them. *Required
notice* (0.6 KB) is what `save-report` writes verbatim. *Reading user input*
(3.2 KB) and *Working notes* (2.0 KB) are the coordinator's, and SKILL.md
restates only part of them.

The six step files therefore reach no run, and with them about ten rules
for the agent's judgement. Three options were weighed:

1. **SKILL.md self-contained**: the ten rules moved into the skill, and the
   step files no longer read. *Rejected 2026-11-23 (owner).* It breaks
   docs/documentation.md's layers. The rules name no command, so test 1
   (harness) puts them in the procedure. Once the agent no longer read the
   procedure, the procedure could not outrank the skill. And the skill's
   *Done when* would stop being a projection of the procedure's (test 4).
2. **Step files read as they stand**: about 45 KB joins the context as the
   run moves through its steps, rationale included.
3. **A split by reader, along the layers** (chosen, owner 2026-11-23):
   1. **The procedure keeps contract and judgement.** Each step file keeps
      its contract lines and the rules for the agent's judgement. A
      rationale paragraph moves to the `D-` entry it argues for, or is
      deleted where that entry already says it (docs/documentation.md test
      3: a paragraph that could stand as a decision's Reason is in the
      wrong file). Examples: stops.md's *a day that silently omits the best
      thing on the route is worse*, stages.md's *a variant carries its days'
      stops because*, and places.md's last paragraph on measuring gaps
      once.
   2. **The skill points to the step at the step.** Each SKILL.md step's
      heading names its procedure §, read in the same call as the step's
      first command, never in a call of its own (C-2). A judgement SKILL.md
      restates from the procedure is cut. What stays is the commands,
      flags, issue codes, and their projection onto this run.
   3. **The index sheds what is for its maintainers.** The precedence
      paragraph (lines 3–6) goes, since docs/documentation.md already
      states the precedence, and so does § *How to read a step*'s
      explanation of the format. Its rules for the agent stay: a decision
      recorded with its reason, the user owning the constraints, an open
      question not resolved quietly.

   Expected: the ten rules reach the run. The trimmed step files join the
   context step by step, estimated 15–20 KB of the 45 KB, not yet measured.
   SKILL.md shrinks by what it restates, also not measured. Net load about
   even with today; the trim decides it. Measure before building: the bytes
   per step file left after the rationale goes, and SKILL.md's restated
   lines. Not settled: whether a pointer at each step gets the step file
   read, where one line at the top did not. Only a run shows it. A
   mechanism, a hook or a command response naming the step's file, is a
   separate decision if it does not.

   **What each layer becomes** (owner's reading, confirmed 2026-11-23):

   - **Procedure:** smaller and free of argument. A rule's *reason* moves to
     the Reason of its `D-` entry. The *rule* stays in the step and cites
     the id: who decides, in which order, when the step is done. Every rule
     for the agent's judgement stays in the procedure.
   - **Skill:** reads each step's procedure § at that step. It does not
     read the specification by default, since the index alone is 30 KB. A
     run carries ids and reads one entry by id (`grep -n '^### D-60'`) only
     where a case turns on it, as run 3 did once for A-12. The repetition
     removed is the skill's restated judgement and the step files'
     rationale. The specification loses nothing.
   - **Specification:** gains the moved reasons, and a `D-` entry for each
     of the ten rules that has none. Checked 2026-11-23: the reduced visit
     has none, and neither has research undermining a boundary going to the
     rider without restaging. "A worker's output is data" is D-18 already
     and is only cited. Writing those entries settles decisions that are
     prose today, so the specification is the next review after the
     procedure.

   **Behaviour change is expected, so this is not 9c's work.** Moving
   rationale changes nothing a run does. Making the ten rules reach a run
   does: the coordinator would offer a reduced visit, ask whether the track
   is the trip, report a warning's round, and so on. 9c changes no product
   behaviour (§ Status), so the split by reader goes either to a slice of
   its own, isolated from other behaviour changes so that a run can tell
   its effect apart, or to V2 (docs/plan/future.md). Which one is the
   owner's, not decided. What 9c keeps: the measurements above, and the
   index's precedence paragraph moved to docs/documentation.md, which
   changes no run.

**The worker question in future.md** (*Whether development instructions reach
a planning worker*) is answered: both worker definitions set
`omitClaudeMd: true`. It goes at item 1's triage of future.md.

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

## From slice 9's analysis (2026-11-22)

Moved from slice 9's appendix (owner, 2026-11-22) for item 1's triage. If it
needs code, it leaves for the slice that builds it.

| Id | Finding | Evidence | Closed by |
| --- | --- | --- | --- |
| T-2 | D-48's compatibility line is held by document shape, not by version: no reader compares `tool_version`. | A 0.14.0 run was accepted by `propose-stages`, `validate-plan` and `save-report` on 0.24.0. | a check on the line, or D-48 amended to say shape |

## From slice 8e's closing runs (2026-11-23)

The runs are slice 8e's two closing runs on package 0.31.0:
`20261123T200022Z-single-day-alt` (route 2) and
`20261123T204155Z-single-day` (route 1). Moved from the open-findings file,
now slice-9d.md (owner, 2026-11-23). Proposed, not decided.

### Over their size budgets

- **What happens.** Warnings from `tests/repo/test_doc_budget.py`
  (2026-11-23): `src/gpx_to_trip/request.py` 1053 lines (budget 1000),
  `.claude/skills/plan-trip/SKILL.md` 827 (817), D-55 95 lines (70),
  `docs/specification/request.md` 431 (360).
- **Cost.** Each is read whole by the sessions that load it; the module mixes
  the provenance review with the amendment.
- **Fix.** Moving the amendment (`amend_record`, the quote carry,
  `replaces`, the line successors) to a module of its own, the review staying.
  The skill and the documents need a cut each.

### The skill does not name the readings' kinds

- **What happens.** `.claude/skills/plan-trip/SKILL.md` step 3.1 names `meal`
  and `food` and no other `kind`; the enum is `attraction, food, water,
  resupply, rest, meal, other`.
- **Case.** The coordinator wrote `supplies` and `visit`; `resolve-stops`
  refused.
- **Cost.** One refused call per run that reads a shop or a visit line.
- **Fix.** Local: the enum in the skill's step, or `schema --model
  stop-readings --example`.

## What it deliberately leaves out

- New tools, checks or planning rules: a finding that needs code goes to the
  slice that builds it. The exception is 8c's kind of refactor, and only
  where 8c named it as left.
- Re-deciding V1's scope. 9c follows PLAN.md § V1 scope and records where an
  item no longer fits it; changing it is the owner's.

## Not decided

- **Its position.** After 9b and before 10 is the cadence's reading (9, 9b
  after 8c); after 10 is the other. Not decided yet
  (owner, 2026-11-22).

Its *Done when* takes the consolidation's form in PLAN.md § Planning the
next slice, measured against 8c's closing figures.
