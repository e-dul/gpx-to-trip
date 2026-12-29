// The page: asks the server what a moment shows and draws it. It decides nothing about the trip.

const COLOURS = ["#c0392b", "#2c6fbb", "#27864a", "#8e44ad", "#d35400", "#16a085"]; // the report's
const STAGES = {
  track: "Your track",
  proposed: "Proposed days, not chosen yet",
  chosen: "Days and nights chosen",
  planned: "From the saved plan",
};
const $ = (id) => document.getElementById(id);
const get = async (path) => {
  const answer = await fetch(path);
  if (!answer.ok) throw new Error(`${path}: ${answer.status}`);
  return answer.json();
};

function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name === "html") node.innerHTML = value; // the server's Markdown, raw HTML refused there
    else if (name.startsWith("on")) node.addEventListener(name.slice(2), value);
    else if (value !== false && value != null) node.setAttribute(name, value === true ? "" : value);
  }
  node.append(...children);
  return node;
}

const lasted = (s) => (s < 60 ? `${Math.round(s)} s` : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`);
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const colour = (day) => (day ? COLOURS[(day - 1) % COLOURS.length] : "#c0392b");

let run, state, index = 0, day = 0, version = null, playing = null, wanted = 0;

// --- the conversation

function drawChat() {
  $("chat").replaceChildren(...state.chat.flatMap((item) => {
    if (item.kind === "rider") {
      return [
        el("div", { class: "rider", html: item.text }),
        el("button", { class: "inspect", onclick: () => inspect(item.message) }, "What the planner did"),
      ];
    }
    if (item.kind === "planner") return [el("div", { class: "planner", html: item.text })];
    const last = item.steps.at(-1);
    const line = item.running
      ? `Working, ${lasted(item.seconds)}${last ? `: ${last.toLowerCase()}` : ""}`
      : `Worked ${lasted(item.seconds)}${item.steps.length ? `, ${item.steps.length} ${item.steps.length === 1 ? "step" : "steps"}` : ""}`;
    return [el("details", { class: item.running ? "work running" : "work" },
      el("summary", {}, line),
      el("ol", {}, ...item.steps.map((step) => el("li", {}, step))),
      ...item.notes.map((html) => el("div", { class: "note", html })))];
  }));
  const name = (w) => `${w.topic}${w.day ? `, day ${w.day}` : ""}`;
  const out = state.workers.filter((w) => !w.finished);
  $("workers").hidden = !out.length;
  $("workers").textContent = `Researching in the background: ${out.map((w) => `${name(w)} (${lasted(w.seconds)})`).join("; ")}`;
  const closed = index === run.moments.length - 1;
  // The newest message from its first line; a short one, with what stands before it.
  const chat = $("chat"), last = [...chat.querySelectorAll(".rider, .planner")].at(-1);
  chat.scrollTop = Math.min(chat.scrollHeight, last ? last.offsetTop - chat.offsetTop - 12 : 0);
  $("turn").textContent = closed ? "The run is closed" : state.working ? "The planner is working" : "Your turn";
}

// --- the route

const map = L.map("map", { zoomSnap: 0.5 }).setView([50, 20], 8);
map.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
map.attributionControl.addAttribution(
  '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · ' +
  '<a href="https://www.openstreetmap.org/fixthemap">Report a map issue</a>');
map.createPane("names").style.zIndex = 450; // a town's name stays under the stops
const drawn = L.layerGroup().addTo(map);
let ground = null, shown = { key: null, day: null, stage: null, stops: new Set() };

function drawGround() {
  ground?.remove();
  ground = run.tiles && $("tiles").checked ? L.tileLayer(run.tiles, { maxZoom: 19 }).addTo(map) : null;
}

function drawRoute() {
  const view = state.map;
  if (!view) return;
  if (day && !view.days.includes(day)) day = 0;
  // A hidden map has no size to fit; opening the tab draws it.
  if ($("route").hidden || (shown.key === view.key && shown.day === day)) return;

  $("stage").textContent = STAGES[view.stage];
  $("days").replaceChildren(...(view.days.length > 1 ? [0, ...view.days] : []).map((n) =>
    el("button", { "aria-pressed": String(n === day), onclick: () => { day = n; drawRoute(); } }, n ? `Day ${n}` : "Whole trip")));
  $("profile").innerHTML = view.profiles[day] || ""; // drawn and escaped by the package
  map.invalidateSize({ animate: false }); // the profile takes its height from the map's

  drawn.clearLayers();
  for (const line of view.lines) {
    const faded = day && line.day !== day;
    L.polyline(line.points, {
      color: colour(line.day), weight: faded ? 2 : 4, opacity: faded ? 0.35 : 0.9,
      dashArray: view.stage === "proposed" ? "8 8" : null,
    }).addTo(drawn);
  }
  for (const place of view.settlements) {
    const named = place.rank !== "village";
    L.circleMarker([place.lat, place.lon], { radius: named ? 4 : 2.5, weight: 1, color: "#444", fillColor: "#fff", fillOpacity: 1 })
      .bindTooltip(label(place.name), { permanent: named, direction: "right", className: "name", pane: "names" }).addTo(drawn);
  }
  for (const night of view.nights) {
    L.marker([night.lat, night.lon], { icon: L.divIcon({ className: "night", iconSize: [14, 14] }), zIndexOffset: 500 })
      .bindTooltip(label(`Night ${night.day}: ${night.name}`), { permanent: true, direction: "right", className: "name strong" }).addTo(drawn);
  }
  const stops = new Set();
  for (const stop of view.stops) {
    const id = `${stop.day}|${stop.name}`;
    stops.add(id);
    if (day && stop.day !== day) continue;
    const size = day ? 24 : 14;
    const fresh = shown.key !== view.key && shown.stops.size > 0 && !shown.stops.has(id);
    const icon = L.divIcon({ className: `stop${fresh ? " new" : ""}`, iconSize: [size, size], html: day ? String(stop.number) : "" });
    const marker = L.marker([stop.lat, stop.lon], { icon, zIndexOffset: 1000, title: stop.name }).addTo(drawn);
    marker.getElement().style.background = colour(stop.day);
    marker.bindPopup(el("div", {}, el("strong", {}, stop.name), el("br"),
      [`day ${stop.day}`, `km ${stop.at_km.toFixed(1)}`, stop.arrival && `arrive ${stop.arrival.slice(0, 5)}`,
        stop.minutes != null && `${Math.round(stop.minutes)} min`, stop.kind].filter(Boolean).join(" · "),
      el("br"), stop.yours ? "You asked for this" : "Proposed by the planner"));
  }
  // The view moves for a new stage or day, never because a stop was added.
  if (shown.day !== day || shown.stage !== view.stage) {
    const points = view.lines.filter((l) => !day || l.day === day).flatMap((l) => l.points);
    if (points.length) map.fitBounds(L.latLngBounds(points), { padding: [24, 24], animate: false });
  }
  shown = { key: view.key, day, stage: view.stage, stops };
}

const label = (text) => el("span", {}, text);

// --- the report

function drawReport() {
  const tab = document.querySelector("[data-tab=report]");
  tab.disabled = !state.reports.length;
  tab.textContent = state.reports.length ? `Report (${state.reports.length})` : "Report";
  if (!state.reports.length) {
    version = null;
    if (!$("report").hidden) open("route");
    return;
  }
  const newest = state.reports.at(-1);
  if (version === null || !state.reports.includes(version) || newest !== drawReport.newest) show(newest);
  drawReport.newest = newest;
  $("versions").replaceChildren(...state.reports.map((n) =>
    el("button", { "aria-pressed": String(n === version), onclick: () => { show(n); drawReport(); } }, `Version ${n}`)));
}

function show(n) {
  if (n !== version) $("page").src = `/report/report-v${n}.html`;
  version = n;
}

// --- the debug view

let inspected = null;

async function inspect(message) {
  open("debug");
  if (inspected === message) return;
  inspected = message;
  const found = await get(`/api/debug/message/${message}`);
  if (inspected !== message) return;
  const fact = (name, value) => el("div", {}, el("dt", {}, name), el("dd", {}, value));
  const thousands = (n) => n.toLocaleString("en");
  $("debug").replaceChildren(
    el("h2", {}, message ? `After message ${message}` : "After the request"),
    el("blockquote", {}, found.rider),
    el("dl", {},
      fact("Turns", String(found.turns.length)),
      fact("Model time", lasted(found.model_s)), fact("Tool time", lasted(found.tool_s)),
      fact("Output tokens", thousands(found.output_tokens)), fact("Context tokens read", thousands(found.context_tokens)),
      ...Object.entries(found.labels).map(([name, n]) => fact(name, `${n} turns`)),
      ...(found.flags.length ? [fact("Beyond the question", found.flags.join(", "))] : [])),
    el("table", {},
      el("thead", {}, el("tr", {}, ...["Turn", "Label", "Step", "Calls", "Model", "Output"].map((h) => el("th", {}, h)))),
      el("tbody", {}, ...found.turns.map(turnRow))),
    el("details", {}, el("summary", {}, `${found.documents.length} documents written`),
      el("ul", {}, ...found.documents.map((path) => el("li", {}, path)))));
}

function turnRow(turn) {
  const row = el("tr", {},
    el("td", {}, el("button", { onclick: () => turnContent(row, turn.index) }, String(turn.index))),
    el("td", {}, turn.label), el("td", {}, turn.step),
    el("td", { class: "calls" }, ...turn.calls.map((c) => el("div", {}, short(c)))),
    el("td", { class: "n" }, lasted(turn.model_s)), el("td", { class: "n" }, turn.output_tokens.toLocaleString("en")));
  return row;
}

const short = (call) => {
  const text = call.replace(/^export PATH="[^"]*"\s*(&&|;)\s*/, "").replace(/^R=\S+?;?\s+/, "").replace(/^uv run /, "");
  return text.length > 110 ? `${text.slice(0, 109)}…` : text;
};

async function turnContent(row, number) {
  if (row.nextSibling?.classList?.contains("content")) return row.nextSibling.remove();
  const found = await get(`/api/debug/turn/${number}`);
  row.after(el("tr", { class: "content" }, el("td", { colspan: 6 },
    ...found.text.map((t) => el("pre", {}, t)),
    ...found.calls.flatMap((c) => [el("pre", {}, `${c.tool}\n${c.call}`), el("pre", {}, `→ ${c.result ?? "no result"}`)]))));
}

// --- tabs and playback

function open(name) {
  for (const tab of document.querySelectorAll("[data-tab]")) {
    tab.setAttribute("aria-selected", String(tab.dataset.tab === name));
    $(tab.dataset.tab).hidden = tab.dataset.tab !== name;
  }
  if (name === "route" && state) { map.invalidateSize({ animate: false }); drawRoute(); }
}

async function go(to) {
  index = Math.max(0, Math.min(run.moments.length - 1, to));
  const asked = ++wanted;
  $("at").value = index;
  const moment = run.moments[index];
  $("clock").textContent = clock(moment.offset_s);
  $("now").textContent = moment.label;
  history.replaceState(null, "", `#${index}`);
  const found = await get(`/api/state/${index}`);
  if (asked !== wanted) return; // a later step was asked for meanwhile
  state = found;
  drawChat(); drawRoute(); drawReport();
}

const message = (from, by) => {
  let i = from + by;
  while (run.moments[i] && run.moments[i].kind === "work") i += by;
  return run.moments[i] ? i : by > 0 ? run.moments.length - 1 : 0;
};

function play(on) {
  clearTimeout(playing);
  playing = null;
  $("play").textContent = on ? "⏸ Pause" : "▶ Play";
  if (!on) return;
  const wait = { rider: 1500, planner: 3000, work: 600 }[run.moments[index].kind];
  playing = setTimeout(async () => {
    await go(index + 1);
    if (playing !== null) play(index < run.moments.length - 1);
  }, wait);
}
const step = (to) => { play(false); go(to); };

document.querySelectorAll("[data-tab]").forEach((tab) => tab.addEventListener("click", () => {
  if (tab.dataset.tab === "debug") inspect(state.chat.findLast((i) => i.message != null)?.message ?? 0);
  else open(tab.dataset.tab);
}));
$("prev").onclick = () => step(index - 1);
$("next").onclick = () => step(index + 1);
$("prev-message").onclick = () => step(message(index, -1));
$("next-message").onclick = () => step(message(index, 1));
$("play").onclick = () => play(playing === null);
$("at").oninput = (event) => step(Number(event.target.value));
document.addEventListener("keydown", (event) => {
  if (event.target.closest("input, button, summary, a") && event.key === " ") return;
  if (event.target.id === "at" || event.target.closest(".leaflet-container")) return;
  const by = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
  if (by) step(event.shiftKey ? message(index, by) : index + by);
  else if (event.key === " ") play(playing === null);
  else return;
  event.preventDefault();
});
$("tiles").onchange = () => { localStorage.setItem("tiles", $("tiles").checked ? "on" : "off"); drawGround(); };

run = await get("/api/run");
$("run").textContent = run.run_id;
$("tiles").checked = localStorage.getItem("tiles") !== "off";
$("tiles-label").hidden = !run.tiles;
$("at").max = run.moments.length - 1;
$("ticks").replaceChildren(...run.moments.filter((m) => m.kind === "rider").map((m) =>
  el("i", { style: `left:${(100 * m.index) / (run.moments.length - 1)}%` })));
drawGround();
await go(Number(location.hash.slice(1)) || 0);
