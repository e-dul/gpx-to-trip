"""The places to see during a stop, each with what the run's research found on it (D-83, D-16).

The plan holds which places a stop has (``PlannedStop.places``); what is known
of them is read here from the newest merge when the report is written, joined
on their reference, so a finding is never copied where later research would
leave it behind. A place research looked for and returned nothing on is said
so, apart from one nobody researched: the worker's unsuccessful searches name
it, as ``research.done_for`` reads a stop's own.

Pure: the plan's places, the merge, the references searched in vain and the
prefetched Wikipedia pages come in as values.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Collection, Mapping, Sequence

from gpx_to_trip.hours import claim_for
from gpx_to_trip.models.prefetch import PrefetchedReference
from gpx_to_trip.models.research import ClaimFinding, MergedCandidate
from gpx_to_trip.models.stops import PlaceInside
from gpx_to_trip.types.report import InsideRow

# A claim with one of these statuses found something to tell.
_TELLS = ("lead", "confirmed", "contradicted")


def inside_rows(
    places: Sequence[PlaceInside],
    date: dt.date | None,
    by_ref: Mapping[str, MergedCandidate],
    searched: Collection[str] = (),
    pages: Mapping[str, PrefetchedReference] | None = None,
) -> tuple[InsideRow, ...]:
    """Each place of one stop, in the plan's order, with its findings for the stop's ``date``."""
    return tuple(_row(place, date, by_ref, searched, pages or {}) for place in places)


def _row(
    place: PlaceInside,
    date: dt.date | None,
    by_ref: Mapping[str, MergedCandidate],
    searched: Collection[str],
    pages: Mapping[str, PrefetchedReference],
) -> InsideRow:
    found = by_ref.get(place.ref or "")
    page = pages.get(place.ref or "")
    worked = found is not None and any(f.worker != "prefetch" for f in found.findings)
    hours = access = visit = identity = None
    if found is not None:
        hours = _telling(claim_for(found, "hours", date))
        access = _telling(found.claim_on("access", date))
        visit = _telling(found.claim_on("visit_minutes", date))
        identity = _identity(found)
    told = [c for c in (hours or access, visit) if c is not None]
    # What the place is, where nothing says when or how it is seen.
    described = None if hours or access else identity
    line = page.first_line if page is not None and not (hours or access or identity) else None
    return InsideRow(
        name=place.name,
        called=place.called,
        research="found" if worked else "nothing_found" if place.ref in searched else "none",
        hours=hours,
        access=access,
        visit_minutes=visit,
        identity=described,
        wikipedia_line=line,
        source_ids=tuple(
            dict.fromkeys(
                [
                    *(i for claim in (*told, described) if claim for i in claim.source_ids),
                    *([page.source_id] if line and page is not None and page.source_id else []),
                ]
            )
        ),
    )


def _telling(claim: ClaimFinding | None) -> ClaimFinding | None:
    return claim if claim is not None and claim.status in _TELLS else None


def _identity(candidate: MergedCandidate) -> ClaimFinding | None:
    """What a worker found the place to be, the newest first.

    Not the prefetch's answer, which names the article and says nothing of the place.
    """
    for finding in candidate.findings:
        claim = finding.claims.get("identity")
        if finding.worker != "prefetch" and claim is not None and claim.value is not None:
            return _telling(claim)
    return None
