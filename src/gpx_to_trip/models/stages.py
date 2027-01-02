"""§4's stage proposal, the selection of a variant, and §6's adjustment of it (D-57, D-60)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import (
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    PositiveInt,
    field_validator,
    model_validator,
)

from gpx_to_trip.models.base import (
    MAX_LINE_CHARS,
    PLACE_REF_PATTERN,
    BoundedText,
    OneLine,
    OsmType,
    SettlementRank,
    StrictModel,
)
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.stops import SettlementGroup, StopSpan


class StageArea(StrictModel):
    """An overnight area along the route: bins holding overnight candidates, one town or village.

    The closest existing type is :class:`OvernightArea`, and it cannot hold the
    invariant this exists for: **where along the route the area lies and what it
    holds, as figures** -- an ``OvernightArea`` is the plan's suggestion, named
    for the rider, and carries no extent, no count and no isolation.
    """

    area_id: OneLine = Field(description="The area's id, from the km it starts at.")
    name: OneLine | None = Field(
        default=None,
        description=(
            "The town or village it holds, or, holding none, the nearest one, said as "
            "'near X' (named_by). None where the pass found no town or village at all."
        ),
    )
    settlement_rank: SettlementRank | None = Field(
        default=None, description="The named settlement's rank, as OpenStreetMap tags it."
    )
    named_by: Literal["inside", "nearest"] | None = Field(
        default=None, description="inside: the settlement lies in the area; nearest: it does not."
    )
    name_distance_km: NonNegativeFloat | None = Field(
        default=None,
        description="named_by nearest: the straight line from the night's point to it.",
    )
    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    night_km: NonNegativeFloat = Field(
        description=(
            "Where a night in it ends the day: the end of its bin with the most overnight "
            "candidates, a tie to the one nearer the track."
        )
    )
    candidates: NonNegativeInt = Field(description="Overnight candidates found in its bins.")
    isolated: bool = Field(description="True where the area is a single bin.")
    night_offset_m: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "Straight-line offset of the nearest candidate in the night's bin from the track; "
            "what reaching it costs is the stage's to derive (D-49)."
        ),
    )
    mapped: dict[str, NonNegativeInt] = Field(
        default_factory=dict,
        description=(
            "Places discovery mapped inside the area, per category counted (food, supplies, "
            "attraction): counts, never findings (R-04)."
        ),
    )

    @property
    def label(self) -> str:
        """What the area is called to the rider: its town, near one, or its kilometres."""
        if self.name is None:
            return f"km {self.from_km:g}-{self.to_km:g}"
        return self.name if self.named_by == "inside" else f"near {self.name}"


class DayCharacteristics(StrictModel):
    """One day of a stage variant, as figures the code can establish.

    The closest existing type is :class:`DayPlan`, and it cannot hold the
    invariant this exists for: **how a day compares** -- to the preferred
    distance, to the route's mean climbing, to the areas it could have ended in
    -- which is the variant's to state and not the plan's. The reason a day
    misses the preferred distance is the agent's sentence, written as the plan
    day's ``boundary_reason`` (D-57).
    """

    day: PositiveInt
    preferred_delta_km: float | None = Field(
        default=None,
        description=(
            "The day's distance less the preferred distance: negative short, positive long. "
            "None where the request states no preferred distance."
        ),
    )
    ascent_vs_mean_m: float | None = Field(
        default=None,
        description=(
            "The day's ascent less the route's mean ascent per day, both the profile's, "
            "flat where elevation is missing (D-09)."
        ),
    )
    steepest_from_km: NonNegativeFloat | None = None
    steepest_to_km: NonNegativeFloat | None = Field(
        default=None,
        description="The bin of the day with the most climbing. None where none is measured.",
    )
    overnight: StageArea | None = Field(
        default=None, description="The area the day ends in. None for the last day."
    )
    previous_area_to_km: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "For a day ending past its target, where the nearest area before the target "
            "ends -- what a shorter day would have ended in. None where there is none."
        ),
    )
    settlements: list[SettlementGroup] = Field(
        default_factory=list,
        description=(
            "The proposal's windows overlapping the day that carry a settlement label, grouped "
            "by it: one entry per name, however many categories' windows carry it. A window "
            "with no node in its span is in no group (D-83)."
        ),
    )


class StageVariant(StrictModel):
    """One complete split of the route into days, and what it costs.

    The closest existing type is :class:`Plan`, and it cannot hold the
    invariant this exists for: **a candidate split that may break a limit and
    stands beside alternatives** -- a plan is the one the rider is given, and a
    plan breaking a hard limit is refused. Its days are ``DayPlan`` so a chosen
    variant's days become the plan's without conversion (D-57).
    """

    variant_id: OneLine = Field(
        description="<n>d for a day count's starting split, <n>d-area-based for its area-based copy."
    )
    day_count: PositiveInt
    area_based: bool = Field(
        default=False,
        description=(
            "True for the variant that commits to stretches rather than places: another "
            "variant's boundaries, each rule-placed break offered as a span with its options "
            "and a rough time, for the rider or the adjust step to settle (D-58). "
            "False where a break takes a place in reach, or stays a position with its search."
        ),
    )
    days: list[DayPlan]
    day_characteristics: list[DayCharacteristics]
    meets_hard_limits: bool = Field(
        description=(
            "False where any day breaks a hard limit, True where none does, checked on the "
            "profile as modelled (D-09). Never a pass by default."
        ),
    )
    longest_day_km: NonNegativeFloat | None = None
    longest_riding_day_h: NonNegativeFloat | None = Field(
        default=None,
        description="The longest riding day.",
    )
    max_preferred_delta_km: NonNegativeFloat | None = Field(
        default=None,
        description="The largest distance from the preferred distance, either way.",
    )
    preference_breaches: NonNegativeInt = 0
    detour_m: NonNegativeFloat = Field(
        default=0.0, description="Every overnight's detour, out and back (D-49), summed."
    )


class RuledOutCount(StrictModel):
    """A day count below those offered: no split of it meets the hard limits.

    The closest existing type is a variant's violation, and it cannot hold the
    invariant this exists for: **why a count the rider may ask about is not
    offered, from the split that comes closest** -- no variant of it is built.
    """

    day_count: PositiveInt
    day: PositiveInt = Field(description="The day of its closest split missing a limit most.")
    limit_name: OneLine = Field(description="The request limit that day breaks.")
    limit: float | str = Field(description="The limit, a clock time for a finish.")
    actual: float | str = Field(description="The day's figure, a clock time for a finish.")


class OutlineDay(StrictModel):
    """One day of an outline's split: where it runs and what it weighs (D-104).

    The closest existing type is :class:`DayPlan`, and it cannot hold the
    invariant this exists for: **a day weighed before any stop is placed** --
    a plan day carries stops and their placement, which an outline has not
    computed. Its ``schedule`` is the day arithmetic's own record
    (``DaySchedule``), its breaks' list left out.
    """

    day: PositiveInt
    from_km: NonNegativeFloat
    to_km: NonNegativeFloat
    night: OneLine | None = Field(
        default=None, description="The area_id the day ends at; None on the trip's last day."
    )
    schedule: dict[str, Any] = Field(
        description=(
            "The day's DaySchedule as assess_day records it -- its distance with its "
            "overnight legs (detour_m), riding time, finish, violations -- without "
            "the rule's breaks, their additions and the assumptions (the variant's)."
        )
    )


class OtherArea(StrictModel):
    """Another area a night may move to, with the two days it changes (D-104).

    The closest existing type is :class:`StageArea`, and it cannot hold the
    invariant this exists for: **an area weighed as a night of one split** --
    the same area gives other days in another split.
    """

    area_id: OneLine
    meets_hard_limits: bool
    days: list[OutlineDay] = Field(
        description="The day ending at this area and the day starting from it."
    )


class OutlineNight(StrictModel):
    """A night of the starting split and the areas either side of it (D-104).

    The closest existing type is :class:`OvernightArea`, a plan's night, and
    it cannot hold the invariant this exists for: **the choice a night is,
    before the rider pins it** -- the nearest area before and after, each
    between the neighbouring nights, or None where none lies there.
    """

    night: PositiveInt = Field(description="The night after this day.")
    area_id: OneLine
    before: OtherArea | None
    after: OtherArea | None


class OutlineSplit(StrictModel):
    """A day count's starting split, its days weighed, and each night's other areas (D-104).

    The closest existing type is :class:`StageVariant`, and it cannot hold the
    invariant this exists for: **a split the rider weighs before any day is
    filled** -- a variant is assessed in full, its stops placed.
    """

    day_count: PositiveInt
    nights: list[OneLine] = Field(description="The area_id of each night, in route order.")
    night_sources: list[Literal["starting", "pinned", "asked"]] = Field(
        description=(
            "Per night, where it came from: pinned, the rider's locked line (D-103); "
            "asked, a night of a split the rider weighs (--splits); starting, the "
            "starting split's rule."
        )
    )
    meets_hard_limits: bool
    largest_delta_km: NonNegativeFloat = Field(
        description=(
            "The largest distance of a day from the preferred distance, or from an even "
            "share where none is stated: the starting split's measure (D-57)."
        )
    )
    delta_sum_km: NonNegativeFloat = Field(description="The sum of those distances.")
    days: list[OutlineDay]
    other_areas: list[OutlineNight] = Field(
        description="Each night not pinned, with the areas either side of it; a pin has none."
    )


# How many splits the rider weighs side by side (D-104): "two or three".
MAX_ASKED_SPLITS = 3


class NamedNight(StrictModel):
    """One night of a split the rider weighs, named by its area or by the rider's place (D-104).

    The closest existing type is :class:`OutlineNight`, and it cannot hold the
    invariant this exists for: **a night the planner names, not one code
    chose** -- an area id or a place, and nothing computed.
    """

    night: PositiveInt = Field(description="The night after this day.")
    area_id: OneLine | None = Field(
        default=None,
        description="The area the night is in, as the proposal's areas and outline_areas name it.",
    )
    place: OneLine | None = Field(
        default=None,
        description=(
            "Or the place the rider named for it, in their word ('Kroczyce'): resolved as a "
            "pin's line is, to the overnight area holding it, else the nearest either side, "
            "said so (D-103). Exactly one of area_id and place."
        ),
    )

    @model_validator(mode="after")
    def _one_name(self) -> NamedNight:
        if (self.area_id is None) == (self.place is None):
            raise ValueError("a night names an area_id or a place, exactly one of them")
        return self


class AskedSplit(StrictModel):
    """A split the rider weighs and has not pinned: some nights named, the rest the rule's (D-104).

    The closest existing type is :class:`OutlineSplit`, which holds a split
    computed, and it cannot hold the invariant this exists for: **what the
    planner asks code to compute** -- a day count and the nights the rider
    named, nothing weighed.
    """

    day_count: int = Field(ge=2, description="The days the split covers.")
    nights: list[NamedNight] = Field(
        min_length=1,
        description=(
            "The nights the rider named. Every other night is the starting rule's, "
            "and a night the rider pinned holds."
        ),
    )

    @model_validator(mode="after")
    def _nights_fit_the_count(self) -> AskedSplit:
        numbers = [night.night for night in self.nights]
        if len(set(numbers)) != len(numbers):
            raise ValueError("a night is named twice; one area ends a day")
        late = [n for n in numbers if n >= self.day_count]
        if late:
            raise ValueError(
                f"night(s) {late} are not nights of {self.day_count} days: the last day "
                "ends at the route's end"
            )
        return self


class AskedSplits(StrictModel):
    """The splits the rider weighs side by side, for ``propose-stages --splits`` (D-104).

    The closest existing type is a bare list of :class:`AskedSplit`, and it
    cannot hold the invariant this exists for: **two or three at most** --
    beyond that the rider is choosing from a table, which the outline is.
    """

    splits: list[AskedSplit] = Field(min_length=1, max_length=MAX_ASKED_SPLITS)


class StageProposal(StrictModel):
    """The variants ``propose-stages`` produced, and everything they were computed from.

    The closest existing type is :class:`StopCandidates`, and it cannot hold
    the invariant this exists for: **the inputs and intermediate figures a set
    of variants was computed from** -- the areas, the day counts tried and
    those ruled out -- so a reader can check a variant against what it rests on.
    """

    request_record: OneLine
    places: OneLine
    route_bins: OneLine
    pacing: dict[str, Any] = Field(description="The trip's pacing, as its assumptions state it.")
    day_counts: list[PositiveInt]
    counts_ruled_out: list[RuledOutCount] = Field(
        default_factory=list,
        description=(
            "Each count below those offered, with the hard limit its closest split breaks. "
            "Empty where the request fixes the count or no count meets the limits."
        ),
    )
    areas: list[StageArea]
    outline: list[OutlineSplit] = Field(
        default_factory=list,
        description=(
            "Per day count offered over more than one day, its starting split with each "
            "night's other areas (D-104). Empty for one day."
        ),
    )
    asked_splits: list[OutlineSplit] = Field(
        default_factory=list,
        description=(
            "Each split the call was asked for (--splits), weighed as an outline line: "
            "its named nights held, the rest the starting rule's (D-104)."
        ),
    )
    view: list[dict[str, Any]] = Field(
        default_factory=list,
        description=(
            "The route view the variants were computed over: one row per bin at the trip's "
            "pace, with its nearest overnight offset (route_table.route_view)."
        ),
    )
    windows: list[StopSpan] = Field(
        default_factory=list,
        description=(
            "Where stopping makes sense along the route: every D-27 window, per category, at "
            "or above the route's background, each with its peak_ratio. Figures with no "
            "time -- which one a break or a visit uses is the adjust step's (D-58). A day "
            "passes those overlapping its start_km to end_km. Empty where no pass was read."
        ),
    )
    variants: list[StageVariant]


class BreakAdjustment(StrictModel):
    """One change §6 makes to a rule-placed break of the selected variant.

    The closest existing type is :class:`PlannedStop`, and it cannot hold the
    invariant this exists for: **a change that moves where a break's time is
    spent and never how much** -- so no action carries a duration for the day,
    and a visit longer than its break is a question for the rider rather than
    minutes added here (D-60, D-38). ``move`` takes the break to
    another kilometre within A-18's reach of its mark, the agent's to make with
    the reason recorded; no rule moves a break (D-86, D-65).
    """

    break_id: OneLine = Field(
        description=(
            "Which rule-placed break: its break_id, as the variant day's schedule.stops and "
            "the stage responses' days rows carry it -- day, kind and riding-time mark, as "
            "in d1-meal-2.00h. One the variant does not hold is refused, so an adjustment "
            "written for a break a later proposal absorbed or re-placed never lands on "
            "another."
        )
    )
    action: Literal["decline", "settle", "move"] = Field(
        description=(
            "decline: the break is placed again without this place. settle: the break "
            "takes this place, at its own minutes. move: the break is placed again from "
            "at_km, within the riding minutes either side of its mark that A-18 allows, at "
            "its own minutes; the breaks after it keep their marks."
        )
    )
    osm_type: OsmType | None = Field(default=None, description="decline and settle: the place.")
    osm_id: int | None = Field(default=None, description="decline and settle: the place.")
    at_km: NonNegativeFloat | None = Field(
        default=None,
        description="move only: the kilometre the break is placed again from.",
    )
    minutes: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "settle only: the time the place asks for, as research or the agent states it. "
            "Compared with the break's minutes; more than the break is reported for the "
            "rider to decide, never added."
        ),
    )
    reason: BoundedText

    @model_validator(mode="after")
    def _fields_match_the_action(self) -> BreakAdjustment:
        if self.action == "move":
            if self.at_km is None:
                raise ValueError("a move names the kilometre in at_km")
            if self.osm_type is not None or self.osm_id is not None:
                raise ValueError("a move names a kilometre, not a place")
        else:
            if self.osm_type is None or self.osm_id is None:
                raise ValueError(f"{self.action} names the place by osm_type and osm_id")
            if self.at_km is not None:
                raise ValueError(f"{self.action} names a place; at_km is for a move")
        return self


class StageAdjustment(StrictModel):
    """Every §6 change to the selected variant.

    The closest existing type is :class:`StageSelection`, and it cannot hold
    the invariant this exists for: **changes to days the selection only
    names** -- the whole set at once, applied to the variant as proposed, so a
    new draft replaces the last rather than stacking on it. The variant they
    produce is not stored: every reader applies the list again to the
    selection it was made against (D-60).
    """

    adjustments: list[BreakAdjustment] = Field(default_factory=list)


class StageSelection(StrictModel):
    """The variant the agent plans on, and why, at the end of §4.

    The closest existing type is :class:`DayJudgement`, and it cannot hold the
    invariant this exists for: **one decision over the whole trip, naming the
    proposal it chose from, beside what it rejected** -- procedure §4 keeps the
    other variants for §7, §8 and the report, so what each gives up is recorded
    with the choice rather than reconstructed later (D-59). The
    proposal it chose from is not a field: ``select-variant`` resolves the
    newest and its row's ``derived_from`` names it. A first cut, refined in use.
    """

    variant_id: OneLine = Field(description="A variant_id of the proposal it chose from.")
    reason: BoundedText = Field(description="Why this variant, in the agent's words.")
    alternatives: dict[str, BoundedText] = Field(
        default_factory=dict,
        description=(
            "Per other variant_id, what it gives up against the chosen one. Keyed by id so "
            "a reader can find the variant the sentence is about."
        ),
    )
    over_limit_accepted: BoundedText | None = Field(
        default=None,
        description=(
            "Only for a variant breaking a hard limit: the rider's own words keeping it, "
            "quoted, after the ways out (another split, a changed limit or day count) were "
            "put to them. The plan built on it is a partial result (D-57). Leave it out "
            "otherwise."
        ),
    )

    @field_validator("over_limit_accepted")
    @classmethod
    def _words_given(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("over_limit_accepted is empty: quote the rider, or leave it out")
        return value


class FitStop(StrictModel):
    """One stop the agent means to propose, at a discovered place or a kilometre.

    The closest existing type is a ``StopReading``, and it cannot hold the
    invariant this exists for: **a stop not yet the rider's** -- a reading
    names a request line, while this precedes any line and names only where
    the stop is and how long, which is all its price needs.
    """

    name: OneLine | None = Field(
        default=None,
        description="How the proposal names it; a place's own name is read from the pass.",
    )
    place: Annotated[str, Field(max_length=MAX_LINE_CHARS, pattern=PLACE_REF_PATTERN)] | None = (
        Field(
            default=None,
            description="A place of the selection's discovery pass, as TYPE/ID: node/123.",
        )
    )
    at_km: NonNegativeFloat | None = Field(
        default=None,
        description="A kilometre on the route, for a stop with no place: no detour.",
    )
    minutes: NonNegativeFloat = Field(description="The stop's own minutes, the rider's figure.")

    @model_validator(mode="after")
    def _one_position(self) -> FitStop:
        if (self.place is None) == (self.at_km is None):
            raise ValueError("a stop names a place or an at_km, exactly one of them")
        return self


class StopFit(StrictModel):
    """The stops the agent means to put to the rider for one day, to be priced (D-68).

    The closest existing type is a request's ``mandatory_stops`` lines, and it
    cannot hold the invariant this exists for: **a proposal priced before the
    rider hears it** -- lines are what the rider said yes to, while this is
    written before, read by ``fit-stops`` and stored nowhere.
    """

    day: PositiveInt
    agreed_minutes: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "The minutes the rider agreed to fill, where they gave a figure ('yes, 30 min'); "
            "None for the fill, whose count is the room's."
        ),
    )
    stops: list[FitStop] = Field(
        min_length=1, description="In the order proposed: for the fill, the ranking's."
    )
