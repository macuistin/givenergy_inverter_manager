// The Devices page: what each device of the home cost, and which devices are counted. Every
// figure comes from the integration (`givenergy_inverter_manager/devices`). The list to choose
// from is the Energy dashboard's, so a device is added once and both show it.
import { esc, money } from "./data.js";
import { COLOURS } from "./scene.js";
import { card, row } from "./pages.js";

export const DEVICES = "devices";
export const RANGES = [["today", "Today"], ["week", "7 days"], ["bill", "This bill"]];
const SOURCES = { solar: "Solar", battery: "Battery", grid_cheap: "Cheap grid", grid_dear: "Dearer grid" };
const SOURCE_COLOURS = { solar: COLOURS.solar, battery: COLOURS.battery, grid_cheap: COLOURS.grid, grid_dear: "#b4516b" };

const button = (label, attrs, on = false) =>
  `<button class="chip" ${attrs} ${on ? 'aria-pressed="true"' : ""}>${esc(label)}</button>`;

const kwh = (value) => `${value.toFixed(value < 10 ? 2 : 1)} kWh`;

// One grid price all day has one colour of grid, so it is not called cheap.
function names(costs) {
  const seen = new Set([costs.rest, ...costs.devices].flatMap((d) => d.sources.map((s) => s.from)));
  return seen.has("grid_cheap") && seen.has("grid_dear") ? SOURCES : { ...SOURCES, grid_cheap: "Grid", grid_dear: "Grid" };
}

function bar(device, label) {
  const parts = device.sources
    .map((s) => `<i style="width:${device.kwh ? (100 * s.kwh) / device.kwh : 0}%;background:${SOURCE_COLOURS[s.from]}" data-tip="${esc(`${label[s.from]} · ${kwh(s.kwh)}`)}"></i>`)
    .join("");
  return `<div class="bar thin">${parts}</div>`;
}

const entry = (name, device, symbol, label) =>
  `<div class="row"><span>${esc(name)}<small>${esc(kwh(device.kwh))}</small></span><b>${esc(money(symbol, device.cost))}</b></div>${bar(device, label)}`;

function costCard(view) {
  const { devices, symbol } = view;
  const ranges = `<div class="chips">${RANGES.map(([key, name]) => button(name, `data-range="${key}"`, key === view.range)).join("")}</div>`;
  const costs = devices?.costs;
  if (devices === undefined) return card("What each device cost", `${ranges}<p class="quiet">Reading the figures…</p>`, true);
  if (devices === null) return card("What each device cost", `${ranges}<p class="quiet">The figures could not be read.</p>`, true);
  if (!devices.listed) return card("What each device cost", `<p class="quiet">No devices are counted yet. Add them under Choose devices, or on the Energy dashboard.</p>`, true);
  if (!costs) return card("What each device cost", `${ranges}<p class="quiet">Nothing was recorded over these days.</p>`, true);
  const label = names(costs);
  const rows = [...costs.devices].sort((a, b) => b.cost - a.cost).map((d) => entry(d.name, d, symbol, label)).join("");
  const unpriced = costs.unpriced > 0.05 ? `<p class="quiet">${esc(kwh(costs.unpriced))} from the battery has no known cost and counts as free.</p>` : "";
  const note = `<p class="quiet">Energy only. The standing charge is not shared between devices.</p>`;
  return card("What each device cost", ranges + row("The whole home", money(symbol, costs.cost)) + rows + entry("Everything else", costs.rest, symbol, label) + unpriced + note, true);
}

const toggle = (label, change, device) => button(label, `data-change="${change}" data-device="${esc(device)}"`);

function group(found) {
  const counted = found.where === "in";
  const head = `<div class="set"><div><b>${esc(found.name)}</b><span>${esc([found.area, counted ? "Counted" : "Not counted"].filter(Boolean).join(" · "))}</span></div>${counted ? toggle("Leave out", "leave", found.id) : toggle("Count", "take", found.id)}</div>`;
  if (found.sensors.length < 2) return head;
  const sensors = found.sensors
    .map((s) => `<div class="set"><div><span>${esc(s.short)}</span></div>${s.on ? toggle("Hide", "hide", s.id) : toggle("Show", s.listed ? "show" : "add", s.id)}</div>`)
    .join("");
  return `${head}<details><summary>${found.sensors.length} sensors</summary>${sensors}</details>`;
}

function chooseCard({ groups }) {
  if (groups === undefined) return "";
  const body = groups === null ? `<p class="quiet">The list of devices could not be read.</p>` : groups.map(group).join("") || `<p class="quiet">No sensor here counts energy yet.</p>`;
  return card("Choose devices", `<p class="quiet">Devices counted here are the Energy dashboard's own list.</p>${body}`, true);
}

export const homeDevicesPage = (view) => costCard(view) + chooseCard(view);
