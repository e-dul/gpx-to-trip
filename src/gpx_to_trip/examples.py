"""Worked examples of the drafts the agent writes, for ``schema --model <model> --example``.

An example is the shape a writer copies; the schema is for a field it does not
show. Without one, a run read each draft's schema in pieces, one filter script
a call, eight to eleven calls a run. Each example is built from the models, so
it cannot drift from what they accept, and a test holds every one to its
model. Every place is a placeholder -- an ``Example`` name, an id below 100 --
so nothing in one can be read as a place on a route.

The request record's example is :func:`request.example_record` and the worker
result's :func:`brief.example_result`, each beside the code that checks it.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

from gpx_to_trip.constants.runs import EXAMPLE_STOP_LINES
from gpx_to_trip.constants.stops import MANDATORY_STOPS
from gpx_to_trip.models.country_facts import CountryFacts
from gpx_to_trip.models.plan import DayJudgement, OvernightArea
from gpx_to_trip.models.report import ReportProse
from gpx_to_trip.models.request_change import RequestChange, SettledLine
from gpx_to_trip.models.request_record import RequestAmendment
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.stages import (
    AskedSplit,
    AskedSplits,
    BreakAdjustment,
    NamedNight,
    StageAdjustment,
    StageSelection,
    StopFit,
)
from gpx_to_trip.models.stop_candidates import LineReading, StopReading, StopReadings
from gpx_to_trip.models.stops import PlaceInside, candidate_id

__all__ = [
    "example_asked_splits",
    "example_country_facts",
    "example_day_judgement",
    "example_plan",
    "example_request_amendment",
    "example_request_change",
    "example_research_plan",
    "example_stage_adjustment",
    "example_stage_selection",
    "example_stop_fit",
    "example_stop_readings",
]


def example_stop_readings() -> dict[str, Any]:
    """One reading of each shape: a named place, a kilometre, a town with a kind of place.

    The castle has the rider's word for it, and the last town two places to see.

    Each line is named by its id, as save-request's ``stop_lines`` lists it;
    :data:`EXAMPLE_STOP_LINES` are the lines the ids are made from.
    """

    def line(text: str) -> str:
        return candidate_id(MANDATORY_STOPS, text)

    castle, break_, snack, town = EXAMPLE_STOP_LINES
    readings = StopReadings(
        readings=[
            LineReading(
                candidate_id=line(castle),
                name="Example Castle",
                category="attraction",
                kind="meal",
                minutes=60,
                called="The castle",
            ),
            LineReading(candidate_id=line(break_), at_km=30, kind="rest", minutes=15),
            LineReading(
                candidate_id=line(snack),
                settlement="Example Village",
                category="supplies",
                kind="food",
            ),
            LineReading(
                candidate_id=line(town),
                settlement="Example Town",
                at_km=64.7,
                kind="attraction",
                minutes=30,
                places=[
                    PlaceInside(ref="way/12", called="The old gate"),
                    PlaceInside(ref=None, called="The market square"),
                ],
            ),
        ]
    )
    return readings.model_dump(mode="json", exclude_defaults=True)


def example_asked_splits() -> dict[str, Any]:
    """Two splits the rider weighs: a night moved to a village they named, and a fourth day."""
    asked = AskedSplits(
        splits=[
            AskedSplit(day_count=3, nights=[NamedNight(night=1, place="Kroczyce")]),
            AskedSplit(
                day_count=4,
                nights=[
                    NamedNight(night=1, area_id="area-km44"),
                    NamedNight(night=3, area_id="area-km133"),
                ],
            ),
        ]
    )
    return asked.model_dump(mode="json")


def example_stage_selection() -> dict[str, Any]:
    """The variant chosen, why, and what each other variant gives up."""
    selection = StageSelection(
        variant_id="1d",
        reason="One 64.7 km day under the rider's 80 km, every stop the rider's own.",
        alternatives={
            "1d-area-based": "The same day; with every stop named there is no area to present."
        },
    )
    return selection.model_dump(mode="json", exclude_defaults=True)


def example_stage_adjustment() -> dict[str, Any]:
    """One of each action, named by ``break_id`` as the stage responses' rows give it."""
    adjustment = StageAdjustment(
        adjustments=[
            BreakAdjustment(
                break_id="d1-meal-2.00h",
                action="settle",
                osm_type="node",
                osm_id=21,
                minutes=40,
                reason="The rider asked to eat at the lake; the café is on the shore.",
            ),
            BreakAdjustment(
                break_id="d1-rest-1.00h",
                action="decline",
                osm_type="way",
                osm_id=22,
                reason="A car park by the main road, nowhere to sit.",
            ),
            BreakAdjustment(
                break_id="d1-rest-3.00h",
                action="move",
                at_km=52.5,
                reason="To the top of the climb, three riding minutes on.",
            ),
        ]
    )
    return adjustment.model_dump(mode="json", exclude_defaults=True)


def example_stop_fit() -> dict[str, Any]:
    """Three stops for a day the rider agreed 30 min of: two places, one kilometre."""
    fit = StopFit(
        day=1,
        agreed_minutes=30,
        stops=[
            {"place": "node/31", "minutes": 10, "name": "Example Castle"},
            {"place": "way/32", "minutes": 5},
            {"at_km": 63.4, "minutes": 10, "name": "the viewpoint above Example Village"},
        ],
    )
    return fit.model_dump(mode="json", exclude_defaults=True)


def example_research_plan() -> dict[str, Any]:
    """One day, one topic per worker, a rider's candidate beside a planner's look from the road."""
    plan = ResearchPlan(
        day=1,
        from_km=0,
        to_km=64.7,
        topics=[
            ResearchTopic(
                name="Historic places on the way",
                worker="research-sights",
                depth="deep",
                claims=["identity", "access", "hours", "visit_minutes"],
                candidates=[
                    ResearchCandidate(
                        osm_type="way",
                        osm_id=31,
                        selected_by="rider",
                        note="The rider's own 30-min stop: is it open on the ride date?",
                    ),
                    ResearchCandidate(
                        osm_type="node",
                        osm_id=32,
                        claims=["identity"],
                        note="A pass-by sight, 5 min at most.",
                    ),
                ],
            ),
            ResearchTopic(
                name="Food for the midday stop",
                worker="research-services",
                depth="shallow",
                claims=["identity", "hours"],
                candidates=[ResearchCandidate(osm_type="node", osm_id=33)],
            ),
        ],
    )
    return plan.model_dump(mode="json", exclude_defaults=True)


def example_day_judgement() -> dict[str, Any]:
    """A day's judgement: what no tool calculates, about the world and never the rider."""
    judgement = DayJudgement(
        date=dt.date(2026, 6, 6),
        assumptions=["The rider's 18 km/h average is taken to include the climbs."],
        uncertainties=["Whether the café at Example Lake is open on 6 June: no source says."],
        overnight=OvernightArea(
            area="Example Town",
            rationale="The day's end on the route, with places to stay mapped in town.",
        ),
        boundary_reason="The nearest places to stay to the preferred distance.",
        provisional=False,
    )
    # Every field, provisional's default included: a day's whole judgement.
    return judgement.model_dump(mode="json", exclude_none=True)


def example_report_prose() -> dict[str, Any]:
    """The agent's prose for a report: what no document holds, no figure retyped."""
    prose = ReportProse(
        plan_version=2,
        intro=(
            "A day from Example Town to Example Lake along the river, with the castle you "
            "asked for at mid-morning and lunch by the lake."
        ),
        decisions=[
            (
                "The castle comes before lunch, not after: its last entry is early on "
                "Saturdays, and the lake café opens late."
            ),
            "The climb after the castle is taken before the meal rather than on a full stomach.",
            "You kept the longer day over a second night.",
        ],
        judgement=(
            "One day, arriving at the lake rather than stopping where the distance ran out. "
            "The effort sits in the morning climb; the afternoon is flat. It answers what "
            "you asked: the castle, the lake and a meal there."
        ),
        left_out=["The ruined chapel above the town: a steep climb on gravel, for a short view."],
    )
    return prose.model_dump(mode="json", exclude_none=True)


def example_plan() -> dict[str, Any]:
    """The draft ``save-plan`` takes: the plan without the fields it fills from the run.

    Not a whole ``Plan``, which requires its request: the draft carries none,
    so a test validates it with the request ``save-plan`` would add.
    """
    return {
        "title": "Example Town to Example Lake, Saturday 6 June 2026",
        "assumptions": ["Time zone Europe/Warsaw: the route is in Poland, the rider named none."],
        "open_questions": [],
        "verification_tasks": [
            {"text": "Check the weather forecast for Saturday 6 June 2026."},
            {
                "day": 1,
                "stop": "Example Castle",
                "text": "Confirm its June hours on the operator's page.",
            },
        ],
    }


def example_request_amendment() -> dict[str, Any]:
    """A correction to the request record's example: a new stop line, a changed speed.

    A list field takes its whole new value, ``rider`` only the key that changes,
    and each changed value carries its words. A test applies it to
    :func:`request.example_record` with ``save-request --amend``'s rules.
    """
    amendment = RequestAmendment(
        request={
            "rider": {"avg_speed_kmh": 16},
            "mandatory_stops": [
                "lunch in Example Village, about 40 min",
                "20 min at Example Lake",
                "10 min at Example Castle, outside only",
            ],
        },
        quotes={
            "mandatory_stops": {
                "10 min at Example Castle, outside only": ["add the castle, 10 min outside"]
            }
        },
        stated={"rider.avg_speed_kmh": "I'm slower on hills, say 16 km/h"},
    )
    return amendment.model_dump(mode="json", exclude_defaults=True)


def example_request_change() -> dict[str, Any]:
    """The same correction taken to a new proposal: the new line read, a shop settled, day 1 ranked.

    Each line is named by its field and its words, as the amended request
    holds it. No selection: the choice made is repeated where it is the same.
    """
    change = RequestChange(
        amendment=RequestAmendment.model_validate(example_request_amendment()),
        readings=[
            StopReading(
                field=MANDATORY_STOPS,
                line="10 min at Example Castle, outside only",
                name="Example Castle",
                category="attraction",
                kind="attraction",
                minutes=10,
            )
        ],
        settled=[
            SettledLine(
                field=MANDATORY_STOPS,
                line="lunch in Example Village, about 40 min",
                place="node/33",
            )
        ],
        rank_days=[1],
    )
    return change.model_dump(mode="json", exclude_defaults=True)


def example_country_facts() -> dict[str, Any]:
    """A draft of local facts for ``save-local-facts``: one rule, one year's lists, one chain.

    Placeholder country and pages only (D-79): XX is no country, and every
    source quotes the page's own words, which the command requires.
    """
    page = {
        "url": "https://example.org/holidays-2026",
        "title": "Public holidays 2026 (Example Ministry)",
        "retrieved": "2026-12-02",
        "extracted_from": "20261202T090000Z-example",
    }
    facts = CountryFacts.model_validate(
        {
            "country": "XX",
            "rules": {
                "trading_ban": {
                    "covers": ["shop=supermarket", "shop=convenience"],
                    "days": ["sunday", "public_holiday"],
                    "exceptions": ["petrol stations"],
                    "source": {**page, "quote": "Shops are closed on Sundays and holidays."},
                }
            },
            "years": {
                "2026": {
                    "public_holidays": {
                        "dates": [
                            {
                                "date": "2026-11-11",
                                "name": "Example Day",
                                "source": {**page, "quote": "11 November - Example Day"},
                            }
                        ],
                        "complete": True,
                        "complete_source": {**page, "quote": "All public holidays in 2026:"},
                    }
                }
            },
            "chains": {
                "Example Mart": {
                    "facts": [
                        {
                            "statement": "most shops open on Sundays 10:00-18:00",
                            "source": {**page, "quote": "Our shops open on Sundays."},
                        }
                    ]
                }
            },
        }
    )
    return facts.model_dump(mode="json", exclude_none=True)
