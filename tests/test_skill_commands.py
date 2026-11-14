"""Every command SKILL.md shows is one the CLI accepts, read off the parsers.

docs/plan/slice-7g.md task 9: the skill's command lines must not drift from the
CLI. Generating them from `--help` would drop what the hand-written lines
carry — the run-relative paths and the `--phase` a step uses are rules — so
the parsers check the lines instead: each `uv run gpx-to-trip` line names a
real subcommand, passes its required options and positionals, and uses only
flags that subcommand has. A flag named in the skill's prose has to exist on
some subcommand. A renamed command or flag fails here rather than in a run.
"""

from __future__ import annotations

import argparse
import re
import shlex
from pathlib import Path

from gpx_to_trip import cli

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".claude" / "skills" / "plan-trip" / "SKILL.md"


def _subparsers() -> dict[str, argparse.ArgumentParser]:
    parser = cli._build_parser()
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return dict(action.choices)
    raise AssertionError("the CLI has no subcommands")


def _command_lines(text: str) -> list[str]:
    """Each `uv run gpx-to-trip ...` line inside a fenced block, continuations joined."""
    lines: list[str] = []
    in_block = False
    pending = ""
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.startswith("```"):
            in_block = not in_block
            continue
        if not in_block:
            continue
        if pending:
            pending += " " + stripped.rstrip("\\").strip()
            if not stripped.endswith("\\"):
                lines.append(pending)
                pending = ""
        elif stripped.startswith("uv run gpx-to-trip "):
            if stripped.endswith("\\"):
                pending = stripped.rstrip("\\").strip()
            else:
                lines.append(stripped)
    return lines


def problems(line: str, subparsers: dict[str, argparse.ArgumentParser]) -> list[str]:
    """What is wrong with one command line, against the parsers; empty if nothing."""
    tokens = shlex.split(line)[3:]
    if not tokens or tokens[0] not in subparsers:
        return [f"{line!r}: no subcommand {tokens[0] if tokens else ''!r}"]
    parser = subparsers[tokens[0]]
    options = {opt: action for action in parser._actions for opt in action.option_strings}
    positional = [a for a in parser._actions if not a.option_strings]
    found: list[str] = []
    seen: set[str] = set()
    positionals = 0
    index = 1
    while index < len(tokens):
        token = tokens[index]
        if token.startswith("--"):
            name = token.split("=", 1)[0]
            action = options.get(name)
            if action is None:
                found.append(f"{line!r}: {tokens[0]} has no {name}")
            else:
                seen.add(action.dest)
                if action.nargs != 0 and "=" not in token:
                    index += 1
        else:
            positionals += 1
        index += 1
    for action in parser._actions:
        if action.option_strings and action.required and action.dest not in seen:
            found.append(f"{line!r}: {tokens[0]} requires {action.option_strings[0]}")
    if positionals != len(positional):
        found.append(
            f"{line!r}: {tokens[0]} takes {len(positional)} positional argument(s), "
            f"the line passes {positionals}"
        )
    return found


def test_every_command_line_in_the_skill_parses() -> None:
    subparsers = _subparsers()
    lines = _command_lines(SKILL.read_text(encoding="utf-8"))

    assert lines, "SKILL.md shows no command lines"
    found = [problem for line in lines for problem in problems(line, subparsers)]
    assert not found, "\n".join(found)


def test_every_flag_the_skill_names_exists() -> None:
    known = {
        option
        for parser in _subparsers().values()
        for action in parser._actions
        for option in action.option_strings
    }
    named = set(re.findall(r"`(--[a-z][a-z0-9-]*)", SKILL.read_text(encoding="utf-8")))

    assert named - known == set(), f"flags SKILL.md names that no subcommand has: {named - known}"


def test_a_line_with_a_wrong_flag_is_caught() -> None:
    subparsers = _subparsers()

    assert problems("uv run gpx-to-trip propose-stages --run r", subparsers) == []
    assert problems("uv run gpx-to-trip propose-stages --run r --no-such-flag", subparsers)
    assert problems("uv run gpx-to-trip propose-stages", subparsers)
    assert problems("uv run gpx-to-trip no-such-command --run r", subparsers)
