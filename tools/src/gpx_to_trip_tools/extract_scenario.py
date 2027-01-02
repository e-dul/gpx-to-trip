"""A recorded run as an L1 scenario: its commands, each step's input, and stand-ins.

    uv run python scripts/testing/extract_scenario.py runs/RUN --out tests/fixtures/scenarios/ID
        --recordings tests/fixtures/recordings/ROUTE [--id ID]

Testing § 6 made a script. Reads a run's event log up to its first
`run_closed` (D-47) and writes, into OUT:

- `script.json`: one step per call, its argv with placeholders (`{repo}`,
  `{runs}`, `{run}`, `{inputs}`) and the status the run recorded; the calls
  left out, each with why. A call refused for its `--field` alone, its
  documents written, is marked `projection_refused`: the script drops
  `--field`, so its replay is not refused. Notes, reads (`query-*`) and the close are left out:
  they change nothing a later step reads.
- `inputs/`: each step's file inputs. A file the call read is used as it is
  where it was not written after the call; otherwise it is rebuilt from the
  document the call wrote: a request amendment from the difference between two
  request versions, readings from the stop candidates, the asked splits from
  the stage proposal (a night named by a place given by its area), a selection, an
  adjustment, a plan draft and its judgements from the plan version, a
  report's prose from the version `save-report` stored, a rider's answer
  (`apply-change`) from all the documents its steps wrote. A worker's
  result is its inbox file, never edited (D-96). A call whose input was neither
  kept nor rebuildable -- a refused attempt -- is left out.
- `recordings/`: the prefetch's answers as authored stand-ins (D-100): a page's
  title and no text, a Wikipedia summary's title, a Wikidata entity's sitelink,
  and each failure as it failed. No third party's page is kept, and every
  input has its email addresses and phone numbers replaced (`scrubbed`).
- `scenario.json` (testing § 8), naming the run, the package and the
  recordings it reads.

The fixture holds the rider's words (requests, readings, drafts) and what
research found: the owner approves it before its first commit (testing § 8).
Exit codes: 0 written; 1 nothing written, the reason on stderr.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from gpx_to_trip.cli import app
from gpx_to_trip.models.ranking import CandidateRanking
from gpx_to_trip.prefetch.fetch import ranking_lang, references, summary_url
from gpx_to_trip.prefetch.geosearch import geosearch_reach, linkless
from gpx_to_trip.recorded import recording, recording_name
from gpx_to_trip.runs import open_run

LEFT_OUT = {"append-note", "close-run", "schema"}
SELECTION_KEYS = ("variant_id", "reason", "alternatives", "over_limit_accepted")
ADJUSTMENT_KEYS = ("adjustments",)
# A research plan as the caller drafts it: the caps, quotas, ranks and
# positions are filled by save-research-plan.
RESEARCH_PLAN_KEYS = ("day", "from_km", "to_km", "topics", "notes")
RESEARCH_TOPIC_KEYS = ("name", "worker", "depth", "claims", "candidates")
RESEARCH_CANDIDATE_KEYS = ("osm_type", "osm_id", "note", "selected_by")
PLAN_DRAFT_KEYS = (
    "title",
    "assumptions",
    "open_questions",
    "verification_tasks",
    "route_summary_path",
    "unresolved_stops",
)
JUDGEMENT_KEYS = (
    "date",
    "assumptions",
    "uncertainties",
    "overnight",
    "boundary_reason",
    "provisional",
)
RECORD_MAPS = ("stated", "assumed", "derived")
HTTP_STATUS = re.compile(r"HTTP Error (\d{3}):? ?(.*)$")
# Contact details a fixture does not keep (testing § 8), whoever they belong to.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"\+\d{2}[\d \-]{7,}\d|\b\d{3}[ -]\d{3}[ -]\d{3}\b")


def scrubbed(value: Any) -> Any:
    """``value`` with every email address and phone number replaced by a placeholder."""
    if isinstance(value, dict):
        return {k: scrubbed(v) for k, v in value.items()}
    if isinstance(value, list):
        return [scrubbed(v) for v in value]
    if isinstance(value, str):
        return PHONE.sub("<phone>", EMAIL.sub("<email>", value))
    return value


# A document a call wrote is written within its duration; the log's clock and
# the manifest's are the same machine's.
SLACK = timedelta(milliseconds=50)


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value)


class Recorded:
    """The run read once: its rows, its calls up to the close, and its files."""

    def __init__(self, path: Path):
        self.path = path
        self.manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        self.rows = open_run(path).documents()
        self.calls: list[dict] = []
        for line in (path / "events.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            event = json.loads(line)
            if event.get("kind") == "run_closed":
                break
            if event.get("kind") == "tool_call":
                self.calls.append(event)

    def json(self, relative: str) -> Any:
        return json.loads((self.path / relative).read_text(encoding="utf-8"))

    def written(self, call: dict) -> list[dict]:
        """The rows the call wrote, by the time each was written."""
        end = _instant(call["ts"])
        start = end - timedelta(milliseconds=call.get("duration_ms") or 0)
        return [r for r in self.rows if start - SLACK <= _instant(r["written_at"]) <= end + SLACK]

    def wrote(self, call: dict, kind: str) -> dict | None:
        """The row the call wrote, or the one it found current and left (D-44).

        A call whose document equals the current version writes nothing and
        says so with ``revision_unchanged``; its input then made that version,
        so the version stands in for what it would have written.
        """
        row = next((r for r in self.written(call) if r["kind"] == kind), None)
        if row is not None or "revision_unchanged" not in (call.get("issue_codes") or []):
            return row
        start = _instant(call["ts"]) - timedelta(milliseconds=call.get("duration_ms") or 0)
        before = [
            r for r in self.rows if r["kind"] == kind and _instant(r["written_at"]) < start + SLACK
        ]
        return max(before, key=lambda r: r["number"]) if before else None

    def previous(self, row: dict) -> dict | None:
        """The version before ``row`` of the same kind."""
        older = [r for r in self.rows if r["kind"] == row["kind"] and r["number"] < row["number"]]
        return max(older, key=lambda r: r["number"]) if older else None

    def as_read(self, relative: str, call: dict) -> bool:
        """Whether the file is as the call read it: not written after the call ended."""
        path = self.path / relative
        if not path.is_file():
            return False
        modified = datetime.fromtimestamp(path.stat().st_mtime).astimezone()
        return modified <= _instant(call["ts"]) + SLACK


def _keep(document: dict, keys: tuple[str, ...]) -> dict:
    return {key: document[key] for key in keys if key in document and document[key] is not None}


def _at(request: dict, path: str) -> Any:
    """The value at an account's dotted path, None where the request has none."""
    value: Any = request
    for key in path.split("."):
        value = value.get(key) if isinstance(value, dict) else None
    return value


def amendment(old: dict, new: dict) -> dict:
    """What ``save-request --amend`` takes to turn ``old`` into ``new``: the fields that changed."""
    out: dict[str, Any] = {
        "request": {k: v for k, v in new["request"].items() if old["request"].get(k) != v}
    }
    for name in RECORD_MAPS:
        # The same words can account for a new value: a second figure of the planner's own.
        changed = {
            k: v
            for k, v in (new.get(name) or {}).items()
            if (old.get(name) or {}).get(k) != v or _at(old["request"], k) != _at(new["request"], k)
        }
        if changed:
            out[name] = changed
    quotes = {}
    for field, lines in (new.get("quotes") or {}).items():
        before = (old.get("quotes") or {}).get(field) or {}
        changed = {line: q for line, q in lines.items() if before.get(line) != q}
        if changed:
            quotes[field] = changed
    if quotes:
        out["quotes"] = quotes
    for name in ("released", "replaces"):
        if new.get(name):
            out[name] = new[name]
    if new.get("open_questions") != old.get("open_questions"):
        out["open_questions"] = new.get("open_questions") or []
    if new.get("source"):
        out["source"] = new["source"]
    return out


def _rebuilt(run: Recorded, call: dict, dest: str, index: int) -> dict | None:
    """A call's file input rebuilt from what the call wrote, or None where it cannot be."""
    command = call["command"]
    if command == "apply-change":
        return _rebuilt_change(run, call)
    if command == "save-request":
        row = run.wrote(call, "request-record")
        if row is None:
            return None
        record = run.json(row["path"])
        if not call["args"].get("amend"):
            return record
        older = run.previous(row)
        return None if older is None else amendment(run.json(older["path"]), record)
    if command == "resolve-stops":
        row = run.wrote(call, "stop-candidates")
        if row is None:
            return None
        # A draft names its line by id; the stored reading holds the line itself.
        readings = [
            {
                "candidate_id": c["candidate_id"],
                **{
                    k: v
                    for k, v in c["reading"].items()
                    if k not in ("field", "line") and v not in (None, [])
                },
            }
            for c in run.json(row["path"])["candidates"]
        ]
        return {"readings": readings}
    if command in ("select-variant", "adjust-variant"):
        kind, keys = (
            ("selection", SELECTION_KEYS)
            if command == "select-variant"
            else ("adjustment", ADJUSTMENT_KEYS)
        )
        row = run.wrote(call, kind)
        return None if row is None else _keep(run.json(row["path"]), keys)
    if command == "save-research-plan":
        row = run.wrote(call, "research-plan")
        if row is None:
            return None
        plan = _keep(run.json(row["path"]), RESEARCH_PLAN_KEYS)
        plan["topics"] = [
            {
                **_keep(topic, RESEARCH_TOPIC_KEYS),
                "candidates": [
                    _keep(c, RESEARCH_CANDIDATE_KEYS) for c in topic.get("candidates") or []
                ],
            }
            for topic in plan.get("topics") or []
        ]
        return plan
    if command == "propose-stages" and dest == "splits":
        # The asked splits as the proposal resolved them: each night the
        # rider named by its area, a place included (resolved once, D-103),
        # the rule's nights left out as the request left them.
        row = run.wrote(call, "stages")
        if row is None:
            return None
        return {
            "splits": [
                {
                    "day_count": split["day_count"],
                    "nights": [
                        {"night": number, "area_id": area}
                        for number, (area, source) in enumerate(
                            zip(split["nights"], split["night_sources"], strict=True), start=1
                        )
                        if source == "asked"
                    ],
                }
                for split in run.json(row["path"]).get("asked_splits") or []
            ]
        }
    if command == "save-plan":
        row = run.wrote(call, "plan")
        if row is None:
            return None
        plan = run.json(row["path"])
        if dest == "plan":
            return _keep(plan, PLAN_DRAFT_KEYS)
        return _keep(plan["days"][index], JUDGEMENT_KEYS)
    if command == "save-report" and dest == "prose":
        # The prose as save-report stored it: the input, checked and kept whole.
        row = run.wrote(call, "report-prose")
        return None if row is None else run.json(row["path"])
    return None


def _rebuilt_change(run: Recorded, call: dict) -> dict | None:
    """An ``apply-change`` draft rebuilt from the documents its steps wrote (D-122).

    A step that found its document current wrote none, and its part is left
    out: replayed, it changes nothing either. None for a refused call.
    """
    if call.get("status") == "error" and not call.get("steps"):
        return None
    wrote: dict[str, list[dict]] = {}
    for row in run.written(call):
        wrote.setdefault(row["kind"], []).append(row)
    draft: dict[str, Any] = {}
    for row in wrote.get("request-record", []):
        older = run.previous(row)
        if older is None:
            return None
        draft["amendment"] = amendment(run.json(older["path"]), run.json(row["path"]))
    for row in wrote.get("stop-candidates", []):
        lines = {c["candidate_id"]: c["reading"] for c in run.json(row["path"])["candidates"]}
        parameters = row.get("parameters") or {}
        if "readings" in parameters:
            draft["readings"] = [
                {k: v for k, v in reading.items() if v not in (None, [])}
                for reading in lines.values()
            ]
            continue
        line = lines[parameters["candidate_id"]]
        chosen = {k: parameters.get(k) for k in ("place", "position", "category")}
        draft.setdefault("settled", []).append(
            {
                "field": line["field"],
                "line": line["line"],
                **{k: v for k, v in chosen.items() if v is not None},
            }
        )
    for row in wrote.get("selection", []):
        source = str((row.get("parameters") or {}).get("selection"))
        # A choice the call repeated names the selection it repeats, no draft of the agent's.
        if source not in {r["path"] for r in run.rows}:
            draft["selection"] = _keep(run.json(row["path"]), SELECTION_KEYS)
    days = [run.json(row["path"])["day"] for row in wrote.get("ranking", [])]
    if days:
        draft["rank_days"] = days
    return draft


def _file_arguments(parser: argparse.ArgumentParser, command: str) -> set[str]:
    """The arguments of a command that name a file it reads."""
    return {
        "save-request": {"record"},
        "apply-change": {"change"},
        "resolve-stops": {"readings"},
        "save-stop-candidates": {"candidates"},
        "select-variant": {"selection"},
        "adjust-variant": {"adjustment"},
        "save-research-plan": {"plan"},
        "save-worker-result": {"result"},
        "save-plan": {"plan", "judgement"},
        "fit-stops": {"draft"},
        "propose-stages": {"splits"},
        "save-report": {"prose"},
    }.get(command, set())


def _subparsers() -> dict[str, argparse.ArgumentParser]:
    parser = app._build_parser()
    action = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    return action.choices


class Extraction:
    def __init__(self, run: Recorded, out: Path):
        self.run = run
        self.out = out
        self.inputs = out / "inputs"
        self.subparsers = _subparsers()
        self.prefix = f"runs/{run.path.name}/"
        # The relative paths the run's calls named: one named whole from
        # another checkout's root (a trial worktree) is written as the relative
        # one it ends in, as a replay starts from the repository.
        self.relative = sorted(
            {
                str(item)
                for call in run.calls
                for value in (call.get("args") or {}).values()
                for item in (value if isinstance(value, list) else [value])
                if isinstance(item, str) and "/" in item and not item.startswith("/")
            },
            key=len,
            reverse=True,
        )
        # Per call seq, the recordings it reads with answers of its own.
        self.faults: dict[int, dict[str, list[dict]]] = {}

    def _input(self, number: int, name: str, document: Any) -> str:
        self.inputs.mkdir(parents=True, exist_ok=True)
        target = self.inputs / f"{number:03d}-{name}"
        target.write_text(
            json.dumps(scrubbed(document), ensure_ascii=False, indent=1) + "\n", "utf-8"
        )
        return f"inputs/{target.name}"

    def _file(self, call: dict, number: int, dest: str, value: str, index: int, step: dict) -> str:
        """The placeholder argv value for a file input, its content placed for the runner."""
        inside = value.startswith(self.prefix)
        relative = value[len(self.prefix) :] if inside else None
        if call["command"] == "save-worker-result" and relative is not None:
            # A worker's own result, never edited (D-96): kept as it is. One
            # that is not JSON, or a repair written again after the call, was
            # a refused attempt the next one mended: left out, as any is.
            if not self.run.as_read(relative, call):
                raise LookupError("its result was written again after the call, a refused attempt")
            try:
                content = self.run.json(relative)
            except json.JSONDecodeError as exc:
                raise LookupError(f"its result is not JSON ({exc.msg}), a refused attempt") from exc
        elif relative is not None and self.run.as_read(relative, call):
            content = self.run.json(relative)
        else:
            content = _rebuilt(self.run, call, dest, index)
            if content is None:
                raise LookupError(f"its {dest} was not kept and cannot be rebuilt")
        source = self._input(number, Path(value).name, content)
        if relative is not None:
            step.setdefault("place", {})[relative] = source
            return "{run}/" + relative
        return "{scenario}/" + source

    def _relative(self, path: str) -> str:
        """``path`` as the relative path another call named it by, else as it is."""
        return next((rel for rel in self.relative if path.endswith("/" + rel)), path)

    def step(self, number: int, call: dict) -> dict:
        command = call["command"]
        args = dict(call.get("args") or {})
        parser = self.subparsers[command]
        files = _file_arguments(parser, command)
        step: dict[str, Any] = {"seq": call["seq"], "command": command, "status": call["status"]}
        codes = call.get("issue_codes") or []
        if call["status"] == "error" and "field_unknown" in codes and self.run.written(call):
            # Refused for its --field alone, after the call wrote its documents:
            # the script drops --field, so the replay's step is not refused.
            step["projection_refused"] = True
        positional: list[str] = []
        options: list[str] = []
        for action in parser._actions:
            dest = action.dest
            if dest in ("help", "field"):
                continue
            if dest == "run" and command != "new-run":
                (options if action.option_strings else positional).extend(
                    ["--run", "{run}"] if action.option_strings else ["{run}"]
                )
                continue
            if command == "new-run" and dest == "runs_dir":
                options += ["--runs-dir", "{runs}"]
                continue
            value = args.get(dest)
            if value is None:
                continue
            values = value if isinstance(value, list) else [value]
            rendered = []
            for index, item in enumerate(values):
                if dest in files:
                    rendered.append(self._file(call, number, dest, str(item), index, step))
                elif isinstance(item, str) and item.startswith(self.prefix):
                    rendered.append("{run}/" + item[len(self.prefix) :])
                elif isinstance(item, str) and item.startswith("/"):
                    rendered.append(self._relative(item))
                else:
                    rendered.append(item if isinstance(item, str) else json.dumps(item))
            if action.option_strings:
                flag = action.option_strings[-1]
                if action.nargs == 0:
                    if value != action.default:
                        negative = [o for o in action.option_strings if o.startswith("--no-")]
                        options.append(negative[0] if value is False and negative else flag)
                elif value != action.default or action.required:
                    for item in rendered:
                        options += [flag, item]
            else:
                positional += rendered
        step["argv"] = [command, *positional, *options]
        return step

    def stand_ins(self) -> int:
        """The prefetch's answers as authored stand-ins, keyed as each call requested them.

        A recording serves its attempts afresh to each call, so a URL two
        calls asked with different answers -- a geosearch refused as busy by
        one prefetch and answered in the next -- keeps the last call's
        attempts, and each earlier call gets its own as a step's ``faults``
        (``self.faults``, by the call's seq).
        """
        made: dict[str, dict] = {}
        history: dict[str, list[tuple[dict, dict]]] = {}
        for row in self.run.rows:
            if row["kind"] != "prefetch":
                continue
            made = _Tracked(made, history, row)
            document = self.run.json(row["path"])
            searches = {g["candidate_ref"]: g for g in document.get("geosearches", [])}
            requests: list[tuple[str, str]] = []
            seen: set[tuple[str, str]] = set()
            if document.get("limit") is None:
                # A record of D-80's planned order: its own entries name every
                # request, a carried page none.
                for record in document.get("geosearches", []):
                    stand_in = _geosearch_stand_in(record)
                    if stand_in and not record.get("carried_from"):
                        made[record["url"]] = recording(
                            "prefetch",
                            record["url"],
                            stand_in,
                            recorded_at=stand_in[-1]["fetched_at"],
                            note=f"An authored stand-in for {self.run.path.name} {row['path']}.",
                        )
                for entry in document["fetched"]:
                    key = (entry.get("found_by", "tag"), entry.get("requested") or entry["url"])
                    if entry.get("carried_from") or key in seen or entry["url"] in made:
                        continue
                    seen.add(key)
                    requests.append((entry["kind"], key[1]))
                picked = []
            else:
                ranking = CandidateRanking.model_validate(self.run.json(document["ranking"]))
                lang = ranking_lang(ranking)
                picked, geosearch = _chosen_by_limit(ranking, lang, document["limit"])
            for place in picked:
                for kind, url in references(place, lang, geosearch=place.ref in geosearch):
                    found_by = "tag"
                    if kind == "geosearch":
                        record = searches.get(place.ref)
                        if record is None:
                            raise ValueError(f"{row['path']}: no geosearch of {place.ref}")
                        made[url] = recording(
                            "prefetch",
                            url,
                            _geosearch_stand_in(record),
                            recorded_at=record["attempts"][-1]["at"],
                            note=f"An authored stand-in for {self.run.path.name} {row['path']}.",
                        )
                        if not record.get("title"):
                            continue
                        kind, url, found_by = (
                            "wikipedia",
                            summary_url(lang, record["title"]),
                            "geosearch",
                        )
                    if (found_by, url) not in seen:
                        seen.add((found_by, url))
                        requests.append((kind, url))
            fetches: list[dict] = []
            for entry in document["fetched"]:
                if entry.get("carried_from"):
                    continue
                if entry["url"] in made:
                    # A geosearch refused after its retry: its stand-in is above.
                    continue
                if not fetches or fetches[-1]["source_id_or_url"] != (
                    entry["source_id"] or entry["url"]
                ):
                    fetches.append(
                        {**entry, "source_id_or_url": entry["source_id"] or entry["url"]}
                    )
            if len(fetches) != len(requests):
                raise ValueError(
                    f"{row['path']}: {len(fetches)} fetches recorded, {len(requests)} references "
                    "in its ranking"
                )
            fetched_at = {s["id"]: s.get("retrieved_at") for s in document["sources"]}
            for (kind, url), fetch in zip(requests, fetches, strict=True):
                when = fetched_at.get(fetch["source_id"]) or document["created_at"]
                for key, attempt in _stand_in(kind, url, fetch, when):
                    made[key] = recording(
                        "prefetch",
                        key,
                        [attempt],
                        recorded_at=when,
                        note=f"An authored stand-in for {self.run.path.name} {row['path']}.",
                    )
        made = dict(made)
        for key, served in history.items():
            last = served[-1][1]["attempts"]
            for row, item in served[:-1]:
                if item["attempts"] == last:
                    continue
                call = next(
                    (
                        c
                        for c in self.run.calls
                        if c["command"] == "prefetch-references"
                        and any(r["path"] == row["path"] for r in self.run.written(c))
                    ),
                    None,
                )
                if call is None:
                    raise ValueError(f"{row['path']}: no prefetch-references call wrote it")
                self.faults.setdefault(call["seq"], {})[recording_name("prefetch", key)] = item[
                    "attempts"
                ]
        directory = self.out / "recordings"
        directory.mkdir(parents=True, exist_ok=True)
        for key, item in made.items():
            path = directory / recording_name("prefetch", key)
            path.write_text(json.dumps(item, ensure_ascii=False, indent=1) + "\n", "utf-8")
        return len(made)


class _Tracked(dict):
    """``made`` while one prefetch row is read: each recording set is kept in ``history``.

    The last row to set a key wins ``made``, as before; ``history`` keeps every
    row's own attempts for that key, one per row, so an earlier call's answers
    become its faults.
    """

    def __init__(self, made: dict, history: dict, row: dict):
        super().__init__(made)
        self._history = history
        self._row = row

    def __setitem__(self, key: str, value: dict) -> None:
        super().__setitem__(key, value)
        served = self._history.setdefault(key, [])
        if served and served[-1][0] is self._row:
            served[-1] = (self._row, value)
        else:
            served.append((self._row, value))


def _chosen_by_limit(ranking: CandidateRanking, lang: str, limit: int) -> tuple[list, set[str]]:
    """What a prefetch before D-80's per-topic scope fetched for, and geosearched.

    The first ``limit`` ranked places with a reference, both topics merged by
    rank, and the named linkless sights in the sights' first ranks: the order
    an old record's fetches follow.
    """
    seen: set[str] = set()
    ordered = []
    for _, _, place in sorted(
        (p.rank or 0, index, p)
        for index, topic in enumerate(ranking.topics)
        for p in topic.ranked()
    ):
        if place.ref not in seen:
            seen.add(place.ref)
            ordered.append(place)
    tagged = [p for p in ordered if references(p, lang)][:limit]
    geosearch = {
        p.ref
        for topic in ranking.topics
        if topic.funnel == "places_to_see"
        for p in topic.ranked()[: geosearch_reach(topic.quota)]
        if p.name and linkless(p)
    }
    return [p for p in ordered if p in tagged or p.ref in geosearch], geosearch


def _geosearch_stand_in(record: dict) -> list[dict]:
    """A geosearch's attempts as the search service answered them, from its record.

    One the local cache answered has its answer stand in as the last.
    """
    attempts = []
    cached = [{"at": record["cached_at"]}] if record.get("cached_at") else []
    for attempt in [*(record.get("attempts") or []), *cached]:
        if attempt.get("error_code"):
            # The record holds the error as the search raised it; the service's
            # own info is what follows the exception's name.
            info = (attempt.get("error") or "").removeprefix("LookupError: ")
            body = {"error": {"code": attempt["error_code"], "info": info}}
            answer = {"status": 200, "content_type": "application/json", "body": json.dumps(body)}
        elif attempt.get("status") and attempt["status"] >= 400:
            answer = {"status": attempt["status"]}
        elif attempt.get("error"):
            answer = {"error": attempt["error"]}
        else:
            hits = [{"title": a["title"], "dist": a["dist_m"]} for a in record.get("articles", [])]
            body = {"batchcomplete": "", "query": {"geosearch": hits}}
            answer = {
                "status": 200,
                "content_type": "application/json",
                "body": json.dumps(body, ensure_ascii=False),
            }
        attempts.append({**answer, "fetched_at": attempt["at"]})
    return attempts


def _stand_in(kind: str, url: str, fetch: dict, when: str) -> list[tuple[str, dict]]:
    """The requests one fetch made, each with an authored answer of the same outcome."""
    out: list[tuple[str, dict]] = []
    if url.startswith("wikidata:"):
        _, lang, entity_url = url.split(":", 2)
        error = fetch.get("error") or ""
        if "no " in error and "Wikipedia article" in error:
            entity = {"entities": {"Q0": {"sitelinks": {}}}}
        else:
            title = urllib.parse.unquote(fetch["url"].rsplit("/", 1)[-1]).replace("_", " ")
            entity = {"entities": {"Q0": {"sitelinks": {f"{lang}wiki": {"title": title}}}}}
        out.append(
            (
                entity_url,
                {
                    "status": 200,
                    "content_type": "application/json",
                    "body": json.dumps(entity, ensure_ascii=False),
                    "fetched_at": when,
                },
            )
        )
        if not entity["entities"]["Q0"]["sitelinks"]:
            return out
        url = fetch["url"]
    if not fetch["ok"]:
        status = HTTP_STATUS.search(fetch.get("error") or "")
        failed = (
            {"status": int(status[1]), "reason": status[2]}
            if status
            else {"error": fetch.get("error") or "lost"}
        )
        out.append((url, failed))
        return out
    title = fetch.get("title") or ""
    if kind == "wikipedia":
        body = json.dumps(
            {"title": title, "extract": "An authored stand-in: the summary is not kept."},
            ensure_ascii=False,
        )
        out.append(
            (
                url,
                {
                    "status": 200,
                    "content_type": "application/json",
                    "body": body,
                    "fetched_at": when,
                },
            )
        )
    else:
        body = (
            f"<html><head><title>{title}</title></head><body><p>An authored stand-in: "
            "the page is not kept.</p></body></html>"
        )
        out.append(
            (url, {"status": 200, "content_type": "text/html", "body": body, "fetched_at": when})
        )
    return out


def extract(run_path: Path, out: Path, recordings: str, scenario_id: str) -> dict:
    run = Recorded(run_path)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    extraction = Extraction(run, out)
    steps, left_out = [], []
    for number, call in enumerate(run.calls, start=1):
        command = call["command"]
        if command in LEFT_OUT or command.startswith("query-"):
            continue
        try:
            steps.append(extraction.step(number, call))
        except LookupError as reason:
            left_out.append(
                {
                    "seq": call["seq"],
                    "command": command,
                    "status": call["status"],
                    "why": str(reason),
                }
            )
    stand_ins = extraction.stand_ins()
    for step in steps:
        if step["seq"] in extraction.faults:
            step["faults"] = extraction.faults[step["seq"]]
    script = {"format": 1, "steps": steps, "left_out": left_out}
    (out / "script.json").write_text(
        json.dumps(script, ensure_ascii=False, indent=1) + "\n", "utf-8"
    )
    scenario = {
        "format": 1,
        "id": scenario_id,
        "level": "L1",
        "record": "driven",
        "description": f"The commands of {run.path.name}, replayed offline.",
        "track": run.manifest["inputs"]["track"],
        "source": {"run_id": run.manifest["run_id"], "tool_version": run.manifest["tool_version"]},
        "state": {"cut": "run_closed", "recordings": [recordings, "{scenario}/recordings"]},
        "script": "script.json",
    }
    (out / "scenario.json").write_text(json.dumps(scenario, indent=1) + "\n", "utf-8")
    return {"steps": len(steps), "left_out": left_out, "stand_ins": stand_ins}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--recordings", required=True, help="The route's Overpass recordings.")
    parser.add_argument("--id", default=None)
    args = parser.parse_args(argv)
    try:
        made = extract(args.run, args.out, args.recordings, args.id or args.out.name)
    except (OSError, ValueError, KeyError) as error:
        print(f"extract_scenario: {error!r}", file=sys.stderr)
        return 1
    print(json.dumps(made, ensure_ascii=False, indent=1))
    return 0
