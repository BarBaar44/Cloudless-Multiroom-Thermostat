"""Pure tests of the gas per degree-day and night cooling analysis (#224)."""

from __future__ import annotations

import math

import pytest

from custom_components.cloudless_multiroom_thermostat.experimental import gas_core, night_core

# --------------------------------------------------------------------- gas


def _days(n: int, *, gas: float, outdoor: float, start: int = 1) -> dict[str, float]:
    return {f"2026-11-{d:02d}": gas for d in range(start, start + n)}, {
        f"2026-11-{d:02d}": outdoor for d in range(start, start + n)
    }


def test_build_days_skips_today_glitches_and_missing_values() -> None:
    gas = {"2026-11-01": 2.0, "2026-11-02": -1.0, "2026-11-03": 25.0, "2026-11-04": 3.0, "2026-11-05": None}
    outdoor = {"2026-11-01": 8.0, "2026-11-02": 8.0, "2026-11-03": 8.0, "2026-11-04": 8.0, "2026-11-05": 8.0}
    days = gas_core.build_days(gas, outdoor, "2026-11-04")
    assert [d["date"] for d in days] == ["2026-11-01"]
    assert days[0]["dd"] == 10.0


def test_build_days_takes_the_stored_split_away_and_cost() -> None:
    split = {"2026-11-01": {"dhw_gas": 0.4, "heating_gas": 1.6, "away": True, "cost": 2.5}}
    days = gas_core.build_days({"2026-11-01": 2.0}, {"2026-11-01": 8.0}, "2026-11-02", split)
    assert days[0]["dhw_gas"] == 0.4
    assert days[0]["heating_gas"] == 1.6
    assert days[0]["away"] is True
    assert days[0]["cost"] == 2.5


def test_base_gas_from_summer_days_and_not_enough_days() -> None:
    gas, outdoor = _days(4, gas=0.5, outdoor=19.0)
    days = gas_core.build_days(gas, outdoor, "2026-12-01")
    assert gas_core.base_gas(days) == (None, 4, "summer")
    gas, outdoor = _days(5, gas=0.5, outdoor=19.0)
    days = gas_core.build_days(gas, outdoor, "2026-12-01")
    assert gas_core.base_gas(days) == (0.5, 5, "summer")


def test_base_gas_prefers_the_measured_split() -> None:
    days = [{"dhw_gas": v, "dd": 10.0, "gas": 3.0} for v in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8)]
    assert gas_core.base_gas(days) == (0.55, 6, "measured")


def test_summary_without_a_base() -> None:
    gas, outdoor = _days(3, gas=3.0, outdoor=8.0)
    s = gas_core.summary(gas_core.build_days(gas, outdoor, "2026-12-01"))
    assert s["base"] is None
    assert s["w7"] is None
    assert "no baseline yet (0/5 days without heating)" in gas_core.summary_line(s)


def test_summary_windows_leave_away_days_out() -> None:
    summer_gas, summer_out = _days(5, gas=0.5, outdoor=19.0)
    winter_gas, winter_out = _days(10, gas=3.5, outdoor=8.0, start=10)
    split = {"2026-11-19": {"away": True}}
    days = gas_core.build_days({**summer_gas, **winter_gas}, {**summer_out, **winter_out}, "2026-12-01", split)
    s = gas_core.summary(days)
    assert s["base"] == 0.5
    assert s["base_source"] == "summer"
    assert s["away_28"] == 1
    # 7 home days at 10 degree-days each, 3.0 m3 heating gas each
    assert s["w7"]["dd"] == 70.0
    assert s["w7"]["per_dd"] == 0.3
    line = gas_core.summary_line(s)
    assert "(nobody home, not counted)" in line
    assert "7 days 0.300 m3/dd" in line
    assert "1 away day in the last 28 left out" in line


def test_summary_line_shows_split_cost_and_short_windows() -> None:
    s = {
        "base": 0.5,
        "base_days": 5,
        "base_source": "measured",
        "last": {"date": "2026-11-30", "gas": 3.0, "dd": 2.0, "cost": 4.2, "dhw_gas": 0.5, "heating_gas": 2.5},
        "w7": {"per_dd": None, "dd": 3.0},
        "w28": {"per_dd": 0.25, "dd": 40.0},
        "away_28": 2,
        "rate": {"source": "setting", "rate": 0.02},
    }
    line = gas_core.summary_line(s)
    assert "cost 4.20" in line
    assert "(0.50 hot water, 2.50 heating)" in line
    assert "7 days n/a (3.0 dd)" in line
    assert "2 away days" in line
    assert line.endswith("; hot water rate 0.0200 m3/min (setting)")


@pytest.mark.parametrize(
    ("rate", "text"),
    [
        (None, ""),
        ({"source": "measured", "rate": 0.021, "minutes": 75}, "; hot water rate 0.0210 m3/min measured over 75 min"),
        (
            {"source": "default", "rate": 0.019, "minutes": 12},
            "; hot water rate 0.0190 m3/min default, measuring (12/60 min)",
        ),
    ],
)
def test_rate_line(rate, text) -> None:
    assert gas_core.rate_line(rate) == text


# ------------------------------------------------------------------- night

FORECAST = [("2026-12-01T21:00:00+01:00", 6.0), ("2026-12-02T03:00:00+01:00", 2.0), ("2026-12-02T09:00:00+01:00", 4.0)]


def test_simulate_cools_towards_the_outdoor_temperature() -> None:
    points = night_core.simulate(20.0, "2026-12-01T21:00:00+01:00", FORECAST, 0.05, "2026-12-02T00:30:00+01:00")
    assert points[0] == ("2026-12-01T21:00:00+01:00", 20.0)
    assert points[-1][0] == "2026-12-02T00:30:00+01:00"
    assert len(points) == 5  # 3 full hours and a half
    temps = [t for _, t in points]
    assert temps == sorted(temps, reverse=True)
    assert 17.0 < temps[-1] < 18.0  # about 3.5 h at a time constant of 20 h, 4 to 6 degC outside


def test_simulate_without_forecast_keeps_the_start() -> None:
    assert night_core.simulate(20.0, "2026-12-01T21:00:00+01:00", [("x", None)], 0.05, "2026-12-02T07:00:00+01:00") == [
        ("2026-12-01T21:00:00+01:00", 20.0)
    ]


def test_outdoor_at_interpolates_and_holds_the_ends() -> None:
    fc = [(0, 6.0), (360, 2.0)]
    assert night_core._outdoor_at(fc, -10) == 6.0
    assert night_core._outdoor_at(fc, 180) == 4.0
    assert night_core._outdoor_at(fc, 500) == 2.0


def test_predicted_at() -> None:
    prediction = {"points": [("2026-12-02T01:00:00+01:00", 19.0), ("2026-12-02T02:00:00+01:00", 18.0)]}
    assert night_core.predicted_at(prediction, "2026-12-02T00:30:00+01:00") is None
    assert night_core.predicted_at(prediction, "2026-12-02T01:30:00+01:00") == pytest.approx(18.5)
    assert night_core.predicted_at(prediction, "2026-12-02T03:00:00+01:00") == 18.0  # just past: hold
    assert night_core.predicted_at(prediction, "2026-12-02T05:00:00+01:00") is None
    assert night_core.predicted_at({}, "2026-12-02T01:30:00+01:00") is None


def _night(k: float, drop: float) -> dict:
    return {"valid": True, "k": k, "evening_drop": drop}


def _morning(day: int, start_temp: float, rise_min: int, band: str = "0_8") -> dict:
    return {
        "room_id": "living",
        "start": f"2026-11-{day:02d}T06:00:00+01:00",
        "start_temp": start_temp,
        "target": 19.0,
        "rise_min": rise_min,
        "outdoor_band": band,
        "invalid_reasons": [],
    }


def test_predict_still_learning() -> None:
    p = night_core.predict(
        20.0,
        "2026-12-01T21:00:00+01:00",
        FORECAST,
        [],
        [],
        "2026-12-02T07:00:00+01:00",
        room_id="living",
        room_name="Living",
    )
    assert p["k"] is None
    assert p["points"] == []
    assert "still learning the cooling rate (0/2 usable nights)" in night_core.prediction_line(p)


def test_predict_with_evening_drop_and_warm_up() -> None:
    nights = [_night(0.04, -0.5), _night(0.05, -0.4), _night(0.06, -0.6)]
    episodes = [_morning(20, 17.0, 60), _morning(21, 17.5, 45)]
    p = night_core.predict(
        20.0,
        "2026-12-01T21:00:00+01:00",
        FORECAST,
        nights,
        episodes,
        "2026-12-02T07:00:00+01:00",
        0.1,
        0.2,
        room_id="living",
        room_name="Living",
        morning_target=19.0,
    )
    assert p["k"] == 0.05
    assert p["tau_h"] == 20.0
    assert p["evening_drop"] == -0.5
    # 21:00 is the room now, then the model starts from 01:00 at room + drop
    assert p["points"][0] == ("2026-12-01T21:00:00+01:00", 20.0)
    assert p["points"][1] == ("2026-12-02T01:00:00+01:00", 19.5)
    assert p["room_at_comfort"] < 19.5
    assert p["outdoor_min"] == 2.0
    assert p["warmups_used"] == 2
    assert p["warmup_min"] > 0
    assert p["suggested_start"] < "2026-12-02T07:00:00+01:00"
    line = night_core.prediction_line(p)
    assert "to be 19 degC by then I would start at" in line
    assert "gas before/after 06:00 0.100/0.200" in line


def test_predict_after_midnight_simulates_from_now() -> None:
    nights = [_night(0.05, -0.5), _night(0.05, -0.5)]
    p = night_core.predict(
        19.0,
        "2026-12-02T02:00:00+01:00",
        FORECAST,
        nights,
        [],
        "2026-12-02T07:00:00+01:00",
        room_id="living",
        room_name="Living",
    )
    assert p["points"][0] == ("2026-12-02T02:00:00+01:00", 19.0)
    assert p["warmups_used"] == 0
    assert "warm-up time still learning (0/2 mornings)" in night_core.prediction_line(p)


def test_prediction_line_without_room_temperature() -> None:
    p = night_core.predict(
        None,
        "2026-12-01T21:00:00+01:00",
        FORECAST,
        [_night(0.05, -0.5), _night(0.05, -0.5)],
        [],
        "2026-12-02T07:00:00+01:00",
        room_id="living",
        room_name="Living",
    )
    assert night_core.prediction_line(p) == "- Tonight: no prediction (room temperature or forecast missing)"


def test_warmup_rate_uses_the_outdoor_band_once_it_has_enough() -> None:
    episodes = [_morning(20, 17.0, 60, "8_15"), _morning(21, 17.0, 30, "0_8"), _morning(22, 17.0, 30, "0_8")]
    rate, n, band = night_core.warmup_rate(episodes, 7.0, room_id="living", room_name="Living")
    assert band == "0_8"
    assert n == 2
    assert math.isclose(rate, 2.0 / 30)
    rate, n, band = night_core.warmup_rate(episodes, -3.0, room_id="living", room_name="Living")
    assert band is None
    assert n == 3


def test_night_line_invalid_night() -> None:
    n = {
        "start": "2026-11-30T22:10:00+01:00",
        "end": "2026-12-01T06:30:00+01:00",
        "room_start": 20.1,
        "room_end": None,
        "outdoor_avg": None,
        "hold_min": None,
        "valid": False,
        "invalid_reasons": ["garden_doors", "short"],
        "prediction_error": None,
    }
    line = night_core.night_line(n)
    assert line.startswith("- Night 22:10-06:30: 20.1 -> - degC (outside avg -, people home in the evening -)")
    assert line.endswith("not used (garden_doors, short)")
