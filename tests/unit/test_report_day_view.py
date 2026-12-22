"""A day's stops in one layout at every stage: the columns the stage holds, the cells as the core gives them."""

from __future__ import annotations

from helpers.report_helpers import written_plan

from gpx_to_trip.report.content import day_contents, proposed_rows, stage_day_contents
from gpx_to_trip.report.day_view import day_view, place_kind, proposal_view, timeline_lines
from gpx_to_trip.types.report import StopRow
from gpx_to_trip.types.stops import PricedStop


def test_each_stage_keeps_the_columns_it_holds():
    plan = written_plan()
    (day,) = day_contents(plan)

    headers = {
        stage: timeline_lines(day.stops, day.riding_ends, day.overnight, stage)[0]
        for stage in ("proposal", "variant", "plan")
    }

    assert headers["proposal"] == "| # | km | Stop | Minutes | Detour |"
    assert headers["variant"] == "| # | Arrive | km | Stop | Whose | Minutes | Detour |"
    assert headers["plan"] == "| # | Arrive | km | Stop | Whose | Minutes | Detour | Research |"


def test_a_variant_reads_as_the_plan_without_its_research():
    plan = written_plan()
    (planned,) = day_contents(plan)
    (staged,) = stage_day_contents(plan.days, plan.request)

    assert [(r.name, r.arrival, r.at_km, r.minutes) for r in staged.stops] == [
        (r.name, r.arrival, r.at_km, r.minutes) for r in planned.stops
    ]
    assert all(row.verdict is None for row in staged.stops)
    view = day_view([staged], "variant")
    assert view.startswith(f"**Day 1** — {planned.date}: {planned.distance_km:.1f} km")
    assert "Research" not in view
    for number, row in enumerate(planned.stops, start=1):
        assert f"| {number} | {row.arrival or '—'} |" in view


def test_a_proposal_lists_its_stops_in_the_order_proposed_with_no_arrival():
    stops = [
        PricedStop("Bakery", "node/1", 30.2, 20, 3.5),
        PricedStop(None, None, 12.0, 15, 0.0),
    ]

    view = proposal_view(2, proposed_rows(stops))

    assert view.splitlines() == [
        "**Day 2: the stops proposed**",
        "",
        "| # | km | Stop | Minutes | Detour |",
        "|---|---|---|---|---|",
        "| 1 | 30.2 | Bakery | 20 | 3.5 min |",
        "| 2 | 12.0 | Stop at km 12.0 | 15 | 0.0 min |",
    ]


def test_a_day_with_nothing_on_it_says_so():
    assert timeline_lines((), stage="variant") == ["No stops are planned on this day."]


def test_a_planners_stop_says_what_it_is_for_and_a_riders_does_not():
    """The rule's meal read as a bare place; the rider asked for every meal on their own."""
    plan = written_plan()
    stops = plan.days[0].stops
    stops[1] = stops[1].model_copy(update={"kind": "meal", "candidate_id": None})
    stops[2] = stops[2].model_copy(update={"kind": "rest", "candidate_id": None})

    (staged,) = stage_day_contents(plan.days, plan.request)
    (planned,) = day_contents(plan)

    for day, stage in ((staged, "variant"), (planned, "plan")):
        rows = timeline_lines(day.stops, day.riding_ends, day.overnight, stage)
        whose = [row.split(" | ")[4] for row in rows[2:] if not row.startswith("| | ")]
        assert whose[1:3] == ["planner's meal", "planner's rest"]
        assert whose[0] in ("yours", "planner's")


# --- what a stop's place is (D-88) ---------------------------------------


def _row(name: str, what: str | None, position: bool = False) -> StopRow:
    return StopRow(
        arrival="12:00",
        at_km=30.0,
        name=name,
        kind="meal",
        position=position,
        what=what,
        settlement=None,
        area=None,
        owner="planner",
        minutes=30.0,
        minutes_origin="effort",
        minutes_class="estimated",
        detour_min=0.5,
        riding="during",
        verdict=None,
        tiers=(),
    )


def test_a_place_is_worded_from_its_tags_a_yes_by_its_key():
    """The 12-21 run's day table: «Złota Perła», «Odido», «Wieża starościńska» carried none."""
    assert place_kind("amenity=restaurant") == "restaurant"
    assert place_kind("shop=convenience") == "convenience shop"
    assert place_kind("historic=yes") == "historic place"
    assert place_kind("tourism=attraction, historic=castle") == "attraction"
    assert place_kind(None) is None


def test_a_stop_row_says_what_its_place_is_unless_its_name_does():
    rows = [
        _row("Złota Perła", "amenity=restaurant"),
        _row("Fast food (unnamed, OSM node/7)", "amenity=fast_food"),
        _row("Meal in Olkusz", None, position=True),
    ]

    cells = [line.split(" | ")[3] for line in timeline_lines(rows)[2:]]

    assert cells == [
        "Złota Perła (restaurant)",
        "Fast food (unnamed, OSM node/7)",
        "Meal at km 30.0",
    ]
