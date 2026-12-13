"""What every model shares: ``StrictModel``, the text bounds and their validators (D-18), and the vocabularies the other topics name."""

from __future__ import annotations

import inspect
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)

from gpx_to_trip.constants.places import (
    ATTRACTION_CLASSES,
    CATEGORIES,
    MINOR_KIND_NAMES,
    ON_DEMAND,
    SETTLEMENT_RANKS,
)

StopKind = Literal["attraction", "food", "water", "resupply", "rest", "meal", "other"]
# Which part of the day a stop is in, and so which time it counts in (D-39,
# D-107): a break inside the riding day, or time off the bike before or after
# the ride, outside the riding limit and inside the rider's day.
DayPart = Literal["before_ride", "ride", "after_ride"]
OsmType = Literal["node", "way", "relation"]
ResearchDepth = Literal["deep", "shallow"]
SourceStatus = Literal["used", "conflicting", "superseded", "inconclusive"]
SourceTier = Literal["official", "crowd_sourced", "editorial", "derived", "unknown"]
# The fixed vocabulary of what research settles about a place (D-76). A
# planner's wish beyond these is a candidate's question, not a new claim: the
# checks key on the claim, so free text would make every check a fold.
Claim = Literal["identity", "access", "visit_forms", "hours", "visit_minutes", "water_available"]
# What is known of one claim about one place. ``unasked`` is never written: it
# is what a claim no finding carries reads as. ``not_applicable`` is *no hours
# apply* -- a park, a ruin seen from the road -- which is neither a lead nor
# verified. A closure is ``contradicted`` on identity or access.
ClaimStatus = Literal["unasked", "lead", "confirmed", "contradicted", "not_found", "not_applicable"]
# D-29's reading of one researched stop's cited sources against its day:
# ``untestable`` is an official, used, retrieved source whose period cannot be
# tested, and ``unsourced`` a stop that cites no source the plan holds.
StopVerdict = Literal["verified", "lead", "untestable", "unsourced"]


def _summary_description(schema: dict[str, Any], model: type[BaseModel]) -> None:
    """Publish a model's docstring summary as its schema description (D-92).

    Pydantic publishes the whole docstring. The paragraphs after the first are
    the maintainer's -- the closest type and the invariant it cannot hold --
    and a caller writing the document reads past them in every schema. A model
    with no docstring keeps whatever pydantic gave it.
    """
    doc = inspect.cleandoc(model.__doc__ or "")
    if doc and "description" in schema:
        schema["description"] = " ".join(doc.split("\n\n", 1)[0].split())


class StrictModel(BaseModel):
    """Base model that rejects unknown fields.

    A typo in a persisted artifact or a worker result should fail loudly rather
    than be silently dropped. Its schema description is the docstring's first
    paragraph only (``_summary_description``).
    """

    model_config = ConfigDict(extra="forbid", json_schema_extra=_summary_description)


# Caps on free text arriving from outside. They are structural, not editorial:
# the request's words reach agent context and worker briefs, where a field that
# can carry line breaks can carry something that reads as a new instruction,
# and a field with no length bound can crowd out the brief around it.
MAX_LINE_CHARS = 300
MAX_TEXT_CHARS = 4000
MAX_LIST_ITEMS = 50


# The same bounds as types, so that they travel with the field they bind and
# reach ``schema --model``. The validators below still run: they reject line
# breaks and control characters, which no JSON Schema keyword states. What was
# missing is the length, which the skill calls part of the contract and which
# both independent passes exceeded on their first attempt -- against a limit
# the published schema did not mention.
OneLine = Annotated[str, Field(max_length=MAX_LINE_CHARS)]
BoundedText = Annotated[str, Field(max_length=MAX_TEXT_CHARS)]
OneLineList = Annotated[list[OneLine], Field(max_length=MAX_LIST_ITEMS)]
BoundedTextList = Annotated[list[BoundedText], Field(max_length=MAX_LIST_ITEMS)]


def _one_line(value: str, field: str) -> str:
    """Reject text that cannot be a single line, rather than repairing it.

    Repairing would change the user's words, which §1 requires to be recorded
    as given. A refusal says which field and why; a silent strip would not.
    """
    if len(value) > MAX_LINE_CHARS:
        raise ValueError(f"{field} is longer than {MAX_LINE_CHARS} characters")
    if any(character in value for character in "\r\n"):
        raise ValueError(f"{field} must be a single line; it contains a line break")
    if any(ord(character) < 32 and character != "\t" for character in value):
        raise ValueError(f"{field} contains control characters")
    return value


def _bounded_text(value: str, field: str) -> str:
    """Multi-line text, bounded in length and free of control characters."""
    if len(value) > MAX_TEXT_CHARS:
        raise ValueError(f"{field} is longer than {MAX_TEXT_CHARS} characters")
    if any(ord(character) < 32 and character not in "\t\r\n" for character in value):
        raise ValueError(f"{field} contains control characters")
    return value


def _bounded_lines(values: list[str], field: str) -> list[str]:
    """A list of single-line entries, bounded in count."""
    if len(values) > MAX_LIST_ITEMS:
        raise ValueError(f"{field} holds more than {MAX_LIST_ITEMS} entries")
    return [_one_line(value, f"{field}[{index}]") for index, value in enumerate(values)]


# A category as the discovery pass names it. The names are the vocabulary
# `constants.places` owns, so the schema publishes them as an enum and a caller can see
# what is accepted rather than learning it from a refusal (D-53).
CategoryName = Literal[tuple(CATEGORIES)]  # type: ignore[valid-type]

# A settlement's rank, as OpenStreetMap's `place` tag names it (D-83).
SettlementRank = Literal[SETTLEMENT_RANKS]  # type: ignore[valid-type]

# What a request may ask discovery for beyond the first pass (D-84): a category
# fetched only on demand, or a minor kind the pass keeps instead of setting it
# aside. The first pass is searched whatever the request says.
OnDemandCategory = Literal[(*ON_DEMAND, *MINOR_KIND_NAMES)]  # type: ignore[valid-type]

# What a request may name as an interest (D-53): a category, a class inside
# `attraction` (a castle is `historic`, a lookout `viewpoint`), or a minor kind,
# which puts a kind the request also keeps first.
InterestName = Literal[(*CATEGORIES, *ATTRACTION_CLASSES, *MINOR_KIND_NAMES)]  # type: ignore[valid-type]

# An OpenStreetMap object as a ranking and a research candidate name it.
PLACE_REF_PATTERN = r"^(node|way|relation)/[1-9][0-9]*$"
