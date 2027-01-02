"""The prefetch's geosearch for a linkless sight (D-80): the search, judged by the name rule.

A named place with no ``wikipedia`` or ``wikidata`` tag is looked up by its
coordinate, which is all that is sent (D-19). The articles near it are
judged by ``name_match`` (``name_rule``): one is the place's only where its title shares a
word of the place's name and is neither a parish nor a settlement.

Part of the prefetch (``prefetch.fetch`` calls it and fetches the summary of the
article accepted); kept apart because it has its own constants. Its pace and retry are ``prefetch.pace``'s: one at a time,
the search service refusing when busy (cirrussearch-too-busy-error) one call in
five in the 2026-12-04 sweep. The HTTP call is the caller's ``Transport``.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
from collections.abc import Callable
from datetime import datetime

from gpx_to_trip.constants.network import REFUSED_STATUSES
from gpx_to_trip.constants.stops import DEFAULT_PICKS
from gpx_to_trip.models.prefetch import Geosearch, GeosearchArticle, GeosearchAttempt
from gpx_to_trip.models.ranking import RankedPlace
from gpx_to_trip.name_rule import name_match, picks_reach
from gpx_to_trip.prefetch.pace import Held, Pace, asked_wait, retry_wait

__all__ = [
    "Transport",
    "geosearch_reach",
    "geosearch_url",
    "hits_in",
    "linkless",
    "name_match",
    "search",
    "verdicts",
]

# A linkless sight's geosearch (D-80): the radius and the articles asked for,
# as the 2026-12-04 sweep measured them.
_GEOSEARCH_RADIUS_M = 300
# The sights' first ranks geosearched where a ranking names no quota.
_DEFAULT_GEOSEARCH_REACH = DEFAULT_PICKS
_GEOSEARCH_RESULTS = 5

Transport = Callable[[str, float], tuple[int, str, str]]


def geosearch_url(lang: str, lat: float, lon: float) -> str:
    """The Wikipedia geosearch at a coordinate: only the coordinate is sent (D-19, D-80)."""
    query = urllib.parse.urlencode(
        {
            "action": "query",
            "list": "geosearch",
            "gscoord": f"{lat}|{lon}",
            "gsradius": _GEOSEARCH_RADIUS_M,
            "gslimit": _GEOSEARCH_RESULTS,
            "format": "json",
        }
    )
    return f"https://{lang}.wikipedia.org/w/api.php?{query}"


def linkless(place: RankedPlace) -> bool:
    """A place with no ``wikipedia`` or ``wikidata`` tag: no reference to its article."""
    return not (place.tags.get("wikipedia") or place.tags.get("wikidata"))


def geosearch_reach(quota: int | None) -> int:
    """How many of the sights' first ranks are geosearched: the topic's quota."""
    return picks_reach(quota)


def search(
    url: str,
    transport: Transport,
    pace: Pace,
    timeout_s: float,
    clock: Callable[[], datetime],
    kept: Callable[[], tuple[list[dict], str] | None] = lambda: None,
    keep: Callable[[list[dict], str], None] = lambda hits, body: None,
) -> tuple[list[GeosearchAttempt], list[dict] | None, str | None]:
    """A geosearch request, retried once if refused: its attempts, hits and last body.

    The wait before the retry is the server's ``Retry-After`` up to the
    ceiling, five seconds without one (``prefetch.pace.retry_wait``); a server
    asking more is not tried again. The hits are None where no attempt was
    answered. ``kept`` is asked once it is the search's turn and ``keep`` told
    before the turn ends, so two commands that want one answer send one request.
    """
    attempts: list[GeosearchAttempt] = []
    body: str | None = None
    for attempt in range(2):
        started = time.perf_counter()
        status: int | None = None
        code: str | None = None
        error: str | None = None
        retry_after: str | None = None
        hits: list[dict] | None = None
        held = False
        try:
            with pace.request(url, geosearch=True):
                found = kept()
                if found is not None:
                    return attempts, *found
                try:
                    status, _, body = transport(url, timeout_s)
                    if status >= 400:
                        raise LookupError(f"HTTP {status}")
                    document = json.loads(body)
                    if "error" in document:
                        code = str(document["error"].get("code") or "error")
                        raise LookupError(str(document["error"].get("info") or code))
                    hits = list(document["query"]["geosearch"])
                    keep(hits, body)
                except urllib.error.HTTPError as exc:
                    status, error = exc.code, f"HTTPError: {exc}"
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                except (urllib.error.URLError, OSError, ValueError, LookupError, KeyError) as exc:
                    error = f"{type(exc).__name__}: {exc}"
        except Held as exc:
            held, error = True, str(exc)
        # The search service's own busy error holds the searches alone.
        if status in REFUSED_STATUSES:
            pace.hold(url, asked_wait(retry_after))
        wait = None if hits is not None or attempt or held else retry_wait(retry_after)
        attempts.append(
            GeosearchAttempt(
                at=clock(),
                status=status,
                error_code=code,
                error=error,
                elapsed_s=round(time.perf_counter() - started, 3),
                retry_after=retry_after,
                waited_s=wait,
                over_ceiling=hits is None and not attempt and not held and wait is None,
            )
        )
        if hits is not None:
            return attempts, hits, body
        if wait is None:
            break
        pace.backoff(url, wait, geosearch=True)
    return attempts, None, body


def hits_in(body: str) -> list[dict] | None:
    """The articles of an answer kept earlier, or None where it cannot be read."""
    try:
        return list(json.loads(body)["query"]["geosearch"])
    except (ValueError, KeyError, TypeError):
        return None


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
        radius_m=_GEOSEARCH_RADIUS_M,
        lang=lang,
        url=url,
        attempts=attempts,
        articles=articles,
        outcome=outcome,  # type: ignore[arg-type]
        title=accepted,
    )
