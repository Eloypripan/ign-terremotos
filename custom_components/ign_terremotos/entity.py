"""Entidad base de IGN Terremotos."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import IgnCoordinator


class IgnEntity(CoordinatorEntity[IgnCoordinator]):
    """Base común con dispositivo único."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: IgnCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name="IGN Terremotos",
            manufacturer="Instituto Geográfico Nacional",
            model="GeoRSS sismología",
        )
