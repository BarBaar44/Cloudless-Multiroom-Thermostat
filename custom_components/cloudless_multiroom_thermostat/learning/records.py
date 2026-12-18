"""The shapes of the learning features' records (stored as JSON lines).

Older records lack the fields added since, so every field is optional:
read them with .get() unless the record was just made. The schema field
says which rules a warm-up was recorded under (tuner_core.SCHEMA).
"""

from __future__ import annotations

from typing import Any, TypedDict


class Episode(TypedDict, total=False):
    """A finished warm-up or top-up (tuner_core.analyse); the runner adds the price and cost.

    Parts of an episode are built separately and also typed as Episode.
    """

    schema: int
    # "integration" on schema 4 records since #353: flow_req is the request it sent
    flow_req_source: str
    # True since #282: heated by the current heating in shadow mode, not by a PID the advice can judge
    shadow: bool
    watch_min: int | None
    watch_end: str | None
    start: str
    end: str
    start_reason: str
    room_id: str | None
    area: str
    room_class: str
    target: float
    start_temp: float | None
    outdoor_avg: float | None
    outdoor_band: str
    rise_min: int | None
    overshoot: float | None
    minutes_above_target: int
    undershoot: float | None
    flame_starts: int
    flame_starts_per_hour: float
    flame_on_min: int
    dhw_min: int
    burn_avg_min: float | None
    burn_min_min: int | None
    off_avg_min: float | None
    off_min_min: int | None
    burns_end_hot: int | None
    water_peak: float | None
    max_ch: float | None
    water_avg: float | None
    flow_req_max: float | None
    flow_req_avg: float | None
    flow_above_limit_min: int | None
    req_above_limit_min: int | None
    gas_used: float | None
    return_avg: float | None
    condensing_pct: int | None
    return_max: float | None
    people_avg: float | None
    integral_min: float | None
    integral_max: float | None
    params: dict[str, float | None]  # kp, ki, kd
    valid: bool
    invalid_reasons: list[str]
    kind: str  # warm_up or top_up
    low_load: bool | None
    gas_price: float | None  # at the start
    cost: float | None


class Night(TypedDict, total=False):
    """A night with the heating off (night_core.analyse)."""

    schema: int
    start: str
    end: str
    end_reason: str
    hours: float
    room_id: str | None
    room_start: float | None
    room_peak: float | None
    room_end: float | None
    drop: float | None
    hold_min: int | None
    evening_drop: float | None
    outdoor_avg: float | None
    outdoor_min: float | None
    wind_avg: float | None
    people_evening: float | None
    quiet_samples: int
    mean_delta: float | None
    k: float | None
    tau_h: float | None
    gas_used: float | None
    valid: bool
    invalid_reasons: list[str]
    predicted_end_room: float | None
    prediction_error: float | None
    rooms: dict[str, dict[str, Any]]  # room id -> that room's night (night_core.room_nights)
