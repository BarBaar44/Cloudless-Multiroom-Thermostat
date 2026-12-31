"""Learning runner: writing the PID values (Apply PID advice automatically).

What to change is decided in autotune.py; this writes it. Every write is saved
in state.json before it is made and confirmed after, so a crash or a full disk
in between never leaves a changed value that nothing knows about.

The callers hold _state_lock, except _async_check_pid which takes it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import EventStateChangedData, async_track_state_change_event
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from ..const import CONF_LEARN_AUTO_APPLY, CONF_LEARNING, DOMAIN
from . import autotune, store
from .records import Episode
from .runner_common import _LOGGER

if TYPE_CHECKING:
    from .runner import LearningRunner


class AutotuneMixin:
    """Applies, confirms and puts back PID values (mixin of LearningRunner)."""

    async def _async_write_param(
        self: LearningRunner, name: str, value: float, room_id: str | None = None, flow: bool | None = None
    ) -> bool:
        if self._flow if flow is None else flow:
            # The room's gain, where it comes from (its own value or the system's)
            self.ctl.flow.set_gain(self.ctl.rooms.get(room_id or "") or self.room, name, value)
            return True
        entity_id = self._entity(self._param_key(name))
        if not entity_id:
            return False
        try:
            await self.hass.services.async_call(
                entity_id.split(".", 1)[0], "set_value", {"entity_id": entity_id, "value": value}, blocking=True
            )
        except Exception:
            _LOGGER.warning("Could not set %s to %s", entity_id, value, exc_info=True)
            return False
        return True

    async def _async_save_auto(self: LearningRunner, tuner_state: dict[str, Any], auto: dict[str, Any]) -> bool:
        tuner_state["auto"] = auto
        try:
            await self._io(store.write_state, self.f_state, tuner_state)
        except OSError:
            _LOGGER.warning("Could not write %s", self.f_state, exc_info=True)
            return False
        return True

    async def _async_change(
        self: LearningRunner,
        tuner_state: dict[str, Any],
        action: dict[str, Any],
        after: dict[str, Any],
        room_id: str | None,
        now: str,
        flow: bool,
    ) -> None:
        """Save the plan, write the value, confirm. The old state stays when either step fails."""
        before = tuner_state.get("auto") or {}
        write = {k: action[k] for k in ("action", "param", "value", "old")} | {"room_id": room_id, "flow": flow}
        if not await self._async_save_auto(tuner_state, {**after, "write": write}):
            tuner_state["auto"] = before  # nothing remembers it: don't change anything
            return
        if not await self._async_write_param(action["param"], action["value"], room_id, flow):
            # Keep the old state, so the same step is tried after the next warm-up
            why = f"could not write the value ({action['action']})"
            await self._async_save_auto(tuner_state, autotune.not_written(before, write, now, why))
            return
        _LOGGER.info(
            "PID %s: %s %s -> %s (%s)",
            action["action"],
            action["param"],
            action["old"],
            action["value"],
            action["why"],
        )
        await self._async_save_auto(tuner_state, after)

    async def _async_autotune(
        self: LearningRunner,
        history: list[Episode],
        params: dict[str, float | None],
        rec: dict[str, Any] | None,
        tuner_state: dict[str, Any],
    ) -> None:
        """Apply, probe, keep or revert a PID change after a finished warm-up (autotune.decide)."""
        room = self.room
        room_id = room.room_id if room else None
        room_name = room.name if room else None
        before = tuner_state.get("auto") or {}
        pending = before.get("pending") or {}
        probe = True
        if pending.get("room_id", room_id) != room_id:
            # Another room is followed by now: finish the check on its own room first
            room_id, room_name = pending["room_id"], pending.get("room_name")
            params, rec, probe = self._params(room_id), None, False
            if any(v is None for v in params.values()):
                return
        now = dt_util.now().isoformat(timespec="seconds")
        action, after = autotune.decide(
            history,
            params,
            rec,
            before,
            now,
            room_id=room_id,
            room_name=room_name,
            probe=probe,
            round_value=self._round_to_step,
        )
        if action:
            if action["action"] != "revert":
                after["pending"]["flow"] = self._flow  # which PID it is on trial in
            await self._async_change(tuner_state, action, after, room_id, now, self._flow)
        else:
            tuner_state["auto"] = after

    # ------------------------------------------------------ left unfinished
    def _values(self: LearningRunner, room_id: str | None, flow: bool) -> dict[str, float | None] | None:
        """The PID values where a change for room_id was written; None when that room is gone."""
        if flow and room_id is not None and room_id not in self.ctl.rooms:
            return None
        return self._params(room_id, flow)

    async def _async_confirm_write(self: LearningRunner, tuner_state: dict[str, Any], now: str) -> None:
        """A restart or a full disk between a write and its confirmation: find out what happened."""
        auto = dict(tuner_state["auto"])
        write = auto.pop("write")
        flow = write.get("flow", self._flow)
        values = self._values(write["room_id"], flow)
        current = values[write["param"]] if values is not None else None
        if values is not None and current is None:
            return  # no reading yet: try again when the numbers have values
        if not autotune.same(current, write["old"]):
            await self._async_save_auto(tuner_state, auto)  # written, or changed by hand since
            return
        if write["action"] == "revert":
            # Still the changed value: finish putting it back
            if await self._async_write_param(write["param"], write["value"], write["room_id"], flow):
                await self._async_save_auto(tuner_state, auto)
            return
        if auto.get("pending"):
            auto["pending"] = None
            auto = autotune.not_written(auto, write, now, f"the value was not written ({write['action']})")
        await self._async_save_auto(tuner_state, auto)

    def _abandoned(self: LearningRunner, room_id: str | None, flow: bool) -> str | None:
        """Why the probe for room_id can't be judged any more, or None."""
        if not self._s.get(CONF_LEARNING):
            return "the learning features are off"
        if not self._s.get(CONF_LEARN_AUTO_APPLY):
            return "Apply PID advice automatically is off"
        if flow != self._flow:
            return "Flow from the integration was switched"
        if room_id != (self.room.room_id if self.room else None):
            return "another room is followed"
        return None

    async def _async_abandon_probe(self: LearningRunner, tuner_state: dict[str, Any], now: str) -> bool:
        """Put a probe back when it can't be judged any more (_abandoned)."""
        auto = tuner_state.get("auto") or {}
        pending = auto.get("pending")
        if not pending or not pending.get("probe"):
            return False
        room_id = pending.get("room_id", self.room.room_id if self.room else None)
        flow = pending.get("flow", self._flow)
        why = self._abandoned(room_id, flow)
        if why is None:
            return False
        values = self._values(room_id, flow)
        if values is not None and any(v is None for v in values.values()):
            return False  # no reading yet
        if values is None or not autotune.same_params(values, pending["params_after"]):
            await self._async_save_auto(tuner_state, autotune.drop(auto, now, "values changed outside the integration"))
            return False
        action, after = autotune.put_back(auto, now, why)
        await self._async_change(tuner_state, action, after, room_id, now, flow)
        return True

    async def _async_settle(self: LearningRunner, tuner_state: dict[str, Any]) -> bool:
        """Finish an interrupted write and put an abandoned probe back.

        True when nothing else may be changed now.
        """
        if self.ctl.shadow is not None:
            return False  # shadow mode writes nothing (#282)
        now = dt_util.now().isoformat(timespec="seconds")
        if (tuner_state.get("auto") or {}).get("write"):
            await self._async_confirm_write(tuner_state, now)
            if tuner_state["auto"].get("write"):
                return True
        return await self._async_abandon_probe(tuner_state, now)

    async def _async_check_pid(self: LearningRunner) -> None:
        """_async_settle on the stored state: after a start and when the PID numbers change."""
        try:
            async with self._state_lock:
                tuner_state = await self._io(store.read_state, self.f_state)
                logged = autotune.log_lines(tuner_state.get("auto"), dt_util.now().date().isoformat())
                await self._async_settle(tuner_state)
        except OSError:
            _LOGGER.warning("Could not check the automatic PID change", exc_info=True)
            return
        self._fire_pid_changes(logged, tuner_state.get("auto"))

    async def async_start_put_back(self: LearningRunner) -> None:
        """The learning features are off: nothing runs but putting a probe back (_async_settle)."""
        if pids := self._pid_entities():
            self._unsubs.append(async_track_state_change_event(self.hass, pids, self._on_put_back_change))
        self._unsubs.append(async_at_started(self.hass, self._async_put_back_at_start))

    @callback
    def _on_put_back_change(self: LearningRunner, _event: Event[EventStateChangedData]) -> None:
        self.hass.async_create_task(self._async_check_pid(), f"{DOMAIN} put a PID value back")

    async def _async_put_back_at_start(self: LearningRunner, _hass: HomeAssistant) -> None:
        await self._async_check_pid()
