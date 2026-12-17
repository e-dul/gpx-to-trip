"""A run's manifest as a model; ``runs`` writes it as plain data (D-06b).

``runs`` imports no model: a test validates a real run's manifest against
``RunManifest``, which is the one thing keeping the two together.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Literal

from pydantic import (
    Field,
    PositiveInt,
)

from gpx_to_trip.models.base import StrictModel


class ManifestDocument(StrictModel):
    """One row of the manifest: a document a tool wrote, and what produced it.

    The row is the price of naming a document by a number rather than by its
    parameters: with the figures out of the name, nothing else can answer
    *which call produced this*.
    """

    path: str = Field(description="The document, relative to the run directory.")
    kind: str = Field(description="What kind of document it is, as the writer named it.")
    discriminator: str | None = Field(
        default=None,
        description="What separates two series of one kind -- a category, a day number.",
    )
    numbering: Literal["call", "version"] = Field(
        description=(
            "`call` means another call whose answer supersedes nothing; `version` means a "
            "revision of the document before it."
        )
    )
    number: PositiveInt = Field(description="The call, or the version, this document is.")
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="The options that distinguish this call, as the command line carried them.",
    )
    derived_from: list[str] = Field(
        default_factory=list,
        description="Documents of this run that this one was built from. Never a path outside it.",
    )
    written_at: dt.datetime = Field(description="When the document was written.")
    supersedes: str | None = Field(
        default=None, description="The revision this one replaces, where it replaces one."
    )


class RunManifest(StrictModel):
    """A run's manifest, as `new-run` writes it and every tool refreshes it.

    Published because the manifest is a document a caller reads: the rows below
    are what a figure in a report is traced through, and a reader needs to know
    their shape without opening the code that writes them.

    `runs` writes this as plain data and does not import this model -- that
    module depends on nothing, deliberately. The test suite validates a real
    run's manifest against this, so the two cannot drift apart.
    """

    run_id: str
    created_at: dt.datetime
    tool_version: str
    planner_model: str | None = Field(
        default=None,
        description="The coordinator's model, as the launcher gave it; null where none did.",
    )
    planner_effort: str | None = Field(
        default=None,
        description="The coordinator's effort level, as the launcher gave it; null where none did.",
    )
    source_commit: str | None = Field(
        default=None,
        description="The commit the run was planned from, or null where there is none to name.",
    )
    source_dirty: bool | None = Field(
        default=None,
        description="Whether that working tree had uncommitted changes. Null is unknown.",
    )
    status: Literal["in_progress", "complete", "abandoned"]
    closed_at: dt.datetime | None = Field(
        default=None, description="When the run was closed; absent while it is in progress."
    )
    inputs: dict[str, str] = Field(
        default_factory=dict, description="The inputs copied into the run, by role."
    )
    artifacts: list[str] = Field(
        default_factory=list,
        description="Every file in the run, relative to it. Derived, refreshed on each write.",
    )
    documents: list[ManifestDocument] = Field(
        default_factory=list,
        description=(
            "A row per document a tool wrote. The kinds are data here rather than a list in "
            "the code, so a new kind of document needs no change to this shape."
        ),
    )
