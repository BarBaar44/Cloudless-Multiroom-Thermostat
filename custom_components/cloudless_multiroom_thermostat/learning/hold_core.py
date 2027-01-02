"""
hold_core - the hold profile: coast after daytime reheats (observe only)
-------------------------------------------------------------------------------
Plain Python, no Home Assistant. Once a room is warm, the burner reheats it
in short top-ups. The flame stops when the room is back at target, but the
water in the radiators still carries heat: the room keeps rising after the
burner is off. That rise is the coast, and it is most of a top-up's
overshoot: it happens after the burner stopped, so PID gains can't reach it.

Each top-up with kept minute samples gets a record: the coast, the room
against target when the flame stopped, the dip before the reheat, the burn,
the flow, and the hour. The coast is modelled per room, time of day block and
outdoor band, and every top-up is first predicted from the earlier ones, so
the model has to prove itself before anything acts on it (stopping
early by the predicted coast). Nothing here changes the heating.
"""

from __future__ import annotations

from typing import Any

from . import tuner_core
from .records import Episode

SCHEMA = 1
MIN_AFTER_MIN = 10  # minutes of samples after the flame stops, to see the coast
MIN_N = 5  # coasts per cell before it predicts
MODEL_N = 9  # median over this many recent coasts
COAST_DROP = 0.1  # this far under its peak, a stopped room is cooling again (#617)
DHW_MAX_MIN = 2  # more hot-water minutes than this in the burn: the radiators got less heat

# Time of day blocks, by the hour the flame stopped (local time). The coast
# grows through the day (more stored heat in the house, sun, cooking).
BLOCKS = (("0_10", 0, 10), ("10_13", 10, 13), ("13_15", 13, 15), ("15_24", 15, 24))
BLOCK_NAMES = {"0_10": "before 10:00", "10_13": "10:00 to 13:00", "13_15": "13:00 to 15:00", "15_24": "after 15:00"}


def block_of(hour: int) -> str | None:
    """The time of day block for an hour (0 to 23)."""
    for name, start, end in BLOCKS:
        if start <= hour < end:
            return name
    return None


def _hour(sample: dict[str, Any]) -> int | None:
    """Local hour from a sample's ISO time (the offset is kept, so [11:13] is local)."""
    try:
        return int(sample["t"][11:13])
    except KeyError, TypeError, ValueError:
        return None


def _at_limit(samples: list[dict[str, Any]]) -> int | None:
    """Minutes with the request within 0.5 degC of the flow limit; None without both."""
    known = [s for s in samples if s.get("flow_req") is not None and s.get("max_ch")]
    if not known:
        return None
    return sum(1 for s in known if s["flow_req"] >= s["max_ch"] - 0.5)


def _heating(sample: dict[str, Any]) -> bool:
    """The burner fires for the radiators, not for hot water."""
    return bool(sample.get("flame")) and not sample.get("dhw")


def _fell(samples: list[dict[str, Any]]) -> bool:
    """The room got COAST_DROP under its highest point so far."""
    rooms = [s["room"] for s in samples if s.get("room") is not None]
    return any(round(max(rooms[: i + 1]) - r, 2) >= COAST_DROP for i, r in enumerate(rooms))


def _stopped(sample: dict[str, Any]) -> bool:
    """The heat source had the lower target of an early stop."""
    return bool(sample.get("early_stop")) and not sample.get("early_stop_unsent")


def _burn_end(samples: list[dict[str, Any]], on: int) -> tuple[int | None, int]:
    """
    Where the burn that starts at on stops, and where its coast ends: (off, end).
    A relight ends the coast, as its rise isn't the coast's (#641). One that
    follows soon, with no early stop and before the room fell, is the boiler
    cycling: still the same burn.
    """
    off = next((i for i in range(on + 1, len(samples)) if not samples[i].get("flame")), None)
    while off is not None:
        relit = next((i for i in range(off + 1, len(samples)) if _heating(samples[i])), None)
        if relit is None:
            break
        pause = samples[off:relit]
        if len(pause) >= MIN_AFTER_MIN or any(map(_stopped, pause)) or _fell(pause):
            return off, relit
        again = next((i for i in range(relit + 1, len(samples)) if not samples[i].get("flame")), None)
        if again is None:
            return off, relit
        off = again
    return off, len(samples)


def measure(samples: list[dict[str, Any]]) -> dict[str, Any]:
    """
    The coast of one top-up from its minute samples.
    Returns {coast, at_off, dip, burn_min, flow_req_max, req_at_limit_min, water_at_off, hour}
    or {"reason": ...}.
    """
    if not samples or samples[0].get("target") is None:
        return {"reason": "no_data"}
    target = samples[0]["target"]
    # A target change or an open window ends what can be judged; the coast
    # before it still counts when enough of it was seen
    end = next((i for i, s in enumerate(samples) if s.get("target") != target or s.get("garden_paused")), len(samples))
    samples = samples[:end]
    on = next((i for i, s in enumerate(samples) if _heating(s)), None)
    if on is None:
        return {"reason": "no_burn"}
    off, end = _burn_end(samples, on)
    if off is None:
        return {"reason": "burn_not_ended"}
    after = samples[off:end]
    # A short coast counts when the room had already fallen before the relight
    if len(after) < MIN_AFTER_MIN and not (end < len(samples) and _fell(after)):
        return {"reason": "too_short"}
    if len([1 for s in samples[on:off] if s.get("dhw")]) > DHW_MAX_MIN:
        return {"reason": "hot_water"}
    room_off = samples[off].get("room")
    rooms_after = [s["room"] for s in after if s.get("room") is not None]
    rooms_before = [s["room"] for s in samples[: off + 1] if s.get("room") is not None]
    if room_off is None or not rooms_after or not rooms_before:
        return {"reason": "no_data"}
    hour = _hour(samples[off])
    flow_req = [s["flow_req"] for s in samples[on:off] if s.get("flow_req") is not None]
    return {
        "coast": round(max(rooms_after) - room_off, 2),
        "at_off": round(room_off - target, 2),
        "dip": round(max(target - min(rooms_before), 0.0), 2),
        "burn_min": off - on,
        "flow_req_max": max(flow_req) if flow_req else None,
        # Burn minutes with the request at the flow limit: then the cycling is the
        # boiler's minimum load, not the gains (#355)
        "req_at_limit_min": _at_limit(samples[on:off]),
        "water_at_off": samples[off].get("water"),
        "hour": hour,
        "block": block_of(hour) if hour is not None else None,
    }


def _median(values: list[float]) -> float:
    values = sorted(values)
    mid = len(values) // 2
    return values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2


def model(records: list[dict[str, Any]], room_id: str | None, block: str, band: str) -> dict[str, Any] | None:
    """
    The predicted coast for this room, block and band: the median of the last
    MODEL_N coasts in that cell after MIN_N, else of the block over all bands
    (the cell is still filling). Returns {coast, n, source} or None.
    """
    mine = [
        r
        for r in records
        if r.get("room_id") == room_id and r.get("block") == block and "coast" in (r.get("measure") or {})
    ]
    for source, rows in (("cell", [r for r in mine if r.get("band") == band]), ("block", mine)):
        rows = rows[-MODEL_N:]
        if len(rows) >= MIN_N:
            return {"coast": round(_median([r["measure"]["coast"] for r in rows]), 2), "n": len(rows), "source": source}
    return None


EARLY_STOP_MAX = 0.3  # never ask the heat source for more than this below the target
EARLY_STOP_MIN_PRED = 5  # predictions in the room's time of day block before it acts
EARLY_STOP_MIN_PRED_BLOCK = {"15_24": 15}  # the evening coast is the largest and still moving
EARLY_STOP_MAX_ERR = 0.15  # median prediction error above this: the model isn't good enough there
FACTOR_START = 0.5  # share of the predicted coast to stop early by, to start with
FACTOR_STEP = 0.1
FACTOR_MAX = 1.0
STEP_AFTER = 3  # early-stopped top-ups in a row that still reached the target before a step up


def early_stop(
    records: list[dict[str, Any]], room_id: str | None, block: str | None, band: str, factor: float = FACTOR_START
) -> dict[str, Any] | None:
    """
    How far below the target a top-up can stop, so the coast carries the room
    the rest of the way (#164). Only where the model has proven itself: at
    least EARLY_STOP_MIN_PRED predictions in this block (more in the evening),
    with a median error within EARLY_STOP_MAX_ERR. The stop is factor times
    the predicted coast, at most EARLY_STOP_MAX, rounded to 0.1.
    Returns {offset, coast, factor, error, n} or None.
    """
    if block is None:
        return None
    pred = model(records, room_id, block, band)
    if pred is None:
        return None
    errors = [
        abs(r["prediction"]["error"])
        for r in records
        if r.get("room_id") == room_id
        and r.get("block") == block
        and (r.get("prediction") or {}).get("error") is not None
    ]
    if len(errors) < EARLY_STOP_MIN_PRED_BLOCK.get(block, EARLY_STOP_MIN_PRED):
        return None
    error = _median(errors[-MODEL_N:])
    if error > EARLY_STOP_MAX_ERR:
        return None
    offset = round(min(EARLY_STOP_MAX, factor * pred["coast"]), 1)
    if offset < 0.1:
        return None
    return {"offset": offset, "coast": pred["coast"], "factor": factor, "error": round(error, 2), "n": len(errors)}


def coast_over(samples: list[dict[str, Any]]) -> bool:
    """
    The room has started to fall while an early stop was on and the burner was
    off: the coast has done what it will do, short of the target or not (#617).
    Judged on the samples alone, so it stays true and survives a restart.
    """
    peak: float | None = None
    for s in samples:
        room = s.get("room")
        if not s.get("early_stop") or room is None:
            continue
        peak = room if peak is None else max(peak, room)
        burning = s.get("flame") and not s.get("dhw")
        if not burning and round(peak - room, 2) >= COAST_DROP:
            return True
    return False


def next_factor(state: dict[str, Any] | None, rec: dict[str, Any]) -> dict[str, Any] | None:
    """
    One step at a time: after an early-stopped top-up, the room's factor and
    streak. STEP_AFTER top-ups in a row that still reached the target step
    the factor up by FACTOR_STEP (to FACTOR_MAX); one that ended below the
    target steps it back down (to FACTOR_START). None when rec says nothing.
    """
    m = rec.get("measure") or {}
    if not rec.get("early_stop") or "coast" not in m:
        return None
    factor = (state or {}).get("factor", FACTOR_START)
    streak = (state or {}).get("streak", 0)
    if round(m["at_off"] + m["coast"], 2) < 0:  # the peak stayed below the target
        return {"factor": round(max(FACTOR_START, factor - FACTOR_STEP), 1), "streak": 0}
    streak += 1
    if streak >= STEP_AFTER:
        return {"factor": round(min(FACTOR_MAX, factor + FACTOR_STEP), 1), "streak": 0}
    return {"factor": factor, "streak": streak}


def record(episode: Episode, data: dict[str, Any] | None, records: list[dict[str, Any]]) -> dict[str, Any]:
    """
    The hold record for one top-up: predicted from the earlier records, then
    measured. data is what store.read_samples returned.
    """
    samples = (data or {}).get("samples") or []
    dropped = not tuner_core.flow_req_trusted(episode)
    if dropped:
        # The request sampled was not the one sent (#353): leave it out
        samples = [{**s, "flow_req": None} for s in samples]
    band = tuner_core.outdoor_band(episode.get("outdoor_avg"))
    rec: dict[str, Any] = {
        "schema": SCHEMA,
        "start": episode["start"],
        "room_id": episode.get("room_id"),
        "band": band,
        "kp": (episode.get("params") or {}).get("kp"),
        "valid": episode.get("valid"),
    }
    if dropped:
        rec["req_dropped"] = True  # measured without the request: not to be measured again
    if not samples:
        return {**rec, "block": None, "measure": {"reason": "no_samples"}, "prediction": None}
    m = measure(samples)
    rec["block"] = m.get("block")
    pred = model(records, rec["room_id"], rec["block"], band) if rec["block"] else None
    if pred and "coast" in m:
        pred = {**pred, "error": round(pred["coast"] - m["coast"], 2)}
    rec["prediction"] = pred
    rec["measure"] = m
    stops = [x.get("early_stop") or 0.0 for x in samples]
    if any(stops):
        rec["early_stop"] = max(stops)
    return rec


def summary(records: list[dict[str, Any]], rooms: list[tuple[str, str]]) -> list[dict[str, Any]]:
    """
    Per room with coasts: per block the coasts, the model per band and the
    prediction errors. rooms is a list of (room_id, name). Returns a list of
    {room_id, room, top_ups, blocks: {block: {coasts, median, bands: {band: model}, errors}}}.
    """
    out = []
    for room_id, name in rooms:
        mine = [r for r in records if r.get("room_id") == room_id and "coast" in (r.get("measure") or {})]
        if not mine:
            continue
        blocks = {}
        for block, _, _ in BLOCKS:
            rows = [r for r in mine if r.get("block") == block]
            if not rows:
                continue
            bands = {
                band: model(records, room_id, block, band)
                for band in tuner_core.BAND_NAMES
                if any(r.get("band") == band for r in rows)
            }
            errors = [r["prediction"]["error"] for r in rows if (r.get("prediction") or {}).get("error") is not None]
            blocks[block] = {
                "coasts": len(rows),
                "median": round(_median([r["measure"]["coast"] for r in rows[-MODEL_N:]]), 2),
                "bands": bands,
                "errors": errors[-MODEL_N:],
            }
        out.append({"room_id": room_id, "room": name, "top_ups": len(mine), "blocks": blocks})
    return out


def summary_line(per_room: list[dict[str, Any]]) -> str | None:
    """Evening report line: the coast after top-ups per room and time of day."""
    if not per_room:
        return None
    parts = []
    for r in per_room:
        bits = []
        for block, v in r["blocks"].items():
            text = f"{BLOCK_NAMES[block]} {v['median']:.2f} °C ({v['coasts']})"
            if v["errors"]:
                mean = sum(abs(e) for e in v["errors"]) / len(v["errors"])
                text += f", predicted within {mean:.2f}"
            bits.append(text)
        parts.append(f"{r['room']}, {r['top_ups']} top-ups: {'; '.join(bits)}")
    return "- Coast after top-ups (rise after the burner stops): " + "; ".join(parts)
