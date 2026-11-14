"""One JSON indent for every writer (slice 7e task 21, owner 2026-11-14)."""

from __future__ import annotations

import json

from gpx_to_trip import output
from gpx_to_trip.runs import create_run


def test_the_default_is_the_one_constant_and_a_call_may_name_its_own():
    data = {"name": "Świdnica", "at_km": [62.0, 64.7]}

    assert output.dumps(data) == output.dumps(data, indent=output.JSON_INDENT)
    assert output.dumps(data, indent=2) == json.dumps(data, indent=2, ensure_ascii=False)
    assert output.dumps(data, indent=None) == '{"name":"Świdnica","at_km":[62.0,64.7]}'


def test_a_run_document_is_written_at_the_constant(tmp_path, monkeypatch):
    """Changing the constant changes every document, which is what makes it measurable."""
    run = create_run("indent", runs_dir=tmp_path)

    monkeypatch.setattr(output, "JSON_INDENT", None)
    compact = run.write_json("plans/a.json", {"a": [1, 2]}).read_text(encoding="utf-8")
    monkeypatch.setattr(output, "JSON_INDENT", 1)
    indented = run.write_json("plans/b.json", {"a": [1, 2]}).read_text(encoding="utf-8")

    assert compact == '{"a":[1,2]}\n'
    assert indented == '{\n "a": [\n  1,\n  2\n ]\n}\n'
