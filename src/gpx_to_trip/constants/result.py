"""What a report must carry: the notice, the headings, each section and what is left to write."""

from __future__ import annotations

# A verbatim copy of docs/trip-planning/procedure/index.md § Required notice,
# which is where that text is decided. The test suite reads that document and
# compares, so the copy cannot drift from it.
REQUIRED_NOTICE = (
    "GPX to Trip is an experimental project. Generated plans may contain\n"
    "errors, omissions, outdated information, and inaccurate estimates.\n"
    "All plan details must be independently verified before use, particularly\n"
    "route access and rideability, opening hours, resupply, overnight\n"
    "arrangements, and timing. Source citations and automated validation do\n"
    "not guarantee correctness, availability, or safety. A generated plan is\n"
    "a planning aid, not a confirmed itinerary."
)

# What the agent fills in, named so an unedited section is visible as one
# rather than reading as an empty answer.
MARKER = "<!-- TO WRITE: {} -->"

# The register's heading, which the rows code owns are written under.
REGISTER_HEADING = "Source register"

# The section code writes whole, after the plan's: the backups between stops
# (D-88, A-20). No marker, since no prose is asked for in it.
BACKUPS_HEADING = "Backups between stops"

# The section code writes after the backups: §7's figures per
# day as the plan's recorded validation carries them, then a marker for the
# planner's judgement of the trip as a sequence (D-108).
TRIP_HEADING = "The trip as a whole"
TRIP_MARKER = (
    "§7's judgement, stated as a judgement: whether the effort is sensibly spread across the "
    "days, not only within each; whether your stops and interests are spread or crowded into "
    "one day; whether the trip arrives somewhere or the last day is what remained; whether "
    "the plan answers what was asked. Where nothing needs changing, say so. A change found is "
    "proposed to you with what it gains and costs, never applied. Refer to the figures above, "
    "never retype one"
)

# Each section, and what the report has to carry in it. The requirement is
# written into the file rather than left in the instructions a run was given:
# a report's required contents held in prose somewhere upstream is how two runs
# come to carry different reports, and how one comes to be missing a part of it
# with nothing to show the part was expected.
SECTIONS: tuple[tuple[str, str], ...] = (
    (
        "The plan",
        (
            "the days and their figures, each statement labelled by where its value came from -- "
            "source-reported, calculated, estimated, model recommendation, unverified or "
            "user-supplied -- assigned where the value arose rather than here (procedure §9). "
            "An area stop is presented as what its stretch offers and its options, never as a "
            "place; a position says what was searched for there and not found. "
            "Every time published for a point inside a day is buffer-free: take each stop's own "
            "arrival from the plan, never re-derive one, and state the day's buffer_h once beside "
            "finish_time and day_end_time, which include it. Say what the buffer means against "
            "the deadline only on a day whose spare_time outcome is suggest, and say there what "
            "that room could go to (D-68)"
        ),
    ),
    (
        "Assumptions and open questions",
        (
            "every assumption the plan rests on, every question left open, and anything research "
            "could not settle -- including what was skipped rather than answered"
        ),
    ),
    (
        REGISTER_HEADING,
        (
            "one row per retrieval whatever it returned (docs/trip-planning/source-records.md): the "
            "discovery queries from the pass's own register as well as anything research "
            "established. The categories the pass did not search, and those whose query failed, "
            "are listed above this marker by the tool (D-84). A worker's fruitless search stays in its failed_research rather "
            "than being merged in here. Every §3 record is crowd_sourced by construction, and "
            "OpenStreetMap data carries its attribution (D-11)"
        ),
    ),
    (
        "Preparation and verification",
        (
            "one named task per thing to check before riding. Anything research could not settle "
            "is a task here, not a caveat in prose"
        ),
    ),
)

# The two markers left where code writes a section's content: the prose no
# document holds. A section whose content is code's carries no marker.
WRITTEN_MARKERS = {
    SECTIONS[0][0]: (
        "why the plan is what it is, in the rider's terms: what the day turns on, what the "
        "rider decided and why, what each stop is for where the table does not say. Every "
        "figure is above, taken from the plan: refer to it, never retype or recompute one"
    ),
    SECTIONS[1][0]: (
        "places considered and left out, and why; anything the rider should know that the "
        "plan does not record. A check before riding belongs in the plan's verification "
        "tasks, saved again, not here"
    ),
}


# The report's legend (procedure §9): the provenance class of each kind of
# value the content core holds whose class does not vary, by ``Type.field``
# of ``types.report``. A value whose class varies carries its own beside it
# (``StopRow.minutes_class``, ``Pace.avg_speed_class``); a field holding
# other content holds no value of its own.
FIELD_PROVENANCE: dict[str, str] = {
    "DayContent.day": "calculated",
    "DayContent.date": "user-provided",
    "DayContent.start_time": "user-provided",
    "DayContent.riding_start_time": "estimated",
    "DayContent.distance_km": "calculated",
    "DayContent.ascent_m": "calculated",
    "DayContent.riding_time_h": "estimated",
    "DayContent.stop_time_h": "estimated",
    "DayContent.before_ride_min": "estimated",
    "DayContent.after_ride_min": "estimated",
    "DayContent.riding_ends": "estimated",
    "DayContent.buffer_min": "estimated",
    "DayContent.finish_time": "estimated",
    "DayContent.day_end_time": "estimated",
    "DayContent.daylight": "calculated",
    "DayContent.boundary_reason": "model recommendation",
    "DayContent.effort_model_minutes": "estimated",
    "DayContent.limits": "user-provided",
    "StopRow.arrival": "estimated",
    "StopRow.at_km": "calculated",
    "StopRow.name": "source-reported",
    "StopRow.kind": "model recommendation",
    "StopRow.position": "calculated",
    "StopRow.settlement": "calculated",
    "StopRow.span": "calculated",
    "StopRow.owner": "calculated",
    "StopRow.minutes_origin": "calculated",
    "StopRow.detour_min": "estimated",
    "StopRow.riding": "calculated",
    "StopRow.verdict": "calculated",
    "StopRow.tiers": "source-reported",
    "StopCounts.places": "calculated",
    "StopCounts.rider_places": "calculated",
    "StopCounts.areas": "calculated",
    "StopCounts.positions": "calculated",
    "StopCounts.rider": "calculated",
    "StopCounts.planner": "calculated",
    "ResearchedStop.day": "calculated",
    "ResearchedStop.date": "user-provided",
    "ResearchedStop.name": "source-reported",
    "ResearchedStop.at_km": "calculated",
    "ResearchedStop.verdict": "calculated",
    "ResearchedStop.tiers": "source-reported",
    "ResearchedStop.done_for": "calculated",
    "ResearchedStop.hours": "source-reported",
    "ResearchedStop.access": "source-reported",
    "OvernightRow.area": "model recommendation",
    "OvernightRow.at_km": "calculated",
    "OvernightRow.offset_m": "calculated",
    "OvernightRow.candidates": "calculated",
    "OvernightRow.sources": "source-reported",
    "OvernightRow.uncertainties": "model recommendation",
    "Register.sources": "source-reported",
    "Register.not_searched": "calculated",
    "Register.failed": "calculated",
    "Assumptions.several_days": "calculated",
    "Assumptions.plan": "model recommendation",
    "Assumptions.days": "model recommendation",
    "Assumptions.local_facts": "source-reported",
    "Assumptions.uncertainties": "model recommendation",
    "Assumptions.open_questions": "model recommendation",
    "Assumptions.unresolved": "model recommendation",
    "Pace.flat_speed_kmh": "model recommendation",
    "Metadata.run_id": "calculated",
    "Metadata.plan_version": "calculated",
    "Metadata.plan_path": "calculated",
    "Metadata.derived_from": "calculated",
    "ReportContent.version": "calculated",
    "ReportContent.changed": "calculated",
    "ReportContent.over_limits": "calculated",
    "ReportContent.limit_words": "user-provided",
    "ReportContent.backups": "source-reported",
    "ReportContent.backup_unknown": "calculated",
    "ReportContent.trip_figures": "estimated",
    "ReportContent.checklist": "model recommendation",
}
