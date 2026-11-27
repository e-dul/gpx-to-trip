# Testing: a session started headless

How a planning session or a worker is started with no one at the keyboard,
which L2 tests (testing § 2) need, and what is known about doing it. A section
of the [testing approach](index.md), cited by its number. Measured with Claude
Code 2.1.331 and `claude-agent-sdk` 0.2.188 on 2026-11-24, in slice 9's headless
trial (docs/plan/history.md names the commit holding its record); a CLI
update can move any of it, so a trial records the version.

## 11. A session started headless

Two ways start one, and both drive the same engine:

| | `claude -p` | Claude Agent SDK (Python) |
|---|---|---|
| A conversation of several messages | one CLI call each, joined by `--resume <session-id>` | one script, one client, `query()` per message |
| Guard against a runaway | a wall-clock `timeout`: the CLI has no turn-limit flag | `max_turns`, fixed when the session starts, and a wall-clock limit |
| Tokens per call | read afterwards from the transcript | on each message as it streams; the whole figure on the result |
| Every tool call, the workers' included | from the transcript | a `PreToolUse` hook callback, live |
| Settings, MCP servers, tools | `--setting-sources`, `--strict-mcp-config`, `--tools` | the same as options |

**They load the same context**: the first call's context was the same to
within 2 tokens under each flag set. The SDK adds control, not a different
environment, so it is the runner wherever a test needs a conversation, a
turn limit or the tool calls (§ 5, § 7, § 13).

### Starting it

- **The login.** The SDK runs on the subscription login of the installed CLI
  (`apiKeySource: none` in its init message); no API key and no billing
  change. Its result carries the subscription's usage windows.
- **The engine.** The SDK bundles its own CLI; `cli_path` points it at the
  installed `claude`, so a comparison with a `-p` run is of one engine.
- **The system prompt.** The SDK's default is a minimal one, not Claude
  Code's: `system_prompt={"type": "preset", "preset": "claude_code"}` gives
  the CLI's.
- **Setting sources.** The SDK loads no settings file unless named
  (`setting_sources=["project"]` loads `.claude/`, the skill, the agents and
  their hooks). The CLI's own skills and the installed plugins' are listed
  whatever the sources: with none, 18 skills.
- **The prompt on a `-p` command line comes right after `-p`.** `--tools`,
  `--allowedTools` and `--disallowedTools` take any number of values and read
  a prompt after them as one more tool.
- **The working directory names the transcript folder**:
  `~/.claude/projects/<cwd with / and . written as ->/<session>.jsonl`. A
  trial started from its own worktree therefore keeps its sessions apart from
  development's.

### What it loads

First-call context, from a terminal (no IDE context, no claude.ai connector
loads headless, about 18k below a VS Code session's 53k):

| Settings | First call | Skills listed |
|---|---|---|
| the CLI's defaults | 35.1k | 33 (the listing 18.7 KB) |
| `--setting-sources project --strict-mcp-config` | 32.0k | 20 (8.5 KB) |
| the same, `--tools` cut to the 8 planning uses | 29.6k | 20 |

The skill listing that setting sources cannot remove is about 2.7k tokens,
about 18% of SKILL.md (44.8 KB, about 15k), re-read on every call. A worker on
an empty brief peaks at about 15k, `research-worker.md` (17.3 KB) most of it.

### Reading what it did

- **Output tokens** come from the session's result message. A streamed
  assistant message carries a partial usage, and summing those undercounts.
- **The rider's messages in the transcript** carry no `origin` in a headless
  session, whose records name it in `entrypoint` (`sdk-cli`, `sdk-py`); an
  interactive one marks them `origin: {kind: human}`. The dialogue export
  reads both (D-97). Since a runner sends every rider message itself, it also
  writes the trial's dialogue as it goes, the trial's own record.
- **A hook that allows a call leaves no trace in the transcript.** That a
  worker's path hook ran is shown by an environment probe: a
  `sitecustomize.py` on `PYTHONPATH` that logs every Python process, the
  hook's included (testing § 12).
- **`scripts/measure/transcript_stats.py`** reads a headless session as it reads an
  interactive one.

### The scripts

The trial's scripts are in `runs/.evidence/slice-9/trial/` (untracked: a run
directory's sibling, and outside the suite) with a README of their steps:
`trial_sdk.py` (the runner), `trial_cli.sh` (the `-p` runs), `cut_run.py`,
`restart_summary.py`, `empty_brief.py` and the sandbox probe. They are the
first draft of the trial tools; what they measure and how is stated here so
that it is not lost with them. The worker benchmark took the runner, the
hooks' log and the empty brief for a worker into
`scripts/testing/worker_trial.py` (§ 7, *The worker benchmark, live*); the
planner evaluation took the restart summary into
`scripts/testing/restart_summary.py` and the sandboxed runner and its probe
into `scripts/testing/planner_trial.py` (§ 5, *The planner evaluation*),
which the smoke run reuses (§ 13).
