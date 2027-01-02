"""The draft of ``apply-change``: a rider's answer, with every part a new proposal takes from it (D-122)."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field, NonNegativeFloat, PositiveInt, field_validator, model_validator

from gpx_to_trip.constants.stops import STOP_LINE_FIELDS
from gpx_to_trip.models.base import (
    MAX_LINE_CHARS,
    MAX_LIST_ITEMS,
    PLACE_REF_PATTERN,
    CategoryName,
    OneLine,
    StrictModel,
)
from gpx_to_trip.models.request_record import RequestAmendment
from gpx_to_trip.models.stages import StageSelection
from gpx_to_trip.models.stop_candidates import AnyReading, StopLineField

_MAX_LINES = len(STOP_LINE_FIELDS) * MAX_LIST_ITEMS


class SettledLine(StrictModel):
    """One stop line and the place or position the agent or the rider chose for it.

    The closest existing type is :class:`StopReading`, and it cannot hold the
    invariant this exists for: **a choice, made after the match, never read
    from the line's words**. It is what ``settle-stop`` takes as options.
    """

    field: StopLineField = Field(description="The request field the line is in.")
    line: OneLine = Field(description="The request line, verbatim, as the request will hold it.")
    place: Annotated[str, Field(max_length=MAX_LINE_CHARS, pattern=PLACE_REF_PATTERN)] | None = (
        Field(default=None, description="A place of the discovery pass, as TYPE/ID: node/123.")
    )
    position: NonNegativeFloat | None = Field(
        default=None,
        description="A kilometre along the route, for a line no single place answers.",
    )
    category: CategoryName | None = Field(
        default=None,
        description="With place: the category, where the pass holds the object under several.",
    )

    @model_validator(mode="after")
    def _one_outcome(self) -> SettledLine:
        if (self.place is None) == (self.position is None):
            raise ValueError("a settled line gives either its place or its position")
        if self.category is not None and self.place is None:
            raise ValueError("category names the category of a place; a position has none")
        return self


class RequestChange(StrictModel):
    """A rider's answer as ``apply-change`` takes it: each part optional, an empty draft included.

    The closest existing type is :class:`RequestAmendment`, one of its parts,
    and it cannot hold the invariant this exists for: **what the agent read,
    settled and chose for the same answer, against the request the amendment
    makes**. A line is named by its field and its words, since a line the
    amendment adds has no id yet. What a part holds is its own type's.
    """

    amendment: RequestAmendment | None = Field(
        default=None, description="What the answer changes in the request, as save-request --amend."
    )
    readings: list[AnyReading] = Field(
        default_factory=list,
        max_length=_MAX_LINES,
        description=(
            "The reading of each line new or edited, or read better now, as resolve-stops takes "
            "it, the line named by its field and its words. A line unchanged keeps its reading."
        ),
    )
    settled: list[SettledLine] = Field(
        default_factory=list,
        max_length=_MAX_LINES,
        description="Each line whose place or position is chosen, as settle-stop.",
    )
    selection: StageSelection | None = Field(
        default=None,
        description=(
            "The variant chosen, as select-variant. Leave it out to keep the choice made: it is "
            "repeated where nothing about it changed, and else the call stops for it (D-59)."
        ),
    )
    rank_days: list[PositiveInt] = Field(
        default_factory=list,
        max_length=MAX_LIST_ITEMS,
        description=(
            "The days to rank, as rank-candidates --day: every day with the first choice of "
            "variant, later the days an answer changed."
        ),
    )

    @field_validator("readings", "settled")
    @classmethod
    def _one_per_line(cls, value: list[Any]) -> list[Any]:
        seen: set[tuple[str, str]] = set()
        for entry in value:
            if (entry.field, entry.line) in seen:
                raise ValueError(f"{entry.field} line {entry.line!r} is given more than once")
            seen.add((entry.field, entry.line))
        return value
