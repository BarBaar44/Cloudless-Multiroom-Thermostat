"""Heat pump readiness (#288): the verdict per room from the hold flows."""

from __future__ import annotations

from typing import Any

from custom_components.cloudless_multiroom_thermostat.learning import readiness_core as rc


def _records(room: str, band: str, flow: float, n: int = 6, target: float = 20.0) -> list[dict[str, Any]]:
    return [{"room_id": room, "band": band, "hold_flow": flow, "target": target} for _ in range(n)]


def test_ready_at_steps() -> None:
    assert rc.ready_at(41.0) == 45.0
    assert rc.ready_at(35.0) == 35.0
    assert rc.ready_at(75.0) is None


def test_radiator_factor_grows_with_the_flow_needed() -> None:
    assert rc.radiator_factor(45.0, 20.0) == 1.0
    assert rc.radiator_factor(62.0, 20.0) > 1.25
    assert rc.radiator_factor(20.0, 20.0) < 1.0


def test_room_without_data() -> None:
    assert rc.room_report([], "a", "A")["verdict"] == "no_data"
    # Too few hold flows: no model yet
    assert rc.room_report(_records("a", "0_8", 40.0, n=2), "a", "A")["verdict"] == "no_data"


def test_verdicts_and_limiting_room() -> None:
    records = (
        _records("a", "below_0", 41.0)
        + _records("b", "below_0", 62.0)
        + _records("c", "below_0", 48.0)
        + _records("c", "8_15", 35.0)
    )
    rep = rc.report(records, [("a", "Bedroom"), ("b", "Bathroom"), ("c", "Living room"), ("d", "Hall")])
    verdicts = {r["room"]: r["verdict"] for r in rep["rooms"]}
    assert verdicts == {
        "Bedroom": "ready",
        "Bathroom": "radiator_too_small",
        "Living room": "ready_at_higher_flow",
        "Hall": "no_data",
    }
    assert rep["limiting"] == "Bathroom"
    assert rep["flow"] == 62.0
    assert rep["ready_at"] == 70.0
    assert rep["cold_tested"] is True
    assert rep["undersized"] == ["Bathroom"]
    assert rep["rooms"][1]["advice"]
    assert rep["rooms"][0]["advice"] is None
    line = rc.summary_line(rep)
    assert line is not None
    assert "limited by Bathroom" in line
    assert "radiator too small: Bathroom" in line
    assert "not tested" not in line


def test_not_tested_in_cold_weather_and_empty() -> None:
    rep = rc.report(_records("a", "8_15", 38.0), [("a", "Bedroom")])
    assert rep["cold_tested"] is False
    assert rep["ready_at"] == 40.0
    line = rc.summary_line(rep)
    assert line is not None
    assert "not tested below 0 °C yet" in line
    # An estimate from mild weather is not called ready outright
    assert line.startswith("- Heat pump readiness (estimate): would be ready at 40 °C in this weather")
    empty = rc.report([], [("a", "Bedroom")])
    assert empty["flow"] is None
    assert rc.summary_line(empty) is None


def test_above_highest_step() -> None:
    rep = rc.report(_records("a", "0_8", 75.0), [("a", "A")])
    assert rep["ready_at"] is None
    line = rc.summary_line(rep)
    assert line is not None
    assert "more than 70" in line
