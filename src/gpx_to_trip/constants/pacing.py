"""Figures of the pace: the speed model, the buffer, the meal stop, and the limits a request sets."""

from __future__ import annotations

# A moderately loaded touring cyclist on mixed surfaces.
DEFAULT_FLAT_SPEED_KMH = 16.0

# Extra riding time per 1000 m of ascent. A starting figure to be calibrated
# against real rides, not a measured constant.
DEFAULT_ASCENT_PENALTY_H_PER_1000M = 1.0

# Unallocated time held back for navigation errors, mechanicals, and delays.
DEFAULT_BUFFER_H = 0.75

# The initial rest rule (A-12), in the same class as the speed model: a
# starting figure to be calibrated against real rides, not a measured constant.
# Ten minutes off the bike for every hour ridden, and five more for every 200 m
# climbed, because a climb costs more than the time it adds.
DEFAULT_REST_MINUTES_PER_HOUR = 10.0
DEFAULT_REST_MINUTES_PER_ASCENT_STEP = 5.0
DEFAULT_REST_ASCENT_STEP_M = 200.0

# A meal stop's minutes (A-12). Food is a rate, as rest is: these minutes per
# meal interval of riding counted, owed over the day and shared between its
# meals.
DEFAULT_MEAL_MINUTES = 30.0

# A meal at every second hour of riding, beside the breaks' budget rather than
# out of it (A-12). Food is a rate, as rest is: 30 minutes per two hours of
# riding counted is 15 per hour, owed over the day and shared between its meals.
# A rider's meal rhythm spaces the meals and leaves the rate alone (A-12).
DEFAULT_MEAL_INTERVAL_H = 2.0
DEFAULT_FOOD_MINUTES_PER_HOUR = DEFAULT_MEAL_MINUTES / DEFAULT_MEAL_INTERVAL_H

# How far apart in riding time two marks may fall and still be one stop: a
# lower mark inside it folds into the higher one (D-85), and an
# area break offers what lies inside it either side of its mark (A-18).
AREA_STRETCH_H = 0.25

# The parameters a pacing records the origin of. Each figure of the rest rule a
# rider can state has its own entry; the rest of the rule is one entry rather
# than several that can only say "default".
PACING_PARAMETERS: tuple[str, ...] = (
    "avg_speed_kmh",
    "flat_speed_kmh",
    "ascent_penalty_h_per_1000m",
    "buffer_h",
    "rest_minutes_per_hour",
    "rest_minutes_per_climb_step",
    "food_minutes_per_hour",
    "rest",
    "break_every",
    "meal_every",
    "resupply_every",
)


# The request field each hard-limit violation is about.
LIMIT_FIELDS = {
    "max_distance_exceeded": "max_distance_km",
    "max_ascent_exceeded": "max_ascent_m",
    "max_duration_exceeded": "max_day_duration_h",
    "max_finish_exceeded": "max_finish_time",
}
