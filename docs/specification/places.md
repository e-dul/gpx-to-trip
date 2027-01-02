# Specification: Place discovery

What is searched along the route, through Overpass, and how an area is
measured. The requirements and assumptions every topic reads,
and the index of decisions, are in [index.md](index.md).

### D-10 — Place discovery is cheap first, deep later

**Rule.** A bounded discovery pass locates candidate settlements, water, and
resupply along the track, returning positions along the route and little
else, *before* stage boundaries are chosen. Deep per-place research runs after
the boundaries exist, only for places the chosen stages can reach.

**Why.** A boundary chosen without knowing where the next settlement is cannot
become an overnight area, which is how R-04 fails in practice rather than on
paper. Researching every candidate first spends the research budget on places
no day arrives at. It is why procedure §3 runs before §4.

**Rests on.** R-04.

### D-11 — OpenStreetMap through Overpass is the place data source

**Rule.** `find-places-along-route` queries OpenStreetMap through a public
Overpass endpoint. Presence in OpenStreetMap is never taken as verification
that a place exists, is open, or is reachable; absence is a negative search
result, never evidence that nothing is there. One kind of place comes from
elsewhere: one the rider named that only a Wikipedia article holds (D-123). A
report built on the data attributes OpenStreetMap contributors, the data being under the Open Database
License.

**Why.** Authorised deliberately: it is the project's first external data
service, and it sends the route's coordinates to a third party. D-10 requires
candidates before stage boundaries exist, and nothing else available gives
positions for settlements, water, and shops along an arbitrary track.
Overpass is free, needs no account, and its fair-use limits are compatible
with a few dozen requests per planning run. Revisit if a run's request count
becomes a problem, at which point a local extract or a self-hosted instance is
the documented route rather than querying harder.

Rectangles replaced circles (owner, 2026-12-03). On both example routes
rectangles lost no place the circles found in 73 comparisons, found places
within the radius they missed (up to 48 a category), and answered 2–10×
faster; 10 km was the fastest stretch for every category, since shorter ones
at a wide radius overlap and the server scans the same ground again. The cost
is transfer filtered locally, up to 60% of an answer. The server's speed moves
5–10× between days, so forms are compared at one hour (2026-12-07: boxes
2.4–5× faster, nothing lost); a run's time, route 1's pass 85–152 s that day,
is monitored across runs.

The retries answer what the public instance did: of 252 queries in 52 runs,
246 answered, 3 failed on a 502 or 504 after the single retry then made, 2 on
a body that was not JSON and 1 on a timeout remark; none drew a 429
(2026-11-26). The error page's message was first kept in a route-1-baseline
smoke run (2026-12-26): 12 refusals in two calls, all `duplicate_query`,
each within 116 s of the runner's probe sending the same query, and every
answer more than 142 s after it, against the declared 120 s. They were the
only failed attempts in 348 recorded queries. Smoke run 1's nine pages
(2026-12-11, about half a second each, their message lost) also followed
the probes.

**Rejected.** Circles, one `around` per vertex spaced 0.75 × the radius: they
stood for the linestring form, which matched nothing, and left part of the
radius uncovered. Retrying a `duplicate_query` page, on the gateway schedule
or once after the declared timeout (owner, 2026-12-27): every page read came
after the smoke runner's probes, which now wait the timeout out, and the
reading of the server rests on these timings, no published source.

**Rests on.** D-10.

**Detail.** How it queries, and why:

- **Padded rectangles over 10 km of track.** Each 10 km stretch's bounding
  box, over every track point in it and padded by the category's own radius,
  is one rectangle, which covers the radius on any track shape; a request is
  one tag group's union of one statement per exact filter per rectangle. One
  query for every category would lose them all to a single timeout.
- **The answer is filtered back to the radius** by each place's centre, with
  a tolerance of 0.75 × the radius for a way reported by its centre. A place
  past the radius is expected, the corners reaching past it; one whose centre
  lies outside every rectangle of its request is `places_outside_radius`.
- Tag values are matched exactly, one statement per value, never by regex
  (D-51); a request holds at most the statement budget (D-24). Each category
  is queried at its own radius: a rectangle has no vertices for D-52's 1200 m
  floor to space apart.
- `nwr` with `out center`, because campsites and many guest houses are mapped as
  ways or relations and a node-only query misses most of them.
- A radius per category: four kilometres is a reasonable detour to an overnight
  area, four hundred metres is the limit for a water tap (A-10).
- Queries declare a timeout. A gateway status (502, 503, 504) or a lost
  connection is retried up to three times, waiting 5, 10 and 20 s: a full
  queue on the public instance takes longer to clear than one short wait, and
  waiting costs far less than re-querying a category given up on. HTTP 429 is
  retried once, honouring `Retry-After`; a second 429 gives the category up.
  The next category is then held for the wait that second 429 asked for (owner,
  2026-12-31), not sent at once.
  A body that is not JSON is not retried, Overpass's error page included. Its
  attempt keeps the server's error text where the body is that page
  (`server_error`, and the error names it), else the body's first 200
  characters (`body_head`); on the page those hold only its preamble on the
  data's licence. The one message read so far is `duplicate_query`: the
  server refuses a query from one address while the same query, sent less
  than its declared timeout ago, still holds a slot. A run asks a query once,
  so it meets the page only after something else on its address sent the same
  query: the smoke runner's live probes, which wait out the timeout before the
  session starts.
- The query text and the raw response are written into the run beside the parsed
  artifact, and every query becomes a `Source` record.
- A request names itself by the prefetch's user agent, its contact the
  user's (D-80).

What it must never imply:

- Presence in OpenStreetMap is not verification that a place exists, is open, or
  is reachable. Absence is a negative search result, not evidence that nothing
  is there — `places_not_found` is worded accordingly, and a failed query
  reports `null` rather than zero (D-04).
- `offset_m` is a straight line to the nearest recorded track point, not a
  detour distance; a detour is D-49's.
- Data is under the Open Database License. Any report built on it must
  attribute OpenStreetMap contributors.

### D-20 — Overpass answers are cached locally once believed, and a hit says how old it is

**Rule.** Overpass answers are cached on disk in `.cache/overpass/` beside the
run directories, keyed on `sha256(cache_format_version, endpoint,
query_body)`, outside `fetch`, never inside it or around its transport: the
cache holds only what `fetch` believed. `fetch` believes an empty answer only
once it was asked twice and the server's `/status` then answered; a 5xx, a
timeout or a lost connection there makes it a failure, the server at
capacity. A failure is never cached. A hit's own fetch time travels into the
`Source` record's `retrieved_at`, and otherwise a hit and a miss answer
identically but for the cache flag; an entry expires after thirty days, seven
if its answer was empty; a damaged entry is a miss.

**Why.** Caching was held back until a run measured the need — about 54
seconds per category over a 65 km route, reproduced across two runs. After
D-51 and D-52 it is 3–45 s per category and about 90 s for a typical
five-category pass: smaller, still once per track, and still worth not
repeating. It also reduces load on a free public service, which Overpass's
usage policy asks for independently of speed. The key holds the category's
tags, its radius and the request's rectangles by construction, so a changed
query misses rather than answering a question that was never asked. What
makes a cache acceptable at all is that a cached answer is distinguishable
from a fresh one; that is sufficient for OSM facts and explicitly not
sufficient for the volatile claims research establishes, which is why §5
retrievals are not cached.

What it must not keep is a false zero. Nothing in an empty body tells a true
zero from a dropped one, which a public instance at capacity returned with
HTTP 200 and no remark, 11 minutes after two calls returning hundreds. Asking
twice lowers the cost without ruling one out, and an empty answer whose second
ask failed is not a zero (owner, 2026-11-22): replayed on route 2's second
`food` query, empty then 504 was returned as a confirmed zero, 13 places where
34 are mapped, and cached seven days. The server's status page says what the
body cannot: at capacity, overpass-api.de's answered HTTP 502 «currently at
capacity» within a second, while two answering instances' answered 200
(2026-12-22). The check was the planner's, by a skill line no test checked
(owner, 2026-12-03: «are technical details relevant here?»); it is the
tool's, one request on the empty path only.

The cache sits outside `fetch` because the second ask carries the
byte-identical query: a cache inside `fetch` or around its transport would
answer it from the entry the first ask had just written, and the guard would
silently stop existing. A run keeps its own copy of every raw response
regardless, so a closed run stays readable after the cache is pruned or
expires.

**Rejected.** Reading the status page's free slots as the load: they are this
address's, held after each of its queries, so an answered page is a server
answering and nothing more. A third ask of the interpreter: a server at
capacity answers it empty as readily. A key on the request: one request makes
many queries, and a request digest also changes with the title or the start
date, which affect no query — so replanning the same track would miss
everything, and replanning is the session where hits matter. A cache inside a
run directory: it would be listed among that run's artifacts and would be
inert, since the only query a single run repeats is an empty answer's second
ask.

**Rests on.** R-05, D-11.

**Detail.** The category and the chunk span are stored as metadata so entries
can be read and later pruned without being matched on.

- **An empty answer's checks.** The second ask is a request like any other,
  with the same retries (D-11), and a failure after them fails the category,
  with no third status beside an answer and a failure. The status request is
  one, not retried (`OverpassBusy` where it fails), logged among the query's
  attempts (D-21) as `status` with its reading and what the page said, never
  the `Connected as` line, which is the caller's address. A status page that
  is not one, or a 4xx (an instance without it), lets the empty answer stand.
- **A failure is never cached.** Storing a timeout would turn a transient
  outage into a persistent "nothing is known here", which is the opposite of
  what `places_query_failed` means.
- **A hit is not a fresh retrieval.** The entry's own fetch time travels into
  the `Source` record's `retrieved_at`, so a report can never present cached
  evidence as newly checked (R-05, D-12). The retrieval time and the cache
  flag are the only differences between a hit and a miss, and that is a
  tested invariant.
- **An entry expires.** Thirty days for an answer with elements, seven for an
  empty one, because "nothing found" is the answer most likely to be wrong and
  the cheapest to ask again. Past that it is a miss, decided by the cache, so
  no caller weighs an age against a policy.
- **A damaged entry is a miss, not an error.** An unreadable, truncated or
  foreign entry is ignored and re-queried; a cache must not be able to fail a
  planning run.

### D-21 — Every Overpass query is its own event in the run log

**Rule.** `events.jsonl` carries an `overpass_query` event per category per
request, alongside the `tool_call` event for the subcommand. A query refused
under D-50 also carries the server's `remark` and `rejected_elements`, the
count it returned and the pass discarded.

**Why.** One call to `find-places-along-route` sends a query per category per
request, so a single `tool_call` record cannot say what any one of them cost.
Without the per-query event a cache hit appears in the log as a
two-millisecond Overpass query that never happened, and the measured cost of a
category — the figure D-20 rests on — exists only in whatever terminal someone
had open.

**Rests on.** D-11.

**Detail.** The event carries the category, the request and its span, the
rectangle count, the statement count, the radius, a short digest of the query,
the duration, the outcome, `attempts` — each request the query took, retries
and confirmations included, with its own outcome, so an answer after a 504 does
not log as one that came first time — and, for a cache hit, which took none,
`cached: true` with the entry's age in seconds.

### D-22 — A discovery pass is a numbered call, and a second search destroys nothing

**Rule.** A pass is a numbered call -- `places-<NNN>`, with the figures that
distinguish it in the document's row (D-45) rather than in its name -- and
its queries, answers and register are numbered with it, so discovery may be
run at several settings in one run.

Every consumer names the pass it read — the document, its number and the
parameters it was written with — resolved by the run rather than by a path
convention. *Newest* means the highest number of that kind. The naming is
D-43's to D-45's.

**Why.** A second search in a live run replaced the first pass's queries,
answers and register in place, and a recorded run was abandoned because the
finding it was opened to establish no longer had its evidence. Re-querying is legitimate -- a rider's day can turn on something
that may have changed since an entry was cached -- and what has to be stopped is a re-query silently taking the place of
the record of the first one. It is held by the tool rather than by the
procedure because the failure is that nobody thought about it, so an
instruction to think about it is the one remedy that cannot work.

**Rejected.** Refusing a second search, which forbade a legitimate re-query to
protect documents written at fixed paths; and versioning the pass, which would
make every reader decide which set is current. A number is another call and
supersedes nothing, and a consumer that wants the latest asks the run for it.

**Rests on.** None.

### D-27 — An area is measured against the route's own density, not a fixed count

**Rule.** The density rule reads the route-bins table and finds the stretches
dense enough in one category to spend an allowance *in* rather than to visit
one place in; `propose-stages` lists them on each day it passes, with their
`peak_ratio` (D-58). A candidate stretch is a run of kilometres at or above a
factor (default 2.0) times the route's own mean count per **occupied**
kilometre, extended outward while kilometres stay at or above that mean: a
window, not a bin, and relative to the route, not an absolute count. It is
accepted when it holds enough candidates to fill the allowance at an assumed
ten minutes each — six for an hour (A-16) — the occupancy bound being in the
unit of the decision rather than a count. The allowance is an input: how long
a rider wants to wander is theirs to say, and the density answers only whether
the stretch can absorb it.

**Why.** Relative to the route, not an absolute count: a count per kilometre
is a number nothing can justify, and a route's own candidates are the only
scale it has. Measured over one 65 km route, factors of 2, 3 and 4 select
exactly the same two town centres, so the factor is not load-bearing over that
range — which is the property an absolute threshold cannot have.

A window, not a bin: a cluster is a run of route a rider rides into. Two
levels of one background figure give the core and its approach; on the
measured route a bin threshold returned km 64–65 with 178 candidates where the
window returns km 63–65 with 193.

The occupancy bound is in the unit of the decision: stating it as "enough to
fill the allowance" rather than as a count is what rejects noise on a flat
route: where the mean occupied kilometre holds 1.5, a kilometre holding 3
clears twice the mean and fails the occupancy.

The allowance is an input: deriving a duration from the count would propose
thirty hours for a town centre.

**Rejected.** Two things deliberately not done. Categories are not summed into
one "interestingness" figure: a bench and a museum both weighing 1 measures
*built-up*, not interesting, and if that figure is wanted it should be named
for what it measures. And an isolated essential — one shop in a
thirty-kilometre stretch — is not a density finding and no density rule will
surface it, its density being near zero. That is the service-gap machinery,
and it belongs in a day's uncertainties.

**Rests on.** A-16, D-23.

**Detail.** **The whole derivation is recorded, not only the selection.** The
artifact carries the background and the core threshold it implies, a scored row
for every bin -- count, per kilometre, per square kilometre, ratio to the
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
shape so that candidate ranking changes what the score says without a rewrite.

Weighting happens where an area is read, never in the bins table: that table is
per track and shared by every run over it (D-23), while a request's interests
are per request, so weights written into it would hand the next run someone
else's preferences.

### D-50 — An Overpass answer carrying a remark is refused

**Rule.** A response with a `remark` is refused as incomplete, whether or not
it also holds elements. The category is reported as failed through the
path a 502 already takes; nothing is cached; a cached body with a remark is a
miss. It is not retried: the measured timeouts repeated on every attempt.

**Why.** Overpass reports a query it gave up on as HTTP 200 with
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

**Rests on.** D-04, D-11.

### D-51 — Tag values are matched exactly, one statement per value

**Rule.** A query sends `["amenity"="cafe"]`, `["amenity"="pub"]`, … rather
than `["amenity"~"^(cafe|pub)$"]`. A key with no value list (`historic`) stays
a key-only filter.

**Why.** Measured on the same vertices, the two forms returned identical
objects and the regex was the dominant cost — `natural` 52 s against 3 s,
`supplies` at 2000 m 64.5 s against 7.5 s, and even single-value `toilets` 13 s
against 5.7 s. Exact loses only where many values
meet few vertices (`overnight` 5.6 s against 7.2 s); one rule is kept over a
per-category choice worth about 12 s a pass, paid once per track.

**Rests on.** D-11.

### D-73 — Discovery does not query a bare bench

**Rule.** The `rest` category matches `amenity=shelter`,
`tourism=picnic_site`, `leisure=park|picnic_table`, `highway=bus_stop` and
`public_transport=platform`, and not `amenity=bench`. A bus stop's `bench=yes`
is still a kept tag, what tells a seat from a bare pole.

**Why.** Benches were most of the category on both routes — 315 of 498 `rest`
places on the first — and none of what a question, a brief or a break asked
for; an unnamed bench winning a rest break is the noise the recorded runs kept
filtering out by script (owner, 2026-11-16). It is the owner's call on what the
places are worth, not a measurement.

**Rejected.** Keeping benches in the pass and hiding them in `query-places` —
density windows and placement would still count them, and two readings of one
pass is the duplication a view exists to remove.

**Rests on.** D-11.

### D-83 — A settlement is a category that labels the route, not a service

**Rule.** Discovery queries `place=city|town|village|hamlet` as the category
`settlement`, at 1.5 km, `place` kept as a tag so the rank is read from it. It
is the one category that is not a service: no gap of its own, no cover for
another's, no density window, no stop line's match. It labels the route: a D-27
window or an area break by every named node inside its span, by rank (city,
town, village, hamlet) then route order; a point stop by the nearest node within
1.5 km; with no node, by the town most addresses there give, two at least and no
tie; else by nothing, unknown where settlements were not searched. A stop may
list the places to see during it, by reference and by the rider's word: they
share its minutes, add no detour, and their findings are read when the report is
written. A stop may be time in a dense area (D-78a), where the rider takes one.

**Why.** Three mapped restaurants in a town are still three mapped restaurants
(D-11, D-29, L-08); the town's name adds no promise, and a count sharpens only
as far as the mapped hours go: *two of three mapped as open at 12:40, one
unmapped*, never further. On the multi-day track nine sights agreed for two town
blocks stood only in the request's lines and a copied checklist, so neither
stop's row told what research had found; on a shorter one a park's row said
nothing was found while the merge held the visit and the price of the ruin in it.

**Rejected.** An administrative boundary or `addr:city` as membership, a name apart
(docs/plan/future/v3.md, the section on a settlement). A radius per `place`
rank in place of 1.5 km from a town's node, the alternative kept in
docs/plan/future/v3.md. For the places to see during a stop: each a stop of no
minutes, nine rows for two blocks and a detour counted for each; all within a
radius, which at 300 m missed two of the five agreed and took in memorials
nobody asked for; the findings stored at the stop, wrong after the next research;
a text in its note, which no page can lay out and no check can read.

**Rests on.** D-27.

**Detail.** The 1.5 km is the `supplies` radius, a starting figure. Cost at
D-24's budget: one request on each single-day route — 176 statements over
64.7 km, 284 over 96.2 km — and two over the 180.9 km multi-day track (420 + 80),
about a tenth of each pass's statements.

**The label is span membership.** Beside the label, each searched service
category gives a count and up to three names — inside the span, or within the
radius of a point stop, nearest first. A minor kind the pass set aside (D-84)
is not in it, so it is not counted; one the request asked for is counted and
never named: the names of two towns had been led by memorials. A window keeps
its span, its position and its cost: the label adds no reach point and no
radius. A day's windows carrying one label are grouped under one name, listed
only where one of its windows is a service's or an attraction's; a group of
`natural` windows alone — ponds around a village — is left out of the day's
list, and its windows, stops and area breaks keep the label. A label is one
name, or several in that order, as in *Name, Name*; none is a kilometre range,
never a town. On route 1 that
leaves out five such groups and keeps six, a town's four categories read once.

**The empty settlement is a result**: a labelled stop whose every searched
service category counts nothing around it reads *Name: a mapped settlement,
nothing mapped in it.* — a village whose shop nobody mapped, not road with
nothing there, which reads *Nothing mapped here, not even a settlement.* Where
something is mapped the counts say it, and where nothing was searched nothing
is said.

**A town in a stop line is a field of its own**, the agent's reading, never
split out of a name in code — that would guess at the rider's words. The town
is the `place` node answering the name, folded as every match is (D-55); two
nodes of one name are a judgement. Its places are those inside the D-27
windows labelled with it, or, where it has no window, those within 1.5 km of
its node — a hamlet and a city alike. A line naming a facility is
matched among the town's places only, by D-55's rule. A line naming no
facility resolves to a position in the town, with what of its category is
there listed (D-55), no reach test and no detour: the name stands for the
route's stretch through the town, not for the node. **The position is the
kilometre the reading gave, where the town holds it** — inside one of its
windows, or within 1.5 km of its node where it has none — and the node's where
none was given. A kilometre outside the town is unresolved, the two named:
*"30min in a town"* read at km 0 had resolved to the node's km 0.52, past the
start, so a walk before the ride read as a break in it. A planned stop resolved
so is called by the town and cites the settlement source its node came from.
On route 1 *"snack in Żabka in a town"* offers the town's 18 Żabkas and none
from the route's start.

**The town its addresses give** (owner, 2027-01-01) names the city a track
enters, whose node lies kilometres off. It is read from the pass's places when
a label is needed and stored nowhere. Spellings count together. A line naming
such a town resolves to the middle one of its addresses, or to the kilometre
given where they surround it, and cites those places' sources. It is a name
only: a town with a node takes no window its node lies outside of, and an
overnight area is never named by addresses, since a pin takes the first area
of its name (D-103). Of 34 stops with no label in 13 recorded runs, 19 gain one.

**The places to see during a stop** are the agent's reading of the rider's line,
or what the rider agreed in the conversation, in the order agreed. The map's name
is written from the pass beside the rider's word. A reference the pass does not
hold is refused, and so is a place the request declines. A stop that is itself a
place carries the rider's word the same way, its own name staying the map's, or
the rider's word where the map has none. Research prices a visit to one place;
the stop's minutes stay the rider's for the whole, the two shown side by side.

**Time in a dense area** is a stop at a cluster, suggested beside single sights and
in the plan only on the rider's yes, its minutes theirs. Which comes first where a
day has several is the ranking's order: by their count, a hill of 38 caves came
before a castle's town. It is named by any of its sights and stands where the track
passes the nearest, whose detour it costs: of the areas on the recorded routes some
lie 700 m to 2 km off. Its figures are the town, the stretch, and the count of
named sights, which the report tells with whose the choice is. They are no D-27
window: a cluster is measured on the ground, and one wholly to one side of the
track has no length along it. Its town is the one six of its sights stand within
700 m of, or that their addresses give; a hill or a line of forts has none. Found
over the whole pass, it may count more than a day's ranking where a night cuts it.

**Sightseeing time with no place picked** (owner, 2027-01-02), in a dense area or in
a town that has one (its largest), is said when the line is read, as information,
with the group's first five places in ranked order to offer. Where the rider picks
none, the report lists those as the map's, each with what is known of it, never as
picks: an hour in Olkusz, with nine sights mapped there, had shown none.

**A window's time comes from the rider only**: a stop line (*an hour in a
town*) or a spare-time answer (D-68). A-16's sixty minutes stay a density
threshold and never become stop time; an allowance derived from a window would
be a time nobody gave.

### D-84 — Discovery searches a first pass; the request fetches the rest, and an unfetched category is not searched

**Rule.** `find-places-along-route` searches the first pass — `food`,
`supplies`, `rest`, `attraction`, `natural`, `settlement` — whatever the
request says, and before one exists. The rest is fetched on demand, and **the
trigger is the request record, never a flag** (D-54's rule for a rider-owned
fact): `overnight` for any request that is not a single day (`days != 1`), and
the categories in `preferences.extra_categories`, which the agent maps the
rider's words onto (*water every 20 km*, *toilet stops*), the words in
`stated`; only an on-demand category or a minor kind is accepted there. What
is never researched stays out of the query, and the pass sets the minor kinds
aside after the fetch (Detail): those were searched, so never *not searched*;
a category not fetched is not searched.

**Why.** What is never researched stays out on the owner's call (2026-12-03):
a rider asks for a lake by name. The glance kinds (owner, 2026-12-03): a grave
and a stone cross were weighed as a palace, and a grave, the only named place
of its span, was a 1-h rest's pick and rank 3 of 77 in the research order; a
sweep of the `historic` values over both routes' passes grouped the glances
(route 1: 17 stones, 8 pieces of rolling stock and guns in reach, route 2: 6
and 8).

Route 2 reported a 95.7 km water gap from one
broken tap while 52 shops and 32 food places stood inside it, and queried 10
toilets nothing reads; the minor kinds, 160 and 151 places, were all cut
and none researched; every run re-used one track and single-day requests,
where `overnight` is not read; route 2's rider named a set-aside sculpture.
A trigger from a reading (a long gap on a hot day) needs a weather input.

**Rejected.** A tool flag for the categories (the request is where a rider-owned
fact lives, and a flag is a second path to the same choice); a flag on each
set-aside place (every reader would filter it: D-73's two readings of one
pass).

**Rests on.** D-54, D-83.

**Detail.** **What is never researched stays out** (owner, 2026-12-03). The query
leaves out unnamed `natural=water` and `water` of `wastewater`, `basin`,
`river`, `stream` or `canal`, and unnamed `historic=building`; a rider asks
for a lake by name. The minor kinds (`MINOR_KINDS`) come back with `historic=*`
whatever is asked, so the pass sets them aside after the fetch, in each
category's `set_aside`, counted per kind; nothing lists or counts them. A
minor kind is a glance, a single object looked at in passing, by a name over
the tag values that make one (a tag of several `;` values matches by any):
`wayside_cross`, `wayside_shrine`, `memorial` (`memorial`, `monument`, `tomb`,
`grave`), `marker` (`stone`, `boundary_stone`, `milestone`), `exhibit`
(`cannon`, `aircraft`, `tank`, `locomotive`, `railway_car`, `vehicle`, `plough`,
`roadroller`) and `artwork`. A kind the request names in `extra_categories`
(from *murals*, *roadside shrines*, *penance crosses*) stays, and is ranked as
any attraction, a glance in weight (D-87): to put it first the request also
names it in `interest_categories` (D-53); a later request naming one restores it from the carried
`set_aside` with no query. A stop line naming a place asks for it: its name
is matched among them too, never a nameless line's options, and the stop is
found by reference. Searched, so never *not searched*.

**The first pass has two groups** (owner, 2027-01-01): what a first proposal is
made from (`overnight`, `settlement`, `food`, `supplies`, `attraction`), and
`natural` with `rest`. A call may ask for the first alone; the next call
carries it (D-84a) and adds the rest. This is when a category is fetched, not
whether, which stays the request's. Before a request exists the first group
holds `overnight`, which a single-day request leaves out. A pass of the first
group alone says so in its row. The days and nights are offered from it; no
variant is, since its breaks need `natural` and `rest`
(`breaks_still_searching`), and a line it leaves unresolved is said to be still
searched (`stops_still_searching`). A second group whose queries failed was
searched, so it holds nothing up.

### D-84a — A pass carries what it answered, and says what it did not search

**Rule.** A call carries what the run's newest pass answered and fetches what
is missing, into a new pass: a category it answered (`ok`) with the same track,
radius overrides, segment length, query budget and endpoint is carried with its
source records; one that failed, was not searched or was searched otherwise is
fetched. The row names `fetched` and `carried_from`, and the pass is derived
from the carried pass and the request record. A refresh carries nothing but the
places looked up by name (D-123). A
category not searched reads as not searched, never as none found (D-04), with
no figure in the pass or the route table; a category whose query failed stays
failed, and whoever reads the pass reads it as unknown, as one not searched
is.

**Why.** The response's message says what the call fetched, since a run had
called a pass cached while `rest` was queried for 125 s. A category whose query
failed stays failed on the owner's decision (2026-11-22).

**Rejected.** Re-querying what the previous pass answered (an expired or
disabled cache would send it again for nothing); a no-op without a new pass
when nothing is missing (one path, and every pass names what it holds).

**Rests on.** D-04, D-22, D-84.

**Detail.** **A call carries what the run's newest pass answered.** The
response's message says what the call fetched: how many categories came from
the cache, with the entries' age range, how many were queried, with their
time, how many were carried. It names the categories not searched and the kinds
set aside with their descriptions from the code, which §1's first summary says
in one line.

**A category not searched reads as not searched, never as none found**
(D-04): unknown inside every gap and said apart from a failure; named in the
response's message; *not searched* for a break that would search it; a *Not
searched* row of the report's Source register, written by the template from
the pass the plan was derived from, not left to the prose; and unknown, not
read, in a stretch's or a day's supplies reading (D-88). A request that is not
a single day over a pass without `overnight` is refused at stage proposal.

**A category whose query failed stays failed** (owner, 2026-11-22). It is no
searched category of a stop, whose search lists it with those not searched and
whose note says it failed, and it does not stand for a pass with `overnight`.
It is said apart where it is reported: a *Search failed* row of the report's
Source register, a line under the backups where it is one of theirs, and a
warning of `validate-plan` (D-28). The pass they read is the one the plan's
stage proposal read: the stop candidates may name an earlier one, whose failure
a later pass mended.

### D-100 — A test answers the network from recordings, below the cache

**Rule.** With `GPX_TO_TRIP_RECORDINGS` naming a directory, every request
discovery and the prefetch send is answered from the recordings there and
never sent: Overpass's by the query text whatever the endpoint, the prefetch's
by the URL. The cache is off for that call. The answer is made in place of the
HTTP call, below the cache, so the retry, an empty answer's confirmation, the
remark's refusal (D-50) and parsing run as against the server, and a recorded
504 reaches the retry as a 504 does. A miss — a key with no recording, or a
request past its last attempt — stops the call with `recording_missing` naming
the key. Never a request to the service, a failed category or a failed fetch,
and never "nothing found": it is a hole in the fixture, not evidence about the
route.

**Why.** The cache is no fixture. It expires (route 1 hit 7 of 7 queries on
the day, 0 in 31 days), holds no failure by design, and holds no prefetch; a
replay that refused the network answered only from what the cache still held.
An environment variable, because a planner starts the CLI as a subprocess and
writes its own calls. The guard, because a recording repeats an answer and
cannot say it was wrong: of 17 faults injected into route 1's replay, half the
`rest` places or a 50 km stretch of them missing read as valid as the control
(2026-11-22), and one place in 20 moved to the next track point passed every
property and route 1's baseline (2026-11-26).

**Rejected.** An HTTP-recording library (a dependency recording at the socket,
for two calls already parameters); the cache with its expiry off (the
confirmation would be answered by the entry the first attempt wrote, D-20); a
live request on a miss (a test would pass on today's web and fail on
tomorrow's).

**Rests on.** R-05, D-11, D-50.

**Detail.**

- **A recording:** one per key, an ordered list of attempts, each an answer
  with its status, its body and when it was fetched, an HTTP error, or a lost
  connection, served one per request in that order. It never expires.
- **Served at once, or as the server was:** with
  `GPX_TO_TRIP_RECORDED_DELAYS=on` an Overpass answer is held back for the
  seconds the server took over it, kept as the attempt's `took_s`; an answer
  that holds none is a miss.
- **The run records it:** a replayed call's `tool_call` event names the
  recordings, and a source record's `retrieved_at` is the recording's fetch
  time, so replayed evidence never reads as a live retrieval (R-05), as a
  cache hit does not (D-20).
- **One module reads them** (`recorded`): it reads files and raises the
  standard library's HTTP errors, and opens no connection, so the network stays
  `overpass`'s and `prefetch.fetch`'s, and each still takes its HTTP call as a
  parameter.
- **Made from a run:** a run's raw answers, its queries and each query's
  attempts (D-21) are its recordings, contact tags scrubbed and the
  OpenStreetMap attribution kept. A third party's page is never one: an
  authored stand-in takes its place. Re-recorded by hand, live, and reviewed
  apart from any change of what a test expects.
- **Guarded by places known independently:** a track's probe file names
  places the rider knows, spread over the route, never chosen from a tool's
  output; a re-recording whose pass misses one is not written.

### D-101 — What a ride date is, read from a store of local facts

**Rule.** What a ride date is, is read from a store of local facts, one file
per country in the package (`src/gpx_to_trip/data/local-facts/<CC>.json`), and
not from a calendar. The ride's country is on the request beside its zone, as
`stretches`. A date is known only where a complete year's list says so; else
it is unknown (D-04), and the places a trading ban covers read unknown, the
reading naming why, on a ban day, an early-closing day, and wherever the
status is unknown. Where no rule is stored, an unknown ban reads the supplies
shops unknown rather than open. A chain's facts are leads, never verified; one
about a single date is read for that date only. A plan cites each local fact
its day's hours readings rest on as a day assumption, never as a source of
the run. The store grows by extraction only, never while a run plans.

**Why.** `opening_hours` knew no calendar. A `PH` value read unknown on every
day, so Auchan's `Mo-Sa 08:00-22:00; Su 09:00-21:00; PH off` lost an ordinary
Friday's verdict, and a value without one read a Dino open on a non-trading
Sunday the law closed it. The sweep (owner's design rounds, 2026-12-01) found
the ban works on data the runs hold, and the `PH` fix needs a whole year's
holidays. Decided by the owner, 2026-12-01; point 4 of the detail, 2026-12-02.
A fact gained its date (owner, 2026-12-21) when two of the store's four chain
facts, Dino's and Biedronka's hours on Sunday 6 December 2026, were cited in a
July 2027 trip's assumptions (`20261221T143734Z-multi-day-alt`): with no date
the reading could not tell them from a standing rule.

**Rejected.** A calendar computed from the statute's rule, or kept by hand; the
country from OSM's boundaries (a new query and data layer) or from the zone
(Europe/Berlin covers DE, DK, NO and SE); a store under `runs/` (unreviewed,
unversioned, a fresh checkout reading every holiday unknown); a store runs
write, workers reporting facts typed, a chain's hours derived from OSM
(docs/plan/future/v3.md § Research).

**Rests on.** R-05, D-04, D-06d, A-03.

**Detail.**

1. **The ride's country** is on the request beside its zone, as
   `stretches`: a list of stretches of the route, each a `country` (ISO
   3166-1 alpha-2) and a `time_zone`, one in V1; a later entry starts at a
   `from_km`, ascending, and two neighbours never hold the same pair, so PL,
   CZ, PL is three. The agent fills the country as it fills the zone, from
   the route's country unless the rider names it (A-03, D-75). A reader asks
   for the stretch at a kilometre. A request recorded with one `time_zone`
   reads as one stretch with no country.
2. **A store of local facts, not a calendar**: one file per country in the
   package (`src/gpx_to_trip/data/local-facts/<CC>.json`), every fact with
   its page, title, retrieval date and the run or page it was extracted
   from. `rules` holds the trading ban: the OSM tags it covers, its days
   (Sundays not trading Sundays, public holidays), its exceptions.
   `years.<YYYY>` holds `public_holidays`, `trading_sundays` and
   `early_closing`, each date with its own page, `complete` only where a
   page listing the whole year is named (`complete_source`). `chains` is keyed by OSM `brand`. A fact covers its own
   year. The store's model and a test check every file.
3. **How a date reads.** In a complete year's list a date is known either
   way; elsewhere it is unknown (D-04). A `PH` rule of a mapped value
   applies on a holiday in every category and is dropped on a known
   non-holiday; where the holiday status is unknown and the rule decides,
   the whole value is unknown. The places a ban covers read unknown, the
   reading naming why, on a ban day, an early-closing day, and wherever the
   status is unknown: no country, no file, a list not complete (strict).
   Food places and attractions are untouched. A mapped Sunday closure on a
   trading Sunday reads shut, as mapped.
4. **Where no rule is stored** — no country, no file, no `rules` — a ban may
   cover the supplies category (supermarket, convenience, bakery,
   greengrocer, marketplace), so an unknown ban reads those shops unknown
   rather than open. The country's stored rule replaces it once extracted.
5. **A chain's facts are leads**, matched on `brand` (and `brand:wikidata`
   where both are mapped), added to the hours reading of a shop with no
   mapped hours or whose mapped hours do not hold that day: never verified,
   weighing nothing, the reading still unknown, shown with page and date.
   The services brief carries a candidate's chain facts and, for a shop the
   date's rule may close, why its hours may not hold, so the worker settles
   its hours on the date as for any shop whose hours are unknown.
6. **A plan cites a local fact as a day assumption**: each fact a day's
   hours readings rest on is held once on the day (`local_facts`, with an
   id), and the readings cite it by id. Not in the run's sources register:
   no run retrieved it (D-06d, R-05).
7. **`query-local-facts`**, read-only: a country's file, narrowed by
   `--field`; `--date` one date's reading, its status and why; `--run` each
   day and stretch of the run's request.
8. **The store grows by extraction only**: a development skill, invoked by
   the owner and never by a planning run, each run of it on the owner's go.
   After a run closes it checks the countries and ride dates its request
   names: a date the store cannot place is taken from the run's research,
   then from the authority's page for the year, fetched (owner,
   2026-12-02). Or from a page the owner names. `save-local-facts` labels each
   fact new, held or a conflict and writes it for review; `merge-local-facts`
   adds the new, never a conflict. Nothing is fetched while a run plans.

### D-123 — A place the rider names and the pass lacks is looked up, and becomes a place of the run

**Rule.** `look-up-place` takes the name of a place the rider wants to visit
and looks in four places, in this order, stopping at the first that settles it:
the newest pass, Wikipedia, the map along the route, and, where the rider said
where it is, the articles around that kilometre. Only a place carrying the
**whole name** is taken, and only where it is the one; several, or a name in
part, are listed for the rider or the planner to choose from, and `--ref` takes
the one chosen. The place found is added to a new discovery pass (D-22), so it
is matched, planned, ranked and researched as any other, and every later pass
keeps it. Nothing found leaves the line a position, and says whether nothing
was there or a service did not answer (D-04).

**Why.** Discovery searches by kind and distance, so a must-see of another kind,
or farther off, was missing: on `example/multi-day-alt.gpx` the rider's
«Okiennik Wielki», 544 m from the track, is on the map under another name. As a
bare position it could not be researched. Wikipedia first, because it answered
by name in 0.3 s and the map in 34.5 s (2027-01-01): a name is a pattern to the
map's server, which is slow (D-51). The whole name, because of 285 names riders
gave in 34 runs 264 equal a name in the pass, and a rule accepting a name that
holds all the words would have added the cave «Komin w Okienniku Wielkim» for
the rock. Approved by the owner, 2027-01-01.

**Rejected.** The nearest map object taken as the article's place: of 125
linked places whose map name is not the article's title, the nearest named sight
was the right one in 102, and 52 of 262 articles have a nameless sight within
50 m. A place kept outside the pass (every reader of places would read two
documents). Leaving a place only Wikipedia holds unresearched: the rider named
it (owner, 2027-01-01).

**Rests on.** D-04, D-11, D-19, D-22, D-55, D-84a.

**Detail.**

- **The whole name** is the same words in any order, case and accents aside, in
  any of an object's name tags; an article's disambiguation in brackets is not
  part of its title. A town is not a place to visit by its name: D-83 matches it.
- **Near the route** is 5 km (`LOOKUP_REACH_M`), by the article's coordinate or
  the map object's centre, a straight line.
- **An article found** is first compared with the map: an object that links it,
  in the pass or within 300 m (`LOOKUP_AROUND_M`), is the place. Otherwise the
  article is, as `wikipedia/<page id>`, at its own coordinate, and the other
  names the map has beside it go to the worker as a lead: the place may be one
  of them, and the distance does not say which. The map asked about 300 m
  answered in 7.2 s.
- **Its category** is the first whose tags it has, `attraction` where it has
  none. It is never set aside as a minor kind (D-84): the rider asked for it.
- **Evidence**: each request is an event of the run, each answer is kept raw, the lookup is a document of the run,
  and the place has a source of its own. It cites that one, not its category's
  searches, and no other place cites it.
- **A place held but set aside** (D-84) is answered as held, with its kind: a stop can
  be read to it, and research refuses it until the request names the kind.
- **A first group alone is not added to** (`lookup_while_searching`): the second
  search is still out, and may hold the place.
