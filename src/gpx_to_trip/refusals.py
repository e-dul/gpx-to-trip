"""What a call raises, turned into the ``Result`` that says why it was refused.

One mapping for a command and for a step run inside another call, so a step
refused in a chain carries the code its own command gives
(docs/development/tools.md § *How a command is built* lists the codes).
"""

from __future__ import annotations

from collections.abc import Callable

from pydantic import ValidationError

from gpx_to_trip.gpx_io import GpxError
from gpx_to_trip.recorded import RecordingMissing
from gpx_to_trip.runs import RunClosedError
from gpx_to_trip.types.result import Refusal, Result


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
            f"The input does not match the expected structure: {exc}",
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
