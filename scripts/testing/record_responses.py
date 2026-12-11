"""A run's discovery answers as recordings a test replays (D-100).

    uv run python scripts/testing/record_responses.py RUN --out DIR [--note TEXT]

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
- every answer is scrubbed of contact tags (`SCRUBBED`), which changes what a
  pass keeps, so a baseline is recorded after the scrub; the body keeps
  Overpass's OpenStreetMap attribution, and each recording says where it came
  from.

The prefetch is not recorded from a run: its answers are third parties' pages,
and a test's are authored stand-ins.

**Re-recording**, by hand and live: a fresh run over the track with the cache
off (`find-places-along-route --no-cache`), then this script into a scratch
directory, then the reviewed diff against the fixture, kept apart from any
change of what a test expects (testing § 8).

**The probes guard it** (testing § 13): where the run's track has a probe file
(`tests/fixtures/probes/<stem>.json`), a run whose newest pass misses a probe
writes nothing, so a bad answer never becomes the baseline replays trust. A
track with no probe file is recorded unguarded, said on stderr;
`--skip-probes` records a miss anyway.

Exit codes: 0 written; 1 nothing written, the reason on stderr.
"""

from __future__ import annotations

import argparse
import html
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

from gpx_to_trip.overpass_cache import cache_key
from gpx_to_trip.recorded import recording, recording_name

# Tag keys holding a contact: personal data in a fixture (testing § 8).
SCRUBBED = re.compile(r"(^|:)(email|phone|fax|mobile)($|:)")
HTTP = re.compile(r"^HTTP (\d{3})$")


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
        elif body is None:
            raise ValueError(f"attempt {index} answered, and the run kept no answer")
        elif outcome == "empty" and not last:
            out.append({"status": 200, "body": _emptied(body), "fetched_at": fetched_at})
        else:
            out.append({"status": 200, "body": body, "fetched_at": fetched_at})
    return out


def recordings(run: Path, note: str) -> tuple[list[dict[str, Any]], int]:
    """Every query of the run's passes as a recording, and the contact tags scrubbed."""
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    rows = manifest.get("documents") or []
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


def _probes():
    file = Path(__file__).resolve().parent / "probes.py"
    spec = importlib.util.spec_from_file_location("probes", file)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("probes", module)
    spec.loader.exec_module(module)
    return sys.modules["probes"]


def guard(run: Path) -> str | None:
    """Why the run must not be recorded: a probe it missed; None where it holds or has none."""
    probes = _probes()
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
    parser.add_argument("run", type=Path, help="The run directory.")
    parser.add_argument("--out", type=Path, required=True, help="The recordings directory.")
    parser.add_argument("--note", default="", help="Where the recordings came from, for a reader.")
    parser.add_argument(
        "--skip-probes", action="store_true", help="Record even where a probe missed."
    )
    args = parser.parse_args(argv)
    try:
        made, scrubbed = recordings(args.run, args.note.strip())
        refused = None if args.skip_probes else guard(args.run)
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


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
