"""Entidad base de Terremotos España."""

from __future__ import annotations

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import IgnCoordinator

# Dominios que crean el dispositivo «de la tienda» (update + beta)
# para esta misma integración: Marketplace integrado y HACS clásico.
_STORE_DOMAINS = {"marketplace", "hacs"}


def store_identifiers(devices) -> set[tuple[str, str]]:
    """Identifiers del dispositivo Marketplace/HACS de Terremotos España.

    Busca en el registro un dispositivo llamado «Terremotos España»
    (o con el nombre anterior «IGN Terremotos», si la tienda aún no
    ha refrescado) con
    algún identifier de dominio marketplace/hacs y devuelve esos
    identifiers (sin hardcodear el id concreto de cada instalación).
    Si no existe (instalación manual), devuelve un set vacío.
    """
    found: set[tuple[str, str]] = set()
    for device in devices:
        names = {
            getattr(device, "name", None),
            getattr(device, "name_by_user", None),
        }
        if not names & {"Terremotos España", "IGN Terremotos"}:
            continue
        for domain, identifier in getattr(device, "identifiers", set()) or set():
            if domain in _STORE_DOMAINS:
                found.add((domain, identifier))
    return found


def _device_info(coordinator: IgnCoordinator) -> DeviceInfo:
    identifiers = {(DOMAIN, coordinator.entry.entry_id)}
    try:
        registry = dr.async_get(coordinator.hass)
        # Iterar devices devuelve las entradas; usarlo como mapping
        # (.values()/.get()) está deprecado en HA 2026.12.
        identifiers |= store_identifiers(registry.devices)
    except Exception:  # noqa: BLE001 - sin registro, como hasta ahora
        pass
    return DeviceInfo(
        identifiers=identifiers,
        name="Terremotos España",
        manufacturer="Eloypripan",
        model="Seismology",
    )


class IgnEntity(CoordinatorEntity[IgnCoordinator]):
    """Base común con dispositivo único.

    Incluye el identifier del dispositivo Marketplace/HACS (si existe)
    junto al propio, para que HA junte en un solo dispositivo las
    entidades de la integración y las de actualización/beta.
    """

    _attr_has_entity_name = True

    def __init__(self, coordinator: IgnCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{key}"
        self._attr_device_info = _device_info(coordinator)
