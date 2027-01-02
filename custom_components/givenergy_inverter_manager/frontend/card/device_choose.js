// The screen that chooses devices: which are counted, their names and sensors, what each one is
// and what is shown with it. The list is the Energy dashboard's, so a device is added once and
// both show it. Only an administrator can open it.
import { esc } from "./data.js";
import { card } from "./pages.js";

const KIND_NAMES = {
  charger: "Car charger", water: "Water heater", heat: "Heating or heat pump", store: "Storage heater", bike: "E-bike or scooter charger", pool: "Pool pump or heater", tub: "Hot tub", dry: "Dehumidifier", cool: "Air conditioning", fridge: "Fridge or freezer", washer: "Washing machine", dryer: "Tumble dryer", dish: "Dishwasher", cook: "Cooking", tv: "TV and entertainment", desk: "Computer or desk", fan: "Fan", vent: "Ventilation that is always on", net: "Internet box, network or server", light: "Lighting", other: "Something else",
};
const ROLE_NAMES = { status: "Status", power: "Power", left: "Time left", temperature: "Temperature", target: "Temperature it is set to", freezer: "Freezer temperature" };
const HOURS = Array.from({ length: 24 }, (_, hour) => `${String(hour).padStart(2, "0")}:00`);

const button = (label, attrs, solid = false) => `<button class="chip" ${attrs} ${solid ? 'aria-pressed="true"' : ""}>${esc(label)}</button>`;
const change = (label, what, device, solid = false, more = "") => button(label, `data-change="${what}" data-device="${esc(device)}" ${more}`, solid);

const select = (label, field, device, options, extra = "") =>
  `<label class="field"><span>${esc(label)}</span><select data-field="${field}" data-device="${esc(device)}" ${extra}>${options
    .map(([value, words, chosen]) => `<option value="${esc(value)}" ${chosen ? "selected" : ""}>${esc(words)}</option>`)
    .join("")}</select></label>`;

const title = (group) => `<div><b>${esc(group.name)}</b><span>${esc(group.area)}</span></div>`;

const fresh = (group) => `<div class="set">${title(group)}<div class="chips">${change("Leave out", "leave", group.id)}${change("Add", "take", group.id, true)}</div></div>`;
const out = (group) => `<div class="set">${title(group)}${change("Add back", "take", group.id)}</div>`;

// The devices one sensor can be said to be measured inside: any other counted sensor that is not
// itself measured inside it.
function holders(groups, sensor) {
  const all = groups.flatMap((g) => g.sensors.filter((s) => s.listed));
  const inside = (one) => {
    for (let at = one, n = 0; at && n < all.length; n += 1, at = all.find((s) => s.id === at.inside)) if (at.id === sensor.id) return true;
    return false;
  };
  return all.filter((one) => !inside(one));
}

function sensorRows(group) {
  return group.sensors
    .map((s) => `<div class="set"><div><span>${esc(s.short)}</span></div>${s.on ? change("Don't count", "hide", s.id) : change("Count", s.listed ? "show" : "add", s.id, true)}</div>`)
    .join("");
}

function carChoice(list, sensor) {
  const mine = new Set(sensor.look.cars.map((car) => car.id));
  const free = list.cars.filter((car) => !mine.has(car.id));
  const found = free.filter((car) => car.car);
  const rows = [
    ...sensor.look.cars.map((car) => `<div class="set"><div><b>${esc(car.name)}</b></div>${change("Take away", "car", sensor.id, false, `data-entity="${esc(car.id)}" data-here="0"`)}</div>`),
    ...found.map((car) => `<div class="set"><div><b>${esc(car.name)}</b><span>Found in your home</span></div>${change("Add", "car", sensor.id, true, `data-entity="${esc(car.id)}" data-here="1"`)}</div>`),
  ].join("");
  const others = free.filter((car) => !car.car);
  const more = others.length ? select("Add a car by its battery level", "car", sensor.id, [["", "Choose one", true], ...others.map((car) => [car.id, car.name])]) : "";
  return `<h3>Cars that charge here</h3>${rows}${more}<p class="quiet">A car has no cost of its own, so nothing is counted twice.</p>`;
}

function awakeChoice(sensor) {
  const [from, to] = sensor.look.awake;
  const any = from === to;
  const pick = (label, field, now) => select(label, field, sensor.id, [["", "Any time", any], ...[...new Set([...HOURS, now])].sort().map((time) => [time, time, !any && time === now])], `data-awake="${esc(sensor.look.awake.join("|"))}"`);
  return `<h3>Suggest times between</h3><div class="pair">${pick("From", "awake-from", from)}${pick("To", "awake-to", to)}</div><p class="quiet">Fire services advise against running these while you sleep, so the hours begin as the ones you are likely up.</p>`;
}

// What a counted sensor is, and what is shown with it.
function lookRows(list, sensor) {
  const kind = list.kinds[sensor.look.kind];
  const what = select("What is it?", "kind", sensor.id, Object.keys(list.kinds).map((key) => [key, KIND_NAMES[key] ?? key, key === sensor.look.kind]));
  const readings = kind.roles
    .map((role) => {
      const now = sensor.look.shows[role] ?? "";
      return select(ROLE_NAMES[role], `reading-${role}`, sensor.id, [["", "Nothing", !now], ...list.choices[role].map((one) => [one.id, one.name, one.id === now])]);
    })
    .join("");
  const carsHere = sensor.look.kind === "charger" ? carChoice(list, sensor) : "";
  return `${what}${carsHere}<h3>Also show</h3>${readings}<p class="quiet">These are filled in when they are found. A sensor from another device is fine.</p>${kind.awake ? awakeChoice(sensor) : ""}`;
}

function editor(list, group) {
  const counted = group.sensors.filter((s) => s.on);
  const each = counted
    .map((s) => {
      const name = `<label class="field"><span>Name</span><input type="text" maxlength="80" value="${esc(s.name)}" data-field="name" data-device="${esc(s.id)}"></label>`;
      const inside = holders(list.groups, s);
      const behind = s.inside || inside.length ? select("Is it measured inside another device?", "inside", s.id, [["", "No, on its own", !s.inside], ...inside.map((one) => [one.id, `Inside ${one.name}`, s.inside === one.id])]) : "";
      return `${name}${behind}${lookRows(list, s)}`;
    })
    .join("");
  const sensors = group.sensors.length > 1 ? `<p class="quiet">This device has ${group.sensors.length} sensors. Count more than one only when they measure different things.</p>${sensorRows(group)}` : "";
  return `<div class="opened">${sensors}${each}<div class="chips">${change("Leave this device out", "leave", group.id)}</div></div>`;
}

function counted(list, group, open) {
  return `<div class="set">${title(group)}${button(open ? "Close" : "Change", `data-edit="${esc(group.id)}" aria-expanded="${open}"`)}</div>${open ? editor(list, group) : ""}`;
}

export function chooser(view) {
  const list = view.list;
  const done = button("Done", "data-choose", true);
  if (!list) return card("Choose devices", `${done}<p class="quiet">${list === null ? "The list of devices could not be read." : "Reading the list…"}</p>`, true);
  const where = (name) => list.groups.filter((group) => group.where === name);
  const news = where("new");
  const inCosts = where("in");
  const left = where("out");
  const body = [
    done,
    `<p class="quiet">Add a device to see what it costs. Leave out the ones you don't need, and they count in the rest of the home.</p>`,
    news.length ? `<h3>New devices found: ${news.length}</h3>${news.map(fresh).join("")}` : "",
    `<h3>In your costs</h3>`,
    inCosts.length ? inCosts.map((g) => counted(list, g, view.editing === g.id)).join("") : `<p class="quiet">${list.groups.length ? "None yet. Add the ones you want to see." : "Home Assistant has no sensor yet that counts what a device uses."}</p>`,
    left.length ? `<details><summary>Left out: ${left.length}</summary>${left.map(out).join("")}</details>` : "",
    `<h3>Shared with the Energy dashboard</h3><p class="quiet">A device you add or rename here changes in Home Assistant's Energy dashboard too. Leaving one out changes nothing there.</p>`,
  ].join("");
  return card("Choose devices", body, true);
}
