"""Run directories, and the naming every document a tool writes goes through.

A run is a directory (D-06) holding its artifacts, ``events.jsonl`` and
``notes.md`` (D-06a, D-06c). No tool names its own output: ``Run.write_document``
names a call's document (D-43), ``Run.write_revision`` a revision (D-44), and
each writes the manifest row with it (D-45), then hands back the path.

``create_run`` makes the directory with ``input/``, ``exports/``, ``workers/``
and the manifest, copies the inputs in and refuses an existing directory; the
write methods create their parent directories, so a run's directories say which
steps ran. ``open_run`` refuses a directory without a manifest. ``close_run``
refuses ``complete`` while ``missing_required_commands`` finds a command of
``REQUIRED_FOR_COMPLETE`` with no successful call, and a document written into
a run that is not ``in_progress`` raises ``RunClosedError`` (D-06b, D-47). The
event log and the notes are not guarded here: the command line refuses a call
naming a closed run before it runs, through ``Run.refuse_if_closed``.

A document's number is counted off the files on disk, so a document the
manifest never recorded still cannot be overwritten. ``Run.documents`` and
``latest_document`` read the rows back, which is what makes the newest document
of a kind definable without a glob; ``cli.support.call_parameters`` turns a
parser namespace into a row's parameters, so this module never depends on the
command line.

``inputs_outside`` is the containment every command reading a run document
applies (D-06d), as rows that ``cli.support.outside_run_issues`` turns into
``input_outside_the_run`` (an error, for a document only a tool writes) and
``input_not_in_the_run`` (a warning); the rows are data so this module keeps no
dependency on ``Issue``. ``append_event`` gives every event the outer shape
``seq``, ``ts``, ``kind``, the sequence counted from the file because each call
is its own process.
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from gpx_to_trip import __version__
from gpx_to_trip.output import dumps
from gpx_to_trip.utils.text import slug

DEFAULT_RUNS_DIR = "runs"

MANIFEST_NAME = "manifest.json"
EVENTS_NAME = "events.jsonl"
NOTES_NAME = "notes.md"

# A run is open until it is closed deliberately. With one trip planned at a
# time, this is what distinguishes work in progress from a previous attempt;
# the timestamp in the run id supplies the chronology.
RunStatus = Literal["in_progress", "complete", "abandoned"]

NOTES_HEADER = """# Planning notes

Append-only working notes for this run, newest last. They record why decisions
were made, what was rejected, and what is still unresolved.

These notes are not the source of truth. Anything that affects the plan must
also be recorded in the plan, the request, or a worker result, where the
deterministic checks can see it.
"""


class RunClosedError(RuntimeError):
    """A write was attempted into a run that is no longer in progress.

    Refused at the write rather than found by an audit afterwards: a closed
    run's artifacts are the record a report was built from, and a file that
    changed after the run closed cannot be told from one that did not.
    """


@dataclass(frozen=True)
class Document:
    """A document a tool wrote, as the writer and the manifest both see it.

    ``path`` is what a response hands back, ``relative`` is what the manifest
    row and a ``derived_from`` elsewhere name it by, and ``row`` is the row as
    written -- returned so a caller can put the same figures in its response
    without reading the manifest again.
    """

    path: Path
    relative: str
    kind: str
    number: int
    numbering: Literal["call", "version"]
    row: dict[str, Any] = field(default_factory=dict)
    # False where a revision equal to the current version wrote nothing and
    # this is the current version (D-44): a response says "unchanged" then,
    # never "written".
    written: bool = True

    @property
    def stated(self) -> str:
        """What the call did with the document, for its response's message."""
        if self.written:
            return f"Written to {self.relative}"
        return f"Unchanged: {self.relative} is current, so nothing was written"


# What a revision carries that differs on every call: its own number and the
# time it was written. Neither is a change to what it says (D-44).
_CALL_FIELDS = frozenset({"version", "created_at"})


def _revision_body(document: Any) -> Any:
    """A revision's document as it is compared with the current version."""
    if isinstance(document, dict):
        return {key: value for key, value in document.items() if key not in _CALL_FIELDS}
    return document


@dataclass(frozen=True)
class Run:
    """A created run directory and its standard subdirectories."""

    run_id: str
    path: Path
    input_dir: Path
    exports_dir: Path
    workers_dir: Path

    @property
    def manifest_path(self) -> Path:
        return self.path / MANIFEST_NAME

    @property
    def events_path(self) -> Path:
        return self.path / EVENTS_NAME

    @property
    def notes_path(self) -> Path:
        return self.path / NOTES_NAME

    def write_json(self, relative_path: str, data: Any) -> Path:
        """Write ``data`` as JSON inside the run directory."""
        self._refuse_if_closed(relative_path)
        target = self.path / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            dumps(data) + "\n",
            encoding="utf-8",
        )
        return target

    def write_text(self, relative_path: str, text: str) -> Path:
        """Write ``text`` inside the run directory."""
        self._refuse_if_closed(relative_path)
        target = self.path / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def _refuse_if_closed(self, relative_path: str) -> None:
        """Refuse a write into a run whose status is not ``in_progress``.

        The guard on the two methods every document goes through, so a writer
        inherits the rule rather than restating it -- including the manifest
        itself, which is why ``close_run`` records the status in the same write
        that is still permitted. The command line refuses a call naming a
        closed run before any of this (``refuse_if_closed``), which also covers
        the event log, the notes and the exported tracks (D-47).

        A run with no manifest yet is being created: ``create_run`` writes the
        manifest through this method, and there is nothing to be closed.
        """
        self.refuse_if_closed(f"{relative_path} was not written")

    def refuse_if_closed(self, refused: str) -> None:
        """Raise ``RunClosedError`` where the run is not ``in_progress``.

        ``refused`` says what did not happen, as the message's second clause.
        An unreadable manifest passes: whatever reads it next reports it, and a
        status that cannot be read is not a closed one.
        """
        try:
            status = json.loads(self.manifest_path.read_text(encoding="utf-8")).get("status")
        except (OSError, ValueError):
            return
        if status in (None, "in_progress"):
            return
        raise RunClosedError(
            f"This run is {status}, so {refused}. A closed run's artifacts are what a "
            "report was built from; a new answer belongs in a new run."
        )

    def write_document(
        self,
        kind: str,
        data: Any = None,
        *,
        directory: str,
        discriminator: str | None = None,
        parameters: Mapping[str, Any] | None = None,
        derived_from: Sequence[str | Path] = (),
        text: str | None = None,
        suffix: str = ".json",
        now: datetime | None = None,
    ) -> Document:
        """Write one call's document under its own name and record what made it.

        The name is ``<kind>[-<discriminator>]-<NNN><suffix>``, numbered by
        counting the documents of that kind already in the run. The number is
        a *call*, not a version: ``areas-cafe-002`` answers a different
        question from ``-001`` rather than correcting it, so neither can
        destroy the other and a reader needs no convention to tell which is
        which.

        The parameters go in the document's row rather than in its name. Four
        of them -- which ``match-stops`` has -- make a filename unreadable,
        and a name that cannot carry them is the reason the row exists: with
        the figures out of the name, the row is the only thing that can answer
        *which call produced this*.

        ``derived_from`` names documents in **this** run. A path outside it is
        refused rather than recorded, because a run reading another run's
        output is already forbidden and a relation that recorded one would be
        a provenance claim nothing could check.

        ``discriminator`` is what separates two series of the same kind -- a
        category, a day number -- and is slugified, since it lands in a
        filename.
        """
        return self._write_document(
            kind,
            data,
            directory=directory,
            discriminator=discriminator,
            parameters=parameters,
            derived_from=derived_from,
            text=text,
            suffix=suffix,
            numbering="call",
            now=now,
        )

    def write_revision(
        self,
        kind: str,
        data: Any = None,
        *,
        directory: str,
        discriminator: str | None = None,
        parameters: Mapping[str, Any] | None = None,
        derived_from: Sequence[str | Path] = (),
        text: str | None = None,
        suffix: str = ".json",
        now: datetime | None = None,
    ) -> Document:
        """Write a document that supersedes the last one of its kind.

        ``<kind>[-<discriminator>]-v<N><suffix>``, the rule ``save-plan``
        already applies to a plan: a revision is assigned its version here so
        it cannot overwrite what it revises, and the row says which document
        it supersedes.

        A revision that would supersede nothing is not written (D-44): where
        the document and its inputs equal the current version's, the current
        version comes back with ``written`` false. The document is compared
        less its own ``version`` and ``created_at``, which differ on every
        call; the inputs are ``derived_from`` less the version each revises.
        Equal content over moved inputs is written, so a row always names the
        inputs its document answers. A recorded run re-proposed one stage
        proposal three times to read other fields of it, each a new version.
        """
        return self._write_document(
            kind,
            data,
            directory=directory,
            discriminator=discriminator,
            parameters=parameters,
            derived_from=derived_from,
            text=text,
            suffix=suffix,
            numbering="version",
            now=now,
        )

    def next_number(
        self,
        kind: str,
        *,
        directory: str,
        discriminator: str | None = None,
        numbering: Literal["call", "version"] = "call",
        suffix: str = ".json",
    ) -> int:
        """The number the next ``write_document`` or ``write_revision`` of this series gets.

        For a document that states its own number inside it -- a research
        plan's ``version`` -- so the figure in the document and the one in its
        name are the same count by the same rule, not two counts kept equal.
        """
        stem = f"{_slugify(kind)}" + (f"-{_slugify(discriminator)}" if discriminator else "")
        folder = "" if directory in ("", ".") else directory.strip("/")
        return self._next_number(folder, stem, suffix, numbering)

    def documents(self, kind: str | None = None, discriminator: str | None = None) -> list[dict]:
        """The manifest's rows, oldest first, optionally narrowed to one series.

        What makes *the newest matching document* definable: the rows carry
        the number the name was assigned, so a fallback can name the document
        it took and the parameters it was written with, rather than resolving
        a glob or a modification time.
        """
        try:
            manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        rows = [row for row in manifest.get("documents") or [] if isinstance(row, dict)]
        if kind is not None:
            rows = [row for row in rows if row.get("kind") == kind]
        if discriminator is not None:
            rows = [row for row in rows if row.get("discriminator") == discriminator]
        return rows

    def latest_document(self, kind: str, discriminator: str | None = None) -> dict | None:
        """The highest-numbered row of that kind, or None where the run has none."""
        rows = self.documents(kind, discriminator)
        return max(rows, key=lambda row: row.get("number") or 0) if rows else None

    def _write_document(
        self,
        kind: str,
        data: Any,
        *,
        directory: str,
        discriminator: str | None,
        parameters: Mapping[str, Any] | None,
        derived_from: Sequence[str | Path],
        text: str | None,
        suffix: str,
        numbering: Literal["call", "version"],
        now: datetime | None,
    ) -> Document:
        """Name, write and record one document. The one path every writer takes."""
        if (data is None) == (text is None):
            raise ValueError("Pass exactly one of data or text to write a document")
        stem = f"{_slugify(kind)}" + (f"-{_slugify(discriminator)}" if discriminator else "")
        # The run's own root is the empty directory, so a document that belongs
        # beside the manifest is not named "./x" in every row that cites it.
        folder = "" if directory in ("", ".") else directory.strip("/")
        number = self.next_number(
            kind,
            directory=directory,
            discriminator=discriminator,
            numbering=numbering,
            suffix=suffix,
        )
        counter = f"v{number}" if numbering == "version" else f"{number:03d}"
        relative = f"{folder}/{stem}-{counter}{suffix}" if folder else f"{stem}-{counter}{suffix}"

        sources = [self._run_relative(source) for source in derived_from]
        if numbering == "version" and number > 1:
            current = self._unchanged_revision(
                folder, stem, suffix, number - 1, data, text, sources
            )
            if current is not None:
                self._refuse_if_closed(current.relative)
                return current
        row = {
            "path": relative,
            "kind": kind,
            "discriminator": discriminator,
            "numbering": numbering,
            "number": number,
            "parameters": dict(parameters or {}),
            "derived_from": sources,
            "written_at": (now or datetime.now(UTC)).isoformat(),
        }
        if numbering == "version" and number > 1:
            earlier = f"{stem}-v{number - 1}{suffix}"
            row["supersedes"] = f"{folder}/{earlier}" if folder else earlier

        path = (
            self.write_text(relative, text) if text is not None else self.write_json(relative, data)
        )
        self.update_manifest(documents=[*self.documents(), row])
        return Document(
            path=path,
            relative=relative,
            kind=kind,
            number=number,
            numbering=numbering,
            row=row,
        )

    def _unchanged_revision(
        self,
        folder: str,
        stem: str,
        suffix: str,
        number: int,
        data: Any,
        text: str | None,
        sources: Sequence[str],
    ) -> Document | None:
        """The current version, where a new one would equal it; else None."""
        name = f"{stem}-v{number}{suffix}"
        relative = f"{folder}/{name}" if folder else name
        row = next((r for r in self.documents() if r.get("path") == relative), None)
        target = self.path / relative
        if row is None or not target.is_file():
            return None
        if sorted(set(sources) - {relative}) != sorted(
            set(row.get("derived_from") or []) - {row.get("supersedes")}
        ):
            return None
        held = target.read_text(encoding="utf-8")
        if text is not None:
            if held != text:
                return None
        elif _revision_body(json.loads(dumps(data))) != _revision_body(json.loads(held)):
            return None
        return Document(
            path=target,
            relative=relative,
            kind=row.get("kind") or stem,
            number=number,
            numbering="version",
            row=row,
            written=False,
        )

    def _next_number(
        self,
        directory: str,
        stem: str,
        suffix: str,
        numbering: Literal["call", "version"],
    ) -> int:
        """One past the highest number this series already holds.

        Counted over the files on disk, the way plan versions are counted, so
        a document written by a run the manifest never recorded still cannot
        be overwritten.
        """
        prefix = "v" if numbering == "version" else ""
        found = []
        for path in (self.path / directory if directory else self.path).glob(
            f"{stem}-{prefix}*{suffix}"
        ):
            tail = path.name[len(stem) + 1 + len(prefix) : -len(suffix) or None]
            if tail.isdigit():
                found.append(int(tail))
        return (max(found) if found else 0) + 1

    def _run_relative(self, source: str | Path) -> str:
        """``source`` as a path inside this run, or a refusal.

        A ``derived_from`` entry is a document of this run and nothing else
        (D-06d): a relation pointing outside it would claim a provenance no
        reader of this run could follow.
        """
        candidate = Path(source)
        absolute = candidate if candidate.is_absolute() else self.path / candidate
        try:
            return str(absolute.resolve().relative_to(self.path.resolve()))
        except ValueError:
            raise ValueError(
                f"{source} is not inside this run, so it cannot be recorded as what a "
                "document was derived from. A run names its own documents only."
            ) from None

    def artifacts(self) -> list[str]:
        """Paths of every file in the run, relative to the run directory."""
        return sorted(
            str(path.relative_to(self.path)) for path in self.path.rglob("*") if path.is_file()
        )

    def update_manifest(self, **extra: Any) -> Path:
        """Rewrite the manifest with the current artifact listing."""
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        manifest.update(extra)
        manifest["artifacts"] = self.artifacts()
        return self.write_json(MANIFEST_NAME, manifest)

    def append_event(self, kind: str, now: datetime | None = None, **fields: Any) -> dict[str, Any]:
        """Append one event to the run's log and return it as written.

        Every event has the same outer shape -- a sequence number, a timestamp,
        and a ``kind`` -- with the kind-specific fields alongside, so a reader
        parses one format whatever the event describes.

        The log is append-only and written line by line, so an interrupted run
        keeps everything recorded up to the point it stopped.
        """
        event = {
            "seq": self._next_seq(),
            "ts": (now or datetime.now(UTC)).isoformat(),
            "kind": kind,
            **fields,
        }
        with self.events_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")
        return event

    def append_note(self, phase: str, text: str, now: datetime | None = None) -> dict[str, Any]:
        """Append a timestamped note to ``notes.md`` and log that it happened.

        The note itself goes in the markdown file, where it is readable; the
        event log gets the phase and the first line, so the machine-written
        timeline shows where the agent's reasoning belongs without duplicating
        the prose.
        """
        timestamp = (now or datetime.now(UTC)).isoformat()
        if not self.notes_path.exists():
            self.notes_path.write_text(NOTES_HEADER, encoding="utf-8")
        with self.notes_path.open("a", encoding="utf-8") as stream:
            stream.write(f"\n## {timestamp} — {phase}\n\n{text.strip()}\n")

        return self.append_event("note", now=now, phase=phase, summary=_first_line(text))

    def events(self) -> list[dict[str, Any]]:
        """Every recorded event, oldest first."""
        if not self.events_path.is_file():
            return []
        lines = self.events_path.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    def _next_seq(self) -> int:
        """The sequence number for the next event.

        Counted from the file rather than held in memory, because each tool
        call is a separate process and there is no shared state between them.
        """
        if not self.events_path.is_file():
            return 1
        lines = self.events_path.read_text(encoding="utf-8").splitlines()
        return sum(1 for line in lines if line.strip()) + 1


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
TOOL_WRITTEN_ROLES: frozenset[str] = frozenset(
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


# The calls a run cannot be `complete` without, each because the run would
# otherwise be missing something a reader of it needs: the route it was planned
# from, the places it was planned against, the arithmetic of a day, the stops
# resolved against what was found, a plan, the checks over that plan, the
# report the plan is delivered as, and the GPX the rider rides.
#
# Deliberately not every call the procedure walks. Research is bounded and a
# day may legitimately turn on nothing that needs it; `adjust-variant` changes
# nothing where the selected variant needs no change; a run opened with a track
# alone has no request to save. A run that stopped short of any of the above is `abandoned`,
# which is always available and is the honest word for it.
REQUIRED_FOR_COMPLETE: tuple[str, ...] = (
    "inspect-route",
    "find-places-along-route",
    # Even with no stop line to resolve: *nothing to resolve* is then a
    # recorded answer rather than a skipped step (D-55).
    "resolve-stops",
    # Every run, single-day included: a route of one day still has its days'
    # load checked and its variants proposed (D-57).
    "propose-stages",
    # The variant planning continues with is the agent's recorded choice
    # (D-59); a plan built from none has no proposal behind it.
    "select-variant",
    "save-plan",
    "validate-plan",
    "save-report",
    "export-days",
)


def missing_required_commands(run: Run) -> list[str]:
    """The required commands this run's event log holds no ``tool_call`` for.

    The rule that a call without ``--run`` did not happen, made checkable. It
    is one check on the one call whose subject is the run, rather than a check
    per command in ``validate-plan``: a plan is not where a run's own
    completeness belongs, and `validate` is not the place every lesson lands.
    """
    called = {
        event.get("command")
        for event in run.events()
        if event.get("kind") == "tool_call" and event.get("exit_code") == 0
    }
    return [command for command in REQUIRED_FOR_COMPLETE if command not in called]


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
    ``TOOL_WRITTEN_ROLES`` implies. The rows are data: the response envelope is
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
                    "severity": "error" if role in TOOL_WRITTEN_ROLES else "warning",
                }
            )
    return outside


@dataclass(frozen=True)
class DocumentRead:
    """Which document a call read, and whether the caller or the run chose it.

    Every consumer of a run document returns this, because a figure whose
    document nobody named cannot be re-derived: the path alone does not say
    which call wrote it, and the parameters are in the row rather than in the
    name.
    """

    path: Path | None
    row: dict[str, Any] | None
    chosen: Literal["named", "newest", "none"]

    def to_dict(self) -> dict[str, Any]:
        """The read as a response states it."""
        row = self.row or {}
        return {
            "path": str(self.path) if self.path is not None else None,
            "chosen": self.chosen,
            "kind": row.get("kind"),
            "number": row.get("number"),
            "parameters": row.get("parameters"),
        }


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


def create_run(
    slug: str,
    runs_dir: str | Path = DEFAULT_RUNS_DIR,
    request_path: str | Path | None = None,
    track_path: str | Path | None = None,
    now: datetime | None = None,
    source_commit: str | None = None,
    source_dirty: bool | None = None,
    planner_model: str | None = None,
    planner_effort: str | None = None,
) -> Run:
    """Create a timestamped run directory and copy the inputs into it.

    Inputs are copied rather than referenced so that a run stays reproducible
    even if the original files are later edited or moved.

    ``source_commit`` and ``source_dirty`` say which code produced the run.
    They are passed in rather than looked up here: resolving them means asking
    git, and this module stays filesystem-only. Unset means unknown, and the
    manifest records them as ``null`` -- a run from a deployed package has no
    commit to name, and ``tool_version`` is what identifies the code there.

    ``planner_model`` and ``planner_effort`` are the coordinator's, as the
    launcher that started its session gave them; unset where no launcher
    did, and the manifest records them as ``null``.
    """
    timestamp = (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{timestamp}-{_slugify(slug)}"

    path = Path(runs_dir) / run_id
    if path.exists():
        raise FileExistsError(f"Run directory already exists: {path}")

    input_dir = path / "input"
    exports_dir = path / "exports"
    workers_dir = path / "workers"
    # plans/ too: the agent writes its day judgements there before any tool
    # has written into it, and has no directory of its own to create.
    for directory in (input_dir, exports_dir, workers_dir, path / "plans"):
        directory.mkdir(parents=True)

    run = Run(
        run_id=run_id,
        path=path,
        input_dir=input_dir,
        exports_dir=exports_dir,
        workers_dir=workers_dir,
    )

    inputs: dict[str, str] = {}
    for key, source in (("request", request_path), ("track", track_path)):
        if source is None:
            continue
        source = Path(source)
        if not source.is_file():
            raise FileNotFoundError(f"Input file not found: {source}")
        destination = input_dir / source.name
        shutil.copy2(source, destination)
        inputs[key] = str(destination.relative_to(path))

    run.write_json(
        MANIFEST_NAME,
        {
            "run_id": run_id,
            "created_at": (now or datetime.now(UTC)).isoformat(),
            "tool_version": __version__,
            "planner_model": planner_model,
            "planner_effort": planner_effort,
            "source_commit": source_commit,
            "source_dirty": source_dirty,
            "status": "in_progress",
            "inputs": inputs,
            "artifacts": [],
        },
    )
    run.update_manifest()
    return run


def open_run(path: str | Path) -> Run:
    """Open an existing run directory.

    Only a directory carrying a manifest counts as a run: pointing a tool at
    some other directory should fail here rather than quietly scatter event
    logs and notes across the filesystem.
    """
    path = Path(path)
    manifest_path = path / MANIFEST_NAME
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Not a run directory, no {MANIFEST_NAME} in: {path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return Run(
        run_id=manifest.get("run_id", path.name),
        path=path,
        input_dir=path / "input",
        exports_dir=path / "exports",
        workers_dir=path / "workers",
    )


def close_run(run: Run, status: RunStatus, now: datetime | None = None) -> dict[str, Any]:
    """Record that the run is finished, and how.

    Closing is deliberate rather than inferred: a run that stopped halfway and
    a run that completed both leave artifacts behind, and only the caller knows
    which happened.
    """
    closed_at = (now or datetime.now(UTC)).isoformat()
    # The event first, so the refreshed artifact listing includes the log line
    # that records the closing.
    run.append_event("run_closed", now=now, status=status)
    run.update_manifest(status=status, closed_at=closed_at)
    return json.loads(run.manifest_path.read_text(encoding="utf-8"))


def slug_for_track(track_path: str | Path) -> str:
    """A run slug derived from the track filename.

    The track is what a run is about, so its name is a better default than one
    the caller has to invent and keep consistent.
    """
    return _slugify(Path(track_path).stem)


def _slugify(value: str) -> str:
    """Reduce ``value`` to a lowercase, filesystem-safe slug."""
    return slug(value, "run")


def _first_line(text: str) -> str:
    """The first line of ``text``, shortened for an event summary."""
    line = text.strip().splitlines()[0] if text.strip() else ""
    return line if len(line) <= 160 else line[:157] + "..."
