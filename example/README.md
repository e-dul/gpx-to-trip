# Examples

The tracks and request files the documentation and the tests use, and one
report a planning run wrote.

## The example report

[report/report-v3.md](report/report-v3.md) is the report of a live run on
`multi-day.gpx` (Velo Dunajec, 180.9 km), the run the README's recording is
rendered from. It is kept as an example and is not regenerated: a later
version of gpx-to-trip may write a different report from the same request.

- **The run.** gpx-to-trip 0.104.0, started by
  `scripts/testing/smoke_run.py`: the planner and its research workers were
  Claude through Claude Code, and the rider was a model given a brief, not a
  person. The paths in *About this report* are inside the run's own folder,
  which is not in the repository.
- **The opening**, typed as the Claude Code command:

  ```text
  /plan-trip @example/multi-day.gpx Plan this track over three days. Start at 09:00, except on Day 1 when I can leave at 11:00. Prefer around 70 km per day, never exceed 90 km, and leave time for historic sites.
  ```

  Asked by the planner, the rider gave the dates (8 to 10 June 2027), a
  day of at most 8 h with stops, and 18 km/h.
- **The correction**, after the first plan was saved:

  ```text
  Keep the overnight area, start day 2 at 10:00, add the royal castle ruins in Nowy Sącz, and stay within my daily time limit.
  ```

  The castle ruins were already in day 2, so the planner moved its start
  and kept both nights; the later start brought the Gothic House museum to
  within 4 min of its mapped closing, and the rider dropped it. This is
  plan version 3, the one accepted.
- **The drawings** in `report/report-v3/` were drawn again by gpx-to-trip
  0.104.1 from the run's own plan and data, which places the height
  profile's town names apart. The text is the run's as written, but for the
  run's id, taken out of *About this report*.

The map data is © OpenStreetMap contributors (ODbL), as each map states.
