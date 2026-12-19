"""Learning runner: the heating curve applied, the flow limit per outdoor band (#75)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from homeassistant.util import dt as dt_util

from ..const import CONF_LEARN_CURVE, CONF_LEARN_MAX_CH, CONF_LEARN_OUTDOOR, curve_key
from . import curve_apply, curve_core, store, tuner_core
from .runner_common import _LOGGER

if TYPE_CHECKING:
    from .runner import LearningRunner


class CurveMixin:
    """The flow limit follows the outdoor temperature (mixin of LearningRunner)."""

    def _curve_on(self: LearningRunner) -> bool:
        return bool(self._s.get(CONF_LEARN_CURVE)) and self.ctl.shadow is None  # shadow writes nothing (#282)

    def _curve_set_values(self: LearningRunner) -> dict[str, float | None]:
        out: dict[str, float | None] = {}
        for band in tuner_core.BAND_NAMES:
            value = self._s.get(curve_key(band))
            out[band] = None if value in (None, "") else float(value)
        return out

    def _read_curve_learned(self: LearningRunner) -> dict[str, float | None]:
        """The learned limit per band for the room followed. Runs in the executor."""
        room = self.room
        if room is None:
            return {}
        records = store.read_episodes(self.f_curve)
        episodes = store.read_episodes(self.f_episodes)
        return curve_apply.learned_limits(curve_core.summary(records, episodes, room.room_id, room.name))

    async def _async_refresh_curve(self: LearningRunner) -> None:
        if not self._curve_on():
            return
        try:
            self.curve_learned = await self._io(self._read_curve_learned)
        except Exception:
            _LOGGER.warning("Could not read the learned heating curve", exc_info=True)

    async def _async_curve_tick(self: LearningRunner, now: datetime | None = None) -> None:
        """Once a minute: sample the outdoor temperature and set the flow limit for its band."""
        if not self._curve_on():
            return
        now = now or dt_util.utcnow()
        ts = now.timestamp()
        outdoor_now = self._float(CONF_LEARN_OUTDOOR)
        if outdoor_now is not None:
            self._curve_samples.append((ts, outdoor_now))
        self._curve_samples = curve_apply.prune(self._curve_samples, ts)
        outdoor = curve_apply.mean_outdoor(self._curve_samples)
        band = curve_apply.band_of(outdoor)
        wanted, source = (
            (None, None) if band is None else curve_apply.choose(band, self._curve_set_values(), self.curve_learned)
        )
        entity = self._entity(CONF_LEARN_MAX_CH)
        current = self._float(CONF_LEARN_MAX_CH)
        state = curve_apply.status(
            writable=entity is not None and entity.split(".", 1)[0] in ("number", "input_number"),
            outdoor=outdoor,
            wanted=wanted,
            current=current,
            episode=self._episode is not None,
        )
        if state is None and entity and wanted is not None:
            state = await self._async_write_limit(entity, wanted, current, band)
            current = wanted if state == curve_apply.CHANGED else current
        attrs: dict[str, Any] = {
            "outdoor_mean": outdoor,
            "band": band,
            "source": source,
            "status": state,
            "flow_limit": current,
            "last_change": self._curve_last_change,
            "learned": dict(self.curve_learned),
        }
        if (wanted, attrs) != self.values.get("flow_limit_curve"):
            self._set("flow_limit_curve", wanted, attrs)

    async def _async_write_limit(
        self: LearningRunner, entity: str, value: float, old: float | None, band: str | None
    ) -> str:
        try:
            await self.hass.services.async_call(
                entity.split(".", 1)[0], "set_value", {"entity_id": entity, "value": value}, blocking=True
            )
        except Exception:
            _LOGGER.warning("Could not set the flow limit %s to %s", entity, value, exc_info=True)
            return curve_apply.WRITE_FAILED
        _LOGGER.info("Heating curve: flow limit %s -> %s for outdoor band %s", old, value, band)
        self._curve_last_change = {
            "at": dt_util.now().isoformat(timespec="seconds"),
            "from": old,
            "to": value,
            "band": band,
        }
        return curve_apply.CHANGED
