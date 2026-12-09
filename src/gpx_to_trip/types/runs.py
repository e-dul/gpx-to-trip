"""The records of a run's calls: what one wrote, read and was told of its input.

``Document`` is a document a call wrote, ``DocumentRead`` which one it read and
who chose it. ``RequestReview`` is a drafted request with what is wrong with
it, ``BreakReach`` what is in reach of one break, and ``Label`` what a proposed
local fact is against the store, with its ``LabelStatus``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.stops import InReach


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


LabelStatus = Literal["new", "held", "conflict"]


@dataclass(frozen=True)
class Label:
    """What one proposed fact is against the store: new, already held, or a conflict, and why."""

    path: str
    status: LabelStatus
    reason: str

    def to_dict(self) -> dict[str, str]:
        return {"path": self.path, "status": self.status, "reason": self.reason}


@dataclass(frozen=True)
class RequestReview:
    """A request record and what is wrong with it."""

    record: RequestRecord
    issues: list[Issue]

    @property
    def refused(self) -> bool:
        """Whether anything found makes the record unsaveable."""
        return any(issue.severity == "error" for issue in self.issues)


@dataclass(frozen=True)
class BreakReach:
    """What is in reach of one break: its window, the speed it is timed at, the places.

    ``taken`` is the place the break holds now, by its name and kilometre: a
    placed stop keeps those, not its OSM reference (``SCHEDULE_ONLY_STOP_FIELDS``).
    """

    categories: list[str]
    speed_kmh: float
    window: tuple[float, float]
    minutes: float
    reach: list[InReach]
    taken: tuple[str, float] | None
