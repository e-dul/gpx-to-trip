"""A discovery pass written: a search's, or the newest one with a place looked up by name added.

Both write the same three documents, the places, their sources and the route
bins, so every reader of a pass reads either (D-22, D-123). What was searched
or asked is the caller's (`cli.places`, `cli.look_up`).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from gpx_to_trip.constants.network import DEFAULT_ENDPOINT
from gpx_to_trip.constants.places import DEFAULT_GAP_WARNING_KM
from gpx_to_trip.discovery import recorded_results
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.lookup import with_looked_up
from gpx_to_trip.models.sources import Source
from gpx_to_trip.place_rules import is_source_of
from gpx_to_trip.route_table import route_bins
from gpx_to_trip.runs import Run
from gpx_to_trip.steps.reading import discovery_register, read_discovered
from gpx_to_trip.survey import detail_dict
from gpx_to_trip.types.places import CategoryResult, Discovered, Place, PlaceSurvey
from gpx_to_trip.types.result import Refusal
from gpx_to_trip.types.route import RouteBinTable
from gpx_to_trip.types.runs import Document
from gpx_to_trip.utils.geo import Point, TrackIndex, elevation_profile

__all__ = [
    "NewestPass",
    "add_looked_up",
    "looked_up_places",
    "newest_pass",
    "write_pass",
    "write_route_bins",
]


@dataclass(frozen=True)
class NewestPass:
    """The run's newest pass as a lookup reads it, with the track it searched."""

    row: dict[str, Any]
    document: dict[str, Any]
    discovered: Discovered
    points: list[Point]

    @property
    def path(self) -> str:
        return str(self.row["path"])

    @property
    def parameters(self) -> dict[str, Any]:
        return dict(self.row.get("parameters") or {})


def newest_pass(run: Run) -> NewestPass:
    """The pass a name is looked up beside; refused where there is none, or half of one.

    A first group is completed by a search already on its way, which read the
    pass before this call and would write the next one without the place.
    """
    row = run.latest_document("places")
    if row is None:
        raise Refusal(
            "places_unreadable",
            "This run holds no discovery pass. Run find-places-along-route first.",
        )
    if (row.get("parameters") or {}).get("first_group"):
        raise Refusal(
            "lookup_while_searching",
            f"{row['path']} holds the first group only. Look the name up once the second group "
            "is in: it may hold the place, and it would be written without one added now.",
        )
    path = run.path / str(row["path"])
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        discovered = read_discovered(run, path)
    except (OSError, ValueError, KeyError) as exc:
        raise Refusal("places_unreadable", f"Could not read the pass {path}: {exc}") from exc
    return NewestPass(row, document, discovered, load_track(row["parameters"]["gpx"]).points)


def write_pass(
    run: Run,
    survey: PlaceSurvey,
    sources: Sequence[Source],
    parameters: Mapping[str, Any],
    derived_from: Sequence[str],
) -> tuple[Document, Document]:
    """Save the pass and the register of the sources it rests on."""
    places_doc = run.write_document(
        "places",
        detail_dict(survey),
        directory="places",
        parameters=parameters,
        derived_from=derived_from,
    )
    sources_doc = run.write_document(
        "sources",
        [source.model_dump(mode="json") for source in sources],
        directory="places",
        derived_from=[places_doc.relative],
    )
    return places_doc, sources_doc


def write_route_bins(
    run: Run,
    points: Sequence[Point],
    results: Sequence[CategoryResult],
    places_doc: Document,
    parameters: Mapping[str, Any],
) -> tuple[Document, RouteBinTable]:
    """Write the joined per-bin table of a pass: ``route_bin_km`` and ``ascent_threshold_m`` its figures.

    The terrain is recomputed here from the same track with the same function
    the route step uses, rather than read out of ``route/profile-*.json`` or
    joined into it. Reading it would make this step depend on an earlier one
    having run; writing into it would be one step overwriting evidence it did
    not produce, which is D-22 one step out. Recomputing costs a pass over the
    points and cannot drift from the profile as long as the threshold matches,
    which is why the threshold is recorded in the table.
    """
    profile = elevation_profile(
        points,
        bin_km=parameters["route_bin_km"],
        threshold_m=parameters["ascent_threshold_m"],
    )
    # No pacing: discovery runs beside §1, often before the request exists, so
    # the trip's pace is applied where the request is known (D-23).
    table = route_bins(
        profile.bins,
        results,
        bin_km=profile.bin_km,
        length_km=profile.length_km,
        ascent_threshold_m=profile.threshold_m,
    )
    # Numbered by call rather than keyed by the track: the track is one of the
    # parameters in the row, and two passes over the same track differ by the
    # figures beside it, not by its name (D-43).
    document = run.write_document(
        "route-bins",
        table.to_dict(),
        directory="places",
        parameters=parameters,
        derived_from=[places_doc.relative],
    )
    return document, table


def _refs(row: Mapping[str, Any]) -> list[str]:
    """The places a pass's row says were looked up by name."""
    listed = (row.get("parameters") or {}).get("looked_up") or ""
    return [ref for ref in listed.split(",") if ref]


def _register(run: Run, path: str) -> list[Source]:
    try:
        return [Source.model_validate(e) for e in discovery_register(run, run.path / path)]
    except ValueError:
        return []


def looked_up_places(run: Run, index: TrackIndex) -> tuple[list[Place], list[Source]]:
    """The places the newest pass holds because they were looked up, and their sources.

    What the next search keeps whatever it carries, a refreshed one included:
    the rider named them, and no search by kind is sure to find one. Each is
    positioned on ``index``'s track again.
    """
    row = run.latest_document("places")
    refs = _refs(row) if row is not None else []
    if row is None or not refs:
        return [], []
    found = []
    for place in read_discovered(run, run.path / str(row["path"])).named:
        if place.place_ref in refs:
            at = index.project(Point(lat=place.lat, lon=place.lon))
            found.append(replace(place, at_km=at.at_km, offset_m=at.offset_m))
    sources = [s for s in _register(run, str(row["path"])) if s.id.startswith("lookup-")]
    return found, sources


def _source(place: Place, retrieved_at: datetime, endpoint: str) -> Source:
    """What a looked-up place rests on: its article, or the map's answer."""
    article = place.osm_type == "wikipedia"
    lang, _, title = place.tags.get("wikipedia", "").partition(":")
    return Source(
        id=f"lookup-{place.category}-{place.osm_type}-{place.osm_id}",
        title=f"{place.name}, looked up by name ({'Wikipedia' if article else 'OpenStreetMap'})",
        publisher="Wikipedia" if article else "OpenStreetMap contributors, via the Overpass API",
        url=f"https://{lang}.wikipedia.org/wiki/{title.replace(' ', '_')}" if article else endpoint,
        retrieved_at=retrieved_at,
        claim=f"Where {place.name} is, a place the rider named.",
        tier="crowd_sourced",
        limitations=(
            "The article's own coordinate; OpenStreetMap links no object to it."
            if article
            else "Open Database License; attribution required in any report using it."
        )
        + " Nothing here says the place is open or can be reached.",
    )


def add_looked_up(
    run: Run,
    newest: NewestPass,
    place: Place,
    *,
    retrieved_at: datetime,
    derived_from: Sequence[str],
) -> Document:
    """The newest pass written again with ``place`` in it, its sources and its route bins."""
    parameters = newest.parameters
    endpoint = parameters.get("endpoint") or DEFAULT_ENDPOINT
    results = with_looked_up(recorded_results(newest.document, newest.discovered), [place])
    survey = PlaceSurvey(
        length_km=newest.document["length_km"],
        bin_km=parameters.get("bin_km") or 1.0,
        endpoint=newest.document["endpoint"],
        results=results,
        gap_warning_km=newest.document.get("gap_warning_km", DEFAULT_GAP_WARNING_KM),
    )
    source = _source(place, retrieved_at, endpoint)
    held = [s for s in _register(run, newest.path) if s.id != source.id]
    # Beside its category's own, so the register reads category by category.
    after = max((i for i, s in enumerate(held, 1) if is_source_of(s.id, place.category)), default=0)
    refs = list(dict.fromkeys([*_refs(newest.row), place.place_ref]))
    places_doc, _ = write_pass(
        run,
        survey,
        [*held[:after], source, *held[after:]],
        {**parameters, "fetched": "", "carried_from": newest.path, "looked_up": ",".join(refs)},
        [newest.path, *derived_from],
    )
    bins_row = next(
        (
            row
            for row in reversed(run.documents("route-bins"))
            if newest.path in (row.get("derived_from") or [])
        ),
        None,
    )
    if bins_row is not None:
        write_route_bins(run, newest.points, results, places_doc, bins_row["parameters"])
    return places_doc
