"""The dev page's HTML pieces: a table, a code span, a value and a stretch as shown, each escaped."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from html import escape
from typing import Any


def table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    if not rows:
        return '<p class="note">None.</p>\n'
    head = "".join(f"<th>{escape(h)}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{_cell(c)}</td>" for c in row) + "</tr>\n" for row in rows
    )
    return f"<table>\n<tr>{head}</tr>\n{body}</table>\n"


class Html(str):
    """A table cell already written as HTML, its text escaped by its maker."""


def _cell(text: str) -> str:
    return text if isinstance(text, Html) else escape(text).replace("\n", "<br>")


def code(path: str) -> str:
    return f"<code>{escape(path)}</code>"


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(", ", ": "))


def value_text(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.1f}"
    return str(value)


def km_span(from_km: Any, to_km: Any) -> str:
    if from_km is None or to_km is None:
        return "—"
    return f"km {float(from_km):.1f}–{float(to_km):.1f}"


def gap_text(gap: Mapping[str, Any] | None) -> str:
    if not gap:
        return "—"
    return (
        f"{km_span(gap.get('from_km'), gap.get('to_km'))} ({value_text(gap.get('length_km'))} km)"
    )
