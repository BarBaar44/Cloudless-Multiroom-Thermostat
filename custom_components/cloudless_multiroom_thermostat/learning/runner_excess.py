"""Learning runner: which rooms short cycle the boiler, from its burns (#509)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import Event, callback
from homeassistant.helpers.event import EventStateChangedData, async_track_state_change_event
from homeassistant.util import dt as dt_util

from ..const import (
    CONF_HEAT_SOURCE_TYPE,
    CONF_LEARN_DHW,
    CONF_LEARN_FLAME,
    CONF_LEARN_FLOW_REQUEST,
    CONF_LEARN_WATER,
    DOMAIN,
    HEAT_SOURCE_SWITCH,
)
from . import excess_core, store

if TYPE_CHECKING:
    from .runner import LearningRunner


class ExcessMixin:
    """The burn record and what it says about the rooms (mixin of LearningRunner)."""

    burns: list[excess_core.Burn]
    _burn_watch: excess_core.BurnWatch

    @property
    def _on_off(self: LearningRunner) -> bool:
        return bool(self._s.get(CONF_HEAT_SOURCE_TYPE) == HEAT_SOURCE_SWITCH)

    def excess_missing(self: LearningRunner) -> list[str]:
        """The learning settings without which burns can't be judged; empty when it can learn."""
        needed = [CONF_LEARN_FLAME]
        if not self._on_off:  # an on/off source has no requested temperature to compare with
            needed.append(CONF_LEARN_WATER)
            if not self._flow:
                needed.append(CONF_LEARN_FLOW_REQUEST)
        return [key for key in needed if not self._entity(key)]

    def _asked_flow(self: LearningRunner) -> float | None:
        """The requested flow temperature while heat is asked for."""
        if self._on_off:
            return None
        value = self.ctl.flow.request if self._flow else self._float(CONF_LEARN_FLOW_REQUEST)
        return value if value is not None and value > 0 else None

    async def _async_start_excess(self: LearningRunner) -> None:
        stored: list[excess_core.Burn] = await self._io(store.read_episodes, self.f_excess)
        self.burns = excess_core.recent(stored, dt_util.now())
        if len(self.burns) != len(stored):
            await self._io(store.rewrite_episodes, self.f_excess, self.burns)
        self.ctl.request_recompute()  # the sensor and the rooms follow what was learned before
        keys = (CONF_LEARN_FLAME, CONF_LEARN_DHW, CONF_LEARN_WATER, CONF_LEARN_FLOW_REQUEST)
        if self.ctl.shadow is None and (entities := [e for e in map(self._entity, keys) if e]):
            self._unsubs.append(async_track_state_change_event(self.hass, entities, self._on_burner_change))

    @callback
    def _on_burner_change(self: LearningRunner, _event: Event[EventStateChangedData]) -> None:
        self.watch_burn()

    @callback
    def watch_burn(self: LearningRunner) -> None:
        """Take a reading of the boiler and the open rooms; keep the burn that just ended."""
        if self.ctl.shadow is not None or self.excess_missing():
            return  # in shadow mode another thermostat decides which rooms are open
        entity_id = self._entity(CONF_LEARN_FLAME)
        flame = self.hass.states.get(entity_id) if entity_id else None
        request = self._asked_flow()
        burn = self._burn_watch.update(
            excess_core.Reading(
                now=dt_util.now(),
                flame=flame.state == STATE_ON if flame is not None and flame.state in (STATE_ON, STATE_OFF) else None,
                dhw=self._is_on(CONF_LEARN_DHW),
                water=self._float(CONF_LEARN_WATER),
                request=request,
                rooms=self.ctl.open_rooms(),
                asked=self.ctl.winner.room_id is not None and (self._on_off or request is not None),
                on_off=self._on_off,
            )
        )
        if burn is None:
            return
        if burn["short"] and self.ctl.excess_stuck:
            burn["stuck"] = True  # known to be too small, and no other room could take the heat
        self.burns = [*excess_core.recent(self.burns, dt_util.now()), burn]
        self.hass.async_create_task(self._io(store.append_episode, self.f_excess, burn), f"{DOMAIN} burn record")
        self.ctl.request_recompute()

    def excess_takers(
        self: LearningRunner, asking: frozenset[str], candidates: list[str], kept: tuple[str, ...]
    ) -> tuple[str, ...] | None:
        """The rooms to open along with the asking ones; None when none can help."""
        if self.excess_missing():
            return ()
        request = self._asked_flow()
        if request is None and not self._on_off:
            return kept  # no request yet: too early to tell
        return excess_core.takers(self.burns, asking, candidates, kept, request)

    def excess_stuck_rooms(self: LearningRunner) -> list[str]:
        """The names of the rooms that keep short cycling the boiler while no other room can help."""
        rooms = self.ctl.rooms
        return [rooms[r].name for r in excess_core.stuck(self.burns, dt_util.now()) if r in rooms]

    def excess_attributes(self: LearningRunner) -> dict[str, Any]:
        """What was learned, for the sensor."""
        names = {room_id: room.name for room_id, room in self.ctl.rooms.items()}
        combinations = [
            [names[r] for r in rooms]
            for rooms in excess_core.learned(self.burns)
            if all(r in names for r in rooms)  # a removed room says nothing any more
        ]
        return {
            "missing": self.excess_missing(),
            "burns": len(self.burns),
            "short_burns": sum(1 for b in self.burns if b["short"]),
            "too_small_alone": combinations,
        }
