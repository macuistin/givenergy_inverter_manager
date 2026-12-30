// The dashboard card: one for each page, drawn from the entities the dashboard names.
// It reads states, history and statistics from `hass` and calls nothing else.
import { attr, carWord, clock, dayStart, changesByStart, esc, headline, hourlySplit, money, num, playFrom, points, power, stamp, text, valueAt } from "./data.js";
import { daylight, scene, sky } from "./scene.js";
import { icon } from "./icons.js";
import { PAGES } from "./pages.js";
import { DEVICE_PAGES, EV_CHARGER, HOT_WATER, evPage, hotWaterPage } from "./devices.js";
import { SETTING_KEYS, settingsPage, stepped } from "./settings.js";
import { STYLES } from "./styles.js";

const TABS = [["power-flow", "Now"], ["today", "Today"], ["plan", "Tonight"], ["tomorrow", "Tomorrow"], ["bill", "Bill"]];
const RELOAD_MS = 300000;
// The recorder writes a change a moment after the service call returns.
const RECORDED_MS = 2000;
const SETTINGS = "settings";
// What the banners read, on a page that draws no figures.
const BANNER_KEYS = ["dry_run_active", "charge_target_conflict", "setup_progress", "active_repairs", "immersion_run_limit"];
// The width the styles change to one column at.
const NARROW_PX = 700;
const DAY_MS = 86400000;
const DEVICE_BODIES = { [HOT_WATER]: hotWaterPage, [EV_CHARGER]: evPage };
const LIVE = { solar: "solar_power", battery: "battery_power", grid: "grid_power", home: "house_load", soc: "battery_soc" };

// What the home needs from its owner, each with the sub-view that answers it, if any.
export function needs(hass, e, paths) {
  const out = [];
  const admin = Boolean(hass.user?.is_admin);
  const settings = admin ? paths.settings : null;
  if (text(hass, e.dry_run_active) === "True") {
    // Only a test instance carries the attribute, and it has its own way out.
    const body = attr(hass, e.dry_run_active, "test_instance")
      ? "This is a test instance. Delete .givenergy_test_instance from the configuration folder and restart to go live."
      : "Nothing is sent to your inverter or EV charger.";
    out.push({ title: "Dry run is on.", body, path: settings });
  }
  if (text(hass, e.charge_target_conflict) === "suspected") {
    out.push({ title: "Something else is setting your charge target.", body: "Turn off GivTCP's SmartTarget, Predbat or the app's schedule." });
  }
  if (text(hass, e.setup_progress) === "incomplete") {
    const left = (attr(hass, e.setup_progress, "items") ?? []).filter((i) => i.required && !i.done).map((i) => i.label);
    out.push({ title: "Finish setting up.", body: left.join(", ") });
  }
  if (admin && num(hass, e.active_repairs) > 0) {
    out.push({ title: "A repair is waiting.", body: "Open Settings, then Repairs." });
  }
  for (const key of ["water_heating_ready_by_trigger", "water_heating_low_water_trigger"]) {
    if (text(hass, e[key]) === "start_now") {
      out.push({ title: "Start the alternative heating.", body: key.includes("ready") ? "Start it now to have the water ready on time." : "The water is close to its lower limit.", path: paths.immersion });
      break;
    }
  }
  if (text(hass, e.immersion_run_limit) === "reached") {
    out.push({ title: "The immersion stopped at its longest run.", body: "The water may not have reached its target.", path: paths.immersion });
  }
  return out;
}

export class GivEnergyManagerCard extends HTMLElement {
  setConfig(config) {
    if (!config?.entities) throw new Error("This card needs the dashboard from GivEnergy Inverter Manager");
    this._config = config;
    this._replay = null;
    this._data = {};
    this._pending = {};
    this._error = "";
    this._signature = "";
  }

  getCardSize() {
    return 20;
  }

  getGridOptions() {
    return { columns: "full" };
  }

  set hass(hass) {
    this._hass = hass;
    const signature = this._ids().map((id) => hass.states[id]?.last_updated ?? "").join("|") + hass.themes?.darkMode;
    if (Date.now() - (this._loaded ?? 0) > RELOAD_MS) this._load();
    if (signature !== this._signature && !this._dragging) {
      this._signature = signature;
      this._render();
    }
  }

  connectedCallback() {
    this._watch ??= new ResizeObserver(([entry]) => {
      const narrow = entry.contentRect.width <= NARROW_PX;
      if (narrow === this._narrow || !entry.contentRect.width) return;
      this._narrow = narrow;
      this._render();
    });
    this._watch.observe(this);
    this._render();
  }

  disconnectedCallback() {
    this._stop();
    this._watch?.disconnect();
  }

  _ids() {
    const c = this._config;
    if (c.page === SETTINGS) return [...SETTING_KEYS, ...BANNER_KEYS].map((key) => c.entities[key]).filter(Boolean);
    if (DEVICE_PAGES[c.page]) return [...DEVICE_PAGES[c.page].keys, ...BANNER_KEYS].map((key) => c.entities[key]).filter(Boolean);
    return [...Object.values(c.entities), c.forecast, c.today_forecast].filter(Boolean);
  }

  async _ask(message) {
    try {
      return await this._hass.callWS(message);
    } catch (err) {
      console.warn("GivEnergy card: could not read", message.type, err);
      return null;
    }
  }

  _statistics(ids, since, period) {
    return this._ask({ type: "recorder/statistics_during_period", start_time: since.toISOString(), statistic_ids: ids.filter(Boolean), period, types: ["change"] });
  }

  async _loadChanges() {
    const ids = SETTING_KEYS.map((key) => this._config.entities[key]).filter((id) => id && this._hass.states[id]);
    const history = await this._ask({ type: "history/history_during_period", start_time: new Date(Date.now() - DAY_MS).toISOString(), entity_ids: ids, minimal_response: true, no_attributes: true, significant_changes_only: false });
    if (history) this._data.history = history;
    this._render();
  }

  async _loadDevice() {
    const e = this._config.entities;
    const read = DEVICE_PAGES[this._config.page];
    const present = (keys) => keys.map((key) => e[key]).filter((id) => id && this._hass.states[id]);
    const now = new Date();
    const dayIds = present(read.daily);
    const historyIds = present(read.history);
    const [daily, history] = await Promise.all([
      dayIds.length ? this._statistics(dayIds, dayStart(now - 6 * DAY_MS), "day") : null,
      historyIds.length ? this._ask({ type: "history/history_during_period", start_time: new Date(now - DAY_MS).toISOString(), entity_ids: historyIds, minimal_response: true, no_attributes: true, significant_changes_only: false }) : null,
    ]);
    if (daily) this._data.daily = { values: Object.fromEntries(dayIds.map((id) => [id, changesByStart(daily[id], dayStart)])) };
    if (history) this._data.history = history;
    this._render();
  }

  async _load() {
    this._loaded = Date.now();
    if (this._config.page === SETTINGS) return this._loadChanges();
    if (DEVICE_PAGES[this._config.page]) return this._loadDevice();
    const e = this._config.entities;
    const now = new Date();
    const hourIds = { house: e.house_kwh_today, solar: e.solar_today, discharge: e.battery_discharge_kwh_today, imported: e.import_today, toBattery: e.grid_to_battery_today };
    const dayIds = [e.solar_today, e.import_cost_today, e.cost_without_solar_today, e.house_cost_today, e.immersion_cost_today, e.zappi_cost_today].filter(Boolean);
    const [hourly, daily, history, weather] = await Promise.all([
      this._statistics(Object.values(hourIds), dayStart(now), "hour"),
      this._statistics(dayIds, dayStart(now - 13 * DAY_MS), "day"),
      this._ask({ type: "history/history_during_period", start_time: new Date(now - 36 * 3600000).toISOString(), entity_ids: Object.values(LIVE).map((key) => e[key]).filter(Boolean), minimal_response: true, no_attributes: true, significant_changes_only: false }),
      this._config.weather
        ? this._ask({ type: "call_service", domain: "weather", service: "get_forecasts", service_data: { type: "daily" }, target: { entity_id: this._config.weather }, return_response: true })
        : null,
    ]);
    if (hourly) this._data.split = hourlySplit(hourly, hourIds, now);
    if (daily) {
      const values = Object.fromEntries(dayIds.map((id) => [id, changesByStart(daily[id], dayStart)]));
      const days = [...new Set(Object.values(values).flatMap((map) => [...map.keys()]))].sort((a, b) => a - b);
      this._data.daily = { values, days };
    }
    if (history) this._data.history = history;
    this._data.weather = weather?.response?.[this._config.weather]?.forecast;
    this._render();
  }

  // The live figures, or those of the moment the replay is at.
  _live() {
    const hass = this._hass;
    const e = this._config.entities;
    const at = this._replay;
    const live = {};
    for (const [name, key] of Object.entries(LIVE)) {
      live[name] = at === null ? num(hass, e[key]) : valueAt(points(this._data.history?.[e[key]]), at);
    }
    live.water = at === null ? num(hass, e.immersion_water_temperature) : null;
    live.heater = at === null ? num(hass, e.immersion_power) : null;
    live.ev = at === null ? num(hass, e.ev_power) : null;
    const plug = text(hass, e.car_plug_status) ?? text(hass, e.ev_charger_state);
    live.car = at === null ? carWord(plug) : null;
    return live;
  }

  _heroWords(live) {
    const e = this._config.entities;
    const note = text(this._hass, e.charge_plan) ?? "";
    const big = live.home === null ? "" : `<div class="big">${esc(power(live.home))}</div>`;
    const soc = live.soc === null ? "" : `Battery ${Math.round(live.soc)}%. `;
    const title = this._replay !== null && live.home === null ? "Nothing was recorded then" : headline(live);
    const when = this._replay === null ? "Now" : stamp(this._replay, this._hass.locale?.language);
    return `<div class="when">${esc(when)}</div><h1>${esc(title)}</h1>${big}<p>${esc(soc + (this._replay === null ? note : ""))}</p>`;
  }

  _strip() {
    const { _hass: hass } = this;
    const { entities: e, symbol } = this._config;
    const stat = (label, value, tone = "") => (value === "–" ? "" : `<div><span>${label}</span><b class="${tone}">${esc(value)}</b></div>`);
    const paid = num(hass, e.accrued_bill);
    const without = num(hass, e.bill_without_solar);
    const from = dayStart(new Date()).getTime();
    const minutes = Math.floor((Date.now() - from) / 60000);
    const at = this._replay === null ? minutes : Math.round((this._replay - from) / 60000);
    return (
      stat("Spent today", money(symbol, num(hass, e.import_cost_today))) +
      stat("Saved this bill", paid === null || without === null ? "–" : money(symbol, without - paid), "good") +
      stat("Bill heading for", money(symbol, num(hass, e.projected_bill))) +
      `<div class="replay"><button data-play aria-label="Replay today">${this._timer ? "❚❚" : "▶"}</button><em>00:00</em><input type="range" min="0" max="${minutes}" step="5" value="${at}" aria-label="Time of day"><em data-clock>${this._clock()}</em></div>`
    );
  }

  _clock() {
    return this._replay === null ? "Now" : clock(this._replay);
  }

  // Redraws only the picture and its words, so the slider keeps the finger on it.
  _paintHero() {
    const root = this.shadowRoot;
    if (!root?.querySelector(".hero")) return;
    const live = this._live();
    const day = daylight(this._hass, this._replay ?? Date.now());
    root.querySelector(".hero").style.background = sky(day);
    root.querySelector(".words").innerHTML = this._heroWords(live);
    root.querySelector(".pic").innerHTML = scene(live, day);
    root.querySelector("[data-clock]").textContent = this._clock();
  }

  _stop() {
    clearInterval(this._timer);
    this._timer = null;
  }

  _togglePlay() {
    if (this._timer) {
      this._stop();
      this._render();
      return;
    }
    const slider = this.shadowRoot.querySelector("input[type=range]");
    let minute = playFrom(this._replay, Number(slider.value), Number(slider.max));
    this._timer = setInterval(() => {
      minute += 10;
      slider.value = String(minute);
      this._scrub(minute, Number(slider.max));
      if (minute >= Number(slider.max)) this._togglePlay();
    }, 120);
    this.shadowRoot.querySelector("[data-play]").textContent = "❚❚";
  }

  _scrub(minute, max) {
    this._replay = minute >= max ? null : dayStart(new Date()).getTime() + minute * 60000;
    this._paintHero();
  }

  _set(id, value) {
    const [domain] = id.split(".");
    if (domain === "switch") {
      const next = value === "on" ? "off" : "on";
      return this._call(id, domain, `turn_${next}`, {}, next);
    }
    if (domain === "time") return this._call(id, domain, "set_value", { time: `${value}:00` }, value);
    return this._call(id, domain, "set_value", { value }, String(value));
  }

  // Shows the new value at once, so a second press steps on from it.
  async _call(id, domain, service, data, expected) {
    this._pending[id] = expected;
    this._error = "";
    this._render();
    try {
      await this._hass.callService(domain, service, { entity_id: id, ...data });
    } catch (err) {
      this._error = err?.message ?? String(err);
    }
    // A later press owns the value shown.
    if (this._pending[id] !== expected) return;
    delete this._pending[id];
    this._render();
    if (this._config.page === SETTINGS) setTimeout(() => this._loadChanges(), RECORDED_MS);
  }

  _press(button) {
    const id = button.dataset.set;
    const state = this._hass.states[id];
    const value = this._pending[id] ?? state.state;
    return this._set(id, button.dataset.by ? stepped(value, state.attributes, Number(button.dataset.by)) : value);
  }

  _view() {
    const c = this._config;
    return { hass: this._hass, e: c.entities, symbol: c.symbol, paths: c.paths, forecast: c.forecast, todayForecast: c.today_forecast, tariff: c.tariff, now: new Date(), narrow: this._narrow, pending: this._pending, error: this._error, cooldown: c.cooldown_minutes, ...this._data };
  }

  _nav() {
    const { paths, page } = this._config;
    const tabs = TABS.filter(([key]) => paths[key])
      .map(([key, label]) => `<button data-go="${esc(paths[key])}" ${key === page ? 'aria-current="page"' : ""}>${icon(key)}<span>${label}</span></button>`)
      .join("");
    const settings = this._hass.user?.is_admin && paths.settings ? `<button class="small" data-go="${esc(paths.settings)}" ${page === SETTINGS ? 'aria-current="page"' : ""}>${icon("settings")}<span>Settings</span></button>` : "";
    return `<nav>${tabs}${settings}</nav>`;
  }

  _banners() {
    return needs(this._hass, this._config.entities, this._config.paths)
      .map((n) => `<div class="need"><p><b>${esc(n.title)}</b> ${esc(n.body)}</p>${n.path && n.path !== this._config.page ? `<button class="more" data-go="${esc(n.path)}">Open ›</button>` : ""}</div>`)
      .join("");
  }

  _render() {
    if (!this._hass || !this._config || this._timer) return;
    if (!this.shadowRoot) this._attach();
    const open = [...this.shadowRoot.querySelectorAll("details")].map((d) => d.open);
    const focused = this.shadowRoot.activeElement?.dataset.key;
    this.shadowRoot.querySelector("main").innerHTML = this._body();
    this.shadowRoot.querySelectorAll("details").forEach((d, i) => (d.open = open[i] ?? false));
    if (focused) this.shadowRoot.querySelector(`[data-key="${focused}"]`)?.focus();
    this._paintHero();
  }

  _body() {
    if (this._config.page === SETTINGS) return this._settingsBody();
    const device = DEVICE_BODIES[this._config.page];
    if (!device) return this._pageBody();
    const error = this._error ? `<div class="need" role="alert"><p><b>That did not save.</b> ${esc(this._error)}</p></div>` : "";
    return `${this._nav()}${this._banners()}${error}<div class="grid">${device(this._view())}</div>`;
  }

  _pageBody() {
    const hero = `<div class="hero"><div class="top"><div class="words"></div><div class="pic"></div></div><div class="strip">${this._strip()}</div></div>`;
    const page = PAGES[this._config.page] ?? PAGES["power-flow"];
    return `${hero}${this._nav()}${this._banners()}<div class="grid">${page(this._view())}</div>`;
  }

  _settingsBody() {
    return `${this._nav()}${this._banners()}${settingsPage(this._view())}`;
  }

  _attach() {
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${STYLES}</style><main></main><div class="tip" hidden></div>`;
    const tip = root.querySelector(".tip");
    const show = (event) => {
      const mark = event.target.closest?.("[data-tip]");
      tip.hidden = !mark;
      if (!mark) return;
      const box = mark.getBoundingClientRect();
      tip.textContent = mark.dataset.tip;
      tip.style.left = `${Math.max(8, Math.min(box.left, window.innerWidth - 270))}px`;
      tip.style.top = `${Math.max(8, box.top - 40)}px`;
    };
    for (const name of ["pointerover", "focusin", "click"]) root.addEventListener(name, show);
    window.addEventListener("scroll", () => (tip.hidden = true), true);
    root.addEventListener("click", (event) => {
      if (event.target.closest("[data-play]")) return this._togglePlay();
      const set = event.target.closest("button[data-set]");
      if (set) return this._press(set);
      const to = event.target.closest("[data-go]")?.dataset.go;
      if (to) this._go(to);
    });
    root.addEventListener("input", (event) => {
      if (event.target.type !== "range") return;
      this._dragging = true;
      this._stop();
      this._scrub(Number(event.target.value), Number(event.target.max));
    });
    root.addEventListener("change", (event) => {
      this._dragging = false;
      const { set } = event.target.dataset;
      if (set && event.target.value) this._set(set, event.target.value);
    });
  }

  _go(path) {
    const base = window.location.pathname.split("/")[1];
    window.history.pushState(null, "", `/${base}/${path}`);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    window.scrollTo(0, 0);
  }
}

// Home Assistant swaps window.customElements for an empty registry, so the element is defined
// in whichever is current, again for a while. See the strategy script.
export const NAME = "givenergy-manager-card";
function define() {
  if (!customElements.get(NAME)) customElements.define(NAME, class extends GivEnergyManagerCard {});
}
define();
const until = Date.now() + 30000;
const watch = setInterval(() => {
  define();
  if (Date.now() >= until) clearInterval(watch);
}, 100);
watch?.unref?.();
