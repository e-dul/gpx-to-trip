import type { State, Worker } from "../api/client";
import { lasted } from "../format";

/** What the search for places has found so far, after its name. */
export const foundSoFar = (state: State | null): string =>
  state?.search?.found.length ? `, found so far: ${state.search.found.join(", ")}` : "";

const researching = (workers: Worker[]): string[] =>
  workers
    .filter((w) => !w.finished)
    .map((w) => `${w.topic}${w.day ? `, day ${w.day}` : ""} (${lasted(w.seconds)})`);

/** What is out in the background by the run's own files, a line each. */
export function underWay(state: State | null): string[] {
  if (!state) return [];
  const { search, workers } = state;
  const searching = search
    ? [`Searching for places along the route (${lasted(search.seconds)})${foundSoFar(state)}`]
    : [];
  return [...searching, ...researching(workers)];
}

/** The rider's turn; with work out, the planner's next message needs no answer first. */
export const yourTurn = (out: boolean): string =>
  out ? "Your turn. The planner also goes on by itself when the background work is done" : "Your turn";
