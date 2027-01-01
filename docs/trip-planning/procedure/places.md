# Procedure — Places along the route

A topic of the trip-planning procedure; [index.md](index.md) holds what every step
needs and the table of steps.

## 3. Discover places along the route

- **Takes:** the track, the kinds of place to look for, and how far from the
  track each kind may be.
- **Gives:** candidates with their positions along the route; the gaps between
  them per kind; the density of candidates along the route; which kinds could
  not be retrieved at all; one source record per query; and the derived views a
  later step asks of this data — per-kilometre bins, and the candidates near a
  given point or stretch.
- **Code owns:** the queries, the deduplication, the positions along the track,
  the gaps and the density — computed once for the whole route — the derived
  views, and the evidence written into the run.
- **Agent owns:** which kinds to look for and how wide to look, and whether
  what came back is enough to plan from or the pass should run again with
  different parameters.
- **Not settled here:** nothing the rider wrote is matched to a candidate
  (§3.1); nothing is researched in depth (§5); and no detour cost is
  established — the positions are straight-line offsets from the track, not
  detour costs, and must not be presented as one.
- **Done when:** every kind of place asked for has either candidates with
  positions along the route or a named reason it could not be retrieved, and
  the two are distinguishable from each other and from a search that found
  nothing within its radius. The gaps and the density are measured once over
  the whole route, and a concentration of candidates is reported as a measured
  density rather than as a long list. Every query made is recorded as its own
  source record. Each pass is its own artifact, and no step reading one of
  several passes resolves it by accident.

This step collects; it decides nothing. Matching what the rider wrote against
what it found is §3.1, and a stage boundary is §4 — a pass that also matched
would hide the one judgement in the chain that most often needs the rider. It
runs before §4 and is deliberately cheap and bounded (D-10).

It starts as soon as the track exists, before the request is read, and in two
parts (D-84). The first is what the nights are chosen from: places to stay,
settlements, food, shops and sights. The second, natural places and rest spots,
follows in the background while the nights are discussed. Until it is in, a
lake or a peak the rider named is still being searched, a day's finish time is
approximate, and no break is placed. Where the second part fails, the rider is
told what is unknown and planning goes on. A ride the rider says is one day is
searched in one part, without places to stay. A kind only some trips need —
water points, toilets — is fetched once the request asks for it, and until then
reads as not searched, never as none found. Nothing it sends comes from
the rider. This pass is the one point in planning that reaches outside the machine,
and what it may send is bounded. A query carries the track's coordinates and a
category's tags, and nothing the rider wrote: not a name from the request, not a
mandatory stop, not a preference (D-19). A rider's word is therefore resolved by
matching against what a coordinate query returned (§3.1), never by asking a
public service about the name.

It may run more than once — a later interest, a wider radius, a kind the first
pass did not ask for — and running again neither replaces the first pass nor
costs what it did, the local store answering what was already asked. Each pass
is its own artifact, and the step that reads one says which. Where an answer was
served from that store rather than from the service, the age of the answer is
part of the evidence. The store decides on its own how long an answer is
used; what changes for a stop — its hours, whether it is open — is §5's
research, read from the place's own sources rather than from this pass.

Read the pass's service gaps, not only its counts: a 40 km stretch with no shop, food place or water point
is what a stage boundary in §4 has to account for. Water is answered from all
three, a tap being one source of it among them (D-35). A count of zero is a negative search result
within a stated radius, never evidence that nothing is there, and a category
reported as unknown means the query failed or was not sent, not that the route
has none. A stretch with no candidate is a finding that shapes the stages, not
an absence to pass over.

A stretch packed with candidates is a finding too, and the opposite one. Where
scores of them fall inside a kilometre, that concentration is what §6 needs in
order to allow time against the area rather than commit the day to one place
inside it, so it is reported as a measured concentration and not left to be
inferred from a long list. Reported only as a count per candidate, a cluster
looks like many separate options; it is usually one place to spend an hour.

Service gaps are measured once, along the whole route, and only *assigned* to
days later. Measured per day span instead, a gap would appear and disappear as
the boundaries move, and a revision would read a change of binning as a change
in the terrain.
