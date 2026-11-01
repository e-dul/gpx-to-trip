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

See [QuickStart.md](QuickStart.md) for installation and the commands available today, and [docs/development.md](docs/development.md) for the code structure.

The implementation is still being established. What works now is the deterministic layer: route inspection with an elevation profile, place discovery along the route from OpenStreetMap, daily time budgets, plan validation, daily GPX exports, and run directories, all usable without an LLM. The coordinator, the research workers, and generated trip reports are not implemented yet, so there is no single command that produces a trip plan.

The planning workflow is being built on Claude Code, as a planning skill with focused subagents calling these tools. The deterministic layer stays independent of it and of any model provider.

## Limitations

- The system does not comprehensively verify real-world route access or rideability.
- Suggested overnight areas do not establish that suitable accommodation exists or is available.
- Mapped shops, water points, and attractions may be closed or unavailable.
- Travel times, effort, and elevation statistics depend on assumptions and input-data quality.
- Research is bounded; failing to find an option does not prove that none exists.
- Automated validation checks consistency with recorded data and constraints—not complete agreement with reality.
- Bookings, payments, and contacting service providers are outside the first version.

## Sources and attribution

Place data comes from [OpenStreetMap](https://www.openstreetmap.org/copyright), queried through the [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API). OpenStreetMap data is © OpenStreetMap contributors and available under the Open Database License; any report built on it carries that attribution. Presence in OpenStreetMap is not verification that a place exists, is open, or is reachable, and absence from it is not evidence that nothing is there.

Finding places along a route sends the route's coordinates to a third-party Overpass server. That is the only part of the project that transmits anything, and it happens only when you run `find-places-along-route`.

Generated reports are intended to identify the external sources actually consulted, their retrieval times, the claims or planning decisions they informed, and relevant verification gaps.

Project-level dependencies, data providers, services, and adapted materials will be documented as they are incorporated. Third-party material remains subject to its own license and usage conditions.

## License

MIT. See `LICENSE` for the full terms.

***

Draft based on the executive summary and the naming, scope, and development choices discussed above. The MIT section assumes you selected the recommended license. [executive summary](docs/executive-summary.md)
