"""Excess heat: learn from the burns which rooms are too small for the boiler, and open another one (#509)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.excess import store_key
from custom_components.cloudless_multiroom_thermostat.learning import store
from custom_components.cloudless_multiroom_thermostat.learning.excess_core import (
    BurnWatch,
    Reading,
    alert,
    learned,
    recent,
    too_small,
)
from custom_components.cloudless_multiroom_thermostat.logic import RoomDemand

from .test_integration import HALLWAY, LIVING, OFFICE, SYSTEM
from .test_sim_house import SimHouse, _set, _start_sim, fake_devices  # noqa: F401

CTL = "custom_components.cloudless_multiroom_thermostat.controller"
NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
A, B, C = "a", "b", "c"


@pytest.fixture(autouse=True)
def daytime():
    with patch(f"{CTL}.quiet_hour", lambda _now: True):
        yield


def _burn(rooms: str, short: bool = True, request: float | None = 40.0, days_ago: float = 0) -> dict[str, Any]:
    t = (NOW - timedelta(days=days_ago)).isoformat()
    return {"t": t, "rooms": sorted(rooms), "request": request, "minutes": 3.0 if short else 30.0, "short": short}


def _set_of(rooms: str) -> frozenset[str]:
    return frozenset(rooms)


# ------------------------------------------------------------ reading a burn
def _reading(minute: float, flame: bool | None, **kw: Any) -> Reading:
    base: dict[str, Any] = {
        "dhw": False,
        "water": 45.0,
        "request": 40.0,
        "rooms": _set_of("a"),
        "asked": True,
        "on_off": False,
    }
    return Reading(now=NOW + timedelta(minutes=minute), flame=flame, **{**base, **kw})


def _watch(*readings: Reading) -> dict[str, Any] | None:
    watch = BurnWatch()
    out = None
    for reading in readings:
        out = watch.update(reading)
    return out


def test_a_burn_the_boiler_ends_itself_above_the_request_is_short() -> None:
    burn = _watch(_reading(0, False), _reading(1, True, water=30.0), _reading(4, False))
    assert burn is not None
    assert (burn["short"], burn["minutes"], burn["rooms"], burn["request"]) == (True, 3.0, ["a"], 40.0)


def test_a_long_burn_is_enough_whatever_ended_it() -> None:
    burn = _watch(_reading(0, False), _reading(1, True, water=38.0), _reading(21, False, asked=False, request=None))
    assert burn is not None
    assert burn["short"] is False


@pytest.mark.parametrize(
    "end",
    [
        {"asked": False, "request": None},  # the room is warm: the request ended
        {"water": 41.0},  # not above the request: something else stopped it
        {"rooms": frozenset("ab")},  # other rooms than at the start
        {"dhw": True},  # hot water took over
    ],
)
def test_a_short_burn_with_another_cause_says_nothing(end: dict[str, Any]) -> None:
    assert _watch(_reading(0, False), _reading(1, True, water=30.0), _reading(4, False, **end)) is None


def test_burns_that_were_not_seen_whole_say_nothing() -> None:
    assert _watch(_reading(0, True), _reading(4, False)) is None  # burning at the start
    assert _watch(_reading(0, False), _reading(1, True), _reading(2, None), _reading(4, False)) is None
    assert _watch(_reading(0, False), _reading(1, True, dhw=True), _reading(4, False)) is None
    changed = _reading(2, True, rooms=_set_of("ab"))
    assert _watch(_reading(0, False), _reading(1, True), changed, _reading(4, False)) is None
    unasked = {"request": None}
    assert _watch(_reading(0, False), _reading(1, True, **unasked), _reading(4, False, **unasked)) is None


def test_an_on_off_source_needs_no_temperatures() -> None:
    relay = {"on_off": True, "request": None, "water": None}
    burn = _watch(_reading(0, False, **relay), _reading(1, True, **relay), _reading(4, False, **relay))
    assert burn is not None
    assert (burn["short"], burn["request"]) == (True, None)


# ------------------------------------------------------------- what it means
def test_three_short_burns_make_a_room_too_small() -> None:
    assert not too_small([_burn("a")] * 2, _set_of("a"), 40.0)
    assert too_small([_burn("a")] * 3, _set_of("a"), 40.0)
    assert not too_small([_burn("a")] * 3 + [_burn("a", short=False)] * 2, _set_of("a"), 40.0)  # mixed


def test_colder_water_and_fewer_rooms_give_less_heat() -> None:
    short = [_burn("ab", request=40.0)] * 3
    assert too_small(short, _set_of("a"), 30.0)
    assert not too_small(short, _set_of("abc"), 40.0)  # one more room: not known
    assert not too_small(short, _set_of("ab"), 50.0)  # warmer water: not known
    enough = [_burn("a", short=False, request=35.0)] * 2
    assert not too_small(short + enough, _set_of("ab"), 40.0)  # a alone managed on colder water


def test_a_changed_heat_source_starts_over() -> None:
    assert not too_small([_burn("a", request=None)] * 3, _set_of("a"), 40.0)
    assert too_small([_burn("a", request=None)] * 3, _set_of("a"), None)


def test_old_burns_are_forgotten() -> None:
    assert recent([_burn("a", days_ago=31), _burn("a", days_ago=1)], NOW) == [_burn("a", days_ago=1)]


def _led(burn: dict[str, Any], **kw: Any) -> dict[str, Any]:
    return {**burn, "lead": "a", "needed": True, **kw}


def test_without_a_choice_a_room_known_to_be_too_small_is_reported_for_a_day() -> None:
    assert alert([_led(_burn("a"))] * 2, "a", None, NOW) is None
    assert alert([_led(_burn("a"))] * 3, "a", None, NOW) == "choose"
    assert alert([_led(_burn("a"))] * 3, "b", None, NOW) is None  # another room drove the boiler
    assert alert([_led(_burn("a", days_ago=1.1))] * 3, "a", None, NOW) is None
    assert alert([_led(_burn("a"))] * 3 + [_burn("a", short=False)] * 2, "a", None, NOW) is None  # enough by now


def test_after_a_choice_only_repeated_burns_since_then_are_reported() -> None:
    chosen = (NOW - timedelta(hours=2)).isoformat()
    helped = _led(_burn("ab"))
    assert alert([helped] * 2, "a", chosen, NOW) is None
    assert alert([helped] * 3, "a", chosen, NOW) == "not_enough"
    assert alert([_led(_burn("ab", days_ago=0.5))] * 5, "a", chosen, NOW) is None  # before the choice
    assert alert([_led(_burn("ab"), needed=False)] * 5, "a", chosen, NOW) is None  # other rooms: still learning


def test_learned_combinations_for_the_sensor() -> None:
    assert learned([_burn("a")] * 3 + [_burn("bc", request=30.0)] * 3 + [_burn("b", short=False)]) == [
        ["a"],
        ["b", "c"],
    ]


# --------------------------------------------------- on the simulated house
OPTIONS = {
    "learning": True,
    "learn_flame": "binary_sensor.flame",
    "learn_dhw": "binary_sensor.dhw",
    "learn_water": "sensor.water",
    "learn_flow_request": "sensor.request",
}


class BoilerHouse(SimHouse):
    """The house with a boiler that is too big for the office, and its water temperatures."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(hass)
        self.house.boiler.min_kw = 3.0
        self.rooms["office"].radiator_kw, self.rooms["hallway"].radiator_kw = 1.0, 2.5
        self.rooms["office"].heat_rate = 0.9  # slow enough to keep asking
        self.house.boiler.water_kwh_per_degree = 0.02  # little water: burns of a few minutes, as in a real house
        self.rooms["hallway"].temperature = 16.0  # above its target of 14, below its warm temperature of 18

    def publish_boiler(self) -> None:
        super().publish_boiler()
        self.hass.states.async_set("sensor.water", f"{self.house.boiler.water:.1f}")
        self.hass.states.async_set("sensor.request", f"{self.request:.1f}")


async def _boiler_sim(
    hass: HomeAssistant, devices: dict, freezer: FrozenDateTimeFactory, options: dict[str, Any] | None = None
) -> tuple[SimHouse, MockConfigEntry]:
    freezer.move_to(
        datetime(2026, 12, 14, 17, 0, tzinfo=UTC)
    )  # 09:00 local: no schedule block starts or ends for hours
    with patch("tests.test_sim_house.SimHouse", BoilerHouse):
        house, entry = await _start_sim(hass, devices, OPTIONS if options is None else options)
    await _set(hass, "climate.hallway", 14.0)  # on, at its room temperature: asks nothing
    await _set(hass, "climate.office", 21.0)
    await house.run(freezer, 5)
    return house, entry


async def _choose(hass: HomeAssistant, rooms: dict[str, Any], source: str = "climate.office", **kw: Any) -> None:
    data = {"entity_id": source, "rooms": rooms, **kw}
    await hass.services.async_call(DOMAIN, "set_excess_rooms", data, blocking=True)


def _attrs(hass: HomeAssistant, room: str) -> dict[str, Any]:
    return dict(hass.states.get(f"climate.{room}").attributes)


async def _starts(house: SimHouse, freezer: FrozenDateTimeFactory, minutes: int) -> int:
    before = house.house.boiler.starts
    await house.run(freezer, minutes)
    return house.house.boiler.starts - before


async def test_the_user_chooses_and_the_boiler_stops_short_cycling(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    house, entry = await _boiler_sim(hass, fake_devices, freezer)
    sensor = "sensor.heating_excess_heat"
    assert hass.states.get(sensor).state == "learning"
    assert _attrs(hass, "office")["excess_alert"] is None
    learning_starts = await _starts(house, freezer, 60)
    assert learning_starts >= 3

    # It knows, says so, and opens nothing by itself
    state = hass.states.get(sensor)
    assert (state.state, state.attributes["alerts"], state.attributes["rooms"]) == ("action_needed", ["Office"], [])
    assert ["Office"] in state.attributes["too_small_alone"]
    assert (_attrs(hass, "office")["excess_alert"], _attrs(hass, "office")["excess_choice"]) == ("choose", None)
    assert _attrs(hass, "hallway")["excess_alert"] is None
    assert house.rooms["hallway"].trvs[0].target == 14.0

    # The chosen room opens, up to the office's target
    await _choose(hass, {"climate.hallway": "same"})
    await house.run(freezer, 2)
    state = hass.states.get(sensor)
    assert (state.state, state.attributes["rooms"], state.attributes["for"]) == ("active", ["Hallway"], ["Office"])
    assert _attrs(hass, "office")["excess_alert"] is None
    assert _attrs(hass, "office")["excess_choice"] == {"rooms": {"climate.hallway": "same"}, "warn": True}
    assert house.rooms["hallway"].trvs[0].target == 21.0
    hallway = _attrs(hass, "hallway")
    assert (hallway["role"], hallway["hvac_action"]) == ("takes_excess_heat", "heating")
    assert hallway["temperature"] == 14.0  # its own target is left alone
    assert "takes_excess_heat" in hallway["decision"]["adjustments"]
    log = hallway["excess_heat"]
    assert (log["for"], log["up_to"], log["until"]) == (["Office"], 21.0, None)
    assert await _starts(house, freezer, 60) < learning_starts / 2
    assert _attrs(hass, "office")["excess_alert"] is None

    # The office is off: the hallway closes, and says when that was
    await hass.services.async_call("climate", "turn_off", {"entity_id": "climate.office"}, blocking=True)
    await house.run(freezer, 2)
    assert house.rooms["hallway"].trvs[0].target == 14.0
    assert _attrs(hass, "hallway")["excess_heat"]["until"] is not None
    assert hass.states.get(sensor).state == "ready"

    # What it learned and what was chosen survive a restart: nobody is asked again
    await hass.config_entries.async_reload(entry.entry_id)
    await house.run(freezer, 1)
    assert hass.states.get(sensor).state == "ready"
    assert _attrs(hass, "office")["excess_choice"]["rooms"] == {"climate.hallway": "same"}
    await hass.services.async_call("climate", "turn_on", {"entity_id": "climate.office"}, blocking=True)
    await _set(hass, "climate.office", 21.0)
    await house.run(freezer, 3)
    assert hass.states.get(sensor).state == "active"


async def test_a_maximum_of_its_own_and_no_maximum(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    house, entry = await _boiler_sim(hass, fake_devices, freezer)
    await house.run(freezer, 40)
    trv = house.rooms["hallway"].trvs[0]
    await _choose(hass, {"climate.hallway": 18.5})
    await house.run(freezer, 2)
    assert trv.target == 18.5
    house.rooms["hallway"].temperature = 18.6
    await house.run(freezer, 2)
    assert trv.target == 14.0  # as warm as it may get

    await _choose(hass, {"climate.hallway": "unlimited"})
    house.rooms["hallway"].temperature = 24.0
    await house.run(freezer, 2)
    highest = hass.states.get("climate.trv_hallway").attributes["max_temp"]
    assert trv.target == highest  # fully open, however warm it is
    assert _attrs(hass, "hallway")["excess_heat"]["up_to"] is None
    ctl = entry.runtime_data
    hallway = next(r for r in ctl.rooms.values() if r.name == "Hallway")
    demand = RoomDemand(hallway.room_id, "Hallway", True, 14.0, 24.0, True)
    assert ctl.excess.with_excess(demand).target == 29.0  # a floor pump runs too


async def test_told_again_when_the_chosen_rooms_are_not_enough(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    house, _ = await _boiler_sim(hass, fake_devices, freezer)
    await house.run(freezer, 40)
    await _choose(hass, {"climate.hallway": 16.0})
    for _ in range(50):
        house.rooms["hallway"].temperature = 16.5  # full from the start
        await house.run(freezer, 1)
    assert _attrs(hass, "office")["excess_alert"] == "not_enough"
    assert hass.states.get("sensor.heating_excess_heat").state == "action_needed"

    await _choose(hass, {"climate.hallway": 16.0}, warn=False)
    await hass.async_block_till_done()
    assert _attrs(hass, "office")["excess_alert"] is None

    # No rooms, and no warnings either: that is a choice too
    await _choose(hass, {}, warn=False)
    await house.run(freezer, 2)
    assert _attrs(hass, "office")["excess_choice"] == {"rooms": {}, "warn": False}
    assert _attrs(hass, "office")["excess_alert"] is None
    # No rooms with warnings on: back to undecided
    await _choose(hass, {})
    await house.run(freezer, 2)
    assert (_attrs(hass, "office")["excess_alert"], _attrs(hass, "office")["excess_choice"]) == ("choose", None)


async def test_only_other_rooms_that_can_close_may_be_chosen(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
    entity_registry: er.EntityRegistry,
) -> None:
    _, entry = await _boiler_sim(hass, fake_devices, freezer)
    for wrong in ("climate.office", "climate.nowhere", "sensor.heating_excess_heat"):
        with pytest.raises(ServiceValidationError):
            await _choose(hass, {wrong: "same"})
    ctl = entry.runtime_data
    living = next(r for r in ctl.rooms.values() if r.name == "Living")
    living.config = {**living.config, "bypass": True}
    with pytest.raises(ServiceValidationError):
        await _choose(hass, {"climate.living": "same"})
    # A chosen room that is gone, or was made always open later, is left out
    office = next(r for r in ctl.rooms.values() if r.name == "Office")
    ctl.excess.choices[office.room_id] = {"rooms": {"gone": "same"}, "warn": True, "since": NOW.isoformat()}
    assert ctl.excess.choice(office.room_id) is None
    assert not ctl.excess._can_take(living, 30.0, kept=True)


async def test_a_chosen_room_that_is_off_stays_closed(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    house, _ = await _boiler_sim(hass, fake_devices, freezer)
    await _choose(hass, {"climate.living": "unlimited"})
    await house.run(freezer, 40)
    assert hass.states.get("climate.living").state == "off"
    assert house.rooms["living"].trvs[0].target == 10.0


async def test_nothing_happens_without_boiler_sensors(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    options = {"learning": True, "learn_flame": "binary_sensor.flame"}
    house, entry = await _boiler_sim(hass, fake_devices, freezer, options)
    await house.run(freezer, 40)
    state = hass.states.get("sensor.heating_excess_heat")
    assert state.state == "missing_sensors"
    assert state.attributes["missing"] == ["learn_water", "learn_flow_request"]
    assert entry.runtime_data.excess.takers == ()
    assert "excess_alert" not in _attrs(hass, "office")


async def test_nobody_home_and_frost_guard_take_nothing(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    house, entry = await _boiler_sim(hass, fake_devices, freezer)
    await _choose(hass, {"climate.hallway": "same"})
    await house.run(freezer, 40)
    ctl = entry.runtime_data
    hallway = next(r for r in ctl.rooms.values() if r.name == "Hallway")
    assert ctl.excess._plan() == (True, (hallway.room_id,))
    with patch(f"{CTL}.HeatingController.present", False):
        assert ctl.excess._plan() == (False, ())
    hallway.preset = "off"
    assert not ctl.excess._can_take(hallway, 21.0, kept=True)
    hallway.preset = None
    hallway.config = {**hallway.config, "trvs": []}
    assert not ctl.excess._can_take(hallway, 21.0, kept=True)  # no valve to open


async def test_old_records_are_dropped_from_the_file(hass: HomeAssistant, fake_devices, freezer) -> None:  # noqa: F811
    freezer.move_to(NOW)
    _, entry = await _start_sim(hass, fake_devices, OPTIONS)
    runner = entry.runtime_data.learning
    for burn in (_burn("a", days_ago=40), _burn("a", days_ago=1)):
        await hass.async_add_executor_job(store.append_episode, runner.f_excess, burn)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(entry.runtime_data.learning.burns) == 1
    assert len(await hass.async_add_executor_job(store.read_episodes, runner.f_excess)) == 1


# --------------------------------------------------------------- upgrading
async def _upgraded(hass: HomeAssistant, office: dict[str, Any], hallway: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rooms = {"Living": LIVING, "Office": {**OFFICE, **office}, "Hallway": {**HALLWAY, **hallway}}
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        minor_version=2,
        subentries_data=[
            ConfigSubentryData(data=data, subentry_type="room", title=name, unique_id=None)
            for name, data in rooms.items()
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.minor_version == 3
    return {r.name: dict(r.config) for r in entry.runtime_data.rooms.values()}


async def test_upgrading_drops_the_old_room_settings(hass: HomeAssistant) -> None:
    rooms = await _upgraded(hass, {"takes_excess_heat": False, "emitter_power": 1.0}, {"takes_excess_heat": True})
    assert not any({"takes_excess_heat", "emitter_power"} & set(room) for room in rooms.values())


async def test_what_each_heat_source_needs_and_a_floor_pump_runs_too(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    house, entry = await _boiler_sim(hass, fake_devices, freezer)
    await house.run(freezer, 40)
    ctl = entry.runtime_data
    runner = ctl.learning
    flame_only = {**OPTIONS, "learn_water": None, "learn_flow_request": None}
    with patch.object(type(ctl), "settings", {**ctl.settings, **flame_only, "heat_source_type": "switch"}):
        assert runner.excess_missing() == []  # an on/off source: the flame is enough
        assert runner._asked_flow() is None
    with patch.object(type(runner), "_flow", True):
        assert runner.excess_missing() == []
        ctl.flow.request = 35.0
        assert runner._asked_flow() == 35.0
        assert not runner.excess_needed(frozenset())
    with patch.object(type(runner), "_asked_flow", return_value=None):
        assert not runner.excess_needed(ctl.excess.asking())  # no request yet: too early to tell


async def test_removing_the_system_forgets_the_choice(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
    hass_storage: dict[str, Any],
) -> None:
    _, entry = await _boiler_sim(hass, fake_devices, freezer)
    await _choose(hass, {"climate.hallway": "same"})
    assert store_key(entry.entry_id) in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert store_key(entry.entry_id) not in hass_storage
