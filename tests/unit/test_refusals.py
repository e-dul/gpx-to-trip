"""``refusals.attempted``: what a command or a step raised, as the result its caller reads."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from gpx_to_trip.gpx_io import GpxError
from gpx_to_trip.models.request_change import RequestChange
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.recorded import RecordingMissing
from gpx_to_trip.refusals import attempted, shape_problems
from gpx_to_trip.runs import RunClosedError
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, Refusal, Result


def _misshapen() -> ValidationError:
    with pytest.raises(ValidationError) as caught:
        RequestChange.model_validate({"unknown": 1})
    return caught.value


@pytest.mark.parametrize(
    ("raised", "code"),
    [
        (GpxError("no track"), "invalid_gpx"),
        (Refusal("day_not_found", "No day 9."), "day_not_found"),
        (_misshapen(), "invalid_plan"),
        (FileNotFoundError("gone"), "not_found"),
        (FileExistsError("there"), "target_exists"),
        (RunClosedError("closed"), "run_closed"),
        (RecordingMissing("overpass", "key", 0, Path("recordings")), "recording_missing"),
        (PermissionError("read-only"), "io_error"),
        (ValueError("bad"), "invalid_input"),
    ],
)
def test_what_a_call_raised_is_a_refusal_under_the_commands_name(raised, code):
    """The specific classes first: most of these are ValueErrors or OSErrors too."""

    def call() -> Result:
        raise raised

    result = attempted("save-plan", call)

    assert (result.command, result.exit_code, result.data) == ("save-plan", EXIT_INPUT_ERROR, None)
    assert [issue.code for issue in result.issues] == [code]


def test_a_fault_of_the_code_is_not_hidden_and_a_result_is_returned_as_it_is():
    done = Result.ok("save-plan", "Saved.")
    assert attempted("save-plan", lambda: done) is done
    with pytest.raises(KeyError):
        attempted("save-plan", lambda: {}["missing"])


def _problems(model, document) -> str:
    with pytest.raises(ValidationError) as caught:
        model.model_validate(document)
    return shape_problems(caught.value)


def test_a_misshapen_draft_is_told_each_field_and_no_library_text():
    """D-92: the writer mends the draft from the sentence, with no look at the schema."""
    line = {"field": "mandatory_stops", "line": "x" * 400, "position": 3}
    told = _problems(RequestChange, {"readngs": [], "settled": [line], "rank_days": ["one"]})

    assert "readngs: Extra inputs are not permitted" in told
    assert "settled.0.line: String should have at most 300 characters (given 400 " in told
    assert "rank_days.0: " in told and "(given 'one')" in told
    assert "pydantic" not in told and "type=" not in told and "\n" not in told


def test_a_missing_field_is_named_and_a_long_list_of_problems_is_counted():
    assert "day: Field required" in _problems(ResearchPlan, {"topics": []})
    told = _problems(RequestChange, {"rank_days": [0] * 25})
    assert told.count("rank_days.") == 20 and told.endswith("; and 5 more")


def test_a_draft_that_is_not_json_is_told_where():
    with pytest.raises(ValidationError) as caught:
        RequestChange.model_validate_json('{"settled": [}')
    assert shape_problems(caught.value).startswith("Invalid JSON: ")
