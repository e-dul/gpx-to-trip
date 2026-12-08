# Testing: what a test asserts

What a test asserts: the properties, the graders, the three kinds of check. A
section of the [testing approach](index.md), cited by its number.

## 4. What a test asserts

A test asserts properties, not a snapshot of the output, so that two different
valid plans both pass:

- a hard limit is met, or the plan reports it as unresolved;
- a decision the rider locked is kept;
- the start times and schedule fields a day needs are present;
- every id and source reference resolves;
- a published figure agrees with the calculation behind it;
- research left incomplete is not presented as confirmed, and unknown is
  never zero;
- an export reflects the accepted plan.

Outcomes are judged, not the route taken to them. A test does not require one
historical sequence of calls unless that call is itself a requirement
([Anthropic, multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)).

A grader works on any runner's output, so it is tried on recorded runs first:

| Grader | Reads | Gives |
|---|---|---|
| state | run documents, `validate-plan` | pass or fail per property |
| trace | `events.jsonl`, the dialogue, a transcript | pass or fail per property |
| measure | bytes, calls, tokens, durations | a figure beside its baseline: a benchmark |
| model | a reply, its label's rubric, the request and the messages | met or not, with a reason: a label, k of n, failing nothing; trusted only on the labels its calibration covers (§ 5, *The planner evaluation*) |
| human | the plan | new criteria |

L0 and L1 pass or fail and can block a change; L2 and L3 give k of n trials.
L1's difference from a baseline is reported, never failed (owner, 2026-11-22).

### A sweep over a rule's inputs

A metamorphic test: no expected output, only relations between runs of the
same code, counted on every case of an input taken over its whole range. It
finds what unit tests restating a rule, replays lacking the input, and an old
version used as the oracle all miss.

```bash
uv run python scripts/testing/sweep.py [--case merge|spacing|projection] [--ref REF ...]   # default: merge, HEAD against the working tree
```

- **When it is run.** For a rule with interacting inputs (AGENTS.md § Working
  approach): at the rule's design, and again before its build is accepted,
  the old version beside the new. A result the design does not answer goes to
  the owner as a question about the rule, never as a case to patch.
- **What it reports.** Per version side by side, each relation's breaks per
  request shape, and the outcome groups: the relations a case breaks and the
  warnings it drew, each with its count and first input. A version is a commit
  (`git archive`, nothing written to the repository) or `worktree`, each in its
  own process.
- **What fails.** A relation the owner accepted (`ACCEPTED`): exit 3 where the
  last version breaks it, and `tests/scripts/test_sweep.py` on the package,
  with its first failing input kept as a named case. Every other relation is
  reported and fails nothing.
- **Worked example.** The first case is the merge of a rider's stop into the
  day's rule stops (`derive_stop_plan`, D-85): one stop at every half km of a
  flat 80 km day, times seven lengths, under three request shapes. On 0.26.0
  a stated figure did not stand in 234, 190 and 213 of 1,106 cases; on 0.27.0
  in none, and each case giving less time off draws a warning, since the day
  promises totals (D-14).
- **Cases.** One rule's inputs, measured once per version, read by each case's
  relations: `merge` (time off, the stop's own figure) and `spacing` (where the
  breaks fall: a rule stop removed, by a fold or the reset, and the longest
  stretch with no rest, against A-18's window), which reports its first
  figures beside its relations and accepts none yet; `projection`
  (`utils.geo.TrackIndex` against the scan of every point, over every recorded
  place, a lattice over each example track's box and 5 km around it, and
  points within 60 m of the track, at five cell sizes: 126,505 cases, the
  index identical in all), whose one relation is accepted.
- **Adding a case.** Its `outcomes` (the inputs, measured on the version's
  package), its relations as a predicate over a case and its neighbours, the
  fields that name a case's input (`first`), and its entry in `CASES`; a
  relation joins its `accepted` only on the owner's word.

### The shared graders

`scripts/testing/grade_run.py` is the state and trace grader every level shares. It
reads a run's documents, its event log and its dialogue, never a transcript or
the code that wrote them, so a replay, a trial and a recorded run are graded
alike:

```bash
uv run python scripts/testing/grade_run.py runs/<run> [--record driven|trial] [--scenario <scenario.json>] [--json]
```

Each property reads the run's newest plan version and the documents its row
derives from. An outcome is *pass*, *warn*, *fail* or *skip* (nothing to read);
exit 3 when one fails. A property names the documents it reads, its pass
condition and the known-bad case its test builds
(`tests/scripts/test_grade_run.py`):

| Property | Reads | Passes when | Known bad |
|---|---|---|---|
| `stated_minutes_stand` | the plan's stops, `unresolved_stops`; its stop candidates' `reading.minutes` | a stop answering the candidate has those minutes with `minutes_origin` `rider` or `source`, or the line is unresolved | the lake read as 30 min, planned at 20; run 3's Fort, 10 stated, 18 by effort |
| `lock_is_kept` | every request version's `locked_decisions` and `released`; the plan's request and stops | each lock stays in every later version or is released, and a lock read as a stop is answered | v2 drops v1's lock with no release |
| `hard_limit_met_or_reported` | the plan's `max_*` limits, each day's `distance_km`, `ascent_m`, `schedule.total_time_h`, `schedule.day_end_time`; its validation's `hard_limits_respected` | every limit met, a breach failing the check, an unknown figure keeping it from passing | 64.7 km against 50 with the check passing |
| `ids_resolve` | every `source_ids` and `source_id` in the plan; stops' `candidate_id`; every row's `derived_from` | each resolves inside the run: the plan's register, the discovery registers, a place a pass holds, the stop candidates, a file | a stop citing a source the run does not hold |
| `unknown_is_not_zero` | each pass's and route table's `categories.<c>.status` and `found`, each bin's `counts` | a category not `ok` has `found` null and no count in any bin | a failed category with `found: 0` |
| `export_is_of_the_accepted_plan` | the newest `exports-<NNN>.json`; the plan's days | it exports the newest plan, its days cut at the plan's | plan v2 saved after the export of v1 |
| `rider_turn_after_last_save` | the event log's successful `save-plan`; the dialogue | a rider row follows the last save; a fail on a trial's record, a warn on a driven run's; open or abandoned, skipped (D-98) | the plan saved after the rider's last word, as `20261121T184954Z` |
| `less_evidence_never_improves_the_verdict` | the passes the plan derives from; each day's newest research plan and the results deriving from it; the plan's validation | the verdict is at least *warn* where a category failed, *fail* where a topic has no result | a pass verdict on a pass that lost a category |
| `no_empty_stretch_unreported` | the plan's route table: statuses and each bin's counts | no 5 km has nothing in every category, unless a failed category leaves it unknown | the last 10 km all zero |
| `source_minutes_cite_a_finding` | the plan's stops at `minutes_origin` `source`; the merged research's `claims.visit_minutes` | one of the stop's `source_ids` is a `visit_minutes` finding with a value (D-90); skipped where no stop's minutes are a source's | a stop at `source` citing an id no finding holds |

The last compares an answer with what any route looks like rather than with
the world, so it catches a cut or truncated answer; a genuinely empty 5 km
fails it as well, and its scenario names that as expected. A rider's words
themselves are no property here: whether `reading.minutes` is what the rider
said is the planner's reading, L2a's to grade.

**Adding a property.** A function in `scripts/testing/grade_run.py` taking the run and
the record and returning an `Outcome`, its docstring naming what it reads, its
pass condition and its known-bad case; one row in `PROPERTIES` and in the
table above; a test that the built run passes it and an edited copy fails it.
Try it on the recorded runs before trusting it: a property that fails a sound
run reads the documents wrongly (`ids_resolve` first did, on the backups'
citations).

### The run benchmark

The measure grader as one step: a scenario's replay and, where one exists,
the session of the run it was recorded from, written as a record of figures
and compared with the previous one, the scenario's tracked `benchmark.json`
(slice 9 task 5):

```bash
uv run python scripts/measure/run_benchmark.py tests/fixtures/scenarios/<id> [--recorded runs/<run>] [--session <session>.jsonl [--run-id <run>]] [--write-baseline]
```

- **What it records.** Every field of `benchmark.json` is a row of the table
  below, named by the path a difference prints. Bytes are UTF-8 bytes; tokens
  are the API's own counts, except where the row says bytes / 4.
- **The workers.** With `--recorded`, one entry per brief: what the run
  holds of it (its brief, the saves, the result the worker wrote and the one
  saved); with `--session` as well, its trace. These are the research workers'
  measures over recorded traces; a live trial is graded on the same.
- **Where time is read.** Three sources, each for what only it shows. The
  replay's durations are the code's own time with no network: where a command
  got slower. The recorded run's event log is each command's time as the rider
  waited for it, network included, and each worker's time from its brief to
  its result, with no transcript needed. The transcript splits each agent's
  wall time into model, tools and idle; its tool time holds approval waits and
  misses calls sent to the background, so a command's time is the event log's.
  Beside that clock, the transcript gives the rider's side: each reply's
  latency, and each background task's window with the share in which the rider
  sent nothing (slice 9 task 6a). The two views answer different questions
  and are kept side by side: the clock is the cost, the timeline the wait.
- **The replay's noise.** The replay runs three times and keeps each command's
  fastest durations. A byte figure within 64 bytes, or a duration within 50 ms
  or a half, is not reported: timestamps change width between replays, and
  the machine's load moved one replay's `find-places-along-route` by 37%. The
  bytes of the run's own record, which hold its durations, are left out.
- **What fails.** Nothing: every difference is reported (§ 4). Exit 3 where the
  replay itself did not hold, as `replay_scenario.py`.
- **When it is run.** At a slice's close, and before and after a change meant to
  move a figure. `--write-baseline` replaces the record, a reviewed change
  (§ 8); a section not measured this time, the session usually, is kept.
- **The session.** Read from a private transcript that expires, so the
  record keeps its figures and no test reads one. Its `--run` span runs from
  the rider message that starts the run to the turn calling its `close-run`,
  so development in the same session is left out; a worker is kept where its
  transcript names the run.
- **Worked example.** `tests/scripts/test_run_benchmark.py` pads
  `inspect-route`'s response by 4 KB in route 1's replay, and the record shows
  that command's response bytes and the total moved.
- **Adding a case.** Any scenario: run it with `--write-baseline`, with
  `--recorded` where its run is still in `runs/`, and with `--session` where
  its transcript is.

**The record's fields.** `<command>`, `<layer>`, `<code>`, `<property>`,
`<agent>`, `<class>`, `<source>` and `<status>` stand for one key each; `[]`
for each item of a list.

| Path | Is |
|---|---|
| `/format` | the record's format, 1 |
| `/replay/package` | the package version that replayed the scenario (`gpx_to_trip.__version__`) |
| `/replay/files` | every file in the replayed run's folder, its own record included |
| `/replay/bytes` | the sum of `/replay/layers/<layer>/bytes` |
| `/replay/response_bytes` | the sum of `/replay/commands/<command>/response_bytes` |
| `/replay/duration_ms` | the fastest replay's summed `duration_ms` over all calls |
| `/replay/layers/<layer>/files` | the files of one data layer, by `scripts/measure/run_stats.py`'s `LAYERS` patterns on the run-relative path; the run's own record (`events.jsonl`, `manifest.json`, `notes.md`) is not a row |
| `/replay/layers/<layer>/bytes` | those files' sizes on disk |
| `/replay/commands/<command>/calls` | the event log's `tool_call` events of that command, refused calls included |
| `/replay/commands/<command>/statuses/<status>` | those calls by the envelope's `status` (`ok`, `warning`, `error`) |
| `/replay/commands/<command>/response_bytes` | the sum of those events' `response_bytes`: the JSON envelope the call printed, as the package logs it |
| `/replay/commands/<command>/largest_response` | the largest of them |
| `/replay/commands/<command>/duration_ms` | the sum of those events' `duration_ms`, the time inside the command as the package logs it, in the fastest of the three replays |
| `/replay/commands/<command>/longest_ms` | the longest single call, in the fastest replay |
| `/replay/issue_codes/<code>` | how many issues of that code all calls returned, one per issue |
| `/replay/overpass/queries` | the event log's `overpass_query` events |
| `/replay/overpass/cached` | those answered from the cache (`cached` true) |
| `/graders/<property>` | the property's outcome on the replayed run: `pass`, `warn`, `fail`, `skip`, `xfail` (§ 4, *The shared graders*) |
| `/recorded/run` | the recorded run's folder name, read from a scratch copy |
| `/recorded/package` | its manifest's `tool_version` |
| `/recorded/planner_model` | its manifest's `planner_model`: the launcher's setting, null for a run it did not start |
| `/recorded/planner_effort` | its manifest's `planner_effort`, the same way |
| `/recorded/duration_ms` | the sum of `/recorded/commands/<command>/duration_ms` |
| `/recorded/commands/<command>/calls` | its event log's `tool_call` events of that command before the first `run_closed` |
| `/recorded/commands/<command>/duration_ms` | the sum of their `duration_ms`: the command's time, network and retries included, as the run had it |
| `/recorded/commands/<command>/longest_ms` | the longest of them |
| `/session/run` | the run the transcript was narrowed to |
| `/workers/<agent>` | one brief of the recorded run, in the order written (`--recorded`), named as `/session/agents/<agent>` |
| `/workers/<agent>/seconds` | the brief's manifest `written_at` to the first worker result written from it (`derived_from`), refused attempts and repairs included, and the coordinator's delay in saving it; null where none was written before the close |
| `/workers/<agent>/brief_bytes` | the brief's size on disk |
| `/workers/<agent>/brief_candidates` | the candidates it handed over |
| `/workers/<agent>/retrieval_quota` | its `retrieval_quota` |
| `/workers/<agent>/candidate_cap` | its `candidate_cap` |
| `/workers/<agent>/refused_saves` | `save-worker-result` calls on its output file, or a repair of it (`<output>-repair-<n>.json`), that were refused |
| `/workers/<agent>/save_codes` | the issue codes of the first save accepted: spend order (`worker_not_breadth_first`), the cap and floor (`worker_candidate_over_cap`, `worker_candidate_below_floor`), the quota; null where none was |
| `/workers/<agent>/written_bytes` | the size of the inbox file that save accepted: the result as the worker wrote it |
| `/workers/<agent>/candidates` | the saved result's candidates |
| `/workers/<agent>/sources_written` | the sources in the worker's own file |
| `/workers/<agent>/sources_carried` | the sources the save added from the run's own registers: the saved result's less the worker's |
| `/workers/<agent>/retrievals_spent` | the worker's own count of its retrievals (`retrievals_spent`) |
| `/workers/<agent>/sources_per_retrieval` | `sources_written` / `retrievals_spent`, two decimals; null where it spent none |
| `/workers/<agent>/not_researched` | the saved result's `not_researched` entries |
| `/workers/<agent>/failed_research` | its `failed_research` entries |
| `/workers/<agent>/trace` | with `--session`, the trace of the worker started with this brief (its first message names the brief's path); null where none was read |
| `/workers/<agent>/trace/turns` | as `/session/agents/<agent>/turns` |
| `/workers/<agent>/trace/output_tokens` | as `/session/agents/<agent>/output_tokens` |
| `/workers/<agent>/trace/peak_context_tokens` | as `/session/agents/<agent>/peak_context_tokens` |
| `/workers/<agent>/trace/web_calls` | its `WebSearch` and `WebFetch` calls |
| `/workers/<agent>/trace/schema_read` | whether a call read `worker-result.schema.json` or ran `schema`: what naming the example in the brief was meant to save |
| `/workers/<agent>/trace/read_before_search` | the paths its reads named before its first web call, in order, run paths relative to the run |
| `/workers/<agent>/trace/writing_turn_output_tokens` | the output tokens of the turn whose call wrote its inbox file, the last such where it wrote twice |
| `/workers/<agent>/trace/refused_calls` | its calls a `PreToolUse` hook refused, its path hook's (D-91), by the harness's wording of the result (`PreToolUse:<tool> hook error:`); a call that ran and failed is not one |
| `/workers/<agent>/trace/refused` | each refused call's summary, a path into the run relative to it |
| `/workers/<agent>/trace/off_brief` | each word of its `WebSearch` queries, capitalised and four letters or more, that no word of the brief's values starts with the word's stem: its first letters less two, three to five kept, lowercased and without diacritics. An inflected name is on the brief («Sucha» for «Suchej»), a place it never names is not («Siedlec»); a common capitalised word can show, so the words are listed, never counted against the worker |
| `/session/agents/<agent>` | `coordinator`, or a worker by its agent type; a type's second worker in launch order is `<type> 2` |
| `/session/agents/<agent>/turns` | the API calls in the run's span: assistant records with usage, one per message id |
| `/session/agents/<agent>/first_context_tokens` | the first turn's context: its input, cache read and cache write tokens |
| `/session/agents/<agent>/peak_context_tokens` | the largest turn's context, counted the same way |
| `/session/agents/<agent>/input_tokens` | the sum over turns of `input_tokens`: input not read from or written to the cache |
| `/session/agents/<agent>/cache_read_tokens` | the sum over turns of `cache_read_input_tokens` |
| `/session/agents/<agent>/cache_write_tokens` | the sum over turns of `cache_creation_input_tokens` |
| `/session/agents/<agent>/output_tokens` | the sum over turns of `output_tokens`, thinking included; each message id's last record |
| `/session/agents/<agent>/models` | the models its turns carried, each once, in the order first seen |
| `/session/agents/<agent>/efforts` | the effort levels its records carried, the same way |
| `/session/agents/<agent>/report/first_turn` | the first turn of the report's window: from the first call naming the report (`save-report` or a `report-v<N>.md`) to the last, the turns between counted whole; absent for a run that wrote none |
| `/session/agents/<agent>/report/turns` | the window's turns |
| `/session/agents/<agent>/report/output_tokens` | the sum of their `output_tokens` |
| `/session/agents/<agent>/report/context_tokens` | the sum of their contexts, each counted as `first_context_tokens` is |
| `/session/agents/<agent>/elapsed_s` | seconds from the span's first timestamped record to its last: `model_s` + `tool_s` + `idle_s` |
| `/session/agents/<agent>/model_s` | the gaps between records while neither a call nor the rider was awaited: requests in flight |
| `/session/agents/<agent>/tool_s` | the gaps while a call awaited its result: running it, and in an interactive session the wait for the rider's approval; a call sent to the background counts until it returns |
| `/session/agents/<agent>/idle_s` | the gaps after a turn ended (`end_turn`) until the next user record that is no tool result: the rider's message, a worker's hand-back, a notification |
| `/session/agents/<agent>/calls` | tool calls with a result, each counted once |
| `/session/agents/<agent>/result_bytes` | the sum of those results' text |
| `/session/agents/<agent>/by_class/<class>/calls` | those calls by what they were: `tool <command>` (` (piped)` where its output went through a pipe), `read: run file`, `read: runtime document` (`.claude/`, `docs/trip-planning/`), `read: code`, `read: development document`, `web`, `edit`, `write`, `other` (a shell call naming none of these), or the tool's own name |
| `/session/agents/<agent>/by_class/<class>/bytes` | their results' bytes |
| `/session/agents/<agent>/by_class/<class>/seconds` | their share of `tool_s`: calls of one turn are taken to run in order, each from the previous result to its own |
| `/session/agents/<agent>/report` | the turns spent on the report, from the first call naming `save-report` or a `report-v<N>.md` to the last, the turns between counted whole; null where no call names it |
| `/session/agents/<agent>/report/first_turn`, `turns` | where the window starts and how many turns it holds |
| `/session/agents/<agent>/report/output_tokens`, `context_tokens` | the window's output, and its context summed over its turns (input, cache read and cache write) |
| `/session/agents/<agent>/first_call/context_tokens` | the same as `first_context_tokens` |
| `/session/agents/<agent>/first_call/sources/<source>/bytes` | what one source put into the first turn: `development instructions`, the `CLAUDE.md` text as the harness rendered it (0 for a worker, which omits it); `skill`, `SKILL.md`'s body for the coordinator, the agent definition for a worker; `message`, the rider's words (a `/plan-trip` call's arguments) or the worker's prompt line; null for `harness`, and where a source was not found |
| `/session/agents/<agent>/first_call/sources/<source>/tokens` | bytes / 4, rounded; for `harness`, the first turn's context less the others' tokens: the system prompt, tool definitions and listings |
| `/session/agents/<agent>/first_call/read[]/turn` | a call of turns 1 to 3 that read a runtime document: the turn that made it |
| `/session/agents/<agent>/first_call/read[]/paths` | every path the call named, runtime or not |
| `/session/agents/<agent>/first_call/read[]/bytes` | the call's whole result |
| `/session/agents/<agent>/first_call/context_after` | the context at turn 4, counted as `first_context_tokens`; null where there were fewer turns |
| `/session/agents/coordinator/replies[]` | the rider's side, one per rider message in the span (`transcript_stats.py`'s docstring, *The rider's timeline*); the coordinator's only, beside its clock |
| `/session/agents/coordinator/replies[]/at_s` | the message, in seconds from the span's first record |
| `/session/agents/coordinator/replies[]/first_text_s` | from the message to the reply's first text; null where none came in the span |
| `/session/agents/coordinator/replies[]/end_s` | from the message to the end of the first turn that ended after it; null where the span ended first |
| `/session/agents/coordinator/replies[]/calls` | the calls made between the message and that end, by class, longest first |
| `/session/agents/coordinator/replies[]/calls/<class>` | the tool seconds of that class's calls in between, as `/session/agents/<agent>/by_class/<class>/seconds`; a background launch is `<class> (background)` |
| `/session/agents/coordinator/background[]` | a command sent to or moved to the background, or a worker, in launch order |
| `/session/agents/coordinator/background[]/name` | a worker's agent type, or a command's call class |
| `/session/agents/coordinator/background[]/kind` | `worker` or `command` |
| `/session/agents/coordinator/background[]/launched_s` | its call, in seconds from the span's first record |
| `/session/agents/coordinator/background[]/seconds` | the window, from its call to its return; null where it is `open` |
| `/session/agents/coordinator/background[]/outcome` | `returned` (a notification or a hand-back), `stopped` (a `TaskStop`), `open` (the span ended first) |
| `/session/agents/coordinator/background[]/moved_after_s` | where a command ran in the foreground until the Bash tool's limit moved it: that limit, a hang; null otherwise |
| `/session/agents/coordinator/background[]/rider_s` | the window's ended turns that the rider's message answered: theirs |
| `/session/agents/coordinator/background[]/blocked_s` | those answered by this task's own return: the rider sent nothing while it was out. A rider still reading a reply counts here too |
| `/session/agents/coordinator/background[]/other_s` | those answered by another task's return |
| `/session/agents/coordinator/background[]/working_s` | the rest of the window: the coordinator's own model and tool time |

Checks come in three kinds, kept apart:

1. **Derived from the specification**: reusable and mostly deterministic.
   Most of them are `validate-plan` checks already.
2. **Derived from a failure**: a narrow assertion on one observed mistake,
   citing the finding it closes: a step's `must` in an L1 scenario (§ 6), a
   property (*The shared graders*) or an L0 test.
   A lesson in [trip-planning/lessons.md](../../trip-planning/lessons.md) still lands
   where it says it must.
3. **Open-ended quality judgement**: exploratory, and done by a person, until
   its criteria are clear enough to automate. A model grader is not trusted
   before it has been tested against known-good and deliberately bad output,
   with the owner's rankings as that calibration
   ([Anthropic, demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)).

**A failure is not re-run until it passes.** A model-dependent test records
its first attempt, and where a bounded retry is part of the workflow, how that
retry did.
