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
documents and this module does the checking.

Whether the request's track resolves is decided by the command line and passed
in, and nobody having checked it is reported as unknown rather than assumed
either way.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import (
    LIST_QUOTE_FIELDS,
    NESTED_REQUEST_FIELDS,
    DailyLimits,
    Derivation,
    RequestAmendment,
    RequestRecord,
    RiderFacts,
    RiderPreferences,
    RouteInterval,
    SpareTimeTaken,
    StopRhythm,
    Stretch,
    TripRequest,
    list_items,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.types.result import Issue, Refusal

__all__ = [
    "RequestReview",
    "accounted_fields",
    "amend_record",
    "drafted_record",
    "example_record",
    "line_successors",
    "lock_issues",
    "plan_input_issues",
    "refusal_reason",
    "replacement_issues",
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
    "mandatory_stops",
    "locked_decisions",
    "preferences",
    "rider",
    "notes",
)

# Fields that say where the plan starts and are never derivable from the track.
# ``default_start_time`` has no default anywhere in the project (R-03), so it is
# either the rider's or a labelled assumption, and the same holds for the date
# A-11 fills in.
_TIMING_FIELDS: tuple[str, ...] = ("default_start_time", "start_date")


@dataclass(frozen=True)
class RequestReview:
    """A request record and what is wrong with it."""

    record: RequestRecord
    issues: list[Issue]

    @property
    def refused(self) -> bool:
        """Whether anything found makes the record unsaveable."""
        return any(issue.severity == "error" for issue in self.issues)


# What the rider handed over rather than decided, so it needs no provenance of
# its own: the trip's name and the track the whole plan is about.
_HANDED_OVER_FIELDS: tuple[str, ...] = ("title", "track")

# Always accounted for, even when it happens to equal the project's own
# default: there is no default start time anywhere (R-03), so the value is
# either the rider's or an assumption, never a fact about the request.
_ALWAYS_ACCOUNTED_FIELDS: tuple[str, ...] = ("default_start_time",)

# Fields whose every entry quotes the rider itself, so the field is accounted
# for by its own entries rather than by a key in 'stated' (D-68).
_SELF_QUOTING_FIELDS: tuple[str, ...] = ("spare_time_taken",)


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
    accounted |= {field for field in _SELF_QUOTING_FIELDS if getattr(record.request, field)}
    for field in NESTED_REQUEST_FIELDS:
        if field in accounted:
            continue
        carrying = _carrying(record.request, field)
        if carrying and all(f"{field}.{name}" in named for name in carrying):
            accounted.add(field)
    return accounted - {key.split(".")[0] for key in unquoted}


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
    if not set_limits:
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
    if (
        limits.preferred_distance_km is not None
        and limits.max_distance_km is not None
        and limits.preferred_distance_km > limits.max_distance_km
    ):
        issues.append(
            Issue(
                code="request_preferred_exceeds_max",
                severity="error",
                message=(
                    f"The preferred distance {limits.preferred_distance_km:.0f} km is past "
                    f"the maximum {limits.max_distance_km:.0f} km, so no day can satisfy "
                    "both. One of the two was read as the other (D-03)."
                ),
                detail={
                    "preferred_distance_km": limits.preferred_distance_km,
                    "max_distance_km": limits.max_distance_km,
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
    for taken in request.spare_time_taken:
        if taken.released is not None:
            continue
        ids = {candidate_id("mandatory_stops", line) for line in taken.lines}
        day = by_day.get(taken.day)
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
                    f"The rider agreed to {taken.minutes:g} more minutes on day {taken.day} "
                    f"({taken.stated!r}), and this plan's stops answering "
                    + (
                        ", ".join(repr(line) for line in taken.lines)
                        if taken.lines
                        else "no line, since spare_time_taken names none"
                    )
                    + f" hold {placed:.0f}, their detours' {detours:.0f} included. Place them as stop lines (§5's proposal, the "
                    "rider's yes), or record the rider's release in their words in "
                    "spare_time_taken.released."
                ),
                detail={
                    "day": taken.day,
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


def lock_issues(
    previous: RequestRecord | None,
    record: RequestRecord,
    previous_path: str | None = None,
) -> list[Issue]:
    """Whether a new request version keeps every lock of the one before it (D-72).

    A locked decision is one the rider accepted, and a correction must preserve
    it (procedure §10, R-06). So each ``locked_decisions`` line of the previous
    version is either carried verbatim or named in ``released`` with the
    rider's words, and anything else is refused: a lock dropped without the
    rider saying so is a constraint the planner relaxed. A release naming no
    lock of the previous version is reported, and so is one naming a lock the
    new version still carries, which says two things about one line.

    Lines are compared verbatim. A lock reworded is a lock dropped and a new one
    added, and the rider's release of the old wording is what makes that
    visible rather than a paraphrase passing for the same decision.
    """
    issues: list[Issue] = []
    kept = set(record.request.locked_decisions)
    released = {release.line for release in record.released}
    previous_locks = list(previous.request.locked_decisions) if previous is not None else []
    where = previous_path or "the previous request version"

    dropped = [line for line in previous_locks if line not in kept and line not in released]
    if dropped:
        issues.append(
            Issue(
                code="request_lock_dropped",
                severity="error",
                message=(
                    f"{len(dropped)} locked decision(s) of {where} are missing from this "
                    f"version and not released: {'; '.join(repr(line) for line in dropped)}. "
                    "Carry each line verbatim, or name it in released with the rider's own "
                    "words giving it up. A lock is never dropped by the planner (R-06)."
                ),
                detail={"previous": previous_path, "dropped": dropped},
            )
        )
    for line in sorted(released & kept):
        issues.append(
            Issue(
                code="request_lock_released_and_kept",
                severity="error",
                message=(
                    f"{line!r} is both released and still in locked_decisions. Either the "
                    "rider kept it, and released does not name it, or they gave it up, and "
                    "the line leaves locked_decisions."
                ),
                detail={"line": line},
            )
        )
    stops_before = set(previous.request.mandatory_stops) if previous is not None else set()
    stops_now = set(record.request.mandatory_stops)
    edited = [line for line in previous_locks if line in kept and line in stops_before - stops_now]
    if edited:
        issues.append(
            Issue(
                code="request_locked_stop_edited",
                severity="error",
                message=(
                    f"{len(edited)} locked stop line(s) of {where} are edited or gone from "
                    f"mandatory_stops while their lock stays: "
                    f"{'; '.join(repr(line) for line in edited)}. A lock identical to a stop "
                    "line locks that stop (D-72), so changing the line needs the rider's "
                    "release: name the lock in released with their words, and lock the new "
                    "line again only if they keep it."
                ),
                detail={"previous": previous_path, "lines": edited},
            )
        )
    stale = sorted(released - set(previous_locks) - kept)
    if stale:
        issues.append(
            Issue(
                code="request_release_names_no_lock",
                severity="warning",
                message=(
                    f"released names {len(stale)} line(s) that are not locked decisions of "
                    f"{where}: {'; '.join(repr(line) for line in stale)}. A release answers "
                    "the version before it; one carried over from an earlier version can go."
                ),
                detail={"previous": previous_path, "lines": stale},
            )
        )
    return issues


def _amended_quotes(
    previous: RequestRecord,
    request: TripRequest,
    amendment: RequestAmendment,
    assumed: dict[str, str],
    derived: dict[str, Any],
) -> tuple[dict[str, dict[str, list[str]]], dict[str, list[str]]]:
    """Each list item's quotes after ``amendment``, and the new or changed items it gives no words.

    An item still held keeps its quotes, and so does a line ``replaces`` names
    as the edit of one; the amendment's words for an item are appended to
    them, a quote already held not twice. A line new to the field, a line
    edited, or a day whose start time changed needs words of its own, unless an
    assumption or a derivation names the field. A quote for an item the request
    does not hold is kept, for the review to report.
    """
    quotes: dict[str, dict[str, list[str]]] = {}
    unquoted: dict[str, list[str]] = {}
    for key in LIST_QUOTE_FIELDS:
        before = previous.quotes.get(key, {})
        held = list_items(previous.request, key)
        values = _item_values(previous.request, key)
        new_values = _item_values(request, key)
        edits = {entry.line: entry.replaces for entry in amendment.replaces if entry.field == key}
        words = amendment.quotes.get(key, {})
        merged: dict[str, list[str]] = {}
        missing: list[str] = []
        for item in list_items(request, key):
            base = list(before.get(item if item in held else edits.get(item, ""), []))
            added = [text for text in words.get(item, []) if text not in base]
            if base or added:
                merged[item] = base + added
            changed = item not in held or values.get(item) != new_values.get(item)
            if changed and not words.get(item) and key not in assumed and key not in derived:
                missing.append(item)
        for item, texts in words.items():
            merged.setdefault(item, list(texts))
        if merged:
            quotes[key] = merged
        if missing:
            unquoted[key] = missing
    return quotes, unquoted


def _item_values(request: TripRequest, key: str) -> dict[str, Any]:
    """A list field's items to their values: a day to its start time, a line to itself."""
    head, _, sub = key.partition(".")
    value = getattr(getattr(request, head), sub) if sub else getattr(request, head)
    if isinstance(value, dict):
        return {str(day): time for day, time in value.items()}
    return {line: line for line in value}


def replacement_issues(
    previous: RequestRecord | None,
    record: RequestRecord,
    previous_path: str | None = None,
) -> list[Issue]:
    """Whether each of ``record.replaces`` names an edit between the two versions (D-42).

    The line is new in this version and the line it replaces is gone from it,
    each named once: anything else would carry one line's quotes, or a stop
    decided for it, to a line that is not its edit.
    """
    where = previous_path or "the previous request version"
    problems: list[tuple[str, str]] = []
    lines_seen: set[tuple[str, str]] = set()
    replaced_seen: set[tuple[str, str]] = set()
    for entry in record.replaces:
        now = list_items(record.request, entry.field)
        before = list_items(previous.request, entry.field) if previous is not None else []
        name = f"{entry.field} {entry.line!r} replacing {entry.replaces!r}"
        if previous is None:
            problems.append((name, "the run holds no earlier version for it to edit"))
        elif entry.line not in now:
            problems.append((name, "the line is not in this version"))
        elif entry.line in before:
            problems.append((name, f"the line is already in {where}, so it is no edit"))
        elif entry.replaces not in before:
            problems.append((name, f"the replaced line is not in {where}"))
        elif entry.replaces in now:
            problems.append((name, "the replaced line is still in this version"))
        elif (entry.field, entry.line) in lines_seen:
            problems.append((name, "the line is named by another replacement too"))
        elif (entry.field, entry.replaces) in replaced_seen:
            problems.append((name, "the replaced line is named by another replacement too"))
        lines_seen.add((entry.field, entry.line))
        replaced_seen.add((entry.field, entry.replaces))
    return [
        Issue(
            code="request_replacement_invalid",
            severity="error",
            message=(
                f"replaces names {name}, and {reason}. An edit is a line new in this version "
                f"in place of one of {where} that it no longer holds, each named once."
            ),
            detail={"replacement": name, "reason": reason, "previous": previous_path},
        )
        for name, reason in problems
    ]


def line_successors(records: Sequence[RequestRecord]) -> dict[tuple[str, str], str]:
    """Where each edited line went: (field, line) to its line in the last of ``records``.

    ``records`` are the request versions after the one a line was read in,
    oldest first; each one's ``replaces`` edits a line of the version before
    it, so an edit of an edit is followed to its end. A line no entry names is
    absent: it is its own successor where it is still held (D-55).
    """
    successors: dict[tuple[str, str], str] = {}
    for record in records:
        for entry in record.replaces:
            hits = [
                key
                for key, line in successors.items()
                if key[0] == entry.field and line == entry.replaces
            ]
            for key in hits:
                successors[key] = entry.line
            if not hits:
                successors[(entry.field, entry.replaces)] = entry.line
    return successors


def _cleared(value: Any) -> bool:
    """Whether an amended value removes the field rather than giving it a new value."""
    return value is None or value == [] or value == {}


def amend_record(
    previous: RequestRecord, amendment: RequestAmendment
) -> tuple[RequestRecord | None, list[Issue]]:
    """``previous`` with ``amendment`` applied, or None with why it cannot be.

    A field the amendment does not name is carried verbatim, provenance
    included. A field it names is replaced, and the previous provenance for
    it is dropped -- for ``limits``, ``rider`` and ``preferences``, the dotted
    key of each value that changes, while a whole-field quote stays for the
    values it still describes, since a dotted key takes precedence over it. Every changed value must then be
    accounted for by the amendment itself, which is the one rule that keeps a
    stale quote from covering a new figure; a cleared value needs nothing, and
    a field in ``_SELF_QUOTING_FIELDS`` brings its words in its own entries.
    A list field is quoted per item: an item kept, or a line edited and named
    in ``replaces``, carries its quotes, and the amendment's words are appended
    (``_amended_quotes``).
    Whether the result is a request fit to save is ``review_request``'s and
    ``lock_issues``', as for any record.
    """
    unknown = sorted(set(amendment.request) - set(TripRequest.model_fields))
    if unknown:
        return None, [
            Issue(
                code="amend_field_unknown",
                severity="error",
                message=(
                    f"The amendment names {', '.join(unknown)}, which "
                    f"{'is' if len(unknown) == 1 else 'are'} not a request field."
                ),
                detail={"fields": unknown},
            )
        ]
    request = previous.request.model_dump(mode="json")
    stated, assumed = dict(previous.stated), dict(previous.assumed)
    derived = dict(previous.derived)
    changed: list[str] = []
    for name, value in amendment.request.items():
        if name in NESTED_REQUEST_FIELDS and isinstance(value, dict):
            merged = dict(request.get(name) or {})
            for key, sub in value.items():
                if merged.get(key) != sub:
                    changed.append(f"{name}.{key}")
                    for account in (stated, assumed, derived):
                        account.pop(f"{name}.{key}", None)
                merged[key] = sub
            # The whole-field quote stays for the values it still describes; a
            # changed one is covered by its own dotted key, which takes
            # precedence (RequestRecord.derived), or by a new whole-field quote.
            request[name] = merged
            continue
        if request.get(name) != value:
            changed.append(name)
            for account in (stated, assumed, derived):
                for key in [k for k in account if k == name or k.startswith(f"{name}.")]:
                    account.pop(key)
        request[name] = value

    stated.update(amendment.stated)
    assumed.update(amendment.assumed)
    derived.update(amendment.derived)
    try:
        trip = TripRequest.model_validate(request)
    except ValidationError as exc:
        return None, [
            Issue(
                code="amend_invalid",
                severity="error",
                message=f"The amended request is not valid: {exc.errors()[0]['msg']}",
                detail={"errors": [error["msg"] for error in exc.errors()]},
            )
        ]
    quotes, unquoted = _amended_quotes(previous, trip, amendment, assumed, derived)
    unaccounted = [
        key
        for key in changed
        if key not in LIST_QUOTE_FIELDS
        and not _cleared(_value_at(request, key))
        and key not in _SELF_QUOTING_FIELDS
        and key not in amendment.derived
        and key not in amendment.stated
        and key not in amendment.assumed
        and key.split(".")[0] not in amendment.stated
        and key.split(".")[0] not in amendment.assumed
        and key.split(".")[0] not in amendment.derived
    ]
    unaccounted += [f"{key} {item!r}" for key, items in unquoted.items() for item in items]
    if unaccounted:
        return None, [
            Issue(
                code="amend_change_unaccounted",
                severity="error",
                message=(
                    f"The amendment changes {', '.join(unaccounted)} without the words it "
                    "came from. Give each changed value its quote in stated, its derivation "
                    "in derived, or its reason in assumed -- a new or edited list item its "
                    "words in quotes: the previous version's provenance for it was about the "
                    "old value."
                ),
                detail={"fields": unaccounted, "unquoted_items": unquoted},
            )
        ]
    record = RequestRecord(
        request=trip,
        stated=stated,
        assumed=assumed,
        derived=derived,
        open_questions=(
            list(amendment.open_questions)
            if amendment.open_questions is not None
            else list(previous.open_questions)
        ),
        source=amendment.source if amendment.source is not None else previous.source,
        released=list(amendment.released),
        quotes=quotes,
        replaces=list(amendment.replaces),
    )
    return record, []


def _value_at(request: dict[str, Any], key: str) -> Any:
    """The value at a field name or a one-level dotted key of a dumped request."""
    head, _, tail = key.partition(".")
    value = request.get(head)
    return value.get(tail) if tail and isinstance(value, dict) else value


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
            spare_time_taken=[
                SpareTimeTaken(
                    day=1,
                    minutes=20,
                    stated="yes, 20 min at the lake",
                    lines=["20 min at Example Lake"],
                )
            ],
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
        return amend_record(previous, RequestAmendment.model_validate(payload))
    if isinstance(payload, dict) and "request" not in payload:
        payload = {"request": payload, "source": source}
    return RequestRecord.model_validate(payload), []


def save_issues(
    record: RequestRecord,
    previous: RequestRecord | None,
    previous_path: str | None,
    track_found: bool,
) -> list[Issue]:
    """What saving ``record`` finds: the review, every lock of the version before it (D-72), its edits (D-42)."""
    return [
        *review_request(record, track_found=track_found).issues,
        *lock_issues(previous, record, previous_path),
        *replacement_issues(previous, record, previous_path),
    ]


# Why a record was refused, in the terms of the check that refused it.
_REFUSAL_REASONS = {
    "request_field_without_provenance": "a value in it is accounted for by nothing",
    "request_field_stated_and_assumed": "a field is recorded as both stated and assumed",
    "request_decision_assumed": "a decision only the rider can make was assumed",
    "request_preferred_exceeds_max": "its preferred limit is past its own maximum",
    "request_track_not_found": "its track does not resolve to a readable file",
    "request_lock_dropped": "it drops a locked decision the rider did not release",
    "request_lock_released_and_kept": "a locked decision is both released and kept",
    "request_locked_stop_edited": "it edits a locked stop line the rider did not release",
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
