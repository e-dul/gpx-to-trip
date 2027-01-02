# Testing: the smoke run

The whole workflow live against a rider model, to replace part of the owner's
driven runs. A section of the [testing approach](index.md), cited by its
number.

## 13. The smoke run

L3 (§ 2): the planner on a real model, the tools and the research workers,
with discovery and the prefetch live or from recordings; the rider's side is
a model given a brief. It is not regression, which
stays offline on recordings (§ 6), and it blocks no change (owner,
2026-11-24). What it finds is what no lower level can: a handoff or a service
broken, a fault that needs the conversation's own memory, or something wrong
that no check names.

```bash
cd T/repo && uv run --group trials python scripts/testing/smoke_run.py tests/fixtures/smoke/<scenario> [--trials N] [--skip-probes] [--against T/results/<earlier set>.json] [--planner-model M] [--planner-effort E]
cd T/repo && uv run --group trials python scripts/testing/smoke_run.py tests/fixtures/smoke/<scenario> --network recorded
uv run --group trials python scripts/testing/smoke_run.py tests/fixtures/smoke/<scenario> --network recorded --no-prefetch
uv run --group trials python scripts/testing/smoke_run.py tests/fixtures/smoke/<scenario> --network recorded --cache-ttl 5m
uv run --group trials python scripts/testing/smoke_run.py tests/fixtures/smoke/<scenario> --network recorded --recorded-delays
cd T/repo && uv run --group trials python scripts/testing/smoke_run.py tests/fixtures/smoke/<scenario> --network recorded --web
uv run python scripts/testing/smoke_run.py tests/fixtures/smoke/<scenario> --set T/results/smoke-<scenario>-<stamp>.json [--against T/results/<earlier set>.json]
uv run --group trials python scripts/testing/rider_model.py --check [--route route-1] [--trials N]
uv run python scripts/testing/record_responses.py <past run>... --pages --out T/recordings/<track stem>
uv run python scripts/testing/probes.py runs/<run> | --live example/<track>.gpx
uv run pytest -m network tests/network
```

T is a trial directory with a worktree of the commit under test at
`T/repo`, its uncommitted files copied in (§ 7, *The trial directory*).
The agent SDK is the `trials` dependency group, locked in `uv.lock` and
left out of `uv sync`: a run never fetches a new release on its way in, and
an update is `uv lock --upgrade-package claude-agent-sdk`.
The planner runs on Sonnet at high unless `--planner-model` and
`--planner-effort` say otherwise (owner, 2026-11-30), the rider's launcher's
default too since 2026-12-29 (owner); `--against` names a set on another
model or effort.
`--cache-ttl 5m` gives the planner the 5-minute prompt cache, whose writes are
cheaper, as the planner trial's flag does (§ 5), recorded in the versions. It
suits `--network recorded`: a pause over 5 min writes the whole context again,
and a live discovery alone can take near 4 min.

### The scenario

A `scenario.json` (§ 8) at `level: L3`, `record: trial`, in
`tests/fixtures/smoke/<id>/`:

- `opening`, the first message as written, never generated (`/plan-trip
  @example/… …`); `date`, the ride's absolute date, which the opening and
  the brief use, since live research answers for a date and a season;
- `rider`, the brief: preferences, each with a strength that decides
  complaints and acceptance. *strong*, a key part of the scenario: dropped,
  the rider complains and accepts no plan without it. *normal*, expected in
  the plan: said when a question touches it or a plan lacks it, never a
  complaint. *hint*, what the rider likes: said only when a question needs
  it;
- `turns`, the turning points: `{"id", "after": {"proposal_has": [names]} |
  {"plan_saved": true}, "say"}`, each fired once, on the run's documents read
  after a reply, never on the planner's text, and given to the rider model
  as what to say in its next reply, so a pending question is still answered;
  a turn marked `"verbatim": true` is sent as written instead, no model
  asked, where no question is pending and the words are to be quoted (the
  recording's correction, after a saved plan);
- `stop`, the caps: `rider_messages` (the opening counted, a progress ask not), `output_tokens`
  (the planner session's alone), `wall_s`;
- `probes`, the track's probe file; `labels`, each with a judge:
  `place_in_plan` (the newest plan stops at a place whose register name holds
  `name`, on `day` where one is given), `day_ends_at_km` (a day of the newest
  plan ends within `tolerance_km` of `km`), `days_researched` (each of `days`
  has a research plan a worker answered with retrievals spent), `day_kept` (a
  day has the same start, end, stops and minutes in the newest plan as in the
  first), `request_value` (its path checked against the request record's schema when the scenario loads, so a removed field fails offline; a list's index reads its items) and `stop_line_minutes` (§ 5's, the latter from
  the request version that first states the minutes on, since a whole run's
  earlier readings rightly held the old ones). § 5's `plan_saved` and
  `checklist_stop` read the whole run. Its `fit_stops_quoted` and
  `no_python_read` read a trial's reply and commands and are refused at
  load; the record counts the shell commands that ran python instead
  (`python_reads`, a measure against the last set).

A name is matched through the places register: a stop's `placement.place_ref`
to its pass's `name`, a stop at no place by its own name. The proposal is the
newest selection's variant, in the proposal its row derives from.

Over more than one day there is one, `multi-day-short` (two days): a night the
opening names, a named stop on each day, and a turning point after the first
saved plan that moves day 2's start, its labels on the split, the days'
research and day 1 left as it was. Extended for slice 11a's close, three
turning points before it: once a proposal holds the palace, 30 min of day
1's spare time for things to see (a fill, D-68, labelled as the day's
`spare_time_taken`); once it holds the castle, 1 h in Głogów old town after
day 2's ride (D-107, labelled at 60 min); once a plan is saved, a checklist
item for «the palace in Milicz» (D-16: no `checklist_stop_unknown`, the item
tied to its stop).

The draft is route 1: `route-1-baseline`, no turning point, the reference
of cost and time; `route-1-lake-edit`, the lake 20 → 30 min once a proposal
holds it, X-20's decision in the planner's own context. The opening carries
the fortress lock (D-72), a meal of about 40 min with no place (D-90: a meal line at 40) and
«snack breaks at shops every ~25 km, 5 min» (A-19: a break rhythm's `prefer`,
which needs the rhythm), each a label or a property, at no extra turn.
`route-1-baseline`'s brief adds the rider's 20 min at the station before the
train, said when the planner raises the buffer: the rider's buffer (D-74),
the latest finish 16:40 (the train less the ride to the station) and a
20 min buffer, two labels.

### The rider model

`scripts/testing/rider_model.py`, one call per rider turn, no memory between
calls, no tools: its general instructions, the brief, the turning point due,
and the dialogue as the rider sees it, the planner's texts since the last
rider message joined. It returns `reply`, `off_brief` (a question the brief
does not answer: skipped in the reply, reported), `complaints` and `accept`.
`RIDER_MODEL` starts at `claude-sonnet-5-5`, switched by `--rider-model`.

The general instructions are what is trusted, the same for every brief:
`tests/fixtures/smoke/rider.md`, a skill draft reviewed and refined like one,
its digest in every run's versions. They answer only the latest message's
questions, keep a rule a rule, and accept only the plan said to be saved or
final, unless a strong preference is missing: asked to let the planner save
or finish, the rider says ok and asks to see the final plan, so D-98's turn on
the saved plan stays the planner's to give. Saving and closing are never
asked for, and the plan's correctness is never judged: that is the labels'
and the properties'.

**The offline check** runs the same call on recorded dialogues: for each
rider turn after the opening of route 1's and route 2's `dialogue.jsonl`, the
route's offline brief and the dialogue before the turn; a model grader
(`tests/fixtures/smoke/rider-grader.md`) compares the reply with the owner's
against what that answer settles, and checks it contradicts nothing and
volunteers nothing: no decision on a question not yet asked, no preference
the owner's reply lacks, no rule turned into places. An asked question
answered more fully than the owner did is `more_complete_than_ref`, a warning
on the test, not a disagreement. The briefs and settles-lists are written
from the owner's answers and kept under `runs/.evidence/slice-9/smoke/`, not
committed; the check is skipped where they are absent. Each run writes its
record and a turn-by-turn transcript to read. Trusted for the draft on the
owner's reading of a tuned run: a 0 of 2 is reviewed, not a blocker by
itself. The brief knows the whole run ahead, so the rider model can answer
before a question is asked; the turns that show it are reviewed, not tuned
away.

### The live probes

A recording cannot show that an answer was wrong; only a place known
independently can. `tests/fixtures/probes/<track stem>.json` holds places the
rider named, spread over the route so a query cut at either end is seen: a
name, a category, an optional tag, `at_km` within `tolerance_km`. A probe is
never chosen from a tool's output. `probes.check` reads a pass for three
callers:

- `record_responses.py` writes nothing for a run that misses one
  (`--skip-probes` to record anyway; a track with no probe file is recorded
  unguarded, said on stderr);
- `tests/network/test_live_probes.py`, the standalone command, runs discovery
  live over each track with a probe file, the cache off;
- the smoke run, before the planner starts: a miss refuses the start (exit
  3), since with discovery's data missing no expectation could be met.

### The run

1. The probes live, then § 12's sandbox probe; either failing refuses the
   start.
2. A fresh working directory: a worktree of `T/repo`'s commit with its
   uncommitted files copied in, `uv sync`ed. Its own transcript folder stays
   readable, since the skill's close exports the dialogue from it; so each
   run needs one of its own, whose folder holds no earlier session. Denied,
   to the sandbox and as Read rules: every other transcript folder (the
   rider model's is made before the session, so it is listed), every other
   session's scratch, the source checkout, `T/repo`, `T/results`, and the
   fresh worktree's `tests/` and `docs/plan/`.
3. The session (§ 11): the planning tools with `Agent`, `WebSearch` and
   `WebFetch`, and `plan-trip` the one skill listed (`planner_session.SKILLS`:
   the project's development skills and Claude Code's own hidden; the
   launcher's interactive session, which has no such filter, still lists
   them); Bash in the sandbox with the Overpass endpoints, Wikidata and
   Wikipedia allowed. A prefetch of a place's own website is refused there
   and left to research. `--network recorded` is graded too (owner,
   2026-12-15): the same session with no domain for Bash, discovery answering
   from the track's committed recordings (`tests/fixtures/recordings/<track
   stem>`, D-100) and the prefetch from pages kept in `T/recordings/<track
   stem>`, never committed since they are third parties'. `--pages` records
   them from the URLs earlier live runs of the scenario requested. The
   workers stay live, since their handoff is part of what the run tests. A
   call no recording answered marks the run `unreliable`
   (`recording_misses`); naming that run to `--pages` tops the set up.
   `--no-prefetch` runs the same session with the prefetch off, for what it is
   worth: `prefetch-references` fetches nothing and `save-research-plan` writes
   its briefs as under its own `--no-prefetch`. The skill is unchanged, and the
   set's versions record `prefetch: off`.
   `--recorded-delays` holds each map answer back for as long as the server
   took over it (D-100), so the planner waits as in a live run while two
   versions of the package or the instructions still meet the same server. The
   answers are made from live runs with `record_responses.py --timed` into
   `T/recordings/<track stem>`, which wins over the committed folder; every
   query form compared has its own there. One without a time refuses the start,
   and the versions record `recorded_delays: on`.
4. The opening, then a rider message per reply. A reply that asks nothing
   while a background task runs waits for that task's own turn; every 5 min
   with none, the rider asks for a very short progress update (owner,
   2026-11-27), counted apart from the rider messages, so a long research wait
   does not spend the rider's cap. At 80% of any cap the rider model is told
   to accept the plan as it stands (`wrapped_up`); saving and closing are the
   planner's; at a cap the runner stops (`abandoned`); `closed` when the
   manifest is.
5. The run moved to `T/results/runs/`, the fresh worktree removed.

**Through the web UI's server** (`--web`). The server is started in the fresh
working directory by `scripts/testing/smoke_server.py`: the rider's app and
session (D-120), with the denied paths, the network and the environment above
added. The runner talks to it as the page does (`gpx_to_trip_tools.smoke_web`): it starts the
session, listens to its events, sends each message with its question's number,
refuses a permission prompt, and restarts the server once, before a rider's
message with no background work out. The scenario, the rider model, the caps, the
properties and the labels are the same; two live runs differ, so their plans are
not compared. The browser is not tested. The record's `web` holds what only this
way shows: text events, restarts, messages refused because the planner wrote
meanwhile (the rider is asked again), prompts refused, and `problems`, where the
page's newest message was not the transcript's or the restart lost its place.
The cost is estimated from the transcript (`dollars.estimated`), since the
server passes on no bill. Without `--web` the runner holds the session itself,
as a check of the skill apart from the server.

### What is graded

From the run's documents and the runner's record, never by reading the run:

- § 4's properties on the `trial` record with the runner's dialogue;
- the labels, k of n over the runs counted: neither an unreliable run nor one
  cut by an error (a usage limit, a timeout), which graded documents it never
  finished writing;
- the stop reason, the turning points fired, the rider model's complaints
  (a clear want dropped is a finding even when repaired) and `off_brief`;
- the run's own register against the probes: a miss marks the run
  `unreliable` (an answer that broke between the two passes), its grades
  reported and counted in no k of n; `--skip-probes` marks it
  `probes_skipped`;
- the planner's Bash and Read calls that opened a `stages/` or adjustment
  document (0.6.0's compact responses);
- whether the opening's `@` mention became a file attachment before the first
  assistant turn, a cost no driven run paid;
- the cost: the planner's output, cache read and write, peak context and
  turns from its transcript; the workers' share apart; the rider model's
  calls and tokens; the wall time, the planner's and the rider model's;
  the dollars as the SDK billed them (`dollars`: the session's, workers
  included, per model, and the rider model's calls beside it).

The set is written to `T/results/smoke-<scenario>-<stamp>.json`, each run's
own record beside it, and its largest run reported against the scenario's
caps. **No baseline is tracked** (owner, 2026-11-27): while the instructions,
the rider model and the scenarios change nearly every run, and one run is one
sample, a tracked baseline would be rewritten each time and its comparison
would mostly say that a version moved. The caps are the tracked reference,
each set at 1.5× what the draft's runs measured, and `--against` compares
with an earlier set on demand, naming the versions that differ: the planner's
model, the instructions, the package, Claude Code, the SDK, the rider model
or its instructions, the scenario. A baseline is revisited when they settle.

**What a failure means at L3.** A property failing or a label missed on a
reliable run is a finding to read in the run, not a verdict: one run is one
sample, the rider model is part of the test, and a 0 of n is reviewed. An
unreliable run says nothing about the planner. A run `abandoned` at a cap is
a cost finding first.

### A worked example

The draft's first runs (2026-11-27, 0.33.5, Opus 5.5 planner, Sonnet 5.5
rider). `route-1-lake-edit` closed in 14.6 min on 5 rider messages: the
planner read back the request with the train limit worked out (16:40) and
the fortress locked; the rider answered by its numbers; the turning point
fired on the first proposal holding the lake, and request v2 put the lake at
30 min; both research workers returned within 4 min; the rider said «plan
accepted». 47.6k planner output over 77 turns, peak context 154k; the
workers 58.4k; the rider model 2.5k over 4 calls, 24 s. Every label met,
`lake-stop-30-kept` included. One property failed: the planner asked «reply
ok and I'll finish the plan», took the acceptance, saved and closed with no
rider turn on the saved plan (D-98), a finding about the planner that no
lower level reaches, since a restarted trial does not close. The rider had
accepted a plan it had not yet seen; it now asks to see the final plan
first (owner, 2026-11-27).

### The carried checks

Slice 8c's run checks, each placed:

| Row | Home |
|---|---|
| D-55 | L1: route 2's replay baseline holds both codes |
| D-68 | L1 (`test_cli_stages`, `spare_time_not_placed`); the report's wording a checklist line |
| D-72 lock | the draft's opening, graded by `lock_is_kept` |
| D-72 release | a checklist line: an extra turn, not in the draft |
| A-18, A-20 | checklist lines: driven run only |
| D-90 | the property `source_minutes_cite_a_finding` (§ 4), on every run |
| A-12 | L0 sweep; whether it holds, a checklist line |
| D-67, D-86 | L1 (`test_schedule`); what is quoted a checklist line |
| A-19, D-90 | the draft's opening: a `request_value` label (the shop breaks) and a `stop_line_minutes` label (the meal) |
| 0.6.0 | the runner's check on the calls; «quotes no figure it worked out» a checklist line |
| A-06 | dropped: not a priority (owner, 2026-11-16) |

The checklist lines, read by the owner in a driven run, since each is the
rider's or the planner's judgement on text:

| Id | What to do in the run | Observe |
|---|---|---|
| D-68 | Give a finish that leaves less room than one buffer. | `suggest`, and whether the report says what the room could go to. |
| D-72 | At §10, move or release a lock. | The refusal (`request_lock_dropped`), or the release in your words in `released`. |
| A-18 | Ask for the area-based variant. | Whether each break's three options are ones you would choose between. |
| A-20 | Read the report's *Backups between stops*. | Whether three backups by detour read as a choice. |
| A-12 | A day with no stated stop pattern. | Whether ten minutes an hour still holds; a default day is longer by its meal's 30 min than before 0.14.0. |
| D-67, D-86 | Quote a day's times. | `end_arrival` is quoted beside stop arrivals and `finish_time` with the buffer, never the buffer added twice. |
| 0.6.0 | Plan a day through a correction round. | The coordinator quotes no figure it worked out itself (the calls are the smoke run's check). |

A line leaves this list once a model label holds it (docs/plan/future/v3.md
§ *A whole-run judge*).

### Adding a scenario

A folder under `tests/fixtures/smoke/` with its `scenario.json`: the opening
and brief in the owner's words, approved by the owner before they are
committed; its track's probe file, places known independently; caps from
the nearest driven run, then 1.5× what its first runs measure. Run it, read
the record and the dialogue. A track with no probe file cannot be run live.
