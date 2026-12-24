"""Horas de Controles: inicio y fin del horario de silencio."""

from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .controls import (
    TIME_CONTROLS,
    TimeControl,
    format_option_time,
    option_value,
    parse_option_time,
    save_option,
)
from .coordinator import TerremotosEspanaCoordinator
from .entity import TerremotosEspanaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TerremotosEspanaCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [TerremotosEspanaTimeControl(coordinator, control) for control in TIME_CONTROLS]
    )


class TerremotosEspanaTimeControl(TerremotosEspanaEntity, TimeEntity):
    """Hora en Controles sincronizada con su opción de Configurar.

    Sin entity_category: así sale en Controles del dispositivo, no en
    Configuración. Se guarda como "HH:MM:SS", el mismo formato que
    devuelve el TimeSelector de Configurar, así que cambiarla aquí se
    refleja allí y al revés.
    """

    def __init__(self, coordinator: TerremotosEspanaCoordinator, control: TimeControl) -> None:
        super().__init__(coordinator, control.translation_key)
        self._control = control
        self._attr_translation_key = control.translation_key
        self._attr_icon = control.icon

    @property
    def native_value(self) -> time:
        return parse_option_time(
            option_value(
                self.coordinator.entry, self._control.key, self._control.default
            ),
            self._control.default,
        )

    async def async_set_value(self, value: time) -> None:
        save_option(
            self.hass,
            self.coordinator.entry,
            self._control.key,
            format_option_time(value),
        )
        self.async_write_ha_state()
