"""The agent's part of a report: the prose no saved document holds (D-16).

``ReportProse`` is written by the agent after the plan is validated and
judged, and ``save-report --prose`` checks it, stores it and renders it
beside what code writes. Code never cuts or drops the agent's text: a section
over its cap is refused, naming it, and the agent shortens it. It is plain
text: ``save-report`` takes markup out before the caps are checked
(``report.prose.plain``), keeping paragraphs, line breaks and ``- `` and
``1.`` lists.
"""

from __future__ import annotations

from pydantic import Field

from gpx_to_trip.constants.result import (
    DECISION_CHARS,
    DECISIONS_ITEMS,
    INTRO_CHARS,
    JUDGEMENT_CHARS,
    LEFT_OUT_LINES,
)
from gpx_to_trip.models.base import StrictModel, capped_lines, capped_text


class ReportProse(StrictModel):
    """The prose a report carries for one plan version, keyed by section.

    The closest existing type is ``DayJudgement``, the agent's reading of one
    day, and it cannot hold the invariant this exists for: **the report's
    prose tied to the plan version it was written about**, so prose for
    another version is refused rather than laid over figures it never saw.
    Every section is optional: one not written is left out of the report.
    What code writes -- each stop's owner and research verdict, what was not
    searched, the register, the checklist, every figure -- is not restated
    here.
    """

    plan_version: int = Field(
        ge=1, description="The plan version this prose is written about: the run's newest saved."
    )
    intro: capped_text(INTRO_CHARS) | None = Field(  # type: ignore[valid-type]
        default=None,
        description=(
            "The trip in two or three lines, for the top of the report. Plain text, as "
            "every section: paragraphs, line breaks and '- ' or '1.' lists are kept, other "
            "markup is taken out."
        ),
    )
    decisions: capped_lines(DECISIONS_ITEMS, chars=DECISION_CHARS) = Field(  # type: ignore[valid-type]
        default_factory=list,
        description=(
            "Decisions and trade-offs: the choices that shaped the plan and their reasons, "
            "in the rider's terms, a conflict a correction leaves included. One decision an "
            "item, on one line, about 60 words. Refers to the report's figures, never "
            "retypes one."
        ),
    )
    judgement: capped_text(JUDGEMENT_CHARS) | None = Field(  # type: ignore[valid-type]
        default=None,
        description=(
            "The trip judged as a whole (D-108): whether effort and stops are spread across "
            "the days, whether the trip arrives somewhere, whether it answers what was asked."
        ),
    )
    left_out: capped_lines(LEFT_OUT_LINES) = Field(  # type: ignore[valid-type]
        default_factory=list,
        description="Places and options considered and left out, a line each with why.",
    )
