"""Botón de prueba de avisos de Terremotos España."""

from __future__ import annotations

from datetime import datetime, timezone

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import Earthquake
from .const import DOMAIN
from .coordinator import TerremotosEspanaCoordinator
from .entity import TerremotosEspanaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TerremotosEspanaCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TerremotosEspanaTestAlertButton(coordinator)])


class TerremotosEspanaTestAlertButton(TerremotosEspanaEntity, ButtonEntity):
    """Envía un aviso de prueba a los destinos y luces configurados.

    Salta la magnitud mínima y el horario de silencio: si lo pulsas,
    quieres verlo. Sin destinos ni luces no hace nada (queda en el log).
    """

    _attr_translation_key = "probar_aviso"
    _attr_icon = "mdi:bell-ring"

    def __init__(self, coordinator: TerremotosEspanaCoordinator) -> None:
        super().__init__(coordinator, "probar_aviso")

    async def async_press(self) -> None:
        event = Earthquake(
            event_id="prueba",
            magnitude=4.6,
            place="PRUEBA",
            latitude=0.0,
            longitude=0.0,
            occurred_at=datetime.now(timezone.utc),
        )
        await self.coordinator.alerts.async_alert(event, 25.0, test=True)
