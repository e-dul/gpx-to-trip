"""A place the rider names and the pass lacks: what is asked, and which answer is it (D-123).

Pure: names and a service's parsed answer in, queries and places out. The
command sends (`cli.look_up`) and `steps.places` writes.

A name matches whole: the same words, in any order, case and accents aside. A
name that only holds every word asked is offered, never taken: «Komin w
Okienniku Wielkim» is a cave in the rock a rider calls Okiennik Wielki.

Only a name's letters and digits reach a query, so no character of it can mean
anything in one.
"""

from __future__ import annotations

import re
import urllib.parse
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import replace
from typing import Any

from gpx_to_trip.constants.network import DEFAULT_QUERY_TIMEOUT_S
from gpx_to_trip.constants.places import (
    CATEGORIES,
    LABEL_CATEGORIES,
    LOOKUP_AROUND_M,
    LOOKUP_REACH_M,
    SETTLEMENT_RANKS,
)
from gpx_to_trip.resolve.match import place_names
from gpx_to_trip.survey import place_from_element
from gpx_to_trip.types.places import CategoryResult, Place
from gpx_to_trip.utils.geo import BoundingBox, Point, TrackIndex, haversine_m
from gpx_to_trip.utils.text import fold

__all__ = [
    "around_query",
    "article_language",
    "article_places",
    "geosearch_url",
    "holds_words",
    "linked_to",
    "map_places",
    "name_query",
    "named_in",
    "search_url",
    "whole_name",
    "with_looked_up",
    "with_nearby_names",
]

# The articles a search by name returns, and a search near a point.
_SEARCH_RESULTS = 5
_NEAR_RESULTS = 50
# The other names near an article a worker is given.
_NEARBY_NAMES = 5
# A word shorter than this is a preposition or an initial: it narrows no search.
_MIN_WORD_CHARS = 3
# What carries a name and is nowhere to stop: a town, an area's outline, a route, a bus stop.
_NOT_A_STOP: dict[str, frozenset[str] | None] = {
    "place": frozenset({*SETTLEMENT_RANKS, "suburb", "quarter", "neighbourhood"}),
    "boundary": None,
    "route": None,
    "public_transport": None,
    "highway": frozenset({"bus_stop"}),
}


def _words(name: str) -> list[str]:
    return re.findall(r"[^\W_]+", fold(name))


def whole_name(asked: str, name: str) -> bool:
    """Whether ``name`` is the name asked: the same words in any order, case and accents aside."""
    words = sorted(_words(asked))
    return bool(words) and words == sorted(_words(name))


def _telling(asked: str) -> list[str]:
    """The words a search is narrowed by: all but the short ones, or all where each is short."""
    words = _words(asked)
    return [w for w in words if len(w) >= _MIN_WORD_CHARS] or words


def holds_words(asked: str, name: str) -> bool:
    """Whether ``name`` holds every telling word of the name asked, an inflected one included."""
    held, words = fold(name), _telling(asked)
    return bool(words) and all(word in held for word in words)


def _bare(title: str) -> str:
    """An article's title without its disambiguation: «Okiennik (Okiennik Wielki)» is Okiennik."""
    return re.sub(r"\s*\([^)]*\)\s*$", "", title)


def named_in(asked: str, places: Iterable[Place]) -> list[Place]:
    """The places of a pass the name asked is a name of, a settlement's label aside."""
    return [
        place
        for place in places
        if place.category not in LABEL_CATEGORIES
        and any(whole_name(asked, name) for _, name in place_names(place))
    ]


def article_language(places: Iterable[Place]) -> str:
    """The language most of the pass's ``wikipedia`` tags use, else ``en``."""
    counts: dict[str, int] = {}
    for place in places:
        code, separator, _ = place.tags.get("wikipedia", "").partition(":")
        if separator:
            counts[code] = counts.get(code, 0) + 1
    return max(counts, key=lambda code: counts[code]) if counts else "en"


def search_url(lang: str, asked: str) -> str:
    """Wikipedia's search by name, each article with its coordinate and Wikidata id."""
    return f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": " ".join(re.findall(r"[^\W_]+", asked)),
            "gsrlimit": _SEARCH_RESULTS,
            "prop": "coordinates|pageprops",
            "ppprop": "wikibase_item",
            "format": "json",
        }
    )


def geosearch_url(lang: str, point: Point) -> str:
    """The articles around a point of the track: only the coordinate is sent."""
    return f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {
            "action": "query",
            "list": "geosearch",
            "gscoord": f"{point.lat}|{point.lon}",
            "gsradius": round(LOOKUP_REACH_M),
            "gslimit": _NEAR_RESULTS,
            "format": "json",
        }
    )


def article_places(document: Mapping[str, Any], lang: str, index: TrackIndex) -> list[Place]:
    """The articles of either search as places, in its order: those with a coordinate near the track."""
    answer = document.get("query") or {}
    pages = sorted((answer.get("pages") or {}).values(), key=lambda page: page.get("index", 0))
    found = []
    for page in [*pages, *(answer.get("geosearch") or [])]:
        at = (page.get("coordinates") or [page])[0]
        if "lat" not in at or "lon" not in at or not page.get("pageid"):
            continue
        position = index.project(Point(lat=at["lat"], lon=at["lon"]))
        if position.offset_m > LOOKUP_REACH_M:
            continue
        item = (page.get("pageprops") or {}).get("wikibase_item")
        found.append(
            Place(
                osm_type="wikipedia",
                osm_id=int(page["pageid"]),
                category="attraction",
                name=_bare(page["title"]),
                lat=at["lat"],
                lon=at["lon"],
                at_km=position.at_km,
                offset_m=position.offset_m,
                tags={
                    "wikipedia": f"{lang}:{page['title']}",
                    **({"wikidata": item} if item else {}),
                },
            )
        )
    return found


def _pattern(word: str) -> str:
    """``word`` as an expression matching it with or without accents, in either case."""
    return "".join(
        f"[{letter}{_ACCENTED[letter]}]" if letter in _ACCENTED else letter for letter in word
    )


def _accented() -> dict[str, str]:
    """Each letter's accented forms, both cases, among the Latin letters: what ``fold`` undoes.

    The server's own case rule covers the plain letters alone.
    """
    found: dict[str, str] = {}
    for letter in map(chr, range(0x00C0, 0x0180)):
        plain = fold(letter)
        if len(plain) == 1 and plain.isalpha() and plain != letter:
            found[plain] = found.get(plain, "") + letter
    return found


_ACCENTED = _accented()


def name_query(asked: str, boxes: Sequence[BoundingBox]) -> str:
    """Everything whose name holds the words asked, inside ``boxes``: a pattern, so slow (D-51)."""
    narrowed = "".join(f'["name"~"{_pattern(word)}",i]' for word in _telling(asked))
    statements = "\n".join(
        f"  nwr{narrowed}({b.min_lat:.6f},{b.min_lon:.6f},{b.max_lat:.6f},{b.max_lon:.6f});"
        for b in boxes
    )
    return _query(statements)


def around_query(article: Place) -> str:
    """What the map names near an article, and the object that links it."""
    at = f"(around:{LOOKUP_AROUND_M:.0f},{article.lat},{article.lon})"
    item = article.tags.get("wikidata")
    statements = [f'  nwr{at}["name"];', *([f'  nwr{at}["wikidata"="{item}"];'] if item else [])]
    return _query("\n".join(statements))


def _query(statements: str) -> str:
    return f"[out:json][timeout:{DEFAULT_QUERY_TIMEOUT_S}];\n(\n{statements}\n);\nout center tags;"


def _category(tags: Mapping[str, str]) -> str:
    """The first category a map object's tags are in, ``attraction`` for one in none."""
    for name, category in CATEGORIES.items():
        if name not in LABEL_CATEGORIES and any(
            key in tags and (values is None or tags[key] in values) for key, values in category.tags
        ):
            return name
    return "attraction"


def map_places(document: Mapping[str, Any], index: TrackIndex) -> list[Place]:
    """The named objects of an Overpass answer a rider could stop at, near the track, each once."""
    found: dict[tuple[str, int], Place] = {}
    for element in document["elements"]:
        tags = element.get("tags") or {}
        if not tags.get("name") or any(
            key in tags and (values is None or tags[key] in values)
            for key, values in _NOT_A_STOP.items()
        ):
            continue
        category = _category(tags)
        place = place_from_element(element, category, CATEGORIES[category].tags, index)
        if place is not None and place.offset_m <= LOOKUP_REACH_M:
            found.setdefault(place.osm_key, place)
    return list(found.values())


def linked_to(article: Place, places: Iterable[Place]) -> Place | None:
    """The map object that links ``article``, the nearest of several; None where none does."""
    linked = [
        place
        for place in places
        if any(
            article.tags.get(key) and place.tags.get(key) == article.tags[key]
            for key in ("wikipedia", "wikidata")
        )
    ]
    return min(linked, key=lambda place: (_apart(article, place), place.osm_key), default=None)


def _apart(a: Place, b: Place) -> float:
    return haversine_m(Point(a.lat, a.lon), Point(b.lat, b.lon))


def with_nearby_names(article: Place, places: Iterable[Place]) -> Place:
    """``article`` with the other names the map has beside it, nearest first, as a worker's lead.

    Which of them is the place under another name is not for a distance to say:
    the nearest named sight was the article's own in 102 of 125 recorded cases.
    """
    near = sorted(
        (p for p in places if _apart(article, p) <= LOOKUP_AROUND_M),
        key=lambda place: (_apart(article, place), place.osm_key),
    )
    names = list(dict.fromkeys(p.name for p in near if p.name and p.name != article.name))
    if not names:
        return article
    return replace(article, contact={"near_on_map": "; ".join(names[:_NEARBY_NAMES])})


def with_looked_up(
    results: Sequence[CategoryResult], looked_up: Collection[Place]
) -> list[CategoryResult]:
    """A pass's categories with the places looked up by name in theirs, whatever a search found.

    The rider asked for each, so none is set aside as a minor kind. In a
    category that failed or was not searched it is kept beside it: one place is
    no answer for the category, and a stop can still be matched to it.
    """
    wanted = {place.key: place for place in looked_up}
    out = []
    for result in results:
        own = {key: place for key, place in wanted.items() if place.category == result.name}
        if not own:
            out.append(result)
            continue
        aside = [place for place in result.set_aside if place.key not in own]
        if result.places is None:
            out.append(replace(result, set_aside=[*aside, *own.values()]))
            continue
        kept = [place for place in result.places if place.key not in own]
        places = sorted([*kept, *own.values()], key=lambda place: (place.at_km, place.osm_id))
        out.append(replace(result, places=places, set_aside=aside))
    return out
