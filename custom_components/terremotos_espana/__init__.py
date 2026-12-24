"""Integración Terremotos España para Home Assistant."""

from __future__ import annotations

from pathlib import Path

from homeassistant import loader
from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_STATE_CHANGED, Platform
from homeassistant.core import Event, HomeAssistant, callback

from .const import CONF_ALERT_RADIUS_KM, CONF_ZONE_ENTITY, DEFAULT_ZONE_ENTITY, DOMAIN
from .controls import consume_control_update, save_option
from .zone_radius import configured_zone, external_radius_option
from .coordinator import TerremotosEspanaCoordinator

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.TIME,
    Platform.SELECT,
]
CARD_URL = "/terremotos_espana/terremotos-espana-map-card.js"


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Registra la tarjeta de mapa incluida en la integración."""
    card_path = Path(__file__).parent / "frontend" / "terremotos-espana-map-card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(card_path), cache_headers=False)]
    )
    # Con la versión en la URL: sin ella el navegador sirve el JS
    # cacheado de la versión anterior tras actualizar.
    integration = await loader.async_get_integration(hass, DOMAIN)
    frontend.add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
    return True


async def _async_ensure_zone(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Crea la zona de aviso si la configurada no existe."""
    zone_entity = entry.options.get(
        CONF_ZONE_ENTITY, entry.data.get(CONF_ZONE_ENTITY, DEFAULT_ZONE_ENTITY)
    )
    if hass.states.get(zone_entity) is not None:
        return
    data = hass.data.get("zone")
    collection = getattr(data, "storage_collection", data)
    create = getattr(collection, "async_create_item", None)
    if create is None:
        return
    await create(
        {
            "name": "Zona de aviso de terremotos",
            "latitude": hass.config.latitude,
            "longitude": hass.config.longitude,
            "radius": 80000,
            "passive": True,
            "icon": "mdi:earth",
        }
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Configura la integración desde una entrada de configuración."""
    await _async_ensure_zone(hass, entry)
    coordinator = TerremotosEspanaCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    # Escucha general filtrada por la zona configurada en cada
    # evento: así sigue valiendo si se cambia de zona en Controles
    # sin recargar la entrada.
    entry.async_on_unload(
        hass.bus.async_listen(EVENT_STATE_CHANGED, _zone_changed(hass, entry))
    )
    return True


def _zone_changed(hass: HomeAssistant, entry: ConfigEntry):
    @callback
    def _handle(event: Event) -> None:
        # Radio cambiado en Ajustes -> Zonas: se refleja en la
        # opción (Controles y Configurar). El eco de nuestra
        # propia escritura se ignora, sin bucles.
        if event.data.get("entity_id") != configured_zone(entry):
            return
        new_state = event.data.get("new_state")
        if new_state is None:
            return
        radius_km = external_radius_option(
            hass, entry, configured_zone(entry), new_state.attributes.get("radius")
        )
        if radius_km is None:
            return
        save_option(hass, entry, CONF_ALERT_RADIUS_KM, radius_km)

    return _handle


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Descarga la integración."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unloaded


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    # Cambio desde un control del dispositivo: las opciones se leen en
    # cada uso, así que basta refrescar (radio nuevo incluido) sin
    # recargar la entrada ni reiniciar HA.
    if consume_control_update(hass, entry.entry_id):
        coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
        if coordinator is not None:
            coordinator.apply_scan_interval()
            await coordinator.async_request_refresh()
        return
    await hass.config_entries.async_reload(entry.entry_id)
