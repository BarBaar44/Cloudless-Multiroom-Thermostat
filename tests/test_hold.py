"""Hold profile: coast after top-ups (#163): pure functions, no Home Assistant."""

from __future__ import annotations

from custom_components.cloudless_multiroom_thermostat.learning import hold_core


def _top_up(
    *, hour: int = 11, burn: int = 7, coast: float = 0.3, after: int = 30, target: float = 18.0, dip: float = 0.15
) -> list[dict]:
    """A warm room that dips, gets one burn back to target, then coasts up and cools again."""
    samples = []
    room = target - dip
    for i in range(burn + after):
        minute = i % 60
        t = f"2026-11-19T{hour + (i // 60):02d}:{minute:02d}:00+01:00"
        flame = i < burn
        if flame:
            room = target - dip + dip * (i + 1) / burn  # back at target as the flame stops
        elif i - burn <= 10:
            room = target + coast * (i - burn) / 10  # the coast, from target as the flame stops
        else:
            room -= 0.01
        samples.append(
            {
                "t": t,
                "room": round(room, 2),
                "target": target,
                "flame": flame,
                "dhw": False,
                "garden_paused": False,
                "flow_req": 40.0 if flame else 0.0,
                "water": 42.0,
            }
        )
    return samples


def test_measure_finds_the_coast() -> None:
    m = hold_core.measure(_top_up(coast=0.3))
    assert m["coast"] == 0.3
    assert m["at_off"] == 0.0
    assert m["dip"] == 0.13  # lowest room sample of the burn
    assert m["burn_min"] == 7
    assert m["flow_req_max"] == 40.0
    assert m["req_at_limit_min"] is None  # no flow limit in these samples
    capped = hold_core.measure([{**x, "max_ch": 40.0} for x in _top_up()])
    assert capped["req_at_limit_min"] == 7  # the whole burn at the limit
    assert m["hour"] == 11
    assert m["block"] == "10_13"


def test_measure_refuses_what_it_cannot_judge() -> None:
    assert hold_core.measure([])["reason"] == "no_data"
    no_burn = [{**s, "flame": False} for s in _top_up()]
    assert hold_core.measure(no_burn)["reason"] == "no_burn"
    endless = [{**s, "flame": True} for s in _top_up()]
    assert hold_core.measure(endless)["reason"] == "burn_not_ended"
    assert hold_core.measure(_top_up(after=5))["reason"] == "too_short"
    samples = _top_up()
    for s in samples[1:5]:
        s["dhw"] = True
    assert hold_core.measure(samples)["reason"] == "hot_water"


def _relit(coast_rooms: list[float], early_stop: float = 0.3) -> list[dict]:
    """A top-up cut at 17.89, then these minutes with the burner off, then a reheat to 18.1."""

    def s(room: float, flame: bool, stop: float = 0.0) -> dict:
        return {
            "t": "2026-11-19T09:00:00+01:00",
            "room": room,
            "target": 18.0,
            "flame": flame,
            "dhw": False,
            "early_stop": stop,
        }

    off = [s(r, False, early_stop) for r in coast_rooms]
    reheat = [s(17.8, True), s(17.9, True), s(18.0, True), *[s(18.1, False)] * 10]
    return [s(17.79, False), s(17.79, True), s(17.89, True), *off, *reheat]


def test_a_reheat_is_not_part_of_the_coast() -> None:
    """#641: the reheat's rise made a top-up that fell short look like it reached the target."""
    m = hold_core.measure(_relit([17.89] * 10 + [17.94] * 5 + [17.79]))
    assert m["coast"] == 0.05
    assert m["at_off"] == -0.11
    assert hold_core.next_factor(None, {"early_stop": 0.3, "measure": m}) == {"factor": 0.5, "streak": 0}
    # Fallen and relit within 10 minutes: the coast has still been seen
    assert hold_core.measure(_relit([17.89, 17.94, 17.79]))["coast"] == 0.05
    # Relit within 10 minutes with the room still rising: nothing to judge
    assert hold_core.measure(_relit([17.89, 17.94]))["reason"] == "too_short"


def test_short_cycling_is_one_burn() -> None:
    m = hold_core.measure(_relit([17.89, 17.9], early_stop=0.0))
    assert m["at_off"] == 0.1  # when the flame stopped for good
    assert m["coast"] == 0.0
    still_on = _relit([17.89, 17.9], early_stop=0.0)[:7]
    assert hold_core.measure(still_on)["reason"] == "too_short"


def test_a_hot_water_flame_is_not_the_burn() -> None:
    samples = _top_up()
    draw = {**samples[0], "flame": True, "dhw": True, "room": 17.8}
    pause = {**samples[0], "flame": False, "room": 17.8}
    assert hold_core.measure([draw, pause, *samples]) == hold_core.measure(samples) | {"dip": 0.2}


def test_a_target_change_ends_the_data_but_keeps_the_coast_before_it() -> None:
    samples = _top_up(coast=0.3)
    for s in samples[25:]:
        s["target"] = 10.0  # schedule off after the coast was seen
    assert hold_core.measure(samples)["coast"] == 0.3
    samples = _top_up(coast=0.3)
    for s in samples[9:]:
        s["garden_paused"] = True  # window open right after the burn
    assert hold_core.measure(samples)["reason"] == "too_short"


def test_blocks() -> None:
    assert hold_core.block_of(7) == "0_10"
    assert hold_core.block_of(12) == "10_13"
    assert hold_core.block_of(14) == "13_15"
    assert hold_core.block_of(19) == "15_24"


def _ep(start: str, outdoor: float = 5.0) -> dict:
    return {"start": start, "room_id": "r1", "outdoor_avg": outdoor, "params": {"kp": 1.9}, "valid": True}


def test_each_top_up_is_predicted_from_the_earlier_ones() -> None:
    records: list[dict] = []
    for i in range(6):
        rec = hold_core.record(_ep(f"2026-11-1{i}T11:00:00+01:00"), {"samples": _top_up(coast=0.3)}, records)
        records.append(rec)
    assert [r["prediction"] is None for r in records] == [True] * 5 + [False]
    last = records[-1]["prediction"]
    assert last == {"coast": 0.3, "n": 5, "source": "cell", "error": 0.0}


def test_the_block_stands_in_until_the_band_has_enough() -> None:
    records = [
        hold_core.record(_ep(f"2026-11-1{i}T11:00:00+01:00", outdoor=5.0), {"samples": _top_up(coast=0.3)}, [])
        for i in range(5)
    ]
    rec = hold_core.record(_ep("2026-11-20T11:00:00+01:00", outdoor=10.0), {"samples": _top_up(coast=0.5)}, records)
    assert rec["band"] == "8_15"
    assert rec["prediction"]["source"] == "block"
    assert rec["prediction"]["error"] == -0.2
    # the afternoon has no history: nothing to predict from
    rec = hold_core.record(_ep("2026-11-20T16:00:00+01:00"), {"samples": _top_up(hour=16)}, records)
    assert rec["prediction"] is None


def test_without_samples() -> None:
    rec = hold_core.record(_ep("2026-11-01T11:00:00+01:00"), None, [])
    assert rec["measure"] == {"reason": "no_samples"}
    assert rec["prediction"] is None


def test_summary_and_report_line() -> None:
    records: list[dict] = []
    for i in range(6):
        records.append(hold_core.record(_ep(f"2026-11-1{i}T11:00:00+01:00"), {"samples": _top_up(coast=0.3)}, records))
    records.append(
        hold_core.record(_ep("2026-11-17T16:00:00+01:00"), {"samples": _top_up(hour=16, coast=0.8)}, records)
    )
    per_room = hold_core.summary(records, [("r1", "Living Room"), ("r2", "Bedroom")])
    assert len(per_room) == 1
    room = per_room[0]
    assert room["top_ups"] == 7
    assert room["blocks"]["10_13"]["coasts"] == 6
    assert room["blocks"]["10_13"]["median"] == 0.3
    assert room["blocks"]["15_24"]["median"] == 0.8
    line = hold_core.summary_line(per_room)
    assert line.startswith("- Coast after top-ups")
    assert "10:00 to 13:00 0.30 °C (6), predicted within 0.00" in line
    assert "after 15:00 0.80 °C (1)" in line
    assert hold_core.summary_line([]) is None


def test_flow_mode_top_ups_before_353_have_no_request() -> None:
    episode = {"start": "s", "room_id": "a", "outdoor_avg": 5.0, "schema": 4}
    assert hold_core.record(episode, {"samples": _top_up()}, [])["measure"]["flow_req_max"] is None
    sent = {**episode, "flow_req_source": "integration"}
    assert hold_core.record(sent, {"samples": _top_up()}, [])["measure"]["flow_req_max"] == 40.0


def _proven(
    room_id: str = "r1", block: str = "10_13", coast: float = 0.4, error: float = 0.1, n: int = 6
) -> list[dict]:
    """Hold records of one room and block, each predicted within error."""
    return [
        {
            "room_id": room_id,
            "block": block,
            "band": "0_8",
            "measure": {"coast": coast},
            "prediction": {"coast": coast, "error": error if i % 2 else -error},
        }
        for i in range(n)
    ]


def test_early_stop_starts_at_half_the_predicted_coast() -> None:
    """Half the predicted coast to start with, rounded to 0.1 (#164)."""
    stop = hold_core.early_stop(_proven(coast=0.4), "r1", "10_13", "0_8")
    assert stop == {"offset": 0.2, "coast": 0.4, "factor": 0.5, "error": 0.1, "n": 6}
    assert hold_core.early_stop(_proven(coast=0.4), "r1", "10_13", "0_8", factor=1.0)["offset"] == 0.3  # capped


def test_no_early_stop_before_the_model_proved_itself() -> None:
    assert hold_core.early_stop(_proven(n=4), "r1", "10_13", "0_8") is None  # too few coasts and predictions
    assert hold_core.early_stop(_proven(error=0.2), "r1", "10_13", "0_8") is None  # predictions too far off
    assert hold_core.early_stop(_proven(coast=0.05), "r1", "10_13", "0_8") is None  # nothing left to stop
    assert hold_core.early_stop(_proven(), "r1", "13_15", "0_8") is None  # another time of day
    assert hold_core.early_stop(_proven(), "r2", "10_13", "0_8") is None  # another room
    assert hold_core.early_stop(_proven(), "r1", None, "0_8") is None
    unpredicted = [{**r, "prediction": None} for r in _proven(n=9)]
    assert hold_core.early_stop(unpredicted, "r1", "10_13", "0_8") is None


def test_evening_needs_more_predictions() -> None:
    """After 15:00 the coast is largest and its bias still moves: 15 predictions first."""
    assert hold_core.early_stop(_proven(block="15_24", n=14), "r1", "15_24", "0_8") is None
    assert hold_core.early_stop(_proven(block="15_24", n=15), "r1", "15_24", "0_8")["offset"] == 0.2


def _stopped(at_off: float, coast: float) -> dict:
    return {"early_stop": 0.2, "measure": {"at_off": at_off, "coast": coast}}


def test_factor_steps_up_after_three_good_top_ups_and_back_on_a_miss() -> None:
    state = None
    for _ in range(3):
        state = hold_core.next_factor(state, _stopped(-0.2, 0.25))  # peaked 0.05 above target
    assert state == {"factor": 0.6, "streak": 0}
    state = hold_core.next_factor(state, _stopped(-0.2, 0.2))  # exactly on target counts as reached
    assert state == {"factor": 0.6, "streak": 1}
    state = hold_core.next_factor(state, _stopped(-0.2, 0.1))  # ended below target
    assert state == {"factor": 0.5, "streak": 0}
    assert hold_core.next_factor(state, _stopped(-0.2, 0.1)) == {"factor": 0.5, "streak": 0}  # never below the start
    capped = {"factor": 1.0, "streak": 2}
    assert hold_core.next_factor(capped, _stopped(0.0, 0.1)) == {"factor": 1.0, "streak": 0}


def test_factor_ignores_top_ups_without_an_early_stop() -> None:
    assert hold_core.next_factor(None, {"measure": {"at_off": 0.0, "coast": 0.3}}) is None
    assert hold_core.next_factor(None, {"early_stop": 0.2, "measure": {"reason": "too_short"}}) is None


def test_coast_is_over_once_a_stopped_room_falls_with_the_burner_off() -> None:
    def minutes(*rows: tuple[float | None, float, bool]) -> list[dict]:
        return [{"room": r, "early_stop": e, "flame": f, "dhw": False} for r, e, f in rows]

    assert not hold_core.coast_over(minutes((18.0, 0.0, False), (17.8, 0.0, False)))  # no stop yet
    assert not hold_core.coast_over(minutes((17.8, 0.2, False), (17.9, 0.2, False), (None, 0.2, False)))
    assert not hold_core.coast_over(minutes((17.9, 0.2, True), (17.8, 0.2, True)))  # still burning
    assert hold_core.coast_over(minutes((17.9, 0.2, False), (17.8, 0.2, False), (17.9, 0.0, False)))
    hot_water = [{**x, "dhw": True} for x in minutes((17.9, 0.2, True), (17.8, 0.2, True))]
    assert hold_core.coast_over(hot_water)  # that flame isn't for the radiators


def test_record_keeps_the_early_stop() -> None:
    samples = [{**x, "early_stop": 0.2 if i > 3 else 0.0} for i, x in enumerate(_top_up())]
    ep = {"start": samples[0]["t"], "room_id": "r1", "outdoor_avg": 5.0, "params": {}, "valid": True}
    rec = hold_core.record(ep, {"samples": samples}, [])
    assert rec["early_stop"] == 0.2
    assert "early_stop" not in hold_core.record(ep, {"samples": _top_up()}, [])
