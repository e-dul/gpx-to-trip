import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { ChatItem, Moment, State } from "./api/client";
import { App } from "./App";
import { workLine } from "./chat/Chat";
import { shortCall } from "./format";
import { readAddress, sessionAddress, START, writeAddress } from "./library/address";
import { nextMessage } from "./playback/steps";
import { underWay } from "./chat/underWay";
import { turnLine } from "./playback/turnLine";

const AT = "2027-05-01T09:00:00Z";
const moment = (index: number, kind: Moment["kind"], label: string): Moment => ({
  index, kind, label, at: AT, offset_s: index * 65,
});
const MOMENTS = [
  moment(0, "rider", "Plan this"),
  moment(1, "work", "Read the route"),
  moment(2, "planner", "Which night?"),
  moment(3, "work", "Wrote the report"),
];
const item = (kind: ChatItem["kind"], at: string, more: Partial<ChatItem>): ChatItem => ({
  kind, at, text: "", steps: [], notes: [], seconds: 0, running: false, message: 0, ...more,
});
const state = (index: number): State => ({
  index,
  chat: [
    item("rider", "a", { text: "<p>Plan this</p>" }),
    item("work", "b", { steps: ["Read the route"], seconds: 65, running: index === 1 }),
    ...(index > 1 ? [item("planner", "c", { text: `<p>Answer at ${index}</p>` })] : []),
  ],
  working: index < 2,
  workers: [],
  search: null,
  map: null,
  reports: index === 3 ? [1, 2] : [],
});
const DEBUG = {
  message: 0, rider: "Plan this", flags: [], labels: { mapping: 1 }, documents: ["plans/plan-v1.json"],
  output_tokens: 1200, context_tokens: 9, model_s: 3, tool_s: 1, cost_usd: 1.234,
  turns: [{
    index: 7, label: "mapping", step: "3", output_tokens: 1200, context_tokens: 9, model_s: 3,
    tool_s: 1, calls: ["uv run gpx-to-trip inspect-route"],
  }],
};

const listed = (name: string, title: string, problem: string | null = null) => ({
  name, title, problem, created_at: AT, version: "1.0.0", in_progress: name === "b-run", session: null,
});
const RUNS = [listed("a-run", "first"), listed("b-run", "second"), listed("c-run", "third", "no transcript")];

/** The server's answers; a state's is held back until released where `held` names it. */
const held = new Map<string, () => void>();
let hold: string[] = [];
const answer = (path: string): unknown => {
  if (path === "/api/runs") return { runs: RUNS, opened: "a-run", tiles: null };
  if (path === "/api/runs/a-run") return { version: "1.0.0", closed: true, moments: MOMENTS };
  if (path === "/api/runs/b-run") return { version: "0.9.0", closed: false, moments: MOMENTS.slice(0, 2) };
  if (path === "/api/runs/a-run/debug/message/0") return DEBUG;
  if (path === "/api/runs/a-run/debug/turn/7") {
    return { turn: 7, text: [], calls: [{ tool: "Bash", call: "whole", result: "ok", error: false }] };
  }
  return state(Number(path.split("/").at(-1)));
};

beforeEach(() => {
  hold = [];
  held.clear();
  history.replaceState(null, "", "#0");
  vi.stubGlobal("fetch", async (path: string) => {
    if (hold.includes(path)) await new Promise<void>((resolve) => held.set(path, resolve));
    if (path === "/api/runs/gone") {
      return { ok: false, status: 404, json: async () => ({ detail: "no run gone" }) };
    }
    return { ok: true, status: 200, json: async () => answer(path) };
  });
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const press = (key: string, shiftKey = false) => fireEvent.keyDown(document.body, { key, shiftKey });

test("the keys step through the run and the address follows", async () => {
  render(<App />);
  await screen.findByText("The planner is working");
  press("ArrowRight", true);
  await screen.findByText("Answer at 2");
  expect(screen.getByText("Your turn")).toBeTruthy();
  expect(location.hash).toBe("#a-run/2");
  press("ArrowRight");
  await screen.findByText("The run is closed");
  press("ArrowRight");
  expect(location.hash).toBe("#a-run/3");
});

test("an address opens its step", async () => {
  history.replaceState(null, "", "#2");
  render(<App />);
  await screen.findByText("Answer at 2");
});

test("picking a run opens it at its start, and Back returns", async () => {
  history.replaceState(null, "", "#a-run/2");
  render(<App />);
  await screen.findByText("Answer at 2");
  const picker = screen.getByRole("combobox", { name: "Run" }) as HTMLSelectElement;
  expect(picker.value).toBe("a-run");
  expect([...picker.options].map((o) => o.disabled)).toEqual([false, false, true]);
  picker.focus();
  fireEvent.change(picker, { target: { value: "b-run" } });
  await screen.findByText("The planner is working");
  expect(location.hash).toBe("#b-run/0");
  expect(screen.getByRole("slider").getAttribute("max")).toBe("1");
  expect(document.activeElement).not.toBe(picker);
  history.back();
  await screen.findByText("Answer at 2");
  expect(location.hash).toBe("#a-run/2");
  expect(picker.value).toBe("a-run");
});

test("a run that does not open says why, and another can be picked", async () => {
  history.replaceState(null, "", "#gone/3");
  render(<App />);
  await screen.findByText("The run did not open: no run gone");
  fireEvent.change(screen.getByRole("combobox"), { target: { value: "a-run" } });
  await screen.findByText("The planner is working");
});

test("an address names a run, a step, a session or the start form", () => {
  const none = { run: null, step: 0, session: null, start: false };
  expect(readAddress("")).toEqual(none);
  expect(readAddress("#62")).toEqual({ ...none, step: 62 });
  expect(readAddress("#a-run")).toEqual({ ...none, run: "a-run" });
  expect(readAddress(writeAddress("a run/ż", 5))).toEqual({ ...none, run: "a run/ż", step: 5 });
  expect(readAddress(START)).toEqual({ ...none, start: true });
  const session = "0b5c4d1e-1111-4222-8333-123456789012";
  expect(readAddress(sessionAddress(session))).toEqual({ ...none, session });
});

test("a late answer does not replace a newer step", async () => {
  hold = ["/api/runs/a-run/state/2"];
  render(<App />);
  await screen.findByText("The planner is working");
  press("ArrowRight", true);
  press("ArrowRight");
  await screen.findByText("Answer at 3");
  await act(async () => held.get("/api/runs/a-run/state/2")!());
  expect(screen.queryByText("Answer at 2")).toBeNull();
});

test("the report tab opens with the newest version, and closes before the first", async () => {
  render(<App />);
  const tab = (await screen.findByRole("tab", { name: "Report" })) as HTMLButtonElement;
  expect(tab.disabled).toBe(true);
  fireEvent.change(screen.getByRole("slider"), { target: { value: "3" } });
  fireEvent.click(await screen.findByRole("tab", { name: "Report (2)" }));
  const page = () => screen.getByTitle("Trip report");
  expect(page().getAttribute("src")).toBe("/report/a-run/report-v2.html");
  expect(page().getAttribute("sandbox")).toBe("");
  fireEvent.click(screen.getByText("Version 1"));
  expect(page().getAttribute("src")).toBe("/report/a-run/report-v1.html");
  press("ArrowLeft");
  await screen.findByText("Answer at 2");
  expect(screen.getByRole("tab", { name: "Route" }).getAttribute("aria-selected")).toBe("true");
});

test("a message opens its turns, and a turn its content", async () => {
  render(<App />);
  fireEvent.click(await screen.findByText("What the planner did"));
  fireEvent.click(await screen.findByRole("button", { name: "7" }));
  expect(screen.getByText("Planner's cost, estimated").nextSibling!.textContent).toBe("$1.23");
  await screen.findByText(/whole/);
  expect(screen.getByText("gpx-to-trip inspect-route")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "7" }));
  expect(screen.queryByText(/whole/)).toBeNull();
});

test("playing stops at the end", async () => {
  vi.useFakeTimers();
  render(<App />);
  await act(() => vi.advanceTimersByTimeAsync(0));
  press(" ");
  expect(screen.getByText("⏸ Pause")).toBeTruthy();
  for (let i = 0; i < 4; i++) await act(() => vi.advanceTimersByTimeAsync(3000));
  expect(screen.getByText("The run is closed")).toBeTruthy();
  expect(screen.getByText("▶ Play")).toBeTruthy();
});

test("the message before the first is the start, after the last the end", () => {
  expect(nextMessage(MOMENTS, 0, 1)).toBe(2);
  expect(nextMessage(MOMENTS, 2, 1)).toBe(3);
  expect(nextMessage(MOMENTS, 2, -1)).toBe(0);
  expect(nextMessage(MOMENTS, 0, -1)).toBe(0);
});

test("a work line says what is done", () => {
  expect(workLine(item("work", "b", { steps: ["Read the route"], seconds: 65 }))).toBe(
    "Worked 1 min 5 s, 1 step",
  );
  expect(workLine(item("work", "b", { running: true, seconds: 4 }))).toBe("Working, 4 s");
  expect(shortCall('export PATH="x" && uv run gpx-to-trip a')).toBe("gpx-to-trip a");
});

test("an open run is said to be in progress, and never closed", async () => {
  history.replaceState(null, "", "#b-run/1");
  render(<App />);
  expect(await screen.findByText("Run in progress")).toBeTruthy();
  expect(await screen.findByText("The planner has not finished its turn")).toBeTruthy();
  expect(turnLine(state(2), "open")).toBe("Your turn");
  expect(turnLine(state(1), "later steps")).toBe("The planner is working");
  expect(turnLine(state(3), "closed")).toBe("The run is closed");
  const search = { started: "2027-05-01T09:00:00Z", seconds: 45, found: ["food", "shops"] };
  const searching = { ...state(2), search };
  expect(turnLine(searching, "later steps")).toMatch(/^Your turn\. The planner also goes on by itself/);
  expect(underWay(searching)).toEqual([
    "Searching for places along the route (45 s), found so far: food, shops",
  ]);
  expect(underWay(state(2))).toEqual([]);
});
