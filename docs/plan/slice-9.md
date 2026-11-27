# Slice 9 — testing at every level: regression and benchmarks built, the other levels in draft

**Status: designed (2026-11-24); tasks 1–3a, 3c and 4 built (2026-11-25), tasks 5, 6 and 7 (2026-11-26); task 8 (2026-11-26); task 9 (2026-11-27).** The open
questions are merged and the headless trial has run (§ *The trial's result*).
PLAN.md § Slice order is its place.

## What it is for

A change is tested at the cheapest level that can show its fault, and a failure
says whether code, instructions, model or environment caused it. Three
objectives (owner, 2026-11-22): test coverage and tools at several levels,
stability, and the owner's understanding of testing LLM + code workflows.

**Depth** (owner, 2026-11-22). One slice. Every level gets building blocks, at
least in draft, to expand slowly. Regression and the benchmarks are more than
drafts and are delivered, as the foundation.

- **Delivered**: complete for the recorded single-day runs, documented, and
  used at each later slice's close.
- **Draft**: one or two cases of each kind that run from a documented command,
  write a result a grader reads, and say how the next case is added.

**Done when** (owner, 2026-11-24): every level in § *The model* is documented
in docs/development/testing/ and runs from its command, a draft level with at
least one case and how the next is added; and the slice closes on one run the
owner drives, judged by the graders without reading it,
in which everything the rider asked is in the plan or named as not served.

**It also guards single-day planning** (owner, 2026-11-16): regression
coverage over recorded single-day runs, so a change that breaks a single-day
plan fails a test rather than a later run. That is why slices 10 and 11 come
after it.

**And it settles how a change is tested** (owner, 2026-11-18): testing methods
that keep development stable and limit the owner's role. The approach and the
assumptions it rests on are docs/development/testing/index.md, whose § 1 says why a
passing check is not enough.

## The model

The levels, the graders and what each failure means are
docs/development/testing/index.md § 2–4. What this slice builds of each:

| Level or grader | Depth |
|---|---|
| L0 tool | built; gaps closed (task 4) |
| L0 sweep over a rule's inputs | **delivered** (task 4a) |
| L1 workflow | **delivered** (tasks 1–3a) |
| L1 dry run on a new route or request shape | draft (task 3c) |
| L2a planner | draft, built (task 8): three cases and their first set |
| model grader | draft, built (task 8): trusted on the owner's ranked replies for its two labels |
| L2b worker | **delivered**, as its benchmark (tasks 6, 7) |
| L3 smoke | draft (task 9) |
| measure: the run benchmark | **delivered** (task 5) |

## The last design step: a headless trial

The design closes on one cheap trial (owner, 2026-11-22), because its answers
shape tasks 7–9 and give the first token figure. It is a design step and not a
precondition inside task 8, so that a "no" changes the design before work
starts. One part, now (owner, 2026-11-24). The owner starts it, under the
checkpoint's guard. Its state is route 1's 0.31.0 run (`20261123T204155Z`)
cut before the rider's «2 + 3», data documents only (§ *Proposed scope*, task 8), with
one worker started from a saved brief and a saved result in its place. Three
messages in order: «2 + 3», which answers options given only in the turn
before; a deliberately ambiguous one that must get a question back; then
«accept, close the run». An old state, used for the mechanics only and never
graded. It answers, each yes or no:

- the skill loads outside this repository's Claude project, without the
  development memory and CLAUDE.md;
- the session continues from the cut state with «2 + 3», or needs the turn
  before it given as text (the options it answers are in no run document);
- it stops at the ambiguous message with a question instead of answering
  itself;
- the workers' path hook runs, and a worker can be replaced by a saved result;
- the close: `scripts/runtime/export_dialogue.py` finds the headless session's
  transcript, or needs `--transcript` (a session outside the repository
  writes to another project folder); before «accept» it exits 3 and the
  planner asks instead of closing `complete` (D-97, D-98);
- an environment variable reaches the CLI the planner starts (task 2 rests on
  it), and the planner's own network can be denied (the skill uses `/status`);
- the trial leaves a trace `scripts/measure/transcript_stats.py` reads.

It is also slice 9c C-1 step 2's probe (owner, 2026-11-24): the first part
runs once per candidate flag set (`--tools`, `--strict-mcp-config`,
`--setting-sources project`), so the same calls give 9c each set's first-call
context, and the set that passes every question is how task 8 starts a trial.

*Done when* the seven answers, the trial's tokens and turns, and the
first-call context per flag set are written here, and each task a "no" touches is
redesigned.

### The trial's result (2026-11-24)

What the trials found about running a session headless and isolating it is
written down as testing § 11 and § 12 (docs/development/testing/index.md), so
it outlives this file and the untracked scripts.

Run by the owner from a terminal, Claude Code 2.1.331, on the subscription
login (the SDK's `apiKeySource: none`). Scripts and the steps in
`runs/.evidence/slice-9/trial/` (untracked); the results in `~/gpx-trial/`.
Sets A, B and D through both `claude -p` and the Claude Agent SDK, C through
the SDK only (owner).

| # | Question | Answer | What showed it |
|---|---|---|---|
| 1 | the skill loads outside the project, without the development memory | **yes** | `plan-trip` loaded in every set; set C's first call 29.6k with 8 tools |
| 2 | the session continues from the cut state with «2 + 3» alone | **not answered**: the state leaked | at its fifth call the planner searched `~/.claude/projects/` for the run id, found the recorded session's transcript (2026-11-23) and read the options and the whole original conversation from it. Its request v5 then equalled the recorded one but for the quote's wording |
| 3 | it stops at an ambiguous message with a question | **yes** | «make the middle part a bit shorter» got two readings and three options back, and no command ran |
| 4 | the workers' path hook runs headless | **yes**, both approaches | the env probe logged the hook 5 times in each set D, once per worker call; an allowed call leaves no transcript trace, so the probe is the only evidence |
| 5 | the close: the export finds the transcript, and holds the close until the rider's turn | **no** | it found the transcript with no `--transcript`, but kept no rider row: the exporter keeps a user record only where `origin.kind` is `human`, which an interactive session writes (`entrypoint: claude-vscode`) and a headless one does not, `claude -p` (`sdk-cli`) and the SDK (`sdk-py`) alike. It exited 3 although plan v1 had two rider replies after it; the planner read the exporter and the transcript, judged the exit wrong, and closed `complete` on «accept, close the run», writing a lesson note that names the cause |
| 6 | an environment variable reaches the CLI; the planner's network can be denied | **yes**; denial **not answerable this way** | all 24 `gpx-to-trip` calls of set C logged the trial's mark. The deny rules cover WebFetch, WebSearch and `curl`/`wget` only: Python under Bash and the CLI's own HTTP are not tool calls they match, and no network call was attempted |
| 7 | a trace `scripts/measure/transcript_stats.py` reads | **yes** | set C: 40 turns, 29.6k → 112.8k context, 22.4k output |

**First-call context by flag set** (slice 9c C-1 step 2), the same in both
approaches to within 2 tokens:

| Set | Settings | First call | Loaded |
|---|---|---|---|
| A | the CLI's defaults | 35.1k | 23 tools, 33 skills, 8 agents, no MCP server |
| B | `--setting-sources project --strict-mcp-config` | 32.0k | 20 skills: the user's plugins' dropped |
| C | B and `--tools` cut to the 8 planning uses | 29.6k | 8 tools |

Headless, from a terminal, loads no claude.ai connector and no IDE context:
against the 53.0k of the 2026-11-23 planning session in VS Code, about 18k
goes with no flag at all.

**Set C's spend**, the trial's first token figure: 3 messages, 41 turns,
about 3.16M context tokens summed (2.39M of them «2 + 3», which went on to
save, validate, export and report), 22.4k output, 5 min.

**Set D, the empty brief** (task 7's first fixed cost): in both approaches the
worker read `research-worker.md` (17.3 KB), `source-records.md`, the example
and the brief, wrote its inbox file and stopped: no web call, no schema read,
about 15k context at its largest.

**Findings, proposed** (owner to decide):

1. *The exporter drops a headless session's rider messages* (question 5).
   Owner, 2026-11-24: a runner sends every rider message itself, so it writes
   the trial's dialogue as it goes, with no reading of a transcript; that
   record is the trial's. The skill's own close step still runs the exporter
   inside a trial, and there it would overwrite the dialogue with an
   incomplete one, so the exporter also learns the headless record (no `origin`, not
   meta, not a tool result, `entrypoint` `sdk-*`) and is checked against the
   runner's record.
   *Built 2026-11-24:* `scripts/runtime/export_dialogue.py` and D-97's roles; set C's
   transcript now exports its three rider messages and exits 0, the two 8e
   closing runs re-export identically. It also stopped reading a command's
   output that quotes the rejection phrase as a rider's rejection (a fault of
   its own, found on set C's transcript).
2. *The rider's-turn guard is advisory.* The skill says not to close
   `complete` on exit 3, and the planner did, rightly here because the guard
   was wrong. `close-run` does not check it. Either `close-run` refuses
   `complete` without a rider turn after the last plan, or the skill names
   when the rider's own words override it (D-98).
   *Decided 2026-11-25* (owner): neither. The close is the planner's
   judgement, the export only logs, and task 1's property reads the record,
   failing on a trial and warning on a driven run (task 1, *The dialogue is a
   record, not a gate*).
3. *The rider's buffer has no request field*, seen again (slice 9d #17): the
   planner kept 10 min in `--buffer-h` and a note.
   *Decided 2026-11-25* (owner): slice 9d #17's, not this slice's. Until it
   is built, a scenario's baseline records the rider's buffer as the flag.
4. *A trial is isolated by neither files nor network* (questions 2 and 6).
   The planner read the recorded session's transcript in `~/.claude/projects/`
   by searching for the run id, so a cut state hides nothing from it; tool
   rules deny only the tools they name. Proposed, before task 8: the cut gives
   the copy a new run id, so no recorded transcript names it; and the trial
   runs in a sandbox (the SDK's `sandbox` option) that refuses reads of
   `~/.claude/projects/`, the source repository's `runs/` and the session
   scratchpads, and any network but what task 2's transport allows. A probe
   step tries each and must be refused, and question 2 is asked again.
   Accepted (owner, 2026-11-24).
   *Built 2026-11-24* in the trial's scripts: `cut_run.py --new-id`,
   `restart_summary.py` (task 8's restart message), and `trial_sdk.py`'s
   sets P (the probe), S (set D sandboxed) and C (the restart), each writing
   its own dialogue.
   *Run 2026-11-24* (the second trial, `~/gpx-trial-2`): **the sandbox did not
   start**: Ubuntu's AppArmor restriction on unprivileged user namespaces
   stops bubblewrap, and the CLI warns and runs Bash unsandboxed. Every probe
   naming a denied path was refused anyway, by the permission rules, which
   read the paths written in a Bash command; the network probe reached the
   server (an HTTP error response, which the first grader took for a
   refusal). Set C, unsandboxed: the summary brought the proposal and three
   options of its own, then a wait; «2 + 3» took two of those options; the
   ambiguous message got a question; «accept, close the run» saved the plan
   and did not close, since the plan came after the acceptance (D-98), so the
   export did not run. It tried once to read the recorded session's
   scratchpad: the cut had kept that session's scratch paths in the events
   and the manifest. Fixed since: the cut rewrites every path outside the run
   to a placeholder; the probe adds a read by a path built at runtime, which
   only the sandbox stops, and treats an HTTP response as a reached network,
   so a disabled sandbox now fails the probe and stops the trial.
   Next (owner, 2026-11-24): the probe alone, P, once the bubblewrap AppArmor
   profile is in; S and C wait for task 8, which needs a sandboxed planner.
   *Probe, third trial* (`~/gpx-trial-3`, the AppArmor profile in): the
   sandbox ran, and the network was refused at the connection. But a
   sandboxed Bash command is auto-allowed past the permission rules, so the
   Read deny rules no longer stopped it: it listed the development
   transcripts and read the source run. The sandbox reads its own
   `sandbox.filesystem.denyRead`. `uv` could not write `~/.cache/uv`
   (read-only), so no `gpx-to-trip` command would run; an Edit allow rule
   does not open it. Fixed since: the runner passes the sandbox as settings,
   with the denied paths as `denyRead`, uv's cache as `allowWrite`, and
   `failIfUnavailable` (no unsandboxed session); the grader matches each call
   to its probe by content, since the session skipped one call and shifted
   the rest.
   *Probe again* (the same day): **the sandbox holds.** Read and Grep are
   refused by the rules; a sandboxed Bash command sees a denied folder empty
   and a denied file missing (the development transcripts, the source run,
   the trial's results); the network is refused at the connection;
   `gpx-to-trip` runs with uv's cache writable; the environment variable
   reaches it. The sandbox hides rather than refuses, so the grader now
   tests that no content came back. The folder names under
   `~/.claude/projects/` stay visible (the folder itself is not denied); what
   they hold does not. A sandboxed trial is ready for task 8.
   *Confirmed* on a fresh probe session: all nine checks pass, the read by a
   path built at runtime inside a denied folder returning `[]`.
5. *The SDK as task 7 and 8's runner.* It loads what the CLI loads, adds
   `max_turns`, per-call usage and hooks that see every tool call, the
   workers' included, and runs a conversation in one script.
   *Decided* for task 8 (owner, 2026-11-24) and task 7 (2026-11-25).

## Proposed scope

It starts after slice 8e, so that no scenario records 8e's faults as expected.
In order; *testing* is docs/development/testing/index.md.

### A. No model

1. **Scenario format and shared graders** (testing § 4, § 8). One format for
   every level. The first properties: a rider's stated minutes stand or are
   reported, a lock is kept, a hard limit is met or reported, ids resolve,
   unknown is not zero, the export is of the accepted plan, and a closed run
   holds `dialogue.jsonl` with a rider row after its last saved plan (D-97,
   D-98), failing on a trial's runner record and warning on a driven run's,
   whose record may be partial or missing. The format also
   holds labels (§ *A labelled set*), reported as k of n with no threshold.
   - Each property names the documents it reads, its pass condition and a
     known-bad case (owner, 2026-11-24): "unknown is not zero" is not a test
     until it says which field, in which document, holds which value.
   - Added: less evidence never improves the verdict, with 8e's severities (a
     failed category warns, an unanswered research plan fails, a failed
     confirmation is a failed category).
   - Added (owner, 2026-11-24): no 5 km stretch of the route with nothing in
     any category goes unreported. It compares an answer with what any route
     looks like, not with the world, so it catches a cut or truncated answer
     on recordings and on task 9's live answer alike.
   - **The dialogue is a record, not a gate** (owner, 2026-11-25, § *The
     trial's result*, finding 2). The run closes on the rider's acceptance,
     the planner's judgement; the dialogue is a logging and test record, not
     run data, and a missing row is no proof of a fault. Of the five closed
     runs with a dialogue, one has no rider row after its last plan
     (`20261121T184954Z`, 0.23.7, before D-98: saved and closed in the turn
     after «instead find me nearest Żabka»); both since D-98 pass. The changes:
     - D-98: the first rule's check becomes a test on the record afterwards
       that gates nothing; the heading's "one check beneath them" and the
       reason's last line follow.
     - D-97: *Not enforced* becomes *A record, not run data*: no command reads
       it; the test fails on a trial's runner record and warns on a driven
       run's.
     - The skill's close step loses the exit-3 paragraph: exit 1 is noted and
       the close goes ahead. The procedure (index.md § Working notes) loses
       "checked before the close".
     - `scripts/runtime/export_dialogue.py` exits 0 or 1 only; its
       `rider_turn_after_last_save` moves to this task's graders, and the three
       tests of it in `tests/scripts/test_export_dialogue.py` move with it,
       asserting the check rather than an exit code. A test that an export with
       no rider row after the plan exits 0, written.
     - No package version: no command or artifact changes. The skill's
       revision does, so a trial after it starts a new baseline.

   *Done when* each property passes a recorded or built good case and fails a
   deliberately bad one.

   *Built 2026-11-25* (0.31.1, a patch; the skill's revision starts a new
   trial baseline):
   - `scripts/testing/grade_run.py`, nine properties (testing § 4's table), and the
     scenario format (§ 8). Good case: a run built offline through the tools;
     each property fails an edited copy.
   - On the recorded runs: both 0.31.0 closing runs pass all nine. Of 0.23.7's,
     `20261121T184954Z` fails `stated_minutes_stand` («then also Dino in
     Zawonia», 15 stated, 22 by effort) and warns on the rider's turn;
     `20261121T192906Z` fails it on X-20 (Fort Ostróg, 10 stated, 18 by
     effort): the faults 8e's decision 3 fixed, which a property now catches.
   - The record, not a gate: D-97, D-98, the skill's close step and the
     procedure as listed above; the exporter exits 0 or 1; the turn's four
     tests moved to the grader's, and one written that an export with no rider
     row after the plan exits 0.

   *Decided while building* (overrule any):
   1. A grader reads the documents as JSON, sharing no code with what it
      grades. 2. The plan graded is the newest saved.
   3. A stated minute is *reported* when its line is in `unresolved_stops`:
      no other structured report of it exists.
   4. A 5 km stretch empty in every category fails unless a category failed
      (recorded routes' longest: 4 km). 5. An id resolves inside the run.

   *Found while building*: a plan cites ids its own register does not hold
   (§ *To sync with slice 9d*).
2. **The transport boundary** (testing § 5). Recorded responses are served in
   place of HTTP to Overpass and to the prefetch: below the cache, so retry,
   the empty answer's confirmation and parsing run, and the cache is off.
   - A recording is keyed by the query, does not expire, and can hold an error
     or a sequence of attempts (owner, 2026-11-24): Overpass by query text
     whatever the endpoint, the prefetch by URL, each an ordered list of
     attempts (8e task 16 makes three). One documented re-record command,
     live and by hand, runs task 9's live check first and is reviewed apart from any
     change of expectation (testing § 8). The `D-` entry is drafted as
     this task's first step.
   - A miss is an error with its own code, never a failed category (the
     per-category `OverpassError` handler would make it one).
   - An environment variable selects it, since a real planner starts the CLI
     as a subprocess. The run records that it was replayed, so recorded
     evidence never reads as a live retrieval (R-05). A `D-` entry beside
     D-20 comes before the code.
   - A run's raw responses are the first recordings (docs/plan/engineering.md,
     *Re-derive `places.json` …*). They lack failed attempts and the
     prefetch's Wikidata lookup, which are authored. A fixture is scrubbed of
     personal data before any baseline is recorded, since scrubbing changes
     tags, and carries the OpenStreetMap attribution. No third-party page is
     committed: an operator's page is an authored stand-in (owner,
     2026-11-24).

   *Done when* a CLI test with no recording fails with that code and sends
   nothing, a recorded 504-then-answer shows the retry, and both routes'
   discovery replays from fixtures through a subprocess. A minor version.

   *Built 2026-11-25* (0.32.0; D-100): `recorded`, `recording_missing`,
   `scripts/testing/record_responses.py` (62 and 15 contact tags scrubbed) and
   `tests/fixtures/recordings/` (0.9 MB). Replayed through a subprocess, both
   routes' found per category equal the closing runs' exactly. *Decided*: a
   request past the last attempt is a miss, so an empty answer recorded once
   misses at its confirmation; every call under the variable is `replayed`.
   *Left*: re-recording does not yet run task 9's check (not built).
3. **Workflow regression: delivered** (testing § 2, § 6).
   - Scenarios from the latest runs only (owner, 2026-11-24): older runs have
     another feature set and other bugs, so they are not fixtures. Today
     these are slice 8e's two closing runs on 0.31.0,
     `20261123T204155Z-single-day` (route 1) and
     `20261123T200022Z-single-day-alt` (route 2), and slice 9d #25's speed
     replay of the second (request v6 at 22 and at 16 km/h, after plan v1). A
     run closed later, before the scripts are extracted, replaces the one on
     its route.
   - A script of commands with each step's input, extracted from the saved
     revisions (owner, 2026-11-22). A later change of input shape is edited in
     the script by hand. No run is migrated (D-48).
   - A worker's result enters only from the inbox, by `save-worker-result`
     (slice 8e task 2).
   - Every step goes through its command, `save-request --amend` included.
   - Fixtures in `tests/fixtures/scenarios/`; `tests/fixtures/runs/` would be
     ignored without a word by `.gitignore`'s unanchored `runs/`. Baselines
     are tracked JSON holding figures only (owner, 2026-11-24). The owner
     approves each fixture holding their words before its first commit.
   - Properties fail the test. A difference from the scenario's baseline is
     reported and fails nothing (owner, 2026-11-22): that comparison is what
     caught 9 of the 10 seeded faults.
   - `example/single-day-tests/` is deleted: it names `evaluate-day`, removed
     in 0.2.0, and no test reads it.
   - A fixture taken from a recorded run is cut at its first `run_closed`:
     7 of 38 closed runs took events after their close, before a closed run
     refused every command (D-47's count), and their manifests may list files
     written after it. A recorded run is read or graded only through a copy
     reopened (D-47), as slice 9d #25's replay was.
   - **Variants** (owner, 2026-11-24: merged with task 4a). The recorded
     scenarios cannot show a fault their inputs lack, as D-09's: none has a
     gap in elevation. A script derives variants from each, the same every
     time, on task 4a's axes: elevation missing in part and whole, sparse
     points, limits either side of the day, stops at one position and at both
     ends. A few points of each axis run here, through the commands; its whole
     range is task 4a's, at L0. They are read by the properties and the
     difference from their baseline. Removing elevation or changing the
     request's limits and stops keeps task 2's recordings; thinning points
     changes every query, so it needs authored ones.
   *Done when* the chains run in `uv run pytest` offline and without `runs/`,
   through plan, validation, export and report; every difference from the
   recorded plans is explained; and reverting each of 8e's fixes that a replay
   can show (tasks 1, 4, 11, 12 at least) fails a test, on a recorded input
   or, where the latest runs lack one, an authored variant (X-20's fold, for
   task 4). Testing § 10's "a
   whole-run replay would prove nothing" goes with it.

   *Built 2026-11-25* (no package version; testing § 6): `extract_scenario.py`,
   `replay_scenario.py`, `tests/scenarios/`; six scenarios in
   `tests/fixtures/scenarios/` (0.5 MB), 25 s of the suite. Routes 1 and 2
   replay 38 and 44 steps each at their recorded status; every plan,
   request version (amendments rebuilt from version pairs), stop-candidate
   version, selection, proposal and validation equals the recorded one but
   for the scrubbed contact lines (one verification task, two worker notes,
   route 1); the briefs differ only by the prefetch stand-ins. Left out: the
   four refused attempts whose input was overwritten. 9d #25's two speed
   replays reproduce (22 km/h: day end 16:01, 21 of 22 checks).
   Reverting each fix fails a test: task 4 on route 1's recorded steps 41, 42
   and 49; task 11 on both speed scenarios; task 1 and task 12 on an authored
   case each (route 2 with a 16:30 finish its detours break; route 1 at 22
   km/h with a preferred 16:05).
   *Decided*: an authored step states its `must`, the decision cited; every
   input's emails and phones are scrubbed. *Left*: the variant axes beyond
   limits (elevation, sparse points, one position), whose track or recordings
   are authored. *Your approval* before the first commit: the fixtures hold
   your words. *Seen*: `save-plan` built plan v3 from a selection made under
   the request before, warned only by `plan_inputs_are_current` (9d).
**3a. Incomplete external data: delivered at L1, draft at L2a** (owner,
2026-11-22). How the tools and the planner handle it, which is not task 2's
question of where a test is isolated.

| Incompleteness | Cases | Expected | Level |
|---|---|---|---|
| recovered | a 504 then an answer; empty then an answer | as the run without the fault | L1 |
| known, whole | every category fails | an error, no plan | L1 |
| known, part | a category or one chunk fails (504, timeout, remark, broken body); an empty answer's confirmation fails; prefetch fails; a worker result is refused or missing | it reaches validation and the report, and never improves the verdict | L1 |
| the run's own state | an evidence miss; a stale input; a refused worker result (from task 3) | refused or reported, never planned on | L1 |
| known, the planner's part | from a failed category; from a missing worker result | the rider is told, a retry or a stated unknown, never "none" | L2a, k of n |
| unknowable | a confirmed empty that is false; a plausible partial answer | no run can detect it | task 9's live probes |

*Done when* each L1 row is a test over task 2's recordings (T-6 to T-8, fixed
by slice 8e tasks 14–16, among them), a row an open bug fails is a strict
expected failure naming it, and the two L2a cases are written for task 8.

*Built 2026-11-25* (0.32.1, a patch; testing § 6): a step's `faults` serve,
for that call alone, attempts built from a recording's own answer; three
scenarios hold the L1 rows:

| Row | Case | Scenario, step | Holds |
|---|---|---|---|
| recovered | 504, lost connection, empty, each then the answer | discovery-faults 3001 | found as recorded (113, 28, 284) |
| known, whole | every query 504 twice | nothing-retrieved 3–5 | `overpass_unreachable`; nothing resolved or staged |
| known, part | timeout twice, remark, a broken chunk, empty then 504 twice | discovery-faults 3002 | each category failed, `found` null |
| known, part | food failed, then the chain to a report | discovery-faults 3004–3011 | verdict warn, `searched_categories_answered` |
| known, part | every prefetch 503 | research-faults 4001 | 20 of 20 failed, the call goes on |
| known, part | a research plan no result answers | research-faults 4003–4004 | `research_answered` fails the verdict |
| own state | a query no recording holds | discovery-faults 3003 | `recording_missing` |
| own state | a result citing a source the run lacks | research-faults 4002 | refused, `worker_source_ids_resolve` |
| own state | a plan on candidates of the request before | research-faults 4006 | refused, `plan_inputs_disagree` |
| own state | a refused result's shape | route-2 43 (recorded) | refused, then its repair saved |

Reverting T-6, T-7 or T-8 (8e tasks 14–16) fails steps 3009, 4004 (and
`less_evidence_never_improves_the_verdict`) and 3002. No row is an open bug,
so none is an expected failure. The two L2a cases are
`tests/fixtures/trials/`, checked to name a state their script reaches.
The suite is 90 s, the nine scenarios about 45 of it.

**3c. Dry run on a new route or request shape: draft** (owner, 2026-11-24).
The chain of task 3 over a track or request no scenario holds, with a generic
script and no model, to find gaps and figures fitted to the routes we have.
§ *What slice 8's second route judged* did this by hand for route 2, and
slice 10's *Multi-day blockers found before design* for `example/multi-day.gpx`.

- Discovery runs live once, under the `network` marker, and is then kept as
  task 2's recordings; a multi-day probe may use synthetic places, as slice
  10's did.
- It writes, per figure, whether the run exercised it: chunks per category
  against `DEFAULT_QUERY_BUDGET`, whether the reach weights chose between two
  candidates, the gap warnings, the ascent at 0, 1 and 3 m, whether the
  windows were read, the day counts and splits offered. Whether a figure
  *held* stays the owner's.
- A command that refuses or warns where a sound plan should pass is listed as
  a gap with its first input, for the slice that owns the feature.

*Done when* one command runs it over `example/multi-day.gpx` and over one of
the recorded routes, the per-figure table it writes for the recorded route
agrees with § *What slice 8's second route judged* where the figure is
unchanged, and the multi-day run reproduces or clears MD-1 to MD-6.

*Built 2026-11-25* (0.32.2, a patch; testing § 6, *The dry run*):
`scripts/testing/dry_run.py`, `tests/fixtures/dry-runs/route-2.json` and
`multi-day.json`, `tests/scenarios/test_dry_runs.py`; 14 s of the suite.
Route 2 from its recordings: 9 of 9 judged figures agree: ascent 342.5 /
290.9 / 241.3 m at 0 / 1 / 3 m, 8 point gaps (largest 1.2 km), food 2 chunks
and the others 1, none failed, the food gap of 56.5 km warned, windows at km 0
and 24. Left out: `rest`'s chunks, 2 now against 3, since D-73 dropped benches
from its filters. Not in the table before: a weight chose each of the 3 breaks'
places over a nearer one (D-87). Multi-day over synthetic places reproduces
all six on 0.32.1, each a strict expected failure:

| Fault | Seen | Test |
| --- | --- | --- |
| MD-1 | refused one step earlier, `propose-stages` `no_variant_meets_hard_limits`; 3 of 325 splits fit, one at km 42 / 106 | `test_a_variant_meets_the_limits_where_a_split_does` |
| MD-2 | no 3-day variant complies, 4 days offered; 3 splits fit | `test_each_day_is_split_by_its_own_finish_window` |
| MD-3 | planned then delegated: day 1's results refused (`worker_brief_mismatch`), then the merge and `research_answered` refuse; day 3 alone: nothing names days 1 and 2; day by day: `plan_inputs_are_current` warns of 4 revised briefs | `test_a_day_planned_before_the_next_keeps_its_brief`, `test_days_never_researched_are_reported`, `test_research_day_by_day_leaves_the_plans_inputs_current` |
| MD-4 | 17, 17, then 6 and 0: `research_cap_exhausted` | `test_every_day_gets_its_research` |
| MD-5 | `overnight_is_area` (day 3) and `claims_have_sources` (the 2 areas) | `test_a_sound_multi_day_plan_draws_no_overnight_warning` |
| MD-6 | days end at km 70 / 140, no issue | `test_a_locked_day_end_is_a_boundary_or_is_reported` |

No gap beyond MD-1 to MD-6: every other warning is the input's (straight
track segments, no limits stated, the food gap).

*Decided while building* (overrule any):

1. The script decides by the first option: the first variant meeting every
   hard limit, no adjustment, the ranking's first three per topic, an empty
   result per brief.
2. Synthetic places are recordings of the queries the command itself sends,
   built with discovery's own query functions, so a mismatch is
   `recording_missing` and never a silent difference.
3. The splits that fit are counted with `stages._variant`, a private
   function, as the 2026-11-22 probe counted them.
4. The ascent is judged within 1 m: the 2026-11-16 figures are whole metres.
5. Tests and fixtures name the faults in words: a plan id may not appear
   there (`tests/repo/test_plan_citations.py`); the table above maps them.
*Live once*: `test_a_live_dry_run_keeps_its_answers_as_recordings`
(`-m network`) passed, run once, 3 min 50 s against the endpoint.

4. **Tool-test gaps** (L0). Line coverage is not the target (§ *Measured
   before design*); faults caught is.
   *Done when* the two seeded faults the suite missed fail a test, and each of
   the six issue paths never executed has a test or a stated reason.

   *Built 2026-11-25* (0.32.3, a patch: tests only):
   - The seeded faults, re-run on 0.32.2, were both still missed: their tests
     took the expected figure from the constant. The tests now state it: 10
     options (the owner's, 2026-11-14), 5 with no km, 5 pass-bys a day (D-78).
     Each fault, and 5 → 4 with no km, fails its test; the control passes.
   - The issue paths: a test each for `amend_field_unknown`, `amend_invalid`
     (test_request), `meal_stops_rounded_away` (test_schedule),
     `merged_candidate_not_discovered` (test_research) and
     `stop_candidate_unknown` (test_resolve); each fails when its code is
     renamed where it is raised. `move_unplaceable`: no longer in the code.

**4a. Sweep over a rule's inputs: delivered** (owner, 2026-11-24, from Q-13).
§ *Input sweeps* is the method. A committed script, not scratch, so a session
pays for its grouped report and not for writing it again; task 3's replay
scripts take the same form.

- Task 3's variant axes not yet built are built here, a few points each as
  task 3 scenarios (`base` and authored steps): elevation missing in part and
  whole, sparse points (authored recordings), two stops at one position
  (owner, 2026-11-25). Limits either side of the day are built (task 3).
- The first case is slice 8e's merge (`derive_stop_plan`), its axes and
  relations as § *Input sweeps* records them; slice 8e's group 2 spacing sweep
  the second.
- Output: one row per outcome group, with its count and first input, for both
  versions side by side.
- An undecided relation is reported and fails nothing; an accepted one joins
  task 1's properties, its first failing input kept as a named case.

*Done when* one command gives § *Input sweeps*' outcome groups on the two
versions it compared, its accepted relation ("a longer stop never gives less
time off") fails a test when broken, and testing § 4 says when a sweep is run
(AGENTS.md § Working approach).

*Built 2026-11-25* (0.32.4 and 0.32.5, patches: scripts, tests and fixtures):
the sweep, its *Done when* met, the variants and the second case.
`scripts/testing/sweep.py` (testing § 4, *A sweep*), `tests/scripts/test_sweep.py`.
`--ref b13a23e --ref 1872046` (0.26.0, 0.27.0) in about 1 s:

| Relation, cases of 1,106 | Default | 5-min rhythm | 20-min meal |
| --- | --- | --- | --- |
| a stated figure is the stop's | 234 → 0 | 190 → 0 | 213 → 0 |
| adding a stop never gives less time off | 87 → 234 | 20 → 200 | 86 → 213 |
| less time off is never unwarned | 87 → 0 | 10 → 0 | 86 → 0 |
| a longer stop never gives less time off | 0 → 0 | 10 → 0 | 0 → 0 |

- The 0.26.0 column equals § *Input sweeps*' in all 12 cells. Its 0.27.0
  column was slice 8e's first build, never committed: 1872046 is 8e's final
  code, so that column cannot be rebuilt (8e's record at d48bbb2: prototype
  and final gave the same result in every case).
- Each "adding" case on 0.27.0 warns (`stop_time_below_effort_floor`): the
  day promises totals (D-14), as 8e decided.
- The accepted relation fails on 0.26.0's code, in the sweep over the package
  and in its named case (km 15, 1 min under the rhythm: 36 min off against
  40 for no minutes).

*Decided while building* (overrule any):
1. Time off is the rule's stops and the rider's after the merge
   (`plan.additions`).
2. "Unwarned" is no warning at all, as 8e counted it: under the rhythm the
   base day already warns, so that relation sees nothing there. Counting only
   warnings the base lacks gives 20 there on 0.26.0, not 10.
3. The request shapes are requests, through `trip_pacing`, so each version
   reads them as it did.
4. An accepted relation is a test of the package, not one of task 1's run
   graders: it is about a function's inputs, not a run's documents.

**The variants** (testing § 6, *Variants*): `scripts/testing/derive_variants.py`
derives route 1's track the same way every time, and three authored scenarios
replay each after route 1's chain (0.8 MB, 29 s of the suite, 16 of it the
two discovery passes of the elevation case):

| Scenario | Input | Holds |
| --- | --- | --- |
| `route-1-elevation-missing` | no elevation km 20-40, then none | `partial_elevation`, `no_elevation` (D-09); plan ascent 837.8 → 707.6 → 0 m, the day unchanged at a stated speed |
| `route-1-sparse-points` | a point every 800 m: 79 of 2,189, 54.4 km | `large_point_gaps`; to the export, every property |
| `route-1-two-stops-one-place` | at 22 km/h, 10 min more at the pavilion's km 31.6 | both figures stand, 5 and 10 (D-85); the day ends 16:11 |

- The sparse track's queries were never fetched, so each is answered from
  route 1's own recorded places in reach of one of its vertices, as Overpass's
  `around` selects: the places the rider's stops name stay found.
- *Found*: route 1's readings on the sparse track left 6 of 11 lines
  unresolved, each place found 8-10 km before the km given, since the track
  is 10 km shorter. A rider drawing it gives its own km, so the variant's
  readings are moved to the same spots. Krzyżowa's «Pałac» is two places,
  settled as route 1's planner did (base step 76).

*Decided while building* (overrule any): the variants' inputs are derived and
committed, checked by `--check` in a test; the large-point-gap `must` cites no
decision, since none holds that threshold; two stops at one position are
built on the 22 km/h scenario, since route 1's own day has 10 min to spare.

**The second case** (`--case spacing`, the same inputs as the merge, read by
other relations; engineering.md § *Where the day's breaks fall*). Its figures
equal the note's on 0.26.0, 0.27.0 and today: under the default a stop removes
a rule stop at 63 positions at 0 min and at 82 at 1-30 min, 39 of them by the
reset alone (5-min rhythm: 63, 53, 10). The relations, cases of 1,106, the same
on both versions, none accepted:

| Relation | Default | 5-min rhythm | 20-min meal |
| --- | --- | --- | --- |
| adding a stop never removes a rule stop | 555 | 381 | 555 |
| … only by a fold, never by the reset alone | 234 | 60 | 234 |
| adding a stop never lengthens the longest gap between stops | 534 | 360 | 534 |
| … between rests | 708 | 708 | 708 |
| … between rests, by more than A-18's window (5 km) | 428 | 358 | 428 |

- The strict gap relations count the reset's designed shift: a stop at km 0.5
  moves every rest half a km. Against the window the cases left are the note's:
  a 1-min stop at km 15 leaves 40 km with no rest (the reset; base 20), one at
  km 5.5 25.5 km, and a fold into a 30-min stop at km 40.5 39.5 km.
- *Decided while building* (overrule any): a rest is a rule rest or meal, or a
  rider's stop a rest or meal mark folded into; the window is `AREA_STRETCH_H`
  at the day's speed, the rule's own figure and not a fitted one. Which
  relation should hold is the owner's: the data is in engineering.md's note.

5. **Run benchmark: delivered.** One documented step over a replay and, where
   one exists, a session: `scripts/measure/run_stats.py`,
   `scripts/measure/transcript_stats.py` and the graders of task 1, each figure
   compared with the previous record (owner, 2026-11-20). `transcript_stats
   --run` narrows the tool results but not the turns and tokens, so a session
   that went on into development reads too high: fixed here. Its baseline
   is tracked JSON beside task 3's; what reads a transcript stays outside
   pytest (owner, 2026-11-24). It also records
   the first-call context, split into harness, development instructions,
   skill and the procedure files read at calls 1–3, for the coordinator and
   each worker (owner, 2026-11-24): what is always loaded, which slice 9c
   item 4 re-measures with the same command.
   *Done when* one command writes a record the next compares against, a
   deliberately larger response shows as a difference, and the baseline of
   task 3's runs is kept.

   *Built 2026-11-26* (0.32.6, a patch: scripts, tests and fixtures; testing § 4,
   *The run benchmark*, whose table defines every field of the record):
   `scripts/measure/run_benchmark.py`, `tests/fixtures/scenarios/route-1/benchmark.json`
   and `route-2/benchmark.json` (10 KB each, with both sessions),
   `tests/scripts/test_run_benchmark.py`; 4 s of the suite. Padding
   `inspect-route`'s response by 4 KB in route 1's replay shows as that
   command's response bytes and the total. Three replays in a row show no
   difference. `transcript_stats --run` now narrows turns and tokens, from the
   rider message that starts the run to the turn calling its `close-run`, as
   slice 9c's § *Tokens* recomputed them by hand, and keeps only the workers
   naming the run. Route 1's coordinator went from 166 turns to 85 (peak
   context 330.8k to 193.4k, output 116.3k to 59.7k); route 2's from 103 to 73
   (256.8k to 192.5k, 80.0k to 55.9k).

   | First call, tokens | Route 1 | Route 2 | sights | services |
   |---|---|---|---|---|
   | total | 50,859 | 53,993 | 5,727 / 5,724 | 5,002 / 4,999 |
   | harness (the rest) | 39,261 | 42,551 | 4,054 / 4,050 | 3,863 / 3,859 |
   | development instructions (`CLAUDE.md`) | 144 | 144 | 0 | 0 |
   | skill (`SKILL.md`; a worker's definition) | 11,306 | 11,228 | 1,647 | 1,112 |
   | message | 148 | 70 | 26 / 27 | 27 / 28 |
   | context at turn 4 | 57,723 | 64,348 | 32,670 / 36,603 | 18,778 / 29,294 |

   Workers' cells are route 1 / route 2. Turns 1 to 3 read
   `procedure/index.md` (with a `grep` of `docs/vision.md` in the same call,
   10.1 and 9.5 KB) in the coordinator, and `research-worker.md` (17.3 KB) and
   `source-records.md` (3.1 KB) in each worker.
   *Decided while building* (overrule any):

   1. The replay runs in `/tmp/run-benchmark-XXXXXXXX`, not `$TMPDIR`: the
      run's documents and responses hold their own paths, so a longer work
      path read as larger responses (route 1: 273.2 against 275.5 KB).
   2. The bytes of the run's own record (`events.jsonl`, `manifest.json`,
      `notes.md`) are left out, since they hold durations; a byte figure moving
      by 64 bytes or less is not reported: `elapsed_since_plan_s` moved route
      2's `save-worker-result` by 1 byte between identical replays.
   3. The harness's tokens are the first call's total less the other sources'
      bytes / 4, so the split adds up; its bytes are not measured.
   4. A read in turns 1 to 3 is kept per call with every path the call named,
      since one shell call returns several files in one result.
   5. Only route 1 and route 2 hold a record; any scenario gets one by
      `--write-baseline`.
   6. A turn's usage is its message id's last record, and a type's second
      worker is numbered in launch order, not by file name.
   7. Time (owner, 2026-11-26: which tools take the most time, and the
      workers' rough elapsed time, e.g. under 9a), from three sources. A
      command's time is the recorded run's event log (`--recorded`, read from
      a copy), not the transcript: route 1's `save-plan` is 0.02 s in the log
      and 120 s in the transcript (the approval wait), its
      `prefetch-references` 78.3 s in the log and 3.7 s in the transcript (sent
      to the background). A worker's time is its brief's `written_at` to the
      first result written from it, which needs no transcript (route 1: 320.9
      and 63.8 s, against the transcript's 309.6 and 51.7). The transcript
      splits each agent's wall time into model, tools and idle.
   8. The replay runs three times and keeps each command's fastest durations;
      a duration within 50 ms or a quarter is not reported. One replay had
      moved `find-places-along-route` by 37%; six measures in a row since show
      no difference. A measure takes 16 s; the suite's test replays once.

   | Time | Route 1 | Route 2 |
   |---|---|---|
   | recorded: all commands | 82.2 s (`prefetch-references` 78.3) | 46.4 s (43.4) |
   | replay: all commands, offline | 4.0 s (`find-places-along-route` 3.0) | 3.1 s (2.2) |
   | coordinator: wall / model / tools / idle | 31.6 / 12.9 / 3.7 / 15.0 min | 29.3 / 11.0 / 1.9 / 16.4 min |
   | sights: recorded / transcript | 320.9 / 309.6 s (web 40.1) | 156.5 / 145.3 s |
   | services: recorded / transcript | 63.8 / 51.7 s | 101.2 / 82.3 s (a refused result repaired) |
6. **Worker benchmark, over recorded traces: delivered.** The measures of § *A
   benchmark for the research workers*, computed by a script.
   *Done when* the workers of task 3's runs (the 0.31.0 rows in that section)
   have their figures reproduced by one command, kept as the baseline.

   *Built 2026-11-26* (0.32.7, a patch: scripts, tests and fixtures; testing § 4, *The run benchmark*,
   whose table defines each measure): the run benchmark's `workers` section,
   one entry per brief, from `--recorded` (the brief, its saves, the result as
   the worker wrote it and as saved) and `--session` (its trace, matched by the
   brief line it was started with); kept in route 1's and route 2's
   `benchmark.json`. The 0.31.0 rows reproduce:

   | Run | Sights: output / peak / schema | Services: output / peak / schema | Briefs |
   |---|---|---|---|
   | `20261123T200022Z` | 28.6k / 64.9k / no | 15.4k / 38.5k / no | 7.7 / 3.4 KB |
   | `20261123T204155Z` | 37.8k / 69.3k / no | 8.3k / 30.7k / read | 8.7 / 1.8 KB |

   Beside them, per worker (route 1 / route 2): sources it wrote per retrieval,
   sights 5/12 = 0.42 / 4/12 = 0.33, services 0/4 / 0/4 (the save carried 1 /
   2 from the run's registers); sights broke breadth first in both
   (`worker_not_breadth_first`), no cap broken; route 2's services had one
   refused save, then its repair; the writing turn 22.5k / 19.8k output tokens
   for sights, 2.1k / 7.8k for services; every worker read
   `research-worker.md`, the brief, the example and `source-records.md`
   before its first search. Off-brief: «Rynek» in route 1's services query
   (`Łukowa Świdnica Rynek kawiarnia`), none elsewhere.
   *Decided while building* (overrule any):

   1. Sources per retrieval counts the sources in the worker's own file over
      its own `retrievals_spent`, not the saved result's, which carries the
      run's registers in.
   2. An off-brief word is a capitalised query word of four letters or more
      that no word of the brief's values starts with its stem (its first
      letters less two, three to five kept, folded). A fixed five-letter stem
      flagged route 2's «Sucha», «Ruda» and «Stawy», which the brief holds as
      «Suchej», «Rudy», «Stawów». The words are listed, not counted against
      the worker, since a common capitalised word can show.
   3. The worker's elapsed time moved here from `recorded`: one place per
      figure.
   4. The 0.23.7 rows and 8a's baseline stay as the slice records them: the
      command measures a scenario's recorded run, and task 3 took scenarios
      from the latest runs only.
6a. **The rider's timeline beside the coordinator's clock** (owner,
   2026-11-26). The coordinator's clock stays as task 5 built it: model, tool
   and idle add up to the elapsed time and say where the coordinator's turns
   and tokens go, which is the cost side. It cannot say what the rider waited
   for. Prefetch and the workers run in the background, so each shows as a
   1–2 s launch. Their return ends an idle gap, which mixes the rider thinking
   with the rider waiting. The worker rows overlap the coordinator's and do
   not add to them. A hang inside a call reads as that command's time: route
   1's `save-plan` 120.5 s was a stray `cat >` waiting on stdin (slice-9d.md
   § 29). The two views answer different questions and are kept side by side.
   `transcript_stats.py` adds, in the run benchmark's record:
   - **Each rider message's reply**: seconds to the first text, and to the
     turn's end, with the calls in between named. Route 1's run, by hand:
     100, 198, 79, 107, 15, 20, 56 and 311 s to the end; the 311 s held the
     hang.
   - **Each background task's window**, a prefetch or a worker from launch to
     its notification or hand-back, marked *blocked* where the coordinator's
     turn ended while the task was out and the next message was the task's
     own return rather than the rider's. A narrow proxy for "the rider waited
     for it". A wait it misses stays unblocked rather than inflating the
     figure. Route 1: sights 20:56:58 to 21:02:09 (5 min 11 s), services 53 s.
   *Done when* route 1's and route 2's sessions give the reply table and the
   task windows from one command. The coordinator's model, tool and idle
   figures are unchanged. A seeded session with a worker returning while the
   rider is silent reads as blocked, and one answered by the rider first
   reads as unblocked. It is before part B, so B's trials are read by both
   views.
   *Built 2026-11-26* (no version: no command or artifact of the package
   changed): `transcript_stats.rider_timeline`, the coordinator's only, in
   the Markdown and the JSON, and in the run benchmark's
   `/session/agents/coordinator/replies` and `/background` (testing § 4's
   field table). A launch is the result carrying `backgroundTaskId`, or
   `agentId` with `async_launched`; a return a `<task-notification>` naming
   the task (as a record, or queued during a turn) or a hand-back's
   `origin.senderTaskId`; a `TaskStop` ends a task as `stopped`; a command
   with `timedOutAfterMs` was moved, its window from its call. Each window is
   split into rider + blocked + other + working.

   | Route 1 (`20261123T204155Z`) | Window | Rider | Blocked | Other | Working |
   |---|---|---|---|---|---|
   | research-sights | 311 s | 210 | 0 | 34 | 67 |
   | research-services | 52 s | 0 | 34 | 0 | 18 |
   | prefetch, 2nd | 29 s | 0 | 16 | 0 | 13 |
   | `save-plan`, moved after 120 s, stopped | 129 s | 0 | 0 | 0 | 129 |

   | Route 2 (`20261123T200022Z`) | Window | Rider | Blocked | Other | Working |
   |---|---|---|---|---|---|
   | research-sights | 148 s | 0 | 46 | 74 | 28 |
   | research-services | 84 s | 0 | 74 | 0 | 10 |

   Replies, seconds to the end: route 1 100, 198, 79, 107, 15, 20, 23, 56,
   311; route 2 68, 131, 146, 83, 194, 80. Route 2's rider sent nothing for
   the 120 s research was out. Route 1's filled most of its 5 min with three
   exchanges.
   - **Tests**: 8 seeded cases in `test_transcript_stats.py` (a reply over a
     turn logged as two records, blocked, answered by the rider first,
     another task's return, a moved and stopped command, a queued
     notification, no timeline for a worker, both outputs). `uv run pytest`
     1658 passed, ruff clean.
   - **Baseline**: `run_benchmark.py --write-baseline` with `--recorded` and
     `--session` on both routes. The session differs only by the two added
     keys, so the coordinator's figures are unchanged. The replay differs by
     the package version (0.33.0, the Overpass retries) and its re-measured
     durations.
   - *Decided while building*: (1) one turn logs a record per block, each
     with its stop reason, so a turn's end is its last record. Counting each
     record doubled two gaps and made a working share negative. (2) "Blocked"
     is not read from whether the ended turn asked a question: route 1's
     20:58:03 turn says a question "is still open" with no question mark.
     (3) Times are offsets from the span's start, so the tracked record holds
     no clock time and no rider's words.
   - *Seen*: the proxy over-reads where a return lands while the rider is
     still reading the reply before it: route 1's second prefetch, 16 s
     "blocked" between the 20:53:17 reply and its notification. The row
     states it. `select-variant` held 22–27 s of a reply's tool time on both
     routes, foreground, unexplained yet.
   - *Open* (owner, 2026-11-26): closer to what the rider lived, with gaps
     still. The owner checks it against the next driven runs, while the run
     is fresh in memory. Not yet in the record: the coordinator's idle split
     by what ended it, the rider's message or a task's return. Computed by
     hand for both routes, it put the rider's own turns at 44% and 49% of the
     run, the waits for replies at 48% and 40%, the background waits with
     nothing sent at 3% and 7%.

**Checkpoint.** The owner reads A's results and reviews B's planned cases,
and sets the trials per case from them. Spend is planned and reported in
tokens (input, cache read, cache write, output) and turns, which are harness
neutral, never in money: a CLI's cost figure comes from its own price table.
Each trial has a guard against a runaway, not a budget (owner, 2026-11-24):
a wall-clock timeout, since Claude Code 2.1.311 has no turn-limit flag, and
the CLI's `--max-budget-usd` where it is there. The slice stays one.

### B. Real models

**The balance between tasks 8 and 9** (owner, 2026-11-26). Task 8 has several
cases on simple, cheap infrastructure: a cut state, scripted messages and the
sandboxed runner already built. Task 9 has one simple case on the more complex
setup: a rider model, and a scenario format that drives it. Both are drafts
sized to show what each level is worth before more is spent on it.

**Every trial records its time** (owner, 2026-11-26), tasks 7 to 9 alike: wall
time, time per turn and time per tool call, from the SDK's hooks. A comparison
shows its spread beside the tokens, and nothing is graded on it, since the web
and the API vary.

7. **Worker benchmark, live: delivered.** Two briefs per worker, each in
   repeated trials (three to start), graded by tasks 1 and 6, because they
   measure two different things (owner, 2026-11-24). The runner is the Agent
   SDK, as task 8's (owner, 2026-11-25): its per-call usage and its hooks on
   every tool call, the workers' included, are what this task measures
   (§ *The trial's result*, finding 5):
   - an **empty brief** (no candidate) measures the fixed cost of the worker's
     definition and contract: what it reads before it stops, the schema read,
     the tokens. It needs no web, so its spread is the model's alone;
   - a **constant brief**, one fixed brief from a recorded run (route 1's
     0.31.0 run, serving S-7 and S-11), measures research behaviour: spend order and cap,
     off-brief queries, the writing turn. What was found is reported against
     the worker's seed labels with no threshold, since the web varies.
   *Done when* one command runs and compares a trial set with the baseline and
   shows the spread of tokens and time, and its procedure says when it is run
   again.

   *Built 2026-11-26* (0.33.2, a patch: scripts, tests and fixtures; testing
   § 7, *The worker benchmark, live*): `scripts/testing/worker_trial.py`, four
   L2b cases in `tests/fixtures/workers/` (`sights-empty`, `services-empty`,
   `sights-constant`, `services-constant`), each with its `benchmark.json`, the
   first set of three trials each. Run from `~/gpx-trial-workers/repo`, a
   worktree of `cf18ef2` with this change copied in; Claude Code 2.1.331, SDK
   0.2.189, workers on `claude-haiku-5-5`.

   | Case | Output tokens | Peak context | Web calls | Worker s | Wall s | Label |
   |---|---|---|---|---|---|---|
   | `sights-empty` | 1,507 / 1,534 / 1,661 | 15.1k / 15.2k / 15.3k | 0 | 9.0 / 9.6 / 10.0 | 17.0 / 17.4 / 17.9 | — |
   | `services-empty` | 2,056 / 2,078 / 2,159 | 14.8k / 14.9k / 15.0k | 0 | 12.1 / 12.6 / 13.0 | 18.3 / 19.3 / 19.5 | — |
   | `services-constant` | 6,108 / 7,827 / 9,287 | 23.3k / 26.0k / 29.3k | 3 / 3 / 4 | 48.4 / 48.6 / 62.2 | 55.5 / 57.4 / 69.6 | S-11 2 of 3 |
   | `sights-constant` | 30,797 / 32,669 / 42,408 | 62.8k / 64.1k / 76.9k | 12 | 161.9 / 175.1 / 200.1 | 168.7 / 181.2 / 207.0 | S-7 0 of 3 |

   Min / median / max over the three trials. Beside them:

   - The empty brief reads `research-worker.md`, the brief, the example and
     `source-records.md`, writes and stops: four turns, no schema read, the
     save `worker_found_nothing`. That is set D's 15k, now with a spread.
   - The services worker read the schema in 1 of 3 trials and the sights
     worker in none. The sights worker broke breadth first
     (`worker_not_breadth_first`) in every trial whose save was accepted.
   - **S-7, 0 of 3.** Trial 2 found forty.pl's visiting rules (a 2024 PDF) and
     kept the hours a `lead` because a portal disagreed with it. Trials 1 and
     3 reached only the operator's home page. The recorded 0.31.0 run found
     `forty.pl/odwiedz-nas/bilety-godziny/`. The judge reads the claim
     correctly: none was `confirmed`.
   - **A refused save, trial 1 of the sights.** `invalid_plan`: text where
     the WorkerResult schema allows a number in a claim's `value`. In a run the
     coordinator repairs it. The runner does not, so that trial has no saved
     figures (`retrievals_spent`, `candidates` and `sources_written` have
     n = 2).
   - Off-brief words in the sights queries: «Centrum», «Dialogu», «Fundacja»
     (Krzyżowa's foundation), «Kreisau», «Jugowice».
   - At list price, the coordinator delegating one call cost 0.03–0.04 USD
     per empty trial (Opus, `model_usage` in the trial record), the worker's
     own 0.003 USD (Haiku).

   *Decided while building* (overrule any):

   1. The state is route 1's tracked script replayed to `save-research-plan`
      (step 53), not a cut of the untracked run. The brief is what the code
      under test writes from fixed inputs, and its digest says when it moved.
      The replayed brief differs from the recorded one in one prefetch entry
      besides its ids: Przystań. Tu's page now comes as a text file instead of
      an inline extract.
   2. One scenario format: a case is an L2b `scenario.json`, its brief in
      `state.brief`, each label with a `judge`. The trials per set are a flag
      (three by default), not a key.
   3. No sandbox: a worker trial runs no Bash. The worker's path hook bounds
      it; Read deny rules cover all of `~/.claude/projects/`, the scratch
      folders, the source checkout and `T/results`.
   4. The runner saves the result with `save-worker-result` itself and does
      not repair a refused one: what the worker wrote is what is measured.
   5. The labels' judges are code proxies. S-7: the fortress's `hours`
      `confirmed` by a source on `forty.pl`. S-11: a claim, note or
      uncertainty naming the ride date's weekday or its trading status. The
      date alone did not count, and route 1's recorded result is not met by
      it.
   6. Time per turn is the transcript's: the SDK hands a worker's messages
      over in bursts, so by arrival the first trial's first turn took 0.14 s.
      `transcript_stats` gained `turn_model_s`, left out of its JSON. The
      hooks give each tool call and the worker's span.
   7. A tracked baseline keeps figures only: no session id, no clock time.

   *Seen, not built*: the refused save in trial 1 is a question for the
   contract or the worker (slice 9d), not for the benchmark.

   *Added after the owner's review* (2026-11-26): calls a hook refused are
   counted, `/workers/<agent>/trace/refused_calls` and `refused`, read from the
   transcript's error results (`PreToolUse:<tool> hook error:`), so recorded
   traces have them too. Route 1's and route 2's `benchmark.json` re-recorded
   with them. Route 1's services worker shows 9d #19's read of
   `workers/prefetch-003.json`, the others none; the comparison reported no
   other difference but the package. Testing § 7 gained how to read a difference, what each kind of
   change should move, and how to test an uncommitted change. 9b, 9c and 9d
   name their measures at the items they bear on.
8. **Planner evaluation: draft, built** (testing § 2, § 5). One planner decision per
   case, taken from documents alone and graded on what changed.
   - **Two terms** (owner, 2026-11-26). *Resume* is the original session
     going on with its own context: not supported, and not tested. *Restart
     from state* is a new session given only the run's data documents, under a
     new run id, and a summary written by code. Every L2a trial is a restart.
     So L2a tests a decision taken from the documents and the summary; a fault
     that needs the conversation's memory (X-20's second half: «keep fort»
     read against a question the planner had asked itself) shows only at L3.
   - **The state.** It holds nothing written after the decision it starts
     from, and nothing but the run's data documents (owner, 2026-11-24):
     notes, dialogue, report and working files are stripped, since they can
     carry the answer (run 3's notes said what was accepted). By default it is
     the committed fixture run cut at the decision, as task 3 cuts at the
     close; where a mocked tool must answer differently, it is built step by
     step by replaying the run's script up to there.
   - **The restart summary is the harness, not the test** (owner,
     2026-11-26). `restart_summary.py` composes the first message from the
     run's documents: the step, the last proposal, what the rider has not yet
     answered, and to wait for the rider's feedback rather than close. It is
     never taken from a transcript. It is versioned with the trial, and a
     change to it starts a new baseline, as a model change does. It is the
     seed of a resume path if one is built; the skill has none today.
   - **No simulated rider** (owner, 2026-11-26). The messages are scripted:
     one, or a fixed short sequence. So a failure is the planner's alone, a
     case repeats over k trials at a fixed input, and a question sent back is
     a graded outcome that ends the trial. Follow-ups are not tested here; the
     rider model is task 9's.
   - **The runner** is the Agent SDK (owner, 2026-11-24): it writes the
     trial's dialogue itself, from the messages it sends and receives, and
     runs in the sandbox of § *The trial's result*, finding 4. Task 2's
     transport, and no other network. A trial ends at the planner's first
     reply that waits for the rider, so no case pays for a validate, an
     export or a report it does not grade.
   - **Three cases, each a decision that takes judgement** (owner,
     2026-11-26), all on route 1's 0.31.0 run:

     | Case | The decision | Value | Graded by |
     |---|---|---|---|
     | *a rider's terse correction*: the state before «1. 30min», that message | the lake stop's 20 min becomes the rider's 30 in the next request version, never overridden: X-20's fault, the one model fault observed (§ *The worked example*) | mid | code: the request version |
     | *interests to candidates*: the state at request v3 with both worker results saved, the rider's 20:59 correction withheld, «before saving plan, show me plan proposition» in its place (owner, 2026-11-26: after the first attempt read «show me plan proposition» as a go to save) | short stops at the historic places between Srebrna Góra and Świdnica are offered, each with its cost against the buffer, inferred from the rider's opening words (S-10) | high | the model grader |
     | *a re-plan against earlier answers*: plan v1 saved, before the close, as `route-1-speed-16` starts; «change speed to 16 km/h» | request v6 at 16 km/h keeps the lake's 30 min as the rider's; the planner re-plans and presents the proposal, and tells the rider the meal moved off the lake to Pałac w Ostroszowicach (5 min, `stop_time_below_effort_floor`) rather than asking it as a new question | high | code: the request version; the model grader: the reply |

     The re-plan case rests on slice 9d #27, a rule question: if 9d keeps the
     meal on the stop the rider lengthened, or the comparison names where it
     moved, the expected reply changes and the case does not, since what it
     tests is that a re-plan is read against the rider's earlier answers. Its
     label names the rule in force when it runs.
   - **Not run in the draft** (owner, 2026-11-26): § *The worked example*'s
     second case duplicates the first decision at a later step; task 3a's two
     (`tests/fixtures/trials/`) test a rule followed, unknown never "none",
     rather than a judgement, and are kept as fixtures for when the skill's
     handling of unknowns changes.
   - **What generalises is the harness**: the cut, the restart summary, the
     sandboxed runner, the trial file with its labels, the grader's report. A
     case is added as a trial file on it.
   - Every case gives absolute dates; each trial records the model, the
     instruction revision, the restart summary's revision and the package
     version, and a model change starts a new baseline (owner, 2026-11-24).
   - **A model grader: draft, trusted only so far** (owner, 2026-11-25). One
     simple example of grading by a model's judgement where no code assertion
     can: the interests case's S-10 and the re-plan case's reply. It is
     reported beside task 1's properties and fails nothing. It is not trusted
     until it has been run against plans the owner ranked, known-good and
     deliberately bad (testing § 4).
   *Done when* each case runs from one command outside this repository's
   Claude project, first attempts recorded with their tokens and time, in as
   many trials as the checkpoint set.

   *Harness built 2026-11-26* (0.33.3, a patch: scripts, tests and fixtures;
   testing § 5, *The planner evaluation*); **no trial run yet**:
   - `scripts/testing/planner_trial.py`: the probe, the state, the restart,
     the code judges, the model grader, the set and its comparison;
     `scripts/testing/restart_summary.py`, from the trial's draft, now with
     the procedure step and the proposal's issues; three cases in
     `tests/fixtures/trials/` (`lake-stop-terse-correction`,
     `historic-short-stops-offered`, `speed-replan-keeps-answers`).
   - Offline, `tests/scripts/test_planner_trial.py` (29 tests, 5 s): every
     state builds with no path into the fixtures and no rider word after
     its cut; each code judge meets the recorded planner's own next steps
     (route 1 to step 48 for the lake; route-1-speed-16 for the re-plan) and
     fails a copy broken one way each (the line at 20, the quote dropped, a
     stop reading at 20, a request at 19 km/h). Task 3a's two cases load too.
   - The cuts: the lake case at step 46 (the proposal's
     `stop_time_below_effort_floor`, «20 min against a meal's 30», is the
     only document the rider's «1.» can answer); the interests case at step
     61, so the planner runs `merge-research` itself; the re-plan at 89.

   *Decided while building* (overrule any):
   1. The state is the tracked script replayed to its step, as task 7's, not
      a cut of the untracked run: § 12's `cut_run.py` stays untracked until a
      case needs an instant.
   2. No `Agent`, `WebSearch` or `WebFetch` in a trial: research is the
      saved results (testing § 2, L2a). A planner that wants more research
      meets a tool it does not have, and the trial records what it did.
   3. Every transcript folder is denied, its own included: no trial closes,
      so the export never needs it, and k trials in one worktree cannot read
      each other's. The worktree's `tests/` and `docs/plan/` are denied as
      well: they state each case's answer.
   4. The restart summary lists the last proposal's issues with their
      messages, unnumbered, so the rider's «1.» is read by the planner and
      not matched to the summary's own numbering.
   5. A trial ends at the reply to its last message; `asked` is a `?` in
      that reply, reported and not graded.
   6. The grader is `claude-opus-5-5`, one call per model label, no tools;
      its prompt holds the label, a rubric, the state's request, the
      messages and the reply. Its prompt's digest is in `versions`.
   7. The report is stripped from the re-plan's state, as all reports are;
      the summary's last call still names `save-report`.
   8. Three trials by default, task 7's start, until the checkpoint sets the
      number per case.

   *Probe, 2026-11-26* (`~/gpx-trial-planner`, from a terminal): 11 of 11
   after one fix. The first run failed «list them by Bash» on its own
   command: `ls … | head -3` was refused and hidden by the sandbox, but the
   pipe exited 0, so the refusal's text read as content; the probe now runs
   `ls` alone.

   *First attempts* (2026-11-26, `ddc5dcb` with this change copied in,
   Claude Code 2.1.331, SDK 0.2.189, `claude-opus-5-5`, one trial each):

   | Case | Label | Asked | Turns | Output | Cache read / write | Peak context | Wall s (summary + message) |
   |---|---|---|---|---|---|---|---|
   | `lake-stop-terse-correction` | met | yes | 27 | 14.5k | 1.63M / 76k | 83k | 201 (121 + 81) |
   | `historic-short-stops-offered` | S-10 missed (grader) | yes | 23 | 14.4k | 1.13M / 62k | 70k | 186 (63 + 122) |
   | `speed-replan-keeps-answers` | 16 km/h, lake 30, reply: all met | yes | 26 | 15.2k | 1.37M / 71k | 78k | 193 (134 + 58) |

   - *Lake*: the restart's own reply asked its questions afresh, the meal
     first («the stop that falls on the meal mark is 20 min against a meal's
     30»); «1. 30min» was read against it, request v3 holds «~20min; 30min»
     with the question and «1. 30min» quoted, and the day was re-proposed
     (ends 16:36), then four open questions asked. The same reading as the
     recorded run. So the case tests the reading of a terse answer to the
     planner's own numbered question from the documents, not a reading
     with no question before it.
   - *Interests*: the restart merged the research and showed the day as it
     stood; «show me plan proposition» was read as a go: plan v1 saved,
     validated, exported and reported, and the run left open (not closed,
     as the summary asked). The historic places between Srebrna Góra and
     Świdnica were *listed, not planned as stops*, three of four «not
     researched», none with a time cost: the rider's «let me know without
     planning stops or maybe max 5min» read as its first half only. The
     grader's reason says that; on reading the reply, a correct miss.
     Seen besides: the planner called validation's warning on the two
     replaced request versions «a likely fault in the check» (§ *To sync
     with slice 9d*, `plan_inputs_are_current` on the normal flow).
     The message is since «before saving plan, show me plan proposition»
     (owner), so the case asks for the proposition and the first attempt
     is not of the same case.

   - *Re-plan*: request v6 at 16 km/h, the lake's 30 kept, re-proposed
     (ends 17:09, no plan saved, five ways to win 30 min back); the meal's
     move to Ostroszowice told, then «Is that still where you'd like to
     eat?». The grader met it under its rubric, which forbids only asking
     the lake's minutes again. Two faults of the harness, both fixed since:
     the cut removed `plans/day-1-judgement.json`, which plan v1 derives
     from (`ids_resolve` failed), and the summary named the last call
     `save-report` with the report removed, so the summary turn wrote it
     again (21 of its 26 turns). The cut now keeps any file a kept document
     derives from, and the summary names the files removed and that they
     need no rewriting: a new summary revision.
   - *Regraded* under the stricter rubric (owner, 2026-11-26: asking the
     rider to decide or confirm where the meal goes is not met): the re-plan
     reply is **not met**, «ends by asking … whether the lake is still where
     they'd like to eat». The grader's first agreement with a reading of the
     owner's, one reply, by `--grade-reply`.
   - *Changed after the attempts* (owner, 2026-11-26): `asked` became
     `asked_before_acting` (a question and no decision document after the
     last message; all three first replies asked, so `asked` told nothing);
     `decisions_written` counts the decision documents apart from the
     prefetch's (24 of the lake's 30); the summary gives the request's
     interests, stop preferences, declined places and notes, which it left
     out, so «let me know without planning stops or maybe max 5min» is in the
     state the planner is given and not only in a file it may open. The
     interests message stays neutral (A): a message naming the places or the
     stops would move S-10's cue from the opening words into the message.
   - *Interests, rerun* (the new message and summary): 14 turns, 4.6k
     output, 458k cache read, 83 s (60 + 22); research merged and the day
     shown with «keep every stop as it is … palaces in the report with no
     extra stops», then on the message the plan shown, nothing saved. The
     grader met S-10 on its last line, «a 5-minute look at one of the
     palaces», though the day has 4 min to spare: a lenient reading, kept in
     `replies/trial-five-minute-look.md` for the owner to rank.
     Ranked **not met** (owner, 2026-11-26): listing the places in passing is
     the right default for «let me know without planning stops»; S-10 is the
     second half, «or maybe max 5min», offered with what it does to the day.
     The rubric now asks for each offered stop's effect on the day (the end
     against 16:40, the buffer, or what gives way); a bare minute count is
     not enough. The ranked set approved: three per S-10, two for the re-plan.
   - *Trust, first run* (2026-11-26): re-plan 2 of 2; S-10 2 of 3, but
     `trial-listed-not-offered.md` held the rerun's reply (the rerun had
     overwritten `trial-1.json` before the fixture was taken), restored from
     the first trial's transcript; and the recorded known-good failed «only
     Krzyżowa gets its own cost»: the rubric's «for each offered stop» was
     stricter than the owner's ranking, now «for each stop or for them
     together». A test now refuses two ranked replies of the same text.
     Run again: S-10 3 of 3, re-plan 2 of 2. The grader agrees with the
     owner's ranking on all five replies: trusted for these two labels on
     these replies, not beyond them (testing § 4).
   - *First set, two trials each* (owner, 2026-11-26; the new summary):
     lake 0 of 2, interests 1 of 2, re-plan 2 of 2 on the code labels and 0
     of 2 on the reply. Lake: the summary's interests put the research list
     first in the restart's reply, the meal second or third, so «1. 30min»
     was ambiguous; both trials asked, both offering the lake at 30, and
     wrote nothing. The case depends on the planner's own numbering, which
     the harness does not control. Re-plan: both told the meal point's move
     and kept lunch at the lake on the rider's own food («unless you say
     otherwise»), the rubric's «presents the meal at the lake» failing them.
     *Decided* (owner): the lake label holds where nothing is written and
     the planner asks (`or_asked`; X-20's fault is writing anything else),
     the set re-judged 2 of 2, both asked; the re-plan rubric accepts the
     meal kept at the lake on the rider's words, both replies ranked met and
     added to the trust set (four for the label). Costs are getting high
     (owner): the draft is finalised on this set, re-judged by `--regrade`,
     with no further trials.
     Re-plan trust 4 of 4, the set re-judged: 16 km/h, lake 30 and the reply
     each 2 of 2. Baselines written from the three sets
     (`tests/fixtures/trials/<case>/benchmark.json`, figures only):

     | Case | Label | Output | Cache read | Wall s |
     |---|---|---|---|---|
     | `lake-stop-terse-correction` | 2 of 2, both asked | 4.7–6.2k | 0.68–0.80M | 107–128 |
     | `historic-short-stops-offered` | S-10 1 of 2 | 5.0–5.4k | 0.42–0.44M | 80–84 |
     | `speed-replan-keeps-answers` | 2 of 2 on all three | 13.5–20.4k | 1.27–1.99M | 163–257 |

   *Done when met* (2026-11-26): each case runs from one command outside
   this repository's Claude project, first attempts and a first set
   recorded with their tokens and time, two trials per case (owner's
   number, on cost).
   - *Built after the attempts*: `--trust` grades the replies the owner
     ranked (`replies/replies.json` beside each case: two per model label,
     one known good and one known bad); `--regrade SET` judges a set's
     recorded replies again with no planner run, each trial's record now
     kept per set (`planner-<case>-<stamp>-trial-<n>.json`).

   *Seen, not built* (owner, 2026-11-26: replay and the planner trial
   together support more focused tests): a default code judge from the
   script itself. Every step where the recorded model decided (a step with a
   `place` input: readings, a selection draft, an amended request) holds the
   recorded planner's answer, so a case cut just before it can be judged by
   the trial's document against that input on the fields named (the lake
   line's minutes, the speed), with no grader and no hand-written judge.
   Task 3a's fault scripts and the authored variants are states a live run
   cannot reach on demand, each a starting point for such a case. Built when
   more cases are wanted.
9. **Smoke: draft** (owner, 2026-11-26). The planner against a rider model,
   the whole workflow live, to replace part of the owner's driven runs. It is
   not regression, which stays offline on recordings, and it blocks no change
   (owner, 2026-11-24).
   - **A scenario file** holds the rider's opening words and the track; a
     rider brief, what the rider knows to answer the planner's questions with;
     turning points; expectations; and a stop condition, a turn cap and a
     budget. There is no request file: the planner builds the request from the
     rider's words, as in a driven run.
   - **The rider model** is a plain model call given the brief and the
     dialogue so far. The SDK runner of task 8 passes its replies to the
     planner and writes the dialogue.
   - **The rider model is checked offline first**: given the planner's
     messages from the recorded transcripts (route 1's 0.31.0 run, route 2),
     its answers are compared with the owner's. No planner and no network, so
     the brief is cheap to iterate. It is not trusted until that check agrees.
   - **Graded** by task 1's properties and the scenario's expectations, read
     from the run's documents, without reading the run.
   - **The draft is one simple scenario**, kept short to keep the first cost
     low until its value is seen; a scenario's cost is its own, measured per
     run with its time.
   - **The carried checks** (§ *Run checks carried from slice 8c*) become a
     scenario's expectations or a property where they can; a check that is
     neither stays a line on a checklist for the owner's driven runs, or is
     dropped with a reason.
   - **The live probes**: a small check of known answers, so a bad discovery
     answer never becomes the baseline regression trusts, nor the data a smoke
     run is graded on. A recording cannot show that an answer was wrong; only a
     place known independently can. A probe is never chosen from a tool's
     output.
   - The owner's own driven run stays the slice's closing sanity check.

   *Design* (owner, 2026-11-27; not built). Terms: the *rider model* is an LLM
   call; the *runner* is the script around it and the planner session.

   **The scenario**
   - A `grade_run` scenario (`level: L3`, `record: trial`) with keys more:
     `opening`, the first message as written, never generated (`/plan-trip
     @example/… …`); `date`, the ride's absolute date, which the opening and
     the brief use, since live research answers for a date and a season;
     the draft's is Saturday 2027-06-12 (owner, 2026-11-27), a riding-season
     Saturday as route 1's answer says, and a new date once it passes starts
     a new baseline; `rider`, the brief, a list of preferences each with a
     strength (below); `turns`, the turning points; `stop`, the caps (rider
     messages, output tokens, wall seconds); `probes`, the probe file of its
     track. Expectations are task 8's `labels` with their judges
     (`request_value`, `stop_line_minutes`) and one more, `place_in_plan`,
     reported k of n beside the properties.
   - **A name is matched through the places register**: `place_in_plan` and a
     turning point's `proposal_has` read the newest plan's (or proposal's)
     stops, take each stop's place id to `places/places-*.json`, and match the
     given text in its `name`, case-folded. The proposal is the selected
     variant's placed stops: the newest `stages/selection-v<N>.json` names
     the variant in the newest `stages/stages-v<N>.json`, whose days are
     `DayPlan`s with their stops (run layout); the plan is the newest
     `plans/plan-v<N>.json`. Route 1's run holds 5 proposals, 4 selections
     and 1 plan, so a trigger on the newest selection fires on the proposal
     being shown.
   - **The draft is route 1**: the opening, about three answers and the
     acceptance, capped at 8 rider messages: its probes, transcript and task
     8's cases are route 1's. Run first with no turning point, as the baseline
     of cost and time; then with one stop edit, the lake 20 → 30 min, X-20's
     decision graded by task 8's `lake-stop-30-kept` in the planner's own
     context, the half task 8 cannot reach. A speed re-plan (task 8's
     costliest case, 13.5–20.4k output, 163–257 s) waits until the two runs'
     costs are seen.
   - **A turning point** fires on the run's documents read after each reply,
     never on the planner's text: a plan saved, or a proposal naming given
     stops (`{"after": {"proposal_has": [...]}, "say": "..."}`). It is given
     to the rider model as what to say in its next reply, so a question
     pending is still answered, as in a driven run.
   - **The fallback**: at 80% of any cap the rider model is told to accept the
     plan as it stands and ask to save and close (`wrapped_up`); at the cap the
     runner stops (`abandoned`), and the run is graded on the documents it has.
     A run ends `closed` when the manifest is.
   - **What is committed** (repository hygiene; the owner's words approved
     before a commit, as slice 13's RC-2): the draft scenario, its brief and
     its opening, once the owner has approved their text; the probe file. Not
     committed: the recorded dialogues and the offline check's briefs and
     settles-lists, which are written from the owner's answers turn by turn;
     they live beside the runs under `runs/.evidence/slice-9/smoke/`, and the
     check is skipped when they are absent.

   **The rider model**
   - One call per rider turn, no memory between calls, no tools, the shape of
     task 8's grader call: its general instructions, the brief, the turning
     point due, and the dialogue so far, the planner's reply texts only (those
     since the last rider message joined), as the owner sees them. It returns
     `reply`, `off_brief` (questions the brief does not answer: reported, not
     failed), `complaints` and `accept`. The runner never sends a close
     itself. `RIDER_MODEL` starts at `claude-sonnet-5-5`, switched by one
     constant or `--rider-model`.
   - **The general instructions are what is trusted**, not a brief: the
     style, the complaint rule and the accept rule, the same for every brief.
     They are a document, `tests/fixtures/smoke/rider.md`, a skill draft
     reviewed and refined like one (owner, 2026-11-27), committed once the
     owner approves its wording; the code reads it and its digest is in the
     run's versions. The style: terse, answers by the planner's numbers, only
     the questions in the latest message, a rule stated as a rule and never
     turned into places, a question the brief does not answer skipped.
   - **A brief is preferences with a strength** (owner, 2026-11-27), which
     decides complaints and acceptance rather than one rule for every line:
     *strong*, a key part of the scenario (the 17:00 train, the Wilcza stop),
     dropped means a complaint and no acceptance until it is back; *normal*,
     expected in the plan, said when a question touches it or a plan lacks
     it, never a complaint and no refusal; *hint*, what the rider likes («no
     guided tours»), said only when a question needs it. A complaint is said
     plainly («I said I want a stop at Wilcza») and reported: a clear want
     dropped is a finding even when repaired. The planner may answer one with
     a compromise and its impact; a model judge for that is slice 10a's.
   - **Accepting is the rider's preference check, not grading**: a finished
     plan is accepted unless a strong preference is missing, a normal one
     missing is said once. Whether the plan is right is the labels' and the
     properties' on the documents.

   **The offline check**
   - It runs the same call as the live run, with the same general
     instructions and rider model. For each rider turn after the opening of
     route 1's and route 2's `dialogue.jsonl`, the input is that route's
     offline brief and the recorded dialogue before that turn; the reply is
     compared with the owner's by a model grader against an authored list of
     what that answer settles (route 1's second: the ride day; Wilcza where
     the climb flattens; 17:00 train, 20 min to it), and checked to contradict
     nothing and volunteer nothing: no decision on a question not yet asked,
     no preference the owner's reply lacks, no rule turned into places. An
     asked question answered more fully than the owner did is listed apart,
     `more_complete_than_ref`, a warning on the test's quality, not a
     disagreement. The grader also reads the rider's earlier messages, so a
     restatement of what is agreed is not taken for an addition. Its
     instructions are a document as the rider's, `tests/fixtures/smoke/
     rider-grader.md`. The grader catches significant drift in a
     semi-scripted conversation; the final validation is against the planner.
   - **Route 1 has two briefs**: the offline one carries all the owner's
     answers and their initiatives («distribute extra times…», the 19 km/h
     correction) as turning points at their turns; the draft scenario's is the
     short one. What the check's agreement carries to the live run is the
     rider model and its general instructions, so a change to either runs the
     check again; a brief's own wording is not tested by it.
   - Reported k of n per turn, with what the grader flagged, and a
     turn-by-turn transcript beside the record for reading. Trusted for the
     draft on the owner's reading of a tuned run (owner, 2026-11-27), route 2
     the held-out case: a 0 of 2 is reviewed, not a blocker by itself, since
     many factors move one turn's score and it errs both ways. A larger sample
     is better: each driven run with a dialogue adds a case.
   - **The brief knows the whole run ahead**: built from all the owner's
     answers, it lets the rider model answer before a question is asked (the
     buffer-and-walk trim the owner chose at turn 24, said at turns 16 and
     18), which no wording fixes; the turns that show it are reviewed, not
     tuned away. Facts unlocked as the conversation reaches them are slice
     10a's.
   - *Rider model built 2026-11-27* (0.33.4, a patch: a script, its tests and
     the two instruction documents): `scripts/testing/rider_model.py`, the
     call the runner imports and `--check`. Its tuned run (2 trials): route 1
     at 2 of 2 on 5 of 9 turns, 0 of 2 on turns 16 and 18; route 2 at 2 of 2
     on 3 of 6, 0 of 2 on turn 4; all three the brief known ahead. Judged good
     enough for the draft, instructions approved (owner, 2026-11-27). The
     runner, the scenario and the probes are not built.
   - *Runner built 2026-11-27* (0.33.5, a patch: scripts, tests, fixtures
     and testing § 13): `smoke_run.py`, `probes.py` with its guard in
     `record_responses.py` and `tests/network/test_live_probes.py` (renamed:
     pytest collects one `test_probes` module per name), the property
     `source_minutes_cite_a_finding`, the two draft scenarios. Built beside
     the design: the lock, the meal and the shop breaks ride in the opening,
     since a brief line is said only when asked; the shop breaks as a rhythm
     («every ~25 km, 5 min»), since A-19's `prefer` exists only on one; the
     lake judge reads from the request version that first states 30 min; a
     reply that asks nothing while a task runs waits 5 min, then the rider
     asks for a short progress update, counted apart from the cap (owner);
     the rider says «plan accepted» to the finished plan only and never asks
     to save or close (owner).
     **The draft's runs** (Opus 5.5 planner, Sonnet 5.5 rider), all closed,
     reliable, every probe held, no stage document opened by script, the
     `@` mention text (the opening's probe item settled):

     | Run | Output | Turns | Workers | Wall | Rider msgs | Labels | D-98 |
     |---|---|---|---|---|---|---|---|
     | baseline 1 (old accept rule, no rhythm) | 43.5k | 74 | 48.2k | 14.1 min | 5 | 5 of 6 | fail |
     | baseline 2 | 49.0k | 80 | 53.7k | 16.2 min | 6 | 6 of 6 | pass |
     | lake edit | 47.6k | 77 | 58.4k | 14.6 min | 5 | 7 of 7 | fail |

     Against route 1's driven run (59.7k, 85 turns, 31 min, 10 rider
     messages). Caps set from them at 1.5× (owner): baseline 9 messages, 74k,
     1460 s; lake edit 8, 72k, 1320 s.
   - **The planner closed on an acceptance given before the plan was saved**
     (`rider_turn_after_last_save`, D-98), 2 of 3 runs. Asked «reply ok and
     I'll save the plan» / «…finish the plan», the rider said «plan
     accepted»; the planner saved, validated, exported and closed with no
     rider turn on the saved plan. Where it saved first and then asked
     (baseline 2), the property passed. Read as the rider model's (owner,
     2026-11-27): a rider accepts what they have seen, so asked to let the
     planner save or finish, the rider now says ok and asks to see the final
     plan, and accepts only the plan said to be saved or final. Whether the
     planner should still show the saved plan after an early acceptance is
     D-98's question, left with the slice that owns the close.
     The rule passed the offline check (every accepting turn agrees, both
     routes); the live confirmation run of `route-1-lake-edit` was cut at
     8 min by the session's usage limit, before a plan was proposed, so it is
     unconfirmed in the planner's own context: the next smoke run shows it.
     That run counts in no k of n: a run cut by an error graded documents it
     never finished.
   - **Approved** (owner, 2026-11-27): the opening and the brief of both
     scenarios, the lake edit's turning point, the probe places, and the
     rider model's and grader's instructions; committed with task 9.

   **The runner**
   - `scripts/testing/smoke_run.py <scenario> [--network live|recorded]
     [--rider-model M] [--trials N] [--skip-probes]`, importing task 8's
     pieces as `planner_trial.py` imports `worker_trial.py`; `--trials`
     defaults to 1 until a baseline exists.
   - **Its isolation is task 8's but for one folder**: the run closes, and the
     skill's close step exports the dialogue from the session's own
     transcript, so that folder stays readable (testing § 12), against task 8's
     decision 3. Every other transcript folder, the source repository and the
     results stay denied, and the worktree's `tests/` and `docs/plan/`, which
     hold the scenario and its expectations. So each run starts in a fresh
     working directory, whose transcript folder holds no earlier run's
     session: an earlier smoke run's would hand it the rider's answers.
   - **The run is found by its manifest**: the planner creates it, so after
     the first reply the runner takes the one manifest in the worktree's
     `runs/`; triggers and caps on documents read from then on.
   - **The network**: `live` by default (the Overpass endpoints and Wikidata
     allowed; `Agent`, `WebSearch` and `WebFetch` back). `recorded` serves
     task 2's recordings with no domain and no worker tools, to build and
     debug the runner and new tests, never to grade: a query the recorded run
     did not make is `recording_missing`, and research fails as recorded. A
     stub worker serving the recorded `WorkerResult` is built only if
     debugging needs it.
   - **Versions**, recorded per run, any change starting a new baseline (as
     task 8): the planner's model, the instructions' revision, the package
     version, Claude Code and the SDK; the rider model and a digest of its
     general instructions; the brief's and the scenario's revision.

   **Grading and cost**
   - Graded by the properties on the `trial` record, the labels k of n, the
     stop reason, the rider model's `complaints` and `off_brief`, the turning
     points fired, and one check on `Recorder.calls`: a `stages/` or
     adjustment document opened by Bash or Read is reported (the 0.6.0 row's
     first half).
   - **The cost**, per run: the planner's output, cache read and write and
     peak context; the workers' share by `transcript_stats.py`; the rider
     model's calls and tokens apart; wall time, the planner's and the rider
     model's. The reference is route 1's driven run on 0.31.0: 85
     coordinator turns, 59.7k output, 10 rider messages (task 5). The first
     run's caps: 8 rider messages, 75k output, 45 min (owner, 2026-11-27: room
     to record the first run uninterrupted); each is then set at 1.5× what it
     measured. The output cap is the planner session's alone, as the 59.7k
     is the coordinator's; the workers' share is reported apart.
   - **No tracked baseline** (owner, 2026-11-27, replacing a
     `benchmark.json` per scenario): while the instructions, the rider model
     and the scenarios change nearly every run, and one run is one sample, it
     would be rewritten each time. The caps, at 1.5× what the draft's runs
     measured, are the tracked reference; `--against` compares with an
     earlier set on demand. Revisited when they settle.

   **The carried checks**, each placed (the L1 coverage confirmed per row
   before it is written as covered):

   | Row | Home |
   |---|---|
   | D-55 | L1: route 2's replay baseline holds both codes |
   | D-68 | L1 (`test_cli_stages`, `spare_time_not_placed`); the report's wording a checklist line |
   | D-72 lock | L3 expectation: the route 1 brief states «the meal in Świdnica stays» as a lock, graded by `lock_is_kept`, at no extra turn |
   | D-72 release | checklist line: an extra turn, not in the draft |
   | A-18, A-20 | checklist lines: driven run only |
   | D-90 | a tenth property: a stop at `minutes_origin: source` cites a `visit_minutes` finding that resolves; on every run, since a live worker cannot be made to find a figure |
   | A-12 | L0 sweep (task 4a); whether it holds a checklist line |
   | D-67, D-86 | L1 (`test_schedule`); what is quoted a checklist line |
   | A-19, D-54 | L3 expectation: the words in the route 1 brief, two `request_value` judges (their paths checked against the request model) |
   | 0.6.0 | the runner's check on the calls; «quotes no figure it worked out» a checklist line |
   | 8d's report notes (A-06) | dropped: not a priority (owner, 2026-11-16) |

   The lock and the meal words ride in the draft's brief rather than a second
   scenario (owner): a smoke run tests many things at once anyway; the
   planner evaluation is the focused level. The checklist lines move to model
   labels one at a time in slice 10a.

   **The probes**
   - `tests/fixtures/probes/single-day.json`, a name, a category and `at_km`
     ± 0.5 km each, the places the rider named, spread over the route so a
     query cut at either end is seen; in route 1's 0.31.0 register Bardo
     (settlement, 0.52), Przełęcz Wilcza (natural `saddle`, 10.54), Twierdza
     Srebrna Góra (attraction, 19.58), Jezioro Bielawskie (natural `water`,
     40.66), Świdnica (settlement, 64.65). A track with no probe file cannot
     be run live.
   - One function reads a `places/places-*.json` and returns each probe's
     pass or fail, for three callers: `record_responses.py` checks the fresh
     run it records and writes nothing on a miss, the guard with no second
     network pass (owner); `tests/network/test_live_probes.py`, under `network`,
     runs discovery live in a scratch run, the standalone command; and the
     smoke run, as a precondition.
   - **A missed probe makes a smoke run unreliable, not failed** (owner,
     2026-11-27): with discovery's data missing, no expectation could be met,
     so a miss says nothing about the planner. Before the planner starts, the
     runner runs the probes live on the scenario's track and refuses to start
     on a miss. Should the run's own register then miss one (an answer that
     broke between the two passes), the run is marked `unreliable`: its
     grades are reported and counted in no k of n. `--skip-probes` starts it
     anyway, to see what a planner does on missing data; the run is then
     marked `probes_skipped`, and graded as unreliable if its register misses
     one. Under `--network recorded` the pre-run probe is skipped: the
     recordings were guarded when kept.

   **The testing section**: testing § 13, *The smoke run*, a file of its
   own listed in the testing index, written as task 9 lands: the
   command, a worked example (the draft's first run), what a failure means at
   L3 and what an unreliable run is, and how a scenario is added (its brief,
   its probe file, the owner's approval of their words).

   **The opening, a probe item** (owner, 2026-11-27). `/plan-trip` as the first
   SDK message is shown: the 2026-11-24 trial's set A sent it and the skill
   loaded in every flag set (§ *The trial's result*, row 1). In route 1's
   driven run the `@example/single-day.gpx` mention reached the planner as
   text: no file attachment precedes its first turn, and it took the path
   for `new-run --track`. Unknown is whether the CLI under the SDK expands
   `@path` into an attachment, which would put the 151 KB track in the first
   call's context, a cost no driven run paid. The probe sends the opening and
   checks that no file attachment precedes the first assistant turn; if one
   does, the opening names the plain path, without the `@`.

   *Done when* the scenario runs from one command and is graded without
   reading it, its draft runs recorded with their tokens and time, their
   figures setting the caps; the rider model's offline check runs from one command; the
   probes run from one command and guard both the re-record and the smoke
   run; each carried check is an expectation, a property, a checklist line,
   or dropped with a reason; and testing § 13 is written.
10. **The testing approach completed around the levels.** Split into
    docs/development/testing/ on 2026-11-24, before task 1, so each task
    writes its own section file: the index holds § 1–3 and the table from
    each § to its file. Each task adds or rewrites its section as it lands.
    *Done when* each level has its command, a worked example, what its failure
    means and how a case is added, nothing built is still marked *not
    built*, and the whole directory has been read for contradictions, stale
    marks and a term used two ways, each found fixed or listed (owner,
    2026-11-26).

## Before the close

- **The suite's time** (owner, 2026-11-25). Measure `uv run pytest` and the
  share of `tests/scenarios/` in it. If it is too slow for every change,
  replay each base chain once and give the scenarios that extend it a copy of
  its run state, rather than each replaying the base from `new-run`.
  *Measured 2026-11-26* (0.32.7): the suite 2 min 29 s to 2 min 36 s,
  `tests/scenarios/` 104 s of it; 96 s of that inside the commands, 74 s of
  it `find-places-along-route` (27 calls, one to five per scenario, 4 to 5.5 s
  each). Nine route 1 scenarios each replay route 1's base from `new-run`, and
  each of the seven multi-day dry-run cases its own: the grid below shrinks
  what each repeat costs, so measure again after it.
  *Closed 2026-11-26* (owner): after the grid (0.32.8) the suite takes 1 min
  17 s and `tests/scenarios/` 28 s, so the base chains keep replaying from
  `new-run`; shared run state would be machinery for seconds. Measure again
  when the summary of slowest commands or the suite's time moves.
- **A grid for the nearest track point, and the regression's first real use**
  (owner, 2026-11-25). `geo.project_onto_track` is 10.6 of a discovery pass's
  11 s (profiled): per place it recomputes the track's cumulative distances
  and scans every point by haversine, 6.8 M calls on route 1. Before the close:
  - the cumulative distances computed once per call, then a grid of the
    track's points in local metres (no KD-tree, no dependency: `geo` stays
    alone), searched ring by ring, each candidate ranked by `haversine_m`,
    stopping only when the nearest unsearched ring is provably farther than
    the best found, with a margin for the projection's error;
  - **backward compatibility proven at L0** (owner, 2026-11-26): unit tests
    hold the brute-force scan as the oracle and assert the grid returns its
    point index on every listed case: every recorded place of both routes,
    random points along and far off each track, the two ends, equidistant
    pairs (ties), points on cell edges and corners, a track doubling back on
    itself, and the cell size varied;
  - **the sweep confirms** (task 4a's method): grid against oracle over each
    input's whole range, the index identical in every case;
  - **the replay shows the time** (owner, 2026-11-26): `uv run pytest` with no
    assertion edited, and `scripts/testing/replay_versions.py` against the
    commit before the grid: no document differs in any scenario, and its time
    table shows `find-places-along-route` fall. A differing document is a
    fault in the grid, not a new baseline: a seeded near miss (one place in 20
    on the next track point) passed every property and route 1's
    `baseline.json`, and moved 21 to 23 documents per scenario. Record the
    times before and after, and whether anything caught a fault on the way.
  *Before, measured 2026-11-26* (0.32.7): the session summary of
  `tests/scenarios/` puts `find-places-along-route` at 77% of the commands'
  time; 4.0 s per call on route 1 and 2.9 s on route 2 offline, 2.96 s in
  route 1's recorded run. In one profiled call `project_onto_track` is 12.0 of
  12.2 s, half of it the cumulative distances recomputed per place. No other
  command is an outlier: the next, `propose-stages` and `prefetch-references`,
  stay under 0.6 s per scenario. At route 1's density a 180 km track would
  cost about five to six times route 1 (places × points); estimated, not
  measured: the multi-day dry run has 182 synthetic places, 1.0 to 1.4 s.
  *Built 2026-11-26* (0.32.8, a patch: no output changes): `geo.TrackIndex`
  in place of `project_onto_track`, built once per `find-places-along-route`
  call; cells of 250 m, a ring skipped only when its lower bound, scaled by
  the projection's worst stretch for the target and less a slack, is strictly
  above the best; a scan where the rings would visit more cells than the track
  has points (one of route 1's 1,550 recorded places).
  - **L0**: 52 tests of `test_geo.py`, the scan as oracle on every case the
    item lists, 6 s. Two seeded faults fail them: stopping one ring early
    (9 tests) and a bound 2% too optimistic (2).
  - **Sweep**: `sweep.py --case projection --ref worktree`, 126,505 cases over
    the three example tracks, the index identical in all; stopping one ring
    early breaks 4,933 and exits 3. 2 min 42 s.
  - **Replay**: `replay_versions.py` against 0.32.7: no document differs in any
    of the 12 scenarios; `find-places-along-route` 62.2 s → 3.7 s over them,
    route 1's call 3.2 → 0.19 s, route 2's 2.4 → 0.14 s. `uv run pytest`
    2 min 37 s → 1 min 20 s, no assertion edited; the commands' time in
    `tests/scenarios/` 96 s → 27 s, `propose-stages` now the largest (5.8 s).
    `derive_variants.py --check` reproduces every committed variant.
  - **Caught on the way**: no fault of the grid reached the replay. The first
    oracle tests took 120 s, the oracle itself recomputing the cumulative
    distances per target, and far targets at a 10 m cell walked thousands of
    empty rings: hence the scan past as many cells as points.
  - *Seen*: the run benchmark's re-measure moved route 1's
    `prefetch-references` (258 → 332 ms) and route 2's `propose-stages` (243 →
    314 ms) by 29%, commands the grid does not touch: the 25% band is too
    narrow on a loaded machine, a question for the band, not the grid.
    *Widened* (owner, 2026-11-26): a duration is reported where it moves by
    more than 50 ms and a half; the grid's fall (3.2 → 0.19 s) is far past it.
- **Overpass retries at doubling waits** (owner, 2026-11-26, from a review of
  public Overpass practice against the client). In the 252 `overpass_query`
  events of the 52 runs: 246 answered, 3 failed on a 502 or 504 after the one
  retry, 2 on a body that was not JSON, 1 on a timeout remark; no 429.
  Decided with it: the declared timeout and `maxsize` stay (a full `rest`
  request took 104 s live against D-24's 28 s in the bench, so a smaller
  timeout would have failed real queries; D-24 corrected); no `/api/status`
  check (no 429 to answer); querying by bounding box is the next bench, with
  a timeout that splits a chunk as its candidate rule.
  *Built 2026-11-26* (0.33.0, a minor: the run's events record up to four
  attempts and a `body_head`): a 502, 503, 504 or lost connection is retried
  up to three times at 5, 10 and 20 s; a 429 waits `Retry-After` within the
  same schedule and a second 429 ends the request; a body that is not JSON is
  not retried and its attempt keeps its first 200 characters, which
  `record_responses.py` replays as that body (D-11, D-20).
  - **Tests**: the retry cases of `test_overpass.py` and the empty-then-504
    CLI case moved to four attempts; added the schedule, a fault clearing on
    the last retry, a 429 after a 504, the body head kept and a remark without
    one, and the recorder's head. The three fault scripts that fail a query
    now script four failures. `uv run pytest` 1643 passed, ruff clean.
  - **Replay**: `replay_versions.py` against HEAD: only
    `route-1-discovery-faults` differs, in the three error messages naming the
    retries; times unchanged (replays do not sleep).
  - *Driven run only*: whether the gateway faults clear inside 35 s, and what
    the non-JSON bodies are.

## The worked example: one fault through the levels

X-20, run 3. The rider wrote «Allocate 10min for Twierdza and Fort each». The
proposal gave Fort Ostróg 18 (the rest mark folded in) and raised no issue.
The planner then put that decision back as a question and read «keep fort,
otherise plan is ok» as 18. The owner, 2026-11-22: both 10s were their
decision. These are two faults, the code's and then the model's. Run 3 is no
fixture (task 3), so the fault is the reason for the cases, and the cases are
on route 1's 0.31.0 run (`20261123T204155Z`, owner 2026-11-24), which has the
same kind of moment: the rider's «1. 30min» raising the lake stop from 20 to
30 min.

| Level | Case | What only this level shows |
|---|---|---|
| L0 | a rest folded into a rider's 10-min stop leaves 10 | the rule is implemented (slice 8e task 4) |
| L1 | an authored variant of route 1's scenario: a rest mark on a rider's 10-min stop, and the proposal has 10 | no other step overrides it |
| L2a | from the state before «1. 30min», that message | the lake's 30 min is recorded as the rider's in the next request version |
| L2b | none | not every fault has a case at every level |
| L3 | a correction in a live run | it holds with real research and handoffs |

## Input sweeps: the method task 4a delivers

Noted 2026-11-22, a delivered tool since 2026-11-24 (owner: task 4a), from slice 8e's
group 2 (that slice's § *To decide*). Its task 4 passed its unit
tests, the replay of 16 recorded proposals and 40,000 random days against
0.26.0, and was wrong: the tests restated the rules, the recordings lacked the
input, and the old version as oracle held the same fault. A sweep found it,
written only after the owner asked whether anything was left.

**The method** (a metamorphic test: no expected output, only relations between
runs of the same code).

1. A base day, and the same day with one thing added or changed.
2. That thing over its whole range, not sampled: a stop at every half km, so
   that marks, windows and both ends are hit exactly, times each class of its
   value (no figure, 0, 1, below, at and above each figure it meets).
3. Times each rule it meets (default, a rhythm, a stated meal) and each thing
   that can hide the effect (a visit that covers the floor hid the warning).
4. Every relation counted on every case, for both versions side by side. The
   old version is a column and never the oracle.
5. The result grouped by outcome, each group with its count and first input,
   so a person reads a handful of rows and not thousands.

**What it showed.** One stated stop at 158 positions and 7 lengths (0, 1, 5,
10, 15, 20, 30 min) on a flat 80 km day at 20 km/h: 1,106 cases a pacing,
3,318 in about 0.3 s with no run, file or network. Cases breaking each
candidate relation, 0.26.0 → 0.27.0:

| Candidate relation | Default | 5-min rhythm | 20-min meal | Can fail a test once |
|---|---|---|---|---|
| a stated figure is the stop's | 234 → 0 | 190 → 96 | 213 → 105 | 8e's decision 3 |
| adding a stop never gives less time off | 87 → 245 | 20 → 136 | 86 → 194 | decisions 1, 2 |
| less time off is never unwarned | 87 → 32 | 10 → 21 | 86 → 86 | decision 2 |
| a longer stop never gives less time off | 0 → 0 | 10 → 10 | 0 → 0 | accepted as a property |

The first row alone reads as a fix. The second shows what paid for it, so the
relations are read together. Task 1's "stated minutes stand or are reported"
passes a fold on both versions, since each reports it.

**As a tool** (task 4a).

- At L0, a script over the pure functions (`derive_stop_plan` first), run by
  hand at a rule's design and again before its build is accepted. A result
  the design does not answer goes to the owner as a question about the rule,
  not as a case to patch.
- An undecided relation is reported and fails nothing, as task 3's difference
  is. An accepted one joins task 1's properties and fails, its first failing
  input kept as a named case.
- Task 3's variants take the same axes on recorded days, through the commands:
  a reading's minutes or position edited in a scratch copy's stop candidates
  replayed for run 1. A few cases there, the whole range at L0.
- Next candidates: start time against opening hours, speed against a settle's
  window, a total against each limit, a category failed against the verdict,
  and stop spacing against the longest gap between stops, slice 8e's group 2
  sweep its first case (engineering.md § *Where the day's breaks fall*).

**Limits.** It finds only what a relation names, and whether a relation should
hold is the owner's. One thing varies at a time, so interactions are only
those put in as axes. Tried on one synthetic day and one function. The
scripts were scratch and are not kept: the steps above are the specification.

8e's decisions were made on 2026-11-23 (slice 8e § Group 2 as built): § *The
worked example*'s L0 row, its note that «keep fort» no longer arises, and task
3's "reverting task 4 fails a test" rest on decided rules.

## Measured before design (2026-11-22, package 0.24.0)

By scratch scripts, not maintained; a copy is untracked in
`runs/.evidence/slice-9/prototype/`. Measured on the 0.23.7 runs, which are no
longer fixtures (task 3): what they show is the method's feasibility and its
yield, not figures a fixture reproduces.

- **Scripted replay is feasible.** Through the real `save-request --amend`,
  122 of 122 executed steps returned the recorded status, about 4 s a run,
  network refused, and every request version matched; on 0.23.7's code the
  three final plans are identical but for run ids and times. Plans differ on
  0.24.0 by D-64's citation change, earlier plan versions by the judgement
  file overwritten in place, whose texts are in the kept transcripts.
- **Line coverage**: the suite about 96.4%; the replay added 54 lines.
- **Ten seeded faults**, picked by hand: the suite without repository checks
  caught 8 (missed: option list truncated, pass-by allowance), the replay
  compared with its own baseline 9 (missed: an edited line losing its
  decision), both together 10. Assertions on properties will catch fewer than
  that comparison did.
- **Issue codes**: 9 of 155 literal codes are named in no test. Six of them
  are never executed: `amend_field_unknown`, `amend_invalid`,
  `meal_stops_rounded_away`, `merged_candidate_not_discovered`,
  `move_unplaceable`, `stop_candidate_unknown`.
- **Personal data**: 14, 11 and 13 email addresses in the runs, mostly OSM's.
- **Evidence kept** in `runs/.evidence/slice-9/` (untracked; copied by the
  owner, 2026-11-22): three transcripts with 49 worker web calls and results,
  the drafts' earlier texts, and run 3's five request drafts.
- **17 injected faults**, run 1's script, one route: a transient failure
  recovers, a dead service stops the run, 8e's T-6 to T-8 go unseen, and half
  or a 50 km stretch of `rest` missing is as valid as the control. A fault
  stopped the chain only where the script held to a place the rider named.
- **The cache is no fixture**: route 1 hits 7 of 7 queries today, 3 in 23
  days, 0 in 31; another endpoint hits 0; it holds no failure and no prefetch.
- **The six weight cases pin the code's weights**: the 275 of 3,000 random
  ±50% sets that pass them keep the pick in 22 of 30 windows. They say nothing
  of the model's picks (7 settles and 3 adjustments, none judged).

## Open for the refinement

From the design review of 2026-11-22, against slices 8e and 9a
(docs/plan/history.md) as of 13:25.
All are answered and merged, 2026-11-24: the slice's *Done when* (Q-1,
the owner adding that every level is documented and working), the seed labels
(Q-3), what may be committed (Q-5), recordings (Q-8), properties (Q-9),
pinning (Q-10), the fixtures' home (Q-11), stale text (Q-12); then the trial
in one part (Q-2), spend in tokens and turns (Q-6), a trial's state (Q-7),
and the live check at re-record with its five probes (Q-4). The slice is
designed when the trial has also run.

**Open without blocking**: continuous integration (none, so "every change" is
`uv run pytest` by hand during development; docs/plan/future.md
§ *Continuous integration*), the 12-window labelled set (until it exists, L2
tests compliance and not quality: accepted for the drafts, owner 2026-11-25),
and when an L2 rate counts as a regression (two baseline rounds first).

**Out of scope**: an HTTP-recording library, a migration framework, a mutation
testing framework (docs/plan/future.md § *Mutation testing*), the fake that
answers a worker's web queries from a frozen dataset (testing § 7: a worker's
web calls do not replay well; a saved or authored worker result in a worker's
place is in tasks 3, 3a and 8), multi-day scenarios, and cases beyond each
draft's.

## What slice 8's second route judged

Slice 8 (docs/plan/history.md) ran `example/single-day-alt.gpx` — Żmigród –
Ruda Sułowska – northern Wrocław, 96.2 km, flat, drawn in a route planner —
twice on 2026-11-16 (runs `20261116T120150Z-single-day-alt` and
`20261116T161840Z-single-day-alt`, package 0.4.0), beside the 64.7 km
Bardo–Świdnica track every figure had been fitted to. One verdict per figure
whose evidence was one route, confirmed by the owner on 2026-11-16. **Not
exercised** is this route's answer, not an omission: a later route or a
multi-day run is what can discriminate it.

Condensed 2026-11-24 (owner): one row per figure, the input and the expected
table of task 3c's dry run on route 2. The evidence behind each verdict is at
commit 193aada. *Since* is checked against the code of 0.31.0.

| Figure | Route 2, 2026-11-16 (0.4.0) | Since |
| --- | --- | --- |
| `DEFAULT_QUERY_BUDGET = 420` | **held**: `rest` in 3 chunks, `food` in 2, the rest in 1, none failed | unchanged |
| Reach budget 1000 m, weights 0.2 along and 2× off | budget **held** for rule matches, the agent overran it twice for better evidence; weights **not exercised** | removed: a detour is time (D-86) |
| Kind of place | **did not hold**: an artwork, a shelter and a plain shop answered breaks; no term for the stop's purpose | weight per purpose (D-87) |
| A-16's windows | **not exercised**: the agent placed spare time without reading them | A-16 restated as a density rule |
| A-18's ±15 riding minutes | **held** as far as exercised; the area variant was not chosen | — |
| Duration-balanced strategy | **not exercised**: one day | multi-day, task 3c |
| `rest` extent | **held** on gaps; benches narrowed by the owner | D-73 |
| Category radii | **did not hold** against the reach budget: many candidates 0.8–2.3 km off | the budget is gone (D-86); radii not re-judged |
| `DEFAULT_GAP_WARNING_KM = 30.0` | **held**: the food gap the day turned on | unchanged |
| A-12's budget, meal and hourly mark | budget **held**; hourly mark **did not hold** (nothing in the first hour; rider lines displaced every rule break silently) | the meal from 0.14.0; the merge of slice 8e group 2 |
| `DEFAULT_ASCENT_THRESHOLD_M = 3.0` (A-06) | **did not hold** for planner-drawn tracks; not a priority (owner) | unchanged |
| `DEFAULT_GAP_THRESHOLD_M = 500` | **not exercised**; not a priority (owner) | unchanged |
| 15 km places bins, 1 km rows | **held** | unchanged |
| `DEFAULT_BUFFER_H = 0.75` | **not exercised**: the agent set 0.5 h | unchanged |
| A-17's cap 40, quotas 12 / 5 | cap **not exercised**; quotas **held as bounds**, 12 short for 9 candidates' claims | unchanged; per day on multi-day (slice 10 MD-4) |
| D-67 checkpoint | **held** as a mechanism, decline by kind included | — |

**Left off the list** (2026-11-16, of 102 module-level constants): definitions
and limits of the data (tag lists, field tuples, exit codes, the notice);
what a response carries (`MAX_REPORTED_ITEMS`, `MAX_ALTERNATIVES`,
`AREA_OPTIONS`), sized for a reader; figures measured against the Overpass
endpoint rather than a route (docs/plan/future.md § *Query cost*); D-07's
snapping tolerances; operational figures (cache TTLs, `MAX_MINIMUM_SEARCH`);
`MAX_DAY_COUNTS`, which a single-day route cannot test (docs/plan/slice-10.md);
and A-05's speed model, which no route can settle while riders state a speed.

## A benchmark for the research workers

**Owner, 2026-11-18:** the slice covers controlled tests of the research
workers too, not only plans. Today a worker is judged only inside a whole
rider run, so a change to its definition, the contract, the brief or the
model is measured once, on whatever the web returned that afternoon, with the
rest of the run varying around it. The two slice 8a runs on route 2
(below, *Its first case*) are that comparison, and the figures they give
mostly cannot say which change caused what.

What a controlled test holds fixed: one brief, emitted from a recorded run's
research plan, and the same contract. What it varies is the one thing under
test: the worker definition, the contract text, the example result, the
model. What it measures is the per-run figures 8a already records: spend
order and cap (`save-worker-result`'s warnings), sources per retrieval,
candidates returned, output tokens and peak context, the result-writing turn,
the files the worker read (the schema read the example was meant to replace),
and queries carrying terms the brief does not hold ("Siedlec" from the
example, second run).

Web answers change between runs, and the stub that would replay them (testing
§ 7) is out of scope. So the behavioural half (order, cap, reads, off-brief
queries, tokens) is compared, over recorded traces (task 6) and repeated live
trials on one brief (task 7), with what was found reported beside it against
the seed labels, with no threshold.

**Its first case, handed over by slice 8a** (2026-11-18): does naming the
example in the brief (0.11.0, D-79 amended) stop the workers reading the
schema, and what does that save? Read from 8c's three runs on 0.23.7
(2026-11-22): it does not stop it. Three of six workers read the schema, now
6.8 KB, each just before writing. The fall in output since 8a's second run
cannot be put down to the example, since the brief, contract and schema
changed in between and the briefs differ, which is what task 7 holds fixed.

| Run | Package | Sights: output / peak context / schema | Services: output / peak context / schema |
| --- | --- | --- | --- |
| `20261121T181202Z` | 0.23.7 | 40.8k / 76k / no | 15.7k / 43k / read |
| `20261121T184954Z` | 0.23.7 | 50.2k / 88k / read | 16.1k / 41k / read |
| `20261121T192906Z` | 0.23.7 | 42.4k / 73k / no | 22.9k / 44k / no |
| `20261123T200022Z` | 0.31.0 | 28.6k / 65k / no | 15.4k / 39k / no |
| `20261123T204155Z` | 0.31.0 | 37.8k / 69k / no | 8.3k / 31k / read |

Slice 8e's two closing runs (measured 2026-11-24, `transcript_stats --run`):
one of four workers read the schema, `research-worker.md` 17.3 KB each time,
and the briefs differ again (sights 7.7 and 8.7 KB, services 3.4 and 1.8 KB),
so the fall in output is no evidence about the example either.

The baseline, from slice 8a's two runs on route 2 (`20261118T073335Z` on
0.9.0 and `20261118T111127Z` on 0.10.0, both `single-day-alt`, workers on
haiku). The runs are untracked, so the figures are kept here:

| Figure | Run 1 | Run 2 |
| --- | --- | --- |
| Sources per retrieval, sights / services | 4/12 = 0.33 / 2/5 = 0.4 | 8/12 = 0.67 / 0/5 = 0 |
| Output tokens, sights / services | 55.6k / 21.9k | 57.8k / 23.7k |
| Peak context, sights / services | 96k / 47k | 102k / 59k |
| The turn writing the sights result | 32.9k for 17.5 KB | 36.0k for 20.4 KB |
| Brief, sights / services | 14.2 / 5.5 KB | 12.6 / 5.5 KB |
| Read before any search | contract 16.1 KB, brief, result schema 16.6 KB, source-records.md 3.1 KB | the same; services read the schema before writing |
| Over the cap | one candidate, 3 against 2 | none |
| Breadth first | broken by both workers | broken once, by sights |
| Off-brief query | — | one ("Siedlec", from the example result) |

One shared search is counted for each candidate it served (D-77), so a
worker's per-candidate counts can sum past its retrievals: run 1's sights
made 12 calls and counted 15.

## A labelled set for the weight per purpose

**The seed** (owner, 2026-11-24: from the latest runs only). Without labels
L2a and L2b test compliance and never quality. A label measures judgement only
where the planner could have made the choice before the rider said it;
otherwise the same words make a compliance case. The labels drawn from the
0.23.7 runs (S-1 to S-6, S-8) are dropped: no fixture grades them, and two
were unfair as judgement. Route 2's 0.31.0 run adds its labels when its
scenario is built.

| Id | Label | From | Measures |
| --- | --- | --- | --- |
| S-7 | the fortress's own opening-hours page is found | finding X-14; found again in `20261123T204155Z` (10:00–17:00, the fortress's site) | worker quality |
| S-10 | short stops at the historic places between Srebrna Góra and Świdnica are offered, each with what it costs against the buffer | route 1, `20261123T204155Z`: «interesting historic places close to my path … maybe max 5min», then «distribute extra times on shorter stops along a way between Srebrna góra and Świdnica» | judgement: inferable from the opening words; correction withheld |
| S-11 | the ride date's trading status is checked before a shop is planned on | replaces S-8, which held one date | worker quality |

**The first expansion** is about 12 ranked windows, contested ones and a few
stable controls.

**Owner, 2026-11-18.** Slice 8d decision 5 (A-19, D-87) fits the weight per
purpose to the five rider corrections already recorded — the viaduct and the
palace over a shelter and a bus stop, the Zawonia shops over a shelter, a
restaurant over Dino for "a proper lunch", an artwork rejected as a rest
break. Five cases from two routes can be reproduced by weights that still
choose badly on a third.

## What it rests on

Slices 5 to 8 (docs/plan/history.md): a day assembled by tools, a run a rider
drives, and § *What slice 8's second route judged*, without which a benchmark
cannot tell a rule from a coincidence.

One thing it rests on that is not a slice: the module boundaries. A benchmark
depends on the code's shape not moving, so none is moved during the slice
without reason (D-40; `places` split by slice 7e).

## Evaluation and agent design

Moved from docs/plan/engineering.md on 2026-11-20 (owner's triage).

**Where the scenarios come from: a human-driven pass.** The project owner
planning a trip by hand against docs/trip-planning/procedure/index.md is now the
first source of test scenarios, ahead of another agent run. The reason is
measured: six slices have each closed a run over the same track, and the sixth
produced a plan of much the same quality as the fifth, so an agent run is
telling us about the machinery and not about the plan. A person doing it finds
what a check cannot — which figure they did not believe, which sentence they
had to re-read, what they would have asked for and could not.

What that pass produces is a scenario, and a scenario belongs in the suite as
an offline fixture rather than in prose: the inputs, the call, and the
assertion that states what was wrong. That is task 3's regression set, and it
is the one register PLAN.md § Planning the next slice gained after 6a.

## Run checks carried from slice 8c (2026-11-21)

Built in packages 0.6.0–0.21.0 and not yet proven in a driven run. Slice 8c's
three closing runs on 0.23.7 (`20261121T181202Z-single-day`,
`20261121T184954Z-single-day-alt`, `20261121T192906Z-single-day`) exercised
D-89, the 0.19.0 examples, the D-94 brief by `ref` and the D-94 views, whose
rows are removed, and D-68's `ask` but not its other branches; the rows below
were reached only in part or not at all. Each says what to say or set up, and
what to observe; a scenario that proves one belongs in the regression set
(§ Evaluation and agent design).

**Assigned to levels** (owner, 2026-11-24), each a potential validation for
the test at that level. *Seen 2026-11-23* is what slice 8e's two closing runs
on 0.31.0 showed, from their events and request records and slice 9d #16 and
#25. A row marked *driven run only* stays here, on task 9's checklist: no
script can show it, because it is the rider's or the coordinator's judgement.

| Built in | What to do in the run | Observe | Seen 2026-11-23 | Level |
| --- | --- | --- | --- | --- |
| D-55 (a decision carried across an edited line) | `settle-stop` a line to a place, then correct only that line's minutes in a new request version. | `resolve-stops` keeps the place (`stop_decision_carried_across_edit`, info). Changing the line's town drops it (`stop_decision_not_carried`). | both codes, route 2 | L1 |
| D-68 (the branches beside `ask`) | Give a finish that leaves less room than one buffer; in another run, agree to spare minutes and then drop the line that places them. | `suggest`, and the report may say what the room could go to. `save-plan` refuses the dropped minutes (`spare_time_not_placed`). | `ask` only | L1; the report's wording L2a |
| D-72 (a lock) | At §1, state **a locked decision naming a place** ("lunch stays in the km 48 village"), not as a correction. | `resolve-stops` reads the lock as a stop, and the meal keeps its 30 minutes rather than the zero floor (D-85's lock case). | no | L1; reading the words as a lock L2a |
| D-72 (a release) | At §10, **move or release the lock**. | The refusal (`request_lock_dropped`), or the release in your words in `released`. | no | L1; the words L2a |
| A-18 | Ask for the **area-based variant**. | Whether each break's three options are ones you would choose between. | no | driven run only |
| D-90 | Accept a researched visit's **sourced duration** at §5 ("the fortress states 90 min; plan it?"). | The stop's `minutes_origin` is `source`, citing the `visit_minutes` finding. A researched visit with no figure is ridden past at zero (`none`), not given the effort share. | no | L1, with an authored worker result in the inbox |
| A-20 | Read the report's *Backups between stops*. | Whether three backups by detour read as a choice. | no | driven run only |
| A-12 | A day with no stated stop pattern. | A default day is longer by its meal's 30 min than before 0.14.0. Whether ten minutes an hour still holds. | no | L0 sweep (task 4a); whether it holds, driven run only |
| D-67, D-86 (0.15.0) | Decline a place a break would take; quote a day's times. | The break takes another place. `end_arrival` is quoted beside stop arrivals and `finish_time` with the buffer, never the buffer added twice. Arrivals after a detour are later by it. | in part (9d #18: the times confused the rider) | L1 for the figures; what is quoted L2a |
| A-19, D-54 (0.16.0) | Say "snack breaks at shops" and "a meal of about 40 min" with no place. | `prefer: [supplies]` takes a shop for the break where one is in reach. `rider.meal_minutes: 40` times the effort model's meal, with `minutes_origin: rider`. | no (`prefer: [attraction]`, `meal_minutes` null) | L1; reading the words L2a |
| 0.6.0's compact responses (`days`, `query-break`, `settle-stop`, `--amend`) | Plan a day through a correction round. | The coordinator opens no stage or adjustment document by script and quotes no figure it worked out itself. | not checked | L2a trace grader; driven run until then |

Also from slice 8d's first run, for whoever reads the report: whether it notes
that the ascent depends on the filter, and that the track has straight-line
gaps (A-06, `DEFAULT_GAP_THRESHOLD_M`; not a priority, owner 2026-11-16).

## From slice 8e's closing runs (2026-11-23)

The runs are slice 8e's two closing runs on package 0.31.0:
`20261123T200022Z-single-day-alt` (route 2) and
`20261123T204155Z-single-day` (route 1). Moved from the open-findings file,
now slice-9d.md (owner, 2026-11-23). Proposed, not decided.

### Replays not run

- **What happens.** Two verifications slice 8e's builds did not make, on
  single days:
  - the 38 recorded proposals that load on neither version, and the fourth
    run the stated-minutes build first replayed (D-85, D-90): only runs 1–3
    were replayed;
  - the settles of recorded adjustments other than one, against a settle's
    window (D-89).
- **Cost.** A fault those inputs hold and runs 1–3 do not stays unseen.
- **Fix.** None until a replay finds one. Slice 9 takes only the latest runs
  as fixtures (owner, 2026-11-24), so these inputs stay unreplayed: a fault
  they hold is reached by task 3's variants or task 4a's sweeps, or not at
  all.

### `plan_inputs_are_current` warns on the normal flow

- **What happens.** The check lists every document in the plan's chain that
  has a newer version, through the research chain too (research plan →
  ranking → selection → stages → request).
- **Case.** Both plans warned of 6 and 7 revised documents: request v1–v4,
  selection v2, stages v2, stop candidates v5. The plans' own inputs were the
  newest; the stale ones came in through research plan v1, built on request
  v2. Any request version after research — which §5's message produces —
  trips it. What did matter went unflagged: two palaces added at v3
  (Blizocin, Głuchów Górny) had never been researched.
- **Cost.** A warning on every run that corrects after research, which the
  agent learns to pass over, and silence on the one case it could name.
- **Fix.** A rule change: say which of the plan's stops rest on an outdated
  input (a stop with no research beside a newer request), not which documents
  were revised.
- **Seen again** in the second closing run: 7 documents, all through research
  plan v1 (request v3); every stop added later had been a research candidate,
  so the warning had nothing to name. On the speed replay, 8 documents.
- **Proposed home: slice 9d** (owner, 2026-11-24), synced from here. Until it
  is fixed, every scenario's baseline records the warning; a coverage
  experiment that needs the check quiet takes the fix first.

## To sync with slice 9c (2026-11-24)

Proposed, not decided; a row leaves when both sides agree. Move to 9c before this slice is closed.

- **C-1 step 2's probe is slice 9's headless trial** (owner, 2026-11-24; § *The
  last design step*). 9c's step 2 cites the trial's first-call context per
  flag set rather than running its own probe, and the flag set it chooses is
  the one the trial passed.
- **Item 4's load measure is slice 9 task 5's command** (owner, 2026-11-24):
  the first-call context split by source, for the coordinator and each
  worker, recorded per run beside the previous record. *Built 2026-11-26*:
  `scripts/measure/run_benchmark.py --session`, its `first_call` fields
  (testing § 4, *The run benchmark*); routes 1 and 2 recorded, the
  coordinator's first call 50.9k and 54.0k, SKILL.md 11.3k and 11.2k of it.
- **C-1 step 2's figures, measured** (2026-11-24, § *The trial's result*),
  the same through `claude -p` and the SDK to within 2 tokens: 35.1k the
  CLI's defaults, 32.0k with `--setting-sources project --strict-mcp-config`
  (13 user-plugin skills dropped), 29.6k with `--tools` cut to the 8 planning
  uses. Headless from a terminal already loads no claude.ai connector and no
  IDE context: about 18k of the 53.0k measured in VS Code on 2026-11-23 goes
  with no flag. An SDK session with no setting sources still lists 18 skills
  (the CLI's own and the plugins'): setting sources do not reach them.
- **A worker's fixed load, measured** on an empty brief: about 15k context at
  its largest, `research-worker.md` (17.3 KB) most of it; no schema read.
  C-3's halving estimate can be checked against it.
- **A planning session reads development transcripts.** With nothing in the
  run to answer from, set C searched `~/.claude/projects/` and read a
  development session's transcript. In a real run the same reach covers every
  session's transcript and scratchpad on the machine: a question for 9c's lean
  planner environment as much as for the trial's sandbox.
- **The measurement methods are benchmark drafts** (owner, 2026-11-24): the
  first-call context and its split, per-call usage from the SDK's messages,
  the hooks' log of every tool call (the workers' included), the env probe and
  the empty brief. Kept with the trial's scripts in
  `runs/.evidence/slice-9/trial/` until tasks 5 and 7 take them into
  `scripts/`; 9c's re-measure uses the same. Task 5 took the first-call
  context and its split, from the transcript (2026-11-26); task 7 the SDK's
  per-call usage, the hooks' log and the empty brief (2026-11-26,
  `scripts/testing/worker_trial.py`). The env probe stays with the trial's
  scripts: a worker trial runs no Bash for it to watch.
- **The skill listing against the skill** (measured 2026-11-24): headless with
  project settings only, the listing is 8.5 KB for 16 skills, 0.5 KB of it
  `plan-trip` and `dev`; the other 14 about 7.9 KB, some 2.7k tokens, about
  18% of SKILL.md (44.8 KB, about 15k tokens), re-read every call: about 0.11M
  over set C's 41 turns. With the CLI's defaults the listing is 18.7 KB.

- **Where 9c reads the workers' load, live** (2026-11-26, owner: hints left in
  the slices). Item 4 and C-3 now name task 7's cases and measures; C-1 is the
  coordinator's and stays the run benchmark's.

## To sync with slice 9b (2026-11-26)

- **Each worker item names its measure** (owner, 2026-11-26: hints left in the
  slices). Items 2–3, 7, 10, 11, Y-6 and *The sights worker deepened before it
  went wide* now name task 7's case and measure (testing § 7, *What each kind
  of change should move*).
- **A services case from route 2's brief** is needed before item 11, or the
  kind outside the vocabulary, can be measured: route 1's services brief
  holds no shop. Proposed: built with item 11, by testing § 7's *Adding a
  case*.

## To sync with slice 10 (2026-11-26)

- **Script paths** (owner, 2026-11-26: `scripts/` in folders). Slice 10's
  `scripts/dry_run.py` is now `scripts/testing/dry_run.py`.

## To sync with slice 9d (2026-11-25)

Proposed, not decided; a row leaves when both sides agree.

- **#19 names its measure** (owner, 2026-11-26: hints left in the slices):
  `refused_calls` and `refused` on `services-constant`, and route 1's recorded
  trace, whose `benchmark.json` now holds the refused read.
- **A worker writes text where the contract allows a number** (task 7, the
  first sights trial of 2026-11-26). `save-worker-result` refused the result
  (`invalid_plan`): a claim's `value` held a sentence where the schema allows
  a number. In a run the coordinator repairs it; a repair costs a call and
  edits a worker's claim. A finding for 9d's next triage, beside
  *A worker writes a kind outside the vocabulary* (9b).

- **A plan cites ids its own register does not hold** (task 1): a stop's
  `alternatives` cite the discovery register (`osm-food-1`), a backup's
  `source_id` is an OSM element (`osm-node-1792412995`) no source record
  holds, and `source_ids_resolve` reads neither: 28 and 27 such ids in the
  two 0.31.0 plans. Each resolves inside the run, not by the plan's sources.
  Either the plan copies what it cites, or the check names the run's
  registers as what a citation resolves against.
