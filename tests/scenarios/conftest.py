"""The commands' time over the scenario replays and dry runs, reported once at the end.

Every command a scenario or a dry run calls is one a planning run calls too,
answered offline, so its `duration_ms` is the code's own time with no network.
The summary names the slowest commands of the whole session, totals and the
longest call; it fails nothing (testing § 4, *The run benchmark*, has the same
figure per tracked scenario).
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import pytest

TIMES = pytest.StashKey[list]()
SHOWN = 5


def pytest_configure(config):
    config.stash[TIMES] = []


@pytest.fixture(scope="session")
def command_times(request):
    """Record the tool calls of every run under a folder: ``command_times(folder, label)``."""

    def record(folder: Path, label: str) -> None:
        for events in sorted(Path(folder).rglob("events.jsonl")):
            for line in events.read_text(encoding="utf-8").splitlines():
                event = json.loads(line)
                if event.get("kind") == "tool_call":
                    request.config.stash[TIMES].append(
                        (event.get("command", "?"), float(event.get("duration_ms") or 0), label)
                    )

    return record


def pytest_terminal_summary(terminalreporter, config):
    calls = config.stash.get(TIMES, [])
    if not calls:
        return
    totals: dict[str, list] = defaultdict(lambda: [0, 0.0, 0.0, ""])
    for command, ms, label in calls:
        row = totals[command]
        row[0] += 1
        row[1] += ms
        if ms > row[2]:
            row[2], row[3] = ms, label
    whole = sum(row[1] for row in totals.values())
    terminalreporter.section("slowest commands, offline (scenario replays and dry runs)")
    terminalreporter.write_line(
        f"{len(calls)} calls, {whole / 1000:.1f} s inside the commands; the {SHOWN} longest in total:"
    )
    for command, (n, ms, longest, label) in sorted(totals.items(), key=lambda r: -r[1][1])[:SHOWN]:
        terminalreporter.write_line(
            f"  {command:28} {ms / 1000:6.1f} s ({100 * ms / whole:4.1f}%) over {n:3} calls; "
            f"longest {longest / 1000:.2f} s in {label}"
        )
