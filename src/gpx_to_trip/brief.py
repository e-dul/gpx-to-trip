"""The worker's brief: derived from the research plan, stored, and never edited.

A brief retyped by hand from the plan restated names wrongly (D-79). Everything
in it is already in the run -- the plan's topics and candidates, discovery's tags and positions, the ranking's clusters,
the prefetch's summaries, and the claims the run's research has already
settled -- so a brief derived from those cannot restate a name wrongly,
mislabel a lead or forget D-19. It carries what to do and nothing about why:
no rider text and no planner's notes, only each candidate's open claims and
the order to take them in.

Pure: the caller reads the documents and writes the brief.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from gpx_to_trip import settlements
from gpx_to_trip.constants.research import CANDIDATE_FLOOR, CLAIM_ORDER
from gpx_to_trip.day.stops import day_areas
from gpx_to_trip.hours import claim_for
from gpx_to_trip.local_facts import chain_leads, covered, day_at
from gpx_to_trip.models.base import place_ref
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.research import (
    BriefCandidate,
    BriefCluster,
    BriefPrefetched,
    Candidate,
    ClaimFinding,
    FailedResearch,
    MergedCandidate,
    MergedCandidates,
    NotResearched,
    WorkerBrief,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchTopic
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stages import StageArea, StageVariant
from gpx_to_trip.models.stops import LocalFactCited
from gpx_to_trip.place_rules import sources_of
from gpx_to_trip.research.plan_review import label_for
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.research import BriefInputs

__all__ = [
    "derive_brief",
    "example_result",
    "prefetch_answered",
    "spending_order",
]

# The tags a worker opens directly: references OpenStreetMap holds, so D-19 is
# not in play. Every other tag is a lead to confirm or contradict.
_STARTING_POINT_TAGS: tuple[str, ...] = ("website", "wikipedia", "wikidata")
# The lead naming the nearest settlement: no OSM tag is spelled so.
_NEAR = "near"
_WEBSITE_DESCRIPTION = "website_description"
# A claim at one of these needs no more research (D-76).
_SETTLED = ("confirmed", "not_applicable")


def candidate_dates(at_km: float | None, inputs: BriefInputs) -> list[dt.date]:
    """The dates a candidate's dated claims are asked for; empty for the brief's ride date alone."""
    if (
        inputs.evening is None
        or at_km is None
        or inputs.ride_date is None
        or inputs.next_date is None
        or not inputs.evening[0] <= at_km <= inputs.evening[1]
    ):
        return []
    return [inputs.ride_date, inputs.next_date]


def prefetch_answered(prefetch: Prefetch | None) -> dict[str, set[str]]:
    """Per candidate ref, the claims its prefetched pages settle (D-80, rule 4).

    ``identity``, where a Wikipedia summary was reached by the place's own
    tag: the first brief is written before any merge, so it reads the record
    directly.
    """
    answered: dict[str, set[str]] = {}
    for entry in prefetch.fetched if prefetch is not None else ():
        if entry.ok and entry.answered and entry.source_id:
            answered.setdefault(entry.candidate_ref, set()).add(entry.answered)
    return answered


def _settled(merged: MergedCandidates | None) -> dict[str, MergedCandidate]:
    """The run's merged research, per candidate ref."""
    if merged is None:
        return {}
    return {place_ref(c.osm_type, c.osm_id): c for c in merged.candidates if c.osm_type is not None}


def _done(merged: MergedCandidate | None, dates: Sequence[dt.date | None]) -> set[str]:
    """The claims the run's research settled for every one of ``dates`` (D-109).

    A claim that holds on a date is settled for a date its findings were
    asked for, or one a finding's schedule answers: day 1's hours leave day
    3's to ask unless day 1's source gave the week. An undated claim is
    settled for any date.
    """
    if merged is None:
        return set()
    return {
        claim
        for claim in CLAIM_ORDER
        if all(
            (found := claim_for(merged, claim, date)) is not None and found.status in _SETTLED
            for date in dates
        )
    }


def _candidate(
    candidate: ResearchCandidate, topic: ResearchTopic, inputs: BriefInputs, claims: list[str]
) -> BriefCandidate:
    found = inputs.discovered.get(candidate.osm_key, [])
    tags: dict[str, str] = {}
    contact: dict[str, str] = {}
    for place in found:
        tags.update(place.tags)
        contact.update(place.contact)
    ref = candidate.place_ref

    cluster = None
    ranked = inputs.ranking.topic(topic.worker) if inputs.ranking else None
    if candidate.cluster and ranked is not None:
        entry = next((c for c in ranked.clusters if c.id == candidate.cluster), None)
        # Only the one that stands for it: a place the rider picked in a cluster is asked about itself.
        if entry is not None and entry.representative == ref:
            cluster = BriefCluster(id=entry.id, from_km=entry.from_km, to_km=entry.to_km)

    prefetched = []
    if inputs.prefetch is not None and inputs.prefetch_state == "used":
        prefetched = [
            BriefPrefetched(
                source_id=entry.source_id,
                kind=entry.kind,
                url=entry.url,
                extract=entry.extract,
                text=entry.text,
                answered=entry.answered,
            )
            for entry in inputs.prefetch.fetched
            if entry.candidate_ref == ref
            and entry.ok
            and entry.source_id
            # A website with no text -- a page drawn by script, as a Facebook
            # page is -- is left to the worker's own fetch: carried, it bars
            # that fetch (D-80) and gives a description with no links.
            and not (entry.kind == "website" and not entry.text)
        ]

    trading_day = None
    chain_facts: list[LocalFactCited] = []
    if inputs.local_facts is not None and found:
        place = found[0]
        country = inputs.local_facts.country_at(place.at_km)
        chain_facts = chain_leads(place, country, inputs.ride_date)
        if inputs.ride_date is not None:
            day = day_at(inputs.local_facts, place.at_km, inputs.ride_date)
            if any(covered(p, day) for p in found) and day.restricts:
                said = day.restriction()
                trading_day = f"{said[0].upper()}{said[1:]}: settle its hours on the date."

    return BriefCandidate(
        ref=ref,
        name=candidate.name or (label_for(found) if found else ref),
        at_km=candidate.at_km,
        selected_by=candidate.selected_by,
        source_ids=sorted({i for place in found for i in sources_of(place, inputs.source_ids)}),
        starting_points={k: v for k, v in tags.items() if k in _STARTING_POINT_TAGS},
        leads={
            **{k: v for k, v in tags.items() if k not in _STARTING_POINT_TAGS},
            **contact,
            **_near(found, inputs.discovered),
            **_described(ref, inputs),
        },
        claims=claims,  # type: ignore[arg-type]
        prefetched=prefetched,
        cluster=cluster,
        trading_day=trading_day,
        chain_facts=chain_facts,
        dates=candidate_dates(_at_km(candidate, inputs), inputs),
    )


def _at_km(candidate: ResearchCandidate, inputs: BriefInputs) -> float | None:
    """The candidate's kilometre: the plan's, else discovery's."""
    if candidate.at_km is not None:
        return candidate.at_km
    found = inputs.discovered.get(candidate.osm_key, [])
    return found[0].at_km if found else None


def _described(ref: str, inputs: BriefInputs) -> dict[str, str]:
    """A website with no text: what it says of itself, as a lead (D-79, D-80).

    A page drawn by script yields a meta description and no readable text, so
    it stays out of ``prefetched`` and the worker may fetch it. Its
    description, often the address, is a search term, not a finding. Its key
    is no OSM tag's, as ``near``'s is not. Empty where no such page has a
    description, or the prefetch was not used.
    """
    if inputs.prefetch is None or inputs.prefetch_state != "used":
        return {}
    for entry in inputs.prefetch.fetched:
        if (
            entry.candidate_ref == ref
            and entry.ok
            and entry.kind == "website"
            and not entry.text
            and entry.extract
        ):
            return {_WEBSITE_DESCRIPTION: entry.extract}
    return {}


def _near(
    found: Sequence[Place], discovered: Mapping[tuple[str, int], Sequence[Place]]
) -> dict[str, str]:
    """The settlement nearest the place, as a lead: ``near``, a search term (D-79).

    Its key is no OSM tag's, so it never reads as mapped data. A name alone is
    no identity, and ``at_km`` means nothing on the web; the run's own
    settlement nodes (D-83's first pass) give every candidate a place to search
    it in. Empty with no settlement found or no place.
    """
    if not found:
        return {}
    every = [p for places in discovered.values() for p in places]
    hit = settlements.nearest(every, found[0])
    if hit is None:
        return {}
    settlement, distance = hit
    kind = settlement.tags.get("place")
    named = f"{settlement.name} ({kind})" if kind else str(settlement.name)
    return {_NEAR: f"{named}, {distance / 1000:.1f} km"}


def _in_spending_order(candidates: Sequence[ResearchCandidate]) -> list[ResearchCandidate]:
    """The rider's candidates first, then the planner's, each in the plan's order.

    Each round is spent in this order, so it is the order a quota that runs
    out leaves candidates behind in. A rider's candidate left at zero was the
    8a run's outcome when the worker chose its own order: the meal shop the
    rider eats at got nothing while a ranked supermarket got three.
    """
    return sorted(candidates, key=lambda c: c.selected_by != "rider")


def spending_order(candidates: Sequence[BriefCandidate]) -> list[str]:
    """The turns, ``"<ref> <claim>"``: round *k* holds each candidate's *k*-th open claim (D-77).

    The candidates in brief order, which is spending order. P1 with
    [identity, access] and P2 with [access, hours, visit_minutes] give
    ``P1 identity, P2 access, P1 access, P2 hours, P2 visit_minutes``: every
    candidate has a turn in the first round, and a rider's ``hours`` comes as
    early as the claims before it allow.
    """
    rounds = max((len(c.claims) for c in candidates), default=0)
    return [
        f"{c.ref} {c.claims[k]}" for k in range(rounds) for c in candidates if k < len(c.claims)
    ]


def derive_brief(
    topic: ResearchTopic, inputs: BriefInputs, output_path: str
) -> tuple[WorkerBrief, list[str]]:
    """One topic's brief, and the candidates left out because nothing is left to settle.

    A candidate is asked only its own claims (the plan's, the topic's by
    default) that the run's merged research has not yet ``confirmed`` or found
    ``not_applicable``, nor the plan's prefetch settled (``identity`` from the
    place's own tag), in ``CLAIM_ORDER``; one with none left is not in the
    brief at all. The candidates are in spending order, and ``order`` deals
    their claims out in rounds (D-77). The prefetch only takes claims off a
    list: a prefetched page is no turn.
    """
    settled = _settled(inputs.merged)
    answered = prefetch_answered(inputs.prefetch if inputs.prefetch_state == "used" else None)
    candidates: list[BriefCandidate] = []
    left_out: list[str] = []
    for candidate in _in_spending_order(topic.candidates):
        dates = candidate_dates(_at_km(candidate, inputs), inputs) or [inputs.ride_date]
        done = _done(settled.get(candidate.place_ref), dates) | answered.get(
            candidate.place_ref, set()
        )
        own = candidate.claims if candidate.claims is not None else topic.claims
        claims = sorted((c for c in own if c not in done), key=CLAIM_ORDER.index)
        if not claims:
            left_out.append(candidate.place_ref)
            continue
        candidates.append(_candidate(candidate, topic, inputs, claims))

    plan = inputs.plan
    return (
        WorkerBrief(
            research_plan=inputs.plan_path,
            research_plan_version=plan.version,
            ranking=plan.ranking,
            worker=topic.worker,
            topic=topic.name,
            depth=topic.depth,
            ride_date=inputs.ride_date,
            from_km=plan.from_km,
            to_km=plan.to_km,
            retrieval_quota=topic.retrieval_quota or 0,
            candidate_floor=CANDIDATE_FLOOR,
            candidate_cap=topic.candidate_cap,
            example=inputs.example,
            contract=inputs.contract,
            output_path=output_path,
            prefetch=inputs.prefetch_state,  # type: ignore[arg-type]
            candidates=candidates,
            order=spending_order(candidates),
            settled=left_out,
        ),
        left_out,
    )


# The fields of a result the tool fills, left out of the example a worker copies.
_TOOL_FIELDS = {
    "elapsed_since_plan_s": True,
    "research_plan_version": True,
    "delegated": True,
    "repairs": True,
    "candidates": {"__all__": {"name_as_returned"}},
}


def example_result() -> dict:
    """A small, valid ``WorkerResult`` showing every field a worker writes.

    Written beside the schema (``workers/contract/worker-result.example.json``)
    so a worker copies a shape instead of reading 16 KB of JSON Schema: the 8a
    run's workers each read the schema before any search. Built from the
    models, so it cannot drift from what ``save-worker-result`` accepts, and a
    test holds it to every field.

    Every place in it is a placeholder -- an ``Example`` name, an id below 100,
    an ``example.org`` page -- so nothing in it can be mistaken for a place on
    a route. Drawn from a real run, its "Krzyż Pokutny Siedlec" became a
    worker's search query on that run's route.
    """
    result = WorkerResult(
        worker="research-sights",
        task="Identity, access, hours and visit minutes on 2026-06-06 for the brief's 3 candidates, quota 4.",
        brief="runs/<run>/workers/brief-research-sights-v1.json",
        candidates=[
            Candidate(
                name="Example Castle",
                kind="attraction",
                osm_type="way",
                osm_id=11,
                at_km=12.0,
                source_ids=["prefetch-1-1", "research-sights-1-town"],
                claims={
                    "identity": ClaimFinding(
                        status="confirmed",
                        source_ids=["prefetch-1-1"],
                        value="Ruins of a castle with a tower, in a park",
                    ),
                    "access": ClaimFinding(
                        status="lead",
                        source_ids=["research-sights-1-town"],
                        value="Park open to walk; tower by guided visit only",
                    ),
                    "hours": ClaimFinding(
                        status="lead",
                        source_ids=["research-sights-1-town"],
                        value="Tower Sat-Sun 10:00-16:00 by guided visit; closed on weekdays",
                        schedule="Sa,Su 10:00-16:00; Mo-Fr off",
                    ),
                    "visit_minutes": ClaimFinding(status="not_found"),
                },
                notes=(
                    "Answers the brief's question: the park can be walked without a tour; "
                    "the tower is open on weekends only."
                ),
                uncertainty="Access rests on one page with no date.",
            )
        ],
        sources=[
            Source(
                id="research-sights-1-town",
                title="Example Castle - visiting",
                publisher="example.org",
                url="https://example.org/castle",
                retrieved_at=datetime(2026, 6, 1, 8, 5, tzinfo=UTC),
                applies_to=None,
                claim="access and hours of Example Castle",
                status="used",
                tier="official",
                limitations="States no period, so it confirms nothing for the ride date.",
                candidate_refs=["way/11"],
            )
        ],
        uncertainties=["Whether the tower is open on Saturdays in June."],
        failed_research=[
            FailedResearch(
                what="Search 'Example Cross': nothing on this cross at this point.",
                candidate_refs=["node/12"],
            )
        ],
        not_researched=[NotResearched(candidate_ref="way/13", reason="quota_spent")],
        retrievals_spent=2,
        budget_note=None,
    )
    example = result.model_dump(mode="json", exclude=_TOOL_FIELDS)
    # A worker writes the date it fetched on; the save gives the time (D-96).
    for source in example["sources"]:
        source["retrieved_at"] = source["retrieved_at"][:10]
    return example


def evening_of(
    areas: Sequence[StageArea], variant: StageVariant, request: TripRequest, day: int
) -> tuple[tuple[float, float] | None, dt.date | None]:
    """The area of the night ``day`` ends at, by its kilometres, and the next day's date.

    Neither for the last day, a day ``variant`` does not hold, or a night
    ``areas`` hold no area for.
    """
    found = next((d for d in variant.days if d.day == day), None)
    if found is None or day == len(variant.days):
        return None, None
    _, area = day_areas(areas, found.start_km, found.end_km, last=False)
    if area is None:
        return None, None
    return (area.from_km, area.to_km), request.date_of(day + 1)
