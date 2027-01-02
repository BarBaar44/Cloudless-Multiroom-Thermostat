"""What's missing (#311): repairs for missing learning inputs and broken inputs, nothing changed by itself."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.missing import PROBLEMS
from custom_components.cloudless_multiroom_thermostat.repairs import async_create_fix_flow

from . import test_learning
from .test_integration import TRV_ATTRS, _tick
from .test_learning import EXP, _setup

_tmp_config_dir = test_learning._tmp_config_dir
_no_device_writes = test_learning._no_device_writes


def _issue(hass: HomeAssistant, key: str, entry) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, f"{key}_{entry.entry_id}")


async def test_nothing_missing_with_everything_set(hass: HomeAssistant) -> None:
    entry = await _setup(hass, EXP)
    await _tick(hass)
    assert _issue(hass, "no_outdoor", entry) is None
    assert _issue(hass, "no_flame", entry) is None
    assert [_issue(hass, key, entry) for key in PROBLEMS] == [None] * 4


async def test_learning_off_asks_for_nothing(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {})
    await _tick(hass)
    assert _issue(hass, "no_outdoor", entry) is None
    assert _issue(hass, "no_flame", entry) is None


async def test_missing_outdoor_and_flame_are_fixed_in_the_repair(hass: HomeAssistant) -> None:
    options = {k: v for k, v in EXP.items() if k not in ("learn_outdoor", "learn_flame")}
    entry = await _setup(hass, options)
    await _tick(hass)
    issue = _issue(hass, "no_outdoor", entry)
    assert issue is not None
    assert issue.is_fixable
    assert issue.translation_placeholders == {"system": "Heating"}
    assert _issue(hass, "no_flame", entry) is not None
    assert "learn_outdoor" not in entry.options  # nothing set by itself

    flow = await async_create_fix_flow(hass, issue.issue_id, issue.data)
    flow.hass = hass
    result = await flow.async_step_init()
    assert result["step_id"] == "init"
    assert [str(k) for k in result["data_schema"].schema] == ["learn_outdoor"]
    result = await flow.async_step_init({"learn_outdoor": "sensor.outdoor"})
    assert result["type"] == "create_entry"
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.options["learn_outdoor"] == "sensor.outdoor"
    assert _issue(hass, "no_outdoor", entry) is None  # gone after the reload
    assert _issue(hass, "no_flame", entry) is not None

    flame = _issue(hass, "no_flame", entry)
    flow = await async_create_fix_flow(hass, flame.issue_id, flame.data)
    flow.hass = hass
    result = await flow.async_step_init()
    assert [str(k) for k in result["data_schema"].schema] == ["learn_flame"]


async def test_fix_flow_for_a_removed_system_aborts(hass: HomeAssistant) -> None:
    flow = await async_create_fix_flow(hass, "no_flame_x", {"entry_id": "gone", "key": "no_flame"})
    flow.hass = hass
    result = await flow.async_step_init()
    assert result["reason"] == "system_gone"


async def test_quiet_sensor_and_trv_raise_repairs_until_they_report(hass: HomeAssistant, freezer) -> None:
    entry = await _setup(hass, EXP)
    freezer.tick(timedelta(hours=7))
    await _tick(hass)
    sensors = _issue(hass, "quiet_sensor", entry)
    assert sensors is not None
    assert sensors.severity == ir.IssueSeverity.ERROR
    assert "- Living temperature sensor: sensor.living_temp (7 h)" in sensors.translation_placeholders["inputs"]
    assert _issue(hass, "quiet_trv", entry) is None  # a TRV in a steady room gets a day

    freezer.tick(timedelta(hours=18))
    await _tick(hass)
    trvs = _issue(hass, "quiet_trv", entry)
    assert trvs is not None
    assert trvs.severity == ir.IssueSeverity.WARNING
    assert "- Office TRV: climate.trv_office (25 h)" in trvs.translation_placeholders["inputs"]
    assert "garden_door" not in trvs.translation_placeholders["inputs"]  # reports on a change only

    # Each reports again (same value counts: it reported)
    for entity_id in ("sensor.living_temp", "sensor.office_temp"):
        state = hass.states.get(entity_id)
        hass.states.async_set(entity_id, state.state, state.attributes, force_update=True)
    for trv in ("climate.trv_living", "climate.trv_office"):
        hass.states.async_set(trv, "heat", TRV_ATTRS, force_update=True)
    freezer.tick(timedelta(minutes=16))
    await _tick(hass)
    assert [_issue(hass, key, entry) for key in PROBLEMS] == [None] * 4


async def test_heat_source_and_window_gone_or_unavailable(hass: HomeAssistant, freezer) -> None:
    entry = await _setup(hass, EXP)
    freezer.tick(timedelta(minutes=9))
    await _tick(hass)  # 9 min
    hass.states.async_remove("climate.boiler")
    hass.states.async_set("switch.ch_enabled", "unavailable")
    hass.states.async_set("binary_sensor.garden_door", "unavailable")
    hass.states.async_set("sensor.office_temp", "unknown")
    freezer.tick(timedelta(minutes=6))  # the 15 minute check
    await _tick(hass)
    gone = _issue(hass, "not_found", entry)
    assert gone is not None
    assert gone.severity == ir.IssueSeverity.ERROR
    assert gone.translation_placeholders["inputs"] == "- Heat source: climate.boiler"
    assert _issue(hass, "unavailable", entry) is None  # a drop waits

    freezer.tick(timedelta(minutes=15))
    await _tick(hass)  # 21 min down: still waits
    assert _issue(hass, "unavailable", entry) is None
    freezer.tick(timedelta(minutes=15))
    await _tick(hass)  # 36 min down
    down = _issue(hass, "unavailable", entry)
    assert down.severity == ir.IssueSeverity.ERROR
    assert down.translation_placeholders["inputs"].split("\n") == [
        "- Central heating switch: switch.ch_enabled (36 min)",
        "- Living window sensor: binary_sensor.garden_door (36 min)",
        "- Office temperature sensor: sensor.office_temp (36 min)",
    ]


async def test_floor_heating_pump_gone(hass: HomeAssistant, freezer) -> None:
    """A room's floor heating pump and its return sensor count too (#324)."""
    entry = await _setup(hass, EXP)
    sub = next(s for s in entry.subentries.values() if s.title == "Office")
    data = {**sub.data, "pump_switch": "switch.floor_pump", "pump_return_sensor": "sensor.floor_return"}
    hass.config_entries.async_update_subentry(entry, sub, data=data)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=16))
    await _tick(hass)
    gone = _issue(hass, "not_found", entry)
    assert gone.severity == ir.IssueSeverity.WARNING
    other = gone.translation_placeholders["inputs"].split("\n")
    assert other == [
        "- Office floor heating pump: switch.floor_pump",
        "- Office pump return temperature: sensor.floor_return",
    ]


async def test_repair_lines_follow_the_language(hass: HomeAssistant, freezer) -> None:
    """The lines inside a repair are in the house's language, not always English."""
    hass.config.language = "nl"
    entry = await _setup(hass, EXP)
    hass.states.async_remove("sensor.office_temp")
    freezer.tick(timedelta(minutes=16))
    await _tick(hass)
    gone = _issue(hass, "not_found", entry)
    assert gone.translation_placeholders["inputs"] == "- Office: temperatuursensor: sensor.office_temp"
