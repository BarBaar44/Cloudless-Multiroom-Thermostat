# Upgrading

How updates arrive, what to do after one, and what changes between major versions.

## Installing an update

Updates appear under **Settings > Updates**, from the Marketplace. Install it, restart Home Assistant, then reload the browser once so dashboards load the new [Cloudless Thermostat Card](card.md).

Rooms, settings, presets and targets are kept. So is the data of the [learning features](learning.md): it lives in files in your own Home Assistant (`config/cloudless_multiroom_thermostat/`), not in the integration.

## Read the release notes

Every release on the [releases page](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/releases) carries its section of the [changelog](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/CHANGELOG.md). Look for two things:

- **A change to `thermostat.yaml`.** Some releases need the ESPHome thermostat updated and reflashed (for example the fail safe in v1.5.0). The release notes say so. Copy the changed part into your own config; [Hardware](hardware.md#esphome-opentherm-thermostat-thermostatyaml) explains each block. Values you set in Home Assistant, such as the PID numbers and the flow limit, survive a flash.
- **A behaviour change.** Anything that changes how the house heats is listed first.

## Version numbers

- **Patch (1.8.0 to 1.8.1):** fixes and docs.
- **Minor (1.8 to 1.9):** new features. The release notes say if anything changes for you.
- **Major (1.x to 2.0):** a change in how the integration works. The release notes start with what changes for you.

## Upgrading to v2.0

v2.0 runs a week schedule per room inside the integration. **Every room you already had starts without a schedule and holds 15 °C** until you make one or turn scheduling off for it. Make a backup before you upgrade from v1: going back is only clean from a backup. See [Schedules](schedules.md) for how to set them up, and the [changelog](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/CHANGELOG.md) for everything else that changes.

## v2.2.0: live learning data

v2.2.0 replaces the 21:00 evening report with live learning data ([#119](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/119)). The report, the Learning features report sensor, the Evening notification option and the `experimental_report` service are gone; the report sensor is removed from Home Assistant on the first start. The same information is in [live sensors and events](learning.md#live-sensors-and-events). If an automation or dashboard used the report sensor or the service:

- **A notification:** trigger on `event.<system>_learning_events` (an example is in the link above).
- **A Markdown card:** use the `text` attribute of the learning progress, model and boiler minimum power sensors.
- **The service:** `get_learning_history` returns the records themselves.

What else is planned: the [roadmap](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/ROADMAP.md).
