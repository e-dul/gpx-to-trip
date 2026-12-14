"""The outcome of a plan check and of all of them.

``CheckResult`` keeps the vocabulary of ``pass``, ``warn`` or ``fail`` because a
check reports an outcome, which ``Issue``'s severities have no word for;
``to_issue()`` maps across for the response, ``report.issues()`` drops the
passing ones, and ``to_dict()`` leaves out the overall status the envelope
already carries.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from gpx_to_trip.types.result import Issue, Severity

CheckStatus = Literal["pass", "warn", "fail"]


# A check reports an outcome; an issue reports a gravity. The two vocabularies
# do not line up on their own, so the mapping is explicit. A passing check maps
# to a note, but :meth:`ValidationReport.issues` drops it: it belongs in the
# full report, not in what needs attention.
_SEVERITY_FOR_STATUS: dict[CheckStatus, Severity] = {
    "pass": "info",
    "warn": "warning",
    "fail": "error",
}


@dataclass(frozen=True)
class CheckResult:
    """The outcome of one validation check."""

    code: str
    status: CheckStatus
    message: str
    detail: dict[str, Any] = field(default_factory=dict)

    def to_issue(self) -> Issue:
        """This check as an issue, for the response envelope.

        Converts any status, including ``pass``. Filtering passing checks out
        is :meth:`ValidationReport.issues`' job, not this one's.
        """
        return Issue(
            code=self.code,
            severity=_SEVERITY_FOR_STATUS[self.status],
            message=self.message,
            detail=self.detail,
        )


@dataclass(frozen=True)
class ValidationReport:
    """The combined outcome of validating one plan."""

    status: CheckStatus
    checks: list[CheckResult]
    # §7's figures per day beside the checks, no verdict (D-108): what
    # ``day_figures.trip_figures`` gives, keyed ``days`` and ``lines_on_no_day``.
    figures: dict[str, Any] = field(default_factory=dict)

    @property
    def failed(self) -> bool:
        return self.status == "fail"

    def to_dict(self) -> dict[str, Any]:
        """The full check report, including the checks that passed.

        The overall status is left out: the response envelope carries it, and
        repeating it here in a second vocabulary invites the two to disagree.
        Each check is keyed ``check`` and ``outcome`` on the wire, the words the
        project uses for them: ``status`` beside the envelope's own ``status``
        read as the envelope's, and a recorded run read neither name nor
        outcome out of a list keyed ``code``. §7's figures follow the checks.
        """
        return {
            **self.figures,
            "checks": [
                {
                    "check": check.code,
                    "outcome": check.status,
                    "message": check.message,
                    "detail": check.detail,
                }
                for check in self.checks
            ],
        }

    def issues(self) -> list[Issue]:
        """The checks needing attention. Passing checks stay in the report."""
        return [check.to_issue() for check in self.checks if check.status != "pass"]
