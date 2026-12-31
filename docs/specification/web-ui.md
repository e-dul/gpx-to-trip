# Specification: The web UI

The planner's local web UI: where it lives, what it is made of and what it
shows. A trip is planned live in it, and a closed run is played back. The
requirements, assumptions and open questions every topic reads, and
the index of decisions, are in [index.md](index.md).

### D-111 — The web UI lives in `web/`, and the core never depends on it

**Rule.** `web/server/` holds the server, the Python package
`gpx_to_trip_web`, and `web/client/` what runs in the browser. The server is a
package of its own in the repository's uv workspace, under the one lock file.
In it, `api/` holds the routes, `library/` finds the runs and reads one,
`view/` holds what the web UI shows, `debug/` the planner's turns, `session/`
the planner's session. What it shares with the development scripts is a third
package, `gpx_to_trip_tools` in `tools/`, on the core and the standard library
alone. The core imports neither. Code that runs the planning procedure for any
front end gets a folder of its own beside `web/`, which `session/` calls.

**Why.** Who uses the command line or the skill installs no web server and no
Node, and the core stays usable without an agent framework (§4.1). Core and
web UI change together, so one repository and one lock file keep them in step.
The name says which target it is: another front end gets its own folder beside
it, and would need the procedure's code too.

**Rejected.** *Inside `src/gpx_to_trip/`*: web dependencies and session code
in the core. *A repository of its own*: a change to both would be two commits
to keep in step. As names: *`app/`*, which can mean any target; *`console/`*,
the terminal elsewhere in these documents; *`ui/`*, which every front end is.
*The shared code as files loaded by path*: each caller had a loader of its own,
and they came to differ.

**Rests on.** D-102.

### D-112 — The web UI's server is FastAPI, run by uvicorn

**Rule.** The server's routes are FastAPI's, with Pydantic models in and out.
A route reads the request, calls `view/`, `debug/` or `session/`, and returns
the answer: no rule about a trip or about what is shown is in it.

**Why.** The core's documents are Pydantic models, which FastAPI takes and
returns with no layer between. It describes its own API (OpenAPI), so a client
can be generated from it. It is async, as a live planner session is, and it is
the usual choice for a Python API.

**Rejected.** *Starlette alone*, which FastAPI is built on: validation and the
API's description written by hand. *Flask*: long-lived streams and an async
session work against its design. *Django*: accounts, a database and an admin
area have no use in a UI for one user. *Streamlit, Gradio*: they own the
layout, and this UI is a map, a profile and a chat that move together.

**Rests on.** D-111.

### D-113 — What the web UI shows is a function of what the run holds

**Rule.** `view/` computes what the web UI shows at a moment from the run's
documents and events and the conversation up to it, for a run in progress and a
closed one alike. The conversation is read from the transcript of the session
the run names, by the dialogue export's reading (D-97), and from the run's own
dialogue where the transcript is gone. Of a live session the web UI adds only
what no file holds yet, and an open page is told that something changed and asks
again. `view/` imports no web framework, stores nothing and computes no figure of
the trip: those come from the documents and the core. The web UI writes nothing
into a run.

**Why.** An open run and a closed one are read the same way, and a recorded
run played back shows a change to the web UI at no cost. The function is
tested without a server or a browser. The harness writes the transcript as the
session goes, so it holds the conversation before any export, and the
planner's last words, which come after the run's last write (D-47): in 11
recorded runs nothing of the stored dialogue was missing from it.

**Rejected.** *The server writing the dialogue as it goes*: a second writer
beside the skill's export, with rules for a restart, a stop and the words
after the close.

**Rests on.** D-47, D-94, D-97.

**Detail.** What no file holds yet is whether the planner works, the text being
written, a permission prompt waiting, the background work out, named by its
command, and the conversation until there is a run. What a search for places has
found so far is read from the run. A closed run's conversation goes on to the
rider's next message after the close.

Listed are the runs that name their session, and those with a dialogue. A run whose transcript is gone is shown only where its dialogue
tells where the planner's turns ended, and without its debug view. A session
cleared after its launch goes on under another id: its transcript is then
found by the time of the dialogue's first message, as for a run that names no
session.

### D-114 — The web UI's client is React with TypeScript, built with Vite

**Rule.** The client is written in TypeScript with React and built with Vite.
Its types for the server's answers are generated from the API's description,
never written by hand.

**Why.** A live UI streams text, takes input and reconnects, and elements
that follow the planner's context share that state. It is the usual choice for
such a UI. Its price is accepted: running the web UI from source needs Node.

**Rejected.** *Plain HTML and JavaScript with no build step*: enough for the
prototype, which only shows a recorded run; each element of a live UI would
keep its own state in step by hand.

**Rests on.** D-112.

### D-115 — The web UI serves one user on one machine

**Rule.** The server listens on the loopback address only. It refuses a request
that names another host, and one that would change something from any page but
its own. There is no account and no hosted version.

**Why.** A run holds the rider's words and track, and a message starts a planner
that spends the rider's subscription. The host check stops a web page elsewhere
from reading a run through a domain pointed at this machine, and the check of
the page a request comes from stops one from sending a message or a stop. A read
needs no such check: a browser lets no other page read the answer.

**Rejected.** *The same check on every request*: Firefox names no page for a
drawing in the report's sandboxed frame, and the report lost its maps and height
profiles there.

**Rests on.** None.

### D-116 — A message in the web UI is what ends the planner's turn

**Rule.** The text that ends a planner's turn is shown as a message. The texts
between its calls fold into one line of progress, with the steps done in the
rider's words.

**Why.** Most of the planner's texts are progress: in one three-day run, 21 of
the 40 texts in the session ended a turn, and in the terminal the others sit
between them alike.

**Rejected.** *The last text before the rider's reply*: the planner also stops
while a worker runs and says so, and those messages would be folded away.

**Rests on.** None.

### D-117 — The web UI draws the route the planner's last message left

**Rule.** The route shown is drawn from what the run held when the planner last
ended a turn, and moves with its next message. It is the track until there is a
proposal; then the track with every overnight area the outline offers marked
(D-104), and none as the night; from the first choice on, the days, nights and
stops of the chosen variant as last adjusted (D-60), or of the saved plan where
that is newer. A chosen day is a draft, dashed and named so, until a message has
shown it. The day open is the one the last message showing any day shows, the
whole trip where it shows several; the rider's own pick holds until that
changes. One rule holds for a live run, a turn cut short and a playback.

**Why.** A choice is written before the message that presents it. In a live
two-day run the map was ahead of the chat six times, by 28 to 102 s, and drew
the starting split's night while the message recommended another area; day 2's
stops were on it 15 minutes before they were first discussed (owner,
2026-12-30: "in multiple cases map and profile are ahead of planner messages, or
completely out of sync"). The plan itself comes late: in one three-day run it
was saved at minute 35 of 40, and the chosen variant held the days and stops
from minute 5. A proposal made after a choice is the planner's working copy
until it is chosen.

The open day follows because a rider had to switch it by hand at each step. In 11
recorded trips of several days, 51 of 140 messages show no day, 32 of them while
one day is discussed: findings and questions about it. The adjusted day is drawn
because the message shows it: in 9 messages of six runs the page held a stop the
message had replaced.

**Rejected.** *The whole trip at a message that shows no day*: the pane would
leave the day in the middle of its discussion, 79 changes over those trips
against 50. *A pick that holds for good*: one click ends the following, or needs
a control to start it again. *Only marking the day on its button*: the rider
still switches by hand. *The newest document as soon as it is written*, this entry's rule
before. *The starting split drawn as proposed days*: its boundary reads as the
night. *A day discussed once its research is planned*: that came 5 minutes after
the day was put to the rider.

**Rests on.** D-60, D-104, D-113, D-116.

**Detail.** A message shows a day by the line the core writes for it, the day's
number and its length; a sentence that only names the day does not count. A
saved plan has no drafts. The areas offered are each outline night's own and
the nearest before and after it, and those of a split the rider asked to weigh.
Where no day count is stated, that is the areas of every count offered. The
recommended area is in no document, so it is not marked apart. Under an open
day's profile, and a one-day trip's, stands that day's table as the chat and the
report lay it out, a saved plan's with its research. A stop a message only
offers is not in it, which a line above the table says until there is a plan.

### D-118 — The map's background is OpenStreetMap's tiles, on by default

**Rule.** The map loads its background from OpenStreetMap's tile server, for
any track. A setting turns it off, and the route is then drawn on a blank
ground. Tiles are asked for only as the rider looks at them: none in advance,
none kept for offline use, none by an automated check. README.md names the
tile server among the services data is shared with.

**Why.** Roads and towns are what make a route readable. The tile server sees
the area on screen and the rider's IP address: one more recipient beside the
Overpass server, which gets the route's search areas already (D-11).
[Its policy](https://operations.osmfoundation.org/policies/tiles/) asks for
visible attribution and a `Referer`, and forbids bulk and offline use.

**Rejected.** *Off by default, or for the example tracks only*: the web UI would
be hard to read in its ordinary use, to avoid a transfer of a kind discovery
already makes.

**Rests on.** None.

### D-119 — A message is taken when no turn runs and it answers the newest question

**Rule.** The rider's message names the planner message it answers, by that
message's number among those that ended a turn. It is taken only when no turn is
running, the number is the newest one's, and the run is open. Otherwise it is
refused with the reason, and nothing of it reaches the planner.

**Why.** The planner starts turns of its own, when a background command or a
worker returns: 4 to 10 times in three recorded runs. So a newer question can
appear while the rider is typing, and an answer sent then would be read as the
answer to it. One rule covers a double click, a second tab, a stale page and
such a turn.

**Rejected.** *Queueing the message for the next turn*: it would answer a
question the rider has not seen.

**Rests on.** D-116.

**Detail.** The number is counted over the session's whole transcript, so it is
the same before the run is made and after a restart. After a stop the newest
question is still the last one asked, and the message that goes on names it.

### D-120 — The web UI holds the launcher's session, taken up again by the rider

**Rule.** The web UI's planner runs with the terminal launcher's tools, sandbox,
rules, model and effort, one planner to a run, under a session id the run
records. An open run whose last turn has no end, and on which nobody works, is
cut short, whatever cut it: a stop, a failure or a server restart. The rider's
next message goes on, in the same session where the server no longer holds it;
starting the server or opening a run starts no planner. A call the rules ask
about waits for the rider, who allows it once or refuses it. The session is left
when its run is closed. A message is refused while another process, such as a
terminal, holds the session.

**Why.** One source for the session keeps a run planned here and one planned in
the terminal alike. Going on by itself would spend with nobody watching. The
harness keeps a session's transcript through a kill, and resumed it under the
same id (checked on Claude Code 2.1.357, 2026-12-30). Two planners on one
session would both write to its run, which nothing could sort out afterwards.

**Rejected.** *A state for each way a turn is cut*: the rider does the same in
all of them. *An answer that allows a call always*: it would change the rules the
session was launched with.

**Rests on.** D-111, D-113, D-119.

**Detail.** A stop loses the research workers that are out, while a background
command goes on, and its return starts a turn. A resumed session may read its own
transcript and scratch, and no other's. A conversation with no run yet is held by
the server alone, and a restart loses it. Who holds a session is read from the
harness's undocumented list of its live ones; where that cannot be read, the
session counts as free.

### D-121 — A trip starts in the web UI from a track file and a sentence

**Rule.** The start form takes a track and the rider's words, and sends the
planner what a rider types in the terminal: `/plan-trip`, the track's path and
the words. The track is one of the rider's own, of the examples, or a file from
the computer, which is kept in `private/tracks/`. A file with no track in it is
refused, and a kept file is never replaced by another of its name.

**Why.** A browser gives a page the file's content and not its path, and the
planner reads the track from a path. Git ignores `private/`, so a rider's track
stays out of the repository. One opening for both front ends keeps their runs
alike, and what the words leave out the planner asks for.

**Rejected.** *Fields for the dates, the limits and the wishes*: a second way
to state a request, beside the conversation that already reads it.

**Rests on.** D-115, D-120.
