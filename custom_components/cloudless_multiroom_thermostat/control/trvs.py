"""The TRVs: what each one gets, what it reports back, and a repair when it does not confirm."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from homeassistant.components.climate.const import (
    ATTR_HVAC_MODE,
    ATTR_HVAC_MODES,
    ATTR_MAX_TEMP,
    ATTR_MIN_TEMP,
    ATTR_TARGET_TEMP_STEP,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_TEMPERATURE,
    HVACMode,
)
from homeassistant.components.climate.const import DOMAIN as CLIMATE_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE, STATE_UNAVAILABLE
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from ..const import (
    CONF_MAX_TEMP,
    CONF_MIN_TEMP,
    CONF_STEP,
    CONF_TRV_BY_HAND,
    CONF_TRVS,
    DEFAULT_MAX_TEMP,
    DEFAULT_MIN_TEMP,
    DEFAULT_STEP,
    DEFAULT_TRV_BY_HAND,
    DOMAIN,
)
from ..logic import clamp, round_to_step, trv_target
from ..trv_check import CLAMPED, PERSON, TrvChecks
from ..util import BAD_STATES, guard, to_float
from ..valves import POSITION_ATTRS

if TYPE_CHECKING:
    from ..controller import HeatingController
    from .room import Room

_LOGGER = logging.getLogger(__name__)


# The fixed position of a bypass room's TRVZB
_OPENING = "valve_opening_degree"
_CLOSING = "valve_closing_degree"
_HELD = {_OPENING: 100.0, _CLOSING: 0.0}


def _held_value(number: str) -> float:
    return _HELD[_OPENING if number.endswith(_OPENING) else _CLOSING]


def trv_issue_id(entry_id: str) -> str:
    """Repairs issue: a TRV doesn't confirm what it was sent."""
    return f"trv_not_confirming_{entry_id}"


class TrvControl:
    """Writes the TRVs and sorts their reports."""

    def __init__(self, ctl: HeatingController) -> None:
        self.ctl = ctl
        self.hass = ctl.hass
        self.checks = TrvChecks()

    def report(self, room: Room, entity_id: str, attrs: Any) -> None:
        """Sort what a TRV reports: an answer to a send, a clamp, or a person's change."""
        for key in POSITION_ATTRS:
            if key in attrs:
                self.ctl.exercise.seen_open(entity_id, attrs.get(key), dt_util.utcnow())
                break
        if self.ctl.shadow is not None:
            return  # the current heating sets the TRVs: no checks, no changes by hand
        value = to_float(attrs.get(ATTR_TEMPERATURE))
        found = self.checks.report(entity_id, value, to_float(attrs.get(ATTR_TARGET_TEMP_STEP)), self.ctl.clock())
        if found == CLAMPED:
            _LOGGER.warning(
                "%s: %s holds %s instead of what was sent; its own limit, not resent", room.name, entity_id, value
            )
        elif (
            not room.bypass
            and not room.lost
            and found == PERSON
            and value is not None
            and self.ctl._started
            and room.config.get(CONF_TRV_BY_HAND, DEFAULT_TRV_BY_HAND)
        ):
            self.hass.async_create_task(self._async_by_hand(room, entity_id, value))

    async def _async_by_hand(self, room: Room, entity_id: str, value: float) -> None:
        """A target set on the TRV itself is a change by hand on its room, like one from the card."""
        if self.ctl.holds_buffer(room.room_id):
            value -= room.buffer  # these TRVs hold the target plus the buffer
        step = float(room.config.get(CONF_STEP, DEFAULT_STEP)) or DEFAULT_STEP
        low = float(room.config.get(CONF_MIN_TEMP, DEFAULT_MIN_TEMP))
        high = float(room.config.get(CONF_MAX_TEMP, DEFAULT_MAX_TEMP))
        target = clamp(round_to_step(value, step), low, high)
        _LOGGER.info("%s: %s set to %s on the TRV, a change by hand to %s", room.name, entity_id, value, target)
        try:
            await self.ctl.scheduler.async_request_target(room, target)
        except ServiceValidationError as err:
            _LOGGER.info(
                "%s: the change on %s can't be taken over (%s); the TRV gets the room's target back",
                room.name,
                entity_id,
                err,
            )
            self.ctl.request_recompute()

    async def sync_rooms(self, force: bool) -> None:
        """Bring every TRV in line with what its room needs now."""
        for room in self.ctl.rooms.values():
            with guard(f"The TRVs of {room.name}"):
                await self._sync_room(room, force)
        with guard("Releasing valves held open"):
            await self._release_held()

    async def _sync_room(self, room: Room, force: bool) -> None:
        target = self.ctl.effective_target(room)
        if room.room_id in self.ctl.excess.takers:
            target = max(target, room.warm_temp)  # the valves open for the boiler's excess heat
        buffered = self.ctl.holds_buffer(room.room_id)
        for trv in room.config.get(CONF_TRVS) or []:
            with guard(f"TRV {trv}"):
                if room.bypass:
                    await self.hold_bypass(trv, force)
                elif self.ctl.exercise.room_id == room.room_id:
                    await self.hold_open(trv, force)
                elif room.dead:
                    await self.shut(trv, force)
                else:
                    await self.sync(trv, target, buffered, room.buffer, force)

    async def sync(self, entity_id: str, target: float, is_winner: bool, buffer: float, force: bool) -> None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        attrs = state.attributes
        if self.ctl.shadow is not None:
            await self._shadow(entity_id, attrs, target, is_winner, buffer)
            return
        # The integration holds a room off with the off temperature, never with
        # hvac mode off: a TRV that is off (on the device, by another automation)
        # would ignore every setpoint, so it is put back to heat.
        if state.state == HVACMode.OFF and HVACMode.HEAT in (attrs.get(ATTR_HVAC_MODES) or []):
            mode_key = f"{entity_id}#hvac_mode"
            if force or not self.ctl._in_flight(mode_key, SERVICE_SET_HVAC_MODE):
                _LOGGER.info("%s is off, setting it back to heat", entity_id)
                await self.ctl._call(
                    CLIMATE_DOMAIN,
                    SERVICE_SET_HVAC_MODE,
                    {ATTR_ENTITY_ID: entity_id, ATTR_HVAC_MODE: HVACMode.HEAT},
                    key=mode_key,
                )
        desired = trv_target(
            target,
            is_winner,
            buffer,
            to_float(attrs.get(ATTR_TARGET_TEMP_STEP)),
            to_float(attrs.get(ATTR_MIN_TEMP)),
            to_float(attrs.get(ATTR_MAX_TEMP)),
        )
        reported = to_float(attrs.get(ATTR_TEMPERATURE))
        now = self.ctl.clock()
        action = self.checks.want(entity_id, desired, reported, to_float(attrs.get(ATTR_TARGET_TEMP_STEP)), now)
        if action == "failed":
            _LOGGER.warning("%s did not confirm %s, also not after sending it again", entity_id, desired)
        if action in (None, "failed") and not force:
            return
        # Recorded before the write: a TRV may answer before the call returns
        self.checks.sent(entity_id, desired, reported, now, resend=action == "resend")
        await self.ctl._call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: desired},
        )

    async def _shadow(self, entity_id: str, attrs: Any, target: float, is_winner: bool, buffer: float) -> None:
        """What the TRV would get, for the shadow report; the current heating keeps setting it."""
        assert self.ctl.shadow is not None
        desired = trv_target(
            target,
            is_winner,
            buffer,
            to_float(attrs.get(ATTR_TARGET_TEMP_STEP)),
            to_float(attrs.get(ATTR_MIN_TEMP)),
            to_float(attrs.get(ATTR_MAX_TEMP)),
        )
        self.ctl.shadow.trv_wanted[entity_id] = desired
        await self.ctl._call(
            CLIMATE_DOMAIN, SERVICE_SET_TEMPERATURE, {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: desired}
        )

    async def shut(self, entity_id: str, force: bool) -> None:
        """A room with no temperature at all: its TRV off, so it cannot reopen by itself (#529).

        The one exception to holding a room off with the off temperature, which is
        still what a TRV without an off mode gets.
        """
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        if HVACMode.OFF not in (state.attributes.get(ATTR_HVAC_MODES) or []):
            await self.sync(entity_id, self.ctl.off_temp, False, 0.0, force)
            return
        self.checks.forget(entity_id)  # nothing to confirm while it is off
        key = f"{entity_id}#off"
        if state.state == HVACMode.OFF or (not force and self.ctl._in_flight(key, SERVICE_SET_HVAC_MODE)):
            return
        _LOGGER.info("%s: no temperature at all, switched off", entity_id)
        await self.ctl._call(
            CLIMATE_DOMAIN,
            SERVICE_SET_HVAC_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_HVAC_MODE: HVACMode.OFF},
            key=key,
        )

    async def hold_open(self, entity_id: str, force: bool) -> None:
        """The TRV's highest target: fully open (a bypass room, or a valve exercise)."""
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        high = to_float(state.attributes.get(ATTR_MAX_TEMP))
        if high is not None:  # without the TRV's maximum there is nothing safe to send
            await self.sync(entity_id, high, False, 0.0, force)

    async def hold_bypass(self, entity_id: str, force: bool) -> None:
        """Hold a bypass room's TRV fully open: its highest target, and on a TRVZB the fixed position 100/0."""
        await self.hold_open(entity_id, force)
        for number in self._position_numbers(entity_id):
            value = _held_value(number)
            if self.ctl.shadow is None:
                self._remember(number, value)
            await self._sync_number(number, value)

    def _remember(self, number: str, held: float) -> None:
        """Keep what the number said before it is held, to put back after the bypass."""
        state = self.hass.states.get(number)
        current = to_float(state.state) if state is not None else None
        if current is None or number in self.ctl.room_states.held:
            return
        if current != held:
            self.ctl.room_states.hold(number, current)
        elif held == _HELD[_CLOSING]:
            self.ctl.room_states.hold(number, 100.0)  # held before this was kept: the TRVZB's default

    async def _release_held(self) -> None:
        """Put the position back on a TRV that is no longer a bypass room's (design rule 6).

        Kept until the number stops saying what it was held at, so a TRV that
        sleeps or is away gets it later, and a value the user set since stays.
        """
        if self.ctl.shadow is not None:
            return
        still = {
            number
            for room in self.ctl.rooms.values()
            if room.bypass
            for trv in room.config.get(CONF_TRVS) or []
            for number in self._position_numbers(trv)
        }
        for number, before in list(self.ctl.room_states.held.items()):
            state = self.hass.states.get(number)
            if number in still or state is None or state.state in BAD_STATES:
                continue
            if to_float(state.state) != _held_value(number):
                self.ctl.room_states.release(number)
            elif not self.ctl._in_flight(number, before):
                _LOGGER.info("%s set back to %s: no longer held open for a bypass room", number, before)
                await self.ctl._call("number", "set_value", {ATTR_ENTITY_ID: number, "value": before})

    def _position_numbers(self, trv: str) -> list[str]:
        """The TRV's valve opening and closing degree numbers (Sonoff TRVZB)."""
        registry = er.async_get(self.hass)
        entry = registry.async_get(trv)
        if entry is None or entry.device_id is None:
            return []
        return [
            ent.entity_id
            for ent in er.async_entries_for_device(registry, entry.device_id)
            if ent.domain == "number" and ent.entity_id.endswith((_OPENING, _CLOSING))
        ]

    async def _sync_number(self, entity_id: str, value: float) -> None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state in BAD_STATES or to_float(state.state) == value:
            return
        if self.ctl._in_flight(entity_id, value):
            return
        _LOGGER.info("%s set to %s: bypass room, valve held open", entity_id, value)
        await self.ctl._call("number", "set_value", {ATTR_ENTITY_ID: entity_id, "value": value})

    def update_repair(self) -> None:
        """A repair while a TRV doesn't confirm what it was sent, gone once it does."""
        trvs = [trv for room in self.ctl.rooms.values() for trv in room.config.get(CONF_TRVS) or []]
        failing = self.checks.failing(trvs) if self.ctl.shadow is None else []
        issue_id = trv_issue_id(self.ctl.entry.entry_id)
        if not failing:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="trv_not_confirming",
            translation_placeholders={"system": self.ctl.entry.title, "trvs": ", ".join(sorted(failing))},
        )
