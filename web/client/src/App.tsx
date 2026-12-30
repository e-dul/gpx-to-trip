import { useCallback, useEffect, useState } from "react";
import { getRuns, type RunList } from "./api/client";
import { START, writeAddress } from "./library/address";
import { RunPicker } from "./library/RunPicker";
import { useAddress } from "./library/useAddress";
import { Live } from "./live/Live";
import { StartForm } from "./live/StartForm";
import { Playback } from "./playback/Playback";

export function App() {
  const address = useAddress();
  const [list, setList] = useState<RunList | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    getRuns().then(
      // The run opened first stays the one it was, though a newer one is made meanwhile.
      (found) => setList((before) => ({ ...found, opened: before?.opened ?? found.opened })),
      (problem: Error) => setError(problem.message),
    );
  }, []);
  useEffect(load, [load, address]); // a run may have been made or closed since

  if (!list) {
    return <p className="opening">{error ? `The runs did not load: ${error}` : "Opening…"}</p>;
  }

  const named = address.run ?? list.opened;
  const entry = address.session
    ? list.runs.find((run) => run.session === address.session)
    : list.runs.find((run) => run.name === named);
  const start = address.start || (!address.session && !named);
  const shown = start ? null : (entry?.name ?? (address.session ? null : named));
  // A closed run is played back; one in progress is followed, where its session is known.
  const session = start
    ? null
    : entry
      ? entry.in_progress
        ? entry.session
        : null
      : address.session;

  // A trip followed says itself where it stands, its close included.
  const tag = session || !shown ? "" : entry?.in_progress ? "Run in progress" : "Playback of a recorded run";
  return (
    <>
      <header>
        <strong>GPX to Trip</strong>
        <RunPicker
          runs={list.runs}
          shown={shown}
          onPick={(run) => {
            location.hash = writeAddress(run, 0); // Back returns to the run before
          }}
        />
        {!start && <a href={START}>Plan a new trip</a>}
        <span className="tag">{tag}</span>
      </header>
      {start ? (
        <StartForm />
      ) : session ? (
        <Live
          key={session}
          session={session}
          tiles={list.tiles}
          onRun={load}
          onPlayBack={(run) => {
            location.hash = writeAddress(run, 0);
            load(); // the address may be this one already
          }}
        />
      ) : (
        shown && <Playback key={shown} name={shown} address={address} tiles={list.tiles} />
      )}
    </>
  );
}
