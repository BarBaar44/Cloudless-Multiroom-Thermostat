"""The house model on its own: the default room and the calibrated Living Room.

The calibrated room is fitted on Bb's house (2026-12-01): after the flame
stops at target the air coasts past it and sinks back, a warm-up overshoots
less, and a night cools slowly. These tests pin that behaviour, with the
loop the integration and the ESPHome PID make: heat source target is the
room target while the room is below it, the off temperature otherwise, the
TRVs get target plus the 1.0 buffer while the room wins, and the room sensor
reports on a 0.1 degC change.
"""

from __future__ import annotations

import importlib.util
import statistics
import sys
from pathlib import Path
from typing import Any

import pytest

_MODEL_PATH = Path(__file__).parent.parent / "dev/config/custom_components/heating_sim/model.py"
_spec = importlib.util.spec_from_file_location("heating_sim_model", _MODEL_PATH)
assert _spec is not None
assert _spec.loader is not None
model = sys.modules.get("heating_sim_model") or importlib.util.module_from_spec(_spec)
if "heating_sim_model" not in sys.modules:
    sys.modules["heating_sim_model"] = model  # dataclasses look the module up by name
    _spec.loader.exec_module(model)

TARGET = 18.0
OFF = 10.0
FLOW_LIMIT = 40.0


def _run(room: Any, minutes: int, outdoor: float, heat: bool = True) -> list[tuple[float, bool]]:
    """Minute log of (room air, central heating demand)."""
    room.trvs = [model.SimTrv(room, i + 1) for i in range(3)]
    house = model.House([room], outdoor=outdoor)
    house.boiler.water = room.temperature + 3
    reported = round(room.temperature, 2)
    log = []
    for _ in range(minutes):
        if abs(room.temperature - reported) >= 0.1:
            reported = round(room.temperature, 2)
        wins = heat and reported < TARGET
        for trv in room.trvs:
            trv.external, trv.external_at = reported, 0.0
            trv.target = TARGET + 1.0 if wins else TARGET
        output = house.pid.update(TARGET if wins else OFF, reported, 60) if heat else 0.0
        house.step(1 / 60, output * FLOW_LIMIT, False, 0.0)
        log.append((room.temperature, house.boiler.ch_demand))
    return log


def _coasts(log: list[tuple[float, bool]]) -> list[float]:
    """How far the air rises after each stop of the heat demand, before it falls."""
    coasts = []
    for i in range(1, len(log)):
        if log[i - 1][1] and not log[i][1]:
            end = i
            while end < len(log) and not log[end][1]:
                end += 1
            if end - i >= 5:
                coasts.append(max(t for t, _ in log[i:end]) - log[i][0])
    return coasts[2:]  # skip the first cycles from the start values


def test_default_room_never_coasts() -> None:
    """Without stored heat or walls the room stops warming with the heat demand, as before."""
    room = model.SimRoom("Living", "living", 17.8, heat_rate=1.5, loss_rate=0.06, radiator_kw=3.0)
    coasts = _coasts(_run(room, 600, outdoor=3.0))
    assert coasts
    assert max(coasts) < 0.05


def test_calibrated_room_coasts_after_a_top_up() -> None:
    """The air keeps rising after the heat demand ends, like the real Living Room (real median 0.32)."""
    coasts = _coasts(_run(model.calibrated_living_room(17.8), 900, outdoor=3.0))
    assert len(coasts) >= 5
    assert 0.2 <= statistics.median(coasts) <= 0.45


def test_calibrated_room_warm_up() -> None:
    """3.2 degC in about 37 minutes, overshooting less than a top-up coasts (real: 37 min, 0.11)."""
    log = _run(model.calibrated_living_room(14.8), 150, outdoor=1.4)
    assert log[36][0] == pytest.approx(18.0, abs=0.3)
    assert 0.0 < max(t for t, _ in log) - TARGET < 0.35


def test_fans_run_on_until_the_heater_cools() -> None:
    """The booster fans keep going after the heat demand ends, until the heater drops below 24 degC."""
    room = model.calibrated_living_room(17.8)
    _run(room, 200, outdoor=3.0)  # leaves the room somewhere in its top-up cycle
    room.radiator, room.fans_on = 40.0, True
    room.step(1 / 60, 0.0, 3.0, 0.0)
    assert room.fans_on
    while room.radiator is not None and room.radiator >= 24.0:
        room.step(1 / 60, 0.0, 3.0, 0.0)
    room.step(1 / 60, 0.0, 3.0, 0.0)
    assert not room.fans_on
    room.radiator = 24.5  # warm again, but not warm enough to start the fans
    room.step(1 / 60, 0.0, 3.0, 0.0)
    assert not room.fans_on


def test_calibrated_room_night() -> None:
    """No heat for 10.9 h at 4.6 degC outside: 18.32 to about 14.86, like the real night."""
    log = _run(model.calibrated_living_room(18.32), 654, outdoor=4.6, heat=False)
    assert log[-1][0] == pytest.approx(14.86, abs=0.3)
