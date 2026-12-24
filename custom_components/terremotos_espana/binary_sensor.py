"""Sensor binario de Terremotos España."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import TerremotosEspanaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([EarthquakeInZoneBinarySensor(coordinator)])


class EarthquakeInZoneBinarySensor(TerremotosEspanaEntity, BinarySensorEntity):
    """Encendido si hay algún evento del feed dentro de la zona."""

    _attr_translation_key = "terremoto_en_zona"
    _attr_icon = "mdi:alert-circle-outline"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "terremoto_en_zona")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data.events_in_zone)

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        event = data.latest_in_zone
        if event is None:
            return {"zone_entity": data.zone_entity, "zone_radius_km": data.zone_radius_km}
        attrs = event.as_dict()
        if data.latest_in_zone_distance_km is not None:
            attrs["distance_km"] = round(data.latest_in_zone_distance_km, 1)
        attrs["zone_entity"] = data.zone_entity
        attrs["zone_radius_km"] = data.zone_radius_km
        return attrs
