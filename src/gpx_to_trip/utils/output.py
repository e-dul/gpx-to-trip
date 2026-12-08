"""How the package writes JSON: one indent for every document and response.

Every run document, every response on stdout and the elevation profile go
through ``dumps``, so the indent is set in one place and a measurement of what
it costs a reader's context compares one setting with another rather than
three writers with each other. A call may pass its own indent where one
document is read by a person more than by a model.
"""

from __future__ import annotations

import json
from typing import Any

# None writes compact JSON; an integer indents by that many spaces. Compact
# because the main reader is a model, and indentation was about 40% of a
# recorded stage document (254 KB at 2, 148 KB compact). A person reads a
# file through `jq .` or an editor's formatter. Owner, 2026-11-14: one setting,
# changed here to measure the effect. Compact from 0.18.0: at 2, a response on
# stdout was about twice the size the event log recorded.
JSON_INDENT: int | None = None

_DEFAULT = object()


def dumps(data: Any, indent: int | None | object = _DEFAULT) -> str:
    """``data`` as JSON text, at ``JSON_INDENT`` unless the call names an indent.

    ``default=str`` renders dates and times; ``ensure_ascii=False`` keeps place
    names as they are written.
    """
    chosen = JSON_INDENT if indent is _DEFAULT else indent
    separators = (",", ":") if chosen is None else None
    return json.dumps(data, indent=chosen, ensure_ascii=False, default=str, separators=separators)
