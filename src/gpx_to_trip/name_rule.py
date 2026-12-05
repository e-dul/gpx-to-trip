"""The name rule (D-80): whether a title names the place a name names.

Read by the prefetch, to accept a geosearched article as a linkless sight's,
and by the ranking, so a sight's alternative is never the pick itself mapped
as a second object (D-78). Pure: words in, a verdict out.
"""

from __future__ import annotations

import re

__all__ = ["DEFAULT_PICKS", "name_match", "picks_reach"]

# The sights' first ranks research takes where a ranking names no quota: the
# default budget's sights quota.
DEFAULT_PICKS = 12


def picks_reach(quota: int | None) -> int:
    """How many of the sights' first ranks are picks: the topic's quota."""
    return quota if quota is not None else DEFAULT_PICKS


# Words that say what kind of place it is, not which one: two palaces share
# "pałac" and nothing else. Polish, the language the routes so far are in, and
# the English a name or an article sometimes carries. Forms of one kind map to
# one key, and a palace and a castle are one kind: "Pałac Pieszyce" is the
# article *Zamek w Pieszycach*.
_KINDS = {
    **dict.fromkeys(
        ("pałac", "pałacu", "zamek", "zamku", "dwór", "dworu", "dworek", "dworku", "willa",
         "palace", "castle", "manor"),
        "residence",
    ),
    **dict.fromkeys(
        ("kościół", "kościoła", "kaplica", "kaplicy", "kapliczka", "cerkiew", "bazylika",
         "klasztor", "church", "chapel"),
        "church",
    ),
    **dict.fromkeys(("wieża", "wieży", "wieżą", "baszta", "tower"), "tower"),
    **dict.fromkeys(("fort", "fortu", "twierdza", "twierdzy", "schron"), "fort"),
    **dict.fromkeys(("ruiny", "ruina", "ruins"), "ruins"),
    **dict.fromkeys(("muzeum", "lapidarium", "museum"), "museum"),
    **dict.fromkeys(("punkt", "widokowy", "widokowa", "widokową", "platforma"), "viewpoint"),
    **dict.fromkeys(("przełęcz", "góra", "góry", "wzgórze", "szczyt"), "relief"),
    **dict.fromkeys(("park", "parku"), "park"),
    **dict.fromkeys(("cmentarz", "cmentarzysko"), "cemetery"),
    **{
        word: word
        for word in (
            "zespół", "zespołu", "brama", "jezioro", "staw", "pomnik", "grodzisko", "kopiec",
            "krzyż", "figura", "młyn", "most", "pawilon", "rotunda", "folwark",
        )
    },
}  # fmt: skip
# Words that qualify a name and identify nothing.
_QUALIFIERS = frozenset(
    {
        "stary", "stara", "stare", "nowy", "nowa", "nowe", "wielki", "wielka", "mały",
        "mała", "górny", "górna", "dolny", "dolna", "pw", "św", "im", "oraz",
        "the", "of", "and",
    }
)  # fmt: skip
# The words that start a name's place phrase: "Pałac w Suchej Wielkiej".
_PLACE_PREPOSITIONS = frozenset({"w", "we", "na", "nad", "pod", "przy", "koło", "in", "at"})
# A disambiguation that makes an article a settlement's: "Skarszyn (gmina)".
_SETTLEMENT = re.compile(
    r"\((gmina|gromada|wieś|osada|miasto|powiat|województwo|sołectwo|przysiółek|"
    r"część|dzielnica|village|town)\b",
    re.IGNORECASE,
)
# A stem is a common beginning this long at least, and the shorter word less
# its last three letters: "Pieszyce" is "Pieszycach", "Nowizna" "Nowiźnie".
_MIN_STEM = 4


def _words(text: str) -> tuple[list[str], list[str]]:
    """A name's words before its place phrase, and the place phrase's, lower case.

    A title's disambiguation in brackets is not its name and is dropped.
    """
    words = re.findall(r"[^\W\d_]+", re.sub(r"\([^)]*\)", " ", text).casefold())
    for index, word in enumerate(words):
        if word in _PLACE_PREPOSITIONS:
            return words[:index], words[index + 1 :]
    return words, []


def _which(words: list[str]) -> list[str]:
    """The words that say which place: no kind, no qualifier, three letters or more."""
    return [w for w in words if len(w) >= 3 and w not in _KINDS and w not in _QUALIFIERS]


def _same(a: str, b: str) -> bool:
    common = 0
    for x, y in zip(a, b, strict=False):
        if x != y:
            break
        common += 1
    return common >= max(_MIN_STEM, min(len(a), len(b)) - 3)


def _shares(words: list[str], others: list[str]) -> bool:
    return any(_same(w, o) for w in words for o in others)


def name_match(name: str, title: str) -> str | None:
    """Whether ``title`` is the article of a place named ``name``: None if it is, else why not.

    The rule of D-80: the title shares a word of the name, words of a kind
    ("pałac", "zamek") and qualifiers ("stara", "pw") not counting, words
    matched by stem. Where both say which place they are ("Kościół Pokoju" and
    "Kościół św. Antoniego"), those words must meet: a shared town is not
    enough. Where one says only where it is ("Pałac w Suchej Wielkiej",
    "Zamek w Pieszycach"), a shared word of either and a shared kind are.
    A parish's article and a settlement's -- disambiguated as a gmina or a
    village, or one word bare -- are never a sight's ("Grodzisko Szarzyna" is
    not the village *Szarzyna*). Returns ``no_shared_word``, ``parish`` or
    ``settlement``.
    """
    title_core, title_where = _words(title)
    if title_core[:1] == ["parafia"]:
        return "parish"
    if _SETTLEMENT.search(title) or (len(title_core) == 1 and not title_where and "(" not in title):
        return "settlement"
    core, where = _words(name)
    which, title_which = _which(core), _which(title_core)
    if which and title_which:
        return None if _shares(which, title_which) else "no_shared_word"
    kinds = {_KINDS[w] for w in core if w in _KINDS}
    title_kinds = {_KINDS[w] for w in title_core if w in _KINDS}
    if kinds & title_kinds and _shares(which + _which(where), title_which + _which(title_where)):
        return None
    return "no_shared_word"
