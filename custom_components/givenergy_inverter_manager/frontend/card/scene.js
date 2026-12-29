// The picture at the top: the house with what feeds it and what it feeds, live or replayed.
import { FLOW_W, esc, power } from "./data.js";

export const COLOURS = { solar: "#ffc857", battery: "#4fdcc0", grid: "#a995e8", water: "#ff8a6b" };

function flow(path, colour, on, reverse) {
  const base = `<path d="${path}" fill="none" stroke="${on ? colour : "#ffffff"}" stroke-opacity="${on ? 0.35 : 0.12}" stroke-width="4" stroke-linecap="round"/>`;
  if (!on) return base;
  return `${base}<path class="flow${reverse ? " back" : ""}" d="${path}" fill="none" stroke="${colour}" stroke-width="4" stroke-linecap="round" stroke-dasharray="2 16"/>`;
}

function pill(x, y, label, value, colour) {
  return `<g transform="translate(${x},${y})"><rect x="-46" y="-19" width="92" height="38" rx="10" fill="#07101f" fill-opacity=".74"/><text y="-4" text-anchor="middle" font-size="11" fill="#c3cee0">${esc(label)}</text><text y="12" text-anchor="middle" font-size="14" font-weight="700" fill="${colour}">${esc(value)}</text></g>`;
}

export const daylight = (hass, time) => {
  const sun = hass.states["sun.sun"];
  const hour = new Date(time).getHours();
  if (sun && Math.abs(Date.now() - time) < 900000) return sun.state === "above_horizon";
  return hour >= 8 && hour < 18;
};

export const sky = (day) => (day ? "linear-gradient(160deg,#2b76b6,#7fb7dd)" : "linear-gradient(160deg,#0b1630,#2a4576)");

function skyBodies(day) {
  if (day) return `<circle cx="345" cy="40" r="22" fill="#ffe28a"/>`;
  let stars = "";
  for (let i = 0; i < 44; i += 1) {
    stars += `<circle cx="${(i * 97) % 600}" cy="${((i * 53) % 120) + 8}" r="${i % 5 ? 0.8 : 1.4}" fill="#fff" opacity="${0.3 + (i % 4) * 0.15}"/>`;
  }
  return `${stars}<circle cx="455" cy="40" r="17" fill="#eef2f8"/><circle cx="447" cy="35" r="15" fill="#142446"/>`;
}

function ground(day) {
  return `<path d="M-900 205H0Q150 170 300 198T600 190H1500V300H-900Z" fill="${day ? "#4f8a6b" : "#12243f"}"/>
<path d="M-900 232H0Q180 210 360 228T600 224H1500V300H-900Z" fill="${day ? "#3c7256" : "#0d1a30"}"/>`;
}

function pylon(day) {
  return `<path stroke="${day ? "#eef3f8" : "#8fa0bd"}" stroke-width="3" fill="none" d="M40 228L62 92L84 228M48 180H76M53 148H71M36 112H88M42 92H82M48 180L71 148M76 180L53 148"/>`;
}

function house(day) {
  const window = day ? "#7fb0d6" : "#ffd479";
  return `<rect x="230" y="128" width="150" height="100" fill="${day ? "#f4efe6" : "#d9d3c8"}"/>
<path d="M214 132L305 62L396 132Z" fill="#7a5646"/>
<path d="M258 108L305 72L352 108Z" fill="#1d4f8f" stroke="#bcd6f5" stroke-width="2"/><path d="M282 90H328M305 72V108" stroke="#bcd6f5" stroke-width="1.5"/>
<rect x="246" y="148" width="34" height="30" fill="${window}"/><rect x="330" y="148" width="34" height="30" fill="${window}"/><rect x="291" y="180" width="28" height="48" fill="#3b5169"/>`;
}

function battery(soc) {
  const filled = 52 * Math.min(1, Math.max(0, (soc ?? 0) / 100));
  return `<g transform="translate(398,166)"><rect x="11" y="-7" width="14" height="7" fill="#e9eef5"/><rect width="36" height="62" rx="6" fill="#0c1526" stroke="#e9eef5" stroke-width="3"/><rect x="5" y="${57 - filled}" width="26" height="${filled}" rx="3" fill="${COLOURS.battery}"/></g>`;
}

const TANK = `<g transform="translate(470,158)"><rect width="34" height="70" rx="15" fill="#c9d2df"/><rect x="5" y="8" width="24" height="56" rx="11" fill="#f4c2b2"/><rect x="5" y="28" width="24" height="36" rx="10" fill="#ff8a6b"/></g>`;

const car = (here) =>
  `<g transform="translate(528,192)" opacity="${here ? 1 : 0.4}"><path d="M4 24Q6 10 20 8L28 0H48L58 10Q66 12 66 24V30H4Z" fill="#9fb0c8"/><circle cx="18" cy="31" r="7" fill="#0c1526"/><circle cx="52" cy="31" r="7" fill="#0c1526"/></g>`;

// live: {solar, battery, grid, home, soc, water, heater, ev, car}. A null water or car
// leaves that part of the picture out, for a home without the device.
export function scene(live, day) {
  const on = (watts) => watts !== null && Math.abs(watts) > FLOW_W;
  const charging = (live.battery ?? 0) > 0;
  const parts = [skyBodies(day), ground(day), pylon(day), house(day), battery(live.soc)];
  parts.push(flow("M84 214C140 248 190 248 250 228", COLOURS.grid, on(live.grid), (live.grid ?? 0) < 0));
  parts.push(flow("M305 108V180", COLOURS.solar, on(live.solar)));
  parts.push(flow("M340 228C360 240 385 236 398 214", COLOURS.battery, on(live.battery), !charging));
  if (live.water !== null) {
    parts.push(TANK, flow("M380 140C440 120 487 130 487 158", COLOURS.water, on(live.heater)));
    parts.push(pill(487, 132, on(live.heater) ? "Heating" : "Hot water", `${Math.round(live.water)} °C`, "#ffab92"));
  }
  if (live.car !== null) {
    parts.push(car(live.car !== "Unplugged"), pill(553, 250, "Car", on(live.ev) ? power(live.ev) : live.car, "#cdd8ea"));
  }
  parts.push(
    pill(62, 250, (live.grid ?? 0) < -FLOW_W ? "To grid" : "Grid", power(live.grid), "#c9bbf3"),
    pill(305, 40, "Solar", power(live.solar), COLOURS.solar),
    pill(416, 250, live.soc === null ? "Battery" : `${charging && on(live.battery) ? "Charging" : "Battery"} ${Math.round(live.soc)}%`, power(live.battery), COLOURS.battery),
    pill(305, 250, "Home", power(live.home), "#fff"),
  );
  return `<svg viewBox="0 0 600 270" preserveAspectRatio="xMaxYMax meet" role="img" aria-label="Power flowing between the grid, solar, the battery and your home">${parts.join("")}</svg>`;
}
