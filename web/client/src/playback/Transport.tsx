import { useLayoutEffect } from "react";
import type { RunInfo } from "../api/client";
import { clock } from "../format";
import { nextMessage } from "./steps";

interface Props {
  run: RunInfo;
  index: number;
  playing: boolean;
  onStep: (to: number) => void;
  onPlay: (on: boolean) => void;
}

export function Transport({ run, index, playing, onStep, onPlay }: Props) {
  const { moments } = run;
  const last = moments.length - 1;
  const moment = moments[index];

  // With the render, so no key pressed on what is seen is lost.
  useLayoutEffect(() => {
    const press = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (event.key === " " && target.closest("input, button, summary, select, a")) return;
      if (target.closest("input[type=range], select, .leaflet-container")) return;
      const by = event.key === "ArrowLeft" ? -1 : event.key === "ArrowRight" ? 1 : null;
      if (by) onStep(event.shiftKey ? nextMessage(moments, index, by) : index + by);
      else if (event.key === " ") onPlay(!playing);
      else return;
      event.preventDefault();
    };
    document.addEventListener("keydown", press);
    return () => document.removeEventListener("keydown", press);
  }, [moments, index, playing, onStep, onPlay]);

  return (
    <footer>
      <button
        title="Previous message (Shift+Left)"
        onClick={() => onStep(nextMessage(moments, index, -1))}
      >
        ⏮
      </button>
      <button title="Previous step (Left)" onClick={() => onStep(index - 1)}>
        ◀
      </button>
      <button id="play" title="Play or pause (Space)" onClick={() => onPlay(!playing)}>
        {playing ? "⏸ Pause" : "▶ Play"}
      </button>
      <button title="Next step (Right)" onClick={() => onStep(index + 1)}>
        ▶
      </button>
      <button
        title="Next message (Shift+Right)"
        onClick={() => onStep(nextMessage(moments, index, 1))}
      >
        ⏭
      </button>
      <div id="track">
        <input
          type="range"
          min={0}
          max={last}
          value={index}
          aria-label="Moment in the run"
          onChange={(event) => onStep(Number(event.target.value))}
        />
        <div id="ticks" aria-hidden="true">
          {moments
            .filter((m) => m.kind === "rider")
            .map((m) => (
              <i key={m.index} style={{ left: `${(100 * m.index) / Math.max(1, last)}%` }} />
            ))}
        </div>
      </div>
      <span id="clock">{moment && clock(moment.offset_s)}</span>
      <span id="now" className="quiet">
        {moment?.label}
      </span>
    </footer>
  );
}
