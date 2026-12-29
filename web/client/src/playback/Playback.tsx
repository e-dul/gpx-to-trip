import { useState } from "react";
import { Chat } from "../chat/Chat";
import { DebugPane } from "../debug/DebugPane";
import { ReportPane } from "../report/ReportPane";
import { RoutePane } from "../route/RoutePane";
import type { Address } from "../runs/address";
import { Transport } from "./Transport";
import { usePlayback } from "./usePlayback";

type Tab = "route" | "report" | "debug";

interface Props {
  name: string;
  address: Address;
  tiles: string | null;
}

/** One run played back. Mounted anew for another run, so nothing of the last one stays. */
export function Playback({ name, address, tiles }: Props) {
  const { run, state, index, last, playing, setPlaying, step, error } = usePlayback(name, address);
  const [picked, setPicked] = useState<Tab>("route");
  const [message, setMessage] = useState(0);

  if (!run || !state) {
    return (
      <p className="opening">{error ? `The run did not open: ${error}` : "Opening the run…"}</p>
    );
  }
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
    <>
      {error && <p className="opening">This step did not load: {error}</p>}
      <main>
        <Chat state={state} closed={index === last} onInspect={inspect} />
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
      <Transport run={run} index={index} playing={playing} onStep={step} onPlay={setPlaying} />
    </>
  );
}
