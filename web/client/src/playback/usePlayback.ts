import { useCallback, useEffect, useState } from "react";
import { getRun, getState, type RunInfo, type State } from "../api/client";
import { writeAddress } from "../library/address";
import { WAIT } from "./steps";

/** One run, the moment looked at, and what the server shows for it. */
export function usePlayback(name: string, asked: { step: number }) {
  const [run, setRun] = useState<RunInfo | null>(null);
  const [index, setIndex] = useState(asked.step);
  const [state, setState] = useState<State | null>(null);
  const [playing, setPlaying] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const last = (run?.moments.length ?? 1) - 1;
  const at = Math.max(0, Math.min(last, index));

  useEffect(() => {
    let wanted = true;
    getRun(name).then(
      (found) => wanted && setRun(found),
      (problem: Error) => wanted && setError(problem.message),
    );
    return () => {
      wanted = false;
    };
  }, [name]);

  useEffect(() => setIndex(asked.step), [asked]);

  useEffect(() => {
    if (!run) return;
    history.replaceState(null, "", writeAddress(name, at));
    let wanted = true; // until a later step is asked for
    getState(name, at).then(
      (found) => {
        if (!wanted) return;
        setState(found);
        setError(null);
      },
      (problem: Error) => wanted && setError(problem.message),
    );
    return () => {
      wanted = false;
    };
  }, [name, run, at]);

  // The wait starts once the moment is shown.
  useEffect(() => {
    if (!playing || !run || state?.index !== at) return;
    if (at >= last) {
      setPlaying(false);
      return;
    }
    const timer = setTimeout(() => setIndex(at + 1), WAIT[run.moments[at]!.kind]);
    return () => clearTimeout(timer);
  }, [playing, run, state, at, last]);

  const step = useCallback((to: number) => {
    setPlaying(false);
    setIndex(to);
  }, []);

  return { run, state, index: at, last, playing, setPlaying, step, error };
}
