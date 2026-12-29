"""What a report cannot stand on: no saved plan, or a plan version with no verdict that passed (D-66).

``recorded_verdict`` reads a recorded validation into what the report uses of
it: its status, §7's figures (D-108) and a partial result's gap (D-57).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from gpx_to_trip.types.result import Issue


def report_issues(
    run_path: str,
    plan_relative: str | None,
    plan_version: int | None,
    validation: Mapping[str, Any] | None,
) -> list[Issue]:
    """No saved plan to name, or a plan version whose checks are not behind the report (D-66).

    ``validation`` is the newest recorded verdict on the plan, its ``status``
    None where it could not be read: read as no usable verdict, never a pass.
    """
    if plan_version is None or plan_relative is None:
        return [
            Issue(
                code="report_names_no_plan",
                severity="warning",
                message=(
                    "This run holds no saved plan, so the report's header names no plan "
                    "version and no document any figure in it could be traced to. Save "
                    "the plan first where there is one to save."
                ),
                detail={"run": run_path},
            )
        ]
    if validation is not None and validation["status"] in ("pass", "warn"):
        return []
    found = (
        "no recorded validation"
        if validation is None
        else f"a validation that did not pass ({validation['path']}, "
        f"status {validation['status'] or 'unreadable'})"
    )
    return [
        Issue(
            code="report_plan_unvalidated",
            severity="warning",
            message=(
                f"The report names plan version {plan_version}, which has {found}. Its checks "
                f"are not behind this report. Run validate-plan on {plan_relative} with --run, "
                "and save the report again. A plan failing only a hard limit the rider kept "
                "is a partial result: the report's header names its gap (D-57)."
            ),
            detail={"plan": plan_relative, "validation": dict(validation) if validation else None},
        )
    ]


def recorded_verdict(path: str, recorded: Mapping[str, Any]) -> dict[str, Any]:
    """What the report reads of a recorded validation, saved at ``path``.

    ``recorded`` is empty where the document could not be read, which is no
    usable verdict and never a pass.
    """
    return {
        "path": path,
        "status": recorded.get("status"),
        # §7's figures, as the checks read them (D-108); None in a verdict without them.
        "figures": {key: recorded.get(key) for key in ("days", "lines_on_no_day")}
        if recorded.get("days") is not None
        else None,
        # A partial result's gap: the hard limits the plan breaks (D-57).
        "over_limits": next(
            (
                list((check.get("detail") or {}).get("violations") or [])
                for check in recorded.get("checks") or []
                if check.get("check") == "hard_limits_respected" and check.get("outcome") == "fail"
            ),
            [],
        ),
    }
