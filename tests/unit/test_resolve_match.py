"""§3.1's match rule (D-55): folded equality in the line's window, or the options.

The rule is observed through `resolve_stops`, the one call that applies it,
so each case reads as a rider's line and the pass it is matched against.
"""

from __future__ import annotations

from dataclasses import replace

from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    PositionResolution,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import StopSpan, candidate_id
from gpx_to_trip.resolve.match import stop_window_km
from gpx_to_trip.resolve.stops import (
    resolve_stops,
)
from gpx_to_trip.types.places import Place


def _place(name, at_km, *, osm_id, category="attraction", offset_m=50.0, tags=None) -> Place:
    return Place(
        osm_type="node",
        osm_id=osm_id,
        category=category,
        name=name,
        lat=0.0,
        lon=0.0,
        at_km=at_km,
        offset_m=offset_m,
        tags=tags or {},
    )


def _request(mandatory=(), locked=(), interest_categories=()) -> TripRequest:
    return TripRequest(
        title="Bardo to Swidnica",
        track="example/single-day.gpx",
        default_start_time="08:00",
        mandatory_stops=list(mandatory),
        locked_decisions=list(locked),
        preferences={"interest_categories": list(interest_categories)},
    )


def _reading(line, *, field="mandatory_stops", **parts) -> StopReading:
    return StopReading(field=field, line=line, kind=parts.pop("kind", "attraction"), **parts)


def _one(readings, places, request=None, **kwargs):
    request = request or _request(mandatory=[r.line for r in readings])
    resolution = resolve_stops(readings, request, places, **kwargs)
    assert not resolution.refused, resolution.issues
    return resolution


def _codes(resolution) -> set[str]:
    return {issue.code for issue in resolution.issues}


# --- a match ------------------------------------------------------------------


def test_one_place_of_the_name_is_a_match_and_says_which_name_matched():
    places = [_place("Zamek Grodno", 38.0, osm_id=1)]
    resolution = _one([_reading("Zamek Grodno", name="zamek grodno")], places)

    (candidate,) = resolution.candidates
    assert isinstance(candidate.outcome, PlaceResolution)
    assert candidate.outcome.osm_id == 1
    assert candidate.outcome.matched_on == "name"
    assert candidate.candidate_id == candidate_id("mandatory_stops", "Zamek Grodno")
    assert resolution.issues == []


def test_a_place_set_aside_is_matched_when_the_rider_names_it_and_never_listed_otherwise():
    """Route 2: the rider named a dragon sculpture, an artwork the pass set aside (D-84).

    Naming it asks for it, so the name finds it; a line naming no place is
    offered only what the pass kept, and a decision on the match finds it too.
    """
    sculpture = _place("Smok Podróżnik", 0.1, osm_id=9, tags={"tourism": "artwork"})
    kept = _place("Zamek w Żmigrodzie", 1.6, osm_id=1)
    named = _reading("Smok Podróżnik 5 min", name="Smok Podróżnik", category="attraction")
    nearby = _reading("something to see near km 0", at_km=0.0, category="attraction")

    resolution = _one([named, nearby], [kept], aside=[sculpture])

    matched, listed = (c.outcome for c in resolution.candidates)
    assert isinstance(matched, PlaceResolution) and matched.osm_id == 9
    assert isinstance(listed, PositionResolution)
    assert [p.osm_id for p in listed.considered] == [1]
    assert "stop_place_not_in_pass" not in _codes(resolution)
    assert isinstance(_one([named], [kept]).candidates[0].outcome, UnresolvedResolution)


def test_an_alternative_name_tag_matches_and_a_substring_never_does():
    places = [
        _place("Burg Kynsburg", 38.0, osm_id=1, tags={"alt_name": "Zamek Grodno;Kynsburg"}),
        _place("Restauracja Bielawa", 40.0, osm_id=2, category="food"),
    ]
    by_alt = _one([_reading("Zamek Grodno", name="Zamek Grodno")], places).candidates[0]
    assert by_alt.outcome.resolution == "place"
    assert by_alt.outcome.matched_on == "alt_name"

    partial = _one([_reading("Bielawa", name="Bielawa")], places).candidates[0]
    assert isinstance(partial.outcome, UnresolvedResolution)
    assert [p.osm_id for p in partial.outcome.considered] == [2]
    assert "not the name" in partial.outcome.considered[0].rejected_because


def test_one_object_under_two_categories_is_one_match_and_the_reading_picks_the_entry():
    """`way 257197366` is `attraction` and `food` in every 2026-11-05 pass."""
    places = [
        _place("Restauracja Wieża", 64.0, osm_id=7, category="attraction"),
        _place("Restauracja Wieża", 64.0, osm_id=7, category="food"),
    ]
    stated = _one([_reading("Wieża", name="Restauracja Wieza", category="food")], places)
    assert stated.candidates[0].outcome.resolution == "place"
    assert stated.candidates[0].outcome.category == "food"

    unstated = _one([_reading("Wieża", name="Restauracja Wieża")], places).candidates[0]
    assert isinstance(unstated.outcome, UnresolvedResolution)
    assert "attraction, food" in unstated.outcome.reason


def test_two_objects_of_one_name_are_a_judgement_with_both_offered():
    places = [
        _place("Biedronka", 64.2, osm_id=1, category="supplies"),
        _place("Biedronka", 64.6, osm_id=2, category="supplies"),
    ]
    resolution = _one([_reading("Biedronka", name="Biedronka", kind="resupply")], places)

    outcome = resolution.candidates[0].outcome
    assert isinstance(outcome, UnresolvedResolution)
    assert {p.osm_id for p in outcome.considered} == {1, 2}
    assert outcome.considered_total == 2
    assert "stop_unresolved" in _codes(resolution)


def test_a_category_the_reading_states_disqualifies_a_place_of_another():
    """A rider's *lake* read as `natural` does not match a restaurant of that name."""
    places = [_place("Jezioro Bystrzyckie", 20.0, osm_id=1, category="food")]
    outcome = (
        _one([_reading("Jezioro", name="Jezioro Bystrzyckie", category="natural")], places)
        .candidates[0]
        .outcome
    )
    assert isinstance(outcome, UnresolvedResolution)
    assert outcome.considered == []


def _town(name: str, at_km: float, osm_id: int, lat: float = 0.0) -> Place:
    return Place(
        osm_type="node",
        osm_id=osm_id,
        category="settlement",
        name=name,
        lat=lat,
        lon=0.0,
        at_km=at_km,
        offset_m=300.0,
        tags={"place": "town"},
    )


def _labelled(name: str, from_km: float, to_km: float) -> StopSpan:
    return StopSpan(from_km=from_km, to_km=to_km, category="supplies", count=20, settlements=[name])


def test_a_facility_in_a_town_is_matched_among_the_towns_places_only():
    """Run `20261113T203317Z`: 26 Żabkas, five offered from the start, none in Świdnica."""
    zabkas = [
        _place("Żabka", km, osm_id=i, category="supplies")
        for i, km in enumerate([1.0, 2.5, 4.0, 62.4, 63.8, 64.5], 1)
    ]
    places = [*zabkas, _town("Świdnica", 64.0, 99)]
    line = "short stop 10min for snack in Żabka in Świdnica"
    reading = _reading(
        line, name="Żabka", settlement="Świdnica", category="supplies", kind="resupply"
    )

    resolution = _one([reading], places, windows=[_labelled("Świdnica", 61.5, 64.7)])

    outcome = resolution.candidates[0].outcome
    assert isinstance(outcome, UnresolvedResolution)
    assert {p.osm_id for p in outcome.considered} == {4, 5, 6}
    assert "3 places in Świdnica are called 'Żabka' as supplies" in outcome.reason


def test_the_one_facility_of_its_name_in_the_town_is_a_match():
    places = [
        _place("Żabka", 2.0, osm_id=1, category="supplies"),
        _place("Żabka", 63.0, osm_id=2, category="supplies"),
        _town("Świdnica", 64.0, 99),
    ]
    reading = _reading("Żabka in Świdnica", name="Żabka", settlement="Świdnica", kind="resupply")

    outcome = (
        _one([reading], places, windows=[_labelled("Świdnica", 61.5, 64.7)]).candidates[0].outcome
    )

    assert isinstance(outcome, PlaceResolution) and outcome.osm_id == 2


def test_a_town_with_no_window_holds_the_places_near_its_node():
    """About 1.1 km of latitude is 0.01 degree: inside the 1.5 km radius, 3.3 km is not."""
    near = Place(
        osm_type="node",
        osm_id=1,
        category="food",
        name="Bar",
        lat=50.01,
        lon=0.0,
        at_km=40.0,
        offset_m=50.0,
        tags={},
    )
    far = Place(
        osm_type="node",
        osm_id=2,
        category="food",
        name="Bar",
        lat=50.03,
        lon=0.0,
        at_km=42.0,
        offset_m=50.0,
        tags={},
    )
    reading = _reading("Bar in Bielawa", name="Bar", settlement="Bielawa", kind="food")

    outcome = _one([reading], [near, far, _town("Bielawa", 40.5, 99, lat=50.0)]).candidates[0]

    assert isinstance(outcome.outcome, PlaceResolution) and outcome.outcome.osm_id == 1


def test_a_line_naming_only_a_town_resolves_to_the_town_with_what_is_in_it():
    """D-55's *lunch in Bielawa*: the town is the stop, its places are listed."""
    places = [
        _place("Bar Pod Lipami", 44.2, osm_id=1, category="food"),
        _place("Pizzeria", 44.9, osm_id=2, category="food"),
        _place("Biedronka", 44.5, osm_id=3, category="supplies"),
        _place("Bar Daleki", 20.0, osm_id=4, category="food"),
        _town("Bielawa", 44.6, 99),
    ]
    reading = _reading("lunch in Bielawa", settlement="Bielawa", category="food", kind="meal")

    resolution = _one([reading], places, windows=[_labelled("Bielawa", 43.5, 45.5)])

    outcome = resolution.candidates[0].outcome
    assert isinstance(outcome, PositionResolution)
    assert outcome.settlement == "Bielawa"
    assert outcome.at_km == 44.6
    assert {p.osm_id for p in outcome.considered} == {1, 2}
    assert "stop_unresolved" not in _codes(resolution)


def test_a_town_the_pass_does_not_hold_is_unresolved_and_says_so():
    reading = _reading("lunch in Bielawa", settlement="Bielawa", category="food", kind="meal")

    outcome = _one([reading], [_town("Pieszyce", 40.0, 1)]).candidates[0].outcome

    assert isinstance(outcome, UnresolvedResolution)
    assert outcome.reason == "No settlement in the pass is called 'Bielawa'."


def test_a_town_read_as_a_settlement_place_is_unresolved_and_the_reason_says_where_it_goes():
    reading = _reading(
        "+20 for something interesting close", name="Srebrna Góra", category="settlement"
    )

    outcome = _one([reading], [_town("Srebrna Góra", 22.8, 1)]).candidates[0].outcome

    assert isinstance(outcome, UnresolvedResolution)
    assert outcome.reason.startswith(
        "No place in the pass is called 'Srebrna Góra' as settlement: settlement labels the route"
    )
    assert "goes in the reading's settlement" in outcome.reason


# --- the kilometre settles, never excludes -------------------------------------


def test_a_name_within_reach_of_the_riders_kilometre_is_a_match():
    places = [_place("Zamek Grodno", 31.0, osm_id=1, offset_m=100.0)]
    outcome = _one([_reading("Zamek Grodno at km 30", name="Zamek Grodno", at_km=30.0)], places)
    assert outcome.candidates[0].outcome.resolution == "place"


def test_a_name_beyond_reach_is_offered_with_the_options_nearest_the_kilometre_first():
    """*Zamek Grodno at km 30* with Grodno at 38: Zamek ABC at 31.2 is offered first."""
    places = [
        _place("Zamek Grodno", 38.0, osm_id=1),
        _place("Zamek ABC", 31.2, osm_id=2),
    ]
    outcome = (
        _one([_reading("Zamek Grodno at km 30", name="Zamek Grodno", at_km=30.0)], places)
        .candidates[0]
        .outcome
    )

    assert isinstance(outcome, UnresolvedResolution)
    assert [p.name for p in outcome.considered] == ["Zamek ABC", "Zamek Grodno"]
    assert [p.distance_from_implied_km for p in outcome.considered] == [1.2, 8.0]
    assert "outside the 4.0 km window either side" in outcome.considered[1].rejected_because
    assert "beyond reach of km 30" in outcome.reason


def _dinos(*extra_in_reach_km: float) -> list[Place]:
    """Run `20261118T111127Z-single-day-alt`: nine Dinos, one at km 64.697 within
    reach of km 64.7, every other 2.9 km of reach or more away."""
    far = [3.0, 12.5, 20.1, 33.8, 41.0, 46.2, 49.0, 80.5]
    places = [_place("Dino", 64.697, osm_id=396073834, category="supplies", offset_m=246.0)]
    places += [_place("Dino", km, osm_id=i, category="supplies") for i, km in enumerate(far, 1)]
    places += [
        _place("Dino", km, osm_id=100 + i, category="supplies")
        for i, km in enumerate(extra_in_reach_km)
    ]
    return places


def test_a_kilometre_settles_a_name_tie_when_one_object_alone_is_within_reach():
    """*Dino, km 64.7*: one of nine Dinos is in reach, and the kilometre settles it (D-55)."""
    line = "Dino, km 64.7 (snack and resupply): 10 min"
    reading = _reading(line, name="Dino", category="supplies", kind="resupply", at_km=64.7)
    resolution = _one([reading], _dinos())

    outcome = resolution.candidates[0].outcome
    assert isinstance(outcome, PlaceResolution)
    assert outcome.osm_id == 396073834
    assert "stop_unresolved" not in _codes(resolution)


def test_a_name_tie_with_two_objects_within_reach_stays_a_judgement():
    line = "Dino, km 64.7 (snack and resupply): 10 min"
    reading = _reading(line, name="Dino", category="supplies", kind="resupply", at_km=64.7)
    resolution = _one([reading], _dinos(65.0))

    outcome = resolution.candidates[0].outcome
    assert isinstance(outcome, UnresolvedResolution)
    assert outcome.considered_total == 10
    assert [p.osm_id for p in outcome.considered[:2]] == [396073834, 100]
    assert "10 places in the pass are called 'Dino' as supplies" in outcome.reason
    assert "2 of them inside the window around km 64.7" in outcome.reason
    assert "stop_unresolved" in _codes(resolution)


def test_a_kilometre_without_a_name_is_a_position_listing_its_category_never_choosing():
    places = [
        _place("Kawiarnia", 30.4, osm_id=1, category="food"),
        _place("Far away", 45.0, osm_id=2, category="food"),
        _place("Bench", 30.1, osm_id=3, category="rest"),
    ]
    outcome = (
        _one([_reading("a café around km 30", at_km=30.0, category="food", kind="food")], places)
        .candidates[0]
        .outcome
    )
    assert isinstance(outcome, PositionResolution)
    assert outcome.at_km == 30.0
    assert [p.osm_id for p in outcome.considered] == [1]


def test_a_line_naming_neither_place_nor_kilometre_comes_back_unresolved():
    outcome = _one([_reading("somewhere scenic", kind="other")], []).candidates[0].outcome
    assert isinstance(outcome, UnresolvedResolution)
    assert outcome.considered == []


# --- interest_categories orders, never matches (D-53) -------------------------


def test_a_prioritised_category_orders_the_options_and_never_makes_a_match():
    places = [
        _place("Bardo", 2.6, osm_id=1, category="rest"),
        _place("Bardo", 2.4, osm_id=2, category="attraction"),
    ]
    readings = [_reading("Bardo", name="Bardo")]
    plain = _one(readings, places).candidates[0].outcome
    prioritised = (
        _one(readings, places, request=_request(mandatory=["Bardo"], interest_categories=["rest"]))
        .candidates[0]
        .outcome
    )

    # Without a priority the options run along the route; with one, the
    # rider's category comes first -- and both are still the rider's to settle.
    assert [p.osm_id for p in plain.considered] == [2, 1]
    assert [p.osm_id for p in prioritised.considered] == [1, 2]
    assert isinstance(prioritised, UnresolvedResolution)


def test_the_options_are_capped_and_the_total_reported():
    places = [_place(f"Zamek {n}", float(n), osm_id=n) for n in range(1, 15)]
    reading = _reading("Zamek at km 7", name="Zamek Nowy", at_km=7.0)
    outcome = _one([reading], places).candidates[0].outcome
    # Ten, the owner's figure (2026-11-14): stated, so a changed cap fails here.
    assert len(outcome.considered) == 10
    assert outcome.considered_total == 14


def test_a_line_with_no_km_lists_fewer_and_counts_the_rest_by_stretch():
    """A recorded run: 26 Zabkas, five listed from the start, the twenty at the end unseen."""
    early = [
        _place("Zabka", km, osm_id=n, category="supplies")
        for n, km in enumerate((0.4, 6.0, 12.0, 25.0, 33.0, 38.0), start=1)
    ]
    late = [_place("Zabka", 62.0 + n * 0.1, osm_id=100 + n, category="supplies") for n in range(20)]
    reading = _reading(
        "short stop 10min for snack in Zabka in Swidnica",
        name="Zabka",
        category="supplies",
        kind="food",
    )

    outcome = _one([reading], early + late).candidates[0].outcome

    assert len(outcome.considered) == 5
    assert outcome.considered_total == 26
    assert "21 more are not listed" in outcome.reason
    assert "km 60-70: 20" in outcome.reason


def test_a_reason_counting_a_long_tracks_stretches_stays_within_its_length():
    """A recorded run: «Jasna Góra» on 189 km, its whole draft refused as misshapen."""
    twins = [_place("Jasna Gora", 0.4 + n, osm_id=n) for n in (1, 2)]
    sharing = [_place(f"Lysa Gora {n}", n * 10.0 + 5.0, osm_id=100 + n) for n in range(19)]
    reading = _reading("Jasna Gora 10 min", name="Jasna Gora")

    outcome = _one([reading], twins + sharing).candidates[0].outcome

    assert isinstance(outcome, UnresolvedResolution)
    assert outcome.considered_total == 21


# --- a kilometre beside a town, and the order of a town's options (D-55) --------


def test_a_kilometre_given_beside_a_town_wins_and_the_town_labels_it():
    """Run `20261118T172107Z`: *30min in Bardo* read at km 0 resolved to the node's km 0.52."""
    places = [_place("Ratusz", 0.6, osm_id=1), _town("Bardo", 0.52, 99)]
    reading = _reading("30min in Bardo to see the Town", settlement="Bardo", at_km=0.0)

    outcome = _one([reading], places, windows=[_labelled("Bardo", 0.0, 1.0)]).candidates[0].outcome

    assert isinstance(outcome, PositionResolution)
    assert (outcome.at_km, outcome.settlement) == (0.0, "Bardo")
    assert [p.osm_id for p in outcome.considered] == [1]


def test_a_kilometre_inside_the_towns_stretch_is_the_position():
    reading = _reading("an hour in Świdnica", settlement="Świdnica", at_km=62.5)

    outcome = (
        _one([reading], [_town("Świdnica", 64.0, 99)], windows=[_labelled("Świdnica", 61.0, 64.7)])
        .candidates[0]
        .outcome
    )

    assert isinstance(outcome, PositionResolution)
    assert (outcome.at_km, outcome.settlement) == (62.5, "Świdnica")


def test_a_kilometre_outside_the_towns_stretch_is_unresolved_naming_both():
    reading = _reading("an hour in Świdnica", settlement="Świdnica", at_km=30.0)
    windows = [_labelled("Świdnica", 61.0, 64.7)]

    spanned = _one([reading], [_town("Świdnica", 64.0, 99)], windows=windows).candidates[0]
    # With no window, the town is the settlement radius around its node.
    bare = _one([reading], [_town("Świdnica", 64.0, 99)]).candidates[0]

    assert isinstance(spanned.outcome, UnresolvedResolution)
    assert "km 30 is outside Świdnica as the route sees it (km 61-64.7)" in spanned.outcome.reason
    assert isinstance(bare.outcome, UnresolvedResolution)
    assert "within 1500 m of its node at km 64.0" in bare.outcome.reason


def test_a_shared_name_with_no_kilometre_is_offered_nearest_the_track_first():
    """Run `20261118T172107Z`: the Żabka 13 m off at km 64.35 was not among the five shown."""
    offsets = {1: 359.0, 2: 200.0, 3: 410.0, 4: 13.0, 5: 300.0, 6: 520.0}
    zabkas = [
        _place("Żabka", 62.0 + i * 0.4, osm_id=i, category="supplies", offset_m=offsets[i])
        for i in offsets
    ]
    reading = _reading(
        "Żabka in Świdnica", name="Żabka", settlement="Świdnica", category="supplies"
    )

    outcome = (
        _one(
            [reading],
            [*zabkas, _town("Świdnica", 64.0, 99)],
            windows=[_labelled("Świdnica", 61.0, 64.7)],
        )
        .candidates[0]
        .outcome
    )

    assert [p.osm_id for p in outcome.considered] == [4, 2, 5, 1, 3]
    assert outcome.considered_total == 6


def test_a_towns_places_are_named_nearest_first_and_the_unnamed_counted():
    """Run `20261118T172107Z`: Bielawa's food led by Siesta 964 m off; Świdnica's all unnamed."""
    places = [
        _place("Siesta", 38.5, osm_id=1, category="food", offset_m=964.0),
        _place("Pizzeria Czapla", 39.0, osm_id=2, category="food", offset_m=86.0),
        _place("Przystań. Tu", 39.9, osm_id=3, category="food", offset_m=38.0),
        _place(None, 38.7, osm_id=4, category="food", offset_m=10.0),
        _place(None, 38.9, osm_id=5, category="food", offset_m=20.0),
        _town("Bielawa", 38.2, 99),
    ]
    reading = _reading("lunch in Bielawa", settlement="Bielawa", category="food", kind="meal")

    outcome = (
        _one([reading], places, windows=[_labelled("Bielawa", 36.0, 40.0)]).candidates[0].outcome
    )

    assert isinstance(outcome, PositionResolution)
    assert [p.name for p in outcome.considered] == ["Przystań. Tu", "Pizzeria Czapla", "Siesta"]
    assert outcome.considered_unnamed == 2


def test_the_window_around_a_riders_kilometre_is_a_quarter_hour_at_their_speed():
    """D-86: no reach budget; the merge window at the rider's own speed."""
    from gpx_to_trip.models.request import RiderFacts

    stated = TripRequest(
        title="T",
        track="example/single-day.gpx",
        default_start_time="09:00",
        rider=RiderFacts(avg_speed_kmh=24.0),
    )
    default = stated.model_copy(update={"rider": RiderFacts()})

    assert stop_window_km(stated) == 6.0
    assert stop_window_km(default) == 4.0  # A-05's 16 km/h


# --- a town known from its places' addresses alone (D-83) -----------------------


def _addressed(at_km: float, osm_id: int, city: str = "Kraków", category: str = "food") -> Place:
    return replace(
        _place(f"Bar {osm_id}", at_km, osm_id=osm_id, category=category),
        contact={"addr:city": city},
    )


def test_a_line_naming_a_town_with_no_node_resolves_to_the_middle_of_its_addresses():
    """Run `20261221T143734Z`: «No settlement in the pass is called 'Kraków'»."""
    places = [_addressed(km, n) for n, km in enumerate((183.5, 188.0, 189.4), 1)]
    line = "an hour in Krakow"

    outcome = _one([_reading(line, settlement="Krakow")], places).candidates[0].outcome

    assert isinstance(outcome, PositionResolution)
    assert (outcome.at_km, outcome.settlement) == (188.0, "Kraków")


def test_a_town_with_no_node_holds_a_kilometre_its_addresses_surround_and_no_other():
    """Its addresses lie in two groups, the kilometre in the one without the middle."""
    places = [_addressed(km, n) for n, km in enumerate((75.3, 75.5, 80.2, 80.3, 80.4), 1)]

    inside = _one([_reading("a walk", settlement="Kraków", at_km=75.4)], places)
    outside = _one([_reading("a walk", settlement="Kraków", at_km=60.0)], places)

    assert inside.candidates[0].outcome.at_km == 75.4
    assert isinstance(outside.candidates[0].outcome, UnresolvedResolution)
    assert "its addresses around km 80.2" in outside.candidates[0].outcome.reason


def test_one_address_is_no_town_to_resolve_to():
    outcome = _one([_reading("a walk", settlement="Kraków")], [_addressed(5.0, 1)])

    assert isinstance(outcome.candidates[0].outcome, UnresolvedResolution)


def test_a_stretch_named_by_address_alone_adds_no_places_to_a_town_with_a_node():
    """Nowy Targ: its node at km 5, and a stretch at km 0-1 its addresses name."""
    places = [
        _town("Nowy Targ", 5.0, 99),
        _place("At the start", 0.5, osm_id=1, category="supplies"),
        _place("In town", 5.1, osm_id=2, category="supplies"),
    ]
    windows = [_labelled("Nowy Targ", 0.0, 1.0), _labelled("Nowy Targ", 4.0, 6.0)]
    reading = _reading("a shop in Nowy Targ", settlement="Nowy Targ", category="supplies")

    outcome = _one([reading], places, windows=windows).candidates[0].outcome

    assert [p.osm_id for p in outcome.considered] == [2]
