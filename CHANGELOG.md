# Changelog

What each release changed, newest first. Planned work is in [ROADMAP.md](ROADMAP.md).

## v1.0.0

The first 1.0 release. It adds a Devices page to the new dashboard and offers more plans to choose from. A stored
dashboard keeps its old pages until you submit the **out of date** repair. Restart Home Assistant
after the upgrade.

**Added**

- A **Devices** page on the new dashboard. It shows what each device cost today, over 7 days or this
  bill, and how much of that came from solar, the battery and the grid. Administrators choose the
  devices there. The list is the Energy dashboard's own list of devices.
- Each device on the Devices page opens to show what powered it, when it runs, its last runs and
  advice on using less or paying less. A car charger shows what each car took. A card lists what
  your devices could save.
- **Choose devices** is a screen of its own. Say what each device is, pick the sensors shown with
  it, add cars to a charger and mark a device that is measured inside another.
- On the new dashboard, Hot water and EV charger open as pop-ups over the page you are on.
- On the new dashboard, tap a line chart to read every value at that moment.
- The bill table on the dashboard says what the finished days of this bill period cost for energy against the same days a year ago, once a year of daily history is held.
- More plans can be chosen from the list. A plan with weekend or seasonal rates, or with a charge
  or tax the settings have no field for, is kept whole and priced day by day, with everything
  included in the price.

**Changed**

- The list of plans is now read from the tariff service first. While the service cannot be reached,
  a saved copy less than a week old is used, and then the public copy on GitHub. The public copy
  will be removed in a later release.

**Fixes**

- The alternative heating banner no longer says the water is close to its lower limit when it is
  below it. The new dashboard gives both temperatures.
- On the new dashboard, **What it should cost** on Tomorrow is drawn as a table again, not as a
  line of text full of `|` characters.
- **Find a cheaper plan** and the daily **Tariff Rank** no longer rank plans you could not switch
  to: plans that price only the network or only the supply, plans closed to new customers, and,
  when your tariff came from the list, plans sold only in another region. Where no plan is left to
  compare, the search says so and Tariff Rank reads unknown.
- The year-on-year action compared the bill period so far with the whole of last year's period, so the change looked far too good part way through. It now compares the same days of both where the daily history has them, and says which it did in `delta_basis`.

**Upgrading**

- Two more libraries are needed for the Devices page. Home Assistant installs them.
- Requests to the tariff service carry an anonymous ID for your install and the versions of the
  integration and its tariff library, and the service records the country, region and network. No
  usage or settings are sent. See the tariff page of the documentation.
- The integration now needs version 0.26.1 of its tariff library. Home Assistant installs it. If
  the old one is still in memory after the upgrade, the public copy is read until you restart.
- Nothing changes for a tariff already saved. To use such a plan, choose it under **Configure**,
  then **Tariff**, then **Tariff source**. An older version of the integration that you go back to
  keeps the rates of the day you chose the plan.

## v0.30.0

This release redesigns the Hot water and EV charger pages on the new dashboard. A stored dashboard keeps its old pages until you submit the **out of date** repair. Restart Home Assistant after the upgrade.

**Changed**

- The Hot water and EV charger pages of the card look are drawn in the card design: a sentence on
  what is happening now, today's figures, a chart of the last day, the last seven days and, for the
  charger, the car and the recent charges. Charge now and Pause stay on the EV charger page. The
  classic look and the Shadow tariffs page are unchanged.

**Upgrading**

- A stored dashboard switches when you submit its "out of date" repair, or run
  `givenergy_inverter_manager.update_dashboard`. The dashboard strategy changes on the next reload.

## v0.29.0

This release redesigns the Settings page on the new dashboard and fixes the replay. A stored dashboard keeps its old Settings page until you submit the **out of date** repair. Restart Home Assistant after the upgrade.

**Changed**

- **A redesigned Settings page** on the new dashboard. It matches the other tabs, says what each setting does beside it, and lists what changed in the last day.

**Fixes**

- The replay on the new dashboard now shows the date and time it is at.
- Pressing play after the replay has finished starts the day again from midnight.

**Upgrading**

- A stored dashboard keeps its old Settings page until you submit the **out of date** repair.

## v0.28.0

This release redesigns the dashboard. A stored dashboard keeps its old layout until you submit the **out of date** repair, so nothing changes on screen until you choose it. Restart Home Assistant after the upgrade.

**Added**

- **A redesigned dashboard.** The five tabs are now drawn by a card that ships with the integration: a picture of your home with the live power, a replay of today, tab buttons with their own icons, and charts for the day, tonight, the bill and tomorrow. It needs no HACS card.
- **A `look` field on `update_dashboard`.** `cards` is the new design and `classic` keeps the standard cards. The action remembers the choice. A strategy dashboard takes `look: classic` under `strategy:`.

**Fixes**

- On the new design, energy that went from the grid into the battery is no longer counted as running your home.

**Upgrading**

- A stored dashboard keeps its old layout until you submit the **out of date** repair, which writes the new design. To stay on the standard cards, run `update_dashboard` with `look: classic` instead of submitting it.
- A strategy dashboard shows the new design after a reload of the page.

## v0.27.0

This release moves a followed plan to the plan that took over when the tariff store says it has ended, lists the integration under Solar and batteries, and reads the tariff store without a worker thread. Nothing needs changing on upgrade.

**Added**

- **Listed under Solar and batteries.** The integration now says which category it belongs to, so it is easier to find in the Home Assistant integration list and the Marketplace. Nothing changes in your setup.

**Changed**

- **A plan that ended moves to the plan that took over.** When the tariff store names the plan that replaces the one you follow, and updates are on, your saved rates become the new plan's from the day it starts. A notification says so and Undo puts the old plan back. With updates off, a repair offers the move. With no named successor, or it is sold in more than one area, nothing moves and the repair that says the store no longer lists your tariff is raised as before.
- **The tariff store is read without a worker thread.** The setup screens, the daily tariff check and the plan ranking now use the tariff library's async client through Home Assistant's web session. Nothing changes in your setup. This is what lets the integration keep declaring the Platinum tier of the Home Assistant quality scale.

## v0.26.2

This release updates the tariff library so it matches the Utility Tariffs integration. Restart Home Assistant after the upgrade, with internet access once, so it installs the new library.

**Changed**
- The tariff library `utility-tariffs-lib` is updated from 0.9.1 to 0.15.0, so it matches the Utility Tariffs integration. Restart Home Assistant after the upgrade so it installs the new library, which needs internet access once. Nothing about your tariff, bill or entities changes.

## v0.26.1

This release fixes a clash with the Utility Tariffs integration that stopped Utility Tariffs loading. Restart Home Assistant after the upgrade, with internet access once, so it installs the new library. Nothing else needs changing on upgrade.

**Fixes**
- The tariff library `utility-tariffs-lib` is updated from 0.8.0 to 0.9.1, so it matches the Utility Tariffs integration. Home Assistant keeps one copy of each Python package. With this integration pinning 0.8.0 and Utility Tariffs 1.8.0b4 pinning 0.9.1, the older pin could put 0.8.0 back and Utility Tariffs then failed to load ("cannot import name 'add_months'"), with nothing in the Utility Tariffs log. Restart Home Assistant after the upgrade so it installs the new library, which needs internet access once. Nothing about your tariff, bill or entities changes.

## v0.26.0

This release takes up a correction the store makes to the tariff you follow, updates the tariff library and fixes tonight's charge target on a day that uses the charge up. Costs already counted are not repriced yet: the repricing of the bill-period totals follows in a later release. Restart Home Assistant after the upgrade so it installs the new library, which needs internet access once.

**Changed**
- The tariff library `utility-tariffs-lib` is updated from 0.4.0 to 0.8.0. Home Assistant has one copy of each Python package, and the Utility Tariffs integration needs 0.7.0 or later to read gas tariffs and corrected revisions. With both integrations installed, the older pin could leave Utility Tariffs on 0.4.0, so adding a gas tariff failed with "The tariff store could not be read".
- A tariff followed from the store now takes up a correction. When the store replaces a revision it published wrongly, with one that starts on the same day, your saved rates are updated to the corrected prices as for any new revision (or a repair offers them, if you turned updates off). Costs already counted keep the prices they were counted with. A tariff saved before this release is recognised from its next price change.

**Fixes**
- Tonight's charge target is no longer lowered for the day after tomorrow's solar on a day that uses the charge up. With a **Day after tomorrow forecast sensor** set, a forecast above the battery's capacity took points off tonight's target whatever tomorrow looked like. On a dull day the plan asked for 100%, the day after's forecast took 16 points off (25.1 kWh on a 19 kWh battery), and the house then bought that energy at the day rate once the battery ran flat, although the battery had the same room for the day after's solar either way. Now the reduction is never more than the charge the simulated day still holds above your minimum SoC when it ends, so a day that runs the battery down gives nothing up and the reason has no `Overmorrow` note. A sunny tomorrow that leaves the battery charged still makes room as before.
- The day after tomorrow's forecast is now scaled by the same recent accuracy factor as tomorrow's. Before, it was the provider's raw figure, so a provider that had been reading high could lower the target on a forecast the plan would not have trusted for tomorrow. The `Overmorrow` note in **Overnight Charge Reason** shows the scaled figure. Nothing needs changing on upgrade. See [Overnight charge target](docs/concepts.md#overnight-charge-target).

## v0.25.1

This release moves the tariff data to a new public repository and updates the tariff library. Nothing needs changing on upgrade.

**Changed**
- The default tariff store is now read from the `utility-tariff-data` repository instead of the `utility-tariffs` one. The folder layout and the plans are the same, so your tariff, bill and entities do not change.
- The tariff library `utility-tariffs-lib` is updated from 0.3.1 to 0.4.0. Home Assistant installs it when it restarts, so it needs internet access once.

## v0.25.0

This release stops scheduled immersion heating from running on top of a car and house battery charge, which could stop the car charging, and adds a log of every command sent to the EV charger. Nothing needs changing on upgrade.

**Added**
- An **EV command log**. Every command the integration sends to the EV charger's charge mode is now logged with its time, the mode set, the reason and the result: sent, failed, held back by the write cooldown, or skipped in dry run. A mode change it did not send, such as one made by the charger or its app, is logged too, with the Home Assistant user or automation when there is one. The last 50 entries are the `recent_commands` attribute of the EV charger **Mode Decision** sensor, newest first, and are saved across restarts. Nothing needs changing on upgrade. See [Find out what was sent to the EV charger](docs/troubleshooting.md#find-out-what-was-sent-to-the-ev-charger).

**Changed**
- Scheduled immersion heating now waits while the car and the house battery are both charging from the grid, or the battery charge is about to start, and starts again when either stops. Before, the 3 kW element came on at 02:00 as the battery charge started, on top of the car, and the car stopped charging when the supply voltage fell. A running heater is turned off for the wait, within the usual 10 minute switch hold. Solar surplus heating and the minimum temperature rule are not held back, and nothing changes when no car is charging. Nothing needs changing on upgrade. See [Scheduled immersion heating](docs/concepts.md#scheduled-immersion-heating).

**Fixes**
- A single dropped reading from the EV charger no longer re-plans the night. The overnight charge plan now treats the car as unplugged only after the charger has read unplugged for 10 minutes. Plugging in still counts at once. Before, a one-minute dropout moved the charge target, and a few of them used up the three re-plans allowed a night, so the target could stay lower than planned. Nothing needs changing on upgrade.

## v0.24.0

This release adds a live ranking of the cheapest plans for your usage, shadow tariffs, car sensors, a redesigned Bill & tariff tab and a start and end time for the EV charge window. Check the EV charger settings after upgrading: the charge window is now a start and end time, and **Hold Battery While EV Charges** is on by default.

**Added**
- **A live ranking of the cheapest plans.** Once a day, after midnight, and once at start-up, the integration prices your last whole bill of measured usage under every plan in the tariff store for your country and area, and ranks them with your own tariff. Two new sensors show the result: **Tariff Rank** (your place among all the plans, 1 being the cheapest, with the cheapest plans and the days priced as attributes) and **Cheapest Plan Saving** (what the cheapest plan would have saved over that bill, 0 when yours is the cheapest). A **Cheapest plans** section under the bill on the Bill & tariff tab shows the cheapest five and your own tariff as bars on one scale, and opens with a sentence on where your tariff stands and which plan your last bill would have been cheapest on. A plan with no export price is priced with your own export rate. It re-prices past usage, never forecasts, and never changes your tariff. Nothing needs changing on upgrade. **Upgrading:** a stored dashboard shows the section after you press **Submit** on the out-of-date dashboard repair. See [Cheapest plans](docs/tariff.md#cheapest-plans-live).
- **Configure → Shadow tariffs → Find a cheaper plan** prices your past usage under every plan in your tariff's country and area, over a number of whole bills or weeks, and ranks them with your own plan. It always says where your plan ranks: in the top 3, or its place out of all the plans compared and how far it is from the cheapest. A plan with no export price is priced with an export rate you type. You can add one of the plans as a shadow tariff. It never changes your tariff. Nothing needs changing on upgrade. See [Find a cheaper plan](docs/tariff.md#find-a-cheaper-plan).
- **Configure → Shadow tariffs → Add** now offers **Choose one from the list**: pick the country, supplier, plan and area, check the rates and save. It asks for an export rate when the plan lists none, and keeps a note of where the rates came from. It does not follow later price changes. A plan whose rules the saved rates cannot hold is not offered. Nothing needs changing on upgrade. See [Shadow tariffs](docs/tariff.md#shadow-tariffs).
- **Configure → Tariff → Tariff source** gains **Turn automatic updates off** and **Turn automatic updates on** for a tariff that follows the list, and **Undo the last update**, which puts back the prices from before the last automatic update and turns updates off. With updates off, a newer version raises the repair "A newer version of your tariff is available". Nothing needs changing on upgrade. See [Updates from the list](docs/tariff.md#updates-from-the-list).
- Choosing a plan from the list now asks for your export rate when the plan lists no export price, so exported energy is paid on your bill. A plan that lists one keeps the published price. The review shows "this plan lists no export price" instead of an export price of 0. A rate you type survives the plan's automatic price updates until the list holds an export price. Nothing needs changing on upgrade. See [Export price](docs/tariff.md#export-price).
- A tariff chosen from the list now follows it. Every day at 00:05, and once at start-up, the integration reads the plan again. When newer prices are in force it saves them as one set and shows a notification. They apply on the day they start, so the day that just ended keeps the old prices. If the list cannot be read nothing changes. If the plan has left the list, or its new prices use a rule the saved rates cannot hold, the repair **Your tariff needs attention** appears and your rates stay. A tariff you entered or edited yourself is never changed. A repair, **A newer version of your tariff is available**, is ready for a tariff that is set not to update itself. Nothing needs changing on upgrade. See [Updates from the list](docs/tariff.md#updates-from-the-list).
- **Configure → Tariff → Tariff source** shows where your tariff came from and lets you choose a plan from the list, as setup does. Choosing one replaces the saved rates, standing charge, levy, VAT and discount when you save, and asks for your bill start day. For a tariff that follows the list you can stop following it and keep the rates as they are. Changing a rate or a bill figure by hand on such a tariff also stops it following the list, and the change list before you save says so. A tariff you entered yourself is unchanged. Nothing needs changing on upgrade. See [Choose a tariff from the list](docs/tariff.md#choose-a-tariff-from-the-list).
- Setup can now fill in your tariff from a list. When you tick the tariff page, you choose **Choose from the list** or **Enter it myself**. The list asks your country, supplier, plan and, where a plan has more than one, your area. Opening the list reads the published index again, so a plan added since you last looked is offered at once. It then shows the rates as a bill reads them and asks for your bill start day. The rates, standing charge, VAT and discount are saved as your tariff, with a `tariff_source` option that records where they came from. If the list cannot be read, or a plan has rates the tariff settings cannot hold (weekday, seasonal or public holiday rates, or more than five timed rates), setup says so and you enter the rates yourself. Plans whose published prices already include VAT keep the prices as published (the new `vat_included` option). Nothing needs changing on upgrade. See [Choose a tariff from the list](docs/tariff.md#choose-a-tariff-from-the-list).
- A **Shadow tariffs** view on the dashboard, opened from a new Shadow tariffs heading under the bill on the Bill & tariff tab. It opens with the answer: the shadow tariff that would have cost least so far and by how much, or that your tariff is the cheapest. Your tariff and each shadow tariff then show as bars on one scale, the cheapest first, with the bill so far and how it compares in words (less or more). Each shadow tariff has a column of its own with its bill in large type, its day of rates as a coloured strip and the import and cost in every band, side by side on a laptop and stacked on a phone. The shadow bill sensors gain `days_with_data`, `bands_table` and `would_be_cheaper` attributes, and the Shadow tariffs section needs the sensors enabled. A stored dashboard shows the view after you update it from the out-of-date repair or run **Update dashboard**.
- **Configure → Shadow tariffs** lets you set up to three other tariffs to compare with your own. Each has a name, a base rate, an export rate, time-of-day rates, a standing charge, a levy, VAT and a discount, starting from your current tariff. It follows your base rate name and bill start day. A shadow tariff never writes to the inverter and does not change the charge plan. Adding or removing one reloads the integration when you save.
- Each shadow tariff adds three entities to a new **Shadow tariffs** device: **<name> bill so far**, **<name> difference from your tariff** (positive means the shadow costs more) and **<name> would be cheaper so far**. They re-price this bill period's measured usage from the half-hourly energy history, with your own tariff priced the same way, so the two are like for like. They are on as soon as you save, and they exist only while a shadow tariff is set up. Your real bill sensors and entity IDs do not change. Nothing needs changing on upgrade. See [Shadow tariffs](docs/tariff.md#shadow-tariffs).
- A **Hold Battery While EV Charges** switch (EV charger only, off by default) in Settings. While it is on and the car draws from the house battery, the integration pauses battery discharge for 30 minutes at a time, renews the pause while the car keeps charging, and puts your previous battery pause back once the car has stopped for 5 minutes. The previous pause is saved to disk, so a restart in the middle of a hold still ends it. It leaves a pause that stops charging alone, sends nothing in dry run, and never stops the charger. **Upgrading:** nothing changes until you turn the switch on. See [Hold Battery While EV Charges](docs/concepts.md#ev-charger).
- The dashboard now shows the car when one is set up: its battery level and plug state as two tiles in the EV charger box on Home energy, and its plug state, battery level, power and location as a row of figures on the EV charger view. Home energy keeps the box short, and the other two figures are one tap away. They are hidden while no car is set up. **Upgrading:** a stored dashboard keeps its old layout until you press **Submit** on the out-of-date dashboard repair. The strategy dashboard updates by itself.
- A **Hot Water Status** diagnostic sensor on the immersion device, with the immersion switch. It reads `ok`, or `error` when the heater switch or a temperature sensor you set is missing or unavailable, or a temperature sensor has not reported for an hour. Its `cause` attribute says which. A red **Hot water** tile shows first in the Hot water box while it reads `error`.
- The five live inverter readings (**Solar Power**, **Battery SoC**, **Battery Power**, **Grid Power** and **House Load**), **Inverter Temperature**, **Grid Carbon Intensity**, **Water Temperature**, **Lower Water Temperature**, **EV Charging Power**, **Session Energy**, the EV charger **State** sensor and the **Hot Water Status** sensor now have a `sources` attribute listing the entities they are based on, with each one's state, when it last reported and how many minutes ago, so a stale source can be seen.
- A repair, **The EV charger is not responding**, appears when the charger has read offline for about five minutes. It names the charger and says to check its supply and connection, and clears by itself when the charger reports again. See [The EV charger is not responding](docs/troubleshooting.md#the-ev-charger-is-not-responding).
- The integration now keeps a half-hourly record of your energy, a day at a time, for about 400 days. Each half hour holds grid import and export, solar, battery charge and discharge, grid energy stored in the battery, the house load, the EV charger and the immersion heater, and the battery charge at its end, with the inverter's own total for the day beside it so any drift can be seen. The last week is in the downloaded diagnostics under `energy_history`. It is saved in its own file, `.storage/givenergy_inverter_manager.energy_slots`, and nothing else reads it yet. It starts empty and fills from the first update after you upgrade, so it holds no earlier days. A later release will use it to check a bill against any tariff. Nothing needs changing on upgrade. See [Half-hourly energy history](docs/concepts.md#half-hourly-energy-history).
- **Configure → EV charger** now lets you pick the entities of your car: its battery level, plug state and location, and its battery size. The integration only reads these entities and never wakes the car. Saving a change here reloads the integration. Nothing needs changing on upgrade. See [EV charger](docs/configuration.md#ev-charger).
- A car set up there gets its own **Car** device with four sensors: **Plug Status** (plugged in, not plugged in or unknown, decided from the charger and the car together, with the reason in its attributes), **Battery Level**, **Charging Power** and **Location** (home, away or unknown, never a position). They exist only while a car is set up. The overnight charge plan does not use them yet and still follows the charger alone. See [Sensors](docs/sensors.md#car).
- When no car is saved yet, **Configure → EV charger** suggests the battery level, plug and location entities of a device that looks like a car: one with a device tracker, a battery sensor in percent and a plug sensor. If more than one device fits, nothing is suggested. You can change or clear every suggestion.
- The **Charging Plan** text now adds the car's charge when a car is set up and its reading is under an hour old, for example "The car is at 38%, about 38 kWh to reach 100%.". The energy needs the car's battery size in **Configure → EV charger**. It says nothing about the car when none is set up, and nothing when the charger holds another car. The plan itself does not change.

**Changed**
- The **Bill & tariff** tab is redesigned to read at a glance and to hold together at every screen width. **This bill period** opens with the bill so far in large type and one line on where it is heading, then what solar and the battery have saved, over two bars on one scale: the bill with them and without them. The four small tiles are gone. **This bill, line by line** sits beside it. Import cost, Export credit, Avg per kWh and the cost by use chart have their own **Import and export** section. In **Tariff**, a strip of the day shows each rate in its own colour, from green for the cheapest to red for the dearest, and each rate in the table carries its colour. The export rate, standing charge, levy and bill start day sit under **Other charges**, which opens when tapped. **Each day** is closed until tapped, because the chart shows the days. On a laptop each wide section shares a row with a narrow one, on a tablet the narrow ones pair up, and on a phone they stack. The rate strip's history graph is gone from the tab. **Upgrading:** a stored dashboard keeps its old layout until you press **Submit** on the out-of-date dashboard repair. The strategy dashboard follows on the next page load.
- The tables on the Bill & tariff tab and the Shadow tariffs view now fill the width of their card on every install. Before, a table was only as wide as its text unless card-mod was installed. A day, an energy figure and a rate window no longer wrap in the middle on a phone. The `bill_table`, `days_table` and `summary_table` attributes of the Bill audit sensors and the `bands_table` attribute of a shadow bill sensor are now HTML tables, where they were markdown tables. A markdown card shows them as before. A template that split their text on `|` needs changing.
- The base rate, export rate, standing charge and time-of-day rate boxes in Setup, Configure and Shadow tariffs now accept any number of decimal places, where they refused more than three. A price such as 0.096512 per kWh can be typed as it appears in a tariff file. Nothing needs changing on upgrade.
- **Hold Battery While EV Charges** is now on by default. While the car draws from the house battery, the integration pauses battery discharge so the grid supplies the car. It is still a switch in Settings, and turning it off stops the hold and puts your previous battery pause back. **Upgrading:** an install that never changed the switch now holds the battery while the car charges. Turn the switch off to keep the old behaviour. A switch you already set stays as you set it.
- The **Car Charger** node on the power flow now shows whenever a car is plugged in, not only while it draws power. Under it, the car's charge in percent shows while the charger and the car agree that car is plugged in at home and its reading is under an hour old, followed by why it is not charging: an hourglass while it waits for a cheap rate or spare solar, a pause sign while paused, a tick when the charge is complete. With no car plugged in the node stays hidden at zero power as before. A visitor's car, a car that is away or a stale reading show the symbol but no percentage. The car's charge is the car's own report, so it can lag a charge by up to the car's update interval. **Upgrading:** press **Submit** on the out-of-date dashboard repair to update a stored dashboard.
- The EV charger settings (**Charge now**, **Pause**, **Charge hours before** and **Charge hours after**) now have their own **EV charger** box in Settings, shown only while an EV charger is set up. Before, they sat under System beside Dry run and Verbose logging. **Upgrading:** a stored dashboard keeps its old layout until you press **Submit** on the out-of-date dashboard repair. The strategy dashboard updates by itself.
- A GivEnergy charger found in **Grid** with a car plugged in is now moved to **Solar** even when there is no spare solar. Before, it was only moved when the surplus was 1380 W or more. The integration still never selects Grid, and never stops this charger. If you charge from the grid with it, set the charge in the charger's own app or schedule.
- A Zappi is now put in **Stopped** when no car is plugged in, and taken out of **Fast** when nothing asks for it: at the end of the charge hours, after a restart, or after a charge you started by hand. It goes to **Eco+** instead when the surplus is 1380 W or more. Before, a Zappi left in Fast started charging the moment a car was plugged in, even outside the charge hours. A cheaper period or **Charge now** still selects Fast, and a charge you want outside the charge hours needs **Charge now** or **Charge hours before/after**. See [Cheaper-rate charging](docs/concepts.md#ev-charger).
- The EV charger state now reads **offline** when its status sensor is unavailable or has not reported for 30 minutes, for example when the charger has lost power or its connection. This works for every supported charger brand. Before, the state kept its last value, so a charger switched off at the fuse panel kept reading disconnected. The text on the main page now says **Charger not responding**, and with the card-mod card installed the box turns red while it lasts. An automation that watched this sensor for `unavailable` or `disconnected` may now also see `offline`.
- The EV charger text now says **The car is disconnected** when no car is plugged in, and says whether spare solar is available and would go to the car once it is. Before, it read "The charger is disconnected" and told you to turn on Charge now. The **Charge now** and **Pause** buttons also show on the EV charger page, and only while a car is plugged in.
- Every user who can open the dashboard can now tap **Charge now** and **Pause** on the main page and the EV charger page, not only administrators. Before, only administrators saw them. The charge hours settings stay in Settings, for administrators. Press **Submit** on the out-of-date repair to update a stored dashboard.
- The EV charge window is now a **Charge start time** and a **Charge end time** in Settings (EV charger only, 23:00 to 09:00 by default), not the cheaper-rate periods widened by **Charge hours before** and **Charge hours after**, which are gone. Inside the window a plugged-in Zappi is put in **Fast**, and nothing else changes its mode: **Pause**, **Charge now** and the solar surplus rule all step aside until the window ends. Outside the window it goes back to **Eco+** once, when this integration had set Fast, and **Eco+** starts again whenever the surplus is 1380 W or more. A Zappi in Fast that you set by hand outside the window is left alone. The integration no longer sets a Zappi to **Stopped** when no car is plugged in, no longer takes a Zappi out of Fast whoever set it, and no longer switches it to **Stopped** or back to **Eco+** when **Pause** ends, because those rules kept changing the mode back and forth and could fight a mode you had set. **Pause** and **Charge now** still work outside the window. **Charge now** also holds the house battery back while it is on, whatever the **Hold Battery While EV Charges** switch says, so a charge you ask for on demand never runs on the battery. **Upgrading:** the old hours settings are ignored, so the window starts at 23:00 to 09:00. That is an hour past the Night rate at 08:00, so set the end time to 08:00 if you do not want the car to charge at the Day rate from 08:00 to 09:00. A stored dashboard shows the new times after you press **Submit** on the out-of-date dashboard repair. See [Charge window](docs/concepts.md#ev-charger).

**Upgrading**
- The tariff code is now installed by Home Assistant from PyPI as the package `utility-tariffs-lib`, instead of being copied into the integration. The first start after the upgrade downloads it from GitHub, so Home Assistant needs internet access once. After that it is kept. Nothing about your tariff, bill or entities changes.

## v0.23.0

This release adds cheaper-rate charging for a plugged-in Zappi, new charge controls and a charging plan on the EV charger page. Nothing needs changing on upgrade. Charge hours before and after start at 0, so the car charges only in the cheaper rate periods until you set them.

**Added**
- A Zappi with a car plugged in now charges in **Fast** during any rate period cheaper than the base rate, such as the Night and Nightboost bands, with or without solar surplus, and goes back to **Eco+** when that period ends. Before, the integration only ever switched to Eco+, so a car plugged in at night waited for the sun and a big battery could take days to fill. A Zappi left in Fast by hand is not touched when the period ends. Other chargers keep the surplus-only rule. New **Charge Now** and **Pause Charging** switches (EV charger only) charge at any rate or stop the charge until you turn them off or unplug the car. Administrators can tap them on the main page while a car is plugged in, and in Settings. The main page now also says why the car is not charging. Two new settings, **Charge hours before** and **Charge hours after** (EV charger only, in Settings, 0 to 6 hours, 0 by default), let the car charge outside the cheap rate hours. The EV charger page now starts with the **Charging window** (a new sensor, for example `21:00 to 09:30`) and the car's **Charging Plan**, a new sensor that says when the car will charge and at what rate. See [Cheaper-rate charging](docs/concepts.md#ev-charger).

## v0.22.1

This is a fix release. If you set up the immersion heater before, check on **Configure → Immersion heater** that the switch is your heater and not one of this integration's own switches.

**Fixes**
- The list of switches that look like an immersion heater, on the hot water page of the setup and options wizards, no longer includes this integration's own switches (such as **Auto Immersion Divert**). Before, they were offered as the heater because their names contain "immersion". They are found by the integration that registered them, not by name.

## v0.22.0

This release adds two repairs and an optional lower hot water temperature sensor, shows the overnight plan only in the evening, and declares the Platinum tier of the Home Assistant quality scale, with strict typing across the whole integration.

**Added**
- A repair, **The hot water temperature sensor is not reporting**, appears when a hot water temperature sensor, the main one or the lower one, reads unavailable or unknown for about five minutes. It names the sensor and clears when every one reads again. Before, a thermometer that dropped out stopped the ready-by plan and the temperature controls with nothing on screen to say why. See [The hot water temperature sensor is not reporting](docs/troubleshooting.md#the-hot-water-temperature-sensor-is-not-reporting).
- An optional **Lower hot water temperature sensor** under **Configure → Immersion heater**, for a second thermometer lower in the cylinder. It adds a **Lower Water Temperature** sensor on the Immersion device and a second line, **Water, lower**, in the water temperature chart, so the graphs show both. It is for the graphs only: no decision, ready-by plan or control reads it, and an unreadable lower sensor changes nothing. Needs the main hot water temperature sensor too. A stored dashboard shows the second line after you press **Submit** on the out-of-date repair.
- A repair, **The immersion switch is not taking commands**, appears when two commands in a row to the immersion switch fail or find it unavailable, about 10 minutes of a heater that cannot follow the plan. Before, the failure showed only in the log, and the water could stay cold. A cloud plug whose account needs to sign in again, such as Tuya, is the usual cause. It clears when a command goes through. See [The immersion switch is not taking commands](docs/troubleshooting.md#the-immersion-switch-is-not-taking-commands).

**Changed**
- The integration now declares the Platinum tier of the Home Assistant quality scale (`quality_scale` in the manifest). `quality_scale.yaml` records the evidence for each rule, with a reason for each rule that does not apply, and a test fails if the manifest claims a tier while a rule at or below it is still open. Every module of the integration is now fully typed and checked under strict mypy in CI, and `py.typed` marks the code as typed. This is internal work: no entity, setting or behaviour changes.
- **Tonight's Charge Plan** no longer reads "Skip charge" while a charge is running. A charge that runs on past the cheap rate, because the plan widened the window, was not recognised as the night's charge, so once the battery passed the skip threshold the text turned to a skip. The text and its card now show the held plan, as the other plan sensors do, and a charge inside the planned window counts as running. Nothing written to the inverter changes.
- The overnight plan skips only when a simulated day also holds. From the level the battery is expected to have at sunrise with no charge, the day must stay at or above your minimum SoC. Before, a high battery level and a good forecast were enough, so a night with a heavy load could skip and leave the battery on the minimum by evening. The reason then says `Not skipping` and why. See [Overnight charge target](docs/concepts.md#overnight-charge-target).
- A command the immersion switch rejects, or that finds it unavailable, no longer counts as someone switching the heater off by hand. Before, the unchanged "off" was read as a manual switch-off, and automatic control waited a further 10 minutes before trying again. The manager now retries once the usual 10 minute pause ends.
- The overnight plan now shows only from an hour before solar is expected to end until the charge window has closed. Through the day, **Tonight's Charge Plan** says `Tonight's plan will be ready around 17:00`, and after the night's charge it says `Overnight charge complete` with the battery level. The dashboard's Tonight line and section follow. Before, a "tonight" figure was shown all day from the charge level at that moment, which could read "Skip charge" in the morning and flip in the evening as the battery ran down. The charge itself is worked out and written as before. See [When the overnight plan is shown](docs/concepts.md#when-the-overnight-plan-is-shown).

**Fixes**
- The **Start the alternative heating** banner and the Water Heating Low Water Trigger now clear once the water has recovered to 3 °C above the lower boundary. Before, a hot water draw that dropped the water below the boundary kept the trigger on until the water reached the target, even after it had warmed back up.

**Removed**
- Outside that time **Recommended Overnight Charge Target**, **Overnight Charge Reason**, **Estimated Overnight Charge Cost**, **Overnight Charge Window**, **Estimated SoC at Sunrise Without a Charge**, **Estimated SoC at Sunrise With the Planned Charge**, **Battery Overnight Outlook** and **Battery Overnight Confidence** (and its attributes) read unknown.

**Upgrading**
- An automation or template that reads one of those sensors by day gets unknown. Guard it with `has_value()`, or read it from the evening on.

## v0.21.0

This release puts the EV charger and immersion on their own devices, keeps the overnight plan readable after the charge, and reads the battery capacity and maximum output from GivTCP. Entity IDs, history and settings carry over on upgrade.

**Changed**
- The setup screen that asks you to pick the five inverter entities by hand now checks them. It refuses an entity that does not exist or reads unavailable and asks you to choose again. Before, it only checked that each field was filled in, and a wrong choice showed up later as an inverter that would not load. Reconfigure already did this.
- The EV charger and immersion entities now sit on their own devices, **EV Charger** and **Immersion**, which hang off the main device. Their names lose the repeated prefix, so **EV Charging Power** is **Charging Power** on the EV Charger device and **Immersion Heater Power** is **Heater Power** on the Immersion device. The full name on a card or in a history graph reads the same as before, except that **Auto Immersion Divert** is now **Immersion Auto Divert**.

- **Minutes Remaining in Rate Period** keeps counting on the base rate. It shows the minutes until the next timed period starts, where it used to read unknown from the moment a timed period ended.
- The recommended overnight charge target shows the minimum SoC on a night the charge is skipped, which is the value written to the inverter. Its `plan` attribute still says `skip`.
- The charge plan keeps showing the charge once it has run, instead of switching to "Skip charge" when the battery reaches the target. When the target is already met, for example in the morning plan for the coming night, the plan reads "No top-up needed" instead of "Add 0%".

**Added**
- The battery capacity and the maximum inverter output are now read from GivTCP's own sensors on every update, so setup no longer asks for the maximum output and a battery that grows is picked up. **Configure → Battery** has two new fields, **Battery capacity sensor** and **Inverter maximum output sensor**. Choose another sensor, or clear a field to use the typed value. The typed values stay as the fallback when a sensor is unavailable.

**Upgrading**
- On the first start after the upgrade, an existing install picks GivTCP's battery capacity and maximum inverter output sensors, when they exist and read a number. The values you typed stay as the fallback. Change or clear the sensors under **Configure → Battery**. A sensor you have cleared is not picked again.
- An existing install keeps every entity ID, unique ID, history and statistic. The sensors only change device, so a dashboard, automation or template that uses an entity ID carries on. A new install builds its IDs from the new device and entity names, such as `sensor.ev_charger_charging_power`, and [Automations](docs/automations.md) uses those. A device that appears later, such as an EV charger found after setup, takes the area of the main device. You can now delete the EV Charger or Immersion device from **Settings → Devices** once its hardware is no longer set, and the integration removes it itself on the next reload.

## v0.20.0

**Added**
- A **Longest immersion run** setting in the hot water options, 60 minutes by default, 0 for no limit. A scheduled immersion run, in the cheapest window or for a ready-by time, stops once the heater has been on for that long, even if the water has not reached its target, and does not start again for the same window or ready time. The ready-by plan is sized to it, so a run that needs longer starts that long before the ready time, and the water is not expected to be ready in full. Solar surplus heating is not limited. The minute count is held in memory, so a restart of Home Assistant starts it again. See [Scheduled immersion heating](docs/concepts.md#scheduled-immersion-heating).
- A warning for the longest immersion run. The new **Immersion Run Limit** sensor is `reached` once a scheduled run has been stopped by the limit, until the window closes, the ready time passes or the water is warm enough, and `idle` before that. Home energy shows an **The immersion stopped at its longest run** banner while it is `reached`, which says to raise **Longest immersion run** or set it to 0. A new **Warn when the longest run is reached** setting in the hot water options turns the sensor and the banner off. It is on by default, and the sensor reads `off` when the setting is off or the limit is 0. A stored dashboard shows the banner after you press **Submit** on the out-of-date repair.
- Two triggers for the alternative water heating, so an automation can alert you when it is worth starting. **Water Heating Ready-by Trigger** is `start_now` when the alternative has to start for the next ready time or the immersion does the heating at the rate in force. The water counts as needing heat as soon as it is 1 °C below the target, and the colder it is, the earlier the start. **Water Heating Low Water Trigger** is `start_now` while the water is within 1 °C above the lower boundary and the alternative is cheaper than the grid, so the immersion does not have to restart. Each is `idle` or `start_now`. Neither sends an alert or switches the alternative or the immersion. The attributes `run_minutes`, `saving_per_kwh` and, for the ready-by trigger, `start_by` and `ready_time` say what a run would be. The sensor exists only while Alternative water heating is on with a cost and the immersion switch is set. There is an example automation in [Automations](docs/automations.md#alert-when-the-alternative-heating-is-worth-starting).
- The dashboard shows the two alternative heating triggers. Home energy gets a **Start the alternative heating** banner below the repairs banner, shown only while either trigger reads `start_now`. The Plan section of the Hot water view gets **Ready-by start** and **Low water** tiles. Both need Alternative water heating. A stored dashboard shows them after you press **Submit** on the out-of-date repair.
- Two binary sensors for automations that follow the tariff. **Cheapest Rate Active** is on while the cheapest timed rate period is in force, and **Cheap Rate Active** is on while any period cheaper than the base rate is in force. They give an on or off state, where the Is On Cheapest Rate sensor gives Yes or No text. Both are off on a tariff with no timed rate period. See [Entities](docs/entities.md#binary-sensors).
- Today has a new chart, **Predicted and produced**: today's solar as the forecast expected it, with the low and high estimates either side, against what the Solar Power sensor made, with a marker for now. It shows only the producing hours with an hour either side, from just before sunrise to just after sunset. It needs apexcharts-card and a forecast sensor with a half-hourly forecast, such as Solcast. See [Today](docs/dashboard.md#today-tab).

**Changed**
- Ready-by immersion heating now waits for the sun. When the solar still to come today is at least three times the heater's energy for the run, the plan treats the sun's hours as free and no longer heats from the grid in the last minutes of a cheap band. Before, water drawn down at 07:39 with a ready time of 19:00 was heated at the Night rate until 08:00 even on a bright day. The wait ends as the forecast fades, and the plan then returns to the cheapest grid band. With no forecast, or a poor one, the plan still uses a cheap band before it ends. The **Planned heating** sentence says `from expected solar` for the solar hours. The cheapest window setting is unchanged.
- The charge window is now written in an order that never leaves the inverter with a gap. When the window moves later its end is written before its start, and when it moves earlier its start is written first. It used to be start then end every time, which could briefly leave a window that ended before it began.
- The grid power reading now counts as a required input. When the grid entity disappears or is unavailable, the integration reports the inverter inputs as unavailable, as it already did for solar, battery and house load, where it used to read the grid as no import without saying so. An idle grid now reads 0 W, where it could read -0 W.
- An inverter setting is now sent once and read back after 2, 4 and 8 seconds, and is sent again only if none of those reads showed it, at most twice. It used to be sent again after every missed read-back, up to three times, which cost the inverter extra register writes. A setting that never reads back can be tried again after a minute, where it used to wait five minutes. A write to an inverter entity that is missing, unavailable or unknown is refused without a service call. Turning a value on, then off, then on again within five minutes now sends all three, where the third was skipped.
- The immersion heating rate is now the average of the daily rates of the last 7 days, where it was the median of the last 5 runs. A day's rate is the average of that day's runs, and with one day of data that day is used as it is, so the rate adjusts itself over time. Runs of 10 minutes and at least 1 °C now count, where 20 minutes and 2 °C were needed, so an install that mostly does short top-ups now learns a rate too. The plan still adds 15% on top. An existing install plans with the median of its last 5 runs until its first new run is recorded. See [Scheduled immersion heating](docs/concepts.md#scheduled-immersion-heating).
- The immersion savings sensors for yesterday, this week and this month are now called **Immersion solar savings yesterday**, **Immersion solar savings this week** and **Immersion solar savings this month**, like the one for today. They count the solar energy sent to the heater, priced at the import rate less the export rate, and nothing the heater draws from the grid, so a small figure did not mean a small bill. **Immersion Cost Today** shows what the heater costs. The sensors keep their keys, so history, statistics and automations carry on. An existing install keeps its entity IDs, and a new install builds them from the new names. See [Renamed sensors](docs/sensors.md#renamed-sensors).
- On Home energy, Hot water and EV charger are now separate sections, so a tablet shows them side by side. A phone still stacks them in one column.

**Fixes**
- The charge window and target are set back once a long night's charge has ended. When a night needed more than the cheapest period, slot 1 was written to a later end (for example 07:15 instead of 04:00) and a high target. Both stayed on the inverter until the next evening's write, even when the plan then read Skip charge with a lower target. Now, once the extended window has closed, the integration writes the cheapest period and the plan's current target (the minimum on a skipped night) once. It does nothing in dry run beyond recording **Last Skipped Action**, during a manual charge or skip override, or while the feed is not live. The write log notes it with the reason `settle`.
- The alternative heating start is now worked out to have the water ready by the ready time. It used to come out hours early: for a 07:00 ready time and a 104 minute run, a start of 00:32, because it placed the run before the time the immersion would heat in the cheap hours. The start is now the ready time less the run, 05:16 in that example, and the colder the water, the longer the run and the earlier the start. The run is the degrees to lift divided by the heating rate, plus the margin. This changes the start time in the **Water Heating Cheapest Source** suggestion and its `alt_start_by` attribute, as well as in the new ready-by trigger.
- The two alternative heating triggers no longer flip while the water hovers at the margin. Once a trigger has fired it holds until the water is at the target. The ready-by trigger also ends with its ready time, and both end at once if the alternative stops being cheaper.
- The **Estimated Overnight Charge Cost** is now right when the charge window is longer than the cheapest rate period. It priced every kWh at the cheapest rate, so a charge that ran on into the next period, such as a Night rate after a cheaper Nightboost, looked cheaper than it was. The energy after the cheapest period is now priced at the rate in force then. A charge that fits the cheapest period costs the same as before, and so does one where the charge rate is not known.

**Upgrading**
- Scheduled immersion runs are now limited to 60 minutes. If your immersion needs longer than that to reach the target, raise **Longest immersion run** in Configure, Hot water, or set it to 0 for no limit.
- A stored dashboard keeps its old layout until you press **Submit** on the **The GivEnergy dashboard is out of date** repair. The hours of Predicted and produced are fixed when the dashboard is written, so run `update_dashboard` or press **Submit** again after the days have changed length by an hour or more.

## v0.19.11

The dashboard strategy loads again, and the integration has a new icon. 0.19.10 made the strategy time out on every fresh page, because its script ran before Home Assistant had set up the registry it looks the dashboard up in.

**Changed**
- A new integration icon: a battery inside a day and night dial, amber for the solar day and blue for the overnight charge. It replaces the house picture, which was hard to make out at the small size Home Assistant shows. There is now a sharper copy for high-resolution screens.

**Fixes**
- The dashboard strategy no longer times out with `Timeout waiting for strategy element` because its script ran too early. Home Assistant swaps its custom element registry for an empty one while it starts, and an element defined before the swap is never seen, so the dashboard waited its 5 seconds and failed however fast the server was. The script is small and often runs first, and 0.19.10 made it run sooner by letting the browser keep it, so the dashboard failed on every load of a fresh page. The script now defines its elements again in the current registry until they are there, for 30 seconds after it loads. The cause and the fix were checked in a real Home Assistant frontend: the elements were defined at 19 ms and again at 121 ms, and the dashboard loaded.

## v0.19.10

Home energy is rebuilt around the power flow, with Today, Tonight, Tomorrow and Bill & tariff as tabs, the overnight charge target no longer jumps about in the small hours, and the dashboard strategy no longer times out after a restart. The Each day chart on Bill & tariff now compares like with like. After upgrading, press **Submit** on the out-of-date repair to update a stored dashboard.

**Changed**
- Home energy is shorter and easier to scan, and Today, Tonight, Tomorrow and Bill & tariff are now tabs, each shown as an icon at the top of the dashboard. The heading above the power flow is now **Energy**. It holds a labelled **Settings** button, for administrators, and chips for today's solar, import cost and self-sufficiency. The Right now sentence, the Today so far and Hot water and EV chips and the More buttons are gone, because the power flow and the tabs already show them. Under the power flow, one line says **Tonight: won't charge** or **Tonight: will charge to 75%**, read from the live charge plan. **Where it came from**, the split of today's energy between solar, the battery and the grid, is now on Home energy as well as on the Today tab. Hot water and EV charger each have a box of coloured tiles that opens their page. Hot water shows the water temperature with a line of the last 24 hours, the heater as On or Off, the energy it used today and what that cost. The EV charger shows its state, its power with a line of the last 24 hours, today's energy and today's cost. Each box shows only while its device exists. See [Home energy](docs/dashboard.md#home-energy).

**Fixes**
- The dashboard strategy no longer times out with `Timeout waiting for strategy element` after a restart because the page came without the script. Home Assistant serves its page as soon as it starts, before this integration has registered the script, and over https the browser's service worker keeps that page for the next load as well, so the dashboard failed until a second reload. The script is now also kept as a Lovelace resource, which every page reads over the websocket, so a page served early still loads it. The integration adds the resource at start (visible under Settings, Dashboards, Resources), replaces the one an older release left, and removes it with the last entry. A YAML resource list is not touched. The script's address no longer changes at each start, only at each release.
- By day, the **Recommended Overnight Charge Target**, its `plan` attribute and the **Overnight Charge Reason** no longer show last night's charge once the battery is above that target. The sensors hold a plan until it changes by a clear step, and a charge to 75% with the battery at 92% adds nothing, so a skip was never published. On 17 October at 16:38 the plan sensor said `Skip charge` while the target still read 75 and the plan field `charge`. A skip now replaces a held charge whose target the battery has reached, at once. The target written to the inverter does not change.
- The **Overnight Charge Reason** now says when the target it writes is the minimum SoC plus 5 points, not the simulation's. A shoulder month raises the minimum to at least 70%, so a simulated 71% is written as 75%, and the reason read `Target 71%.` with nothing to explain the 75. It now ends `Raised to 75%, the minimum SoC plus 5 points of headroom.` The target written does not change.
- The **Cheap Rate Floor** sensor no longer says it is waiting for the cheapest rate after that rate has ended. On a tariff with a cheapest period inside a longer night rate, it read `waiting for cheapest rate (Nightboost 02:00–04:00)` from 04:00 to 08:00. It now says the cheapest rate has passed.
- Tonight's charge target no longer jumps about in the small hours. The plan scales the house energy so far today up to a full day. At midnight that fell back to a fixed 15 kWh, and from 00:30 a few tenths of a kWh were scaled up by a factor of about 48, so each 0.1 kWh step of the house counter moved the day's total by about 5 kWh and the target by up to 28 points. On the night of 16 to 17 October the recommended target went between 100 and 75 seven times in 71 minutes with the forecast steady, and the written target depends on which side of a jump the write lands. Now the estimate starts from yesterday's load, taken the same way (without the car and the immersion), and hands over to today's data by 06:00, so a counter step moves it by under half a kWh and the day's total has no gap at midnight. With no yesterday on record, such as the first night, the start is 15 kWh as before. Estimated SoC at Sunrise, Battery Overnight Outlook and Tomorrow Outlook read the same figure, so they are steadier in those hours too. See [Overnight charge target](docs/concepts.md#overnight-charge-target).
- On the Bill & tariff page, the **Each day: what you paid and would have paid** chart now sets each day's import cost beside what the same use would have cost from the grid that day. It compared the day with the whole bill without solar, which adds the standing charge and levy and resets each bill period, so a day could look dearer with solar than without.

**Upgrading**
- A stored dashboard keeps its old layout until you press **Submit** on the **The GivEnergy dashboard is out of date** repair. A dashboard that uses the strategy gets the new layout when you reload the page.

## v0.19.9

The dashboard has a new layout: one page that shows what is happening now, with the detail on its own pages. It can be written into a dashboard you made and kept up to date with one click. After upgrading, press **Submit** on the out-of-date repair to get the new layout. New sensors estimate tomorrow's cost, price each EV charge and count this integration's repairs. The overnight figures now count the evening, the charge cost follows the target that is written, and tonight's charge target holds across midnight.

**Added**
- A new action, `update_dashboard`, writes the GivEnergy dashboard into a dashboard you made with **Settings → Dashboards → Add dashboard → New dashboard from scratch**. Give it the dashboard's URL path, such as `dashboard-energy`. The result is a plain dashboard, so it loads on devices where the strategy dashboard shows "Timeout waiting for strategy element". It replaces the dashboard's whole configuration, your own edits included, and saves the old configuration first to `givenergy_dashboard_backup.yaml` in the configuration folder. Only an administrator can run it. It refuses a YAML dashboard and a URL path with no dashboard. See [Add the dashboard](docs/dashboard.md#add-the-dashboard).
- A repair, **The GivEnergy dashboard is out of date**. Once `update_dashboard` has written a dashboard, the integration compares it with the layout it would build now: when Home Assistant starts, a minute after the integration's entities change, after its options are saved, and once an hour. When they differ, after an upgrade, a device change or an edit to the dashboard, the repair appears. Select **Submit** to write the current layout, with the same backup as the action. Nothing is written until you do. A dashboard you delete is forgotten and the repair goes. See [The stored dashboard is out of date](docs/troubleshooting.md#the-stored-dashboard-is-out-of-date).
- A sensor, **EV Session Cost**, for installs with an EV charger. It shows what the current charge has cost so far, from plug-in to unplug, and the last charge's cost while the car is unplugged. A charge that runs past midnight is one session. Each step is priced the way **EV Charging Cost Today** prices it, so solar that reached the car costs nothing. Its attributes hold the session's energy, start and end, the last 10 finished charges with their energy, cost and cost per kWh, and the same list as a table for a dashboard markdown card. The sessions are kept across restarts. See [Sensors](docs/sensors.md).
- A diagnostic sensor, **Active Repairs**, counts this integration's open repairs that you have not ignored. Repairs from other integrations are left out. Its `issues` attribute lists each one's title, severity and whether it has a fix, and its `summary` attribute holds one line per repair and a link to the Repairs page, for a dashboard markdown card. It updates as soon as a repair appears, clears or is ignored. See [Sensors](docs/sensors.md).
- A new sensor, **Tomorrow Outlook**, estimates what the solar day the charge plan is for should cost: the grid import, plus tonight's planned charge, less the export credit. It runs the plan's own half-hour simulation of that day from the level tonight's charge leaves, and prices each half hour's import at the rate in force then, including a dated tariff change that starts that day. The attributes give each line in kWh and money, the battery level at the end of the day and the lowest it reaches, the forecast used, a `basis` sentence and a `table` for the dashboard. It is an estimate, not a bill. See [Tomorrow's outlook](docs/concepts.md#tomorrows-outlook).
- The **Bill audit** sensor has two new attributes, `bill_table` (the bill line by line: you paid, would have paid with no solar or battery, and saved) and `days_table` (one row a day, newest first). The **Previous bill audit** sensor has `summary_table` (paid, would have paid and saved for the last bill period) and `period` (its dates, such as `16 Sep to 15 Oct`). They are markdown tables, so a markdown card shows them, unlike the `html` attribute, whose styles the card drops. The `html` attribute and the states are unchanged. See [Bill audit](docs/concepts.md#bill-audit-and-the-cost-without-solar-or-battery).

**Changed**
- The dashboard has a new layout. One page, **Home energy**, shows what is happening now: the live power flow at the top, a short sentence on what the house runs on and what tonight holds, and small chips for the battery, the price, today so far, the hot water and the EV charger. Everything else has its own page, opened from the buttons under **More**: Today, Tonight, Tomorrow, Bill & tariff, Hot water, EV charger and Settings. Each page starts with a sentence, keeps its figures small and folds the background detail away until you tap it. Settings is still for administrators only. See [Layout](docs/dashboard.md#layout).
- **Tomorrow** is a new page: tomorrow's solar forecast, the battery at sunrise and what the day should cost, from the new **Tomorrow Outlook** sensor. With apexcharts-card and a forecast that publishes a half-hourly forecast, such as Solcast, it also draws the solar through the day.
- **Bill & tariff** brings the bill period, the tariff and the bill audit together. The bill tables are smaller and say **You paid**, **Would have paid** and **Saved**. Each day of the last 14 sits beside what it would have cost with no solar and no battery.
- **Hot water** and **EV charger** each show the last 7 days of energy and of cost. The EV charger page shows what the charge in progress costs and a table of recent charges, from the new **EV Session Cost** sensor.
- Home energy shows this integration's own repairs to administrators, from the new **Active Repairs** sensor. It no longer shows Home Assistant's Repairs card, which listed every repair in Home Assistant.
- With card-mod installed, the tables are styled. From Home Assistant 2026.6 each chart series has its own colour: amber for solar, teal for the battery, purple for the grid and cost, blue for the house and orange for the hot water.
- The notification shown at first setup now leads with the stored dashboard: make a blank dashboard, then run `update_dashboard` with its URL path. Picking **GivEnergy** under **Community dashboards** is still there as the alternative.

**Fixes**
- Tonight's charge target no longer drops at midnight when no **Day after tomorrow forecast sensor** is set. Between midnight and 08:00 the plan read the tomorrow sensor as the day after and, when that forecast was above the battery's capacity, took points off the target (for 25.1 kWh on a 19 kWh battery, 16 points). The evening plan had no such figure, so the target fell at 00:00 with nothing changed in the weather, and the first number in the reason (the simulation's own) was not the one written. Now a day-after figure is used after midnight only when a day-after sensor is set, the same as in the evening, so the target holds across midnight. If you set the sensor, the reduction applies before and after midnight alike. The re-plan check also stops counting that reading as a moved forecast. See [Overnight charge target](docs/concepts.md#overnight-charge-target).
- **Estimated Overnight Charge Cost** now prices the target that is written. Before, the configured maximum, a manual charge target and a manual skip changed the target but left the cost of the plan's own target. A plan for 100% capped at 80% showed the cost of charging to 100%, a manual target showed the cost of the plan's target, and a skipped night still showed a cost. Now the cost is the energy from the SoC up to the written target at the cheapest rate, and zero on a skipped night, including a winter night the plan skips because the battery is nearly full. The same figure shows in the **Tonight's charge plan** sensor, its state and its card, and in the `CHARGE COST` line of the verbose cycle log.
- **Battery Overnight Outlook** and the explanation of **Battery Overnight Confidence** now quote the same SoC at sunrise as **Estimated SoC at Sunrise Without a Charge**. The sensor moves no faster than the battery can, but the words quoted the figure before that pacing, so around dusk they could read 15 to 20 points away from the sensor, and from the summary beside them, for half an hour or more. A shortfall still shows at once, because the Critical level and its shortfall in kWh do not wait for the sensor. See [Battery overnight](docs/concepts.md#battery-overnight).
- In daylight, **Estimated SoC at Sunrise Without a Charge** and the overnight outlook now count the evening. They counted only 00:00 to 08:00 while solar was generating, so a battery pause from 23:00 to 08:00 hid the whole night and the figure read the current SoC until dusk, then fell 13 to 17 points when solar stopped. Now the night starts when solar is expected to stop: the end of today's forecast shape when your forecast gives one (Solcast does), or 20:00. The window is also counted to the minute, so the figure no longer steps as each hour starts. The charge plan's skip check reads the same window, so in the afternoon it may now charge on a night it used to skip when the evening load would run the battery low. See [Battery overnight](docs/concepts.md#battery-overnight).

**Upgrading**
- A stored dashboard raises **The GivEnergy dashboard is out of date** after the upgrade. Press **Submit** to write the new layout. A strategy dashboard changes on the next page load. Saved links still work: Home energy keeps the path `power-flow`, and Today, Tonight (`plan`), Hot water (`immersion`), EV charger and Settings keep theirs. The Tariff page is now part of Bill & tariff (`bill`), so a link to `tariff` no longer opens a page.

## v0.19.8

The night estimates and the charge plan now take GivTCP's battery pause into account, and a pause that blocks tonight's charge raises a repair.

**Added**
- A repair, **The battery pause stops tonight's charge**. If GivTCP's pause mode is `PauseCharge` or `PauseBoth` and its window covers part of tonight's planned charge window, the inverter does not charge in that part. The window and target are written and read back as set, so the write looks fine and the battery does not fill. The repair names the pause and the charge window. It appears once the overlap has held for a few cycles, only while a charge is planned, never in dry run, and it clears by itself. The pause is never changed. See [The battery pause stops the charge](docs/troubleshooting.md#the-battery-pause-stops-the-charge).

**Fixes**
- The night estimates now take GivTCP's battery pause into account. If GivTCP pauses battery discharge for a window (a pause mode of `PauseDischarge` or `PauseBoth`), the grid serves the house in that window and the battery holds its charge. Before, **Estimated SoC at Sunrise** and the overnight status ran the battery down on the house load all night, so with a pause from 23:00 to 08:00 and the battery at 60% in the evening they could read near the minimum while the battery held about 60% until morning, and the charge plan asked for a full charge on that wrong basis. Now the figures leave the paused hours out, and the text says once that the battery is paused, for example `The battery is paused from 23:00 to 08:00.` The charge plan asks for less charge on such a night and can skip one the battery lasts only because of the pause. The pause is read from GivTCP's `battery_pause_mode`, `battery_pause_start_time_slot` and `battery_pause_end_time_slot` entities and is only read, never changed. An install with no pause, a pause that is off or only stops charging, or entities that are missing or unavailable sees no change in these figures. See [Battery pause](docs/concepts.md#battery-pause).

## v0.19.7

**Fixes**
- The bill audit's imported kWh no longer disagrees with its cost on the day the integration is updated. The per-rate-period kWh began counting at the update, part way through that day, so a day could show 0.00 kWh at a rate beside a cost. Each day now shows its total imported kWh in bold, the part of it split by rate period, and a "not split" line for the rest.

## v0.19.6

**Added**
- A bill audit. The Plan & bill tab now has a **Bill audit** section that lays the running bill period out day by day, like a supplier bill: the kWh imported in each rate period and what they cost, the kWh exported and the credit, and the kWh the house used. Under the days is the bill, with the standing charge, PSO levy, VAT and export credit, beside the same bill with no solar and no battery, and the difference. The total is the Bill sensors' total. At midnight each finished day is added to the bill period's list, and at the end of the period the list is archived with that period's snapshot and the next starts empty. The first day of a period stores the tariff in force, and a later day stores it only when it changed, so a mid-bill change is recorded on its day and an archived period keeps the rates it was billed at. New sensors: **Bill audit** and **Previous bill audit** (the `html` attribute holds the tables), and **Cost Without Solar or Battery** for today, this week and this month and **Bill Without Solar or Battery**, which show what the house's use would have cost from the grid with no solar and no battery. Days before this update have no row, and the audit shows them as one "not itemised" line. See [Bill audit](docs/concepts.md#bill-audit-and-the-cost-without-solar-or-battery).
- A new sensor, **Tariff in use**, holds the rates and charges in force today as a table, and the rate changes still to come, in its `html` attribute. It is built from your saved options each cycle. The Tariff view shows it with a markdown card, so a dashboard pasted from `get_dashboard_yaml` follows a tariff change with no rebuild. A dashboard built without the sensor keeps its own table. The state is one line of rates, such as `Day €0.3650 · Night €0.1800`. See [Sensors](docs/sensors.md).

## v0.19.5

**Added**
- The `get_dashboard_yaml` action is back as a fallback for a dashboard that keeps showing "Timeout waiting for strategy element". It returns the same dashboard the script builds, as YAML text. Paste it into a new dashboard's raw configuration editor and the copy needs no script, so it loads on any device. A new **Write file** option, off by default, also writes the text to `givenergy_dashboard.yaml` in the configuration folder, for a YAML-mode dashboard that you set up once and refresh by running the action. The copy does not follow your devices or your tariff, so run the action again after you change either. The Settings view is in the text only when a Home Assistant administrator runs the action. See [A fallback that needs no script](docs/dashboard.md#a-fallback-that-needs-no-script).

## v0.19.4

**Fixes**
- The dashboard script records when it ran, so a page that shows "Timeout waiting for strategy element" can say whether the script ran at all. In the browser console, `window.givenergyManagerStrategy` shows when the script ran and which names it defined or failed to define. When the script finds the timeout and builds the dashboard again, it also writes that record to the console. See [the dashboard shows an error](docs/troubleshooting.md#the-dashboard-is-missing-or-shows-an-error).
- A charge window that something else moved into the day rate is put back within a minute. Slot 1 is written for the cheap rate period, but a change from the Home Assistant app, GivTCP's schedule or the GivEnergy app can stretch it. A window ending at 00:10 with a start of 02:00 runs for 22 hours, so the battery charged at the day rate from the evening and the plan did not say so. Now, when the window on the inverter covers any minute that is not below the base rate, the integration writes the planned window back (the start and end only, not the target) and logs a `window repair` line in the write log. It leaves the window alone when a manual charge or skip override is on, when the integration has never written to the inverter, and after three repairs in a day. Dry run records `Would repair the charge window` and sends nothing. See [The charge window was put back](docs/troubleshooting.md#the-charge-window-was-put-back).

**Changed**
- Tonight's charge plan says when the charge runs. The sensor now reads `Target 95% · 02:00 to 04:00 · Add 32% · Cost €0.74`, and the plan report has a **Charge window** row. A night with the charge skipped is unchanged.

## v0.19.3

**Fixes**
- The dashboard script loads more reliably after a restart. It is checked with Home Assistant each time it loads, instead of being kept for 31 days, and its address changes at each Home Assistant start. After one restart a browser kept a wrong copy of the script, so the dashboard failed on every ordinary refresh and only a hard refresh (Ctrl+Shift+R) mended it. A copy that has not changed costs a small 304 reply from the server.
- The script's check for "Timeout waiting for strategy element" now covers the whole page. It stopped after 6,000 nodes and a real dashboard page has about 6,300, so it never found the error and never asked the dashboard to build again.
- Each of the script's two element names is defined on its own, so one failure cannot stop the other, and a failure is written to the browser console. The name Home Assistant 2026.5 and later looks for is defined first. See [the dashboard shows an error](docs/troubleshooting.md#the-dashboard-is-missing-or-shows-an-error).

## v0.19.2

**Fixes**
- The dashboard waits for the integration after a restart instead of showing "Unknown command". Right after Home Assistant starts, the dashboard's command is not registered yet, or the integration has not finished loading, and the dashboard showed an error that stayed until the page was refreshed. It now asks again every two seconds, for up to a minute, while Home Assistant shows its loading screen, and builds as soon as the integration is ready. Separately, Home Assistant gives the browser 5 seconds to find the dashboard's script and does not try again, so a page that got the script late showed "Timeout waiting for strategy element". The script now looks for that error when it loads, and for twelve seconds after, and if it finds it asks the dashboard to build again. A page that never got the script, because it was served before the integration was ready, still needs a hard refresh. See [the dashboard shows an error](docs/troubleshooting.md#the-dashboard-is-missing-or-shows-an-error).

## v0.19.1

**Fixes**
- The dashboard works in a browser that opens Home Assistant while it is still starting. The dashboard script was only added to the page once the integration had finished loading, which can take a minute after a restart. A page loaded before that carried no script, so the dashboard showed "Timeout waiting for strategy element ll-strategy-dashboard-givenergy-manager to be registered", the Community dashboards entry was missing, and choosing it did nothing, until a hard refresh. The script is now added when the integration is first set up, before any config entry.

## v0.19.0

GivTCP is now one communication layer behind a small interface, and 0.19 builds on it. The integration finds more GivTCP system types and says which are tested, retries a missed charge write, can re-plan inside the cheap window, follows the shape of a Solcast forecast, sets a GivEnergy EV charger, and tells you when something else sets the charge target or the system changes. It also notices a GivTCP that is running but cannot read the inverter. Only a single-phase hybrid has been tested on real hardware. The other system types, the GivEnergy charger and the re-plan switch have not.

Nothing is removed that you can set. One thing you may read is removed, and it is the first item below.

**Removed**
- The comparison with GivTCP's rates. The **Current Rate** sensor no longer has the attributes `givtcp_rates_differ` (whether a GivTCP rate was more than 2% from the one entered here) and `givtcp_rate_differences` (one line for each rate that differed). The integration always used only the rates entered here, and it no longer reads the rates GivTCP holds. A template or automation that used either attribute now reads nothing, so remove it. Nothing else changes: the rates entered here still win, dated rate changes work as before, and the reminder to confirm the tariff is current stays.

**Added**
- The GivEnergy EV charger is now found and set the way a Zappi is. GivTCP publishes it as a device called GivEVC. The integration reads its plug state, charging state, power, session energy and charging mode, and with a car plugged in and at least 1380 W of surplus solar it selects **Solar**, the mode that charges from surplus only. It never selects Grid or Hybrid, never uses Charge Control to start or stop a session, and never writes Plug and Go. A charger whose mode select offers no surplus-only option is left alone and the EV Protection Reason says so. The Zappi is unchanged. Dry run records `Would set ...` and sends nothing. **It has not been tested against a real GivEnergy charger.** The entity names come from GivTCP's datapoint reference and the state strings from its source. See [The GivEnergy charger is not found or does not change mode](docs/troubleshooting.md#the-givenergy-charger-is-not-found-or-does-not-change-mode).
- The integration now notices when the system changes, for example after a GivTCP upgrade. When the inverter's type, its number of battery modules or the device that would be managed differs from what it last saw, a repair **The system looks different** names the change, and nothing is switched silently. The entities it uses are also remembered by their registry id, so an entity that GivTCP renamed or reset to its default id is found again with no repair, and one that cannot be found raises **GivTCP entities not found** with its name after five minutes. See [Upgrading GivTCP](docs/troubleshooting.md#upgrading-givtcp).
- A new diagnostic sensor, **Charge Target Conflict**, and a dashboard banner. When the charge target changes at least twice in three days without a write from this integration and without a Home Assistant user making the change, the sensor reads `suspected` and the Power Flow tab shows "Something else is setting your charge target". Common causes are GivTCP's SmartTarget, Predbat and the GivEnergy app, and the integration cannot tell them apart, so the banner names none. It clears after three days without a change. The sensor's attributes are `changes`, `last_seen` and `target_entity`. Nothing is written or undone, and no repair is raised. Leave GivTCP's SmartTarget off. See [Something else is setting the charge target](docs/troubleshooting.md#something-else-is-setting-the-charge-target).
- The charge target can now be worked out again while the cheap window is open. A new switch, **Re-plan overnight charge** (a control on the device page and on the dashboard's Settings view), is off by default, because it is not confirmed that GivTCP applies a changed target to a charge that is already running. With it on, a check runs once late in the window, when the forecast moved by 15% and 1 kWh, and when an EV charger is plugged in or unplugged. It writes only when the new target is at least 5 points from the last one, at most three times a night, never outside the window and never with a manual override on. **Overnight Charge Reason** then starts with `Re-planned at 03:00: the forecast fell by 20%.`, and the write log shows a `replan` line. Dry run records `Would re-plan` and sends nothing. See [Re-planning](docs/concepts.md#re-planning).
- A repair, **GivTCP's Real Time Control is off**, appears when GivTCP's **Real Time Control** switch has read off for three cycles in a row. While it is off, GivTCP accepts a change from Home Assistant and does not send it to the inverter, so the charge window and target never change. An upgrade of GivTCP can reset it. Nothing is stopped or changed, a missing or unavailable switch raises nothing, and the repair clears when the switch reads on. See [Real Time Control is off](docs/troubleshooting.md#real-time-control-is-off).
- A repair, **This GivTCP release resets entity ids**, appears when GivTCP's version sensor reads 3.6 or 3.6.1. Those releases delete and recreate an entity when its discovery settings change, so it gets the default entity id again and loses its name and area. 3.6.2 fixed it, and releases before 3.6 do not do it. Nothing is stopped or changed, and an unreadable version raises nothing. It clears when GivTCP is updated. See [Upgrading GivTCP](docs/troubleshooting.md#upgrading-givtcp).

**Changed**
- **Configure** is a menu instead of a checklist. Each line shows what is set now. Open a page, change it, and it brings you back to the menu. **Save changes** appears once something would change, lists the changes and says whether saving reloads the integration. There is no step count. Tariff has its own menu: Rates, Time-of-day rates, Bill details, Schedule a rate change and **The tariff is still current**, which replace the four tick boxes on the Tariff screen.
- Prices, costs and sizes are typed in a box instead of a slider: the rates, the standing charge, the levy, the battery cost, capacity and throughput budget, the inverter output, the element power and the car efficiency. Percentages and the bill start day keep their sliders.
- The dashboard has three tabs instead of four, and works on a tablet and a laptop as well as a phone. **Now** (the Power Flow tab, at the same address) puts the live power flow two columns wide beside the Now tiles. **Today** starts with a chart of where each hour's energy came from, and holds the cost and forecast detail that had sub-views of their own. **Plan & bill** joins the Battery and Bill tabs in six sections: tonight's charge, why, the battery, the bill, the cost per day and health. A setting that changes tonight's charge shows there only while it is on. The tariff table is behind a Tariff button. Only the Immersion, EV charger, Tariff and Settings sub-views remain.
- On Settings, numbers are set with − and + buttons instead of a slider, and the sections are Dry run with Tonight's charge (and a list of the last day's changes to any setting), Hot water, and Fine-tuning, which now also holds the divert minimums and the restart drop. Each holds less text. Several names say what the setting does: Fixed target and Charge to (were Override on and Target override), Use spare solar (Auto divert), Heat now (Managed), Scheduled heat, Heat to, Never below and Restart drop (Target temp, Minimum temp and Restart gap). The entities and their ids are unchanged.
- Administrators see Home Assistant's repairs on the Now tab while there are any.
- The overnight charge target is never planned below 25%. On a very sunny day the plan used to stop at the minimum SoC plus 5 points, 15% with the default minimum, so a morning with less sun than forecast started with an almost empty battery. PALM holds the same 25% floor in summer. The reason then ends `Raised to the 25% floor.` A target already above 25%, a skipped charge and the shoulder months (which plan from at least 70%) are unchanged. See [Overnight charge target](docs/concepts.md#overnight-charge-target).
- **Configure** has a new page, **Charge planning**, and the Solar forecast page is now its second screen, because the forecast is part of what the overnight plan is worked out from. The battery minimum charge, the overnight charge cap, the winter and shoulder months and **Plan winter charges from the forecast** moved there from **Battery and charging**, which is now called **Battery** and keeps the capacity, the inverter output, the battery cost and the throughput budget. Nothing is lost: every setting keeps its name and value. The dashboard's Settings view also explains what each tuning control does, including the new **Re-plan charge** switch. See [Configuration](docs/configuration.md#charge-planning).
- The winter and shoulder months are now settings, under **Configure → Charge planning**: **Winter months**, **Shoulder months** and **Plan winter charges from the forecast**. They used to be fixed to northern hemisphere seasons. They start from Home Assistant's latitude (December to February and March, April, October and November in the north, six months later in the south) and nothing is saved until you edit them, so an install in the north plans exactly as before. A month cannot be in both lists, and an empty list turns that rule off. The new tick, off by default, makes a winter month plan from the forecast with the 70% shoulder minimum instead of charging to 100%. The settings apply at once, with no reload. See [Configuration](docs/configuration.md#battery-and-charging).
- A charge write that fails is now tried again. The write at the start of the cheap window used to be made once, so a night was lost when GivTCP was down at that minute or the inverter did not take a setting. Now, if the write fails, it is tried again 2, 5, 10 and 20 minutes later, and a retry is skipped when less than 15 minutes of the window would remain. A write counts as failed when GivTCP is not publishing, or when a setting was sent and the inverter still shows the old value after the three read-backs (before, that case was only a warning and the repair, and the night was not retried). Each retry writes the plan as it stands, so a charge target override you set meanwhile is used. If Home Assistant restarts inside the window and no write was logged since the start of it, the integration writes once as it starts. The **GivTCP Register Write Count** sensor's `recent_writes` shows each failed attempt with the reason `retry`, and a last line starting `gave up` if every attempt failed. Nothing is stored for this, there is no new sensor, and dry run sends nothing. See [The charge write failed and was retried](docs/troubleshooting.md#the-charge-write-failed-and-was-retried).
- The setup screen now finds more than a single-phase hybrid. It finds each GivTCP inverter-like device by the entities it publishes, not by a `givtcp_` prefix, so a prefix you changed in GivTCP works, and it tells a hybrid, an AC-coupled inverter, an All-In-One, a three-phase inverter, a Gateway and an EMS apart. It manages one inverter and says why: a Gateway over parallel All-In-Ones is managed instead of the units behind it, a lone All-In-One beside a Gateway is managed directly, and with two or more other inverters it asks you to choose, and never adds them together. The status, data age, charge rate, daily counters and rates are now read from the prefix of your inverter's own entities. Only a single-phase hybrid has been tested on real hardware. The other types are tested against entity lists built from GivTCP's datapoint reference, and the screen says so. See [Which serial do I use?](docs/quick-start.md#which-serial-do-i-use).
- The overnight charge plan now follows the shape of your solar forecast when its sensor gives one. It used to spread the forecast total over the day with a bell curve centred on 13:00. With Solcast the sensors carry half-hourly figures, so an east or west facing array, or a day that clouds over, now changes how much the battery needs before the sun arrives: a west facing day needs more charge, an east facing day less. Forecast.Solar's sensors carry totals only, so they keep the bell curve, as does a plan from the seasonal estimate. The charge reason ends `Solar follows your forecast's shape.` when a shape was used, and the **Solar forecast today (charge plan)** sensor has a new attribute, `solar_profile_source`. Nothing changes for an install without Solcast's half-hourly detail. See [Overnight charge target](docs/concepts.md#overnight-charge-target).
- The setup tariff screen can start from the rates GivTCP holds. When you have set a day, night or export rate on GivTCP's configuration page, the base rate starts at the day rate, the export rate at the export rate, and the first time-of-day row at the night rate, with the line "Taken from GivTCP. Check them against your bill." A rate that is zero, unreadable or still the value GivTCP ships with (0.395 day, 0.155 night, 0.04 export) is not offered, and nothing else is filled in, including the time windows. Nothing is saved before the confirm screen. This is for setup only: the Configure tariff page never reads GivTCP's rates. See [Configuration](docs/configuration.md#screen-tariff).

**Fixes**
- Setup could show an error key in place of a message on the hot water page, for a ready-by time that is not HH:MM or an alternative heating name that is empty or too long. The messages now show.
- The repair message for a dry run now says to turn off the Dry run switch, not to look in the integration options.
- A GivTCP daily energy counter that steps by more than the system could deliver is no longer booked as energy. An upgrade of GivTCP can change what a counter holds (3.6 changed the units of a Gateway's totals, so a counter can step by about a thousand times), and the week, month and year used to take the step as charge, and today's totals took the new value. Now each reading is checked against the one before: a rise above the inverter's maximum output times the elapsed time (with a margin of four) is not booked. The log has one warning, which says `a probable unit change` for a step of about a thousand times. The counter is then left out of today's totals until it falls at the next daily reset. A spike that falls back to where it was is trusted again at once. Nothing else changes for a system whose counters behave. See [Energy totals jumped after a GivTCP upgrade](docs/troubleshooting.md#energy-totals-jumped-after-a-givtcp-upgrade).
- GivTCP 3.6 and later keep publishing the last good data when a read of the inverter fails, so the entities stay available and look normal while they are old. The integration now reads GivTCP's `status` and `Data_Age` sensors. When the status is `paused`, or the data is more than 10 minutes old (or `-1`, nothing read yet), it stops planning and stops writing to the inverter, its entities show unavailable, the log has one warning starting `GivTCP is not getting data from the inverter`, and the repair **GivTCP is not getting data from the inverter** appears. It clears by itself when GivTCP reads the inverter again. Earlier GivTCP releases do not publish `Data_Age`, so only the frozen check applies there. See [GivTCP is not getting data from the inverter](docs/troubleshooting.md#givtcp-is-not-getting-data-from-the-inverter). No entity changes.
- The warning "GivTCP has stopped publishing data" no longer appears when Home Assistant starts. GivTCP's entities read unavailable for the first seconds, and the warning was logged on the first cycle. It now waits for three silent cycles in a row, about a minute and a half. Nothing else changes: the integration is still unavailable during those cycles.
- **Immersion Cost Today** now has the monetary device class, as the other cost sensors do. It was the only one in the Cost per day chart without it, which could stop the Immersion bar drawing. The value is unchanged.
- On a skipped night the Plan tab labels the target **Hold at** and not **Target**. A skipped night still has a number, the seasonal minimum plus a 10-point buffer (80% in a shoulder month), and beside "Skip charge" it read as a charge goal. The Recommended Overnight Charge Target sensor has a new attribute, `plan`, which is `charge` or `skip`. See [Dashboard](docs/dashboard.md).

**Upgrading**
- The dashboard needs nothing from you: it is built each time it opens. A copy you made with Take control keeps the old layout until you make a new copy.

## v0.18.2

The dashboard loads more reliably, shows the combined immersion chart again when apexcharts-card is installed, and names the alternative heating by your label.

**Fixes**
- The Immersion view shows the heater shaded behind the water temperature in one chart again, when apexcharts-card is installed. Without it, the chart is the built-in history graph from v0.18.0. apexcharts-card is optional and only the immersion chart uses it.
- The Cheapest source card on the Immersion view shows the name you gave the alternative (Oil, Gas, Heat pump) where it showed the word `alternative`. The sensor's state is still `alternative` so automations are unaffected.
- The dashboard's JavaScript file is now cached by the browser. Home Assistant waits only 5 seconds for a dashboard to register, and on a busy Home Assistant (just after a restart, or with many custom cards) the file could arrive too late and the dashboard showed "Timeout waiting for strategy element ll-strategy-dashboard-givenergy-manager to be registered". A repeat visit now reads the file from the browser cache. An update still loads the new file, because the address carries the version. If you see the message anyway, reload the page once.

## v0.18.1

The integration now notices a GivTCP that has crashed or stopped taking writes, and two dashboard layout fixes.

**Fixes**
- The immersion chart on the Immersion view is taller, so the axis labels of the temperature chart and the heater power chart no longer run into each other.
- On the Power Flow view, Devices is its own section instead of sitting under Energy today. On a tablet, where the view has two columns, the two columns now come out even and the empty space under the power flow card is gone. On a laptop and a phone nothing moves.
- A charge setting the inverter does not take now raises a repair. When the integration writes the charge window or target and every read-back still shows the old value, as happens when GivTCP's **Real Time Control** setting is off, the repair **The inverter did not take a charge setting** lists each setting and its entity. Before, only a log warning said so, and the inverter charged on its old slot. The repair clears when a later write is read back, when the setting is later seen at the value, and when the integration unloads. It is never raised in dry run. Check **Real Time Control** in GivTCP, then see [Writes to the inverter are not confirmed](docs/troubleshooting.md#writes-to-the-inverter-are-not-confirmed). No entity changes.
- A frozen GivTCP is now noticed. When the GivTCP add-on crashes, its entities keep their last values and do not turn unavailable, so the integration used to carry on planning from readings that no longer moved. Now, when none of the solar, battery state of charge, battery power, grid power and load entities has been reported for 10 minutes, the integration treats GivTCP as silent. Its entities show unavailable, it plans and writes nothing, the log has one warning starting `GivTCP data is frozen, not unavailable`, and the repair **GivTCP has stopped updating** appears. The charge target and window at the start of the cheap rate window are not written while it lasts. It clears by itself when GivTCP reports again, and the held charge plan is kept. A steady reading, such as a battery at 100%, does not count as frozen. Dry run behaves the same. Check that GivTCP is running, then see [GivTCP data is frozen](docs/troubleshooting.md#givtcp-data-is-frozen). No entity changes.

**Docs**
- Troubleshooting has a new entry, **Writes to the inverter are not confirmed**. If the log says a charge
  setting was written but could not be confirmed, the inverter is still on its old charge window or
  target. The entry lists what to check in GivTCP: that **Real Time Control** is on (an upgrade of GivTCP
  can reset it), that GivTCP is running and publishing, and that its day rate, night rate and tariff type
  are filled in. The quick start and the requirements list now mention Real Time Control.

## v0.18.0

Setup and Configure become short wizards, seven settings become controls, alternative water heating replaces the oil price, the dashboard builds itself, and the saving and sunrise figures count the battery.

**Setup and settings**
- Seven settings are now entities you can change at any time, and they take effect on the next
  30-second cycle with no reload: **Dry run** and **Verbose logging** (switches), and **Immersion
  divert minimum SoC**, **Immersion divert minimum surplus**, **Cheap rate floor SoC**,
  **Skip-charge SoC threshold** and **Forecast conservatism** (numbers). They are in the
  Configuration section of the device page and on the dashboard's Settings view. Each one shows the
  value in force. The two immersion divert numbers could only be set at setup before, and now exist
  while an immersion switch is set. See [Controls](docs/configuration.md#controls).
- A file named `.givenergy_test_instance` in the Home Assistant configuration folder makes the
  whole integration read dry run, for a copy of your configuration that must never write to your
  inverter, immersion or EV charger. The Dry run switch reads on and cannot be turned off, the
  Dry Run Mode Active sensor says so in its `test_instance` attribute, and the dashboard banner says
  it is a test instance. The file is read at start-up. Delete it and restart to go live. See
  [Dry run](docs/configuration.md#dry-run).
- **A shorter setup.** The first screen lists what was found and will be used (the inverter, an EV
  charger, a Solcast or Forecast.Solar sensor) and asks what to set up now. Only the pages you tick
  follow, always in the same order, then a confirm screen. A flat-rate home with nothing else is three
  screens, day and night rates four, and setting the tariff later two. The tariff screen asks how many
  time-of-day rates you have, and the next screen has exactly that many rows. Nothing is saved until
  the confirm screen, and a new install still starts in dry run. See
  [Configuration](docs/configuration.md#setup).
- **Configure is a wizard.** It opens with "What would you like to change?", a list of pages with
  what is set now. You tick the pages you want, only those are shown, and the last screen lists each
  change before and after and says whether it applies now or reloads the integration. It is skipped
  when you change one page and nothing needs a reload. Changing the number of time-of-day rates adds
  or removes rows on one screen, where Configure used to have five fixed rate sections. A warning, such
  as ready-by times with no temperature sensor, shows once and never stops you saving. See
  [Configuration](docs/configuration.md#configure).
- **Reconfigure is now the inverter connection.** It shows the GivTCP entities in use next to what
  discovery finds, and lets you use the found ones or choose them by hand. It refuses entities of a
  different inverter and reloads once. Before, the only way to point the integration at other entities
  was to remove it and add it again. See [Reconfigure](docs/configuration.md#reconfigure).
- **The tariff is edited in Configure only.** Reconfigure used to be the tariff form. Use Configure,
  tick **Tariff**. A dated rate change is its own tick box, **Schedule a rate change**, with a start
  date and a switch to cancel the ones already scheduled. **Confirm the tariff is current** records
  today as the day you checked the rates.
- The setup tariff screen no longer starts from placeholder prices. The base rate and the export rate
  are empty and have to be entered, and the standing charge, levy, VAT and discount start at 0. The
  time-of-day rates start with none, where setup used to offer a Night and a Nightboost rate. An
  install that already exists keeps what it has.
- The forecast provider field and the EV charger chooser are gone. The provider was stored and never
  read, and the charger is found automatically either way. An install that holds a provider keeps the
  stored value, untouched. Setup also no longer asks for the immersion target and minimum
  temperatures, the battery limits or the car efficiency. The defaults apply, the immersion
  temperatures are numbers on the device page, and the rest are one tick away in Configure.
- Dry run, verbose logging, the cheap rate floor, the skip-charge threshold and forecast
  conservatism are no longer on the Configure page, and the setup wizard no longer asks for them,
  the immersion divert thresholds or the other tuning values. Use the controls above. Saving the
  Configure page never changes a control, even when you moved one while the page was open.
- A new install starts with dry run on. The last setup page says so. Turn the Dry run switch off
  when the decisions look right. An install that already exists keeps the dry run setting it had.
- Every switch and number now takes its name and its icon from the translation files, as the
  sensors do. The names and entity IDs are unchanged. The Auto Immersion Divert, Immersion Heater
  (Managed), Force Skip Overnight Charge, Enable Charge Target Override and the three immersion
  temperature numbers show the icons listed in `icons.json`.
- Saving Configure no longer reloads the integration for most changes. A tariff edit, a
  threshold, dry run, verbose logging, the forecast and carbon sensors (except the main forecast
  sensor), element power, ready-by times and the car efficiency now apply straight away, and
  entities stay available. The integration still reloads when you change the immersion switch or
  water temperature sensor, the main forecast sensor, the currency, the inverter entities, or when
  alternative water heating appears or goes (turned on with a cost set, turned off, or its last cost
  cleared).
- Changing a rate period on the options page now moves the time the charge target is written to
  the inverter, without a reload. Before, the new time only took effect after the reload the save
  caused.
- Some attributes that change often are no longer written to the history database: the ready-by
  plan on the water temperature sensor, the night survival numbers, the self-sufficiency
  breakdown, the register writes, the GivTCP rate differences and the alternative heating costs,
  times and schedule. They stay on the entity, so dashboards and automations read them as before.
  Home Assistant stops storing a new set of attributes each time one of them moves.

**Water heating**
- **Alternative water heating** replaces the oil price. Under Configure, tick **Hot water** and open
  **Another way to heat the water**, turn on **I have another way to heat the water**, give it a name (Oil, Gas, Heat pump, up to 20
  characters), choose what the cost is (the price of a litre of oil, or the cost of one kWh of heat
  delivered to the water) and enter it. A cost sensor can override the cost. The advice, the start
  time, the keep-warm run and the recurring schedule then use your name, for example `Gas is cheaper
  than electricity until 23:00`. The integration still only advises: it never switches the other
  system. Changing the name, the unit or a cost applies on the next cycle with no reload.
- **Oil price settings convert on their own.** On the first start after the update, an install with
  an oil price or an oil price sensor gets Alternative water heating switched on with the name Oil,
  the price of a litre as the unit, and the same price or sensor. The two old options are removed.
  Your advice reads as it did. Nothing needs doing in the options.
- **Attributes of Water Heating Cheapest Source are renamed.** The state `oil` is now `alternative`.
  `oil_start_by`, `oil_run_minutes`, `oil_for_ready_time`, `oil_schedule`, `oil_schedule_saving`,
  `oil_schedule_days`, `oil_schedule_suggestion`, `oil_cost_per_kwh`, `oil_saving_per_kwh` and
  `oil_keep_warm` begin `alt_` instead, and `best_hours_for_oil` is `best_hours_for_alt`. There is a
  new `alt_label` attribute with your name for the alternative. The entity ID and the unique ID do
  not change. The old names are not kept.
- Clearing the alternative heating cost in Configure now saves an empty value instead of removing the
  saved key, so it also overrides a cost entered at setup.

**Battery and savings**
- New sensor Estimated SoC at Sunrise With the Planned Charge (`estimated_soc_at_sunrise_with_charge`).
  It projects the battery to the next 08:00 with tonight's planned charge in it: the battery runs down
  to the start of the charge window, the window adds charge up to the target at the charge rate the
  plan uses, and the battery runs down again to sunrise, never below the minimum SoC. The window is
  sized for the SoC the battery will have when it opens. A skipped night, no timed charge window, or a
  window that is over gives the same figure as the one without a charge. It reads the learned
  per-slot load profile the charge plan uses, and the flat daily average until there is a usable
  profile. The figure without a charge keeps the flat average, and `basis` says which load was used. Its attributes are
  `soc_at_charge_start`, `charge_added_pct`, `charge_window` and `basis`. Nothing reads it, so the
  charge plan and the night survival sensors are unchanged. It is enabled by default.
- Estimated SoC at Sunrise is now Estimated SoC at Sunrise Without a Charge, and its description says
  it ignores tonight's planned charge and holds at the minimum SoC when the battery would run flat.
  The key, the unique ID and the value are unchanged, so history, statistics and automations carry on.
  An install made before this change keeps its entity ID. A new install gets a different entity ID
  for this sensor, `sensor.givenergy_inverter_manager_estimated_soc_at_sunrise_without_a_charge`,
  because Home Assistant builds it from the name. Use the entity ID shown on your install in
  automations and cards.
- The Battery view shows Sunrise (no charge) and Sunrise (with charge) in Tonight's charge plan, where
  it showed one At sunrise tile. The Battery overnight section of the Battery detail view shows the
  same two tiles under the outlook.
- The Battery overnight text says what tonight's planned charge adds. Battery Overnight Confidence
  judges the night without a charge, so with a charge planned it could read `May run low` in the
  evening while the battery ended the night near the target. While a planned charge counts, the
  `summary` attribute (the Now tile) gives both figures, for example
  `Lasts the night · 36% at sunrise without a charge, about 89% with tonight's charge`. A Warning or
  May run low says whether the charge covers it, for example
  `May run low without a charge · tonight's charge covers it, about 67% at sunrise`, or
  `May run low, even with tonight's charge · about 13% at sunrise`. The `explanation` attribute
  (the Battery detail view) says the same in a sentence. A charge counts when a timed window adds
  charge before 08:00. On a skipped night, with no timed window, or once the window is over, the text
  gives the one figure as before. The level, the outlook phrase and every decision are unchanged, and
  there are no new entities or attributes.
- The Warning sentence the Battery detail view falls back to, when Battery Overnight Confidence has no
  `explanation`, now says the figure is without a charge and gives the figure with the planned
  charge when one adds something.
- **Saving values change on every install.** Saving vs Grid Today and Net Saving Today now add the
  value of the change in the energy the battery holds since midnight. Energy bought to fill the
  battery was counted as cost on the day it was bought, while the battery had not yet given it
  back, so the saving read negative in the morning and recovered through the day. The change is
  (SoC now minus SoC at the start of the day) times the battery capacity, valued at the average
  cost of the grid energy that went into the battery today, or at the cheapest rate in the tariff
  when none did. A fall in SoC is valued the same way, so a day that drains the battery is charged
  for the energy it used. A day with no change in SoC reads as before. See
  [Concepts](docs/concepts.md#saving-and-the-energy-in-the-battery).
- Both sensors have two new attributes, `stored_energy_value` and `stored_energy_change_kwh`, so
  the figure can be checked by hand.
- Today's start of day SoC and the cost of the grid energy stored are saved with today's totals.
  Existing stored data loads unchanged. On the day you update, the start of the day SoC is the
  first reading after the update, so that day's stored energy value starts at 0.
- The forecast accuracy correction can now fall to 0.4, down from 0.6, so it follows a run of cloudy
  days where the forecast over-reads by more than 40%. The upper limit stays 1.2, and the correction
  still needs 5 usable days out of the last 14. The factor is still the median ratio of those days, so
  one odd day does not swing it.
- The charge reason says when the factor sits on a limit, for example
  `x0.40 recent accuracy (at the lower limit)`.
- A battery capacity of 0 no longer stops the charge plan with an error. The plan skips and says the
  capacity is not set.

**Dashboard**
- **The dashboard builds itself and is added from Community dashboards.** Go to **Settings →
  Dashboards → Add dashboard** and pick **GivEnergy** under **Community dashboards**. It is built
  from your entities each time it opens, so a new tariff, a new device or an enabled sensor shows
  after a reload of the page. Nothing is written to a file. On the first start after this update
  a notification says the same, once. If you already have a dashboard that uses the strategy, the
  notification is not sent. Home Assistant does not let an integration add a dashboard for you,
  so you add it yourself. You can rename it, hide it or delete it, and the integration never adds
  it again. See [Dashboard](docs/dashboard.md).
- **Removed: the Refresh Dashboard button, the `get_dashboard_yaml` action and the generated
  file.** The button entity (`button.givenergy_inverter_manager_refresh_dashboard`) is deleted from
  the entity registry on the first start. The action no longer exists, so an automation or script
  that calls it fails. The integration no longer writes `givenergy_dashboard.yaml` or the empty
  placeholder it created at setup. A copy already in your configuration folder is left where it is.
  Delete it, and the dashboard you made from it, once the new dashboard is in place.
- **Settings is built for administrators only, by the server.** Home Assistant tells the
  integration who is asking, and a person who is not an administrator is sent a dashboard with no
  Settings view and no Settings button, whatever the browser does. The view still lists the
  administrators who may see it, so a copy of the dashboard kept with Take control hides it too.
- **No custom card is needed.** The immersion chart is a Home Assistant history graph with the
  heater's power as a line, and a Heater power tile shows the power now. It no longer shades the
  times the heater was on. The Last 7 days chart on Solar and forecast plots what was generated
  each day and no longer plots the forecast, which the tiles above it show. apexcharts-card is not
  used any more, and you can uninstall it unless another dashboard of yours uses it.
- **power-flow-card-plus is used only when it is installed.** The dashboard uses it when its URL is
  in **Settings → Dashboards → Resources**. When the resource list cannot be read, it now uses the
  built-in entities card, where it used to assume the custom card was there.
- **A setup checklist.** A new diagnostic sensor, Setup Progress (`sensor.givenergy_inverter_manager_setup_progress`),
  reads `complete` or `incomplete`. The Power Flow tab shows a Finish setting up card while it is
  incomplete. It lists what is left: inverter found, tariff set, cheap rate window set, solar
  forecast added and dry run turned off, and in smaller text the optional hot water and EV charger
  if you have not set them up. The card has no dismiss button and goes when the required steps are
  done. A flat rate tariff has no cheap rate window, and an install with no solar forecast has none
  to add, so the card stays for them. On a test instance, turning dry run off is not a step.
- The dry run banner on the Power Flow tab now also shows tonight's charge plan, beside the last
  skipped action.
- The dashboard's Settings view has a Dry run switch, a Tuning section and the two immersion
  divert sliders. The dry run banner says how to go live: turn off the Dry run switch in Settings.

**Build and testing**
- A tag such as `v0.18.0b1` now publishes a GitHub pre-release. HACS offers it when you turn on
  **Show beta versions**. `scripts/set_version.py` sets the version in the six files that state it.
- Home Assistant 2026.5.0 is now the minimum, up from 2026.2.0. Home Assistant 2026.5 itself needs
  Python 3.14.2 or newer. HACS offers this version only to installs on 2026.5.0 or later.

**Fixes**
- The battery warning example in Automation examples used `below: 10` on the SoC at sunrise, which
  could not fire, because the figure never reads below the minimum SoC (10% by default). It now reads
  Estimated SoC at Sunrise With the Planned Charge, with `below: 30` to set to your own comfort
  level, and offers Battery Overnight Confidence as a second trigger. If you copied the old example,
  change its threshold.

**Upgrading**
- Add the dashboard from **Settings → Dashboards → Add dashboard → Community dashboards → GivEnergy**, then delete the old dashboard and `givenergy_dashboard.yaml`, and remove any automation that calls `get_dashboard_yaml`. Reload the browser tab first if GivEnergy is not listed. It has the two Sunrise tiles and the new Settings controls with no file to generate.
- The wizards and the controls need nothing from you. Your saved settings are untouched, each control shows the value your install already had, and no stored data moves. Check that the Dry run switch shows what you expect.
- If you used Reconfigure to edit the tariff, use Configure and tick **Tariff** instead. Reconfigure now points the integration at other GivTCP entities.
- If an automation, template or card reads the Water Heating Cheapest Source state `oil` or one of the `oil_` attributes, change it to the names in the Water heating group. The dashboard reads the new names.
- Charge targets can rise on cloudy weeks, because the plan now trusts the forecast less. Nothing needs changing in the options. Saving values change on every install, as described under Battery and savings.
- Home Assistant 2026.5.0 or later, on Python 3.14.2 or later, is required. HACS offers this version only to installs that meet it.

## v0.17.2

Fixes text sensors that went unknown when their text was longer than Home Assistant allows.
No stored data change. Generate the dashboard file again to get the dashboard cards that read the full text.

**Fixes**
- Overnight Charge Reason no longer reads unknown when the reason is longer than Home Assistant's
  255 character state limit. A reason with the forecast accuracy, a cautious forecast, a skip note,
  the load profile and the configured maximum can reach 270 characters, and Home Assistant logged
  an error every 30 seconds and showed unknown for hours. Every sensor with a text state now cuts
  a longer text at the end of a sentence or clause and ends it with `…`. While it is cut, the
  sensor carries the whole text in a `full_text` attribute, which is kept out of the recorder.
- The charge plan report uses the whole reason. The dashboard cards that print these sentences
  (the Battery overnight card, the immersion and EV reasons, the dry run banner) read `full_text`
  when it is there and fall back to the state. Regenerate the dashboard to pick this up.

## v0.17.1

Small dashboard clarity fixes found by previewing v0.17.0 in a real install.

**Changes**
- The Solar and forecast view has a line under its tiles that says what Plan forecast is: the forecast
  the charge plan uses, blended toward the low estimate and corrected by past accuracy. It shows
  with the Plan forecast tile.
- The Power Flow grid node names the unit of the live grid cost rate, your currency symbol per hour
  (`€/h`), where it showed a bare number. The sensor and its unit are unchanged.
- The Battery view's Target tonight tile is now Target if charging, so it does not seem to disagree
  with a Skip charge plan. The Recommended Overnight Charge Target sensor is unchanged.
- The oil advice sentence shows once on the Immersion view. While Immersion Scheduled Heating is on, it
  is in the Ready by section and the Cheapest way to heat the water section leaves it out. While
  scheduled heating is off, or cannot exist, the Cheapest section shows it. Generate the dashboard
  again, or use the strategy dashboard, to get the change.
- The two bars in the Solar section of the Today tab say what they measure: Solar share is now Home
  use from solar (the share of what the house used that solar supplied) and Self-consumption is now
  Solar kept at home (the share of today's solar that was not exported). The entities keep their names.

**Upgrading**
- Generate the dashboard file again, or use the strategy dashboard, to get the new labels.

## v0.17.0

A clearer dashboard: plain labels, two-decimal money, a Battery overnight tile, fuller Bill, Solar,
Tariff, EV charger and Settings views, and a line that says when the immersion plans to heat.
The oil advice no longer suggests a start when the water needs no heating.

**Features**
- The Immersion Water Temperature sensor has a `planned_heating` attribute: a sentence that says
  what scheduled heating plans for the next ready time and the cheapest window, for example
  `Heating planned for the 19:00 ready time: 17:10 to 18:30 at the Day rate.` or `No heating
  planned for the 19:00 ready time (water 54.4°C, ready). Next possible heating: 02:00 to 04:00
  slot, only if the water is below 51°C by then.` It is there while Immersion Scheduled Heating is
  on and the water temperature is read. The Ready by section of the Immersion view shows it.
  What the immersion does is unchanged.
- The Bill tab has a Cost per day chart: the import cost and the export credit of each of the last
  31 days, which holds a whole bill period.
- The Solar and forecast view has a Last 7 days chart that sets the provider forecast beside the
  solar generated for each day. It needs apexcharts-card, which now also makes the generated file
  ask for that card when a forecast sensor is set. Without it the chart plots what was generated.
  The Generation per hour chart on the same view is taller, to match.
- The Tariff view lists the rate changes you have scheduled (the `tariff_changes` option) under
  the tariff in use: the start date, the new base rate, the timed rates and the export rate. It
  also shows the date the tariff was last reviewed. Nothing shows while no change is scheduled.
  The list is read when the file is generated, so generate it again, or use the strategy
  dashboard, after you schedule a change or one starts.
- EV charger view: new Today section (energy and cost) and a Charge power, last 24 hours graph,
  both shown only while a charger exists.
- Settings and the Immersion view explain Managed and Restart gap in a line each, for the devices the
  install has.
- Generate the dashboard file again, or use the strategy dashboard, to get the new charts and cards.

**Changes**
- The Battery view's Target tonight tile is now Target if charging, so it does not seem to disagree
  with a Skip charge plan. The Recommended Overnight Charge Target sensor is unchanged.
- Night survival is now worded as the battery lasting the night. The Power Flow tile Night survival
  is Battery overnight, a full-width tile that reads `Lasts the night · 36% at sunrise`, `Only just
  lasts the night · 12% at sunrise` or `May run low`. The Battery detail heading and card use the
  same words. Battery Night Survival Status is now Battery Overnight Outlook and Night Survival
  Confidence is now Battery Overnight Confidence. Their keys, unique IDs and states (Safe, Warning,
  Critical) are unchanged, and an install made before this release keeps its entity IDs. The
  confidence sensor gains the attributes `outlook` and `summary`, and its `explanation` no longer
  starts with the level word.
- Tonight's charge plan is enabled by default, so the Battery view has its sentence. An install
  that had it disabled by the integration gets it enabled once on the first start after the
  upgrade, as in v0.12.0. One you disabled yourself stays disabled. Its large `html` attribute is
  not recorded.
- The Today tab no longer shows Self-sufficiency twice. The card on where today's energy came
  from states it with what it means, so its bar is gone from the Solar section. The Power Flow tile
  stays. The bar returns if that card cannot be built.
- Cost breakdown: the chart is headed Cost per day, last 14 days, and its series are named as the
  tiles above it are (Rest of house, EV charging, Immersion, Export earnings). Grid import is no
  longer plotted, as it is the sum of the first three. Its tile carries the total.
- Battery detail: the inverter temperature and status move to their own Inverter section, out of
  Battery health. The overnight card no longer repeats its heading before the outlook.
- Settings: the immersion divert reason sits at the end of the section under a Heater decision now
  label, not between the switches.
- The overnight charge reason says `cautious forecast, 35% of the way from the typical to the low
  estimate` where it said `P10/P50 blend, conservatism=0.35`. The reason is a sentence for people,
  so an automation that matches the old wording needs the new one. Where there is no low estimate
  to blend with, it says `no low estimate available, so the forecast is used as it is` where it said
  `no P10 forecast so conservatism is unused`.
- Settings names the charge override as the Battery tab does: Target override and Override on, where
  it said Charge target and Use target.
- Two tiles say what they are: Yesterday on the Solar view is now Yesterday's accuracy, and Saved by
  solar on the Cost breakdown is now Immersion solar saving. Both take the full width.

**Fixes**
- Money totals (costs, earnings, bills, savings and the estimated charge cost) show two decimals
  on every tile and entity page, for example `127.48 €` instead of `127.4757 €`. The stored value,
  the unit and the long-term statistics are unchanged, and a sensor registered by an earlier
  release picks the display up when the integration starts. A rate per kWh keeps its own precision.
- The dashboard names the unit of a rate. Rate now is now Rate per kWh on Power Flow and Today, and
  Avg import rate is Avg import/kWh on Bill. The sensors' own unit is unchanged, so long-term
  statistics are not affected. The Tariff table already gave each rate per kWh.
- The Battery view says what tonight does. Tonight's charge plan opens with the plan sentence
  (for example `Skip charge` or `Target 78% · Add 34%`), the sentence being the Tonight's charge
  plan sensor. Target override shows only while Override on is on,
  and Dry run reads On or Off. The Dry Run Mode Active sensor keeps the state True or False and
  gains a `summary` attribute that reads On or Off.
- Immersion Divert Reason no longer reads `Insufficient surplus (-345W, need 500W)`, which looked
  like a fault. It now says `Not enough spare solar: the house is using 345 W more than the panels
  make (needs 500 W spare)`, or `Not enough spare solar: 300 W spare, needs 500 W`. An automation
  that matches the old text needs the new one.
- Water Heating Cheapest Source no longer suggests an oil start when the water needs no heating for
  the ready time. At or above the temperature the immersion restarts at (the target less the
  restart gap), or when the run would be under 5 minutes, there is no start and the suggestion says
  the water is expected to be ready with no heating needed.
- Battery Cycles is shown as a whole number (575, not 575.0). The state keeps its decimals.

**Upgrading**
- Generate the dashboard file again, or use the strategy dashboard, to get the new layout and
  labels. A stored dashboard keeps working but shows the old labels until then.
- Two sensors are renamed, "Battery Overnight Outlook" and "Battery Overnight Confidence". Existing
  installs keep their entity ids. Tonight's Charge Plan is now enabled on first start.
- An automation that matches the old text of the charge reason ("P10/P50 blend" or "Insufficient
  surplus") needs the new wording.

## v0.16.0

The oil advice now says when to start the oil, when to keep the water warm, and, after a week of
data, a recurring oil schedule. Advice only: the integration does not switch the oil system.

**Features**
- Water Heating Cheapest Source now says when to start the oil. With a water temperature sensor,
  Immersion Scheduled Heating on and a ready time set, the `suggestion` names a start time for the
  next ready time when oil is cheaper than the grid hours the immersion plan would use, so the oil
  does the heating and the immersion only tops up. New attributes `oil_start_by`,
  `oil_run_minutes` and `oil_for_ready_time`, present only while a start is suggested. The
  immersion plan is unchanged and the integration still does not switch the oil system.
- A keep-warm suggestion: when the water is at or below the lower of the minimum temperature plus the
  restart gap and the target less the restart gap, no solar surplus is heating it and oil is cheaper than the grid now, the sensor's
  `oil_keep_warm` attribute says how long to run the oil to avoid an electric top-up. The oil start
  for a ready time comes first in the `suggestion`.
- The Ready by section of the Immersion view shows the oil advice sentence when an oil price is set.
- Suggested oil schedule. With an oil price set, the integration keeps a record of the immersion's
  grid heating by hour for 14 days, with its cost. From 7 days it finds the hours when the immersion
  repeatedly heated at a rate above oil, on at least a third of the days, and suggests up to three
  oil windows that end where the immersion usually started, with the saving over the record. The
  integration still does not switch the oil system. Heating in a cheap slot, oil dearer than the
  grid and savings under 0.25 a week make no suggestion.
- Water Heating Cheapest Source gains the attributes `oil_schedule` (a list of `HH:MM to HH:MM`),
  `oil_schedule_saving`, `oil_schedule_days` and `oil_schedule_suggestion` (the sentence). They are
  absent until 7 days of data and apart from `suggestion`, so use them in your own automations.
- The Cheapest way to heat the water section of the Immersion view shows the oil schedule sentence
  on its own line, or says it is still learning.

**Fixes**
- The `suggestion` no longer says to heat the water when it is already at the target temperature.

**Upgrading**
- Nothing to do by hand. The oil advice appears only when an oil price is set. The recurring
  schedule starts recording once the price is set and has a suggestion after 7 days.
- Generate the dashboard file again, or use the strategy dashboard, to get the oil start and
  schedule lines.

## v0.15.0

Heats the water in the cheapest rate window, to ready times you set, and keeps the charge plan
steady. Fixes a sunrise estimate that sat at the minimum.

**Features**
- Immersion Scheduled Heating switch (off by default, created only with an immersion switch and a
  water temperature sensor). While on, the heater runs to the target temperature in the cheapest
  rate window and stops at the target or the window end. Solar surplus diversion is unchanged.
  With no cheaper window, no sensor or the switch off, nothing is scheduled.
- Hot water ready by: a list of times in the immersion options. The integration plans grid
  heating into the cheapest bands left, so the water is at the target by each time, using a
  heating rate it learns from its own runs. Solar gets the day, because grid hours are placed as
  late as possible. The Immersion Water Temperature sensor shows `ready_by`, `expected_ready`,
  `heating_rate_c_per_h` and `heating_rate_source`, and the divert reason says when heating is to
  meet a ready time. Dry run records what it would do.
- A heater that cuts itself off in the window, for example a device auto-off, is turned on again
  after the switch hold, until the target or the window end. A device timer that turns the heater
  on while the water is at the target is switched off again.
- Water Heating Cheapest Source sensor, for homes where an oil boiler also heats the cylinder. It
  says whether electricity, solar surplus or oil is the cheapest way to heat the water now, with a
  plain `suggestion` sentence and the hours when oil beats the grid. It compares the price of a
  litre of oil (assuming an 85% boiler and 10.35 kWh a litre) with the grid rate after discount
  and VAT and with the export rate for solar surplus, up to the next hot water ready time or 24
  hours. Advice only: nothing controls the oil boiler.
- Oil water heating options (Configure): Oil price per litre, and an optional Oil price sensor that
  overrides it. Both are empty by default. With no price, or no immersion switch, the sensor is not
  created and nothing is worked out. Set or clear them at any time.
- The Immersion dashboard view gains a Cheapest way to heat the water section, shown only while the
  sensor has a reading. A stored dashboard file shows or hides it with no new file.
- Dashboard: the Immersion view shows a Ready by section (the next ready time, whether the water
  is expected to be ready, and the heating rate) while Immersion Scheduled Heating is on. The
  Scheduled switch sits with the Target, Minimum and Restart gap tiles on the Immersion view,
  and as a toggle in Settings. They show only with an immersion switch and a water temperature
  sensor, and a stored dashboard picks them up with no regeneration.

**Changes**
- The Battery view's Target tonight tile is now Target if charging, so it does not seem to disagree
  with a Skip charge plan. The Recommended Overnight Charge Target sensor is unchanged.
- The Recommended Overnight Charge Target and Overnight Charge Reason sensors no longer step every
  few minutes. A published value now stands for an hour before the next 5 point step. A 15 point
  change still shows at once.
- The charge plan no longer flips between skipping and charging when the solar reading flickers at
  dawn. It never reads "Skipping" while the battery is charging from the grid.
- The Overnight Charge Window sensor holds its end until the plan moves it by 15 minutes (after an
  hour) or 45 minutes (at once), and stays put during the charge. The window written to the
  inverter is unchanged.

**Fixes**
- Estimated SoC at Sunrise, Battery Night Survival Status and the overnight charge target no
  longer count the immersion heater's energy as an all-day load. A morning heat of a few kWh was
  scaled up over the whole night, which pinned the estimate at the minimum and could block a charge
  skip.
- Battery Night Survival Status, its reason and Night Survival Confidence no longer flip at dawn and
  dusk. Solar counts as started once it has stayed at or above 10 W for 5 minutes, and as ended once
  it has stayed below 10 W for 5 minutes, so a reading that wanders across 10 W no longer swaps the
  night window between 8 hours and the whole evening. A real shortfall still shows on the cycle it
  appears.

**Docs**
- Night survival is documented as spreading the daily average evenly over the night and not
  counting a charge planned for later that night.

**Upgrading**
- Nothing changes until you turn on the new Immersion Scheduled Heating switch. Home Assistant
  adds it, off, to installs with an immersion switch and a water temperature sensor.
- Generate the dashboard file again, or use the strategy dashboard, to get the Scheduled tile, the
  Ready by section and the oil advice section.
- The estimated SoC at sunrise and the night survival status can read differently from the first
  start, because the immersion heater's energy no longer counts as an all-day load.

## v0.14.1

GivTCP rate differences are shown on a sensor instead of as a repair.

**Changes**
- The Battery view's Target tonight tile is now Target if charging, so it does not seem to disagree
  with a Skip charge plan. The Recommended Overnight Charge Target sensor is unchanged.
- GivTCP rates that differ from the tariff no longer raise a repair. Many installs keep their
  rates here and use GivTCP for live data only. The comparison now shows as the
  `givtcp_rates_differ` and `givtcp_rate_differences` attributes of the Current Rate sensor, and
  both are absent while GivTCP's rates cannot be read. Setup deletes the "GivTCP rates differ
  from your tariff" repair if an earlier version raised it.

## v0.14.0

Stops an EV charge reading as a night shortfall, corrects the EV and immersion cost when the grid
also charges the battery, and adds an alert for EV charging at the base rate.

**Features**
- Repair "EV is charging at the base rate". When the car draws from the grid in the base-rate
  band for 5 minutes and the tariff has a cheaper timed band, the repair names the power, the
  rate and when the next cheaper band starts. It is raised once, clears when the session ends or
  the rate drops, and never appears for a flat tariff or an install with no charger. The
  integration does not stop or pause the charger.

**Fixes**
- Night survival and the overnight charge target no longer count an EV charge as house load. A
  car charging overnight used to push Estimated SoC at Sunrise to the minimum, give a false
  "Battery may run low" status and Critical confidence, and send the charge target to the cap.
  The car's energy is now left out of the average daily load. The 10 point buffer for a
  plugged-in car is unchanged.
- Estimated SoC at Sunrise no longer jumps at midnight, at 08:00 or when solar fades. It follows
  the calculated estimate at no more than the pace the inverter can charge or discharge the
  battery (inverter maximum output over battery capacity). The Night Survival Status and
  Confidence sensors and the charge plan still read the calculated figure.
- EV Charging Cost Today and Immersion Cost Today no longer include grid energy that went into
  the battery. They take their share only of the import that fed the load, and House Cost Today
  keeps the rest.
- Inverter Temperature and its status read GivTCP's `sensor.givtcp_<serial>_invertor_temperature`
  when no entity was stored at setup. The temperature dashboard rows show once that entity
  exists.

**Docs**
- The cost sensors are documented as including the supplier discount and VAT, and not the standing
  charge or the PSO levy.

**Upgrading**
- Nothing to do by hand. Estimated SoC at Sunrise can read differently from the first start, because
  an EV charge no longer counts as house load. Cost totals already stored are not restated.

## v0.13.0

Shows how the forecast accuracy correction is doing and starts it from recorded history. Adds
dated rate changes and three repairs. Fixes a year-on-year cost delta and two misleading
readings, and renames the base-rate import sensors.

**Features**
- **Overnight Charge Reason** (`overnight_charge_reason`) has new attributes: `accuracy_status`
  (for example `Waiting for data: 3 of 5 days` or `Applied: x0.80 from 7 usable days`),
  `accuracy_applied`, `accuracy_measured_factor` (the median actual to forecast ratio so far),
  `accuracy_applied_factor` (that ratio after the 0.6 to 1.2 limit, empty until 5 usable days),
  `accuracy_usable_days`, `accuracy_days_needed` and `accuracy_days_stored`. The state of the
  sensor and the text of the charge reason are unchanged.
- The forecast accuracy history is seeded from the Home Assistant recorder. On a new install, or
  when no history is stored, the integration reads the last 14 days of the tomorrow forecast
  sensor and the GivTCP daily solar total in the background, so the correction can apply from the
  first night instead of after five. With the default 10 days of recorder history that gives
  about 9 days. Seeded days count as not clipped, a stored history is never replaced, and any
  recorder problem is ignored. The first refresh after setup still reads `Waiting for data`. The
  next one shows the applied factor. `recorder` is now an `after_dependency`.
- Dated rate changes. A new Dated rate change section in Configure lets you enter the new base
  rate, timed rates and export rate with the date they start. The current rates stay in force
  until then, costs already recorded are not recalculated, and the cheap window timing follows
  the change without a reload. A date in the past is rejected. The standing charge, levy, VAT and
  discount still apply when you save. See [Tariff](docs/tariff.md).
- A repair appears when the tariff has not been saved changed, reconfigured or confirmed for 365
  days. The first run records today's date, so an upgrade never raises it straight away. Confirm
  the rates in the repair to clear it.
- A repair asks for the battery cost when it is still 0 after seven days of battery tracking.
  Without a cost, battery wear is 0 and Net Saving Today equals Saving vs Grid Today. The repair
  saves the value without changing any other saved option. Ignore it to keep wear at 0.
- A repair shows the GivTCP day, night or export rate next to the tariff entered here when they
  differ by more than 2%. It needs no setup, appears only when GivTCP's rate sensors are
  readable, and can be ignored. The rates entered here still decide every cost.

**Changes**
- The Battery view's Target tonight tile is now Target if charging, so it does not seem to disagree
  with a Skip charge plan. The Recommended Overnight Charge Target sensor is unchanged.
- The sensors that count import at the base rate are renamed from "peak rate" to "base rate":
  Import at base rate (today, yesterday, this week, this month), Import cost at base rate and Base
  rate import fraction. Keys and unique ids are unchanged, so history carries on. Existing
  installs keep their entity ids, and new installs get ids from the new names. See "Renamed
  sensors" in [Sensors](docs/sensors.md).
- Forecast accuracy yesterday and its 7-day average are no longer capped at 200. A day that beats
  the forecast by more than double now shows its real figure. A stored 200 stays until it leaves
  the 7-day window.

**Fixes**
- Year-on-year comparison: `delta.import_cost` and `delta_pct.import_cost` in
  `year_on_year_summary` now compare against last year's import cost. They equalled the whole
  current cost, with a null percentage.
- Battery Round-trip Efficiency Today (off by default) is unknown until at least 2 kWh has gone
  both into and out of the battery today. It read far too low early in the day.
- Pressing the managed immersion switch in dry run is recorded as a skipped action (Last Skipped
  Action). It no longer ends or starts a manual run on the next cycle.

**Upgrading**
- Nothing to do by hand. The first start after the upgrade records today's date as the tariff
  review date, so the stale tariff repair cannot appear for 365 days.
- You may see one or two new repairs. Battery cost not set appears after seven days of battery
  tracking while the cost is 0. GivTCP rates differ from the tariff appears if GivTCP holds
  different rates. Both can be ignored.
- Existing installs keep the entity ids of the renamed base-rate import sensors.

## v0.12.0

Four more sensors are enabled by default, the Now strip has one Cheap from tile, the Immersion
chart shows when the heater was on, and the reports use the forecast service's own figure.
Generate the dashboard file again to get the dashboard changes.

**Changes**
- The Battery view's Target tonight tile is now Target if charging, so it does not seem to disagree
  with a Skip charge plan. The Recommended Overnight Charge Target sensor is unchanged.
- **Saving vs Grid Today** (`saving_vs_grid_today`) and **Net Saving Today (inc. battery wear)**
  (`net_saving_today`) are enabled by default. Home Assistant now records their history, so a
  saving over time can be charted.
- **Battery Discharged Today** (`battery_discharge_kwh_today`) is enabled by default. The Where
  today's energy came from card on the Today tab splits solar and battery on a fresh install,
  where it showed them as one figure.
- **Next Cheap Rate Start** (`next_cheap_rate_start`) is enabled by default, so the Cheap from
  tile of the Now section shows on a fresh install. Hours to Cheap Rate stays disabled.
- A fresh install generates a dashboard with these figures in it. Existing dashboards are
  unchanged until you generate the file again.
- The Now strip on the Power Flow tab has one Cheap from tile in place of Cheap from and Cheap in.
  It reads `23:00 (in 8 h 56 min)` before a cheap period, and `Now (ends in 5 h 30 min)` during
  one. The end is where the whole run of periods cheaper than the base rate stops, so a Nightboost
  period inside Night does not cut it short.
  The tile is full width and shows the new `summary` attribute of Next Cheap Rate Start. The state
  of that sensor is unchanged, and so is the Hours to Cheap Rate sensor, which no longer has a tile.
  A stored dashboard picks this up when you regenerate it.
- The heater's power is a fixed number, so the Heater power chart is gone. The water temperature
  chart shades the times the heater was on instead, in a pale red band. With a switch and no
  temperature sensor, a small Heater on or off chart shows the same band. The Today tiles for
  energy, cost and saved by solar stay.
- The immersion charts no longer set a stroke curve or width for the whole chart. Each series
  sets its own, so the band steps between on and off without ramps, and draws no line when the
  heater is off.
- Without apexcharts-card, the built-in history graph adds the heater's power as a line. It
  cannot shade the band. The hourly immersion energy graph is removed with the Heater power
  section.

**Fixes**
- Today's energy summary report now compares solar generated today with the provider's own
  forecast for the day, the figure the dashboard's Forecast and % of forecast tiles use. Its
  Solar row read "Forecast: X kWh (N%)" from the charge plan's forecast, which is blended toward
  the pessimistic estimate and scaled by the accuracy correction, so the report and the
  dashboard disagreed. The row shows no forecast until a provider forecast has been seen at
  midnight, where it used to fall back to the plan's figure. The percentage is no longer
  capped at 200%.
- Tonight's charge plan report labels its forecast as the plan's: the row reads "Plan forecast"
  and the sensor state reads "Skip charge · Plan forecast X kWh · SoC N%". The week summary and
  its Yesterday section carry no forecast of their own, and their accuracy rows already measure
  against the provider's forecast.

**Upgrading**
- Home Assistant applies an enabled default only when it creates an entity. On the first start
  after the upgrade, setup enables these four sensors where the integration had disabled them,
  so there is nothing to do by hand. A sensor you disabled yourself stays disabled, and setup
  does not touch it on later starts. History starts from that first start.
- Home Assistant reloads the integration once, about 30 seconds after those sensors are enabled.
  It does this once, on the first start after the upgrade.
- Generate the dashboard again to get the Cheap from tile and the solar and battery split.

## v0.11.0

Self-sufficiency no longer reads 0% on the morning after a cheap overnight charge. The dashboard
says in plain words where the day's energy came from, and solar is compared with the forecast
service's own figure. Stored data moves to version 4 on first start, with no action needed.

**Fixes**
- Self-sufficiency counts grid energy that went into the battery separately. It read 0% when
  the import was larger than the house load, because the energy that charged the battery counted
  as grid supply. It now answers "how much of the house load did the grid not have to supply at
  the time": `1 - (import - grid to battery) / house load`. A day with 12.1 kWh imported, 7.5 kWh
  of it into the battery and an 11.3 kWh load reads 59%, not 0%. The week, month and yesterday
  sensors use the same figure, and so do the reports and the ROI and monthly comparison actions.
  Battery discharge of energy that came from the grid counts as supplied from storage. EV and
  immersion energy bought from the grid still counts as grid, because the house load includes
  both.
- The figure comes from GivTCP's `sensor.givtcp_<serial>_ac_charge_energy_today_kwh`, found from
  the inverter serial like the other daily counters, so there is nothing to set up. Without that
  counter (older firmware, or a counter that is not GivTCP's) all import counts as grid, as
  before. The `basis` attribute says which.
- Week, month and year figures start from the day of the upgrade. Earlier days have no
  grid-to-battery figure, so a period that began before it reads lower until it ends.

**Features**
- The four Self-sufficiency sensors (today, yesterday, this week, this month) have the
  attributes `house_load_kwh`, `from_grid_kwh`, `grid_to_battery_kwh`,
  `from_solar_and_battery_kwh` and `basis` (`ac_charge_counter` or `import_only`), so the
  percentage can be checked by hand. See [Concepts](docs/concepts.md#self-sufficiency-solar-share-and-self-consumption).
- Grid to Battery Today sensor: the part of Grid Import Today that charged the battery. A daily
  energy total with long-term statistics. Unavailable while the GivTCP counter is missing.
- The Energy today section of the Power Flow tab has a Self-sufficient tile, so the share of the
  day's use that did not come from the grid is on the first screen.
- The Today tab has a Where today's energy came from group. It says in plain words what the
  house used (solar, battery and grid, in kWh), what came in from the grid (the part the house
  used and the part that went into the battery) and what self-sufficiency means. A line for the
  EV and one for the immersion show only while that device exists, and follow a device added or
  removed later with no new file. The card reads the Self Sufficiency sensor's attributes
  `house_load_kwh`, `from_grid_kwh`, `grid_to_battery_kwh` and `basis`, and uses the House Load
  Today and Grid Import Today totals where one is missing. Solar and battery show as one figure
  until the Battery Discharged Today sensor, which is disabled by default, is enabled. Generate
  the dashboard again to get the group and the tiles. See [Dashboard](docs/dashboard.md).
- New sensor **Solar forecast today (provider)** (`solar_forecast_raw_today`): the forecast
  service's own figure for today, as it stood just before midnight. It is empty when none was
  seen then, such as on the first day of a new install.
- The **Energy today** section of the dashboard gains Forecast and % of forecast tiles when a
  forecast sensor is set. The Solar and forecast sub-view shows Forecast, % of forecast, Plan forecast
  (the charge plan's figure) and Yesterday (accuracy).

**Changes**
- The Battery view's Target tonight tile is now Target if charging, so it does not seem to disagree
  with a Skip charge plan. The Recommended Overnight Charge Target sensor is unchanged.
- **Solar vs provider forecast** (`solar_actual_vs_forecast_pct`) now compares solar generated
  today with the provider's forecast for today. It compared with the charge plan's forecast,
  which is blended toward the pessimistic estimate and scaled by the accuracy correction, so it
  read higher than the day deserved. It is empty without a provider forecast, where it used to
  fall back to the seasonal estimate. Its entity ID on an existing install is unchanged.
- **Solar forecast today** (`solar_forecast_kwh_today`) is renamed **Solar forecast today (charge
  plan)** to say what it holds. Its value is unchanged and so is its entity ID on an existing
  install. A new install gets entity IDs from the new names.

## v0.10.0

Sizes the overnight charge window to the plan, lets the immersion devices be added later,
and fixes forecast accuracy. Stored data moves to version 3 on first start, with no action needed.

The EV charger, the immersion switch and the immersion temperature sensor are optional, and
an install can add or remove any of them at any time. Entities and the dashboard now follow.

**Features**
- The immersion switch and water temperature sensor can be added, changed or cleared under
  Configure, Immersion heater, at any time. Saving reloads the integration, so there is no
  restart and no reinstall. The Immersion Heater (Managed) switch and the Immersion dashboard
  view appear or disappear to match. The element power moved from the Hardware section to the
  new section. The target and minimum temperatures stay with their number entities.
- The **GivTCP Register Write Count** sensor has a `recent_writes` attribute: the last 20 writes
  the integration made to the charge target, the charge window and the charge switches, each with
  its time, entity, value and reason. A change to the charge target, window start or window end
  that the integration did not make is added as `external`, with the Home Assistant `user_id` and
  `parent_id` when there are any, and one INFO log line. Nothing is reverted and no option is
  added. The log is saved with the other stored data.
- The charge window is sized to the plan. The window start is still the cheapest rate period.
  The end moves later when the plan needs more time than that period has, up to the end of the
  run of rate periods cheaper than the base rate that follows it. The time needed is the deficit
  from the current SoC to the target, times the battery capacity, divided by the GivTCP battery
  charge rate (`number..._battery_charge_rate`), plus a 15% margin, rounded up to 5 minutes. If
  the plan fits the cheapest period, or the charge rate cannot be read, the window is unchanged.
  The inverter stops at the target, so the cheapest hours still come first. Only slot 1 is
  written.
- An Overnight Charge Window sensor shows the window to be written, with attributes for the
  start, end, whether it was extended, the energy it should deliver and the expected finish.
  Dry run shows the extended window in the "would write" text.
- The sensors, numbers and switches that need an EV charger or an immersion are created only
  while the device exists. Before, an install without them held 11 EV sensors (6 of them never
  available), 8 immersion sensors that always read 0, 3 temperature numbers and the Auto
  Immersion Divert switch. Setup removes the registry entries of a device that is gone. The
  entities of a charger discovery has not found yet are kept while Home Assistant is starting,
  and removed by the next reload if no charger shows. See [Sensors](docs/sensors.md).
- A device added later brings its entities with it. An EV charger's appear when discovery first
  finds it, with no restart. The immersion entities appear when the options set the immersion
  switch or sensor, which reloads the integration as it always did.
- The temperature controls (Target, Minimum, Restart gap) exist only with an immersion switch
  and a temperature sensor together, as they act on nothing without both.
- Immersion Water Temperature sensor. It mirrors the immersion temperature sensor you set, and
  exists only with one. The dashboard charts it, so a stored dashboard has a stable entity for
  a sensor that is added later.
- The generated dashboard is correct for every combination of the three devices. A switch with
  no sensor has an Immersion view with no temperature chart and no Target, Minimum or Restart
  gap tiles. A sensor with no switch shows the water temperature, with no heater power chart,
  no reason text and no tiles for a heater. No device means no Devices heading and no empty
  link.
- Cards for a device carry a Lovelace visibility condition, so a file, or a dashboard pasted
  into the raw editor, shows the cards of a device the moment it exists and hides them when it
  goes, with no new file. The file points those cards at the entity IDs the device's entities
  will get. The power flow card and the cost chart are built once for each combination of
  devices.
- The Immersion and EV charger views are always in the file, with their sections hidden until
  the device exists.
- The dashboard strategy is unchanged and is still the one dashboard that is always current.
  See [Dashboard](docs/dashboard.md#devices-you-add-or-remove-later).

**Fixes**
- A switch or sensor saved in the options is now used. The managed switch and the heater
  controller read the setup data only, so an immersion switch set after setup was ignored.
- Clearing the forecast section's entities no longer happens when a submission leaves the
  section out.
- A manual or external immersion turn-on with no readable water temperature no longer heats
  for ever. With no temperature sensor set, or one that is unavailable, the run lasts 5
  minutes (the existing sensor outage hold limit) and then automatic control resumes.
- EV charger discovery repeats every 5 minutes until the power, session and charge mode
  entities are all found, not only the power entity. A charger found before its integration
  finished loading is completed with no reload.
- With no immersion switch set, Immersion Divert Reason reads `No immersion switch configured`
  and the divert decision stays off. It used to say the heater was diverting or heating.
- Missed Solar Today counts export only once an immersion switch is set or an EV charger is
  found. With neither, there is nothing that could have used the export, and the sensor stayed
  inflated.
- The today and week reports leave out the immersion saving lines when there is no immersion
  switch. They showed a permanent zero.
- EV Solar Surplus is unavailable until an EV charger is found, like the other EV sensors.
- Forecast accuracy yesterday and its 7-day average divide actual solar by the forecast for that
  day. They used the first forecast the charge calculation saw, which could be blended toward
  the P10 or belong to another day, so the figure read far too low (19% on a day the forecast
  provider had forecast 7.54 kWh and the site made 6.64 kWh, about 88%). A day with no
  remembered forecast, or with no data because Home Assistant was down, is skipped. On upgrade
  the stored history is rebuilt from the daily forecast and solar pairs the integration already
  keeps, up to the last 7 days, so the sensors show corrected values straight away. With no
  pairs stored they read 0 until the next midnight. The Solar forecast today sensor still shows
  the first forecast value the charge calculation used.
- The write count and the write log are queued for saving as soon as a write is sent. They used
  to wait for the next periodic save, so a crash soon after a write could lose it.
- The Recommended Overnight Charge Target sensor no longer jitters. The calculated target moves
  by several points between cycles in the small hours, so the sensor and its reason text
  changed dozens of times overnight. The sensors now hold their value
  until the calculated target is 5 points or more away, or the plan changes between charging and
  skipping. The value written to the inverter at the start of the charge window always comes from
  the latest calculation, never from the held value. Manual overrides and the configured cap show
  at once.

**Docs**
- The window sizing is described in Concepts and the charge rate entity in Configuration. The
  roadmap item for a second charge slot is removed, and a lower-priority item for tariffs with no
  cheaper period after the cheapest is added.

## v0.9.0

Removes three disabled sensors. No option name changes.

**Removed**
- The `pre_boost_export_recommended`, `pre_boost_export_kwh` and `pre_boost_export_net_gain`
  sensors. They advised exporting stored energy before the cheap charge, and their gain figure
  ignored round-trip loss and wear. All three were disabled by default. Setup removes their
  registry entries. A dashboard card or automation that still uses one shows unavailable until
  you remove the reference. (#205)

**Fixes**
- An EV charger counts as active only while it draws power. A Zappi keeps a Boosting status
  while its plug status reads Waiting for EV, so a car that was plugged in but not charging
  showed as boosting and, with the battery discharging to the house, as draining the battery.
  (#204)
- The Solcast P10 forecast is read from the `estimate10` attribute of the forecast sensor, so
  forecast conservatism works with no setup. A P10 sensor chosen in the options still wins.
  With conservatism above 0 and no P10 available, the charge reason says so. With Solcast and
  the default conservatism of 0.35, the forecast behind the charge target is now blended toward
  the P10, which lowers it. Set conservatism to 0 for the plain forecast. (#208)

**Docs**
- The forecast accuracy correction and the P10 blend are explained, and so are days where a
  sensor's daily change reads 0, which came from a defect fixed in v0.3.0. (#208, #206)

## v0.8.2

Small release. No entity id or option name changes.

**New**
- Solar share sensors for today, yesterday, this week and this month, and a Solar share bar in
  the Today tab's Solar section. Solar share is the share of the house's consumption met by
  solar kept on site. It ignores grid import, so it still shows what solar did on days when
  the battery charges from the grid. (#199)

**Fixes**
- Restarting Home Assistant no longer sometimes logs "Unable to remove unknown job listener"
  from the integration's storage. The integration now queues its shutdown write with the
  store, which writes at the final-write stage. (#198)

## v0.8.1

Small fixes. No entity id or option name changes.

**Fixes**
- Self-sufficiency read 100% on days with grid import. It is now one minus import over house
  load, clamped to 0 to 100%. Energy the battery took from the grid counts as import, so
  charging from the grid lowers the figure on the day it is bought. (#194)
- Saving the options with only the fields that changed no longer clears the timed rate
  periods. The options form in the UI was not affected. (#195)

## v0.8.0

Savings and correctness release. No entity id or option name changes. The Controls tab is now a
Settings sub-view, so a bookmarked `/controls` URL becomes `/settings`.

**Fixes**
- After midnight the overnight charge decision read the forecast for the day after the one it
  was charging for, because the forecast sensor moves on a day at midnight. It now reads the
  forecast remembered before midnight, with its P10, until 08:00. (#184)
- `saving_vs_grid_today` and `net_saving_today` priced all load at the day rate, so they read
  about double. Each step of load is now priced at the grid rate in force when it ran. (#185)

**New**
- A repair, with a one-click fix, when a charge slot other than the one the integration writes
  has a window set. A leftover slot charged the battery at a dearer rate than the
  cheapest period. (#187)
- The dashboard Settings sub-view, opened by a button in the Now heading, is shown to
  administrators only. The settings stay visible as read-only tiles for everyone. This is a
  display control, not security. (#188)
- The roadmap ranks planned work as Must, Should, Could and Nice. (#189)

## v0.7.0

Code quality release. Nothing in it changes entity ids or option names.

**Behaviour**
- Charge and register writes to GivTCP go through one writer that holds a lock, sets the
  value, reads it back and retries, so two writes can no longer interleave. (#169)
- Immersion diversion is driven by the coordinator and no longer depends on the immersion
  switch entity being enabled. EV and immersion actions wait for the service call to
  finish. (#174, #177)
- Appliance suggestions show your configured currency symbol. Verbose cycle log lines are
  only built when verbose logging is on. (#179)

**Clean-up**
- Clean Code limits (function length, complexity, argument count, boolean flags) are
  enforced in ruff. Existing offenders went from 60 to 3. (#165)
- `dashboard.py` is now `services.py`, the dashboard builder is a package, sensor
  descriptions are split by theme and the coordinator update cycle is a set of named
  steps. (#171, #172, #177, #178)
- Golden snapshot tests pin the config flow forms, the dashboard, the services, the
  coordinator snapshot and the reports.

## v0.6.0

Bug fixes from the architecture review, the dead-code and typing clean-up, and a shared
entity base class.

**Fixes**
- The charge target override has one source of truth. The switch turns it on, the number
  sets the value, and both survive a restart. (#154)
- "Last Skipped Action (Dry Run)" keeps its value instead of resetting within 30 seconds.
  (#152)
- Countdowns and elapsed-time sums are correct across a clock change. (#153)
- The cheap-rate floor top-up never lowers a charge target that is already set higher.
  (#156)
- Reasons, reports and form units use your configured currency instead of a fixed euro.
  (#159)

**Clean-up**
- A shared entity base class and a typed config entry. Dead code and unused constants are
  removed, and `core/` passes mypy. (#158, #163)
- Tests run from any directory, and duplicate and source-text tests are removed. (#157)
- CI runs on every pull request whatever its base, with a separate lint job, caching,
  nightly runs and Dependabot. (#161, #162)

## v0.5.1

- **Device manufacturer** — the device page shows `macuistin` instead of naming GivEnergy.
  The device name, model and entity ids are unchanged. (#150)

## v0.5.0

Upgrade notes: [docs/upgrade-v0.5.0.md](docs/upgrade-v0.5.0.md).

**Breaking**
- **Battery Power changed sign** — the sensor is now positive while charging. It used to copy
  GivTCP's raw sign. Check any automation, template or card that reads it. (#141)
- **Home Assistant 2026.2.0 or later** is required for the new dashboard layout.
- **Regenerate the dashboard** and paste it over the old copy.

**Fixes**
- Battery charged and discharged energy, round-trip efficiency and self-sufficiency were
  wrong because the battery power sign was inverted. The managed immersion switch toggling
  came from the same cause. (#141)
- Night survival and the overnight charge plan use the same window, and the plan no longer
  skips a night that survival calls Critical. (#144)
- A missing Zappi power entity is logged once, not every five minutes. (#143)

**Improvements**
- Dashboard rebuilt as sections of tiles with six sub-views. (#142)
- Night Survival Confidence explains its level in its attributes. (#146)
- Docs explain the state class repairs after an upgrade. (#147)

## v0.4.0

Accuracy, battery, dashboard and quality work from a bill reconciliation and code
review.

**Control and charging**
- Per-slot load profile, forecast accuracy correction and the day-after-tomorrow forecast
  feed the charge target. (#131)
- Zappi discovery works when the myenergi entity ids have no serial, and EV cost is
  calculated. (#129)
- Immersion control no longer flaps, the hold during a GivTCP dropout is bounded, and the
  EV thresholds are one. (#130)
- Equivalent full cycles seeded from the BMS, write errors handled, charge targets clamped
  to 4 to 100%, write count saved. (#134)

**Tariff and statistics**
- Bill sensors, flat PSO levy, billing period days, bill start day from options, rate
  period validation and `compare_tariff` corrected. (#132)
- `last_reset` for week, month and year sensors, year totals saved, accumulators stored
  durably. (#133)

**Configuration and dashboard**
- Every config field has a label and help, sliders no longer reload the entry, and
  reconfigure takes effect. (#135)
- Dashboard v2: Now strip, Bill view, built-in fallbacks and an optional strategy. (#138)
- Diagnostics redaction, repair links, services registered once and a real Home Assistant
  end-to-end suite in CI. (#136)

Known issues at release: battery charged and discharged energy could read swapped (fixed in
v0.5.0), and a missing Zappi power entity was logged every 5 minutes (fixed in v0.5.0).

## v0.3.0

Charge optimisation, ROI metrics, and a large set of new sensors and services.

**Charge algorithm**
- **Forward SoC simulation** — replaces the three-tier strong/moderate/poor forecast
  lookup with a 48-slot binary-search simulation (PALM algorithm). Returns the minimum
  overnight charge that keeps SoC above `min_soc` throughout the next day.
- **Overmorrow correction** — reduces tonight's target if day+2 solar would overflow
  the battery (requires optional Solcast day+2 entity).
- **Solcast P10/P50 conservatism** — blend P10 pessimistic forecast into the charge
  target via a configurable slider (default 0.35, same as PALM).
- **Per-slot load history** — accumulates 48-slot (30-min) baseline load profiles over
  7 days. The charge calculation does not use the profile yet.
- **Seasonal charge bypass** — winter months charge to 100%; shoulder months apply
  the `CHARGE_SHOULDER_MIN_SOC` floor.

**Hardware protection**
- **Minimum write interval** — 5-minute per-entity cooldown prevents rapid register writes.
- **Battery throughput daily budget** — optional daily kWh cycling limit (off by default)
  with OK/High/Over budget status sensors.
- **Battery degradation cost guard** — optional `battery_cost_eur` config prevents surplus
  diversion when the export rate is below the battery wear cost per kWh.

**New services**
- `get_roi_summary` — structured ROI metrics for today/week/month/year with response_variable
- `compare_tariff` — what would this billing period have cost on a different tariff?
- `year_on_year_summary` — current month vs same month last year (requires 12+ months)
- `export_energy_data` — writes `/config/givenergy_energy_export.csv` for data backup

**New sensors (all disabled by default except House Load Today)**
- Solcast P10 entity, forecast conservatism slider
- Carbon intensity (g CO2/kWh) and Low/Medium/High status
- Pre-boost export: spare_kwh, net_gain, recommended
- ROI metrics: self_consumed_kwh_today, net_position_today, battery_life_consumed_today
- Counterfactual cost tracking: saving_vs_grid_today, net_saving_today
- Trailing 12-month: solar, import, export kWh + import cost + export earnings
- Monthly export snapshots (12-month history for year-on-year comparison)
- Battery years remaining estimate (cycles per day since tracking started, shown after 7 days)
- Battery throughput budget used / status
- Battery usable capacity estimate, energy available, charged and discharged today
- Battery state (Charging/Discharging/Full/Idle) and night survival confidence
- Average import rate: today/week/month
- Cheap import fraction: week/month
- Battery round-trip efficiency today and solar capture efficiency today
- Cheapest tariff rate and period name; on cheapest rate and on base rate
- Next cheap rate start (HH:MM), hours to cheap rate and minutes remaining in the period
- Rate saving versus the daytime rate
- Grid power direction, solar output as a percentage of inverter maximum, net solar surplus
- EV km charged today and EV cost per km (uses the new car efficiency option)
- House load today, net financial position this month
- Integration version (diagnostic) and days elapsed in the billing period

**Options flow improvements**
- Hardware settings section: update battery capacity, inverter max output and immersion
  wattage without reinstalling
- EV section: car efficiency in kWh/100 km

**Dashboard**
- Energy Today summary card on the power flow view

---

## v0.2.1

- **Remove EV battery protection** — the 50% SoC protection that stopped the Zappi and
  the cheap-rate guard that stopped it when the battery was discharging are both removed.
  The Zappi (myenergi) and GivEnergy inverter are separate systems; stopping the Zappi
  does not protect the GivEnergy battery. `ev_draining_battery`, `ev_charging_source`,
  and `ev_solar_surplus_available` remain as informational sensors. (#71, #72)
- **Year-to-date sensors** — `solar_this_year`, `export_this_year` accumulators added;
  persistent storage extended to include the `year` accumulator. (#67)
- **Dashboard updated** — EV charging source, solar surplus, and inverter temperature
  sensors wired into the dashboard. (#62)
- **Auto-init dashboard file** — `givenergy_dashboard.yaml` placeholder created on
  first setup so YAML-mode dashboards load immediately. (#59)
- **Coordinator tech debt** — `_write_floor_target` extracted; `export_rate` read
  directly from config rather than cached field. (#65)
- **555 unit tests**

## v0.2.0

**Battery & charging fixes**
- **Free battery discharge overnight** — when the integration skips overnight charging it
  now writes the minimum SoC target to GivTCP so the battery can discharge freely; previously
  the old target (e.g. 80%) stayed in GivTCP and the inverter held the battery at that level,
  importing from grid instead of discharging
- **EV battery protection raised to 50%** — daytime Zappi protection threshold raised from
  20% to 50%; preserves battery for evening/night rather than letting the car drain it during
  the day
- **EV stopped during cheap rate if battery discharges** — when a cheap rate period is active
  and the battery is discharging, the Zappi is paused; grid is cheap, the car should charge
  from grid only and not drain the battery

**Immersion heater**
- **Run-to-target on manual on** — turning on the Immersion Heater (Managed) switch (manually,
  via automation, or physical button) now runs the heater until the water reaches the configured
  target temperature, then auto-releases back to auto mode
- **10-minute cooldown between auto decisions** — prevents rapid on/off cycling caused by
  brief solar surplus fluctuations; manual on/off bypasses and resets the cooldown
- **External state change detection** — if an automation or physical button turns the immersion
  on externally, the integration activates run-to-target mode; external turn-off applies a
  cooldown before auto-divert resumes

**Dashboard**
- **Writes to file** — `get_dashboard_yaml` writes `givenergy_dashboard.yaml` directly to
  the HA config directory; no copy-pasting from a notification
- **Refresh Dashboard button** — new button entity on the device page regenerates the file
  on demand; also appears as a button card in the Controls tab
- **Current rate and period** — shown above the cost breakdown on the Today tab
- **Immersion savings** — added to the Today cost breakdown
- **Battery power** — live charge/discharge watts added to the Battery tab
- **Cheap rate floor status** — shown in the Battery charge plan card
- **Tonight's Charge Plan** — typo fixed (was "Tonights")
- **Immersion temperature sliders** — target, minimum, and restart gap now inline in
  the Controls immersion card
- **Battery SoC** — shown on the power flow card
- **HACS dependency reduced** — `vertical-stack-in-card` no longer required (replaced with
  native HA gauge card)

**Quality scale (HA Silver/Gold/Platinum)**
- **entity-unavailable** — sensors go unavailable when GivTCP stops publishing (#35)
- **reconfiguration-flow** — inverter serial, MQTT topic, and entity mappings can be changed
  without reinstalling (#36)
- **exception-translations** — `ConfigEntryNotReady` and `UpdateFailed` use translation keys
  (#36); `get_dashboard_yaml` raises `ServiceValidationError` when unconfigured (#37)
- **log-when-unavailable** — coordinator logs a warning once when GivTCP goes offline and
  logs info once on recovery (#37)
- **icon-translations** — `icons.json` with MDI icons for all entities (#38)
- **docs-examples** — `docs/automations.md` with 7 ready-to-use HA automation examples (#39)
- **docs-troubleshooting** — `docs/troubleshooting.md` covers all common failure modes (#39)
- **repair-issues** — `givtcp_entities_missing` repair issue in Settings → System → Repairs
  when entities are absent from HA; cleared on recovery (#40)
- **strict-typing** — `[tool.mypy]` added; `core/` passes mypy strict; HA layer uses
  per-module relaxation (#42)

## v0.1.5

- **Battery stats persistence** — `total_cycles` and `last_full_charge_date` now saved
  to HA Storage every 5 minutes and restored on restart; `battery_total_cycles` and
  `days_since_full_charge` no longer reset to 0/unknown after every HA restart
- **Solar forecast today fixed** — `on_charge_decision()` was never called; `solar_forecast_today`
  sensor now correctly shows today's forecast (was always 0.0), and forecast accuracy
  sensors (`forecast_accuracy_yesterday`, `forecast_accuracy_7_day_average`) now accumulate
  correctly
- **Weekly/monthly sensor state class** — 16 weekly and monthly sensors changed from
  `TOTAL_INCREASING` to `TOTAL`; prevents HA recorder warnings when float rounding causes
  micro-decreases (e.g. 126.621 < 126.685 kWh)
- **Cheap rate floor logic** — new `cheap_rate_floor_soc` config option; during cheap rate
  periods the integration tops up the battery if SoC drops below the configured floor;
  waits for the cheapest sub-window rather than triggering on any cheaper period
- **Immersion temperature controls** — target temperature, minimum temperature, and restart
  gap now exposed as `RestoreNumber` dashboard sliders; values persist across HA restarts;
  removed from config flow (live-editable on dashboard)
- **EV charger discovery** — retries discovery when previously-found charger has no power
  entity (entity may appear after initial boot); logs a warning when charger is found but
  power entity is missing
- **Export rate fix** — `coordinator.export_rate` now populated each cycle from
  `build_tariff(cfg).export_rate`; was initialised to 0.0 but never written, causing
  dashboard service call to always pass 0.0
- **`_read_optional_float` proxy fix** — now uses `_get_state()` proxy instead of calling
  `hass.states.get()` directly; makes the method correctly testable and consistent with the
  rest of the coordinator
- **Sensor exception logging** — bare `except Exception` in sensor `value_fn` now logs the
  sensor key and exception instead of silently returning `None`
- **Accumulation gap logging** — engine now logs at DEBUG when an accumulation cycle is
  skipped due to a large elapsed time (probable HA restart or downtime)
- **Appliance constants extracted** — `APPLIANCE_MIN_BATTERY_SOC = 80` and
  `APPLIANCE_RATE_THRESHOLD = 1.5` added to `const.py`; `suggest_appliance_run` no longer
  uses inline magic numbers
- **Dashboard improvements** — power flow card: clipping shown as `secondary_info` template
  on solar entity; current rate shown as `secondary_info` on grid entity; immersion section
  added (apexcharts temperature history with threshold lines, tile reason card, energy chart);
  Today tab uses glance card for energy summary; Battery tab uses vertical-stack-in-card
- **`import_executor: true`** — added to manifest.json for HA 2026.7+ blocking call prevention
- **Entity registry cleanup** — `service_` prefix removed from 6 entity IDs that were
  registered with wrong device name at first install
- **Tests** — 507 passing (up from 448); `TestBatteryStatsPersistence`, `TestForecastRecording`,
  `TestWeeklyMonthlySensorStateClass`, `TestEVPowerEntityWarning` (caplog-based),
  `TestReadOptionalFloatProxy`, `TestPowerFlowTabChanges` added;
  duplicate `test_swicth.py` deleted; `test_switch.py` import path assertion corrected

## v0.1.4

- **Timezone fix** — all datetime operations now use HA's configured local timezone
  via `dt_util.as_local()`; rate periods now activate at the correct local time
  year-round (was 1 hour late in summer due to UTC comparison against local-time
  rate period boundaries)
- **Midnight reset** — now happens at local midnight rather than UTC midnight
- **`last_reset` sensor** — no longer corrupts the timezone on stored local timestamps;
  backwards-compatible with old UTC-stored values
- **Required datetime parameters** — `now`/`dt` made keyword-only required in
  `build_coordinator_data`, `calculate_overnight_charge_target`, `get_current_rate`,
  and `days_remaining_in_bill_period`; nullable fallbacks removed
- **Power flow card** — `invert_state` removed from grid entity (coordinator now
  handles sign convention; double-negation was causing Home consumption to show 0W)
- **Power flow card** — individual devices moved to `entities.individual` key
  (correct key for power-flow-card-plus v0.3.x; `individual_devices` was silently
  ignored)
- **Dashboard** — 30-day daily cost bar chart added (`statistics-graph`)
- **Dashboard** — intraday cost history line graph added (`history-graph`)
- **Tests** — 448 passing (up from 401); `TestTimezoneHandling` DST behavioural test
  added; `TestTimezoneHandling` proves night rate at local 23:30 != UTC 22:30

## v0.1.3

- **Persistence bug fixed** — `AccumulationStore.async_load()` was never called;
  energy accumulators (today, week, month, yesterday) now correctly restored from
  HA Storage on every restart
- **Week/month accumulators fixed** — `accumulate_energy` was only called on `acc`
  (today); week and month accumulators now accumulate on every coordinator cycle
- **Dead code removed** — four unused functions removed from `engine.py`
  (`_set_accumulators`, `_apply_charge_decision_overrides`, `_set_ev_charger_data`,
  duplicate `_set_immersion_decision`)
- **Cheapest rate guard** — `get_cheapest_rate()` replaced with
  `min(tariff.rate_periods, key=lambda p: p.rate)` guarded by empty-list check;
  prevents writing a zero-length charge window to GivTCP when base rate is cheaper
  than all timed periods
- **Tests** — `TestPersistence`, `TestWeekMonthFunctional`, `TestInvertedRateTariff`,
  `TestCheapestRateWindow` added with full behavioural coverage of all four fixes

## v0.1.2

- **Battery power sensor** — `sensor.battery_power` exposes live charge/discharge
  watts (positive = charging, negative = discharging) for power flow card
- **Immersion heater power sensor** — `sensor.immersion_power` returns configured
  wattage when managed switch is on, 0 otherwise; reads from integration config
  rather than a hardcoded template helper
- **GivTCP v3 grid sign fix** — GivTCP v3 uses positive=export; coordinator now
  negates on read so internal convention (positive=import) is correct; previously
  all solar export was accumulated as import, inflating costs and showing 0W house
  load on power flow card
- **EV charger auto-discovery** — power flow card generator checks for myenergi Zappi,
  Wallbox, and Ohme before falling back to integration's own EV sensor (which reads
  from GivTCP and may show 0W for independently-integrated chargers)
- **Power flow card** — battery entity corrected to use `battery_power` (watts) not
  `battery_soc` (percentage); individual devices added for car charger and immersion
- **Translations** — `battery_power` and `immersion_power` added to `strings.json`
  and `translations/en.json`

## v0.1.1

- Coordinator refactored to use `entry.runtime_data` throughout
- Tariff configuration refactored with structured rate period sections in options flow
- `TimeSelector` used for rate period start/end (was free-text)
- Comprehensive documentation added: `docs/configuration.md`, `docs/tariff.md`,
  `docs/how-it-works.md`, `docs/entities.md`, `docs/dashboard.md`,
  `docs/troubleshooting.md`, `CLAUDE.md`
- `integration_type: device` and `async_set_unique_id` for single-instance enforcement

## v0.1.0

- Initial release with the core feature set: GivTCP discovery, the overnight charge target, immersion diversion and cost tracking
- 162 unit tests, 100% coverage of pure logic modules
