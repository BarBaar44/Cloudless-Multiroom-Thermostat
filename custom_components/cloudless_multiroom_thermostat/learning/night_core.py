"""
night_core - night cooldown model
---------------------------------
Plain Python with no Home Assistant imports, like tuner_core. Observe only:
nothing here controls the heating.

A night runs from the moment central heating is switched off in the evening
until it is switched on again in the morning. It is sampled every 10 minutes.

Cooling model (Newton): the room loses heat in proportion to how much warmer
it is than outside,

    dT_room/dt = -k * (T_room - T_outdoor)       k in 1/h, tau = 1/k hours

k is fitted per night on the "quiet" part only: from QUIET_FROM_HOUR until
the end of the night, before sunrise, with the garden doors closed. The
evening does not follow the model: people, cooking and appliances keep the
living room warm for a few hours after the heating stops, then it drops
quickly around bedtime. That part is learned as a plain number instead:
the evening drop from EVENING_FROM_HOUR to QUIET_FROM_HOUR.

The prediction made at EVENING_FROM_HOUR therefore is: room now + median
evening drop at 01:00, then the cooling model with the forecast until the
comfort time.
"""

from __future__ import annotations

import itertools
import math
from datetime import datetime, timedelta
from typing import Any

from . import tuner_core
from .records import Episode, Night

SCHEMA = 1

SAMPLE_MIN = 10  # night sample interval
NIGHT_START_HOURS = (18, 2)  # a CH switch-off between 18:00 and 02:00 starts a night
NIGHT_MAX_END_HOUR = 11  # close a night at 11:00 even if heating never came on
QUIET_FROM_HOUR = 1  # fit k from 01:00 onwards
EVENING_FROM_HOUR = 21  # evening drop is measured from 21:00 (the summary time) to 01:00
MIN_QUIET_SAMPLES = 18  # 3 hours of 10-minute samples
MIN_DELTA = 3.0  # degC indoor-outdoor needed for a meaningful fit
HOLD_DROP = 0.2  # "evening hold" ends when the room is this far below its peak
K_NIGHTS = 7  # median k over this many recent valid nights
MIN_NIGHTS = 2  # predictions start after this many valid nights
MIN_WARMUPS = 2  # warm-up estimate needs this many morning episodes

# Morning target of predictions stored before they recorded their own (the
# runner passes the followed room's warm temperature)
MORNING_TARGET = 18.0


def starts_night(hour: int) -> bool:
    """True when a CH switch-off at this local hour starts a night."""
    first, last = NIGHT_START_HOURS
    return hour >= first or hour < last


def _hour(iso: str) -> int:
    return int(iso[11:13])


def _quiet(sample: dict[str, Any], start_iso: str) -> bool:
    """Sample belongs to the quiet part of the night used for fitting."""
    if sample["room"] is None or sample["outdoor"] is None:
        return False
    if sample["sun_up"] or sample["garden_open"]:
        return False
    return _quiet_hours(sample, start_iso)


def _morning_date(start_iso: str) -> str:
    """Local date of the morning a night runs into: the next day for a night
    that starts in the evening, its own day for one that starts after midnight."""
    start = datetime.fromisoformat(start_iso)
    day = start.date() + timedelta(days=1) if start.hour >= 12 else start.date()
    return day.isoformat()


def _quiet_hours(sample: dict[str, Any], start_iso: str) -> bool:
    """Sample lies in the quiet hours: the night's morning, QUIET_FROM_HOUR..NIGHT_MAX_END_HOUR."""
    return sample["t"][:10] == _morning_date(start_iso) and QUIET_FROM_HOUR <= _hour(sample["t"]) < NIGHT_MAX_END_HOUR


def fit_k(samples: list[dict[str, Any]], start_iso: str) -> tuple[float | None, int, float | None]:
    """
    Least-squares k (1/h) through the origin on consecutive quiet samples:
    rate = -dT/dt against delta = T_room - T_outdoor. Returns (k, n, mean_delta)
    or (None, n, mean_delta).
    """
    quiet = [s for s in samples if _quiet(s, start_iso)]
    num = den = 0.0
    deltas = []
    for a, b in itertools.pairwise(quiet):
        dt_h = (_minutes(b["t"]) - _minutes(a["t"])) / 60.0
        if dt_h <= 0 or dt_h > 0.5:  # skip gaps (restart, missing data)
            continue
        delta = (a["room"] + b["room"]) / 2 - (a["outdoor"] + b["outdoor"]) / 2
        rate = -(b["room"] - a["room"]) / dt_h
        num += rate * delta
        den += delta * delta
        deltas.append(delta)
    mean_delta = round(sum(deltas) / len(deltas), 2) if deltas else None
    if den == 0:
        return None, len(quiet), mean_delta
    return num / den, len(quiet), mean_delta


def _minutes(iso: str) -> float:
    """Minutes since the epoch for an ISO timestamp with UTC offset."""
    return datetime.fromisoformat(iso).timestamp() / 60.0


def _room_at_hour(samples: list[dict[str, Any]], start_iso: str, hour: int) -> float | None:
    """Room temperature of the first sample at or after hour: evening hours on
    the start day, early hours on the night's morning."""
    date = _morning_date(start_iso) if hour < 12 else start_iso[:10]
    for s in samples:
        if s["t"][:10] == date and _hour(s["t"]) >= hour and s["room"] is not None:
            room: float = s["room"]
            return room
    return None


def _evening_room(samples: list[dict[str, Any]], start_iso: str) -> float | None:
    """Room temperature at EVENING_FROM_HOUR, or None when the heating was
    still on then. The 21:00 prediction applies the evening drop from 21:00,
    so a night that starts later (or after midnight) can't measure it."""
    start = datetime.fromisoformat(start_iso)
    evening = start.replace(hour=EVENING_FROM_HOUR, minute=0, second=0, microsecond=0)
    if start.hour < 12 or start > evening + timedelta(minutes=SAMPLE_MIN):
        return None
    return _room_at_hour(samples, start_iso, EVENING_FROM_HOUR)


def analyse(
    samples: list[dict[str, Any]],
    end_reason: str,
    prediction: dict[str, Any] | None = None,
    gas_start: float | None = None,
    gas_end: float | None = None,
) -> Night:
    """Turn one night's samples into a record for nights.jsonl."""
    first, last = samples[0], samples[-1]
    k, n_quiet, mean_delta = fit_k(samples, first["t"])
    room_evening = _evening_room(samples, first["t"])
    room_quiet = _room_at_hour(samples, first["t"], QUIET_FROM_HOUR)
    rooms = [s["room"] for s in samples if s["room"] is not None]
    outdoors = [s["outdoor"] for s in samples if s["outdoor"] is not None]
    reasons = _night_reasons(samples, n_quiet, mean_delta, k)
    return {
        "schema": SCHEMA,
        "start": first["t"],
        "end": last["t"],
        "end_reason": end_reason,
        "hours": round((_minutes(last["t"]) - _minutes(first["t"])) / 60.0, 1),
        "room_start": first["room"],
        "room_peak": max(rooms, default=None),
        "room_end": last["room"],
        "drop": _diff(first["room"], last["room"], 2),
        "hold_min": _hold_min(samples),
        "evening_drop": _diff(room_quiet, room_evening, 2),
        "outdoor_avg": round(sum(outdoors) / len(outdoors), 1) if outdoors else None,
        "outdoor_min": min(outdoors, default=None),
        "wind_avg": _avg([s["wind"] for s in samples]),
        # People home in the evening part (until QUIET_FROM_HOUR) drive the
        # evening hold/drop; overnight they are asleep and matter little
        "people_evening": _avg([s.get("people") for s in samples if not _quiet_hours(s, first["t"])]),
        "quiet_samples": n_quiet,
        "mean_delta": mean_delta,
        "k": round(k, 5) if k is not None else None,
        "tau_h": round(1 / k, 1) if k else None,
        "gas_used": _diff(gas_end, gas_start, 3),
        "valid": not reasons,
        "invalid_reasons": reasons,
        **_prediction_check(prediction, last),
    }


def _diff(a: float | None, b: float | None, ndigits: int) -> float | None:
    """a - b rounded, or None when either is unknown."""
    return round(a - b, ndigits) if a is not None and b is not None else None


def _hold_min(samples: list[dict[str, Any]]) -> int | None:
    """Minutes from the start until the room is HOLD_DROP below its peak, or None."""
    rooms = [s["room"] for s in samples if s["room"] is not None]
    if not rooms:
        return None
    peak = max(rooms)
    peak_i = next(i for i, s in enumerate(samples) if s["room"] == peak)
    drop_i = next(
        (i for i, s in enumerate(samples) if i >= peak_i and s["room"] is not None and s["room"] <= peak - HOLD_DROP),
        None,
    )
    if drop_i is None:
        return None
    return round(_minutes(samples[drop_i]["t"]) - _minutes(samples[0]["t"]))


def _night_reasons(samples: list[dict[str, Any]], n_quiet: int, mean_delta: float | None, k: float | None) -> list[str]:
    """Why a night can't be used for the cooling model."""
    checks = [
        ("garden_doors", any(s["garden_open"] for s in samples)),
        ("too_short", n_quiet < MIN_QUIET_SAMPLES),
        ("small_delta", mean_delta is not None and mean_delta < MIN_DELTA),
        ("no_fit", k is None or k <= 0),
    ]
    return [reason for reason, failed in checks if failed]


def _prediction_check(prediction: dict[str, Any] | None, last: dict[str, Any]) -> Night:
    """What the prediction said for the night's end, and how far off it was."""
    pred = predicted_at(prediction, last["t"]) if prediction else None
    if pred is None or last["room"] is None:
        return {"predicted_end_room": None, "prediction_error": None}
    return {"predicted_end_room": round(pred, 2), "prediction_error": round(last["room"] - pred, 2)}


def room_nights(samples: list[dict[str, Any]], start_iso: str | None = None) -> dict[str, Any]:
    """
    Cooling per room (observe only): fit k for every room in the
    samples' "rooms" ({room_id: {"t": temperature, "open": window open}}),
    by the same rules as the followed room. Returns {room_id: record}.
    """
    start_iso = start_iso or samples[0]["t"]
    ids = []
    for s in samples:
        for rid in s.get("rooms") or {}:
            if rid not in ids:
                ids.append(rid)
    out = {}
    for rid in ids:
        view = [
            {
                **s,
                "room": (s.get("rooms") or {}).get(rid, {}).get("t"),
                "garden_open": bool((s.get("rooms") or {}).get(rid, {}).get("open")),
            }
            for s in samples
        ]
        k, n_quiet, mean_delta = fit_k(view, start_iso)
        reasons = []
        if any(v["garden_open"] for v in view):
            reasons.append("window")
        if n_quiet < MIN_QUIET_SAMPLES:
            reasons.append("too_short")
        if mean_delta is not None and mean_delta < MIN_DELTA:
            reasons.append("small_delta")
        if k is None or k <= 0:
            reasons.append("no_fit")
        temps = [v["room"] for v in view if v["room"] is not None]
        out[rid] = {
            "k": round(k, 5) if k is not None else None,
            "tau_h": round(1 / k, 1) if k else None,
            "quiet_samples": n_quiet,
            "mean_delta": mean_delta,
            "drop": round(temps[0] - temps[-1], 2) if len(temps) > 1 else None,
            "valid": not reasons,
            "invalid_reasons": reasons,
        }
    return out


def cooling_per_room(nights: list[Night], rooms: list[tuple[str, str]]) -> list[dict[str, Any]]:
    """
    Median cooling time constant per room over its last K_NIGHTS valid
    nights. rooms is a list of (room_id, name). Rooms with fewer than
    MIN_NIGHTS valid nights are left out. Returns a list of
    {room_id, room, tau_h, nights}.
    """
    out = []
    for room_id, name in rooms:
        ks = [
            n["rooms"][room_id]["k"]
            for n in nights
            if room_id in (n.get("rooms") or {}) and n["rooms"][room_id]["valid"] and n["rooms"][room_id]["k"]
        ][-K_NIGHTS:]
        if len(ks) < MIN_NIGHTS:
            continue
        out.append({"room_id": room_id, "room": name, "tau_h": round(1 / _median(ks), 1), "nights": len(ks)})
    return out


def cooling_line(per_room: list[dict[str, Any]]) -> str | None:
    """Evening report line: how fast each room cools."""
    if not per_room:
        return None
    return "- Cooling per room (time constant, higher keeps heat longer): " + ", ".join(
        f"{r['room']} {r['tau_h']:g} h ({r['nights']} nights)" for r in per_room
    )


def _avg(values: list[Any]) -> float | None:
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 1) if values else None


def _median(values: list[float]) -> float:
    values = sorted(values)
    mid = len(values) // 2
    return values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2


def model(nights: list[Night]) -> tuple[float | None, float | None, int]:
    """
    Median k over the last K_NIGHTS valid nights, and median evening drop
    over the last K_NIGHTS valid nights that measured one (heating off by
    21:00). Returns (k, evening_drop, n), n being the smaller of the two
    counts; k is None while either has fewer than MIN_NIGHTS.
    """
    valid = [n for n in nights if n["valid"]]
    ks = [n["k"] for n in valid if n["k"]][-K_NIGHTS:]
    drops = [d for n in valid if (d := n.get("evening_drop")) is not None][-K_NIGHTS:]
    used = min(len(ks), len(drops))
    if used < MIN_NIGHTS:
        return None, None, used
    return _median(ks), _median(drops), used


def simulate(
    room_now: float, now_iso: str, forecast: list[tuple[str, float | None]], k: float, until_iso: str
) -> list[tuple[str, float]]:
    """
    Step the cooling model hour by hour from now until until_iso.
    forecast: list of (iso, outdoor_temp) sorted by time. Returns a list of
    (iso, predicted_room) points including the start and the end.
    """
    points = [(now_iso, round(room_now, 2))]
    t, room = _minutes(now_iso), room_now
    end = _minutes(until_iso)
    fc = [(_minutes(f_iso), temp) for f_iso, temp in forecast if temp is not None]
    if not fc:
        return points
    while t < end:
        step = min(60, end - t)
        outdoor = _outdoor_at(fc, t + step / 2)
        room = outdoor + (room - outdoor) * math.exp(-k * step / 60.0)
        t += step
        points.append((_iso_from(points[0][0], t - _minutes(now_iso)), round(room, 2)))
    return points


def _outdoor_at(fc: list[tuple[float, float]], t: float) -> float:
    if t <= fc[0][0]:
        return fc[0][1]
    for (t1, v1), (t2, v2) in itertools.pairwise(fc):
        if t1 <= t <= t2:
            return v1 + (v2 - v1) * (t - t1) / (t2 - t1)
    return fc[-1][1]


def _iso_from(base_iso: str, add_min: float) -> str:
    """base_iso + add_min minutes, keeping base_iso's UTC offset."""
    return (datetime.fromisoformat(base_iso) + timedelta(minutes=add_min)).isoformat(timespec="seconds")


def predicted_at(prediction: dict[str, Any], iso: str) -> float | None:
    """Interpolate a stored prediction's points at iso; None outside its range."""
    pts = [(_minutes(p_iso), v) for p_iso, v in prediction.get("points", [])]
    t = _minutes(iso)
    if not pts or t < pts[0][0]:
        return None
    for (t1, v1), (t2, v2) in itertools.pairwise(pts):
        if t1 <= t <= t2:
            value: float = v1 + (v2 - v1) * (t - t1) / (t2 - t1) if t2 > t1 else v2
            return value
    # A little past the last point (heating came on late): hold the last value
    return pts[-1][1] if t - pts[-1][0] <= 120 else None


def warmup_rate(
    episodes: list[Episode], outdoor: float | None = None, *, room_id: str | None, room_name: str | None
) -> tuple[float | None, int, str | None]:
    """
    Median warm-up speed (degC per minute) from the followed room's morning episodes
    that reached their target. Warm-ups get slower as it gets colder, so
    mornings in the same outdoor band as `outdoor` are used once there are
    MIN_WARMUPS of them; until then all mornings. Returns (rate, n, band),
    band being None when all mornings were used.
    """
    band = tuner_core.outdoor_band(outdoor) if outdoor is not None else None
    in_band = _warmup_rates([e for e in episodes if band and e.get("outdoor_band") == band], room_id, room_name)
    if len(in_band) >= MIN_WARMUPS:
        return _median(in_band), len(in_band), band
    rates = _warmup_rates(episodes, room_id, room_name)
    if len(rates) < MIN_WARMUPS:
        return None, len(rates), None
    return _median(rates), len(rates), None


def for_room(nights: list[Night], room_id: str | None) -> list[Night]:
    """Nights of the room followed now. Nights recorded before nights stored
    their room have no room_id and are kept: one room was followed then too."""
    return [n for n in nights if n.get("room_id") in (None, room_id)]


def _warmup_rates(episodes: list[Episode], room_id: str | None, room_name: str | None) -> list[float]:
    rates = []
    for e in episodes:
        rise, start_temp = e.get("rise_min"), e.get("start_temp")
        if not tuner_core.is_room(e, room_id, room_name) or not rise:
            continue
        if "garden_doors" in e.get("invalid_reasons", []) or start_temp is None:
            continue
        if not 5 <= _hour(e["start"]) < 11:
            continue
        deficit = e["target"] - start_temp
        if deficit > 0.2:
            rates.append(deficit / rise)
    return rates[-K_NIGHTS:]


def predict(
    room_now: float | None,
    now_iso: str,
    forecast: list[tuple[str, float | None]],
    nights: list[Night],
    episodes: list[Episode],
    comfort_at: str,
    gas_before6: float | None = None,
    gas_after6: float | None = None,
    *,
    room_id: str | None,
    room_name: str | None,
    morning_target: float = MORNING_TARGET,
) -> dict[str, Any]:
    """
    Evening prediction for the coming night. Returns a dict that is stored
    and compared with reality the next morning.
    """
    k, evening_drop, n_nights = model(nights)
    out: dict[str, Any] = {
        "made": now_iso,
        "comfort_at": comfort_at,
        "room_now": room_now,
        "k": round(k, 5) if k else None,
        "tau_h": round(1 / k, 1) if k else None,
        "evening_drop": round(evening_drop, 2) if evening_drop is not None else None,
        "nights_used": n_nights,
        "points": [],
        "room_at_comfort": None,
        "warmup_min": None,
        "warmups_used": 0,
        "warmup_band": None,
        "suggested_start": None,
        "outdoor_min": min([t for _, t in forecast if t is not None], default=None),
        "gas_before6": gas_before6,
        "gas_after6": gas_after6,
        "morning_target": morning_target,
    }
    if k is None or evening_drop is None or room_now is None or out["outdoor_min"] is None:
        return out
    # Evening: room now + learned drop at 01:00 (straight line), then the model
    quiet_dt = datetime.fromisoformat(now_iso)
    if quiet_dt.hour >= 12:
        quiet_dt += timedelta(days=1)
    quiet_at = quiet_dt.replace(hour=QUIET_FROM_HOUR, minute=0, second=0, microsecond=0).isoformat(timespec="seconds")
    if _minutes(now_iso) < _minutes(quiet_at) < _minutes(comfort_at):
        points = [(now_iso, round(room_now, 2)), *simulate(room_now + evening_drop, quiet_at, forecast, k, comfort_at)]
    else:
        points = simulate(room_now, now_iso, forecast, k, comfort_at)
    out["points"] = points
    out["room_at_comfort"] = points[-1][1]
    fc = [(_minutes(f_iso), temp) for f_iso, temp in forecast if temp is not None]
    rate, n_warm, band = warmup_rate(
        episodes, _outdoor_at(fc, _minutes(comfort_at)), room_id=room_id, room_name=room_name
    )
    out["warmups_used"] = n_warm
    out["warmup_band"] = band
    if rate:
        deficit = max(morning_target - out["room_at_comfort"], 0.0)
        out["warmup_min"] = round(deficit / rate)
        out["suggested_start"] = _iso_from(comfort_at, -out["warmup_min"])
    return out


def _temp(value: float | None) -> str:
    """One decimal, "-" when missing (was shown as 0.0)."""
    return "-" if value is None else f"{value:.1f}"


def night_line(n: Night) -> str:
    """One human-readable line about last night for the daily notification."""
    start = n["start"][11:16]
    end = n["end"][11:16]
    base = "- Night {}-{}: {} -> {} degC (outside avg {}, people home in the evening {}), evening hold {} min, evening drop {}".format(
        start,
        end,
        _temp(n["room_start"]),
        _temp(n["room_end"]),
        "-" if n["outdoor_avg"] is None else n["outdoor_avg"],
        n["people_evening"] if n.get("people_evening") is not None else "-",
        n["hold_min"] if n["hold_min"] is not None else "-",
        "-" if (drop := n.get("evening_drop")) is None else f"{drop:+.1f}",
    )
    if n["valid"]:
        base += ", cooling tau {} h".format(n["tau_h"])
    else:
        base += ", not used ({})".format(", ".join(n["invalid_reasons"]))
    predicted, error = n.get("predicted_end_room"), n["prediction_error"]
    if predicted is not None and error is not None:  # they are set together
        base += f", predicted {predicted:.1f} (error {error:+.1f})"
    return base


def prediction_line(p: dict[str, Any]) -> str:
    """One human-readable line about tonight's prediction."""
    if p["k"] is None:
        return "- Tonight: still learning the cooling rate ({}/{} usable nights)".format(p["nights_used"], MIN_NIGHTS)
    if p["room_at_comfort"] is None:
        return "- Tonight: no prediction (room temperature or forecast missing)"
    line = "- Tonight: room {:.1f} at {} (outside min {}, tau {} h, evening drop {:+.1f})".format(
        p["room_at_comfort"], p["comfort_at"][11:16], p["outdoor_min"], p["tau_h"], p["evening_drop"]
    )
    if p["suggested_start"]:
        line += "; to be {:.0f} degC by then I would start at {} ({} min warm-up, {})".format(
            p.get("morning_target", MORNING_TARGET),
            p["suggested_start"][11:16],
            p["warmup_min"],
            "outside band " + p["warmup_band"] if p.get("warmup_band") else "all mornings",
        )
    else:
        line += "; warm-up time still learning ({}/{} mornings)".format(p["warmups_used"], MIN_WARMUPS)
    if p["gas_before6"] is not None and p["gas_after6"] is not None:
        line += "; gas before/after 06:00 {:.3f}/{:.3f}".format(p["gas_before6"], p["gas_after6"])
    return line
