# Specification: The route and its terrain

The track as measured: distance, elevation, day boundaries and the route table.
The requirements, assumptions and open questions every topic reads, and the
index of decisions, are in [index.md](index.md).

### D-07 — Day boundaries snap to recorded track points

An exported day starts and ends at a point present in the source track, rather
than at an interpolated position. Requested and exported distances are both
reported.

Reason: R-01. An exported file should contain only positions that came from the
supplied track. Consecutive days share a boundary point, so no route is lost.

### D-08 — Geodesic distance is implemented, not imported

`geo.haversine_m` is written in the project; only GPX parsing and model
validation are delegated to dependencies.

Reason: distance underlies every stage and schedule figure, so it is kept
directly testable and is cross-checked against an independent implementation
in the test suite.

### D-09 — The elevation profile is measured in one pass, and reports both forms

`geo.elevation_profile` bins ascent and descent along the route in a single
traversal, carrying the noise threshold's moving reference across bin edges, so
the bins sum to the ascent `inspect-route` reports. Each bin carries its own
ascent and the cumulative ascent to its end. A bin whose points have no
elevation reports unknown, not zero.

Reason: R-07 needs the shape of the climbing, not just its total. Measuring
each bin independently would restart the threshold reference at every edge and
undercount any climb spanning a boundary — on a steady 1 m-per-point climb it
loses over a third of the ascent, so two tools would describe one track
differently. Per-bin ascent is what a day's effort is summed from; cumulative
ascent is what a boundary at one kilometre mark is priced with, as the
difference of two figures. Emitting one would make the caller reconstruct the
other.

### D-23 — Terrain and candidate density share one table

`find-places-along-route` writes `places/route-bins-<NNN>.json`, numbered by call
with the track in its manifest row (D-22, D-43): one row per
kilometre of route carrying the bin's terrain and a candidate count per
category. `--route-bin-km` sets the
width, `--ascent-threshold-m` the terrain threshold. The response keeps the
coarse per-bin summary at `PROFILE_PLACES_BIN_KM`; only the artifact is at one
kilometre, which is the `inspect-route` precedent (D-02d).

One table rather than a density file beside the profile, because the reading a
day is made from is terrain and density together — flat and dense is a stop,
steep and empty is not, and a climb whose top has a shelter is a different day
from one whose top has nothing. Two files would leave that join to whoever read
them.

The terrain is **recomputed** from the track by the same `elevation_profile`
call the route step uses, not read from `route/profile-*.json` and not written
into it. Reading it would make discovery depend on an earlier step's artifact
existing; writing into it would be one step overwriting evidence it did not
produce, which is D-22 one step out. The threshold is recorded in the table so
a reader can tell whether it matches the profile's.

Four rules the rows hold to:

- **The dimensions stay separate.** No combined score: collapsing them decides
  in advance which question is being asked.
- **A zero is a negative search result and a missing key is unknown.** A
  category whose query failed is absent from every bin's `counts` and carries
  `status: "failed"` with `found: null` in the header (D-04).
- **The final bin takes everything from its start onwards**, as the response's
  bins do, so a cluster projecting past the last track point is not dropped and
  the per-bin counts sum to the number found. On the example track 178 of 406
  attraction candidates are in that bin.
**No time is carried.** Discovery runs before the request exists, so it has no
pacing to time a bin at. `route_table.route_view` reads the rows at the trip's
`SpeedModel` where stage proposal knows it: a bin's riding time is unknown only
where the model reads the climbing and the bin's is unmeasured, and nothing
accumulates from the route start, so one gap leaves only the days that span it
unknown. A day's stop budget is computed over the day, never summed from bins,
because A-12 excludes each day's final hour. Rejected: per-bin riding and stop
time at the project's default pacing, which is wrong for a rider with a stated
pace (D-54) and restates A-12.

Beyond the categories searched, `rest_sheltered` counts the rest places
*established* to be under a roof: `amenity=shelter`, `shelter=yes` or
`covered=yes`. A picnic site is frequently roofed and nothing in its tags says
so, and a bus stop silent about a shelter is unknown rather than open to the
sky, so neither is counted. It is derived from places already found and costs no
query. The example track shows why the split is needed: 498 rest places hold 76
roofed ones, and the bin at km 63–64 has 161 rest places of which 5 are
sheltered.

Reason: *Systematic candidate selection* in docs/plan/engineering.md
measured the need. At the
15 km response width the example route reports "km 60–75: 200" and hides that
178 are inside one kilometre; at 1 km the same data names four clusters
outright — km 0–1 (75, Bardo), km 19–20 (15, the fortress), km 56–57 (14,
Krzyżowa) and km 63–65 (193, Świdnica). Procedure §6 needs that concentration
measured in order to allow time against an area rather than commit a day to one
place inside it.
