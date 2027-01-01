"""A run's discovery answers as recordings a test replays (D-100).

    uv run python scripts/testing/record_responses.py RUN --out DIR [--note TEXT]
    uv run python scripts/testing/record_responses.py RUN... --pages --out DIR

Reads a run's Overpass queries (`places/query-*.overpassql`), its raw answers
(`places/raw-*.json`), each query's attempts from its `overpass_query` event
(D-21, matched by the query's digest) and each answer's fetch time from the
pass's source register, and writes one recording per query into DIR, named
as `gpx_to_trip.recorded` reads it:

- an `ok` or `empty` attempt is the answer, an `HTTP <n>` failure that status,
  any other failure a lost connection; a cache hit, which took no attempt, is
  the one answer the run kept;
- an `empty` attempt the run then answered is authored: the kept answer with
  no elements, since a run keeps only the last body;
- an `empty` attempt of a query the status page then failed, which kept no
  answer, is authored as an empty envelope;
- a `status` attempt, the check after a second empty answer (D-20), goes to
  one recording of the status page, its attempts in the log's order, rebuilt
  from what the attempt `said`: authored, since a run keeps no status page;
- every answer is scrubbed of contact tags (`SCRUBBED`), which changes what a
  pass keeps, so a baseline is recorded after the scrub; the body keeps
  Overpass's OpenStreetMap attribution, and each recording says where it came
  from.

**Timed** (`--timed`): each query's duration is kept with its answer
(`took_s`), so a replay can hold the answer back as the server did
(`GPX_TO_TRIP_RECORDED_DELAYS=on`, testing § 13). The run must have asked the
server: a cached answer has no such time and is refused.

**The prefetch's pages** (`--pages`), for a graded smoke run (testing § 13):
every URL the named runs' prefetches requested is fetched now, live, and its
answer written as a recording into DIR. They are third parties' pages, so DIR
is outside the repository and is never committed; a committed test's are
authored stand-ins. How many it asks for is printed first. They are asked at the
prefetch's pace (`asking`): a refusal is never written as an answer, and a second
one ends the call. A URL DIR already holds is not fetched again, so the same
command goes on where it ended, and naming a later run tops the set up.

**Re-recording**, by hand and live: a fresh run over the track with the cache
off (`find-places-along-route --no-cache`), then this script into a scratch
directory, then the reviewed diff against the fixture, kept apart from any
change of what a test expects (testing § 8).

**The probes guard it** (testing § 13): where the run's track has a probe file
(`tests/fixtures/probes/<stem>.json`), a run whose newest pass misses a probe
writes nothing, so a bad answer never becomes the baseline replays trust. A
track with no probe file is recorded unguarded, said on stderr;
`--skip-probes` records a miss anyway.

Exit codes: 0 written; 1 nothing written, the reason on stderr; 2 pages left
unasked or refused, the same command asks for them.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.error
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.overpass import status_url
from gpx_to_trip.overpass_cache import cache_key
from gpx_to_trip.prefetch.pace import wikimedia
from gpx_to_trip.recorded import recording, recording_name
from gpx_to_trip.runs import open_run
from gpx_to_trip_tools import probes
from gpx_to_trip_tools.asking import Asker, Stopped, Unanswered, contact_note
from gpx_to_trip_tools.paths import REPO

# Tag keys holding a contact: personal data in a fixture (testing § 8).
SCRUBBED = re.compile(r"(^|:)(email|phone|fax|mobile)($|:)")
HTTP = re.compile(r"^HTTP (\d{3})$")
# An empty answer no run kept, authored: Overpass's envelope, no elements.
EMPTY_ANSWER = '{"version":0.6,"generator":"authored","elements":[]}'


def scrub(body: str) -> tuple[str, int]:
    """The answer with every contact tag removed, and how many were."""
    document = json.loads(body)
    removed = 0
    for element in document.get("elements") or []:
        tags = element.get("tags") or {}
        for key in [key for key in tags if SCRUBBED.search(key)]:
            del tags[key]
            removed += 1
    return json.dumps(document, ensure_ascii=False, separators=(",", ":")), removed


def _emptied(body: str) -> str:
    document = json.loads(body)
    document["elements"] = []
    return json.dumps(document, ensure_ascii=False, separators=(",", ":"))


def _attempts(logged: list[dict[str, str]], body: str | None, fetched_at: str | None) -> list[dict]:
    """The attempts the event logged, as recorded attempts; the kept answer where none was."""
    if not logged:
        if body is None:
            raise ValueError("a query with no attempt and no answer")
        return [{"status": 200, "body": body, "fetched_at": fetched_at}]
    out = []
    logged = [attempt for attempt in logged if attempt.get("outcome") != "status"]
    for index, attempt in enumerate(logged):
        outcome = attempt.get("outcome")
        last = index == len(logged) - 1
        if outcome == "failed" and "server_error" in attempt:
            # Overpass's error page: rebuilt around the error it kept, so a
            # replay fails with the same message (D-11).
            page = (
                '<html><body><p><strong style="color:#FF0000">Error</strong>: '
                f"{html.escape(attempt['server_error'])}</p></body></html>"
            )
            out.append({"status": 200, "body": page, "fetched_at": fetched_at})
        elif outcome == "failed" and "body_head" in attempt:
            # A body that was not JSON: its head is not JSON either, so it
            # fails the same way in a replay.
            out.append({"status": 200, "body": attempt["body_head"], "fetched_at": fetched_at})
        elif outcome == "failed":
            status = HTTP.match(attempt.get("error") or "")
            out.append(
                {"status": int(status[1])} if status else {"error": attempt.get("error") or "lost"}
            )
        elif outcome == "empty" and body is None:
            # Failed by the status page after it (D-20): no answer kept, and an
            # empty one says all an empty answer says.
            out.append({"status": 200, "body": EMPTY_ANSWER, "fetched_at": fetched_at})
        elif body is None:
            raise ValueError(f"attempt {index} answered, and the run kept no answer")
        elif outcome == "empty" and not last:
            out.append({"status": 200, "body": _emptied(body), "fetched_at": fetched_at})
        else:
            out.append({"status": 200, "body": body, "fetched_at": fetched_at})
    return out


def _status_attempt(attempt: dict[str, str]) -> dict[str, Any]:
    """A logged status check as a recorded attempt: the status it failed with, or the page it read."""
    said = attempt.get("said") or ""
    status = HTTP.match(said)
    if status:
        return {"status": int(status[1])}
    if attempt.get("reading") == "busy":
        return {"error": said or "lost"}
    return {"status": 200, "body": "\n".join(said.split("; ")), "content_type": "text/plain"}


def _timed(attempts: list[dict], event: dict[str, Any]) -> list[dict]:
    """The attempts with how long the query took, on the last: its earlier ones and waits included."""
    if not event.get("attempts"):
        raise ValueError("a query answered from the cache took no time of the server's")
    took = [0.0] * (len(attempts) - 1) + [round(event["duration_ms"] / 1000.0, 1)]
    return [{**attempt, "took_s": s} for attempt, s in zip(attempts, took, strict=True)]


def recordings(run: Path, note: str, timed: bool = False) -> tuple[list[dict[str, Any]], int]:
    """Every query of the run's passes as a recording, and the contact tags scrubbed."""
    rows = open_run(run).documents()
    events = [
        json.loads(line)
        for line in (run / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    endpoint = next(
        (e["args"]["endpoint"] for e in events if e.get("command") == "find-places-along-route"),
        None,
    )
    if endpoint is None:
        raise ValueError(f"{run.name} has no find-places-along-route call")
    logged = {e["digest"]: e for e in events if e.get("kind") == "overpass_query"}
    raw = {(r["discriminator"], r["number"]): r for r in rows if r["kind"] == "raw"}
    fetched: dict[str, str] = {}
    for row in rows:
        if row["kind"] == "sources" and row["path"].startswith("places/"):
            for source in json.loads((run / row["path"]).read_text(encoding="utf-8")):
                fetched[source["id"]] = source.get("retrieved_at")
    out, scrubbed = [], 0
    checked = [
        (event["ts"], attempt)
        for event in events
        if event.get("kind") == "overpass_query"
        for attempt in event.get("attempts") or []
        if attempt.get("outcome") == "status"
    ]
    if checked:
        out.append(
            recording(
                "status",
                status_url(endpoint),
                [_status_attempt(attempt) for _, attempt in checked],
                recorded_at=checked[0][0],
                note=f"{note} From {run.name}'s status checks, authored from what each said.",
            )
        )
    for row in rows:
        if row["kind"] != "query":
            continue
        query = (run / row["path"]).read_text(encoding="utf-8")
        event = logged.get(cache_key(endpoint, query)[:12])
        if event is None:
            raise ValueError(f"no overpass_query event logs {row['path']}")
        answer = raw.get((row["discriminator"], row["number"]))
        body = None
        if answer is not None:
            body, removed = scrub((run / answer["path"]).read_text(encoding="utf-8"))
            scrubbed += removed
        when = fetched.get(f"osm-{row['discriminator']}")
        attempts = _attempts(event.get("attempts") or [], body, when)
        if timed:
            attempts = _timed(attempts, event)
        out.append(
            recording(
                "overpass",
                query,
                attempts,
                recorded_at=when or event["ts"],
                note=f"{note} From {run.name} {row['path']}; OpenStreetMap data, ODbL.",
            )
        )
    return out, scrubbed


def _address(key: str) -> str:
    """The URL a fetch key names: a Wikidata entity's is prefixed ``wikidata:<lang>:``."""
    return key.split(":", 2)[2] if key.startswith("wikidata:") else key


def requested_urls(run: Path) -> set[str]:
    """Every URL the run's prefetches sent: pages, geosearches, a Wikidata entity."""
    urls: set[str] = set()
    for path in sorted((run / "workers").glob("prefetch-*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        for row in document.get("fetched") or []:
            asked = row.get("requested") or ""
            if asked.startswith("wikidata:"):
                urls.add(_address(asked))
            if row.get("url"):
                urls.add(_address(row["url"]))
        urls |= {row["url"] for row in document.get("geosearches") or [] if row.get("url")}
    return urls


def _page(url: str, asker: Asker) -> dict[str, Any]:
    """One URL's answer as a recorded attempt, a failure kept as the failure it was.

    A Wikimedia refusal is no answer: ``Unanswered``.
    """
    try:
        status, content_type, body = asker.page(url)
    except urllib.error.HTTPError as error:
        return {"status": error.code}
    except OSError as error:
        return {"error": str(getattr(error, "reason", error)) or type(error).__name__}
    return {"status": status, "content_type": content_type, "body": body}


def pages(
    runs: Iterable[Path],
    out: Path,
    note: str,
    asker: Asker | None = None,
) -> tuple[int, int, int, int]:
    """The runs' prefetch URLs recorded into ``out``: written, of them failed, already held, left."""
    asker = asker or Asker()
    urls = set().union(*(requested_urls(run) for run in runs))
    if not urls:
        raise ValueError("the runs hold no prefetch request")
    out.mkdir(parents=True, exist_ok=True)
    paths = {url: out / recording_name("prefetch", url) for url in sorted(urls)}
    asked = {url: path for url, path in paths.items() if not path.exists()}
    ours = sum(map(wikimedia, asked))
    print(
        f"to ask: {ours} Wikipedia and Wikidata, {len(asked) - ours} websites{contact_note()}",
        file=sys.stderr,
    )
    written = failed = 0
    for url, path in asked.items():
        try:
            attempt = _page(url, asker)
        except Stopped as stop:
            print(f"record_responses: stopped: {stop}", file=sys.stderr)
            break
        except Unanswered as refusal:
            print(f"record_responses: not answered, {url}: {refusal}", file=sys.stderr)
            continue
        item = recording(
            "prefetch", url, [attempt], recorded_at=datetime.now(UTC).isoformat(), note=note
        )
        path.write_text(json.dumps(item, ensure_ascii=False, indent=1) + "\n", "utf-8")
        written += 1
        failed += "body" not in attempt
    return written, failed, len(paths) - len(asked), len(asked) - written


def guard(run: Path) -> str | None:
    """Why the run must not be recorded: a probe it missed; None where it holds or has none."""
    rows = probes.check_run(run)
    if rows is None:
        print(
            f"record_responses: {run.name}'s track has no probe file: not guarded", file=sys.stderr
        )
        return None
    missed = [r for r in rows if not r["held"]]
    if not missed:
        return None
    return "probes missed, nothing written: " + "; ".join(probes.report(missed))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "run", type=Path, nargs="+", help="The run directory; several with --pages."
    )
    parser.add_argument(
        "--pages", action="store_true", help="Record the runs' prefetch pages, fetched now."
    )
    parser.add_argument(
        "--timed",
        action="store_true",
        help="Keep how long each query took, for a replay with GPX_TO_TRIP_RECORDED_DELAYS=on.",
    )
    parser.add_argument("--out", type=Path, required=True, help="The recordings directory.")
    parser.add_argument("--note", default="", help="Where the recordings came from, for a reader.")
    parser.add_argument(
        "--skip-probes", action="store_true", help="Record even where a probe missed."
    )
    args = parser.parse_args(argv)
    try:
        if args.pages:
            if args.out.resolve().is_relative_to(REPO):
                raise ValueError("third parties' pages are kept outside the repository")
            written, failed, held, left = pages(args.run, args.out, args.note.strip())
            print(
                f"wrote {written} pages to {args.out}, {failed} of them failures, {held} held, "
                f"{left} left"
            )
            return 2 if left else 0
        if len(args.run) != 1:
            raise ValueError("one run at a time without --pages")
        (run,) = args.run
        made, scrubbed = recordings(run, args.note.strip(), args.timed)
        refused = None if args.skip_probes else guard(run)
        if refused:
            print(f"record_responses: {refused}", file=sys.stderr)
            return 1
        args.out.mkdir(parents=True, exist_ok=True)
        for item in made:
            path = args.out / recording_name(item["service"], item["key"])
            path.write_text(json.dumps(item, ensure_ascii=False, indent=1) + "\n", "utf-8")
    except (OSError, ValueError, KeyError) as error:
        print(f"record_responses: {error}", file=sys.stderr)
        return 1
    print(f"wrote {len(made)} recordings to {args.out}, {scrubbed} contact tags scrubbed")
    return 0
