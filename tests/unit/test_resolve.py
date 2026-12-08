"""Tests for §3.1's match rule and its structural checks (D-55)."""

from __future__ import annotations

import pytest

from gpx_to_trip.models.request import RiderPreferences, TripRequest
from gpx_to_trip.models.stops import (
    PlaceResolution,
    PositionResolution,
    StopCandidates,
    StopReading,
    StopSpan,
    UnresolvedResolution,
    candidate_id,
)
from gpx_to_trip.resolve import (
    minutes_source_issues,
    parse_place_ref,
    resolve_stops,
    revise_candidates,
    revised_ids,
    settled,
    settled_outcome,
)
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Refusal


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


def test_a_line_naming_a_place_the_request_declines_is_refused():
    """A recorded run: the request says both stop there and not there."""
    places = [_place("Zamek Grodno", 38.0, osm_id=1)]
    reading = _reading("Zamek Grodno", name="Zamek Grodno")
    request = _request(mandatory=[reading.line])
    request.preferences.declined_places = ["node/1"]

    resolution = resolve_stops([reading], request, places)

    assert resolution.refused
    assert resolution.candidates == []
    assert _codes(resolution) == {"stop_line_names_declined_place"}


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


# --- the structural checks ------------------------------------------------------


def test_a_reading_of_a_line_the_request_does_not_hold_is_refused_and_lists_the_lines():
    request = _request(mandatory=["Zamek Grodno"])
    resolution = resolve_stops([_reading("Grodno castle", name="Zamek Grodno")], request, [])
    assert resolution.refused
    assert resolution.candidates == []
    issue = next(i for i in resolution.issues if i.code == "stop_line_not_in_request")
    assert issue.detail["lines"] == ["Zamek Grodno"]
    assert "'Zamek Grodno'" in issue.message


def test_a_mandatory_line_with_no_reading_is_refused_and_a_locked_one_is_not():
    request = _request(
        mandatory=["Zamek Grodno", "somewhere scenic for coffee"],
        locked=["start at 8:00", "two hours at the fortress"],
    )
    readings = [
        _reading("Zamek Grodno", name="Zamek Grodno"),
        _reading("two hours at the fortress", field="locked_decisions", name="Twierdza"),
    ]
    resolution = resolve_stops(readings, request, [])
    assert _codes(resolution) == {"mandatory_stop_unread"}
    assert resolution.issues[0].detail["line"] == "somewhere scenic for coffee"

    fixed = resolve_stops([*readings, _reading("somewhere scenic for coffee")], request, [])
    assert not fixed.refused
    # In the request's order, mandatory lines first.
    assert [c.reading.line for c in fixed.candidates] == [
        "Zamek Grodno",
        "somewhere scenic for coffee",
        "two hours at the fortress",
    ]


def test_two_lines_on_one_place_is_a_warning():
    places = [_place("Bielawa Rynek", 40.0, osm_id=1)]
    request = _request(mandatory=["lunch at Bielawa Rynek", "see Bielawa Rynek"])
    resolution = _one(
        [
            _reading("lunch at Bielawa Rynek", name="Bielawa Rynek"),
            _reading("see Bielawa Rynek", name="Bielawa Rynek"),
        ],
        places,
        request=request,
    )
    assert _codes(resolution) == {"stops_share_place"}


def test_a_request_with_no_stop_lines_resolves_to_nothing_without_refusing():
    resolution = resolve_stops([], _request(), [])
    assert not resolution.refused
    assert resolution.candidates == []


def test_a_newer_request_version_is_a_warning():
    resolution = _one([], [], request=_request(), newer_request="input/request-record-v2.json")
    assert _codes(resolution) == {"request_superseded"}


# --- the revision -----------------------------------------------------------------


def _resolved_biedronka():
    places = [
        _place("Biedronka", 64.2, osm_id=1, category="supplies"),
        _place("Biedronka", 64.6, osm_id=2, category="supplies"),
        _place("Wieża", 64.0, osm_id=7, category="attraction"),
        _place("Wieża", 64.0, osm_id=7, category="food"),
    ]
    request = _request(mandatory=["Biedronka", "somewhere scenic"])
    readings = [_reading("Biedronka", name="Biedronka"), _reading("somewhere scenic")]
    previous = StopCandidates(
        request_record="input/request-record-v1.json",
        places="places/places-001.json",
        window_km=4.0,
        candidates=resolve_stops(readings, request, places).candidates,
    )
    return request, places, previous


def _edited(previous: StopCandidates, index: int, outcome: dict, **document) -> StopCandidates:
    """The version as the agent hands it back: the whole document, one outcome edited."""
    data = previous.model_dump(mode="json")
    data["candidates"][index]["outcome"] = outcome
    data.update(document)
    return StopCandidates.model_validate(data)


def _place_outcome(osm_id, category="supplies", **retyped) -> dict:
    return {
        "resolution": "place",
        "osm_type": "node",
        "osm_id": osm_id,
        "category": category,
        "at_km": retyped.get("at_km", 0.0),
        "offset_m": retyped.get("offset_m", 0.0),
        "name": retyped.get("name"),
    }


def test_a_revision_refills_the_chosen_place_from_the_pass_and_keeps_the_rest():
    request, places, previous = _resolved_biedronka()
    # A retyped position is not trusted: it is refilled from the pass.
    draft = _edited(previous, 0, _place_outcome(2, at_km=99.0, name="typo"))

    revised = revise_candidates(previous, draft, request, places)

    assert not revised.refused
    outcome = revised.candidates[0].outcome
    assert isinstance(outcome, PlaceResolution)
    assert (outcome.osm_id, outcome.at_km, outcome.name) == (2, 64.6, "Biedronka")
    assert outcome.matched_on is None  # the agent chose it, not the rule
    assert revised.candidates[1] == previous.candidates[1]
    # The other line is still unresolved, and the structural checks still say so.
    assert _codes(revised) == {"stop_unresolved"}


def test_a_revision_may_choose_a_place_the_tool_never_offered():
    request, places, previous = _resolved_biedronka()
    draft = _edited(previous, 1, _place_outcome(7, category="attraction"))
    revised = revise_candidates(previous, draft, request, places)
    assert revised.candidates[1].outcome.osm_id == 7


def test_an_unchanged_draft_keeps_every_outcome_and_a_reordered_one_keeps_the_order():
    request, places, previous = _resolved_biedronka()
    data = previous.model_dump(mode="json")
    data["candidates"].reverse()

    revised = revise_candidates(previous, StopCandidates.model_validate(data), request, places)

    assert revised.candidates == previous.candidates


# --- a new call keeps what a revision decided ------------------------------------


def _decided_biedronka():
    """The run's previous version: the agent chose Biedronka 2 for the ambiguous line."""
    request, places, resolved = _resolved_biedronka()
    decided = revise_candidates(
        resolved, _edited(resolved, 0, _place_outcome(2)), request, places
    ).candidates
    return request, places, resolved.model_copy(update={"candidates": decided})


def test_a_revision_marks_only_what_it_changed_as_decided_and_a_draft_cannot():
    request, places, resolved = _resolved_biedronka()
    data = _edited(resolved, 0, _place_outcome(2)).model_dump(mode="json")
    data["candidates"][1]["decided"] = True  # unchanged: the agent cannot mark it

    revised = revise_candidates(resolved, StopCandidates.model_validate(data), request, places)

    assert [c.decided for c in revised.candidates] == [True, False]


def test_a_tools_outcome_is_made_afresh_when_the_request_changes():
    """The order of an unresolved line's options follows interest_categories (D-53)."""
    request, places, previous = _decided_biedronka()
    reordered = request.model_copy(
        update={"preferences": RiderPreferences(interest_categories=["attraction"])}
    )

    resolution = resolve_stops(
        [c.reading for c in previous.candidates], reordered, places, previous=previous
    )

    assert resolution.carried == [previous.candidates[0].candidate_id]
    assert resolution.candidates[1].decided is False


def test_a_new_call_keeps_the_place_a_revision_decided_and_remakes_the_tools_own():
    """Route 2: every resolve-stops call dropped the decided outcomes."""
    request, places, previous = _decided_biedronka()
    readings = [c.reading for c in previous.candidates]

    resolution = resolve_stops(readings, request, places, previous=previous)

    decided, scenic = resolution.candidates
    assert decided.outcome == previous.candidates[0].outcome
    assert scenic.outcome == previous.candidates[1].outcome  # remade, not carried
    assert resolution.carried == [decided.candidate_id]
    assert resolution.to_dict()["carried"] == [decided.candidate_id]
    assert "stop_decision_not_carried" not in _codes(resolution)


def test_a_decided_place_is_refilled_from_the_new_pass():
    request, places, previous = _decided_biedronka()
    moved = [
        p if p.osm_id != 2 else _place("Biedronka", 64.7, osm_id=2, category="supplies")
        for p in places
    ]

    resolution = resolve_stops(
        [c.reading for c in previous.candidates], request, moved, previous=previous
    )

    assert resolution.candidates[0].outcome.at_km == 64.7


def test_a_decision_that_cannot_be_kept_is_said_and_the_line_resolved_afresh():
    request, places, previous = _decided_biedronka()
    readings = [c.reading for c in previous.candidates]
    cases = {
        "its line was read differently this time": (
            [_reading("Biedronka", name="Biedronka", at_km=64.2), readings[1]],
            places,
        ),
        "its place is not in this discovery pass": (
            readings,
            [p for p in places if p.osm_id != 2],
        ),
    }
    for reason, (given, pass_) in cases.items():
        resolution = resolve_stops(given, request, pass_, previous=previous)

        assert resolution.carried == []
        (issue,) = [i for i in resolution.issues if i.code == "stop_decision_not_carried"]
        assert issue.severity == "warning" and issue.detail["reason"] == reason

    gone = _request(mandatory=["somewhere scenic"])
    resolution = resolve_stops([readings[1]], gone, places, previous=previous)
    (issue,) = [i for i in resolution.issues if i.code == "stop_decision_not_carried"]
    assert issue.detail["reason"] == (
        "its line is not in this request version, and no replaces names its edit"
    )


def test_a_revision_refuses_what_it_is_not_for():
    request, places, previous = _resolved_biedronka()
    data = previous.model_dump(mode="json")

    def _codes_of(draft):
        refused = revise_candidates(previous, draft, request, places)
        assert refused.refused and refused.candidates == []
        return _codes(refused)

    # A place the pass does not hold.
    assert _codes_of(_edited(previous, 0, _place_outcome(99))) == {"stop_place_not_in_pass"}
    # A changed reading: a better reading is a new resolve-stops call.
    changed = {**data, "candidates": [dict(c) for c in data["candidates"]]}
    changed["candidates"][0] = {
        **changed["candidates"][0],
        "reading": {**changed["candidates"][0]["reading"], "name": "Lidl"},
    }
    assert _codes_of(StopCandidates.model_validate(changed)) == {"stop_reading_changed"}
    # A candidate left out.
    dropped = {**data, "candidates": data["candidates"][:1]}
    assert _codes_of(StopCandidates.model_validate(dropped)) == {"stop_candidate_missing"}
    # A candidate the version revised does not hold: a line it never read.
    extra = dict(data["candidates"][0])
    extra["reading"] = {**extra["reading"], "line": "a line resolve-stops never read"}
    extra["candidate_id"] = candidate_id(extra["reading"]["field"], extra["reading"]["line"])
    invented = {**data, "candidates": [*data["candidates"], extra]}
    assert _codes_of(StopCandidates.model_validate(invented)) == {"stop_candidate_unknown"}
    # Another request version or pass named in the draft.
    other = _edited(previous, 0, data["candidates"][0]["outcome"], places="places/places-002.json")
    assert _codes_of(other) == {"stop_candidates_draft_mismatch"}


# --- the rider's minutes (D-55) -------------------------------------


def test_the_riders_minutes_travel_with_the_candidate_and_an_absent_figure_stays_absent():
    places = [_place("Twierdza Srebrna Góra", 20.0, osm_id=1)]
    line = "two hours at the fortress"
    request = _request(mandatory=["Twierdza Srebrna Góra"], locked=[line])
    readings = [
        _reading("Twierdza Srebrna Góra", name="Twierdza Srebrna Góra"),
        _reading(line, field="locked_decisions", name="Twierdza Srebrna Góra", minutes=120),
    ]
    resolution = _one(readings, places, request=request)

    unstated, stated = resolution.candidates
    assert stated.reading.minutes == 120
    # Unknown is not zero: a line with no figure carries none.
    assert unstated.reading.minutes is None
    dumped = unstated.model_dump(mode="json")
    assert dumped["reading"]["minutes"] is None


def test_a_revision_cannot_adjust_the_riders_minutes():
    """D-90's rider row: nothing may adjust the rider's figure."""
    places = [_place("Twierdza", 20.0, osm_id=1)]
    line = "two hours at the fortress"
    request = _request(locked=[line])
    previous = StopCandidates(
        request_record="input/request-record-v1.json",
        places="places/places-001.json",
        window_km=4.0,
        candidates=resolve_stops(
            [_reading(line, field="locked_decisions", name="Twierdza", minutes=120)],
            request,
            places,
        ).candidates,
    )
    unchanged = revise_candidates(previous, previous, request, places)
    assert unchanged.candidates[0].reading.minutes == 120

    data = previous.model_dump(mode="json")
    data["candidates"][0]["reading"]["minutes"] = 45
    adjusted = revise_candidates(previous, StopCandidates.model_validate(data), request, places)
    assert _codes(adjusted) == {"stop_reading_changed"}
    assert adjusted.candidates == []


def test_a_settlement_is_no_stop_lines_match_until_a_town_line_is_read():
    """D-83: a town in ``name`` is no match; the agent reads it into ``settlement``."""
    places = [_place("Bielawa", 40.0, osm_id=1, category="settlement")]
    outcome = _one([_reading("stop in Bielawa", name="Bielawa")], places).candidates[0].outcome
    assert isinstance(outcome, UnresolvedResolution)
    assert outcome.considered == []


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
    from gpx_to_trip.resolve import stop_window_km

    stated = TripRequest(
        title="T",
        track="example/single-day.gpx",
        default_start_time="09:00",
        rider=RiderFacts(avg_speed_kmh=24.0),
    )
    default = stated.model_copy(update={"rider": RiderFacts()})

    assert stop_window_km(stated) == 6.0
    assert stop_window_km(default) == 4.0  # A-05's 16 km/h


# --- a decision carried across an edited line (D-55) ----------------


def _edited_lines(*lines_and_readings):
    """A new request version with these mandatory lines, beside the scenic one."""
    readings = [*lines_and_readings, _reading("somewhere scenic")]
    return _request(mandatory=[r.line for r in readings]), readings


_EDIT = {("mandatory_stops", "Biedronka"): "Biedronka, 10 min"}


def test_a_line_edited_only_in_its_minutes_keeps_its_settled_place():
    """A recorded run: "…; merge total 40min" dropped the lunch's place, and the stop fell back.

    The request's replaces names the edit (D-55); without it the old line is
    gone, and the decision with it, said.
    """
    _, places, previous = _decided_biedronka()
    request, readings = _edited_lines(_reading("Biedronka, 10 min", name="Biedronka", minutes=10))

    resolution = resolve_stops(readings, request, places, previous=previous, successors=_EDIT)

    edited = resolution.candidates[0]
    assert edited.decided and edited.outcome.osm_id == 2
    assert resolution.carried == [edited.candidate_id]
    (issue,) = [i for i in resolution.issues if i.code == "stop_decision_carried_across_edit"]
    assert issue.severity == "info"
    assert issue.detail["to"] == edited.candidate_id
    assert "stop_decision_not_carried" not in _codes(resolution)

    unnamed = resolve_stops(readings, request, places, previous=previous)
    assert unnamed.carried == []
    (issue,) = [i for i in unnamed.issues if i.code == "stop_decision_not_carried"]
    assert issue.detail["reason"].startswith("its line is not in this request version")


def test_an_edit_goes_to_the_line_replaces_names_beside_one_sharing_its_place():
    """Two lines reading one place no longer drop the decision: replaces says which is the edit."""
    _, places, previous = _decided_biedronka()
    request, readings = _edited_lines(
        _reading("Biedronka, 10 min", name="Biedronka", minutes=10),
        _reading("Biedronka again on the way", name="Biedronka"),
    )

    resolution = resolve_stops(readings, request, places, previous=previous, successors=_EDIT)

    assert resolution.carried == [resolution.candidates[0].candidate_id]
    assert not resolution.candidates[1].decided


def test_an_edit_that_moves_the_place_drops_the_decision():
    """Runs 1 and 3: each decided line later edited also named another place."""
    _, places, previous = _decided_biedronka()
    request, readings = _edited_lines(
        _reading("Biedronka, 10 min", name="Biedronka", at_km=64.2, minutes=10)
    )

    resolution = resolve_stops(readings, request, places, previous=previous, successors=_EDIT)

    assert resolution.carried == []
    (issue,) = [i for i in resolution.issues if i.code == "stop_decision_not_carried"]
    assert issue.detail["reason"] == "its line was read differently this time"


def test_the_same_line_read_with_new_minutes_keeps_its_place_too():
    request, places, previous = _decided_biedronka()
    readings = [c.reading for c in previous.candidates]
    readings[0] = readings[0].model_copy(update={"minutes": 10})

    resolution = resolve_stops(readings, request, places, previous=previous)

    assert resolution.candidates[0].decided and resolution.candidates[0].outcome.osm_id == 2


def test_a_line_whose_settlement_changed_drops_its_decision():
    _, places, previous = _decided_biedronka()
    request, readings = _edited_lines(
        _reading("Biedronka in Bielawa", name="Biedronka", settlement="Bielawa")
    )

    resolution = resolve_stops(readings, request, places, previous=previous)

    assert resolution.carried == []
    (issue,) = [i for i in resolution.issues if i.code == "stop_decision_not_carried"]
    assert "settle-stop" in issue.message and "save-stop-candidates" not in issue.message


def test_sourced_minutes_must_cite_a_source_the_run_holds():
    reading = _reading("Fort, 40 min", minutes=40, minutes_source_ids=["w-1", "osm-food-1"])

    (issue,) = minutes_source_issues([reading], held={"osm-food-1"})

    assert issue.code == "minutes_source_not_recorded"
    assert issue.detail["readings"] == [{"line": "Fort, 40 min", "source_ids": ["w-1"]}]
    assert minutes_source_issues([reading], held={"w-1", "osm-food-1"}) == []


def test_settling_names_one_place_of_the_pass_or_refuses():
    both = [
        _place("Rynek", 5.0, osm_id=7, category="food"),
        _place("Rynek", 5.0, osm_id=7, category="supplies"),
    ]

    assert parse_place_ref("way/12") == ("way", 12)
    with pytest.raises(Refusal) as invalid:
        parse_place_ref("node/x")
    assert invalid.value.code == "settle_place_invalid"
    with pytest.raises(Refusal) as ambiguous:
        settled_outcome(place=("node", 7), position=None, category=None, places=both, pass_name="p")
    assert ambiguous.value.code == "settle_place_ambiguous"
    with pytest.raises(Refusal) as absent:
        settled_outcome(place=("node", 8), position=None, category=None, places=both, pass_name="p")
    assert absent.value.code == "stop_place_not_in_pass"
    outcome = settled_outcome(
        place=("node", 7), position=None, category="food", places=both, pass_name="p"
    )
    assert (outcome.category, outcome.at_km) == ("food", 5.0)
    with pytest.raises(Refusal) as stray:
        settled_outcome(place=None, position=3.0, category="food", places=[], pass_name="p")
    assert stray.value.code == "settle_category_without_place"
    assert (
        settled_outcome(place=None, position=3.0, category=None, places=[], pass_name="p").at_km
        == 3.0
    )


def test_a_settled_version_changes_one_outcome_and_reports_it():
    places = [_place("Fort", 12.0, osm_id=1)]
    resolution = _one([_reading("Fort", name="Fort", at_km=12.0)], places)
    previous = StopCandidates(
        request_record="r", places="p", window_km=None, candidates=resolution.candidates
    )
    (candidate,) = previous.candidates

    draft = settled(previous, candidate.candidate_id, PositionResolution(at_km=13.0), "v1")

    assert revised_ids(previous, draft.candidates) == [candidate.candidate_id]
    with pytest.raises(Refusal) as missing:
        settled(previous, "nope", PositionResolution(at_km=13.0), "v1")
    assert missing.value.code == "stop_candidate_not_found"


def test_a_lock_on_a_stop_line_is_one_stop_read_once():
    """D-72: "exactly lock that" of a proposed stop is a lock identical to its line."""
    line = "Fort Ostróg, 10 min"
    request = _request(mandatory=[line], locked=[line])
    places = [_place("Fort Ostróg", 17.8, osm_id=5, category="attraction")]
    stop = _reading(line, name="Fort Ostróg")

    resolution = resolve_stops([stop], request, places)

    assert not resolution.refused
    assert [c.reading.field for c in resolution.candidates] == ["mandatory_stops"]

    twice = resolve_stops(
        [stop, _reading(line, field="locked_decisions", name="Fort Ostróg")], request, places
    )
    assert twice.refused and twice.candidates == []
    assert _codes(twice) == {"stop_lock_read_twice"}
