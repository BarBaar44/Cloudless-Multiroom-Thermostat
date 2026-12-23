"""Floors and areas for the fake house, so the overview card can show it as a house.

Only on a Home Assistant without any floors: what you change yourself stays.
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import floor_registry as fr

# Top first, as Home Assistant lists them: name, level, rooms
FLOORS = [
    ("Attic", 2, ["Attic"]),
    ("First floor", 1, ["Master Bedroom", "Office", "Sports Room", "Bathroom"]),
    ("Ground floor", 0, ["Living Room", "Guest Room"]),
]
BOILER_AREA = "Attic"


@callback
def async_create_floors(hass: HomeAssistant) -> None:
    """Create the floors and put the sim's room sensors and the boiler in their area."""
    floors = fr.async_get(hass)
    if list(floors.async_list_floors()):
        return
    areas = ar.async_get(hass)
    for floor_name, level, rooms in FLOORS:
        floor = floors.async_create(floor_name, level=level)
        for room in rooms:
            area = areas.async_get_or_create(room)
            areas.async_update(area.id, floor_id=floor.floor_id)
            _set_area(hass, f"sensor.sim_{room.lower().replace(' ', '_')}_temperature", area.id)
    boiler = areas.async_get_or_create(BOILER_AREA)
    for entity_id in ("climate.sim_boiler", "binary_sensor.sim_central_heating_active"):
        _set_area(hass, entity_id, boiler.id)


def _set_area(hass: HomeAssistant, entity_id: str, area_id: str) -> None:
    registry = er.async_get(hass)
    if registry.async_get(entity_id):
        registry.async_update_entity(entity_id, area_id=area_id)
