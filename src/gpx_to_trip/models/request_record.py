"""The request's record: where each value came from, the amendments and the locks (§1).

A `TripRequest` cannot say which of its values the rider gave. `RequestRecord`
carries it beside them: what the rider said for each field (`stated`), each
list item's own words (`quotes`), what was worked out and from what
(`derived`), what was assumed and why, and the locks the rider released. A
correction is a `RequestAmendment` to the version before, never a whole new
record (D-42, D-72).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, ValidationInfo, field_validator, model_validator

from gpx_to_trip.models.base import OneLine, OneLineList, StrictModel, _bounded_lines, _bounded_text
from gpx_to_trip.models.request import (
    DailyLimits,
    DayTerms,
    RiderFacts,
    RiderPreferences,
    TripRequest,
)

# The request fields a provenance key may reach one level into, as in
# 'limits.max_day_duration_h' or 'preferences.interests': the ones holding
# several values the rider states separately.
NESTED_REQUEST_FIELDS: dict[str, type[StrictModel]] = {
    "limits": DailyLimits,
    "rider": RiderFacts,
    "preferences": RiderPreferences,
}

# The request's list fields, each line quoted on its own in
# ``RequestRecord.quotes`` (D-42). A preference list is keyed one level into
# ``preferences``.
LIST_QUOTE_FIELDS: tuple[str, ...] = (
    "mandatory_stops",
    "locked_decisions",
    "preferences.stop_preferences",
    "preferences.interests",
)

# The request field holding each day's own values, accounted for by its path
# -- 'day_terms.2.start_time', 'day_terms.2.limits.max_finish_time' -- or by a
# prefix of it, a whole day or a day's whole limits.
DAY_TERMS = "day_terms"

# The fields a request from before 0.61.1 held its day values in, and where
# they went: a new save naming one is refused with the new path.
RENAMED_REQUEST_FIELDS: dict[str, str] = {
    "start_time_overrides": "day_terms.<day>.start_time",
    "spare_time_taken": "day_terms.<day>.spare_time_taken",
}

# The list fields whose line may be edited, its quotes carried by ``replaces``.
# A lock is never edited: a reworded lock is a release and a new lock (D-72).
ReplaceableField = Literal[
    "mandatory_stops", "preferences.stop_preferences", "preferences.interests"
]


def list_items(request: TripRequest, key: str) -> list[str]:
    """The lines of a list field a quote is keyed by."""
    head, _, sub = key.partition(".")
    return list(getattr(getattr(request, head), sub) if sub else getattr(request, head))


def day_key(key: str) -> tuple[int, str] | None:
    """A ``day_terms`` path as its day and the rest of it ('' for the whole day); None otherwise."""
    head, _, rest = key.partition(".")
    if head != DAY_TERMS or not rest:
        return None
    day, _, tail = rest.partition(".")
    return (int(day), tail) if day.isdigit() and int(day) > 0 else None


QuoteMap = dict[str, dict[str, list[str]]]


def _check_quotes(value: QuoteMap, account: str) -> QuoteMap:
    """A quote map names a list field, and each item carries quotes, none blank."""
    for key, items in value.items():
        if key not in LIST_QUOTE_FIELDS:
            raise ValueError(
                f"{account} names {key!r}, which is not a list field. Known: "
                f"{', '.join(LIST_QUOTE_FIELDS)}; any other field is quoted in stated."
            )
        for item, quotes in items.items():
            if not quotes:
                raise ValueError(f"{account}[{key!r}][{item!r}] holds no quote")
            for text in quotes:
                if not text.strip():
                    raise ValueError(f"{account}[{key!r}][{item!r}] holds an empty quote")
                _bounded_text(text, f"{account}[{key}]")
    return value


class LineReplacement(StrictModel):
    """A list line this version edits, naming the line of the previous version it replaces.

    The closest existing type is :class:`LockRelease`, a previous line named
    with the rider's words, and it cannot hold the invariant this exists for:
    **two lines of two versions that are one request**. Compared by text, an
    edited line is a line dropped and one added, and its earlier quotes and a
    stop decided for it go with the old text (a recorded run's meal line lost its
    quotes at v3 and v4). The words for the edit are the new line's quotes.
    """

    field: ReplaceableField = Field(description="The list field both lines are in.")
    line: OneLine = Field(description="The line as this version holds it, verbatim.")
    replaces: OneLine = Field(
        description="The previous version's line it edits, verbatim as that version held it."
    )


class Derivation(StrictModel):
    """A request value the agent worked out from the rider's words (D-69).

    The closest existing type is ``RequestRecord.stated``'s value, one quote per
    field, and it cannot hold the invariant this exists for: **the words and
    the step from them to the value, kept apart**. "Starting around 9:00" and
    "before train ~17:00h" are the rider's; 8 hours is the agent's arithmetic
    on them. Filed as a quote, the figure reads as the rider's own; filed as an
    assumption, it reads as the agent's guess. It is neither.
    """

    from_words: list[str] = Field(
        min_length=1,
        description="The rider's own words the value was worked out from, each quoted.",
    )
    reasoning: str = Field(
        min_length=1,
        description="How the value follows from those words, in one sentence.",
    )

    @field_validator("from_words")
    @classmethod
    def _check_quotes(cls, value: list[str]) -> list[str]:
        for text in value:
            if not text.strip():
                raise ValueError("a quote in from_words is empty")
            _bounded_text(text, "derived.from_words")
        return value

    @field_validator("reasoning")
    @classmethod
    def _check_reasoning(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("reasoning is empty: a derivation says how the value follows")
        _bounded_text(value, "derived.reasoning")
        return value


class LockRelease(StrictModel):
    """A locked decision the rider gave up, with their words giving it up (D-72).

    The closest existing type is ``RequestRecord.stated``'s value, a quote per
    request field, and it cannot hold the invariant this exists for: **a lock
    that is absent from this version and present in the one before, named with
    the words that removed it**. A quote accounts for a value the request
    carries; a released lock is one it no longer carries, so there is no field
    left for a quote to sit under.
    """

    line: OneLine = Field(
        description="The locked_decisions line released, verbatim as the previous version held it."
    )
    words: str = Field(
        min_length=1,
        description="The rider's own words releasing it, quoted rather than paraphrased.",
    )

    @field_validator("words")
    @classmethod
    def _check_words(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("words is empty: a lock is released by the rider, in their words")
        _bounded_text(value, "released.words")
        return value


class RequestAmendment(StrictModel):
    """A correction to the run's newest request record: the fields it changes, and why.

    The closest existing type is :class:`RequestRecord`, and it cannot hold the
    invariant this exists for: **a partial request, whose every changed value
    carries its own provenance**. A whole record restates what did not change,
    and a recorded run made each correction by loading the previous record
    and editing it: ``notes`` grew by concatenation, and a quote the correction
    made false survived beside the new value. Here a field not named is carried
    verbatim, a field named is replaced -- ``limits``, ``rider`` and
    ``preferences`` one level into them -- and ``save-request --amend`` refuses a changed value whose
    words are not in the amendment, so an old quote never covers a new figure.
    """

    request: dict[str, Any] = Field(
        description=(
            "The request fields this correction changes, each with its whole new value; "
            "limits, rider and preferences take only the keys that change. A field not named keeps the "
            "previous version's value. null or an empty list clears a field."
        )
    )
    stated: dict[str, str] = Field(
        default_factory=dict, description="As RequestRecord.stated, for the changed fields."
    )
    assumed: dict[str, str] = Field(
        default_factory=dict, description="As RequestRecord.assumed, for the changed fields."
    )
    derived: dict[str, Derivation] = Field(
        default_factory=dict, description="As RequestRecord.derived, for the changed fields."
    )
    open_questions: OneLineList | None = Field(
        default=None,
        description="The open questions now, replacing the previous list; null keeps it.",
    )
    released: list[LockRelease] = Field(
        default_factory=list, description="As RequestRecord.released (D-72)."
    )
    quotes: QuoteMap = Field(
        default_factory=dict,
        description=(
            "As RequestRecord.quotes, the new words only: each is appended to its item's "
            "quotes, which an unchanged item and an edited one named in replaces carry over. "
            "A new or edited item needs words here."
        ),
    )
    replaces: list[LineReplacement] = Field(
        default_factory=list, description="As RequestRecord.replaces (D-42)."
    )
    source: str | None = Field(
        default=None,
        description="Where the correction's words arrived; null keeps the previous source.",
    )

    @field_validator("quotes")
    @classmethod
    def _check_quote_map(cls, value: QuoteMap) -> QuoteMap:
        return _check_quotes(value, "quotes")


def _check_day_key(key: str, account: str) -> None:
    """A ``day_terms`` key names a day, a field of it, or one of a day's limits."""
    parsed = day_key(key)
    tail = parsed[1] if parsed else None
    field, _, sub = (tail or "").partition(".")
    if parsed is not None and (
        not tail
        or (not sub and field in DayTerms.model_fields)
        or (field == "limits" and sub in DailyLimits.model_fields)
    ):
        return
    raise ValueError(
        f"{account} names {key!r}, which is not a path into a day's terms. A day's value "
        "is named by its day and field: 'day_terms.2.start_time', "
        "'day_terms.2.limits.max_finish_time', or the whole day, 'day_terms.2'."
    )


def _check_request_key(key: str, account: str) -> None:
    """A provenance key names a request field, one level into a nested one, or a day's value."""
    if key.startswith(f"{DAY_TERMS}."):
        _check_day_key(key, account)
        return
    field, _, sub = key.partition(".")
    if field not in TripRequest.model_fields:
        raise ValueError(
            f"{account} names {key!r}, which is not a request field. "
            f"Known: {', '.join(sorted(TripRequest.model_fields))}."
        )
    if not sub:
        return
    nested = NESTED_REQUEST_FIELDS.get(field)
    if nested is None or sub not in nested.model_fields:
        known = ", ".join(
            f"{name}.{inner}"
            for name, model in NESTED_REQUEST_FIELDS.items()
            for inner in model.model_fields
        )
        raise ValueError(
            f"{account} names {key!r}, which is not a field one level into a request "
            f"field. Known: {known}."
        )


class RequestRecord(StrictModel):
    """The request as §1 established it, with where every value came from.

    A rider does not write JSON. §1 takes "the user's own words" and the agent
    turns them into a request, which leaves one question that matters more than
    the structure: which of these values did the rider actually give? A limit
    the agent supplied and a limit the rider stated read identically in a
    `TripRequest`, and the whole of §1 is the instruction not to plan around a
    silence.

    So every field the request sets is accounted for here -- quoted in
    ``stated``, labelled in ``assumed``, or worked out from the rider's words
    in ``derived`` -- and `save-request` refuses a record that leaves one
    unaccounted. That turns "the agent did not invent a limit" from a promise
    into a check (D-42, D-69).
    """

    request: TripRequest
    stated: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Request field name -- or one level into limits, rider or preferences, as in "
            "'preferences.interests' -- to the rider's own words it came from, quoted rather "
            "than paraphrased."
        ),
    )
    assumed: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Request field name, or a dotted key as in 'stated', to why this value was "
            "assumed; it becomes a labelled assumption of the plan (R-03, A-11)."
        ),
    )
    derived: dict[str, Derivation] = Field(
        default_factory=dict,
        description=(
            "Request field name -- or one level into limits, rider or preferences, as in "
            "'limits.max_day_duration_h' -- to the rider's words a value was worked out from "
            "and how (D-69): '09:00 start' and 'train ~17:00' give an 8 h day. A dotted "
            "key accounts for that one value, ahead of a quote for the whole field."
        ),
    )
    open_questions: OneLineList = Field(
        default_factory=list,
        description=(
            "What the rider still has to answer. It travels into the plan, never settled by "
            "the planner."
        ),
    )
    source: str | None = Field(
        default=None,
        description=(
            "Where the rider's words arrived: a conversation, a message, a file they wrote."
        ),
    )
    released: list[LockRelease] = Field(
        default_factory=list,
        description=(
            "Each locked_decisions line of the run's previous request version that this one "
            "no longer carries, with the rider's words releasing it. save-request refuses a "
            "version that drops a lock without naming it here (D-72)."
        ),
    )
    quotes: QuoteMap = Field(
        default_factory=dict,
        description=(
            "Each list field -- mandatory_stops, locked_decisions, "
            "preferences.stop_preferences, preferences.interests -- to "
            "each of its items, verbatim, to the rider's words for that item in the order "
            "they were said: the question asked and the reply included. A list field is "
            "quoted here, item by item, never in stated (D-42)."
        ),
    )
    replaces: list[LineReplacement] = Field(
        default_factory=list,
        description=(
            "Each line this version edits, with the previous version's line it replaces: "
            "its quotes and a stop decided for it follow the edit (D-42, D-55)."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _zone_key_into_stretches(cls, data: Any) -> Any:
        """A record from before 0.38.0 accounts for ``time_zone``: it accounts for ``stretches``."""
        if not isinstance(data, dict):
            return data
        data = dict(data)
        for account in ("stated", "assumed", "derived"):
            held = data.get(account)
            if isinstance(held, dict) and "time_zone" in held and "stretches" not in held:
                data[account] = {
                    ("stretches" if key == "time_zone" else key): value
                    for key, value in held.items()
                }
        return data

    @model_validator(mode="before")
    @classmethod
    def _day_values_into_day_terms(cls, data: Any) -> Any:
        """A record from before 0.61.1 accounts for its day values under their old fields.

        A day's start was quoted in ``quotes['start_time_overrides']`` by the
        day as text: its words become ``stated['day_terms.<day>.start_time']``,
        several joined in the order they were said. A key naming
        ``start_time_overrides`` whole becomes one per day it held. A key for
        ``spare_time_taken`` is dropped: each entry quotes the rider itself.
        """
        if not isinstance(data, dict):
            return data
        data = dict(data)
        request = data.get("request")
        held = request.get("start_time_overrides") if isinstance(request, dict) else None
        days = [str(day) for day in (held or {})]
        for account in ("stated", "assumed", "derived"):
            values = data.get(account)
            if not isinstance(values, dict) or not (
                "start_time_overrides" in values or "spare_time_taken" in values
            ):
                continue
            values = dict(values)
            values.pop("spare_time_taken", None)
            whole = values.pop("start_time_overrides", None)
            if whole is not None:
                for day in days:
                    values.setdefault(f"{DAY_TERMS}.{day}.start_time", whole)
            data[account] = values
        quotes = data.get("quotes")
        if isinstance(quotes, dict) and "start_time_overrides" in quotes:
            quotes = dict(quotes)
            stated = dict(data.get("stated") or {})
            for day, words in (quotes.pop("start_time_overrides") or {}).items():
                if words:
                    stated.setdefault(f"{DAY_TERMS}.{day}.start_time", " / ".join(words))
            data["quotes"], data["stated"] = quotes, stated
        return data

    @field_validator("stated", "assumed")
    @classmethod
    def _check_provenance(cls, value: dict[str, str], info: ValidationInfo) -> dict[str, str]:
        for field, text in value.items():
            _check_request_key(field, str(info.field_name))
            if not text.strip():
                raise ValueError(
                    f"{info.field_name}[{field!r}] is empty. A field is accounted for by "
                    "what the rider said or by why it was assumed, never by a blank."
                )
            _bounded_text(text, f"{info.field_name}[{field}]")
        return value

    @field_validator("quotes")
    @classmethod
    def _check_quote_map(cls, value: QuoteMap) -> QuoteMap:
        return _check_quotes(value, "quotes")

    @field_validator("derived")
    @classmethod
    def _check_derived_keys(cls, value: dict[str, Derivation]) -> dict[str, Derivation]:
        for key in value:
            _check_request_key(key, "derived")
        return value

    @field_validator("open_questions")
    @classmethod
    def _check_questions(cls, value: list[str]) -> list[str]:
        return _bounded_lines(value, "open_questions")
