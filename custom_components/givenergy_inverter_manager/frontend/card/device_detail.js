// What opens under a device on the Devices page: its advice, cars, what powered it, when it ran
// and its last runs. The figures and the advice come from the integration
// (`givenergy_inverter_manager/device_more`). What it is doing now is read from the entities it names.
import { attr, clock, esc, money, num, power, text } from "./data.js";
import { bars, lines } from "./charts.js";
import { COLOURS } from "./scene.js";
import { row } from "./pages.js";

export const SOURCES = { solar: "Solar", battery: "Battery", grid_cheap: "Cheap grid", grid_dear: "Dearer grid" };
export const SOURCE_COLOURS = { solar: COLOURS.solar, battery: COLOURS.battery, grid_cheap: COLOURS.grid, grid_dear: "#b4516b" };
const HOUR_COLOUR = "#5b9fd6";
const RUNNING_W = 10;

export const kwh = (value) => `${value.toFixed(value < 10 ? 2 : 1)} kWh`;

// One grid price all day has one colour of grid, so it is not called cheap.
export function sourceNames(costs) {
  const seen = new Set([costs.rest, ...costs.devices].flatMap((d) => d.sources.map((s) => s.from)));
  return seen.has("grid_cheap") && seen.has("grid_dear") ? SOURCES : { ...SOURCES, grid_cheap: "Grid", grid_dear: "Grid" };
}

export const shareBar = (device, label) =>
  `<div class="bar thin">${device.sources
    .map((s) => `<i style="width:${device.kwh ? (100 * s.kwh) / device.kwh : 0}%;background:${SOURCE_COLOURS[s.from]}" data-tip="${esc(`${label[s.from]} · ${kwh(s.kwh)}`)}"></i>`)
    .join("")}</div>`;

// What the device is doing, from its status and power readings, or "" when nothing here tells.
export function liveWords(hass, look) {
  const { status, power: meter, temperature, left } = look?.shows ?? {};
  const raw = num(hass, meter);
  const watts = raw === null ? null : raw * (attr(hass, meter, "unit_of_measurement") === "kW" ? 1000 : 1);
  const state = text(hass, status);
  const said = state ? hass.formatEntityState?.(hass.states[status]) ?? state : null;
  const doing = said ?? (watts === null ? null : watts >= RUNNING_W ? "On" : "Off");
  const reading = (id) => (num(hass, id) === null ? null : `${num(hass, id)} ${attr(hass, id, "unit_of_measurement") ?? ""}`.trim());
  const parts = [doing, reading(temperature), left && reading(left) && `${reading(left)} left`, watts !== null && watts >= RUNNING_W && power(watts)];
  return parts.filter(Boolean).join(" · ");
}

const day = (moment) => new Date(moment).toLocaleDateString(undefined, { day: "numeric", month: "short" });
const when = (moment) => `${day(moment)}, ${clock(new Date(moment).getTime())}`;
const clockOf = (minutes) => `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;

// The title of a piece of advice and what goes under it, or null for a kind this page does not know.
export function advised(tip, symbol, names = {}) {
  const saving = tip.saving ? money(symbol, tip.saving) : "";
  const paid = () => `${tip.count} of the last ${tip.of} runs were at a dearer time. They cost ${money(symbol, tip.paid)}, and would have cost ${saving} less.`;
  const known = {
    other_time: () => [tip.after ? `Start charging after ${clockOf(tip.at)}` : `Start it at about ${clockOf(tip.at)}`, paid(), tip.solar && "Your own solar is often spare then."],
    cheapest_hours: () => ["Run it in the cheapest hours of the day", paid(), tip.next && `The next good time to start is ${when(tip.next)}.`],
    left_on: () => ["Turn it off at night", `It stayed on for ${tip.count} of the last ${tip.of} nights. That cost ${saving}.`],
    standby: () => ["Switch it off at the plug", `It draws ${tip.watts} W when nobody uses it. That cost ${saving} in the last 10 days.`],
    uses_more: () => ["It uses more than it did", tip.percent === null ? `It took ${kwh(tip.kwh)} a day in the last week, and almost nothing in the weeks before.` : `It took ${kwh(tip.kwh)} a day in the last week, ${tip.percent}% more than in the weeks before.`],
    before_dear: () => [`Warm or cool the home a little before ${clockOf(tip.at)}`, "The dearer rate starts then, so it has less to do at that price."],
    steady: () => ["Nothing to change", "It uses about the same every day. A rise would show here, as it can mean a fault."],
    cheap_already: () => ["Nothing to change", "It already runs at your cheaper times."],
    short_runs: () => ["It starts and stops a lot", `It starts about ${tip.starts} times a day, for about ${tip.minutes} minutes each. Short runs use more and wear it out.`],
    tank_cools: () => [`The tank loses about ${tip.degrees} °C an hour`, "A thicker jacket on the tank, or lagging on the pipes beside it, keeps the heat in for longer."],
    dry_outside: () => ["Dry the washing outside", `No rain is forecast from ${when(tip.from)} to ${clock(new Date(tip.to).getTime())}.`],
    peak: () => names[tip.other] && [`Don't run it with ${names[tip.other]}`, "Running both together drew the most power this month."],
  }[tip.kind]?.();
  if (!known) return null;
  return { title: known[0], note: known.slice(1).filter(Boolean).join(" "), fine: ["steady", "cheap_already"].includes(tip.kind) };
}

const tipBox = (tip) => `<div class="advice ${tip.fine ? "ok" : ""}"><b>${esc(tip.title)}</b><p>${esc(tip.note)}</p></div>`;

function cars(device) {
  if (device.look.kind !== "charger") return "";
  if (!device.look.cars.length) return `<p class="quiet">Add your cars under Choose devices to see what each one cost.</p>`;
  const used = Object.fromEntries((device.cars ?? []).map((car) => [car.id, car]));
  const total = (key) => device.look.cars.reduce((sum, car) => sum + (used[car.id]?.[key] ?? 0), 0);
  const rows = device.look.cars.map((car) => row(`${car.name} (${kwh(used[car.id]?.kwh ?? 0)})`, money(device.symbol, used[car.id]?.cost ?? 0))).join("");
  const unknown = device.kwh - total("kwh");
  const lost = unknown > 0.05 ? row(`Not known which car (${kwh(unknown)})`, money(device.symbol, Math.max(0, device.cost - total("cost")))) : "";
  return `<h3>What each car took</h3>${rows}${lost}`;
}

function powered(device, label) {
  const rows = device.sources.map((s) => `<div class="row"><span><i class="dot" style="background:${SOURCE_COLOURS[s.from]}"></i>${esc(label[s.from])} <em>${esc(kwh(s.kwh))}</em></span><b>${esc(money(device.symbol, s.cost))}</b></div>`).join("");
  return `<h3>What powered it</h3>${shareBar(device, label)}${rows}`;
}

function ranAt(device) {
  if (!device.hours.some((value) => value > 0)) return "";
  const columns = device.hours.map((value, hour) => ({ tip: `${clockOf(hour * 60)} · ${kwh(value)}`, stacks: [[{ v: value, colour: HOUR_COLOUR }]] }));
  const ticks = [0, 6, 12, 18].map((hour) => [hour / 24, clockOf(hour * 60)]);
  return `<h3>When it ran</h3>${bars(columns, { unit: "kWh", ticks, height: 110 })}<p class="quiet">An average day, hour by hour.</p>`;
}

function warmth(more) {
  if (!more?.warm) return "";
  const from = Date.parse(more.warm.start);
  const points = more.warm.read.map(([at, value]) => [Date.parse(at), value]);
  const chart = lines([{ name: "Temperature", points, colour: "#e79a4a" }], { from, to: from + 86400000, top: Math.max(10, ...points.map(([, v]) => v)) + 5, unit: "°C", ticks: [0, 6, 12, 18].map((h) => [h / 24, clockOf(h * 60)]), height: 110 });
  const ran = more.warm.ran.map(([start, end]) => `${clock(Date.parse(start))}–${clock(Date.parse(end))}`).join(", ");
  return `<h3>Temperature today</h3>${chart}${ran ? `<p class="quiet">${esc(`It ran ${ran}.`)}</p>` : ""}`;
}

function runList(device, more) {
  if (!more.runs.length) return "";
  const rows = more.runs.map((run) => {
    const moved = run.from === undefined ? null : device.look.cars.length ? `${run.from}% to ${run.to}%` : `${run.from}° to ${run.to}°`;
    const whose = device.look.cars.length ? run.car ?? "Not known which car" : null;
    const under = [whose, moved, kwh(run.kwh)].filter(Boolean).join(" · ");
    return `<div class="row"><span>${esc(`${when(run.start)} – ${clock(Date.parse(run.end))}`)}<small>${esc(under)}</small></span><b>${esc(money(device.symbol, run.cost))}</b></div>`;
  });
  const title = { charger: "Last charges", water: "Last times it heated" }[device.look.kind] ?? "Last runs";
  return `<h3>${title}</h3>${rows.join("")}<p class="quiet">A run ends after half an hour of rest.</p>`;
}

// `device` is a row of the costs with the currency symbol. `more` is undefined while it is read.
export function detail(device, more, { label, days, names }) {
  const tips = (more?.tips ?? []).map((tip) => advised(tip, device.symbol, names)).filter(Boolean).map(tipBox).join("");
  const reading = more === undefined ? `<p class="quiet">Reading its runs…</p>` : more === null ? `<p class="quiet">Its runs could not be read.</p>` : "";
  const figures = row("A day", `${kwh(device.kwh / days)}, ${money(device.symbol, device.cost / days)}`) + (device.kwh > 0 ? row("Each kWh used cost", `${device.symbol}${(device.cost / device.kwh).toFixed(3)}`) : "") + row("Without solar and the battery", money(device.symbol, device.without));
  return `<div class="opened">${cars(device)}${tips}${powered(device, label)}${ranAt(device)}${warmth(more)}${more ? runList(device, more) : reading}${figures}</div>`;
}
