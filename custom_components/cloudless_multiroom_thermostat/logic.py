"""Pure heating logic, no Home Assistant imports, so it is unit testable."""

from __future__ import annotations

from dataclasses import dataclass, replace

# How much further below target another room must be to take over from the winner (#561)
WINNER_MARGIN = 0.2


@dataclass(frozen=True)
class RoomDemand:
    """What one room asks for right now."""

    room_id: str
    name: str
    heating: bool  # effective mode is heat (not off, paused or away-off)
    target: float | None
    current: float | None
    drives: bool = True  # False: heats along, never drives the heat source


@dataclass(frozen=True)
class Winner:
    """Result of the Tier 1 selection."""

    room_id: str | None  # None means "Off"
    name: str
    target: float
    current: float | None
    delta: float


def select_winner(
    rooms: list[RoomDemand], off_temp: float, fallback_current: float | None, previous: str | None = None
) -> Winner:
    """Pick the room that drives the heat source.

    Rule 1+2: among heating rooms, the largest positive demand (target minus current).
    Rule 3: with no positive demand, the largest overshoot only fills current/delta
    (a room exactly at target counts too, so the current is never left empty).
    Rule 0: no genuine demand means "Off" with the off temperature.
    Rooms that don't drive the heat source never count.
    The previous winner keeps its place while it has demand, until another room
    is WINNER_MARGIN further below its target.
    """
    best_delta = -999.0
    best_dev = 0.0
    best: RoomDemand | None = None

    for room in rooms:
        if not room.heating or not room.drives or room.target is None or room.current is None:
            continue
        delta = round(room.target - room.current, 1)
        dev = abs(delta)
        if (delta > 0 and delta > best_delta) or (best_delta <= 0 and (best is None or dev > best_dev)):
            best_delta, best_dev, best = delta, dev, room

    if best is not None and best_delta > 0:
        best, best_delta = _keep_previous(rooms, previous, best, best_delta)
    if best is None:
        return Winner(None, "Off", off_temp, fallback_current, 0.0)
    if best_delta <= 0 or best.target is None:  # target is never None here (skipped above)
        return Winner(None, "Off", off_temp, best.current, best_delta)
    return Winner(best.room_id, best.name, best.target, best.current, best_delta)


def _keep_previous(
    rooms: list[RoomDemand], previous: str | None, best: RoomDemand, best_delta: float
) -> tuple[RoomDemand, float]:
    """The previous winner instead of the best room, when the two are nearly as cold."""
    for room in rooms:
        if room.room_id != previous or not room.heating or not room.drives:
            continue
        if room.target is None or room.current is None:
            continue
        delta = round(room.target - room.current, 1)
        if delta > 0 and round(best_delta - delta, 1) < WINNER_MARGIN:
            return room, delta
    return best, best_delta


def switch_should_run(rooms: list[RoomDemand], currently_on: bool, hysteresis: float) -> bool:
    """On/off heat source: start at hysteresis below target, stop at target."""
    # Rounded like select_winner and the room role, so a room 0.01 below
    # target doesn't keep a relay boiler running that nobody calls for
    deltas = [
        round(r.target - r.current, 1)
        for r in rooms
        if r.heating and r.drives and r.target is not None and r.current is not None
    ]
    if not deltas:
        return False
    worst = max(deltas)
    if currently_on:
        return worst > 0
    return worst >= hysteresis


def pump_should_run(room: RoomDemand, currently_on: bool, hysteresis: float) -> bool:
    """A room's pump (#324): like an on/off heat source, for this room alone, heating along included."""
    return switch_should_run([replace(room, drives=True)], currently_on, hysteresis)


def round_to_step(value: float, step: float | None) -> float:
    """Round to a device step (0.5 for most TRVs), falling back to 0.1."""
    if not step or step <= 0:
        step = 0.1
    return round(round(value / step) * step, 2)


def clamp(value: float, low: float | None, high: float | None) -> float:
    """Clamp to device limits when they are known."""
    if low is not None:
        value = max(value, low)
    if high is not None:
        value = min(value, high)
    return value


def trv_target(
    room_target: float,
    is_winner: bool,
    buffer: float,
    step: float | None,
    low: float | None,
    high: float | None,
) -> float:
    """Target to send to a TRV: buffer only for the winning room."""
    value = room_target + (buffer if is_winner else 0.0)
    return clamp(round_to_step(value, step), low, high)


def remote_option(options: list[str] | None) -> str | None:
    """The option of a TRV sensor select that makes it use the external temperature.

    Sonoff TRVZB (Zigbee2MQTT): local_temperature / remote_temperature /
    remote_source_offline. The last one is a fallback state, not a choice, so
    options that mention offline or lost are skipped. None when no single option
    fits: the select is then left alone.
    """
    candidates = [
        opt
        for opt in options or []
        if any(word in opt.lower() for word in ("remote", "external"))
        and not any(word in opt.lower() for word in ("offline", "lost", "fallback"))
    ]
    return candidates[0] if len(candidates) == 1 else None


def local_option(options: list[str] | None) -> str | None:
    """The option of a TRV sensor select that makes it use its own sensor (#529); None when not clear."""
    candidates = [
        opt
        for opt in options or []
        if any(word in opt.lower() for word in ("local", "internal"))
        and not any(word in opt.lower() for word in ("remote", "external", "offline", "lost", "fallback"))
    ]
    return candidates[0] if len(candidates) == 1 else None


@dataclass(frozen=True)
class ExcessRoom:
    """What the excess-heat rule (#344) needs to know about one room."""

    room_id: str
    heating: bool
    drives: bool
    target: float | None  # the room's own target now
    comfort: float  # its warm temperature: where an opted-in room stops taking excess heat
    current: float | None
    emitter_kw: float | None  # what its radiators give; None: unknown
    takes: bool  # opted in to take excess heat


@dataclass(frozen=True)
class ExcessPlan:
    """Which opted-in rooms open along with a small winner, or that the small room waits instead."""

    takers: tuple[str, ...] = ()
    waiting: bool = False  # no opt-in room can help: the small room holds back instead of firing the boiler


def excess_plan(winner_id: str | None, rooms: list[ExcessRoom], min_power: float | None) -> ExcessPlan:
    """Decide what happens when the room that drives the boiler can't take the boiler's minimum output.

    The rooms that already ask for heat and have open valves add up. When every one of them
    has a known output and the sum stays below the learned boiler minimum, opted-in rooms
    below their comfort temperature open too, the coldest first, until the sum reaches it.
    When that is not enough (or no room opted in) the small room waits. Anything unknown
    (no learned minimum yet, a room without an output) leaves the heating alone.
    """
    if winner_id is None or min_power is None or min_power <= 0:
        return ExcessPlan()
    asking = [
        r
        for r in rooms
        if r.heating and r.target is not None and r.current is not None and round(r.target - r.current, 1) > 0
    ]
    if any(r.emitter_kw is None for r in asking):
        return ExcessPlan()
    total = sum(r.emitter_kw or 0.0 for r in asking)
    if total >= min_power:
        return ExcessPlan()
    asking_ids = {r.room_id for r in asking}
    candidates = sorted(
        (
            r
            for r in rooms
            if r.takes and r.heating and r.room_id not in asking_ids and r.current is not None and r.current < r.comfort
        ),
        key=lambda r: (r.current or 0.0) - r.comfort,
    )
    takers: list[str] = []
    for room in candidates:
        takers.append(room.room_id)
        if room.emitter_kw is None:  # opted in without an output: it is taken to be enough
            return ExcessPlan(tuple(takers))
        total += room.emitter_kw
        if total >= min_power:
            return ExcessPlan(tuple(takers))
    return ExcessPlan((), waiting=True)
