"""Run directories, and the naming every document a tool writes goes through.

A run is a directory (D-06) holding its artifacts, ``events.jsonl`` and
``notes.md`` (D-06a, D-06c). No tool names its own output: ``Run.write_document``
names a call's document (D-43), ``Run.write_revision`` a revision (D-44), and
each appends the document's row to ``documents.jsonl`` with it (D-45), then
hands back the path.

``create_run`` makes the directory with ``input/``, ``exports/``, ``workers/``
and the manifest, copies the inputs in and refuses an existing directory; the
write methods create their parent directories, so a run's directories say which
steps ran. ``open_run`` refuses a directory without a manifest. ``close_run``
refuses ``complete`` while ``missing_required_commands`` finds a command of
``REQUIRED_FOR_COMPLETE`` with no successful call, and a document written into
a run that is not ``in_progress`` raises ``RunClosedError`` (D-06b, D-47). The
event log and the notes are not guarded here: the command line refuses a call
naming a closed run before it runs, through ``Run.refuse_if_closed``.

The manifest describes the run and is written at ``create_run`` and
``close_run`` only; the rows are a log, one line appended per document and
never rewritten, so a write costs one line however many the run holds, and two
processes writing one run (a worker's result beside a coordinator's command)
cannot drop each other's row. A document's number is counted off the files on
disk, so a document no row records still cannot be overwritten. A call that
names several files by one number takes it and writes them in
``numbered_alone``, so another process doing the same gets the next.
``Run.documents`` and ``latest_document`` read the rows back, which is what
makes the newest document of a kind definable without a glob; ``cli.support.call_parameters`` turns a
parser namespace into a row's parameters, so this module never depends on the
command line.

What a call reads from a run -- the document named or the newest, the inputs
outside it, the inputs since revised -- is :mod:`gpx_to_trip.run_inputs`.
``append_event`` gives every event the outer shape
``seq``, ``ts``, ``kind``, the sequence counted from the file because each call
is its own process.
"""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from gpx_to_trip import __version__
from gpx_to_trip.constants.runs import DEFAULT_RUNS_DIR, REQUIRED_FOR_COMPLETE
from gpx_to_trip.types.runs import Document
from gpx_to_trip.utils.output import dumps
from gpx_to_trip.utils.text import slug

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None  # type: ignore[assignment]

_MANIFEST_NAME = "manifest.json"
_DOCUMENTS_NAME = "documents.jsonl"
_EVENTS_NAME = "events.jsonl"
_NOTES_NAME = "notes.md"

# A run is open until it is closed deliberately. With one trip planned at a
# time, this is what distinguishes work in progress from a previous attempt;
# the timestamp in the run id supplies the chronology.
RunStatus = Literal["in_progress", "complete", "abandoned"]

_NOTES_HEADER = """# Planning notes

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
        return self.path / _MANIFEST_NAME

    @property
    def documents_path(self) -> Path:
        return self.path / _DOCUMENTS_NAME

    @property
    def events_path(self) -> Path:
        return self.path / _EVENTS_NAME

    @property
    def notes_path(self) -> Path:
        return self.path / _NOTES_NAME

    def write_json(self, relative_path: str, data: Any) -> Path:
        """Write ``data`` as JSON inside the run directory."""
        return self.write_text(relative_path, dumps(data) + "\n")

    def write_text(self, relative_path: str, text: str) -> Path:
        """Write ``text`` inside the run directory.

        To a temporary file that then takes the name, so whoever reads the run
        while it is planned finds the old document or the new one, never part
        of one.
        """
        self._refuse_if_closed(relative_path)
        target = self.path / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".{target.name}.{os.getpid()}.tmp")
        try:
            temporary.write_text(text, encoding="utf-8")
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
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

    @contextmanager
    def numbered_alone(self) -> Iterator[None]:
        """Hold off every other process numbering a call's files this way, until this one's are written.

        The lock is on the run's directory, so it leaves no file, and a process
        that dies releases it. Where the system or the disk has no such lock,
        the call goes on without one.
        """
        handle = None
        if fcntl is not None:
            try:
                handle = os.open(self.path, os.O_RDONLY)
                fcntl.flock(handle, fcntl.LOCK_EX)
            except OSError:
                pass
        try:
            yield
        finally:
            if handle is not None:
                os.close(handle)

    def documents(self, kind: str | None = None, discriminator: str | None = None) -> list[dict]:
        """The run's document rows, oldest first, optionally narrowed to one series.

        What makes *the newest matching document* definable: the rows carry
        the number the name was assigned, so a fallback can name the document
        it took and the parameters it was written with, rather than resolving
        a glob or a modification time.

        Read from the file on each call, so a row another process appended
        during this one's command is seen. A run written before 0.96.0 holds
        its rows in the manifest's ``documents``; they are read first, then
        the file's, so a copy of such a run that is written into again (a
        trial's state, ``open_copy.py``) keeps every row. The one place the
        old shape is read.
        """
        try:
            manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            manifest = {}
        rows = list(manifest.get("documents") or []) if isinstance(manifest, dict) else []
        try:
            lines = self.documents_path.read_text(encoding="utf-8").splitlines()
        except OSError:
            lines = []
        # One parse of the whole log rather than one a line: a third faster.
        rows += json.loads("[" + ",".join(line for line in lines if line.strip()) + "]")
        rows = [row for row in rows if isinstance(row, dict)]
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
        with self.documents_path.open("a", encoding="utf-8") as stream:
            stream.write(dumps(row, indent=None) + "\n")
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

    def read_json(self, relative_path: str) -> Any:
        """A JSON document of this run by its run path, None where it cannot be read.

        For a reader that shows what a run holds (the dev page), not for a
        command: a command resolves its input through ``run_inputs`` and
        refuses what it cannot read.
        """
        try:
            return json.loads((self.path / relative_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def artifacts(self) -> list[str]:
        """Paths of every file in the run, relative to the run directory."""
        return sorted(
            str(path.relative_to(self.path)) for path in self.path.rglob("*") if path.is_file()
        )

    def update_manifest(self, **extra: Any) -> Path:
        """Rewrite the manifest with ``extra`` in it; ``create_run`` and ``close_run`` only.

        ``artifacts`` is not refreshed: the run's files are listed once, by
        ``close_run``, since a walk of the directory at every write grows with
        the run and nothing reads the list while the run is open.
        """
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        manifest.update(extra)
        return self.write_json(_MANIFEST_NAME, manifest)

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
            self.notes_path.write_text(_NOTES_HEADER, encoding="utf-8")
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


def performed(events: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The commands ``events`` ran, in order: each ``tool_call``, one that ran steps as its steps.

    For a reader asking what a run did, or how far it is, to which a step
    inside ``apply-change`` is the command it stands for (D-122). A step has
    its call's ``ts`` and ``seq``, its own command, status, exit code, time and issue
    codes, and the call's command as ``within``. A call refused before any
    step is itself. A reader measuring calls reads the events.
    """
    out: list[dict[str, Any]] = []
    for event in events:
        if event.get("kind") != "tool_call":
            continue
        steps = event.get("steps")
        if not steps:
            out.append(dict(event))
            continue
        shared = {key: event.get(key) for key in ("kind", "seq", "ts")}
        out += [{**shared, "within": event.get("command"), **step} for step in steps]
    return out


def missing_required_commands(run: Run) -> list[str]:
    """The required commands this run's event log holds no ``tool_call`` for.

    The rule that a call without ``--run`` did not happen, made checkable. It
    is one check on the one call whose subject is the run, rather than a check
    per command in ``validate-plan``: a plan is not where a run's own
    completeness belongs, and `validate` is not the place every lesson lands.
    """
    called = {call.get("command") for call in performed(run.events()) if call.get("exit_code") == 0}
    return [command for command in REQUIRED_FOR_COMPLETE if command not in called]


def export_of_another_plan(run: Run) -> dict[str, Any] | None:
    """The newest export and the newest plan, where the export is not of that plan.

    None where they agree, or where the run holds no plan or no export.
    """
    plan = run.latest_document("plan")
    export = run.latest_document("exports")
    if plan is None or export is None or plan["path"] in (export.get("derived_from") or []):
        return None
    return {"plan": plan["path"], "export": export["path"], "exported": export["derived_from"]}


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
    planner_session: str | None = None,
) -> Run:
    """Create a timestamped run directory and copy the inputs into it.

    Inputs are copied rather than referenced so that a run stays reproducible
    even if the original files are later edited or moved.

    ``source_commit`` and ``source_dirty`` say which code produced the run.
    They are passed in rather than looked up here: resolving them means asking
    git, and this module stays filesystem-only. Unset means unknown, and the
    manifest records them as ``null`` -- a run from a deployed package has no
    commit to name, and ``tool_version`` is what identifies the code there.

    ``planner_model``, ``planner_effort`` and ``planner_session``, the
    session's id, are the coordinator's, as the launcher that started its
    session gave them; unset where no launcher did, and the manifest records
    them as ``null``.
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
        _MANIFEST_NAME,
        {
            "run_id": run_id,
            "created_at": (now or datetime.now(UTC)).isoformat(),
            "tool_version": __version__,
            "planner_model": planner_model,
            "planner_effort": planner_effort,
            "planner_session": planner_session,
            "source_commit": source_commit,
            "source_dirty": source_dirty,
            "status": "in_progress",
            "inputs": inputs,
            "artifacts": [],
        },
    )
    return run


def open_run(path: str | Path) -> Run:
    """Open an existing run directory.

    Only a directory carrying a manifest counts as a run: pointing a tool at
    some other directory should fail here rather than quietly scatter event
    logs and notes across the filesystem.
    """
    path = Path(path)
    manifest_path = path / _MANIFEST_NAME
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Not a run directory, no {_MANIFEST_NAME} in: {path}")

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
    # The event first, so the artifact listing includes the log line that
    # records the closing.
    run.append_event("run_closed", now=now, status=status)
    run.update_manifest(status=status, closed_at=closed_at, artifacts=run.artifacts())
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
