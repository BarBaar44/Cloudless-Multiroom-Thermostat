"""The Cloudless item in Home Assistant's left-hand menu (#475)."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cloudless_multiroom_thermostat import panel
from custom_components.cloudless_multiroom_thermostat.const import CONF_SIDEBAR, DOMAIN

DATA = {"heat_source_type": "switch", "heat_source_entity": "switch.boiler"}


@pytest.fixture(autouse=True)
def web_server(hass: HomeAssistant) -> None:
    """A stand-in web server: without one there is no menu to add to."""
    hass.http = MagicMock()
    hass.http.async_register_static_paths = AsyncMock()


def _panels(hass: HomeAssistant) -> dict:
    return hass.data.get("frontend_panels", {})


async def _system(hass: HomeAssistant, title: str = "Heating", **options) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title=title, data=DATA, options=options, minor_version=2)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_menu_item_is_on_by_default(hass: HomeAssistant) -> None:
    await _system(hass)
    item = _panels(hass)[panel.PANEL_PATH]
    assert item.sidebar_title == "Cloudless Thermostat"
    assert item.require_admin is False
    custom = item.config["_panel_custom"]
    assert custom["name"] == "cloudless-overview-card"
    assert custom["module_url"].startswith(f"/{DOMAIN}/heating-control-card.js?v=")


async def test_switch_removes_and_restores_the_item(hass: HomeAssistant) -> None:
    entry = await _system(hass)
    for on in (False, True):
        hass.config_entries.async_update_entry(entry, options={CONF_SIDEBAR: on})
        await hass.async_block_till_done()
        assert (panel.PANEL_PATH in _panels(hass)) is on


async def test_a_reload_leaves_the_item_alone(hass: HomeAssistant) -> None:
    entry = await _system(hass)
    with patch("homeassistant.components.frontend.async_remove_panel") as remove:
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    remove.assert_not_called()
    assert panel.PANEL_PATH in _panels(hass)


async def test_disabling_and_removing_take_the_item_along(hass: HomeAssistant) -> None:
    entry = await _system(hass)
    await hass.config_entries.async_set_disabled_by(entry.entry_id, ConfigEntryDisabler.USER)
    await hass.async_block_till_done()
    assert panel.PANEL_PATH not in _panels(hass)

    await hass.config_entries.async_set_disabled_by(entry.entry_id, None)
    await hass.async_block_till_done()
    assert panel.PANEL_PATH in _panels(hass)

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert panel.PANEL_PATH not in _panels(hass)


async def test_item_stays_while_one_system_wants_it(hass: HomeAssistant) -> None:
    first = await _system(hass, "House")
    second = await _system(hass, "Annex", **{CONF_SIDEBAR: False})
    assert panel.PANEL_PATH in _panels(hass)
    await hass.config_entries.async_remove(first.entry_id)
    await hass.async_block_till_done()
    assert panel.PANEL_PATH not in _panels(hass)
    assert second.entry_id


async def test_a_taken_address_never_stops_the_heating(hass: HomeAssistant, caplog) -> None:
    with patch("homeassistant.components.panel_custom.async_register_panel", side_effect=ValueError("taken")):
        entry = await _system(hass)
    assert entry.runtime_data is not None
    assert "heating itself is not affected" in caplog.text


async def test_settings_page_has_the_switch(hass: HomeAssistant) -> None:
    entry = await _system(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "settings"})
    assert CONF_SIDEBAR in {str(key) for key in result["data_schema"].schema}
