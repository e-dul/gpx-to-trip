import type { RunEntry } from "../api/client";

const DAY = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

export const runLine = (run: RunEntry): string =>
  [DAY.format(new Date(run.created_at)), run.title, run.version, run.in_progress && "in progress", run.problem]
    .filter(Boolean)
    .join(" · ");

interface Props {
  runs: RunEntry[];
  shown: string | null; // none while the trip has no run yet
  onPick: (run: string) => void;
}

export function RunPicker({ runs, shown, onPick }: Props) {
  return (
    <select
      id="runs"
      aria-label="Run"
      value={shown ?? ""}
      onChange={(event) => {
        event.target.blur(); // so the arrow keys step through the run, not the list
        onPick(event.target.value);
      }}
    >
      {!runs.some((run) => run.name === shown) && <option value={shown ?? ""}>{shown ?? "A new trip"}</option>}
      {runs.map((run) => (
        <option key={run.name} value={run.name} disabled={run.problem != null}>
          {runLine(run)}
        </option>
      ))}
    </select>
  );
}
