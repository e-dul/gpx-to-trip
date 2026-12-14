"""Structured models for the tool and persistence boundaries.

These cover the request, the plan, source records, and worker results. They are
intentionally small: enough to persist a plan and validate it, not a complete
domain model.

:data:`MODELS` names every model a caller writes or reads, so the ``schema``
subcommand can hand out the contract instead of a caller inferring it from an
example.

Every model inherits ``StrictModel``, which forbids unknown fields: a typo in a
persisted artifact or a worker result fails rather than being dropped. Two
details encode requirements rather than convenience: ``DailyLimits`` keeps
``preferred_*`` apart from ``max_*``, never treated alike; and
``OvernightArea`` has no field for a property, a price, availability or a
booking, which a test asserts (R-04).

``RouteSummary.profile`` holds the full-resolution profile, and ``to_dict``
emits its coarsened ``SUMMARY_PROFILE_BINS`` form, leaving ``detail`` for the
caller to fill in once it knows where the full profile went; ``ascent_m``
counts missing elevation as flat, and ``elevation_coverage`` says how much
was measured (D-09). ``DayPlan.start_time`` is optional so that an unresolved start
can be recorded and then failed by validation. ``datetime`` is imported as
``dt`` because ``DayPlan`` has a field named ``date``.

``MODELS`` holds the documents a caller writes or reads, and not the parts a
tool computes inside them (D-92); a test asserts every entry produces a schema.
§3.1's two contracts are ``StopReadings`` -- the agent's reading of each
``mandatory_stops`` and ``locked_decisions`` line, the line named by its id
-- and ``StopCandidate``, the stored ``StopReading`` with the line verbatim,
plus an ``outcome`` discriminated on ``resolution``. ``candidate_id(field,
line)`` derives the id from the line alone and ``StopCandidate`` refuses any
other, which is why ``TripRequest`` refuses a line repeated within either
field.

``RunManifest`` and ``ManifestDocument`` describe the manifest, which ``runs``
writes as plain data without importing a model; a test validates a real run's
manifest against ``RunManifest``, the one thing keeping the two together. A
length bound travels with its field: ``OneLine``, ``BoundedText``,
``OneLineList`` and ``BoundedTextList`` carry ``max_length``, so ``maxLength``
and ``maxItems`` reach the schema, and the validators stay for what no JSON
Schema keyword states, line breaks and control characters (D-18).

The contracts are one submodule a topic, and an import site names the topic
that defines a name; through this package only ``MODELS`` is imported (D-102).
The imports among the topics run one way: ``base`` imports no sibling;
``sources``, ``request``, ``research_plan``, ``manifest`` and
``country_facts`` import only ``base``; ``stops`` adds ``country_facts``;
``request_record`` adds ``request``; ``stop_candidates`` and ``ranking`` add
``stops``; ``prefetch`` adds ``sources``, and ``research`` ``sources`` and
``stops``; ``plan`` imports ``request``, ``sources`` and ``stops``; ``stages``
imports ``plan`` and ``stops``. No submodule imports this package, which
would be a cycle through it.
"""

from __future__ import annotations

from gpx_to_trip.models.base import (
    MAX_LINE_CHARS,
    MAX_LIST_ITEMS,
    MAX_TEXT_CHARS,
    PLACE_REF_PATTERN,
    BoundedText,
    BoundedTextList,
    CategoryName,
    Claim,
    ClaimStatus,
    InterestName,
    OnDemandCategory,
    OneLine,
    OneLineList,
    OsmType,
    ResearchDepth,
    SourceStatus,
    SourceTier,
    StopKind,
    StopVerdict,
    StrictModel,
)
from gpx_to_trip.models.country_facts import CountryFacts
from gpx_to_trip.models.manifest import ManifestDocument, RunManifest
from gpx_to_trip.models.plan import DayJudgement, DayPlan, OvernightArea, Plan, UnresolvedStop
from gpx_to_trip.models.prefetch import (
    FetchRefusal,
    Geosearch,
    GeosearchArticle,
    GeosearchAttempt,
    HomepageLeft,
    Prefetch,
    PrefetchedReference,
)
from gpx_to_trip.models.ranking import (
    CandidateRanking,
    ClusterBin,
    RankedCluster,
    RankedPlace,
    TopicRanking,
)
from gpx_to_trip.models.request import (
    DailyLimits,
    DayTerms,
    RiderFacts,
    RiderPreferences,
    RouteInterval,
    SpareTimeTaken,
    StopRhythm,
    Stretch,
    TripDay,
    TripRequest,
)
from gpx_to_trip.models.request_record import (
    LIST_QUOTE_FIELDS,
    NESTED_REQUEST_FIELDS,
    Derivation,
    LineReplacement,
    LockRelease,
    RequestAmendment,
    RequestRecord,
    list_items,
)
from gpx_to_trip.models.research import (
    CLAIMS,
    CLAIMS_DESCRIPTION,
    DATED_CLAIMS,
    DEFAULT_RETRIEVAL_CAP,
    DEFAULT_WORKER_QUOTAS,
    RESEARCH_BUDGET,
    RETRIEVAL_CAP_REASON,
    BriefCandidate,
    BriefCluster,
    BriefPrefetched,
    Candidate,
    CandidateFinding,
    ClaimFinding,
    ClaimRule,
    FailedResearch,
    MergedCandidate,
    MergedCandidates,
    NotResearched,
    OpenPlan,
    ResearchBudget,
    ResultRepair,
    WorkerBrief,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stages import (
    AskedSplit,
    AskedSplits,
    BreakAdjustment,
    DayCharacteristics,
    FitStop,
    NamedNight,
    OtherArea,
    OutlineDay,
    OutlineNight,
    OutlineSplit,
    RuledOutCount,
    StageAdjustment,
    StageArea,
    StageProposal,
    StageSelection,
    StageVariant,
    StopFit,
)
from gpx_to_trip.models.stop_candidates import (
    STOP_LINE_FIELDS,
    ConsideredPlace,
    LineReading,
    NameTag,
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopCandidates,
    StopLineField,
    StopReading,
    StopReadings,
    StopResolution,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import (
    CANDIDATE_SLUG_CHARS,
    NEAR_DESCRIPTION,
    SETTLEMENTS_DESCRIPTION,
    NearbyPlaces,
    NearestCandidate,
    PlannedStop,
    SettlementGroup,
    StopAlternative,
    StopHours,
    StopPlacement,
    StopSearch,
    StopSpan,
    StopWeight,
    StretchBackups,
    candidate_id,
)

__all__ = [
    "CANDIDATE_SLUG_CHARS",
    "CLAIMS",
    "CLAIMS_DESCRIPTION",
    "DATED_CLAIMS",
    "DEFAULT_RETRIEVAL_CAP",
    "DEFAULT_WORKER_QUOTAS",
    "LIST_QUOTE_FIELDS",
    "MAX_LINE_CHARS",
    "MAX_LIST_ITEMS",
    "MAX_TEXT_CHARS",
    "MODELS",
    "NEAR_DESCRIPTION",
    "NESTED_REQUEST_FIELDS",
    "PLACE_REF_PATTERN",
    "RESEARCH_BUDGET",
    "RETRIEVAL_CAP_REASON",
    "SETTLEMENTS_DESCRIPTION",
    "STOP_LINE_FIELDS",
    "AskedSplit",
    "AskedSplits",
    "BoundedText",
    "BoundedTextList",
    "BreakAdjustment",
    "BriefCandidate",
    "BriefCluster",
    "BriefPrefetched",
    "Candidate",
    "CandidateFinding",
    "CandidateRanking",
    "CategoryName",
    "Claim",
    "ClaimFinding",
    "ClaimRule",
    "ClaimStatus",
    "ClusterBin",
    "ConsideredPlace",
    "DailyLimits",
    "DayCharacteristics",
    "DayJudgement",
    "DayPlan",
    "DayTerms",
    "Derivation",
    "FailedResearch",
    "FetchRefusal",
    "FitStop",
    "Geosearch",
    "GeosearchArticle",
    "GeosearchAttempt",
    "HomepageLeft",
    "InterestName",
    "LineReading",
    "LineReplacement",
    "LockRelease",
    "ManifestDocument",
    "MergedCandidate",
    "MergedCandidates",
    "NameTag",
    "NamedNight",
    "NearbyPlaces",
    "NearestCandidate",
    "NotResearched",
    "OnDemandCategory",
    "OneLine",
    "OneLineList",
    "OpenPlan",
    "OsmType",
    "OtherArea",
    "OutlineDay",
    "OutlineNight",
    "OutlineSplit",
    "OvernightArea",
    "PlaceResolution",
    "Plan",
    "PlannedStop",
    "PositionResolution",
    "Prefetch",
    "PrefetchedReference",
    "RankedCluster",
    "RankedPlace",
    "RequestAmendment",
    "RequestRecord",
    "ResearchBudget",
    "ResearchCandidate",
    "ResearchDepth",
    "ResearchPlan",
    "ResearchTopic",
    "ResultRepair",
    "RiderFacts",
    "RiderPreferences",
    "RouteInterval",
    "RuledOutCount",
    "RunManifest",
    "SettlementGroup",
    "Source",
    "SourceStatus",
    "SourceTier",
    "SpareTimeTaken",
    "StageAdjustment",
    "StageArea",
    "StageProposal",
    "StageSelection",
    "StageVariant",
    "StopAlternative",
    "StopCandidate",
    "StopCandidates",
    "StopFit",
    "StopHours",
    "StopKind",
    "StopLineField",
    "StopPlacement",
    "StopReading",
    "StopReadings",
    "StopResolution",
    "StopRhythm",
    "StopSearch",
    "StopSpan",
    "StopVerdict",
    "StopWeight",
    "Stretch",
    "StretchBackups",
    "StrictModel",
    "TopicRanking",
    "TripDay",
    "TripRequest",
    "UnresolvedResolution",
    "UnresolvedStop",
    "WorkerBrief",
    "WorkerResult",
    "candidate_id",
    "list_items",
]


# The models a caller actually produces or consumes, under the names the
# ``schema`` subcommand accepts. Kebab-case to match the subcommand names.
#
# What is published is what a caller writes or is handed. Publishing a model
# nothing hands over invites a caller to construct it; withholding one the
# agent has to write is the defect, and ``ResearchTopic`` and
# ``ResearchCandidate`` were both -- reachable only nested inside
# ``research-plan``, while the agent writes them by hand.
#
# Deliberately unpublished, and why: ``NearestCandidate``, ``StopSearch``,
# ``StopWeight``, ``StopSpan``, ``StopPlacement``'s neighbours and
# ``MergedCandidate`` are written by a tool and only read -- a caller that
# constructed one would be inventing the arithmetic the tool exists to do. They
# are reachable nested inside the documents that carry them (``plan``,
# ``merged-candidates``), which is where a reader meets them.
MODELS: dict[str, type[StrictModel]] = {
    "candidate": Candidate,
    "candidate-finding": CandidateFinding,
    "merged-candidates": MergedCandidates,
    "daily-limits": DailyLimits,
    "day-judgement": DayJudgement,
    "day-plan": DayPlan,
    "overnight-area": OvernightArea,
    "plan": Plan,
    "planned-stop": PlannedStop,
    "manifest": RunManifest,
    "manifest-document": ManifestDocument,
    "request-amendment": RequestAmendment,
    "request-record": RequestRecord,
    "research-plan": ResearchPlan,
    # The two of the seven unpublished contracts the agent writes itself.
    "research-topic": ResearchTopic,
    "research-candidate": ResearchCandidate,
    "stop-alternative": StopAlternative,
    "stop-hours": StopHours,
    "stop-placement": StopPlacement,
    # §3.1's two contracts: the readings the agent writes, and the candidate
    # resolve-stops writes and save-stop-candidates takes back (D-55).
    "stop-reading": StopReading,
    "stop-readings": StopReadings,
    "stop-candidate": StopCandidate,
    "stop-candidates": StopCandidates,
    "stage-proposal": StageProposal,
    # The splits the rider weighs, the planner's draft to propose-stages (D-104).
    "asked-splits": AskedSplits,
    "stage-selection": StageSelection,
    "stage-adjustment": StageAdjustment,
    # The stops fit-stops prices before the rider hears them (D-68).
    "stop-fit": StopFit,
    "source": Source,
    "trip-request": TripRequest,
    "worker-result": WorkerResult,
    # What a worker is given, published beside worker-result in the run's
    # contract folder (D-79).
    "worker-brief": WorkerBrief,
    "candidate-ranking": CandidateRanking,
    # The store of local facts' file, and the draft save-local-facts takes (D-101).
    "country-facts": CountryFacts,
}
