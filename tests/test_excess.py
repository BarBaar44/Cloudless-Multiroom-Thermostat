"""Excess heat: learn from the burns which rooms are too small for the boiler, and open another one (#509)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.learning import store
from custom_components.cloudless_multiroom_thermostat.learning.excess_core import (
    BurnWatch,
    Reading,
    learned,
    recent,
    stuck,
    takers,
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


def test_rooms_open_one_at_a_time_until_it_is_enough() -> None:
    small = [_burn("a")] * 3
    assert takers([], _set_of("a"), [B, C], (), 40.0) == ()  # nothing learned: nothing opens
    assert takers(small, _set_of("a"), [B, C], (), 40.0) == (B,)
    assert takers(small + [_burn("ab")] * 3, _set_of("a"), [B, C], (), 40.0) == (B, C)
    assert takers(small, _set_of("a"), [], (), 40.0) is None
    # Even all of them are too little: no room warms up for nothing
    assert takers(small + [_burn("abc")] * 3, _set_of("a"), [B, C], (), 40.0) is None
    # The first one got as warm as it may: the next takes over
    assert takers(small, _set_of("a"), [C], (), 40.0) == (C,)


def test_an_open_room_stays_when_the_request_rises() -> None:
    small = [_burn("a", request=30.0)] * 3
    assert takers(small, _set_of("a"), [B], (), 40.0) == ()
    assert takers(small, _set_of("a"), [B], (B,), 40.0) == (B,)


def test_only_repeated_burns_nobody_could_prevent_are_reported() -> None:
    helpless = {**_burn("a"), "stuck": True}
    assert stuck([helpless] * 2 + [_burn("a")] * 5, NOW) == []
    assert stuck([helpless] * 3, NOW) == ["a"]
    assert stuck([{**_burn("a", days_ago=2), "stuck": True}] * 3, NOW) == []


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


async def _starts(house: SimHouse, freezer: FrozenDateTimeFactory, minutes: int) -> int:
    before = house.house.boiler.starts
    await house.run(freezer, minutes)
    return house.house.boiler.starts - before


async def test_the_house_learns_and_the_boiler_stops_short_cycling(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    house, entry = await _boiler_sim(hass, fake_devices, freezer)
    sensor = "sensor.heating_excess_heat"
    assert hass.states.get(sensor).state == "learning"
    learning_starts = await _starts(house, freezer, 40)
    assert learning_starts >= 3

    state = hass.states.get(sensor)
    assert state.state == "active"
    assert state.attributes["rooms"] == ["Hallway"]
    assert state.attributes["for"] == ["Office"]
    assert ["Office"] in state.attributes["too_small_alone"]
    assert house.rooms["hallway"].trvs[0].target == 18.0  # its warm temperature
    hallway = hass.states.get("climate.hallway")
    assert hallway.attributes["role"] == "takes_excess_heat"
    assert hallway.attributes["hvac_action"] == "heating"
    assert hallway.attributes["temperature"] == 14.0  # its own target is left alone
    assert "takes_excess_heat" in hallway.attributes["decision"]["adjustments"]
    log = hallway.attributes["excess_heat"]
    assert (log["for"], log["up_to"], log["until"]) == (["Office"], 18.0, None)

    assert await _starts(house, freezer, 40) < learning_starts / 2

    # The office is off: the hallway closes, and says when that was
    await hass.services.async_call("climate", "turn_off", {"entity_id": "climate.office"}, blocking=True)
    await house.run(freezer, 2)
    assert house.rooms["hallway"].trvs[0].target == 14.0
    assert hass.states.get("climate.hallway").attributes["excess_heat"]["until"] is not None
    assert hass.states.get(sensor).state == "ready"

    # What it learned survives a restart
    await hass.config_entries.async_reload(entry.entry_id)
    await house.run(freezer, 1)
    assert hass.states.get(sensor).state == "ready"


async def test_a_room_with_the_switch_off_and_a_room_that_is_off_stay_closed(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    with patch(f"{CTL}.DEFAULT_TAKES_EXCESS", False):
        house, _ = await _boiler_sim(hass, fake_devices, freezer)
        await house.run(freezer, 40)
        assert hass.states.get("sensor.heating_excess_heat").state == "no_room"  # it knows, but may not
        assert house.rooms["hallway"].trvs[0].target == 14.0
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
    assert entry.runtime_data.excess_takers == ()


async def test_nobody_home_and_frost_guard_take_nothing(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    house, entry = await _boiler_sim(hass, fake_devices, freezer)
    await house.run(freezer, 40)
    ctl = entry.runtime_data
    assert ctl._plan_excess() != ()
    hallway = next(r for r in ctl.rooms.values() if r.name == "Hallway")
    with patch(f"{CTL}.HeatingController.present", False):
        assert ctl._plan_excess() == ()
    hallway.preset = "off"
    assert not ctl._can_take(hallway, kept=True)
    hallway.preset = None
    hallway.config = {**hallway.config, "trvs": []}
    assert not ctl._can_take(hallway, kept=True)  # no valve to open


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
    return {r.name: {**r.config, "takes": r.takes_excess} for r in entry.runtime_data.rooms.values()}


async def test_upgrading_turns_it_on_and_drops_the_radiator_output(hass: HomeAssistant) -> None:
    rooms = await _upgraded(hass, {"takes_excess_heat": False, "emitter_power": 1.0}, {"takes_excess_heat": False})
    assert all(room["takes"] for room in rooms.values())
    assert "emitter_power" not in rooms["Office"]


async def test_upgrading_keeps_a_choice_made_before(hass: HomeAssistant) -> None:
    rooms = await _upgraded(hass, {"takes_excess_heat": False}, {"takes_excess_heat": True})
    assert [name for name, room in rooms.items() if room["takes"]] == ["Hallway"]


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
    # A room that takes excess heat counts as asking for its warm temperature: that starts its pump
    hallway = next(d for d in ctl.rooms.values() if d.name == "Hallway")
    demand = RoomDemand(hallway.room_id, "Hallway", True, 14.0, 15.0, True)
    assert ctl.excess_takers == (hallway.room_id,)
    assert ctl._with_excess(demand).target == 18.0


async def test_never_warmer_than_the_target_of_the_leading_room(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
) -> None:
    house, entry = await _boiler_sim(hass, fake_devices, freezer)
    await house.run(freezer, 40)
    assert house.rooms["hallway"].trvs[0].target == 18.0  # the office wants 21: its own warm temperature counts
    house.rooms["office"].heat_rate = 0.0  # keeps asking, so the hallway gets all the time it wants
    house.rooms["office"].loss_rate = 0.0
    house.rooms["office"].temperature = 16.8
    house.rooms["hallway"].temperature = 16.0
    await _set(hass, "climate.office", 17.0)
    await house.run(freezer, 5)
    assert house.rooms["hallway"].trvs[0].target == 17.0
    assert hass.states.get("climate.hallway").attributes["excess_heat"]["up_to"] == 17.0
    warmest = 0.0
    for _ in range(60):
        await house.run(freezer, 1)
        warmest = max(warmest, house.temp("hallway"))
    assert 16.8 <= warmest <= 17.1
    assert house.rooms["hallway"].trvs[0].target == 14.0  # it got there: closed again
    assert entry.runtime_data.winner.name == "Office"


async def test_a_third_room_takes_over_and_without_one_the_user_is_told(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
) -> None:
    house, entry = await _boiler_sim(hass, fake_devices, freezer)
    await house.run(freezer, 40)
    assert house.rooms["hallway"].trvs[0].target == 18.0
    # The living room is on too, below its warm temperature of 19 but above its own target
    house.rooms["living"].temperature = 17.0
    house.rooms["hallway"].temperature = 18.1  # as warm as it may get
    await _set(hass, "climate.living", 15.0)
    await house.run(freezer, 2)
    state = hass.states.get("sensor.heating_excess_heat")
    assert (state.state, state.attributes["rooms"]) == ("active", ["Living"])
    assert house.rooms["hallway"].trvs[0].target == 14.0

    # That one is warm as well: nobody is left
    issue = (DOMAIN, f"excess_no_room_{entry.entry_id}")
    for _ in range(80):
        house.rooms["living"].temperature = 19.1
        house.rooms["hallway"].temperature = 18.1
        await house.run(freezer, 1)
    assert hass.states.get("sensor.heating_excess_heat").state == "no_room"
    office = hass.states.get("climate.office").attributes["decision"]["adjustments"]
    assert "no_room_for_excess_heat" in office
    found = issue_registry.async_get_issue(*issue)
    assert found is not None
    assert found.translation_placeholders == {"system": "Heating", "rooms": "Office"}

    # A day without it: the message goes
    await hass.services.async_call("climate", "turn_off", {"entity_id": "climate.office"}, blocking=True)
    freezer.tick(timedelta(hours=25))
    await house.run(freezer, 2)
    assert issue_registry.async_get_issue(*issue) is None


async def test_removing_the_system_removes_the_message(
    hass: HomeAssistant,
    fake_devices,  # noqa: F811
    freezer: FrozenDateTimeFactory,
    issue_registry: ir.IssueRegistry,
) -> None:
    house, entry = await _boiler_sim(hass, fake_devices, freezer)
    runner = entry.runtime_data.learning
    now = datetime.now(UTC).isoformat()
    rid = entry.runtime_data.winner.room_id
    runner.burns = [{"t": now, "rooms": [rid], "request": 40.0, "minutes": 3.0, "short": True, "stuck": True}] * 3
    await house.run(freezer, 2)
    issue = (DOMAIN, f"excess_no_room_{entry.entry_id}")
    assert issue_registry.async_get_issue(*issue) is not None
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert issue_registry.async_get_issue(*issue) is None
