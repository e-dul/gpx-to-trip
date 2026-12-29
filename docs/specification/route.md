# Specification: The route and its terrain

The track as measured: distance, elevation, day boundaries and the route table.
The requirements and assumptions every topic reads, and the
index of decisions, are in [index.md](index.md).

### D-07 — Day boundaries snap to recorded track points

**Rule.** An exported day starts and ends at a point present in the source
track, never at an interpolated position, and consecutive days share a
boundary point. Requested and exported distances are both reported.

**Why.** An exported file should contain only positions that came from the
supplied track. A boundary point shared by two days loses no route.

**Rests on.** R-01.

### D-08 — Geodesic distance is implemented, not imported

**Rule.** Geodesic distance, `utils.geo.haversine_m`, is written in the
project; only GPX parsing and model validation are delegated to dependencies.

**Why.** Distance underlies every stage and schedule figure, so it is kept
directly testable, and the test suite cross-checks it against an independent
implementation.

**Rests on.** None.

### D-09 — The elevation profile is measured in one pass, and reports both forms

**Rule.** `utils.geo.elevation_profile` bins ascent and descent along the
route in a single traversal, carrying the noise threshold's moving reference
across bin edges, so the bins sum to the ascent `inspect-route` reports. Each
bin carries its own ascent and the cumulative ascent to its end. Missing
elevation is flat: the last known level is held in a gap, a bin with no
point, a whole track or a day with no ascent defined, and every time and
limit reads that one figure. Where it is flat is said: the coverage and a
warning (`partial_elevation`, `no_elevation`) in the route's summary, and in
the report each stretch of 0.1 km or more on its day, its height profile
drawing it dashed at the level held, or left out where a day has heights for
under half its km.

**Why.** R-07 needs the shape of the climbing, not just its total. Measuring
each bin independently would restart the threshold reference at every edge and
undercount any climb spanning a boundary — on a steady 1 m-per-point climb it
loses over a third of the ascent, so two tools would describe one track
differently. Per-bin ascent is what a day's effort is summed from; cumulative
ascent is what a boundary at one kilometre mark is priced with, as the
difference of two figures. Emitting one would make the caller reconstruct the
other. Missing elevation is flat on the owner's decision (2026-11-22).

**Rejected.** A null bin, or a limit unverifiable over one: 3 unmeasured km
of 65 lost route 1's day 71 min of climbing; held flat, 4.

**Rests on.** R-07, A-06.

### D-23 — Terrain and candidate density share one table

**Rule.** The discovery pass writes a route table, numbered by call: one row
per kilometre of route carrying the bin's terrain and a candidate count per
category. The response keeps a coarse per-bin summary; only the table is at
one kilometre. The terrain is recomputed from the track by the same
`elevation_profile` call the route step uses, and the threshold is recorded in
the table. The rows keep terrain and density as separate dimensions, read a
zero as a negative search result and a missing key as unknown, give the final
bin everything from its start onwards, and carry no time. Beside the
categories searched, `rest_sheltered` counts the rest places *established* to
be under a roof.

**Why.** The reading a day is made from is terrain and density together —
flat and dense is a stop, steep and empty is not, and a climb whose top has a
shelter is a different day from one whose top has nothing. Two files would
leave that join to whoever read them. One kilometre is the resolution that
shows a concentration, measured on the example route: at the 15 km response
width it reports "km 60–75: 200" and hides that 178 are inside one kilometre;
at 1 km the same data names four clusters outright — km 0–1 (75), km
19–20 (15), km 56–57 (14) and km 63–65 (193). Procedure §6 needs that concentration measured in order to allow
time against an area rather than commit a day to one place inside it. A
coarse response with the table at one kilometre is the route step's
precedent (D-02d).

The terrain is recomputed so that discovery depends on no earlier step's
artifact existing, and writes nothing into one it did not produce, which is
D-22 one step out; the recorded threshold lets a reader tell whether it
matches the profile's. A combined score would decide in advance which
question is being asked. No time is carried because discovery runs before
the request exists, so it has no pacing to time a bin at: stage proposal
reads the rows at the trip's speed model, and every bin has a riding time,
missing elevation being flat (D-09). A day's stop budget is computed over the
day, never summed from bins, because A-12 excludes each day's final hour.

The example track shows why `rest_sheltered` is split out: 498 rest places
hold 76 roofed ones, and the bin at km 63–64 has 161 rest places of which 5 are sheltered.
It is derived from places already found and costs no query.

**Rejected.** A density file beside the profile, which leaves the join to
the reader. Reading the terrain from `route/profile-*.json`, which makes
discovery depend on that artifact, or writing it there, one step
overwriting evidence it did not produce. Per-bin riding and stop time at the
project's default pacing, which is wrong for a rider with a stated pace
(D-54) and restates A-12.

**Rests on.** D-04, D-09, D-22, D-43.

**Detail.**

- **A category whose query failed** is absent from every bin's `counts` and
  carries `status: "failed"` with `found: null` in the header (D-04).
- **The final bin** takes everything from its start onwards, as the
  response's bins do, so a cluster projecting past the last track point is
  not dropped and the per-bin counts sum to the number found. On the example
  track 178 of 406 attraction candidates are in that bin.
- **`rest_sheltered`** counts `amenity=shelter`, `shelter=yes` or
  `covered=yes`. A picnic site is frequently roofed and nothing in its tags
  says so, and a bus stop silent about a shelter is unknown rather than open
  to the sky, so neither is counted.

### D-110 — A climb runs from a low to a top of 20 m prominence, cut at level road, listed by gain times its steepest grade

**Rule.** `inspect-route --climbs` lists climbs over the heights as
recorded: each from the lowest point since the last climb to a top of 20 m
prominence (`--min-prominence-m`), or to the track's end where it still
rises that much. Level road, where the next 1 km gains under 10 m, cuts a
climb where 2 km or more of it lies inside, and its start moves past it. A
climb gaining under the prominence is not listed. Each carries its km,
gain, length, average grade and steepest 500 m; the listing is ordered by
gain × that grade (`--order`), first 10 (`--top`). A span (`--from-km`,
`--to-km`) cuts the route's climbs at its ends (`cut_at`). The tool
defines and orders; the planner says which climbs a rider's words mean.
`climbs` holds the details.

**Why.** Before it, the planner picked climbs by hand from 1 km bins
(12-14) or held «after main elevation gains» as an assumption (12-21).
Each figure was read by the owner against the report's height profile of
every recorded route (owner, 2026-12-22). At 10 m prominence small bumps
listed as climbs. Smoothing or the 3 m ascent threshold moved climbs'
starts and found no climb the raw heights missed. A rise across a long
plateau listed as one 0.4% climb (`single-day-alt-loop.gpx` km 17–36)
until cut at level road; at 1 km of level road a stepped climb split in
five (`multi-day-alt.gpx` km 35–45), at 2 km in its two steps. A level
lead-in was counted until trimmed (`multi-day.gpx` km 29.1–32.9 at 2.8%,
trimmed 30.1–32.9 at 3.5%). The average hides a climb's hard part (km
119.4–122.1 averages 5.2%, 12.4% at its steepest): ordered by average
grade, short ramps came first; by gain × average grade, a 1.4 km ramp
ranked above a 4 km climb with a steeper stretch (`multi-day-alt.gpx` km
145.4 against 170.9). `(gain × grade) / length` orders as grade does. A
day's climbs cut from the route's keep one climb one extent, where a
day's own track would end them elsewhere (km 170.9–173.1 against
170.9–174.9).

**Rejected.** A new command: the profile's command holds it. The ascent's
noise threshold as the climbs' filter, as first designed: it moved starts
earlier and split none.

**Rests on.** R-07, D-09.
