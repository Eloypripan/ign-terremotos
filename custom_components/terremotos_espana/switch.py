"""Interruptores de Controles.

Avisos/persistente/silencio y, para las multiselecciones de
Configurar, un interruptor por elemento: fuentes IGN/EMSC/USGS,
destinos notify existentes, TTS por destino y luces existentes.
Todos sincronizados con las mismas listas de options.
"""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    ALL_SOURCES,
    CONF_LIGHTS,
    CONF_NOTIFY_TARGETS,
    CONF_SOURCES,
    CONF_TTS_TARGETS,
    DEFAULT_SOURCES,
    DOMAIN,
)
from .controls import (
    LIST_CONTROLS,
    MANY_ITEMS,
    SWITCH_CONTROLS,
    SwitchControl,
    list_option_value,
    option_value,
    save_list_option,
    save_option,
)
from .coordinator import TerremotosEspanaCoordinator
from .entity import TerremotosEspanaEntity

_SOURCE_LABELS = {"ign": "IGN", "emsc": "EMSC", "usgs": "USGS"}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TerremotosEspanaCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SwitchEntity] = [
        TerremotosEspanaSwitchControl(coordinator, control) for control in SWITCH_CONTROLS
    ]
    entities += [
        TerremotosEspanaListSwitch(
            coordinator,
            CONF_SOURCES,
            source,
            f"Fuente {_SOURCE_LABELS.get(source, source.upper())}",
            enabled_default=True,
        )
        for source in ALL_SOURCES
    ]
    # Destinos notify existentes (dispositivos y grupos) y su TTS.
    notify_services = sorted(hass.services.async_services().get("notify", {}))
    for chosen in list_option_value(entry, CONF_NOTIFY_TARGETS):
        if chosen not in notify_services:
            notify_services.append(chosen)
    many = len(notify_services) > MANY_ITEMS
    entities += [
        TerremotosEspanaListSwitch(
            coordinator, CONF_NOTIFY_TARGETS, service,
            f"Notificar a {service}", enabled_default=not many,
        )
        for service in notify_services
    ]
    entities += [
        TerremotosEspanaListSwitch(
            coordinator, CONF_TTS_TARGETS, service,
            f"TTS a {service}", enabled_default=not many,
        )
        for service in notify_services
    ]
    # Luces existentes (+ elegidas que ya no existan).
    lights = sorted(state.entity_id for state in hass.states.async_all("light"))
    for chosen in list_option_value(entry, CONF_LIGHTS):
        if chosen not in lights:
            lights.append(chosen)
    many_lights = len(lights) > MANY_ITEMS
    entities += [
        TerremotosEspanaListSwitch(
            coordinator, CONF_LIGHTS, light,
            f"Luz de aviso {light}", enabled_default=not many_lights,
        )
        for light in lights
    ]
    async_add_entities(entities)


class TerremotosEspanaSwitchControl(TerremotosEspanaEntity, SwitchEntity):
    """Interruptor en Controles sincronizado con su opción.

    Sin entity_category: así sale en Controles del dispositivo, no en
    Configuración.
    """

    def __init__(self, coordinator: TerremotosEspanaCoordinator, control: SwitchControl) -> None:
        super().__init__(coordinator, control.translation_key)
        self._control = control
        self._attr_translation_key = control.translation_key
        self._attr_icon = control.icon

    @property
    def is_on(self) -> bool:
        return bool(
            option_value(
                self.coordinator.entry, self._control.key, self._control.default
            )
        )

    async def async_turn_on(self, **kwargs) -> None:
        save_option(self.hass, self.coordinator.entry, self._control.key, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        save_option(self.hass, self.coordinator.entry, self._control.key, False)
        self.async_write_ha_state()


class TerremotosEspanaListSwitch(TerremotosEspanaEntity, SwitchEntity):
    """Un elemento de una multiselección, como interruptor.

    Encendido = está en la lista de esa opción en Configurar. Si el
    grupo tiene muchos elementos (> MANY_ITEMS) se crea deshabilitado
    en el registro para no inundar Controles; se habilita desde la
    ficha de la entidad.
    """

    def __init__(
        self,
        coordinator: TerremotosEspanaCoordinator,
        key: str,
        item: str,
        name: str,
        *,
        enabled_default: bool = True,
    ) -> None:
        prefix, icon = LIST_CONTROLS[key]
        super().__init__(coordinator, f"{prefix}_{item}")
        self._key = key
        self._item = item
        self._attr_name = name
        self._attr_icon = icon
        self._attr_entity_registry_enabled_default = enabled_default

    @property
    def is_on(self) -> bool:
        default = DEFAULT_SOURCES if self._key == CONF_SOURCES else []
        return self._item in list_option_value(
            self.coordinator.entry, self._key, default
        )

    async def async_turn_on(self, **kwargs) -> None:
        save_list_option(
            self.hass, self.coordinator.entry, self._key, self._item, True
        )
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        save_list_option(
            self.hass, self.coordinator.entry, self._key, self._item, False
        )
        self.async_write_ha_state()
