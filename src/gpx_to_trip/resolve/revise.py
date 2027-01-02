"""A decision on a stop line: carried to a new version, settled, or revised (D-55).

A revision records what was chosen and runs the structural checks
(`resolve.checks`), never the match rule (`resolve.match`).

Pure: the versions, the readings and the pass's places come in as values.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from gpx_to_trip.models.base import PlaceRef
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stop_candidates import (
    DayEndReading,
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopCandidates,
    StopReading,
    StopResolution,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.resolve.checks import check_candidates
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Issue, Refusal
from gpx_to_trip.types.stops import Resolution

__all__ = [
    "carry_decisions",
    "check_candidate",
    "named_by_research",
    "parse_place_ref",
    "revise_candidates",
    "revised_ids",
    "settled",
    "settled_outcome",
]


def _place_fields(reading: StopReading | DayEndReading) -> tuple[Any, ...]:
    """What a reading says the stop's place is, apart from its words and minutes.

    A pin's day stands where a stop's kind does: the same place read as
    another day's end is another reading.
    """
    purpose = reading.day if isinstance(reading, DayEndReading) else reading.kind
    area = None if isinstance(reading, DayEndReading) else reading.dense_area
    return (reading.name, reading.settlement, reading.category, reading.at_km, area, purpose)


def carry_decisions(
    candidates: list[StopCandidate],
    previous: StopCandidates,
    places: Sequence[Place],
    successors: Mapping[tuple[str, str], str],
) -> tuple[list[StopCandidate], list[str], list[Issue]]:
    """Each decided outcome of ``previous`` kept on its line, or on the line that edits it.

    A decision belongs to its line, followed through the request versions'
    ``replaces`` (``successors``): it is kept where that line is read with the
    same place fields -- name, settlement, category, ``at_km``, ``dense_area``, kind --
    whatever its words or minutes, reported as carried across an edited line
    when the line is not its own (D-55). A line gone with no edit naming it, or
    a place field read differently, drops it.
    """
    fresh = {c.candidate_id: c for c in candidates}
    kept: dict[str, StopResolution] = {}
    issues: list[Issue] = []
    for before in previous.candidates:
        if not before.decided:
            continue  # the tool's own outcome, which this call makes afresh
        field_name = before.reading.field
        line = successors.get((field_name, before.reading.line), before.reading.line)
        target = candidate_id(field_name, line)
        now = fresh.get(target)
        edited = target != before.candidate_id
        reason = None
        if now is None:
            reason = (
                "its line is not in this request version, and no replaces names its edit"
                if not edited
                else "the line that replaces it is not read in this request version"
            )
        elif _place_fields(now.reading) != _place_fields(before.reading):
            reason = "its line was read differently this time"
        outcome: StopResolution | Issue = before.outcome
        if reason is None and isinstance(outcome, PlaceResolution):
            outcome = _refilled(outcome, places, target)
            if isinstance(outcome, Issue):
                reason = "its place is not in this discovery pass"
        if reason is not None or isinstance(outcome, Issue):
            issues.append(
                Issue(
                    "stop_decision_not_carried",
                    "warning",
                    f"{before.candidate_id} was decided as {before.outcome.resolution} in the "
                    f"previous version, and the decision is not kept: {reason}. Decide it "
                    "again with settle-stop if it still holds.",
                    {"candidate_id": before.candidate_id, "reason": reason},
                )
            )
            continue
        kept[target] = outcome
        if edited:
            issues.append(
                Issue(
                    "stop_decision_carried_across_edit",
                    "info",
                    f"{before.candidate_id}'s decision ({before.outcome.resolution}) is carried "
                    f"across an edited line to {target}: the request's replaces names the "
                    "edit, and its place fields -- name, settlement, category, at_km, dense_area, kind -- "
                    "are unchanged.",
                    {"from": before.candidate_id, "to": target, "line": fresh[target].reading.line},
                )
            )
    carried = [c.candidate_id for c in candidates if c.candidate_id in kept]
    return (
        [
            c.model_copy(update={"outcome": kept[c.candidate_id], "decided": True})
            if c.candidate_id in kept
            else c
            for c in candidates
        ],
        carried,
        issues,
    )


def _refilled(
    outcome: PlaceResolution, places: Sequence[Place], candidate: str
) -> PlaceResolution | Issue:
    """The agent's place, with everything but its reference taken from the pass."""
    key = (outcome.osm_type, outcome.osm_id, outcome.category)
    place = next((p for p in places if p.key == key), None)
    if place is None:
        return Issue(
            "stop_place_not_in_pass",
            "error",
            f"{candidate} names {outcome.osm_type} {outcome.osm_id} as {outcome.category}, "
            "which the discovery pass does not hold. A place is chosen from what was found.",
            {"candidate_id": candidate},
        )
    return PlaceResolution(
        osm_type=place.osm_type,
        osm_id=place.osm_id,
        category=place.category,
        name=place.name,
        at_km=round(place.at_km, 3),
        offset_m=round(place.offset_m, 1),
    )


def _same_place(a: StopResolution, b: StopResolution) -> bool:
    return (
        isinstance(a, PlaceResolution)
        and isinstance(b, PlaceResolution)
        and (a.osm_type, a.osm_id, a.category) == (b.osm_type, b.osm_id, b.category)
    )


def revise_candidates(
    previous: StopCandidates,
    draft: StopCandidates,
    request: TripRequest,
    places: Sequence[Place],
    *,
    newer_request: str | None = None,
) -> Resolution:
    """The version revised, with the outcomes the agent changed in the draft.

    The draft is the whole document, edited. Every candidate of the version
    revised has to be in it with its reading unchanged -- a better reading is
    a new ``resolve-stops`` call -- and no other. A place is named by its OSM
    reference and refilled from the pass; an outcome left as it was keeps the
    tool's, including which name matched.
    """
    refused: list[Issue] = [
        Issue(
            "stop_candidates_draft_mismatch",
            "error",
            f"The draft's {name} is {getattr(draft, name)!r}, and the version revised read "
            f"{getattr(previous, name)!r}. A revision is resolved against what the version "
            "it supersedes read; a newer request or pass is a new resolve-stops call.",
            {"field": name},
        )
        for name in ("request_record", "places", "window_km")
        if getattr(draft, name) != getattr(previous, name)
    ]
    by_id: Mapping[str, StopCandidate] = {c.candidate_id: c for c in previous.candidates}
    drafted = {c.candidate_id for c in draft.candidates}
    refused += [
        Issue(
            "stop_candidate_missing",
            "error",
            f"{candidate_id_} is in the version revised and not in the draft. Hand back "
            "every candidate; one that is not changed is left as it was.",
            {"candidate_id": candidate_id_},
        )
        for candidate_id_ in by_id
        if candidate_id_ not in drafted
    ]
    candidates: list[StopCandidate] = []
    for candidate in draft.candidates:
        before = by_id.get(candidate.candidate_id)
        if before is None:
            refused.append(
                Issue(
                    "stop_candidate_unknown",
                    "error",
                    f"{candidate.candidate_id} is not a candidate of the version revised. "
                    "Candidates are made by resolve-stops, one per line it read.",
                    {"candidate_id": candidate.candidate_id, "known": sorted(by_id)},
                )
            )
            continue
        if candidate.reading != before.reading:
            refused.append(
                Issue(
                    "stop_reading_changed",
                    "error",
                    f"{candidate.candidate_id}'s reading differs from the version revised. "
                    "A revision changes outcomes; a better reading is a new resolve-stops "
                    "call.",
                    {"candidate_id": candidate.candidate_id},
                )
            )
            continue
        outcome = candidate.outcome
        if _same_place(outcome, before.outcome) or outcome == before.outcome:
            candidates.append(before)
            continue
        if candidate.day_end:
            # A pin's night is code's, from its reading and the pass's areas
            # (D-103): another night is the rider's, a new locked line.
            refused.append(
                Issue(
                    "day_end_outcome_changed",
                    "error",
                    f"{candidate.candidate_id} is a pin, and its night is resolved from its "
                    "reading against the pass's areas, not written. A night the rider moves "
                    "is a new locked line, read again by resolve-stops.",
                    {"candidate_id": candidate.candidate_id},
                )
            )
            continue
        if isinstance(outcome, PlaceResolution):
            filled = _refilled(outcome, places, candidate.candidate_id)
            if isinstance(filled, Issue):
                refused.append(filled)
                continue
            outcome = filled
        candidates.append(before.model_copy(update={"outcome": outcome, "decided": True}))
    if refused:
        return Resolution([], refused)
    # In the version revised's order, which is the request's: a reordered
    # draft is not a change.
    position = {c.candidate_id: index for index, c in enumerate(previous.candidates)}
    candidates.sort(key=lambda c: position[c.candidate_id])
    return Resolution(
        candidates, check_candidates(candidates, request, places, newer_request=newer_request)
    )


def revised_ids(previous: StopCandidates, revised: Sequence[StopCandidate]) -> list[str]:
    """The candidates whose outcome a revision changed, read off the two versions."""
    before = {c.candidate_id: c.outcome for c in previous.candidates}
    return [c.candidate_id for c in revised if c.outcome != before[c.candidate_id]]


def parse_place_ref(text: str) -> tuple[str, int]:
    """``node/123`` as ``("node", 123)``, or the refusal that says it is not one."""
    ref = PlaceRef.parse(text)
    if ref is None:
        raise Refusal("settle_place_invalid", f"--place {text!r} is not TYPE/ID, as in node/123.")
    return ref.osm_key


def settled_outcome(
    *,
    place: tuple[str, int] | None,
    position: float | None,
    category: str | None,
    places: Sequence[Place],
    pass_name: str,
) -> PlaceResolution | PositionResolution:
    """The outcome ``settle-stop`` names: a position, or one place of the version's pass.

    A place is chosen from what was found, by its reference and, where the
    pass holds it under several, its category; its figures come from the pass.
    """
    if position is not None:
        if category is not None:
            raise Refusal(
                "settle_category_without_place",
                "--category names the category of a --place; a position has none.",
            )
        return PositionResolution(at_km=position)
    assert place is not None
    named = f"{place[0]}/{place[1]}"
    same = [p for p in places if p.osm_key == place]
    matching = [p for p in same if category is None or p.category == category]
    if len(matching) > 1:
        raise Refusal(
            "settle_place_ambiguous",
            f"{named} is in the pass as {', '.join(sorted(p.category for p in same))}. "
            "Give the category with the place: `--category` on `settle-stop`, or `category` "
            "beside `place` in the draft's `settled` line.",
        )
    if not matching:
        raise Refusal(
            "stop_place_not_in_pass",
            f"{named}"
            + (f" as {category}" if category else "")
            + f" is not in the pass {pass_name}. A place is chosen from what was found.",
        )
    (found,) = matching
    return PlaceResolution(
        osm_type=found.osm_type,
        osm_id=found.osm_id,
        category=found.category,
        at_km=found.at_km,
        offset_m=found.offset_m,
    )


def check_candidate(previous: StopCandidates, candidate: str, version: str) -> None:
    """Refuse a candidate id the version does not hold."""
    ids = [c.candidate_id for c in previous.candidates]
    if candidate not in ids:
        raise Refusal(
            "stop_candidate_not_found",
            f"{version} holds no candidate {candidate!r}; it holds {', '.join(ids) or 'none'}.",
        )


def settled(
    previous: StopCandidates,
    candidate: str,
    outcome: StopResolution,
    version: str,
) -> StopCandidates:
    """``previous`` with one candidate's outcome replaced, the rest carried as they were."""
    check_candidate(previous, candidate, version)
    return previous.model_copy(
        update={
            "candidates": [
                c.model_copy(update={"outcome": outcome}) if c.candidate_id == candidate else c
                for c in previous.candidates
            ]
        }
    )


def named_by_research(
    candidates: Sequence[StopCandidate], names: Mapping[tuple[str, int], str]
) -> list[StopCandidate]:
    """Each candidate matched to a place, named as the run's merged research names it (D-41).

    ``names`` are the merge's candidates named from the prefetch, by
    reference: the title of the article the place's own ``wikipedia`` tag
    names. Every other place keeps discovery's name, as does every outcome
    that is not a place.
    """
    named = []
    for candidate in candidates:
        outcome = candidate.outcome
        title = names.get(outcome.osm_key) if isinstance(outcome, PlaceResolution) else None
        if title is not None and title != outcome.name:
            candidate = candidate.model_copy(
                update={"outcome": outcome.model_copy(update={"name": title})}
            )
        named.append(candidate)
    return named
