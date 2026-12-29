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
  nights: [], settlements: [], profiles: { "0": "<svg></svg>" },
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

test("a place's name is text, never HTML", () => {
  size = 600;
  render(<RoutePane view={view("a", [1], ["<img src=x>"])} tiles={null} visible />);
  fireEvent.click(document.querySelector(".stop")!);
  expect(document.querySelector(".leaflet-popup-content strong")!.textContent).toBe("<img src=x>");
  expect(document.querySelector(".leaflet-popup-content img")).toBeNull();
});
