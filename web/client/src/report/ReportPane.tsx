import { useState } from "react";
import { reportAddress } from "../api/client";

/** The versions written so far; a new one is shown as it arrives. */
export function ReportPane({ run, versions }: { run: string; versions: number[] }) {
  const newest = versions.at(-1)!;
  const [picked, setPicked] = useState({ version: newest, of: newest });
  const shown = picked.of === newest ? picked.version : newest;

  return (
    <div id="report" className="tab">
      <div className="bar">
        <div className="choices">
          {versions.map((n) => (
            <button
              key={n}
              aria-pressed={n === shown}
              onClick={() => setPicked({ version: n, of: newest })}
            >
              Version {n}
            </button>
          ))}
        </div>
      </div>
      <iframe id="page" title="Trip report" sandbox="" src={reportAddress(run, shown)} />
    </div>
  );
}
