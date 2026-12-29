"""Shared fixtures of the prefetch tests."""

from __future__ import annotations

import json

from gpx_to_trip.models.ranking import RankedPlace


def _ranked(**tags) -> RankedPlace:
    return RankedPlace(
        ref="node/1",
        osm_type="node",
        osm_id=1,
        name="Zamek",
        categories=["attraction"],
        at_km=1.6,
        offset_m=40.0,
        lat=51.4,
        lon=16.9,
        tags=tags,
    )


SUMMARY = json.dumps(
    {
        "title": "Zamek w Żmigrodzie",
        "description": "ruined castle in Żmigród",
        "extract": "Zamek w Żmigrodzie is a ruined castle. It stands in a park.",
    }
)
