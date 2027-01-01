"""The rules of a lookup by name: which answer is the place, and what a query may hold (D-123)."""

from __future__ import annotations

import re

import pytest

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
    with_looked_up,
    with_nearby_names,
)
from gpx_to_trip.types.places import CategoryResult, Place
from gpx_to_trip.utils.geo import BoundingBox, Point, TrackIndex

INDEX = TrackIndex([Point(50.0, 19.0 + step / 100) for step in range(20)])
BOX = BoundingBox(min_lat=50.0, min_lon=19.0, max_lat=50.1, max_lon=19.2)


def place(name, osm_id=1, *, osm_type="node", lat=50.0, category="attraction", **tags) -> Place:
    return Place(osm_type, osm_id, category, name, lat, 19.05, 3.5, 10.0, tags)


def article(**more) -> Place:
    tags = {"wikipedia": "pl:Okiennik Wielki", "wikidata": "Q1", **more}
    return place("Okiennik Wielki", 9, osm_type="wikipedia", **tags)


def page(title, pageid=1, index=1, lat=50.0, **more) -> dict:
    return {
        "pageid": pageid, "title": title, "index": index,
        "coordinates": [{"lat": lat, "lon": 19.05}], **more,
    }  # fmt: skip


def element(name, osm_id=1, **tags) -> dict:
    return {
        "type": "node", "id": osm_id, "lat": 50.0, "lon": 19.05, "tags": {"name": name, **tags}
    }  # fmt: skip


@pytest.mark.parametrize(
    ("asked", "name", "whole", "holds"),
    [
        ("Okiennik Wielki", "Okiennik Wielki", True, True),
        ("wielki okiennik", "Okiennik Wielki", True, True),
        ("Przelecz Wilcza", "Przełęcz Wilcza", True, True),
        # A cave in the rock: both words, inflected, and another place.
        ("Okiennik Wielki", "Komin w Okienniku Wielkim", False, True),
        ("Okiennik Wielki", "Okiennik", False, False),
        ("Zamek", "Zamek w Żmigrodzie", False, True),
        # A preposition narrows nothing, yet it is part of the whole name.
        ("Zamek w Mirowie", "Zamek Mirowie", False, True),
        ("!?", "", False, False),
    ],
)
def test_a_name_is_taken_whole_and_offered_in_part(asked, name, whole, holds):
    assert (whole_name(asked, name), holds_words(asked, name)) == (whole, holds)


def test_the_pass_is_read_by_every_name_a_place_has_but_a_settlements():
    found = named_in(
        "Okiennik Wielki",
        [
            place("Skała", 1, alt_name="Okiennik Wielki"),
            place("Okiennik Wielki", 2, category="settlement"),
            place(None, 3),
        ],
    )
    assert [p.osm_id for p in found] == [1]


def test_nothing_but_letters_and_digits_of_a_name_reaches_a_query():
    hostile = 'Zamek"](0,0,1,1);out;//\\ .* & x=1'
    query = name_query(hostile, [BOX])
    for pattern in re.findall(r'"name"~"([^"]*)"', query):
        assert re.fullmatch(r"[\w\[\]]+", pattern), pattern
    assert query.count(";") == name_query("Zamek", [BOX]).count(";")
    assert "gsrsearch=Zamek+0+0+1+1+out+x+1&" in search_url("pl", hostile)


def test_a_name_pattern_finds_the_accents_the_rider_left_out():
    (pattern,) = re.findall(r'"name"~"([^"]*)"', name_query("przelecz", [BOX]))
    assert re.search(pattern, "Przełęcz Wilcza", re.IGNORECASE)
    assert re.search(pattern, "PRZEŁĘCZ", re.IGNORECASE)
    assert not re.search(pattern, "Przystanek", re.IGNORECASE)


def test_an_article_is_a_place_only_with_a_coordinate_near_the_track():
    found = article_places(
        {
            "query": {
                "pages": {
                    "1": page("Okiennik (Okiennik Wielki)", 1, 2),
                    "2": page("Okiennik Wielki", 2, 1, pageprops={"wikibase_item": "Q7"}),
                    "3": page("Okiennik Wielki (Czechy)", 3, 3, lat=51.0),
                    "4": {"pageid": 4, "title": "Okiennik", "index": 4},
                }
            }
        },
        "pl",
        INDEX,
    )
    assert [(p.place_ref, p.name) for p in found] == [
        ("wikipedia/2", "Okiennik Wielki"),
        ("wikipedia/1", "Okiennik"),
    ]
    assert found[0].tags == {"wikipedia": "pl:Okiennik Wielki", "wikidata": "Q7"}
    near = {"query": {"geosearch": [{"pageid": 5, "title": "Skała", "lat": 50.0, "lon": 19.1}]}}
    assert [p.place_ref for p in article_places(near, "pl", INDEX)] == ["wikipedia/5"]
    assert article_places({}, "pl", INDEX) == []


def test_a_point_of_the_track_is_all_a_search_around_it_sends():
    assert "gscoord=50.0%7C19.1&" in geosearch_url("pl", Point(50.0, 19.1))


def test_the_articles_language_is_the_passes_most_used():
    assert article_language([place("a"), place("b", wikipedia="pl:B")]) == "pl"
    assert article_language([place("a")]) == "en"


def test_a_map_object_keeps_its_kind_and_one_of_no_kind_is_an_attraction():
    found = map_places(
        {
            "elements": [
                element("Skała", 1, natural="cliff"),
                element("Sklep", 2, shop="convenience"),
                element("Skała", 1, natural="cliff"),
                element("Piaseczno", 3, place="village"),
                element("Gmina", 4, boundary="administrative"),
                element("Szlak", 5, route="hiking"),
                element("Skała", 6, highway="bus_stop"),
                element("Uroczysko", 7, place="locality"),
                {"type": "node", "id": 8, "lat": 50.0, "lon": 19.0, "tags": {"natural": "peak"}},
                {**element("Daleko", 9), "lat": 51.0},
            ]
        },
        INDEX,
    )
    assert [(p.osm_id, p.category) for p in found] == [
        (1, "attraction"), (2, "supplies"), (7, "attraction"),
    ]  # fmt: skip


def test_the_object_that_links_the_article_is_it_the_nearest_of_several():
    far = place("Okiennik Skarżycki", 1, lat=50.002, wikidata="Q1")
    near = place("Okiennik Skarżycki", 2, lat=50.001, wikipedia="pl:Okiennik Wielki")
    assert linked_to(article(), [far, near, place("Inne", 3)]) == near
    assert linked_to(article(), [place("Inne", 3, wikidata="Q2")]) is None
    # An article without an id links nothing that has none either.
    assert linked_to(place("Skała", 9, osm_type="wikipedia"), [place("Inne", 3)]) is None


def test_other_names_beside_an_article_are_a_lead_and_change_nothing_else():
    beside = [
        place("Dalej", 1, lat=50.002),
        place("Okiennik Skarżycki", 2, lat=50.001),
        place("Okiennik Skarżycki", 3, lat=50.0011),
        place("Okiennik Wielki", 4),
        place("Za daleko", 5, lat=50.01),
    ]
    found = with_nearby_names(article(), beside)
    assert found.contact == {"near_on_map": "Okiennik Skarżycki; Dalej"}
    assert (found.name, found.tags, found.place_ref) == (
        "Okiennik Wielki", article().tags, "wikipedia/9",
    )  # fmt: skip
    assert with_nearby_names(article(), []) == article()


def test_the_queries_ask_by_name_in_each_box_and_by_link_around_an_article():
    assert name_query("Skała", [BOX, BOX]).count("nwr") == 2
    query = around_query(article())
    assert '["name"]' in query and '["wikidata"="Q1"]' in query
    assert "wikidata" not in around_query(place("Skała", 9))


def result(name, places, aside=(), searched=True):
    return CategoryResult(name, 1.0, places, searched=searched, set_aside=list(aside))


def test_a_looked_up_place_stays_in_its_category_whatever_the_search_found():
    grave = place("Grób", 5, historic="tomb")
    other = place("Inne", 6)
    (kept,) = with_looked_up([result("attraction", [other], [grave])], [grave])
    assert ([p.osm_id for p in kept.places], kept.set_aside) == ([5, 6], [])
    # Found by the search as well: once.
    (once,) = with_looked_up([result("attraction", [grave])], [grave])
    assert once.places == [grave]


@pytest.mark.parametrize("searched", [True, False])
def test_it_never_turns_an_unanswered_category_into_an_answer(searched):
    (kept,) = with_looked_up([result("attraction", None, searched=searched)], [place("Skała")])
    assert kept.places is None and kept.status == ("failed" if searched else "not_searched")
    assert [p.name for p in kept.set_aside] == ["Skała"]
