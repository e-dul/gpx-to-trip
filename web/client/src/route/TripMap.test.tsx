import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import type { MapView } from "../api/client";
import { RoutePane } from "./RoutePane";

const view = (key: string, days: number[], stops: string[]): MapView => ({
  key, days, stage: "chosen",
  lines: days.map((day) => ({ day, points: [[50, 20 + day], [50.1, 20.1 + day]] })),
  stops: stops.map((name, i) => ({
    name, day: days[0]!, number: i + 1, kind: "food", lat: 50, lon: 21, at_km: 3, arrival: "09:32:00",
    minutes: 5, yours: true,
  })),
  nights: [], offered: [], drafts: [], settlements: [], profiles: { "0": "<svg></svg>" },
  discussed: 0, tables: {},
});

let size = 0;
beforeEach(() => {
  vi.stubGlobal("ResizeObserver", class { observe() {} disconnect() {} });
  vi.spyOn(HTMLElement.prototype, "clientWidth", "get").mockImplementation(() => size);
  vi.spyOn(HTMLElement.prototype, "clientHeight", "get").mockImplementation(() => size);
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

test("a step taken while the route is hidden is drawn when it is shown", () => {
  const stops = () => document.querySelectorAll(".stop").length;
  size = 600;
  const { rerender } = render(<RoutePane view={view("a", [1, 2], ["One"])} tiles={null} visible />);
  expect(stops()).toBe(1);
  fireEvent.click(screen.getByText("Day 2"));
  size = 0;
  rerender(<RoutePane view={view("b", [1], ["One", "Two"])} tiles={null} visible={false} />);
  size = 600;
  rerender(<RoutePane view={view("b", [1], ["One", "Two"])} tiles={null} visible />);
  expect(stops()).toBe(2);
  expect(document.querySelector("#map")!.outerHTML).not.toContain("NaN"); // each has a place
  expect(document.querySelectorAll(".stop.new").length).toBe(1);
});

test("the areas offered are marked, and none is drawn as the night", () => {
  size = 600;
  const track: MapView = {
    ...view("a", [], []),
    stage: "offered",
    lines: [{ day: 0, points: [[50, 20], [50.1, 20.1]] }],
    offered: ["Radziądz", "Żmigród"].map((name, i) => ({ name, lat: 50, lon: 20 + i / 10 })),
  };
  render(<RoutePane view={track} tiles={null} visible />);
  expect(document.querySelectorAll(".offered").length).toBe(2);
  expect(document.querySelectorAll(".night").length).toBe(0);
  screen.getByText("Radziądz");
  screen.getByText("Areas offered for the night, none chosen yet");
});

test("a day no message has shown is called a draft, until one has", () => {
  size = 600;
  const dashed = () => document.querySelectorAll("path[stroke-dasharray='8 8']").length;
  const drawn = (drafts: number[]): MapView => ({
    ...view(`a${drafts}`, [1, 2], ["One"]), drafts,
  });
  const { rerender } = render(<RoutePane view={drawn([1, 2])} tiles={null} visible />);
  screen.getByText("A draft, not discussed yet");
  expect(dashed()).toBe(2);
  rerender(<RoutePane view={drawn([2])} tiles={null} visible />);
  screen.getByText("Day 1");
  screen.getByText("Day 2 (draft)");
  screen.getByText("Days and nights chosen; day 2 still a draft");
  expect(dashed()).toBe(1);
  rerender(<RoutePane view={drawn([])} tiles={null} visible />);
  screen.getByText("Day 2");
  screen.getByText("Days and nights chosen");
  expect(dashed()).toBe(0);
});

test("a place's name is text, never HTML", () => {
  size = 600;
  render(<RoutePane view={view("a", [1], ["<img src=x>"])} tiles={null} visible />);
  fireEvent.click(document.querySelector(".stop")!);
  expect(document.querySelector(".leaflet-popup-content strong")!.textContent).toBe("<img src=x>");
  expect(document.querySelector(".leaflet-popup-content img")).toBeNull();
});

test("the pane opens the day discussed, and the rider's own pick stays until that is another", () => {
  size = 600;
  const pressed = () => document.querySelector("[aria-pressed=true]")!.textContent;
  const about = (discussed: number, key = "a"): MapView => ({
    ...view(key, [1, 2, 3], ["One"]), discussed,
    tables: { "1": "<p>Table 1</p>", "2": "<p>Table 2</p>", "3": "<p>Table 3</p>" },
  });
  const { rerender } = render(<RoutePane view={about(1)} tiles={null} visible />);
  const say = (next: MapView) => rerender(<RoutePane view={next} tiles={null} visible />);
  expect(pressed()).toBe("Day 1");
  screen.getByText("Table 1");
  fireEvent.click(screen.getByText("Day 2"));
  say(about(1, "b")); // day 1 again, changed
  expect(pressed()).toBe("Day 2");
  screen.getByText("Table 2");
  say(about(3, "b"));
  expect(pressed()).toBe("Day 3");
  say(about(1, "b")); // the pick is spent, not waiting for its day to come back
  expect(pressed()).toBe("Day 1");
  say(about(0, "b"));
  expect(pressed()).toBe("Whole trip");
  expect(screen.queryByText(/^Table/)).toBeNull();
});

test("a one-day trip's table stands under its profile, and says what it leaves out until planned", () => {
  size = 600;
  const day: MapView = { ...view("a", [1], ["One"]), tables: { "0": "<p>The table</p>" } };
  const { rerender } = render(<RoutePane view={day} tiles={null} visible />);
  screen.getByText("The table");
  screen.getByText(/stops only offered are not in it/);
  rerender(<RoutePane view={{ ...day, key: "b", stage: "planned" }} tiles={null} visible />);
  screen.getByText("The table");
  expect(screen.queryByText(/stops only offered/)).toBeNull();
});
