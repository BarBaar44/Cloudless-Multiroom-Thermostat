"""The switches this system turns on and off: CH switch, relay and room pumps."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.const import ATTR_ENTITY_ID, SERVICE_TURN_OFF, SERVICE_TURN_ON, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.util.hass_dict import HassKey

from ..const import CONF_CH_SWITCH, CONF_HEAT_SOURCE_ENTITY, CONF_HEAT_SOURCE_TYPE, DOMAIN, HEAT_SOURCE_SWITCH
from ..util import BAD_STATES

if TYPE_CHECKING:
    from ..controller import HeatingController

_LOGGER = logging.getLogger(__name__)


# Switches a stopped system may have left on, per config entry (#552)
LEFT_SWITCHES: HassKey[dict[str, set[str]]] = HassKey(f"{DOMAIN}_left_switches")


async def async_switch_off(hass: HomeAssistant, entity_ids: set[str]) -> None:
    """Turn these switches off; one that fails is logged and doesn't keep the others on."""
    for entity_id in sorted(entity_ids):
        try:
            await hass.services.async_call("homeassistant", SERVICE_TURN_OFF, {ATTR_ENTITY_ID: entity_id})
        except Exception as err:
            _LOGGER.warning("Turning off %s failed: %s", entity_id, str(err) or type(err).__name__)


async def async_release_left_switches(hass: HomeAssistant, entry_id: str, keep: set[str] | None = None) -> None:
    """Turn off the switches the last run of this system left on, except the ones in keep."""
    left = hass.data.get(LEFT_SWITCHES, {}).pop(entry_id, set())
    await async_switch_off(hass, left - (keep or set()))


class Switches:
    """Turns switches on and off, and off again when the system stops."""

    def __init__(self, ctl: HeatingController) -> None:
        self.ctl = ctl
        self.hass = ctl.hass

    def held(self) -> set[str]:
        """The switches this system turns on and off: CH switch, relay and room pumps. None in shadow mode."""
        if self.ctl.shadow is not None:
            return set()
        held = {room.pump for room in self.ctl.rooms.values() if room.pump}
        if ch_switch := self.ctl.settings.get(CONF_CH_SWITCH):
            held.add(ch_switch)
        relay = self.ctl.settings.get(CONF_HEAT_SOURCE_TYPE) == HEAT_SOURCE_SWITCH
        if relay and (source := self.ctl.settings.get(CONF_HEAT_SOURCE_ENTITY)):
            held.add(source)
        return held

    async def release(self) -> None:
        """Turn the switches off when the system stops for good (#552).

        A reload (a settings change) or a removal can't be told apart here, and a reload must
        not stop the boiler: the switches are noted for async_release_left_switches, which
        the next start or the removal calls.
        """
        if self.ctl.entry.disabled_by is not None:
            await async_switch_off(self.hass, self.held())
        else:
            left = self.hass.data.setdefault(LEFT_SWITCHES, {})
            left.setdefault(self.ctl.entry.entry_id, set()).update(self.held())

    async def sync(self, entity_id: str, on: bool) -> None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state in BAD_STATES:
            return
        if (state.state == STATE_ON) == on or (on and self.ctl._stopping):
            return
        service = SERVICE_TURN_ON if on else SERVICE_TURN_OFF
        if self.ctl._in_flight(entity_id, service):
            return
        await self.ctl._call("homeassistant", service, {ATTR_ENTITY_ID: entity_id})
