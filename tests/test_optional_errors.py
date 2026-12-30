"""Design rule 1 (#558): an error in an optional part, a room or a TRV leaves the rest working."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from custom_components.cloudless_multiroom_thermostat.control.trvs import TrvControl
from custom_components.cloudless_multiroom_thermostat.controller import HeatingController

from . import test_integration, test_scheduler
from .test_integration import _heat, _tick

setup = test_integration.setup
house = test_scheduler.house

PKG = "custom_components.cloudless_multiroom_thermostat"


def _boom(*_args, **_kwargs):
    raise RuntimeError("boom")


@pytest.mark.parametrize(
    "target",
    [
        "control.excess.ExcessHeat.plan",
        "control.valves.ValveControl.all_closed",
        "control.valves.ValveControl.exercise_step",
        "control.pumps.PumpControl.sync",
        "control.remote_temp.RemoteTemperature.sync",
        "controller.HeatingController.early_stop",
    ],
)
async def test_heat_source_is_written_when_a_part_fails(hass: HomeAssistant, setup, caplog, target) -> None:
    _entry, calls = setup
    with patch(f"{PKG}.{target}", _boom):
        await _heat(hass, "climate.living")
    assert calls.last("climate.boiler")[1]["temperature"] == 19.0
    assert "failed; the rest carries on without it" in caplog.text


async def test_one_trv_failing_keeps_the_others_and_the_heat_source(hass: HomeAssistant, setup) -> None:
    _entry, calls = setup
    real = TrvControl.sync

    async def _sync(self, entity_id, *args):
        if entity_id == "climate.trv_living":
            _boom()
        await real(self, entity_id, *args)

    calls.clear()
    with patch.object(TrvControl, "sync", _sync):
        await _heat(hass, "climate.office")
    assert calls.last("climate.trv_office") is not None
    assert calls.last("climate.boiler") is not None


async def test_one_room_failing_keeps_the_others(hass: HomeAssistant, setup) -> None:
    _entry, calls = setup
    real = HeatingController.effective_target

    def _target(self, room):
        if room.name == "Living":
            _boom()
        return real(self, room)

    with patch.object(HeatingController, "effective_target", _target):
        await _heat(hass, "climate.office")
    assert calls.last("climate.boiler")[1]["temperature"] == 18.0


@pytest.mark.v2_schedules
@pytest.mark.parametrize("target", ["sun.SunAssist.hold_for", "comfort.ComfortTimes.early", "sun.SunAssist.moments"])
async def test_schedules_go_on_when_an_extra_fails(hass: HomeAssistant, house, target) -> None:
    await test_scheduler._schedule(
        hass, "climate.living", test_scheduler._every_day(test_scheduler._pt("00:00", "warm"))
    )
    scheduler = house.runtime_data.scheduler
    with patch(f"{PKG}.{target}", _boom):
        scheduler.apply()
    assert test_scheduler._room(hass, "living")["temperature"] == 19.0
    assert scheduler._timer is not None


@pytest.mark.v2_schedules
async def test_a_failing_schedule_is_tried_again(hass: HomeAssistant, house) -> None:
    scheduler = house.runtime_data.scheduler
    with patch(f"{PKG}.scheduler.Scheduler._apply_room", _boom):
        scheduler.apply()
    assert scheduler._timer is not None


async def test_a_setup_that_fails_halfway_leaves_nothing_running(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    started: list[HeatingController] = []
    real = HeatingController.async_start

    async def _start(self):
        await real(self)
        started.append(self)
        _boom()

    with patch.object(HeatingController, "async_start", _start):
        await hass.config_entries.async_reload(entry.entry_id)
        await _tick(hass)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert started[0]._stopping
    assert not started[0]._unsubs


async def test_unload_stops_the_controller_when_an_optional_part_fails(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    controller = entry.runtime_data

    async def _stop():
        _boom()

    controller.learning = SimpleNamespace(async_stop=_stop, early_stop=lambda _room: 0.0)
    with patch.object(controller.switches, "release", _stop):
        assert await hass.config_entries.async_unload(entry.entry_id)
    assert controller._stopping
