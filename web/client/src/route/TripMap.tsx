import L from "leaflet";
import { useEffect, useLayoutEffect, useRef } from "react";
import type { MapView, Stop } from "../api/client";

const COLOURS = ["#c0392b", "#2c6fbb", "#27864a", "#8e44ad", "#d35400", "#16a085"]; // the report's
const colour = (day: number) => COLOURS[(Math.max(day, 1) - 1) % COLOURS.length]!;
const ATTRIBUTION =
  '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ' +
  '<a href="https://www.openstreetmap.org/fixthemap">Report a map issue</a>';

interface Props {
  view: MapView;
  day: number; // 0 for the whole trip
  tiles: string | null;
  visible: boolean;
}

interface Shown {
  key: string;
  day: number;
  stage: string;
  stops: Set<string>;
}

/** Text as an element, so a place's name is never read as HTML. */
function text(tag: string, content: string): HTMLElement {
  const node = document.createElement(tag);
  node.textContent = content;
  return node;
}

export function stopLine(stop: Stop): string {
  return [
    `day ${stop.day}`,
    `km ${stop.at_km.toFixed(1)}`,
    stop.arrival && `arrive ${stop.arrival.slice(0, 5)}`,
    stop.minutes != null && `${Math.round(stop.minutes)} min`,
    stop.kind,
  ]
    .filter(Boolean)
    .join(" · ");
}

function popup(stop: Stop): HTMLElement {
  const node = document.createElement("div");
  node.append(
    text("strong", stop.name),
    document.createElement("br"),
    stopLine(stop),
    document.createElement("br"),
    stop.yours ? "You asked for this" : "Proposed by the planner",
  );
  return node;
}

export function TripMap({ view, day, tiles, visible }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const drawn = useRef<L.LayerGroup | null>(null);
  const shown = useRef<Shown | null>(null);

  useLayoutEffect(() => {
    const made = L.map(box.current!, { zoomSnap: 0.5 }).setView([50, 20], 8);
    made.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
    made.attributionControl.addAttribution(ATTRIBUTION);
    made.createPane("names").style.zIndex = "450"; // a town's name stays under the stops
    drawn.current = L.layerGroup().addTo(made);
    map.current = made;
    // The profile below takes its height from the map's, and a hidden tab has none.
    const resized = new ResizeObserver(() => {
      if (box.current?.clientWidth) made.invalidateSize({ animate: false });
    });
    resized.observe(box.current!);
    return () => {
      resized.disconnect();
      made.remove();
      map.current = null;
      shown.current = null;
    };
  }, []);

  useEffect(() => {
    if (!tiles || !map.current) return;
    const ground = L.tileLayer(tiles, { maxZoom: 19 }).addTo(map.current);
    return () => {
      ground.remove();
    };
  }, [tiles]);

  useLayoutEffect(() => {
    // A hidden map has no size to fit, and Leaflet fails on it; showing the tab draws it.
    if (!visible) return;
    const on = map.current!;
    const layer = drawn.current!;
    const before = shown.current;
    if (before?.key === view.key && before.day === day) return;
    on.invalidateSize({ animate: false });
    layer.clearLayers();

    for (const line of view.lines) {
      const faded = day !== 0 && line.day !== day;
      L.polyline(line.points, {
        color: colour(line.day),
        weight: faded ? 2 : 4,
        opacity: faded ? 0.35 : 0.9,
        dashArray: view.drafts.includes(line.day) ? "8 8" : undefined,
      }).addTo(layer);
    }
    for (const place of view.settlements) {
      const named = place.rank !== "village";
      L.circleMarker([place.lat, place.lon], {
        radius: named ? 4 : 2.5,
        weight: 1,
        color: "#444",
        fillColor: "#fff",
        fillOpacity: 1,
      })
        .bindTooltip(text("span", place.name), {
          permanent: named,
          direction: "right",
          className: "name",
          pane: "names",
        })
        .addTo(layer);
    }
    for (const night of view.nights) {
      L.marker([night.lat, night.lon], {
        icon: L.divIcon({ className: "night", iconSize: [14, 14] }),
        zIndexOffset: 500,
      })
        .bindTooltip(text("span", `Night ${night.day}: ${night.name}`), {
          permanent: true,
          direction: "right",
          className: "name strong",
        })
        .addTo(layer);
    }
    for (const [i, area] of view.offered.entries()) {
      L.marker([area.lat, area.lon], {
        icon: L.divIcon({ className: "offered", iconSize: [14, 14] }),
        zIndexOffset: 500,
      })
        .bindTooltip(text("span", area.name), {
          permanent: true,
          direction: i % 2 ? "left" : "right", // neighbours along the route, often close
          className: "name strong",
        })
        .addTo(layer);
    }
    const stops = new Set<string>();
    for (const stop of view.stops) {
      const id = `${stop.day}|${stop.name}`;
      stops.add(id);
      if (day && stop.day !== day) continue;
      const size = day ? 24 : 14;
      const fresh = before && before.key !== view.key && before.stops.size && !before.stops.has(id);
      const marker = L.marker([stop.lat, stop.lon], {
        icon: L.divIcon({
          className: `stop${fresh ? " new" : ""}`,
          iconSize: [size, size],
          html: day ? String(stop.number) : "",
        }),
        zIndexOffset: 1000,
        title: stop.name,
      }).addTo(layer);
      marker.getElement()!.style.background = colour(stop.day);
      marker.bindPopup(popup(stop));
    }
    // The view moves for a new stage or day, never because a stop was added.
    if (before?.day !== day || before.stage !== view.stage) {
      const points = view.lines.filter((l) => !day || l.day === day).flatMap((l) => l.points);
      if (points.length) {
        on.fitBounds(L.latLngBounds(points), { padding: [24, 24], animate: false });
      }
    }
    shown.current = { key: view.key, day, stage: view.stage, stops };
  }, [view, day, visible]);

  return <div id="map" ref={box} />;
}
