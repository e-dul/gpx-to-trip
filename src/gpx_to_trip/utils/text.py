"""Text as the package compares it: shared by every module that matches words.

What lives here is what more than one module needs and none of them owns.
One rule for every name the package compares or derives from: ``fold`` for a
comparison -- a rider's spelling against a mapped name (D-55), a query's words
against a place's, two research claims -- with ``holds_any`` a query's
several names, and ``slug`` for an identifier made
from a name -- a candidate id, a run id, a worker's file name. A second rule
anywhere is a match that works for one spelling and fails for another.

Two list helpers sit beside them: ``join_numbers`` writes numbers into a
sentence, and ``extend_distinct`` keeps a list of ids free of new repeats.

Nothing here reads a file, a run or the network.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Sequence

__all__ = ["extend_distinct", "fold", "holds_any", "join_numbers", "slug"]

# The letters NFKD leaves whole, so stripping combining marks alone would drop
# them: *Łódź* would fold to *odz* and never equal a rider's *Lodz* (D-55).
# Applied after `casefold`, so only the lower-case forms are needed.
_UNDECOMPOSED = str.maketrans(
    {"ł": "l", "ø": "o", "đ": "d", "ß": "ss", "æ": "ae", "œ": "oe", "þ": "th", "ı": "i"}
)


def fold(text: str) -> str:
    """``text`` as a name is compared: case, diacritics and spacing folded away."""
    folded = unicodedata.normalize("NFKD", text.casefold().translate(_UNDECOMPOSED))
    stripped = "".join(c for c in folded if not unicodedata.combining(c))
    return " ".join(stripped.split())


def holds_any(words: Sequence[str]) -> Callable[[str | None], bool]:
    """A test of a name: whether it holds the folded words of any of ``words``.

    A query's ``--name``, given once or several times: a place matches any.
    With no words every name passes, a nameless one too.
    """
    wanted = [fold(word) for word in words if word]
    if not wanted:
        return lambda _name: True
    return lambda name: any(word in fold(name or "") for word in wanted)


def slug(text: str, fallback: str) -> str:
    """``text`` as an identifier: folded, then every run of anything but a-z and 0-9 a hyphen.

    ``fallback`` where nothing is left, so an identifier is never empty.
    *Pałac Kornów* is ``palac-kornow``, where an ASCII encoding alone dropped
    the *ł* and made ``paac-kornow``.
    """
    return re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-") or fallback


def join_numbers(numbers: list[int]) -> str:
    return ", ".join(str(number) for number in sorted(numbers))


def extend_distinct(first: Sequence[str], more: Sequence[str]) -> list[str]:
    """``first``, then each of ``more`` not already there, in order.

    What ``first`` already repeats stays: an empty ``first`` gives ``more``
    without a repeat.
    """
    found = list(first)
    found.extend(entry for entry in more if entry not in found)
    return found
