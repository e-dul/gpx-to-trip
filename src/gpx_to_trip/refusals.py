"""What a call raises, turned into the ``Result`` that says why it was refused.

One mapping for a command and for a step run inside another call, so a step
refused in a chain carries the code its own command gives
(docs/development/tools.md § *How a command is built* lists the codes).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from pydantic import ValidationError

from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS
from gpx_to_trip.gpx_io import GpxError
from gpx_to_trip.recorded import RecordingMissing
from gpx_to_trip.runs import RunClosedError
from gpx_to_trip.types.result import Refusal, Result

# A wrong value is quoted up to this length; a longer text is told by its length.
_QUOTED_CHARS = 60


def attempted(command: str, call: Callable[[], Result]) -> Result:
    """``call``'s result, or the refusal under ``command`` of what it raised."""
    try:
        return call()
    except GpxError as exc:
        return Result.input_error(command, "invalid_gpx", str(exc))
    except Refusal as exc:
        return Result.input_error(command, exc.code, exc.message, exc.detail)
    except ValidationError as exc:
        return Result.input_error(
            command,
            "invalid_plan",
            f"The input does not match the expected structure: {shape_problems(exc)}",
        )
    except FileNotFoundError as exc:
        return Result.input_error(command, "not_found", str(exc))
    except FileExistsError as exc:
        return Result.input_error(command, "target_exists", str(exc))
    except RunClosedError as exc:
        # Refused at the write (D-47), so the envelope says which rule stopped
        # it rather than reporting a generic bad input.
        return Result.input_error(command, "run_closed", str(exc))
    except RecordingMissing as exc:
        # A hole in a test's recordings, never a failed category or fetch (D-100).
        return Result.input_error(
            command,
            "recording_missing",
            str(exc),
            detail={"service": exc.service, "recordings": str(exc.directory)},
        )
    except OSError as exc:
        # Unwritable directories, full disks, read-only filesystems. Without
        # this the process would exit on a traceback and print no JSON at all.
        return Result.input_error(command, "io_error", str(exc))
    except ValueError as exc:
        return Result.input_error(command, "invalid_input", str(exc))


def unread(exc: Exception) -> str:
    """Why a document could not be read: its fields' problems, or what the read raised."""
    return shape_problems(exc) if isinstance(exc, ValidationError) else str(exc)


def shape_problems(exc: ValidationError) -> str:
    """Each field a document got wrong and how, by its path in the document, in one sentence.

    The writer mends the document from it, so it leaves out the library's
    links and type names. A value is quoted where it is short, and a text's
    length given where it is not.
    """
    errors = exc.errors(include_url=False)
    told = []
    for error in errors[:MAX_REPORTED_ITEMS]:
        path = ".".join(str(step) for step in error["loc"])
        told.append(f"{path}: {error['msg']}{_given(error)}" if path else error["msg"])
    if len(errors) > len(told):
        told.append(f"and {len(errors) - len(told)} more")
    return "; ".join(told)


def _given(error: Mapping[str, Any]) -> str:
    value = error.get("input")
    if error["type"] == "missing" or not isinstance(value, str | int | float):
        return ""
    if isinstance(value, str) and len(value) > _QUOTED_CHARS:
        return f" (given {len(value)} characters)"
    return f" (given {value!r})"
