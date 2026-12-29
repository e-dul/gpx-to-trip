"""The place records: what a pass writes of one, and which place a reference names."""

from __future__ import annotations

from gpx_to_trip.types.places import Discovered, Place


def _place(category: str = "water", osm_id: int = 1, **changes) -> Place:
    fields = {
        "osm_type": "node",
        "osm_id": osm_id,
        "category": category,
        "name": None,
        "lat": 50.0,
        "lon": 20.0,
        "at_km": 1.2345,
        "offset_m": 12.34,
        "tags": {"amenity": "drinking_water"},
    }
    return Place(**{**fields, **changes})


def test_a_place_is_written_rounded_and_read_back():
    entry = _place().to_dict()
    assert (entry["at_km"], entry["offset_m"]) == (round(1.2345, 3), 12.3)
    assert "contact" not in entry
    assert Place.from_dict(entry).to_dict() == entry


def test_a_contact_tag_travels_with_the_place():
    contact = {"phone": "000"}
    assert Place.from_dict(_place(contact=contact).to_dict()).contact == contact


def test_one_object_in_two_categories_is_two_places():
    assert _place("food").key != _place("overnight").key


def test_a_reference_names_the_kept_place_before_the_one_set_aside():
    kept, aside, only_aside = _place("food"), _place("attraction"), _place(osm_id=2)
    found = Discovered(places=[kept], radius_m={}, source_ids={}, set_aside=[aside, only_aside])
    assert found.named == [kept, aside, only_aside]
    assert found.by_reference() == {("node", 1): kept, ("node", 2): only_aside}
