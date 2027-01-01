"""Look places up at Wikipedia or OpenStreetMap, a few at a time, without straining either.

    uv run python scripts/inspect/look_up.py --service wikipedia --run RUN PLACE...            # print what it would ask, send nothing
    uv run python scripts/inspect/look_up.py --service wikipedia --run RUN --file PLACES --send
    uv run python scripts/inspect/look_up.py --service overpass node/123 way/45 --send
    uv run python scripts/inspect/look_up.py --service overpass --run RUN "Okiennik Wielki" --send

For a question about places that a run does not answer. Use it in place of a
script of your own.

**A PLACE** is an OpenStreetMap id (`node/123`) or a name, whole, its case aside;
``--file`` holds one a line, `#` starting a comment. Wikipedia is asked about places
of the run's newest pass, through the references the prefetch would follow: the
place's own article, its Wikidata entry, or a search at its coordinate. Websites
are left out. Overpass is asked for ids anywhere, and for a name inside the box
around the run's places, so a name needs ``--run``; only the names, the ids and
that box are sent.

**What it sends.** Nothing without ``--send``: it prints how many requests, of
which kind, for which places, by kind of place. Read that list first, and above
some 20 requests ask whose connection it is. With ``--send`` it asks at the
package's pace (`asking`): the second refusal ends it. Each answer is kept in
``--out`` (`.cache/look-up`) as it arrives, so the same command asks only for what is
left. An answer kept is shown with its date; another ``--out`` asks again.

Exit codes: 0 printed, or every place answered; 1 the input cannot be used, nothing
sent; 2 places left without an answer, the same command asks for them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.network import DEFAULT_ENDPOINT, DEFAULT_QUERY_TIMEOUT_S
from gpx_to_trip.models.ranking import RankedPlace
from gpx_to_trip.overpass import OverpassError
from gpx_to_trip.prefetch.fetch import prefetch_all, references
from gpx_to_trip.prefetch.records import as_ranked
from gpx_to_trip.runs import open_run
from gpx_to_trip.steps.reading import read_discovered
from gpx_to_trip.survey import kind_tags
from gpx_to_trip.types.places import Place
from gpx_to_trip_tools.asking import Asker, Stopped, contact_note
from gpx_to_trip_tools.paths import REPO

OUT = REPO / ".cache" / "look-up"
REF = re.compile(r"^(node|way|relation)/(\d+)$")
# Places asked for in one Overpass request.
PER_QUERY = 50


@dataclass(frozen=True)
class Asked:
    """One request, or one place's requests: what the plan prints and where its answer is kept."""

    label: str
    kind: str
    path: Path
    query: str | None = None
    place: RankedPlace | None = None


def places_asked(given: Sequence[str], file: Path | None) -> list[str]:
    lines = file.read_text(encoding="utf-8").splitlines() if file else []
    named = [line.partition("#")[0].strip() for line in lines]
    found = list(dict.fromkeys(name.strip() for name in [*given, *named] if name.strip()))
    if not found:
        raise ValueError("no place given: name some, or a --file of them")
    return found


def run_places(run: Path) -> list[Place]:
    """Every place of the run's newest pass, the kinds it set aside included."""
    opened = open_run(run)
    row = opened.latest_document("places")
    if row is None:
        raise ValueError(f"{run} holds no discovery pass")
    found = read_discovered(opened, opened.path / str(row["path"]))
    return [*found.places, *found.set_aside]


def _matching(asked: str, places: Sequence[Place]) -> dict[str, list[Place]]:
    """The run's places ``asked`` means, by id: a name may be several."""
    found: dict[str, list[Place]] = {}
    for place in places:
        ref = f"{place.osm_type}/{place.osm_id}"
        if asked == ref or asked.casefold() == (place.name or "").casefold():
            found.setdefault(ref, []).append(place)
    return found


def article_language(places: Sequence[Place]) -> str:
    """The language most of the run's ``wikipedia`` tags use, else ``en``."""
    tags = Counter(
        p.tags["wikipedia"].partition(":")[0] for p in places if ":" in p.tags.get("wikipedia", "")
    )
    return tags.most_common(1)[0][0] if tags else "en"


def wikipedia_plan(
    names: Sequence[str], places: Sequence[Place], lang: str, out: Path
) -> tuple[list[Asked], Counter[str]]:
    """What Wikipedia would be asked, a place at a time, and the places by kind."""
    missing = [name for name in names if not _matching(name, places)]
    if missing:
        raise ValueError(f"not in the run's places: {', '.join(missing)}")
    found = {ref: held for name in names for ref, held in _matching(name, places).items()}
    asked, kinds = [], Counter()
    for ref, held in found.items():
        ranked = as_ranked(held, ref)
        assert ranked is not None
        ranked = ranked.model_copy(
            update={"tags": {k: v for k, v in ranked.tags.items() if k != "website"}}
        )
        kind = ", ".join(dict.fromkeys(t for p in held for t in kind_tags(p))) or held[0].category
        kinds[kind] += 1
        reference = references(ranked, lang, geosearch=True)
        how = "nothing to ask"
        if reference:
            way, url = reference[0]
            how = "wikidata" if url.startswith("wikidata:") else way
        label = f"{ref} {ranked.name or '(no name)'} [{kind}]"
        path = out / f"wikipedia-{lang}-{ref.replace('/', '-')}.json"
        asked.append(Asked(label, how, path, place=ranked))
    return asked, kinds


def overpass_query(names: Sequence[str], places: Sequence[Place]) -> str:
    """One request for every id and name: a name matched whole, in the box around ``places``."""
    ids: dict[str, list[str]] = {}
    statements = []
    for name in names:
        if match := REF.match(name):
            ids.setdefault(match[1], []).append(match[2])
        elif not places:
            raise ValueError(f"{name!r} is a name, which needs --run for the area to look in")
        else:
            lats, lons = [p.lat for p in places], [p.lon for p in places]
            box = f"{min(lats):.4f},{min(lons):.4f},{max(lats):.4f},{max(lons):.4f}"
            # JSON's escapes for a quote and a backslash are Overpass QL's too.
            statements.append(f'  nwr["name"={json.dumps(name, ensure_ascii=False)}]({box});')
    statements += [f"  {kind}(id:{','.join(found)});" for kind, found in ids.items()]
    body = "\n".join(statements)
    return f"[out:json][timeout:{DEFAULT_QUERY_TIMEOUT_S}];\n(\n{body}\n);\nout center tags;"


def overpass_plan(names: Sequence[str], places: Sequence[Place], out: Path) -> list[Asked]:
    asked = []
    for start in range(0, len(names), PER_QUERY):
        part = names[start : start + PER_QUERY]
        query = overpass_query(part, places)
        digest = hashlib.sha256(query.encode("utf-8")).hexdigest()[:12]
        asked.append(
            Asked(f"{len(part)} places", "overpass", out / f"overpass-{digest}.json", query)
        )
    return asked


def ask_wikipedia(asked: Asked, lang: str, asker: Asker) -> dict[str, Any] | None:
    """One place's answer as it is kept; None where the service gave none."""
    place = asked.place
    assert place is not None
    done = prefetch_all(
        [place], lang=lang, transport=asker.transport, pace=asker.pace, geosearch={place.ref}
    )
    if asker.unanswered is not None:
        return None
    page = done.fetched[0] if done.fetched else None
    return {
        "place": asked.label,
        "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "title": page.title if page else None,
        "url": page.url if page else None,
        "found_by": page.found_by if page else None,
        "summary": page.extract if page else None,
        "error": page.error if page else None,
        "searched": [a.model_dump(mode="json") for g in done.geosearches for a in g.articles],
    }


def ask_overpass(asked: Asked, asker: Asker) -> dict[str, Any]:
    assert asked.query is not None
    parsed = asker.overpass(DEFAULT_ENDPOINT, asked.query)
    return {
        "place": asked.label,
        "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "query": asked.query,
        "elements": parsed["elements"],
    }


def shown(answer: dict[str, Any]) -> str:
    """An answer as the lines a reader reads."""
    when = answer["retrieved_at"][:10]
    if "elements" in answer:
        lines = [f"{answer['place']}: {len(answer['elements'])} found ({when})"]
        for element in answer["elements"]:
            at = element.get("center") or element
            tags = "; ".join(f"{k}={v}" for k, v in (element.get("tags") or {}).items())
            lines.append(
                f"  {element['type']}/{element['id']} {at.get('lat')},{at.get('lon')} {tags}"
            )
        return "\n".join(lines)
    if answer["summary"] or answer["title"]:
        said = f"{answer['title']}: {answer['summary'] or 'no text'} <{answer['url']}>"
    elif answer["error"]:
        said = f"no article ({answer['error']})"
    else:
        near = ", ".join(a["title"] for a in answer["searched"])
        said = f"no article matched; near it: {near}" if near else "no article near it"
    return f"{answer['place']} ({when})\n  {said}"


def main(argv: list[str], asker: Asker | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("place", nargs="*", help="An OpenStreetMap id (node/123) or a name.")
    parser.add_argument("--service", choices=("wikipedia", "overpass"), required=True)
    parser.add_argument("--run", type=Path, help="The run whose places are meant.")
    parser.add_argument("--file", type=Path, help="Places, one a line.")
    parser.add_argument("--lang", help="The Wikipedia to read (default: the run's most used).")
    parser.add_argument("--send", action="store_true", help="Send the requests.")
    parser.add_argument("--out", type=Path, default=OUT, help="Where answers are kept.")
    args = parser.parse_args(argv)
    lang, kinds = "", Counter()
    try:
        names = places_asked(args.place, args.file)
        places = run_places(args.run) if args.run else []
        if args.service == "overpass":
            plan = overpass_plan(names, places, args.out)
        elif args.run is None:
            raise ValueError("Wikipedia is asked about a run's places: give --run")
        else:
            lang = args.lang or article_language(places)
            plan, kinds = wikipedia_plan(names, places, lang, args.out)
    except (OSError, ValueError) as error:
        print(f"look_up: {error}", file=sys.stderr)
        return 1

    left = [a for a in plan if not a.path.exists() and a.kind != "nothing to ask"]
    ways = Counter(a.kind for a in left)
    more = ways["wikidata"] + ways["geosearch"]
    print(
        f"{args.service}: {len(left)} requests to send"
        + (f" ({', '.join(f'{n} {way}' for way, n in ways.items())})" if left else "")
        + (f", and up to {more} more for the articles they name" if more else "")
        + (f"; {len(names)} places" if args.service == "overpass" else "")
        + (contact_note() if left else "")
    )
    if kinds:
        print("by kind of place: " + ", ".join(f"{n} {kind}" for kind, n in kinds.most_common()))
    if not args.send:
        for a in plan:
            state = "held" if a.path.exists() else a.kind
            print(f"- {a.label}: {state}" + (f"\n{a.query}" if a.query else ""))
        if left:
            print("Nothing sent. --send sends them.")
        return 0

    asker = asker or Asker()
    args.out.mkdir(parents=True, exist_ok=True)
    for a in left:
        try:
            answer = ask_overpass(a, asker) if a.query else ask_wikipedia(a, lang, asker)
        except (Stopped, OverpassError) as stop:
            print(f"look_up: stopped: {stop}", file=sys.stderr)
            break
        if answer is None:
            print(f"look_up: {a.label}: {asker.unanswered}", file=sys.stderr)
            continue
        a.path.write_text(json.dumps(answer, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for a in plan:
        if a.path.exists():
            print(shown(json.loads(a.path.read_text(encoding="utf-8"))))
        elif a.kind == "nothing to ask":
            print(f"{a.label}\n  no article tag and no name to search by")
    unanswered = sum(not a.path.exists() for a in left)
    if unanswered:
        print(f"look_up: {unanswered} left; the same command asks for them", file=sys.stderr)
    return 2 if unanswered else 0
