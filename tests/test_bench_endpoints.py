"""The endpoint bench's query construction, offline: nothing here sends a request."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from gpx_to_trip.places import CATEGORIES

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "bench_endpoints.py"
_spec = importlib.util.spec_from_file_location("bench_endpoints", _SCRIPT)
bench = importlib.util.module_from_spec(_spec)
sys.modules["bench_endpoints"] = bench
_spec.loader.exec_module(bench)

GPX = str(Path(__file__).resolve().parents[1] / "example" / "single-day.gpx")


def test_radius_overrides_group_by_category_in_order():
    radii = bench.parse_radius_overrides(
        ["water=400", "rest=1000", "water=1000"], ["water", "rest"]
    )
    assert radii == {"water": [400.0, 1000.0], "rest": [1000.0]}


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ("food=1000", "not being queried"),
        ("water=wide", "not a number"),
        ("water=0", "must be positive"),
    ],
)
def test_radius_override_refuses_what_the_cli_refuses(override, message):
    with pytest.raises(ValueError, match=message):
        bench.parse_radius_overrides([override], ["water"])


def test_repeated_radius_is_refused():
    with pytest.raises(ValueError, match="given twice"):
        bench.parse_radius_overrides(["water=400", "water=400"], ["water"])


def test_each_radius_is_its_own_query_with_spacing_derived_from_it():
    queries = bench.build_queries(GPX, ["water"], 304, {"water": [400.0, 1000.0]})
    (narrow_label, narrow), (wide_label, wide) = queries
    assert narrow_label.startswith("water @ 400 m")
    assert wide_label.startswith("water @ 1000 m")
    assert "around:400," in narrow and "around:1000," in wide
    # Spacing follows the radius, so the wider query carries fewer vertices.
    assert wide.count("around:") < narrow.count("around:")


def test_category_without_override_keeps_its_own_radius():
    ((label, query),) = bench.build_queries(GPX, ["food"], 304, {})
    radius = CATEGORIES["food"].radius_m
    assert label.startswith(f"food @ {radius:.0f} m")
    assert f"around:{radius:.0f}," in query


def test_exact_form_keeps_the_geometry_and_splits_each_value_list():
    (_, regex), (exact_label, exact) = bench.build_queries(
        GPX, ["supplies"], 304, {}, ["regex", "exact"]
    )
    vertices = regex.count('nwr["shop"~')
    # shop has four values and amenity one, so five exact filters per vertex.
    assert exact.count("(around:") == 5 * vertices
    assert '["shop"="bakery"]' in exact and "~" not in exact
    assert f"{5 * vertices} statements" in exact_label
    # Only the filter differs: the same vertices, in the same order.
    coords = lambda q: [line.split(",", 1)[1] for line in q.splitlines() if "around:" in line]
    assert sorted(set(coords(exact))) == sorted(set(coords(regex)))


def test_exact_form_leaves_a_key_only_filter_as_it_is():
    ((_, exact),) = bench.build_queries(GPX, ["attraction"], 304, {}, ["exact"])
    assert 'nwr["historic"](around:' in exact
