"""Shadow mode (#282): run next to the current heating, write nothing, and compare.

The controller runs its full logic as in Control. Every write it would make
goes to ``record`` instead of to the device, and a sample a minute feeds the
shadow report (shadow_core): what the current heating did against what the
integration would have done.
"""

from __future__ import annotations

from collections import deque
from datetime import timedelta
from typing import TYPE_CHECKING, Any, Final

from homeassistant.components.climate import ATTR_HVAC_ACTION, HVACAction
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import shadow_core
from .const import (
    CONF_HEAT_SOURCE_ENTITY,
    CONF_HEAT_SOURCE_TYPE,
    CONF_HYSTERESIS,
    CONF_LEARN_CH_ACTIVE,
    CONF_LEARN_FLAME,
    CONF_TRVS,
    DEFAULT_HYSTERESIS,
    DOMAIN,
    HEAT_SOURCE_SWITCH,
)
from .features import FEATURE_PRESENCE
from .valves import trv_closed

if TYPE_CHECKING:
    from .controller import HeatingController, Room

_STORE_VERSION: Final = 1
WOULD_KEEP: Final = 50  # writes it would have made, newest last
SAVE_DELAY_S: Final = 300

SOURCE_FLAME: Final = "flame"
SOURCE_CH_ACTIVE: Final = "ch_active"
SOURCE_HEAT_SOURCE: Final = "heat_source"

_BAD: Final = (STATE_UNAVAILABLE, STATE_UNKNOWN)


def store_key(entry_id: str) -> str:
    return f"{DOMAIN}.{entry_id}.shadow"


async def async_remove_shadow(hass: HomeAssistant, entry_id: str) -> None:
    """The shadow report goes with its system."""
    await Store[dict[str, Any]](hass, _STORE_VERSION, store_key(entry_id)).async_remove()


def _on(state: Any) -> bool | None:
    if state is None or state.state in _BAD:
        return None
    return state.state == STATE_ON


class Shadow:
    """What it would have written, and the shadow report."""

    def __init__(self, ctl: HeatingController) -> None:
        self.ctl = ctl
        self._store: Store[dict[str, Any]] = Store(ctl.hass, _STORE_VERSION, store_key(ctl.entry.entry_id))
        self.state: dict[str, Any] = shadow_core.new_state(dt_util.now().date())
        self.would: deque[dict[str, Any]] = deque(maxlen=WOULD_KEEP)
        self._last: dict[str, Any] = {}  # write key -> value last recorded
        self.trv_wanted: dict[str, float] = {}  # TRV -> target it would have set
        self._unsub: CALLBACK_TYPE | None = None

    # ------------------------------------------------------------ writes
    def record(self, domain: str, service: str, data: dict[str, Any], key: str | None = None) -> None:
        """A write that Control would send: kept for the report, sent nowhere. Repeats are kept once."""
        entity_id = data[ATTR_ENTITY_ID]
        value = data.get(ATTR_TEMPERATURE, data.get("value", data.get("option", data.get("hvac_mode", service))))
        slot = key or f"{entity_id}#{service}"
        if self._last.get(slot, ...) == value:
            return
        self._last[slot] = value
        self.would.append(
            {
                "at": dt_util.now().isoformat(timespec="seconds"),
                "entity_id": entity_id,
                "service": f"{domain}.{service}",
                "value": value,
            }
        )

    # ----------------------------------------------------- actual heating
    def actual(self) -> tuple[bool | None, str | None]:
        """Whether the current heating is on, and what says so: flame, CH active or the thermostat."""
        hass = self.ctl.hass
        settings = self.ctl.settings
        flame = settings.get(CONF_LEARN_FLAME)
        if not flame and self.ctl.diyless is not None:
            flame = self.ctl.diyless.entity_for(CONF_LEARN_FLAME)
        for source, entity_id in ((SOURCE_FLAME, flame), (SOURCE_CH_ACTIVE, settings.get(CONF_LEARN_CH_ACTIVE))):
            if entity_id and (value := _on(hass.states.get(entity_id))) is not None:
                return value, source
        entity_id = settings.get(CONF_HEAT_SOURCE_ENTITY)
        state = hass.states.get(entity_id) if entity_id else None
        if state is None or state.state in _BAD:
            return None, None
        if settings.get(CONF_HEAT_SOURCE_TYPE) == HEAT_SOURCE_SWITCH:
            return state.state == STATE_ON, SOURCE_HEAT_SOURCE
        action = state.attributes.get(ATTR_HVAC_ACTION)
        if action is None:
            return None, None
        return action == HVACAction.HEATING, SOURCE_HEAT_SOURCE

    def _trv_state(self, room: Room) -> tuple[bool | None, bool]:
        """(any TRV open, a TRV target differs from what would have been set)."""
        trvs = room.config.get(CONF_TRVS) or []
        opened: bool | None = None
        differs = False
        for trv in trvs:
            state = self.ctl.hass.states.get(trv)
            if state is None or state.state in (*_BAD, "off"):
                continue
            attrs = dict(state.attributes)
            if not trv_closed(attrs):
                opened = True
            elif opened is None:
                opened = False
            reported = attrs.get(ATTR_TEMPERATURE)
            wanted = self.trv_wanted.get(trv)
            if isinstance(reported, int | float) and wanted is not None:
                differs = differs or abs(float(reported) - wanted) >= shadow_core.TRV_DIFF
        return opened, differs

    def sample(self) -> shadow_core.Sample:
        ctl = self.ctl
        actual, _source = self.actual()
        rooms = []
        for room in ctl.rooms.values():
            opened, differs = self._trv_state(room)
            rooms.append(
                shadow_core.RoomSample(
                    room.room_id,
                    room.name,
                    ctl.is_heating(room),
                    room.current,
                    ctl.effective_target(room),
                    opened,
                    differs,
                )
            )
        open_path, _closed = ctl._valve_paths()
        return shadow_core.Sample(
            at=dt_util.now(),
            actual=actual,
            shadow=ctl.winner.room_id is not None,
            present=ctl.present if ctl.feature(FEATURE_PRESENCE) else None,
            valves_closed=not open_path,
            rooms=rooms,
        )

    # ------------------------------------------------------------ report
    async def async_start(self) -> None:
        data = await self._store.async_load()
        if data and data.get("started"):
            self.state = data
        self._unsub = async_track_time_interval(self.ctl.hass, self._tick, timedelta(minutes=1))

    async def async_stop(self) -> None:
        if self._unsub is not None:
            self._unsub()
            self._unsub = None
        await self._store.async_save(self.state)

    @callback
    def _tick(self, _now: Any = None) -> None:
        hysteresis = float(self.ctl.settings.get(CONF_HYSTERESIS, DEFAULT_HYSTERESIS))
        shadow_core.add_sample(self.state, self.sample(), hysteresis)
        shadow_core.prune(self.state, dt_util.now().date())
        self._store.async_delay_save(lambda: self.state, SAVE_DELAY_S)
        self.ctl._notify()

    def attributes(self) -> dict[str, Any]:
        today = dt_util.now().date()
        days = sorted(self.state["days"].values(), key=lambda d: d["date"])[-7:]
        _actual, source = self.actual()
        return {
            "started": self.state["started"],
            "heating_from": source,
            "week": shadow_core.summary(self.state, today),
            "days": [{**d, "compared": shadow_core.compared(d)} for d in days],
            "flags": list(self.state["flags"][-20:]),
            "would": list(self.would),
        }

    def trial_day(self) -> int:
        return shadow_core.trial_day(self.state, dt_util.now().date())
