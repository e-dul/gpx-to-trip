"""The prefetch's geosearch for a linkless sight (D-80): the search, and the name rule.

A named place with no ``wikipedia`` or ``wikidata`` tag is looked up by its
coordinate, which is all that is sent (D-19). The articles near it are
judged by ``name_match``: one is the place's only where its title shares a
word of the place's name and is neither a parish nor a settlement.

Part of the prefetch (``prefetch`` calls it and fetches the summary of the
article accepted); kept apart because it has its own constants, its own retry
and a rule tested on its own. The HTTP call is the caller's ``Transport``.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
from collections.abc import Callable
from datetime import datetime

from .models.prefetch import Geosearch, GeosearchArticle, GeosearchAttempt
from .models.ranking import RankedPlace

__all__ = [
    "DEFAULT_GEOSEARCH_REACH",
    "GEOSEARCH_RADIUS_M",
    "Transport",
    "geosearch_reach",
    "geosearch_url",
    "linkless",
    "name_match",
    "retry_wait",
    "search",
    "verdicts",
]

# A linkless sight's geosearch (D-80): the radius and the articles asked for,
# as the 2026-12-04 sweep measured them.
GEOSEARCH_RADIUS_M = 300
# The sights' first ranks geosearched where a ranking names no quota: the
# default budget's sights quota.
DEFAULT_GEOSEARCH_REACH = 12
GEOSEARCH_RESULTS = 5
# Before the one retry of a refused geosearch, and the most a server's
# Retry-After is waited (``retry_wait``): the search service refuses when busy
# (cirrussearch-too-busy-error), and the sweep's calls 4 s apart were still
# refused one in five times.
GEOSEARCH_RETRY_S = 5.0

Transport = Callable[[str, float], tuple[int, str, str]]


def geosearch_url(lang: str, lat: float, lon: float) -> str:
    """The Wikipedia geosearch at a coordinate: only the coordinate is sent (D-19, D-80)."""
    query = urllib.parse.urlencode(
        {
            "action": "query",
            "list": "geosearch",
            "gscoord": f"{lat}|{lon}",
            "gsradius": GEOSEARCH_RADIUS_M,
            "gslimit": GEOSEARCH_RESULTS,
            "format": "json",
        }
    )
    return f"https://{lang}.wikipedia.org/w/api.php?{query}"


def linkless(place: RankedPlace) -> bool:
    """A place with no ``wikipedia`` or ``wikidata`` tag: no reference to its article."""
    return not (place.tags.get("wikipedia") or place.tags.get("wikidata"))


def geosearch_reach(quota: int | None) -> int:
    """How many of the sights' first ranks are geosearched: the topic's quota."""
    return quota if quota is not None else DEFAULT_GEOSEARCH_REACH


# --- The name rule: which geosearched article is the place's (D-80) ---------------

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


def search(
    url: str,
    transport: Transport,
    pause: Callable[[float], None],
    timeout_s: float,
    clock: Callable[[], datetime],
) -> tuple[list[GeosearchAttempt], list[dict] | None, str | None]:
    """A geosearch request, retried once if refused: its attempts, hits and last body.

    The hits are None where every attempt was refused.
    """
    attempts: list[GeosearchAttempt] = []
    body: str | None = None
    wait = GEOSEARCH_RETRY_S
    for attempt in range(2):
        if attempt:
            pause(wait)
        started = time.perf_counter()
        status: int | None = None
        code: str | None = None
        error: str | None = None
        hits: list[dict] | None = None
        try:
            status, _, body = transport(url, timeout_s)
            if status >= 400:
                raise LookupError(f"HTTP {status}")
            document = json.loads(body)
            if "error" in document:
                code = str(document["error"].get("code") or "error")
                raise LookupError(str(document["error"].get("info") or code))
            hits = list(document["query"]["geosearch"])
        except urllib.error.HTTPError as exc:
            status, error = exc.code, f"HTTPError: {exc}"
            wait = retry_wait(exc.headers.get("Retry-After") if exc.headers else None)
        except (urllib.error.URLError, OSError, ValueError, LookupError, KeyError) as exc:
            error = f"{type(exc).__name__}: {exc}"
        attempts.append(
            GeosearchAttempt(
                at=clock(),
                status=status,
                error_code=code,
                error=error,
                elapsed_s=round(time.perf_counter() - started, 3),
            )
        )
        if hits is not None:
            return attempts, hits, body
    return attempts, None, body


def retry_wait(retry_after: str | None) -> float:
    """The pause before a geosearch's retry: the server's ``Retry-After``, at most 5 s.

    Honoured only to wait less: a longer ask, an HTTP date or none waits
    ``GEOSEARCH_RETRY_S``, so a refusal never holds research back longer
    (D-80).
    """
    try:
        seconds = float(retry_after) if retry_after is not None else GEOSEARCH_RETRY_S
    except ValueError:
        return GEOSEARCH_RETRY_S
    return min(max(seconds, 0.0), GEOSEARCH_RETRY_S)


def verdicts(
    place: RankedPlace,
    url: str,
    lang: str,
    attempts: list[GeosearchAttempt],
    hits: list[dict] | None,
) -> Geosearch:
    """The name rule over a geosearch's articles, nearest first, and the outcome."""
    articles: list[GeosearchArticle] = []
    accepted: str | None = None
    for hit in sorted(hits or [], key=lambda h: float(h.get("dist", 0))):
        title = str(hit.get("title", ""))
        reason = "nearer_accepted" if accepted else name_match(place.name or "", title)
        articles.append(
            GeosearchArticle(
                title=title,
                dist_m=round(float(hit.get("dist", 0)), 1),
                accepted=reason is None,
                reason=reason,  # type: ignore[arg-type]
            )
        )
        if reason is None:
            accepted = title
    if hits is None:
        outcome = "failed"
    elif accepted:
        outcome = "accepted"
    else:
        outcome = "no_match" if hits else "empty"
    return Geosearch(
        candidate_ref=place.ref,
        name=place.name or place.ref,
        lat=place.lat,
        lon=place.lon,
        radius_m=GEOSEARCH_RADIUS_M,
        lang=lang,
        url=url,
        attempts=attempts,
        articles=articles,
        outcome=outcome,  # type: ignore[arg-type]
        title=accepted,
    )
