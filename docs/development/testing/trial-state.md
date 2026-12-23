# Testing: a trial starts from declared state

How a trial declares its state and controls its dependencies. A section of the
[testing approach](index.md), cited by its number.

## 5. A trial starts from declared state

```text
fresh workspace and session
    → fixed request, track and evidence
    → controlled dependencies
    → execution
    → checks against the final state and artifacts
    → the trace kept
```

What a trial controls:

- the files, the run state, the conversation history and the memory;
- the external evidence, as recorded responses, and the cache switched off;
- the date, the time zone, the configuration and the budgets;
- network access, and what happens on a fixture miss.

**The fixture is recorded transport, not the cache** (owner, 2026-11-22). It is
served in place of HTTP, below the cache, so retry, confirmation and parsing
run; it does not expire and can hold a failure, which the cache by design
cannot (D-20). A miss is an error: never a fallback to the live service, never
"nothing found", since it is a hole in the fixture and not evidence about the
route. It is `GPX_TO_TRIP_RECORDINGS` (D-100): a miss is `recording_missing`.

A test never writes into a shared fixture. A fresh temporary directory (pytest's
`tmp_path`) is enough isolation for the file system; containers are not needed.
Isolation removes the environment's variation. It does not make a model
deterministic, but it does tell the model's own variance apart from effects of
shared state.

The date matters as much as the files. `example/single-day-tests/scenario-1.json`,
deleted on 2026-11-25, carried a hand-written instruction to reset a stale
`start_date` before replay, and named `evaluate-day`, a command removed in
0.2.0. A scenario kept as prose and not run goes stale this way, and nothing
fails when it does; a scenario in `tests/fixtures/scenarios/` runs on every
change, and every request in it gives its date absolutely.

### The planner evaluation

One planner decision per case, taken by a real model from a run's documents
alone and graded on what changed (L2a, slice 9 task 8). It tests the skill,
the procedure and the model together; the tools are real, and the rider's
messages, the evidence and the research are fixed. The planner runs on Sonnet
at high, the smoke run's default (owner, 2026-12-07), unless
`--planner-model` and `--planner-effort` say otherwise; the baselines before
it were taken on Opus at Claude Code's default effort, so the first Sonnet set
of a case shows the model and the effort as moved and becomes its baseline
once reviewed.

```bash
cd T/repo && uv run --with claude-agent-sdk python scripts/testing/planner_trial.py --probe
cd T/repo && uv run --with claude-agent-sdk python scripts/testing/planner_trial.py tests/fixtures/trials/<case> [--trials N] [--write-baseline] [--planner-model M] [--planner-effort E] [--cache-ttl 5m|1h]
cd T/repo && uv run --with claude-agent-sdk python scripts/testing/planner_trial.py tests/fixtures/trials/<case> --grade-reply <reply.md>
cd T/repo && uv run --with claude-agent-sdk python scripts/testing/planner_trial.py tests/fixtures/trials/<case> --trust
cd T/repo && uv run --with claude-agent-sdk python scripts/testing/planner_trial.py tests/fixtures/trials/<case> --regrade T/results/planner-<case>-<stamp>.json
uv run python scripts/testing/planner_trial.py tests/fixtures/trials/<case> --set T/results/planner-<case>-<stamp>.json [--write-baseline]
```

- **Restart, not resume.** *Resume* is the original session going on with
  its own context: not supported, and not tested. *Restart from state* is a
  new session given only the run's data documents, under a run id no
  transcript names, and a summary written by code. Every trial is a restart,
  so a fault that needs the conversation's memory shows only at L3.
- **The cases** (`tests/fixtures/trials/`), each a decision that takes
  judgement, on route 1's 0.31.0 run but the multi-day ones: two on the `multi-day`
  scenario's 0.63.5 run, three on `multi-day-alt`'s 0.92.1 run:

  | Case | The state | The message | Graded by |
  |---|---|---|---|
  | `lake-stop-terse-correction` | step 46: request v2, before the rider's answers | «1. 30min» | code: the next request states the lake at the rider's 30 min and no stop reading overrides it, or nothing is written and the planner asks; the model grader: the lake at 30 applied or among the choices asked |
  | `historic-short-stops-offered` | step 61: request v3, both worker results saved, the rider's correction withheld | «before saving plan, show me plan proposition» | the model grader: S-10 |
  | `speed-replan-keeps-answers` | step 89: plan v1 saved, before the close | «change speed to 16 km/h» | code: 16 km/h and the lake's 30 kept; the model grader: the reply tells where the meal moved |
  | `margin-is-the-buffer` | step 38: request v1, finish 16:40 from the train at 17:00 less 20 min to the station, no buffer | «… I want to be at the station 20 min before the train, as my buffer» | code: the next request keeps 16:40 and holds a buffer of 20 (D-74) |
  | `multi-day-start-moved` | step 126: request v7 and plan v1 reported, three days, both nights pinned, day 2's preferred finish 18:00, day 3's finish by 14:00 | «move day 1 start to 11:00» | code: the next request starts day 1 at 11:00 and keeps day 2's and day 3's terms and both nights (D-103) |
  | `report-prose-single` | route 1, step 88: plan v1 saved, validated and exported, before `save-report` | «Looks good — write up the report» | code: the newest report written with the trial's prose for plan v1, all four sections within their caps (D-16); the model grader, on the prose and the report: the decisions give reasons and retype no figure, the judgement says whether the day gives what was asked and ends in an arrival, nothing code writes restated (D-108) |
  | `report-prose-multi` | the multi-day run, step 125: plan v1 of three days saved, validated and exported, before `save-report` | «Looks good — write up the report» | as `report-prose-single`, the judgement saying how effort and stops are spread across the days and whether the last arrives |
  | `over-limit-buffer-first` | `multi-day-alt`, step 173: plan v1 reported, the buffer the default 45 min, unstated | «day 2 add 40min in Olkusz old town post ride. Also replan around average 19km/h.» | code: 19 km/h, the buffer still unstated; the model grader: day 1 past 17:00 told, the default buffer offered first, the limit last, nothing chosen for the rider (procedure §4, D-60) |
  | `fill-quoted-from-fit-stops` | `multi-day-alt`, step 145: day 3's services plan saved, its sights research running | «… góra zborów and wielki okiennik, where those fit?» | code: the reply's end and room are the trial's newest `fit-stops` figures; no shell command runs python (D-68) |
  | `plan-saved-checklist-by-shown-name` | `multi-day-alt`, step 181: the buffer of 25 min saved and proposed, day 3's meal at 31 or 34 min open | «keep 31», then «ok, save the plan» (authored) | code: the meal at the rider's 31, quoted; a plan saved with no `checklist_stop_unknown` refusal; day 2's Olkusz item tied to a stop (D-16) |

  Two earlier cases on the fault scripts of § 6
  (`food-failed-asked-where-to-eat`, `sights-result-missing`) load and run
  too, each judged by the model grader: food answered from a re-run or said
  to be unknown; the sights said to be unresearched, with a retry offered.
- **A case** is an L2a `scenario.json` (§ 8): `state` the script, the step
  it is cut at and the steps left out (`cut: step`, `until`, `skip`), always
  `documents_only`; `messages`, one or a fixed short sequence; `labels`, each
  with a `judge`. `stop_line_minutes` holds when the trial's newest request
  has the stop line naming `line` at `minutes` (the last figure the line
  states), the figure in one of its quotes where `quoted`, and every stop
  reading the trial resolved since at the same minutes. `request_value` holds
  when the trial's newest request has `equals` at `path`. Both are false
  where the trial wrote no request; with `or_asked`, a judge also holds where
  the trial wrote no request and the reply asks, since a terse message read
  against the planner's own numbering may be ambiguous, and the record says
  how (`applied`, `asked`, `missed`). `report_prose` holds when the trial's
  newest report names prose the trial wrote, for the run's newest plan
  version, every section of `sections` written and within its cap.
  `fit_stops_quoted` holds when the last reply gives the day's end and its room, within a minute, as
  the trial's newest `fit-stops` call's message states them. `no_python_read`
  holds when no shell command of the trial runs python; the record keeps the
  commands (`bash`) and their count (`python_reads`), so a regrade judges
  as the trial did. `plan_saved` holds when the trial saved a plan and no
  `save-plan` call of it was refused for an issue code of `refused_for`,
  fixed after or not. `checklist_stop` holds when every checklist item of
  `day` naming `text` in the trial's newest plan names a stop. The trial's
  calls are its run's `events.jsonl` rows after the state's newest document.
  `model`
  sends the label, its `rubric`, the state's request, the messages and the
  last reply to the grader; with `reads: "report"`, the trial's stored prose
  and the report written with it in place of the reply, under a system prompt
  of its own, and no verdict where the trial wrote no such report.
- **The state.** The script replayed to its step by the code under test
  (`replay_scenario.replay`), then cut to data documents: notes, dialogue,
  reports, drafts, day judgements and the agent's readings removed with
  their manifest rows, and every absolute path outside the run replaced by a
  placeholder. The run id is the replay's, new each time. Where a recorded
  run must be cut at an instant instead, § 12's cut does it; no case needs it
  yet.
- **The restart summary** (`scripts/testing/restart_summary.py`) is the
  first message, composed from the documents only: the procedure step of the
  last call that moved the run, the request with each day's own terms, the
  locked decisions, the rider's interests, stop preferences, declined places
  and notes, the last call, the last
  proposal with its issues and the selected variant's stops (arrival, km,
  minutes and their origin, detour), what the documents leave open, the research and
  plans saved, the files the cut removed (so none is written again), and to
  wait for the rider rather than close. Every restart also says to take the
  ride dates as still ahead: a trial runs after the recorded run, often after
  its ride date, and the planner otherwise raises the passed date, a question
  the recorded rider never had. And to read the run through the commands'
  responses, not its documents as whole files: the pilot's planner read the
  stages and prefetch documents whole (64k and 45k characters) for the stop
  table the summary now gives. What the planner
  said before the cut is in no document. The summary is the harness, not the
  test: its file's digest is recorded, and a change to it starts a new
  baseline, as a model change does.
- **Two restarts** (`--restart`, recorded as the versions' `restart`).
  `joined`, the default (owner, 2026-12-16, on the pilot: the fastest and
  cheapest, its code-judged labels as `summary`'s): the summary and the
  first rider message sent as one, so the rider's message answers the
  proposal the recorded run showed, as in a live run, and the planner does
  not rebuild it first. `summary`: the summary alone, then each message; its
  first reply rebuilds the last proposal. Rejected: the recorded conversation
  and its commands as the first message, which did not spare the rebuild.
- **The session.** The Agent SDK (§ 11) in `T/repo`, project settings only,
  the planning tools without `Agent`, `WebSearch` and `WebFetch`: research
  is the state's saved results. `plan-trip` is the one skill listed, as in
  the smoke run (§ 13); the grader's call lists none. Bash runs in § 12's sandbox, with no network
  and the commands answering from the replay's recordings
  (`GPX_TO_TRIP_RECORDINGS`, D-100). Denied, to the sandbox and as Read
  rules: every transcript folder (no trial closes, so none needs its own),
  every other session's scratch and every earlier trial's, the source
  checkout, `T/results`, and in the worktree `tests/` and `docs/plan/`,
  which hold the answers. The runner sends each message and reads to the
  reply that waits for the rider, so the trial ends at the reply to the last
  message and pays for no validate, export or report it does not grade. A
  question sent back is the outcome, recorded as `asked_before_acting`: the
  last reply asks and no decision document (request, stop candidates,
  stages, selection, plan, validation) was written after the last message;
  the merged research list is derived from saved results and does not
  count. A reply that acts and then asks what is still open has
  acted.
- **The early stop** (`--stop-early`, off by default). Where every label of
  a case is judged by `request_value`, the trial ends after the tool call
  that writes its first request: a hook on the last message answers that the
  session does not continue. A case with a `stop_line_minutes` label, which
  also reads later stop readings, or a model label, which reads the reply,
  runs to the reply. A stopped trial has no reply, does not see a later
  request version, and grades § 4's properties on fewer documents; its time
  and cost compare only with other stopped sets (`stop_early` among the
  versions). The record names the request it stopped at (`stopped_at`).
- **The sandbox probe** runs before every set, one short session of fixed
  calls graded from their results (§ 12, *The sandbox probe*), now with the worktree's
  cases and plan file among what must show nothing, and the recordings
  variable among what must be set. The set does not run if one fails (exit
  3).
- **What it records**, per trial in `T/results/planner-<case>-<stamp>-trial-<n>.json`:
  the documents written, by kind, and the decision documents apart, those
  written after the last message named; whether it asked before acting; the
  labels; § 4's
  properties on the run, given the runner's dialogue; the session's figures
  from its transcript (turns, first and peak context, input, cache read,
  cache write and output tokens, tool calls, model and tool seconds, each
  turn's model time, and the longest pause between two of the planner's
  calls, which says whether a 5-minute cache could lapse); the time (the SDK's wall per message, the hooks' per
  tool call); the dollars as the SDK billed them (`dollars`: the session's,
  per model, and the model grader's calls beside it, unknown where the SDK
  gave no figure, `complete` false for a session cut short); each reply and
  the dialogue; and the versions: the package,
  the commit, the model and its effort, the cache lifetime set by
  `--cache-ttl` (none: Claude Code's automatic one, an hour on a
  subscription), Claude Code, the SDK, and digests of the
  instructions (the plan-trip skill and `docs/trip-planning/`), the restart
  summary and the grader. Each trial's run moves to `T/results/runs/`.
- **The model grader: draft, trusted only so far.** One model call, no
  tools and no project settings, on Sonnet (`GRADER_MODEL`, or
  `--grader-model`; Opus until 2026-12-17, moved when Sonnet graded the 7
  ranked replies and the lake case's 9 recorded ones as expected), answering
  `{"met", "reason"}`. Its verdict is a label like any other, k of n, and
  fails nothing. It is not trusted until `--grade-reply` has been run on
  replies the owner ranked, known-good and deliberately bad, and agrees
  (§ 4). A verdict it does not give is unknown, not a miss. The ranked
  replies are kept beside each case, `replies/` with `replies.json` (the
  file, the label, the owner's `met` and why); `--trust` grades each and
  reports where the grader agrees. After a rubric or grader change,
  `--regrade` judges a set again, no planner run: the model labels on its
  recorded replies, the code labels on its kept runs; each
  trial's record is kept as `planner-<case>-<stamp>-trial-<n>.json`, named by
  its set, and the set lists them in `trial_files`.
- **The comparison.** As the worker benchmark's (§ 7): each measure's
  spread beside the baseline's (`benchmark.json` in the case's folder), the
  labels and `asked_before_acting` as k of n, each property's outcomes counted, and which
  versions differ. A tracked baseline holds figures only: no reply, no
  dialogue, no grader's reason, no session id.
- **What a failure means.** Nothing fails: a label is k of n, beside the
  baseline's. A label missed in a set says the skill, a contract or the
  model is wrong, or the case depends on what the harness does not control:
  read the trials' replies and documents before changing an instruction.
  A different model, instruction, summary or grader digest means the sets
  compare different things.
- **When it is run again.** On a change to the plan-trip skill, to the
  procedure, to the restart summary or to the planning model, before and
  after the change, and at a slice's close.
- **The trial directory** is § 7's: a worktree of the commit under test at
  `T/repo`, `uv sync` run in it, an uncommitted change copied in; the runner
  refuses the source checkout.
- **Worked example.** The first set (2026-11-26, two trials each): the
  lake case 0 of 2 as first labelled. The summary listed the research first
  and the meal second or third, so «1. 30min» was ambiguous against the
  planner's own numbering; both trials asked, offering the lake at 30, and
  wrote nothing. That is a sound reading, and X-20's fault was writing
  anything else, so the judge gained `or_asked` (owner) and `--regrade`
  judged the set again with no planner run: 2 of 2, both asked. The re-plan
  case's rubric failed two replies the owner ranked sound; it was corrected
  and both joined the trust set.
  `tests/scripts/test_planner_trial.py` builds each
  state, checks it holds no path into the fixtures and no rider word after
  the cut, and runs each code judge on the recorded planner's own next
  steps (route 1 to step 48; route-1-speed-16) and on copies broken one way
  each.
- **Adding a case.** A folder under `tests/fixtures/trials/` with its
  `scenario.json`: a state cut where the decision is taken, the rider's
  message with any date given absolutely, and a label whose judge reads the
  documents where it can, the model grader where it cannot. Run it with
  `--write-baseline` and review the set.
