import type { ChatItem, Live, State } from "../api/client";
import { foundSoFar, underWay, yourTurn } from "../chat/underWay";
import { lasted } from "../format";

/** Whose turn it is, and what the trip waits for. */
export function liveLine(live: Live): string {
  if (live.prompts.length) return "The planner waits for your permission";
  if (live.working) return "The planner is working";
  if (live.closed) return "The run is closed";
  if (live.elsewhere) return "Open in a terminal: go on there, or close it to go on here";
  if (live.cut) return "The planner stopped before the end of its turn";
  return yourTurn(live.background.length > 0);
}

const since = (at: string, now: number) => Math.max(0, (now - Date.parse(at)) / 1000);

/** Whether the planner works; where another process holds the session, as far as its files say. */
export const works = (live: Live, state: State | null) =>
  live.working || (live.elsewhere && !!state?.working);

/** The chat with the work under way timed up to `now`, and none under way where nobody works. */
export function chatNow(items: ChatItem[], working: boolean, now: number): ChatItem[] {
  return items
    .filter((item) => working || !item.running || item.steps.length || item.notes.length)
    .map((item) => {
      if (!item.running) return item;
      if (!working) return { ...item, running: false };
      return { ...item, seconds: Math.max(item.seconds, since(item.at, now)) };
    });
}

/**
 * What is out in the background. The session says it: by the run's documents a worker
 * lost at a stop or a restart would be out for good. A terminal's session tells nothing here.
 */
export function backgroundNow(live: Live, state: State | null, now: number): string[] {
  if (live.elsewhere) return underWay(state);
  return live.background.map(
    (task) =>
      `${task.description} (${lasted(since(task.started, now))})${task.search ? foundSoFar(state) : ""}`,
  );
}
