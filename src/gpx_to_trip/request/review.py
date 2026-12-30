"""A drafted request reviewed against where its values came from: what refuses it, what is warned of, and what a plan answering it must carry (D-42, D-69)."""

from __future__ import annotations

from gpx_to_trip.constants.runs import HANDED_OVER_FIELDS
from gpx_to_trip.constants.stops import LOCKED_DECISIONS, MANDATORY_STOPS
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.request_record import (
    DAY_TERMS,
    LIST_QUOTE_FIELDS,
    RequestRecord,
    list_items,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.request.draft import (
    accounted_fields,
    set_fields,
    subfield_set,
    unaccounted_day_values,
    unquoted_items,
)
from gpx_to_trip.request.versions import (
    assumption_issues,
    day_count_issues,
    lock_issues,
    replacement_issues,
)
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.runs import RequestReview

# Fields a rider decides and the agent may not. A mandatory stop or a locked
# decision is the rider's statement of what this trip is for; assuming one
# would be inventing the request rather than reading it (§1). A rider fact is
# the rider's by definition: an assumed average speed is a figure nobody gave,
# and the project's own model is already the default (D-54). A preference is
# the same, every field of it: a priority among categories the rider never
# stated ranks the trip by a preference nobody gave (D-53), and a rider who
# said nothing about stops, declined places or resupply has no preference --
# supposing one would plan a trip they did not ask for. A dotted key is its
# field's: assuming 'preferences.interests' is assuming a preference.
_RIDER_ONLY_FIELDS: tuple[str, ...] = (
    MANDATORY_STOPS,
    LOCKED_DECISIONS,
    "preferences",
    "rider",
    "notes",
)

# Fields that say where the plan starts and are never derivable from the track.
# ``default_start_time`` has no default anywhere in the project (R-03), so it is
# either the rider's or a labelled assumption, and the same holds for the date
# A-11 fills in.
_TIMING_FIELDS: tuple[str, ...] = ("default_start_time", "start_date")


def review_request(record: RequestRecord, track_found: bool | None = None) -> RequestReview:
    """Check a drafted request against what the rider actually said.

    ``track_found`` is whether the request's ``track`` resolves to a readable
    file, decided by the caller because this module stays off the filesystem.
    None means nobody checked, which is reported rather than passed over: an
    unresolvable track fails at §2 and at every step after it, and the cheapest
    place to say so is before a run has spent anything.
    """
    issues: list[Issue] = []
    issues.extend(_track_issues(record, track_found))
    request = record.request
    accounted = accounted_fields(record)

    both = sorted(set(record.stated) & set(record.assumed))
    if both:
        issues.append(
            Issue(
                code="request_field_stated_and_assumed",
                severity="error",
                message=(
                    f"{', '.join(both)} are recorded as both stated and assumed. A value is "
                    "the rider's or it is the planner's; a field claiming both says neither."
                ),
                detail={"fields": both},
            )
        )

    claimed_twice = sorted(set(record.derived) & (set(record.stated) | set(record.assumed)))
    if claimed_twice:
        issues.append(
            Issue(
                code="request_field_derived_and_quoted",
                severity="error",
                message=(
                    f"{', '.join(claimed_twice)} are recorded as derived and as stated or "
                    "assumed. A value the agent worked out from the rider's words is neither "
                    "their quote nor the agent's guess; one account per value."
                ),
                detail={"fields": claimed_twice},
            )
        )

    unset = sorted(key for key in record.derived if "." in key and not subfield_set(request, key))
    # A dotted quote or assumption naming no value is the same as a whole
    # field accounted for and empty, reported with it below.
    unset_quoted = sorted(
        key
        for key in {*record.stated, *record.assumed}
        if "." in key and not subfield_set(request, key)
    )
    if unset:
        issues.append(
            Issue(
                code="request_derivation_names_no_value",
                severity="warning",
                message=(
                    f"{', '.join(unset)} are derived and carry no value in the request. "
                    "Either the value was lost on the way in, or the derivation belongs in "
                    "open_questions instead."
                ),
                detail={"fields": unset},
            )
        )

    quoted_whole = sorted(key for key in record.stated if key in LIST_QUOTE_FIELDS)
    if quoted_whole:
        issues.append(
            Issue(
                code="request_list_quoted_whole",
                severity="error",
                message=(
                    f"{', '.join(quoted_whole)} {'is' if len(quoted_whole) == 1 else 'are'} "
                    "quoted whole in stated. A list field's items are quoted one by one, in "
                    "quotes, so an edit to one item keeps the others' words (D-42)."
                ),
                detail={"fields": quoted_whole},
            )
        )

    unaccounted = [field for field in set_fields(request) if field not in accounted]
    if DAY_TERMS in unaccounted:
        # Name the day's values, not the whole field: each has its own words.
        named = {*record.stated, *record.assumed, *record.derived}
        unaccounted.remove(DAY_TERMS)
        unaccounted += unaccounted_day_values(request, named)
    unquoted = unquoted_items(record)
    if unaccounted:
        issues.append(
            Issue(
                code="request_field_without_provenance",
                severity="error",
                message=(
                    f"{len(unaccounted)} request field(s) carry a value nothing accounts "
                    f"for: {', '.join(unaccounted)}. Quote what the rider said in 'stated', "
                    "show in 'derived' how it follows from their words, or say in "
                    "'assumed' why the value was supplied. A limit the planner "
                    "invented and one the rider stated are the same field otherwise, which "
                    "is the silence §1 forbids planning around."
                    + (
                        " A list field's items are quoted in quotes, each on its own; "
                        "unquoted: "
                        + "; ".join(
                            f"{key} {', '.join(repr(item) for item in items)}"
                            for key, items in sorted(unquoted.items())
                        )
                        + "."
                        if unquoted
                        else ""
                    )
                ),
                detail={"fields": unaccounted, "unquoted_items": unquoted},
            )
        )

    assumed_decisions = sorted(
        field for field in record.assumed if field.split(".")[0] in _RIDER_ONLY_FIELDS
    )
    if assumed_decisions:
        issues.append(
            Issue(
                code="request_decision_assumed",
                severity="error",
                message=(
                    f"{', '.join(assumed_decisions)} cannot be assumed: that is the rider "
                    "saying what this trip is for. Ask, or leave the field empty and record "
                    "the question — an invented interest or mandatory stop is a request the "
                    "rider never made."
                ),
                detail={"fields": assumed_decisions},
            )
        )

    # A handed-over field needs no provenance entry, so an entry for one is not
    # a value gone missing: it fired on `title` and `track` in pass 2 and cost
    # a `save-request` version that reads like a rider correction and was not
    # one. What the check is for is a field accounted for and empty.
    empty = [
        field
        for field in accounted
        if field not in set_fields(request) and field not in HANDED_OVER_FIELDS
    ] + unset_quoted
    empty += [
        f"{key} {item!r}"
        for key, items in record.quotes.items()
        for item in items
        if item not in list_items(request, key)
    ]
    if empty:
        issues.append(
            Issue(
                code="request_provenance_names_no_value",
                severity="warning",
                message=(
                    f"{', '.join(sorted(empty))} are accounted for and carry no value in the "
                    "request. Either the value was lost on the way in, or the note belongs "
                    "in open_questions instead."
                ),
                detail={"fields": sorted(empty)},
            )
        )

    issues.extend(_timing_issues(record))
    issues.extend(_limit_issues(record))

    if record.open_questions:
        issues.append(
            Issue(
                code="request_has_open_questions",
                severity="info",
                message=(
                    f"{len(record.open_questions)} question(s) about this request are still "
                    "open. Planning may start with them open; what it may not do is answer "
                    "them itself, so each one travels into the plan."
                ),
                detail={"open_questions": list(record.open_questions)},
            )
        )

    return RequestReview(record=record, issues=issues)


def _track_issues(record: RequestRecord, track_found: bool | None) -> list[Issue]:
    """The track is what the whole plan is about, so it has to resolve."""
    if track_found is True:
        return []
    if track_found is None:
        return [
            Issue(
                code="request_track_unchecked",
                severity="warning",
                message=(
                    f"Nothing checked whether {record.request.track!r} resolves to a "
                    "readable file, so whether this plan has a route is unknown rather "
                    "than established."
                ),
                detail={"track": record.request.track},
            )
        ]
    return [
        Issue(
            code="request_track_not_found",
            severity="error",
            message=(
                f"{record.request.track!r} does not resolve to a readable file. The track is "
                "what the whole plan is about: §2 cannot inspect it, §3 cannot search along "
                "it, no day can be placed on it and no export can cut it. Fix the path with "
                "the rider rather than planning around it."
            ),
            detail={"track": record.request.track},
        )
    ]


def _timing_issues(record: RequestRecord) -> list[Issue]:
    """When the ride starts is the rider's or a labelled assumption, never silent."""
    issues: list[Issue] = []
    assumed_timing = sorted(field for field in _TIMING_FIELDS if field in record.assumed)
    if assumed_timing:
        issues.append(
            Issue(
                code="request_timing_assumed",
                severity="info",
                message=(
                    f"{', '.join(assumed_timing)} was assumed rather than stated: "
                    + "; ".join(f"{field} — {record.assumed[field]}" for field in assumed_timing)
                    + ". It has to reach the plan's own assumptions, not only this record "
                    "(R-03, A-11)."
                ),
                detail={field: record.assumed[field] for field in assumed_timing},
            )
        )
    if record.request.start_date is None:
        issues.append(
            Issue(
                code="request_has_no_start_date",
                severity="info",
                message=(
                    "The request fixes no start date, so every day's date is unknown until "
                    "one is given. A-11's assumption of tomorrow belongs in the plan, where "
                    "a reader meets it, and a different date shifts every date and nothing "
                    "else."
                ),
                detail={"start_date": None},
            )
        )
    return issues


def _limit_issues(record: RequestRecord) -> list[Issue]:
    """A preference and a hard limit are different statements (D-03, R-02)."""
    limits = record.request.limits
    stated = " ".join(v for k, v in record.stated.items() if k.split(".")[0] == "limits")
    assumed = " ".join(v for k, v in record.assumed.items() if k.split(".")[0] == "limits")
    set_limits = [
        name
        for name, value in limits.model_dump().items()
        if value is not None and value != limits.__class__.model_fields[name].get_default()
    ]
    issues: list[Issue] = []
    # A buffer is time kept, not a bound: alone it leaves every day unbounded (D-74).
    bounded = any(
        held.model_dump(exclude_none=True, exclude={"buffer_minutes"})
        for held in (limits, *(terms.limits for terms in record.request.day_terms.values()))
    )
    if not bounded:
        issues.append(
            Issue(
                code="request_states_no_limits",
                severity="warning",
                message=(
                    "The request states no daily limit at all, so nothing bounds a day but "
                    "the track. A plan is still possible and every day will pass every "
                    "limit, which is a weaker statement than it looks."
                ),
                detail={"limits": []},
            )
        )
    # The trip's limits, then each day stating its own, read as that day resolves them.
    for day, resolved in [
        (None, limits),
        *((day, record.request.for_day(day).limits) for day in record.request.day_terms),
    ]:
        if (
            resolved.preferred_distance_km is None
            or resolved.max_distance_km is None
            or resolved.preferred_distance_km <= resolved.max_distance_km
        ):
            continue
        on = "" if day is None else f" on day {day}"
        issues.append(
            Issue(
                code="request_preferred_exceeds_max",
                severity="error",
                message=(
                    f"The preferred distance{on} {resolved.preferred_distance_km:.0f} km is "
                    f"past the maximum {resolved.max_distance_km:.0f} km, so no day can "
                    "satisfy both. One of the two was read as the other (D-03)."
                ),
                detail={
                    "preferred_distance_km": resolved.preferred_distance_km,
                    "max_distance_km": resolved.max_distance_km,
                    **({"day": day} if day is not None else {}),
                },
            )
        )
    derived = any(key == "limits" or key.startswith("limits.") for key in record.derived)
    if set_limits and not (stated.strip() or assumed.strip() or derived):
        # Covered by request_field_without_provenance; this says what it costs.
        issues.append(
            Issue(
                code="request_limits_without_the_riders_words",
                severity="warning",
                message=(
                    f"The request sets {', '.join(set_limits)} and nothing quotes the rider "
                    "on them. Which of these is a preference and which is a hard limit is "
                    "the one thing §1 cannot derive, and a hard limit is never relaxed to "
                    "make a plan fit (R-02)."
                ),
                detail={"limits": set_limits},
            )
        )
    return issues


def spare_time_issues(request: TripRequest, days: list[DayPlan]) -> list[Issue]:
    """Each agreement to fill a day whose lines the plan does not hold as that day's stops (D-68).

    An agreement is the lines the rider said yes to: each must be answered by a
    stop of the entry's day -- joined by ``candidate_id``, never by name -- or
    the plan is refused, ``spare_time_not_placed``; so is an entry naming no
    line, an agreement nothing has placed yet. A plan that dropped a line, moved
    it to ``unresolved_stops`` or to another day reads otherwise as a plan with
    fewer stops. The entry's minutes are the rider's figure, a ceiling, a target
    or a floor in their words: no check reads them, since the rider's yes to the
    priced lines is the agreement. An entry the rider released in their own
    words needs no placing (D-72's release).
    """
    by_day = {day.day: day for day in days}
    issues: list[Issue] = []
    agreed = [(n, t) for n, terms in request.day_terms.items() for t in terms.spare_time_taken]
    for number, taken in agreed:
        if taken.released is not None:
            continue
        day = by_day.get(number)
        answered = {stop.candidate_id for stop in (day.stops if day is not None else [])}
        missing = [
            line for line in taken.lines if candidate_id(MANDATORY_STOPS, line) not in answered
        ]
        if taken.lines and not missing:
            continue
        figure = f" ({taken.minutes:g} min)" if taken.minutes is not None else ""
        what = (
            "names no stop line yet"
            if not taken.lines
            else "names "
            + ", ".join(repr(line) for line in missing)
            + f", which no stop of day {number} in this plan answers"
        )
        issues.append(
            Issue(
                code="spare_time_not_placed",
                severity="error",
                message=(
                    f"The rider agreed to fill day {number}'s spare time{figure} "
                    f"({taken.stated!r}), and the agreement {what}. Place the lines the rider "
                    "said yes to as that day's stops (§5's proposal), or record the rider's "
                    f"release in their words in day_terms.{number}.spare_time_taken's released."
                ),
                detail={
                    "day": number,
                    "agreed_minutes": taken.minutes,
                    "lines": list(taken.lines),
                    "lines_not_placed": missing,
                },
            )
        )
    return issues


def plan_input_issues(
    plan_request: TripRequest,
    record: RequestRecord,
    record_path: str,
    candidates_request: str | None,
) -> list[Issue]:
    """Why a plan cannot be saved against this request version (D-56).

    A plan's ``request`` is a copy of the record's, and a copy that differs is a
    retyped figure (SKILL §7), so it is refused with the fields that differ.
    The stop candidates the plan answers have to have been resolved against the
    same version, or the plan's two inputs disagree about what was asked.
    """
    issues: list[Issue] = []
    if plan_request != record.request:
        given = plan_request.model_dump(mode="json")
        recorded = record.request.model_dump(mode="json")
        differ = sorted(key for key in recorded if given.get(key) != recorded.get(key))
        issues.append(
            Issue(
                "plan_request_mismatch",
                "error",
                f"The plan's request differs from {record_path} in {', '.join(differ)}. "
                "Copy the request from the record; a change the rider made is a new "
                "save-request version, not an edit in the plan.",
                {"request_record": record_path, "fields": differ},
            )
        )
    if candidates_request is not None and candidates_request != record_path:
        issues.append(
            Issue(
                "plan_inputs_disagree",
                "error",
                f"The stop candidates were resolved against {candidates_request} and the "
                f"plan answers {record_path}. Run resolve-stops against the request the plan "
                "answers, or name that version with --request.",
                {"request_record": record_path, "candidates_request_record": candidates_request},
            )
        )
    return issues


def save_issues(
    record: RequestRecord,
    previous: RequestRecord | None,
    previous_path: str | None,
    track_found: bool,
) -> list[Issue]:
    """What saving ``record`` finds: the review, every lock of the version before it (D-72),
    each assumption over a value the rider gave (D-42), each day's values a day count
    change carries (D-105), its edits (D-42)."""
    return [
        *review_request(record, track_found=track_found).issues,
        *lock_issues(previous, record, previous_path),
        *assumption_issues(previous, record, previous_path),
        *day_count_issues(previous, record, previous_path),
        *replacement_issues(previous, record, previous_path),
    ]
