"""Writes to the TRV external temperature inputs are held back (#525)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN

from .test_integration import LIVING, SYSTEM, _states, fake_clock

INPUT = "number.trv_living_ext"


class Trv:
    """A number.set_value that can answer at once, late or with an error."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.sent: list[float] = []
        self.answer = asyncio.Event()
        self.answer.set()
        self.error: Exception | None = None

    async def set_value(self, call: ServiceCall) -> None:
        self.sent.append(call.data["value"])
        await self.answer.wait()
        if self.error:
            raise self.error
        state = self.hass.states.get(INPUT)
        self.hass.states.async_set(INPUT, str(call.data["value"]), state.attributes)


class House:
    def __init__(self, hass: HomeAssistant, entry: MockConfigEntry, trv: Trv, clock: dict[str, Any]) -> None:
        self.hass, self.entry, self.trv, self.clock = hass, entry, trv, clock
        self.elapsed = 0.0

    async def room_reads(self, value: float) -> None:
        self.hass.states.async_set("sensor.living_temp", str(value), {"device_class": "temperature"})
        await self.hass.async_block_till_done()

    async def wait(self, seconds: float) -> None:
        self.clock["now"] += seconds
        self.elapsed += seconds
        async_fire_time_changed(self.hass, dt_util.utcnow() + timedelta(seconds=self.elapsed))
        await self.hass.async_block_till_done()


@pytest.fixture
async def house(hass: HomeAssistant) -> AsyncIterator[House]:
    _states(hass)
    trv = Trv(hass)
    hass.services.async_register("number", "set_value", trv.set_value)
    clock = fake_clock()
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Cloudless",
        data=SYSTEM,
        subentries_data=[ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None)],
    )
    entry.add_to_hass(hass)
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        yield House(hass, entry, trv, clock)


async def test_changes_within_five_minutes_become_one_write_of_the_latest(house: House) -> None:
    assert house.trv.sent == [18.0]  # startup does not wait
    await house.room_reads(18.1)
    await house.room_reads(18.2)
    await house.wait(299)
    assert house.trv.sent == [18.0]
    await house.wait(2)
    assert house.trv.sent == [18.0, 18.2]


async def test_nothing_is_sent_when_the_room_is_back_where_it_was(house: House) -> None:
    await house.room_reads(18.1)
    await house.room_reads(18.0)
    await house.wait(301)
    assert house.trv.sent == [18.0]


async def test_one_write_in_flight_per_input(house: House) -> None:
    house.trv.answer.clear()
    await house.wait(301)
    await house.room_reads(18.1)
    # Only the write limit's clock moves: firing timers would also time the write out
    house.clock["now"] += 301
    await house.room_reads(18.3)
    await house.entry.runtime_data._async_heartbeat(None)  # does not skip a pending write
    assert house.trv.sent == [18.0, 18.1]
    house.trv.answer.set()
    await house.wait(1)
    assert house.trv.sent == [18.0, 18.1, 18.3]


async def test_a_failed_write_is_logged_as_a_warning_and_tried_again(
    house: House, caplog: pytest.LogCaptureFixture
) -> None:
    house.trv.error = TimeoutError()
    await house.wait(301)
    await house.room_reads(18.1)
    assert f"Writing 18.1 to {INPUT} failed: TimeoutError" in caplog.text
    assert "Error executing service" not in caplog.text
    house.trv.error = None
    await house.wait(301)
    assert house.trv.sent == [18.0, 18.1, 18.1]


async def test_the_heartbeat_does_not_wait(house: House) -> None:
    await house.room_reads(18.1)
    await house.entry.runtime_data._async_heartbeat(None)
    await house.hass.async_block_till_done()
    assert house.trv.sent == [18.0, 18.1]
    await house.wait(301)  # the waiting write went with it
    assert house.trv.sent == [18.0, 18.1]


async def test_unloading_drops_the_waiting_write(house: House) -> None:
    await house.room_reads(18.1)
    assert await house.hass.config_entries.async_unload(house.entry.entry_id)
    await house.wait(301)
    assert house.trv.sent == [18.0]
