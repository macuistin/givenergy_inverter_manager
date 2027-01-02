"""
Tests for the card the dashboard is drawn with: the views that hold it (dashboard/card_views.py),
the files the integration serves (strategy.py), and the card's own JavaScript run under node.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

from custom_components.givenergy_inverter_manager.core.tomorrow_outlook import (
    TomorrowOutlook,
    outlook_table,
)
from tests.dashboard_support import FULL_CONFIG, dashboard_dict
from tests.helpers import PKG

CARD_DIR = PKG / "frontend" / "card"
TABS = ["power-flow", "today", "plan", "tomorrow", "bill"]
_OUTLOOK = TomorrowOutlook(
    on=date(2026, 1, 11),
    forecast_kwh=22.0,
    import_kwh=8.0,
    export_kwh=2.0,
    import_cost=1.34,
    export_credit=0.39,
    charge_kwh=1.3,
    charge_cost=0.14,
    end_soc_pct=40.0,
    min_soc_pct=20.0,
    basis="forecast",
)


def _tabs(dashboard: dict) -> list[dict]:
    return [view for view in dashboard["views"] if view["path"] in TABS]


def _sub_views(dashboard: dict) -> list[dict]:
    return [view for view in dashboard["views"] if view["path"] not in TABS]


class TestCardViews:
    def test_each_tab_is_a_panel_holding_one_card(self):
        tabs = _tabs(dashboard_dict(FULL_CONFIG, look="cards"))
        assert [view["path"] for view in tabs] == TABS
        for view in tabs:
            assert view["type"] == "panel"
            (card,) = view["cards"]
            assert card["type"] == "custom:givenergy-manager-card"
            assert card["page"] == view["path"]

    def test_only_the_first_tab_is_in_the_bar_at_the_top(self):
        tabs = _tabs(dashboard_dict(FULL_CONFIG, look="cards"))
        assert "subview" not in tabs[0]
        assert all(view["subview"] and view["back_path"] == "power-flow" for view in tabs[1:])

    def test_the_card_names_the_entities_and_views_it_uses(self):
        card = _tabs(dashboard_dict(FULL_CONFIG, look="cards"))[0]["cards"][0]
        assert card["entities"]["solar_power"].startswith("sensor.")
        assert card["paths"]["bill"] == "bill"
        assert card["paths"]["settings"] == "settings"

    def test_the_other_sub_views_stay_standard(self):
        def standard(look):
            drawn = {"settings", "immersion", "ev-charger", "devices"}
            views = _sub_views(dashboard_dict(FULL_CONFIG, look=look))
            return [view for view in views if view["path"] not in drawn]

        assert standard("cards") == standard("classic")

    def test_the_card_alone_has_a_devices_page_that_everyone_may_see(self):
        for is_admin in (True, False):
            views = dashboard_dict(FULL_CONFIG, look="cards", is_admin=is_admin)["views"]
            view = next(view for view in views if view["path"] == "devices")
            assert view["cards"][0]["page"] == "devices"
            assert view["cards"][0]["paths"]["devices"] == "devices"
        classic = dashboard_dict(FULL_CONFIG, look="classic")["views"]
        assert "devices" not in [view["path"] for view in classic]

    @pytest.mark.parametrize("path", ["immersion", "ev-charger"])
    def test_hot_water_and_the_charger_are_drawn_by_the_card(self, path):
        views = dashboard_dict(FULL_CONFIG, look="cards")["views"]
        view = next(view for view in views if view["path"] == path)

        assert view["back_path"] == "power-flow"
        (card,) = view["cards"]
        assert card["page"] == path

    def test_another_user_gets_no_settings_view_in_either_look(self):
        for look in ("cards", "classic"):
            views = dashboard_dict(FULL_CONFIG, look=look, is_admin=False)["views"]
            assert "settings" not in [view["path"] for view in views]

    def test_settings_is_drawn_by_the_card_and_still_only_for_administrators(self):
        def settings(look):
            views = dashboard_dict(FULL_CONFIG, look=look)["views"]
            return next(view for view in views if view["path"] == "settings")

        card_view, standard = settings("cards"), settings("classic")
        assert card_view["visible"] == standard["visible"]
        assert card_view["back_path"] == "power-flow"
        (card,) = card_view["cards"]
        assert card["page"] == "settings"
        assert card["entities"]["dry_run"].startswith("switch.")
        assert card["entities"]["cheap_rate_floor_soc"].startswith("number.")

    def test_classic_is_what_a_caller_that_names_no_look_gets(self):
        assert all(view.get("type") != "panel" for view in dashboard_dict(FULL_CONFIG)["views"])


def test_every_card_module_is_served_and_every_served_file_exists():
    from custom_components.givenergy_inverter_manager import strategy

    assert strategy.CARD_FILES == {path.name for path in CARD_DIR.glob("*.js")}


def test_modules_import_only_each_other():
    for path in CARD_DIR.glob("*.js"):
        for target in re.findall(r'from "([^"]+)"', path.read_text(encoding="utf-8")):
            assert (CARD_DIR / target).is_file(), f"{path.name} imports {target}"


_HARNESS = """
import { splitHour, headline, chargeProjection, carWord, esc, money, valueAt, hourlySplit, playFrom, stamp } from "./data.js";
globalThis.HTMLElement = class {};
globalThis.customElements = { get: () => undefined, define: () => {} };
const { settingsPage, stepped, shown, recentChanges } = await import("./settings.js");
const { waterWords, chargerWords, hotWaterPage, evPage } = await import("./devices.js");
const OUTLOOK = __OUTLOOK__;
const car = {
  e: { ev_charger_state: "sensor.ev", ev_charge_now: "switch.now", ev_pause: "switch.pause" },
  now: new Date(2026, 0, 10, 19, 0), paths: {}, symbol: "€",
};
const charger = (word) => evPage({ ...car, hass: { states: { "sensor.ev": state(word), "switch.now": state("off"), "switch.pause": state("off") } } });
const { needs, GivEnergyManagerCard, pressed, picked } = await import("./card.js");
const { advised, liveWords } = await import("./device_detail.js");
const { homeDevicesPage } = await import("./home_devices.js");
const { lines } = await import("./charts.js");
const use = (cost) => ({ kwh: 2, cost, sources: [{ from: "grid_cheap", kwh: 2, cost }] });
const look = (kind, extra = {}) => ({ kind, icon: "mdi:power-plug", shows: {}, cars: [], awake: ["06:00", "23:00"], ...extra });
const spent = (cost) => ({ ...use(cost), without: cost + 1, hours: Array.from({ length: 24 }, (_, h) => (h === 2 ? 1 : 0)) });
const charger1 = { id: "sensor.c", name: "Charger", ...spent(0.2), look: look("charger", { cars: [{ id: "sensor.car", name: "<Car>" }] }), cars: [{ id: "sensor.car", kwh: 1, cost: 0.1 }] };
const costs = { cost: 1, kwh: 6, without: 3, unpriced: 0, days: 7, slots: 7, first: "2031-01-01", bars: [{ at: 0, cost: 0.5, devices: { "sensor.w": 0.3 } }, { at: 1, cost: 0.5, devices: {} }], rest: spent(0.4), devices: [charger1, { id: "sensor.w", name: "<Washer>", ...spent(0.6), look: look("washer") }] };
const run = { start: "2031-01-01T02:00:00", end: "2031-01-01T03:00:00", kwh: 1, cost: 0.1, car: "<Car>", from: 20, to: 80 };
const opened = (more) => homeDevicesPage({ symbol: "€", range: "week", hass: { states: {} }, open: "sensor.c", more, devices: { listed: 2, costs } });
const group = (id, where, on) => ({ id, name: `${id} <plug>`, area: "Kitchen", where, sensors: [{ id: `sensor.${id}`, name: id, short: "Energy", on, listed: on, inside: "", look: look("washer") }] });
const list = { groups: [group("new1", "new", false), group("in1", "in", true), group("out1", "out", false)], kinds: { washer: { roles: ["status"], awake: true }, charger: { roles: [], awake: false } }, choices: { status: [{ id: "sensor.s", name: "State" }] }, cars: [] };
const choosing = (extra) => homeDevicesPage({ symbol: "€", admin: true, choosing: true, list, ...extra });
const { rich, pipeTable, tomorrowPage } = await import("./pages.js");
const state = (value, attributes = {}) => ({ state: value, attributes });
const hass = (admin) => ({ user: { is_admin: admin }, states: {
  "binary_sensor.dry": state("True", { test_instance: false }),
  "sensor.repairs": state("2"),
  "sensor.run": state("reached"),
} });
const entities = { dry_run_active: "binary_sensor.dry", active_repairs: "sensor.repairs", immersion_run_limit: "sensor.run" };
const paths = { settings: "settings", immersion: "immersion" };
const now = new Date(2026, 0, 10, 19, 0);
const out = {
  charging: splitHour({ house: 1, solar: 0, discharge: 0, imported: 4, toBattery: 3 }),
  noCounter: splitHour({ house: 1, solar: 0, discharge: 0, imported: 4, toBattery: null }),
  day: splitHour({ house: 2, solar: 1.5, discharge: 1, imported: 0, toBattery: null }),
  headlines: [
    headline({ solar: 3000, battery: 1000, grid: -500, home: 800 }),
    headline({ solar: 0, battery: 2500, grid: 3000, home: 500 }),
    headline({ solar: 0, battery: -700, grid: 10, home: 700 }),
    headline({ solar: null, battery: null, grid: null, home: null }),
  ],
  plan: chargeProjection(now, 50, { start: "02:00", end: "05:00", target: 80, floor: 20 }).map(([t, v]) => [new Date(t).getHours(), v]),
  noPlan: chargeProjection(now, 50, { start: null, end: null, target: null, floor: null }),
  cars: [carWord("not_plugged_in"), carWord("off"), carWord("plugged_in"), carWord("disconnected"), carWord(null)],
  escaped: esc("<img onerror=x>"),
  money: [money("€", -0.5), money("£", null)],
  value: [valueAt([[1, 5], [3, 7]], 2), valueAt([[1, 5]], 0)],
  hours: hourlySplit({ "sensor.h": [{ start: now.getTime(), change: 0.5 }] }, { house: "sensor.h", solar: null, discharge: null, imported: null, toBattery: null }, now).length,
  admin: needs(hass(true), entities, paths),
  cold: [25, 48].map((water) => needs(
    { user: {}, states: { "sensor.low": state("start_now"), "sensor.water": state(String(water)), "number.min": state("45") } },
    { water_heating_low_water_trigger: "sensor.low", immersion_water_temperature: "sensor.water", immersion_min_temp: "number.min" },
    paths,
  )[0].body),
  other: needs(hass(false), entities, paths),
  stamp: stamp(now.getTime(), "en-GB"),
  playFrom: [playFrom(null, 1235, 1239), playFrom(1, 1235, 1239), playFrom(1, 600, 1239)],
  stepped: [
    stepped("80", { min: 20, max: 100, step: 5 }, 1),
    stepped("100", { min: 20, max: 100, step: 5 }, 1),
    stepped("0.35", { min: 0, max: 1, step: 0.05 }, -1),
  ],
  shown: [shown("80.0", { unit_of_measurement: "%" }), shown("55", { unit_of_measurement: "°C" }), shown("unknown", {})],
  changes: recentChanges({ "number.a": [{ s: "1", lu: 10 }, { s: "2", lu: 20 }, { s: "2", lu: 30 }] }, [["a", "number.a"]]),
  settings: settingsPage({
    e: { dry_run: "switch.dry", auto_immersion: "switch.water", cheap_rate_floor_soc: "number.floor" },
    hass: { states: { "switch.dry": state("off"), "number.floor": state("40", { min: 0, max: 80, step: 5, unit_of_measurement: "%" }) } },
    pending: { "switch.dry": "on" },
    cooldown: 5,
  }),
  water: [
    waterWords({ temperature: 56, target: 55, power: 0, reason: "Water already at 55" }),
    waterWords({ temperature: 40, target: 55, power: 3000, reason: "Heating from solar." }),
  ],
  charger: [
    chargerWords({ power: 7200, state: "Charging", source: "Solar", surplus: null }),
    chargerWords({ power: 0, state: "Disconnected", source: null, surplus: "Available" }),
  ],
  table: pipeTable("| Start | Cost |\\n|---|---|\\n| <b> | €1 |"),
  noCharges: pipeTable("No finished charges yet."),
  plugged: charger("Waiting"),
  unplugged: charger("Disconnected"),
  lineChart: lines([{ name: "Water", points: [[0, 0], [86400000, 20]], colour: "red" }, { name: "Lower", points: [[0, 5], [86400000, 5]], colour: "blue" }], { from: 0, to: 86400000, top: 20, unit: "°C", ticks: [] }),
  homeDevices: homeDevicesPage({ symbol: "€", range: "week", admin: true, hass: { states: {} }, devices: { listed: 2, costs }, ways: [{ id: "sensor.w", name: "<Washer>", icon: "mdi:x", kind: "standby", saving: 1.5, watts: 4 }] }),
  noDevices: homeDevicesPage({ symbol: "€", range: "week", devices: { listed: 0, costs: null } }),
  openDevice: opened({ "sensor.c": { runs: [run], warm: null, tips: [{ kind: "other_time", at: 120, after: true, count: 2, of: 3, paid: 1, saving: 0.4 }] } }),
  readingDevice: opened(undefined),
  choose: choosing({}),
  editing: choosing({ editing: "in1" }),
  asked: [
    pressed({ change: "car", device: "sensor.c", entity: "sensor.car", here: "0" }),
    picked({ field: "reading-status", device: "sensor.w" }, "sensor.s"),
    picked({ field: "awake-from", device: "sensor.w", awake: "06:00|23:00" }, ""),
    picked({ field: "awake-to", device: "sensor.w", awake: "00:00|00:00" }, "21:00"),
    picked({ field: "car", device: "sensor.c" }, ""),
  ],
  live: liveWords({ states: { "sensor.p": state("1500", { unit_of_measurement: "W" }) } }, { shows: { power: "sensor.p" } }),
  unknownTip: advised({ kind: "nonsense" }, "€"),
  noHeater: hotWaterPage({ e: {}, hass: { states: {} }, now: new Date(), paths: {}, symbol: "€" }),
  rich: rich("**Total** of *this*\\n\\n<table></table>"),
  outlook: tomorrowPage({
    e: { tomorrow_outlook: "sensor.outlook" }, paths: {}, symbol: "€", now,
    hass: { states: { "sensor.outlook": state("1.09", { table: OUTLOOK }) } },
  }),
};
// A press on each page's button, as the dashboard names the paths.
out.opened = ["immersion", "ev-charger"].map((path) => {
  let opened = null;
  const card = { _config: { page: "power-flow", paths: { immersion: "immersion", ev: "ev-charger" } }, _openPopup: (page) => { opened = page; }, _closePopup() {} };
  GivEnergyManagerCard.prototype._go.call(card, path);
  return opened;
});
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def script(tmp_path_factory: pytest.TempPathFactory) -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    folder: Path = tmp_path_factory.mktemp("card")
    shutil.copytree(CARD_DIR, folder, dirs_exist_ok=True)
    (folder / "package.json").write_text('{"type": "module"}', encoding="utf-8")
    harness = _HARNESS.replace("__OUTLOOK__", json.dumps(outlook_table(_OUTLOOK, "€")))
    (folder / "harness.mjs").write_text(harness, encoding="utf-8")
    done = subprocess.run(  # noqa: S603
        [node, "harness.mjs"], cwd=folder, capture_output=True, text=True, timeout=60, check=False
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


class TestCardScript:
    def test_energy_into_the_battery_is_not_counted_as_running_the_home(self, script):
        assert script["charging"] == {"grid": 1, "battery": 0, "solar": 0, "charged": 3}
        assert script["noCounter"] == script["charging"]

    def test_the_sources_of_an_hour_never_add_to_more_than_the_home_used(self, script):
        assert script["day"] == {"grid": 0, "battery": 1, "solar": 1, "charged": 0}

    def test_the_headline_says_what_is_running_the_home(self, script):
        assert script["headlines"] == [
            "Solar is running your home",
            "The grid is filling your battery",
            "The battery is running your home",
            "Waiting for the inverter",
        ]

    def test_the_planned_battery_line_runs_to_the_charge_window(self, script):
        assert script["plan"] == [[19, 50], [2, 20], [5, 80]]
        assert script["noPlan"] == []

    def test_the_car_is_described_in_words(self, script):
        assert script["cars"] == ["Unplugged", "Unplugged", "Plugged in", "Unplugged", None]

    def test_text_from_home_assistant_is_escaped(self, script):
        assert "<" not in script["escaped"]
        assert script["money"] == ["-€0.50", "–"]
        assert script["value"] == [5, None]
        assert script["hours"] == 24

    def test_an_administrator_sees_repairs_and_the_way_to_settings(self, script):
        assert [n["title"] for n in script["admin"]] == [
            "Dry run is on.",
            "A repair is waiting.",
            "The immersion stopped at its longest run.",
        ]
        assert script["admin"][0]["path"] == "settings"

    def test_another_user_sees_no_repairs_and_no_settings(self, script):
        titles = [n["title"] for n in script["other"]]
        assert "A repair is waiting." not in titles
        assert script["other"][0]["path"] is None

    def test_a_number_steps_and_stays_in_its_range(self, script):
        assert script["stepped"] == [85, 100, 0.3]
        assert script["shown"] == ["80%", "55 °C", "–"]

    def test_only_real_changes_are_listed(self, script):
        assert script["changes"] == [{"key": "a", "value": "2", "at": 20000}]

    def test_settings_shows_what_is_there_and_leaves_out_an_absent_device(self, script):
        page = script["settings"]
        assert "Cheap rate floor" in page and "40%" in page
        # A press shows at once, before Home Assistant reports it.
        assert 'aria-checked="true" aria-label="Dry run"' in page
        assert "Hot water" not in page

    def test_the_water_is_described_without_repeating_the_target(self, script):
        assert script["water"] == [
            "Water at 56.0 °C, at its target. Heater off.",
            "Water at 40.0 °C. Heating now. Heating from solar.",
        ]

    def test_the_charger_is_described_in_words(self, script):
        assert script["charger"][0] == "Charging at 7.2 kW from solar."
        assert script["charger"][1].endswith("would go to the car once it is plugged in.")

    def test_the_recent_charges_are_a_table_and_stay_escaped(self, script):
        assert script["table"].count("<tr>") == 2
        assert "&#60;b&#62;" in script["table"]
        assert "<b> " not in script["table"]
        assert "No finished charges yet." in script["noCharges"]

    def test_charge_now_and_pause_show_only_with_a_car_plugged_in(self, script):
        assert 'aria-label="Charge now"' in script["plugged"]
        assert 'aria-label="Pause"' in script["plugged"]
        assert "Charge now" not in script["unplugged"]

    def test_a_home_with_no_heater_shows_no_hot_water_cards(self, script):
        assert "<section" not in script["noHeater"]

    def test_the_replay_names_the_day_and_the_time(self, script):
        assert script["stamp"] == "Sat 10 Jan, 19:00"

    def test_play_starts_the_day_again_once_the_replay_has_finished(self, script):
        assert script["playFrom"] == [0, 0, 600]

    def test_markdown_bold_and_italics_are_drawn(self, script):
        assert script["rich"] == "<p><b>Total</b> of <em>this</em></p><table></table>"

    def test_the_cost_of_tomorrow_is_a_table_with_the_figures_in_their_own_cells(self, script):
        page = script["outlook"]
        assert "|" not in page and "**" not in page
        assert page.count("<tr>") == 5
        assert '<th class="num">Cost</th>' in page
        assert '<td>From the grid</td><td class="num">8.0 kWh</td><td class="num">€1.34</td>' in page
        assert '<td><b>Tomorrow</b></td><td class="num"></td><td class="num"><b>€1.09</b></td>' in page


def test_the_devices_page_lists_each_cost_and_what_could_be_saved(script):
    page = script["homeDevices"]
    assert "&#60;Washer&#62;" in page and "€0.60" in page and "Day by day" in page
    assert "It would have been €3.00 without solar and the battery." in page
    assert 'data-range="week" aria-pressed="true"' in page
    assert "What your devices could save" in page and "Switch it off at the plug" in page
    assert "data-choose" in page and "Cheap grid" not in page and "data-change" not in page
    assert "data-choose" not in script["noDevices"]
    assert "Choose your smart plugs" in script["noDevices"]


def test_an_open_device_shows_its_cars_advice_and_runs(script):
    page = script["openDevice"]
    assert "&#60;Car&#62; (1.00 kWh)" in page and "Not known which car" in page
    assert "Start charging after 02:00" in page and "would have cost €0.40 less" in page
    assert "What powered it" in page and "When it ran" in page and "20% to 80%" in page
    assert "Reading its runs" in script["readingDevice"]


def test_choosing_devices_adds_leaves_out_and_says_what_each_one_is(script):
    page = script["choose"]
    assert "New devices found: 1" in page and "Left out: 1" in page
    assert 'data-change="take" data-device="new1"' in page
    assert 'data-edit="in1" aria-expanded="false"' in page and "data-field" not in page
    editing = script["editing"]
    for field in ("name", "kind", "reading-status", "awake-from", "awake-to"):
        assert f'data-field="{field}"' in editing
    assert "&#60;plug&#62;" in page and "<plug>" not in editing


def test_a_press_or_a_pick_asks_for_one_change(script):
    car, reading, any_time, until, none = script["asked"]
    assert car == {"change": "car", "device": "sensor.c", "entity": "sensor.car", "here": False}
    assert reading["role"] == "status" and reading["entity"] == "sensor.s"
    assert any_time["awake"] == ["00:00", "00:00"]
    assert until["awake"] == ["06:00", "21:00"]
    assert none is None
    assert script["live"] == "On · 1.5 kW" and script["unknownTip"] is None


def test_a_tap_on_a_line_chart_reads_every_line_at_that_moment(script):
    chart = script["lineChart"]
    assert chart.count('class="hit"') == 96
    assert "Water 10.1 °C\nLower 5 °C" in chart


def test_the_heating_banner_says_when_the_water_is_below_its_limit(script):
    assert script["cold"] == [
        "The water is at 25 °C, below its lower limit of 45 °C.",
        "The water is close to its lower limit.",
    ]


def test_hot_water_and_ev_charger_both_open_as_pop_ups(script):
    assert script["opened"] == ["immersion", "ev-charger"]
