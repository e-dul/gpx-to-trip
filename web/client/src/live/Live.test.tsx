import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { ChatItem, Live, RunEntry, State, Track } from "../api/client";
import { App } from "../App";
import { sessionAddress } from "../library/address";
import { chatNow } from "./standing";
import { opening } from "./StartForm";

const SESSION = "0b5c4d1e-1111-4222-8333-444455556666";
const AT = "2027-05-01T09:00:00Z";

const item = (kind: ChatItem["kind"], at: string, more: Partial<ChatItem> = {}): ChatItem => ({
  kind, at, text: "", steps: [], notes: [], seconds: 0, running: false, message: 0, ...more,
});
const entry = (more: Partial<RunEntry> = {}): RunEntry => ({
  name: "a-run", title: "a-run", created_at: AT, version: "1.0.1", problem: null,
  in_progress: true, session: SESSION, ...more,
});
const asked = [
  item("rider", "a", { text: "<p>Plan this</p>" }),
  item("planner", "b", { text: "<p>Which castle?</p>" }),
];

/** What the server holds; a test changes it and tells the page. */
let runs: RunEntry[];
let live: Live;
let state: State;
let tracks: Track[];
/** Answers other than a success, by path. */
let refusals: Record<string, { status: number; detail: string }>;
/** What a request that is taken does. */
let taken: (path: string) => void;
let sent: { path: string; body: unknown }[];
/** How often the list of runs was asked for. */
let listed: number;
let down: boolean;

class Stream {
  static CLOSED = 2;
  static all: Stream[] = [];
  readyState = 1;
  onopen: (() => void) | null = null;
  onerror: (() => void) | null = null;
  private heard: Record<string, ((event: { data: string }) => void)[]> = {};
  constructor(readonly url: string) {
    Stream.all.push(this);
  }
  addEventListener(kind: string, heard: (event: { data: string }) => void) {
    (this.heard[kind] ??= []).push(heard);
  }
  close() {
    this.readyState = Stream.CLOSED;
  }
  tell(kind: string, data = "") {
    this.heard[kind]?.forEach((heard) => heard({ data: JSON.stringify(data) }));
  }
}
const tell = (kind: string, data?: string) => act(async () => Stream.all.at(-1)!.tell(kind, data));

const answer = (path: string): unknown => {
  if (path === "/api/runs") return { runs, opened: runs[0]?.name ?? null, tiles: null };
  if (path === "/api/tracks") return tracks;
  if (path === `/api/sessions/${SESSION}`) return live;
  if (path === "/api/sessions") return { session: SESSION };
  if (path === "/api/runs/a-run/state" || path === "/api/runs/a-run/state/0") return state;
  if (path === "/api/runs/a-run") {
    return { version: "1", closed: true, moments: [{ index: 0, kind: "planner", label: "x", at: AT, offset_s: 0 }] };
  }
  throw new Error(`not answered: ${path}`);
};

beforeEach(() => {
  runs = [entry()];
  live = {
    session: SESSION, run: "a-run", working: false, elsewhere: false, question: 1, cut: false,
    closed: false, text: "", prompts: [], background: [], problem: null, chat: [],
  };
  state = { index: 0, chat: asked, working: false, workers: [], search: null, map: null, reports: [] };
  tracks = [];
  refusals = {};
  taken = () => {};
  sent = [];
  listed = 0;
  down = false;
  Stream.all = [];
  vi.stubGlobal("EventSource", Stream);
  vi.stubGlobal("fetch", async (path: string, request?: RequestInit) => {
    if (down) throw new TypeError("Failed to fetch");
    if (request?.method === "POST") {
      const { body } = request;
      sent.push({ path, body: typeof body === "string" ? JSON.parse(body) : body });
    }
    const refusal = refusals[path];
    if (refusal) {
      return { ok: false, status: refusal.status, json: async () => ({ detail: refusal.detail }) };
    }
    if (request?.method === "POST") {
      taken(path);
      if (/message|stop|prompt/.test(path)) return { ok: true, status: 204 };
      if (path.startsWith("/api/tracks")) return { ok: true, status: 200, json: async () => tracks[0] };
    }
    if (path === "/api/runs") listed += 1;
    const held = structuredClone(answer(path));
    return { ok: true, status: 200, json: async () => held };
  });
  history.replaceState(null, "", "#a-run/0");
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const box = () => screen.getByRole("textbox", { name: "Your message" }) as HTMLTextAreaElement;
const button = (name: string) => screen.getByRole("button", { name }) as HTMLButtonElement;
const write = (text: string) => fireEvent.change(box(), { target: { value: text } });
const message = `/api/sessions/${SESSION}/message`;

test("a trip starts from a file and a sentence, and is followed before it has a run", async () => {
  runs = [];
  live = { ...live, run: null, working: true, question: 0, chat: [asked[0]!] };
  history.replaceState(null, "", location.pathname);
  render(<App />);
  await screen.findByText("Plan a new trip", { selector: "h1" });
  expect(button("Start planning").disabled).toBe(true);
  taken = (path) => {
    if (path.startsWith("/api/tracks")) {
      tracks = [{ path: "private/tracks/ride.gpx", name: "ride", example: false }];
    }
  };
  const file = new File(["<gpx/>"], "ride.gpx");
  const field = screen.getByLabelText("GPX file") as HTMLInputElement;
  const opened = vi.spyOn(field, "click");
  fireEvent.click(button("Add a GPX file…"));
  expect(opened).toHaveBeenCalledOnce();
  fireEvent.change(field, { target: { files: [file] } });
  await waitFor(() => expect(button("Start planning").disabled).toBe(false));
  expect(sent[0]).toEqual({ path: "/api/tracks?name=ride.gpx", body: file });
  fireEvent.change(screen.getByLabelText(/in your own words/), { target: { value: "Two days " } });
  fireEvent.click(button("Start planning"));

  await screen.findByText("The planner is working");
  expect(sent[1]).toEqual({
    path: "/api/sessions", body: { text: "/plan-trip @private/tracks/ride.gpx Two days" },
  });
  expect(location.hash).toBe(sessionAddress(SESSION));
  expect(screen.getByText("Plan this")).toBeTruthy();
  expect(screen.queryByText("What the planner did")).toBeNull(); // no run to read it from

  // The run is made: the same page goes on with it, and the list holds it.
  live = { ...live, run: "a-run", chat: [] };
  runs = [entry()];
  await tell("changed");
  await screen.findByText("Which castle?");
  await waitFor(() =>
    expect((screen.getByRole("combobox", { name: "Run" }) as HTMLSelectElement).value).toBe("a-run"),
  );
  expect(Stream.all.length).toBe(1);
});

test("a planner that does not start says why, and the words stay", async () => {
  tracks = [{ path: "example/my ride.gpx", name: "my ride", example: true }];
  refusals["/api/sessions"] = { status: 409, detail: "bwrap: no permission" };
  history.replaceState(null, "", "#new");
  render(<App />);
  await screen.findByRole("option", { name: "my ride" });
  fireEvent.change(screen.getByLabelText("Track"), { target: { value: "example/my ride.gpx" } });
  const words = screen.getByLabelText(/in your own words/) as HTMLTextAreaElement;
  fireEvent.change(words, { target: { value: "Two days" } });
  fireEvent.click(button("Start planning"));
  await screen.findByText(/bwrap: no permission/);
  expect(words.value).toBe("Two days");
  expect(button("Start planning").disabled).toBe(false);
  expect(opening("example/my ride.gpx", " ")).toBe('/plan-trip @"example/my ride.gpx"');
});

test("a message answers the question shown, and the box is free again once it is taken", async () => {
  render(<App />);
  await screen.findByText("Your turn");
  expect(screen.queryByRole("slider")).toBeNull(); // no playback of a run in progress
  write("The first\none");
  taken = () => {
    live = { ...live, working: true };
  };
  fireEvent.keyDown(box(), { key: "Enter", shiftKey: true });
  expect(sent).toEqual([]);
  fireEvent.keyDown(box(), { key: "Enter" });
  await screen.findByText("The planner is working");
  expect(sent).toEqual([{ path: message, body: { text: "The first\none", answers: 1 } }]);
  expect(box().value).toBe("");

  // Written ahead, it waits for the rider's turn.
  write("And lunch");
  expect(button("Send").disabled).toBe(true);
  fireEvent.keyDown(box(), { key: "Enter" });
  expect(sent.length).toBe(1);
  live = { ...live, working: false, question: 2 };
  await tell("ended");
  expect(box().value).toBe("And lunch");
  fireEvent.click(button("Send"));
  await waitFor(() => expect(sent[1]?.body).toEqual({ text: "And lunch", answers: 2 }));
});

test("a refused message keeps its text, with the newer question above it", async () => {
  render(<App />);
  await screen.findByText("Your turn");
  write("The first");
  refusals[message] = { status: 409, detail: "the planner has written since" };
  live = { ...live, question: 2 };
  state = { ...state, chat: [...asked, item("planner", "c", { text: "<p>Lunch where?</p>" })] };
  fireEvent.click(button("Send"));
  await screen.findByText("Not sent: the planner has written since");
  expect(screen.getByText("Lunch where?")).toBeTruthy();
  expect(box().value).toBe("The first");
  refusals = {};
  await waitFor(() => expect(button("Send").disabled).toBe(false));
  fireEvent.click(button("Send"));
  await waitFor(() => expect(sent.at(-1)!.body).toEqual({ text: "The first", answers: 2 }));
});

test("text is shown as it is written, and once when it is whole", async () => {
  live = { ...live, working: true, text: "<p>Whi</p>" };
  state = { ...state, chat: [asked[0]!] };
  render(<App />);
  await screen.findByText("Whi"); // a page opened in the middle of it
  await tell("text", "<p>Which cas</p>");
  expect(screen.getByText("Which cas")).toBeTruthy();
  await tell("text", ""); // taken into the transcript, the state not asked for yet
  expect(screen.getByText("Which cas")).toBeTruthy();
  live = { ...live, working: false, text: "" };
  state = { ...state, chat: asked };
  await tell("ended");
  await screen.findByText("Which castle?");
  expect(screen.queryByText("Which cas")).toBeNull();
});

test("at the rider's turn, work still out is told with what it found, and not without any", async () => {
  render(<App />);
  await screen.findByText("Your turn");
  expect(screen.queryByText(/In the background/)).toBeNull();
  const description = "Searching for places along the route";
  live = { ...live, background: [{ started: AT, worker: false, search: true, description }] };
  state = { ...state, search: { started: AT, seconds: 5, found: ["food", "shops"] } };
  await tell("changed");
  await screen.findByText(
    "Your turn. The planner also goes on by itself when the background work is done",
  );
  screen.getByText(/In the background: Searching for places .*\), found so far: food, shops$/);
  write("The first");
  expect(button("Send").disabled).toBe(false);
  live = { ...live, background: [] };
  await tell("changed");
  await screen.findByText("Your turn");
  expect(screen.queryByText(/In the background/)).toBeNull();
});

test("a stop says what it loses, and a turn cut short goes on at a button", async () => {
  const task = { started: AT, worker: true, search: false, description: "Sights of day 1" };
  live = { ...live, working: true, background: [task, { ...task, worker: false, description: "Discovery" }] };
  render(<App />);
  await screen.findByText("Stopping loses the research under way.");
  taken = () => {
    live = { ...live, working: false, cut: true, background: live.background.slice(1) };
  };
  fireEvent.click(button("Stop"));
  await screen.findByText("The planner stopped before the end of its turn");
  expect(sent).toEqual([{ path: `/api/sessions/${SESSION}/stop`, body: undefined }]);
  expect(screen.getByText(/In the background: Discovery/)).toBeTruthy();
  expect(screen.queryByText(/Sights of day 1/)).toBeNull();

  write("half a thought");
  await waitFor(() => expect(button("Go on").disabled).toBe(false));
  taken = () => {
    live = { ...live, working: true, cut: false };
  };
  fireEvent.click(button("Go on"));
  await screen.findByText("The planner is working");
  expect(sent[1]).toEqual({ path: message, body: { text: "Go on.", answers: 1 } });
  expect(box().value).toBe("half a thought");
  expect(screen.queryByRole("button", { name: "Go on" })).toBeNull();
});

test("a permission prompt is answered on the page", async () => {
  live = {
    ...live, working: true,
    prompts: [{ id: "one", tool: "Write", subject: "/elsewhere/a.txt", worker: false }],
  };
  render(<App />);
  await screen.findByText("/elsewhere/a.txt");
  expect(screen.getByText("The planner waits for your permission")).toBeTruthy();
  taken = () => {
    live = { ...live, prompts: [] };
  };
  fireEvent.click(button("Refuse"));
  await waitFor(() => expect(screen.queryByText("/elsewhere/a.txt")).toBeNull());
  live = { ...live, prompts: [{ id: "two", tool: "Bash", subject: "ls", worker: true }] };
  await tell("prompt");
  expect(screen.getByText(/A research worker asks to run a command/)).toBeTruthy();
  fireEvent.click(button("Allow once"));
  await waitFor(() => expect(sent.length).toBe(2));
  expect(sent.map((s) => [s.path.split("/").at(-1), s.body])).toEqual([
    ["one", { allowed: false }],
    ["two", { allowed: true }],
  ]);
});

test("a server started again is found again, the trip cut where it was", async () => {
  vi.useFakeTimers();
  render(<App />);
  await act(() => vi.advanceTimersByTimeAsync(0));
  write("The first");
  const first = Stream.all[0]!;
  down = true;
  first.close();
  await act(async () => first.onerror!());
  expect(screen.getByText(/The server does not answer/)).toBeTruthy();
  expect(button("Send").disabled).toBe(true);
  down = false;
  live = { ...live, cut: true };
  await act(() => vi.advanceTimersByTimeAsync(2000));
  expect(Stream.all.length).toBe(2);
  await act(async () => Stream.all[1]!.onopen!());
  await tell("changed");
  expect(screen.queryByText(/The server does not answer/)).toBeNull();
  expect(button("Go on").disabled).toBe(false);
  expect(box().value).toBe("The first");
});

test("a trip lost before it had a run says so, and asks no more", async () => {
  vi.useFakeTimers();
  runs = [];
  history.replaceState(null, "", sessionAddress(SESSION));
  refusals[`/api/sessions/${SESSION}`] = { status: 404, detail: "it is lost" };
  render(<App />);
  await act(() => vi.advanceTimersByTimeAsync(0));
  expect(screen.getByText(/it is lost/)).toBeTruthy();
  const made = Stream.all.length;
  await act(() => vi.advanceTimersByTimeAsync(10_000));
  expect(Stream.all.length).toBe(made);
  expect(Stream.all.at(-1)!.readyState).toBe(Stream.CLOSED);
});

test("a run not readable yet is asked for again before anything is said", async () => {
  vi.useFakeTimers();
  render(<App />);
  await act(() => vi.advanceTimersByTimeAsync(0));
  refusals["/api/runs/a-run/state"] = { status: 404, detail: "its transcript is not here" };
  await tell("changed");
  expect(screen.queryByText(/transcript is not here/)).toBeNull();
  expect(screen.getByText("Which castle?")).toBeTruthy();
  await act(() => vi.advanceTimersByTimeAsync(1000));
  expect(screen.getByText(/transcript is not here/)).toBeTruthy();
  refusals = {};
  await tell("changed");
  expect(screen.queryByText(/transcript is not here/)).toBeNull();
});

test("a session open in a terminal is followed and not answered", async () => {
  live = { ...live, elsewhere: true };
  render(<App />);
  await screen.findByText(/Open in a terminal/);
  write("The first");
  expect(button("Send").disabled).toBe(true);
  live = { ...live, elsewhere: false };
  await tell("changed");
  await waitFor(() => expect(button("Send").disabled).toBe(false));
});

test("a trip that closes keeps its last words, and is then played back", async () => {
  render(<App />);
  await screen.findByText("Your turn");
  // The page asks for the list again once the run is shown; closed before that, it is played back at once.
  await waitFor(() => expect(listed).toBe(2));
  live = { ...live, closed: true };
  runs = [entry({ in_progress: false })];
  await tell("ended");
  await screen.findByText("The run is closed");
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(screen.queryByRole("slider")).toBeNull();
  fireEvent.click(button("Play it back"));
  await screen.findByRole("slider");
});

test("work is timed while the planner works, and under way no longer once it stopped", () => {
  const now = Date.parse(AT) + 65_000;
  const work = item("work", AT, { running: true, seconds: 5 });
  expect(chatNow([work], true, now)).toMatchObject([{ running: true, seconds: 65 }]);
  expect(chatNow([work], false, now)).toEqual([]);
  const done = { ...work, steps: ["Read the route"] };
  expect(chatNow([done], false, now)).toMatchObject([{ running: false, seconds: 5 }]);
});
