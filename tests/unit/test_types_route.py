"""The route records: what a stretch refuses, and what a run of them adds up to."""

from __future__ import annotations

import pytest

from gpx_to_trip.types.route import Leg, ServiceStretch, Span, ViewBin


def _bin(from_km: float, ascent_m: float) -> ViewBin:
    return ViewBin(from_km, from_km + 1.0, ascent_m, {}, 3.0, None)


def test_leg_rejects_a_backwards_span():
    with pytest.raises(ValueError, match="cannot end before"):
        Leg(from_km=10.0, to_km=5.0, ascent_m=0.0)


def test_a_span_adds_up_its_bins_and_gives_them_back_as_legs():
    span = Span((_bin(0.0, 20.0), _bin(1.0, 5.0)))

    assert (span.from_km, span.to_km, span.distance_km, span.ascent_m) == (0.0, 2.0, 2.0, 25.0)
    assert span.legs() == [Leg(0.0, 1.0, 20.0), Leg(1.0, 2.0, 5.0)]


def test_a_stretch_writes_what_was_never_counted_apart_from_a_count():
    stretch = ServiceStretch(1.0, 3.5, False, {"water": 0}, ("food",))

    assert stretch.to_dict() == {
        "from_km": 1.0,
        "to_km": 3.5,
        "length_km": 2.5,
        "served": False,
        "counts": {"water": 0},
        "unknown": ["food"],
    }
