"""scripts/testing/sweep.py: the relations it counts, and the accepted one held on the package.

The sweep's report on two versions is the script's; here the relations are
checked against cases built by hand, and the accepted relation is run on the
package this suite imports, where it fails the suite when broken.
"""

from __future__ import annotations

import importlib.util
import sys

import pytest
from helpers.paths import REPO_ROOT

_spec = importlib.util.spec_from_file_location(
    "sweep", REPO_ROOT / "scripts" / "testing" / "sweep.py"
)
sweep = importlib.util.module_from_spec(_spec)
sys.modules["sweep"] = sweep
_spec.loader.exec_module(sweep)


def _case(km, minutes, stop, off, warnings=()):
    return {"km": km, "minutes": minutes, "stop": stop, "off": off, "warnings": list(warnings)}


def test_each_relation_names_the_cases_that_break_it():
    shape = {
        "base": {"off": 60.0, "stop": None, "warnings": []},
        "cases": [
            _case(15.0, 0.0, 0.0, 60.0),  # nothing broken
            _case(15.0, 1.0, 5.0, 60.0),  # the stated 1 became 5
            # less, warned, and less than the 1 minute gave
            _case(15.0, 5.0, 5.0, 45.0, ["stop_time_below_effort_floor"]),
            _case(15.0, 10.0, 10.0, 40.0),  # less, unwarned, and less than 5 min gave
        ],
    }
    assert sweep.broken(shape) == [
        set(),
        {"stated"},
        {"adding", "longer"},
        {"adding", "warned", "longer"},
    ]


def test_less_time_off_within_the_tolerance_is_not_a_hidden_shortfall():
    """D-14a: a 10-min stop taking in a 15-min rest leaves the breaks 5 min short, unsaid."""
    shape = {
        "base": {"off": 75.0, "stop": None, "warnings": [], "told_past_min": 5.0},
        "cases": [_case(20.0, 10.0, 10.0, 70.0), _case(21.0, 5.0, 5.0, 65.0)],
    }
    assert sweep.broken(shape) == [{"adding"}, {"adding", "warned"}]


def test_a_warning_the_base_day_already_draws_counts_as_warned():
    """Under the 5-minute rhythm the base day warns, so that relation sees nothing there."""
    warned = ["stop_time_below_effort_floor"]
    shape = {
        "base": {"off": 40.0, "stop": None, "warnings": warned},
        "cases": [_case(15.0, 0.0, 0.0, 35.0, warned)],
    }
    assert sweep.broken(shape) == [{"adding"}]


@pytest.fixture(scope="module")
def swept():
    return {"package": sweep.outcomes()}


def test_the_sweep_covers_every_shape_position_and_length(swept):
    shapes = swept["package"]
    assert list(shapes) == list(sweep.SHAPES)
    assert all(len(s["cases"]) == 158 * 7 for s in shapes.values())


def test_a_longer_stop_never_gives_less_time_off(swept):
    """The accepted relation (owner, 2026-11-23), on every case of every shape."""
    result = sweep.report(swept)
    assert result["accepted"] == ["longer"]
    assert not sweep.accepted_broken(result, "package")


def test_a_rider_stop_of_one_minute_under_a_five_minute_rhythm_gives_no_less_than_none():
    """The relation's first failing input, kept as a named case: 0.26.0 gave 36 against 40."""
    from gpx_to_trip.models.request import TripRequest
    from gpx_to_trip.pacing import trip_pacing
    from gpx_to_trip.stops.plan import derive_stop_plan
    from gpx_to_trip.types.route import Leg
    from gpx_to_trip.types.stops import StopAddition

    legs = [Leg(from_km=float(k), to_km=float(k + 1), ascent_m=0.0) for k in range(80)]
    request = TripRequest.model_validate(sweep._request(sweep.SHAPES["5-min rhythm"]))
    pacing = trip_pacing(request, buffer_minutes=None)

    def off(minutes: float) -> float:
        stop = StopAddition(
            name="stop", minutes=minutes, placed_by="rider", at_km=15.0, minutes_origin="rider"
        )
        plan = derive_stop_plan(legs, pacing, [stop])
        return sum(s["minutes"] for s in plan.stops) + sum(a.minutes for a in plan.additions)

    assert off(1.0) >= off(0.0)


# --- the spacing case -------------------------------------------------------------


def _spaced(rule_stops, folded, gap, rest_gap):
    return {
        "km": 15.0,
        "minutes": 1.0,
        "stop": 1.0,
        "off": 60.0,
        "warnings": [],
        "rule_stops": rule_stops,
        "folded": folded,
        "gap": gap,
        "rest_gap": rest_gap,
    }


def test_the_spacing_relations_name_a_fold_a_reset_and_a_gap_past_the_window():
    shape = {
        "base": _spaced(3, False, 20.0, 20.0),
        "window_km": 5.0,
        "cases": [
            _spaced(3, False, 20.0, 20.0),  # nothing moved
            _spaced(2, True, 20.5, 20.5),  # a fold, the rest half a km on
            _spaced(2, False, 25.0, 40.0),  # the reset alone, no rest for 40 km
        ],
    }
    assert sweep.broken_spacing(shape) == [
        set(),
        {"removed", "gap", "rest_gap"},
        {"removed", "reset", "gap", "rest_gap", "rest_gap_window"},
    ]


def test_the_spacing_case_reports_its_figures_and_accepts_no_relation(swept):
    result = sweep.report(swept, "spacing")
    assert result["accepted"] == []
    assert not sweep.accepted_broken(result, "package")
    figures = result["figures"]["default"]["package"]
    assert set(figures) >= {"removes_at_0_min", "removes_at_1_30_min", "of_them_by_the_reset_alone"}
    assert figures["window_km"] == 5.0


def test_the_merge_figures_count_what_a_stop_adds_against_its_minutes():
    shape = {
        "base": {"off": 60.0, "stop": None, "warnings": []},
        "cases": [
            _case(15.0, 10.0, 10.0, 70.0),  # adds its 10
            _case(15.0, 10.0, 10.0, 55.0),  # takes in a 15-min break: 15 given up
            _case(15.0, 5.0, 5.0, 50.0),  # 15 given up again
        ],
    }
    assert sweep.figures_merge(shape, []) == {
        "adds_its_minutes": 1,
        "adds_less": 2,
        "adds_more": 0,
        "minutes_given_up": {"15": 2},
    }


def test_on_the_package_no_stop_adds_more_than_its_minutes(swept):
    figures = sweep.report(swept, "merge")["figures"]
    assert all(row["package"]["adds_more"] == 0 for row in figures.values())
