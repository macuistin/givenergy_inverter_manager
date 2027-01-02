// The five pages. Each takes what the card has read and returns HTML.
import { attr, chargeProjection, dayStart, esc, fixed, money, num, points, sentence, text } from "./data.js";
import { WIDE_WIDTH, WIDTH, bars, legend, lines, nice } from "./charts.js";
import { COLOURS } from "./scene.js";

const COST = "#5b9fd6";
const HOUSE = "#5b9fd6";

export const row = (label, value, tone = "") =>
  value === null || value === "–" ? "" : `<div class="row"><span>${esc(label)}</span><b class="${tone}">${esc(value)}</b></div>`;

export const more = (label, path) =>
  path ? `<button class="more" data-go="${esc(path)}">${esc(label)}<span>›</span></button>` : "";

export const card = (title, body, wide = false) =>
  body.trim() ? `<section class="${wide ? "wide" : ""}"><h2>${esc(title)}</h2>${body}</section>` : "";

const figures = (items) =>
  `<div class="figures">${items
    .filter(([, value]) => value !== null && value !== "–")
    .map(([label, value, colour]) => `<div><span>${esc(label)}</span><b style="color:${colour ?? "inherit"}">${esc(value)}</b></div>`)
    .join("")}</div>`;

const marks = (value) => value.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\*([^*\n]+)\*/g, "<em>$1</em>");

const cells = (line) => line.trim().split("|").slice(1, -1).map((cell) => cell.trim());

// A markdown pipe table as an HTML table, or its sentence. A "--:" column is right-aligned.
export function pipeTable(value) {
  const [head, rule, ...body] = String(value ?? "").split("\n").filter((line) => line.startsWith("|"));
  if (!rule) return value ? `<p class="quiet">${esc(value)}</p>` : "";
  const right = cells(rule).map((cell) => cell.endsWith(":"));
  const tr = (line, tag) =>
    `<tr>${cells(line).map((cell, i) => `<${tag}${right[i] ? ' class="num"' : ""}>${marks(esc(cell))}</${tag}>`).join("")}</tr>`;
  return `<table class="md">${tr(head, "th")}${body.map((line) => tr(line, "td")).join("")}</table>`;
}

// Text the integration built itself: tables it escaped or wrote in markdown, with bold and paragraphs.
export const rich = (value) =>
  String(value ?? "")
    .split(/\n{2,}/)
    .map((block) => {
      const start = block.trimStart();
      if (start.startsWith("<")) return block;
      return start.startsWith("|") ? pipeTable(start) : `<p>${marks(block)}</p>`;
    })
    .join("");

// The width to draw a full-width card's chart at. Narrow screens have one column.
const wide = (view) => (view.narrow ? WIDTH : WIDE_WIDTH);

const hours = (every = 6) =>
  Array.from({ length: 24 / every + 1 }, (_, i) => [(i * every) / 24, String((i * every) % 24).padStart(2, "0")]);

const dayName = (time) => new Date(time).toLocaleDateString(undefined, { day: "numeric", month: "short" });

export function hourChart({ split }, width = WIDTH) {
  if (!split) return `<p class="quiet">Reading today's figures…</p>`;
  const columns = split.map((h, i) => ({
    tip: `${String(i).padStart(2, "0")}:00 · solar ${h.solar.toFixed(1)}, battery ${h.battery.toFixed(1)}, grid ${h.grid.toFixed(1)}, into battery ${h.charged.toFixed(1)} kWh`,
    stacks: [[
      { v: h.solar, colour: COLOURS.solar },
      { v: h.battery, colour: COLOURS.battery },
      { v: h.grid, colour: COLOURS.grid },
      { v: h.charged, colour: COLOURS.grid, fade: true },
    ]],
  }));
  return (
    bars(columns, { unit: "kWh", ticks: hours(), width }) +
    legend([["Solar", COLOURS.solar], ["Battery", COLOURS.battery], ["Grid", COLOURS.grid], ["Into the battery", COLOURS.grid, true]])
  );
}

function todayCard(view, link) {
  const { hass, e, symbol } = view;
  const self = num(hass, e.self_sufficiency);
  return card(
    "Today, hour by hour",
    hourChart(view) +
      row("Your home used", fixed(num(hass, e.house_kwh_today), 1, " kWh")) +
      row("Run without the grid", self === null ? null : `${Math.round(self)}%`) +
      row("Spent today", money(symbol, num(hass, e.import_cost_today))) +
      (link ? more("See the whole day", view.paths.today) : ""),
  );
}

function tonight(view) {
  const { hass, e } = view;
  const target = num(hass, e.overnight_charge_target);
  return {
    target,
    skips: attr(hass, e.overnight_charge_target, "plan") === "skip",
    start: attr(hass, e.overnight_charge_window, "window_start"),
    end: attr(hass, e.overnight_charge_window, "window_end"),
    floor: num(hass, e.estimated_soc_at_sunrise),
  };
}

function planSentence(view) {
  const { hass, e, symbol } = view;
  const plan = tonight(view);
  if (plan.target === null) return `<p class="lead">${esc(text(hass, e.charge_plan) ?? "No plan yet")}</p>`;
  if (plan.skips) return `<p class="lead">No charge needed <b>tonight</b></p>`;
  const cost = num(hass, e.overnight_charge_cost);
  return `<p class="lead">Charging to <b>${Math.round(plan.target)}%</b>${plan.start ? `, ${esc(plan.start)} to ${esc(plan.end)}` : ""}${cost === null ? "" : `, for <b>${esc(money(symbol, cost))}</b>`}</p>`;
}

export function batteryChart(view, width = WIDTH) {
  const { hass, e, now, history } = view;
  const soc = num(hass, e.battery_soc);
  const past = points(history?.[e.battery_soc]);
  if (soc === null || past.length < 2) return "";
  const from = now.getTime() - 24 * 3600000;
  const to = now.getTime() + 14 * 3600000;
  const plan = tonight(view);
  const planned = plan.skips || plan.target === null ? [] : chargeProjection(now, soc, plan);
  const marks = [{ at: now.getTime(), value: soc, label: `Now ${Math.round(soc)}%` }];
  if (planned.length) marks.push({ at: planned[2][0], value: planned[2][1], label: `${Math.round(planned[2][1])}% by ${plan.end}` });
  const clock = (time) => new Date(time).toTimeString().slice(0, 5);
  return lines(
    [
      { name: "Battery", points: [...past.filter(([t]) => t >= from), [now.getTime(), soc]], colour: COLOURS.battery },
      { name: "Planned", points: planned, colour: COLOURS.battery, dashed: true },
    ],
    {
      from, to, top: 100, unit: "%", marks, width,
      band: planned.length ? [planned[1][0], planned[2][0]] : null,
      ticks: [[0, `${clock(from)} yesterday`], [24 / 38, "Now"], [1, clock(to)]],
    },
  );
}

function tonightCard(view, link) {
  const { hass, e } = view;
  const sunrise = num(hass, e.estimated_soc_at_sunrise);
  return card(
    "Tonight",
    planSentence(view) +
      batteryChart(view) +
      row("If you did not charge, at sunrise", sunrise === null ? null : `${Math.round(sunrise)}%`) +
      row("Overnight outlook", attr(hass, e.night_survival_confidence, "outlook")) +
      (link ? more("Why this plan", view.paths.plan) : ""),
  );
}

function billCard(view, link) {
  const { hass, e, symbol } = view;
  const paid = num(hass, e.accrued_bill);
  if (paid === null) return "";
  const ahead = num(hass, e.projected_bill);
  const without = num(hass, e.bill_without_solar);
  const days = num(hass, e.days_remaining_in_period);
  const top = Math.max(paid, ahead ?? 0, without ?? 0, 0.01);
  const bar = (parts) => `<div class="bar">${parts.map(([v, c, o]) => `<i style="width:${(100 * v) / top}%;background:${c};opacity:${o}"></i>`).join("")}</div>`;
  let body = bar([[paid, COST, 1], [Math.max(0, (ahead ?? paid) - paid), COST, 0.35]]);
  body += `<div class="row"><span>${esc(money(symbol, paid))} so far</span>${ahead === null ? "" : `<b>heading for ${esc(money(symbol, ahead))}</b>`}</div>`;
  if (without !== null) {
    body += bar([[without, "#ffb057", 0.6]]);
    body += row("Without solar and battery so far", money(symbol, without));
    body += row("Saved so far", money(symbol, without - paid), "good");
  }
  const rank = attr(hass, e.plan_rank, "summary");
  if (rank) body += `<p class="quiet">${esc(rank)}</p>`;
  return card(days === null ? "This bill" : `This bill, ${days} days left`, body + (link ? more("See every line of the bill", view.paths.bill) : ""));
}

function weatherRow(view) {
  const days = view.weather?.slice(0, 5) ?? [];
  if (!days.length) return "";
  return `<div class="figures">${days
    .map((d) => `<div><span>${esc(new Date(d.datetime).toLocaleDateString(undefined, { weekday: "short" }))}</span><b>${Math.round(d.temperature)}°</b><span>${esc(String(d.condition ?? "").replace(/-/g, " ").replace("partlycloudy", "partly cloudy"))}</span></div>`)
    .join("")}</div>`;
}

function tomorrowFigures(view) {
  const { hass, e, symbol } = view;
  const solar = num(hass, view.forecast) ?? attr(hass, e.tomorrow_outlook, "forecast_kwh");
  return figures([
    ["Solar expected", solar === null ? null : `${Number(solar).toFixed(1)} kWh`, "#d99a12"],
    ["Should cost", money(symbol, num(hass, e.tomorrow_outlook))],
  ]);
}

function tomorrowRows(view) {
  const { hass, e } = view;
  const low = attr(hass, view.forecast, "estimate10");
  const start = num(hass, e.estimated_soc_at_sunrise_with_charge);
  const imported = attr(hass, e.tomorrow_outlook, "import_kwh");
  return (
    row("On a dull day, at least", low === null ? null : `${Number(low).toFixed(1)} kWh`) +
    row("Battery at the start of the day", start === null ? null : `about ${Math.round(start)}%`) +
    row("From the grid", imported === null ? null : `${Number(imported).toFixed(1)} kWh`)
  );
}

const tomorrowCard = (view) =>
  card("Tomorrow", tomorrowFigures(view) + tomorrowRows(view) + more("See tomorrow", view.paths.tomorrow));

const deviceCards = (view) => {
  const { hass, e, symbol } = view;
  const water = num(hass, e.immersion_water_temperature);
  const heated = num(hass, e.immersion_today);
  const hot = water === null && heated === null ? "" : card(
    "Hot water",
    row("Water", fixed(water, 1, " °C")) + row("Heated today", fixed(heated, 1, " kWh")) +
      row("Cost today", money(symbol, num(hass, e.immersion_cost_today))) +
      `<p class="quiet">${esc(attr(hass, e.immersion_divert_reason, "full_text") ?? text(hass, e.immersion_divert_reason) ?? "")}</p>` +
      more("Hot water", view.paths.immersion),
  );
  const charger = text(hass, e.ev_charger_state);
  const ev = charger === null ? "" : card(
    "EV charger",
    row("Charger", sentence(charger)) + row("Charged today", fixed(num(hass, e.zappi_today), 1, " kWh")) +
      row("Cost today", money(symbol, num(hass, e.zappi_cost_today))) +
      row("Car battery", num(hass, e.car_battery_level) === null ? null : `${num(hass, e.car_battery_level)}%`) +
      more("EV charger", view.paths.ev),
  );
  return hot + ev;
};

export const nowPage = (view) =>
  todayCard(view, true) + tonightCard(view, true) + billCard(view, true) + tomorrowCard(view) + deviceCards(view);

function solarCurve(view) {
  const periods = attr(view.hass, view.todayForecast, "detailedForecast");
  const made = points(view.history?.[view.e.solar_power]).map(([t, v]) => [t, v / 1000]);
  if (!periods?.length && made.length < 2) return "";
  const from = dayStart(view.now).getTime();
  const to = from + 86400000;
  const forecast = (periods ?? []).map((p) => [new Date(p.period_start).getTime(), p.pv_estimate]);
  const top = nice(Math.max(0.5, ...forecast.map((p) => p[1]), ...made.map((p) => p[1])));
  return card(
    "Solar, predicted and produced",
    lines(
      [{ name: "Predicted", points: forecast, colour: "#ffe3a3", dashed: true }, { name: "Produced", points: made.filter(([t]) => t >= from), colour: COLOURS.solar, area: true }],
      { from, to, top, unit: "kW", ticks: hours() },
    ) + legend([["Predicted", "#ffe3a3"], ["Produced", COLOURS.solar]]),
  );
}

function dailyChart(view, series, unit, width = WIDTH) {
  const days = view.daily?.days ?? [];
  if (!days.length) return "";
  const columns = days.map((day) => {
    const values = series.map(([, id]) => view.daily.values[id]?.get(day) ?? 0);
    return {
      tip: `${dayName(day)} · ${series.map(([name], i) => `${name.toLowerCase()} ${values[i].toFixed(2)}`).join(", ")} ${unit}`,
      stacks: series.map(([, , colour], i) => [{ v: values[i], colour }]),
    };
  });
  const ticks = [[0, dayName(days[0])], [1, dayName(days.at(-1))]];
  return bars(columns, { unit, ticks, width }) + legend(series.map(([name, , colour]) => [name, colour]));
}

export function todayPage(view) {
  const { hass, e, symbol } = view;
  const share = (entity) => (num(hass, entity) === null ? null : `${Math.round(num(hass, entity))}%`);
  const week = dailyChart({ ...view, daily: view.daily && { ...view.daily, days: view.daily.days.slice(-7) } }, [["Solar", e.solar_today, COLOURS.solar]], "kWh");
  return (
    card("Today, hour by hour", hourChart(view, wide(view)), true) +
    card(
      "The day in numbers",
      row("Solar made", fixed(num(hass, e.solar_today), 1, " kWh")) +
        row("Your home used", fixed(num(hass, e.house_kwh_today), 1, " kWh")) +
        row("Imported", fixed(num(hass, e.import_today), 1, " kWh")) +
        row("Exported", fixed(num(hass, e.export_today), 1, " kWh")) +
        row("Run without the grid", share(e.self_sufficiency)) +
        row("Home use from solar", share(e.solar_share)) +
        row("Solar kept at home", share(e.self_consumption)),
    ) +
    card(
      "What it cost",
      row("House", money(symbol, num(hass, e.house_cost_today))) +
        row("Hot water", money(symbol, num(hass, e.immersion_cost_today))) +
        row("EV charger", money(symbol, num(hass, e.zappi_cost_today))) +
        row("Paid for imports", money(symbol, num(hass, e.import_cost_today))) +
        row("Earned for exports", money(symbol, num(hass, e.export_earnings_today)), "good"),
    ) +
    solarCurve(view) +
    card("Solar, last 7 days", week)
  );
}

export function tonightPage(view) {
  const { hass, e } = view;
  const reason = attr(hass, e.overnight_charge_reason, "full_text") ?? text(hass, e.overnight_charge_reason);
  const outlook = attr(hass, e.night_survival_confidence, "explanation");
  const on = (entity) => text(hass, entity) === "on";
  const inForce =
    (on(e.charge_target_override_enabled) ? row("Fixed target", fixed(num(hass, e.charge_target_override), 0, "%")) : "") +
    (on(e.skip_charge_override) ? row("Skip tonight", "on") : "") +
    (num(hass, e.cheap_rate_floor_soc) ? row("Cheap rate floor", fixed(num(hass, e.cheap_rate_floor_soc), 0, "%")) : "");
  const percent = (entity) => (num(hass, entity) === null ? null : `${Math.round(num(hass, entity))}%`);
  return (
    card(
      "Tonight",
      planSentence(view) + batteryChart(view, wide(view)) +
        row("Battery now", percent(e.battery_soc)) +
        row("If you did not charge, at sunrise", percent(e.estimated_soc_at_sunrise)) +
        row("At sunrise with tonight's charge", percent(e.estimated_soc_at_sunrise_with_charge)),
      true,
    ) +
    card("Why this plan", (reason ? `<p>${esc(reason)}</p>` : "") + (outlook ? `<p>${esc(outlook)}</p>` : "")) +
    card("Settings in force", inForce) +
    card(
      "Battery health",
      row("Cycles", fixed(num(hass, e.battery_cycles), 0)) + row("Life left", percent(e.battery_remaining_life)) +
        row("Days since full", fixed(num(hass, e.days_since_full_charge), 0)) +
        row("Inverter", fixed(num(hass, e.inverter_temperature), 1, " °C")),
    ) +
    card("Next few days", weatherRow(view))
  );
}

function forecastCurve(view) {
  const periods = attr(view.hass, view.forecast, "detailedForecast");
  if (!periods?.length) return "";
  const main = periods.map((p) => [new Date(p.period_start).getTime(), p.pv_estimate]);
  const dull = periods.map((p) => [new Date(p.period_start).getTime(), p.pv_estimate10 ?? p.pv_estimate]);
  const from = dayStart(main[0][0]).getTime();
  return card(
    "Solar through the day",
    lines(
      [{ name: "Forecast", points: main, colour: COLOURS.solar, area: true }, { name: "Dull day", points: dull, colour: "#ffe3a3", dashed: true }],
      { from, to: from + 86400000, top: nice(Math.max(0.5, ...main.map((p) => p[1]))), unit: "kW", ticks: hours(), width: wide(view) },
    ) + legend([["Forecast", COLOURS.solar], ["Dull day", "#ffe3a3"]]),
    true,
  );
}

export function tomorrowPage(view) {
  return (
    card("Tomorrow", tomorrowFigures(view) + tomorrowRows(view)) +
    card("What it should cost", rich(attr(view.hass, view.e.tomorrow_outlook, "table"))) +
    forecastCurve(view) +
    card("Weather", weatherRow(view), true)
  );
}

function rankCard(view) {
  const rows = attr(view.hass, view.e.plan_rank, "ranking");
  if (!rows?.length) return "";
  const top = Math.max(...rows.map((r) => r.bill), 0.01);
  return card(
    "Cheapest plans",
    `<p><b>${esc(attr(view.hass, view.e.plan_rank, "summary"))}</b></p>` +
      rows
        .map((r) => `<div class="row"><span>${esc(r.rank)}. ${esc(r.name)}</span><b>${esc(money(view.symbol, r.bill))}</b></div><div class="bar thin"><i style="width:${(100 * r.bill) / top}%;background:${r.yours ? "#7e57c2" : "#4cc87a"}"></i></div>`)
        .join("") +
      `<p class="quiet">Your usage re-priced over ${esc(attr(view.hass, view.e.plan_rank, "days_with_data"))} recorded days, not a bill.</p>`,
  );
}

export function billPage(view) {
  const { hass, e, symbol } = view;
  return (
    billCard(view, false) +
    card("This bill, line by line", rich(attr(hass, e.bill_audit, "bill_table"))) +
    card("Each day: what you paid and would have paid", dailyChart(view, [["You paid", e.import_cost_today, COST], ["Would have paid", e.cost_without_solar_today, "#ffb057"]], symbol, wide(view)), true) +
    card("Cost per day by use", dailyChart(view, [["House", e.house_cost_today, HOUSE], ["Hot water", e.immersion_cost_today, COLOURS.water], ["EV", e.zappi_cost_today, COLOURS.battery]].filter(([, id]) => hass.states[id]), symbol, wide(view)), true) +
    rankCard(view) +
    card("Your tariff", rich(attr(hass, e.tariff_in_use, "html") ?? view.tariff) + more("Shadow tariffs", view.paths["shadow-tariffs"])) +
    card("Import and export", row("Import cost", money(symbol, num(hass, e.import_cost_this_month))) + row("Export credit", money(symbol, num(hass, e.export_earnings_this_month))) + row("Average per kWh", num(hass, e.avg_import_rate_this_month) === null ? null : `${symbol}${num(hass, e.avg_import_rate_this_month).toFixed(4)}`)) +
    card("Last bill", rich(attr(hass, e.previous_bill_audit, "summary_table"))) +
    card("Day by day", rich(attr(hass, e.bill_audit, "days_table")), true)
  );
}

export const PAGES = { "power-flow": nowPage, today: todayPage, plan: tonightPage, tomorrow: tomorrowPage, bill: billPage };
