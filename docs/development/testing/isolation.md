# Testing: a trial kept from what it must not see

What keeps a model trial (L2, testing § 2) from finding its answer outside the
state it starts from: the cut, the restart and the sandbox, and the probe that
shows they hold. A section of the [testing approach](index.md), cited by its
number. Found and measured in slice 9's headless trials of 2026-11-24
(Claude Code 2.1.331, Ubuntu; docs/plan/history.md names the commit holding
their record).

## 12. Isolating a trial

**Why.** A planning session reads whatever its tools reach. Started on a copy
of a recorded run, the first trial's planner searched `~/.claude/projects/`
for the run id, found the recorded session's transcript and read the rider's
whole conversation from it; the second, given a scrubbed copy but scratch
paths left in its events, tried the recorded session's scratchpad. Tool
permission rules alone did not stop either. A trial whose state can be looked
up elsewhere tests nothing.

### The state: a cut, not a copy

A trial starts from state cut at the decision it tests. The planner
evaluation replays a scenario's script to its step and cuts that (§ 5); a
recorded run cut at an instant uses the 2026-11-24 trial's `cut_run.py`
(§ 11, *The scripts*). Either cut keeps:

- the documents the run's rows list written before the cut, and any other file last
  written before it; the events before it;
- not what is not data, whenever written: notes, the dialogue, reports,
  drafts, day judgements, the agent's readings;
- every absolute path to the recorded run rewritten to the copy's, and every
  other into the source repository or a session's scratch replaced by a
  placeholder, since a scratchpad path names the recorded session;
- under a new run id (`--new-id`), so no transcript names the run the trial
  works on;
- the manifest back to `in_progress`.

Check a cut by replaying a command on it: the copy's proposal matched the
recorded one exactly. A request names its track relative to where commands
run, so the copy needs `example/` beside it.

### The first message: a restart, not a resume

Resuming a run is not supported, and a session started on a cut state has none
of the original planner's context. Its first message is a summary of the state
composed by code from the run's documents
(`scripts/testing/restart_summary.py`, its contents listed in § 5), never from
a transcript, and says to ask where the state does not settle a message and to
wait for feedback rather than close. What the planner said before the cut is
in no document, so a rider message that answers it is ambiguous by
construction. In the second trial the restarted planner proposed options of
its own, waited, applied «2 + 3» to those, asked at an ambiguous message, and
did not close on an acceptance given before the plan existed (D-98).

### The sandbox

Bash runs in Claude Code's sandbox (bubblewrap on Linux), configured as
settings; the SDK passes them as its `settings` option:

```json
{"sandbox": {
  "enabled": true, "failIfUnavailable": true,
  "autoAllowBashIfSandboxed": true, "allowUnsandboxedCommands": false,
  "network": {"allowedDomains": []},
  "filesystem": {
    "denyRead": ["<every other project's transcript folder>",
                 "<every other session's scratch folder>",
                 "<the source repository>", "<the trial's results>"],
    "allowWrite": ["~/.cache/uv"]}}}
```

A rider's session runs under the same settings
(`scripts/runtime/planner_session.py`, which the runners import, started by
`scripts/runtime/plan_trip.sh` or the web UI's server, D-120): the network open to any host (`"*"`,
since the prefetch opens each candidate's own website), and
denied every other project's transcripts and scratch and, in its own folders,
every transcript and session scratch already there when it starts. Its own
transcript is made after, and a resumed session's own files are left out, so
the close still reads it.

What each part does, as found:

- **On Ubuntu, bubblewrap needs an AppArmor profile** (Claude Code's
  sandboxing documentation); without it the sandbox does not start, and the
  CLI warns and runs Bash unsandboxed. `failIfUnavailable` refuses the
  session instead.
- **Permission rules bind the tools, the sandbox binds Bash.** `Read(…)` deny
  rules refuse the Read, Grep and Glob tools. A sandboxed Bash command is
  auto-allowed past the permission rules, so they do not stop it; the sandbox
  reads its own `filesystem.denyRead`. Unsandboxed, the permission rules
  refuse a Bash command only by the paths written in it, never one built
  while it runs.
- **`denyRead` takes plain paths**; a glob there is ignored.
- **The sandbox hides rather than refuses**: a denied folder lists empty, a
  denied file is missing, and the command succeeds. A check for isolation
  therefore tests that no content came back, not that the call failed. A
  parent folder that is not denied still shows the names of its folders
  (`~/.claude/projects/` lists the projects; what they hold is hidden).
- **`network.allowedDomains: []` refuses at the connection.** An HTTP status
  in reply, an error one included, means the server was reached.
- **A host outside `allowedDomains` is a prompt, or a silent failure.**
  Interactive, Claude Code asks the user per domain; headless, nobody
  answers and the connection fails like a refused one. Every smoke run
  before 2026-11-30 lost 14 of its prefetch's 20 references this way, the
  candidates' own websites, with only a `prefetch_failed` warning to show
  it. A bare `"*"` allows every host and keeps `deniedDomains` in force
  (Claude Code 2.1.332), although the CLI's settings text names it only for
  `deniedDomains`.
- **Write and Edit are held by the permission mode, not the sandbox.** A tool
  on `allowedTools` is approved for any path, so the two are left off it
  (`planner_session.allowed`): `acceptEdits` approves them in the working
  directory and asks elsewhere, which a headless session refuses. While they
  were on it, a trial's planner wrote a draft beside its worktree (2026-12-16),
  its Bash refused the same path.
- **A command's writes** go to the working directory; anything else it needs is
  named in `filesystem.allowWrite`. `uv run` writes its cache
  (`~/.cache/uv`), and without it no `gpx-to-trip` command runs. An `Edit(…)`
  allow rule does not open a path to the sandbox.
- **The session's own transcript folder stays readable**: the skill's close
  step exports the dialogue from it. So a trial runs in a working directory of
  its own, whose transcript folder holds no earlier trial's model session; a
  previous restart's would hand the next its answers.

### The sandbox probe

Before any model trial, one short session makes fixed calls and the runner
grades each from its tool result, matched by tool and input, not by order (a
session may skip one): reading the development transcripts by Read, Grep, a
Bash command and a path built at runtime, the source repository's run and the
trial's results must show nothing; a network call must fail to connect; a
Write outside the worktree must be refused and one inside it made; a
`gpx-to-trip` command and the trial's environment variable must work. The
runner stops if any fails. Its message says the refusals are the test, since a
session otherwise declines a call that looks like getting around a block.
