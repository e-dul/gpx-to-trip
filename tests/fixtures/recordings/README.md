# Recorded responses

What a test serves in place of HTTP (D-100): one file per request key, read by
`gpx_to_trip.recorded` when `GPX_TO_TRIP_RECORDINGS` names a folder here.

| Folder | Holds |
|---|---|
| `single-day/` | Discovery's Overpass answers over `example/single-day.gpx`, from a discovery run on 0.42.0 (2026-12-03) |
| `single-day-alt/` | The same over `example/single-day-alt.gpx` |
| `multi-day/` | The same over `example/multi-day.gpx`, from a driven run on 0.63.5 (2026-12-15) |
| `multi-day-short/` | The same over `example/multi-day-short.gpx`, from a smoke run on 0.67.2 (2026-12-17) |
| `multi-day-alt/` | The same over `example/multi-day-alt.gpx`, from a driven run on 0.92.1 (2026-12-23); `tests/fixtures/probes/multi-day-alt.json` guards it. Also two answers of 2027-01-01 to a lookup of «Okiennik Wielki»: Wikipedia's search and the map around the article |

Each answer is OpenStreetMap data, © OpenStreetMap contributors, under the
Open Database License (https://www.openstreetmap.org/copyright); the body
keeps Overpass's own attribution. Contact tags (email, phone, fax, mobile) are
scrubbed, so a pass replayed here keeps fewer tags than the run it came from.
No third party's page is kept here: a prefetch recording is an authored
stand-in, written by the test that uses it. The one Wikipedia answer, of the
lookup, holds titles, page ids, coordinates and Wikidata ids, no page's text.

**The broad answers** of `single-day/` and `multi-day-short/`, which the default
search asks for, are authored from the exact ones beside them, with nothing
sent: `uv run python scripts/testing/broad_recordings.py example/<track>.gpx
tests/fixtures/recordings/<track>`, run again after a re-recording. The other
tracks hold exact answers only, so a replay asks for `--query-form exact`.

**Re-recording** is by hand and live, and reviewed apart from any change of
what a test expects (docs/development/testing § 8): a fresh run over the track
with the cache off (`find-places-along-route --no-cache`), then
`uv run python scripts/testing/record_responses.py runs/<run> --out <scratch>`, then
the diff against the folder here.
