import { useEffect, useState } from "react";
import { getRuns, type RunList } from "./api/client";
import { Playback } from "./playback/Playback";
import { writeAddress } from "./library/address";
import { RunPicker } from "./library/RunPicker";
import { useAddress } from "./library/useAddress";

export function App() {
  const address = useAddress();
  const [list, setList] = useState<RunList | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getRuns().then(setList, (problem: Error) => setError(problem.message));
  }, []);

  if (!list) {
    return <p className="opening">{error ? `The runs did not load: ${error}` : "Opening…"}</p>;
  }
  const shown = address.run ?? list.opened;
  const open = list.runs.some((run) => run.name === shown && run.in_progress);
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
        <span className="tag">{open ? "Run in progress" : "Playback of a recorded run"}</span>
      </header>
      <Playback key={shown} name={shown} address={address} tiles={list.tiles} />
    </>
  );
}
