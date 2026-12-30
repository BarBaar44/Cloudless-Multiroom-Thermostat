"""Remote room temperature on a climate heat source (beta, #255): EMS-ESP remotetemp."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.cloudless_multiroom_thermostat.config_flow import heat_source_schema
from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.control.remote_temp import remote_issue_id
from custom_components.cloudless_multiroom_thermostat.controller import HeatingController

from .test_integration import LIVING, OFFICE, SYSTEM, Calls, _heat, _states, _tick

REMOTE = "number.ems_remotetemp"
CONTROL = "select.ems_control"
REMOTE_SYSTEM = {**SYSTEM, "heat_source_room_temperature": REMOTE, "heat_source_control": CONTROL}
CONTROLLER = "custom_components.cloudless_multiroom_thermostat.controller"


class Clock:
    """time.monotonic for the controller, moved by hand."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
async def remote(hass: HomeAssistant):
    _states(hass)
    hass.states.async_set(REMOTE, "-1", {"min": -1, "max": 101, "step": 0.1})
    hass.states.async_set(CONTROL, "rc100", {"options": ["off", "rc200", "rc100", "rc100h"]})
    calls = Calls()
    clock = Clock()

    async def _fake_call(self, domain, service, data, key=None):
        calls.items.append((domain, service, dict(data)))

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=REMOTE_SYSTEM,
        subentries_data=[
            ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None),
            ConfigSubentryData(data=OFFICE, subentry_type="room", title="Office", unique_id=None),
        ],
    )
    entry.add_to_hass(hass)
    with (
        patch(f"{CONTROLLER}.HeatingController._call", _fake_call),
        patch(f"{CONTROLLER}._clock", clock),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await _tick(hass)
        yield entry, calls, clock
        if hass.config_entries.async_get_entry(entry.entry_id) is not None:
            await hass.config_entries.async_unload(entry.entry_id)


def _remote_writes(calls: Calls) -> list[float]:
    return [data["value"] for _, service, data in calls.items if data["entity_id"] == REMOTE]


async def test_winning_room_temperature_is_sent(hass: HomeAssistant, remote) -> None:
    _, calls, _ = remote
    assert _remote_writes(calls) == []  # nothing heats: nothing to send
    await _heat(hass, "climate.living")  # 19 vs 18
    assert calls.last(REMOTE) == ("set_value", {"entity_id": REMOTE, "value": 18.0})


async def test_at_most_one_write_a_minute(hass: HomeAssistant, remote) -> None:
    _, calls, clock = remote
    await _heat(hass, "climate.living")
    clock.now += 10
    hass.states.async_set("sensor.living_temp", "18.2", {"device_class": "temperature"})
    await _tick(hass)
    assert _remote_writes(calls) == [18.0]
    clock.now += 60
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=70))
    await hass.async_block_till_done()
    assert _remote_writes(calls) == [18.0, 18.2]


async def test_follows_the_winner(hass: HomeAssistant, remote) -> None:
    _, calls, clock = remote
    await _heat(hass, "climate.living")  # 19 vs 18: gap 1
    clock.now += 61
    await _heat(hass, "climate.office")  # 18 vs 17: gap 1, living stays winner
    hass.states.async_set("sensor.office_temp", "16.0", {"device_class": "temperature"})  # gap 2
    await _tick(hass)
    assert calls.last(REMOTE)[1]["value"] == 16.0


async def test_unload_hands_the_thermostat_back(hass: HomeAssistant, remote) -> None:
    entry, calls, _ = remote
    await _heat(hass, "climate.living")
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert calls.last(REMOTE) == ("set_value", {"entity_id": REMOTE, "value": -1})


async def test_repair_while_control_is_off(hass: HomeAssistant, remote) -> None:
    entry, _, _ = remote
    issues = ir.async_get(hass)
    assert issues.async_get_issue(DOMAIN, remote_issue_id(entry.entry_id)) is None
    hass.states.async_set(CONTROL, "off", {"options": ["off", "rc200", "rc100", "rc100h"]})
    await hass.async_block_till_done()
    assert issues.async_get_issue(DOMAIN, remote_issue_id(entry.entry_id)) is not None
    hass.states.async_set(CONTROL, "rc200", {"options": ["off", "rc200", "rc100", "rc100h"]})
    await hass.async_block_till_done()
    assert issues.async_get_issue(DOMAIN, remote_issue_id(entry.entry_id)) is None


async def test_removing_the_system_removes_the_repair(hass: HomeAssistant, remote) -> None:
    entry, _, _ = remote
    hass.states.async_set(CONTROL, "OFF", {"options": ["OFF", "RC20"]})
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, remote_issue_id(entry.entry_id)) is not None
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, remote_issue_id(entry.entry_id)) is None


async def test_unavailable_input_is_left_alone(hass: HomeAssistant, remote) -> None:
    entry, calls, _ = remote
    hass.states.async_set(REMOTE, "unavailable")
    await _heat(hass, "climate.living")
    assert _remote_writes(calls) == []
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert _remote_writes(calls) == []


async def _minute_later(hass: HomeAssistant, clock: Clock) -> None:
    clock.now += 61
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=70))
    await hass.async_block_till_done()


async def test_sent_again_when_the_input_lost_it(hass: HomeAssistant, remote) -> None:
    _, calls, clock = remote
    attrs = {"min": -1, "max": 101, "step": 0.1}
    await _heat(hass, "climate.living")
    hass.states.async_set(REMOTE, "18.0", attrs)  # the input takes it over
    await _tick(hass)
    assert _remote_writes(calls) == [18.0]
    for lost in ("unavailable", "-1"):  # EMS-ESP restarts
        hass.states.async_set(REMOTE, lost, attrs)
        await _tick(hass)
    await _minute_later(hass, clock)
    assert _remote_writes(calls) == [18.0, 18.0]


async def test_heartbeat_sends_an_unchanged_value(hass: HomeAssistant, remote) -> None:
    _, calls, clock = remote
    await _heat(hass, "climate.living")
    hass.states.async_set(REMOTE, "18.0", {"min": -1, "max": 101, "step": 0.1})
    await _tick(hass)
    clock.now += 3600
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=61))
    await hass.async_block_till_done()
    assert _remote_writes(calls) == [18.0, 18.0]


@pytest.mark.parametrize("source_type", ["otgw", "switch"])
async def test_only_a_climate_heat_source_takes_it(hass: HomeAssistant, source_type: str) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={**REMOTE_SYSTEM, "heat_source_type": source_type})
    controller = HeatingController(hass, entry)
    assert controller.remote.temp_entity is None
    assert controller.remote.control_entity is None
    keys = {str(key) for key in heat_source_schema(source_type).schema}
    assert "heat_source_room_temperature" not in keys


def test_climate_setup_offers_it() -> None:
    keys = {str(key) for key in heat_source_schema("climate").schema}
    assert {"heat_source_room_temperature", "heat_source_control"} <= keys
