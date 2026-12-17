"""What §1 establishes: a request fit to plan from, and where its values came from.

A rider arrives with a track and a sentence, not with JSON. The agent turns
that into a `TripRequest`, and this is what checks the turn: every field the
request sets is quoted from the rider, worked out from their words, or labelled
as an assumption, a decision
the rider made is never an assumption, and what is still open is carried rather
than settled (D-42, D-69).

The rule it enforces is procedure §1's: do not plan around a silence. A limit
the agent supplied and a limit the rider stated are indistinguishable in a
`TripRequest`, so the distinction has to be recorded beside it or it does not
exist.

Nothing here touches the network or the filesystem; the command line reads the
documents and this module does the checking. What a version must keep of the
one before it is `request_versions`.

Whether the request's track resolves is decided by the command line and passed
in, and nobody having checked it is reported as unknown rather than assumed
either way.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from typing import Any

from gpx_to_trip.constants.stops import LOCKED_DECISIONS, MANDATORY_STOPS
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import (
    DailyLimits,
    DayTerms,
    RiderFacts,
    RiderPreferences,
    RouteInterval,
    SpareTimeTaken,
    StopRhythm,
    Stretch,
    TripRequest,
)
from gpx_to_trip.models.request_record import (
    DAY_TERMS,
    LIST_QUOTE_FIELDS,
    NESTED_REQUEST_FIELDS,
    RENAMED_REQUEST_FIELDS,
    Derivation,
    RequestAmendment,
    RequestRecord,
    day_key,
    list_items,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.request_versions import (
    amend_record,
    day_count_issues,
    lock_issues,
    replacement_issues,
)
from gpx_to_trip.types.result import Issue, Refusal
from gpx_to_trip.types.runs import RequestReview

__all__ = [
    "accounted_fields",
    "drafted_record",
    "example_record",
    "plan_input_issues",
    "refusal_reason",
    "review_request",
    "save_issues",
    "set_fields",
    "spare_time_issues",
    "unquoted_items",
]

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


# What the rider handed over rather than decided, so it needs no provenance of
# its own: the trip's name and the track the whole plan is about.
_HANDED_OVER_FIELDS: tuple[str, ...] = ("title", "track")

# Always accounted for, even when it happens to equal the project's own
# default: there is no default start time anywhere (R-03), so the value is
# either the rider's or an assumption, never a fact about the request.
_ALWAYS_ACCOUNTED_FIELDS: tuple[str, ...] = ("default_start_time",)


def set_fields(request: TripRequest) -> list[str]:
    """The request's fields that carry a value, so each can be accounted for.

    A field left at its default carries nothing and needs no provenance: an
    empty ``interests`` says the rider named none. The comparison is against a
    request holding only what the rider handed over, dumped the same way, so a
    nested model compares as the data it serialises to rather than as an object
    that is never equal to a dict.
    """
    dumped = request.model_dump()
    baseline = TripRequest(
        title=request.title,
        track=request.track,
        default_start_time=request.default_start_time,
    ).model_dump()
    return sorted(
        field
        for field, value in dumped.items()
        if field not in _HANDED_OVER_FIELDS
        and (field in _ALWAYS_ACCOUNTED_FIELDS or (value is not None and value != baseline[field]))
    )


def accounted_fields(record: RequestRecord) -> set[str]:
    """The request fields the record accounts for, in any of its three accounts.

    A field is accounted for when an account names it, or -- for a field with
    fields of its own -- when the accounts name every one of those that
    carries a value by its dotted key, so a limit worked out from the rider's
    words beside one they stated needs no quote standing in for both, and each
    preference keeps its own quote. A list field is quoted item by item in
    ``quotes``: it is accounted for when every item is, or an assumption or a
    derivation names it whole, and a whole-field quote never stands in.
    """
    named = {key for key in record.stated if key not in LIST_QUOTE_FIELDS}
    named |= {*record.assumed, *record.derived}
    unquoted = unquoted_items(record)
    named |= {
        key for key in LIST_QUOTE_FIELDS if list_items(record.request, key) and key not in unquoted
    }
    accounted = {key for key in named if "." not in key}
    if record.request.day_terms and not unaccounted_day_values(record.request, named):
        accounted.add(DAY_TERMS)
    for field in NESTED_REQUEST_FIELDS:
        if field in accounted:
            continue
        carrying = _carrying(record.request, field)
        if carrying and all(f"{field}.{name}" in named for name in carrying):
            accounted.add(field)
    return accounted - {key.split(".")[0] for key in unquoted}


def day_values(request: TripRequest) -> list[str]:
    """Each value the request's days state, by its path: a start time, a day's limit.

    A day's ``spare_time_taken`` is not among them: each entry quotes the
    rider itself (D-68).
    """
    return [
        path
        for day, terms in request.day_terms.items()
        for path in (
            *([f"{DAY_TERMS}.{day}.start_time"] if terms.start_time is not None else []),
            *(
                f"{DAY_TERMS}.{day}.limits.{name}"
                for name in terms.limits.model_dump(exclude_none=True)
            ),
        )
    ]


def unaccounted_day_values(request: TripRequest, named: set[str]) -> list[str]:
    """The day values no key in ``named`` accounts for, by the value's path or a prefix of it."""
    return [
        path
        for path in day_values(request)
        if not any(".".join(path.split(".")[:n]) in named for n in range(1, path.count(".") + 2))
    ]


def unquoted_items(record: RequestRecord) -> dict[str, list[str]]:
    """Each list field's items no quote accounts for, by field (D-42).

    An assumption or a derivation naming the list field accounts for all its
    items; nothing else does but each item's own quotes.
    """
    found: dict[str, list[str]] = {}
    for key in LIST_QUOTE_FIELDS:
        if key in record.assumed or key in record.derived:
            continue
        quoted = record.quotes.get(key, {})
        missing = [item for item in list_items(record.request, key) if not quoted.get(item)]
        if missing:
            found[key] = missing
    return found


def _carrying(request: TripRequest, field: str) -> list[str]:
    """The fields of a nested request field that differ from their default."""
    nested = getattr(request, field)
    default = type(nested)().model_dump()
    return [
        name
        for name, value in nested.model_dump().items()
        if value is not None and value != default.get(name)
    ]


def _subfield_set(request: TripRequest, key: str) -> bool:
    parsed = day_key(key)
    if parsed is not None:
        day, tail = parsed
        prefix = f"{DAY_TERMS}.{day}" + (f".{tail}" if tail else "")
        terms = request.day_terms.get(day)
        if tail == "spare_time_taken":
            return bool(terms and terms.spare_time_taken)
        return any(path == prefix or path.startswith(f"{prefix}.") for path in day_values(request))
    field, _, sub = key.partition(".")
    return sub in _carrying(request, field)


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

    unset = sorted(key for key in record.derived if "." in key and not _subfield_set(request, key))
    # A dotted quote or assumption naming no value is the same as a whole
    # field accounted for and empty, reported with it below.
    unset_quoted = sorted(
        key
        for key in {*record.stated, *record.assumed}
        if "." in key and not _subfield_set(request, key)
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
        if field not in set_fields(request) and field not in _HANDED_OVER_FIELDS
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
    days_own = any(terms.limits != DailyLimits() for terms in record.request.day_terms.values())
    if not set_limits and not days_own:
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
    """Each day's agreed spare minutes a plan does not place (D-68).

    The day's stops answering the entry's lines -- joined by ``candidate_id``,
    never by name -- hold the minutes it agreed, each stop's minutes and its
    detour, since an agreed figure is day time (D-86), or the plan is refused,
    ``spare_time_not_placed``. A plan that dropped a line, or never got one,
    reads otherwise as a plan with fewer stops. An entry the rider released in
    their own words needs no placing (D-72's release).
    """
    by_day = {day.day: day for day in days}
    issues: list[Issue] = []
    agreed = [(n, t) for n, terms in request.day_terms.items() for t in terms.spare_time_taken]
    for number, taken in agreed:
        if taken.released is not None:
            continue
        ids = {candidate_id(MANDATORY_STOPS, line) for line in taken.lines}
        day = by_day.get(number)
        answering = [
            stop for stop in (day.stops if day is not None else []) if stop.candidate_id in ids
        ]
        # A stop with no place taken is a position on the route: no detour.
        detours = sum(stop.detour_min or 0.0 for stop in answering)
        placed = sum(stop.duration_min for stop in answering) + detours
        if placed + 0.5 >= taken.minutes:
            continue
        issues.append(
            Issue(
                code="spare_time_not_placed",
                severity="error",
                message=(
                    f"The rider agreed to {taken.minutes:g} more minutes on day {number} "
                    f"({taken.stated!r}), and this plan's stops answering "
                    + (
                        ", ".join(repr(line) for line in taken.lines)
                        if taken.lines
                        else "no line, since spare_time_taken names none"
                    )
                    + f" hold {placed:.0f}, their detours' {detours:.0f} included. Place them as stop lines (§5's proposal, the "
                    "rider's yes), or record the rider's release in their words in "
                    f"day_terms.{number}.spare_time_taken's released."
                ),
                detail={
                    "day": number,
                    "agreed_minutes": taken.minutes,
                    "placed_minutes": round(placed, 1),
                    "detour_minutes": round(detours, 1),
                    "lines": list(taken.lines),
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


def example_record() -> dict[str, Any]:
    """A small ``RequestRecord`` that `save-request` accepts, for `schema --example`.

    It shows the three accounts side by side -- a quote, an assumption with its
    reason, a value worked out from the rider's words -- because which one a
    value goes in is what the schema's descriptions take 19 KB to say. Built
    from the models and held by a test to :func:`review_request`, so it cannot
    drift from what the command accepts. Every name is a placeholder, so
    nothing in it reads as a place on a route.
    """
    record = RequestRecord(
        request=TripRequest(
            title="Example Town to Example Lake, one day",
            track="input/example.gpx",
            start_date=dt.date(2026, 6, 6),
            days=1,
            default_start_time=dt.time(9, 0),
            stretches=[Stretch(country="PL", time_zone="Europe/Warsaw")],
            limits=DailyLimits(preferred_distance_km=80, max_day_duration_h=8),
            rider=RiderFacts(avg_speed_kmh=18),
            preferences=RiderPreferences(
                interests=["castles would be nice"],
                interest_categories=["attraction"],
                stop_preferences=["short looks from outside, 5 min at most"],
                break_every=StopRhythm(every=RouteInterval(km=25), minutes=5, prefer=["supplies"]),
            ),
            mandatory_stops=[
                "lunch in Example Village, about 40 min",
                "20 min at Example Lake",
            ],
            day_terms={
                1: DayTerms(
                    spare_time_taken=[
                        SpareTimeTaken(
                            minutes=20,
                            stated="yes, 20 min at the lake",
                            lines=["20 min at Example Lake"],
                        )
                    ]
                )
            },
            notes="Carries food until Example Village: 'I have food until lunch'.",
        ),
        quotes={
            "mandatory_stops": {
                "lunch in Example Village, about 40 min": [
                    "lunch in Example Village, 40 minutes or so"
                ],
                "20 min at Example Lake": ["yes, 20 min at the lake"],
            },
            "preferences.interests": {"castles would be nice": ["castles would be nice"]},
            "preferences.stop_preferences": {
                "short looks from outside, 5 min at most": ["just a quick look, 5 min max"]
            },
        },
        stated={
            "start_date": "Saturday 6 June",
            "days": "a day ride",
            "default_start_time": "starting around 9:00",
            "limits.preferred_distance_km": "about 80 km",
            "rider.avg_speed_kmh": "I average 18 km/h",
            "preferences.break_every": "a quick 5 min stop at a shop every 25 km or so",
            "preferences.interest_categories": "castles would be nice",
            "notes": "I have food until lunch",
        },
        assumed={"stretches": "The route is in Poland; the rider named no country or zone."},
        derived={
            "limits.max_day_duration_h": Derivation(
                from_words=["starting around 9:00", "train home ~17:00"],
                reasoning="From a 09:00 start to a 17:00 train is 8 hours.",
            )
        },
        open_questions=["Whether the 17:00 train is firm or a later one would do."],
        source="conversation",
    )
    return record.model_dump(mode="json", exclude_defaults=True)


def drafted_record(
    payload: Any, source: str, previous: RequestRecord | None, amend: bool
) -> tuple[RequestRecord | None, list[Issue]]:
    """The record a ``save-request`` draft makes, or None with why it cannot be made.

    An amendment applies to ``previous``, the run's newest version, which it
    needs. A whole record stands on its own; a bare ``TripRequest``, which a
    rider who wrote their own file hands over, is accepted with ``source`` and
    accounted for by nothing, which the review says.
    """
    if amend:
        if previous is None:
            raise Refusal(
                "amend_without_request",
                "This run holds no request record to amend. Save the whole record first.",
            )
        return amend_record(
            previous, RequestAmendment.model_validate(_without_empty_renamed(payload))
        )
    if isinstance(payload, dict) and "request" not in payload:
        payload = {"request": payload, "source": source}
    payload = _without_empty_renamed(payload)
    renamed = _renamed_in_draft(payload)
    if renamed:
        return None, [
            Issue(
                code="request_field_renamed",
                severity="error",
                message=(
                    f"The draft names {', '.join(renamed)}, which a request no longer holds: "
                    "a day's values are held per day, "
                    + "; ".join(f"{old} is now {RENAMED_REQUEST_FIELDS[old]}" for old in renamed)
                    + ". Write them under day_terms; a version saved before is read as it was."
                ),
                detail={
                    "fields": renamed,
                    "renamed": {k: RENAMED_REQUEST_FIELDS[k] for k in renamed},
                },
            )
        ]
    return RequestRecord.model_validate(payload), []


def _without_empty_renamed(payload: Any) -> Any:
    """A draft with an empty field from before 0.61.1 left out: it states nothing to move.

    Every request written before carried ``start_time_overrides: {}`` and
    ``spare_time_taken: []``; one holding a value is refused, by
    ``_renamed_in_draft`` or ``amend_field_unknown``.
    """
    if not isinstance(payload, dict) or not isinstance(payload.get("request"), dict):
        return payload
    request = {
        key: value
        for key, value in payload["request"].items()
        if not (key in RENAMED_REQUEST_FIELDS and value in ({}, [], None))
    }
    return {**payload, "request": request}


def _renamed_in_draft(payload: Any) -> list[str]:
    """The fields from before 0.61.1 a new draft still names, in its request or its accounts."""
    if not isinstance(payload, dict):
        return []
    request = payload.get("request")
    named = set(request) if isinstance(request, dict) else set()
    for account in ("stated", "assumed", "derived", "quotes"):
        held = payload.get(account)
        if isinstance(held, dict):
            named |= {key.partition(".")[0] for key in held}
    return sorted(named & set(RENAMED_REQUEST_FIELDS))


def save_issues(
    record: RequestRecord,
    previous: RequestRecord | None,
    previous_path: str | None,
    track_found: bool,
) -> list[Issue]:
    """What saving ``record`` finds: the review, every lock of the version before it (D-72),
    each day's values a day count change carries (D-105), its edits (D-42)."""
    return [
        *review_request(record, track_found=track_found).issues,
        *lock_issues(previous, record, previous_path),
        *day_count_issues(previous, record, previous_path),
        *replacement_issues(previous, record, previous_path),
    ]


# Why a record was refused, in the terms of the check that refused it.
_REFUSAL_REASONS = {
    "request_field_without_provenance": "a value in it is accounted for by nothing",
    "request_field_renamed": "it names a field a day's values have moved out of",
    "request_field_stated_and_assumed": "a field is recorded as both stated and assumed",
    "request_decision_assumed": "a decision only the rider can make was assumed",
    "request_preferred_exceeds_max": "its preferred limit is past its own maximum",
    "request_track_not_found": "its track does not resolve to a readable file",
    "request_lock_dropped": "it drops a locked decision the rider did not release",
    "request_lock_released_and_kept": "a locked decision is both released and kept",
    "request_locked_stop_edited": "it edits a locked stop line the rider did not release",
    "request_day_terms_unconfirmed": (
        "the day count changed and a day's own values were carried without the rider's words"
    ),
    "request_list_quoted_whole": "a list field is quoted whole rather than item by item",
    "request_replacement_invalid": "a line it says it replaces is not an edit of the last version",
}


def refusal_reason(issues: Sequence[Issue]) -> str:
    """Why the record was refused, in the terms of the checks that refused it."""
    reasons = [
        _REFUSAL_REASONS.get(issue.code, issue.code)
        for issue in issues
        if issue.severity == "error"
    ]
    return "; ".join(dict.fromkeys(reasons))
