"""What every model shares: ``StrictModel``, the text bounds and their validators (D-18), and the vocabularies the other topics name."""

from __future__ import annotations

import inspect
from typing import Annotated, Any, Literal, TypeVar, get_args

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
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
# The parts off the bike, every part but the ride: no detour, no riding time,
# a day of their own (D-39, D-107).
OFF_RIDE_PARTS: frozenset[str] = frozenset(get_args(DayPart)) - {"ride"}
# The map's three, and ``wikipedia`` for a place the rider named that only an
# article holds, its number the article's page id (D-123).
OsmType = Literal["node", "way", "relation", "wikipedia"]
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


def _one_line(value: str, field: str) -> str:
    """Reject text that cannot be a single line, rather than repairing it.

    Repairing would change the user's words, which §1 requires to be recorded
    as given. A refusal says which field and why; a silent strip would not.
    """
    if any(character in value for character in "\r\n"):
        raise ValueError(f"{field} must be a single line; it contains a line break")
    if any(ord(character) < 32 and character != "\t" for character in value):
        raise ValueError(f"{field} contains control characters")
    return value


def check_bounded_text(value: str, field: str) -> str:
    """Multi-line text, bounded in length and free of control characters.

    Called directly only by a validator with a message of its own, which names
    the field in the length's refusal too: ``max_length`` would refuse first,
    without the name. Anything else is typed ``BoundedText``.
    """
    if len(value) > MAX_TEXT_CHARS:
        raise ValueError(f"{field} is longer than {MAX_TEXT_CHARS} characters")
    if any(ord(character) < 32 and character not in "\t\r\n" for character in value):
        raise ValueError(f"{field} contains control characters")
    return value


def _line_field(value: str, info: ValidationInfo) -> str:
    return _one_line(value, str(info.field_name))


def _text_field(value: str, info: ValidationInfo) -> str:
    return check_bounded_text(value, str(info.field_name))


# A list checks its items itself rather than through ``OneLine``: an item's
# validator knows the field's name and not its own index.
def _lines_field(values: list[str], info: ValidationInfo) -> list[str]:
    return [_one_line(value, f"{info.field_name}[{i}]") for i, value in enumerate(values)]


def _texts_field(values: list[str], info: ValidationInfo) -> list[str]:
    return [check_bounded_text(value, f"{info.field_name}[{i}]") for i, value in enumerate(values)]


def _entries_field(values: list[str], info: ValidationInfo) -> list[str]:
    if len(values) > MAX_LIST_ITEMS:
        raise ValueError(f"{info.field_name} holds more than {MAX_LIST_ITEMS} entries")
    return _texts_field(values, info)


def _distinct(values: list[Any], info: ValidationInfo) -> list[Any]:
    repeated = sorted({value for value in values if values.count(value) > 1})
    if repeated:
        raise ValueError(f"{info.field_name} names {', '.join(repeated)} more than once")
    return values


# A bound travels with the field it binds (D-18): the length as ``max_length``,
# so that it reaches ``schema --model``, and what no JSON Schema keyword states,
# line breaks and control characters, as the type's validator. A model declares
# a validator only for a rule across fields, a field's own message, or
# normalising input.
OneLine = Annotated[str, Field(max_length=MAX_LINE_CHARS), AfterValidator(_line_field)]
BoundedText = Annotated[str, Field(max_length=MAX_TEXT_CHARS), AfterValidator(_text_field)]
OneLineList = Annotated[
    list[Annotated[str, Field(max_length=MAX_LINE_CHARS)]],
    Field(max_length=MAX_LIST_ITEMS),
    AfterValidator(_lines_field),
]
BoundedTextList = Annotated[
    list[Annotated[str, Field(max_length=MAX_TEXT_CHARS)]],
    Field(max_length=MAX_LIST_ITEMS),
    AfterValidator(_texts_field),
]
# The same checks with no bound in the schema, the refusal naming the field.
BoundedEntries = Annotated[list[str], AfterValidator(_entries_field)]


def capped_text(limit: int) -> Any:
    """``BoundedText`` with a tighter cap of its own, stated in the schema."""
    return Annotated[str, Field(max_length=limit), AfterValidator(_text_field)]


def capped_lines(items: int, chars: int = MAX_LINE_CHARS) -> Any:
    """``OneLineList`` holding at most ``items`` lines of ``chars`` each, stated in the schema."""
    return Annotated[
        list[Annotated[str, Field(max_length=chars)]],
        Field(max_length=items),
        AfterValidator(_lines_field),
    ]


# For a field whose own validator calls ``check_bounded_text``: the schema
# states the length that validator enforces.
STATES_TEXT_BOUND = Field(json_schema_extra={"maxLength": MAX_TEXT_CHARS})

# ``DISTINCT`` alone is for a list whose own constraints must come before it:
# one added after a validator leaves the schema or rewords its refusal.
DISTINCT = AfterValidator(_distinct)
_Item = TypeVar("_Item")
DistinctList = Annotated[list[_Item], DISTINCT]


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

# A place as a ranking and a research candidate name it.
PLACE_REF_PATTERN = rf"^({'|'.join(get_args(OsmType))})/[1-9][0-9]*$"


def place_ref(osm_type: str, osm_id: int) -> str:
    """An OpenStreetMap object's text form, ``node/123``: what a ref names it by."""
    return f"{osm_type}/{osm_id}"


def with_refs(value: Any) -> Any:
    """``value`` with a ``ref`` beside every ``osm_type`` and ``osm_id`` pair, at any depth.

    For a response only: a place is named by its text form in the rankings and
    the research, and a response listing it by the pair gives that form too, so
    a caller reads one name for it. A stored document keeps its fields.
    """
    if isinstance(value, list):
        return [with_refs(item) for item in value]
    if not isinstance(value, dict):
        return value
    out = {key: with_refs(item) for key, item in value.items()}
    if "ref" not in out and out.get("osm_type") and out.get("osm_id") is not None:
        out = {"ref": place_ref(out["osm_type"], out["osm_id"]), **out}
    return out


class OsmReferenced:
    """What every record naming an OpenStreetMap object by ``osm_type`` and
    ``osm_id`` reads it as: its text form and its key.

    A mixin with no fields, so a dataclass (``types.places.Place``) and a
    model (``PlaceRef``) share the two forms rather than each building them
    inline.
    """

    osm_type: str
    osm_id: int

    @property
    def place_ref(self) -> str:
        """The object as text, ``node/123``."""
        return place_ref(self.osm_type, self.osm_id)

    @property
    def osm_key(self) -> tuple[str, int]:
        """The object as a key: places, findings and declines are matched on it."""
        return (self.osm_type, self.osm_id)


class PlaceRef(OsmReferenced, StrictModel):
    """An OpenStreetMap object a record names, by its type and id.

    The base of every model whose place is required: a reference is the join
    to discovery, never a citation. A model whose reference may be absent
    (a worker's candidate, an adjustment) declares the pair itself.
    """

    osm_type: OsmType = Field(
        description=(
            "The place's OpenStreetMap element type, or wikipedia for a place only an article "
            "holds, with osm_id: the join to it."
        )
    )
    osm_id: int

    @classmethod
    def parse(cls, text: str) -> PlaceRef | None:
        """``node/123`` as a reference, or None where the text is not one."""
        osm_type, _, osm_id = text.partition("/")
        if osm_type not in get_args(OsmType) or not osm_id.isdigit():
            return None
        return cls(osm_type=osm_type, osm_id=int(osm_id))
