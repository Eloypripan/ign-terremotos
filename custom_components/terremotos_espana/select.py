"""Selector de Controles: la zona de aviso (zone.*)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_ALERT_RADIUS_KM, DOMAIN
from .controls import ZONE_CONTROL, option_value, save_option, zone_options
from .coordinator import TerremotosEspanaCoordinator
from .entity import TerremotosEspanaEntity
from .zone_radius import zone_radius_km


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TerremotosEspanaCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TerremotosEspanaZoneSelect(coordinator)])


class TerremotosEspanaZoneSelect(TerremotosEspanaEntity, SelectEntity):
    """Zona en Controles sincronizada con su opción de Configurar.

    Sin entity_category: así sale en Controles del dispositivo, no en
    Configuración. Las opciones son las entidades zone.* existentes;
    si no hay ninguna o la guardada ya no existe, el control sigue
    mostrando la guardada y no rompe (se puede elegir otra cuando
    exista). Cambiarla guarda en la misma opción que Configurar y el
    coordinador la lee en cada consulta.
    """

    def __init__(self, coordinator: TerremotosEspanaCoordinator) -> None:
        super().__init__(coordinator, ZONE_CONTROL.translation_key)
        self._attr_translation_key = ZONE_CONTROL.translation_key
        self._attr_icon = ZONE_CONTROL.icon

    @property
    def _current(self) -> str:
        return str(
            option_value(
                self.coordinator.entry, ZONE_CONTROL.key, ZONE_CONTROL.default
            )
        )

    @property
    def options(self) -> list[str]:
        existing = [
            state.entity_id for state in self.hass.states.async_all("zone")
        ]
        return zone_options(existing, self._current)

    @property
    def current_option(self) -> str:
        return self._current

    async def async_select_option(self, option: str) -> None:
        save_option(self.hass, self.coordinator.entry, ZONE_CONTROL.key, option)
        # Cambiar de zona no la redimensiona: se adopta su radio.
        radius = zone_radius_km(self.hass, option)
        if radius is not None:
            save_option(
                self.hass,
                self.coordinator.entry,
                CONF_ALERT_RADIUS_KM,
                int(round(radius)),
            )
        self.async_write_ha_state()
