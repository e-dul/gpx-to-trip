"""What a call reads from a run, and what it was built from.

``document_read`` is the document a call reads: the one named, or the run's
newest of a kind (D-43). ``inputs_outside`` is the containment every command
reading a run document applies (D-06d), as rows that
``cli.support.outside_run_issues`` turns into ``input_outside_the_run`` (an
error, for a document only a tool writes) and ``input_not_in_the_run`` (a
warning); the rows are data so this module keeps no dependency on ``Issue``.
``superseded_inputs`` names the documents a document was built from that the
run has since revised (D-45, D-56). Split from :mod:`gpx_to_trip.runs`, which
names and writes the documents these read.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from gpx_to_trip.runs import Run
from gpx_to_trip.types.runs import DocumentRead

# The roles that are *only* ever a document a tool wrote into a run. Such a
# document is addressable (D-43), so one taken from outside the named run is a
# provenance break: the run would record figures read from a schedule or a bins
# table it cannot show.
#
# Everything else is a warning. A document the agent writes by hand -- a
# judgement, a visit -- may legitimately live elsewhere, and nothing here can
# tell a durable path from a temporary one. So can a role whose option carries
# both kinds: ``assemble-day --stops`` takes the match's own document *and* a
# visit the agent wrote, and a severity that had to tell those apart from the
# path alone would need the list of exceptions D-28 names as the diagnostic of
# a judgement wearing a check's clothes.
_TOOL_WRITTEN_ROLES: frozenset[str] = frozenset(
    {
        "bins",
        "day",
        "places",
        "plan",
        # Only `save-request` writes a request record, after reviewing it
        # (D-42). One named from outside the run is another run's request or a
        # draft nothing reviewed, and neither is what this run agreed with the
        # rider.
        "request",
        "research",
        "schedule",
        "sources",
        # Only resolve-stops and save-stop-candidates write one (D-55): a set
        # from outside the run resolved another run's request against another
        # run's pass.
        "stop-candidates",
    }
)


def superseded_inputs(run: Run, relative: str) -> list[dict[str, str]]:
    """Every document ``relative`` was built from that the run has since revised.

    Walks ``derived_from`` transitively from the document's own row and reports
    each document a later revision supersedes, with the newest of that series:
    a plan built on ``request-record-v1`` when the run holds ``-v2`` answers a
    request the rider has since changed. The relation is the rows'
    ``supersedes``, so this needs no clock and no freshness policy (D-45) --
    only what the manifest already says. Whether the newer version matters is
    the agent's to judge (D-56); this says which ones exist.

    A document reached only through the revision that replaced it is not
    stale: a revision lists the version it revises in its own
    ``derived_from``, so a plan on ``stop-candidates-v4`` reaches ``-v3``
    through v4 alone. Its own inputs are still walked, so a
    stale request behind it is still found.
    """
    rows = {row.get("path"): row for row in run.documents() if row.get("path")}
    successor = {
        row["supersedes"]: path for path, row in rows.items() if row.get("supersedes") is not None
    }

    def newest(path: str) -> str:
        while path in successor:
            path = successor[path]
        return path

    def inputs(path: str) -> list[str]:
        return list((rows.get(path) or {}).get("derived_from") or [])

    stale: list[str] = []
    walked: set[str] = set()
    pending = [(relative, path) for path in inputs(relative)]
    while pending:
        parent, path = pending.pop(0)
        replaced_by_parent = (rows.get(parent) or {}).get("supersedes") == path
        if path in successor and not replaced_by_parent and path not in stale:
            stale.append(path)
        if path in walked:
            continue
        walked.add(path)
        pending.extend((path, child) for child in inputs(path))
    return [{"document": path, "superseded_by": newest(path)} for path in stale]


def inputs_outside(
    run: Run,
    inputs: Sequence[tuple[str, str | Path | None]],
) -> list[dict[str, Any]]:
    """The named inputs that are not inside ``run``, each with its severity.

    One check for every command that reads a run document, rather than one per
    command: the rule is the same wherever it applies, and a rule restated per
    tool is one each new tool can word differently or forget.

    Each row carries the role, the path as the caller gave it, and the severity
    ``_TOOL_WRITTEN_ROLES`` implies. The rows are data: the response envelope is
    built from them by the caller, because this module knows nothing of
    ``Issue``.
    """
    try:
        root = run.path.resolve()
    except OSError:  # pragma: no cover - a run that cannot be resolved cannot be written
        return []

    outside: list[dict[str, Any]] = []
    for role, name in inputs:
        if name is None:
            continue
        try:
            inside = Path(name).resolve().is_relative_to(root)
        except OSError:  # pragma: no cover - an unresolvable path is reported as outside
            inside = False
        if not inside:
            outside.append(
                {
                    "role": role,
                    "path": str(name),
                    "severity": "error" if role in _TOOL_WRITTEN_ROLES else "warning",
                }
            )
    return outside


def document_read(
    run: Run,
    kind: str,
    given: str | Path | None = None,
    discriminator: str | None = None,
) -> DocumentRead:
    """The document this call reads: the one named, or the run's newest of ``kind``.

    *Newest* is the highest number of that kind in the manifest -- a defined
    thing now that a document's number is assigned by the run (D-43), rather
    than the first of a sorted glob or the latest modification time, neither of
    which answers *which call*.

    A path the caller named is returned as given and carries the row where the
    run recorded one, so a response can still say what produced it.
    """
    if given is not None:
        path = Path(given)
        relative = None
        try:
            relative = str(path.resolve().relative_to(run.path.resolve()))
        except ValueError:
            relative = None
        row = next((r for r in run.documents(kind) if r.get("path") == relative), None)
        return DocumentRead(path=path, row=row, chosen="named")

    row = run.latest_document(kind, discriminator)
    if row is None:
        return DocumentRead(path=None, row=None, chosen="none")
    return DocumentRead(path=run.path / str(row["path"]), row=row, chosen="newest")
