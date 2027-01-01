"""Heating curve applied (#75): the flow limit follows the outdoor temperature per band."""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.cloudless_multiroom_thermostat.learning import curve_apply

from .test_learning import EXP, _calls_noop, _no_device_writes, _setup, _tmp_config_dir  # noqa: F401

CURVE = {
    **EXP,
    "learn_max_ch": "number.max_flow",
    "learn_curve": True,
    "learn_curve_below_0": 50.0,
    "learn_curve_0_8": 45.0,
}


# ------------------------------------------------------------- pure rules
def test_mean_of_the_last_three_hours() -> None:
    now = 100_000.0
    samples = [(now - 4 * 3600, 20.0), (now - 2 * 3600, 4.0), (now, 6.0)]
    kept = curve_apply.prune(samples, now)
    assert kept == samples[1:]
    assert curve_apply.mean_outdoor(kept) == 5.0
    assert curve_apply.mean_outdoor([]) is None


def test_your_value_beats_the_learned_one() -> None:
    mine = {"0_8": 45.0, "8_15": None}
    learned = {"0_8": 41.0, "8_15": 38.5}
    assert curve_apply.choose("0_8", mine, learned) == (45.0, "set")
    assert curve_apply.choose("8_15", mine, learned) == (38.5, "learned")
    assert curve_apply.choose("below_0", mine, learned) == (45.0, "fallback")
    assert curve_apply.learned_limits(None) == {}
    assert curve_apply.learned_limits({"bands": {"0_8": {"suggested": 41.0}}}) == {"0_8": 41.0}


@pytest.mark.parametrize(
    ("kw", "expected"),
    [
        ({"writable": False}, curve_apply.NOT_WRITABLE),
        ({"outdoor": None}, curve_apply.NO_OUTDOOR),
        ({"wanted": None}, curve_apply.NO_VALUE),
        ({"current": 45.2}, curve_apply.AT_VALUE),
        ({"episode": True}, curve_apply.WAITING),
        ({"available": False}, curve_apply.UNAVAILABLE),
        ({"written": 45.0, "current": 45.5}, curve_apply.AT_VALUE),
        ({"written": 45.0, "current": None}, curve_apply.AT_VALUE),
        ({"written": 45.0, "current": 40.0}, None),
        ({"written": 42.0, "current": 45.5}, None),
        ({}, None),
    ],
)
def test_status(kw, expected) -> None:
    args = {"writable": True, "outdoor": 4.0, "wanted": 45.0, "current": 40.0, "episode": False} | kw
    assert curve_apply.status(**args) == expected


# ------------------------------------------------------------ in the house
def _number(hass: HomeAssistant) -> list[ServiceCall]:
    hass.states.async_set("number.max_flow", "40.0", {"min": 25, "max": 80, "step": 0.5})
    calls: list[ServiceCall] = []

    async def _set(call: ServiceCall) -> None:
        calls.append(call)
        hass.states.async_set("number.max_flow", str(call.data["value"]), {"min": 25, "max": 80, "step": 0.5})

    hass.services.async_register("number", "set_value", _set)
    return calls


async def test_the_limit_follows_the_band(hass: HomeAssistant) -> None:
    calls = _number(hass)
    entry = await _setup(hass, CURVE)
    runner = entry.runtime_data.learning
    await runner._async_curve_tick()  # outdoor 6 °C: band 0 to 8, your 45
    assert [c.data["value"] for c in calls] == [45.0]
    sensor = hass.states.get("sensor.heating_heating_curve_flow_limit")
    assert sensor.state == "45.0"
    assert sensor.attributes["source"] == "set"
    assert sensor.attributes["status"] == "changed"
    assert sensor.attributes["last_change"]["from"] == 40.0
    # Same band: nothing more
    await runner._async_curve_tick()
    assert len(calls) == 1
    assert hass.states.get("sensor.heating_heating_curve_flow_limit").attributes["status"] == "at_value"
    # 8 to 15 °C: not set, learned 38.5; the 3 hour mean moves slowly, so look later
    hass.states.async_set("sensor.outdoor", "12.0")
    runner.curve_learned = {"8_15": 38.5}
    runner._curve_samples = []  # as if 3 hours passed
    # A warm-up or top-up runs: the change waits for it
    runner._episode = {"room_id": None}
    await runner._async_curve_tick(dt_util.utcnow() + timedelta(hours=3))
    assert len(calls) == 1
    assert hass.states.get("sensor.heating_heating_curve_flow_limit").attributes["status"] == "waiting_for_episode"
    runner._episode = None
    await runner._async_curve_tick(dt_util.utcnow() + timedelta(hours=3, minutes=1))
    assert [c.data["value"] for c in calls] == [45.0, 38.5]
    assert hass.states.get("sensor.heating_heating_curve_flow_limit").attributes["source"] == "learned"
    # Above 15 °C: neither, back to the highest known value (#563)
    hass.states.async_set("sensor.outdoor", "18.0")
    runner._curve_samples = []
    await runner._async_curve_tick()
    assert [c.data["value"] for c in calls] == [45.0, 38.5, 50.0]
    assert hass.states.get("sensor.heating_heating_curve_flow_limit").attributes["source"] == "fallback"


async def test_a_sensor_as_flow_limit_is_not_written(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.max_flow", "40.0")
    entry = await _setup(hass, {**CURVE, "learn_max_ch": "sensor.max_flow"})
    await entry.runtime_data.learning._async_curve_tick()
    state = hass.states.get("sensor.heating_heating_curve_flow_limit")
    assert state.attributes["status"] == "flow_limit_not_writable"


async def test_off_means_no_sensor_and_no_writes(hass: HomeAssistant) -> None:
    calls = _number(hass)
    entry = await _setup(hass, {**CURVE, "learn_curve": False})
    await entry.runtime_data.learning._async_curve_tick()
    assert calls == []
    assert hass.states.get("sensor.heating_heating_curve_flow_limit") is None
    assert not [
        e
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.unique_id.endswith("_learn_flow_limit_curve")
    ]


# ------------------------------------------------- when in doubt, warm (#563)
def test_a_colder_band_is_never_lower() -> None:
    learned = {"0_8": 34.0, "8_15": 38.0}
    assert curve_apply.choose("0_8", {}, learned) == (38.0, "learned")
    assert curve_apply.choose("below_0", {}, learned, 60.0) == (60.0, "fallback")
    assert curve_apply.choose("below_0", {}, learned, 30.0) == (38.0, "fallback")
    assert curve_apply.choose("below_0", {}, {}, 60.0) == (None, None)
    # A warm-up fell short at 38: not trusted there and colder, until learned higher
    assert curve_apply.choose("0_8", {}, learned, 60.0, {"8_15": 38.0}) == (60.0, "fallback")
    assert curve_apply.choose("8_15", {}, learned, 60.0, {"0_8": 38.0}) == (38.0, "learned")
    assert curve_apply.choose("8_15", {}, {"8_15": 40.0}, 60.0, {"8_15": 38.0}) == (40.0, "learned")


@pytest.mark.parametrize(
    ("kw", "expected"),
    [
        ({}, 34.0),
        ({"invalid_reasons": ["other_room", "target_not_reached"]}, 34.0),
        ({"invalid_reasons": []}, None),
        ({"invalid_reasons": ["target_not_reached", "hot_water"]}, None),
        ({"kind": "top_up"}, None),
        ({"end": "2026-12-28T07:00:00+00:00"}, None),
    ],
)
def test_missed_limit(kw, expected) -> None:
    record = {
        "kind": "warm_up",
        "start": "2026-12-28T06:00:00+00:00",
        "end": "2026-12-28T10:00:00+00:00",
        "invalid_reasons": ["target_not_reached"],
        "max_ch": 34.0,
    } | kw
    assert curve_apply.missed_limit(record) == expected


def test_misses_expire() -> None:
    missed = {"0_8": {"limit": 34.0, "at": 0.0}}
    assert curve_apply.current_misses(missed, 86400.0) == {"0_8": 34.0}
    assert curve_apply.current_misses(missed, 8 * 86400.0) == {}


async def test_a_missed_warm_up_and_switching_off_go_back(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _number(hass)
    entry = await _setup(hass, {**CURVE, "learn_curve_0_8": None, "learn_curve_below_0": None})
    runner = entry.runtime_data.learning
    runner.curve_learned = {"0_8": 34.0}
    await runner._async_curve_tick()
    assert [c.data["value"] for c in calls] == [34.0]
    record = {
        "kind": "warm_up",
        "start": "2026-12-28T06:00:00+00:00",
        "end": "2026-12-28T10:00:00+00:00",
        "invalid_reasons": ["target_not_reached"],
        "max_ch": 34.0,
        "outdoor_band": "0_8",
    }
    await runner._async_curve_missed(record)
    await runner._async_curve_tick()
    assert [c.data["value"] for c in calls] == [34.0, 40.0]  # the 40 from before the curve
    runner._curve_state = {**runner._curve_state, "missed": {}}
    await runner._async_curve_tick()
    assert calls[-1].data["value"] == 34.0
    # Switched off: the limit from before comes back, once
    monkeypatch.setattr(runner, "_curve_on", lambda: False)  # the option switched off
    await runner._async_curve_tick()
    await runner._async_curve_tick()
    assert [c.data["value"] for c in calls] == [34.0, 40.0, 34.0, 40.0]
    assert runner._curve_state == {}


async def test_switching_off_keeps_a_limit_set_by_hand(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _number(hass)
    entry = await _setup(hass, CURVE)
    runner = entry.runtime_data.learning
    await runner._async_curve_tick()
    hass.states.async_set("number.max_flow", "55.0")
    monkeypatch.setattr(runner, "_curve_on", lambda: False)  # the option switched off
    await runner._async_curve_tick()
    assert len(calls) == 1
    assert runner._curve_state == {}


async def test_a_rounded_or_unavailable_limit_is_not_sent_again(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _number(hass)
    entry = await _setup(hass, {**CURVE, "learn_curve_0_8": 45.5})
    runner = entry.runtime_data.learning
    await runner._async_curve_tick()
    hass.states.async_set("number.max_flow", "46.0")  # the boiler takes whole degrees
    await runner._async_curve_tick()
    hass.states.async_set("number.max_flow", "unavailable")
    await runner._async_curve_tick()
    assert [c.data["value"] for c in calls] == [45.5]
    sensor = hass.states.get("sensor.heating_heating_curve_flow_limit")
    assert sensor.attributes["status"] == "flow_limit_unavailable"
    # Switching off still knows the rounded value is the curve's own, not set by hand
    hass.states.async_set("number.max_flow", "46.0")
    monkeypatch.setattr(runner, "_curve_on", lambda: False)
    await runner._async_curve_tick()
    assert [c.data["value"] for c in calls] == [45.5, 40.0]
