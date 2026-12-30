"""The environment a planning session runs in: its tools, its sandbox, what it may not read.

    uv run python scripts/runtime/planner_session.py tools|allowed|settings

One source for the launcher a rider starts (`plan_trip.sh`), the web UI's
server (D-120) and the trial runners that start the same session headless
(testing § 5, § 13), so a smoke run measures the session a rider gets:

- **the tools**: the 7 planning tools, `Agent` and the web (`TOOLS`); a
  planner trial takes the first 7 only (`PLANNING_TOOLS`);
- **the skills**: `plan-trip` alone (`SKILLS`), in the sessions the trial
  runners and the web UI start;
- **the model and effort** where none is given (`MODEL`, `EFFORT`);
- **the sandbox**: Bash in it, no unsandboxed command, uv's cache writable
  (testing § 12), and the network open to any host (`DOMAINS`): the
  prefetch opens each candidate's own website (D-80), whose domain no list
  names in advance, and an unlisted host is a prompt per domain in a
  rider's session and a silent failure in a headless one;
- **what it may not run**: the development commands writing the store of
  local facts (`DEVELOPMENT_COMMANDS`, D-101);
- **what it may not read** (`denied`): every other project's transcript
  folder and every other project's scratch; in its own, every transcript
  and every session's scratch already there when it starts, the development
  sessions' among them. Its own transcript stays readable, since the skill's
  close exports the dialogue from it: a new session's is made after, and a
  resumed one's is left out by its id. Each is denied to
  Bash by the sandbox and to Read, Grep and Glob by a permission rule.

`tools` prints the tools comma-separated; `allowed`, those approved without
asking; `settings`, the settings for the repository root as JSON, for
`claude --settings`.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PROJECTS = Path.home() / ".claude" / "projects"
SCRATCH = Path(f"/tmp/claude-{os.getuid()}")
PLANNING_TOOLS = ["Bash", "Read", "Write", "Edit", "Glob", "Grep", "Skill"]
TOOLS = [*PLANNING_TOOLS, "Agent", "WebSearch", "WebFetch"]
# The file tools that write. Never pre-approved: an allowed tool is approved for any
# path, and the sandbox binds Bash only. Left to `acceptEdits`, they are approved in
# the working directory, and elsewhere asked for, which a headless session refuses.
WRITING_TOOLS = ("Write", "Edit")


def allowed(tools: list[str]) -> list[str]:
    """Which of a session's ``tools`` are approved without asking (testing § 12)."""
    return [tool for tool in tools if tool not in WRITING_TOOLS]


# The one skill a planning session lists: the project's development skills and Claude
# Code's own would otherwise sit beside it (23 in a trial's listing, 2026-12-16). The
# Agent SDK's `skills` filter only; the CLI has no flag for it, so the launcher's
# interactive session still lists them all.
SKILLS = ["plan-trip"]
# As `plan_trip.sh`'s defaults (owner, 2026-12-29).
MODEL, EFFORT = "sonnet", "high"
# Any host: a bare "*" allows every host and leaves `deniedDomains` in force (checked
# on Claude Code 2.1.332, 2026-11-30); the sandbox's filesystem rules are unchanged.
DOMAINS = ["*"]


def project_folder(path: Path) -> str:
    """The harness's transcript folder name for a working directory (testing § 11)."""
    return str(path).replace("/", "-").replace(".", "-")


def sandbox_settings(denied: list[Path], domains: list[str]) -> dict:
    """The sandbox, as settings: network to ``domains`` only, the denied paths unreadable,
    uv's cache writable, and no session at all where it cannot start (testing § 12)."""
    return {
        "sandbox": {
            "enabled": True,
            "failIfUnavailable": True,
            "autoAllowBashIfSandboxed": True,
            "allowUnsandboxedCommands": False,
            "network": {"allowedDomains": list(domains)},
            "filesystem": {
                # Plain paths: the sandbox ignores a glob here.
                "denyRead": [str(p) for p in denied],
                "allowWrite": [str(Path.home() / ".cache" / "uv")],
            },
        }
    }


def read_rules(denied: list[Path]) -> list[str]:
    """The permission rules refusing Read, Grep and Glob each path: a folder's contents, a file."""
    return [f"Read(/{p}/**)" if p.is_dir() else f"Read(/{p})" for p in denied]


def denied(
    cwd: Path, projects: Path = PROJECTS, scratch: Path = SCRATCH, resumed: str | None = None
) -> list[Path]:
    """What a session started in ``cwd`` may not read: the module's docstring.

    ``resumed``: the id of the session taken up again, whose own files stay readable.
    """
    own = project_folder(cwd)
    kept = {resumed, f"{resumed}.jsonl"} if resumed else set()
    paths: list[Path] = []
    for root, files_too in ((projects, True), (scratch, False)):
        if not root.is_dir():
            continue
        for entry in sorted(root.iterdir()):
            if entry.name == own and entry.is_dir():
                paths += [
                    p
                    for p in sorted(entry.iterdir())
                    if p.name not in kept and (files_too or p.is_dir())
                ]
            elif entry.is_dir():
                paths.append(entry)
    return paths


# The development commands a planning session never runs: they write the store of
# local facts, which grows by a reviewed extraction only (D-101).
DEVELOPMENT_COMMANDS = ["save-local-facts", "merge-local-facts"]


def command_rules(commands: list[str] = DEVELOPMENT_COMMANDS) -> list[str]:
    """The permission rules refusing each command to Bash, called through uv or directly."""
    return [
        rule
        for command in commands
        for rule in (f"Bash(uv run gpx-to-trip {command}:*)", f"Bash(gpx-to-trip {command}:*)")
    ]


def launch_settings(
    cwd: Path = REPO,
    projects: Path = PROJECTS,
    scratch: Path = SCRATCH,
    resumed: str | None = None,
    also_denied: Sequence[Path] = (),
    domains: Sequence[str] = DOMAINS,
) -> dict:
    """The settings a rider's session runs under: the sandbox, live, the read rules, and the
    development commands refused. ``also_denied`` and ``domains``: a trial's narrower session."""
    paths = [*denied(cwd, projects, scratch, resumed), *also_denied]
    return {
        **sandbox_settings(paths, list(domains)),
        "permissions": {"deny": [*read_rules(paths), *command_rules()]},
    }


def main(argv: list[str]) -> int:
    if argv == ["tools"]:
        print(",".join(TOOLS))
    elif argv == ["allowed"]:
        print(",".join(allowed(TOOLS)))
    elif argv == ["settings"]:
        print(json.dumps(launch_settings()))
    else:
        print("usage: planner_session.py tools|allowed|settings", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
