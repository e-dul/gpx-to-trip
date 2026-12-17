"""A pass's categories searched and joined, with no run and no network."""

from datetime import UTC, datetime

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.discovery import answer_category, search_categories
from gpx_to_trip.types.network import Chunk, FetchResult, GroupQuery
from gpx_to_trip.types.places import CategoryAnswer, CategoryResult
from gpx_to_trip.utils.geo import BoundingBox, Point, TrackIndex

CATEGORY = CATEGORIES["overnight"]
INDEX = TrackIndex([Point(lat=50.0, lon=lon) for lon in (20.0, 20.1, 20.2)])


def _request(index: int) -> GroupQuery:
    box = BoundingBox(min_lat=49.9, min_lon=19.9, max_lat=50.1, max_lon=20.3)
    return GroupQuery(CATEGORY.groups[0], Chunk(index, 0.0, 14.0, [box]), f"query {index}")


def _answer(*elements: dict) -> FetchResult:
    return FetchResult(
        parsed={"elements": list(elements)},
        body="{}",
        retrieved_at=datetime(2026, 6, 1, tzinfo=UTC),
        cached=False,
    )


def _hotel(osm_id: int, lat: float) -> dict:
    return {
        "type": "node",
        "id": osm_id,
        "lat": lat,
        "lon": 20.1,
        "tags": {"tourism": "hotel", "name": f"Hotel {osm_id}"},
    }


def _ask(answers: list) -> tuple:
    asked: list[int] = []

    def ask(request: GroupQuery):
        asked.append(request.chunk.index)
        return answers[len(asked) - 1]

    return ask, asked


def _category(answers: list, requests: int) -> tuple[CategoryAnswer, list[int]]:
    ask, asked = _ask(answers)
    found = answer_category(
        "overnight",
        CATEGORY,
        [_request(n) for n in range(1, requests + 1)],
        ask,
        index=INDEX,
        endpoint="https://overpass.test",
        segment_km=14.0,
        kept_kinds=(),
    )
    return found, asked


def test_the_requests_answers_join_into_one_category():
    found, asked = _category([_answer(_hotel(1, 50.0)), _answer(_hotel(2, 50.001))], 2)
    assert asked == [1, 2]
    assert found.result.searched
    assert {place.osm_id for place in found.result.places or []} == {1, 2}
    assert len(found.sources) == 2
    assert found.unasked == 0


def test_a_failed_request_ends_the_category_and_keeps_the_sources_before_it():
    found, asked = _category([_answer(_hotel(1, 50.0)), "timed out", _answer()], 3)
    assert asked == [1, 2]
    assert found.result.places is None
    assert found.result.error == "timed out"
    assert len(found.sources) == 1


def test_a_place_from_outside_the_rectangles_is_counted():
    found, _ = _category([_answer(_hotel(1, 51.0))], 1)
    assert found.unasked == 1


def test_a_category_is_carried_fetched_or_not_searched():
    carried = CategoryResult(name="overnight", radius_m=1.0, places=[])
    asked: list[str] = []

    def fetch(name, category):
        asked.append(name)
        return CategoryAnswer(CategoryResult(name=name, radius_m=2.0, places=[]), [], unasked=3)

    wanted = {name: CATEGORIES[name] for name in ("overnight", "food")}
    found = search_categories(wanted, {"overnight": (carried, [])}, fetch)
    assert asked == found.fetched == ["food"]
    assert found.discarded == {"food": 3}
    by_name = {result.name: result for result in found.results}
    assert list(by_name) == list(CATEGORIES)
    assert by_name["overnight"] is carried
    assert by_name["food"].radius_m == 2.0
    assert all(not by_name[name].searched for name in CATEGORIES if name not in wanted)
