"""The fake house itself: rooms, TRVs, a PID thermostat and a modulating boiler.

No Home Assistant imports, so the model can be run and tried on its own
(`python3 model.py` prints a Living Room warm-up).

Time is sim time: `step()` takes sim hours. The PID works in sim seconds,
so the same Kp and Ki behave as they would in a real house at any speed.

Boiler, in short:
- The PID output (0 to 1) times the flow limit is the flow temperature the
  thermostat asks for (like `thermostat.yaml`); 0 means off.
- The burner modulates between a minimum and a maximum output. When the
  rooms take less heat than the minimum, the water overheats, the burner
  stops at the request plus `off_above`, and it can only start again after
  the anti-cycle time and once the water has dropped `restart_below` under
  the request. That is the short cycling of a too big boiler.
- Hot water (a shower) takes the burner: central heating pauses meanwhile.

Rooms, in short:
- By default a room is one node: the water heats the room air directly while
  the pump runs and a valve is open, and the room loses heat to outdoors.
- Optionally (`calibrated_living_room()` sets all of these) a room has
  radiators that hold heat (`radiator_kwh_per_kw`; for low-water convectors
  read: the heater plus the warm air around it) and walls and furniture
  that hold far more than the air (`wall_ratio`). Water only enters the
  radiators while the pump runs and a valve is open, but they give their heat
  to the air whatever the valve does, and the air exchanges heat with the
  walls (`air_wall_rate`), which lose it to outdoors (`loss_rate`). So the air
  coasts past its target after the flame stops, then sinks back to the walls:
  the overshoot and dip of a real room. Booster fans (`fan_off_share`) raise
  the heaters' output while they are warm, like the DBE fan controller.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

# Radiator output and room heat_rate are given at a flow 20 degC above the room
DESIGN_DELTA = 20.0
WATER_MAX = 90.0
STEP_HOURS = 30 / 3600  # longest model step: 30 sim seconds


@dataclass
class SimTrv:
    room: SimRoom
    index: int
    hvac_on: bool = True
    target: float = 15.0
    external: float | None = None
    external_at: float = -1e9  # real time.monotonic() of the last external input

    @property
    def key(self) -> str:
        return f"{self.room.key}_trv_{self.index}"

    def measured(self, now: float) -> float:
        """What the TRV thinks the room is: external input if recent, else its own warm sensor."""
        if self.external is not None and now - self.external_at < 2 * 3600:
            return self.external
        return self.room.temperature + 1.5  # sits on the radiator, reads warm

    def valve_open(self, now: float) -> bool:
        return self.hvac_on and self.target > self.measured(now)


@dataclass
class SimRoom:
    name: str
    key: str
    temperature: float  # the room air, what the room sensor reads
    heat_rate: float  # air degC per sim hour, radiators (or water) 20 degC above the air, valves open
    loss_rate: float  # share of the indoor/outdoor gap lost per sim hour (the walls' gap with walls on)
    radiator_kw: float  # heat the radiators give the room, same conditions
    window: str | None = None
    trvs: list[SimTrv] = field(default_factory=list)
    # Stored heat in the radiators, kWh per degC per kW of radiator_kw; 0 = none (water heats the air directly)
    radiator_kwh_per_kw: float = 0.0
    fill_rate: float = 3.0  # how much faster the pumped water warms a radiator than the radiator warms the air
    # Heat held by walls and furniture as a multiple of the air's; 0 = the room is one node
    wall_ratio: float = 0.0
    air_wall_rate: float = 0.0  # share of the air/wall gap the air closes per sim hour
    # Booster fans (like the DBE controller): they start when the radiator reaches fan_on_above and
    # run until it drops below fan_off_below, so the heat left after the boiler stops is blown out.
    # Without the fans the radiator gives fan_off_share of its output; 1.0 = no fans.
    fan_off_share: float = 1.0
    fan_on_above: float = 25.0
    fan_off_below: float = 24.0
    fans_on: bool = False
    radiator: float | None = None  # radiator temperature; None starts at the room temperature
    wall: float | None = None  # wall temperature; None starts at the room temperature

    def opening(self, now: float) -> float:
        """Share of this room's radiators that is open (rooms without TRVs heat freely)."""
        if not self.trvs:
            return 1.0
        return sum(1 for t in self.trvs if t.valve_open(now)) / len(self.trvs)

    def fill_kw(self, water: float, now: float) -> float:
        """Heat the pumped water hands to this room (to the radiators, or to the air without stored heat)."""
        if self.radiator_kwh_per_kw <= 0:
            return self.radiator_kw * self.opening(now) * max(0.0, water - self.temperature) / DESIGN_DELTA
        if self.radiator is None:
            self.radiator = self.temperature
        return self.fill_rate * self.radiator_kw * self.opening(now) * max(0.0, water - self.radiator) / DESIGN_DELTA

    def step(self, hours: float, fill_kw: float, outdoor: float, extra_loss: float) -> None:
        """Advance radiators, air and walls by `hours`, given the heat the water brings in."""
        if self.radiator_kw <= 0:
            to_air = 0.0
        elif self.radiator_kwh_per_kw <= 0:
            to_air = self.heat_rate * fill_kw / self.radiator_kw  # degC per hour into the air
        else:
            if self.radiator is None:
                self.radiator = self.temperature
            if self.fan_off_share < 1.0:
                if not self.fans_on and self.radiator >= self.fan_on_above:
                    self.fans_on = True
                elif self.fans_on and self.radiator < self.fan_off_below:
                    self.fans_on = False
            share = 1.0 if self.fans_on else self.fan_off_share
            give = share * max(0.0, self.radiator - self.temperature) / DESIGN_DELTA  # share of rated output
            capacity = self.radiator_kw * self.radiator_kwh_per_kw
            self.radiator += (fill_kw - self.radiator_kw * give) / capacity * hours
            to_air = self.heat_rate * give
        air = self.temperature
        if self.wall_ratio <= 0:
            self.temperature += (to_air - (self.loss_rate + extra_loss) * (air - outdoor)) * hours
            return
        if self.wall is None:
            self.wall = air
        exchange = self.air_wall_rate * (self.wall - air)  # degC per hour into the air
        self.temperature += (to_air + exchange - extra_loss * (air - outdoor)) * hours
        self.wall += (-exchange / self.wall_ratio - self.loss_rate * (self.wall - outdoor)) * hours


def calibrated_living_room(temperature: float = 17.8) -> SimRoom:
    """Bb's Living Room, fitted on 2026-12-01 (tests/test_sim_model.py checks it).

    Three Jaga Low-H2O heaters (wall, vertical and a floor convector) on a
    40 degC flow limit, each with booster fans run by the DBE controller
    (BarBaar44/ESPHome DBE/DBEmainV3.yml): fans start when the supply pipe
    reaches 25 degC and run until it drops below 24 degC, so the heat left in
    the heaters after the boiler stops is blown into the room. That run-on is
    what makes the room coast past its target. Fitted on 7 days of recorder
    history (27 top-ups) and the learning files, with a room sensor that
    reports on a 0.1 degC change.

    Real against this model: top-up coast 0.32 / 0.32 degC, peak 3 to 6 / 7 min
    after the stop, burn 16 / 18 min, quiet 40 / 28 min, heaters back at
    about 24 / 25 degC 40 min after a stop, night 18.3 to 14.86 / 14.87 degC
    in 10.9 h at 4.6 degC outside, 3.2 degC warm-up reached at 37 min / 18.03
    at 37 min, warm-up overshoot 0.11 / 0.26 degC.
    """
    return SimRoom(
        "Living Room",
        "living_room",
        temperature,
        heat_rate=15.2,
        loss_rate=0.034,
        radiator_kw=4.5,
        radiator_kwh_per_kw=0.024,
        fill_rate=4.0,
        wall_ratio=5.8,
        air_wall_rate=3.7,
        fan_off_share=0.3,
    )


@dataclass
class Pid:
    """ESPHome climate.pid, heat only, with `min_integral: 0` like thermostat.yaml."""

    kp: float = 1.75
    ki: float = 0.0075
    kd: float = 0.0
    min_integral: float = 0.0
    max_integral: float = 1.0
    proportional: float = 0.0
    integral: float = 0.0
    derivative: float = 0.0
    output: float = 0.0
    _last_error: float | None = None

    def update(self, target: float | None, value: float | None, dt_s: float) -> float:
        """One update over dt_s sim seconds; no reading (NaN) means output 0, like the fail safe."""
        if target is None or value is None or math.isnan(value) or dt_s <= 0:
            self._last_error = None
            self.proportional = self.derivative = self.output = 0.0
            return 0.0
        error = target - value
        self.proportional = self.kp * error
        self.integral = min(max(self.integral + self.ki * error * dt_s, self.min_integral), self.max_integral)
        if self._last_error is None:
            self.derivative = 0.0
        else:
            self.derivative = self.kd * (error - self._last_error) / dt_s
        self._last_error = error
        self.output = min(max(self.proportional + self.integral + self.derivative, 0.0), 1.0)
        return self.output


@dataclass
class Boiler:
    min_kw: float = 6.1
    max_kw: float = 24.0
    anti_cycle_min: float = 5.0
    off_above: float = 5.0
    restart_below: float = 3.0
    water_kwh_per_degree: float = 0.08  # system water and boiler metal
    flow_lph: float = 600.0  # pump flow, sets the flow/return difference
    hot_water_flow: float = 60.0  # primary water temperature while making hot water
    water: float = 20.0
    ret: float = 20.0
    burner_on: bool = False
    burner_kw: float = 0.0
    on_dhw: bool = False
    ch_demand: bool = False
    load_kw: float = 0.0
    starts: int = 0
    ch_kwh: float = 0.0  # burner energy for heating, sim time
    clock_h: float = 0.0
    _off_at_h: float = -1.0

    @property
    def modulation(self) -> float:
        """Burner output as % of the maximum, like OpenTherm relative modulation."""
        return round(100 * self.burner_kw / self.max_kw, 1) if self.burner_on else 0.0

    def step(
        self, hours: float, request: float, hot_water: bool, rooms: list[SimRoom], now: float, ambient: float
    ) -> None:
        """Advance the water temperature, burner and rooms by `hours` sim hours."""
        c = self.water_kwh_per_degree
        self.clock_h += hours
        self.on_dhw = hot_water
        self.ch_demand = request > 0 and not hot_water
        if hot_water:
            if not self.burner_on:
                self.starts += 1
            self.burner_on, self.burner_kw, self.load_kw = True, self.max_kw, 0.0
            self.water += (self.hot_water_flow - self.water) * min(1.0, hours * 6)
            self.ret = self.water
            return
        self.load_kw = sum(r.fill_kw(self.water, now) for r in rooms) if self.ch_demand else 0.0
        if self.burner_on and (not self.ch_demand or self.water >= request + self.off_above):
            self.burner_on, self.burner_kw, self._off_at_h = False, 0.0, self.clock_h
        elif (
            not self.burner_on
            and self.ch_demand
            and self.water <= request - self.restart_below
            and (self.clock_h - self._off_at_h) * 60 >= self.anti_cycle_min
        ):
            self.burner_on = True
            self.starts += 1
        if self.burner_on:
            # Aim at the request within a few minutes, inside the modulation range
            wanted = self.load_kw + c * (request - self.water) / 0.05
            self.burner_kw = min(max(wanted, self.min_kw), self.max_kw)
        if self.ch_demand:
            self.ch_kwh += self.burner_kw * hours
            self.water += (self.burner_kw - self.load_kw) / c * hours
        else:
            # Pump off: the water cools slowly where it stands
            self.water -= (self.water - ambient) * 0.5 * hours
        self.water = min(max(self.water, ambient), WATER_MAX)
        self.ret = self.water - self.load_kw * 860 / self.flow_lph if self.ch_demand else self.water
        self.ret = max(self.ret, ambient)


class House:
    """Rooms, boiler and PID, advanced together."""

    def __init__(self, rooms: list[SimRoom], outdoor: float, window_loss_rate: float = 0.6) -> None:
        self.rooms = rooms
        self.outdoor = outdoor
        self.window_loss_rate = window_loss_rate
        self.boiler = Boiler()
        self.pid = Pid()

    def step(
        self,
        hours: float,
        request: float,
        hot_water: bool,
        now: float,
        windows: dict[str, bool] | None = None,
    ) -> None:
        """Advance `hours` sim hours in model steps of at most 30 sim seconds."""
        windows = windows or {}
        ambient = min((r.temperature for r in self.rooms), default=18.0)
        while hours > 1e-9:
            dt = min(hours, STEP_HOURS)
            hours -= dt
            b = self.boiler
            water = b.water
            b.step(dt, request, hot_water, self.rooms, now, ambient)
            for room in self.rooms:
                fill = room.fill_kw(water, now) if b.ch_demand else 0.0
                extra = self.window_loss_rate if windows.get(room.key) else 0.0
                room.step(dt, fill, self.outdoor, extra)
        for room in self.rooms:
            room.temperature = round(room.temperature, 3)


def _demo() -> None:
    """Living Room warm-up with the thermostat.yaml defaults, printed every 10 sim minutes."""
    room = SimRoom("Living Room", "living_room", 17.5, 1.5, 0.06, 3.0)
    room.trvs = [SimTrv(room, i + 1, target=20.0) for i in range(3)]
    house = House([room], outdoor=5.0)
    house.boiler.water = 25.0
    target, limit, minute = 19.0, 40.0, 0
    print("min  room  water  ret  request  burner kW  starts")
    while minute <= 300:
        for trv in room.trvs:  # the integration pushes the room temperature to the TRVs
            trv.external, trv.external_at = room.temperature, 0.0
        output = house.pid.update(target, round(room.temperature, 1), 60)
        request = output * limit
        house.step(1 / 60, request, False, 0.0)
        if minute % 10 == 0:
            b = house.boiler
            print(
                f"{minute:3d}  {room.temperature:5.2f}  {b.water:5.1f}  {b.ret:4.1f}  {request:6.1f}  {b.burner_kw:6.1f}  {b.starts:4d}"
            )
        minute += 1


if __name__ == "__main__":
    _demo()
