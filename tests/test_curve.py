"""Heating curve: flow limit per outdoor band (#167): pure functions, no Home Assistant."""

from __future__ import annotations

from custom_components.cloudless_multiroom_thermostat.learning import curve_core

ROOM = "living"


def _ep(
    start: str,
    *,
    kind: str = "top_up",
    room_id: str = ROOM,
    target: float = 20.0,
    burn: int = 6,
    water: float | None = 40.0,
    outdoor: float = 5.0,
    max_ch: float = 40.0,
    **extra,
) -> dict:
    """An episode record as tuner_core stores it; kind decides the start temperature."""
    return {
        "start": start,
        "room_id": room_id,
        "target": target,
        "start_temp": target - (0.2 if kind == "top_up" else 2.0),
        "outdoor_avg": outdoor,
        "max_ch": max_ch,
        "flame_on_min": burn,
        "dhw_min": 0,
        "water_peak": water,
        "low_load": False,
        "valid": True,
        "schema": 3,
        **extra,
    }


def _day(day: int, *, gap: int = 60, burn: int = 6, outdoor: float = 5.0, water: float = 40.0) -> list[dict]:
    """Five top-ups an hour apart on one day: four hold intervals."""
    return [
        _ep(
            f"2026-11-{day:02d}T{10 + i * gap // 60:02d}:{i * gap % 60:02d}:00+01:00",
            burn=burn,
            outdoor=outdoor,
            water=water,
        )
        for i in range(5)
    ]


def test_interval_turns_duty_into_the_flow_that_holds() -> None:
    first = _ep("2026-11-20T10:00:00+01:00", burn=6, water=40.0)
    second = _ep("2026-11-20T11:00:00+01:00")
    m = curve_core.interval(first, second)
    assert m["gap_min"] == 60
    assert m["burn_min"] == 6
    assert m["duty"] == 0.1
    # 6 min at 40 degC water, then the radiators cool toward the room (25 min constant)
    # for 54 min: the mean water is 29.4 degC, well above the plain duty formula's 22
    assert m["hold_flow"] == 29.4


def test_interval_prefers_the_water_at_flame_off_and_leaves_out_hot_water() -> None:
    first = _ep("2026-11-20T10:00:00+01:00", burn=8, water=45.0, dhw_min=2)
    second = _ep("2026-11-20T11:00:00+01:00")
    hold = {"measure": {"burn_min": 6, "water_at_off": 38.0}}
    m = curve_core.interval(first, second, hold)
    assert m["burn_min"] == 6
    assert m["water"] == 38.0
    assert m["hold_flow"] == 28.4


def test_interval_refuses_what_is_not_a_hold() -> None:
    first = _ep("2026-11-20T10:00:00+01:00")
    assert curve_core.interval(first, _ep("2026-11-20T11:00:00+01:00", kind="warm_up"))["reason"] == "not_holding"
    assert curve_core.interval(first, _ep("2026-11-20T11:00:00+01:00", target=21.0))["reason"] == "target_changed"
    assert curve_core.interval(first, _ep("2026-11-20T10:05:00+01:00"))["reason"] == "gap"
    assert curve_core.interval(first, _ep("2026-11-20T14:00:00+01:00"))["reason"] == "gap"
    low = _ep("2026-11-20T10:00:00+01:00", low_load=True)
    assert curve_core.interval(low, _ep("2026-11-20T11:00:00+01:00"))["reason"] == "low_load"
    shower = {"measure": {"reason": "hot_water"}}
    assert curve_core.interval(first, _ep("2026-11-20T11:00:00+01:00"), shower)["reason"] == "hot_water"
    no_flame = _ep("2026-11-20T10:00:00+01:00", burn=0)
    assert curve_core.interval(no_flame, _ep("2026-11-20T11:00:00+01:00"))["reason"] == "no_data"


def test_pairs_follow_each_room_on_its_own() -> None:
    eps = [
        _ep("2026-11-20T10:00:00+01:00"),
        _ep("2026-11-20T10:30:00+01:00", room_id="office"),
        _ep("2026-11-20T11:00:00+01:00"),
        _ep("2026-11-20T12:00:00+01:00", kind="warm_up"),
        _ep("2026-11-20T13:00:00+01:00"),
    ]
    pairs = [(a["start"][11:16], b["start"][11:16]) for a, b in curve_core.pairs(eps)]
    # The office top-up has no next episode yet; a warm-up never starts a pair
    assert pairs == [("10:00", "11:00"), ("11:00", "12:00")]


def _records(eps: list[dict]) -> list[dict]:
    records: list[dict] = []
    for first, second in curve_core.pairs(eps):
        records.append(curve_core.record(first, second, None, records))
    return records


def test_each_hold_is_predicted_from_the_earlier_ones_in_its_band() -> None:
    records = _records(_day(18) + _day(19))
    holds = [r for r in records if "hold_flow" in r]
    # 4 per day; the night between the days is too long a gap
    assert len(holds) == 8
    assert records[4]["reason"] == "gap"
    assert all(r["prediction"] is None for r in holds[:5])
    assert holds[5]["prediction"] == {"hold_flow": 29.4, "n": 5, "error": 0.0}
    cold = _records(_day(18) + _day(19, outdoor=-2.0))
    assert all(r["prediction"] is None for r in cold if r["band"] == "below_0")


def test_suggestion_is_hold_flow_plus_headroom() -> None:
    eps = _day(17) + _day(18) + [_ep("2026-11-19T07:00:00+01:00", kind="warm_up", flow_req_avg=24.0)]
    s = curve_core.summary(_records(eps), eps, ROOM, "Living Room")
    v = s["bands"]["0_8"]
    assert s["limit"] == 40.0
    assert v["holds"] == 8
    assert v["hold_flow"] == 29.4
    assert v["use"] == 0.6
    assert v["warm_ups"] == 1
    assert v["suggested"] == 34.5
    assert v["why"] == "hold_flow"
    line = curve_core.summary_line(s)
    assert line.startswith("- Heating curve (learned, never applied): Living Room, now 40 °C.")
    assert (
        "0 to 8 °C: holds at about 29.4 °C (8), predicted within 0.0, warm-ups ask 60% of the limit (1), suggested limit 34.5 °C"
        in line
    )


def test_never_suggests_less_while_warm_ups_use_the_full_limit() -> None:
    eps = _day(17) + _day(18) + [_ep("2026-11-19T07:00:00+01:00", kind="warm_up", flow_req_avg=38.0)]
    v = curve_core.summary(_records(eps), eps, ROOM, "Living Room")["bands"]["0_8"]
    assert v["use"] == 0.95
    assert v["suggested"] == 40.0
    assert v["why"] == "warm_ups_use_the_limit"


def test_no_suggestion_before_enough_holds() -> None:
    eps = _day(18)
    s = curve_core.summary(_records(eps), eps, ROOM, "Living Room")
    v = s["bands"]["0_8"]
    assert v["holds"] == 4
    assert v["suggested"] is None
    assert "suggested" not in curve_core.summary_line(s)
    assert curve_core.summary([], [], ROOM, "Living Room") is None


def test_suggestion_stays_inside_the_flow_limit_range() -> None:
    assert curve_core._round_limit(21.2) == 25.0
    assert curve_core._round_limit(31.2) == 31.5
    assert curve_core._round_limit(95.0) == 80.0


def test_flow_mode_warm_ups_before_353_are_left_out() -> None:
    """Their flow_req_avg is the firmware's request sensor, stuck at the limit (#353)."""
    old = _ep("2026-11-19T07:00:00+01:00", kind="warm_up", flow_req_avg=40.0, schema=4)
    assert curve_core.warm_ups([old], ROOM) == []
    new = {**old, "flow_req_avg": 20.0, "flow_req_source": "integration"}
    assert curve_core.warm_ups([old, new], ROOM) == [new]


def test_hold_flow_is_never_below_the_plain_duty_formula() -> None:
    for burn, gap in [(6, 45), (4, 120), (30, 40), (10, 10), (12, 10)]:
        plain = 20.0 + min(burn / gap, 1.0) * 20.0
        assert curve_core.hold_flow(20.0, 40.0, burn, gap) >= plain - 1e-9
    # A burn that fills the gap holds at the water temperature itself
    assert curve_core.hold_flow(20.0, 40.0, 10, 10) == 40.0
    # Water at or below the room: nothing to hold with, the target
    assert curve_core.hold_flow(20.0, 19.0, 6, 60) == 20.0


def test_hold_flow_rises_with_slower_cooling() -> None:
    quick = curve_core.hold_flow(18.0, 40.0, 6, 45)
    assert 18.0 < quick < 40.0
    # Invented numbers of a house like the one that showed the bias: about 31 degC, not 21
    assert 30.0 < quick < 32.0


def test_old_records_are_recalculated_with_their_predictions() -> None:
    old_hold = 22.0  # schema 1: target + duty x (water - target) = 20 + 0.1 x 20
    records = [
        {
            "schema": 1,
            "start": f"2026-11-{day:02d}T10:00:00+01:00",
            "room_id": ROOM,
            "band": "0_8",
            "target": 20.0,
            "water": 40.0,
            "burn_min": 6,
            "gap_min": 60,
            "duty": 0.1,
            "hold_flow": old_hold,
            "prediction": None if day < 7 else {"hold_flow": old_hold, "n": 5, "error": 0.0},
        }
        for day in range(1, 8)
    ]
    records.append({"schema": 1, "start": "2026-11-08T10:00:00+01:00", "room_id": ROOM, "band": "0_8", "reason": "gap"})
    assert curve_core.upgrade(records) is True
    holds = [r for r in records if "hold_flow" in r]
    assert all(r["hold_flow"] == 29.4 and r["schema"] == curve_core.SCHEMA for r in holds)
    assert holds[-1]["prediction"] == {"hold_flow": 29.4, "n": 6, "error": 0.0}
    assert records[-1]["schema"] == 1  # a record without a hold flow is left as it is
    # Nothing left to recalculate
    assert curve_core.upgrade(records) is False
