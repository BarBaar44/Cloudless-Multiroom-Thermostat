"""No repair stays behind when a heating system is removed or disabled (#575)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from custom_components.cloudless_multiroom_thermostat import _repair_ids
from custom_components.cloudless_multiroom_thermostat.const import DOMAIN

from . import test_learning
from .test_integration import _tick
from .test_learning import EXP, _setup

_tmp_config_dir = test_learning._tmp_config_dir
_no_device_writes = test_learning._no_device_writes

TRANSLATIONS = Path(__file__).parents[1] / "custom_components" / DOMAIN / "translations" / "en.json"


def _left(hass: HomeAssistant) -> list[str]:
    return sorted(issue_id for domain, issue_id in ir.async_get(hass).issues if domain == DOMAIN)


def _raise_all(hass: HomeAssistant, entry_id: str) -> None:
    for issue_id in _repair_ids(entry_id):
        ir.async_create_issue(
            hass, DOMAIN, issue_id, is_fixable=False, severity=ir.IssueSeverity.WARNING, translation_key="x"
        )


def test_the_list_has_every_repair() -> None:
    """One id per repair text: a new repair must join the list."""
    assert len(set(_repair_ids("x"))) == len(json.loads(TRANSLATIONS.read_text())["issues"])


@pytest.mark.parametrize("how", ["remove", "disable"])
async def test_no_repair_is_left(hass: HomeAssistant, how: str) -> None:
    options = {k: v for k, v in EXP.items() if k not in ("learn_outdoor", "learn_flame")}
    entry = await _setup(hass, options)
    await _tick(hass)
    assert f"no_outdoor_{entry.entry_id}" in _left(hass)
    _raise_all(hass, entry.entry_id)

    if how == "remove":
        await hass.config_entries.async_remove(entry.entry_id)
    else:
        await hass.config_entries.async_set_disabled_by(entry.entry_id, ConfigEntryDisabler.USER)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _left(hass) == []


async def test_a_reload_keeps_an_ignored_repair(hass: HomeAssistant) -> None:
    options = {k: v for k, v in EXP.items() if k != "learn_outdoor"}
    entry = await _setup(hass, options)
    await _tick(hass)
    issue_id = f"no_outdoor_{entry.entry_id}"
    ir.async_ignore_issue(hass, DOMAIN, issue_id, True)

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    await _tick(hass)
    issue = ir.async_get(hass).async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.dismissed_version is not None
