"""A worker's file read leniently and repaired from what the run determines, before it is reviewed (D-96).

``save-worker-result`` repairs what the brief and discovery already settle --
a candidate's name, its position, its reference's form, a kind outside the
list, a control character inside a string, a ``confirmed`` the claim's bar or
the ride date does not support -- fills the claims a returned candidate left
unwritten as never reached, and gives a source dated without a time the
save's time. Each repair is an issue with its own code and
an entry in the saved result's ``repairs``; the raw file stays as written.
What the tool cannot justify -- a file not JSON, a citation resolving nowhere,
a reference discovery never found -- is left for the review to refuse, the
coordinator's to repair.

Pure: the caller reads the file and the run's documents.
"""

from __future__ import annotations

import json
import re
import typing
from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime
from typing import Any

from pydantic import ValidationError

from gpx_to_trip.constants.research import CLAIM_ORDER, CLAIMS
from gpx_to_trip.hours import schedule_unreadable
from gpx_to_trip.models.base import StopKind, place_ref
from gpx_to_trip.models.research import (
    Candidate,
    ClaimFinding,
    NotResearched,
    ResultRepair,
    WorkerBrief,
    WorkerResult,
)
from gpx_to_trip.models.sources import Source
from gpx_to_trip.research.plan_review import label_for
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.research import Intake
from gpx_to_trip.types.result import Issue

__all__ = ["IntakeRefusal", "read_worker_result", "worker_named"]

_KINDS = frozenset(typing.get_args(StopKind))
# Where a premise fails: the claims after it in CLAIM_ORDER cannot apply.
_ENDS = {"identity": "not_found", "access": "contradicted"}
# A source's `retrieved_at` as a worker writes it: the date, never a time it cannot know.
_DATE_ONLY = re.compile(r"\d{4}-\d{2}-\d{2}")


class IntakeRefusal(ValueError):
    """A worker's file that is not JSON even read leniently: the coordinator's to repair."""


def worker_named(text: str) -> str | None:
    """The ``worker`` a file names, read leniently, so the run's brief for it can be found first."""
    try:
        payload = json.loads(text, strict=False)
    except json.JSONDecodeError as exc:
        raise IntakeRefusal(f"The result is not JSON: {exc}") from exc
    worker = payload.get("worker") if isinstance(payload, dict) else None
    return worker if isinstance(worker, str) else None


def brief_named(text: str) -> str | None:
    """The ``brief`` a file names, read leniently, so the plan it answers can be found first."""
    try:
        payload = json.loads(text, strict=False)
    except json.JSONDecodeError:
        return None
    brief = payload.get("brief") if isinstance(payload, dict) else None
    return brief if isinstance(brief, str) else None


def read_worker_result(
    text: str,
    *,
    brief: WorkerBrief | None,
    references: Mapping[tuple[str, int], Sequence[Place]],
    recorded: Mapping[str, Source],
    saved_at: datetime | None = None,
) -> Intake:
    """The worker's file as a ``WorkerResult``, repaired where the run determines the value.

    Raises ``IntakeRefusal`` for a file that is not JSON, and lets the model's
    ``ValidationError`` through for one that is JSON and still breaks the
    model once repaired: both are refused with nothing saved. ``saved_at``,
    the save's time (now by default), is what a source dated without a time
    is given (``_stamp``).
    """
    repairs: list[ResultRepair] = []
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        try:
            payload = json.loads(text, strict=False)
        except json.JSONDecodeError as exc:
            raise IntakeRefusal(f"The result is not JSON: {exc}") from exc
        repairs.append(
            ResultRepair(
                code="worker_result_control_character",
                field="(file)",
                now="read with control characters inside strings",
            )
        )
    if isinstance(payload, dict):
        repairs.extend(_stamp(payload, brief, saved_at or datetime.now(UTC)))
        briefed = {c.ref: c for c in brief.candidates} if brief is not None else {}
        for entry in payload.get("candidates") or []:
            if isinstance(entry, dict):
                repairs.extend(_repair_candidate(entry, briefed, references))

    repairs.extend(_drop_empty_extras(payload))
    result = WorkerResult.model_validate(payload)
    sources = {**recorded, **{s.id: s for s in result.sources}}
    ride_date = brief.ride_date if brief is not None else None
    candidates = []
    for candidate in result.candidates:
        claims, fixed = _repair_claims(candidate, sources, ride_date)
        repairs.extend(fixed)
        candidates.append(candidate.model_copy(update={"claims": claims}))
    result = result.model_copy(update={"candidates": candidates})
    if brief is not None:
        result, fixed = _fill_unreached(result, brief)
        repairs.extend(fixed)
    result = result.model_copy(update={"repairs": repairs})
    return Intake(result=result, issues=[*_issues(repairs), *_unreadable_schedules(result)])


def _drop_empty_extras(payload: Any) -> list[ResultRepair]:
    """Each field outside the model whose value is null or empty, dropped (D-96).

    Such a field carries nothing, so dropping it changes no value the worker
    gave. The fields are the model's own report (``extra_forbidden``), located
    in ``payload`` by its path; one whose path does not lead to it, or that
    holds a value, is left for the model to refuse.
    """
    try:
        WorkerResult.model_validate(payload)
        return []
    except ValidationError as exc:
        errors = exc.errors()
    repairs: list[ResultRepair] = []
    for error in errors:
        if error["type"] != "extra_forbidden" or error["input"] not in (None, "", [], {}):
            continue
        *parents, key = error["loc"]
        holder: Any = payload
        for step in parents:
            fits = isinstance(holder, dict) and step in holder
            fits = fits or (
                isinstance(holder, list) and isinstance(step, int) and step < len(holder)
            )
            if not fits:
                holder = None
                break
            holder = holder[step]
        if isinstance(holder, dict) and key in holder and holder[key] in (None, "", [], {}):
            del holder[key]
            repairs.append(
                ResultRepair(
                    code="worker_empty_extra_dropped",
                    field=".".join(str(step) for step in error["loc"]),
                    was=json.dumps(error["input"]),
                )
            )
    return repairs


def _unreadable_schedules(result: WorkerResult) -> list[Issue]:
    """The hours schedules the tool cannot read: kept as written, unknown on every date (D-04)."""
    unread = [
        (candidate.ref(), schedule, why)
        for candidate in result.candidates
        if (hours := candidate.claims.get("hours")) is not None
        and (schedule := hours.schedule) is not None
        and (why := schedule_unreadable(schedule)) is not None
    ]
    if not unread:
        return []
    return [
        Issue(
            code="worker_schedule_unreadable",
            severity="warning",
            message=(
                f"{len(unread)} hours schedules are not ones the tool reads, so they say "
                "nothing for another date; saved as written, the hours' value standing for "
                "the brief's dates: "
                + ", ".join(f"{ref}: {why}" for ref, _, why in unread[:10])
                + "."
            ),
            detail={
                "schedules": [
                    {"candidate_ref": ref, "schedule": schedule, "why": why}
                    for ref, schedule, why in unread[:20]
                ],
                "total": len(unread),
            },
        )
    ]


def _stamp(payload: dict, brief: WorkerBrief | None, saved_at: datetime) -> list[ResultRepair]:
    """Each source dated without a time given the save's time, in place (D-96).

    A worker has no clock: it writes the date it fetched on, and the save,
    which comes after every fetch, gives the time. A date outside the brief's
    day and the save's is the worker's mistake as well and is a repair; one
    inside them is the contract followed and reports nothing. A time the
    worker did write is kept as written.
    """
    first = brief.created_at.astimezone(UTC).date() if brief and brief.created_at else None
    last = saved_at.astimezone(UTC).date()
    stamp = saved_at.astimezone(UTC).isoformat().replace("+00:00", "Z")
    repairs: list[ResultRepair] = []
    for source in payload.get("sources") or []:
        if not isinstance(source, dict):
            continue
        written = source.get("retrieved_at")
        if not isinstance(written, str) or not _DATE_ONLY.fullmatch(written.strip()):
            continue
        source["retrieved_at"] = stamp
        try:
            day = date.fromisoformat(written.strip())
        except ValueError:
            day = None
        if day is None or day > last or (first is not None and day < first):
            repairs.append(
                ResultRepair(
                    code="worker_retrieved_at_outside_the_run",
                    field=f"sources.{source.get('id')}.retrieved_at",
                    was=written,
                    now=stamp,
                )
            )
    return repairs


def _repair_candidate(
    entry: dict[str, Any],
    briefed: Mapping[str, Any],
    references: Mapping[tuple[str, int], Sequence[Place]],
) -> list[ResultRepair]:
    """One candidate's reference, name, position and kind, repaired in place."""
    repairs: list[ResultRepair] = []
    written = entry.get("ref")
    if isinstance(written, str) and entry.get("osm_type") is None and "/" in written:
        osm_type, _, osm_id = written.partition("/")
        entry["osm_type"], entry["osm_id"] = osm_type.strip().lower(), osm_id.strip()
        del entry["ref"]
        repairs.append(
            ResultRepair(
                code="worker_reference_form_repaired",
                candidate_ref=written,
                field="ref",
                was=written,
                now="osm_type, osm_id",
            )
        )
    osm_type, osm_id = entry.get("osm_type"), entry.get("osm_id")
    if isinstance(osm_type, str) and osm_type != osm_type.strip().lower():
        written_type, osm_type = osm_type, osm_type.strip().lower()
        entry["osm_type"] = osm_type
        repairs.append(
            ResultRepair(
                code="worker_reference_form_repaired",
                candidate_ref=place_ref(osm_type, osm_id),
                field="osm_type",
                was=written_type,
                now=osm_type,
            )
        )
    if isinstance(osm_id, str) and osm_id.strip().isdigit():
        entry["osm_id"] = osm_id = int(osm_id.strip())
        repairs.append(
            ResultRepair(
                code="worker_reference_form_repaired",
                candidate_ref=place_ref(osm_type, osm_id),
                field="osm_id",
                was=f'"{osm_id}"',
                now=str(osm_id),
            )
        )
    kind = entry.get("kind")
    if kind is not None and kind not in _KINDS:
        entry["kind"] = "other"
        repairs.append(
            ResultRepair(
                code="worker_kind_outside_list",
                candidate_ref=place_ref(osm_type, osm_id) if osm_type else entry.get("name"),
                field="kind",
                was=str(kind),
                now="other",
            )
        )
    if not isinstance(osm_type, str) or not isinstance(osm_id, int):
        return repairs

    ref = place_ref(osm_type, osm_id)
    found = references.get((osm_type, osm_id)) or []
    held = briefed.get(ref)
    name = held.name if held is not None else label_for(found) if found else None
    at_km = held.at_km if held is not None and held.at_km is not None else None
    if at_km is None and found:
        at_km = min(found, key=lambda place: place.category).at_km
    if name is None:
        # Nothing in the run holds the reference: the review refuses it as
        # undiscovered, which a missing name would only hide.
        entry.setdefault("name", ref)
        return repairs
    returned = entry.get("name")
    if returned != name:
        entry["name"] = name
        entry["name_as_returned"] = returned
        repairs.append(
            ResultRepair(
                code="worker_name_from_discovery",
                candidate_ref=ref,
                field="name",
                was=returned,
                now=name,
            )
        )
    if at_km is not None and entry.get("at_km") != at_km:
        repairs.append(
            ResultRepair(
                code="worker_position_from_discovery",
                candidate_ref=ref,
                field="at_km",
                was=None if entry.get("at_km") is None else str(entry.get("at_km")),
                now=str(at_km),
            )
        )
        entry["at_km"] = at_km
    return repairs


def _repair_claims(
    candidate: Candidate, sources: Mapping[str, Source], ride_date: date | None
) -> tuple[dict[str, ClaimFinding], list[ResultRepair]]:
    """A ``confirmed`` its sources do not support, saved as a ``lead`` (D-29).

    Below the bar: no cited source in use is of a tier the claim's bar admits.
    Outside the ride date: every such source states a period that excludes
    it. A source stating no period leaves the claim ``confirmed``, the plan's
    *untestable* verdict unchanged.
    """
    claims = dict(candidate.claims)
    repairs: list[ResultRepair] = []
    for claim, found in candidate.claims.items():
        if found.status != "confirmed":
            continue
        cited = [sources[i] for i in found.source_ids if i in sources]
        at_bar = [s for s in cited if s.status == "used" and s.tier in CLAIMS[claim].confirmed_by]
        if not at_bar:
            code = "worker_claim_below_bar"
        elif ride_date is not None and all(s.covers(ride_date) is False for s in at_bar):
            code = "worker_claim_outside_ride_date"
        else:
            continue
        claims[claim] = found.model_copy(update={"status": "lead"})
        repairs.append(
            ResultRepair(
                code=code,
                candidate_ref=candidate.ref(),
                field=f"claims.{claim}.status",
                was="confirmed",
                now="lead",
            )
        )
    return claims, repairs


def _fill_unreached(
    result: WorkerResult, brief: WorkerBrief
) -> tuple[WorkerResult, list[ResultRepair]]:
    """The claims a returned candidate of the brief left unwritten, filled.

    In the listed order a candidate stops where its premise fails: after an
    ``identity`` that is ``not_found`` the rest are never reached, as
    ``nothing_searchable``; after an ``access`` that is ``contradicted`` they
    are ``not_applicable``, citing the ``access`` sources (no hours apply to a
    closed place). Any other unwritten claim was never reached because the
    quota ran out: a ``not_researched`` entry with its claim, never a
    ``not_found``, which would assert a search that did not happen.
    """
    asked = {c.ref: list(c.claims) for c in brief.candidates}
    unreached = list(result.not_researched)
    noted = {(e.candidate_ref, e.claim) for e in unreached}
    repairs: list[ResultRepair] = []
    candidates = []
    for candidate in result.candidates:
        ref = candidate.ref()
        claims = dict(candidate.claims)
        ended: tuple[str, ClaimFinding] | None = None
        for claim in sorted(asked.get(ref, []), key=CLAIM_ORDER.index):
            found = claims.get(claim)
            if found is not None:
                if _ENDS.get(claim) == found.status and ended is None:
                    ended = (claim, found)
                continue
            if ended is not None and ended[0] == "access" and ended[1].source_ids:
                claims[claim] = ClaimFinding(
                    status="not_applicable", source_ids=list(ended[1].source_ids)
                )
                repairs.append(
                    ResultRepair(
                        code="worker_claim_after_closed_access",
                        candidate_ref=ref,
                        field=f"claims.{claim}",
                        now="not_applicable",
                    )
                )
                continue
            reason = "nothing_searchable" if ended is not None else "quota_spent"
            if (ref, claim) not in noted:
                unreached.append(NotResearched(candidate_ref=ref, reason=reason, claim=claim))
                noted.add((ref, claim))
                repairs.append(
                    ResultRepair(
                        code="worker_claim_never_reached",
                        candidate_ref=ref,
                        field=f"not_researched.{claim}",
                        now=reason,
                    )
                )
        candidates.append(candidate.model_copy(update={"claims": claims}))
    return (
        result.model_copy(update={"candidates": candidates, "not_researched": unreached}),
        repairs,
    )


_MESSAGES = {
    "worker_result_control_character": (
        "The file holds a control character inside a JSON string; it was read leniently."
    ),
    "worker_reference_form_repaired": (
        "{n} candidate references were written in another form and saved as osm_type and "
        "osm_id: {refs}."
    ),
    "worker_kind_outside_list": (
        "{n} candidates carry a kind outside the list and were saved as other: {refs}. "
        "The kinds are attraction, food, water, resupply, rest, meal, other."
    ),
    "worker_name_from_discovery": (
        "{n} candidates were named from the brief and discovery, the worker's own name kept "
        "as name_as_returned: {refs}."
    ),
    "worker_position_from_discovery": (
        "{n} candidates were positioned from the brief and discovery: {refs}."
    ),
    "worker_claim_below_bar": (
        "{n} claims were confirmed on no source their bar admits and were saved as leads "
        "(D-29, D-40): {refs}. A later brief asks them again."
    ),
    "worker_claim_outside_ride_date": (
        "{n} claims were confirmed on sources whose stated period excludes the ride date and "
        "were saved as leads (D-29): {refs}. A later brief asks them again."
    ),
    "worker_claim_after_closed_access": (
        "{n} claims follow an access found closed and were saved as not_applicable, citing "
        "the access sources: {refs}."
    ),
    "worker_retrieved_at_outside_the_run": (
        "{n} sources were dated outside the brief's day and the save's, and were given the "
        "save's time: {refs}."
    ),
    "worker_empty_extra_dropped": (
        "{n} fields outside the result's model held null or an empty value and were dropped: "
        "{refs}."
    ),
    "worker_claim_never_reached": (
        "{n} claims of returned candidates were left unwritten and were saved as never "
        "reached (not_researched with the claim), not as not_found: {refs}."
    ),
}
# A repair that changes what a claim says is a warning; the rest are notes.
_WARNINGS = frozenset({"worker_claim_below_bar", "worker_claim_outside_ride_date"})


def _issues(repairs: Sequence[ResultRepair]) -> list[Issue]:
    """One issue per kind of repair, naming where each was made."""
    issues: list[Issue] = []
    for code, message in _MESSAGES.items():
        made = [r for r in repairs if r.code == code]
        if not made:
            continue
        refs = [
            f"{r.candidate_ref}: {r.field.split('.')[1] if '.' in r.field else r.field}"
            if r.candidate_ref
            else r.field
            for r in made
        ]
        issues.append(
            Issue(
                code=code,
                severity="warning" if code in _WARNINGS else "info",
                message=message.format(n=len(made), refs=", ".join(refs[:10])),
                detail={
                    "repairs": [r.model_dump(mode="json") for r in made[:20]],
                    "total": len(made),
                },
            )
        )
    return issues
