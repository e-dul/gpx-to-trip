"""A string literal that its context says is a vocabulary's value is one of that vocabulary's.

No static type checker runs, and ``Issue`` is a dataclass: ``severity="eror"``
is refused by nothing, and neither is ``row["severity"] == "eror"``, which is
merely never true. So the source is read for the places where the context names
the vocabulary -- a keyword, a dict entry, one side of a comparison with the
attribute or key -- and each literal there is checked against it.

A context is listed only where its name means one vocabulary across the
package. ``status`` is check outcomes, a source's and a run's; ``field`` names
several models' fields: neither can be.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator

import pytest
from helpers.paths import REPO_ROOT

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.types.result import SEVERITIES

PACKAGE = REPO_ROOT / "src" / "gpx_to_trip"

CONTEXTS = {"severity": frozenset(SEVERITIES), "category": frozenset(CATEGORIES)}


def _strings(node: ast.expr) -> Iterator[ast.Constant]:
    """The string literals ``node`` can stand for: itself, a choice's, a collection's."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node
    elif isinstance(node, ast.IfExp):
        yield from _strings(node.body)
        yield from _strings(node.orelse)
    elif isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        for element in node.elts:
            yield from _strings(element)


def _key(node: ast.expr) -> str | None:
    """The name ``node`` reads a value by: ``x.name``, ``x["name"]``, ``x.get("name")``."""
    match node:
        case ast.Attribute(attr=name):
            return name
        case ast.Subscript(slice=ast.Constant(value=str(name))):
            return name
        case ast.Call(func=ast.Attribute(attr="get"), args=[ast.Constant(value=str(name)), *_]):
            return name
    return None


def _in_context(source: str) -> Iterator[tuple[str, str, int]]:
    """Every (context, literal, line) of ``source``."""
    for node in ast.walk(ast.parse(source)):
        pairs: list[tuple[str | None, ast.expr]] = []
        match node:
            case ast.keyword(arg=name, value=value):
                pairs.append((name, value))
            case ast.Dict(keys=keys, values=values):
                for key, value in zip(keys, values, strict=True):
                    if isinstance(key, ast.Constant) and isinstance(key.value, str):
                        pairs.append((key.value, value))
            case ast.Compare(left=left, comparators=[right]):
                pairs.append((_key(left), right))
                pairs.append((_key(right), left))
        for name, value in pairs:
            if name in CONTEXTS:
                for literal in _strings(value):
                    yield name, literal.value, literal.lineno


def _outside(source: str) -> list[tuple[str, str, int]]:
    return [found for found in _in_context(source) if found[1] not in CONTEXTS[found[0]]]


def test_every_literal_is_in_the_vocabulary_its_context_names():
    wrong = []
    read = dict.fromkeys(CONTEXTS, 0)
    for path in sorted(PACKAGE.rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        for context, _, _ in _in_context(source):
            read[context] += 1
        wrong += [
            f"{path.relative_to(REPO_ROOT)}:{line}: {context} {value!r}"
            for context, value, line in _outside(source)
        ]
    assert not wrong, "not a value of the vocabulary the context names:\n" + "\n".join(wrong)
    # A reader that stopped matching would pass on nothing.
    assert read["severity"] > 150 and read["category"] > 10, read


@pytest.mark.parametrize(
    "source",
    [
        'Issue(severity="{}")',
        'Issue(severity="error" if hard else "{}")',
        'issue.severity == "{}"',
        '"{}" != issue.severity',
        'row["severity"] in ("error", "{}")',
        'row.get("severity") == "{}"',
        'row = {{"severity": "{}"}}',
    ],
)
def test_a_misspelled_severity_is_found(source):
    assert _outside(source.format("eror")) == [("severity", "eror", 1)]
    assert _outside(source.format("warning")) == []


@pytest.mark.parametrize(
    "source",
    [
        'find(category="{}")',
        'place.category == "{}"',
        'place["category"] not in {{"food", "{}"}}',
        'place.get("category") == "{}"',
        'query = {{"category": "{}"}}',
    ],
)
def test_a_misspelled_category_is_found(source):
    assert _outside(source.format("fod")) == [("category", "fod", 1)]
    assert _outside(source.format("water")) == []
