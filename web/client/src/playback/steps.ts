import type { Moment } from "../api/client";

/** The message before or after a moment; the first or last moment where there is none. */
export function nextMessage(moments: Moment[], from: number, by: 1 | -1): number {
  let i = from + by;
  while (moments[i]?.kind === "work") i += by;
  if (moments[i]) return i;
  return by > 0 ? moments.length - 1 : 0;
}

/** How long playing stays on a moment, in ms. */
export const WAIT = { rider: 1500, planner: 3000, work: 600 } as const;
