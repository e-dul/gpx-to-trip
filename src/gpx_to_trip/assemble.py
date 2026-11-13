"""Build one day of a plan from the documents a run already holds.

Hand-assembly was the one place in the whole workflow where a consistently
wrong figure passed every check: `save-plan` validates a structure and
`validate-plan` checks a plan against itself, so a day whose figures were
retyped agrees with itself and is still wrong. Both runs of slice 3 and the
run of slice 4 used a script of about 150 lines to copy values across, which
mitigated the risk without removing it.

Nothing here calculates. Every figure is read from the day's schedule response
and its resolved stops exactly as those documents carry them, and where the
two disagree the day is refused rather than reconciled: a stop list the
schedule's own stop time does not cover is two documents stitched together,
which is the fault this module exists to remove.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .models import DayJudgement, DayPlan, PlannedStop
from .result import Issue
from .schedule import ride_position

# Fields the schedule carries on a stop that a ``PlannedStop`` does not define.
# They are the rule's own working -- where the stop fell in riding time, and
# what the criterion that placed it was -- and dropping them is listed in the
# response rather than done quietly, because a dropped field is the one thing
# an assembly tool must not do silently. The criterion reaches the plan as the
# opening of the stop's note, which is where a reader meets it.
# Fields a schedule or a stop document carries on a stop that are not part of
# a planned stop. ``osm_type``/``osm_id`` are how a decided stop names the
# place it was placed against (D-40, D-37); they are the join, not a citation,
# and a plan carrying them would be asserting a reference no check reads.
SCHEDULE_ONLY_STOP_FIELDS: frozenset[str] = frozenset(
    {"after_h", "criterion", "osm_type", "osm_id"}
)

# How far the stops' own durations may sit from the schedule's stop time before
# the day is refused. Half a minute is rounding between a figure in hours and
# durations in minutes, not a difference of substance.
STOP_TIME_TOLERANCE_MIN = 0.5

# How far the day's distance may sit from its span before it is reported. Day
# boundaries snap to recorded track points (D-07), so a small difference is
# expected and a large one means the span and the distance came from different
# days.
SPAN_TOLERANCE_KM = 0.1


@dataclass(frozen=True)
class AssembledDay:
    """One built day, with what assembling it found."""

    day: DayPlan
    issues: list[Issue] = field(default_factory=list)
    dropped_fields: dict[str, list[str]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """A bounded summary; the day itself goes to a run artifact (D-02d)."""
        stops = self.day.stops
        return {
            "day": self.day.day,
            "date": self.day.date.isoformat() if self.day.date else None,
            "start_time": self.day.start_time.isoformat(timespec="minutes")
            if self.day.start_time
            else None,
            "start_km": self.day.start_km,
            "end_km": self.day.end_km,
            "distance_km": self.day.distance_km,
            "ascent_m": self.day.ascent_m,
            "stops": len(stops),
            "stop_minutes": round(sum(stop.duration_min for stop in stops), 1),
            "off_ride_minutes": round(
                sum(
                    stop.duration_min
                    for stop in stops
                    if ride_position(stop.at_km, self.day.start_km, self.day.end_km)
                    in ("before_ride", "after_ride")
                ),
                1,
            ),
            "derived_stops": sum(1 for stop in stops if stop.derived),
            "stops_with_a_search": sum(1 for stop in stops if stop.search is not None),
            "overnight": self.day.overnight.area if self.day.overnight else None,
            "assumptions": len(self.day.assumptions),
            "uncertainties": len(self.day.uncertainties),
            "provisional": self.day.provisional,
            "dropped_fields": self.dropped_fields,
        }


def schedule_payload(document: dict[str, Any]) -> dict[str, Any]:
    """The schedule figures, whether the caller passed the envelope or its data.

    Both are things a caller has in hand -- a saved response and the artifact
    `match-stops` writes -- and neither is wrong to pass.
    """
    data = document.get("data", document)
    if isinstance(data, dict):
        return data
    raise ValueError("The schedule document's 'data' is not an object.")


def assemble_day(
    schedule: dict[str, Any],
    stop_documents: list[dict[str, Any]] | None = None,
    judgement: DayJudgement | None = None,
    start_km: float | None = None,
    end_km: float | None = None,
) -> AssembledDay:
    """Build a ``DayPlan`` from a schedule response and the day's stops.

    ``stop_documents`` are documents carrying a ``stops`` list -- typically the
    `match-stops` artifact, plus one file per stop decided on afterwards, such
    as an area taken from `propose-areas`. They are concatenated and ordered
    along the route, rather than edited into one file, because a step that
    rewrites another step's artifact destroys the evidence of the first (L-09).

    Raises ``ValueError`` where the inputs cannot produce a day at all. A
    missing span is such a case: a day whose start and end are unknown has no
    position on the route, and a zero would be a figure the input did not
    carry (D-04).
    """
    judgement = judgement or DayJudgement()
    issues: list[Issue] = []

    day_number = schedule.get("day")
    if not isinstance(day_number, int) or day_number < 1:
        raise ValueError("The schedule document carries no day number.")

    distance_km = _first_number(schedule.get("distance_km"))
    if distance_km is None:
        raise ValueError("The schedule document carries no distance.")

    span = schedule.get("span") if isinstance(schedule.get("span"), dict) else {}
    resolved_start = _first_number(start_km, span.get("requested_from_km"))
    resolved_end = _first_number(end_km, span.get("requested_to_km"))
    if resolved_start is None or resolved_end is None:
        raise ValueError(
            "The day's start and end along the route are unknown: the schedule carries no "
            "span, and --start-km/--end-km were not given. A day cannot be placed on the "
            "route without them, and zero is not a position the input supplied."
        )

    stops, dropped = _collect_stops(stop_documents, schedule)
    issues.extend(_stop_time_issues(stops, schedule, resolved_start, resolved_end))
    issues.extend(_span_issues(resolved_start, resolved_end, distance_km))
    issues.extend(_position_issues(stops, resolved_start, resolved_end))
    if dropped:
        issues.append(
            Issue(
                code="stop_fields_dropped",
                severity="info",
                message=(
                    "Fields the schedule carries on a stop are not part of a planned stop "
                    "and were left out of the day: "
                    + ", ".join(f"{name} ({', '.join(fields)})" for name, fields in dropped.items())
                    + ". They stay readable in the document they came from."
                ),
                detail={"dropped": {name: sorted(fields) for name, fields in dropped.items()}},
            )
        )

    day = DayPlan(
        day=day_number,
        date=judgement.date,
        start_time=_start_time(schedule.get("start_time")),
        start_km=resolved_start,
        end_km=resolved_end,
        distance_km=distance_km,
        ascent_m=schedule.get("ascent_m"),
        stops=stops,
        overnight=judgement.overnight,
        boundary_reason=judgement.boundary_reason,
        schedule=schedule,
        assumptions=list(judgement.assumptions),
        uncertainties=list(judgement.uncertainties),
        provisional=judgement.provisional,
    )
    return AssembledDay(day=day, issues=issues, dropped_fields=dropped)


def _collect_stops(
    stop_documents: list[dict[str, Any]] | None,
    schedule: dict[str, Any],
) -> tuple[list[PlannedStop], dict[str, list[str]]]:
    """Every stop from every document, ordered along the route.

    With no document given, the schedule's own stops are the day's stops: a
    day whose stop time was derived and never matched still has the positions
    the rule placed.
    """
    documents = stop_documents if stop_documents else [schedule]
    dropped: dict[str, list[str]] = {}
    stops: list[PlannedStop] = []
    for document in documents:
        entries = document.get("stops")
        if not isinstance(entries, list):
            continue
        for entry in entries:
            # A non-dict is left to pydantic, which names the field and the
            # type rather than reporting that something somewhere is wrong.
            fields = set(entry) if isinstance(entry, dict) else set()
            kept = (
                {
                    key: value
                    for key, value in entry.items()
                    if key in fields - SCHEDULE_ONLY_STOP_FIELDS
                }
                if fields
                else entry
            )
            stop = PlannedStop.model_validate(kept)
            left_out = sorted(fields & SCHEDULE_ONLY_STOP_FIELDS)
            if left_out:
                dropped.setdefault(stop.name, []).extend(left_out)
            stops.append(stop)

    # Unplaced stops keep the order they were given in: sorting None against a
    # kilometre would invent a position for them.
    placed = sorted((s for s in stops if s.at_km is not None), key=lambda s: s.at_km or 0.0)
    unplaced = [s for s in stops if s.at_km is None]
    return [*placed, *unplaced], dropped


def _stop_time_issues(
    stops: list[PlannedStop],
    schedule: dict[str, Any],
    start_km: float,
    end_km: float,
) -> list[Issue]:
    """Refuse a stop list the schedule's own figures do not cover.

    This is the check hand-assembly had no equivalent of. A day built from one
    document's figures and another's stops agrees with itself afterwards --
    `validate-plan` recomputes the budget from the plan's own stops, so it sees
    a day that is consistent and wrong by the time it reads it.

    A stop with no riding on one side of it is matched against the schedule's
    ``off_ride_time_h`` rather than its stop time (D-39), by the same rule the
    schedule classified it with -- so the day's own figures are what decides,
    and the two documents still have to agree about every minute.
    """
    stop_time_h = schedule.get("stop_time_h")
    if not isinstance(stop_time_h, int | float):
        return []

    off_ride: list[PlannedStop] = []
    in_ride: list[PlannedStop] = []
    for stop in stops:
        position = ride_position(stop.at_km, start_km, end_km)
        (off_ride if position in ("before_ride", "after_ride") else in_ride).append(stop)

    issues = _budget_issues(in_ride, schedule, stop_time_h)
    return issues + _off_ride_issues(off_ride, schedule)


def _budget_issues(
    in_ride: list[PlannedStop],
    schedule: dict[str, Any],
    stop_time_h: float,
) -> list[Issue]:
    """Report the day's breaks totalling something its stop time does not."""
    expected_min = float(stop_time_h) * 60.0
    actual_min = sum(stop.duration_min for stop in in_ride)
    difference = actual_min - expected_min
    if abs(difference) <= STOP_TIME_TOLERANCE_MIN:
        return []

    # The schedule's own additions, named in the remedy: a day short of them is
    # a day assembled without the stop documents its stop time was built from,
    # which is a different fix from re-evaluating the day.
    additions = schedule.get("stop_additions")
    named = (
        [
            entry.get("name")
            for entry in additions
            if isinstance(entry, dict) and entry.get("name") is not None
        ]
        if isinstance(additions, list)
        else []
    )
    remedy = (
        "The two came from different evaluations: re-run evaluate-day for the stops this "
        "day actually holds, and assemble from that response."
    )
    if named and difference < 0:
        remedy = (
            f"That schedule's stop time includes {len(named)} addition(s) — "
            + ", ".join(str(name) for name in named)
            + " — whose stops are not in the documents this day was assembled from. Pass "
            "each addition's own file to --stops as well, or re-run evaluate-day without it."
        )
    return [
        Issue(
            code="stop_time_disagrees_with_schedule",
            severity="error",
            message=(
                f"The day's breaks total {actual_min:.1f} minutes while its schedule budgets "
                f"{expected_min:.1f}. {remedy}"
            ),
            detail={
                "stop_minutes": round(actual_min, 3),
                "schedule_stop_minutes": round(expected_min, 3),
                "difference_min": round(difference, 3),
                "tolerance_min": STOP_TIME_TOLERANCE_MIN,
                "schedule_stop_additions": named,
            },
        )
    ]


def _off_ride_issues(off_ride: list[PlannedStop], schedule: dict[str, Any]) -> list[Issue]:
    """Report a before- or after-ride activity the schedule did not budget for.

    A schedule that put those minutes in its stop budget instead is the state
    D-39 ends: the time competes for a day limit written for the day the rider
    rides. Re-evaluating with the stop as a ``--stop-addition`` is what moves
    it, and the remedy says so rather than leaving the figure to be reconciled.
    """
    off_ride_h = schedule.get("off_ride_time_h")
    expected_min = float(off_ride_h) * 60.0 if isinstance(off_ride_h, int | float) else 0.0
    actual_min = sum(stop.duration_min for stop in off_ride)
    difference = actual_min - expected_min
    if abs(difference) <= STOP_TIME_TOLERANCE_MIN:
        return []
    return [
        Issue(
            code="off_ride_time_disagrees_with_schedule",
            severity="error",
            message=(
                f"The day's before- and after-ride activities total {actual_min:.1f} minutes "
                f"while its schedule budgets {expected_min:.1f}. A stop with no riding on "
                "one side of it is time off the bike at one end of the day rather than a "
                "break in it (D-39), so it has to reach the schedule as a stop addition: "
                "re-run evaluate-day with its file as --stop-addition and assemble from "
                "that response."
            ),
            detail={
                "off_ride_minutes": round(actual_min, 3),
                "schedule_off_ride_minutes": round(expected_min, 3),
                "difference_min": round(difference, 3),
                "tolerance_min": STOP_TIME_TOLERANCE_MIN,
                "stops": [stop.name for stop in off_ride],
            },
        )
    ]


def _span_issues(start_km: float, end_km: float, distance_km: float) -> list[Issue]:
    """Report a span and a distance that describe different stretches."""
    issues: list[Issue] = []
    if end_km < start_km:
        issues.append(
            Issue(
                code="day_ends_before_it_starts",
                severity="error",
                message=f"The day runs from km {start_km:.3f} to km {end_km:.3f}.",
                detail={"start_km": start_km, "end_km": end_km},
            )
        )
        return issues
    span_km = end_km - start_km
    if abs(span_km - distance_km) > SPAN_TOLERANCE_KM:
        issues.append(
            Issue(
                code="distance_disagrees_with_span",
                severity="warning",
                message=(
                    f"The day's span covers {span_km:.3f} km while its distance reads "
                    f"{distance_km:.3f} km. Boundaries snap to recorded track points, which "
                    "accounts for metres and not for this."
                ),
                detail={
                    "span_km": round(span_km, 3),
                    "distance_km": round(distance_km, 3),
                    "tolerance_km": SPAN_TOLERANCE_KM,
                },
            )
        )
    return issues


def _position_issues(stops: list[PlannedStop], start_km: float, end_km: float) -> list[Issue]:
    """Report a stop the day does not ride past."""
    outside = [
        {"stop": stop.name, "at_km": stop.at_km}
        for stop in stops
        if stop.at_km is not None
        and not (start_km - SPAN_TOLERANCE_KM <= stop.at_km <= end_km + SPAN_TOLERANCE_KM)
    ]
    if not outside:
        return []
    return [
        Issue(
            code="stop_outside_the_day",
            severity="error",
            message=(
                f"{len(outside)} stop(s) sit outside the day's own stretch of "
                f"km {start_km:.1f}-{end_km:.1f}, so this day's rider never reaches them."
            ),
            detail={"stops": outside, "start_km": start_km, "end_km": end_km},
        )
    ]


def _first_number(*values: Any) -> float | None:
    """The first value that is a number, or None when none is."""
    for value in values:
        if isinstance(value, int | float) and not isinstance(value, bool):
            return float(value)
    return None


def _start_time(value: Any) -> str | None:
    """The schedule's start time as written, for pydantic to parse or reject."""
    return value if isinstance(value, str) else None


def judge_variant_day(day: DayPlan, judgement: DayJudgement | None) -> DayPlan:
    """A stage variant's day with the agent's judgement laid over it (slice 7e task 10).

    The figures and the stops are the variant's and are not touched. What the
    judgement adds is what no tool decides: the date where it differs, an
    overnight area named for the rider in place of the variant's kilometre
    range, the boundary's reason, assumptions, and uncertainties. Uncertainties
    are joined rather than replaced, and a provisional day stays provisional:
    the variant marked it for an unresolved line the judgement cannot settle
    (D-15).
    """
    if judgement is None:
        return day
    # Validated again rather than copied: the joined lists keep the model's bounds.
    return DayPlan.model_validate(
        {
            **day.model_dump(),
            "date": judgement.date or day.date,
            "overnight": judgement.overnight or day.overnight,
            "boundary_reason": judgement.boundary_reason or day.boundary_reason,
            "assumptions": [*day.assumptions, *judgement.assumptions],
            "uncertainties": [
                *day.uncertainties,
                *(u for u in judgement.uncertainties if u not in day.uncertainties),
            ],
            "provisional": day.provisional or judgement.provisional,
        }
    )
