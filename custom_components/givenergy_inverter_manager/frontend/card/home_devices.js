// The Devices page: what each device of the home cost, with a row that opens for each one, and
// what they could save. Every figure comes from the integration (`givenergy_inverter_manager/devices`).
import { esc, money } from "./data.js";
import { bars, legend } from "./charts.js";
import { card } from "./pages.js";
import { chooser } from "./device_choose.js";
import { advised, detail, kwh, liveWords, shareBar, sourceNames } from "./device_detail.js";

export const DEVICES = "devices";
export const RANGES = [["today", "Today"], ["week", "7 days"], ["bill", "This bill"]];
const DEVICE_COLOUR = "#5b9fd6";
const REST_COLOUR = "#3a5a76";

const button = (label, attrs, on = false) =>
  `<button class="chip" ${attrs} ${on ? 'aria-pressed="true"' : ""}>${esc(label)}</button>`;

const chooseButton = (view, label = "Choose devices") => (view.admin ? `<button class="more" data-choose>${esc(label)}<span>›</span></button>` : "");

function dayByDay(view, costs) {
  if (costs.bars.length < 2) return "";
  const slot = (at) => costs.bars.find((bar) => bar.at === at);
  const name = (at) => (costs.slots === 24 ? `${String(at).padStart(2, "0")}:00` : new Date(Date.parse(costs.first) + at * 86400000).toLocaleDateString(undefined, { day: "numeric", month: "short" }));
  const columns = Array.from({ length: costs.slots }, (_, at) => {
    const bar = slot(at);
    const devices = Object.values(bar?.devices ?? {}).reduce((sum, v) => sum + v, 0);
    const rest = Math.max(0, (bar?.cost ?? 0) - devices);
    return { tip: `${name(at)} · ${money(view.symbol, bar?.cost ?? 0)}\nDevices ${money(view.symbol, devices)}`, stacks: [[{ v: devices, colour: DEVICE_COLOUR }, { v: rest, colour: REST_COLOUR }]] };
  });
  const ticks = [[0, name(0)], [1, name(costs.slots - 1)]];
  return `<h3>${costs.slots === 24 ? "Hour by hour" : "Day by day"}</h3>${bars(columns, { unit: view.symbol, ticks, height: 130 })}${legend([["Your devices", DEVICE_COLOUR], ["Everything else", REST_COLOUR]])}`;
}

function entry(view, device, shared) {
  const { label } = shared;
  const open = view.open === device.id;
  const live = device.look ? liveWords(view.hass, device.look) : "Everything without its own meter";
  const icon = `<ha-icon icon="${esc(device.look?.icon ?? "mdi:home-lightning-bolt")}" aria-hidden="true"></ha-icon>`;
  const head = `<span class="face">${icon}</span><span class="who"><b>${esc(device.name)}</b><small>${esc(live)}</small></span><span class="sum"><b>${esc(money(view.symbol, device.cost))}</b><small>${esc(kwh(device.kwh))}</small></span>`;
  // The rest of the home has no readings or runs of its own, so it does not open.
  const front = device.look
    ? `<button class="device" data-key="open-${esc(device.id)}" data-open="${esc(device.id)}" aria-expanded="${open}">${head}<span class="chev">${open ? "▾" : "›"}</span></button>`
    : `<div class="device">${head}</div>`;
  const inside = open ? detail({ ...device, symbol: view.symbol }, view.more?.[device.id], shared) : "";
  return `${front}${shareBar(device, label)}${inside}`;
}

function costCard(view) {
  const { devices, symbol } = view;
  const ranges = `<div class="chips">${RANGES.map(([key, name]) => button(name, `data-range="${key}"`, key === view.range)).join("")}</div>`;
  const costs = devices?.costs;
  if (devices === undefined) return card("What each device cost", `${ranges}<p class="quiet">Reading the figures…</p>`, true);
  if (devices === null) return card("What each device cost", `${ranges}<p class="quiet">The figures could not be read.</p>`, true);
  if (!devices.listed) return card("What each device cost", `<p class="quiet">Choose your smart plugs and other device meters, and each one gets its own cost here.</p>${chooseButton(view, "Choose your devices")}`, true);
  if (!costs) return card("What each device cost", `${ranges}<p class="quiet">Nothing was recorded over these days.</p>${chooseButton(view)}`, true);
  const label = sourceNames(costs);
  const total = `<p class="total"><b>${esc(money(symbol, costs.cost))}</b> <span>${esc(kwh(costs.kwh))} used</span></p><p class="quiet">${esc(`It would have been ${money(symbol, costs.without)} without solar and the battery.`)}</p>`;
  const shared = { label, days: costs.days, names: Object.fromEntries(costs.devices.map((d) => [d.id, d.name])) };
  const rows = [...costs.devices].sort((a, b) => b.cost - a.cost).map((d) => entry(view, d, shared)).join("");
  const rest = entry(view, { ...costs.rest, id: "rest", name: "Rest of the home" }, shared);
  const unpriced = costs.unpriced > 0.05 ? `<p class="quiet">${esc(kwh(costs.unpriced))} from the battery has no known cost and counts as free.</p>` : "";
  const note = `<p class="quiet">Energy only. The standing charge is not shared between devices.</p>`;
  return card("What each device cost", ranges + total + dayByDay(view, costs) + rows + rest + unpriced + note + chooseButton(view), true);
}

// The biggest saving of each device. A press opens the device.
function saveCard(view) {
  const rows = (view.ways ?? []).map((way) => ({ way, tip: advised(way, view.symbol) })).filter((r) => r.tip);
  if (!rows.length) return "";
  const total = rows.reduce((sum, { way }) => sum + way.saving, 0);
  const list = rows.map(({ way, tip }) => `<button class="device" data-open="${esc(way.id)}"><span class="face"><ha-icon icon="${esc(way.icon)}" aria-hidden="true"></ha-icon></span><span class="who"><b>${esc(way.name)}</b><small>${esc(tip.title)}</small></span><span class="sum good"><b>${esc(money(view.symbol, way.saving))}</b></span></button>`).join("");
  return card("What your devices could save", `<p class="quiet">${esc(`In the last 10 days you could have saved about ${money(view.symbol, total)}.`)}</p>${list}<p class="quiet">Worked out from when your devices ran, at the prices of the same days.</p>`, true);
}

export const homeDevicesPage = (view) => (view.choosing && view.admin ? chooser(view) : costCard(view) + saveCard(view));
