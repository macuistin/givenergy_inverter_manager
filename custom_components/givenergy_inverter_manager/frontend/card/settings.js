// The Settings page: every switch, number and time that changes what the integration does,
// each with a line on what it does, and what changed in the last day.
import { esc } from "./data.js";

const SWITCH = "switch";
const NUMBER = "number";
const TIME = "time";

const GROUPS = [
  ["Tonight's charge", [
    ["charge_target_override_enabled", SWITCH, "Fixed target", "Charge to the number below tonight, instead of the plan."],
    ["charge_target_override", NUMBER, "Charge to", ""],
    ["skip_charge_override", SWITCH, "Skip tonight", "No grid charge tonight."],
  ]],
  ["Charge planning", [
    ["cheap_rate_floor_soc", NUMBER, "Cheap rate floor", "In the cheapest rate, top the battery up to this. 0 is off."],
    ["skip_charge_soc_threshold_pct", NUMBER, "Skip charge above", "Skip tonight's charge above this, if tomorrow looks sunny."],
    ["forecast_conservatism", NUMBER, "Forecast caution", "0 plans on the typical forecast, 1 on the low one."],
    ["charge_replan", SWITCH, "Re-plan overnight", "Work the target out again in the cheap window, three times at most."],
  ]],
  ["Hot water", [
    ["auto_immersion", SWITCH, "Use spare solar", "Spare solar goes to the water, only above both minimums below."],
    ["immersion_managed", SWITCH, "Heat now", "Heat to the target now. Turning it off holds the heater off for {cooldown} minutes."],
    ["immersion_schedule", SWITCH, "Scheduled heat", "Have the water hot by your ready times."],
    ["immersion_target_temp", NUMBER, "Heat to", ""],
    ["immersion_min_temp", NUMBER, "Never below", ""],
    ["immersion_hysteresis", NUMBER, "Restart drop", "How far the water falls below the target before it heats again."],
    ["surplus_divert_soc_pct", NUMBER, "Min battery", ""],
    ["surplus_divert_min_power_w", NUMBER, "Min spare solar", ""],
  ]],
  ["EV charger", [
    ["ev_charge_now", SWITCH, "Charge now", "Charge the car from the grid at any rate until you turn this off or unplug it."],
    ["ev_pause", SWITCH, "Pause", "Stop the charge, whatever the rate, until you turn this off or unplug the car."],
    ["ev_hold_battery", SWITCH, "Hold battery", "While the car charges from the house battery, pause the battery so the grid supplies it."],
    ["ev_start_time", TIME, "Charge starts", "The car charges from the grid between these two times every day, whatever the rate."],
    ["ev_end_time", TIME, "Charge ends", ""],
  ]],
  ["System", [
    ["dry_run", SWITCH, "Dry run", "Plan as normal but send nothing to the inverter, the immersion or the car."],
    ["verbose_logging", SWITCH, "Verbose logging", "Write the integration's decisions to the Home Assistant log."],
  ]],
];

export const SETTING_KEYS = GROUPS.flatMap(([, rows]) => rows.map(([key]) => key));

const UNSET = new Set(["unavailable", "unknown"]);

const decimals = (step) => String(step).split(".")[1]?.length ?? 0;

// The value one press of − or + gives, held inside the range of the number.
export function stepped(value, { min = 0, max = 100, step = 1 }, by) {
  const next = Math.min(max, Math.max(min, Number(value) + by * step));
  return Number(next.toFixed(decimals(step)));
}

export function shown(value, { unit_of_measurement: unit = "", step = 1 }) {
  if (UNSET.has(value)) return "–";
  const number = Number(value).toFixed(decimals(step));
  return unit === "%" ? `${number}%` : `${number} ${unit}`.trim();
}

// The changes of the last day, newest first. The first row of each history is where it began.
export function recentChanges(history, ids) {
  const out = [];
  for (const [key, id] of ids) {
    const rows = (history?.[id] ?? []).filter((r) => !UNSET.has(r.s));
    for (let i = 1; i < rows.length; i += 1) {
      if (rows[i].s !== rows[i - 1].s) out.push({ key, value: rows[i].s, at: (rows[i].lu ?? rows[i].lc) * 1000 });
    }
  }
  return out.sort((a, b) => b.at - a.at).slice(0, 12);
}

function control(kind, id, value, attributes, name) {
  const off = UNSET.has(value) ? "disabled" : "";
  const label = esc(name);
  const at = `data-set="${esc(id)}" ${off}`;
  if (kind === SWITCH) {
    return `<button class="switch" role="switch" aria-checked="${value === "on"}" aria-label="${label}" data-key="${esc(id)}" ${at}></button>`;
  }
  if (kind === TIME) {
    return `<input type="time" aria-label="${label}" value="${esc(String(value).slice(0, 5))}" data-key="${esc(id)}" ${at}>`;
  }
  const press = (by, sign, word) => `<button data-by="${by}" data-key="${esc(id)}:${by}" aria-label="${label}: ${word}" ${at}>${sign}</button>`;
  return `<div class="stepper">${press(-1, "−", "less")}<b>${esc(shown(value, attributes))}</b>${press(1, "+", "more")}</div>`;
}

function setting(view, [key, kind, name, help]) {
  const id = view.e[key];
  const state = view.hass.states[id];
  // An absent device has no state, so its rows are left out.
  if (!state) return "";
  const value = view.pending?.[id] ?? state.state;
  const words = help.replace("{cooldown}", view.cooldown);
  return `<div class="set"><div><b>${esc(name)}</b>${words ? `<span>${esc(words)}</span>` : ""}</div>${control(kind, id, value, state.attributes, name)}</div>`;
}

// A switch with its words, for a page that offers one of these controls. Left out while absent.
export const switchRow = (view, key, name, help) => setting(view, [key, SWITCH, name, help]);

const clockOf = (time) => new Date(time).toTimeString().slice(0, 5);

function changes(view) {
  const rows = GROUPS.flatMap(([, list]) => list).filter(([key]) => view.e[key]);
  const names = new Map(rows.map(([key, kind, name]) => [key, { kind, name }]));
  const found = recentChanges(view.history, rows.map(([key]) => [key, view.e[key]]));
  const lines = found.map(({ key, value, at }) => {
    const { kind, name } = names.get(key);
    const attributes = view.hass.states[view.e[key]]?.attributes ?? {};
    const words = kind === SWITCH ? (value === "on" ? "On" : "Off") : kind === TIME ? value.slice(0, 5) : shown(value, attributes);
    return `<div class="row"><span>${esc(clockOf(at))} · ${esc(name)}</span><b>${esc(words)}</b></div>`;
  });
  return `<section><h2>Changed in the last day</h2>${lines.join("") || '<p class="quiet">Nothing has changed.</p>'}</section>`;
}

export function settingsPage(view) {
  const cards = GROUPS.map(([title, rows]) => {
    const body = rows.map((row) => setting(view, row)).join("");
    return body ? `<section><h2>${esc(title)}</h2>${body}</section>` : "";
  });
  const error = view.error ? `<div class="need" role="alert"><p><b>That did not save.</b> ${esc(view.error)}</p></div>` : "";
  return `${error}<div class="settings">${cards.join("")}${changes(view)}</div>`;
}
