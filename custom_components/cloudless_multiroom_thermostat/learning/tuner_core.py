"""
tuner_core - warm-up episodes and PID advice
--------------------------------------------
Plain Python with no Home Assistant imports, so it is unit testable. All I/O
and HA access lives in runner.py and store.py.

An episode is a list of one-minute samples (dicts) taken while the boiler PID
works towards a target, from the moment demand appears until the watch after
reaching the target ends (see watch_end).
"""

from __future__ import annotations

# Schema 2: the watch after reaching target ends at the first reheat (or an
# earlier disturbance) instead of always running 90 minutes, so overshoot, dip
# and flame starts are measured differently. Records of different schemas are
# not compared with each other; records from before schema 1 carry no field.
# Schema 3: top-ups (kind) are kept out of the advice, and with thermostat.yaml
# max_ch is the flow limit the thermostat really asks for (before, a recorded
# 40 could have been a 50 degC limit).
import itertools
from collections.abc import Callable, Iterable
from typing import Any

from .records import Episode

SCHEMA = 3
# Schema 4: the PID runs in the integration (Flow from the integration, #82):
# the gains are in degC of flow per degC, so the limits are on that scale and
# these warm-ups are only compared with each other (#297)
SCHEMA_FLOW = 4
# A schema 4 record's flow_req_source. Records without it (before #353)
# sampled the thermostat's own request sensor, which in flow mode stays at the
# flow limit instead of what the integration sends.
FLOW_REQ_INTEGRATION = "integration"

POST_REACH_MIN = 90  # longest watch after the room first reaches target
MIN_WATCH_MIN = 20  # a watch cut short before this is not judged
MAX_RISE_MIN = 240  # give up on reaching target after this long
MIN_EPISODE_MIN = 30  # shorter episodes are not judged
DHW_MAX_MIN = 10  # more hot-water time than this disturbs the episode
MIN_RISE = 0.5  # degC below target at the start for a warm-up; less is a top-up

OVERSHOOT_LIMIT = 0.4  # degC above target
SLOW_RISE_MIN = 60  # minutes to reach target counted as slow
UNDERSHOOT_LIMIT = 0.4  # degC below target after the first reach
FLAME_STARTS_PER_HOUR = 6  # more than this is short-cycling
CONSISTENT_EPISODES = 2  # this many valid episodes in a row must agree
STEP = 0.10  # 10 % parameter step
CONDENSING_RETURN = 55.0  # degC: below this return temperature a condensing boiler condenses
FLOW_MARGIN = 2.0  # degC the real flow may run above the flow limit before it counts
LOW_LOAD_END_MARGIN = 1.0  # degC above the requested flow at the end of a burn: the boiler stopped on its own
MIN_POWER_MINUTES = 60  # burner minutes in low-load warm-ups before the minimum power is measured
MIN_POWER_RANGE = (1.0, 40.0)  # kW; a measured minimum outside this is ignored
GAS_KWH_PER_M3 = 9.77  # gross calorific value of Dutch natural gas (35.17 MJ/m3)
REQUEST_MARGIN = 0.5  # degC: a requested flow above the limit by more than this is a firmware fault

# Only episodes led by the followed room (the "Room to follow" option, matched
# by room id) are used for tuning. Other rooms' episodes are still recorded
# (reason "other_room") and get advice of their own in per_room(), observe
# only, to judge whether they need parameters of their own. The class name "living" is what the records store for the
# followed room; it is kept so older records group with new ones.

# Advice limits for an ESPHome PID whose output spans a 0 to 100 degC flow
# range. The PID output is a fraction of that range, so the same flow response
# needs gains in inverse proportion to it: at a 40 degC limit every limit is
# 100 / 40 = 2.5 times higher (see limits()).
LIMITS = {"kp": (0.3, 1.5), "ki": (0.0005, 0.01), "kd": (0.0, 2000.0)}
LIMITS_RANGE = 100.0


def limits(name: str, max_ch: float | None = None, schema: int | None = None) -> tuple[float, float]:
    """(low, high) for a parameter at flow limit max_ch (None: LIMITS_RANGE).

    With the integration's own PID (schema SCHEMA_FLOW) the output is the flow
    itself, so the limits are those of a 1 degC range: firmware gains times the
    flow limit, whatever the limit.
    """
    low, high = LIMITS[name]
    if schema == SCHEMA_FLOW:
        return round(low * LIMITS_RANGE, 6), round(high * LIMITS_RANGE, 6)
    if not max_ch or max_ch <= 0:
        return low, high
    factor = LIMITS_RANGE / max_ch
    return round(low * factor, 6), round(high * factor, 6)


OUTDOOR_BANDS = ((0.0, "below_0"), (8.0, "0_8"), (15.0, "8_15"))


def outdoor_band(temp: float | None) -> str:
    if temp is None:
        return "unknown"
    for upper, name in OUTDOOR_BANDS:
        if temp < upper:
            return name
    return "above_15"


def schema_of(record: Episode) -> int:
    return record.get("schema", 1)


def flow_req_trusted(record: Episode) -> bool:
    """The record's flow_req is the request that went to the heat source (#353)."""
    return schema_of(record) != SCHEMA_FLOW or record.get("flow_req_source") == FLOW_REQ_INTEGRATION


def in_mode(record: Episode, flow: bool | None) -> bool:
    """Recorded with the PID the system runs now: the integration's (flow) or the firmware's (#354).

    None: any. A warm-up from shadow mode ran on the current heating's own control, never on a PID
    the advice can judge (#282): only for any.
    """
    if record.get("shadow"):
        return flow is None
    return flow is None or (schema_of(record) == SCHEMA_FLOW) == flow


def watch_end(samples: list[dict[str, Any]], reach_idx: int) -> tuple[int | None, str | None]:
    """
    Where the watch after the room first reached target ends, and why:
    (index of the first sample left out, reason), or (None, None) while it
    goes on.

    - "reheat": the burner starts for heating again after it went off. What
      follows is the next heat, not this warm-up (a hot-water draw doesn't count).
    - "target_changed" (or "schedule_changed" when a switch point changed
      it), "winner_changed", "garden_doors": a disturbance. The
      episode is judged on what came before it if the watch lasted at least
      MIN_WATCH_MIN, otherwise the disturbance makes it invalid.
    - "cap": POST_REACH_MIN minutes without any of these.
    """
    first = samples[0]
    cap = reach_idx + POST_REACH_MIN
    burner_off = False
    for i in range(reach_idx + 1, min(len(samples), cap)):
        s = samples[i]
        if s["target"] != first["target"]:
            return i, _target_reason(s)
        if s["area"] not in (first["area"], "Off"):
            return i, "winner_changed"
        if s["garden_paused"]:
            return i, "garden_doors"
        if s["dhw"]:
            continue
        if not s["flame"]:
            burner_off = True
        elif burner_off:
            return i, "reheat"
    if len(samples) >= cap:
        return cap, "cap"
    return None, None


def room_class(room_id: str | None, followed_room_id: str | None) -> str:
    """Stored with each record for older readers; advice and progress use is_room."""
    return "living" if room_id is not None and room_id == followed_room_id else "other"


def is_room(record: Episode, room_id: str | None, room_name: str | None) -> bool:
    """True for a record of the room with room_id (the room followed now).

    Newer records carry room_id, which survives a rename. Older ones (and the
    copied pyscript history) only have the room name in area. Without a room
    to compare (room_id and room_name None) the stamped room_class decides.
    """
    if room_id is None and room_name is None:
        return record.get("room_class") == "living"
    if record.get("room_id") is not None:
        return record["room_id"] == room_id
    if record.get("area"):
        return record["area"].casefold() == (room_name or "").casefold()
    return record.get("room_class") == "living"


def episode_kind(record: Episode) -> str:
    """warm_up, or top_up when the room started less than MIN_RISE below target.

    A top-up is the burner reheating a room that sits just below target. On a
    boiler whose minimum output is well above the room's load one burn
    overshoots whatever the PID values are, so top-ups say little about them.
    Derived from target and start_temp, so older records are sorted too; a
    record without them counts as a warm-up.
    """
    target, start = record.get("target"), record.get("start_temp")
    if target is None or start is None:
        return "warm_up"
    return "warm_up" if round(target - start, 2) >= MIN_RISE else "top_up"


def for_advice(record: Episode, room_id: str | None = None, room_name: str | None = None) -> bool:
    """A valid warm-up (not a top-up) of the room followed now: what the PID advice learns from."""
    return judged_valid(record, room_id, room_name) and episode_kind(record) == "warm_up"


def judged_valid(record: Episode, room_id: str | None = None, room_name: str | None = None) -> bool:
    """A valid episode of the room followed now.

    "other_room" is left out: it is stamped when the episode is recorded, so
    an episode of a room that became the followed room later still counts.
    """
    reasons = record.get("invalid_reasons")
    ok = record.get("valid", False) if reasons is None else all(r == "other_room" for r in reasons)
    return ok and is_room(record, room_id, room_name)


def analyse(
    samples: list[dict[str, Any]],
    params: dict[str, Any],
    start_reason: str,
    extra_reasons: Iterable[str] = (),
    *,
    room_id: str | None,
    followed_room_id: str | None,
) -> Episode:
    """Turn one episode's samples into a record for episodes.jsonl.

    room_id is the room that led the episode, followed_room_id the room the
    advice learns from.
    """
    first = samples[0]
    target = first["target"]
    reasons = list(extra_reasons)

    reach_idx = next((i for i, s in enumerate(samples) if s["room"] is not None and s["room"] >= target), None)
    samples, watch_min, watch_reason = _watch(samples, reach_idx, reasons)
    flame_starts = len([1 for a, b in itertools.pairwise(samples) if b["flame"] and not a["flame"]])
    hours = max(len(samples) / 60.0, 1 / 60.0)
    outdoors = [s["outdoor"] for s in samples if s["outdoor"] is not None]
    outdoor_avg = round(sum(outdoors) / len(outdoors), 1) if outdoors else None
    integrals = [s["integral"] for s in samples if s["integral"] is not None]
    burn_stats, hot_ends = _burn_stats(samples)
    reasons += _invalid_reasons(samples, reach_idx, room_id, followed_room_id)

    record: Episode = {
        "schema": SCHEMA,
        "watch_min": watch_min,
        "watch_end": watch_reason,
        "start": first["t"],
        "end": samples[-1]["t"],
        "start_reason": start_reason,
        "room_id": room_id,
        "area": first["area"],
        "room_class": room_class(room_id, followed_room_id),
        "target": target,
        "start_temp": first["room"],
        "outdoor_avg": outdoor_avg,
        "outdoor_band": outdoor_band(outdoor_avg),
        "rise_min": reach_idx,
        **_after_target(samples, reach_idx, target),
        "flame_starts": flame_starts,
        "flame_starts_per_hour": round(flame_starts / hours, 1),
        "flame_on_min": len([1 for s in samples if s["flame"]]),
        "dhw_min": len([1 for s in samples if s["dhw"]]),
        **burn_stats,
        **_water_stats(samples),
        "people_avg": _avg([s.get("people") for s in samples]),
        "integral_min": min(integrals, default=None),
        "integral_max": max(integrals, default=None),
        "params": params,
        "valid": not reasons,
        "invalid_reasons": reasons,
    }
    record["kind"] = episode_kind(record)
    burns_end_hot = record["burns_end_hot"]
    record["low_load"] = (
        None
        if burns_end_hot is None
        else record["flame_starts_per_hour"] > FLAME_STARTS_PER_HOUR and 2 * burns_end_hot >= hot_ends
    )
    return record


def _watch(
    samples: list[dict[str, Any]], reach_idx: int | None, reasons: list[str]
) -> tuple[list[dict[str, Any]], int | None, str | None]:
    """Cut the samples at the end of the watch after the target was reached: (samples, watch_min, watch_end).

    A watch ended early by a change of target, winner or garden doors adds that reason.
    """
    if reach_idx is None:
        return samples, None, None
    end, watch_reason = watch_end(samples, reach_idx)
    if end is not None:
        samples = samples[:end]
    else:
        watch_reason = "heating_stopped"  # the runner ended it: heating went off
    watch_min = len(samples) - reach_idx
    if (
        watch_reason in ("target_changed", "schedule_changed", "winner_changed", "garden_doors")
        and watch_min < MIN_WATCH_MIN
    ):
        reasons.append(watch_reason)
    return samples, watch_min, watch_reason


def _after_target(samples: list[dict[str, Any]], reach_idx: int | None, target: float) -> Episode:
    """Overshoot, minutes above target and the dip after the peak, once the target was reached."""
    after = samples[reach_idx:] if reach_idx is not None else []
    rooms_after = [s["room"] for s in after if s["room"] is not None]
    if not rooms_after:
        return {"overshoot": None, "minutes_above_target": 0, "undershoot": None}
    peak = max(rooms_after)
    trough = min(rooms_after[rooms_after.index(peak) :])
    return {
        "overshoot": round(peak - target, 2),
        "minutes_above_target": len([1 for r in rooms_after if r > target]),
        "undershoot": round(max(target - trough, 0.0), 2),
    }


def _target_reason(sample: dict[str, Any]) -> str:
    """Why the target changed: a switch point of the schedule, or anything else."""
    return "schedule_changed" if sample.get("by_schedule") else "target_changed"


def _invalid_reasons(
    samples: list[dict[str, Any]], reach_idx: int | None, room_id: str | None, followed_room_id: str | None
) -> list[str]:
    """Why an episode can't be used for advice, besides an early end of the watch."""
    first = samples[0]
    caps = {s["max_ch"] for s in samples if s.get("max_ch") is not None}
    checks = [
        ("too_short", len(samples) < MIN_EPISODE_MIN),
        ("other_room", room_id is None or room_id != followed_room_id),
        # "Off" is not another room: the winner turns Off as soon as the leading
        # room reaches its target, which every successful warm-up does
        ("winner_changed", any(s["area"] not in (first["area"], "Off") for s in samples)),
        ("target_changed", any(s["target"] != first["target"] and not s.get("by_schedule") for s in samples)),
        # A switch point during the warm-up: shown apart, the schedule is the user's (#119)
        ("schedule_changed", any(s["target"] != first["target"] and s.get("by_schedule") for s in samples)),
        ("garden_doors", any(s["garden_paused"] for s in samples)),
        ("hot_water", len([1 for s in samples if s["dhw"]]) > DHW_MAX_MIN),
        ("target_not_reached", reach_idx is None),
        ("max_ch_changed", len(caps) > 1),
    ]
    return [reason for reason, failed in checks if failed]


def _burn_stats(samples: list[dict[str, Any]]) -> tuple[Episode, int]:
    """Burn and off lengths and the burns that ended hot; also how many burns have a known end.

    Low-load detection: burn and off length in minutes (one sample a
    minute, so short ones round), and how many burns ended with the flow
    above what was asked: the boiler stopping on its own.
    """
    burns, offs = _burns(samples)
    ends = [hot for _, hot in burns if hot is not None]
    stats: Episode = {
        "burn_avg_min": _avg([n for n, _ in burns]),
        "burn_min_min": min((n for n, _ in burns), default=None),
        "off_avg_min": _avg(offs),
        "off_min_min": min(offs, default=None),
        "burns_end_hot": len([1 for hot in ends if hot]) if ends else None,
    }
    return stats, len(ends)


def _water_stats(samples: list[dict[str, Any]]) -> Episode:
    """Flow, request, flow limit, gas and return water of an episode."""
    # Flow water for heating only: during a hot-water draw a combi boiler runs
    # its water much hotter (60+ degC), which says nothing about the warm-up
    waters = [s["water"] for s in samples if not s["dhw"] and s["water"] is not None]
    # The boiler's own flow limit (maximum CH setpoint): it caps what the PID
    # can ask for, so warm-ups with a different limit are not comparable
    caps = [s["max_ch"] for s in samples if s.get("max_ch") is not None]
    # Heating curve data: requested and real flow while the burner
    # heats (not hot water), against the flow limit of that minute
    burning = [s for s in samples if s["flame"] and not s["dhw"]]
    requests = [s["flow_req"] for s in samples if not s["dhw"] and s.get("flow_req") is not None]
    gas = [s["gas"] for s in samples if s.get("gas") is not None]
    return {
        "water_peak": max(waters, default=None),
        "max_ch": caps[0] if caps else None,
        "water_avg": _avg([s["water"] for s in burning if s["water"] is not None]),
        "flow_req_max": max(requests, default=None),
        "flow_req_avg": _avg([s["flow_req"] for s in burning if s.get("flow_req") is not None]),
        "flow_above_limit_min": _minutes_above_limit(samples, "water", FLOW_MARGIN),
        "req_above_limit_min": _minutes_above_limit(samples, "flow_req", REQUEST_MARGIN),
        "gas_used": round(gas[-1] - gas[0], 3) if gas else None,
        **_return_stats(samples),
    }


def _minutes_above_limit(samples: list[dict[str, Any]], key: str, margin: float) -> int | None:
    hits = [s for s in samples if not s["dhw"] and s.get(key) is not None and s.get("max_ch") is not None]
    return len([1 for s in hits if s[key] > s["max_ch"] + margin]) if hits else None


def _return_stats(samples: list[dict[str, Any]]) -> Episode:
    """Return water while the burner runs for heating (not hot water).

    Below ~55 degC the condensing boiler recovers extra heat, the lower the
    better. condensing_pct is the share of those minutes with the return
    below CONDENSING_RETURN, in %: lets a lower flow be judged on gas.
    """
    returns = [s["ret"] for s in samples if s["flame"] and not s["dhw"] and s.get("ret") is not None]
    if not returns:
        return {"return_avg": None, "condensing_pct": None, "return_max": None}
    return {
        "return_avg": round(sum(returns) / len(returns), 1),
        "condensing_pct": round(100 * len([r for r in returns if r < CONDENSING_RETURN]) / len(returns)),
        "return_max": max(returns),
    }


def _burns(samples: list[dict[str, Any]]) -> tuple[list[tuple[int, Any]], list[int]]:
    """
    Burns for heating as (minutes, ended_hot), and the off periods between
    two burns in minutes. A burn with a hot water minute is left out, and so
    are a burn already running at the first sample and one still running at
    the last (their length is unknown). ended_hot:
    the flow at the burn's last minute was above the request by
    LOW_LOAD_END_MARGIN (or, without a request, at the flow limit); None
    without the data to tell.
    """
    burns, offs = [], []
    run, off = [], None
    for s in [*samples, None]:
        if s is not None and s["flame"]:
            if off is not None and not run:
                offs.append(off)
                off = None
            run.append(s)
            continue
        if run:
            if s is not None and run[0] is not samples[0] and not any(r["dhw"] for r in run):
                last = run[-1]
                req, cap, water = last.get("flow_req"), last.get("max_ch"), last["water"]
                if water is None or (req is None and cap is None):
                    hot = None
                elif req is not None:
                    hot = water > req + LOW_LOAD_END_MARGIN
                else:
                    hot = water >= cap
                burns.append((len(run), hot))
            run, off = [], 0
        if s is not None and off is not None:
            off += 1
    return burns, offs


def _avg(values: list[Any]) -> float | None:
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 1) if values else None


def verdict(episode: Episode) -> str | None:
    """What a single valid episode (see judged_valid) asks for, or None when it is within limits."""
    if episode["overshoot"] is not None and episode["overshoot"] > OVERSHOOT_LIMIT:
        return "overshoot"
    # A low-load warm-up cycles because the boiler's smallest flame is more
    # than the room can take: no PID value changes that
    if not episode.get("low_load") and (
        episode["flame_starts_per_hour"] > FLAME_STARTS_PER_HOUR
        or (episode["undershoot"] is not None and episode["undershoot"] > UNDERSHOOT_LIMIT)
    ):
        return "oscillating"
    if episode["rise_min"] is not None and episode["rise_min"] > SLOW_RISE_MIN:
        return "slow"
    return None


ACTIONS = {
    "overshoot": ("ki", -STEP, f"overshoot above {OVERSHOOT_LIMIT:.1f} degC"),
    "oscillating": ("kp", -STEP, "swinging around target or short-cycling"),
    "slow": ("kp", +STEP, "slow warm-up without overshoot"),
}


def recommend(
    episodes: list[Episode],
    params: dict[str, Any],
    *,
    room_id: str | None = None,
    room_name: str | None = None,
    flow: bool | None = None,
) -> dict[str, Any] | None:
    """
    Look at the most recent valid episodes of the followed room (room_id,
    room_name) in the latest one's group (outdoor band + boiler flow limit +
    schema).
    Recommend one change only when the last CONSISTENT_EPISODES of them
    agree. Returns None or a dict. flow: only warm-ups of that PID (see
    in_mode()), so gains are never judged on the other controller's scale.
    """
    valid = [e for e in episodes if for_advice(e, room_id, room_name) and in_mode(e, flow)]
    if not valid:
        return None
    last = valid[-1]
    group = [
        e
        for e in valid
        if e["outdoor_band"] == last["outdoor_band"]
        and e.get("max_ch") == last.get("max_ch")
        and schema_of(e) == schema_of(last)
    ][-CONSISTENT_EPISODES:]
    if len(group) < CONSISTENT_EPISODES:
        return None
    verdicts = {verdict(e) for e in group}
    if len(verdicts) != 1:
        return None
    v = verdicts.pop()
    if v is None:
        return None

    name, step, why = ACTIONS[v]
    low, high = limits(name, last.get("max_ch"), schema_of(last))
    old = params[name]
    rec = {
        "verdict": v,
        "param": name,
        "old": old,
        "new": old,
        "why": why,
        "at_limit": False,
        # What the advice was based on, for autotune: the group and the PID
        # values its episodes ran on
        "band": last["outdoor_band"],
        "max_ch": last.get("max_ch"),
        "schema": schema_of(last),
        "group_params": [e.get("params") for e in group],
    }
    if not low <= old <= high:
        # Another PID scale than limits() knows: clamping into the range
        # could move the value against the verdict (overshoot -> raise Ki)
        return {**rec, "outside_range": True, "low": low, "high": high}
    new = round(min(max(old * (1 + step), low), high), 5)
    if new == old:
        return {**rec, "at_limit": True}
    return {**rec, "new": new}


def per_room(
    episodes: list[Episode],
    params: dict[str, Any],
    rooms: list[tuple[str, str]],
    params_of: Callable[[str], dict[str, Any]] | None = None,
    flow: bool | None = None,
) -> list[dict[str, Any]]:
    """
    PID advice for every room with at least CONSISTENT_EPISODES valid warm-ups
    (observe only). rooms is a list of (room_id, name). Each room is
    judged on its own warm-ups, the same way as the followed room; nothing is
    applied. Returns a list of {room_id, room, warm_ups, other_pid, rec}:
    with flow given, warm_ups counts those of the current PID only and
    other_pid those of the other one (#354).
    """
    out = []
    for room_id, name in rooms:
        ups = [e for e in episodes if for_advice(e, room_id, name)]
        if len(ups) < CONSISTENT_EPISODES:
            continue
        n = sum(1 for e in ups if in_mode(e, flow))
        out.append(
            {
                "room_id": room_id,
                "room": name,
                "warm_ups": n,
                "other_pid": len(ups) - n,
                "rec": recommend(
                    episodes, params_of(room_id) if params_of else params, room_id=room_id, room_name=name, flow=flow
                ),
            }
        )
    return out


BAND_NAMES = {"below_0": "below 0", "0_8": "0 to 8", "8_15": "8 to 15", "above_15": "above 15"}


def curve_line(episodes: list[Episode]) -> str | None:
    """
    Heating curve data (observe only): how many warm-ups there are at
    the current flow limit per outdoor band, and whether the flow stayed at
    that limit. Warm-ups of every room count, of the latest schema; the
    flow limit is the latest warm-up's. None without a warm-up with a limit.
    """
    ups = _curve_warm_ups(episodes)
    if not ups:
        return None
    last = ups[-1]
    bands = ", ".join(
        f"{label}: {len([1 for e in ups if e.get('outdoor_band') == band])}" for band, label in BAND_NAMES.items()
    )
    line = f"Heating curve data at flow limit {last['max_ch']:g} °C: {len(ups)} warm-ups (outdoor {bands} °C)"
    return line + _flow_above_limit(ups) + _request_above_limit(ups)


def _curve_warm_ups(episodes: list[Episode]) -> list[Episode]:
    """Usable warm-ups (any room) at the latest warm-up's flow limit and schema."""
    ups = [
        e
        for e in episodes
        if episode_kind(e) == "warm_up"
        and e.get("max_ch") is not None
        and all(r == "other_room" for r in e.get("invalid_reasons") or [])
    ]
    if not ups:
        return []
    last = ups[-1]
    return [e for e in ups if e["max_ch"] == last["max_ch"] and schema_of(e) == schema_of(last)]


def _flow_above_limit(ups: list[Episode]) -> str:
    flow = [(minutes, e.get("water_peak")) for e in ups if (minutes := e.get("flow_above_limit_min")) is not None]
    if not flow:
        return ""
    over = [water for minutes, water in flow if minutes > 0]
    text = f". Flow more than {FLOW_MARGIN:g} °C above the limit in {len(over)} of {len(flow)}"
    peak = max((water for water in over if water is not None), default=None)
    return text if peak is None else f"{text} (highest {peak:g} °C)"


def _request_above_limit(ups: list[Episode]) -> str:
    req = [minutes for e in ups if (minutes := e.get("req_above_limit_min")) is not None]
    if not req:
        return ""
    return f"; requested flow above the limit in {len([1 for minutes in req if minutes > 0])} of {len(req)}"


def _or_dash(value: Any) -> str:
    """A value for a report line, "-" when it is missing (sensor not set or no data)."""
    return "-" if value is None else value


def summary_line(e: Episode) -> str:
    """One human-readable line for the daily notification."""
    start = e["start"][11:16]
    if not e["valid"]:
        return "- {} {}: skipped ({})".format(start, e["area"], ", ".join(e["invalid_reasons"]))
    # A valid warm-up reached its target, so it has an overshoot and a dip
    overshoot, dip = e.get("overshoot"), e.get("undershoot")
    condensing = e.get("condensing_pct")
    line = (
        f"- {start} {e['area']} -> {e['target']:.1f} degC (outside {_or_dash(e['outdoor_avg'])} degC): "
        f"target after {e['rise_min']} min, overshoot {overshoot:+.1f}, dip {dip:.1f}, "
        f"{e['flame_starts']} flame starts, water max {_or_dash(e.get('water_peak'))}, "
        f"return avg {_or_dash(e.get('return_avg'))}, condensing {'-' if condensing is None else f'{condensing}%'}"
    )
    if e.get("max_ch") is not None:
        line += f", flow limit {e['max_ch']:g}"
    if e.get("cost") is not None:
        line += f", gas {e['gas_used']:g} m3 cost {e['cost']:.2f}"
    if episode_kind(e) == "top_up":
        line += ", top-up (not used for advice)"
    if e.get("low_load"):
        line += ", low load: {} starts/h, burns {} min, off {} min (not a PID problem)".format(
            e["flame_starts_per_hour"], _or_dash(e.get("burn_avg_min")), _or_dash(e.get("off_avg_min"))
        )
    return line


def boiler_min_power(max_capacity: float | None, min_modulation: float | None) -> float | None:
    """Minimum power the boiler reports (OpenTherm ID 15): capacity times minimum modulation."""
    if not max_capacity or min_modulation is None or not 0 < min_modulation <= 100:
        return None
    kw = max_capacity * min_modulation / 100
    return round(kw, 1) if MIN_POWER_RANGE[0] <= kw <= MIN_POWER_RANGE[1] else None


def boiler_identity_line(boiler: dict[str, Any]) -> str | None:
    """Evening report line with what the boiler says about itself; None when it says nothing."""
    parts = []
    if boiler.get("member_id") is not None:
        parts.append(f"OpenTherm member ID {boiler['member_id']:g}")
    if boiler.get("max_capacity"):
        parts.append(f"maximum capacity {boiler['max_capacity']:g} kW")
    if boiler.get("min_modulation") is not None:
        parts.append(f"minimum modulation {boiler['min_modulation']:g}%")
    return "Boiler: " + ", ".join(parts) if parts else None


def min_power(
    episodes: list[Episode], setting_kw: float | None = None, boiler_kw: float | None = None
) -> dict[str, Any]:
    """
    The boiler's smallest burner power: the setting when set, then
    what the boiler reports, otherwise measured from low-load
    warm-ups without hot water, where the boiler burns at its minimum: gas
    used over burner minutes. Returns {source, kw, minutes} with source
    setting, boiler, measured or measuring.
    """
    if setting_kw:
        return {"source": "setting", "kw": round(setting_kw, 1), "minutes": None}
    if boiler_kw:
        return {"source": "boiler", "kw": boiler_kw, "minutes": None}
    low = [
        (on, gas)
        for e in episodes
        if e.get("low_load") and not e.get("dhw_min") and (gas := e.get("gas_used")) and (on := e.get("flame_on_min"))
    ]
    minutes = sum(on for on, _ in low)
    if minutes < MIN_POWER_MINUTES:
        return {"source": "measuring", "kw": None, "minutes": minutes}
    kw = sum(gas for _, gas in low) / minutes * 60 * GAS_KWH_PER_M3
    if not MIN_POWER_RANGE[0] <= kw <= MIN_POWER_RANGE[1]:
        return {"source": "measuring", "kw": None, "minutes": minutes}
    return {"source": "measured", "kw": round(kw, 1), "minutes": minutes}


def min_power_line(mp: dict[str, Any]) -> str:
    """Boiler minimum power for the evening report."""
    if mp["source"] == "setting":
        return f"Boiler minimum power: {mp['kw']:g} kW (setting)"
    if mp["source"] == "boiler":
        return f"Boiler minimum power: {mp['kw']:g} kW (reported by the boiler)"
    if mp["source"] == "measured":
        return f"Boiler minimum power: about {mp['kw']:g} kW, measured over {mp['minutes']} burner minutes in low-load warm-ups"
    return f"Boiler minimum power: measuring ({mp['minutes']}/{MIN_POWER_MINUTES} burner minutes in low-load warm-ups)"


BOILER_SETTINGS = (("max_ch", "max flow"), ("dhw_setpoint", "hot water"))


def boiler_change_line(before: dict[str, Any], now: dict[str, Any]) -> str | None:
    """A report line when a boiler setting changed since the last report, else None.

    before and now map "max_ch" / "dhw_setpoint" to a value or None. A setting
    without a value on either side (not configured, unavailable, first report)
    is not reported as a change.
    """
    before = before or {}
    parts = [
        f"{label} {before[key]:g} -> {now[key]:g} degC"
        for key, label in BOILER_SETTINGS
        if before.get(key) is not None and now.get(key) is not None and before[key] != now[key]
    ]
    return "Boiler settings changed since the last report: " + ", ".join(parts) if parts else None
