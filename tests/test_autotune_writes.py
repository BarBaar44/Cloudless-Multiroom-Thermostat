"""Automatic PID changes stay checked: interrupted writes, abandoned probes, one writer (#566)."""

from __future__ import annotations

import asyncio
from unittest.mock import PropertyMock, patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.cloudless_multiroom_thermostat.learning import autotune, store

from .test_learning import EXP, _setup

NOW = "2026-11-10T08:00:00+01:00"


def _numbers(hass: HomeAssistant, ki: float) -> list[float]:
    """A number.set_value service; the values written."""
    written: list[float] = []

    async def set_value(call):
        if call.data["entity_id"] != "number.ki":
            return  # the TRVs use the same service
        written.append(call.data["value"])
        hass.states.async_set(call.data["entity_id"], str(call.data["value"]), {"step": 0.0001})

    hass.services.async_register("number", "set_value", set_value)
    hass.states.async_set("number.ki", str(ki), {"step": 0.0001})
    return written


async def _runner(hass: HomeAssistant, **options):
    entry = await _setup(hass, {**EXP, "learn_auto_apply": True, "learn_room": None, **options})
    await hass.async_block_till_done()
    return entry.runtime_data.learning


def _pending(runner, **extra) -> dict:
    return {
        "param": "ki",
        "old": 0.003,
        "new": 0.0033,
        "params_after": {"kp": 0.7, "ki": 0.0033, "kd": 0.0},
        "room_id": runner.room.room_id,
        "room_name": runner.room.name,
        "band": "0_8",
        "max_ch": None,
        "schema": 2,
        "verdict": "overshoot",
        "before": {"overshoot": 0.8},
        "at": NOW,
        **extra,
    }


def _other_room(runner) -> str:
    return next(r for r in runner.ctl.rooms if r != runner.room.room_id)


def _store(runner, **auto) -> None:
    store.write_state(runner.f_state, {"auto": {"log": [], **auto}})


def _auto(runner) -> dict:
    return store.read_state(runner.f_state)["auto"]


def _write(runner, action="apply", old=0.003, value=0.0033) -> dict:
    return {"action": action, "param": "ki", "old": old, "value": value, "room_id": runner.room.room_id}


async def test_the_plan_is_saved_before_the_value_is_written(hass: HomeAssistant) -> None:
    runner = await _runner(hass)
    _numbers(hass, 0.003)
    seen = []

    async def write(name, value, room_id=None, flow=None):
        seen.append(_auto(runner))
        return True

    action = {"action": "apply", "param": "ki", "value": 0.0033, "old": 0.003, "why": "test"}
    state: dict = {}
    with patch.object(runner, "_async_write_param", write):
        await runner._async_change(state, action, {"pending": _pending(runner), "log": []}, None, NOW, False)
    assert seen[0]["write"]["value"] == 0.0033
    assert seen[0]["pending"]["param"] == "ki"
    assert "write" not in _auto(runner)


async def test_nothing_is_written_when_the_plan_cannot_be_saved(hass: HomeAssistant) -> None:
    runner = await _runner(hass)
    written = _numbers(hass, 0.003)
    action = {"action": "apply", "param": "ki", "value": 0.0033, "old": 0.003, "why": "test"}
    state: dict = {}
    with patch.object(store, "write_state", side_effect=OSError("full")):
        await runner._async_change(state, action, {"pending": _pending(runner), "log": []}, None, NOW, False)
    assert written == []
    assert state["auto"] == {}


@pytest.mark.parametrize(
    ("ki", "action", "written", "pending"),
    [
        (0.0033, "apply", [], True),  # the write happened: the check goes on
        (0.003, "apply", [], False),  # it did not: nothing to check
        (0.004, "apply", [], True),  # changed by hand: decide() drops it after the next warm-up
        (0.003, "revert", [], False),  # already back
        (0.0033, "revert", [0.003], False),  # not yet: finish putting it back
    ],
)
async def test_an_interrupted_write_is_settled_after_a_restart(
    hass: HomeAssistant, ki: float, action: str, written: list, pending: bool
) -> None:
    runner = await _runner(hass)
    seen = _numbers(hass, ki)
    await hass.async_block_till_done()
    if action == "revert":
        _store(runner, pending=None, write=_write(runner, "revert", old=0.0033, value=0.003))
    else:
        _store(runner, pending=_pending(runner), write=_write(runner))
    await runner._async_check_pid()
    await hass.async_block_till_done()
    assert seen == written
    assert "write" not in _auto(runner)
    assert bool(_auto(runner).get("pending")) is pending


async def test_an_interrupted_write_waits_for_a_reading(hass: HomeAssistant) -> None:
    runner = await _runner(hass)
    _numbers(hass, 0.003)
    hass.states.async_set("number.ki", "unavailable")
    await hass.async_block_till_done()
    _store(runner, pending=_pending(runner), write=_write(runner))
    state = store.read_state(runner.f_state)
    assert await runner._async_settle(state)
    assert _auto(runner)["write"]


async def test_probe_is_put_back_when_the_option_is_off(hass: HomeAssistant) -> None:
    runner = await _runner(hass, learn_auto_apply=False)
    written = _numbers(hass, 0.0033)
    await hass.async_block_till_done()
    _store(runner, pending=_pending(runner, probe="up", verdict=None))
    await runner._async_check_pid()
    assert written == [0.003]
    assert _auto(runner)["pending"] is None
    assert _auto(runner)["log"][-1]["why"] == "Apply PID advice automatically is off"


async def test_advised_change_stays_when_the_option_is_off(hass: HomeAssistant) -> None:
    runner = await _runner(hass, learn_auto_apply=False)
    written = _numbers(hass, 0.0033)
    await hass.async_block_till_done()
    _store(runner, pending=_pending(runner))
    await runner._async_check_pid()
    assert written == []
    assert _auto(runner)["pending"]


async def test_probe_is_put_back_when_another_room_is_followed(hass: HomeAssistant) -> None:
    runner = await _runner(hass)
    written = _numbers(hass, 0.0033)
    await hass.async_block_till_done()
    _store(runner, pending=_pending(runner, probe="up", verdict=None, room_id=_other_room(runner)))
    await runner._async_check_pid()
    assert written == [0.003]
    assert _auto(runner)["log"][-1]["why"] == "another room is followed"


async def test_probe_changed_by_hand_is_not_put_back(hass: HomeAssistant) -> None:
    runner = await _runner(hass, learn_auto_apply=False)
    written = _numbers(hass, 0.005)
    await hass.async_block_till_done()
    _store(runner, pending=_pending(runner, probe="up", verdict=None))
    await runner._async_check_pid()
    assert written == []
    assert _auto(runner)["log"][-1]["action"] == "dropped"


async def test_check_is_finished_on_its_own_room(hass: HomeAssistant) -> None:
    runner = await _runner(hass)
    _numbers(hass, 0.0033)
    other = _other_room(runner)
    state = {"auto": {"pending": _pending(runner, room_id=other, room_name=runner.ctl.rooms[other].name), "log": []}}
    with patch.object(autotune, "decide", wraps=autotune.decide) as decide:
        await runner._async_autotune([], runner._params(), None, state)
    assert decide.call_args.kwargs["room_id"] == other
    assert decide.call_args.kwargs["probe"] is False


async def test_boiler_check_waits_for_the_other_writer(hass: HomeAssistant) -> None:
    runner = await _runner(hass, learn_max_ch="number.max_ch")
    hass.states.async_set("number.max_ch", "40")
    await hass.async_block_till_done()
    async with runner._state_lock:
        task = hass.async_create_task(runner.async_check_boiler())
        await asyncio.sleep(0.05)
        _store(runner, pending=_pending(runner))
    await task
    saved = store.read_state(runner.f_state)
    assert saved["auto"]["pending"]
    assert saved["boiler"]["max_ch"] == 40.0


async def test_probe_is_put_back_when_the_learning_features_are_switched_off(hass: HomeAssistant) -> None:
    runner = await _runner(hass)
    written = _numbers(hass, 0.0033)
    await hass.async_block_till_done()
    _store(runner, pending=_pending(runner, probe="up", verdict=None))
    entry = runner.ctl.entry
    hass.config_entries.async_update_entry(entry, options={**entry.options, "learning": False})
    await hass.async_block_till_done()
    assert entry.runtime_data.learning is None
    assert written == [0.003]
    assert _auto(runner)["log"][-1]["why"] == "the learning features are off"


async def test_probe_waits_for_a_reading_with_the_learning_features_off(hass: HomeAssistant) -> None:
    runner = await _runner(hass)
    written = _numbers(hass, 0.0033)
    hass.states.async_set("number.ki", "unavailable")
    await hass.async_block_till_done()
    _store(runner, pending=_pending(runner, probe="up", verdict=None))
    entry = runner.ctl.entry
    hass.config_entries.async_update_entry(entry, options={**entry.options, "learning": False})
    await hass.async_block_till_done()
    assert written == []
    hass.states.async_set("number.ki", "0.0033", {"step": 0.0001})
    await hass.async_block_till_done()
    assert written == [0.003]


async def test_probe_in_the_integrations_pid_is_put_back_there_when_flow_is_off(hass: HomeAssistant) -> None:
    runner = await _runner(hass)
    written = _numbers(hass, 0.003)
    await hass.async_block_till_done()
    kp, ki, kd = runner.ctl.flow.gains(runner.room)
    _store(
        runner,
        pending=_pending(
            runner,
            probe="up",
            verdict=None,
            flow=True,
            param="kp",
            old=kp - 1,
            new=kp,
            params_after={"kp": kp, "ki": ki, "kd": kd},
        ),
    )
    await runner._async_check_pid()
    await hass.async_block_till_done()
    assert runner.ctl.flow.gains(runner.room)[0] == kp - 1
    assert written == []
    assert _auto(runner)["log"][-1]["why"] == "Flow from the integration was switched"


async def test_probe_on_the_thermostats_numbers_is_put_back_there_when_flow_is_on(hass: HomeAssistant) -> None:
    runner = await _runner(hass)
    written = _numbers(hass, 0.0033)
    await hass.async_block_till_done()
    _store(runner, pending=_pending(runner, probe="up", verdict=None, flow=False))
    with patch.object(type(runner), "_flow", new_callable=PropertyMock, return_value=True):
        await runner._async_check_pid()
    assert written == [0.003]
