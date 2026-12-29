// Numbers and history for the card. Nothing here draws, so Node tests it as it stands.

export const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

// A state that reads as a number, or null for unknown, unavailable and text.
export function num(hass, entity) {
  const state = entity && hass.states[entity];
  if (!state || state.state === "") return null;
  const value = Number(state.state);
  return Number.isFinite(value) ? value : null;
}

export function text(hass, entity) {
  const value = entity && hass.states[entity]?.state;
  return value && !["unknown", "unavailable"].includes(value) ? value : null;
}

export const attr = (hass, entity, name) =>
  (entity && hass.states[entity]?.attributes?.[name]) ?? null;

export const money = (symbol, value) =>
  value === null ? "–" : `${value < 0 ? "-" : ""}${symbol}${Math.abs(value).toFixed(2)}`;

export const fixed = (value, places = 1, unit = "") =>
  value === null ? "–" : `${value.toFixed(places)}${unit}`;

export function power(watts) {
  if (watts === null) return "–";
  const size = Math.abs(watts);
  return size < 1000 ? `${Math.round(size)} W` : `${(size / 1000).toFixed(1)} kW`;
}

// Below this many watts a flow counts as nothing, so standby does not read as a source.
export const FLOW_W = 50;

// The sentence over the picture, from the live power. Grid is positive on import and
// battery positive while charging, as this integration publishes them.
export function headline({ solar, battery, grid, home }) {
  if (home === null) return "Waiting for the inverter";
  if (battery > FLOW_W && grid > FLOW_W) return "The grid is filling your battery";
  const sources = [
    ["Solar", solar ?? 0],
    ["The battery", Math.max(0, -(battery ?? 0))],
    ["The grid", Math.max(0, grid ?? 0)],
  ].sort((a, b) => b[1] - a[1]);
  if (sources[0][1] <= FLOW_W) return "Your home is quiet";
  return `${sources[0][0]} is running your home`;
}

export const hourStart = (date) => {
  const start = new Date(date);
  start.setMinutes(0, 0, 0);
  return start;
};

export const dayStart = (date) => {
  const start = new Date(date);
  start.setHours(0, 0, 0, 0);
  return start;
};

// What the car's pill says, from the car's plug or the charger's state. These arrive as words
// or keys such as not_plugged_in.
export const clock = (time) => new Date(time).toTimeString().slice(0, 5);

// The day and time of a moment in the replay, such as "Sat 10 Jan, 19:00".
export function stamp(time, language) {
  // Home Assistant's plain "en" would put the month first.
  const day = new Date(time).toLocaleDateString(language === "en" ? "en-GB" : language, { weekday: "short", day: "numeric", month: "short" });
  return `${day}, ${clock(time)}`;
}

// The minute a press of play starts from: where the slider was left, or the start of the day
// when the replay has finished or was never begun.
export function playFrom(replay, minute, max) {
  return replay === null || max - minute < 10 ? 0 : minute;
}

export function carWord(state) {
  if (!state) return null;
  return /not|dis|unplug|^off$/i.test(state) ? "Unplugged" : "Plugged in";
}

export const sentence = (value) => {
  const words = String(value ?? "").replace(/_/g, " ");
  return words ? words[0].toUpperCase() + words.slice(1) : null;
};

// One hour of the day: what ran the home from each source, and what went into the battery.
// Without a grid-to-battery counter, import above the home's use is taken as charging.
export function splitHour({ house, solar, discharge, imported, toBattery }) {
  const charged = toBattery ?? Math.max(0, imported - house);
  const grid = Math.max(0, imported - charged);
  const battery = Math.min(discharge, Math.max(0, house - grid));
  return { grid, battery, solar: Math.min(solar, Math.max(0, house - grid - battery)), charged };
}

// The rise of each counter in each bucket, from recorder statistics.
export function changesByStart(rows, startOf) {
  const out = new Map();
  for (const row of rows ?? []) {
    const key = startOf(new Date(row.start)).getTime();
    out.set(key, (out.get(key) ?? 0) + Math.max(0, row.change ?? 0));
  }
  return out;
}

export function hourlySplit(stats, ids, now) {
  const series = {};
  for (const [name, id] of Object.entries(ids)) {
    series[name] = id && stats[id] ? changesByStart(stats[id], hourStart) : null;
  }
  const first = dayStart(now).getTime();
  return Array.from({ length: 24 }, (_, hour) => {
    const key = first + hour * 3600000;
    const read = (name) => series[name]?.get(key) ?? 0;
    return splitHour({
      house: read("house"),
      solar: read("solar"),
      discharge: read("discharge"),
      imported: read("imported"),
      toBattery: series.toBattery ? read("toBattery") : null,
    });
  });
}

// History rows as [milliseconds, number], from the websocket's minimal answer.
export const points = (rows) =>
  (rows ?? [])
    .map((row) => [(row.lu ?? row.lc) * 1000, Number(row.s)])
    .filter(([time, value]) => Number.isFinite(time) && Number.isFinite(value));

// The last value at or before a time, or null before the first.
export function valueAt(series, time) {
  let low = 0;
  let high = series.length - 1;
  let found = null;
  while (low <= high) {
    const mid = (low + high) >> 1;
    if (series[mid][0] <= time) {
      found = series[mid][1];
      low = mid + 1;
    } else high = mid - 1;
  }
  return found;
}

// Where the battery heads overnight: flat to the sunrise-without-charge figure until the
// window opens, then up to the figure with the charge when it closes.
export function chargeProjection(now, soc, plan) {
  if (soc === null || !plan.start || !plan.end || plan.target === null) return [];
  const at = (clock) => {
    const [hours, minutes] = clock.split(":").map(Number);
    const date = new Date(now);
    date.setHours(hours, minutes, 0, 0);
    if (date <= now) date.setDate(date.getDate() + 1);
    return date.getTime();
  };
  const start = at(plan.start);
  let end = at(plan.end);
  if (end <= start) end += 86400000;
  const low = Math.min(soc, plan.floor ?? soc);
  return [[now.getTime(), soc], [start, low], [end, plan.target]];
}
