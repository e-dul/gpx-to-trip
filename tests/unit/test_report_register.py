"""The register: a row per distinct source a place rests on, every other retrieval counted (R-05)."""

from __future__ import annotations

import datetime as dt

from helpers.report_helpers import written_plan

from gpx_to_trip.models.sources import Source
from gpx_to_trip.report.register import source_register
from gpx_to_trip.types.report import UncitedSources

CASTLE_URL = "https://example.org/castle"


def _source(id_: str, *, url: str | None = None, title: str | None = None, **kw) -> Source:
    return Source(id=id_, title=title or id_, url=url or f"https://example.org/{id_}", **kw)


def _plan_citing(*extra: Source):
    """The helper plan, its castle stop citing ``castle-official``, with ``extra`` recorded."""
    plan = written_plan()
    return plan.model_copy(update={"sources": [*plan.sources, *extra]})


def test_a_page_read_twice_is_one_row_with_both_retrievals():
    """A re-rank fetched the same page again: one source, read twice."""
    again = _source(
        "prefetch-2-1",
        url=CASTLE_URL,
        title="Example Castle - visiting",
        retrieved_at=dt.datetime(2026, 11, 24, 9, tzinfo=dt.UTC),
    )
    plan = _plan_citing()

    register = source_register(plan, [("research", plan.sources[0]), ("prefetch", again)], None, ())

    (row,) = register.cited
    assert row.source.id == "castle-official"
    assert [at.date().isoformat() for at in row.retrieved] == ["2026-11-23", "2026-11-24"]
    assert register.uncited == ()


def test_a_source_the_plan_records_and_no_place_cites_is_counted_not_listed():
    """A sentence of the plan's may rest on it; no place does, so it is counted (owner, option a)."""
    church = _source("research-debno", tier="editorial", status="conflicting")
    plan = _plan_citing(church)

    register = source_register(plan, [("research", church)], None, ())

    assert [row.source.id for row in register.cited] == ["castle-official"]
    assert register.uncited == (UncitedSources("research", 1, (("editorial", 1),), 1),)


def test_what_was_read_is_counted_by_origin_then_tier_and_inconclusive_apart():
    read = [
        ("discovery", _source("osm-water", tier="crowd_sourced")),
        ("prefetch", _source("prefetch-1-1", tier="crowd_sourced")),
        ("prefetch", _source("prefetch-1-2", tier="crowd_sourced")),
        ("prefetch", _source("prefetch-1-3")),
        ("research", _source("rs-1", tier="official")),
        ("research", _source("rs-2", status="inconclusive")),
    ]

    register = source_register(_plan_citing(_source("copied-by-hand")), read, None, ())

    assert register.uncited == (
        UncitedSources("discovery", 1, (("crowd_sourced", 1),), 0),
        UncitedSources("prefetch", 3, (("crowd_sourced", 2), ("unknown", 1)), 0),
        UncitedSources("research", 1, (("official", 1),), 0),
        UncitedSources("plan", 1, (("unknown", 1),), 0),
    )
    assert register.inconclusive == 1


def test_a_cited_source_the_run_does_not_hold_is_still_a_row():
    register = source_register(_plan_citing(), [], None, ())

    assert [row.source.id for row in register.cited] == ["castle-official"]
    assert register.uncited == ()


def test_without_the_runs_records_nothing_is_counted():
    register = source_register(_plan_citing(), None, None, ())

    assert register.uncited is None and register.inconclusive == 0
    assert [row.source.id for row in register.cited] == ["castle-official"]
