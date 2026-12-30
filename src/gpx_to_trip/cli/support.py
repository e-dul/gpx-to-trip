"""Shared pieces of the command line interface that read no run.

A call's options as a document's row records them, the progress line of a slow
call, the days a repeatable option names, and the write two commands share of a
worker's result. What a command reads a run through is
:mod:`gpx_to_trip.steps.reading`; the parser and the options every command
shares are :mod:`gpx_to_trip.cli.parsing`. Separate from :mod:`gpx_to_trip.cli`
so a command module can use them without importing the module that imports it.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from typing import Any

from gpx_to_trip.constants.research import WORKER_RESULT
from gpx_to_trip.models.research import WorkerResult
from gpx_to_trip.runs import Run
from gpx_to_trip.types.runs import Document
from gpx_to_trip.utils.text import slug

__all__ = [
    "DAY_OPTION_HELP",
    "asked_days",
    "call_parameters",
    "progress",
    "worker_slug",
    "write_worker_result",
]


def call_parameters(args: argparse.Namespace, *names: str) -> dict[str, Any]:
    """The options that distinguish this call, as a document's row records them.

    The one line that turns a parser's ``Namespace`` into the parameter
    mapping ``Run.write_document`` writes. It lives here rather than in
    ``runs`` because the argparse shape is the command line's, and the helper
    that writes the document must not depend on it.

    An option the parser does not carry is ``None``: unset, which is what a
    reader of the row needs to see rather than a key that is simply absent.
    """
    return {name: getattr(args, name, None) for name in names}


def progress(message: str) -> None:
    """Say what a slow call is waiting on, without touching the response.

    Network calls take tens of seconds each, and a tool that prints nothing
    until it is finished is indistinguishable from one that has hung. This goes
    to stderr so the JSON envelope on stdout stays machine-readable.
    """
    print(f"... {message}", file=sys.stderr, flush=True)


DAY_OPTION_HELP = "The selected variant's day whose newest ranking is read (default: 1)."


def asked_days(given: Sequence[int] | None) -> list[int]:
    """The days a repeatable ``--day`` names, each once in day order; day 1 where none is."""
    return sorted(set(given or [1]))


def write_worker_result(run: Run, result: WorkerResult, derived_from: Sequence[str]) -> Document:
    """Save one worker's result as the next call of that worker's series.

    A numbered call per worker: a result answers its own plan's topic and
    stands beside the worker's earlier ones rather than revising them (D-71).
    The worker is the discriminator, so the name still says who answered.
    """
    return run.write_document(
        WORKER_RESULT,
        result.model_dump(mode="json"),
        directory="workers",
        discriminator=worker_slug(result.worker),
        parameters={"worker": result.worker, "research_plan": result.research_plan_version},
        derived_from=derived_from,
    )


def worker_slug(value: str) -> str:
    """Reduce ``value`` to a lowercase, filesystem-safe slug."""
    return slug(value, "worker")
