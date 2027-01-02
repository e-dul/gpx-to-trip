"""The response envelope shared by every tool.

Every subcommand returns this same shape, so a caller reads the status, the
summary message, and anything needing attention from the same place regardless
of which tool it called.

``status`` says whether something is wrong. The exit code says what kind:
a bad call exits 1, checks that ran and failed exit 3.

:meth:`Result.from_issues` derives both from the issues rather than taking them
as arguments, so a result cannot report success while carrying an error.
:meth:`Result.input_error` is the one path that sets them directly, because a
call that could not be carried out has no checks to derive them from.

``Issue(code, severity, message, detail)`` is the one wire format for the three
things a caller may need to act on -- a data-quality finding from ``route``, a
constraint violation from ``day.load``, a failed check from ``validate`` -- so
one vocabulary reads the whole package.

The one distinction the three statuses cannot express is a bad call against a
failed check, since both are ``error``: ``Result.input_error`` marks the
former, which is what sets exit 1 instead of 3.

``Refusal`` is how a core function refuses an input it was handed, with the
stable code that call's envelope carries: the command line's ``main`` turns it
into ``Result.input_error`` under the command's name. It subclasses
``ValueError``, so a caller outside the command line reads it as bad input.

The report's records sit here too: ``StopRow``, ``DayContent`` and
``StopCounts``, what a rider reads of a day and of a plan's stops.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Literal, get_args

Severity = Literal["info", "warning", "error"]
Status = Literal["ok", "warning", "error"]

EXIT_OK = 0
EXIT_INPUT_ERROR = 1
EXIT_CHECKS_FAILED = 3

# Ordered least to most grave, derived from the type so that the severities are
# written down in exactly one place.
SEVERITIES: tuple[Severity, ...] = get_args(Severity)


@dataclass(frozen=True)
class Issue:
    """One thing worth the caller's attention.

    The single wire format for data-quality findings, constraint violations, and
    failed checks, so a caller needs only one vocabulary.

    ``info`` is a note that needs no action. ``warning`` needs an explanation
    but does not invalidate the result. ``error`` means the result is not usable
    as it stands.
    """

    code: str
    severity: Severity
    message: str
    detail: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """The issue as it appears in the response.

        ``detail`` is left out when empty, so an issue with nothing extra to
        say stays a three-line object.
        """
        data: dict[str, Any] = {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
        }
        if self.detail:
            data["detail"] = self.detail
        return data


def worst_severity(issues: list[Issue]) -> Severity | None:
    """The gravest severity present, or None when there are no issues."""
    if not issues:
        return None
    return max((issue.severity for issue in issues), key=SEVERITIES.index)


def status_for(issues: list[Issue]) -> Status:
    """The overall status implied by ``issues``.

    No issues at all, or notes alone, means nothing is wrong. Every other
    severity is already the name of its own status.
    """
    worst = worst_severity(issues)
    if worst is None or worst == "info":
        return "ok"
    return worst


def count_phrase(issues: list[Issue]) -> str:
    """A short count of the issues needing attention, for the message line."""
    parts = []
    for severity in reversed(SEVERITIES):
        if severity == "info":
            continue
        count = sum(1 for issue in issues if issue.severity == severity)
        if count:
            parts.append(f"{count} {severity}" + ("s" if count > 1 else ""))
    return ", ".join(parts)


class Refusable:
    """A review or a resolution whose ``issues`` decide whether it is saved.

    A mixin with no fields: the record declares ``issues``, and one error
    among them refuses it.
    """

    issues: list[Issue]

    @property
    def refused(self) -> bool:
        """Whether anything found makes the record unsaveable."""
        return any(issue.severity == "error" for issue in self.issues)


@dataclass(frozen=True)
class Result:
    """What a subcommand returns, ready to be serialised as the response."""

    command: str
    status: Status
    message: str
    data: dict[str, Any] | None
    issues: list[Issue]
    exit_code: int
    # Which run this call was recorded in, from the manifest's own ``run_id``,
    # or None where the call named no run. It is in the envelope rather than in
    # one command's data because every response that names a document names it
    # by a path, and a path alone leaves a reader who did not make the call
    # unable to say which run it belongs to. Set in one place, after the
    # handler returns, so no handler can forget it.
    run_id: str | None = None
    # The steps a call ran where it ran several, for its event alone: each
    # one's command, status, exit code, time and issue codes (D-122). Not part
    # of the envelope, whose keys are the same for every command.
    steps: list[dict[str, Any]] | None = None

    def to_dict(self) -> dict[str, Any]:
        """The response body.

        The outcome comes first -- status, command, the run, message -- so a
        reader sees what happened, and where, before the payload.
        """
        return {
            "status": self.status,
            "command": self.command,
            "run_id": self.run_id,
            "message": self.message,
            "data": self.data,
            "issues": [issue.to_dict() for issue in self.issues],
        }

    def in_run(self, run_id: str | None) -> Result:
        """The same result, saying which run the call was recorded in."""
        return replace(self, run_id=run_id)

    @classmethod
    def ok(
        cls,
        command: str,
        message: str,
        data: dict[str, Any] | None = None,
        run_id: str | None = None,
    ) -> Result:
        """A result with nothing needing attention."""
        return cls.from_issues(command, message, data, [], run_id=run_id)

    @classmethod
    def from_issues(
        cls,
        command: str,
        message: str,
        data: dict[str, Any] | None,
        issues: list[Issue],
        run_id: str | None = None,
    ) -> Result:
        """Build a result whose status and exit code follow from ``issues``.

        ``message`` gains a count of anything needing attention, so the summary
        line cannot read as a clean run while issues are attached.

        An error here means the checks ran and did not pass, which is distinct
        from the call itself being wrong. Use :meth:`input_error` for that.
        """
        status = status_for(issues)

        phrase = count_phrase(issues)
        if phrase:
            message = f"{message} ({phrase})"

        return cls(
            command=command,
            status=status,
            message=message,
            data=data,
            issues=issues,
            exit_code=EXIT_CHECKS_FAILED if status == "error" else EXIT_OK,
            run_id=run_id,
        )

    @classmethod
    def input_error(
        cls,
        command: str,
        code: str,
        message: str,
        detail: dict[str, Any] | None = None,
        run_id: str | None = None,
    ) -> Result:
        """A call that could not be carried out: bad arguments, input, or I/O.

        The status is always ``error`` and the exit code always
        :data:`EXIT_INPUT_ERROR`, since there are no checks to derive them from.

        ``code`` is a stable identifier a caller can branch on, rather than the
        name of whichever exception happened to be raised.
        """
        return cls(
            command=command,
            status="error",
            message=message,
            data=None,
            issues=[Issue(code=code, severity="error", message=message, detail=detail or {})],
            exit_code=EXIT_INPUT_ERROR,
            run_id=run_id,
        )


class Refusal(ValueError):
    """A refused input, carrying the code and detail of the ``input_error`` it becomes.

    The closest existing type is ``Issue``, which a check returns among others;
    a refusal stops the call, so it is raised, and the one issue it becomes is
    built by ``Result.input_error`` and nowhere else.
    """

    def __init__(self, code: str, message: str, detail: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail or {}
