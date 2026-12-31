"""TRV commands checked (#220): echoes, clamps, resends and a person's change."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import issue_registry as ir

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.trv_check import (
    CLAMPED,
    CONFIRM_S,
    CONFIRMED,
    ECHO_S,
    PERSON,
    SAME,
    STALE,
    TrvChecks,
)

from . import test_integration
from .test_integration import TRV_ATTRS, _heat, _tick, fake_clock

setup = test_integration.setup

TRV = "climate.trv"
STEP = 0.5


def _sent(checks: TrvChecks, value: float, before: float | None, now: float = 0.0) -> None:
    assert checks.want(TRV, value, before, STEP, now) == "send"
    checks.sent(TRV, value, before, now)


def test_first_report_is_what_the_trv_holds() -> None:
    checks = TrvChecks()
    assert checks.report(TRV, 15.0, STEP, 0) == SAME
    assert checks.report(TRV, 15.0, STEP, 1) == SAME


def test_late_echo_then_confirmed() -> None:
    checks = TrvChecks()
    checks.report(TRV, 15.0, STEP, 0)
    _sent(checks, 19.0, 15.0)
    assert checks.report(TRV, 15.0, STEP, 30) == STALE  # a sleepy TRV still says the old value
    assert checks.want(TRV, 19.0, 15.0, STEP, 60) is None  # not sent again while on its way
    assert checks.report(TRV, 19.0, STEP, 90) == CONFIRMED


def test_double_report_right_after_the_new_value() -> None:
    checks = TrvChecks()
    checks.report(TRV, 15.0, STEP, 0)
    _sent(checks, 19.0, 15.0)
    assert checks.report(TRV, 19.0, STEP, 5) == CONFIRMED
    assert checks.report(TRV, 15.0, STEP, 10) == STALE  # the old value once more
    assert checks.report(TRV, 19.0, STEP, 12) == SAME


def test_clamp_is_accepted_and_not_resent() -> None:
    checks = TrvChecks()
    checks.report(TRV, 15.0, STEP, 0)
    _sent(checks, 28.0, 15.0)
    assert checks.report(TRV, 25.0, STEP, 5) == CLAMPED
    assert checks.want(TRV, 28.0, 25.0, STEP, 10) is None
    assert checks.clamped([TRV]) == [TRV]
    assert checks.want(TRV, 19.0, 25.0, STEP, 20) == "send"  # another value goes out as usual


def test_person_turns_the_knob() -> None:
    checks = TrvChecks()
    checks.report(TRV, 19.0, STEP, 0)
    assert checks.report(TRV, 21.0, STEP, 500) == PERSON
    assert checks.report(TRV, 21.0, STEP, 501) == SAME


def test_within_half_a_step_is_the_same_value() -> None:
    checks = TrvChecks()
    checks.report(TRV, 19.0, STEP, 0)
    assert checks.report(TRV, 19.2, STEP, 10) == SAME


def test_resent_once_then_reported_until_it_answers() -> None:
    checks = TrvChecks()
    checks.report(TRV, 15.0, STEP, 0)
    _sent(checks, 19.0, 15.0)
    assert checks.want(TRV, 19.0, 15.0, STEP, CONFIRM_S - 1) is None
    assert checks.want(TRV, 19.0, 15.0, STEP, CONFIRM_S + 1) == "resend"
    checks.sent(TRV, 19.0, 15.0, CONFIRM_S + 1, resend=True)
    assert checks.want(TRV, 19.0, 15.0, STEP, 2 * CONFIRM_S + 2) == "failed"
    assert checks.failing([TRV]) == [TRV]
    assert checks.want(TRV, 19.0, 15.0, STEP, 3 * CONFIRM_S) is None  # not sent over and over
    assert checks.want(TRV, 19.0, 19.0, STEP, 3 * CONFIRM_S + 1) is None  # it got there after all
    assert checks.failing([TRV]) == []


def _fail(checks: TrvChecks) -> float:
    """Send 21 twice without an answer; returns the time it was given up."""
    checks.report(TRV, 16.0, STEP, 0)
    _sent(checks, 21.0, 16.0)
    checks.sent(TRV, 21.0, 16.0, CONFIRM_S + 1, resend=True)
    assert checks.want(TRV, 21.0, 16.0, STEP, 2 * CONFIRM_S + 2) == "failed"
    return 2 * CONFIRM_S + 2


@pytest.mark.parametrize("trigger", ["report", "heartbeat"])
def test_failed_value_is_tried_again(trigger: str) -> None:
    checks = TrvChecks()
    now = _fail(checks)
    if trigger == "report":
        checks.report(TRV, 16.0, STEP, now + 1)  # back, with its old value
    else:
        checks.retry_failed()
    assert checks.want(TRV, 21.0, 16.0, STEP, now + 2) == "send"
    checks.sent(TRV, 21.0, 16.0, now + 2)
    assert checks.failing([TRV]) == [TRV]  # the repair stays until it confirms
    assert checks.want(TRV, 21.0, 16.0, STEP, now + CONFIRM_S + 3) == "resend"
    checks.sent(TRV, 21.0, 16.0, now + CONFIRM_S + 3, resend=True)
    assert checks.want(TRV, 21.0, 16.0, STEP, now + 2 * CONFIRM_S + 4) == "failed"
    assert checks.want(TRV, 21.0, 16.0, STEP, now + 2 * CONFIRM_S + 5) is None


def test_late_answer_to_a_replaced_send_is_not_a_person() -> None:
    checks = TrvChecks()
    checks.report(TRV, 18.0, STEP, 0)
    _sent(checks, 10.0, 18.0)  # window opens
    _sent(checks, 18.0, 18.0, 30)  # and closes: sent although the TRV still says 18
    assert checks.report(TRV, 10.0, STEP, 60) == STALE
    assert checks.report(TRV, 10.0, STEP, 61) == STALE
    assert checks.report(TRV, 18.0, STEP, 90) == STALE  # the value from before the sends
    assert checks.want(TRV, 18.0, 18.0, STEP, 91) is None


def test_late_answer_after_the_send_was_dropped_is_not_a_person() -> None:
    checks = TrvChecks()
    checks.report(TRV, 18.0, STEP, 0)
    _sent(checks, 10.0, 18.0)
    _sent(checks, 18.0, 18.0, 30)
    assert checks.want(TRV, 18.0, 18.0, STEP, 31) is None
    assert checks.report(TRV, 10.0, STEP, 60) == STALE
    assert checks.want(TRV, 18.0, 10.0, STEP, 61) == "send"


def test_late_first_answer_is_not_a_clamp() -> None:
    checks = TrvChecks()
    checks.report(TRV, 15.0, STEP, 0)
    _sent(checks, 19.0, 15.0)
    _sent(checks, 21.0, 15.0, 5)
    assert checks.report(TRV, 19.0, STEP, 10) == STALE
    assert checks.clamped([TRV]) == []
    assert checks.report(TRV, 21.0, STEP, 20) == CONFIRMED
    assert checks.report(TRV, 19.0, STEP, 25) == STALE  # trailing, right after the answer
    assert checks.report(TRV, 19.0, STEP, 20 + ECHO_S) == SAME


def test_knob_to_an_earlier_value_counts_again_after_the_answer() -> None:
    checks = TrvChecks()
    checks.report(TRV, 15.0, STEP, 0)
    _sent(checks, 19.0, 15.0)
    assert checks.report(TRV, 19.0, STEP, 5) == CONFIRMED
    _sent(checks, 21.0, 19.0, 10)
    assert checks.report(TRV, 21.0, STEP, 15) == CONFIRMED
    assert checks.report(TRV, 19.0, STEP, 16 + ECHO_S) == PERSON


@pytest.mark.parametrize("replaced", [False, True])
def test_answer_after_giving_up_is_not_a_person(replaced: bool) -> None:
    checks = TrvChecks()
    now = _fail(checks)
    if replaced:
        _sent(checks, 18.0, 16.0, now + 1)  # the room wants something else by now
    assert checks.report(TRV, 21.0, STEP, now + 2) == STALE
    assert checks.clamped([TRV]) == []
    if replaced:
        assert checks.report(TRV, 18.0, STEP, now + 3) == CONFIRMED
    assert checks.failing([TRV]) == []


# ------------------------------------------------------- in Home Assistant
def _trv(hass: HomeAssistant, entity_id: str, temperature: float) -> None:
    hass.states.async_set(entity_id, "heat", {**TRV_ATTRS, "temperature": temperature})


async def test_knob_on_the_trv_is_a_change_by_hand(hass: HomeAssistant, setup) -> None:
    _, calls = setup
    await _heat(hass, "climate.living")  # leads first, so it keeps its place on a tie (#561)
    await _heat(hass, "climate.office")  # 18, not the winner of the two
    _trv(hass, "climate.trv_office", 18.0)
    await _tick(hass)
    calls.clear()
    _trv(hass, "climate.trv_office", 20.5)  # someone turns the knob
    await _tick(hass)
    office = hass.states.get("climate.office")
    assert office.attributes["temperature"] == 20.5
    assert office.attributes["manual"] is not None  # ends by itself, like one from the card
    # Not fought: the office now has the biggest gap and wins, so its TRV gets 20.5 plus the buffer
    assert calls.last("climate.trv_office")[1]["temperature"] == 21.5


async def test_knob_on_the_winners_trv_takes_the_buffer_off(hass: HomeAssistant, setup) -> None:
    await _heat(hass, "climate.living")  # winner: its TRV holds 19 + 1
    _trv(hass, "climate.trv_living", 20.0)
    await _tick(hass)
    _trv(hass, "climate.trv_living", 22.0)
    await _tick(hass)
    assert hass.states.get("climate.living").attributes["temperature"] == 21.0


async def test_room_that_ignores_changes_on_the_trv_sends_its_target_back(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    sub = next(s for s in entry.subentries.values() if s.title == "Office")
    hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, "trv_changes_by_hand": False})
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)
    await _heat(hass, "climate.office")
    held = calls.last("climate.trv_office")[1]["temperature"]
    _trv(hass, "climate.trv_office", held)
    await _tick(hass)
    target = hass.states.get("climate.office").attributes["temperature"]
    calls.clear()
    _trv(hass, "climate.trv_office", 23.0)
    await _tick(hass)
    assert hass.states.get("climate.office").attributes["temperature"] == target
    assert calls.last("climate.trv_office")[1]["temperature"] == held


async def test_late_answer_is_not_a_change_by_hand(hass: HomeAssistant, setup) -> None:
    _, calls = setup

    async def target(temperature: float) -> float:
        data = {"entity_id": "climate.office", "temperature": temperature}
        await hass.services.async_call("climate", "set_temperature", data, blocking=True)
        await _tick(hass)
        return calls.last("climate.trv_office")[1]["temperature"]

    await _heat(hass, "climate.living")  # the winner: the office TRV gets its plain target
    await _heat(hass, "climate.office")
    _trv(hass, "climate.trv_office", await target(17.0))
    await _tick(hass)
    low = await target(12.0)  # a slow TRV: not answered yet
    await target(17.0)  # back to what it still reports
    _trv(hass, "climate.trv_office", low)  # only now the first answer arrives
    await _tick(hass)
    assert hass.states.get("climate.office").attributes["temperature"] == 17.0
    assert calls.last("climate.trv_office")[1]["temperature"] == 17.0


async def test_trv_that_never_answers_is_resent_once_then_repaired(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    clock = fake_clock()
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        calls.clear()
        await _heat(hass, "climate.office")  # the fake TRV never reports 18
        sends = [c for c in calls.items if c[2]["entity_id"] == "climate.trv_office"]
        assert len(sends) == 1
        for _ in range(3):
            clock["now"] += CONFIRM_S + 1
            await entry.runtime_data._async_apply()
        sends = [c for c in calls.items if c[2]["entity_id"] == "climate.trv_office"]
        assert len(sends) == 2  # resent once, then reported, not sent over and over
        issue = ir.async_get(hass).async_get_issue(DOMAIN, f"trv_not_confirming_{entry.entry_id}")
        assert issue is not None
        assert "climate.trv_office" in issue.translation_placeholders["trvs"]
        for trv in ("climate.trv_office", "climate.trv_living", "climate.trv_hallway"):  # they answer after all
            _trv(hass, trv, calls.last(trv)[1]["temperature"])
        await _tick(hass)
        assert ir.async_get(hass).async_get_issue(DOMAIN, f"trv_not_confirming_{entry.entry_id}") is None


async def test_a_change_by_hand_that_is_refused_is_put_back(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    await _heat(hass, "climate.living")  # the winner: the office TRV gets its plain target
    await _heat(hass, "climate.office")
    held = calls.last("climate.trv_office")[1]["temperature"]
    _trv(hass, "climate.trv_office", held)
    await _tick(hass)
    calls.clear()
    with patch.object(entry.runtime_data.scheduler, "async_request_target", side_effect=ServiceValidationError("no")):
        _trv(hass, "climate.trv_office", held + 2)
        await _tick(hass)
    assert calls.last("climate.trv_office")[1]["temperature"] == held
