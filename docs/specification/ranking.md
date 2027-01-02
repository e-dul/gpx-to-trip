# Specification: Ranking and the prefetch

What research gets: the ranking of a day's candidates, the names it
searches, and the prefetch code runs before any worker. The requirements and assumptions every
topic reads, and the index of decisions, are in [index.md](index.md).

### D-19 — What the rider wrote is not sent, except the name of a place looked up

**Rule.** No request the package sends, and no research brief, carries the
rider's own words: an interest, a note, a sentence about a stop. One thing of
theirs may be sent: the name of a place they want to visit, alone, where the
discovery pass lacks it (D-123). A brief carries only places the run holds,
each from OpenStreetMap or Wikipedia, which are public. A worker that cannot
research a candidate for this reason records it in `failed_research` naming
the constraint, so the gap does not read as a search that found nothing.

**Why.** Searching a rider's own words sends a place out of their actual trip
to a third party. On a private track that is a personal-data transfer, and
AGENTS.md does not permit enabling one without authorisation. The owner
authorised the name (2026-12-31): without it a must-see the pass lacks was a
bare position no worker could research.

**Rejected.** Sending the line as the rider wrote it: it can hold a date, a
person or a private address, and no search needs more than the name.

**Rests on.** D-11.

**Detail.** The planner takes the name out of the line, so that nothing else
goes is its instruction; the code sends only letters and digits of what it is
given. README says what each service receives.

### D-78 — Code ranks a day's candidates by the rider's stops, priority, a starting point and spread, and the plan cites the ranking

**Rule.** `rank-candidates` is the cut and the order of the research funnel,
per topic over one day's span, and writes `places/ranking-day-<D>-v<N>.json`
as a revision over the discovery pass, one series per day: ranking one day
never supersedes another's. The cut is on facts discovery holds, and a cut
place is kept with its reason. The order is the rider's stops, then priority,
then a starting point, then spread, never by a tag score (owner, 2026-12-03).

**Why.** The plan's candidate list was one person's reading of hundreds of
places, and in every run measured the rider added the places research missed
at a second pass's cost. A tag score put the fortress 39th, so the ranking is
read and departed from, never trusted.

**Rejected.** Ranking inside `find-places-along-route` (re-ranking would cost
a live query); a tag-prominence score (the order by a starting point is not
one: it is a band, not a sum; the order without it put the rider's fortress
100th, and the starting point as a tie-break inside a span left a span's lone
linkless place at rank 2); dropping cut places from the document (the pass-by
list and a rider's interest both read them); a request field restoring a minor
kind (reversed 2026-12-03: D-84's request names them).

**Rests on.** D-22, D-53, D-109.

**Detail.** A day's span holds the places D-109 gives it: the area it ends in,
past its kilometre too; a place in the area it starts from is the day
before's, kept with the cut `evening_before`. The topics are the funnels:
`research-sights` reads `attraction` and `natural`, `research-services` reads
`food`, `supplies` and `water`.

The funnel's five steps, by name:

| Step | Where | Produces | The claim it settles |
|---|---|---|---|
| the cut | `rank-candidates` | the places kept; a cut one with its reason | none: facts discovery holds |
| the order | `rank-candidates` | the ranked order, per span | none: a derived order, reproducible |
| the prefetch | `prefetch-references` (D-80) | each candidate's own reference | `identity`, the shallow confirm (D-76) |
| the research question | procedure §4.1 (D-67) | the rider's narrowing, additions and declines, in the request | none: the rider's input is the filter |
| the selection | procedure §5, `save-research-plan` (D-77, D-79) | the research plan, its briefs, the workers' research | every other claim, at D-29's bar |

- **The cut is on facts discovery holds**: unnamed (sights only — an unnamed
  shop ranks below a named one). A cut place is kept with its reason. A minor
  kind is not cut: the pass holds one only where the rider asked (D-84). Its
  offset is no reason (D-86): a place 1.6 km off is a visit's to weigh by its
  detour, not the ranking's to cut.
- **The order is the rider's stops, then priority, then a starting point, then
  spread**, never by a tag score (owner, 2026-12-03).
  - *The rider's stops head each topic*, in route order, with trigger `rider`:
    a stop of the selected day a request line asked for (`candidate_id`),
    resolved to a place lifts that place as its own entry, a cluster's member
    included; resolved to a position in reach of a cluster it lifts the
    cluster, by its representative (D-78a); a position out of reach of every
    cluster lifts nothing. The places to see during a stop (D-83b) are lifted each
    as its own entry, and then no cluster is; time in a dense area with none of
    them picked lifts that area's own. A place the cut keeps out stays cut, and a
    declined one is never a stop. A break is one of them, one rule.
  - *The rest* is spread in rounds, one per group in this order: the rider's
    interest (D-53, a category, a class inside `attraction` or a minor kind),
    then a starting point, a `wikipedia` or `wikidata` tag, a page the prefetch
    can fetch and a worker can start from (`website` is not one: it lifted a
    restaurant in a listed building). In each round the day is cut into one
    equal span per retrieval of the topic's quota, and the spans are filled
    round-robin by the key priority, a name, a world heritage site
    (`heritage=1`), then the nearer, so a span's only place does not outrank a
    denser span's best unless both are of one band. An order by what research
    can start from, not a summed score.

### D-78a — A cluster is one ranking entry, and a funnel of its own

**Rule.** A cluster is a dense core of the sights the cut kept, on the ground.
A sight is core when at least `CLUSTER_CORE_SIGHTS` (6) of them, itself
included, are within `CLUSTER_REACH_M` (700 m) of it. Core sights within that
reach of each other are one cluster, with no limit on its width; a sight within
reach of a core one is its edge, which extends it no further. A cluster is one
ranking entry, by its representative. The rider is shown its first
`_CLUSTER_SHOWN` (10) places in ranked order and the count of the rest, none
marked as a pick, and is asked which interest them, or whether to spend time
there (D-83b): those picked are researched, the representative only where it is
among them or the rider does not say. «None of these» leaves the cluster out of
the day's research and declines no place. A place the rider named before is its
own entry, neither shown nor counted.

**Why.** A cluster is offered as one place to spend time in, so its sights are
near each other and can be offered (owner, 2027-01-01). Runs of dense
kilometres, the rule until 1.7.2, put places up to 8.9 km apart in one, distance
to either side of the track not counting, and counted unnamed shrines that no
one is offered. Six sights fill an hour (D-27). 700 m is a starting figure:
over 17 recorded days, 400 to 700 m with 5 to 8 sights cover 69 to 72 of the
riders' 91 sights, where the kilometres covered 71, and below 700 m Częstochowa
splits and Jasna Góra leaves the picks in two runs of three (owner, 2027-01-01).
A large historic centre is one cluster, Kraków's 4.7 km wide. The places are
shown as equals because no order is objective where preferences decide: by the
order, a chapel stood for Zamek Ogrodzieniec, 107 m nearer the track. Ten, not
five: five cut a church sixth in its town.

**Rejected.** A circle of 750 m or 1 km around the fullest place (it cuts a
city into several clusters, of which the day's spread takes one, and covers
66); a limit on a core's width, for the same reason; a cluster needing linked
places (fewer picks kept, and a small town's centre missed); clusters before
single places, or by their number of links (fewer picks kept); two members
researched by default (route 1's three clusters take three of the sights' 12
slots); ordering the places by sitelinks or page views (a call, and a notability
measure: V2); geosearching linkless members; showing only the linked ones.

**Rests on.** D-78.

**Detail.**

- **A place is in one cluster at most**: an edge two cores reach is the nearest
  core's, and a core left with fewer than six sights so is no cluster.
- **The representative** is the member the order puts first, by the same key
  (priority, starting point, name, `heritage=1`, the nearer): under an
  attraction priority a peak with a Wikidata tag no longer stands for a cluster
  of attractions, and a UNESCO church 630 m off stands for its cluster, where
  by distance it came 7th of 37 (owner, 2026-12-05). `heritage=2`, a regional
  register, is not read; notability otherwise is V2's (sitelinks, page views).
- **A position the rider names** is a kilometre, with no point on the ground. It
  is in reach of a cluster where the track passes one of its members within
  `CLUSTER_REACH_M` of it; of several, the one whose member is nearest to get
  to, along the track and then out to it. Two clusters can share their
  kilometres.
- **What is fetched for the places shown** is the summary of each one tagged
  `wikipedia` or `wikidata`; nothing for a place past the ten. Each one the
  rider picks takes a slot of the quota.

### D-78b — The sight picks carry an alternative, and the research plan reads the ranking

**Rule.** Each sight pick carries one alternative (owner, 2026-12-05). The
picks are the topic's first ranks, as many as its quota. A rider's stop has
none: the rider chose it. Every other pick takes the next sight of its span by
rank that is no pick and no other pick's alternative, so picks sharing a span
get different ones; where the span runs out the pick has none, never one from
a neighbouring span. A place the name rule (`name_rule`, D-80c) matches to the
pick within 300 m is skipped. Services have none: their candidates are the
triggers (D-88). `save-research-plan` reads the newest ranking of the plan's
day, refuses the plan when the run holds none, and records each candidate's
rank and cluster.

**Why.** A place the name rule matches to the pick within 300 m is the pick
mapped as another object: route 1's fort drew its own namesake, one fort at
km 17.827. A candidate the ranking cut as unnamed is reported before the
spend, because a worker has nothing to search (the rider's two unnamed
viewpoints came back `nothing_searchable`).

**Rejected.** One alternative per span, shared by its picks; the planner
choosing from `query-ranking --from-rank` (a judgement per pick, nothing
checking it).

**Rests on.** D-78, D-80c.

**Detail.**

- **The pass-by list** is the ranking's: unnamed viewpoints, peaks and passes
  in reach, at most five per day, spread over it (D-27).
- `save-research-plan` reports a planner's candidate taken from outside the
  ranked order — cut, absorbed into a cluster, not held, or ahead of one it
  skipped — without a `note`. A rider's candidate is its own reason. A
  candidate the ranking cut as unnamed is reported there too.

### D-80 — The prefetch is code, bounded and monitored, outside A-17's cap

**Rule.** `prefetch-references` fetches the own references of what each
topic's research reads, then what §4.1 shows beside the picks (D-78): per
candidate, the Wikipedia summary by its `wikipedia` tag or its `wikidata`
sitelink, and its `website`. Each raw response is saved in the run with a
`Source` per fetch and a record of what was fetched. It asserts nothing: the
claim stays the worker's (D-11). A prefetched page is no retrieval. It is
bounded as discovery is, and not counted against A-17, which bounds the
agents' retrievals; it is monitored instead, in the run's events and the
response. Switched off, the briefs carry the same references as
`starting_points` only, and record which way it went. It runs before §4.1's
first round, whose message shows the first lines it fetched; the plan is
saved after it.

**Why.** A recorded run spent 11 retrievals learning from Wikipedia that two
palaces are ruins, the claim a structured lookup makes for nothing. A fetch by
code is in the run — raw response, `Source`, a spend that is counted rather
than asserted — and testable offline. Kept on a measurement (2026-12-17, one
smoke run each way on route 1): off, the sights worker spent its 12 retrievals
confirming what places are, 7 identities and no hours or visit time; on, the
same 12 settled hours on the ride date and a visit's length. Off saved $0.22
of $2.52. The user agent names a contact because Wikimedia refused six of
one call's summaries to a client with none (2026-12-05), and none with it.
The contact is the user's, set in `GPX_TO_TRIP_CONTACT`, never a value in the
code: a user of the package sends no one else's address (owner, 2026-12-23).
What it fetches is the place's own reference, or a geosearch sent only a
coordinate: no word of the rider's (D-19).

**Rejected.** A limit of 20 ranked places across both topics (the shops'
websites filled 13–14 of 20 fetches; a figure nothing measured); a limit per
topic (the same); a cache of pages across runs (D-06d); the 20 kept and a top-up beside
them (a second path); a failed fetch carried for the run (one bad moment loses
the page for the run); a re-order from a page's words (a judgement in code,
D-11); an MCP server (the run sees no call, no response and no source until a
hook records it; docs/plan/future/v3.md § *Wikipedia as a funnel stage*); the
worker's fetch counted against its quota (what the prefetch exists to avoid);
counting the prefetch against A-17 (the cap is the agents').

**Rests on.** D-11, D-78.

**Detail.**

- **What is fetched**: the sights' picks (its first ranks, as many as the
  quota) and the services' trigger entries (`rider`, `sole_backup`),
  then each pick's alternative and the places each picked cluster is shown by
  (D-78a), their summaries only.
- **The record**: a `Source` per fetch (Wikipedia `crowd_sourced`, a website
  `unknown`), and what was fetched, each first line, what failed and the time.
  A first line is the summary's whole extract, or its first 300 characters
  cut at a word. Not its first sentence: where one ends depends on the
  language, and in Polish a period also follows an abbreviation (12-12 to
  12-21: 58 of 225 first lines stopped at one, «Kościół św.»).
- **No retrieval**: a prefetched page takes the claim it answered off its
  candidate's list and nothing else, so it meets no floor (D-77) and counts as
  no worker's spend.
- **The bounds**, as discovery's are: one user agent, a 10 s timeout per
  fetch, the pace D-80b sets. The user agent names the project, its version
  and the contact `GPX_TO_TRIP_CONTACT` sets, read at each request. Unset or
  blank, no contact is sent, and the first call of the run that asks a server
  warns of it (`contact_missing`), once a run; a replay or a cached answer asks
  none (owner, 2026-12-31). Discovery's requests carry the same user agent
  (D-11).

### D-80a — What the prefetch carries across a run, settles, and keeps as text

**Rule.** **A page is fetched once per run.** A call carries what the run's
earlier prefetches answered, with its source copied into the record, so a
brief reads one record; a geosearch already made is judged again by the name
rule, with no request. A failed fetch is not carried: the next call that needs
it tries it again, once. `save-research-plan` tops up its candidates' pages
before writing the briefs, always recorded as a prefetch the briefs read; a
failed fetch still saves the plan, with a warning. A summary reached by the
place's own tag settles `identity`, at D-76's `crowd_sourced` bar; a
geosearched page and a website answer nothing here. A chain's homepage is not
fetched where the store of local facts holds facts for its `brand` in the
country of its stretch (D-101). A website is also kept as its readable text,
beside the raw response.

**Why.** A failure is no evidence, and mostly transient. OpenStreetMap links
the object to the article, and the article exists: the tag and a fetch, no
reading of the page (D-11). In a recorded run the brief carried only a
website's first line, so the services worker fetched again a page the run
held. The files are named for the fetch, as its source id is: named after the
first candidate it served, a chain's page shared by every store read to
another store's worker as a wrong mapping.

**Rests on.** D-76, D-80, D-101.

**Detail.**

- **The top-up** fetches what its candidates still lack — a rider's §4.1
  addition, a candidate past the picks — and carries the rest. Case: route 1's
  rider stop, a fortress, reached research with its `wikipedia` tag unfetched.
- **A summary reached by the place's own tag settles `identity`**: the tag and
  a fetch, no reading of the page (D-11). The brief drops the claim (D-79), and
  the merge reads it as the prefetch's finding, so a candidate settled by the
  prefetch alone has a merged entry with no worker result; a worker's answer
  stands over it. The name rule's match and a chain's page stay the worker's
  to read.
- **A chain's homepage gives way to the store.** A shop's `website` with no
  path is the homepage meant: it is fetched where there is no country, no
  store file or no facts for the brand, so a chain new to the store keeps its
  one source; the record names a homepage not fetched and why (`homepages`). A shop's own page
  (`zabka.pl/…/sklep/…`) is always fetched. Route 2's six runs read the
  store's fact from Dino's 800 KB homepage.
- **The readable text** is the page's visible text without markup, bounded in
  length. Nothing is extracted or judged: what the page says stays the
  worker's to read and settle (D-11). The brief names the file, and reading it
  is no retrieval.
- A cache of pages across runs is V2 (D-06d); a geosearch's answer has one
  (D-80c).

### D-80b — The prefetch's pace

**Rule.** Every request to a Wikipedia or to Wikidata draws on one budget
(`prefetch.pace`), which every command beside the runs shares: at most three in
flight and 200 a minute. Summaries and Wikidata entities go without a fixed
pause, geosearches one at a time 1 s apart. Every other server is asked one
request at a time, 1 s apart, beside Wikimedia's. A refused Wikimedia request
(a 429, a 503, the search service's busy error) waits the server's
`Retry-After` up to 15 s and is tried once more; asking more, it is not retried
and the fetch fails; with no header, 5 s (owner, 2026-12-05: "server asking for
10s is still ok, but 30 is not worth it"). The wait holds every request to
Wikimedia. A website is never retried.

**Why.** The figures are Wikimedia's guidance, *Wikimedia APIs/Rate limits*:
its limits are per client across its sites, the three a best practice of
unstated scope, read safely. Source ids follow the order the fetches were
planned in, not the order they finish, so a replay numbers sources as the run
did. Each fetch's times and refusals are recorded, so the pace is read from
the run. Commands overlap: in December's runs 8 of 48 calls with searches did.
The sharing keeps to the guidance and promises no fewer refusals: 17 of 54
attempts were refused beside another command's, 95 of 260 alone.

**Rejected.** One process that sends every request from a queue: it would have
to be started, watched and restarted for some 18 searches a run
(docs/plan/future/v3.md § *One process for the requests to open services*).

**Rests on.** D-80.

**Detail.**

- *The shared wait* (owner, 2026-12-31): a request that would be held more than
  15 s is not sent and its fetch fails, saying so. The search service's busy
  error, which is no refusal of the service, holds the searches alone.
- *Among commands* (owner, 2027-01-01): the turns are locks and a small file in
  `.cache/wikimedia/` beside the run directories (`shared_pace`). A search the
  planner waits for goes before one in the background; one already sent is
  not interrupted. In the background is the prefetch's part for the
  alternatives (D-80c). A command looks in the cache again once it has its turn
  (D-80c), so a place two commands want is sent once. A command that dies
  releases its turn. Where the folder cannot be written, or the system has no
  such locks (Windows), a command keeps its own pace and warns of it
  (`pace_not_shared`), once a run. A replay shares none (D-100).
- *Timeouts*: a website is given up on after 5 s, Wikimedia after 10.
- *Development scripts* ask through the package's two network modules, at one
  such pace for the whole call, and end at the second refusal (a 429, a 5xx, a
  lost connection, a busy search): on 2026-12-30 a script of ours that went on
  after them was followed by the owner losing access to Wikipedia. No cap on
  requests, since a chosen figure would mostly be wrong (owner, 2026-12-31).
  `tests/repo/test_connections.py` fails on a script that opens its own.

### D-80c — A linkless sight is geosearched, and matched by a name rule

**Rule.** A named sight with no `wikipedia` or `wikidata` tag among the
sights' picks is looked up by a Wikipedia geosearch at its coordinate, 300 m,
five articles. Only the coordinate is sent, so D-19 is not in play. The
article taken is the nearest whose title passes the name rule (`name_rule`); a
parish's or a settlement's article is never taken. The summary is recorded as
any Wikipedia summary, `crowd_sourced`, its source saying OpenStreetMap names
no article for the place. It answers no claim and does not move the place's
rank. The reach is the sights' picks, and a plan's linkless sight at the
top-up; never a service. An answer is kept seven days for every run beside
it, as Wikipedia gave it, and the name rule judges it at each reading.

**Why.** A linkless candidate reached the worker with no page, and its name
search returned a village, the town and a railway line on Polish inflection. A
sweep of both example routes (2026-12-04) found the nearest article within
50 m right for three of seven, related for two and wrong for two (a viaduct
given its pass). The name rule took the three right ones and the fort's hill,
and rejected both wrong ones. A shop's or a tap's nearest articles are
villages and parishes. About one call in five was refused at 4 s between
calls, so geosearch is accepted as intermediate: the record is what its review
reads.

**Rejected.** The nearest article within 50 m (a wrong page reaches the worker
as the place's own); one to three nearby articles as leads (past 50 m they were
villages and parishes); geosearch reaching as far as the limit's last pick (on a
route with few tagged places, shops' websites pushed it to rank 38 and 40
geosearches a call); every linkless sight (about 200 calls a run); the match
kept in place of the answer (a better name rule would mend no match already
kept); leaving ponds out (3 of 58 searches for water found an article, 2 of 89
for the rest).

**Rests on.** D-19, D-20, D-80, D-80b.

**Detail.**

- **The name rule.** The article taken is the nearest whose title shares a word
  of the place's name: words of a kind (pałac, zamek) and qualifiers do not
  count, and words match by stem (a palace named for its village takes the
  castle article naming the village in the locative case). Where both name and
  title say which place they are, those words must meet, so a shared town is
  not enough; where one says only where it is, a shared word and a shared kind
  are enough.
- *A refused geosearch* is retried as D-80b says, then recorded as a failed
  fetch (a lost connection too): the candidate stays without a page, unknown,
  not "no article".
- *The picks first* (owner, 2027-01-01): the prefetch of a day is asked in two
  parts that run beside each other. The one the planner waits for is all but the
  alternatives to be geosearched; those are the other, whose searches give way
  (D-80b). In December's runs 14 of a run's 18 searches were for alternatives
  and 20 of 229 alternatives were researched. The ranking is read again before
  the sights are suggested, the second part ended, and says of each place how
  its search ended: an article found, none, or failed.
- *The early search* (owner, 2027-01-01): before a day is chosen, in the
  background and giving way (D-80b), the sights day 1 is likely to geosearch are
  asked for, the picks' first: of the whole route on a single day, else of day 1
  of the outline's first line that meets the hard limits and misses no preference
  (owner, 2027-01-02; with none, the first that meets the limits). In the five recorded
  runs that offered several day counts it is the one the rider took; the first that
  meets the limits was in two. It fills the kept
  answers and writes nothing in the run. It waits for the whole map search:
  over nine of December's runs the first part alone gave more searches and fewer
  a day used. On the first outline shown it found 37 of day 1's 48, on the one
  the rider settled 48 of 48, and on a single day 18 of 18. One that is refused
  is the prefetch's to ask again. A replay makes none (D-100).
- *Every geosearch is recorded whole*: each attempt, each article returned
  with the rule's verdict on it, and the outcome, so the service's stability
  and the rule's accuracy are read afterwards with no new call.
- *The kept answer* (owner, 2027-01-01) is in `.cache/wikipedia/` beside the run
  directories, by D-20's rules but for the age: seven days whatever it found.
  A failure is never kept, a damaged entry is a miss, and a cache that cannot
  be written fails no search. The run holds its own copy and when Wikipedia
  gave it (`cached_at`), so nothing in the run rests on another (D-06d). In
  December's runs 234 searches would have been 179. A summary is fetched in
  each run, and is its source's date.
