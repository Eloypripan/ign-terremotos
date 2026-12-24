"""Sensores de Terremotos España."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import TerremotosEspanaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            LatestEarthquakeSensor(coordinator),
            LatestInZoneSensor(coordinator),
            LatestDistanceSensor(coordinator),
            EventsInZoneSensor(coordinator),
            LastUpdateSensor(coordinator),
        ]
    )


def _event_attrs(event, distance=None) -> dict:
    if event is None:
        return {}
    attrs = event.as_dict()
    if distance is not None:
        attrs["distance_km"] = round(distance, 1)
    return attrs


class LatestEarthquakeSensor(TerremotosEspanaEntity, SensorEntity):
    """Magnitud del último terremoto del feed."""

    _attr_translation_key = "ultimo_terremoto"
    _attr_icon = "mdi:earthquake"
    _attr_native_unit_of_measurement = "M"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "ultimo_terremoto")

    @property
    def native_value(self):
        event = self.coordinator.data.latest
        return event.magnitude if event else None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        attrs = _event_attrs(data.latest, data.latest_distance_km)
        attrs["zone_entity"] = data.zone_entity
        attrs["zone_radius_km"] = data.zone_radius_km
        # Lista completa para la tarjeta de mapa incluida.
        attrs["eventos"] = [event.as_dict() for event in data.events[:50]]
        return attrs


class LatestInZoneSensor(TerremotosEspanaEntity, SensorEntity):
    """Magnitud del último terremoto dentro de la zona."""

    _attr_translation_key = "ultimo_en_zona"
    _attr_icon = "mdi:map-marker-radius"
    _attr_native_unit_of_measurement = "M"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "ultimo_en_zona")

    @property
    def native_value(self):
        event = self.coordinator.data.latest_in_zone
        return event.magnitude if event else None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        attrs = _event_attrs(data.latest_in_zone, data.latest_in_zone_distance_km)
        attrs["zone_entity"] = data.zone_entity
        attrs["zone_radius_km"] = data.zone_radius_km
        return attrs


class LatestDistanceSensor(TerremotosEspanaEntity, SensorEntity):
    """Distancia del último terremoto al centro de la zona."""

    _attr_translation_key = "distancia_ultimo"
    _attr_icon = "mdi:map-marker-distance"
    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_native_unit_of_measurement = UnitOfLength.KILOMETERS

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "distancia_ultimo")

    @property
    def native_value(self):
        dist = self.coordinator.data.latest_distance_km
        return round(dist, 1) if dist is not None else None


class EventsInZoneSensor(TerremotosEspanaEntity, SensorEntity):
    """Número de eventos del feed dentro de la zona."""

    _attr_translation_key = "eventos_en_zona"
    _attr_icon = "mdi:counter"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "eventos_en_zona")

    @property
    def native_value(self):
        return len(self.coordinator.data.events_in_zone)

    @property
    def extra_state_attributes(self):
        return {
            "eventos": [event.as_dict() for event in self.coordinator.data.events_in_zone[:10]]
        }


class LastUpdateSensor(TerremotosEspanaEntity, SensorEntity):
    """Fecha del último terremoto del feed."""

    _attr_translation_key = "fecha_ultimo"
    _attr_icon = "mdi:clock-outline"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "fecha_ultimo")

    @property
    def native_value(self):
        event = self.coordinator.data.latest
        return event.occurred_at if event else None
