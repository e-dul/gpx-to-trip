import { useState } from "react";
import type { MapView } from "../api/client";
import { TripMap } from "./TripMap";

const STAGES: Record<MapView["stage"], string> = {
  track: "Your track",
  offered: "Areas offered for the night, none chosen yet",
  chosen: "Days and nights chosen",
  planned: "From the saved plan",
  unreadable: "The track only: another version wrote this run's days",
};

/** What is drawn, and which of its days are not put to the rider yet. */
export function stageLine({ stage, days, drafts }: MapView): string {
  if (!drafts.length) return STAGES[stage];
  if (drafts.length === days.length) return "A draft, not discussed yet";
  return `${STAGES[stage]}; day ${drafts.join(", ")} still a draft`;
}

interface Props {
  view: MapView;
  tiles: string | null;
  visible: boolean;
}

export function RoutePane({ view, tiles, visible }: Props) {
  const { discussed } = view;
  const [followed, setFollowed] = useState(discussed);
  const [picked, setPicked] = useState(discussed);
  // The rider's own pick stays until the conversation is about another day.
  if (followed !== discussed) {
    setFollowed(discussed);
    setPicked(discussed);
  }
  const [ground, setGround] = useState(() => localStorage.getItem("tiles") !== "off");
  const day = view.days.includes(picked) ? picked : 0;
  const table = view.tables[String(day)];

  const change = (on: boolean) => {
    localStorage.setItem("tiles", on ? "on" : "off");
    setGround(on);
  };

  return (
    <div id="route" className="tab">
      <div className="bar">
        <div className="choices">
          {view.days.length > 1 &&
            [0, ...view.days].map((n) => (
              <button key={n} aria-pressed={n === day} onClick={() => setPicked(n)}>
                {n ? `Day ${n}${view.drafts.includes(n) ? " (draft)" : ""}` : "Whole trip"}
              </button>
            ))}
        </div>
        <span id="stage" className="quiet">
          {stageLine(view)}
        </span>
        {tiles && (
          <label id="tiles-label">
            <input
              type="checkbox"
              checked={ground}
              onChange={(event) => change(event.target.checked)}
            />{" "}
            Map background
          </label>
        )}
      </div>
      <TripMap view={view} day={day} tiles={ground ? tiles : null} visible={visible} />
      <div id="below">
        {/* Drawn and escaped by the package. */}
        <div id="profile" dangerouslySetInnerHTML={{ __html: view.profiles[String(day)] ?? "" }} />
        {table && (
          <div id="day">
            {view.stage === "chosen" && (
              <p className="quiet">As chosen so far; stops only offered are not in it.</p>
            )}
            {/* The server's Markdown; raw HTML is refused there. */}
            <div className="planner" dangerouslySetInnerHTML={{ __html: table }} />
          </div>
        )}
      </div>
    </div>
  );
}
