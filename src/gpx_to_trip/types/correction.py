"""What a correction reached: a field's change and the days it reaches, then the days that moved (D-103)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from gpx_to_trip.types.result import Issue

# What a change of each kind reaches (D-103's table). ``frame`` returns to the
# outline, ``none`` reaches no day, and ``unnamed`` is a field the table does
# not name: every day, said so, so that a new field is never silently skipped.
Reach = Literal[
    "day", "trip", "pace", "stop", "pin", "ranking", "stretch", "dates", "frame", "none", "unnamed"
]


@dataclass(frozen=True)
class Change:
    """One field the rider's change moved, and the days it reaches.

    The closest existing type is ``models.request_record.LineReplacement``, a
    line's edit. It cannot hold the invariant this type exists for: **any
    field's change, with the days D-103's table gives it**.
    """

    field: str
    reach: Reach
    days: list[int]
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "field": self.field,
            "reach": self.reach,
            "days": self.days,
            **({"note": self.note} if self.note else {}),
        }


@dataclass(frozen=True)
class Reached:
    """A correction's reach: the changes, the days they reach, and the days that moved.

    The closest existing type is ``replan``'s per-day issues, which compare a
    variant with the last saved *plan* (D-89). They cannot hold the invariant
    this type exists for: **the new proposal against the previous proposal,
    the request's change beside it**.
    """

    compared_with: str
    request_from: str | None
    request_to: str | None
    variant_id: str | None
    changes: list[Change]
    frame: bool
    days_reached: list[int]
    days_differ: list[int] | None
    days_kept: list[int] | None
    # The inputs besides the request that changed since the previous
    # proposal: a pass, a route table, the stop candidates, the buffer, the
    # splits asked. A day they moved is theirs, not the request's.
    other_inputs: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "compared_with": self.compared_with,
            "request": {"from": self.request_from, "to": self.request_to},
            "variant_id": self.variant_id,
            "changes": [c.to_dict() for c in self.changes],
            "outline_again": self.frame,
            "days_reached": self.days_reached,
            "days_differ": self.days_differ,
            "days_kept": self.days_kept,
            "other_inputs": self.other_inputs,
        }

    def issues(self) -> list[Issue]:
        """A day that changed where no change of the request reaches it."""
        outside = sorted(set(self.days_differ or []) - set(self.days_reached))
        if self.frame or not outside or self.other_inputs:
            return []
        days = ", ".join(map(str, outside))
        return [
            Issue(
                code="day_changed_outside_reach",
                severity="warning",
                message=(
                    f"Day(s) {days} differ from {self.compared_with}, but no change of the "
                    "request reaches them. Either something other than the request changed "
                    "(the stop candidates, the places, the splits asked), or the comparison "
                    "maps a field wrongly. Tell the rider what changed on those days."
                ),
                detail={"days": outside, "days_reached": self.days_reached},
            )
        ]
