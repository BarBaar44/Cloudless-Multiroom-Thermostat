"""No heat request into closed valves (#186)."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.valves import ValveGuard, trv_closed, valve_reading

from . import test_integration
from .test_integration import TRV_ATTRS, _heat, _tick, fake_clock

setup = test_integration.setup
TRVS = ("climate.trv_living", "climate.trv_office", "climate.trv_hallway")


def test_what_counts_as_closed() -> None:
    assert trv_closed({"hvac_action": "idle"})
    assert trv_closed({"hvac_action": "off"})
    assert not trv_closed({"hvac_action": "heating"})
    assert not trv_closed({})  # can't say: open
    assert trv_closed({"hvac_action": "heating", "valve_position": 8})  # the position says more
    assert not trv_closed({"hvac_action": "idle", "pi_heating_demand": 40})


def test_guard_waits_for_the_delay_and_clears_at_once() -> None:
    guard = ValveGuard()
    assert not guard.update(True, False, ["a"], 0, 300)
    assert guard.due_in(100, 300) == 200
    assert not guard.update(True, False, ["a"], 299, 300)
    assert guard.update(True, False, ["a"], 300, 300)
    assert guard.due_in(400, 300) is None
    assert not guard.update(True, True, [], 301, 300)  # a valve opened
    assert guard.closed_since is None
    assert not guard.update(False, False, ["a"], 400, 300)  # nothing asked: nothing to stop


def _trvs(hass: HomeAssistant, action: str) -> None:
    for trv in TRVS:
        state = hass.states.get(trv)
        hass.states.async_set(trv, "heat", {**state.attributes, "hvac_action": action})


async def test_every_valve_closed_stops_the_heat_request(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    clock = fake_clock()
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        await _heat(hass, "climate.living")
        hass.states.async_set("climate.boiler", "heat", {"temperature": 19})
        _trvs(hass, "idle")
        await _tick(hass)
        # The closed valves are seen now, at this clock: on a slow runner the debounced recompute may not have run yet
        await entry.runtime_data._async_apply()
        assert hass.states.get("sensor.heating_winning_room").state == "Living"  # not yet: the delay
        clock["now"] += 5 * 60
        await entry.runtime_data._async_apply()
        assert hass.states.get("sensor.heating_winning_room").state == "Off"
        assert calls.last("climate.boiler")[1]["temperature"] == 10.0
        assert hass.states.get("sensor.heating_winning_room").attributes["valves_closed"] is True
        assert calls.last("climate.trv_living")[1]["temperature"] == 19.0  # TRVs keep the target, no buffer
        issue = ir.async_get(hass).async_get_issue(DOMAIN, f"valves_closed_{entry.entry_id}")
        assert issue is not None
        assert "climate.trv_living" in issue.translation_placeholders["trvs"]
        assert "valves_closed" in hass.states.get("climate.living").attributes["decision"]["adjustments"]

        hass.states.async_set("climate.boiler", "heat", {"temperature": 10})
        state = hass.states.get("climate.trv_office")
        hass.states.async_set("climate.trv_office", "heat", {**state.attributes, "hvac_action": "heating"})
        await _tick(hass)
        assert hass.states.get("sensor.heating_winning_room").state == "Living"
        assert calls.last("climate.boiler")[1]["temperature"] == 19.0
        assert ir.async_get(hass).async_get_issue(DOMAIN, f"valves_closed_{entry.entry_id}") is None


async def test_guard_off_in_the_settings(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    hass.config_entries.async_update_entry(entry, options={**entry.options, "closed_valve_guard": False})
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)
    clock = fake_clock()
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        await _heat(hass, "climate.living")
        _trvs(hass, "idle")
        await _tick(hass)
        clock["now"] += 3600
        await entry.runtime_data._async_apply()
        assert hass.states.get("sensor.heating_winning_room").state == "Living"


async def test_a_room_without_trvs_is_always_an_open_path(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    sub = next(s for s in entry.subentries.values() if s.title == "Hallway")
    hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, "trvs": []})
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)
    clock = fake_clock()
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        await _heat(hass, "climate.living")
        for trv in TRVS[:2]:
            hass.states.async_set(trv, "heat", {**TRV_ATTRS, "hvac_action": "idle"})
        await _tick(hass)
        clock["now"] += 3600
        await entry.runtime_data._async_apply()
        assert hass.states.get("sensor.heating_winning_room").state == "Living"


@pytest.mark.parametrize(
    ("attrs", "expected"),
    [
        ({"valve_position": 78}, (78.0, True)),
        ({"position": 10, "hvac_action": "heating"}, (10.0, False)),
        ({"pi_heating_demand": 11}, (11.0, True)),
        ({"hvac_action": "idle"}, (None, False)),
        ({"hvac_action": "heating"}, (None, True)),
        ({}, (None, None)),
    ],
)
def test_valve_reading(attrs: dict[str, object], expected: tuple[float | None, bool | None]) -> None:
    assert valve_reading(attrs) == expected


async def test_the_delay_ends_by_itself(hass: HomeAssistant, setup) -> None:
    """No sensor or valve has to report for the heat request to stop."""
    clock = fake_clock()
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        await _heat(hass, "climate.living")
        _trvs(hass, "idle")
        await _tick(hass)
        assert hass.states.get("sensor.heating_winning_room").state == "Living"
        clock["now"] += 5 * 60 + 5
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=5, seconds=5))
        await hass.async_block_till_done()
        await _tick(hass)
        assert hass.states.get("sensor.heating_winning_room").state == "Off"


async def test_stopping_cancels_the_delay(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    ctl = entry.runtime_data
    await _heat(hass, "climate.living")
    _trvs(hass, "idle")
    await _tick(hass)
    assert ctl.valves._guard_timer is not None
    await hass.config_entries.async_unload(entry.entry_id)
    assert ctl.valves._guard_timer is None
