# GPX to Trip

An experimental, agent-assisted planner on Claude Code that turns a GPX track
into a cycling itinerary: daily stages with start times, researched stops,
resupply and overnight areas, checked by code.

![A three-day plan on the Velo Dunajec track: the request, the research workers, validation, the rider page, and a correction](docs/media/demo.gif)

*Rendered from the session transcript of a live Claude Code run; the rider is
a model given a brief; shortened and sped up. The planning session took 22 minutes.
It shows the terminal; the planner also runs behind [a page in the browser](#on-the-page-experimental).*

> **Experimental.** A plan may contain errors, omissions, outdated information
> and inaccurate estimates. Verify route access and rideability, opening
> hours, resupply, overnight arrangements and timing yourself before you ride.
> Sources and validation do not guarantee correctness, availability or
> safety. A plan is a planning aid, not a confirmed itinerary.

> **Privacy.** Planning a trip sends your GPX track, or data derived from it,
> to external services: an OpenStreetMap Overpass server, Wikipedia and
> Wikidata, the websites of places along the route, web search, and Anthropic,
> which runs the Claude models. A track can show where you live. See
> [What is shared with external services](#what-is-shared-with-external-services)
> before you plan with a private one.

## What it does

You give it a track you already have and a sentence about the ride. It:

- drafts the request from your words, shows which values are yours and which
  it assumed, and asks about the gaps that matter;
- splits a multi-day trip into days against your *preferred* and *max*
  limits, with code proposing the splits and you choosing the nights; a day
  with 1000 m of climbing is not counted as the same distance on the flat:
  the climbing adds rest and, unless you give your own average speed, riding
  time;
- finds sights, food, water, shops and overnight areas along the track in
  OpenStreetMap, and sends two research workers to check the selected ones:
  what a place is, whether it is open on your date, how long a visit takes;
- assembles each day's timeline, validates it against your hard limits, and
  saves a plan version with a GPX file per day and a report with maps, height
  profiles, sources, and what you still need to verify;
- takes corrections as new plan versions that keep what you fixed, and says
  what changed and what conflicts.

## The demo

The recording above is the run behind [the example report](example/report/report-v3.md).
It opened with this request, typed as the Claude Code command:

```text
/plan-trip @example/multi-day.gpx Plan this track over three days. Start at 09:00, except on Day 1 when I can leave at 11:00. Prefer around 70 km per day, never exceed 90 km, and leave time for historic sites.
```

Asked by the planner, the rider gave the dates, a day of at most 8 hours with
stops, and 18 km/h. After the first plan was saved, the rider sent this
correction:

```text
Keep the overnight area, start day 2 at 10:00, add the royal castle ruins in Nowy Sącz, and stay within my daily time limit.
```

The castle ruins were already in day 2, so the planner kept both nights and
moved day 2's start. The later start brought a museum to within 4 minutes of
its closing; the planner flagged it and recommended dropping it, and the
rider agreed.

The rider was not a person: the session was started by
`scripts/testing/smoke_run.py`, which plays the rider with a model given a
brief, so the run can be repeated and checked against expected outcomes. You
type the same `/plan-trip` command in your own session. The planning session
took about 22 minutes and cost about $6 in API usage, with Sonnet at high effort as the
planner and Haiku as the research workers.
[example/README.md](example/README.md) says more about the run and the
example tracks.

## Why this exists

I plan cycling trips on tracks I already have: well-known routes, or a line
drawn around a few places I want to see. The track is the easy part. What
takes the time is what lies along it: which places are worth stopping for,
where to find food and supplies, where each day can end, and whether it all
fits into the hours I have. GPX to Trip started as an experiment to see
whether a language model with the right tools could do that work in a way I
could trust.

**A repeatable result with clear limits, not invented information in a nice
package.** The main finding is where the line between the model and the code
falls. The model reads the request, chooses what to research and explains
its choices. Code computes every distance, time and fit, checks every limit,
and writes the report, so a figure in a plan comes from a tested tool and not
from the model's arithmetic. What no source states stays unknown rather than
being guessed. A correction revises the saved plan and keeps what the rider
fixed, instead of planning the trip again.

**An experiment in building almost entirely with an LLM, from scratch.**
The project started from an empty repository, and almost none of its code was
written by a person. Adding many features fast without
ways to check their quality caused problems early on, so the work moved to a
steadier routine:

- a specification of requirements and decisions, each change checked against
  it;
- work in slices, each with a *Done when* stated before it is built;
- about 4,500 offline tests, 105 more of the page, and CI on every push;
- replays of recorded runs to see what a change alters;
- smoke runs, live planning sessions where a model plays the rider from a
  brief, checked against labels.

From 2 November to 28 December 2026, development recorded 54 planning runs
in the repository, and about 50 more in separate smoke runs.

## Quick start

You need:

- Linux, macOS, or Windows through WSL 2; developed and tested on Linux only;
- Python 3.12 or newer and [uv](https://docs.astral.sh/uv/);
- Node 18.19 or newer, for the page;
- [Claude Code](https://code.claude.com/docs/en/setup), signed in
  ([Signing in to Claude](#signing-in-to-claude)): the planner and its workers
  run in it, and its usage is billed to your account;
- on Linux and WSL 2, the two programs Claude Code's sandbox uses:
  `sudo apt-get install bubblewrap socat` on Debian or Ubuntu. Ubuntu may need
  one more step ([The sandbox on Ubuntu](#the-sandbox-on-ubuntu)); macOS needs
  nothing;
- `GPX_TO_TRIP_CONTACT` set to your own e-mail address or a URL. The
  package sends no address of its own: every request to OpenStreetMap's
  Overpass, Wikipedia, Wikidata and the places' websites names yours in its
  User-Agent, as their operators ask. Without it, Wikimedia counts the
  client as unidentified and allows it 10 requests a minute, so some of a
  run's summaries can fail to fetch; the run warns of it once.

```bash
git clone https://github.com/e-dul/gpx-to-trip.git
cd gpx-to-trip
uv sync
```

### On the page (experimental)

The planner runs behind a page on your machine, with the route, the day being
planned and the reports beside the chat:

```bash
npm --prefix web/client ci && npm --prefix web/client run build   # once, and after an update
export GPX_TO_TRIP_CONTACT=you@example.com
uv run --package gpx-to-trip-web gpx-to-trip-web                  # then open http://127.0.0.1:8710
```

Choose a track or add your own GPX file, write a sentence about the ride, and
start; then answer the planner's questions in the chat. The demo's request, for
the track `multi-day`:

```text
Plan this track over three days. Start at 09:00, except on Day 1 when I can leave at 11:00. Prefer around 70 km per day, never exceed 90 km, and leave time for historic sites.
```

[docs/development/ui.md](docs/development/ui.md) says what the page does and how
closed runs are played back.

### In the terminal

The same planner, in a Claude Code session:

```bash
export GPX_TO_TRIP_CONTACT=you@example.com
scripts/runtime/plan_trip.sh       # --model and --effort optional: Sonnet at high by default
```

The first time, Claude Code asks whether you trust this folder, with *No, exit*
selected: choose *Yes* to go on. Then, in the session it opens, the same request
after the command and the track:

```text
/plan-trip @example/multi-day.gpx Plan this track over three days. Start at 09:00, except on Day 1 when I can leave at 11:00. Prefer around 70 km per day, never exceed 90 km, and leave time for historic sites.
```

or your own track and a sentence: `/plan-trip my-ride.gpx Saturday, nothing
over 70 km, I like castles`.

The launcher starts Claude Code with the project's settings only, no MCP
servers, the tools the planning needs, and Bash in a sandbox that may reach
the web but not your other Claude Code sessions' transcripts, which makes
each step cheaper than a session opened in an editor; where the sandbox
cannot start, the session does not start. `/plan-trip` in any Claude
Code session in this repository works too, without those limits.

### The sandbox on Ubuntu

Ubuntu can stop bubblewrap from starting, and then no trip starts. It does where
`sysctl kernel.apparmor_restrict_unprivileged_userns` prints `1`. Allow it for
bubblewrap alone, once:

```bash
sudo tee /etc/apparmor.d/bwrap > /dev/null <<'EOF'
abi <abi/4.0>,
include <tunables/global>

profile bwrap /usr/bin/bwrap flags=(unconfined) {
  userns,
  include if exists <local/bwrap>
}
EOF
sudo systemctl reload apparmor
```

`sysctl` still prints `1` afterwards. Only if the sandbox still does not start,
lift the restriction for every program until the next restart:

```bash
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0
```

Both are from
[Claude Code's manual](https://code.claude.com/docs/en/sandbox-troubleshooting#add-an-apparmor-profile-for-bubblewrap),
which has the newest version.

### Signing in to Claude

Claude Code needs a paid Claude plan or a Claude Console account; the free plan
does not include it. Run `claude` once and sign in with your own account. An API
key works too: [Claude Code's manual](https://code.claude.com/docs/en/authentication)
says how to set up either.

If `ANTHROPIC_API_KEY` is already set in your shell, the page uses it without
asking, and trips are billed to that key. Run `unset ANTHROPIC_API_KEY` first to
use your subscription.

[QuickStart.md](QuickStart.md) covers installing uv, running the tests, and
using the deterministic tools on their own, without a model.

## How it works

Three parts, each with its own job:

- **The planner**: Claude in Claude Code, following the `plan-trip` skill
  (`.claude/skills/plan-trip/`) and its procedure
  ([docs/trip-planning/procedure/](docs/trip-planning/procedure/index.md)):
  it talks to the rider, decides what to research, chooses among the options
  code computes, and explains the plan.
- **Two research workers**, `research-sights` and `research-services`
  (`.claude/agents/`): Claude subagents the planner starts in the background,
  each with a brief of selected places. They search the web and the places'
  own pages and return structured findings with their sources.
- **The deterministic tools**: the `gpx-to-trip` command-line program, a
  Python package with no dependency on a model. It inspects the route,
  queries OpenStreetMap, proposes day splits, builds each day's timeline,
  validates the plan, and writes every document of a run: the request, the
  places, the plan versions, the exports and the report. `gpx-to-trip --help`
  lists its commands by planning step.

The planner never does arithmetic the rider relies on: a distance, a time or
a fit put to the rider comes from a command. A preference is not a limit:
«prefer 70 km» exceeded is a warning, «never exceed 90 km» a hard limit no
plan breaks. The plan and its history live in files, not in the
conversation. [docs/vision.md](docs/vision.md) holds the principles, and
[docs/development/architecture.md](docs/development/architecture.md) the
package's structure.

## What a run writes

Every session writes into its own folder, `runs/<id>/` (not tracked):

| Path | What it is |
|---|---|
| `report/report-v<N>.md` | the plan as the rider reads it, one per plan version, with its maps and height profiles in `report/report-v<N>/` |
| `report/report-v<N>.html` | the same report as a page for a browser or a phone |
| `exports/` | a GPX file per riding day |
| `notes.md` | why the plan looks as it does: what was decided, rejected, left open |
| `plans/`, `input/`, `places/`, `workers/`, `validation/` | the plan versions, the request versions, what OpenStreetMap returned, the research, the checks |

To look inside a run, `uv run python scripts/inspect/dev_page.py runs/<id>`
writes its intermediate data as one HTML page in the procedure's step order.
[docs/trip-planning/run-layout.md](docs/trip-planning/run-layout.md) describes
every file.

## Limitations

What it does not do:

- Plan routes. The track you give is the route, and it never changes it: no
  routes found, no detour routed to a stop off the track, no way around a
  closed road or a hill.
- Book, navigate, or contact anyone. It suggests overnight *areas*, never a
  place to stay, and gives no turn-by-turn directions, payments, or
  reservations.
- Cross time zones: the whole trip is assumed to be in one.

What a plan cannot promise:

- Route access and rideability are not verified.
- An overnight area does not mean a place to stay exists or is available.
- Mapped shops, water points and sights may be closed, gone, or not on the
  map at all. Absence from OpenStreetMap is not evidence that nothing is
  there.
- Times, effort and elevation figures rest on assumptions and on the track's
  data; missing elevation is counted flat, and the report says where.
- Research is bounded: each day has a fixed budget of page retrievals,
  spent on your own stops and the places ranked first. What it cannot find
  stays unknown in the plan rather than being filled in.
- Validation checks the plan against its own data and your limits, not
  against reality. The review of the whole trip is code's figures across the
  days with the planner's own judgement, not an independent audit.
- The report's maps are drawn offline from the track and OpenStreetMap's
  places: no basemap, nothing interactive. The map on the page moves and has a
  background.

What the project is:

- Tested in Poland. In principle it works wherever OpenStreetMap covers the
  route, but its research and local facts have only been exercised on Polish
  routes.
- Not the most efficient solution, and not high-quality code; later versions
  may change both.

Every report has a *Preparation and verification* checklist: what you
check yourself before the ride, such as opening hours with no source for the
date, or an area with no confirmed place to stay.

## What is shared with external services

This project has no server of its own: a run is stored on your machine.
Planning still sends parts of the track, and data derived from it, to others.
A service your machine contacts directly also sees your IP address, and each
may keep what it receives under its own terms.

| Service | What it receives | When |
|---|---|---|
| **An Overpass server** (OpenStreetMap data; by default `ovp.dresel.systems`, run by a third party) | coordinates of search areas that follow the whole route, its start and end included | place discovery (`find-places-along-route`) |
| **Wikipedia and Wikidata** | which places are looked up; for a named sight with no link of its own, its coordinates | prefetch (`prefetch-references`, and `save-research-plan` for a place the rider added) |
| **Wikipedia, then an Overpass server** | the name of a place you asked to visit that the search along the route did not find, and where needed the search areas along the route or the point where you said it is | a lookup by name (`look-up-place`) |
| **The websites OpenStreetMap lists for places** | which of their pages is requested | prefetch, and the research workers |
| **Web search, and the pages it finds** | searches about candidate places: names, towns, and what is checked, such as opening hours or a date | the research workers (`/plan-trip` only) |
| **Anthropic**, through Claude Code | your messages and request, and the route and run data the agents open, which can include the GPX file itself | the whole `/plan-trip` session |
| **OpenStreetMap's tile server** (`tile.openstreetmap.org`) | the area of the map on screen, which can show where the track is | the [web UI](docs/development/ui.md), while its map background is on (it is by default; `--no-tiles` or its box turns it off) |

- The package's own requests also carry the contact you set in
  `GPX_TO_TRIP_CONTACT`.
- The research workers are instructed to search with the places'
  OpenStreetMap or Wikipedia names and tags, not your words. No code enforces
  this.
- The planner is instructed to look up only a place's name, never your sentence,
  a private address or a person. No code enforces this either.
- The other commands make no network requests.

To share less, cut the start and end of a private track before planning with
it.

## Sources and attribution

The package queries these sources:

- **OpenStreetMap**, through an [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API) server (by default `ovp.dresel.systems`): the places along the route. [© OpenStreetMap contributors, Open Database License](https://www.openstreetmap.org/copyright); the reports and maps carry the attribution.
- **Wikipedia page summaries**: what a place is. [Text under CC BY-SA 4.0](https://en.wikipedia.org/wiki/Wikipedia:Copyrights); the reports carry the attribution where a plan cites a summary.
- **Wikidata entity data**: a place's identity and links. [CC0](https://www.wikidata.org/wiki/Wikidata:Licensing), no attribution required.
- **Wikipedia search and geosearch**: a place you named that OpenStreetMap's search by kind did not find, and the articles near a sight that has no Wikipedia or Wikidata link of its own. [Same terms as Wikipedia](https://en.wikipedia.org/wiki/Wikipedia:Copyrights).
- **The websites OpenStreetMap lists for places**: the operator's own page, under its own terms.

The package also ships local facts for Poland (`src/gpx_to_trip/data/local-facts/PL.json`): the Sunday trading ban and its exceptions from [zielonalinia.gov.pl](https://zielonalinia.gov.pl), and the shop chains' hours from [biedronka.pl](https://www.biedronka.pl) and [marketdino.pl](https://www.marketdino.pl). Each fact names its page and the date it was read; they are read from the file, never fetched during a run.

Each report closes with a register of the sources the plan rests on, when each
was retrieved, and what it informed. Third-party material stays under its own
licence and terms.

The example tracks' sources are in [example/README.md](example/README.md).

## Who made it

- **Product owner and tester: ED.** The vision and the scope, every decision
  put to the owner, the driven runs and their feedback, acceptance.
- **Developer: Claude Code.** The code, the tests, the documents, the
  specification and the procedure as drafted for the owner's decisions, the
  reviews of runs.
- **The planner and the research workers** are Claude too, through Claude
  Code at run time: the product's own agents, not its authors.

[PLAN.md](PLAN.md) holds the development plan and where the work stands;
[docs/development/index.md](docs/development/index.md) the code structure and
conventions.

## Contact

gpx.to.trip.planner@gmail.com, for anything about the project.

## License

MIT. See [LICENSE](LICENSE) for the full terms.
