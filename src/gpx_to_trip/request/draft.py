"""What §1 establishes of a draft: its values accounted for, and the record it becomes.

A rider arrives with a track and a sentence, not with JSON. The agent turns
that into a `TripRequest`, and every field the request sets is quoted from the
rider, worked out from their words, or labelled as an assumption (D-42, D-69).
Which values are set and which are accounted for is read here, as is the record
a draft or an amendment becomes. The check of the turn is `request.review`, and
what a version must keep of the one before it is `request.versions`.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from typing import Any

from gpx_to_trip.constants.runs import HANDED_OVER_FIELDS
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
from gpx_to_trip.request.versions import (
    amend_record,
)
from gpx_to_trip.types.result import Issue, Refusal

__all__ = [
    "accounted_fields",
    "drafted_record",
    "example_record",
    "refusal_reason",
    "set_fields",
    "unquoted_items",
]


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
        if field not in HANDED_OVER_FIELDS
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


def subfield_set(request: TripRequest, key: str) -> bool:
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
            track="tracks/example.gpx",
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
        payload, moved = _amendment_fields_moved(_without_empty_renamed(payload))
        record, issues = amend_record(previous, RequestAmendment.model_validate(payload))
        return record, [*moved, *issues]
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


def _amendment_fields_moved(payload: Any) -> tuple[Any, list[Issue]]:
    """An amendment's own field written inside ``request`` moved to its place (D-96).

    A key under ``request`` that is no request field and is one of the
    amendment's (``open_questions``, ``stated``, ``released``...) has one valid
    place, so it is moved there, with an info issue. One the amendment also
    gives at its top level with another value is left, and refused as an
    unknown request field: choosing between the two is the agent's.
    """
    if not isinstance(payload, dict) or not isinstance(payload.get("request"), dict):
        return payload, []
    own = set(RequestAmendment.model_fields) - {"request"} - set(TripRequest.model_fields)
    request = dict(payload["request"])
    moved = [
        key
        for key in sorted(own & set(request))
        if key not in payload or payload[key] == request[key]
    ]
    if not moved:
        return payload, []
    payload = {**payload, **{key: request.pop(key) for key in moved}, "request": request}
    return payload, [
        Issue(
            code="amend_field_moved",
            severity="info",
            message=(
                f"{', '.join(moved)} {'was' if len(moved) == 1 else 'were'} given inside request "
                f"and {'belongs' if len(moved) == 1 else 'belong'} to the amendment itself; "
                "moved there."
            ),
            detail={"fields": moved},
        )
    ]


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


# Why a record was refused, in the terms of the check that refused it.
_REFUSAL_REASONS = {
    "request_field_without_provenance": "a value in it is accounted for by nothing",
    "request_field_renamed": "it names a field a day's values have moved out of",
    "request_field_stated_and_assumed": "a field is recorded as both stated and assumed",
    "request_assumption_over_rider": "an assumed value stands where the rider gave one",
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
