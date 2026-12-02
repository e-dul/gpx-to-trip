"""The procedure and the research worker's contract name no issue code, command or flag.

docs/documentation.md § What belongs where, test 1: a sentence that names a
subcommand, a flag or an issue code belongs to the skill, which maps the
procedure's concept onto it and cites the same id. The issue codes are read
from `src/` (every `code="..."` literal), the commands and flags from the CLI's
parsers, so a code added to the package is checked without a list kept here.
Response keys and model fields cannot be told apart mechanically — a model
field is allowed where the data contract is the subject — and stay review.
"""

from __future__ import annotations

import argparse
import re

from helpers.paths import REPO_ROOT as ROOT

from gpx_to_trip.cli import app as cli

DOCUMENTS = (
    *(
        path.relative_to(ROOT).as_posix()
        for path in sorted((ROOT / "docs" / "trip-planning" / "procedure").glob("*.md"))
    ),
    "docs/trip-planning/research-worker.md",
)
CODE_LITERAL = re.compile(r'\bcode="([a-z][a-z0-9_]*)"')
FLAG = re.compile(r"(?<![\w-])(--[a-z][a-z0-9-]*)")


def _issue_codes() -> set[str]:
    return {
        code
        for path in (ROOT / "src").rglob("*.py")
        for code in CODE_LITERAL.findall(path.read_text(encoding="utf-8"))
    }


def _commands() -> set[str]:
    parser = cli._build_parser()
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return set(action.choices)
    raise AssertionError("the CLI has no subcommands")


def _word(name: str) -> re.Pattern[str]:
    """A name as a whole token; one without a hyphen or an underscore only in backticks.

    `schema` is a command and an English word, so prose saying "its schema" is
    not a command named.
    """
    if "-" in name or "_" in name:
        return re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])")
    return re.compile(rf"`{re.escape(name)}\b[^`]*`")


def names_in(text: str, codes: set[str], commands: set[str]) -> list[str]:
    """Each `line: name` in ``text`` that is an issue code, a command or a flag."""
    patterns = [(name, _word(name)) for name in sorted(codes | commands)]
    found: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        named = [name for name, pattern in patterns if pattern.search(line)]
        named += FLAG.findall(line)
        found += [f"{number}: {name}" for name in named]
    return found


def test_the_procedure_and_the_worker_contract_name_no_code() -> None:
    codes, commands = _issue_codes(), _commands()
    found = [
        f"{name}:{hit}"
        for name in DOCUMENTS
        for hit in names_in((ROOT / name).read_text(encoding="utf-8"), codes, commands)
    ]
    assert not found, (
        "An issue code, command or flag in a harness-free document. Keep the concept "
        "and its id there and move the mapping to the skill's step "
        "(docs/documentation.md § What belongs where, test 1):\n" + "\n".join(found)
    )


def test_the_sets_are_read_and_a_name_is_caught() -> None:
    codes, commands = _issue_codes(), _commands()

    assert {"only_service_removed", "settle_not_carried"} <= codes
    assert "propose-stages" in commands
    assert names_in("comes back as `only_service_removed`", codes, commands) == [
        "1: only_service_removed"
    ]
    assert names_in("run propose-stages --buffer-minutes 10", codes, commands) == [
        "1: propose-stages",
        "1: --buffer-minutes",
    ]
    assert names_in("a pre-propose-stages-step — or an em dash -- here", codes, commands) == []
    assert names_in("described by its schema", codes, commands) == []
    assert names_in("read `schema --model x`", codes, commands) == ["1: schema", "1: --model"]
