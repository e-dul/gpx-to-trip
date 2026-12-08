"""Today's violations of the layer rules (D-102), per rule: ``{reason: entries}``.

Generated from the layer tests' failure output. An entry is removed when what it
names is gone; the tests fail on one left behind. A ``stays`` entry is not removed.
"""

ALLOWED: dict[str, dict[str, list[str]]] = {
    "order": {},
    "external": {},
    "indirect": {},
    "facade": {},
    "alias": {},
    "constant": {
        "the module is to move to types whole": [
            "result.EXIT_CHECKS_FAILED",
            "result.EXIT_INPUT_ERROR",
            "result.EXIT_OK",
            "result.SEVERITIES",
        ],
    },
    "dataclass": {
        "a row shape, to move to constants": [],
        "stays: a stop class, until the stop lifecycle is one type": [
            "stop_decided.DecidedStop",
            "stop_marks.StopAddition",
            "stop_match.StopMatch",
            "stop_match.StopPosition",
            "stop_plan.StopPlan",
        ],
        "stays: applies the set-aside rule": [
            "place_rules.CategoryResult",
        ],
        "stays: builds the report's lines": [
            "report.WrittenContent",
        ],
        "stays: computes gaps and summaries": [
            "survey.PlaceSurvey",
        ],
        "stays: emits a finding": [
            "discovery.StretchView",
        ],
        "stays: file I/O, it is the run directory": [
            "runs.Run",
        ],
        "stays: holds DecidedStop and StopMatch": [
            "stops.Placed",
        ],
        "stays: holds LocalFacts": [
            "brief.BriefInputs",
        ],
        "stays: holds TripPacing": [
            "variants.Proposed",
        ],
        "stays: holds TripPacing and StopAddition": [
            "day_load.DayLoad",
        ],
        "stays: read the store; apply the ban and early-closing rule (D-101)": [
            "local_facts.DayFacts",
            "local_facts.LocalFacts",
        ],
        "stays: reads recordings from disk": [
            "recorded.Replay",
        ],
        "stays: the pacing formulas and their assumptions": [
            "pacing.RestModel",
            "pacing.SpeedModel",
            "pacing.TripPacing",
        ],
        "the module is to move to types whole": [
            "check_result.CheckResult",
            "check_result.ValidationReport",
            "result.Issue",
            "result.Result",
        ],
        "to move to types": [
            "day_load.DaySchedule",
            "day_split.Span",
            "day_stops.StopContext",
            "discovery.PlacesAnswer",
            "gpx_io.Track",
            "hours.Verdict",
            "legs.Leg",
            "local_facts_store.Label",
            "overpass.CachedResponse",
            "overpass.Chunk",
            "overpass.FetchResult",
            "overpass.GroupQuery",
            "prefetch.Carried",
            "prefetch.Earlier",
            "prefetch.Fetched",
            "prefetch.Prefetched",
            "prefetch_pace.Refused",
            "ranking_selection.RankingQuery",
            "reach.InReach",
            "report.DayContent",
            "report.StopCounts",
            "report.StopRow",
            "request.RequestReview",
            "research_merge.Merge",
            "research_merge.PrefetchAnswer",
            "research_merge.Researched",
            "research_plan_review.ResearchPlanReview",
            "research_query.ResearchQuery",
            "resolve.Resolution",
            "route.RouteSummary",
            "route_table.DensityBin",
            "route_table.DensityBinScore",
            "route_table.DensityScan",
            "route_table.DensityWindow",
            "route_table.RouteBin",
            "route_table.RouteBinTable",
            "route_table.ServiceStretch",
            "route_table.ViewBin",
            "runs.Document",
            "runs.DocumentRead",
            "stop_fit.PricedStop",
            "stop_fit.Pricing",
            "stop_marks.Mark",
            "survey.Gap",
            "survey.GapCoverage",
            "variants.BreakReach",
            "weights.CandidateWeight",
            "worker_intake.Intake",
            "worker_review.WorkerReview",
        ],
    },
}
