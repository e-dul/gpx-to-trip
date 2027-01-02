"""What a report must carry: the notice, the headings, each section and the caps on the agent's prose."""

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

# The cap on each section of the agent's prose (``models.report.ReportProse``),
# in characters, from the words earlier reports spent on it at about 6.5
# characters a word; revisited after the planner trials. A section over its
# cap is refused, never cut. Decisions are a list, a decision an item: one
# 200-word paragraph read as a block on the rider's page, so an item is
# suggested at about 60 words and refused over 100, and the section keeps a
# total in items, as the lines left out do.
INTRO_CHARS = 400
DECISION_CHARS = 650
DECISIONS_ITEMS = 10
JUDGEMENT_CHARS = 1000
LEFT_OUT_LINES = 8

# The headings of the agent's sections that stand on their own; the intro
# opens the report and the judgement closes *The trip as a whole*.
DECISIONS_HEADING = "Decisions and trade-offs"
LEFT_OUT_HEADING = "Considered and left out"

# The register's heading, which the rows code owns are written under.
REGISTER_HEADING = "Source register"

# The section code writes whole, after the plan's, the checklist and the
# assumptions: the backups between stops (D-88, A-20).
BACKUPS_HEADING = "Backups between stops"

# The section code writes first, after the notice: §7's figures per day as the
# plan's recorded validation carries them, then the agent's judgement of the
# trip as a sequence where its prose holds one (D-108).
TRIP_HEADING = "The trip as a whole"

PLAN_HEADING = "The plan"
ASSUMPTIONS_HEADING = "Assumptions and open questions"
CHECKLIST_HEADING = "Preparation and verification"

# The sections every report carries, in the report's order. Their contents
# are code's, from the plan and the run's documents; the agent's sections
# stand beside them only where its prose holds one
# (``models.report.ReportProse``), and code's others only on a plan read.
SECTIONS: tuple[str, ...] = (
    PLAN_HEADING,
    CHECKLIST_HEADING,
    ASSUMPTIONS_HEADING,
    REGISTER_HEADING,
)

# The last section of every report: the run, the code and the documents it
# was written from, for a reader tracing a figure, never the rider's (§9).
ABOUT_HEADING = "About this report"


# The maps' and height profiles' drawing (``report.svg``, ``report.profile``):
# each day's colour on a drawing of several, and the attribution every one
# carries, its place names being OpenStreetMap's (D-11).
MAP_DAY_COLOURS = ("#c0392b", "#2c6fbb", "#27864a", "#8e44ad", "#d35400", "#16a085")
MAP_ATTRIBUTION = "Track: your GPX. Places: © OpenStreetMap contributors (ODbL)."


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
    "DayContent.overnight_legs_km": "calculated",
    "DayContent.flat_km": "calculated",
    "DayContent.limits": "user-provided",
    "ServiceGap.category": "calculated",
    "ServiceGap.status": "calculated",
    "ServiceGap.radius_m": "calculated",
    "ServiceGap.from_km": "calculated",
    "ServiceGap.to_km": "calculated",
    "ServiceGap.warning_km": "calculated",
    "StopRow.arrival": "estimated",
    "StopRow.at_km": "calculated",
    "StopRow.name": "source-reported",
    "StopRow.kind": "model recommendation",
    "StopRow.position": "calculated",
    "StopRow.what": "source-reported",
    "StopRow.settlement": "calculated",
    "AreaOffer.from_km": "calculated",
    "AreaOffer.to_km": "calculated",
    "AreaOffer.category": "calculated",
    "AreaOffer.count": "calculated",
    "AreaOffer.options": "source-reported",
    "StopRow.owner": "calculated",
    "StopRow.minutes_origin": "calculated",
    "StopRow.detour_min": "estimated",
    "StopRow.riding": "calculated",
    "StopRow.verdict": "calculated",
    "StopRow.tiers": "source-reported",
    "StopRow.called": "user-provided",
    "StopRow.inside_count": "calculated",
    "InsideRow.name": "source-reported",
    "InsideRow.called": "user-provided",
    "InsideRow.research": "calculated",
    "InsideRow.hours": "source-reported",
    "InsideRow.access": "source-reported",
    "InsideRow.visit_minutes": "source-reported",
    "InsideRow.identity": "source-reported",
    "InsideRow.wikipedia_line": "source-reported",
    "InsideRow.source_ids": "calculated",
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
    "ResearchedStop.arrival": "estimated",
    "ResearchedStop.minutes": "user-provided",
    "ResearchedStop.dense_area": "calculated",
    "ResearchedStop.picked": "user-provided",
    "OvernightRow.area": "model recommendation",
    "OvernightRow.at_km": "calculated",
    "OvernightRow.offset_m": "calculated",
    "OvernightRow.candidates": "calculated",
    "OvernightRow.sources": "source-reported",
    "OvernightRow.uncertainties": "model recommendation",
    "Register.inconclusive": "calculated",
    "Register.wikipedia": "calculated",
    "CitedSource.source": "source-reported",
    "CitedSource.retrieved": "calculated",
    "UncitedSources.origin": "calculated",
    "UncitedSources.count": "calculated",
    "UncitedSources.tiers": "calculated",
    "UncitedSources.conflicting": "calculated",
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
    "ProseBlock.kind": "model recommendation",
    "ProseBlock.lines": "model recommendation",
    "ProseBlock.start": "model recommendation",
    "Metadata.run_id": "calculated",
    "Metadata.plan_version": "calculated",
    "Metadata.plan_path": "calculated",
    "Metadata.derived_from": "calculated",
    "Metadata.prose_path": "calculated",
    "Metadata.tool_version": "calculated",
    "Metadata.written_at": "calculated",
    "Metadata.validation_path": "calculated",
    "Metadata.validation_status": "calculated",
    "ReportContent.version": "calculated",
    "ReportContent.changed": "calculated",
    "ReportContent.over_limits": "calculated",
    "ReportContent.limit_words": "user-provided",
    "ReportContent.backups": "source-reported",
    "ReportContent.backup_unknown": "calculated",
    "ReportContent.trip_figures": "estimated",
    "ChecklistItem.day": "model recommendation",
    "ChecklistItem.stop": "model recommendation",
    "ChecklistItem.arrival": "estimated",
    "ChecklistItem.text": "model recommendation",
    "ReportContent.prose": "model recommendation",
    "MapContent.day": "calculated",
    "MapContent.lines": "calculated",
    "MapContent.profile": "calculated",
    "MapContent.flat": "calculated",
    "MapStop.at_km": "calculated",
    "MapEnd.at_km": "calculated",
    "MapLabel.at_km": "calculated",
    "MapStop.number": "calculated",
    "MapStop.lat": "calculated",
    "MapStop.lon": "calculated",
    "MapEnd.day": "calculated",
    "MapEnd.lat": "calculated",
    "MapEnd.lon": "calculated",
    "MapLabel.name": "source-reported",
    "MapLabel.lat": "calculated",
    "MapLabel.lon": "calculated",
    "MapLabel.emphasis": "calculated",
}

# A stop's kind as the report words it, one and several: a count of stops,
# and what a planner's stop is for.
STOP_KIND_WORDS = {
    "attraction": ("attraction", "attractions"),
    "meal": ("meal", "meals"),
    "food": ("food stop", "food stops"),
    "rest": ("rest", "rests"),
    "resupply": ("resupply stop", "resupply stops"),
    "water": ("water stop", "water stops"),
    "other": ("other stop", "other stops"),
}

# A source's tier as the report words it.
SOURCE_TIER_TEXT = {
    "official": "official",
    "crowd_sourced": "crowd-sourced",
    "editorial": "editorial",
    "derived": "derived",
    "unknown": "unknown standing",
}
