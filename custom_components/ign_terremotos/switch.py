"""Interruptores de Controles: avisos, persistente y silencio."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .controls import SWITCH_CONTROLS, SwitchControl, option_value, save_option
from .coordinator import IgnCoordinator
from .entity import IgnEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: IgnCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [IgnSwitchControl(coordinator, control) for control in SWITCH_CONTROLS]
    )


class IgnSwitchControl(IgnEntity, SwitchEntity):
    """Interruptor en Controles sincronizado con su opción.

    Sin entity_category: así sale en Controles del dispositivo, no en
    Configuración.
    """

    def __init__(self, coordinator: IgnCoordinator, control: SwitchControl) -> None:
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
