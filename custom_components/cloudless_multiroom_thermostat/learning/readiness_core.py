"""
readiness_core - heat pump readiness: is each room warm at a low water temperature? (#288)
---------------------------------------------------------------------------------------------
Plain Python, no Home Assistant. Observe only. It reads the hold flows the
heating curve already learned (curve_core): the continuous water temperature
that holds a room at its target, per outdoor band. A heat pump is most
efficient with water at 35 to 45 degC, so the question is whether each room
stays warm with water that cool.

Per room, in the coldest outdoor band with enough data:
- ready_at: the lowest standard water temperature (35 to 70 degC, steps of 5)
  at or above the hold flow;
- radiator_factor: how many times the radiator output the room has now is
  needed at 45 degC (a radiator gives off heat in proportion to
  (water - room)^1.3, the usual rule of thumb); above UNDERSIZED the radiator
  is too small for low temperature heating.

The house is as ready as its limiting room, the one that needs the warmest
water. Rooms are only compared inside one outdoor band. Without data in a
band below 0 degC the verdict says it was not tested in cold weather yet.
Only weather actually seen is reported; extrapolating to a design
temperature is a possible follow-up. The water temperature is an estimate
(curve_core.hold_flow: burn plus the radiators cooling between burns), and
without data below 0 degC the text says so instead of calling the house ready.
"""

from __future__ import annotations

import math
from typing import Any

from . import curve_core, tuner_core

TARGET_FLOW = 45.0  # degC: the water temperature a heat pump runs well at
STEPS = (35.0, 40.0, 45.0, 50.0, 55.0, 60.0, 70.0)
EXPONENT = 1.3  # radiator output per degree of water above the room
UNDERSIZED = 1.25  # needs this many times the output at TARGET_FLOW: too small
COLD_BAND = "below_0"
# Coldest first: the band a verdict is most worth
BANDS = ("below_0", "0_8", "8_15", "above_15")


def ready_at(hold_flow: float) -> float | None:
    """The lowest standard water temperature at or above the hold flow; None above the highest."""
    return next((s for s in STEPS if hold_flow <= s), None)


def radiator_factor(hold_flow: float, target: float) -> float:
    """Times the current radiator output needed to hold the room at TARGET_FLOW degC water."""
    have = max(hold_flow - target, 0.1)
    need = max(TARGET_FLOW - target, 0.1)
    return round(math.pow(have / need, EXPONENT), 2)


def _band_flows(records: list[dict[str, Any]], room_id: str) -> dict[str, dict[str, Any]]:
    """Per band with a hold-flow model: {hold_flow, n, target} for the room."""
    out = {}
    for band in BANDS:
        pred = curve_core.model(records, room_id, band)
        if pred is None:
            continue
        targets = [
            r["target"] for r in records if r.get("room_id") == room_id and r.get("band") == band and r.get("target")
        ]
        out[band] = {**pred, "target": round(sum(targets) / len(targets), 1) if targets else 20.0}
    return out


def room_report(records: list[dict[str, Any]], room_id: str, name: str) -> dict[str, Any]:
    """One room: its verdict in the coldest band with data, and the bands behind it."""
    bands = _band_flows(records, room_id)
    if not bands:
        return {"room_id": room_id, "room": name, "verdict": "no_data", "bands": {}}
    band = next(b for b in BANDS if b in bands)
    v = bands[band]
    flow = v["hold_flow"]
    factor = radiator_factor(flow, v["target"])
    if factor > UNDERSIZED:
        verdict = "radiator_too_small"
    elif flow <= TARGET_FLOW:
        verdict = "ready"
    else:
        verdict = "ready_at_higher_flow"
    return {
        "room_id": room_id,
        "room": name,
        "verdict": verdict,
        "band": band,
        "hold_flow": flow,
        "ready_at": ready_at(flow),
        "radiator_factor": factor,
        "cold_tested": COLD_BAND in bands,
        "n": v["n"],
        "bands": {b: x["hold_flow"] for b, x in bands.items()},
    }


def advice(verdict: str) -> str | None:
    """What to do first for a room that is not ready (plain advice, no products)."""
    if verdict == "radiator_too_small":
        return "A bigger radiator, a fan on the radiator or better insulation in this room"
    return None


def report(records: list[dict[str, Any]], rooms: list[tuple[str, str]]) -> dict[str, Any]:
    """
    {rooms, limiting, band, flow, ready_at, cold_tested, undersized}. The
    limiting room is the one needing the warmest water in the coldest band
    any room has data for; flow is None without any data.
    """
    reports = [room_report(records, rid, name) for rid, name in rooms]
    for r in reports:
        r["advice"] = advice(r["verdict"])
    with_data = [r for r in reports if r["verdict"] != "no_data"]
    out: dict[str, Any] = {
        "rooms": reports,
        "limiting": None,
        "band": None,
        "flow": None,
        "ready_at": None,
        "cold_tested": False,
        "undersized": [r["room"] for r in with_data if r["verdict"] == "radiator_too_small"],
    }
    if not with_data:
        return out
    band = next(b for b in BANDS if any(r["band"] == b for r in with_data))
    in_band = [r for r in with_data if r["band"] == band]
    worst = max(in_band, key=lambda r: r["hold_flow"])
    out.update(
        limiting=worst["room"],
        band=band,
        flow=worst["hold_flow"],
        ready_at=ready_at(worst["hold_flow"]),
        cold_tested=any(r["cold_tested"] for r in with_data),
    )
    return out


def summary_line(rep: dict[str, Any]) -> str | None:
    """Evening report line, None without data."""
    if rep["flow"] is None:
        return None
    where = tuner_core.BAND_NAMES[rep["band"]]
    ready = f"ready at {rep['ready_at']:g} °C" if rep["ready_at"] is not None else "needs more than 70 °C"
    # Without cold weather in the data this is a mild-weather estimate: don't call the house ready outright
    lead = "Heat pump readiness" if rep["cold_tested"] else "Heat pump readiness (estimate)"
    if not rep["cold_tested"] and rep["ready_at"] is not None:
        ready = f"would be {ready} in this weather"
    line = f"- {lead}: {ready}, limited by {rep['limiting']} (water about {rep['flow']:g} °C, outdoor {where} °C)"
    if rep["undersized"]:
        line += f"; radiator too small: {', '.join(rep['undersized'])}"
    if not rep["cold_tested"]:
        line += "; not tested below 0 °C yet, so not a verdict for the coldest days"
    return line + "."
