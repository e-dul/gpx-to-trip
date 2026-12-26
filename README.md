# GPX to Trip

Turn a GPX track into a researched cycling trip plan.

GPX to Trip is an experimental, agent-assisted planner that combines an existing GPX track, your preferences, and external information to propose daily stages, sightseeing stops, potential overnight areas, and resupply options.

Status: early development. The capabilities below describe the intended first version, not a list of completed features.

> **Experimental** — Generated plans may contain errors, omissions, outdated information, and inaccurate estimates. Independently verify all plan details before use, particularly route access and rideability, opening hours, resupply, overnight arrangements, and timing. Source citations and automated validation do not guarantee correctness, availability, or safety. A generated plan is a planning aid, not a confirmed itinerary.

## The idea

You already have a track. Turning it into a trip still means deciding where to finish each day, what to visit, where to find supplies, and whether everything fits into the available time.

GPX to Trip aims to help with that work while keeping the original track as the route backbone. Plans should explain their recommendations, expose uncertainties, and support corrections without unnecessarily rebuilding the whole itinerary.

Example request:

> Plan this track over three days. Start at 09:00, except on Day 1 when I can leave at 11:00. Prefer around 70 km per day, never exceed 90 km, and leave time for historic sites.

Example correction:

> Keep the overnight area, start Day 2 at 10:00, add this attraction, and stay within the daily time limit.

## Planned first version

- Read one GPX track and calculate route and stage statistics, including how the climbing is distributed along the route.
- Propose daily stages based on preferences, terrain, and hard constraints—a day with 1000 m of climbing is not a day of the same distance on the flat.
- Include explicit daily start times, estimated riding and stop durations, and finish times.
- Find overnight, resupply, and sightseeing candidates along the track, and research the selected ones.
- Suggest potential overnight areas—not specific accommodation offers.
- Produce a report with sources, assumptions, unresolved questions, and a preparation checklist.
- Save a structured plan and export daily GPX files.
- Support revisions that preserve accepted decisions where possible.

Rest days, post-trip feedback, preference memory, and explicit information-refresh operations are planned for later iterations.

## Design principles

- Calculations belong in code. Models interpret requirements, research options, and explain trade-offs; deterministic tools handle route calculations and constraint checks.
- Evidence stays visible. Reports link important external claims to sources and include a source register.
- Uncertainty is part of the result. Missing, conflicting, and unverified information must not be presented as established fact.
- Preferences are not hard limits. “Prefer 70 km” and “never exceed 90 km” have different meanings.
- Plans persist outside the conversation. Saved artifacts should make plans and revisions inspectable.
- Start simple. Use the simplest runtime that supports the workflow—a planning entry point, focused research workers, and deterministic tools—and add orchestration machinery only when a concrete limitation requires it.

## Initial development target

Build one small end-to-end scenario:

```text
GPX + explicit preferences
            ↓
Route analysis and candidate stages
            ↓
Bounded research and schedule assembly
            ↓
Validation
            ↓
Saved plan + report + daily GPX files
```

Then exercise one correction and show what changed, what remained fixed, and whether any constraints are now in conflict.

## Getting started

Install with [QuickStart.md](QuickStart.md) (`uv sync`), then start a planning session from a terminal and ask for a plan:

```bash
scripts/runtime/plan_trip.sh            # --model and --effort optional: Opus at medium by default
```

```text
/plan-trip my-ride.gpx — Saturday, nothing over 70 km, I like castles
```

The launcher starts Claude Code with the project's settings only, no MCP servers, the tools the planning needs, Bash in a sandbox that may reach the web (Overpass, Wikipedia and the places' own websites) but not your other Claude Code sessions' transcripts. That makes each step cheaper than a session opened in an editor. `/plan-trip` in any Claude Code session in this repository works too, without those limits. The sandbox needs bubblewrap on Linux (Claude Code's sandboxing documentation); where it cannot start, the session does not start.

A track and a sentence is all it needs. The agent drafts the request from your words, shows you which values are yours and which it assumed, and asks about the gaps that matter before it plans anything. It then inspects the route, finds places along it, researches a bounded set of them, assembles and validates the day, and writes everything into a timestamped run directory: `runs/<id>/report/report-v<N>.md` is the plan as a reader gets it, its maps and height profiles in `report-v<N>/` beside it; `report-v<N>.html` is the same report as a page to open in a browser or on a phone; `notes.md` is why it looks that way; `exports/` holds a GPX per riding day.

What is not finished yet: multi-day planning is basic: you split the trip by naming each night's overnight area, from an outline code proposes; the whole-trip review is code's figures across the days with the planning agent's own judgement, not an independent audit; the report's pages show what the Markdown report says, without a basemap or interactive maps. The deterministic layer underneath — route inspection, place discovery, time budgets, placement, validation, exports, run directories — is usable on its own without an LLM, which is what [QuickStart.md](QuickStart.md) documents, and it stays independent of Claude Code and of any model provider. [docs/development/index.md](docs/development/index.md) has the code structure.

## Limitations

- The system does not comprehensively verify real-world route access or rideability.
- Suggested overnight areas do not establish that suitable accommodation exists or is available.
- Mapped shops, water points, and attractions may be closed or unavailable.
- Travel times, effort, and elevation statistics depend on assumptions and input-data quality.
- Research is bounded; failing to find an option does not prove that none exists.
- Automated validation checks consistency with recorded data and constraints—not complete agreement with reality.
- Bookings, payments, and contacting service providers are outside the first version.

## Sources and attribution

The package queries these sources:

- **OpenStreetMap**, through an [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API) server (by default `ovp.dresel.systems`): the places along the route. [© OpenStreetMap contributors, Open Database License](https://www.openstreetmap.org/copyright); the reports carry the attribution.
- **Wikipedia page summaries**: what a place is. [Text under CC BY-SA 4.0](https://en.wikipedia.org/wiki/Wikipedia:Copyrights); the reports carry the attribution where a plan cites a summary.
- **Wikidata entity data**: a place's identity and links. [CC0](https://www.wikidata.org/wiki/Wikidata:Licensing), no attribution required.
- **Wikipedia geosearch**: the articles near a sight that has no Wikipedia or Wikidata link of its own. [Same terms as Wikipedia](https://en.wikipedia.org/wiki/Wikipedia:Copyrights).
- **The websites OpenStreetMap lists for places**: the operator's own page, under its own terms.

Presence in OpenStreetMap is not verification that a place exists, is open, or is reachable, and absence from it is not evidence that nothing is there.

Planning a trip sends data to third parties:

- **Place discovery** (`find-places-along-route`) sends the route's coordinates to a third-party Overpass server.
- **Prefetch** (`prefetch-references`) fetches candidate places' own references from Wikipedia, Wikidata, and the websites OpenStreetMap lists for them. For a named sight with no Wikipedia or Wikidata link, it sends the candidate's coordinates to Wikipedia's geosearch. Those servers see which places are requested.
- **Research workers** (`/plan-trip` only) search the web and open pages about candidate places. They are instructed to search with the places' OpenStreetMap names and tags, not your words; searches also carry what is being checked, such as a town, opening hours, or a date. No code enforces this.
- **Claude Code** (`/plan-trip` only) sends what the agents read to the model provider: your messages and request, and the route and run data they open.

The other commands make no network requests.

**Contact.** The project's contact address is gpx.to.trip.planner@gmail.com. The package sends no address of its own: set `GPX_TO_TRIP_CONTACT` to yours (an e-mail address or a URL) and every request to Overpass, Wikipedia, Wikidata and the listed websites names it in its User-Agent, as their operators ask. Without it, Wikimedia counts the client as unidentified and allows it 10 requests a minute, so some of a run's summaries can fail to fetch.

Generated reports are intended to identify the external sources actually consulted, their retrieval times, the claims or planning decisions they informed, and relevant verification gaps.

Project-level dependencies, data providers, services, and adapted materials will be documented as they are incorporated. Third-party material remains subject to its own license and usage conditions.

## License

MIT. See `LICENSE` for the full terms.

