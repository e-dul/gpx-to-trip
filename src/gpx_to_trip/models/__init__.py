"""The models of the tool and persistence boundaries, one submodule a topic.

:data:`MODELS` names every model a caller writes or reads, so the ``schema``
subcommand hands out the contract instead of a caller inferring it from an
example. It holds those documents and not the parts a tool computes inside
them (D-92); a test asserts every entry produces a schema.

It is the only name imported through this package: an import site names the
topic that defines a name (D-102). The imports among the topics run one way:
``base`` imports no sibling; ``sources``, ``request``, ``research_plan``,
``manifest`` and ``country_facts`` import only ``base``; ``stops`` adds
``country_facts``; ``request_record`` adds ``request``; ``stop_candidates`` and
``ranking`` add ``stops``; ``prefetch`` adds ``sources``, and ``research``
``sources`` and ``stops``; ``plan`` imports ``request``, ``sources`` and
``stops``; ``stages`` imports ``plan`` and ``stops``; ``request_change`` imports
``request_record``, ``stop_candidates`` and ``stages``. No submodule imports this
package, which would be a cycle through it.
"""

from __future__ import annotations

from gpx_to_trip.models.base import StrictModel
from gpx_to_trip.models.country_facts import CountryFacts
from gpx_to_trip.models.manifest import ManifestDocument, RunManifest
from gpx_to_trip.models.plan import DayJudgement, DayPlan, OvernightArea, Plan
from gpx_to_trip.models.ranking import CandidateRanking
from gpx_to_trip.models.report import ReportProse
from gpx_to_trip.models.request import DailyLimits, TripRequest
from gpx_to_trip.models.request_change import RequestChange
from gpx_to_trip.models.request_record import RequestAmendment, RequestRecord
from gpx_to_trip.models.research import (
    Candidate,
    CandidateFinding,
    MergedCandidates,
    WorkerBrief,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stages import (
    AskedSplits,
    StageAdjustment,
    StageProposal,
    StageSelection,
    StopFit,
)
from gpx_to_trip.models.stop_candidates import (
    StopCandidate,
    StopCandidates,
    StopReading,
    StopReadings,
)
from gpx_to_trip.models.stops import PlannedStop, StopAlternative, StopHours, StopPlacement

__all__ = ["MODELS"]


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
    # A rider's answer, whole, for apply-change (D-122).
    "request-change": RequestChange,
    "request-record": RequestRecord,
    "report-prose": ReportProse,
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
