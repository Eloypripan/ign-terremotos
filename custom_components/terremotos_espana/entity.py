"""Entidad base de Terremotos España."""

from __future__ import annotations

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TerremotosEspanaCoordinator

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


def _device_info(coordinator: TerremotosEspanaCoordinator) -> DeviceInfo:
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

# Nombre mostrado de cada entidad. La integración/dispositivo es
# «Terremotos España», pero las entidades llevan solo «Terremotos»
# delante (sensores/botón) o su nombre claro sin prefijo (controles).
# Por eso has_entity_name es False: con True, HA antepondría el
# nombre completo del dispositivo («Terremotos España ...»).
_ENTITY_NAMES = {
    "es": {
        "ultimo_terremoto": "Terremotos Último terremoto",
        "ultimo_en_zona": "Terremotos Último terremoto en zona",
        "distancia_ultimo": "Terremotos Distancia del último terremoto",
        "eventos_en_zona": "Terremotos Eventos en zona",
        "fecha_ultimo": "Terremotos Fecha del último terremoto",
        "terremoto_en_zona": "Terremotos Terremoto en zona",
        "probar_aviso": "Terremotos Probar aviso",
        "radio_aviso": "Radio de aviso",
        "magnitud_minima": "Magnitud mínima para pintar",
        "magnitud_minima_aviso": "Magnitud mínima para avisar",
        "repeticiones_tts": "Repeticiones TTS",
        "segundos_parpadeo_luces": "Segundos parpadeo luces",
        "magnitud_ignora_silencio": "Magnitud que ignora el silencio",
        "intervalo_consulta": "Intervalo de consulta",
        "avisos": "Avisos",
        "aviso_persistente": "Aviso persistente",
        "horario_silencio": "Horario de silencio",
        "silencio_desde": "Silencio desde",
        "silencio_hasta": "Silencio hasta",
        "zona_aviso": "Zona de aviso",
    },
    "en": {
        "ultimo_terremoto": "Earthquakes Latest earthquake",
        "ultimo_en_zona": "Earthquakes Latest earthquake in zone",
        "distancia_ultimo": "Earthquakes Distance of latest earthquake",
        "eventos_en_zona": "Earthquakes Events in zone",
        "fecha_ultimo": "Earthquakes Date of latest earthquake",
        "terremoto_en_zona": "Earthquakes Earthquake in zone",
        "probar_aviso": "Earthquakes Test alert",
        "radio_aviso": "Alert radius",
        "magnitud_minima": "Minimum magnitude to display",
        "magnitud_minima_aviso": "Minimum magnitude to alert",
        "repeticiones_tts": "TTS repetitions",
        "segundos_parpadeo_luces": "Light flashing seconds",
        "magnitud_ignora_silencio": "Magnitude that ignores quiet hours",
        "intervalo_consulta": "Polling interval",
        "avisos": "Alerts",
        "aviso_persistente": "Persistent alert",
        "horario_silencio": "Quiet hours",
        "silencio_desde": "Quiet from",
        "silencio_hasta": "Quiet until",
        "zona_aviso": "Alert zone",
    },
}


def entity_name(key: str, language: str | None) -> str | None:
    """Nombre mostrado para una clave, según idioma de HA."""
    lang = "es" if (language or "").lower().startswith("es") else "en"
    return _ENTITY_NAMES[lang].get(key)


class TerremotosEspanaEntity(CoordinatorEntity[TerremotosEspanaCoordinator]):
    """Base común con dispositivo único.

    Incluye el identifier del dispositivo Marketplace/HACS (si existe)
    junto al propio, para que HA junte en un solo dispositivo las
    entidades de la integración y las de actualización/beta.
    """

    _attr_has_entity_name = False

    def __init__(self, coordinator: TerremotosEspanaCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{key}"
        self._attr_device_info = _device_info(coordinator)
        language = getattr(
            getattr(getattr(coordinator, "hass", None), "config", None),
            "language",
            None,
        )
        name = entity_name(key, language)
        if name is not None:
            self._attr_name = name
