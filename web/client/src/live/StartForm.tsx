import { type FormEvent, useEffect, useRef, useState } from "react";
import { getTracks, keepTrack, startSession, type Track } from "../api/client";
import { sessionAddress } from "../library/address";

/** The request as a rider types it in a terminal: the skill, the track, the words. */
export function opening(track: string, words: string): string {
  const path = /\s/.test(track) ? `@"${track}"` : `@${track}`;
  return `/plan-trip ${path} ${words.trim()}`.trim();
}

const Group = ({ label, tracks }: { label: string; tracks: Track[] }) =>
  tracks.length > 0 && (
    <optgroup label={label}>
      {tracks.map((track) => (
        <option key={track.path} value={track.path}>
          {track.name}
        </option>
      ))}
    </optgroup>
  );

/** A trip begins: a track, kept already or from the computer, and what the rider wants. */
export function StartForm() {
  const [tracks, setTracks] = useState<Track[]>([]);
  const file = useRef<HTMLInputElement>(null);
  const [picked, setPicked] = useState("");
  const [words, setWords] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  useEffect(() => {
    getTracks().then(setTracks, (reason: Error) =>
      setProblem(`The tracks did not load: ${reason.message}`),
    );
  }, []);

  const keep = async (file: File) => {
    setBusy("Reading the track…");
    setProblem(null);
    try {
      const kept = await keepTrack(file);
      setTracks(await getTracks());
      setPicked(kept.path);
    } catch (reason) {
      setProblem(`The track was not taken: ${(reason as Error).message}`);
    }
    setBusy(null);
  };
  const start = async (event: FormEvent) => {
    event.preventDefault();
    if (!picked || busy) return;
    setBusy("Starting the planner…");
    setProblem(null);
    try {
      const { session } = await startSession(opening(picked, words));
      location.hash = sessionAddress(session);
    } catch (reason) {
      setProblem(`The planner did not start: ${(reason as Error).message}`);
      setBusy(null);
    }
  };

  return (
    <form id="start" onSubmit={(event) => void start(event)}>
      <h1>Plan a new trip</h1>
      <div className="track">
        <label>
          Track
          <select
            value={picked}
            disabled={!!busy}
            onChange={(event) => setPicked(event.target.value)}
          >
            <option value="">Choose a track</option>
            <Group label="Your tracks" tracks={tracks.filter((track) => !track.example)} />
            <Group label="Examples" tracks={tracks.filter((track) => track.example)} />
          </select>
        </label>
        <button type="button" disabled={!!busy} onClick={() => file.current?.click()}>
          Add a GPX file…
        </button>
        {/* Behind the button: the browser's own field reads as a second thing to fill in. */}
        <input
          ref={file}
          type="file"
          accept=".gpx"
          hidden
          aria-label="GPX file"
          onChange={(event) => {
            const chosen = event.target.files?.[0];
            event.target.value = ""; // the same file can be picked again, mended
            if (chosen) void keep(chosen);
          }}
        />
      </div>
      <label>
        Your trip, in your own words
        <textarea
          rows={6}
          value={words}
          readOnly={!!busy}
          placeholder="Three days from Saturday 5 June, start at 9:00, about 70 km a day. I like castles."
          onChange={(event) => setWords(event.target.value)}
        />
      </label>
      {problem && (
        <p className="problem" role="alert">
          {problem}
        </p>
      )}
      <div className="choices">
        <button type="submit" className="main" disabled={!picked || !!busy}>
          Start planning
        </button>
        <span className="quiet">{busy}</span>
      </div>
    </form>
  );
}
