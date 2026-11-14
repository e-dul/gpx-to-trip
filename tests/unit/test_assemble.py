"""A plan's day from a stage variant's day (slice 7e tasks 10 and 11)."""

from __future__ import annotations

from gpx_to_trip.models import DayJudgement, OvernightArea

# --- a judgement over a variant's day (slice 7e task 10) ---------------------------


def test_a_judgement_over_a_variant_day_adds_and_never_clears_what_the_variant_said():
    from gpx_to_trip.assemble import judge_variant_day
    from gpx_to_trip.models import DayPlan

    day = DayPlan(
        day=1,
        start_km=0.0,
        end_km=52.0,
        distance_km=52.0,
        overnight=OvernightArea(area="km 51-52", at_km=52.0),
        uncertainties=["mandatory_stops line 'Bardo' is unresolved."],
        provisional=True,
        schedule={"buffer_h": 0.75},
    )
    judgement = DayJudgement(
        overnight=OvernightArea(area="Bardo area", at_km=52.0),
        boundary_reason="The climbing in km 40-52 pays for a short day.",
        uncertainties=["Whether the bridge at km 30 is open."],
        provisional=False,
    )

    judged = judge_variant_day(day, judgement)

    assert judged.overnight.area == "Bardo area"
    assert judged.boundary_reason.startswith("The climbing")
    assert judged.uncertainties == [*day.uncertainties, "Whether the bridge at km 30 is open."]
    assert judged.provisional is True  # the unresolved line still stands
    assert (judged.distance_km, judged.schedule) == (52.0, {"buffer_h": 0.75})
    assert judge_variant_day(day, None) is day
