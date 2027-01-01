"""Schedule data model (#112, #113): pure rules, no Home Assistant."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.cloudless_multiroom_thermostat.schedule import (
    MAX_POINTS_PER_DAY,
    MAX_PRESETS,
    PRESET_OFF,
    ScheduleError,
    builtin_presets,
    current_occurrence,
    current_point,
    default_week,
    empty_data,
    local_instant,
    next_change,
    occurrences,
    one_block_week,
    preset_temperature,
    slug,
    sync_rooms,
    validate_data,
    validate_presets,
    validate_week,
)

IDS = ["eco", "warm", "sleep"]


def _pt(time: str, preset: str = "warm", **extra) -> dict:
    return {"time": time, "preset": preset, **extra}


def _week(*days: list) -> list:
    return [list(d) for d in days] + [[] for _ in range(7 - len(days))]


# ---------------------------------------------------------------- presets
def test_builtin_presets_are_eco_and_warm() -> None:
    assert [p["id"] for p in builtin_presets()] == ["eco", "warm"]
    assert all(p["builtin"] for p in builtin_presets())


def test_added_preset_is_not_builtin() -> None:
    presets = validate_presets([*builtin_presets(), {"id": "sleep", "name": "Sleep", "builtin": True}])
    assert presets[-1] == {"id": "sleep", "name": "Sleep", "builtin": False}


@pytest.mark.parametrize(
    ("presets", "message"),
    [
        ([{"id": "eco", "name": "Eco"}], "can't be removed"),
        ([*builtin_presets(), {"id": "off", "name": "Off"}], "Off is fixed"),
        ([*builtin_presets(), {"id": "eco", "name": "Eco 2"}], "listed twice"),
        ([*builtin_presets(), {"id": "comfy", "name": "eco"}], "Two presets"),
        ([*builtin_presets(), {"id": "Sleep", "name": "Sleep"}], "lower case"),
        ([*builtin_presets(), {"id": "sleep", "name": " "}], "needs a name"),
    ],
)
def test_bad_presets_are_refused(presets, message) -> None:
    with pytest.raises(ScheduleError, match=message):
        validate_presets(presets)


def test_at_most_ten_presets() -> None:
    extra = [{"id": f"p{i}", "name": f"P{i}"} for i in range(MAX_PRESETS - 2)]
    assert len(validate_presets([*builtin_presets(), *extra])) == MAX_PRESETS
    with pytest.raises(ScheduleError, match="At most 10"):
        validate_presets([*builtin_presets(), *extra, {"id": "one_more", "name": "One more"}])


# ------------------------------------------------------------ switch points
def test_week_is_sorted_and_gets_mode_at() -> None:
    week = validate_week(_week([_pt("16:00"), _pt("07:00", "eco")]), IDS)
    assert week[0] == [
        {"time": "07:00", "preset": "eco", "mode": "at"},
        {"time": "16:00", "preset": "warm", "mode": "at"},
    ]


def test_off_and_added_presets_are_allowed() -> None:
    week = validate_week(_week([_pt("22:00", "sleep"), _pt("23:00", PRESET_OFF)]), IDS)
    assert [p["preset"] for p in week[0]] == ["sleep", "off"]


def test_empty_days_are_fine_but_not_an_empty_week() -> None:
    assert validate_week(_week([_pt("00:00")]), IDS)[1] == []
    with pytest.raises(ScheduleError, match="at least one"):
        validate_week(_week(), IDS)


@pytest.mark.parametrize(
    ("day", "message"),
    [
        ([_pt("07:10")], "15 minute"),
        ([_pt("24:00")], "HH:MM"),
        ([_pt("7:00")], "HH:MM"),
        ([_pt("07:00", "party")], "Unknown preset"),
        ([_pt("07:00", mode="soon")], "at or by"),
        ([_pt("07:00"), _pt("07:00", "eco")], "share a time"),
    ],
)
def test_bad_switch_points_are_refused(day, message) -> None:
    with pytest.raises(ScheduleError, match=message):
        validate_week(_week(day), IDS)


def test_at_most_twelve_points_per_day() -> None:
    day = [_pt(f"{h:02d}:00") for h in range(MAX_POINTS_PER_DAY)]
    validate_week(_week(day), IDS)
    with pytest.raises(ScheduleError, match="At most 12"):
        validate_week(_week([*day, _pt("23:00")]), IDS)


def test_week_needs_seven_days() -> None:
    with pytest.raises(ScheduleError, match="7 days"):
        validate_week([[_pt("00:00")]] * 6, IDS)


def test_one_block_week() -> None:
    week = one_block_week("eco")
    assert validate_week(week, IDS) == week
    assert all(day == [{"time": "00:00", "preset": "eco", "mode": "at"}] for day in week)


def test_default_week() -> None:
    week = default_week()
    assert validate_week(week, IDS) == week
    assert all(
        [(p["time"], p["preset"]) for p in day] == [("00:00", "eco"), ("07:00", "warm"), ("22:00", "eco")]
        for day in week
    )


# ------------------------------------------------------ room temperatures
def _data() -> dict:
    data = empty_data()
    data["presets"] = validate_presets([*builtin_presets(), {"id": "sleep", "name": "Sleep"}])
    sync_rooms(data, {"living": (15.0, 20.5), "office": (15.0, 19.0)})
    data["temperatures"]["living"]["sleep"] = 16.0
    return data


def test_preset_not_used_means_off() -> None:
    data = _data()
    assert preset_temperature(data, "living", "sleep") == 16.0
    assert preset_temperature(data, "office", "sleep") is None
    assert preset_temperature(data, "living", PRESET_OFF) is None


# ------------------------------------------------------------- sync_rooms
def test_new_rooms_get_eco_and_warm_from_the_room_form() -> None:
    data = empty_data()
    assert sync_rooms(data, {"living": (15.0, 20.5)})
    assert data["temperatures"] == {"living": {"eco": 15.0, "warm": 20.5}}
    assert data["rooms"] == {}  # no schedule yet: #115 decides what that means


def test_room_form_wins_for_eco_and_warm_and_added_presets_stay() -> None:
    data = _data()
    assert sync_rooms(data, {"living": (16.0, 21.0), "office": (15.0, 19.0)})
    assert data["temperatures"]["living"] == {"eco": 16.0, "warm": 21.0, "sleep": 16.0}
    assert not sync_rooms(data, {"living": (16.0, 21.0), "office": (15.0, 19.0)})


def test_room_without_handed_over_values_keeps_its_own() -> None:
    data = _data()
    assert not sync_rooms(data, {"living": (None, None), "office": (None, None)})
    assert data["temperatures"]["living"]["warm"] == 20.5


def test_new_room_without_values_gets_the_defaults() -> None:
    data = empty_data()
    sync_rooms(data, {"attic": (None, 21.0)}, defaults=(14.0, 19.0))
    assert data["temperatures"]["attic"] == {"eco": 14.0, "warm": 21.0}


def test_removed_room_loses_its_column_schedule_and_override() -> None:
    data = _data()
    data["rooms"]["office"] = {"scheduling": "on", "week": one_block_week("eco")}
    data["overrides"]["office"] = {"target": 21.0}
    assert sync_rooms(data, {"living": (15.0, 20.5)})
    assert "office" not in data["temperatures"]
    assert "office" not in data["rooms"]
    assert "office" not in data["overrides"]


# ---------------------------------------------------------- validate_data
def test_round_trip() -> None:
    data = _data()
    data["rooms"]["living"] = {"scheduling": "on", "week": one_block_week("warm")}
    data["rooms"]["office"] = {"scheduling": "off", "week": None}
    assert validate_data(data) == data


def test_room_column_gets_missing_presets_as_not_used() -> None:
    data = _data()
    del data["temperatures"]["office"]["sleep"]
    assert validate_data(data)["temperatures"]["office"]["sleep"] is None


@pytest.mark.parametrize(
    "breakage",
    [
        lambda d: d.update(presets="eco"),
        lambda d: d["rooms"].update(living={"scheduling": "maybe", "week": None}),
        lambda d: d["rooms"].update(living={"scheduling": "on", "week": None}),
        lambda d: d["rooms"].update(living={"scheduling": "on", "week": _week([_pt("07:00", "party")])}),
    ],
)
def test_broken_data_is_refused(breakage) -> None:
    data = _data()
    breakage(data)
    with pytest.raises(ScheduleError):
        validate_data(data)


def test_round_trip_keeps_every_part() -> None:
    data = _data()
    data["rooms"]["living"] = {"scheduling": "on", "week": one_block_week("warm")}
    data["overrides"]["living"] = {
        "target": 21.0,
        "preset": None,
        "until": "2026-12-01T22:00:00+00:00",
        "keep_away": True,
    }
    data["suspended"] = True
    data["unsuspended"] = ["living"]
    data["guest"] = {"until": "2026-12-02T08:00:00+00:00"}
    data["sun"] = {
        "living": {"point": "07:00", "status": "holding", "check_at": "2026-12-01T09:00:00+00:00"},
        "office": {"point": "08:00", "status": "started", "check_at": None, "retries": 1, "retry_at": "x"},
    }
    data["manual"] = {
        "office": {"until": "2026-12-01T20:00:00+00:00", "restore": {"hvac_on": False, "target": 17.0, "preset": None}},
        "living": {"until": None, "restore": {"hvac_on": True, "target": 19.0, "preset": "warm"}},
    }
    clean = validate_data(data)
    assert clean == data
    assert clean["overrides"] is not data["overrides"]  # a copy, not the stored object


def test_missing_parts_get_their_defaults() -> None:
    clean = validate_data({"presets": builtin_presets()})
    assert clean == empty_data()
    assert clean["suspended"] is False
    assert clean["guest"] is None


def test_temperatures_become_floats() -> None:
    data = _data()
    data["temperatures"]["office"]["eco"] = 15
    data["temperatures"]["office"]["warm"] = "19.5"
    clean = validate_data(data)
    assert clean["temperatures"]["office"]["eco"] == 15.0
    assert isinstance(clean["temperatures"]["office"]["eco"], float)
    assert clean["temperatures"]["office"]["warm"] == 19.5


def test_rooms_taken_out_of_the_suspend_are_dropped_without_a_suspend() -> None:
    data = _data()
    data["unsuspended"] = ["living"]
    assert validate_data(data)["unsuspended"] == []
    data["suspended"] = 1
    data["unsuspended"] = [7]
    clean = validate_data(data)
    assert clean["suspended"] is True
    assert clean["unsuspended"] == ["7"]


def test_odd_sun_and_manual_records_are_dropped_not_refused() -> None:
    data = _data()
    data["sun"] = {
        "a": "nonsense",
        "b": {"point": 7, "status": "holding"},
        "c": {"point": "07:00", "status": "done"},
        "d": {"point": "07:00", "status": "pending"},
    }
    data["manual"] = {
        "a": "nonsense",
        "b": {"until": 5, "restore": {"hvac_on": True, "target": 19.0}},
        "c": {"until": None, "restore": {"hvac_on": True}},
        "d": {"until": None, "restore": {"hvac_on": True, "target": "warm"}},
        "e": {"until": None},
        "f": {"until": None, "restore": {"hvac_on": 1, "target": "18", "preset": 3}},
    }
    clean = validate_data(data)
    assert clean["sun"] == {"d": {"point": "07:00", "status": "pending", "check_at": None}}
    assert clean["manual"] == {"f": {"until": None, "restore": {"hvac_on": True, "target": 18.0, "preset": "3"}}}
    data["sun"] = data["manual"] = "nonsense"
    clean = validate_data(data)
    assert clean["sun"] == {}
    assert clean["manual"] == {}


@pytest.mark.parametrize(
    ("breakage", "message"),
    [
        (lambda d: d.update(presets=None), None),
        (lambda d: d.update(temperatures=[]), "Preset temperatures must be an object per room"),
        (lambda d: d["temperatures"].update(office=[]), "Preset temperatures of room office must be an object"),
        (lambda d: d.update(rooms=[]), "Room schedules must be an object per room"),
        (lambda d: d["rooms"].update(living="on"), "Room living: scheduling must be on or off"),
        (lambda d: d.update(overrides=[]), "Overrides must be an object per room"),
        (lambda d: d.update(unsuspended="living"), "Rooms taken out of the suspend must be a list"),
        (lambda d: d.update(guest="yes"), "Guest mode must be an object with an optional end time"),
        (lambda d: d.update(guest={"until": 5}), "Guest mode must be an object with an optional end time"),
    ],
)
def test_broken_parts_are_refused_with_a_reason(breakage, message) -> None:
    data = _data()
    breakage(data)
    with pytest.raises(ScheduleError) as err:
        validate_data(data)
    if message:
        assert str(err.value) == message


def test_data_that_is_not_an_object_is_refused() -> None:
    with pytest.raises(ScheduleError, match="Stored schedule data is not an object"):
        validate_data(["presets"])


def test_empty_data_has_every_part() -> None:
    assert empty_data() == {
        "presets": builtin_presets(),
        "temperatures": {},
        "rooms": {},
        "overrides": {},
        "suspended": False,
        "unsuspended": [],
        "guest": None,
        "sun": {},
        "manual": {},
        "comfort": {},
    }


# ----------------------------------------------------- evaluation (#224)
# Pure tests of the switch point evaluation, daylight saving days included.

AMS = ZoneInfo("Europe/Amsterdam")


def _every_day(*day: dict) -> list[list[dict]]:
    return [list(day) for _ in range(7)]


def test_local_instant_on_a_normal_day() -> None:
    assert local_instant(date(2026, 12, 1), 7 * 60, AMS) == datetime(2026, 12, 1, 6, 0, tzinfo=UTC)
    assert local_instant(date(2026, 7, 1), 7 * 60 + 15, AMS) == datetime(2026, 7, 1, 5, 15, tzinfo=UTC)


def test_local_instant_in_the_skipped_hour_fires_at_the_jump() -> None:
    # 2026-03-29: clocks go from 02:00 to 03:00 (01:00 UTC)
    jump = datetime(2026, 3, 29, 1, 0, tzinfo=UTC)
    assert local_instant(date(2026, 3, 29), 2 * 60, AMS) == jump
    assert local_instant(date(2026, 3, 29), 2 * 60 + 30, AMS) == jump
    assert local_instant(date(2026, 3, 29), 3 * 60, AMS) == jump
    assert local_instant(date(2026, 3, 29), 3 * 60 + 15, AMS) == jump + timedelta(minutes=15)
    assert local_instant(date(2026, 3, 29), 60 + 45, AMS) == datetime(2026, 3, 29, 0, 45, tzinfo=UTC)


def test_local_instant_in_the_repeated_hour_is_the_first() -> None:
    # 2026-10-25: 03:00 summer time becomes 02:00 winter time, 02:30 happens twice
    assert local_instant(date(2026, 10, 25), 2 * 60 + 30, AMS) == datetime(2026, 10, 25, 0, 30, tzinfo=UTC)
    assert local_instant(date(2026, 10, 25), 3 * 60, AMS) == datetime(2026, 10, 25, 2, 0, tzinfo=UTC)


def test_occurrences_cover_three_weeks_in_order() -> None:
    week = _every_day(_pt("00:00", "eco"), _pt("07:00", "warm"), _pt("22:00", "eco"))
    now = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)  # a Wednesday
    items = occurrences(week, now, AMS)
    assert len(items) == 3 * 7 * 3
    instants = [i for i, _ in items]
    assert instants == sorted(instants)
    # Monday of last week, 00:00 local
    assert instants[0] == datetime(2026, 11, 22, 23, 0, tzinfo=UTC)
    assert instants[-1] == datetime(2026, 12, 13, 21, 0, tzinfo=UTC)


def test_current_point_holds_over_midnight() -> None:
    week = [[_pt("07:00", "warm"), _pt("22:00", "eco")] for _ in range(7)]
    early = datetime(2026, 12, 2, 4, 0, tzinfo=UTC)  # 05:00 local, before the first point today
    instant, point = current_occurrence(week, early, AMS)
    assert point["preset"] == "eco"
    assert instant == datetime(2026, 12, 1, 21, 0, tzinfo=UTC)  # yesterday 22:00 local
    at_seven = datetime(2026, 12, 2, 6, 0, tzinfo=UTC)
    assert current_point(week, at_seven, AMS)["preset"] == "warm"  # a point at now counts


def test_next_change_skips_points_to_the_same_preset() -> None:
    week = _every_day(_pt("00:00", "eco"), _pt("06:00", "eco"), _pt("07:00", "warm"), _pt("22:00", "eco"))
    now = datetime(2026, 12, 2, 3, 0, tzinfo=UTC)  # 04:00 local, on eco
    instant, point = next_change(week, now, AMS)
    assert point["preset"] == "warm"
    assert instant == datetime(2026, 12, 2, 6, 0, tzinfo=UTC)


def test_next_change_is_after_now_not_at_now() -> None:
    week = _every_day(_pt("00:00", "eco"), _pt("07:00", "warm"), _pt("22:00", "eco"))
    at_seven = datetime(2026, 12, 2, 6, 0, tzinfo=UTC)
    instant, point = next_change(week, at_seven, AMS)
    assert point["preset"] == "eco"
    assert instant == datetime(2026, 12, 2, 21, 0, tzinfo=UTC)


def test_next_change_of_one_block_is_the_next_midnight() -> None:
    now = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
    instant, point = next_change(one_block_week("eco"), now, AMS)
    assert point["preset"] == "eco"
    assert instant == datetime(2026, 12, 2, 23, 0, tzinfo=UTC)


def test_slug() -> None:
    assert slug("Sleep", set()) == "sleep"
    assert slug("Late night!", set()) == "late_night"
    assert slug("Sleep", {"sleep"}) == "sleep_2"
    assert slug("Sleep", {"sleep", "sleep_2"}) == "sleep_3"
    assert slug("Off", set()) == "off_2"
    assert slug("!!!", set()) == "preset"
    assert slug("A" * 40, set()) == "a" * 28
    assert slug("  Café  au lait ", set()) == "caf_au_lait"


def test_every_schedule_error_has_a_translated_message() -> None:
    """Service calls show these keys (#363): each needs its text, with the same placeholders."""
    import json
    import os
    import re
    from pathlib import Path

    if "MUTANT_UNDER_TEST" in os.environ:
        pytest.skip("scans schedule.py source, which mutmut rewrites into trampolines")
    root = Path(__file__).parent.parent / "custom_components" / "cloudless_multiroom_thermostat"
    messages = json.loads((root / "translations" / "en.json").read_text())["exceptions"]
    source = (root / "schedule.py").read_text()
    calls = re.findall(r"raise ScheduleError\((.*?)\)\n", source, re.S)
    keyed = [(m.group(1), call) for call in calls if (m := re.search(r'",\s*"(\w+)"', call))]
    assert len(keyed) == 20  # every check a service call can hit
    for key, call in keyed:
        assert key in messages, key
        assert set(re.findall(r"(\w+)=", call)) == set(re.findall(r"{(\w+)}", messages[key]["message"])), key
    assert "invalid_schedule_data" in messages


def test_schedule_error_keeps_its_key_and_placeholders() -> None:
    with pytest.raises(ScheduleError) as err:
        validate_presets([*builtin_presets(), {"id": "eco", "name": "Eco 2"}])
    assert (err.value.key, err.value.placeholders) == ("preset_twice", {"preset": "eco"})
    assert str(err.value) == "Preset 'eco' is listed twice"


@pytest.mark.parametrize(
    "record",
    [
        "nonsense",
        {"until": None},
        {"target": "warm", "until": None},
        {"target": float("nan"), "until": None},
        {"target": 21.0, "until": 5},
        {"target": 21.0, "until": "later"},
        {"target": 21.0, "until": "2026-12-01T22:00:00"},
    ],
)
def test_odd_overrides_are_dropped_not_refused(record) -> None:
    data = _data()
    data["overrides"] = {"living": record}
    assert validate_data(data)["overrides"] == {}


def test_override_with_parts_missing_gets_defaults() -> None:
    data = _data()
    data["overrides"] = {"living": {"target": "21"}}
    assert validate_data(data)["overrides"] == {
        "living": {"target": 21.0, "preset": None, "until": None, "keep_away": False}
    }


@pytest.mark.parametrize("retries", ["once", None, float("inf")])
def test_sun_record_with_odd_retries_is_dropped(retries) -> None:
    data = _data()
    data["sun"] = {"living": {"point": "07:00", "status": "started", "retries": retries}}
    assert validate_data(data)["sun"] == {}


def test_unreadable_end_times_drop_the_record() -> None:
    data = _data()
    data["guest"] = {"until": "tomorrow"}
    data["manual"] = {"office": {"until": "later", "restore": {"hvac_on": True, "target": 19.0}}}
    clean = validate_data(data)
    assert clean["guest"] is None
    assert clean["manual"] == {}
