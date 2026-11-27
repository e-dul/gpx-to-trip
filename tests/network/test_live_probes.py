"""The live probes, the standalone command: discovery live over each track with a probe file.

Run deliberately (`uv run pytest -m network tests/network`): it queries the
public Overpass endpoints with the cache off. A miss is the answer that would
have broken a re-record or a smoke run (testing § 13).
"""

from __future__ import annotations

import importlib.util
import sys

import pytest
from helpers.paths import REPO_ROOT

_spec = importlib.util.spec_from_file_location(
    "probes", REPO_ROOT / "scripts" / "testing" / "probes.py"
)
probes = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("probes", probes)
_spec.loader.exec_module(probes)

TRACKS = sorted(
    REPO_ROOT / "example" / f"{p.stem}.gpx"
    for p in (REPO_ROOT / "tests/fixtures/probes").glob("*.json")
)


@pytest.mark.network
@pytest.mark.parametrize("track", TRACKS, ids=lambda t: t.stem)
def test_a_live_pass_holds_every_probe(track, tmp_path):
    _, rows = probes.live(track, tmp_path)
    missed = [line for row, line in zip(rows, probes.report(rows), strict=True) if not row["held"]]
    assert not missed, missed
