"""Números de Controles: radio, magnitud, TTS y luces."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_ALERT_RADIUS_KM, DOMAIN
from .controls import NUMBER_CONTROLS, NumberControl, option_value, save_option
from .coordinator import TerremotosEspanaCoordinator
from .entity import TerremotosEspanaEntity
from .zone_radius import async_set_zone_radius, configured_zone


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TerremotosEspanaCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [TerremotosEspanaNumberControl(coordinator, control) for control in NUMBER_CONTROLS]
    )


class TerremotosEspanaNumberControl(TerremotosEspanaEntity, NumberEntity):
    """Número en Controles sincronizado con su opción de Configurar.

    Sin entity_category: así sale en Controles del dispositivo, no en
    Configuración.
    """

    def __init__(self, coordinator: TerremotosEspanaCoordinator, control: NumberControl) -> None:
        super().__init__(coordinator, control.translation_key)
        self._control = control
        self._attr_translation_key = control.translation_key
        self._attr_icon = control.icon
        self._attr_native_min_value = control.minimum
        self._attr_native_max_value = control.maximum
        self._attr_native_step = control.step
        self._attr_native_unit_of_measurement = control.unit
        self._attr_mode = NumberMode.SLIDER if control.slider else NumberMode.BOX

    @property
    def native_value(self) -> float:
        entry = self.coordinator.entry
        if self._control.key == CONF_ALERT_RADIUS_KM:
            # Sin fijar: el radio efectivo (el de la zona) si se sabe.
            configured = self.coordinator.alert_radius_km
            if configured is not None:
                return configured
            data = self.coordinator.data
            if data is not None and data.zone_radius_km:
                return round(data.zone_radius_km)
        return float(
            option_value(entry, self._control.key, self._control.default)
        )

    async def async_set_native_value(self, value: float) -> None:
        if self._control.integer:
            value = int(round(value))
        save_option(
            self.hass, self.coordinator.entry, self._control.key, value
        )
        if self._control.key == CONF_ALERT_RADIUS_KM:
            # El radio de aviso modifica también la zona real.
            await async_set_zone_radius(
                self.hass,
                self.coordinator.entry,
                configured_zone(self.coordinator.entry),
                value,
            )
        self.async_write_ha_state()
