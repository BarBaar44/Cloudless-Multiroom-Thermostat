"""Export the learning data to a local, scrubbed file (#238)."""

from __future__ import annotations

import json
import os
from datetime import date, timedelta

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.learning import export, store

from .test_learning import (  # noqa: F401  (the autouse fixtures come with the import)
    EXP,
    _living_id,
    _no_device_writes,
    _setup,
    _tmp_config_dir,
)


def _seed(runner, room_id: str, other_id: str) -> None:
    today = dt_util.now().date()
    for days_ago in (0, 2, 40):
        day = (today - timedelta(days=days_ago)).isoformat()
        start = f"{day}T06:30:00+01:00"
        store.append_episode(
            runner.f_episodes,
            {
                "start": start,
                "room_id": room_id,
                "area": "Living",
                "target": 20.0,
                "valid": True,
                "people_avg": 1.5,
                "cost": 1.12,
                "gas_price": 1.4,
            },
        )
        store.write_samples(
            runner.dir,
            start,
            {
                "start": start,
                "room_id": room_id,
                "samples": [
                    {
                        "t": start,
                        "area": "Living",
                        "room": 18.0,
                        "target": 20.0,
                        "people": 2,
                        "people_avg": 2.0,
                        "ch_active": True,
                        "rooms": {room_id: [18.0, 20.0], other_id: [17.0, 15.0]},
                    }
                ],
            },
        )
    store.append_episode(runner.f_nights, {"start": f"{today.isoformat()}T22:00:00+01:00", "people_evening": 2.0})
    store.append_episode(runner.f_gas_days, {"date": today.isoformat(), "gas": 3.1, "cost": 4.0, "away": False})


async def test_export_is_scrubbed(hass: HomeAssistant) -> None:
    from .test_integration import OFFICE

    entry = await _setup(hass, {**EXP, "learn_gas": None}, (OFFICE,))
    runner = entry.runtime_data.learning
    living = _living_id(entry)
    office = next(r.room_id for r in entry.runtime_data.rooms.values() if r.room_id != living)
    _seed(runner, living, office)
    result = await hass.services.async_call(
        DOMAIN,
        "export_learning_data",
        {"days": 7, "house_type": "terraced house", "build_year": 1975},
        blocking=True,
        return_response=True,
    )
    assert result["warm_ups"] == 2  # the one 40 days ago is outside
    assert result["samples"] == 2
    assert result["gas_days"] == 1
    path = result["path"]
    assert path.startswith(hass.config.path(DOMAIN, "export"))
    assert os.path.exists(os.path.join(os.path.dirname(path), "README.md"))
    with open(path, encoding="utf-8") as f:
        text = f.read()
    data = json.loads(text)
    # No room name, room id, entity ID, entry, price or presence ends up in it
    for secret in ('"Living"', '"Office"', living, office, entry.entry_id, "sensor.", "climate.", "number."):
        assert secret not in text
    assert len(data["nights"]) == 1
    for key in ("cost", "gas_price", "people", "people_avg", "people_evening", "away", "area"):
        assert f'"{key}"' not in text
    first = data["warm_ups"][0]
    assert first["room_id"] == "room_1"
    assert first["start"].startswith("d6 ")  # 7 days back is d0, today d6
    assert first["start"].endswith(" 06:30")
    sample = data["samples"][0]["samples"][0]
    assert set(sample["rooms"]) == {"room_1", "room_2"}
    assert sample["room"] == 18.0  # a temperature, not a room
    assert sample["ch_active"] is True  # the boiler circulation (#466) goes along
    assert data["house"] == {"house_type": "terraced house", "build_year": 1975}
    assert data["settings"]["rooms"] == len(entry.runtime_data.rooms)
    assert data["settings"]["drives_heat_source"]["room_1"] is True


async def test_export_without_learning(hass: HomeAssistant) -> None:
    await _setup(hass, {})
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "export_learning_data", {}, blocking=True)


async def test_export_refuses_a_leak(hass: HomeAssistant) -> None:
    """A name that survives scrubbing stops the export: nothing is written."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    store.append_episode(runner.f_episodes, {"start": dt_util.now().isoformat(), "note": "Living"})
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "export_learning_data", {}, blocking=True)
    assert not os.path.exists(hass.config.path(DOMAIN, "export"))


def test_scrubber_times_and_unknown_rooms() -> None:
    scrub = export.Scrubber(["a"], date(2026, 12, 1))
    assert scrub.time("2026-12-03T07:05:00+01:00") == "d2 Thu 07:05"
    assert scrub.time("2026-12-01") == "d0 Tue"
    assert scrub.time("2026-12-01Tnot a time") == "2026-12-01Tnot a time"
    assert scrub({"room_id": "b"}) == {"room_id": "room_2"}  # a room that is gone still gets a number
    assert scrub({"room_id": None, "name": "x"}) == {"room_id": None}


def _notification(hass: HomeAssistant) -> dict:
    from homeassistant.components import persistent_notification

    notes = persistent_notification._async_get_or_create_notifications(hass)
    return next(n for key, n in notes.items() if key.startswith(f"{DOMAIN}_export_"))


async def test_export_button_writes_file_and_links_an_issue(hass: HomeAssistant) -> None:
    """One click: the file is written and a notification links a prefilled new issue. Nothing is sent."""
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    runner = entry.runtime_data.learning
    _seed(runner, _living_id(entry), "gone")
    button = next(s.entity_id for s in hass.states.async_all("button") if s.entity_id.endswith("export_learning_data"))
    await hass.services.async_call("button", "press", {"entity_id": button}, blocking=True)
    folder = hass.config.path(DOMAIN, "export")
    files = [f for f in os.listdir(folder) if export.FILE_NAME.fullmatch(f)]
    assert len(files) == 1
    note = _notification(hass)
    assert "template=learning-data.yml" in note["message"]
    assert files[0] in note["message"]
    assert "Download" not in note["message"]  # no web server in this test


async def test_export_action_returns_issue_url(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    _seed(entry.runtime_data.learning, _living_id(entry), "gone")
    result = await hass.services.async_call(DOMAIN, "export_learning_data", {}, blocking=True, return_response=True)
    assert result["issue_url"].startswith(export.ISSUE_URL + "?template=learning-data.yml&title=Learning+data")


async def test_export_download_link(hass: HomeAssistant, hass_client) -> None:
    """With the web server, the notification links the file; only export files are served."""
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, "http", {})
    entry = await _setup(hass, {**EXP, "learn_gas": None})
    _seed(entry.runtime_data.learning, _living_id(entry), "gone")
    result = await hass.services.async_call(DOMAIN, "export_learning_data", {}, blocking=True, return_response=True)
    name = os.path.basename(result["path"])
    message = _notification(hass)["message"]
    assert f"{export.DOWNLOAD_URL}/{name}?authSig=" in message
    # target=_blank keeps the frontend from treating a click as in-app navigation (#457)
    assert 'target="_blank"' in message
    client = await hass_client()
    response = await client.get(f"{export.DOWNLOAD_URL}/{name}")
    assert response.status == 200
    assert "attachment" in response.headers["Content-Disposition"]
    assert json.loads(await response.text())["about"]["integration"] == DOMAIN
    assert (await client.get(f"{export.DOWNLOAD_URL}/README.md")).status == 404
    assert (await client.get(f"{export.DOWNLOAD_URL}/learning-data-20261213-0900.json")).status == 404
