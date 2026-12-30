"""``refusals.attempted``: what a command or a step raised, as the result its caller reads."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from gpx_to_trip.gpx_io import GpxError
from gpx_to_trip.models.request_change import RequestChange
from gpx_to_trip.recorded import RecordingMissing
from gpx_to_trip.refusals import attempted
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
