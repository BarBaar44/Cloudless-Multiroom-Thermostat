"""Apply PID advice automatically, over weeks, on the simulated house.

The house model of dev/ heats Living every morning from Eco to Warm (switch
point 07:00). The learning features judge each warm-up and, with "Apply PID
advice automatically" on, write Kp or Ki through number.set_value, the way
they write to the numbers of thermostat.yaml. The model's PID uses whatever
the numbers say, so every change acts on the next warm-ups. The tests check
the loop settles: changes are judged and kept or reverted, the values stay
inside the limits, and the writes stop instead of walking on forever.

Slow (a simulated day takes about 10 seconds), so these run weekly and on
demand (.github/workflows/weekly.yaml), not on every PR:
pytest -m slow tests/test_sim_autotune.py
"""

from __future__ import annotations

from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall

from custom_components.cloudless_multiroom_thermostat.experimental import store, tuner_core

from .test_sim_house import FLOW_LIMIT, SimHouse, _scheduled_sim, fake_devices  # noqa: F401

pytestmark = [pytest.mark.slow, pytest.mark.v2_schedules]

OPTIONS = {
    "experimental": True,
    "exp_outdoor": "sensor.outdoor",
    "exp_gas": "sensor.gas",
    "exp_flame": "binary_sensor.flame",
    "exp_dhw": "binary_sensor.dhw",
    "exp_ch_active": "binary_sensor.ch_active",
    "exp_people": "zone.home",
    "exp_kp": "number.kp",
    "exp_ki": "number.ki",
    "exp_kd": "number.kd",
    "exp_max_ch": "sensor.max_ch",
    "exp_auto_apply": True,
}
NUMBER_ATTRS = {
    "number.kp": {"min": 0, "max": 6, "step": 0.01},
    "number.ki": {"min": 0, "max": 0.1, "step": 0.0001},
    "number.kd": {"min": 0, "max": 8000, "step": 1},
}
KP, KI = 1.75, 0.0075  # thermostat.yaml defaults, also the model's
KP_UP, KP_DOWN = 1.92, 1.58  # 10 % up and down, on the number's 0.01 step


async def _autotune_sim(
    hass: HomeAssistant, devices: dict, freezer: FrozenDateTimeFactory, living_heat_rate: float
) -> tuple[SimHouse, Any, list[tuple[int, str, float]]]:
    """The scheduled house with the learning features and Apply PID advice automatically on, following Living.

    Returns the house, the entry and every write to the PID numbers as (sim minute, entity, value).
    """
    hass.states.async_set("sensor.max_ch", str(FLOW_LIMIT))  # the flow limit the PID output is scaled to
    house, entry = await _scheduled_sim(hass, devices, freezer, OPTIONS)
    living_id = next(s.subentry_id for s in entry.subentries.values() if s.title == "Living")
    hass.config_entries.async_update_entry(entry, options={**entry.options, "exp_room": living_id})
    await hass.async_block_till_done()
    house.rooms["living"].heat_rate = living_heat_rate
    writes: list[tuple[int, str, float]] = []
    pid = house.house.pid

    async def _set_value(call: ServiceCall) -> None:
        entity_id, value = call.data["entity_id"], float(call.data["value"])
        writes.append((house.minute, entity_id, value))
        setattr(pid, entity_id.removeprefix("number."), value)  # the firmware takes the new value
        hass.states.async_set(entity_id, str(value), NUMBER_ATTRS[entity_id])

    hass.services.async_register("number", "set_value", _set_value)
    for entity_id, attrs in NUMBER_ATTRS.items():
        hass.states.async_set(entity_id, str(getattr(pid, entity_id.removeprefix("number."))), attrs)
    return house, entry, writes


def _auto_state(entry: Any) -> dict[str, Any]:
    return store.read_state(entry.runtime_data.experimental.f_state)["auto"]


def _in_limits(house: SimHouse) -> bool:
    low_kp, high_kp = tuner_core.limits("kp", FLOW_LIMIT)
    low_ki, high_ki = tuner_core.limits("ki", FLOW_LIMIT)
    return low_kp <= house.house.pid.kp <= high_kp and low_ki <= house.house.pid.ki <= high_ki


async def test_a_room_on_target_is_probed_and_its_values_confirmed(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    """Warm-ups on target get no advice, so the probe tries Kp up and down; neither helps, the values stay."""
    house, entry, writes = await _autotune_sim(hass, fake_devices, freezer, living_heat_rate=6.0)
    await house.run(freezer, 17 * 24 * 60)
    actions = [(e["action"], e["new"]) for e in _auto_state(entry)["log"]]
    assert actions == [
        ("probe", KP_UP),
        ("reverted", KP),
        ("probe", KP_DOWN),
        ("reverted", KP),
        ("optimum", KP),
    ]
    optimum = _auto_state(entry)["optimum"]
    assert len(optimum) == 1
    assert optimum[0]["band"] == "0_8"
    assert optimum[0]["params"]["kp"] == KP
    assert house.house.pid.kp == KP
    assert house.house.pid.ki == KI
    assert _in_limits(house)

    # Settled: a confirmed optimum is not probed again
    settled_at = house.minute
    await house.run(freezer, 5 * 24 * 60)
    assert [w for w in writes if w[0] > settled_at] == []
    assert _auto_state(entry)["pending"] is None
    episodes = store.read_episodes(entry.runtime_data.experimental.f_episodes)
    assert len(episodes) == 22
    assert all(tuner_core.verdict(e) is None for e in episodes[1:])


async def test_a_change_that_does_not_help_is_reverted_and_never_tried_again(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    """A room the boiler can't warm up within an hour: slow, so Kp goes up, which can't help a flow-limited room."""
    house, entry, writes = await _autotune_sim(hass, fake_devices, freezer, living_heat_rate=1.5)
    await house.run(freezer, 4 * 24 * 60)
    state = _auto_state(entry)
    assert [(e["action"], e["param"], e["new"]) for e in state["log"]] == [
        ("applied", "kp", KP_UP),
        ("reverted", "kp", KP),
    ]
    assert state["reverted"] == [{"param": "kp", "old": KP, "new": KP_UP}]
    assert [(w[1], w[2]) for w in writes] == [("number.kp", KP_UP), ("number.kp", KP)]
    assert house.house.pid.kp == KP

    # Settled: the advice stays "slow", but the reverted change is not applied again
    reverted_at = house.minute
    await house.run(freezer, 4 * 24 * 60)
    assert [w for w in writes if w[0] > reverted_at] == []
    episodes = store.read_episodes(entry.runtime_data.experimental.f_episodes)
    assert tuner_core.verdict(episodes[-1]) == "slow"
    assert _auto_state(entry)["pending"] is None
    assert _in_limits(house)
