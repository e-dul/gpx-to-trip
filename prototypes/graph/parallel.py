"""Days researched at once, each a paid call, on each engine: what a crash costs.

    uv run python parallel.py --engine loop --work work/p [--guard]

A stand-in for research: a call is paid when it starts (a line in
`ledger.txt`), takes a while, and saves its result as its last act. With
`--guard` a day first looks for its saved result. PROTOTYPE_CRASH=day:2 ends
the process when day 2 has saved and nobody has been told yet: day 1 is long
done, day 3 still running. Run the command again to go on.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DAYS = {1: 0.1, 2: 0.6, 3: 1.6}


def research(work: str, day: int, guard: bool) -> str:
    saved = Path(work) / f"day-{day}.txt"
    if guard and saved.is_file():
        return saved.read_text("utf-8")
    with (Path(work) / "ledger.txt").open("a", encoding="utf-8") as ledger:
        ledger.write(f"{day}\n")
    time.sleep(DAYS[day])
    saved.write_text(f"day {day} researched", "utf-8")
    if os.environ.get("PROTOTYPE_CRASH") == f"day:{day}":
        os._exit(9)
    return f"day {day} researched"


def loop(work: Path, guard: bool) -> list[str]:
    with ThreadPoolExecutor() as pool:
        return list(pool.map(lambda day: research(str(work), day, guard), DAYS))


def functional(work: Path, guard: bool) -> list[str]:
    import functional_runner as lg

    with lg.SqliteSaver.from_conn_string(str(work / "functional.sqlite")) as saver:

        @lg.entrypoint(checkpointer=saver)
        def days(_: dict) -> list[str]:
            started = [lg.task(research)(str(work), day, guard) for day in DAYS]
            return [one.result() for one in started]

        begun = days.get_state(lg.THREAD).created_at
        return days.invoke(None if begun else {}, lg.THREAD, durability="sync")


def dbos(work: Path, guard: bool) -> list[str]:
    from dbos import DBOS, DBOSConfig, SetWorkflowID

    @DBOS.step()
    async def one(day: int) -> str:
        return await asyncio.to_thread(research, str(work), day, guard)

    @DBOS.workflow()
    async def days() -> list[str]:
        return list(await asyncio.gather(*[one(day) for day in DAYS]))

    config: DBOSConfig = {
        "name": "days",
        "system_database_url": f"sqlite:///{work / 'dbos.sqlite'}",
        "application_version": "1",
        "log_level": "ERROR",
        "run_admin_server": False,
    }
    DBOS(config=config)
    DBOS.launch()
    try:
        if DBOS.get_workflow_status("days") is None:

            async def start() -> list[str]:
                with SetWorkflowID("days"):
                    return await days()

            return asyncio.run(start())
        return DBOS.retrieve_workflow("days").get_result()
    finally:
        DBOS.destroy()


ENGINES: dict[str, Callable[[Path, bool], list[str]]] = {
    "loop": loop,
    "functional": functional,
    "dbos": dbos,
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--engine", choices=ENGINES, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--guard", action="store_true")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    print(ENGINES[args.engine](args.work.resolve(), args.guard))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
