"""The subcommand that looks up a place the rider named and the pass lacks (`look-up-place`, D-123)."""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.support import contact_issues, pace_issues, progress, shared_pace_of
from gpx_to_trip.constants.network import DEFAULT_ENDPOINT, FETCH_TIMEOUT_S, MIN_INTERVAL_S
from gpx_to_trip.constants.places import DEFAULT_SEGMENT_KM, LOOKUP_REACH_M
from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS
from gpx_to_trip.lookup import (
    around_query,
    article_language,
    article_places,
    geosearch_url,
    holds_words,
    linked_to,
    map_places,
    name_query,
    named_in,
    search_url,
    whole_name,
    with_nearby_names,
)
from gpx_to_trip.overpass import Hold, OverpassError, fetch_cached
from gpx_to_trip.place_rules import minor_kind
from gpx_to_trip.prefetch.fetch import FetchRefused, http_get, paced_get
from gpx_to_trip.prefetch.pace import Held, Pace
from gpx_to_trip.recorded import from_environment
from gpx_to_trip.response_cache import FileCache
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.places import NewestPass, add_looked_up, newest_pass
from gpx_to_trip.survey import kind_tags
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.utils.geo import TrackIndex, track_segments

__all__ = ["add_subcommands"]

_COMMAND = "look-up-place"


class _Asking:
    """One call's requests, each kept in the run as evidence; a failed one answers None."""

    def __init__(self, run: Run, endpoint: str):
        self.run = run
        self.endpoint = endpoint
        self.asked: list[dict[str, Any]] = []
        self.evidence: list[str] = []
        self.retrieved_at = datetime.now(UTC)
        self._replay = from_environment()
        self._pace = Pace(
            sleep=self._replay.sleep if self._replay else time.sleep,
            interval_s=MIN_INTERVAL_S,
            concurrent=False,
            shared=None if self._replay else shared_pace_of(run),
        )
        self._hold = Hold()

    @property
    def failed(self) -> list[dict[str, Any]]:
        return [entry for entry in self.asked if entry["error"]]

    def _done(self, service: str, what: str, started: float, error: str | None) -> None:
        entry = {"service": service, "asked": what, "error": error}
        self.asked.append(entry)
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 1)
        try:
            self.run.append_event("place_lookup", **entry, duration_ms=elapsed_ms)
        except OSError:
            pass  # The answer is in hand; the call's own record reports a log it cannot write.

    def _keep(self, service: str, query: str, body: str) -> None:
        kept = self.run.write_document(
            "raw",
            text=body,
            directory="places",
            discriminator=f"lookup-{service}",
            parameters={"query": query},
        )
        self.evidence.append(kept.relative)

    @property
    def pace_alone(self) -> str | None:
        """Why the searches could not share the other commands' pace, or None."""
        return self._pace.alone

    def articles(self, url: str, what: str, *, geosearch: bool = False) -> dict[str, Any] | None:
        """Wikipedia's answer to one search."""
        progress(f"Wikipedia: {what}")
        started = time.perf_counter()
        transport = self._replay.prefetch if self._replay else http_get
        try:
            status, _, body = paced_get(
                url, transport, FETCH_TIMEOUT_S, self._pace, [], geosearch=geosearch
            )
            if status >= 400:
                raise LookupError(f"HTTP {status}")
            document = json.loads(body)
            if "error" in document:
                raise LookupError(str(document["error"].get("code") or "error"))
        except (OSError, ValueError, LookupError, FetchRefused, Held) as exc:
            self._done("wikipedia", what, started, str(exc))
            return None
        self.retrieved_at = self._replay.clock() if self._replay else datetime.now(UTC)
        self._keep("wikipedia", url, body)
        self._done("wikipedia", what, started, None)
        return document

    def map(self, query: str, what: str) -> dict[str, Any] | None:
        """Overpass's answer to one query, from the cache beside the runs where it holds it."""
        progress(f"OpenStreetMap: {what}")
        started = time.perf_counter()
        replay = self._replay
        replayed = (
            {
                "transport": replay.overpass,
                "status": replay.status,
                "sleep": replay.sleep,
                "clock": replay.clock,
            }
            if replay
            else {"cache": FileCache(self.run.path.parent / ".cache" / "overpass")}
        )
        try:
            answer = fetch_cached(self.endpoint, query, hold=self._hold, **replayed)
        except OverpassError as exc:
            self._done("openstreetmap", what, started, str(exc))
            return None
        self.retrieved_at = answer.retrieved_at
        self._keep("openstreetmap", query, answer.body)
        self._done("openstreetmap", what, started, None)
        return answer.parsed


@dataclass
class _Found:
    """What a lookup settled: one place, or the options one is chosen from."""

    place: Place | None = None
    held: bool = False
    # The held ones the pass set aside as a minor kind, by reference (D-84).
    aside: frozenset[str] = frozenset()
    options: list[Place] = field(default_factory=list)
    retrieved_at: datetime | None = None


def _add_look_up_place(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        _COMMAND,
        "Look up a place the rider named that the pass lacks, and add it to the run's places.",
        reads="the newest pass and the track it searched, an earlier lookup with --ref",
        writes=(
            "places/lookup-<NNN>.json and its answers, raw-lookup-*; with a place found, the next "
            "pass: places/places-<NNN>.json, sources-<NNN>.json, route-bins-<NNN>.json"
        ),
        decisions="D-19, D-123",
    )
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument(
        "--name",
        help=(
            "The place's name alone, spelled as it is known, never the rider's sentence, a "
            "private address or a person. It is sent to Wikipedia, and to OpenStreetMap where "
            "no article has it."
        ),
    )
    what.add_argument(
        "--ref",
        help="One of the options an earlier lookup listed, as it named it: the one that is meant.",
    )
    parser.add_argument(
        "--at-km",
        type=float,
        default=None,
        help=(
            "With --name, where the rider said it is: with nothing found by the name, the "
            "articles around this kilometre are listed."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_look_up_place)


def _handle_look_up_place(args: argparse.Namespace) -> Result:
    if args.ref and args.at_km is not None:
        raise Refusal("invalid_arguments", "--at-km goes with --name, not with --ref.")
    if args.name is not None and not any(c.isalnum() for c in args.name):
        raise Refusal("invalid_arguments", "--name holds no letter or digit to look up.")
    run = open_run(args.run)
    newest = newest_pass(run)
    index = TrackIndex(newest.points)
    length_km = index.distances_m[-1] / 1000.0
    if args.at_km is not None and not 0 <= args.at_km <= length_km:
        raise Refusal("invalid_arguments", f"--at-km is outside the track, 0 to {length_km:.1f}.")
    asking = _Asking(run, newest.parameters.get("endpoint") or DEFAULT_ENDPOINT)
    if args.ref:
        found = _chosen(run, args.ref, newest, asking, index)
    else:
        found = _by_name(args.name, args.at_km, newest, asking, index)
    return _answer(run, args, newest, asking, found)


def _by_name(
    name: str, at_km: float | None, newest: NewestPass, asking: _Asking, index: TrackIndex
) -> _Found:
    """The pass, then an article of the name, then the map's names, then what is around ``at_km``."""
    held = named_in(name, newest.discovered.named)
    if held:
        return _held(held, newest)
    lang = article_language(newest.discovered.named)
    answer = asking.articles(search_url(lang, name), "the name")
    articles = article_places(answer, lang, index) if answer else []
    exact = [a for a in articles if whole_name(name, a.name or "")]
    if len(exact) == 1:
        return _article(exact[0], newest, asking, index)
    if exact:
        return _Found(options=exact)

    segments = track_segments(newest.points, index.distances_m, LOOKUP_REACH_M, DEFAULT_SEGMENT_KM)
    mapped = asking.map(name_query(name, [s.box for s in segments]), "the name along the route")
    objects = map_places(mapped, index) if mapped else []
    exact = named_in(name, objects)
    if len(exact) == 1:
        return _Found(place=exact[0], retrieved_at=asking.retrieved_at)
    partly = [p for p in [*articles, *objects] if holds_words(name, p.name or "")]
    options = exact or partly
    if not options and at_km is not None:
        point = min(
            zip(index.distances_m, newest.points, strict=True),
            key=lambda entry: abs(entry[0] - at_km * 1000.0),
        )[1]
        near = asking.articles(
            geosearch_url(lang, point), f"articles near km {at_km:g}", geosearch=True
        )
        options = article_places(near, lang, index) if near else []
    return _Found(options=options)


def _held(places: list[Place], newest: NewestPass) -> _Found:
    """Places the pass holds, those it set aside told apart: research cannot take one (D-84)."""
    aside = {place.place_ref for place in newest.discovered.set_aside}
    return _Found(
        held=True,
        options=places,
        aside=frozenset(p.place_ref for p in places if p.place_ref in aside),
    )


def _article(article: Place, newest: NewestPass, asking: _Asking, index: TrackIndex) -> _Found:
    """An article's place: the object that links it, in the pass or near it on the map, else itself."""
    linked = linked_to(article, newest.discovered.named)
    if linked is not None:
        return _held([linked], newest)
    # The article was read before the map is asked, and is what its place rests on.
    read_at = asking.retrieved_at
    answer = asking.map(around_query(article), "what the map has beside the article")
    beside = map_places(answer, index) if answer else []
    linked = linked_to(article, beside)
    if linked is not None:
        return _Found(place=linked, retrieved_at=asking.retrieved_at)
    return _Found(place=with_nearby_names(article, beside), retrieved_at=read_at)


def _chosen(run: Run, ref: str, newest: NewestPass, asking: _Asking, index: TrackIndex) -> _Found:
    """An option of an earlier lookup, taken from what it kept."""
    for row in reversed(run.documents("lookup")):
        kept = json.loads((run.path / str(row["path"])).read_text(encoding="utf-8"))
        for entry in kept["options"]:
            place = Place.from_dict(entry)
            if place.place_ref != ref:
                continue
            asking.evidence.append(str(row["path"]))
            asking.retrieved_at = datetime.fromisoformat(kept["retrieved_at"])
            if place.osm_type == "wikipedia":
                return _article(place, newest, asking, index)
            return _Found(place=place, retrieved_at=asking.retrieved_at)
    raise Refusal(
        "lookup_option_unknown",
        f"No lookup of this run lists {ref}. Look the name up with --name first.",
    )


def _row(place: Place, aside: Collection[str] = ()) -> dict[str, Any]:
    beside = place.contact.get("near_on_map")
    return {
        "ref": place.place_ref,
        "name": place.name,
        "category": place.category,
        "kind": kind_tags(place),
        "at_km": round(place.at_km, 3),
        "offset_m": round(place.offset_m, 1),
        **({"article": place.tags["wikipedia"]} if place.tags.get("wikipedia") else {}),
        **({"near_on_map": beside} if beside else {}),
        **({"set_aside": minor_kind(place.tags)} if place.place_ref in aside else {}),
    }


def _outcome(found: _Found, asking: _Asking) -> str:
    if found.held:
        return "held"
    if found.place is not None:
        return "added"
    if found.options:
        return "choose"
    return "unknown" if asking.failed else "not_found"


def _answer(
    run: Run,
    args: argparse.Namespace,
    newest: NewestPass,
    asking: _Asking,
    found: _Found,
) -> Result:
    outcome = _outcome(found, asking)
    # A place already held asks nothing by its name and changes nothing.
    options = sorted(found.options, key=lambda place: place.offset_m)
    data: dict[str, Any] = {
        "name": args.name,
        "outcome": outcome,
        "place": None,
        "options": [_row(place, found.aside) for place in options[:MAX_REPORTED_ITEMS]],
        "options_omitted": max(0, len(options) - MAX_REPORTED_ITEMS),
        "asked": asking.asked,
        "pass": newest.path,
    }
    if asking.asked or found.place is not None:
        lookup = run.write_document(
            "lookup",
            {
                "name": args.name,
                "at_km": args.at_km,
                "outcome": outcome,
                "place": found.place.place_ref if found.place is not None else None,
                "retrieved_at": asking.retrieved_at.isoformat(),
                "asked": asking.asked,
                "options": [place.to_dict() for place in options],
            },
            directory="places",
            parameters={"name": args.name, "at_km": args.at_km, "ref": args.ref},
            derived_from=[newest.path, *asking.evidence],
        )
        data["lookup"] = str(lookup.path)
        if found.place is not None:
            assert found.retrieved_at is not None
            written = add_looked_up(
                run,
                newest,
                found.place,
                retrieved_at=found.retrieved_at,
                derived_from=[lookup.relative],
            )
            data["place"] = _row(found.place)
            data["pass"] = written.relative
    return Result.from_issues(
        _COMMAND,
        _message(data, outcome),
        data,
        [
            *_issues(data, asking),
            *contact_issues(run, sent=bool(asking.asked)),
            *pace_issues(run, asking.pace_alone),
        ],
    )


def _message(data: Mapping[str, Any], outcome: str) -> str:
    def said(row: Mapping[str, Any]) -> str:
        return f"{row['name']} ({row['ref']}), km {row['at_km']:.1f}, {row['offset_m']:.0f} m off"

    if outcome == "added":
        beside = data["place"].get("near_on_map")
        return (
            f"Added to the run's places, in {data['pass']}: {said(data['place'])}."
            + (f" The map names beside it: {beside}." if beside else "")
            + " Settle the rider's line to its ref."
        )
    if outcome == "held":
        kinds = sorted({row["set_aside"] for row in data["options"] if "set_aside" in row})
        return f"The pass holds it already: {'; '.join(said(row) for row in data['options'])}." + (
            f" Set aside as {' and '.join(kinds)}: a stop can be read to it, but to rank or "
            f"research it, add {' and '.join(kinds)} to the request's "
            "preferences.extra_categories and search the places again first."
            if kinds
            else ""
        )
    if outcome == "choose":
        count = len(data["options"]) + data["options_omitted"]
        return f"{count} possible, none added: choose one with --ref, or ask the rider which."
    if outcome == "unknown":
        return "Not found, and a service did not answer, so whether it exists is unknown."
    return f"Neither Wikipedia nor the map has it within {LOOKUP_REACH_M / 1000:g} km of the track."


def _issues(data: Mapping[str, Any], asking: _Asking) -> Sequence[Issue]:
    issues = []
    if asking.failed:
        said = "; ".join(f"{e['service']}, {e['asked']}: {e['error']}" for e in asking.failed)
        issues.append(
            Issue(
                code="lookup_failed",
                severity="warning",
                message=f"Not answered, so what it holds is unknown: {said}. The same call asks again.",
                detail={"asked": asking.failed},
            )
        )
    if data["outcome"] == "not_found":
        issues.append(
            Issue(
                code="lookup_not_found",
                severity="warning",
                message=(
                    "No place of this name was found. Try the name as the country spells it, or ask "
                    "the rider where it is; a stop there is a position, which no worker researches."
                ),
            )
        )
    return issues


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_look_up_place(subparsers)
