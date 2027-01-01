"""The places to see during a stop, told from the merge, the vain searches and Wikipedia (D-83)."""

from __future__ import annotations

import datetime as dt

from gpx_to_trip.models.prefetch import PrefetchedReference
from gpx_to_trip.models.research import CandidateFinding, ClaimFinding, MergedCandidate
from gpx_to_trip.models.stops import PlaceInside
from gpx_to_trip.report.inside import inside_rows

DAY = dt.date(2027, 5, 4)
CASTLE = PlaceInside(ref="way/1", called="Castle ruins", name="Zamek")


def _claim(status: str, value=None, source: str = "s1", **kw) -> ClaimFinding:
    return ClaimFinding(
        status=status, value=value, source_ids=[] if status == "not_found" else [source], **kw
    )


def _merged(worker: str = "research-sights", on=None, **claims) -> dict[str, MergedCandidate]:
    finding = CandidateFinding(
        worker=worker, task="t", name_as_returned="Zamek", claims=claims, on=[DAY]
    )
    return {
        "way/1": MergedCandidate(
            osm_type="way",
            osm_id=1,
            name="Zamek",
            claims={k: v for k, v in claims.items() if k not in ("hours", "access")},
            claims_on={on or DAY: {k: v for k, v in claims.items() if k in ("hours", "access")}},
            findings=[finding],
        )
    }


def _page(ref: str = "way/1") -> dict[str, PrefetchedReference]:
    return {
        ref: PrefetchedReference(
            candidate_ref=ref,
            kind="wikipedia",
            url="https://pl.wikipedia.org/wiki/Zamek",
            ok=True,
            source_id="prefetch-1-1",
            first_line="A castle.",
        )
    }


def test_what_research_found_is_held_with_the_sources_it_rests_on():
    merged = _merged(
        access=_claim("lead", "free", "s1"),
        visit_minutes=_claim("lead", 90.0, "s2"),
        identity=_claim("lead", "a ruin", "s3"),
    )

    (row,) = inside_rows([CASTLE], DAY, merged, pages=_page())

    assert (row.research, row.access.value, row.visit_minutes.value) == ("found", "free", 90.0)
    # Nothing it is said to be, nor the article's line, where access says more.
    assert row.identity is None and row.wikipedia_line is None
    assert row.source_ids == ("s1", "s2")


def test_a_place_with_no_hours_or_access_says_what_it_is():
    merged = _merged(access=_claim("not_found"), identity=_claim("lead", "a wooden gate", "s3"))

    (row,) = inside_rows([CASTLE], DAY, merged, pages=_page())

    assert (row.access, row.identity.value, row.wikipedia_line) == (None, "a wooden gate", None)
    assert row.source_ids == ("s3",)


def test_the_prefetchs_identity_names_an_article_and_says_nothing_so_its_line_does():
    merged = _merged("prefetch", identity=_claim("confirmed", "Wikipedia: Zamek", "prefetch-1-1"))

    (row,) = inside_rows([CASTLE], DAY, merged, pages=_page())

    assert (row.research, row.identity, row.wikipedia_line) == ("none", None, "A castle.")
    assert row.source_ids == ("prefetch-1-1",)


def test_searched_in_vain_is_told_apart_from_never_researched():
    square = PlaceInside(ref=None, called="Market square")

    rows = inside_rows([CASTLE, square], DAY, {}, searched={"way/1"})

    assert [(row.called, row.research) for row in rows] == [
        ("Castle ruins", "nothing_found"),
        ("Market square", "none"),
    ]


def test_another_dates_access_is_not_this_days():
    merged = _merged(on=dt.date(2027, 5, 5), access=_claim("confirmed", "open"))

    (row,) = inside_rows([CASTLE], DAY, merged)

    assert (row.research, row.access) == ("found", None)
