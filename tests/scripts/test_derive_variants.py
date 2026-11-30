"""scripts/testing/derive_variants.py: each edit along its one axis, and the fixtures it wrote.

The scenarios that replay the variants are tests/scenarios/'s.
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import sys

from helpers.paths import REPO_ROOT

from gpx_to_trip.gpx_io import load_track

_spec = importlib.util.spec_from_file_location(
    "derive_variants", REPO_ROOT / "scripts" / "testing" / "derive_variants.py"
)
derive_variants = importlib.util.module_from_spec(_spec)
sys.modules["derive_variants"] = derive_variants
_spec.loader.exec_module(derive_variants)

TEXT = derive_variants.TRACK.read_text(encoding="utf-8")


def _load(tmp_path, text):
    path = tmp_path / "t.gpx"
    path.write_text(text, encoding="utf-8")
    return load_track(path).points


def test_elevation_is_removed_only_between_the_kilometres_named(tmp_path):
    whole = _load(tmp_path, TEXT)
    part = _load(tmp_path, derive_variants.without_elevation(TEXT, 20.0, 40.0))
    kms = [km for _, km in derive_variants._points(TEXT)]

    assert [(p.lat, p.lon) for p in part] == [(p.lat, p.lon) for p in whole]
    for point, km in zip(part, kms, strict=True):
        assert (point.ele is None) == (20.0 <= km <= 40.0)
    assert all(p.ele is None for p in _load(tmp_path, derive_variants.without_elevation(TEXT)))


def test_a_sparse_track_keeps_its_ends_and_a_point_every_800_m_along_the_original():
    points = derive_variants._points(derive_variants.sparse(TEXT, 800.0))
    original = derive_variants._points(TEXT)

    assert points[0][0].group(0) == original[0][0].group(0)
    assert points[-1][0].group(0) == original[-1][0].group(0)
    # Matched in order: the track holds duplicate points, so text alone is no key.
    kept, rest = [], iter(original)
    for match, _ in points:
        kept.append(next(km for m, km in rest if m.group(0) == match.group(0)))
    gaps = [b - a for a, b in itertools.pairwise(kept)]
    assert all(gap >= 0.8 for gap in gaps[:-1])
    assert len(points) < len(original) / 20


def test_an_authored_answer_holds_what_is_in_reach_of_a_vertex_and_nothing_else():
    query = (
        'nwr["amenity"="cafe"](around:500,50.0,16.0);\nnwr["amenity"="cafe"](around:500,50.1,16.0);'
    )
    near = {"type": "node", "id": 1, "lat": 50.003, "lon": 16.0}  # about 330 m
    far = {"type": "node", "id": 2, "lat": 50.05, "lon": 16.0}  # about 5.5 km from both
    way = {"type": "way", "id": 3, "center": {"lat": 50.1, "lon": 16.002}}  # about 140 m
    recorded = {
        (('["amenity"="cafe"]',), 500.0): {("node", 1): near, ("node", 2): far, ("way", 3): way}
    }
    assert derive_variants.authored_answer(query, recorded) == [near, way]


def test_the_committed_variants_are_what_the_script_derives():
    """A fixture edited by hand, or a variant of another track, is seen here."""
    for path, text in derive_variants.derived().items():
        assert path.is_file(), path
        assert path.read_text(encoding="utf-8") == text, path


def test_the_moved_readings_name_the_same_spots_on_the_sparse_track():
    moved = json.loads(
        (
            derive_variants.SCENARIOS / "route-1-sparse-points" / "inputs" / "readings.json"
        ).read_text(encoding="utf-8")
    )["readings"]
    original = json.loads(derive_variants.READINGS.read_text(encoding="utf-8"))["readings"]
    assert [r["candidate_id"] for r in moved] == [r["candidate_id"] for r in original]
    for before, after in zip(original, moved, strict=True):
        if before.get("at_km") is None:
            assert after.get("at_km") is None
        else:
            # The sparse track is shorter, so a kilometre never moves on.
            assert after["at_km"] <= before["at_km"]
