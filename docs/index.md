# GivEnergy Inverter Manager

Home Assistant integration for GivEnergy inverters. It reads inverter data from GivTCP over MQTT, sets the overnight charge target, diverts spare solar to an immersion heater, and tracks energy costs across your tariff periods. It controls the inverter only through Home Assistant entities. It goes online to read tariff plans, and [what that sends](tariff.md#where-the-list-is-read-from-and-what-is-sent) is described with them.

This documentation matches version 0.31.0b2.

## Start here

| Page | Use it to |
|---|---|
| [Quick start](quick-start.md) | Install, set up and check the integration in ten minutes |
| [Concepts](concepts.md) | Understand the data flow, the 30-second cycle, sign conventions and how decisions are made |
| [Configuration](configuration.md) | Look up every setup screen and option |
| [Tariff](tariff.md) | Enter rate periods, see which rate wins, and see how bill figures are built |

## Reference

| Page | Contents |
|---|---|
| [Sensors](sensors.md) | Every sensor with unit, state class and enabled-by-default (generated from the code) |
| [Entities](entities.md) | Switches and numbers |
| [What we know about GivTCP](givtcp.md) | For maintainers: finding the inverter and its entities, the entities we use, how we read and write, what each system kind publishes |
| [Actions](actions.md) | The five actions the integration registers |
| [Dashboard](dashboard.md) | The Lovelace dashboard that builds itself, and the HTML report cards |
| [Energy dashboard](energy-dashboard.md) | Which sensors to pick in Home Assistant's Energy dashboard |
| [Long-term statistics](long-term-statistics.md) | Why daily sensors use state class `total` and reset at midnight |
| [Automation examples](automations.md) | Ready-to-use automations |

## Guides

Built from off-the-shelf hardware, useful whether or not you run this integration.

| Page | Contents |
|---|---|
| [Building an immersion controller from a smart switch and two temperature sensors](hardware-guides.md) | A Wi-Fi switch rated for the load, plus a two-probe temperature sensor at the top and bottom of the cylinder |

## Operate

| Page | Contents |
|---|---|
| [Troubleshooting](troubleshooting.md) | Fixes listed by symptom |
| [Upgrade notes for v0.5.0](upgrade-v0.5.0.md) | Battery Power sign change, Home Assistant 2026.2.0 minimum, new dashboard and state class repairs |
| [Upgrade notes for v0.3.0](upgrade-v0.3.0.md) | What changed since v0.2.1 and what to check |
| [Uninstall](uninstall.md) | Remove the integration and its files |
| [Roadmap](../ROADMAP.md) | Planned work by priority |
| [Changelog](../CHANGELOG.md) | What each release shipped |
| [Testing](testing.md) | Run the stubbed and the real Home Assistant test suites (for contributors) |

## Diagrams

Mermaid sources. GitHub renders them, or paste one into the [Mermaid live editor](https://mermaid.live).

| Diagram | Shows |
|---|---|
| [Module architecture](architecture.mermaid) | Which module calls which, and the line between the Home Assistant layer and the pure logic in `core/` |
| [30-second update cycle](update-cycle.mermaid) | One coordinator cycle and the nightly charge target write |
| [Tariff rate precedence](tariff-precedence.mermaid) | How the current rate is chosen |
| [Immersion decision](immersion-logic.mermaid) | The divert rules, the cooldown and manual overrides |
| [EV charger decision](ev-charger-logic.mermaid) | When the integration selects Fast, Stopped, Eco+ or Solar |

The charge target rules are in [Concepts](concepts.md#overnight-charge-target). A flowchart of them would only duplicate that list.

## Requirements

- Home Assistant 2026.5.0 or later. This is the minimum declared in `hacs.json`. Home Assistant 2026.5 itself needs Python 3.14.2 or newer.
- [GivTCP](https://github.com/britkat1980/giv_tcp) publishing your inverter to Home Assistant over MQTT. Discovery accepts the GivTCP v3 and v2 battery SoC entity names.
- A GivEnergy hybrid inverter with a battery.

Charge targets can only be written when GivTCP exposes its charge control entities. See [Configuration](configuration.md#screen-your-system).

GivTCP's **Real Time Control** setting must be on for the inverter to take those writes. See [Writes to the inverter are not confirmed](troubleshooting.md#writes-to-the-inverter-are-not-confirmed).
