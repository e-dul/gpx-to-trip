# Specification: Place discovery

What is searched along the route, through Overpass, and how an area is
measured. The requirements, assumptions and open questions every topic reads,
and the index of decisions, are in [index.md](index.md).

### D-10 — Place discovery is cheap first, deep later

A bounded discovery pass locates candidate settlements, water, and resupply
along the track, returning positions along the route and little else, *before*
stage boundaries are chosen. Deep per-place research runs after the boundaries
exist, only for places the chosen stages can reach.

Reason: a boundary chosen without knowing where the next settlement is cannot
become an overnight area, which is how R-04 fails in practice rather than on
paper. Researching every candidate first spends the research budget on places
no day arrives at. Restores the separation of `find_places_along_route` from
`research_place` in the original proposal's tool list (§10.3,
docs/plan/history.md), and is why procedure §3 runs
before §4. The data source behind discovery is still open (§6).

### D-11 — OpenStreetMap through Overpass is the place data source

`find-places-along-route` queries OpenStreetMap through a public Overpass
endpoint. Authorised deliberately: it is the project's first external data
service, and it sends the route's coordinates to a third party.

How it queries, and why:

- One query per category per route chunk, holding a union of one `around` per
  thinned vertex. Thousands of separate requests would mean overlapping
  corridors and a request per point; one combined query would lose every
  category to a single timeout. The linestring form of `around` is valid
  Overpass, is accepted by this endpoint, and matches nothing — two successful runs on route 1 reported no attractions in
  their first 50 km, every figure consistent, until a reader who knew the area
  caught it — so the
  union of circles is the form that answers.
- Vertex spacing is derived per category from its own radius, so a query's
  size scales with how narrow the search is rather than with a fixed step: the
  query floor's margin for a small radius, which covers it on any track shape,
  and 0.75 of the radius otherwise (D-52).
- Tag values are matched exactly, one statement per value, never by regex
  (D-51); a request holds at most the statement budget (D-24).
- `nwr` with `out center`, because campsites and many guest houses are mapped as
  ways or relations and a node-only query misses most of them.
- A radius per category: four kilometres is a reasonable detour to an overnight
  area, four hundred metres is the limit for a water tap (A-10).
- Queries declare a timeout; HTTP 429 is retried once, honouring `Retry-After`,
  then the category is given up on.
- The query text and the raw response are written into the run beside the parsed
  artifact, and every query becomes a `Source` record.

What it must never imply:

- Presence in OpenStreetMap is not verification that a place exists, is open, or
  is reachable. Absence is a negative search result, not evidence that nothing
  is there — `places_not_found` is worded accordingly, and a failed query
  reports `null` rather than zero (D-04).
- `offset_m` is a straight line to the nearest recorded track point, not a
  detour distance. Detour costing is still open (§6).
- Data is under the Open Database License. Any report built on it must
  attribute OpenStreetMap contributors.

Reason: D-10 requires candidates before stage boundaries exist, and nothing
else available gives positions for settlements, water, and shops along an
arbitrary track. Overpass is free, needs no account, and its fair-use limits are
compatible with a few dozen requests per planning run. Revisit if a run's
request count becomes a problem, at which point a local extract or a
self-hosted instance is the documented route rather than querying harder.

### D-20 — Overpass answers are cached locally, and a hit says how old it is

Responses from Overpass are cached on disk, keyed on
`sha256(cache_format_version, endpoint, query_body)`. The query body already
encodes the category's tags, its radius and the thinned corridor for that
chunk, so geometry and tags are in the key by construction and a change to the
query misses rather than answering a question that was never asked. It is
deliberately *not* keyed on the request: one request makes many queries, and a
request digest also changes with the title or the start date, which affect no
query — so replanning the same track would miss everything, and replanning is
the session where hits matter. The category and the chunk span are stored as
metadata instead, so entries can be read and later pruned without being matched
on.

The cache lives in `.cache/overpass/` beside the run directories, not inside
one: inside a run it would be listed among that run's artifacts and would be
inert, since the only query a single run repeats is the confirmation of an
empty answer. `--cache-dir`, `--no-cache` and `--refresh` control it.

Four rules it holds to:

- **A hit is not a fresh retrieval.** The entry's own fetch time travels into
  the `Source` record's `retrieved_at`, so a report can never present cached
  evidence as newly checked (R-05, D-12).
- **A failure is never cached.** Storing a timeout would turn a transient
  outage into a persistent "nothing is known here", which is the opposite of
  what `places_query_failed` means.
- **An entry expires.** Thirty days for an answer with elements, seven for an
  empty one, because "nothing found" is the answer most likely to be wrong and
  the cheapest to ask again. Past that it is a miss, decided by the cache, so
  no caller weighs an age against a policy.
- **A damaged entry is a miss, not an error.** An unreadable, truncated or
  foreign entry is ignored and re-queried; a cache must not be able to fail a
  planning run.
- **A hit and a miss answer identically.** The retrieval time and the cache
  flag are the only permitted differences, and that is a tested invariant.

The cache sits outside `fetch`, not inside it: `fetch` asks an empty answer a
second time before believing it with the byte-identical query, so a
cache consulted inside `fetch` or around its transport would answer that
confirmation from the entry the first attempt had just written, and the
false-negative guard would silently stop existing. The guard lowers the cost
of a false zero without ruling one out: nothing in an empty body tells a true
zero from a dropped one, which a public instance at capacity returned with
HTTP 200 and no remark, 11 minutes after two calls returning hundreds. A run keeps its own copy of
every raw response regardless, so a closed run stays readable after the cache
is pruned or expires.

Reason: caching was held back until a run measured the need, and slice 3
measured it — about 54 seconds per category over a 65 km route, reproduced
across two runs, with a planning run now querying several categories. After the
endpoint change and D-51/D-52 the estimate is 3–45 s per category and about
90 s for a typical five-category pass (docs/plan/engineering.md § *Query
cost*): smaller, still once per track, and still worth not repeating. It also
reduces load on a free public service, which Overpass's usage policy asks for
independently of speed. What makes it acceptable at all is that a cached answer
is distinguishable from a fresh one; that is sufficient for OSM facts and
explicitly not sufficient for the volatile claims research establishes, which
is why §5 retrievals are not cached.

### D-21 — Every Overpass query is its own event in the run log

`events.jsonl` carries an `overpass_query` event per category per chunk,
alongside the `tool_call` event for the subcommand: the category, the chunk and
its span, the vertex count, the statement count, the radius, a short digest of
the query, the duration, the outcome, and — for a cache hit — `cached: true`
with the entry's age in seconds. A query refused under D-50 also carries the server's `remark`
and `rejected_elements`, the count it returned and the pass discarded.

Reason: one call to `find-places-along-route` sends a query per category per
chunk, so a single `tool_call` record cannot say what any one of them cost.
Without the per-query event a cache hit appears in the log as a
two-millisecond Overpass query that never happened, and the measured cost of a
category — the figure D-20 rests on — exists only in whatever
terminal someone had open. The progress lines on stderr stay as they are: those
are for the person watching a fifty-second call, the log is for the closed run.

### D-22 — A discovery pass is a numbered call, and a second search destroys nothing

A pass is a numbered call -- `places-<NNN>`, with the figures that distinguish
it in the document's manifest row rather than in its name -- and its queries,
answers and register are numbered with it, so discovery may be run at several
settings in one run.

Every consumer names the pass it read: `propose-stages`, `resolve-stops`,
`save-research-plan`, `save-worker-result` and `merge-research` each return the
document, its number and the parameters it was written with, resolved by the
run rather than by a path convention. *Newest* means the highest number of
that kind.

The naming policy itself is one rule for every document a tool writes: D-43
names it, D-44 separates a call from a revision, and D-45 is the manifest row
it rests on.

Reason: a second search in a live run replaced the first pass's queries,
answers and register in place, and a recorded run was abandoned because the
finding it was opened to establish no longer had its evidence. Re-querying is legitimate -- a rider's day can turn on something
that may have changed since an entry was cached, which is what `--refresh` is
for -- and what has to be stopped is a re-query silently taking the place of
the record of the first one. It is held by the tool rather than by the
procedure because the failure is that nobody thought about it, so an
instruction to think about it is the one remedy that cannot work.

Rejected: refusing a second search, which forbade a legitimate re-query to
protect documents written at fixed paths; and versioning the pass, which would
make every reader decide which set is current. A number is another call and
supersedes nothing, and a consumer that wants the latest asks the run for it.

### D-27 — An area is measured against the route's own density, not a fixed count

The density rule reads the route-bins table and finds the stretches dense
enough in one category to spend an allowance *in* rather than to visit one
place in; `propose-stages` lists them on each day it passes, with their
`peak_ratio` (D-58). A candidate stretch is a run of kilometres at or above a factor
(default 2.0) times the route's own mean count per **occupied** kilometre,
extended outward while kilometres stay at or above that mean. It is accepted
when it holds enough candidates to fill the allowance at an assumed ten minutes
each — six for an hour (A-16).

Four things it settles:

- **Relative to the route, not an absolute count.** A count per kilometre is a
  number nothing can justify, and a route's own candidates are the only scale it
  has. Measured over one 65 km route, factors of 2, 3 and 4 select exactly the
  same two town centres, so the factor is not load-bearing over that range —
  which is the property an absolute threshold cannot have.
- **A window, not a bin.** A cluster is a run of route a rider rides into. Two
  levels of one background figure give the core and its approach; on the
  measured route a bin threshold returned km 64–65 with 178 candidates where
  the window returns km 63–65 with 193.
- **The occupancy bound is in the unit of the decision.** Stating it as "enough
  to fill the allowance" rather than as a count is what rejects noise on a flat
  route: where the mean occupied kilometre holds 1.5, a kilometre holding 3
  clears twice the mean and fails the occupancy.
- **The allowance is an input.** How long a rider wants to wander is theirs to
  say; the density answers only whether the stretch can absorb it. Deriving a
  duration from the count would propose thirty hours for a town centre.

**The whole derivation is recorded, not only the selection.** The artifact
carries the background and the core threshold it implies, a scored row for
every bin -- count, per kilometre, per square kilometre, ratio to the
background, its role and its window -- and the stretches that cleared the core
and then failed the occupancy bound. A reader handed only the accepted windows
cannot check the rule without recomputing it, which is doing the work again
rather than reviewing it, and the same argument is why an unmatched stop
carries its whole search (D-25).

A known inconsistency, recorded rather than hidden: the background and the core
are a mean and a multiple of the **raw count per bin**, while every reported
figure is per kilometre. Where a route's bins are not all the same length -- a
final part-kilometre -- that bin's count enters both comparisons as though it
covered a full one. Computing both over per-kilometre densities is the fix and
would change A-16's wording.

The score is carried as a weight per kilometre and per square kilometre of the
corridor searched — the span by twice the radius, which is what makes two
categories comparable at all. Every weight is 1 for now; the sum keeps its
shape so that candidate ranking changes what the score says without a rewrite,
and `heritage`, `wikidata` and `wikipedia` are already kept tags, so a first
weight needs no research.

Weighting happens where an area is read, never in the bins table: that table is
per track and shared by every run over it (D-23), while a request's interests
are per request, so weights written into it would hand the next run someone
else's preferences.

Two things deliberately not done. Categories are not summed into one
"interestingness" figure: a bench and a museum both weighing 1 measures
*built-up*, not interesting, and if that figure is wanted it should be named for
what it measures. And an isolated essential — one shop in a thirty-kilometre
stretch — is not a density finding and no density rule will surface it, its
density being near zero. That is the service-gap machinery, and it belongs in a
day's uncertainties.

### D-50 — An Overpass answer carrying a remark is refused

A response with a `remark` is `OverpassIncomplete`, an `OverpassError`, whether
or not it also holds elements. The category is reported as failed through the
path a 502 already takes; nothing is cached; a cached body with a remark is a
miss. It is not retried: the measured timeouts repeated on every attempt.

Reason: Overpass reports a query it gave up on as HTTP 200 with
`"elements": []` and `remark: "runtime error: Query timed out"` (measured
2026-11-10, `natural`, both instances). Accepted, that is a zero meaning "the
server stopped", reported as "no lake within 2.5 km" and cached across runs —
the false negative D-04 forbids. A remark with elements is the same answer cut
short at an unknown point, so its gap figures would be wrong while looking
complete.

**Revisit on evidence, not on taste.** No answer with both a remark and
elements has been observed. `rejected_elements` in the `overpass_query` event
(D-21) is what would show one; keeping a truncated answer, marked incomplete
and uncached, is the softer rule that evidence could justify.

### D-51 — Tag values are matched exactly, one statement per value

`build_query` emits `["amenity"="cafe"]`, `["amenity"="pub"]`, … rather than
`["amenity"~"^(cafe|pub)$"]`. A key with no value list (`historic`) stays a
key-only filter.

Reason: measured on the same vertices, the two forms returned identical objects
and the regex was the dominant cost — `natural` 52 s against 3 s, `supplies` at
2000 m 64.5 s against 7.5 s, and even single-value `toilets` 13 s against 5.7 s
(docs/plan/future.md § *Query cost*). Exact loses only where many values
meet few vertices (`overnight` 5.6 s against 7.2 s); one rule is kept over a
per-category choice worth about 12 s a pass, paid once per track.

The query text changes, so every cache entry (D-20) is stranded once.

### D-52 — A small radius is queried at 1200 m and filtered back

A category whose radius is at most about 686 m — `water`, `rest`, `toilets` —
is queried at `QUERY_RADIUS_FLOOR_M` (1200 m), with vertices spaced
`1200 − radius` apart, and its answer filtered to its own radius with the
centre tolerance it had before (0.75 × radius). Above that the radius is sent
as it stands, at 0.75 × radius spacing. The response reports `query_radius_m`
beside `radius_m`; `places_outside_radius` fires only for a place past the
query radius.

Reason: an exact statement costs the same at 600 m and 1200 m, so the wider
circle is nearly free and buys sparser vertices — measured per km, `water` 2.4×
and `rest` 1.8× faster at 0.75 × R spacing. Spaced by the margin, every track
point is within it of a vertex, so every place within the radius of the track
is inside a circle however the track winds; the 0.75 × r rule only covers ~93%
of the radius on a straight track, and missed 5 `attraction` objects on a
winding one. The ~686 m limit is where the margin stops being wider than the
default spacing, so the floor never adds vertices.

**Known limitation:** categories at or above the limit keep the uncovered
0.75 × r spacing. Closing it needs R > r for them too, unmeasured in exact form.

### D-73 — Discovery does not query a bare bench

The `rest` category matches `amenity=shelter`, `tourism=picnic_site`,
`leisure=park|picnic_table`, `highway=bus_stop` and `public_transport=platform`,
and no longer `amenity=bench`. A bus stop's `bench=yes` is still a kept tag
(`survey.KEPT_TAGS`), what tells a seat from a bare pole. The `rest` queries
change, so each track's `rest` entries are re-queried once (on
`example/single-day.gpx` the split moves from 60 + 30 vertices to 70 + 20).
Package 0.5.0.

Reason: benches were most of the category on both routes — 315 of 498 `rest`
places on the first — and none of what a question, a brief or a break asked
for; an unnamed bench winning a rest break is the noise slice 8's places
reading kept filtering out by script (owner, 2026-11-16). Slice 8's verdict on
the `rest` extent was "held" on gap length alone; this is the owner's call on
what the places are worth, not a measurement.

Rejected: keeping benches in the pass and hiding them in `query-places` —
density windows and placement would still count them, and two readings of one
pass is the duplication a view exists to remove.

### D-83 — A settlement is a category that labels the route, not a service

Discovery queries `place=city|town|village|hamlet` as the category
`settlement`, at 1.5 km (the `supplies` radius, a starting figure), with
`place` kept as a tag so the rank is read from the place. It is the one
category with `Category.service` false (`places.LABEL_CATEGORIES`), and that
flag keeps it out of every reading a service feeds: it has no gap of its own,
covers no other category's gap (`survey.gap_coverage`), gets no density window
(`stages.route_windows`, beside `overnight`), and is no stop line's match in
`resolve-stops`. Three mapped restaurants in a town are still three mapped
restaurants (D-11, D-29, L-08); the town's name adds no promise.

Cost (slice 8b task 4, D-24's budget of 420): one request on each single-day
route — 176 statements over 64.7 km, 284 over 96.2 km — and two over the
180.9 km multi-day track (420 + 80), about a tenth of each pass's statements.

**The label is span membership** (slice 8b task 7). A D-27 window is called by
every named `place` node whose `at_km` falls inside its span, by rank (city,
town, village, hamlet) and then route order — *Świdnica*, or *Rudnica,
Grodziszcze* — and an area break the same way over its span; a point stop by
the nearest node within the settlement radius (`settlements.label_point`, the
straight line `hypot(along, offset_m)` from the stop's point on the route). No
node, no label: an empty `settlements` is a kilometre range, never a town; a
pass that did not search settlements leaves it None. Beside it, `near` gives
each searched service category a count and up to three names — inside the
span, or within the radius of a point stop, nearest first. D-78's minor kinds
(memorials, wayside crosses and shrines, artwork) are counted and never named
(slice 8b task 15): Świdnica's and Bardo's names had been led by memorials. A window keeps its
span, its `at_km` and its cost: the label adds no reach point and no radius.
A day's windows carrying one label are grouped under one name
(`DayCharacteristics.settlements`, the stage responses' `settlements` rows):
route 1's Świdnica windows of four categories read once, at km 63–64.7. A
group is listed only where one of its windows is a service's or an
attraction's (slice 8b task 10); a group of `natural` windows alone — ponds
around a village — is left out of the day's list, and its windows, stops and
area breaks keep the label. On route 1 that leaves out Żdanów, Jemna,
Rudnica/Grodziszcze, Piskorzów/Dorotka and Lutomia Dolna/Stachowiczki, and
keeps Bardo, Bielawa, Pieszyce, Krzyżowa, Opoczka/Makowice and Świdnica.

**The empty settlement is a result** (slice 8b task 8): a labelled stop whose
every searched service category counts nothing around it reads *Jemna: a
mapped settlement, nothing mapped in it.*, in its notes and the stage
responses' `settlement_reading` — a village whose shop nobody mapped, not road
with nothing there, which reads *Nothing mapped here, not even a settlement.*
(`settlements.empty_reading`). Where something is mapped the counts say it, and
where nothing was searched nothing is said.

**A town in a stop line is a field of its own** (slice 8b task 9):
`StopReading.settlement`, the agent's reading, never split out of a name in
code — that would guess at the rider's words. The town is the `place` node
answering the name, folded as every match is (D-55); two nodes of one name are
a judgement. Its places are those inside the D-27 windows labelled with it,
computed by `resolve-stops` from the pass's own route-bins table, or, where it
has no window, those within 1.5 km of its node — a hamlet and a city alike; a
radius per `place` rank is the alternative kept in docs/plan/engineering.md.
A line naming a facility is matched among the town's places only, by D-55's
rule. A line naming no facility resolves to a position with `settlement` set
and what of its category is in the town listed (named, nearest the track
first, the unnamed counted: D-55), with no reach test and no detour: the name
stands for the route's stretch through the town, not for the node. **The
position is the kilometre the reading gave, where the town holds it** — inside
one of its windows, or within 1.5 km of its node where it has none — and the
node's `at_km` where none was given (amended 2026-11-18, slice 8b task 13). A
kilometre outside the town is unresolved, the two named: *"30min in Bardo"*
read at km 0 had resolved to the node's km 0.52, past `OFF_RIDE_TOLERANCE_KM`,
so a walk before the ride read as a break in it. A planned stop resolved so is
called by the town and cites the `settlement` discovery source its node came
from. On
route 1 *"snack in Żabka in Świdnica"* offers Świdnica's 18 Żabkas and none
from the route's start, and *"lunch in Bielawa"* resolves to Bielawa at km
38.2 with its food places.

**A window's time comes from the rider only**: a stop line (*an hour in
Świdnica*) or a spare-time answer (D-68). A-16's sixty minutes stay a density
threshold and never become stop time; an allowance derived from a window would
be a time nobody gave.

Rejected: an administrative boundary or `addr:city` as membership
(docs/plan/engineering.md § *A settlement is a category*).

### D-84 — Discovery searches a first pass; the request fetches the rest, and an unfetched category is not searched

`find-places-along-route` searches the first pass — `food`, `supplies`,
`rest`, `attraction`, `natural`, `settlement` — whatever the request says, and
before one exists. The rest is fetched on demand, and **the trigger is the
request record, never a flag** (D-54's rule for a rider-owned fact; the
`--categories` option is removed): `overnight` for any request that is not a
single day (`days != 1`), and the categories in
`preferences.extra_categories`, which the agent maps the rider's words onto
(*water every 20 km*, *toilet stops*), the words in `stated`. The schema accepts
only the on-demand categories there (`places.ON_DEMAND`).

**A call carries what the run's newest pass answered and fetches what is
missing**, into a new pass: a category it answered (`ok`) with the same track,
radius overrides, spacing, query budget and endpoint is carried with its
source records; one that failed, was not searched or was searched otherwise is
fetched. The row names `fetched` and `carried_from`, and the pass is derived
from the carried pass and the request record. `--refresh` carries nothing.

The response's message says what the call fetched beside the counts: how
many categories came from the cache, with the entries' age range, how many
were queried, with their time, and how many were carried (slice 8b task 12) —
route 1 replayed offline reads *6 categories: 6 from cache (2 h-5 days old)*.
Run `20261118T172107Z` had told the rider a pass was all cached while `rest`
was queried for 125 s.

**A category not searched reads as not searched, never as none found** (D-04):
`CategoryResult.searched` false, `status: not_searched` with no figure in the
pass and the route-bins table; listed in every gap's
`longest_gap_unknown_categories` and said apart from a failure in the gap's
sentence; named in the response's message; left out of `discovered_places`'
categories, so a break searching it says *not searched*; written by
`save-report` as a *Not searched* row per category into the report's Source
register, from the pass the plan was derived from (slice 8b task 11), not left
to the prose; left out of
`query-places --stretches`, which names it, and of the day's `supplies_gap`
reading, which is unknown rather than read where supplies was not searched
(D-88). `propose-stages` refuses a request that is not a single day over a
pass without `overnight` (`overnight_not_searched`).

Reason: route 2 (`20261118T111127Z`) reported a 95.7 km water gap from one
broken tap while 52 shops and 32 food places stood inside it, and queried 10
toilets nothing reads; every run re-used one track and single-day requests,
where `overnight` is not read. A later trigger from a reading — a long gap on a
hot day — needs a weather or season input that does not exist.

Rejected: a tool flag for the categories (the request is where a rider-owned
fact lives, and a flag is a second path to the same choice); a pass that
re-queries what the previous one answered (the cache serves it, but an expired
or disabled cache would send it again for nothing); a no-op without a new pass
when nothing is missing (one path, and every pass names what it holds).
