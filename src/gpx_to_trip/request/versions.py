"""A request's versions: what an amendment keeps of the version before it.

A correction is a new version of the request record (procedure §10), built
from the last one and the amendment the agent drafts, never written whole. What
the rider said before survives it: each value they gave, which no assumption
replaces (D-42), each list item's quotes, each locked decision unless the rider released it in their words (D-72), and each edited
line's link to the line it replaces, so a stop is followed across versions.

`request` checks one version against where its values came from; this module
checks a version against the one before it. Nothing here touches the network
or the filesystem.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from pydantic import ValidationError

from gpx_to_trip.constants.runs import SELF_QUOTING_FIELDS
from gpx_to_trip.models.request import TripRequest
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
from gpx_to_trip.types.result import Issue

__all__ = [
    "amend_record",
    "assumed_values",
    "assumption_issues",
    "day_count_issues",
    "line_successors",
    "lock_issues",
    "replacement_issues",
]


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


def day_count_issues(
    previous: RequestRecord | None,
    record: RequestRecord,
    previous_path: str | None = None,
) -> list[Issue]:
    """Each day's own values a day count change carries without the rider's words (D-105).

    A day's entry was stated against the count of its time: "day 2 ends at
    19:00" over three days names a different stretch of road over two. So
    where the previous version had a count and this one changes it, every
    ``day_terms`` entry carried into it is read back to the rider, kept or
    dropped in their words, as a lock is (D-72). An entry counts as
    confirmed where its words changed: the record's accounts under its path
    differ from the previous version's, which a value changed or new words
    given at ``day_terms.<day>`` both do. A day dropped needs nothing; a day
    first stated in this version is the rider's already.

    A count first set (none before) reads back nothing: the entries were
    stated with no count, so the day number was the rider's own.
    """
    if previous is None or previous.request.days is None:
        return []
    before, now = previous.request.days, record.request.days
    if before == now:
        return []
    entries = []
    for day in sorted(set(previous.request.day_terms) & set(record.request.day_terms)):
        held = _day_accounts(record, day)
        if held != _day_accounts(previous, day):
            continue
        entries.append(
            {
                "day": day,
                "values": record.request.day_terms[day].model_dump(
                    mode="json", exclude_defaults=True
                ),
                "words": {key: _account_text(value) for key, value in held.items()},
            }
        )
    if not entries:
        return []
    where = previous_path or "the previous request version"
    named = "; ".join(
        f"day {entry['day']}: "
        + (", ".join(f"{key} {text!r}" for key, text in entry["words"].items()) or "no words")
        for entry in entries
    )
    count = "no count" if now is None else f"{now} day(s)"
    return [
        Issue(
            code="request_day_terms_unconfirmed",
            severity="error",
            message=(
                f"The day count changed from {before} day(s) in {where} to {count}, and "
                f"{len(entries)} day(s)' own values are carried without the rider confirming "
                f"them: {named}. A day's values were stated against the old count. Read each "
                f"back to the rider: kept, give their words at day_terms.<day>; dropped, give "
                "the day null."
            ),
            detail={
                "previous": previous_path,
                "days_before": before,
                "days_now": now,
                "entries": entries,
            },
        )
    ]


def assumption_issues(
    previous: RequestRecord | None,
    record: RequestRecord,
    previous_path: str | None = None,
) -> list[Issue]:
    """Each assumed value standing where the rider gave one (D-42, D-105).

    The rider gave a value where ``stated`` or ``derived`` accounts for it. An
    assumption may not take its place in the next version, the value changed
    or not, since an unchanged one loses the rider's words; nor may a day's
    assumption override the trip's value, whichever of the two came first. The
    day's is refused even where the two are equal: it would hold when the
    rider next changes the trip's. A value the rider cleared is not theirs any
    more, and may be assumed.
    """
    now = record.request.model_dump(mode="json")
    before = previous.request.model_dump(mode="json") if previous is not None else {}
    where = previous_path or "the previous request version"
    entries: list[dict[str, Any]] = []
    for path in _value_paths(now):
        account, reason = _account_of(record, path)
        if account != "assumed":
            continue
        trip_path = _trip_path(path)
        for source, dump, given_at, held_in in (
            (previous, before, path, where),
            (record, now, trip_path, "this version"),
        ):
            if source is None or given_at is None or _cleared(_value_at(dump, given_at)):
                continue
            given_by, words = _account_of(source, given_at)
            if given_by in ("stated", "derived"):
                entries.append(
                    {
                        "field": path,
                        "value": _value_at(now, path),
                        "reason": reason,
                        "riders_field": given_at,
                        "riders_value": _value_at(dump, given_at),
                        "riders_words": words,
                        "held_in": held_in,
                    }
                )
                break
    if not entries:
        return []
    named = "; ".join(
        f"{entry['field']} {entry['value']} is assumed over the rider's {entry['riders_field']} "
        f"{entry['riders_value']} in {entry['held_in']} ({entry['riders_words']!r})"
        for entry in entries
    )
    return [
        Issue(
            code="request_assumption_over_rider",
            severity="error",
            message=(
                f"{len(entries)} assumed value(s) stand where the rider gave one: {named}. "
                "Keep the rider's value: leave the field as it was, or give a day's value "
                "null so that the trip's holds. Where they changed it, or left it to you, "
                "give those words in stated or derived."
            ),
            detail={"previous": previous_path, "entries": entries},
        )
    ]


def assumed_values(record: RequestRecord) -> frozenset[str]:
    """The path of each value the record holds as the planner's assumption (D-42)."""
    paths = _value_paths(record.request.model_dump(mode="json"))
    return frozenset(path for path in paths if _account_of(record, path)[0] == "assumed")


def _value_paths(request: dict[str, Any]) -> list[str]:
    """The path of each value a dumped request holds: a field, one level into it, or a day's.

    A field in ``SELF_QUOTING_FIELDS`` is left out: its entries are the rider's.
    """
    paths: list[str] = []
    for field, value in request.items():
        if field == DAY_TERMS:
            for day, terms in value.items():
                paths += _day_paths(f"{DAY_TERMS}.{day}", terms)
        elif field in NESTED_REQUEST_FIELDS:
            paths += [f"{field}.{name}" for name, sub in value.items() if not _cleared(sub)]
        elif not _cleared(value):
            paths.append(field)
    return [path for path in paths if path.split(".")[-1] not in SELF_QUOTING_FIELDS]


def _trip_path(path: str) -> str | None:
    """The trip's value a day's value overrides, by its path; None for a value of the trip."""
    parsed = day_key(path)
    if parsed is None:
        return None
    return "default_start_time" if parsed[1] == "start_time" else parsed[1]


def _account_of(record: RequestRecord, path: str) -> tuple[str | None, str]:
    """The account a value is held in and its text; the longest key naming it takes precedence."""
    parts = path.split(".")
    for length in range(len(parts), 0, -1):
        key = ".".join(parts[:length])
        for name, account in (
            ("stated", record.stated),
            ("derived", record.derived),
            ("assumed", record.assumed),
        ):
            if key in account:
                return name, _account_text(account[key])
    return None, ""


def _day_accounts(record: RequestRecord, day: int) -> dict[str, Any]:
    """The words one day's entry holds, by key: its accounts and its spare time agreed.

    An account's key is prefixed with its name, as an assumption is not the
    rider's words; each agreement of ``spare_time_taken`` brings its own.
    """
    path = f"{DAY_TERMS}.{day}"
    held: dict[str, Any] = {
        f"{name}:{key}": value
        for name, account in (
            ("stated", record.stated),
            ("assumed", record.assumed),
            ("derived", record.derived),
        )
        for key, value in account.items()
        if key == path or key.startswith(f"{path}.")
    }
    for number, taken in enumerate(record.request.day_terms[day].spare_time_taken, start=1):
        held[f"agreed:{path}.spare_time_taken.{number}"] = taken.stated
    return held


def _account_text(value: Any) -> str:
    """A quote, a reason or a derivation's words, as one line."""
    if isinstance(value, Derivation):
        return " / ".join(value.from_words)
    return str(value)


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
    edited needs words of its own, unless an assumption or a derivation names
    the field. A quote for an item the request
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
    """A list field's lines, each to itself."""
    return {line: line for line in list_items(request, key)}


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
    key of each value that changes, and for ``day_terms`` each day's, by its
    path ('day_terms.2.start_time'); a day given null is removed, while a whole-field quote stays for the
    values it still describes, since a dotted key takes precedence over it. Every changed value must then be
    accounted for by the amendment itself, which is the one rule that keeps a
    stale quote from covering a new figure; a cleared value needs nothing, and
    a field in ``SELF_QUOTING_FIELDS`` brings its words in its own entries.
    An account the amendment gives for a value replaces the one held for it,
    the value changed or not: "20 is fine" makes an assumed 20 the rider's.
    A list field is quoted per item: an item kept, or a line edited and named
    in ``replaces``, carries its quotes, and the amendment's words are appended
    (``_amended_quotes``).
    Whether the result is a request fit to save is ``save_issues``' to say, as
    for any record.
    """
    unknown = sorted(set(amendment.request) - set(TripRequest.model_fields))
    if unknown:
        renamed = {
            name: RENAMED_REQUEST_FIELDS[name] for name in unknown if name in RENAMED_REQUEST_FIELDS
        }
        return None, [
            Issue(
                code="amend_field_unknown",
                severity="error",
                message=(
                    f"The amendment names {', '.join(unknown)}, which "
                    f"{'is' if len(unknown) == 1 else 'are'} not a request field."
                    + (
                        " A day's values are held per day: "
                        + "; ".join(f"{old} is now {new}" for old, new in renamed.items())
                        + "."
                        if renamed
                        else ""
                    )
                ),
                detail={"fields": unknown, **({"renamed": renamed} if renamed else {})},
            )
        ]
    before = previous.request.model_dump(mode="json")
    request = previous.request.model_dump(mode="json")
    named: list[str] = []
    for name, value in amendment.request.items():
        if name == DAY_TERMS and isinstance(value, dict):
            request[DAY_TERMS], day_keys = _amended_days(request.get(DAY_TERMS) or {}, value)
            named += day_keys
            continue
        if name in NESTED_REQUEST_FIELDS and isinstance(value, dict):
            # The whole-field quote stays for the values it still describes; a
            # changed one is covered by its own dotted key, which takes
            # precedence (RequestRecord.derived), or by a new whole-field quote.
            request[name] = {**(request.get(name) or {}), **value}
            named += [f"{name}.{key}" for key in value]
            continue
        request[name] = value
        named.append(name)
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
    # A value changes where its validated form does: "08:00" is "08:00:00",
    # 28 is 28.0, and an omitted optional is its default.
    after = trip.model_dump(mode="json")
    changed = [key for key in named if _value_at(after, key) != _value_at(before, key)]
    stated, assumed = dict(previous.stated), dict(previous.assumed)
    derived = dict(previous.derived)
    given = {*amendment.stated, *amendment.assumed, *amendment.derived}
    for account in (stated, assumed, derived):
        for key in [
            k
            for k in account
            if k in given or any(k == c or k.startswith(f"{c}.") for c in changed)
        ]:
            account.pop(key)
    stated.update(amendment.stated)
    assumed.update(amendment.assumed)
    derived.update(amendment.derived)
    quotes, unquoted = _amended_quotes(previous, trip, amendment, assumed, derived)
    unaccounted = [
        key
        for key in changed
        if key not in LIST_QUOTE_FIELDS
        and not _cleared(_value_at(request, key))
        and key.split(".")[-1] not in SELF_QUOTING_FIELDS
        # The key itself or a field it is part of: 'limits' covers
        # 'limits.max_distance_km', 'day_terms.2' covers 'day_terms.2.start_time'.
        and not any(".".join(key.split(".")[:n]) in given for n in range(1, key.count(".") + 2))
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
    """The value at a field name or a dotted path of a dumped request; None where it ends."""
    value: Any = request
    for part in key.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value


def _amended_days(held: dict[str, Any], given: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """``day_terms`` with an amendment's days merged in, and the path of each value given.

    A path is a candidate change: ``amend_record`` keeps those whose validated
    value differs from the previous one's.

    A day the amendment names takes the fields it names, its ``limits`` one
    level in, as the trip's ``limits`` do; a day given null is removed, each
    of its values changed. A field not named keeps its value.
    """
    days = {str(day): dict(terms) for day, terms in held.items()}
    changed: list[str] = []
    for day, terms in given.items():
        day = str(day)
        before = days.get(day, {})
        path = f"{DAY_TERMS}.{day}"
        if terms is None:
            changed += _day_paths(path, before)
            days.pop(day, None)
            continue
        merged = dict(before)
        for field, value in terms.items():
            if field == "limits" and isinstance(value, dict):
                limits = dict(merged.get("limits") or {})
                for name, sub in value.items():
                    if limits.get(name) != sub:
                        changed.append(f"{path}.limits.{name}")
                    limits[name] = sub
                merged["limits"] = limits
                continue
            if merged.get(field) != value:
                changed.append(f"{path}.{field}")
            merged[field] = value
        days[day] = merged
    return days, changed


def _day_paths(path: str, terms: dict[str, Any]) -> list[str]:
    """The path of each value a dumped day's entry holds."""
    found = [f"{path}.{f}" for f in ("start_time", "spare_time_taken") if terms.get(f)]
    found += [
        f"{path}.limits.{name}"
        for name, value in (terms.get("limits") or {}).items()
        if value is not None
    ]
    return found
