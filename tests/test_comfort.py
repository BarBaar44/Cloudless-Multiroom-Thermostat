"""Comfort times (#155): a "warm by" switch point starts its preset early."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cloudless_multiroom_thermostat.comfort import MARGIN_MIN, MAX_LEAD_MIN, lead_minutes
from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.schedule import ScheduleError, validate_point

from .test_integration import HALLWAY, LIVING, OFFICE, SYSTEM, _states
from .test_scheduler import _at, _call, _every_day, _pt, _room, _schedule

pytestmark = pytest.mark.v2_schedules

# Monday 23 November 2026, local time is UTC + 1
EARLY = datetime(2026, 11, 23, 3, 0, tzinfo=UTC)  # 04:00 local
SEVEN = datetime(2026, 11, 23, 6, 0, tzinfo=UTC)  # 07:00 local
MODEL = {"dead_min": 10.0, "tau_min": 60.0, "gain": 0.2}


def _by(time: str, preset: str) -> dict:
    return {"time": time, "preset": preset, "mode": "by"}


WEEK = _every_day(_pt("00:00", "eco"), _by("07:00", "warm"), _pt("22:00", "eco"))


# ------------------------------------------------------------- pure rules
def test_by_is_a_point_mode() -> None:
    assert validate_point(_by("07:00", "warm"), ["eco", "warm"])["mode"] == "by"
    with pytest.raises(ScheduleError, match="at or by"):
        validate_point({"time": "07:00", "preset": "warm", "mode": "soon"}, ["eco", "warm"])


def test_lead_from_the_heat_up_model() -> None:
    # Steady rise 0.2 x 30 = 6 °C; 3 °C takes the dead time plus about tau x ln 2
    lead = lead_minutes(MODEL, 3.0, 30.0)
    assert lead is not None
    assert 10 + 35 + MARGIN_MIN <= lead <= 10 + 50 + MARGIN_MIN
    assert lead_minutes(MODEL, 4.0, 30.0) > lead  # further to go: earlier
    assert lead_minutes(MODEL, 3.0, 40.0) < lead  # more flow: later
    assert lead_minutes(MODEL, 0.0, 30.0) == 0  # already warm
    assert lead_minutes(MODEL, 3.0, 0.0) is None  # no flow above the room
    assert lead_minutes(MODEL, 7.0, 30.0) is None  # never gets there


@pytest.fixture
async def early_house(hass: HomeAssistant, hass_storage, freezer):
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(EARLY)
    _states(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        subentries_data=[
            ConfigSubentryData(data=data, subentry_type="room", title=data["name"], unique_id=None)
            for data in (LIVING, OFFICE, HALLWAY)
        ],
    )
    entry.add_to_hass(hass)

    async def _fake_call(self, domain, service, data, key=None):
        return None

    with patch("custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call", _fake_call):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        yield entry


async def test_without_a_model_it_starts_the_fallback_time_early(hass: HomeAssistant, early_house, freezer) -> None:
    await _call(hass, "set_hvac_mode", "climate.living", hvac_mode="heat")
    await _schedule(hass, "climate.living", WEEK)
    living = _room(hass, "living")
    assert living["temperature"] == 15.0
    assert living["next_change"]["mode"] == "by"
    assert living["comfort"] == {
        "at": "2026-11-23T07:00:00+01:00",
        "preset": "warm",
        "starts": "2026-11-23T06:00:00+01:00",
        "minutes_early": 60,
        "learned": False,
        "why": "learning_off",
        "started": False,
    }
    await _at(hass, freezer, SEVEN - timedelta(minutes=61))
    assert _room(hass, "living")["temperature"] == 15.0
    await _at(hass, freezer, SEVEN - timedelta(minutes=60))
    living = _room(hass, "living")
    assert living["temperature"] == 19.0
    assert living["preset_mode"] == "warm"
    assert living["comfort"]["started"] is True
    assert living["decision"]["reason"] == "comfort_time"
    data = early_house.runtime_data.schedules.data
    assert data["comfort"] == {early_house.runtime_data.rooms[_rid(early_house)].room_id: SEVEN.isoformat()}
    # The switch point itself ends it
    await _at(hass, freezer, SEVEN)
    living = _room(hass, "living")
    assert living["temperature"] == 19.0
    assert living["comfort"] is None
    assert data["comfort"] == {}


async def test_the_room_setting_sets_the_fallback(hass: HomeAssistant, early_house, freezer) -> None:
    early_house.runtime_data.rooms[_rid(early_house)].config["comfort_fallback_minutes"] = 90
    await _schedule(hass, "climate.living", WEEK)
    assert _room(hass, "living")["comfort"]["starts"] == "2026-11-23T05:30:00+01:00"


async def test_a_learned_model_starts_as_late_as_it_can(hass: HomeAssistant, early_house, freezer) -> None:
    ctl = early_house.runtime_data
    calls: list[tuple] = []

    def _model(room_id, outdoor):
        calls.append((room_id, outdoor))
        return MODEL

    ctl.learning = _learning(comfort_inputs=lambda: (3.0, 48.0), heatup_model=_model)
    hass.states.async_set("sensor.living_temp", "16.0", {"device_class": "temperature"})
    await _schedule(hass, "climate.living", WEEK)
    comfort = _room(hass, "living")["comfort"]
    expected = lead_minutes(MODEL, 19.0 - 16.0, 48.0 - 16.0)
    assert comfort["learned"] is True
    assert comfort["why"] is None
    assert comfort["minutes_early"] == expected
    assert calls[-1] == (_rid(early_house), 3.0)
    # The room cools meanwhile: looked at again every 15 minutes, the start moves earlier
    hass.states.async_set("sensor.living_temp", "15.0", {"device_class": "temperature"})
    await _at(hass, freezer, EARLY + timedelta(minutes=15))
    later = _room(hass, "living")["comfort"]
    assert later["minutes_early"] == lead_minutes(MODEL, 4.0, 33.0) > expected
    # Once started it stays started, even when the room warms up quickly
    start = datetime.fromisoformat(later["starts"])
    await _at(hass, freezer, start.astimezone(UTC))
    assert _room(hass, "living")["temperature"] == 19.0
    hass.states.async_set("sensor.living_temp", "18.9", {"device_class": "temperature"})
    await _at(hass, freezer, start.astimezone(UTC) + timedelta(minutes=15))
    assert _room(hass, "living")["temperature"] == 19.0
    assert _room(hass, "living")["comfort"]["started"] is True


async def test_not_learned_and_too_slow(hass: HomeAssistant, early_house, freezer) -> None:
    ctl = early_house.runtime_data
    ctl.learning = _learning(comfort_inputs=lambda: (None, 48.0), heatup_model=lambda r, o: MODEL)
    await _schedule(hass, "climate.living", WEEK)
    assert _room(hass, "living")["comfort"]["why"] == "no_outdoor_or_flow_limit"
    ctl.learning = _learning(comfort_inputs=lambda: (3.0, 48.0), heatup_model=lambda r, o: None)
    ctl.scheduler.apply()
    assert ctl.scheduler.comfort.attributes(ctl.rooms[_rid(early_house)])["why"] == "not_learned_yet"
    slow = {"dead_min": 10.0, "tau_min": 600.0, "gain": 0.05}
    ctl.learning = _learning(comfort_inputs=lambda: (3.0, 48.0), heatup_model=lambda r, o: slow)
    ctl.scheduler.apply()
    comfort = ctl.scheduler.comfort.attributes(ctl.rooms[_rid(early_house)])
    assert (comfort["why"], comfort["minutes_early"], comfort["learned"]) == ("too_slow", MAX_LEAD_MIN, True)


async def test_no_early_start_to_a_cooler_preset_or_with_an_override(hass: HomeAssistant, early_house, freezer) -> None:
    cooler = _every_day(_pt("00:00", "warm"), _by("07:00", "eco"))
    await _schedule(hass, "climate.living", cooler)
    assert _room(hass, "living")["comfort"] is None
    await _schedule(hass, "climate.living", WEEK)
    assert _room(hass, "living")["comfort"] is not None
    await hass.services.async_call(
        "climate", "set_temperature", {"entity_id": "climate.living", "temperature": 17.0}, blocking=True
    )
    await hass.async_block_till_done()
    assert _room(hass, "living")["comfort"] is None
    await _at(hass, freezer, SEVEN - timedelta(minutes=30))
    assert _room(hass, "living")["temperature"] == 17.0  # the override wins until the switch point


def _learning(**kw) -> SimpleNamespace:
    """Stands in for the learning runner: only what comfort times read, and a stop for unload."""

    async def _stop() -> None:
        return None

    return SimpleNamespace(
        async_stop=_stop,
        early_stop=lambda _room_id: 0.0,
        excess_missing=lambda: ["learn_flame"],
        excess_needed=lambda _r: False,
        excess_alert=lambda _r, _s: None,
        **kw,
    )


def _rid(entry) -> str:
    return next(s.subentry_id for s in entry.subentries.values() if s.title == "Living")
