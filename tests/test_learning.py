"""Learning features: options, warm-up episodes, nights, gas split, report."""

from __future__ import annotations

import asyncio
import json
import os
import time
from datetime import timedelta
from unittest.mock import AsyncMock, PropertyMock, patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState, ConfigSubentryData
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.cloudless_multiroom_thermostat.const import DOCS_LEARNING_URL, DOMAIN
from custom_components.cloudless_multiroom_thermostat.learning import gas_core, night_core, store, tuner_core
from custom_components.cloudless_multiroom_thermostat.learning import runner as runner_mod
from custom_components.cloudless_multiroom_thermostat.learning import runner_live as live_mod

from .test_hold import _proven, _top_up
from .test_integration import HALLWAY, LIVING, OFFICE, SYSTEM, _states


def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


EXP = {
    "learning": True,
    "learn_comfort_weekday": "07:30:00",
    "learn_comfort_weekend": "08:00:00",
    "learn_outdoor": "sensor.outdoor",
    "learn_gas": "sensor.gas",
    "learn_flame": "binary_sensor.flame",
    "learn_dhw": "binary_sensor.dhw",
    "learn_ch_active": "binary_sensor.ch_active",
    "learn_people": "zone.home",
    "learn_kp": "number.kp",
    "learn_ki": "number.ki",
    "learn_kd": "number.kd",
}


async def _calls_noop(self, domain, service, data, key=None):
    return None


async def _setup(hass: HomeAssistant, options: dict, extra_rooms: tuple[dict, ...] = ()) -> MockConfigEntry:
    _states(hass)
    hass.states.async_set("sensor.outdoor", "6.0")
    hass.states.async_set("sensor.gas", "1000.0")
    hass.states.async_set("binary_sensor.flame", "off")
    hass.states.async_set("binary_sensor.dhw", "off")
    hass.states.async_set("binary_sensor.ch_active", "off")
    hass.states.async_set("zone.home", "2")
    hass.states.async_set("number.kp", "0.7")
    hass.states.async_set("number.ki", "0.003")
    hass.states.async_set("number.kd", "0")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        options=options,
        subentries_data=[
            ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None),
            ConfigSubentryData(data=OFFICE, subentry_type="room", title="Office", unique_id=None),
            *(
                ConfigSubentryData(data=room, subentry_type="room", title=room["name"], unique_id=None)
                for room in extra_rooms
            ),
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    # The start tasks (live data, gas split, curve, heat-up models) run in the background: let them finish, so a
    # test's patches and files don't race them
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


@pytest.fixture(autouse=True)
def _tmp_config_dir(hass: HomeAssistant, tmp_path):
    """Keep the learning files out of the shared testing_config folder."""
    hass.config.config_dir = str(tmp_path)


@pytest.fixture(autouse=True)
def _no_device_writes():
    with patch(
        "custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call",
        _calls_noop,
    ):
        yield


def _living_id(entry) -> str:
    return next(s.subentry_id for s in entry.subentries.values() if s.title == "Living")


async def _minute(hass: HomeAssistant, runner, temp: float, flame: bool = True) -> None:
    """One minute of a warm-up: new room temperature, the controller's debounced update, a tick."""
    hass.states.async_set("sensor.living_temp", f"{temp:.2f}", {"device_class": "temperature"})
    hass.states.async_set("binary_sensor.flame", "on" if flame else "off")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
    await hass.async_block_till_done()
    await runner._async_tick()


async def _start_episode(hass: HomeAssistant, entry, minutes: int):
    runner = entry.runtime_data.learning
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {
            "entity_id": "climate.living",
            "hvac_mode": "heat",
            "temperature": hass.states.get("climate.living").attributes["temperature"],
        },
        blocking=True,
    )
    for minute in range(minutes):
        await _minute(hass, runner, 18.0 + 0.01 * minute)
    assert runner._episode is not None
    assert len(runner._episode["samples"]) == minutes
    return runner


async def test_off_by_default_no_sensors(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {})
    assert entry.runtime_data.learning is None
    assert hass.states.get("sensor.heating_gas_per_degree_day") is None


async def test_options_enable_learning(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert "learning" not in result["menu_options"]
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "features"})
    assert result["description_placeholders"]["docs_url"] == DOCS_LEARNING_URL
    features = {
        "feature_presence": False,
        "feature_windows": False,
        "feature_guest_mode": False,
        "feature_sun_assist": False,
    }
    result = await hass.config_entries.options.async_configure(result["flow_id"], {**features, "learning": True})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "learning"
    fields = {str(k): v for k, v in result["data_schema"].schema.items()}
    labels = [o["label"] for o in fields["learn_room"].config["options"]]
    assert labels == ["Living", "Office"]

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "learn_room": _living_id(entry),
            "learn_comfort_weekday": "07:00:00",
            "learn_comfort_weekend": "08:30:00",
            "learn_gas": "sensor.gas",
            "learn_outdoor": "sensor.outdoor",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["learn_gas"] == "sensor.gas"
    assert entry.options["learn_flame"] is None
    assert entry.options["learn_dhw_rate"] is None  # empty: measured automatically
    assert entry.runtime_data.learning is not None
    for name in ("gas_per_degree_day", "night_prediction", "last_warm_up_overshoot", "pid_advice"):
        assert hass.states.get(f"sensor.heating_{name}") is not None, name

    # Switching off keeps the learning settings for next time
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert "learning" in result["menu_options"]
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "features"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {**features, "learning": False})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.runtime_data.learning is None
    assert entry.options["learn_gas"] == "sensor.gas"
    assert entry.options["learn_comfort_weekday"] == "07:00:00"


async def test_warm_up_episode_recorded(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**EXP, "learn_room": None})
    runner = entry.runtime_data.learning
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {
            "entity_id": "climate.living",
            "hvac_mode": "heat",
            "temperature": hass.states.get("climate.living").attributes["temperature"],
        },
        blocking=True,
    )
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
    await hass.async_block_till_done()
    assert entry.runtime_data.winner.name == "Living"

    temp = 18.0
    for minute in range(140):
        if minute < 40:
            temp += 0.03  # reaches 19.0 after about 34 minutes
        await _minute(hass, runner, temp, flame=minute % 20 < 15)
    assert entry.runtime_data.winner.name == "Off", "the winner turns Off once the room reaches target"
    assert runner._episode is None, "the watch ends at the first reheat after reaching target"

    records = _read_jsonl(runner.f_episodes)
    assert len(records) == 1
    record = records[0]
    assert record["area"] == "Living"
    assert record["room_class"] == "living"
    assert record["room_id"] == _living_id(entry)
    assert record["rise_min"] is not None
    assert record["flame_starts"] >= 1
    # The episode follows the room, not the winner that turned Off at target
    assert record["overshoot"] is not None
    assert record["overshoot"] > 0
    for reason in ("other_room", "target_changed", "target_not_reached"):
        assert reason not in record["invalid_reasons"]
    assert record["schema"] == tuner_core.SCHEMA == 3
    assert record["watch_end"] == "reheat"
    assert record["kind"] == "warm_up"  # 18.0 to a target of 19.0
    assert 0 < record["watch_min"] < tuner_core.POST_REACH_MIN
    await hass.async_block_till_done()
    state = hass.states.get("sensor.heating_last_warm_up_overshoot")
    assert state.attributes["room"] == "Living"
    assert state.attributes["learning"] is True
    assert hass.states.get("sensor.heating_pid_advice").state != "unknown"

    # The minute samples are kept next to the summary (#135)
    kept = store.read_samples(runner.dir, record["start"])
    assert kept["start"] == record["start"]
    assert kept["room_id"] == record["room_id"]
    assert kept["kind"] == "warm_up"
    assert kept["params"] == record["params"]
    assert len(kept["samples"]) > 40
    first = kept["samples"][0]
    assert first["room"] is not None
    assert "flame" in first
    assert set(first["rooms"]) == set(entry.runtime_data.rooms), "every room's temperature and target"


async def test_samples_write_failure_never_blocks_the_episode(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**EXP, "learn_room": None})
    runner = await _start_episode(hass, entry, 35)
    with patch.object(store, "write_samples", side_effect=OSError("disk full")):
        await runner._async_finish([])
        await hass.async_block_till_done()
    assert len(store.read_episodes(runner.f_episodes)) == 1


def test_samples_round_trip(tmp_path) -> None:
    start = "2026-11-14T07:30:11+01:00"
    data = {"start": start, "samples": [{"t": start, "room": 16.2}] * 3}
    store.write_samples(str(tmp_path), start, data)
    path = store.samples_path(str(tmp_path), start)
    assert path.endswith(os.path.join("samples", "2026-11", "2026-11-14T073011+0100.json.gz"))
    assert store.read_samples(str(tmp_path), start) == data
    store.write_samples(str(tmp_path), start, {**data, "samples": []})  # finished twice: replaced
    assert store.read_samples(str(tmp_path), start)["samples"] == []
    assert store.read_samples(str(tmp_path), "2026-11-15T07:30:00+01:00") is None
    with open(path, "wb") as f:
        f.write(b"not gzip")
    assert store.read_samples(str(tmp_path), start) is None
    assert os.listdir(os.path.dirname(path)) == [os.path.basename(path)], "no temp files left"


async def test_episode_saved_while_running(hass: HomeAssistant) -> None:
    """Saved every few samples, so even a crash loses at most a few minutes."""
    entry = await _setup(hass, {**EXP, "learn_room": None})
    runner = await _start_episode(hass, entry, 10)
    saved = _read_json(runner.f_episode_state)
    assert len(saved["episode"]["samples"]) == 10
    assert saved["episode"]["room_id"] == _living_id(entry)


async def test_episode_survives_restart(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, {**EXP, "learn_room": None})
    runner = await _start_episode(hass, entry, 12)
    assert await hass.config_entries.async_unload(entry.entry_id)
    freezer.tick(timedelta(minutes=3))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    resumed = entry.runtime_data.learning
    assert resumed is not runner
    # 12 saved samples plus 2 filled minutes; the next tick adds the third
    assert len(resumed._episode["samples"]) == 14
    assert resumed._episode["room_id"] == _living_id(entry)
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {
            "entity_id": "climate.living",
            "hvac_mode": "heat",
            "temperature": hass.states.get("climate.living").attributes["temperature"],
        },
        blocking=True,
    )
    await _minute(hass, resumed, 18.2)
    assert len(resumed._episode["samples"]) == 15


async def test_episode_dropped_after_long_gap(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, {**EXP, "learn_room": None})
    runner = await _start_episode(hass, entry, 6)
    assert await hass.config_entries.async_unload(entry.entry_id)
    freezer.tick(timedelta(minutes=runner_mod.EPISODE_MAX_GAP_MIN + 5))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.runtime_data.learning._episode is None
    assert _read_json(runner.f_episode_state) == {}


async def test_night_recorded(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(dt_util.as_utc(dt_util.now().replace(hour=19, minute=0, second=0, microsecond=0)))
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {
            "entity_id": "climate.living",
            "hvac_mode": "heat",
            "temperature": hass.states.get("climate.living").attributes["temperature"],
        },
        blocking=True,
    )
    await hass.async_block_till_done()
    runner._heating_on = True

    freezer.move_to(dt_util.as_utc(dt_util.now().replace(hour=20, minute=0)))
    await hass.services.async_call(
        "climate", "set_hvac_mode", {"entity_id": "climate.living", "hvac_mode": "off"}, blocking=True
    )
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert runner._night is not None, "heating off in the evening starts a night"
    saved = _read_json(runner.f_night_state)
    assert saved["night"]["samples"]

    temp = 19.0
    for _ in range(64):  # 10-minute samples until about 06:40
        freezer.tick(timedelta(minutes=10))
        temp -= 0.05
        hass.states.async_set("sensor.living_temp", f"{temp:.2f}", {"device_class": "temperature"})
        await hass.async_block_till_done()
        await runner._async_night_sample()
    assert runner._night is not None

    await hass.services.async_call(
        "climate",
        "set_temperature",
        {
            "entity_id": "climate.living",
            "hvac_mode": "heat",
            "temperature": hass.states.get("climate.living").attributes["temperature"],
        },
        blocking=True,
    )
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert runner._night is None
    nights = _read_jsonl(runner.f_nights)
    assert len(nights) == 1
    assert nights[0]["end_reason"] == "heating_on"
    assert nights[0]["room_id"] == _living_id(entry)


async def test_night_starts_while_a_non_driving_room_heats(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """A room with "Drives the heat source" off (a hallway on eco all night) doesn't block the night."""
    freezer.move_to(dt_util.as_utc(dt_util.now().replace(hour=19, minute=0, second=0, microsecond=0)))
    entry = await _setup(hass, EXP, extra_rooms=(HALLWAY,))
    runner = entry.runtime_data.learning
    for entity_id in ("climate.living", "climate.hallway"):
        await hass.services.async_call(
            "climate",
            "set_temperature",
            {
                "entity_id": entity_id,
                "hvac_mode": "heat",
                "temperature": hass.states.get(entity_id).attributes["temperature"],
            },
            blocking=True,
        )
    await hass.async_block_till_done()
    assert runner._any_heating()
    runner._heating_on = True

    freezer.move_to(dt_util.as_utc(dt_util.now().replace(hour=20, minute=0)))
    await hass.services.async_call(
        "climate", "set_hvac_mode", {"entity_id": "climate.living", "hvac_mode": "off"}, blocking=True
    )
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("climate.hallway").state == "heat"
    assert not runner._any_heating(), "the hallway doesn't drive the heat source"
    assert runner._night is not None, "the living room going off starts a night"


async def test_gas_split_from_recorder_data(hass: HomeAssistant) -> None:
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    now = dt_util.now()
    midnight = dt_util.start_of_local_day(now)
    day0 = midnight - timedelta(days=1)

    stats = {
        "sensor.gas": [
            # recorder rows start as UTC timestamps
            {
                "start": (day0 + timedelta(hours=h)).timestamp(),
                "change": 0.2 if 6 <= h < 9 else 0.05 if h == 20 else 0.0,
            }
            for h in range(24)
        ]
    }

    class St:
        def __init__(self, when, state):
            self.last_changed = when
            self.state = state

    history = {
        "binary_sensor.ch_active": [
            St(day0, "off"),
            St(day0 + timedelta(hours=6), "on"),
            St(day0 + timedelta(hours=9), "off"),
        ],
        "binary_sensor.dhw": [
            St(day0, "off"),
            St(day0 + timedelta(hours=20), "on"),
            St(day0 + timedelta(hours=20, minutes=10), "off"),
        ],
        "binary_sensor.flame": [
            St(day0, "off"),
            St(day0 + timedelta(hours=6), "on"),
            St(day0 + timedelta(hours=9), "off"),
            St(day0 + timedelta(hours=20), "on"),
            St(day0 + timedelta(hours=20, minutes=10), "off"),
        ],
        "zone.home": [St(day0, "2")],
    }

    async def fake_stats(ids, start, end, period, types):
        return stats

    async def fake_history(ids, start, end):
        return history

    with (
        patch.object(runner, "_async_statistics", side_effect=fake_stats),
        patch.object(runner, "_async_history", side_effect=fake_history),
        patch.object(runner, "_async_prices", return_value=(1.0, 1.2)),
    ):
        await runner._async_store_gas_splits(now)

    days = await runner._async_read_gas_days()
    day = days[day0.date().isoformat()]
    assert day["away"] is False
    assert (day["gas_price_before6"], day["gas_price_after6"]) == (1.0, 1.2)
    assert "cost" in day
    assert day["heating_gas"] == pytest.approx(0.6, abs=0.001)
    assert day["dhw_gas"] == pytest.approx(0.05, abs=0.001)
    assert day["ch_min"] == 180
    assert day["flame_min"] == 190
    assert day["dhw_rate"] == pytest.approx(0.019)
    assert day["dhw_rate_source"] == "default"
    # the 10-minute shower at 20:00 sits between quiet hours, so it is a rate sample
    assert day["rate_min"] == pytest.approx(10)
    assert day["rate_gas"] == pytest.approx(0.05, abs=0.001)


async def test_live_sensors_after_start(hass: HomeAssistant, entity_registry: er.EntityRegistry) -> None:
    """#119: the learning progress and the models are sensors from the start; the report is gone."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    old = entity_registry.async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_learn_report", config_entry=entry, suggested_object_id="heating_report"
    )
    store.write_state(entry.runtime_data.learning.f_report, {"at": "x"})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entity_registry.async_get(old.entity_id) is None
    assert not os.path.exists(entry.runtime_data.learning.f_report)
    assert not hass.services.has_service(DOMAIN, "experimental_report")
    progress_state = hass.states.get("sensor.heating_learning_progress")
    assert progress_state.state == "0"
    assert progress_state.attributes["features"] == 3
    assert "0 of 30 predicted nights" in progress_state.attributes["night"]["text"]
    assert progress_state.attributes["night"]["proven"] is False
    assert hass.states.get("sensor.heating_warm_up").state == "idle"
    assert hass.states.get("sensor.heating_heat_up_model").state == "0"
    assert hass.states.get("sensor.heating_boiler_minimum_power").attributes["source"] == "measuring"
    assert hass.states.get("event.heating_learning_events") is not None


async def test_live_hold_profile(hass: HomeAssistant) -> None:
    """Top-ups with kept samples get a hold record (#163), also the ones from before, and a report line."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    room_id = _living_id(entry)
    for day in range(10, 16):
        samples = _top_up(coast=0.3)
        start = f"2026-11-{day}T11:00:00+01:00"
        record = {
            "start": start,
            "room_id": room_id,
            "target": 18.0,
            "start_temp": 17.85,
            "outdoor_avg": 5.0,
            "params": {"kp": 1.9, "ki": 0.0075, "kd": 0.0},
            "valid": True,
            "schema": 3,
        }
        store.append_episode(runner.f_episodes, record)
        store.write_samples(runner.dir, start, {"start": start, "kind": "top_up", "samples": samples})
    await runner.async_refresh_live()
    await hass.async_block_till_done()
    records = store.read_episodes(runner.f_hold)
    assert len(records) == 6
    assert records[-1]["prediction"]["error"] == 0.0
    state = hass.states.get("sensor.heating_hold_profile")
    assert state.state == "6"
    assert "Coast after top-ups" in state.attributes["text"]
    assert "Living, 6 top-ups" in state.attributes["text"]
    assert state.attributes["rooms"][0]["blocks"]["10_13"]["median"] == 0.3


async def test_live_learned_heating_curve(hass: HomeAssistant) -> None:
    """Hold intervals of the room followed become curve records (#167) and a report line; nothing is written."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    room_id = _living_id(entry)
    for day in (17, 18):
        for hour in range(10, 15):
            start = f"2026-11-{day}T{hour}:00:00+01:00"
            record = {
                "start": start,
                "room_id": room_id,
                "target": 18.0,
                "start_temp": 17.85,
                "outdoor_avg": 5.0,
                "max_ch": 40.0,
                "flame_on_min": 6,
                "dhw_min": 0,
                "water_peak": 38.0,
                "low_load": False,
                "params": {"kp": 1.9, "ki": 0.0075, "kd": 0.0},
                "valid": True,
                "schema": 3,
            }
            store.append_episode(runner.f_episodes, record)
    writes = async_mock_service(hass, "number", "set_value")
    await runner.async_refresh_live()
    await hass.async_block_till_done()
    assert writes == []
    records = store.read_episodes(runner.f_curve)
    holds = [r for r in records if "hold_flow" in r]
    assert len(holds) == 8
    # 6 min at 38 degC water, then 54 min of the radiators cooling toward the 18 degC room
    assert holds[0]["hold_flow"] == 27.4
    assert holds[-1]["prediction"]["error"] == 0.0
    state = hass.states.get("sensor.heating_heating_curve_learned")
    assert state.state == "1"
    assert "Heating curve (learned, never applied): Living" in state.attributes["text"]
    assert state.attributes["bands"]["0_8"]["suggested"] == 32.5  # 27.4 + 5 headroom, up to the step


async def test_old_curve_records_are_recalculated_once(hass: HomeAssistant) -> None:
    """Schema 1 hold flows (radiators assumed cold between burns, #465) are recalculated on the first refresh only."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    room_id = _living_id(entry)
    old = {
        "schema": 1,
        "room_id": room_id,
        "band": "0_8",
        "target": 18.0,
        "water": 38.0,
        "burn_min": 6,
        "gap_min": 60,
        "duty": 0.1,
        "hold_flow": 20.0,
        "max_ch": 40.0,
        "prediction": None,
    }
    for day in (17, 18):
        store.append_episode(runner.f_curve, {**old, "start": f"2026-11-{day}T10:00:00+01:00"})
    await runner.async_refresh_live()
    await hass.async_block_till_done()
    records = store.read_episodes(runner.f_curve)
    assert [r["hold_flow"] for r in records[:2]] == [27.4, 27.4]
    assert all(r["schema"] == 2 for r in records[:2])
    with open(runner.f_curve, "rb") as f:
        first = f.read()
    with patch.object(store, "rewrite_episodes", side_effect=AssertionError("recalculated twice")):
        await runner.async_refresh_live()
        await hass.async_block_till_done()
    with open(runner.f_curve, "rb") as f:
        assert f.read() == first


async def test_failed_recalculation_leaves_the_old_curve_file(hass: HomeAssistant) -> None:
    """If rewriting fails, the old file stays as it was and is tried again next time."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    old = {
        "schema": 1,
        "start": "2026-11-17T10:00:00+01:00",
        "room_id": "x",
        "band": "0_8",
        "target": 18.0,
        "water": 38.0,
        "burn_min": 6,
        "gap_min": 60,
        "hold_flow": 20.0,
        "prediction": None,
    }
    store.append_episode(runner.f_curve, old)
    with open(runner.f_curve, "rb") as f:
        before = f.read()
    with patch.object(store, "rewrite_episodes", side_effect=OSError("disk full")):
        await runner.async_refresh_live()
        await hass.async_block_till_done()
    with open(runner.f_curve, "rb") as f:
        assert f.read() == before
    assert store.read_episodes(runner.f_curve)[0]["hold_flow"] == 20.0
    await runner.async_refresh_live()
    await hass.async_block_till_done()
    assert store.read_episodes(runner.f_curve)[0]["hold_flow"] == 27.4


async def test_evening_prediction_uses_forecast(hass: HomeAssistant) -> None:
    from homeassistant.core import SupportsResponse

    entry = await _setup(hass, {**EXP, "learn_weather": "weather.home"})
    runner = entry.runtime_data.learning
    asked = []

    async def get_forecasts(call):
        asked.append(call.data)
        start = dt_util.utcnow()
        return {
            "weather.home": {
                "forecast": [
                    {"datetime": (start + timedelta(hours=h)).isoformat(), "temperature": 5.0} for h in range(24)
                ]
            }
        }

    hass.services.async_register("weather", "get_forecasts", get_forecasts, supports_response=SupportsResponse.ONLY)
    await runner._async_evening()
    await hass.async_block_till_done()
    assert asked
    assert asked[0]["type"] == "hourly"
    state = hass.states.get("sensor.heating_night_prediction")
    assert state.state == "learning"  # no nights recorded yet
    assert state.attributes["room"] == "Living"
    assert state.attributes["outdoor_min"] == 5.0
    saved = _read_json(runner.f_night_state)
    assert saved["prediction"]["morning_target"] == 19.0  # the room's warm temperature
    assert state.attributes["comfort_from"] == "settings"  # no schedule on the room


async def test_morning_from_the_schedule(hass: HomeAssistant) -> None:
    """With a schedule, the morning is tomorrow's first switch point to a warmer preset (#304)."""
    from datetime import datetime

    from custom_components.cloudless_multiroom_thermostat.const import DOMAIN as CMT

    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    room = runner.room
    tz = dt_util.get_time_zone(hass.config.time_zone)
    evening = datetime(2026, 12, 9, 21, 0, tzinfo=tz)  # a Wednesday
    at, target, source = runner._morning(room, evening)
    assert source == "settings"
    assert (at.day, at.hour, at.minute) == (10, 7, 30)  # the default weekday comfort time
    assert target == room.warm_temp

    async def week(days: list) -> None:
        await hass.services.async_call(
            CMT, "set_schedule", {"entity_id": "climate.living", "scheduling": "on", "week": days}, blocking=True
        )
        await hass.async_block_till_done()

    day = [
        {"time": "00:00", "preset": "eco"},
        {"time": "06:30", "preset": "warm", "mode": "by"},
        {"time": "22:00", "preset": "eco"},
    ]
    await week([day] * 7)
    warm = entry.runtime_data.scheduler.preset_temp(room, "warm")
    at, target, source = runner._morning(room, evening)
    assert (source, at.astimezone(tz).hour, at.astimezone(tz).minute, at.astimezone(tz).day, target) == (
        "schedule",
        6,
        30,
        10,
        warm,
    )
    # After midnight the morning is the same day
    at, _target, _source = runner._morning(room, datetime(2026, 12, 10, 1, 0, tzinfo=tz))
    assert at.astimezone(tz).day == 10
    # Thursday stays on Eco: no warmer switch point that day, so the settings
    eco_day = [{"time": "00:00", "preset": "eco"}]
    await week([day, day, day, eco_day, day, day, day])
    at, target, source = runner._morning(room, evening)
    assert (source, target) == ("settings", room.warm_temp)


async def _forecast_retry_setup(hass: HomeAssistant, fail_times: int, extra: dict | None = None):
    """A runner whose forecast fails the first fail_times calls, with retries captured."""
    from homeassistant.core import SupportsResponse
    from homeassistant.exceptions import ServiceValidationError

    entry = await _setup(hass, {**EXP, "learn_weather": "weather.home", **(extra or {})})
    asked = []

    async def get_forecasts(call):
        asked.append(call.data)
        if len(asked) <= fail_times:
            raise ServiceValidationError("no entity")
        start = dt_util.utcnow()
        return {
            "weather.home": {
                "forecast": [
                    {"datetime": (start + timedelta(hours=h)).isoformat(), "temperature": 5.0} for h in range(24)
                ]
            }
        }

    hass.services.async_register("weather", "get_forecasts", get_forecasts, supports_response=SupportsResponse.ONLY)
    return entry.runtime_data.learning, asked


async def test_forecast_retry_when_it_works(hass: HomeAssistant) -> None:
    runner, asked = await _forecast_retry_setup(hass, fail_times=1)
    retries = []

    def call_later(_hass, delay, action):
        retries.append((delay, action))
        return lambda: None

    with patch.object(live_mod, "async_call_later", side_effect=call_later):
        await runner._async_evening()
        saved = _read_json(runner.f_night_state)
        assert saved["prediction"]["outdoor_min"] is None
        first = saved["prediction"]
        assert first["room_now"] is not None
        assert [d for d, _ in retries] == [timedelta(hours=1)]
        # The room cools before the retry; the retry still starts from 21:00
        for sensor in ("sensor.living_temp", "sensor.office_temp", "sensor.hallway_temp"):
            hass.states.async_set(sensor, "12.0", {"device_class": "temperature"})
        await hass.async_block_till_done()
        await retries[0][1](dt_util.utcnow())
    assert len(asked) == 2
    assert len(retries) == 1
    saved = _read_json(runner.f_night_state)
    assert saved["prediction"]["outdoor_min"] == 5.0
    # The retry predicts as of the first attempt: the evening drop runs from 21:00
    assert saved["prediction"]["made"] == first["made"]
    assert saved["prediction"]["room_now"] == first["room_now"]


async def test_forecast_retry_stops_after_two_repeats(hass: HomeAssistant) -> None:
    runner, asked = await _forecast_retry_setup(hass, fail_times=99)
    retries = []

    def call_later(_hass, delay, action):
        retries.append(action)
        return lambda: None

    with patch.object(live_mod, "async_call_later", side_effect=call_later):
        await runner._async_evening()
        await retries[0](dt_util.utcnow())
        await retries[1](dt_util.utcnow())
    assert len(asked) == 3
    assert len(retries) == 2


async def test_no_forecast_retry_when_forecast_works(hass: HomeAssistant) -> None:
    runner, _asked = await _forecast_retry_setup(hass, fail_times=0)
    with patch.object(live_mod, "async_call_later") as call_later:
        await runner._async_evening()
    call_later.assert_not_called()


def _events(hass: HomeAssistant, entry) -> list[tuple[str, dict]]:
    """Capture the learning events of a system."""
    from homeassistant.helpers.dispatcher import async_dispatcher_connect

    from custom_components.cloudless_multiroom_thermostat.learning.runner_common import signal_learning_event

    fired: list[tuple[str, dict]] = []
    # A callback runs at once; a plain lambda would go to the executor and race the asserts
    async_dispatcher_connect(hass, signal_learning_event(entry.entry_id), callback(lambda t, d: fired.append((t, d))))
    return fired


async def test_history_service(hass: HomeAssistant) -> None:
    """#119: get_learning_history returns the records of the last days, without their samples."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    today = dt_util.now().date()
    for days_ago in (0, 3, 30):
        day = (today - timedelta(days=days_ago)).isoformat()
        store.append_episode(runner.f_episodes, {"start": f"{day}T06:30:00+01:00", "valid": True, "samples": [1]})
    result = await hass.services.async_call(
        DOMAIN, "get_learning_history", {"kind": "warm_ups"}, blocking=True, return_response=True
    )
    assert result["kind"] == "warm_ups"
    assert len(result["records"]) == 2
    assert "samples" not in result["records"][0]
    result = await hass.services.async_call(
        DOMAIN, "get_learning_history", {"kind": "warm_ups", "days": 0}, blocking=True, return_response=True
    )
    assert len(result["records"]) == 3
    result = await hass.services.async_call(
        DOMAIN, "get_learning_history", {"kind": "nights"}, blocking=True, return_response=True
    )
    assert result["records"] == []


async def test_history_service_needs_learning(hass: HomeAssistant) -> None:
    from homeassistant.exceptions import ServiceValidationError

    await _setup(hass, {})
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "get_learning_history", {"kind": "warm_ups"}, blocking=True, return_response=True
        )


async def test_progress_and_file_events(hass: HomeAssistant) -> None:
    """A feature that needs more data again and a file moved aside are events (#119)."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    await hass.async_block_till_done(wait_background_tasks=True)
    runner = entry.runtime_data.learning
    fired = _events(hass, entry)
    await runner.async_refresh_live()
    assert fired == []  # nothing changed since the start
    store.write_state(
        runner.f_live, {"done": {"gas": True, "night": False, "pid": False}, "files_at": "2000-01-01T00:00:00+00:00"}
    )
    bad = runner.f_state
    with open(bad, "w") as f:
        f.write("not json")
    await runner.async_refresh_live()
    types = [t for t, _ in fired]
    assert "feature_needs_more_data" in types
    assert fired[types.index("feature_needs_more_data")][1]["feature"] == "gas"
    assert "file_moved_aside" in types


async def test_refresh_failure_is_logged(hass: HomeAssistant, caplog) -> None:
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    with patch.object(runner, "_async_refresh_live", side_effect=ValueError("odd")):
        await runner.async_refresh_live()
    assert "Updating the live learning sensors failed" in caplog.text


def test_split_day_uses_dhw_rate() -> None:
    """In a heating hour the hot-water part is its hot-water minutes at the given rate."""
    from custom_components.cloudless_multiroom_thermostat.learning import gas_core

    hours = [{"gas": 1.0, "ch": 60, "dhw": 10, "flame": 60}]
    default = gas_core.split_day(hours)
    assert default["dhw_gas"] == pytest.approx(0.19)
    assert default["dhw_rate"] == 0.019
    custom = gas_core.split_day(hours, 0.025)
    assert custom["dhw_gas"] == pytest.approx(0.25)
    assert custom["heating_gas"] == pytest.approx(0.75)
    assert custom["dhw_rate"] == 0.025
    # never more hot water than the hour burned
    assert gas_core.split_day(hours, 0.5)["dhw_gas"] == pytest.approx(1.0)


def _h(gas=0.0, ch=0, dhw=0, flame=None):
    return {"gas": gas, "ch": ch, "dhw": dhw, "flame": dhw if flame is None else flame}


def test_rate_sample_needs_quiet_hours_around_a_draw() -> None:
    from custom_components.cloudless_multiroom_thermostat.learning import gas_core

    # shower, meter reports part of it an hour late: both hours count
    hours = [_h(), _h(0.15, dhw=8), _h(0.04), _h()]
    assert gas_core.rate_sample(hours) == (pytest.approx(0.19), pytest.approx(8))
    # right after heating: heating gas may leak in, not a sample
    assert gas_core.rate_sample([_h(0.5, ch=60, flame=60), _h(0.15, dhw=8), _h(), _h()]) == (0, 0)
    # right before heating: the late gas would land in a heating hour
    assert gas_core.rate_sample([_h(), _h(0.15, dhw=8), _h(0.5, ch=60, flame=60)]) == (0, 0)
    # washing hands: too short to count
    assert gas_core.rate_sample([_h(), _h(0.03, dhw=2), _h(), _h()]) == (0, 0)


def test_measured_rate_needs_enough_minutes() -> None:
    from custom_components.cloudless_multiroom_thermostat.learning import gas_core

    days = {f"2026-10-{d:02d}": {"rate_gas": 0.21, "rate_min": 10} for d in range(1, 6)}
    assert gas_core.measured_rate(days) == (None, 50)
    days["2026-10-06"] = {"rate_gas": 0.21, "rate_min": 10}
    assert gas_core.measured_rate(days) == (pytest.approx(0.021), 60)
    # implausible (meter glitch) is ignored
    assert gas_core.measured_rate({"d": {"rate_gas": 9.0, "rate_min": 60}})[0] is None


async def test_dhw_rate_setting_over_measured_over_default(hass: HomeAssistant) -> None:
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    assert runner._dhw_rate({})["source"] == "default"
    stored = {"2026-10-01": {"rate_gas": 1.5, "rate_min": 60}}
    assert runner._dhw_rate(stored) == {"rate": 0.025, "source": "measured", "minutes": 60}
    hass.config_entries.async_update_entry(entry, options={**entry.options, "learn_dhw_rate": 0.02})
    await hass.async_block_till_done()
    runner = entry.runtime_data.learning
    assert runner._dhw_rate(stored)["source"] == "setting"
    assert runner._dhw_rate(stored)["rate"] == 0.02


def _samples(area: str = "Living", minutes: int = 40) -> list[dict]:
    return [
        {
            "t": f"2026-11-01T07:{m:02d}:00+01:00",
            "target": 20.0,
            "room": 19.0 + m * 0.05,
            "area": area,
            "flame": True,
            "dhw": False,
            "water": 50.0,
            "outdoor": 5.0,
            "integral": None,
            "garden_paused": False,
        }
        for m in range(minutes)
    ]


def test_flow_against_the_limit() -> None:
    """#104: requested and real flow are recorded against the flow limit."""
    samples = [
        {**s, "max_ch": 40.0, "flow_req": 40.0, "water": 49.0 if i < 5 else 41.0} for i, s in enumerate(_samples())
    ]
    samples[10]["dhw"] = True  # a hot water minute counts for neither
    samples[10]["water"] = 60.0
    samples[10]["flow_req"] = 60.0
    rec = tuner_core.analyse(samples, {}, "cooled_down", room_id="a", followed_room_id="a")
    assert rec["flow_above_limit_min"] == 5
    assert rec["req_above_limit_min"] == 0
    assert rec["flow_req_max"] == 40.0
    assert rec["flow_req_avg"] == 40.0
    assert rec["water_peak"] == 49.0
    # Without the sensors nothing is claimed
    bare = tuner_core.analyse(_samples(), {}, "cooled_down", room_id="a", followed_room_id="a")
    assert bare["flow_above_limit_min"] is None
    assert bare["req_above_limit_min"] is None
    assert bare["flow_req_max"] is None


def test_condensing_share() -> None:
    """#105: share of burning minutes with the return below 55 degC."""
    samples = [{**s, "ret": 50.0 if i < 30 else 58.0} for i, s in enumerate(_samples())]
    samples[0]["dhw"] = True  # hot water minutes don't count
    samples[1]["flame"] = False  # nor minutes without a flame
    rec = tuner_core.analyse(samples, {}, "cooled_down", room_id="a", followed_room_id="a")
    assert rec["condensing_pct"] == round(100 * 28 / 38)
    assert "condensing 74%" in tuner_core.summary_line({**rec, "valid": True})
    bare = tuner_core.analyse(_samples(), {}, "cooled_down", room_id="a", followed_room_id="a")
    assert bare["condensing_pct"] is None
    assert "condensing -" in tuner_core.summary_line({**bare, "valid": True})


def test_cost() -> None:
    """#109: gas times the price of its hour; 06:00 switches to the new price."""
    prices = (1.20, 1.40)
    assert gas_core.price_at(prices, 5) == 1.20
    assert gas_core.price_at(prices, 6) == 1.40
    assert gas_core.price_at(None, 7) is None
    hours = [{"hour": h, "gas": g} for h, g in ((4, 0.5), (5, 0.0), (6, 1.0), (7, None))]
    assert gas_core.day_cost(hours, prices) == round(0.5 * 1.20 + 1.0 * 1.40, 2)
    assert gas_core.day_cost(hours, None) is None
    assert gas_core.day_cost([{"hour": 3, "gas": 0.0}], None) == 0.0
    line = tuner_core.summary_line(
        {
            **tuner_core.analyse(_samples(), {}, "cooled_down", room_id="a", followed_room_id="a"),
            "valid": True,
            "gas_used": 0.8,
            "cost": 1.12,
        }
    )
    assert line.endswith(", gas 0.8 m3 cost 1.12")
    s = gas_core.summary(
        gas_core.build_days(
            {"2026-11-01": 3.0},
            {"2026-11-01": 8.0},
            "2026-11-02",
            {"2026-11-01": {"dhw_gas": 1.0, "heating_gas": 2.0, "cost": 4.05}},
        )
    )
    assert s["last"]["cost"] == 4.05


def _cycling(minutes: int = 100, water_end: float = 47.0, flow_req: float | None = 40.0) -> list[dict]:
    """Bedroom case of #80: 3 minute burns, 5 minutes off, flow above the request at each burn end."""
    return [
        {
            **s,
            "flame": 1 <= i % 8 <= 3,
            "water": water_end if i % 8 == 3 else 38.0,
            "max_ch": 40.0,
            "flow_req": flow_req,
        }
        for i, s in enumerate(_samples(minutes=minutes))
    ]


def test_low_load_detected_and_kept_out_of_oscillating() -> None:
    """#103: short-cycling with burns ending above the request is low load, not a PID problem."""
    rec = tuner_core.analyse(_cycling(), {}, "cooled_down", room_id="a", followed_room_id="a")
    assert rec["flame_starts_per_hour"] > tuner_core.FLAME_STARTS_PER_HOUR
    assert rec["burn_avg_min"] == 3.0
    assert rec["off_avg_min"] == 5.0
    assert rec["off_min_min"] == 5
    assert rec["low_load"] is True
    assert rec["burns_end_hot"] > 0
    calm = {**rec, "overshoot": 0.1, "undershoot": 0.1, "rise_min": 30}
    assert tuner_core.verdict(calm) is None
    assert tuner_core.verdict({**calm, "overshoot": 0.6}) == "overshoot"  # still counts for overshoot
    assert "low load: " in tuner_core.summary_line({**rec, "valid": True})
    # Burns that end at the request: the PID stopped them, so it stays oscillating
    pid = tuner_core.analyse(_cycling(water_end=40.0), {}, "cooled_down", room_id="a", followed_room_id="a")
    assert pid["low_load"] is False
    assert tuner_core.verdict({**pid, "overshoot": 0.1}) == "oscillating"
    # Without flow data nothing is claimed and the verdict is as before
    bare = tuner_core.analyse(_samples(), {}, "cooled_down", room_id="a", followed_room_id="a")
    assert bare["low_load"] is None
    # Without a request the flow limit is the reference
    limit = tuner_core.analyse(_cycling(flow_req=None), {}, "cooled_down", room_id="a", followed_room_id="a")
    assert limit["low_load"] is True


def test_burns_skip_hot_water_and_cut_burns() -> None:
    samples = [
        {**s, "flame": i in (0, 1, 5, 6, 10, 11, 12, 20, 21), "dhw": i in (10, 11, 12)}
        for i, s in enumerate(_samples(minutes=22))
    ]
    burns, offs = tuner_core._burns(samples)
    # 0-1 runs at the first sample, 10-12 is hot water, 20-21 runs at the end
    assert [n for n, _ in burns] == [2]
    assert offs == [3, 3, 7]


def test_min_power() -> None:
    low = {"low_load": True, "dhw_min": 0, "gas_used": 0.4, "flame_on_min": 40}
    assert tuner_core.min_power([low])["source"] == "measuring"
    mp = tuner_core.min_power([low, low])
    assert mp["source"] == "measured"
    assert mp["minutes"] == 80
    assert mp["kw"] == round(0.01 * 60 * 9.77, 1)
    # Hot water or normal-load warm-ups don't count; a setting wins
    assert tuner_core.min_power([low, {**low, "dhw_min": 2}, {**low, "low_load": False}])["minutes"] == 40
    assert tuner_core.min_power([low, low], 6.1) == {"source": "setting", "kw": 6.1, "minutes": None}
    assert "about 5.9 kW" in tuner_core.min_power_line(mp)


def test_boiler_identity_and_reported_min_power() -> None:
    """#107: what the boiler reports about itself; its minimum power ranks between setting and measured."""
    assert tuner_core.boiler_min_power(24.0, 25.0) == 6.0
    assert tuner_core.boiler_min_power(24.0, 0.0) is None  # 0 % is "not supported" on many boilers
    assert tuner_core.boiler_min_power(None, 25.0) is None
    assert tuner_core.boiler_min_power(400.0, 50.0) is None  # outside the plausible range
    low = {"low_load": True, "dhw_min": 0, "gas_used": 0.4, "flame_on_min": 40}
    assert tuner_core.min_power([low, low], None, 6.0) == {"source": "boiler", "kw": 6.0, "minutes": None}
    assert tuner_core.min_power([low, low], 6.1, 6.0)["source"] == "setting"
    assert tuner_core.min_power([low, low], None, None)["source"] == "measured"
    assert "(reported by the boiler)" in tuner_core.min_power_line({"source": "boiler", "kw": 6.0, "minutes": None})
    assert tuner_core.boiler_identity_line({"member_id": 4.0, "max_capacity": 24.0, "min_modulation": 25.0}) == (
        "Boiler: OpenTherm member ID 4, maximum capacity 24 kW, minimum modulation 25%"
    )
    assert tuner_core.boiler_identity_line({"member_id": None, "max_capacity": None, "min_modulation": None}) is None


def test_curve_line() -> None:
    assert tuner_core.curve_line([]) is None
    up = {
        "schema": 3,
        "target": 20.0,
        "start_temp": 18.0,
        "invalid_reasons": [],
        "max_ch": 40.0,
        "outdoor_band": "0_8",
        "flow_above_limit_min": 0,
        "req_above_limit_min": 0,
        "water_peak": 41.0,
    }
    episodes = [
        {**up, "max_ch": 47.5},  # another limit: not counted
        up,
        {**up, "outdoor_band": "below_0", "flow_above_limit_min": 6, "water_peak": 49.0},
        {**up, "invalid_reasons": ["other_room"]},  # other rooms count
        {**up, "invalid_reasons": ["hot_water"]},  # disturbed: not counted
        {**up, "start_temp": 19.8},  # a top-up: not counted
    ]
    assert tuner_core.curve_line(episodes) == (
        "Heating curve data at flow limit 40 °C: 3 warm-ups "
        "(outdoor below 0: 1, 0 to 8: 2, 8 to 15: 0, above 15: 0 °C). "
        "Flow more than 2 °C above the limit in 1 of 3 (highest 49 °C); "
        "requested flow above the limit in 0 of 3"
    )


def test_episode_room_matched_by_id() -> None:
    """other_room follows the room id of the "Room to follow" option, not a room name."""
    followed = tuner_core.analyse(_samples(), {}, "cooled_down", room_id="a", followed_room_id="a")
    assert followed["room_id"] == "a"
    assert followed["room_class"] == "living"
    assert "other_room" not in followed["invalid_reasons"]

    other = tuner_core.analyse(_samples("Bedroom"), {}, "cooled_down", room_id="b", followed_room_id="a")
    assert other["room_id"] == "b"
    assert other["room_class"] == "other"
    assert "other_room" in other["invalid_reasons"]

    # No leading room recorded: never counts
    unknown = tuner_core.analyse(_samples(), {}, "cooled_down", room_id=None, followed_room_id=None)
    assert "other_room" in unknown["invalid_reasons"]


def _warmup(day: int, room_id: str | None, area: str) -> dict:
    record = {
        "start": f"2026-10-{day:02d}T06:00:00+01:00",
        "area": area,
        "target": 21.0,
        "start_temp": 18.0,
        "rise_min": 60,
        "outdoor_band": "0_8",
        "invalid_reasons": [],
    }
    if room_id is not None:
        record["room_id"] = room_id
    return record


def test_warmup_rate_matches_room_id_and_legacy_name() -> None:
    episodes = [
        _warmup(1, None, "Living Room"),  # copied pyscript history: name only
        _warmup(2, None, "living room"),  # name match ignores case
        _warmup(3, "a", "Lounge"),  # same room, renamed since: id wins
        _warmup(4, "b", "Living Room"),  # another room that had the same name
        _warmup(5, None, "Bedroom"),
    ]
    rate, n, _ = night_core.warmup_rate(episodes, room_id="a", room_name="Living Room")
    assert n == 3
    assert rate == pytest.approx(0.05)


def test_episode_water_peak_skips_hot_water_and_stores_flow_limit() -> None:
    samples = _samples()
    for s in samples:
        s["max_ch"] = 40.0
    samples[5].update(dhw=True, water=64.0)  # a short hot-water draw
    e = tuner_core.analyse(samples, {}, "cooled_down", room_id="a", followed_room_id="a")
    assert e["valid"]
    assert e["water_peak"] == 50.0
    assert e["max_ch"] == 40.0
    assert tuner_core.summary_line(e).endswith(", flow limit 40")

    samples[20]["max_ch"] = 47.5  # limit changed on the boiler during the warm-up
    e = tuner_core.analyse(samples, {}, "cooled_down", room_id="a", followed_room_id="a")
    assert "max_ch_changed" in e["invalid_reasons"]
    assert e["max_ch"] == 40.0

    # Without the field nothing changes
    e = tuner_core.analyse(_samples(), {}, "cooled_down", room_id="a", followed_room_id="a")
    assert e["max_ch"] is None
    assert e["valid"]
    assert "flow limit" not in tuner_core.summary_line(e)


def _judged(max_ch: float | None) -> dict:
    return {
        "valid": True,
        "room_class": "living",
        "outdoor_band": "0_8",
        "overshoot": 0.8,
        "flame_starts_per_hour": 1.0,
        "undershoot": 0.0,
        "rise_min": 30,
        "max_ch": max_ch,
    }


def test_recommend_keeps_flow_limits_apart() -> None:
    params = {"kp": 0.7, "ki": 0.003, "kd": 0.0}
    assert tuner_core.recommend([_judged(47.5), _judged(40.0)], params) is None
    rec = tuner_core.recommend([_judged(47.5), _judged(40.0), _judged(40.0)], params)
    assert rec["verdict"] == "overshoot"
    assert rec["param"] == "ki"
    # Older records without the field still group with each other
    assert tuner_core.recommend([_judged(None), _judged(None)], params)["param"] == "ki"


def test_boiler_change_line() -> None:
    now = {"max_ch": 40.0, "dhw_setpoint": 50.0}
    assert tuner_core.boiler_change_line(None, now) is None  # first report: nothing to compare
    assert tuner_core.boiler_change_line(now, now) is None
    assert tuner_core.boiler_change_line({"max_ch": 47.5, "dhw_setpoint": 65.0}, now) == (
        "Boiler settings changed since the last report: max flow 47.5 -> 40 degC, hot water 65 -> 50 degC"
    )
    assert tuner_core.boiler_change_line({"max_ch": 47.5, "dhw_setpoint": 50.0}, now) == (
        "Boiler settings changed since the last report: max flow 47.5 -> 40 degC"
    )
    # Unavailable right now is not a change
    assert tuner_core.boiler_change_line(now, {"max_ch": None, "dhw_setpoint": 50.0}) is None


BOILER = {"learn_max_ch": "sensor.max_ch", "learn_dhw_setpoint": "sensor.dhw_set"}


async def test_gas_split_stores_boiler_settings(hass: HomeAssistant) -> None:
    """Each split day keeps the boiler settings in effect at its end."""
    entry = await _setup(hass, {**EXP, **BOILER})
    runner = entry.runtime_data.learning
    now = dt_util.now()
    day0 = dt_util.start_of_local_day(now) - timedelta(days=1)
    stats = {
        "sensor.gas": [
            {"start": (day0 + timedelta(hours=h)).timestamp(), "change": 0.2 if 6 <= h < 9 else 0.0} for h in range(24)
        ]
    }

    class St:
        def __init__(self, when, state):
            self.last_changed = when
            self.state = state

    history = {
        "binary_sensor.ch_active": [
            St(day0, "off"),
            St(day0 + timedelta(hours=6), "on"),
            St(day0 + timedelta(hours=9), "off"),
        ],
        "binary_sensor.dhw": [St(day0, "off")],
        "binary_sensor.flame": [
            St(day0, "off"),
            St(day0 + timedelta(hours=6), "on"),
            St(day0 + timedelta(hours=9), "off"),
        ],
        "zone.home": [St(day0, "2")],
        # changed on the boiler at 13:00; the setpoint sensor dropped out in the evening
        "sensor.max_ch": [St(day0, "47.5"), St(day0 + timedelta(hours=13), "40")],
        "sensor.dhw_set": [St(day0, "65"), St(day0 + timedelta(hours=20), "unavailable")],
    }
    asked = []

    async def fake_stats(ids, start, end, period, types):
        return stats

    async def fake_history(ids, start, end):
        asked.extend(ids)
        return history

    with (
        patch.object(runner, "_async_statistics", side_effect=fake_stats),
        patch.object(runner, "_async_history", side_effect=fake_history),
    ):
        await runner._async_store_gas_splits(now)

    assert "sensor.max_ch" in asked
    assert "sensor.dhw_set" in asked
    day = (await runner._async_read_gas_days())[day0.date().isoformat()]
    assert day["max_ch"] == 40.0
    assert day["dhw_setpoint"] == 65.0


async def test_gas_split_without_boiler_settings(hass: HomeAssistant) -> None:
    """Not configured: no boiler fields in the record (the gas split test covers the rest)."""
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    now = dt_util.now()
    day0 = dt_util.start_of_local_day(now) - timedelta(days=1)

    class St:
        def __init__(self, when, state):
            self.last_changed = when
            self.state = state

    async def fake_stats(ids, start, end, period, types):
        return {"sensor.gas": [{"start": (day0 + timedelta(hours=h)).timestamp(), "change": 0.0} for h in range(24)]}

    async def fake_history(ids, start, end):
        return {eid: [St(day0, "off")] for eid in ids}

    with (
        patch.object(runner, "_async_statistics", side_effect=fake_stats),
        patch.object(runner, "_async_history", side_effect=fake_history),
    ):
        await runner._async_store_gas_splits(now)
    day = (await runner._async_read_gas_days())[day0.date().isoformat()]
    assert "max_ch" not in day
    assert "dhw_setpoint" not in day


async def test_boiler_setting_change_is_an_event(hass: HomeAssistant) -> None:
    """#119: a changed boiler setting is an event when it changes, not a line at 21:00."""
    hass.states.async_set("sensor.max_ch", "47.5")
    hass.states.async_set("sensor.dhw_set", "65")
    entry = await _setup(hass, {**EXP, **BOILER, "learn_gas": None})
    await hass.async_block_till_done(wait_background_tasks=True)
    runner = entry.runtime_data.learning
    fired = _events(hass, entry)
    assert store.read_state(runner.f_state)["boiler"] == {"max_ch": 47.5, "dhw_setpoint": 65.0}  # remembered at start
    hass.states.async_set("sensor.max_ch", "40")
    hass.states.async_set("sensor.dhw_set", "unavailable")
    await hass.async_block_till_done()
    hass.states.async_set("sensor.dhw_set", "50")
    await hass.async_block_till_done()
    await runner.async_check_boiler()  # nothing changed
    texts = [d["text"] for t, d in fired if t == "boiler_settings_changed"]
    assert texts == [
        "Boiler settings changed since the last report: max flow 47.5 -> 40 degC",
        "Boiler settings changed since the last report: hot water 65 -> 50 degC",
    ]
    state = hass.states.get("event.heating_learning_events")
    assert state.attributes["event_type"] == "boiler_settings_changed"


async def test_gas_window_starts_at_midnight_and_warns_once(hass: HomeAssistant, caplog) -> None:
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    now = dt_util.now()
    day0 = dt_util.start_of_local_day(now) - timedelta(days=1)
    starts = []

    async def fake_stats(ids, start, end, period, types):
        starts.append((period, start))
        if period == "hour":  # gas used, but no burner history at all
            return {
                "sensor.gas": [{"start": (day0 + timedelta(hours=h)).timestamp(), "change": 0.1} for h in range(24)]
            }
        return {}

    async def fake_history(ids, start, end):
        return {}

    with (
        patch.object(runner, "_async_statistics", side_effect=fake_stats),
        patch.object(runner, "_async_history", side_effect=fake_history),
    ):
        await runner._async_gas_summary()
        await runner._async_gas_summary()
    day_start = next(start for period, start in starts if period == "day")
    assert day_start == dt_util.start_of_local_day(now - timedelta(days=365))
    warnings = [r for r in caplog.records if "No burner history" in r.message and r.levelname == "WARNING"]
    assert len(warnings) == 1


def test_report_lines_show_a_dash_for_missing_values() -> None:
    e = tuner_core.analyse(_samples(), {}, "cooled_down", room_id="a", followed_room_id="a")
    e = {**e, "outdoor_avg": None, "water_peak": None, "return_avg": None}
    line = tuner_core.summary_line(e)
    assert "None" not in line
    assert "outside - degC" in line
    assert "return avg -" in line


def test_read_episodes_reads_the_whole_history(tmp_path) -> None:
    from custom_components.cloudless_multiroom_thermostat.learning import store

    path = str(tmp_path / "records.jsonl")
    for i in range(450):  # more than a year of nights, more than the old cap of 200
        store.append_episode(path, {"n": i})
    assert [e["n"] for e in store.read_episodes(path)] == list(range(450))
    assert [e["n"] for e in store.read_episodes(path, 3)] == [447, 448, 449]


def _led_by(room_id: str, followed_then: str) -> dict:
    other = room_id != followed_then
    return {
        **_judged(None),
        "room_id": room_id,
        "area": room_id.title(),
        "room_class": "other" if other else "living",
        "valid": not other,
        "invalid_reasons": ["other_room"] if other else [],
    }


def test_recommend_follows_the_room_followed_now() -> None:
    params = {"kp": 0.7, "ki": 0.003, "kd": 0.0}
    # Two overshooting warm-ups of "b", recorded while "a" was followed
    history = [_led_by("b", "a"), _led_by("b", "a"), _led_by("a", "a")]
    assert tuner_core.recommend(history, params, room_id="b", room_name="B")["param"] == "ki"
    # "a" has one episode of its own: no advice, and b's don't count for it
    assert tuner_core.recommend(history, params, room_id="a", room_name="A") is None
    # Other invalid reasons still count
    spoiled = [{**e, "invalid_reasons": ["other_room", "hot_water"]} for e in history[:2]]
    assert tuner_core.recommend(spoiled, params, room_id="b", room_name="B") is None
    # Old records without room_id match by name
    old = [{k: v for k, v in e.items() if k != "room_id"} for e in history[:2]]
    assert tuner_core.recommend(old, params, room_id="b", room_name="b")["param"] == "ki"


def test_advice_per_room() -> None:
    """#101: every room with enough warm-ups gets its own advice, observe only."""
    params = {"kp": 0.7, "ki": 0.003, "kd": 0.0}
    history = [_led_by("b", "a"), _led_by("b", "a"), _led_by("a", "a"), _led_by("c", "a")]
    rooms = [("a", "A"), ("b", "B"), ("c", "C")]
    out = tuner_core.per_room(history, params, rooms)
    # a and c have one warm-up each: not enough, left out
    assert [r["room_id"] for r in out] == ["b"]
    assert out[0]["room"] == "B"
    assert out[0]["warm_ups"] == 2
    assert out[0]["rec"]["param"] == "ki"
    # A room with enough warm-ups that agree on nothing still shows up, without advice
    calm = {**_led_by("a", "a"), "overshoot": 0.1}
    out = tuner_core.per_room([*history, calm], params, rooms)
    assert {r["room_id"]: r["rec"] for r in out}["a"] is None


def test_for_room_keeps_nights_without_a_room() -> None:
    nights = [{"room_id": "a"}, {"room_id": "b"}, {}]
    assert night_core.for_room(nights, "a") == [{"room_id": "a"}, {}]


def _night_samples(start: str, hours: float, room0: float = 20.0) -> list[dict]:
    """10-minute night samples from start, cooling 0.05 degC per sample, 5 degC outside."""
    t0 = dt_util.parse_datetime(start)
    return [
        {
            "t": (t0 + timedelta(minutes=10 * i)).isoformat(timespec="seconds"),
            "room": round(room0 - 0.05 * i, 2),
            "outdoor": 5.0,
            "wind": None,
            "garden_open": False,
            "sun_up": False,
            "people": 2.0,
        }
        for i in range(int(hours * 6) + 1)
    ]


def test_cooling_per_room() -> None:
    """#102: every room gets its own cooling fit, by the followed room's rules."""
    samples = _night_samples("2026-11-05T00:30:00+01:00", 6)
    for i, smp in enumerate(samples):
        smp["rooms"] = {
            "a": {"t": smp["room"], "open": False},
            "b": {"t": round(18.0 - 0.1 * i, 2), "open": False},  # cools twice as fast
            "c": {"t": 19.0, "open": i == 20},  # window open for a moment
        }
    rooms = night_core.room_nights(samples)
    followed = night_core.analyse(samples, "heating_on")
    assert rooms["a"]["k"] == followed["k"]
    assert rooms["a"]["valid"]
    assert rooms["b"]["valid"]
    assert rooms["b"]["tau_h"] < rooms["a"]["tau_h"]
    assert not rooms["c"]["valid"]
    assert "window" in rooms["c"]["invalid_reasons"]
    # Older nights without rooms are skipped; MIN_NIGHTS valid nights are needed
    nights = [{"rooms": rooms}, {"valid": True}, {"rooms": rooms}]
    per_room = night_core.cooling_per_room(nights, [("a", "A"), ("b", "B"), ("c", "C"), ("d", "D")])
    assert [r["room_id"] for r in per_room] == ["a", "b"]
    assert per_room[0]["nights"] == 2
    assert per_room[0]["tau_h"] == rooms["a"]["tau_h"]


def test_night_after_midnight_can_be_valid() -> None:
    # Heating off at 00:30, back on at 06:30: the quiet part is the same day
    record = night_core.analyse(_night_samples("2026-11-05T00:30:00+01:00", 6), "heating_on")
    assert record["valid"], record["invalid_reasons"]
    assert record["quiet_samples"] >= night_core.MIN_QUIET_SAMPLES
    assert record["evening_drop"] is None  # the heating was on at 21:00


def test_evening_drop_only_when_off_by_21() -> None:
    early = night_core.analyse(_night_samples("2026-11-04T20:00:00+01:00", 10), "heating_on")
    # 21:00 is sample 6 (19.70), 01:00 sample 30 (18.50)
    assert early["evening_drop"] == -1.2
    late = night_core.analyse(_night_samples("2026-11-04T21:54:00+01:00", 9), "heating_on")
    assert late["valid"]
    assert late["evening_drop"] is None


def test_model_learns_k_from_nights_without_an_evening_drop() -> None:
    night = {"valid": True, "k": 0.02, "evening_drop": None}
    assert night_core.model([night, night]) == (None, None, 0)
    with_drop = {"valid": True, "k": 0.03, "evening_drop": -1.0}
    k, drop, n = night_core.model([night, night, with_drop, with_drop])
    assert k == 0.025
    assert drop == -1.0
    assert n == 2


def test_recommend_never_moves_against_the_verdict() -> None:
    overshoot = [_judged(None), _judged(None)]
    # Ki below the known range: clamping would have raised it on overshoot
    rec = tuner_core.recommend(overshoot, {"kp": 0.7, "ki": 0.0002, "kd": 0.0})
    assert rec["outside_range"]
    assert rec["new"] == rec["old"] == 0.0002
    slow = [{**e, "overshoot": 0.1, "rise_min": 90} for e in overshoot]
    # Kp on another scale: clamping would have cut it to 1.5 on a slow warm-up
    rec = tuner_core.recommend(slow, {"kp": 12.0, "ki": 0.003, "kd": 0.0})
    assert rec["param"] == "kp"
    assert rec["outside_range"]
    assert rec["new"] == 12.0
    # Inside the range the 10% step and the limits are unchanged
    rec = tuner_core.recommend(overshoot, {"kp": 0.7, "ki": 0.003, "kd": 0.0})
    assert rec["new"] == 0.0027
    assert not rec["at_limit"]
    assert "outside_range" not in rec
    rec = tuner_core.recommend(overshoot, {"kp": 0.7, "ki": 0.0005, "kd": 0.0})
    assert rec["at_limit"]
    assert rec["new"] == 0.0005


def test_limits_follow_the_flow_limit() -> None:
    assert tuner_core.limits("kp") == (0.3, 1.5)
    assert tuner_core.limits("kp", 40.0) == (0.75, 3.75)
    assert tuner_core.limits("ki", 40.0) == (0.00125, 0.025)
    assert tuner_core.limits("kd", 50.0) == (0.0, 4000.0)
    # 1.75 at a 40 degC limit is 0.7 at 100: inside the range, so advice
    overshoot = [_judged(40.0), _judged(40.0)]
    rec = tuner_core.recommend(overshoot, {"kp": 1.75, "ki": 0.0075, "kd": 0.0})
    assert rec["param"] == "ki"
    assert rec["new"] == 0.00675
    assert "outside_range" not in rec
    # Without a recorded limit the 0 to 100 limits apply, so 1.75 is outside
    slow = [{**e, "max_ch": None, "overshoot": 0.1, "rise_min": 90} for e in overshoot]
    rec = tuner_core.recommend(slow, {"kp": 1.75, "ki": 0.0075, "kd": 0.0})
    assert rec["outside_range"]
    assert rec["high"] == 1.5


async def test_stored_values_shown_after_reload(hass: HomeAssistant) -> None:
    from custom_components.cloudless_multiroom_thermostat.learning import store

    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    office = next(sid for sid, sub in entry.subentries.items() if sub.title == "Office")
    for start in ("2026-11-03T17:00:00+01:00", "2026-11-03T21:00:00+01:00"):
        # Overshooting Office warm-ups while Living is followed (#101)
        store.append_episode(
            runner.f_episodes,
            {
                **_judged(None),
                "start": start,
                "room_id": office,
                "area": "Office",
                "room_class": "other",
                "valid": False,
                "invalid_reasons": ["other_room"],
                "kind": "warm_up",
            },
        )
    store.append_episode(
        runner.f_episodes,
        {
            "start": "2026-11-04T06:30:00+01:00",
            "area": "Living",
            "overshoot": 0.3,
            "rise_min": 34,
            "undershoot": 0.1,
            "flame_starts": 3,
            "condensing_pct": 80,
        },
    )
    store.write_state(
        runner.f_state,
        {"recommendation": {"param": "ki", "old": 0.003, "new": 0.0027, "why": "overshoot", "at_limit": False}},
    )
    store.write_state(
        runner.f_night_state,
        {
            "prediction": {
                "suggested_start": "2026-11-05T06:41:00+01:00",
                "comfort_at": "2026-11-05T07:30:00+01:00",
                "room_at_comfort": 17.1,
                "warmup_min": 49,
                "tau_h": 40.0,
                "evening_drop": -0.8,
                "outdoor_min": 3.0,
                "nights_used": 7,
                "warmups_used": 4,
                "gas_before6": None,
                "gas_after6": None,
            }
        },
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.heating_last_warm_up_overshoot").state == "0.3"
    assert hass.states.get("sensor.heating_pid_advice").state == "ki 0.003 -> 0.0027 (overshoot)"
    night = hass.states.get("sensor.heating_night_prediction")
    assert night.state == "06:41"
    assert night.attributes["warmup_min"] == 49
    per_room = hass.states.get("sensor.heating_pid_advice").attributes["per_room"]
    assert per_room == [
        {"room": "Office", "followed": False, "warm_ups": 2, "advice": "ki 0.003 -> 0.0027 (overshoot above 0.4 degC)"}
    ]
    # Attribute numbers promoted to their own sensors for long-term statistics (#106)
    for name, value in (
        ("last_warm_up_rise_time", "34"),
        ("last_warm_up_undershoot", "0.1"),
        ("last_warm_up_flame_starts", "3"),
        ("last_warm_up_condensing_share", "80"),
        ("predicted_warm_up_time", "49"),
        ("night_cooling_time_constant", "40.0"),
        ("evening_drop", "-0.8"),
    ):
        state = hass.states.get(f"sensor.heating_{name}")
        assert state.state == value, name
        assert state.attributes["state_class"] == "measurement", name
    assert hass.states.get("sensor.heating_last_warm_up_rise_time").attributes["unit_of_measurement"] == "min"
    for name in ("gas_per_degree_day_28_days", "hot_water_gas_rate", "base_gas_use_per_day"):
        assert hass.states.get(f"sensor.heating_{name}") is not None, name


async def test_unreadable_learning_file_does_not_block_heating(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {})
    folder = os.path.join(hass.config.config_dir, DOMAIN, entry.entry_id)
    os.makedirs(folder)
    path = os.path.join(folder, "episode_state.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write("{not json")
    hass.config_entries.async_update_entry(entry, options=EXP)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.learning is not None
    assert not os.path.exists(path)
    assert any(name.startswith("episode_state.json.corrupt-") for name in os.listdir(folder))
    assert hass.states.get("climate.living") is not None


def test_read_state_sets_a_non_object_aside(tmp_path) -> None:
    path = tmp_path / "state.json"
    path.write_text("[1, 2]", encoding="utf-8")
    assert store.read_state(str(path)) == {}
    assert not path.exists()
    assert len(list(tmp_path.glob("state.json.corrupt-*"))) == 1


async def test_learning_start_failure_keeps_heating(hass: HomeAssistant) -> None:
    with patch.object(runner_mod.LearningRunner, "_async_resume_episode", side_effect=RuntimeError("boom")):
        entry = await _setup(hass, EXP)
    assert entry.state is ConfigEntryState.LOADED
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {
            "entity_id": "climate.living",
            "hvac_mode": "heat",
            "temperature": hass.states.get("climate.living").attributes["temperature"],
        },
        blocking=True,
    )
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.heating_winning_room").state == "Living"


def test_recommend_keeps_schemas_apart() -> None:
    def ep(schema):
        return {
            "valid": True,
            "room_class": "living",
            "outdoor_band": "0_8",
            "max_ch": 40.0,
            "overshoot": 0.8,
            "flame_starts_per_hour": 1,
            "undershoot": 0.0,
            "rise_min": 15,
            "schema": schema,
        }

    params = {"kp": 1.0, "ki": 0.005, "kd": 100.0}
    assert tuner_core.recommend([ep(1), ep(2)], params) is None, "one episode of the new schema is not enough"
    assert tuner_core.recommend([ep(1), ep(1)], params)["param"] == "ki", "older records agree among themselves"
    assert tuner_core.recommend([ep(1), ep(2), ep(2)], params)["param"] == "ki"


def _watched(after: list[tuple[float, bool]], **change) -> list[dict]:
    """A 20-minute rise to target 20.0, then one sample per (room, flame) pair; change applies from the first."""
    samples = _samples(minutes=21)  # the last sample reaches 20.0, at minute 20
    for i, (room, flame) in enumerate(after):
        samples.append(
            {**samples[-1], "t": f"2026-11-01T08:{i % 60:02d}:00+01:00", "room": room, "flame": flame, **change}
        )
    return samples


def test_watch_ends_at_the_first_reheat() -> None:
    reach = 20
    # Burner keeps going, goes off, then starts again: the reheat ends the watch
    samples = _watched([(20.2, False)] * 10 + [(20.1, True)] * 5)
    assert tuner_core.watch_end(samples, reach) == (31, "reheat")
    # A hot-water draw lights the burner too, but is not a reheat
    samples = _watched([(20.2, False)] * 10 + [(20.2, True)] * 5, dhw=True)
    assert tuner_core.watch_end(samples, reach) == (None, None)
    # No reheat: the watch runs its full length
    samples = _watched([(20.2, False)] * 95)
    assert tuner_core.watch_end(samples, reach) == (reach + tuner_core.POST_REACH_MIN, "cap")


def test_late_peak_of_the_warm_up_itself_is_kept() -> None:
    """One burner cycle, the room keeps rising for an hour: that overshoot is the warm-up's."""
    after = [(20.0 + 0.01 * i, False) for i in range(60)] + [(20.5, False)] * 40
    e = tuner_core.analyse(_watched(after), {}, "cooled_down", room_id="a", followed_room_id="a")
    assert e["overshoot"] == 0.59
    assert e["watch_end"] == "cap"


def test_heat_after_a_reheat_is_left_out() -> None:
    after = [(20.1, False)] * 10 + [(20.1 + 0.05 * i, True) for i in range(30)]
    e = tuner_core.analyse(_watched(after), {}, "cooled_down", room_id="a", followed_room_id="a")
    assert e["watch_end"] == "reheat"
    assert e["overshoot"] == pytest.approx(0.1, abs=0.01)


def test_target_change_after_a_long_enough_watch_keeps_the_warm_up() -> None:
    after = [(20.1, False)] * 30
    samples = _watched(after) + [{**s, "target": 16.0} for s in _watched([(19.0, False)] * 10)[-10:]]
    e = tuner_core.analyse(samples, {}, "cooled_down", room_id="a", followed_room_id="a")
    assert e["valid"]
    assert e["watch_end"] == "target_changed"
    assert e["watch_min"] == 31
    assert e["undershoot"] == 0.0, "the drop after leaving is not a dip of the warm-up"
    # Changed after 10 minutes: too short a watch to judge
    samples = _watched([(20.1, False)] * 10) + [{**s, "target": 16.0} for s in _watched([(19.0, False)] * 10)[-10:]]
    e = tuner_core.analyse(samples, {}, "cooled_down", room_id="a", followed_room_id="a")
    assert not e["valid"]
    assert "target_changed" in e["invalid_reasons"]


async def test_heating_stopped_after_a_long_enough_watch_keeps_the_warm_up(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**EXP, "learn_room": None})
    runner = entry.runtime_data.learning
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {
            "entity_id": "climate.living",
            "hvac_mode": "heat",
            "temperature": hass.states.get("climate.living").attributes["temperature"],
        },
        blocking=True,
    )
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
    await hass.async_block_till_done()
    temp = 18.0
    for minute in range(70):  # reaches 19.0 after about 34 minutes, burner stays on
        if minute < 40:
            temp += 0.03
        await _minute(hass, runner, temp)
    await hass.services.async_call(
        "climate", "set_hvac_mode", {"entity_id": "climate.living", "hvac_mode": "off"}, blocking=True
    )
    await _minute(hass, runner, temp)
    assert runner._episode is None
    record = _read_jsonl(runner.f_episodes)[-1]
    assert record["valid"], record["invalid_reasons"]
    # Switching the room off changes its target first, which ends the watch the same way
    assert record["watch_end"] in ("heating_stopped", "target_changed")
    assert record["watch_min"] >= tuner_core.MIN_WATCH_MIN


async def test_auto_apply_writes_rounded_advice_and_reports_it(hass: HomeAssistant) -> None:
    written = []

    async def set_value(call):
        written.append((call.data["entity_id"], call.data["value"]))
        hass.states.async_set(call.data["entity_id"], str(call.data["value"]), {"step": 0.0001})

    hass.services.async_register("number", "set_value", set_value)
    entry = await _setup(hass, {**EXP, "learn_auto_apply": True, "learn_room": None})
    runner = entry.runtime_data.learning
    hass.states.async_set("number.kp", "1.75", {"step": 0.01})
    hass.states.async_set("number.ki", "0.0075", {"step": 0.0001})
    params = {"kp": 1.75, "ki": 0.0075, "kd": 0.0}
    history = [
        {
            "start": f"2026-11-0{d}T06:30:00+01:00",
            "valid": True,
            "room_class": "living",
            "outdoor_band": "0_8",
            "overshoot": 0.8,
            "flame_starts_per_hour": 1.0,
            "undershoot": 0.0,
            "rise_min": 30,
            "max_ch": 40.0,
            "schema": 2,
            "params": params,
            "area": "Living",
        }
        for d in (1, 2)
    ]
    for record in history:
        store.append_episode(runner.f_episodes, record)
    rec = runner._round_to_step(tuner_core.recommend(history, params))
    assert rec["new"] == 0.0068  # 0.00675 on the number's 0.0001 step
    state = {}
    await runner._async_autotune(history, params, rec, state)
    assert written == [("number.ki", 0.0068)]
    assert state["auto"]["pending"]["params_after"]["ki"] == 0.0068
    store.write_state(runner.f_state, {"recommendation": rec, **state})

    await runner.async_refresh_live()
    await hass.async_block_till_done()
    advice = hass.states.get("sensor.heating_pid_advice")
    assert advice.state.startswith("ki 0.0075 -> 0.0068 (overshoot")
    assert advice.attributes["mode"] == "auto"
    assert "Checking ki 0.0075 -> 0.0068" in advice.attributes["check"]


async def test_auto_apply_failed_write_keeps_state(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**EXP, "learn_auto_apply": True, "learn_room": None})
    runner = entry.runtime_data.learning
    params = {"kp": 0.7, "ki": 0.003, "kd": 0.0}
    history = [
        {
            "start": f"2026-11-0{d}T06:30:00+01:00",
            "valid": True,
            "room_class": "living",
            "outdoor_band": "0_8",
            "overshoot": 0.8,
            "flame_starts_per_hour": 1.0,
            "undershoot": 0.0,
            "rise_min": 30,
            "max_ch": None,
            "schema": 2,
            "params": params,
        }
        for d in (1, 2)
    ]
    state = {}
    # No number.set_value service registered: the write fails
    await runner._async_autotune(history, params, tuner_core.recommend(history, params), state)
    assert state["auto"].get("pending") is None
    assert state["auto"]["log"][-1]["action"] == "failed"


async def test_auto_apply_off_by_default(hass: HomeAssistant) -> None:
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    assert not runner._auto


def test_top_ups_are_kept_out_of_the_advice() -> None:
    def ep(start_temp: float) -> dict:
        return {**_judged(40.0), "target": 18.0, "start_temp": start_temp, "schema": 3}

    assert tuner_core.episode_kind(ep(17.5)) == "warm_up"
    assert tuner_core.episode_kind(ep(17.85)) == "top_up"
    assert tuner_core.episode_kind(_judged(40.0)) == "warm_up"  # no target or start_temp
    params = {"kp": 1.75, "ki": 0.0075, "kd": 0.0}
    # Two overshooting top-ups ask for nothing; two warm-ups do
    assert tuner_core.recommend([ep(17.85), ep(17.9)], params) is None
    assert tuner_core.recommend([ep(17.0), ep(17.85), ep(17.2)], params)["param"] == "ki"
    line = tuner_core.summary_line(
        {
            **ep(17.85),
            "start": "2026-11-07T12:19:00+01:00",
            "area": "Living",
            "water_peak": None,
            "return_avg": None,
            "flame_starts": 1,
            "outdoor_avg": 6.0,
        }
    )
    assert line.endswith("top-up (not used for advice)")


REC = {"param": "ki", "old": 0.003, "new": 0.0027, "why": "overshoot", "at_limit": False}


async def test_pid_numbers_unavailable_at_start_then_advice_shown(hass: HomeAssistant) -> None:
    """Issue #72: after a restart the ESPHome numbers can still be unavailable."""
    entry = await _setup(hass, {**EXP, "learn_auto_apply": True})
    runner = entry.runtime_data.learning
    store.write_state(runner.f_state, {"recommendation": REC})
    for eid in ("number.kp", "number.ki", "number.kd"):
        hass.states.async_set(eid, "unavailable")
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    advice = hass.states.get("sensor.heating_pid_advice")
    assert advice.state == "PID numbers unavailable"
    assert advice.attributes["mode"] == "auto", "the mode follows the option, not the numbers' availability"
    # The device connects: the stored advice comes back without waiting for an episode
    hass.states.async_set("number.kp", "0.7")
    hass.states.async_set("number.ki", "0.003")
    hass.states.async_set("number.kd", "0")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.heating_pid_advice").state == "ki 0.003 -> 0.0027 (overshoot)"


async def test_no_pid_advice_without_a_firmware_pid(hass: HomeAssistant) -> None:
    """On/off switch or OpenTherm Gateway: no advice and nothing written, even with auto apply on."""
    entry = await _setup(hass, {**EXP, "learn_auto_apply": True})
    runner = entry.runtime_data.learning
    for source in ("switch", "otgw"):
        settings = {**runner.ctl.settings, "heat_source_type": source}
        with patch.object(type(runner.ctl), "settings", new_callable=PropertyMock, return_value=settings):
            assert runner._pid_unsupported.startswith("no PID advice for this heat source")
            assert not runner._auto_on
            assert runner._rec_text(REC) == runner._pid_unsupported


async def test_no_pid_advice_for_numbers_of_another_firmware(hass: HomeAssistant) -> None:
    """Kp, Ki and Kd from another integration are on another scale: no advice, no writes."""
    registry = er.async_get(hass)
    for name in ("kp", "ki", "kd"):
        registry.async_get_or_create("number", "mqtt", f"other_{name}", suggested_object_id=name)
    entry = await _setup(hass, {**EXP, "learn_auto_apply": True})
    runner = entry.runtime_data.learning
    assert "not from ESPHome" in runner._pid_unsupported
    assert not runner._auto_on
    assert "not from ESPHome" in hass.states.get("sensor.heating_pid_advice").state


async def test_pid_advice_for_esphome_numbers(hass: HomeAssistant) -> None:
    registry = er.async_get(hass)
    for name in ("kp", "ki", "kd"):
        registry.async_get_or_create("number", "esphome", f"thermostat_{name}", suggested_object_id=name)
    entry = await _setup(hass, {**EXP, "learn_auto_apply": True})
    runner = entry.runtime_data.learning
    assert runner._pid_unsupported is None
    assert runner._auto_on


async def test_pid_numbers_not_configured(hass: HomeAssistant) -> None:
    options = {k: v for k, v in EXP.items() if k not in ("learn_kp", "learn_ki", "learn_kd")}
    await _setup(hass, options)
    assert hass.states.get("sensor.heating_pid_advice").state == "no PID numbers configured"


async def test_episode_end_while_numbers_unavailable_keeps_the_stored_advice(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**EXP, "learn_room": None})
    runner = await _start_episode(hass, entry, 35)
    store.write_state(runner.f_state, {"recommendation": REC})
    hass.states.async_set("number.ki", "unavailable")
    await hass.async_block_till_done()
    await runner._async_finish([])
    await hass.async_block_till_done()
    assert store.read_state(runner.f_state)["recommendation"] == REC
    hass.states.async_set("number.ki", "0.003")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.heating_pid_advice").state == "ki 0.003 -> 0.0027 (overshoot)"


def test_moved_aside_since(tmp_path) -> None:
    import time

    from custom_components.cloudless_multiroom_thermostat.learning import store

    path = tmp_path / "state.json"
    path.write_text("not json")
    before = time.time() - 1
    assert store.read_state(str(path)) == {}
    names = store.moved_aside_since(str(tmp_path), before)
    assert len(names) == 1
    assert names[0].startswith("state.json.corrupt-")
    assert store.moved_aside_since(str(tmp_path), time.time() + 5) == []


async def test_experimental_settings_move_to_learning(hass: HomeAssistant, entity_registry: er.EntityRegistry) -> None:
    """A system set up before 1.2 keeps its settings and sensor history under the learning names."""
    _states(hass)
    old = {"experimental": True, **{f"exp_{k.removeprefix('learn_')}": v for k, v in EXP.items() if k != "learning"}}
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        options={**old, "away_mode": "eco"},
        version=1,
        minor_version=1,
        subentries_data=[ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None)],
    )
    entry.add_to_hass(hass)
    reg = entity_registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{entry.entry_id}_exp_recommendation",
        config_entry=entry,
        suggested_object_id="heating_advice",
    )
    other = entity_registry.async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_demand", config_entry=entry, suggested_object_id="heating_demand"
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.minor_version == 2
    assert entry.options == {**EXP, "away_mode": "eco"}
    moved = entity_registry.async_get(reg.entity_id)
    assert moved is not None
    assert moved.unique_id == f"{entry.entry_id}_learn_recommendation"  # same entity id, so its history stays
    assert entity_registry.async_get(other.entity_id).unique_id == f"{entry.entry_id}_demand"


async def test_failed_sensor_rename_is_tried_again(hass: HomeAssistant, entity_registry: er.EntityRegistry) -> None:
    """The settings upgrade is only marked done once the sensors are renamed (#568); the heating starts anyway."""
    _states(hass)
    entry = MockConfigEntry(domain=DOMAIN, title="Heating", data=SYSTEM, version=1, minor_version=1)
    entry.add_to_hass(hass)
    old = entity_registry.async_get_or_create("sensor", DOMAIN, f"{entry.entry_id}_exp_recommendation")
    with patch.object(er, "async_migrate_entries", side_effect=ValueError("no")):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.minor_version == 1

    # A sensor that already has the new name is left as it is, and doesn't stop the upgrade
    taken = entity_registry.async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_exp_taken", config_entry=entry, suggested_object_id="old_taken"
    )
    entity_registry.async_get_or_create("sensor", DOMAIN, f"{entry.entry_id}_learn_taken", config_entry=entry)
    entity_registry.async_update_entity(old.entity_id, config_entry_id=entry.entry_id)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.minor_version == 2
    assert entity_registry.async_get(old.entity_id).unique_id == f"{entry.entry_id}_learn_recommendation"
    assert entity_registry.async_get(taken.entity_id).unique_id == f"{entry.entry_id}_exp_taken"


async def test_entry_of_a_newer_version_is_left_alone(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Heating", data=SYSTEM, version=2, minor_version=1)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.MIGRATION_ERROR


async def test_warm_up_sensor_and_event(hass: HomeAssistant) -> None:
    """#119: the warm-up in progress is a sensor; a finished one is an event."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    fired = _events(hass, entry)
    runner = await _start_episode(hass, entry, 3)
    await hass.async_block_till_done()
    state = hass.states.get("sensor.heating_warm_up")
    assert state.state == "warming_up"
    assert state.attributes["room"] == "Living"
    await runner._async_finish([])
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("sensor.heating_warm_up").state == "idle"
    _type, data = next(f for f in fired if f[0] == "warm_up_finished")
    assert data["valid"] is False
    assert "too_short" in data["invalid_reasons"]


async def test_pid_change_is_an_event(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    fired = _events(hass, entry)
    lines = ["- 07:00 ki 0.003 -> 0.0027 applied", "- 06:00 kp 0.7 -> 0.77 kept"]
    with patch.object(live_mod.autotune, "log_lines", return_value=lines):
        runner._fire_pid_changes(["- 06:00 kp 0.7 -> 0.77 kept"], {})
    assert fired == [("pid_changed", {"text": "07:00 ki 0.003 -> 0.0027 applied"})]


def test_switch_point_during_a_warm_up_is_schedule_changed() -> None:
    """#119: a target change by the schedule is told apart from one by hand."""
    base = {"area": "Living", "garden_paused": False, "dhw": False, "max_ch": 40.0}
    first = {**base, "target": 18.0}
    by_hand = {**base, "target": 19.0}
    by_schedule = {**base, "target": 19.0, "by_schedule": True}
    assert tuner_core._target_reason(by_hand) == "target_changed"
    assert tuner_core._target_reason(by_schedule) == "schedule_changed"
    reasons = tuner_core._invalid_reasons([first, by_schedule], 1, "a", "a")
    assert "schedule_changed" in reasons
    assert "target_changed" not in reasons
    assert "target_changed" in tuner_core._invalid_reasons([first, by_hand], 1, "a", "a")


# ------------------------------------------------- edge cases (quality scale test-coverage)
def test_common_parsers() -> None:
    from custom_components.cloudless_multiroom_thermostat.learning import runner_common as common

    assert common._parse_time("not a time", "07:30:00").hour == 7
    noon = dt_util.parse_datetime("2026-12-01T12:00:00+00:00")
    assert common._stat_dt(noon.timestamp()) == noon
    assert common._stat_dt("2026-12-01T12:00:00+00:00") == noon
    assert common._stat_dt(noon) is noon

    class St:
        def __init__(self, minutes: int, state: str) -> None:
            self.last_changed = noon + timedelta(minutes=minutes)
            self.state = state

    states = [St(0, "1.5"), St(5, "unknown"), St(10, "2.5")]
    assert common._value_at(states, noon + timedelta(minutes=7)) == 1.5  # unknown is skipped
    assert common._value_at(states, noon - timedelta(minutes=1)) is None


async def test_night_resume_drops_finishes_or_resumes(hass: HomeAssistant, caplog) -> None:
    caplog.set_level("INFO")
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    night = {"samples": [runner._night_sample()], "gas_start": None, "room_id": "another room"}
    store.write_state(runner.f_night_state, {"night": night})
    await runner._async_resume_night()
    assert runner._night is None
    assert "the room to follow changed" in caplog.text

    store.write_state(runner.f_night_state, {"night": {**night, "room_id": _living_id(entry)}})
    await runner._async_resume_night()
    assert runner._night is not None
    assert "Resumed night started" in caplog.text

    with patch.object(runner, "_any_heating", return_value=True):
        await runner._async_resume_night()
    assert runner._night is None  # heating again: finished (too short to be a night)
    assert "is not a night" in caplog.text
    await runner._async_finish_night("heating_on")  # nothing to finish
    await runner._async_night_sample()  # no night: nothing to sample


async def test_night_times_out_in_the_day(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    freezer.move_to(dt_util.as_utc(dt_util.now().replace(hour=12, minute=0)))
    runner._night = {"samples": [runner._night_sample()], "gas_start": None, "room_id": _living_id(entry)}
    await runner._async_night_sample()
    assert runner._night is None


async def test_predict_and_curve_without_a_room(hass: HomeAssistant, caplog) -> None:
    entry = await _setup(hass, {**EXP, "learn_curve": True})
    runner = entry.runtime_data.learning
    with patch.object(type(runner), "room", new_callable=PropertyMock, return_value=None):
        assert await runner._async_predict() is None
        assert runner._read_curve_learned() == {}
    with patch.object(runner, "_read_curve_learned", side_effect=OSError("disk")):
        await runner._async_refresh_curve()
    assert "Could not read the learned heating curve" in caplog.text
    # A flow limit that can't be written is reported, not raised
    hass.states.async_set("input_number.limit", "40")
    result = await runner._async_write_limit("input_number.limit", 45.0, 40.0, "0_8")
    assert result == "write_failed"
    assert "Could not set the flow limit" in caplog.text


async def test_gas_prices_and_away(hass: HomeAssistant) -> None:
    entry = await _setup(
        hass, {**EXP, "learn_gas_price_before6": "sensor.price_low", "learn_gas_price_after6": "sensor.price_high"}
    )
    runner = entry.runtime_data.learning
    date = (dt_util.now() - timedelta(days=1)).date().isoformat()
    when = runner_mod.dt_util.utcnow() - timedelta(days=3)

    class St:
        def __init__(self, state: str) -> None:
            self.last_changed = when
            self.state = state

    async def history(ids, start, end):
        return {"sensor.price_low": [St("1.10")], "sensor.price_high": [St("1.30")]}

    with patch.object(runner, "_async_history", side_effect=history):
        assert await runner._async_prices(date) == (1.10, 1.30)
    with patch.object(runner, "_async_history", side_effect=RuntimeError("no recorder")):
        assert await runner._async_prices(date) is None
    with patch.object(runner, "_entity", return_value=None):
        assert await runner._async_prices(date) is None
        assert runner._away([], date) is False


async def test_gas_split_only_flags_days_already_split(hass: HomeAssistant) -> None:
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    now = dt_util.now()
    midnight = dt_util.start_of_local_day(now)
    window = [(midnight - timedelta(days=n)).date().isoformat() for n in range(6, 0, -1)]
    for date in window:
        store.append_episode(runner.f_gas_days, {"date": date, "dhw_gas": 0.1, "away": False})
    history = AsyncMock(return_value={})
    with patch.object(runner, "_async_history", history), patch.object(runner, "_async_statistics", AsyncMock()):
        await runner._async_store_gas_splits(now)  # every day split and flagged: nothing to read
        assert history.call_count == 0
        os.remove(runner.f_gas_days)
        for date in window[1:]:
            store.append_episode(runner.f_gas_days, {"date": date, "dhw_gas": 0.1, "away": False})
        store.append_episode(runner.f_gas_days, {"date": window[0], "dhw_gas": 0.1})  # split, not flagged
        await runner._async_store_gas_splits(now)
    assert history.call_count == 1
    assert (await runner._async_read_gas_days())[window[0]]["away"] is False


async def test_history_service_needs_one_system(hass: HomeAssistant) -> None:
    from homeassistant.exceptions import ServiceValidationError

    await _setup(hass, EXP)
    second = MockConfigEntry(domain=DOMAIN, title="Second", data=SYSTEM, options=EXP)
    second.add_to_hass(hass)
    assert await hass.config_entries.async_setup(second.entry_id)
    await hass.async_block_till_done()
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN, "get_learning_history", {"kind": "warm_ups"}, blocking=True, return_response=True
        )
    assert err.value.translation_key == "which_system"


async def test_learning_stop_failure_after_a_failed_start_keeps_heating(hass: HomeAssistant) -> None:
    with (
        patch.object(runner_mod.LearningRunner, "async_start", side_effect=RuntimeError("boom")),
        patch.object(runner_mod.LearningRunner, "async_stop", side_effect=RuntimeError("again")),
    ):
        entry = await _setup(hass, EXP)
        assert entry.state is ConfigEntryState.LOADED


async def test_entry_from_a_newer_version_is_left_alone(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Heating", data=SYSTEM, version=2)
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.MIGRATION_ERROR


async def test_heat_source_for_the_overview_card(hass: HomeAssistant) -> None:
    """The overview card shows the heat source's own state when there are no boiler sensors (#411)."""
    entry = await _setup(hass, EXP)
    attrs = hass.states.get("sensor.heating_winning_room").attributes
    assert attrs["heat_source"] == {
        "type": entry.data["heat_source_type"],
        "entity": entry.data["heat_source_entity"],
    }


async def test_boiler_entities_for_the_card(hass: HomeAssistant) -> None:
    """The Boiler view's flow, return and flow setpoint, from what the integration knows (#343)."""
    entry = await _setup(
        hass,
        {
            **EXP,
            "learn_water": "sensor.flow",
            "learn_return": "sensor.return",
            "learn_flow_request": "sensor.flow_request",
        },
    )
    attrs = hass.states.get("sensor.heating_winning_room").attributes
    assert attrs["boiler_entities"] == {
        "flow_temp": "sensor.flow",
        "return_temp": "sensor.return",
        "flow_setpoint": "sensor.flow_request",
        "boiler": "binary_sensor.ch_active",
        "hot_water": "binary_sensor.dhw",
        "flame": "binary_sensor.flame",
        "outdoor": "sensor.outdoor",
        "kp": "number.kp",
        "ki": "number.ki",
        "kd": "number.kd",
    }
    ctl = entry.runtime_data
    settings = ctl.settings
    with patch.object(
        type(ctl),
        "settings",
        new_callable=PropertyMock,
        return_value={**settings, "flow_setpoint_entity": "number.flow"},
    ):
        assert ctl.boiler_entities()["flow_setpoint"] == "number.flow"  # Flow from the integration
    with patch.object(
        type(ctl),
        "settings",
        new_callable=PropertyMock,
        return_value={**settings, "flow_setpoint_entity": "climate.dl"},
    ):
        assert ctl.boiler_entities()["flow_setpoint"] == "sensor.flow_request"  # a climate has no number to draw
    with patch.object(ctl, "learning", None):
        assert ctl.boiler_entities()["flow_temp"] == "sensor.flow"  # from the settings without the runner


def test_advice_only_on_warm_ups_of_the_pid_that_runs_now() -> None:
    """#354: firmware warm-ups are not judged against the integration's gains, nor the other way round."""
    params = {"kp": 0.7, "ki": 0.003, "kd": 0.0}
    firmware = [_led_by("b", "b"), _led_by("b", "b")]
    flow = [{**e, "schema": tuner_core.SCHEMA_FLOW} for e in firmware]
    assert tuner_core.recommend(firmware, params, room_id="b", room_name="B", flow=True) is None
    assert tuner_core.recommend(firmware, params, room_id="b", room_name="B", flow=False)["param"] == "ki"
    assert tuner_core.recommend(firmware + flow, params, room_id="b", room_name="B", flow=False)["param"] == "ki"
    assert tuner_core.recommend(flow, params, room_id="b", room_name="B", flow=False) is None
    out = tuner_core.per_room([*firmware, flow[0]], params, [("b", "B")], flow=True)
    assert out == [{"room_id": "b", "room": "B", "warm_ups": 1, "other_pid": 2, "rec": None}]
    out = tuner_core.per_room(firmware, params, [("b", "B")])
    assert out[0]["warm_ups"] == 2
    assert out[0]["other_pid"] == 0


def _proven_all_day(room_id: str) -> list[dict]:
    """Proven coast records in every time of day block, enough for the evening too (15 predictions)."""
    return [r for block in ("0_10", "10_13", "13_15", "15_24") for r in _proven(room_id, block, n=15)]


async def _top_up_minutes(hass: HomeAssistant, early_stop: bool) -> tuple[MockConfigEntry, list[dict]]:
    """A warm living room at 18.3 dips to 18.0 and the burner reheats it, with a proven coast model (#164)."""
    entry = await _setup(hass, {**EXP, "learn_gas": None, "learn_early_stop": early_stop})
    runner = entry.runtime_data.learning
    room_id = _living_id(entry)
    runner.hold_records = _proven_all_day(room_id)
    sent: list[dict] = []

    async def _record(self, domain, service, data, key=None):
        if data.get("entity_id") == "climate.boiler":
            sent.append(data)

    with patch("custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call", _record):
        await hass.services.async_call(
            "climate",
            "set_temperature",
            {"entity_id": "climate.living", "hvac_mode": "heat", "temperature": 18.3},
            blocking=True,
        )
        for temp in (18.0, 18.05, 18.15, 18.2):
            await _minute(hass, runner, temp)
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
        await hass.async_block_till_done()
    return entry, sent


async def test_top_up_stops_early_by_the_predicted_coast(hass: HomeAssistant) -> None:
    entry, sent = await _top_up_minutes(hass, early_stop=True)
    ctl = entry.runtime_data
    room_id = _living_id(entry)
    assert sent[0]["temperature"] == 18.3  # the reheat starts on the room's own target
    assert ctl.early_stop(room_id) == 0.2  # half the predicted coast of 0.4
    assert sent[-1]["temperature"] == 18.1  # cut in once the room was within 0.2 of the target
    state = hass.states.get("climate.living")
    assert state.attributes["temperature"] == 18.3  # the room and its TRVs keep the target
    assert "early_stop" in state.attributes["decision"]["adjustments"]
    assert entry.runtime_data.learning._episode["samples"][-1]["early_stop"] == 0.2

    # The top-up ends: the heat source gets the room's target back
    entry.runtime_data.learning._episode = None
    await entry.runtime_data.learning._async_tick()
    assert ctl.early_stop(room_id) == 0.0


def _boiler_target(entry: MockConfigEntry) -> float:
    return 18.3 - entry.runtime_data.early_stop(_living_id(entry))


async def test_early_stop_ends_once_the_target_is_reached(hass: HomeAssistant) -> None:
    """#617: a lower target held until the burner relit, which the lower target itself prevented."""
    entry, _ = await _top_up_minutes(hass, early_stop=True)
    runner = entry.runtime_data.learning
    await _minute(hass, runner, 18.25, flame=False)  # still coasting, short of the target
    assert _boiler_target(entry) == pytest.approx(18.1)
    for temp in (18.3, 18.5, 18.2):
        await _minute(hass, runner, temp, flame=False)
        assert _boiler_target(entry) == 18.3
    assert runner._episode["samples"][0]["early_stop"] == 0.0
    assert max(s["early_stop"] for s in runner._episode["samples"]) == 0.2  # kept for the hold record


async def test_early_stop_ends_when_the_coast_falls_short(hass: HomeAssistant) -> None:
    """#617: the room never reaches its target: the reheat still starts on the room's own target."""
    entry, _ = await _top_up_minutes(hass, early_stop=True)
    runner = entry.runtime_data.learning
    await _minute(hass, runner, 18.25, flame=False)
    for temp in (18.15, 18.15, 18.2):  # falls, and a rise again doesn't bring the stop back
        await _minute(hass, runner, temp, flame=False)
        assert _boiler_target(entry) == 18.3


async def test_early_stop_stays_ended_after_a_restart(hass: HomeAssistant) -> None:
    entry, _ = await _top_up_minutes(hass, early_stop=True)
    runner = entry.runtime_data.learning
    await _minute(hass, runner, 18.3, flame=False)
    await runner._async_save_episode()
    runner._episode = None
    await runner._async_tick()  # what a restart forgets
    await runner._async_resume_episode()
    runner._update_early_stop()
    assert runner._episode["reached"] is not None
    assert _boiler_target(entry) == 18.3


@pytest.mark.parametrize("restart", [False, True])
async def test_early_stop_ends_when_the_target_is_raised(hass: HomeAssistant, restart: bool) -> None:
    """#643: the top-up goes on as a warm-up, which is never stopped early."""
    entry, _ = await _top_up_minutes(hass, early_stop=True)
    ctl = entry.runtime_data
    runner = ctl.learning
    await hass.services.async_call(
        "climate", "set_temperature", {"entity_id": "climate.living", "temperature": 20.0}, blocking=True
    )
    for temp in (18.25, 19.0):
        await _minute(hass, runner, temp)
        assert ctl.early_stop(_living_id(entry)) == 0.0
    if restart:
        await runner._async_save_episode()
        runner._episode = None
        runner._update_early_stop()  # what a restart forgets
        await runner._async_resume_episode()
    await _minute(hass, runner, 19.9)  # within the old offset of the new target
    assert ctl.early_stop(_living_id(entry)) == 0.0


async def test_no_early_stop_by_default(hass: HomeAssistant) -> None:
    entry, sent = await _top_up_minutes(hass, early_stop=False)
    assert entry.runtime_data.early_stop(_living_id(entry)) == 0.0
    assert {d["temperature"] for d in sent} == {18.3}


async def test_no_early_stop_on_a_warm_up(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**EXP, "learn_gas": None, "learn_early_stop": True})
    runner = entry.runtime_data.learning
    room_id = _living_id(entry)
    runner.hold_records = _proven_all_day(room_id)
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": "climate.living", "hvac_mode": "heat", "temperature": 19.0},
        blocking=True,
    )
    for temp in (18.0, 18.5, 18.85):
        await _minute(hass, runner, temp)
    assert runner._episode is not None
    assert entry.runtime_data.early_stop(room_id) == 0.0


async def test_early_stopped_top_ups_step_the_factor(hass: HomeAssistant) -> None:
    """Three early-stopped top-ups that still reached the target: the room's factor steps up (#164)."""
    entry = await _setup(hass, {**EXP, "learn_gas": None, "learn_early_stop": True})
    runner = entry.runtime_data.learning
    room_id = _living_id(entry)
    for day in range(10, 13):
        samples = [{**x, "early_stop": 0.2} for x in _top_up(coast=0.3)]
        start = f"2026-11-{day}T11:00:00+01:00"
        record = {"start": start, "room_id": room_id, "target": 18.0, "start_temp": 17.85, "outdoor_avg": 5.0}
        store.append_episode(runner.f_episodes, record)
        store.write_samples(runner.dir, start, {"start": start, "kind": "top_up", "samples": samples})
    await hass.async_add_executor_job(runner._update_hold)
    assert runner.early_stop_factors == {room_id: {"factor": 0.6, "streak": 0}}
    assert _read_json(runner.f_early_stop) == runner.early_stop_factors


async def test_records_fitted_before_353_are_fitted_again_without_the_request(hass: HomeAssistant) -> None:
    """A flow-mode warm-up fitted with the wrong request is fitted once more, and only the new record counts (#353)."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    room_id = _living_id(entry)
    start = "2026-12-14T07:12:00+01:00"
    episode = {"start": start, "room_id": room_id, "schema": 4, "target": 19.0, "start_temp": 17.0, "outdoor_avg": 5.0}
    store.append_episode(runner.f_episodes, episode)
    store.write_samples(runner.dir, start, {"start": start, "kind": "warm_up", "samples": []})
    old = {"schema": 1, "start": start, "room_id": room_id, "band": "0_8", "fit": {"reason": "no_samples"}}
    store.append_episode(runner.f_heatup, old)
    for _ in range(2):  # the second run finds nothing left to do
        records = await hass.async_add_executor_job(runner._update_heatup)
    assert [r.get("req_dropped") for r in records] == [True]
    assert len(store.read_episodes(runner.f_heatup)) == 2


async def test_top_ups_fitted_before_353_are_measured_again_without_stepping_the_factor(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    room_id = _living_id(entry)
    start = "2026-12-14T11:00:00+01:00"
    episode = {"start": start, "room_id": room_id, "schema": 4, "target": 18.0, "start_temp": 17.85, "outdoor_avg": 5.0}
    store.append_episode(runner.f_episodes, episode)
    store.write_samples(runner.dir, start, {"start": start, "kind": "top_up", "samples": []})
    store.append_episode(runner.f_hold, {"schema": 1, "start": start, "room_id": room_id, "band": "0_8"})
    records = await hass.async_add_executor_job(runner._update_hold)
    assert [r.get("req_dropped") for r in records] == [True]
    assert runner.early_stop_factors == {}


async def test_concurrent_model_updates_write_each_record_once(hass: HomeAssistant) -> None:
    """The start job and a warm-up finish both update the heat-up model: a missing record is written once, not twice."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    room_id = _living_id(entry)
    start = "2026-12-14T07:12:00+01:00"
    store.append_episode(
        runner.f_episodes,
        {"start": start, "room_id": room_id, "schema": 4, "target": 19.0, "start_temp": 17.0, "outdoor_avg": 5.0},
    )
    store.write_samples(runner.dir, start, {"start": start, "kind": "warm_up", "samples": []})
    read = store.read_episodes

    def slow_read(path: str) -> list[dict]:
        # Hold what was read for a moment: the other update reads the same file before this one writes
        records = read(path)
        time.sleep(0.1)
        return records

    with patch.object(runner_mod.store, "read_episodes", slow_read):
        await asyncio.gather(
            runner._async_load_heatup(),
            runner._async_extra(runner._update_heatup, "the heat-up model"),
        )
    assert [r["start"] for r in store.read_episodes(runner.f_heatup)] == [start]


async def test_failed_record_write_keeps_the_warm_up(hass: HomeAssistant, caplog) -> None:
    entry = await _setup(hass, {**EXP, "learn_room": None})
    runner = await _start_episode(hass, entry, 10)
    with patch.object(store, "append_episode", side_effect=OSError("disk full")):
        await runner._async_finish([])
    assert "will try again" in caplog.text
    assert _read_json(runner.f_episode_state)["episode"]["samples"]
    assert store.read_episodes(runner.f_episodes) == []
    await runner.async_stop()  # the disk works again
    assert len(store.read_episodes(runner.f_episodes)) == 1


async def test_recorded_warm_up_is_not_picked_up_again(hass: HomeAssistant) -> None:
    """A crash after the record was written, before the saved progress was cleared."""
    entry = await _setup(hass, {**EXP, "learn_room": None})
    runner = await _start_episode(hass, entry, 10)
    saved = _read_json(runner.f_episode_state)
    await runner._async_finish([])
    assert _read_json(runner.f_episode_state) == {}
    store.write_state(runner.f_episode_state, saved)
    await runner._async_resume_episode()
    assert runner._episode is None
    assert _read_json(runner.f_episode_state) == {}


async def test_recorded_night_is_not_picked_up_again(hass: HomeAssistant) -> None:
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    night = {"samples": [runner._night_sample()], "gas_start": None, "room_id": _living_id(entry)}
    store.append_episode(runner.f_nights, {"start": night["samples"][0]["t"]})
    store.write_state(runner.f_night_state, {"night": night})
    await runner._async_resume_night()
    assert runner._night is None
    assert _read_json(runner.f_night_state)["night"] is None


@pytest.mark.parametrize("episode", [{"samples": []}, {"samples": [{"t": "x"}]}, "text"])
async def test_odd_saved_progress_is_moved_aside(hass: HomeAssistant, episode) -> None:
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    store.write_state(runner.f_episode_state, {"episode": episode})
    await runner._async_resume_episode()
    store.write_state(runner.f_night_state, {"night": episode})
    await runner._async_resume_night()
    assert runner._episode is None
    assert runner._night is None
    assert not os.path.exists(runner.f_episode_state)
    assert not os.path.exists(runner.f_night_state)


async def test_read_error_leaves_the_curve_state_alone(hass: HomeAssistant, caplog) -> None:
    entry = await _setup(hass, EXP)
    runner = entry.runtime_data.learning
    store.write_state(runner.f_curve_state, {"before": 55.0})
    with patch.object(store, "read_state", side_effect=OSError("busy")):
        await runner._async_load_curve_state()
        await runner._async_curve_tick()
        await runner._async_curve_missed({"outdoor_band": "cold"})
    assert "the heating curve waits" in caplog.text
    assert _read_json(runner.f_curve_state) == {"before": 55.0}
    await runner._async_load_curve_state()
    assert runner._curve_state == {"before": 55.0}


async def test_read_errors_do_not_stop_learning_from_starting(hass: HomeAssistant, caplog) -> None:
    with patch.object(store, "read_state", side_effect=OSError("busy")):
        entry = await _setup(hass, EXP)
        await entry.runtime_data.learning._async_on_started(hass)
    assert "Learning features failed to start" not in caplog.text
    assert "Could not pick up the warm-up in progress" in caplog.text
    assert "Could not pick up the night in progress" in caplog.text


async def test_a_hanging_night_forecast_times_out(hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch) -> None:
    from homeassistant.core import SupportsResponse

    from custom_components.cloudless_multiroom_thermostat.learning import runner_night

    runner, _asked = await _forecast_retry_setup(hass, fail_times=0)

    async def hang(call):
        await asyncio.Event().wait()

    hass.services.async_register("weather", "get_forecasts", hang, supports_response=SupportsResponse.ONLY)
    monkeypatch.setattr(runner_night, "FORECAST_TIMEOUT", 0)
    await runner._async_predict()
    assert runner._forecast_missing
