"""`outline`: a model's schema by the document's own paths, for `schema --model` (D-92)."""

from __future__ import annotations

import pytest

from gpx_to_trip.models import MODELS
from gpx_to_trip.outline import outline


def _reached(schema: dict) -> set[str]:
    """Every property name the schema reaches through `$ref`, walked apart from `outline`."""
    defs = schema.get("$defs", {})
    names: set[str] = set()
    seen: set[str] = set()
    stack: list = [{k: v for k, v in schema.items() if k != "$defs"}]
    while stack:
        node = stack.pop()
        if isinstance(node, list):
            stack += node
            continue
        if not isinstance(node, dict):
            continue
        ref = node.get("$ref")
        if ref and ref not in seen:
            seen.add(ref)
            stack.append(defs[ref.rsplit("/", 1)[-1]])
        properties = node.get("properties")
        if isinstance(properties, dict):
            names |= set(properties)
            stack += list(properties.values())
        stack += [
            v
            for k, v in node.items()
            if k in ("items", "anyOf", "oneOf", "allOf", "additionalProperties")
        ]
    return names


def _paths(lines: list[str]) -> list[str]:
    return [line.split(":", 1)[0].split(" as ", 1)[0] for line in lines]


@pytest.mark.parametrize("model", sorted(MODELS))
def test_every_field_the_schema_reaches_has_a_line(model):
    schema = MODELS[model].model_json_schema()
    lines = outline(schema)
    assert {path.rsplit(".", 1)[-1] for path in _paths(lines)} >= _reached(schema)


@pytest.mark.parametrize("model", sorted(MODELS))
def test_a_path_has_one_line_unless_alternatives_share_it(model):
    lines = outline(MODELS[model].model_json_schema())
    heads = {path for line, path in zip(lines, _paths(lines), strict=True) if " as " in line}
    fields = [path for line, path in zip(lines, _paths(lines), strict=True) if " as " not in line]
    repeated = {path for path in fields if fields.count(path) > 1}
    assert all(any(path.startswith(f"{head}.") for head in heads) for path in repeated)


def test_a_class_is_listed_once_at_its_shallowest_path():
    lines = outline(MODELS["request-record"].model_json_schema())
    assert "request.limits: DailyLimits" in lines
    assert any(line.startswith("request.limits.max_distance_km: number|null") for line in lines)
    day = next(line for line in lines if line.startswith("request.day_terms.<key>.limits:"))
    assert day.endswith("(its fields at request.limits)")
    assert not any(line.startswith("request.day_terms.<key>.limits.") for line in lines)


def test_each_alternative_of_a_union_is_listed_under_its_class():
    lines = outline(MODELS["stop-readings"].model_json_schema())
    assert lines[0].startswith("readings: list[LineReading|DayEndLineReading]")
    assert any(line.startswith("readings.* as LineReading — ") for line in lines)
    assert any(line.startswith("readings.* as DayEndLineReading — ") for line in lines)
    assert (
        "readings.*.day: integer, required — The day the line ends: the night after it is in the place the line names."
        in lines
    )


def test_a_class_holding_itself_ends_at_its_own_line():
    schema = {
        "properties": {"root": {"$ref": "#/$defs/Node", "description": "The tree."}},
        "required": ["root"],
        "$defs": {
            "Node": {
                "type": "object",
                "properties": {
                    "label": {"type": "string"},
                    "children": {"type": "array", "items": {"$ref": "#/$defs/Node"}},
                },
            }
        },
    }
    assert outline(schema) == [
        "root: Node, required — The tree.",
        "root.label: string",
        "root.children: list[Node] (its fields at root)",
    ]


def test_a_description_keeps_its_first_sentence_whole():
    lines = outline(MODELS["request-record"].model_json_schema())
    country = next(line for line in lines if line.startswith("request.stretches.*.country:"))
    assert country.endswith(
        "e.g. 'PL': whose public holidays and trading rules its dates read (D-04)."
    )
    track = next(line for line in lines if line.startswith("request.track:"))
    assert "new-run --track" in track
