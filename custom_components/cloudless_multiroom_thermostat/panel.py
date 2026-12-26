"""The Cloudless Thermostat item in Home Assistant's left-hand menu: the overview card, full screen.

One item for the whole installation. It is there while at least one heating
system that isn't disabled has the menu switch on (the default). A reload
leaves it alone, so a settings change never pulls the screen away.
"""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import CONF_SIDEBAR, DOMAIN
from .frontend import CARD_URL

_LOGGER = logging.getLogger(__name__)

PANEL_PATH = "cloudless-overview"
PANEL_ELEMENT = "cloudless-overview-card"
PANEL_TITLE = "Cloudless Thermostat"
PANEL_ICON = "mdi:radiator"

_REGISTERED = f"{DOMAIN}_panel"


def _wanted(hass: HomeAssistant) -> bool:
    return any(
        not entry.disabled_by and {**entry.data, **entry.options}.get(CONF_SIDEBAR, True)
        for entry in hass.config_entries.async_entries(DOMAIN)
    )


async def async_update_panel(hass: HomeAssistant) -> None:
    """Add or remove the menu item to match the heating systems. Never raises."""
    try:
        await _async_update_panel(hass)
    except Exception:  # the menu item must never block the heating
        _LOGGER.exception("Could not update the Cloudless menu item; the heating itself is not affected")


async def _async_update_panel(hass: HomeAssistant) -> None:
    wanted = _wanted(hass)
    if wanted == hass.data.get(_REGISTERED, False) or getattr(hass, "http", None) is None:
        return
    if wanted:
        from homeassistant.components import panel_custom

        version = (await async_get_integration(hass, DOMAIN)).version
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_PATH,
            webcomponent_name=PANEL_ELEMENT,
            # The same URL as the dashboard resource, so the browser loads the card once
            module_url=f"{CARD_URL}?v={version}",
            sidebar_title=PANEL_TITLE,
            sidebar_icon=PANEL_ICON,
        )
    else:
        from homeassistant.components import frontend

        frontend.async_remove_panel(hass, PANEL_PATH)
    hass.data[_REGISTERED] = wanted
