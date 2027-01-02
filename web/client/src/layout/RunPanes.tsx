import { type ReactNode, useState } from "react";
import type { State } from "../api/client";
import { DebugPane } from "../debug/DebugPane";
import { ReportPane } from "../report/ReportPane";
import { RoutePane } from "../route/RoutePane";

type Tab = "route" | "report" | "debug";

interface Props {
  name: string | null; // null before the planner has made the run
  state: State | null;
  /** The conversation; `inspect` shows the turns after one of its rider messages. */
  talk: (inspect?: (message: number) => void) => ReactNode;
  /** Whether the run may have grown since it was last shown. */
  growing?: boolean;
  tiles: string | null;
}

/** What a run shows: the conversation beside the route, the reports and the debug view. */
export function RunPanes({ name, state, talk, growing, tiles }: Props) {
  const [picked, setPicked] = useState<Tab>("route");
  const [message, setMessage] = useState(0);
  const reports = state?.reports.length ?? 0;
  // Before the first report there is nothing in its tab.
  const tab = picked === "report" && !reports ? "route" : picked;
  const inspect = (which: number) => {
    setMessage(which);
    setPicked("debug");
  };
  const tabs: [Tab, string, () => void][] = [
    ["route", "Route", () => setPicked("route")],
    ["report", reports ? `Report (${reports})` : "Report", () => setPicked("report")],
    ["debug", "Debug", () => inspect(state?.chat.findLast((i) => i.message != null)?.message ?? 0)],
  ];

  return (
    <main>
      {talk(name ? inspect : undefined)}
      <section id="pane" aria-label="Trip">
        <nav role="tablist">
          {tabs.map(([key, title, open]) => (
            <button
              key={key}
              role="tab"
              aria-selected={tab === key}
              disabled={(key === "report" && !reports) || (key === "debug" && !name)}
              onClick={open}
            >
              {title}
            </button>
          ))}
        </nav>
        {/* Kept while hidden: the map's view, the open report. */}
        <div className="holder" hidden={tab !== "route"}>
          {state?.map ? (
            <RoutePane view={state.map} tiles={tiles} visible={tab === "route"} />
          ) : (
            <p className="opening quiet">The route is shown once the planner has read the track.</p>
          )}
        </div>
        {name && state && reports > 0 && (
          <div className="holder" hidden={tab !== "report"}>
            <ReportPane run={name} versions={state.reports} />
          </div>
        )}
        {tab === "debug" && name && (
          <DebugPane run={name} message={message} of={growing ? state : null} />
        )}
      </section>
    </main>
  );
}
