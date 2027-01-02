"""The room temperature on TRVs that take an external one, and the select or switch that makes them use it."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE

from ..const import CONF_EXT_SELECT, CONF_EXT_TEMP
from ..external_temp import ExternalTemperatureWriter
from ..logic import local_option, remote_option
from ..util import number_value, to_float

if TYPE_CHECKING:
    from ..controller import HeatingController
    from .room import Room

_LOGGER = logging.getLogger(__name__)


class ExternalSensors:
    """Feeds the TRVs' external temperature inputs and keeps their sensor selects and switches right."""

    def __init__(self, ctl: HeatingController) -> None:
        self.ctl = ctl
        self.hass = ctl.hass
        self.writer = ExternalTemperatureWriter(ctl, self._value, ctl.clock)
        self._warned_selects: set[str] = set()

    def push(self, room: Room, *, force: bool) -> None:
        """Send the room temperature to every TRV external temperature input."""
        for entity_id in room.config.get(CONF_EXT_TEMP) or []:
            self.writer.push(room, entity_id, force=force)

    def _value(self, room: Room, entity_id: str) -> tuple[float, bool] | None:
        """What an input should get, and whether it holds that already."""
        state = self.hass.states.get(entity_id)
        # "unknown" is a fresh input without a value yet: it needs its first write
        if room.measured is None or state is None or state.state == STATE_UNAVAILABLE:
            return None
        value = number_value(state, room.measured)
        return value, to_float(state.state) == value

    def ignored(self, room: Room) -> list[tuple[str, str]]:
        """TRV sensor selects and switches not on what they should be on.

        The remote option while the room sensor works, the TRV's own sensor once it failed.

        Returns (entity, wanted state) pairs. A switch (ZHA) is on for the external
        sensor. One that is unavailable, or a select whose options don't show which
        one is remote, is never reported.
        """
        if room.measured is None and not room.lost:
            return []
        pick = local_option if room.lost else remote_option
        ignored: list[tuple[str, str]] = []
        for entity_id in room.config.get(CONF_EXT_SELECT) or []:
            state = self.hass.states.get(entity_id)
            if state is None or state.state == STATE_UNAVAILABLE:
                continue
            remote: str | None
            if entity_id.startswith("switch."):
                remote = "off" if room.lost else "on"
            else:
                remote = pick(state.attributes.get("options"))
            if remote is None:
                if entity_id not in self._warned_selects:
                    self._warned_selects.add(entity_id)
                    _LOGGER.warning(
                        "%s: none of its options %s is clearly the %s sensor; left alone",
                        entity_id,
                        state.attributes.get("options"),
                        "own" if room.lost else "external",
                    )
                continue
            if state.state != remote:
                ignored.append((entity_id, remote))
        return ignored

    def enforce(self, room: Room) -> None:
        """Put each configured TRV sensor select or switch on the external sensor.

        Once the room sensor failed, on its own sensor instead: survival mode reads that.
        """
        for entity_id, remote in self.ignored(room):
            key = f"{entity_id}#select"
            if entity_id.startswith("switch."):
                domain, service, data = "switch", f"turn_{remote}", {ATTR_ENTITY_ID: entity_id}
                sent = service
            else:
                domain, service, data = "select", "select_option", {ATTR_ENTITY_ID: entity_id, "option": remote}
                sent = remote
            if self.ctl._in_flight(key, sent):
                continue
            state = self.hass.states.get(entity_id)
            _LOGGER.info(
                "%s: %s is on %s, selecting %s",
                room.name,
                entity_id,
                state.state if state else None,
                remote,
            )
            self.hass.async_create_task(self.ctl._call(domain, service, data, key=key))
