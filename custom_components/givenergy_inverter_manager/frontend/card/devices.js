// The Hot water and EV charger pages.
import { attr, clock, dayStart, esc, fixed, money, num, points, sentence, text } from "./data.js";
import { WIDE_WIDTH, WIDTH, bars, legend, lines, nice } from "./charts.js";
import { card, more, rich, row } from "./pages.js";
import { switchRow } from "./settings.js";

const WATER = "#f08a4b";
const LOWER = "#5b9fd6";
const LIMIT = "#999999";
const CHARGE = "#4fc3b0";
const COST = "#a995e8";
const DAY_MS = 86400000;
// Above this the heater or the charger is drawing power, not idling.
const FLOW_W = 50;

export const HOT_WATER = "immersion";
export const EV_CHARGER = "ev-charger";

// What each page reads: the entities it redraws for, those whose last day it charts, and those
// it totals by day for the last week.
export const DEVICE_PAGES = {
  [HOT_WATER]: {
    keys: ["immersion_water_temperature", "immersion_lower_water_temperature", "immersion_power", "immersion_today", "immersion_cost_today", "immersion_savings_today", "immersion_divert_reason", "immersion_target_temp", "immersion_min_temp", "auto_immersion", "immersion_schedule", "water_heating_cheapest_source", "water_heating_ready_by_trigger", "water_heating_low_water_trigger"],
    history: ["immersion_water_temperature", "immersion_lower_water_temperature", "immersion_power"],
    daily: ["immersion_today", "immersion_cost_today"],
  },
  [EV_CHARGER]: {
    keys: ["ev_power", "ev_charger_state", "ev_charging_source", "ev_solar_surplus_available", "ev_protection_reason", "ev_charge_now", "ev_pause", "ev_session_energy", "ev_session_cost", "ev_charging_plan", "ev_charging_window", "zappi_today", "zappi_cost_today", "car_plug_status", "car_battery_level", "car_charging_power", "car_at_home"],
    history: ["ev_power"],
    daily: ["zappi_today", "zappi_cost_today"],
  },
};

const full = (hass, id) => attr(hass, id, "full_text") ?? text(hass, id);

// The water in a sentence, and whether the heater is on and why.
export function waterWords({ temperature, target, power, reason }) {
  if (temperature === null) return reason ?? "";
  const reached = target !== null && temperature >= target ? ", at its target" : "";
  const heater = power === null ? "" : power > 0 ? " Heating now." : " Heater off.";
  const why = reason && !reason.includes("already at") ? ` ${reason}` : "";
  return `Water at ${temperature.toFixed(1)} °C${reached}.${heater}${why}`;
}

// Whether the car is charging, and from what. A car that is not plugged in is disconnected.
export function chargerWords({ power, state, source, surplus }) {
  const now = (state ?? "").toLowerCase();
  if (now === "offline") return "Charger not responding. It may have no power or have lost its connection. Check its supply and its network.";
  const plugged = !["disconnected", "unknown", "unavailable"].includes(now);
  let words;
  if (power > FLOW_W) words = `Charging at ${(power / 1000).toFixed(1)} kW${source ? ` from ${source.toLowerCase()}` : ""}.`;
  else words = plugged ? `Not charging. The charger is ${now || "idle"}.` : "Not charging. The car is disconnected.";
  if (!surplus) return words;
  if (plugged) return `${words} Spare solar: ${surplus.toLowerCase()}.`;
  return `${words} ${surplus === "Available" ? "Spare solar is available and would go to the car once it is plugged in." : "There is no spare solar for it right now."}`;
}

// The integration's markdown pipe table as an HTML table, or its sentence.
export function pipeTable(value) {
  const rows = String(value ?? "").split("\n").filter((line) => line.startsWith("|"));
  if (rows.length < 2) return value ? `<p class="quiet">${esc(value)}</p>` : "";
  const cells = (line) => line.split("|").slice(1, -1).map((cell) => esc(cell.trim()));
  const body = rows.filter((line) => !/^[|\s:-]+$/.test(line)).map((line, i) => `<tr>${cells(line).map((c) => (i ? `<td>${c}</td>` : `<td><b>${c}</b></td>`)).join("")}</tr>`);
  return `<table>${body.join("")}</table>`;
}

const figures = (items) => {
  const shown = items.filter(([, value]) => value !== null && value !== "–");
  return shown.length ? `<div class="figures">${shown.map(([label, value]) => `<div><span>${esc(label)}</span><b>${esc(value)}</b></div>`).join("")}</div>` : "";
};

const watts = (hass, id) => (num(hass, id) === null ? null : fixed(num(hass, id), 0, " W"));

// The last day of each series, as one chart over time.
function dayChart(view, series, unit, width = WIDTH) {
  const to = view.now.getTime();
  const from = to - DAY_MS;
  const drawn = series
    .map(([name, id, colour, style]) => {
      const flat = style === "dashed" ? num(view.hass, id) : null;
      // A sensor that has not changed all day has one point, so it is drawn to now.
      const changes = points(view.history?.[id]);
      // Power holds until it changes, so it is drawn in steps rather than slopes.
      const seen = style === "area" ? changes.flatMap((p, i) => (i ? [[p[0], changes[i - 1][1]], p] : [p])) : changes;
      const rows = flat === null ? (seen.length ? [...seen, [to, seen.at(-1)[1]]] : []) : [[from, flat], [to, flat]];
      return { name, colour, points: rows, dashed: style === "dashed", area: style === "area" };
    })
    .filter((line) => line.points.length > 1);
  // A device that has not run would draw as an empty box.
  if (!drawn.some((line) => !line.dashed && line.points.some((p) => p[1] > 0))) return "";
  const top = nice(Math.max(1, ...drawn.flatMap((line) => line.points.map((p) => p[1]))));
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((at) => [at, at === 1 ? "Now" : clock(from + at * DAY_MS)]);
  return lines(drawn, { from, to, top, unit, ticks, width }) + (drawn.length > 1 ? legend(drawn.map((line) => [line.name, line.colour])) : "");
}

// The last seven days of a daily total, one bar each.
function week(view, id, unit, colour, words) {
  const values = view.daily?.values?.[id];
  if (!values) return "";
  if (![...values.values()].some((v) => v > 0)) return '<p class="quiet">Nothing in the last 7 days.</p>';
  const first = dayStart(view.now).getTime();
  const days = Array.from({ length: 7 }, (_, i) => dayStart(first - (6 - i) * DAY_MS + DAY_MS / 2).getTime());
  const name = (day) => new Date(day).toLocaleDateString(undefined, { weekday: "short" });
  const columns = days.map((day) => ({ tip: `${name(day)}: ${words(values.get(day) ?? 0)}`, stacks: [[{ v: values.get(day) ?? 0, colour }]] }));
  return bars(columns, { unit, ticks: days.map((day, i) => [(i + 0.5) / 7, name(day)]) });
}

const weekCards = (view, energy, cost, label) =>
  card(`${label}, last 7 days`, week(view, energy, "kWh", CHARGE, (v) => `${v.toFixed(1)} kWh`)) +
  card("Cost, last 7 days", week(view, cost, view.symbol, COST, (v) => money(view.symbol, v)));

function waterNow(view) {
  const { hass, e, symbol } = view;
  const temperature = num(hass, e.immersion_water_temperature);
  const heater = num(hass, e.immersion_power);
  const words = waterWords({ temperature, target: num(hass, e.immersion_target_temp), power: heater, reason: full(hass, e.immersion_divert_reason) });
  const today = figures([
    ["Heater", watts(hass, e.immersion_power)],
    ["Heated today", num(hass, e.immersion_today) === null ? null : fixed(num(hass, e.immersion_today), 1, " kWh")],
    ["Cost today", money(symbol, num(hass, e.immersion_cost_today))],
    ["Saved by solar", money(symbol, num(hass, e.immersion_savings_today))],
  ]);
  const wide = view.narrow ? WIDTH : WIDE_WIDTH;
  const temperatures = dayChart(view, [
    ["Water", e.immersion_water_temperature, WATER],
    ["Lower", e.immersion_lower_water_temperature, LOWER],
    ["Heat to", e.immersion_target_temp, LIMIT, "dashed"],
    ["Never below", e.immersion_min_temp, LIMIT, "dashed"],
  ], "°C", wide);
  const power = dayChart(view, [["Heater", e.immersion_power, WATER, "area"]], "W", wide);
  const body = (words ? `<p class="lead">${esc(words)}</p>` : "") + today + temperatures + power;
  return card("Hot water", body, true);
}

function waterPlan(view) {
  const { hass, e } = view;
  const planned = text(hass, e.immersion_schedule) === "on" ? attr(hass, e.immersion_water_temperature, "planned_heating") : null;
  const source = e.water_heating_cheapest_source;
  const schedule = attr(hass, source, "alt_schedule_suggestion");
  const triggers = [["Ready-by start", e.water_heating_ready_by_trigger], ["Low water", e.water_heating_low_water_trigger]]
    .map(([name, id]) => row(name, text(hass, id) === null ? null : text(hass, id) === "start_now" ? "Start now" : sentence(text(hass, id))))
    .join("");
  const body = [planned, attr(hass, source, "suggestion"), schedule].filter(Boolean).map((line) => rich(line)).join("") + triggers;
  return card("Plan", body);
}

function waterSettings(view) {
  const { hass, e } = view;
  const degrees = (id) => (num(hass, id) === null ? null : fixed(num(hass, id), 0, " °C"));
  const on = (id) => (text(hass, id) === null ? null : sentence(text(hass, id)));
  const body = row("Use spare solar", on(e.auto_immersion)) + row("Scheduled heat", on(e.immersion_schedule)) + row("Heat to", degrees(e.immersion_target_temp)) + row("Never below", degrees(e.immersion_min_temp));
  return body.trim() ? card("Settings in force", body + more("Change them in Settings", view.hass.user?.is_admin ? view.paths.settings : null)) : "";
}

const orEmpty = (body) => body || '<p class="quiet">Nothing to show yet.</p>';

export const hotWaterPage = (view) => orEmpty(waterNow(view) + waterPlan(view) + waterSettings(view) + weekCards(view, view.e.immersion_today, view.e.immersion_cost_today, "Heated"));

// Charge now and Pause, to every user and only while a car is plugged in.
function chargerControls(view) {
  const state = view.hass.states[view.e.ev_charger_state]?.state;
  if (!state || ["disconnected", "unknown", "unavailable", "offline"].includes(state.toLowerCase())) return "";
  return (
    switchRow(view, "ev_charge_now", "Charge now", "Charge the car from the grid at any rate until you turn this off or unplug it.") +
    switchRow(view, "ev_pause", "Pause", "Stop the charge, whatever the rate, until you turn this off or unplug the car.")
  );
}

function chargerNow(view) {
  const { hass, e, symbol } = view;
  if (!hass.states[e.ev_charger_state] && !hass.states[e.ev_power]) return "";
  const words = chargerWords({ power: num(hass, e.ev_power), state: text(hass, e.ev_charger_state), source: text(hass, e.ev_charging_source), surplus: text(hass, e.ev_solar_surplus_available) });
  const window = text(hass, e.ev_charging_window);
  const plan = full(hass, e.ev_charging_plan);
  const reason = full(hass, e.ev_protection_reason);
  const today = figures([
    ["This charge", num(hass, e.ev_session_energy) === null ? null : fixed(num(hass, e.ev_session_energy), 1, " kWh")],
    ["Its cost", money(symbol, num(hass, e.ev_session_cost))],
    ["Today", num(hass, e.zappi_today) === null ? null : fixed(num(hass, e.zappi_today), 1, " kWh")],
    ["Cost today", money(symbol, num(hass, e.zappi_cost_today))],
  ]);
  const head = (window ? `<p><b>Charging window: ${esc(window)}</b></p>` : "") + (plan ? rich(plan) : "");
  return card("EV charger", `<p class="lead">${esc(words)}</p>${reason ? `<p class="quiet">${esc(reason)}</p>` : ""}${head}${today}${chargerControls(view)}`, true);
}

function carCard(view) {
  const { hass, e } = view;
  const level = num(hass, e.car_battery_level);
  const body =
    row("Plug", text(hass, e.car_plug_status) === null ? null : sentence(text(hass, e.car_plug_status))) +
    row("Battery", level === null ? null : `${level}%`) +
    row("Car power", watts(hass, e.car_charging_power)) +
    row("Location", text(hass, e.car_at_home) === null ? null : sentence(text(hass, e.car_at_home)));
  return card("Your car", body);
}

export function evPage(view) {
  const { hass, e } = view;
  const chart = dayChart(view, [["Charge power", e.ev_power, CHARGE, "area"]], "W");
  const power = chart || (view.history?.[e.ev_power] ? '<p class="quiet">No charging in the last 24 hours.</p>' : "");
  return orEmpty(
    chargerNow(view) +
      card("Charge power, last 24 hours", power) +
      carCard(view) +
      weekCards(view, e.zappi_today, e.zappi_cost_today, "Charged") +
      card("Recent charges", pipeTable(attr(hass, e.ev_session_cost, "recent_table")), true),
  );
}
