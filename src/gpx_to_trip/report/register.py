"""The report's source register: a row per source the plan's places rest on, the rest counted.

Every source record a run holds is one retrieval (source-records.md), and a
run holds a hundred or more: discovery's map queries, the prefetch's pages
for ranked places, the research workers' pages, a re-rank's second fetch
of the same page. The register gives a row to each distinct source a place
the report shows rests on, with each time the run read it, and counts the
rest by where it was read and by tier, so what was read and not cited
stays visible (R-05) without being listed; the run's data holds each record.

A source is distinct by its address and title: the discovery queries share
the Overpass endpoint and differ by title, and a page read twice is one
source.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence

from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.sources import Source
from gpx_to_trip.types.report import CitedSource, Register, SourceOrigin, UncitedSources

_ORIGINS: tuple[SourceOrigin, ...] = ("discovery", "prefetch", "research", "plan")
_TIERS = ("official", "editorial", "crowd_sourced", "derived", "unknown")


def _key(source: Source) -> tuple[str, str]:
    return (source.url or "", source.title)


def source_register(
    plan: Plan | None,
    retrievals: Sequence[tuple[SourceOrigin, Source]] | None,
    not_searched: tuple[tuple[str, str], ...] | None,
    failed: tuple[tuple[str, str], ...],
    shown: Collection[str] = (),
) -> Register:
    """The register for ``plan``, over ``retrievals``, every record the run holds with its origin.

    ``retrievals`` None is a run whose records were not read: the register
    then holds the plan's cited rows and counts nothing else. A record only
    the plan holds counts as the plan's. ``shown`` are the sources of what the
    report tells of the places inside a stop, which the plan does not cite:
    the report reads them from the research (D-16), and each has its row.
    """
    recorded = list(retrievals or ())
    held = {source.id for _, source in recorded}
    plan_sources = list(plan.sources) if plan is not None else []
    recorded += [("plan", source) for source in plan_sources if source.id not in held]

    cited_ids: set[str] = set()
    for day in plan.days if plan is not None else []:
        cited_ids |= day.cited_source_ids()
    times: dict[tuple[str, str], set] = {}
    for _, source in recorded:
        if source.retrieved_at is not None:
            times.setdefault(_key(source), set()).add(source.retrieved_at)

    cited: list[CitedSource] = []
    cited_keys: set[tuple[str, str]] = set()
    rows = [s for s in plan_sources if s.id in cited_ids]
    rows += [s for _, s in recorded if s.id in shown]
    for source in rows:
        if _key(source) not in cited_keys:
            cited_keys.add(_key(source))
            cited.append(CitedSource(source, tuple(sorted(times.get(_key(source), ())))))

    first: dict[tuple[str, str], tuple[SourceOrigin, Source]] = {}
    for origin, source in recorded:
        if _key(source) not in cited_keys:
            first.setdefault(_key(source), (origin, source))
    inconclusive = sum(1 for _, s in first.values() if s.status == "inconclusive")
    uncited = []
    for origin in _ORIGINS:
        group = [s for o, s in first.values() if o == origin and s.status != "inconclusive"]
        if group:
            uncited.append(
                UncitedSources(
                    origin,
                    len(group),
                    tuple(
                        (tier, n)
                        for tier in _TIERS
                        if (n := sum(1 for s in group if s.tier == tier))
                    ),
                    sum(1 for s in group if s.status == "conflicting"),
                )
            )
    return Register(
        cited=tuple(cited),
        not_searched=not_searched,
        failed=failed,
        uncited=None if retrievals is None else tuple(uncited),
        inconclusive=inconclusive if retrievals is not None else 0,
        wikipedia=any(
            "wikipedia" in (s.publisher or "").lower()
            for s in (*plan_sources, *(row.source for row in cited))
        ),
    )
