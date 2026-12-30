import { useState } from "react";
import type { State } from "../api/client";
import { Chat } from "../chat/Chat";
import { DebugPane } from "../debug/DebugPane";
import { ReportPane } from "../report/ReportPane";
import { RoutePane } from "../route/RoutePane";

type Tab = "route" | "report" | "debug";

interface Props {
  name: string;
  state: State;
  closed: boolean;
  tiles: string | null;
}

/** What a run shows at a moment: the chat beside the route, the reports and the debug view. */
export function RunPanes({ name, state, closed, tiles }: Props) {
  const [picked, setPicked] = useState<Tab>("route");
  const [message, setMessage] = useState(0);
  const reports = state.reports.length;
  // Before the first report there is nothing in its tab.
  const tab = picked === "report" && !reports ? "route" : picked;
  const inspect = (which: number) => {
    setMessage(which);
    setPicked("debug");
  };
  const tabs: [Tab, string, () => void][] = [
    ["route", "Route", () => setPicked("route")],
    ["report", reports ? `Report (${reports})` : "Report", () => setPicked("report")],
    ["debug", "Debug", () => inspect(state.chat.findLast((i) => i.message != null)?.message ?? 0)],
  ];

  return (
    <main>
      <Chat state={state} closed={closed} onInspect={inspect} />
      <section id="pane" aria-label="Trip">
        <nav role="tablist">
          {tabs.map(([key, title, open]) => (
            <button
              key={key}
              role="tab"
              aria-selected={tab === key}
              disabled={key === "report" && !reports}
              onClick={open}
            >
              {title}
            </button>
          ))}
        </nav>
        {/* Kept while hidden: the map's view, the open report. */}
        <div className="holder" hidden={tab !== "route"}>
          {state.map && <RoutePane view={state.map} tiles={tiles} visible={tab === "route"} />}
        </div>
        {reports > 0 && (
          <div className="holder" hidden={tab !== "report"}>
            <ReportPane run={name} versions={state.reports} />
          </div>
        )}
        {tab === "debug" && <DebugPane run={name} message={message} />}
      </section>
    </main>
  );
}
