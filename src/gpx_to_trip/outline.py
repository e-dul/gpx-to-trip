"""A model's schema as an outline by the document's own paths, for ``schema --model``.

A caller knows a document by its paths, from the example (``request.limits``),
and the JSON Schema names its parts by class (``$defs.DailyLimits``). Planners
asking for one field's shape guessed the class names and were refused, five
times in two runs, without reading the schema whole, which is 20 KB for the
request record and 48 KB for the plan (D-92). The outline is one line a field
the schema reaches: its path, its type with the class name of an object, and
the first sentence of its description. A list's items step in as ``*`` and a
map's values as ``<key>``, as ``--field`` names them.

A class is expanded once, at the shallowest path holding it (the first such
in document order), and every other field holding it says where its fields
are: a source or a day's limits, held in many places, is listed once, under
``request.limits`` rather than a day's terms, and a class that contains
itself ends there. Where a field holds
one of several classes, each is expanded under a line naming it.

It reads the JSON Schema rather than the model, so it describes exactly what
``schema`` publishes.
"""

from __future__ import annotations

import re
from typing import Any

__all__ = ["outline"]

# A sentence ends at a stop followed by a capital, so «e.g. 'PL'» and «D-74.»
# inside a sentence do not end it.
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
_UNIONS = ("anyOf", "oneOf")


def outline(schema: dict[str, Any]) -> list[str]:
    """One line a field of ``schema``: ``path: type[, required][ — first sentence]``."""
    defs = schema.get("$defs", {})
    lines: list[str] = []
    _walk(schema, defs, "", lines, _homes(schema, defs))
    return lines


def _homes(schema: dict[str, Any], defs: dict[str, Any]) -> dict[str, str]:
    """Each class's path in the outline: the shallowest holding it, breadth first."""
    homes: dict[str, str] = {}
    level: list[tuple[dict[str, Any], str]] = [(schema, "")]
    while level:
        following = []
        for node, prefix in level:
            for name, field in (node.get("properties") or {}).items():
                classes, step = _holds(field, defs)
                for cls in classes:
                    if cls not in homes:
                        homes[cls] = f"{prefix}{name}" + (f".{step.rstrip('.')}" if step else "")
                        following.append((defs[cls], f"{homes[cls]}."))
        level = following
    return homes


def _walk(
    node: dict[str, Any], defs: dict[str, Any], prefix: str, lines: list[str], homes: dict[str, str]
) -> None:
    """The lines of ``node``'s fields under ``prefix``; a class's fields only at its home."""
    required = set(node.get("required", ()))
    for name, field in (node.get("properties") or {}).items():
        path = f"{prefix}{name}"
        line = f"{path}: {_type(field, defs)}" + (", required" if name in required else "")
        about = _first_sentence(field.get("description") or "")
        lines.append(f"{line} — {about}" if about else line)
        classes, step = _holds(field, defs)
        here = path + (f".{step.rstrip('.')}" if step else "")
        for cls in classes:
            if len(classes) > 1:
                described = _first_sentence(defs[cls].get("description") or "")
                head = f"{here} as {cls}"
                lines.append(f"{head} — {described}" if described else head)
            if homes[cls] != here:
                lines[-1] += f" (its fields at {homes[cls]})"
                continue
            _walk(defs[cls], defs, f"{here}.", lines, homes)


def _holds(field: dict[str, Any], defs: dict[str, Any]) -> tuple[list[str], str]:
    """The classes with fields a field holds, and the step into them: none, ``*.`` or ``<key>.``."""
    for option in (field, *_options(field)):
        if option.get("type") == "array":
            return _classes(option.get("items", {}), defs), "*."
        values = option.get("additionalProperties")
        if option.get("type") == "object" and isinstance(values, dict):
            return _classes(values, defs), "<key>."
    return _classes(field, defs), ""


def _classes(node: dict[str, Any], defs: dict[str, Any]) -> list[str]:
    """The classes with fields ``node`` refers to, directly or as alternatives."""
    names = [_name(option) for option in (node, *_options(node)) if "$ref" in option]
    return [name for name in names if defs.get(name, {}).get("properties")]


def _options(node: dict[str, Any]) -> list[dict[str, Any]]:
    return [option for key in (*_UNIONS, "allOf") for option in node.get(key, ())]


def _name(node: dict[str, Any]) -> str:
    return node["$ref"].rsplit("/", 1)[-1]


def _type(node: dict[str, Any], defs: dict[str, Any]) -> str:
    """A node's type in a few words: a class by name, an enumeration by its values."""
    if "$ref" in node:
        name = _name(node)
        held = defs.get(name, {})
        return _enum(held["enum"]) if "enum" in held else name
    for key in _UNIONS:
        if key in node:
            return "|".join(dict.fromkeys(_type(option, defs) for option in node[key]))
    if "allOf" in node and len(node["allOf"]) == 1:
        return _type(node["allOf"][0], defs)
    if "enum" in node:
        return _enum(node["enum"])
    if "const" in node:
        return repr(node["const"])
    kind = node.get("type")
    if kind == "array":
        return f"list[{_type(node.get('items', {}), defs)}]"
    if kind == "object" and isinstance(node.get("additionalProperties"), dict):
        return f"map[{_type(node['additionalProperties'], defs)}]"
    if kind == "string" and "format" in node:
        return f"string({node['format']})"
    return kind or "any"


def _enum(values: list[Any]) -> str:
    return "one of " + ", ".join(map(str, values))


def _first_sentence(text: str) -> str:
    return _SENTENCE_END.split(" ".join(text.split()), maxsplit=1)[0]
