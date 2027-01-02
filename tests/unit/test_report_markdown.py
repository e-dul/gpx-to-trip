"""The report's sections laid out from the content core, each figure the plan's (D-13)."""

from __future__ import annotations

import dataclasses

import pytest
from helpers.report_helpers import content, written_plan

from gpx_to_trip.constants.stops import MANDATORY_STOPS
from gpx_to_trip.models.country_facts import FactSource
from gpx_to_trip.models.plan import OvernightArea, Plan, VerificationTask
from gpx_to_trip.models.research import ClaimFinding
from gpx_to_trip.models.stops import (
    DenseArea,
    LocalFactCited,
    StopAlternative,
    StopSpan,
    candidate_id,
)
from gpx_to_trip.report.markdown import (
    assumption_lines,
    backup_lines,
    checklist_lines,
    claim_lines,
    day_lines,
    service_gap_lines,
    source_lines,
)
from gpx_to_trip.types.report import (
    Assumptions,
    CitedSource,
    InsideRow,
    ResearchedStop,
    ServiceGap,
    UncitedSources,
)
from gpx_to_trip.types.research import DoneFor

_STRETCHES = [
    {
        "from_km": 0.0,
        "to_km": 31.5,
        "found": 4,
        "places": [
            {
                "category": "supplies",
                "name": "Dino",
                "at_km": 22.3,
                "delta_km": 22.3,
                "offset_m": 10.0,
                "detour_min": 1.2,
                "osm_type": "node",
                "osm_id": 1,
            },
            {
                "category": "food",
                "name": None,
                "what": "amenity=cafe",
                "at_km": 24.0,
                "delta_km": 24.0,
                "offset_m": 10.0,
                "detour_min": None,
                "osm_type": "node",
                "osm_id": 2,
            },
        ],
    },
    {"from_km": 31.5, "to_km": 64.7, "found": 0, "places": []},
]


def _with_backups(first, second=None) -> Plan:
    """The written plan as two days, the first with ``first`` as its backups."""
    plan = written_plan().model_dump(mode="json")
    day = plan["days"][0]
    plan["days"] = [
        {**day, "backups": first},
        {**day, "day": 2, "backups": second, "stops": []},
    ]
    return Plan.model_validate(plan)


def test_the_backups_are_written_per_stretch_and_unknown_stays_unknown():
    """D-88: the report lists the backups; the agent does not type them."""
    lines = backup_lines(content(_with_backups(_STRETCHES)))

    assert lines[0] == (
        "- Day 1, km 0.0–31.5: 4 found — Dino (shop, km 22.3); "
        "unnamed café (food, km 24.0); and 2 more."
    )
    assert lines[1] == "- Day 1, km 31.5–64.7: no food or supplies discovered."
    assert lines[2].startswith("- Day 2: not computed") and "unknown, not none" in lines[2]


def test_a_stretch_of_no_length_with_nothing_on_it_is_not_said():
    """Two stops at one kilometre, an after-ride stop at the day's end: «km 68.0–68.0»."""
    plan = _with_backups([*_STRETCHES, {"from_km": 64.7, "to_km": 64.72, "found": 0}], [])

    lines = backup_lines(content(plan))

    assert not any("64.7–64.7" in line for line in lines)
    assert any("31.5–64.7" in line for line in lines)


def test_the_backups_say_a_failed_category_is_unknown_not_none():
    plan = _with_backups([{"from_km": 0, "to_km": 9, "found": 0}], [])
    failed = {"categories": {"food": {"status": "failed"}}}

    unknown = backup_lines(content(plan, failed, backup_categories=("food",)))

    assert any("food" in line and "unknown" in line for line in unknown)
    assert not any("unknown" in line for line in backup_lines(content(plan)))


def test_the_plan_section_quotes_the_figures_and_escapes_a_cell():
    text = "\n".join(day_lines(content(written_plan())))

    assert "### Day 1 — Saturday 28 November 2026" in text
    assert "your stated 19 km/h average" in text
    assert "- **The day ends:** 16:30, its 10-min buffer included." in text
    assert "riding done by" not in text and "Arrival at the day's end" not in text
    assert "at most 80 km; done by 16:40" in text
    assert "civil dusk 16:31" in text and "after civil dusk" not in text
    assert "| 10:46 | 19.6 | Example \\| Castle | planner's | 25 *(source-reported)* |" in text
    assert "| official, undated (official) |" in text
    assert "Example Lake meal *(after the ride)*" in text


def test_a_position_stop_is_named_by_what_it_is_for():
    """Run 20261207T162340Z: a meal and a walk both read "Świdnica" in the table."""
    plan = written_plan()
    stops = plan.days[0].stops
    town = {
        "name": "Świdnica",
        "at_km": 64.7,
        "resolution": "position",
        "minutes": 30,
        "town": "Świdnica",
    }
    stops[3] = stops[3].model_copy(update={**town, "kind": "meal"})
    stops.append(stops[3].model_copy(update={**town, "kind": "attraction", "arrival": "15:15"}))

    text = "\n".join(day_lines(content(plan)))

    assert "| Meal in Świdnica *(after the ride)* |" in text
    assert "| Sightseeing in Świdnica *(after the ride)* |" in text


def test_a_position_named_by_its_subject_reads_as_that_name():
    plan = written_plan()
    stops = plan.days[0].stops
    hill = {"name": "Window Rock", "kind": "attraction", "resolution": "position"}
    stops[3] = stops[3].model_copy(update=hill)

    text = "\n".join(day_lines(content(plan)))

    assert "| Window Rock *(after the ride)* |" in text
    assert "Sightseeing" not in text


def test_a_position_named_by_the_riders_line_is_called_by_its_kind_and_town_or_km():
    """RP-6: «Meal in 40 min meal in Świdnica old town after the church»."""
    plan = written_plan()
    plan.request.mandatory_stops = [
        "40 min meal in Świdnica old town after the church",
        "Viewpoint at km 59.7, 5 min",
    ]
    stops = plan.days[0].stops
    meal, view = plan.request.mandatory_stops
    stops[3] = stops[3].model_copy(
        update={
            "name": meal,
            "kind": "meal",
            "resolution": "position",
            "settlements": ["Świdnica"],
            "candidate_id": candidate_id(MANDATORY_STOPS, meal),
        }
    )
    stops[2] = stops[2].model_copy(
        update={
            "name": view,
            "kind": "attraction",
            "at_km": 59.7,
            "resolution": "position",
            "settlements": ["Kras"],
            "candidate_id": candidate_id(MANDATORY_STOPS, view),
        }
    )

    text = "\n".join(day_lines(content(plan)))

    assert "| Meal in Świdnica *(after the ride)* | yours |" in text
    assert "| Sightseeing at km 59.7 | yours |" in text
    assert meal not in text and view not in text


def test_the_riding_ends_as_a_row_before_the_after_ride_stops_and_the_night_is_last():
    plan = written_plan()
    plan.days[0].overnight = OvernightArea(
        area="Example Lake",
        at_km=64.7,
        offset_m=900,
        candidates=15,
        source_ids=["castle-official", "castle-official"],
        uncertainties=["One inn."],
    )

    lines = day_lines(content(plan))

    rows = [line for line in lines if line.startswith("| ") and "Arrive" not in line]
    # The riding's end and the night are rows of the timeline with no number of their own.
    assert rows[-3].startswith("| | 14:45 | — | **Riding ends** |")
    assert rows[-2].startswith("| 4 | 14:45 |")
    assert "Example Lake meal *(after the ride)*" in rows[-2]
    assert rows[-1] == (
        "| | — | 64.7 | Night: Example Lake, 0.9 km off the route, ridden out and back, "
        "15 places to stay mapped, none booked | planner's | | | example.org |"
    )
    assert "- The night: One inn." in lines


def test_one_place_to_stay_is_singular():
    plan = written_plan()
    plan.days[0].overnight = OvernightArea(
        area="Example Lake", at_km=64.7, offset_m=900, candidates=1, source_ids=["castle-official"]
    )

    assert "1 place to stay mapped" in "\n".join(day_lines(content(plan)))


def test_a_stop_in_the_nights_area_is_after_the_ride_whatever_its_km():
    """D-107: the day's part, not the km, places it (multi-day replay, Szczawnica at 60.3 of 61.0)."""
    plan = written_plan()
    stops = plan.days[0].stops
    stops[2] = stops[2].model_copy(update={"day_part": "after_ride"})

    rows = [line for line in day_lines(content(plan)) if line.startswith("| ")]

    ends = next(i for i, row in enumerate(rows) if "**Riding ends**" in row)
    assert any(stops[2].name in row for row in rows[ends + 1 :])


def test_a_day_with_nothing_after_the_ride_has_no_riding_ends_row():
    plan = written_plan()
    schedule = plan.days[0].schedule
    schedule["day_end_time"] = schedule["finish_time"]

    assert "Riding ends" not in "\n".join(day_lines(content(plan)))


def test_the_floors_are_met_or_short_to_consider():
    figures = {
        "days": [
            {
                "day": 1,
                "load": {
                    "effort_model_minutes": {
                        "break_minutes": 45.0,
                        "break_owed_minutes": 40.0,
                        "breaks_short": False,
                        "food_minutes": 30.0,
                        "food_owed_minutes": 42.0,
                        "food_short": True,
                    }
                },
            }
        ]
    }

    text = "\n".join(day_lines(content(written_plan(), trip_figures=figures)))

    assert "- **Breaks:** 45 min, the effort model owes 40 min: met." in text
    assert "- **Food:** 30 min, the effort model owes 42 min — 12 min short; consider" in text
    assert "**Breaks:**" not in "\n".join(day_lines(content(written_plan())))


def test_a_shortfall_too_small_to_tell_is_not_called_met():
    figures = {
        "days": [
            {
                "day": 1,
                "load": {
                    "effort_model_minutes": {
                        "break_minutes": 45.0,
                        "break_owed_minutes": 40.0,
                        "breaks_short": False,
                        "food_minutes": 31.0,
                        "food_owed_minutes": 34.0,
                        "food_short": False,
                    }
                },
            }
        ]
    }

    text = "\n".join(day_lines(content(written_plan(), trip_figures=figures)))

    food = next(line for line in text.splitlines() if line.startswith("- **Food:**"))
    # D-14a: within 5 min nothing is said, and «met» would be false (12-23, «keep 31»).
    assert food == "- **Food:** 31 min, the effort model owes 34 min.", food


def test_the_days_distance_says_its_ride_out_to_the_night_as_the_trip_table_does():
    """D-103: the legs the validation counts in the day are said where the day's figures are."""

    def distance(legs):
        figures = {"days": [{"day": 1, "load": {"overnight_legs_km": legs}}]}
        text = day_lines(content(written_plan(), trip_figures=figures))
        return next(line for line in text if line.startswith("- **Distance:**"))

    assert distance(1.1) == (
        "- **Distance:** 64.7 km on the route and 1.1 km to and from the night, 838 m of climbing."
    )
    assert distance(0.04) == "- **Distance:** 64.7 km, 838 m of climbing."
    assert distance(None) == distance(0.0)


def test_a_researched_stop_says_its_hours_and_access_on_the_day():
    found = ClaimFinding(status="confirmed", source_ids=["s"], value="09:00–19:00.")
    lead = ClaimFinding(status="lead", source_ids=["s"], value="guided visits only")
    stop = ResearchedStop(1, written_plan().days[0].date, "Zamek", 23.1, "verified", (), None)

    (line,) = claim_lines([dataclasses.replace(stop, hours=found, access=lead)])
    (none,) = claim_lines([stop])

    assert line == (
        "- Zamek (km 23.1): verified for the day by an official source. On Saturday 28 "
        "November 2026: hours: 09:00–19:00; access: guided visits only (a lead)."
    )
    assert none.endswith("No hours or access found on Saturday 28 November 2026.")


def test_a_day_whose_riding_ends_after_dusk_says_so():
    plan = written_plan()
    plan.days[0].schedule["finish_time"] = "16:45"

    assert "Riding ends after civil dusk" in "\n".join(day_lines(content(plan)))


def test_the_other_sections_are_the_plans_own():
    built = content(written_plan())

    assert "- [ ] Check the forecast for Saturday 28 November 2026." in checklist_lines(
        built.checklist
    )
    assert "- Whether the café opens on 28 November." in assumption_lines(built.assumptions)
    assert any(
        "Example Castle - visiting; example.org; official" in line
        for line in source_lines(built.register)
    )


def test_the_checklist_is_in_day_and_stop_order_with_each_stops_arrival_from_the_schedule():
    """D-16, run 20261221T143734Z: a correction's items came last, with arrivals two versions old."""
    plan = written_plan()
    plan.verification_tasks = [
        VerificationTask(day=1, stop="Example Lake meal", text="Phone to book."),
        VerificationTask(day=1, text="Bring lights."),
        VerificationTask(day=1, stop="Example | Castle", text="Confirm the hours."),
        VerificationTask(text="Check the forecast."),
    ]
    several = Plan.model_validate(
        {**plan.model_dump(mode="json"), "days": [plan.days[0].model_dump(mode="json")] * 2}
    )

    one_day = checklist_lines(content(plan).checklist, several_days=False)
    two_days = checklist_lines(content(several).checklist)

    assert one_day == [
        "- [ ] Check the forecast.",
        "- [ ] Example \\| Castle (arrives 10:46): Confirm the hours.",
        "- [ ] Example Lake meal (arrives 14:45): Phone to book.",
        "- [ ] Bring lights.",
    ]
    assert two_days[1] == "- [ ] Day 1, Example \\| Castle (arrives 10:46): Confirm the hours."
    assert two_days[3] == "- [ ] Day 1: Bring lights."


def test_a_checklist_item_naming_a_stop_as_shown_has_its_arrival_and_place():
    """D-16: save-plan keeps an item naming «Sightseeing in Olkusz» for the stop
    the plan holds as «Olkusz»; the report reads it by that name too."""
    plan = written_plan()
    day = plan.days[0]
    day.stops[2] = day.stops[2].model_copy(
        update={"name": "Olkusz", "kind": "attraction", "resolution": "position", "town": "Olkusz"}
    )
    plan.verification_tasks = [
        VerificationTask(day=1, stop="Example Lake meal", text="Phone to book."),
        VerificationTask(day=1, stop="Sightseeing in Olkusz", text="Decide what to see."),
    ]

    lines = checklist_lines(content(plan).checklist, several_days=False)

    assert lines == [
        "- [ ] Sightseeing in Olkusz (arrives 12:30): Decide what to see.",
        "- [ ] Example Lake meal (arrives 14:45): Phone to book.",
    ]


def test_a_days_local_facts_stand_with_its_assumptions():
    """Run 20261221T143734Z: day 2's local facts came after day 3's assumptions."""
    fact = LocalFactCited.of(
        "Example Mart: standard hours 06:00-22:30",
        FactSource(
            url="https://example.org",
            title="Example Mart",
            retrieved="2026-11-23",
            extracted_from="a-run",
            quote="6:00 - 22:30",
        ),
    )
    held = Assumptions(
        several_days=True,
        plan=("Trip-wide.",),
        days=((2, "Day two."), (3, "Day three.")),
        local_facts=((2, fact),),
        uncertainties=(),
        open_questions=(),
        unresolved=(),
    )

    lines = assumption_lines(held)

    assert lines[2:6] == [
        "- Trip-wide.",
        "- Day 2: Day two.",
        (
            "- Day 2: Example Mart: standard hours 06:00-22:30 (local facts: Example Mart, "
            "https://example.org/, read 2026-11-23)."
        ),
        "- Day 3: Day three.",
    ]


def test_no_tier_code_reaches_the_text():
    """§9: «crowd_sourced» is the code's word; the rider reads «crowd-sourced»."""
    plan = written_plan()
    plan.sources[0].tier = "crowd_sourced"

    text = "\n".join(day_lines(content(plan)))

    assert "crowd-sourced" in text and "crowd_sourced" not in text
    plan.sources[0].tier = "unknown"
    assert "unknown standing" in "\n".join(day_lines(content(plan)))


def test_an_area_stop_is_written_whole_with_the_choice_put_to_the_rider():
    """D-16: code holds the stretch, its count and the options; no prose is asked for it."""
    plan = written_plan()
    stops = plan.days[0].stops
    stops[2] = stops[2].model_copy(
        update={
            "name": "Meal break",
            "span": StopSpan(from_km=35.0, to_km=45.0, category="food", count=3),
            "alternatives": [
                StopAlternative(name="Bar Mleczny", at_km=38.2),
                StopAlternative(name="Pizzeria Roma", at_km=41.0),
            ],
        }
    )

    text = "\n".join(day_lines(content(plan)))

    assert "| Meal break (area, km 35.0–45.0) |" in text
    assert (
        "- Meal break: 3 food place(s) between km 35.0 and 45.0; the options: Bar Mleczny "
        "(km 38.2), Pizzeria Roma (km 41.0). Your choice: one of these, or another in the "
        "stretch."
    ) in text


def test_a_sources_text_is_escaped_and_its_address_linked_only_when_it_is_one():
    built = content(written_plan())
    (row,) = built.register.cited[:1]
    odd = dataclasses.replace(
        built.register,
        cited=(
            CitedSource(
                row.source.model_copy(
                    update={"title": "*Castle* <tours>", "url": "see the leaflet"}
                ),
                (),
            ),
        ),
    )

    (line,) = [line for line in source_lines(odd) if "Castle" in line]

    assert line.startswith("- \\*Castle\\* \\<tours\\>;")
    assert line.endswith("— see the leaflet")
    assert any(line.endswith(f"<{row.source.url}>") for line in source_lines(built.register))


def test_what_was_read_and_not_cited_is_counted_by_origin_and_tier():
    register = dataclasses.replace(
        content(written_plan()).register,
        uncited=(
            UncitedSources("prefetch", 79, (("crowd_sourced", 74), ("unknown", 5)), 0),
            UncitedSources("research", 1, (("editorial", 1),), 1),
        ),
        inconclusive=1,
    )

    lines = source_lines(register)

    read = lines[lines.index("Also read and not cited (details in the run's data):") :]
    assert read[2:5] == [
        "- 79 pages fetched for ranked places: 74 crowd-sourced, 5 of unknown standing",
        "- 1 page read by research: 1 editorial (1 conflicting)",
        "- 1 search with no conclusive result",
    ]


def test_a_days_gaps_say_what_counts_and_consider_only_past_the_warning():
    day = content(written_plan()).days[0]
    gaps = (
        ServiceGap("supplies", "searched", 1500.0, 22.3, 48.0, 30.0),
        ServiceGap("food", "searched", 1200.0, 24.6, 81.1, 30.0),
    )
    unknown = (ServiceGap("supplies", "failed", None, None, None, 30.0),)

    lines = service_gap_lines(dataclasses.replace(day, service_gaps=gaps))

    assert lines == [
        (
            "- **Longest without a shop:** 25.7 km, km 22.3–48.0 "
            "(a shop within 1.5 km of the route counts)."
        ),
        (
            "- **Longest without food:** 56.5 km, km 24.6–81.1 (a place to eat within 1.2 km "
            "of the route counts) — consider carrying food from before km 24.6."
        ),
    ]
    assert service_gap_lines(dataclasses.replace(day, service_gaps=unknown)) == [
        "- **Longest without a shop:** unknown: the search for shops failed."
    ]


def test_the_days_distance_names_where_the_track_has_no_height():
    """D-09: the climbing counts those stretches flat, and a day mostly without one has no profile."""

    def distance(flat_km):
        (day,) = content(written_plan()).days
        text = day_lines(
            dataclasses.replace(
                content(written_plan()), days=(dataclasses.replace(day, flat_km=flat_km),)
            )
        )
        return next(line for line in text if line.startswith("- **Distance:**"))

    assert distance(((20.0, 40.0),)) == (
        "- **Distance:** 64.7 km, 838 m of climbing; km 20.0–40.0 has no height in the track "
        "and is counted flat."
    )
    assert distance(((0.0, 1.5), (20.0, 40.0), (60.0, 64.7))) == (
        "- **Distance:** 64.7 km, 838 m of climbing; km 0.0–1.5, km 20.0–40.0 and "
        "km 60.0–64.7 have no height in the track and are counted flat."
    )
    assert distance(((0.0, 64.7),)).endswith("is counted flat, so the day has no height profile.")
    assert distance(()) == distance(None) == "- **Distance:** 64.7 km, 838 m of climbing."


def _inside(**held) -> InsideRow:
    row = {
        "name": "Zamek",
        "called": "Castle ruins",
        "research": "found",
        "hours": None,
        "access": None,
        "visit_minutes": None,
        "identity": None,
        "wikipedia_line": None,
        "source_ids": (),
    }
    return InsideRow(**{**row, **held})


def test_a_stops_places_are_a_list_under_it_and_its_own_silence_is_not_told():
    """Run 20261230T112847Z: the park said «nothing found» over the ruins research had read."""
    access = ClaimFinding(status="lead", source_ids=["s"], value="Ruins free; tower paid.")
    visit = ClaimFinding(status="lead", source_ids=["s"], value=90.0)
    park = ResearchedStop(
        1,
        written_plan().days[0].date,
        "Park",
        76.5,
        "lead",
        (),
        DoneFor(nothing_found=True, on_the_date=True, plans=[1]),
        arrival="14:42",
        minutes=40.0,
        places=(_inside(access=access, visit_minutes=visit),),
    )

    assert claim_lines([park]) == [
        "- 14:42 Park (km 76.5), 40 min: a lead, not verified for the day.",
        "  - Castle ruins (Zamek): Ruins free; tower paid; a visit takes 90 min *(not verified)*",
    ]
    town = dataclasses.replace(park, name="Sightseeing in Nowy Sącz", verdict=None, done_for=None)
    assert claim_lines([town])[0] == "- 14:42 Sightseeing in Nowy Sącz (km 76.5), 40 min:"


@pytest.mark.parametrize(
    ("held", "text"),
    [
        ({"research": "none"}, "not researched"),
        ({"research": "nothing_found"}, "researched, nothing found"),
        ({"wikipedia_line": "A castle."}, "A castle (Wikipedia); no access or hours found"),
        (
            {"identity": ClaimFinding(status="lead", source_ids=["s"], value="A gate")},
            "A gate; no access or hours found *(not verified)*",
        ),
        (
            {"hours": ClaimFinding(status="contradicted", source_ids=["s"])},
            "the sources disagree on its hours",
        ),
        (
            {"hours": ClaimFinding(status="confirmed", source_ids=["s"], value="09:00-18:00")},
            "09:00-18:00",
        ),
    ],
)
def test_a_place_inside_a_stop_says_what_is_known_and_what_is_not(held, text):
    stop = ResearchedStop(1, None, "Town", None, None, (), None, places=(_inside(**held),))

    assert claim_lines([stop]) == ["- Town:", f"  - Castle ruins (Zamek): {text}"]


def test_time_in_a_dense_area_tells_how_many_sights_it_holds_and_whose_the_choice_is():
    """D-83: how many, over what stretch; an area to one side of the track has no stretch."""
    area = DenseArea(ref="node/1", from_km=112.6, to_km=113.0, sights=7, offset_m=64.0)
    stop = ResearchedStop(
        1, None, "Sightseeing in Town", 113.0, None, (), None, minutes=60.0, dense_area=area
    )

    assert claim_lines([stop]) == [
        (
            "- Sightseeing in Town (km 113.0), 60 min: 7 named sights mapped close together, "
            "km 112.6–113.0; which of them you see is yours to choose there."
        ),
    ]
    beside = dataclasses.replace(
        stop,
        dense_area=area.model_copy(update={"to_km": 112.6}),
        places=(_inside(research="none"),),
    )
    assert claim_lines([beside]) == [
        (
            "- Sightseeing in Town (km 113.0), 60 min: 7 named sights mapped close together, "
            "km 112.6; those you picked:"
        ),
        "  - Castle ruins (Zamek): not researched",
    ]


def test_time_in_a_town_with_nothing_picked_lists_its_first_sights_as_the_maps():
    """D-83: never as the rider's picks."""
    area = DenseArea(ref="node/1", from_km=127.6, to_km=128.1, sights=9, offset_m=64.0)
    stop = ResearchedStop(
        2,
        None,
        "Sightseeing in Town",
        127.6,
        None,
        (),
        None,
        minutes=60.0,
        dense_area=area,
        places=(_inside(research="none"),),
        picked=False,
    )

    assert claim_lines([stop]) == [
        (
            "- Sightseeing in Town (km 127.6), 60 min: 9 named sights mapped close together, "
            "km 127.6–128.1; which of them you see is yours to choose there. The first on the map:"
        ),
        "  - Castle ruins (Zamek): not researched",
    ]
