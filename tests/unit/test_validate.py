"""Tests for the combined plan validation."""

from __future__ import annotations

from helpers.validate_helpers import (
    _checks,
    _day,
    _plan,
)

from gpx_to_trip.models import (
    Source,
)
from gpx_to_trip.validate import validate_plan


def test_a_sound_plan_passes():
    plan = _plan([_day()], sources=[Source(id="s1", title="Regional tourism board")])
    report = validate_plan(plan)
    assert report.status in ("pass", "warn")
    assert _checks(report)["explicit_start_times"] == "pass"
    assert _checks(report)["hard_limits_respected"] == "pass"
    assert not report.failed
