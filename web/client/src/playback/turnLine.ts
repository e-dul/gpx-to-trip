import type { State } from "../api/client";
import { underWay, yourTurn } from "../chat/underWay";

/** Where the run stands after the moment shown: later steps follow, or it is the last one. */
export type Now = "later steps" | "closed" | "open";

export function turnLine(state: State, now: Now): string {
  if (now === "closed") return "The run is closed";
  // It names no session to follow, so whether the planner still works is not known.
  if (now === "open" && state.working) return "The planner has not finished its turn";
  return state.working ? "The planner is working" : yourTurn(underWay(state).length > 0);
}
