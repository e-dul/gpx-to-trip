# Procedure — The route

A topic of the trip-planning procedure; [index.md](index.md) holds what every step
needs and the table of steps.

## 2. Inspect the route

- **Takes:** the supplied track.
- **Gives:** route length, ascent and descent, an elevation profile at two
  resolutions, data-quality findings, and an explicit account of what is
  unmeasured.
- **Code owns:** every figure, including which stretches have no elevation data
  at all, and how far the track ends from where it started.
- **Agent owns:** whether this track is usable as a route backbone at all —
  large gaps between recorded points, several tracks in one file, no elevation
  anywhere — and therefore whether to plan on it or take it back to the user.
  Also whether the track plausibly is the trip the request describes: a one-way
  ride where the request says a loop, or a length nothing like the trip
  described. That is raised as a question, not settled here; confirming which
  places the track actually passes is §3's work.
- **Not settled here:** no stage boundary is chosen, and what the profile
  implies for staging is not decided yet. That reading needs candidate
  boundaries to be about anything, so it belongs to §4.
- **Done when:** every figure a later step reads is either measured or named
  as unmeasured — no stretch of unknown elevation is counted as flat, and
  the stretches without elevation data are named. The track has a verdict as
  a route backbone.

This step starts as soon as the track exists and runs beside §1: it reads
nothing the rider wrote. Its findings are saved as artifacts the later steps
read rather than held in the conversation.

Work with structured summaries and references rather than placing the entire
raw GPX in model context. The response carries a coarse profile; the saved
profile holds every bin for the tools that need it.

Keep missing elevation, surface, and access information explicitly unknown: a
stretch whose elevation is unmeasured is unknown terrain, not flat terrain.

What this step measures is the track alone. Whether the request can be met on
it — a route no permitted day count covers within the limits, an ascent limit
over elevation largely unmeasured — needs the request too, and is the first
thing §4 does, before any variant and still before the research budget is
spent.
