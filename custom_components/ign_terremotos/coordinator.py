"""Coordinador de datos de IGN Terremotos."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .alerts import AlertManager
from .api import Earthquake, async_fetch_events, distance_km
from .const import (
    CONF_MIN_MAGNITUDE,
    CONF_SCAN_SECONDS,
    CONF_ZONE_ENTITY,
    DEFAULT_MIN_MAGNITUDE,
    DEFAULT_SCAN_SECONDS,
    DEFAULT_ZONE_ENTITY,
    DOMAIN,
    EVENT_NEW_EARTHQUAKE,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class IgnData:
    """Datos calculados para las entidades."""

    events: list[Earthquake]
    latest: Earthquake | None
    latest_in_zone: Earthquake | None
    events_in_zone: list[Earthquake]
    zone_entity: str
    zone_radius_km: float | None
    latest_distance_km: float | None
    latest_in_zone_distance_km: float | None


class IgnCoordinator(DataUpdateCoordinator[IgnData]):
    """Consulta el IGN y calcula qué eventos caen en la zona elegida."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.alerts = AlertManager(hass, entry)
        self._seen_ids: set[str] = set()
        self._first_update = True
        seconds = entry.options.get(
            CONF_SCAN_SECONDS, entry.data.get(CONF_SCAN_SECONDS, DEFAULT_SCAN_SECONDS)
        )
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=max(30, int(seconds))),
        )

    @property
    def zone_entity(self) -> str:
        return self.entry.options.get(
            CONF_ZONE_ENTITY, self.entry.data.get(CONF_ZONE_ENTITY, DEFAULT_ZONE_ENTITY)
        )

    @property
    def min_magnitude(self) -> float:
        return float(
            self.entry.options.get(
                CONF_MIN_MAGNITUDE,
                self.entry.data.get(CONF_MIN_MAGNITUDE, DEFAULT_MIN_MAGNITUDE),
            )
        )

    def _zone_geometry(self) -> tuple[float, float, float] | None:
        state = self.hass.states.get(self.zone_entity)
        if state is None:
            return None
        try:
            latitude = float(state.attributes["latitude"])
            longitude = float(state.attributes["longitude"])
            radius_km = float(state.attributes["radius"]) / 1000
        except (KeyError, TypeError, ValueError):
            return None
        return latitude, longitude, radius_km

    async def _async_update_data(self) -> IgnData:
        try:
            events = await async_fetch_events(async_get_clientsession(self.hass))
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise UpdateFailed(f"No se pudo consultar el IGN: {err}") from err

        events = [event for event in events if event.magnitude >= self.min_magnitude]
        geometry = self._zone_geometry()

        distances: dict[str, float] = {}
        in_zone: list[Earthquake] = []
        if geometry is not None:
            zone_lat, zone_lon, radius_km = geometry
            for event in events:
                dist = distance_km(event.latitude, event.longitude, zone_lat, zone_lon)
                distances[event.event_id] = dist
                if dist <= radius_km:
                    in_zone.append(event)
        else:
            radius_km = None
            _LOGGER.warning("Zona %s no encontrada o sin geometría", self.zone_entity)

        latest = events[0] if events else None
        latest_in_zone = in_zone[0] if in_zone else None

        # Evento en el bus para eventos nuevos dentro de la zona. En la
        # primera actualización solo se marca lo visto, sin disparar nada.
        current_ids = {event.event_id for event in in_zone}
        if not self._first_update:
            for event in in_zone:
                if event.event_id not in self._seen_ids:
                    payload = event.as_dict()
                    payload["distance_km"] = round(distances[event.event_id], 1)
                    payload["zone_entity"] = self.zone_entity
                    payload["source"] = "ign"
                    self.hass.bus.async_fire(EVENT_NEW_EARTHQUAKE, payload)
                    # Aviso integrado (si hay destinos/luces): sin pausa
                    # entre eventos, cada réplica avisa. En segundo plano
                    # para no bloquear la actualización.
                    self.hass.async_create_task(
                        self.alerts.async_alert(event, distances[event.event_id])
                    )
        self._seen_ids = current_ids
        self._first_update = False

        return IgnData(
            events=events,
            latest=latest,
            latest_in_zone=latest_in_zone,
            events_in_zone=in_zone,
            zone_entity=self.zone_entity,
            zone_radius_km=radius_km,
            latest_distance_km=distances.get(latest.event_id) if latest else None,
            latest_in_zone_distance_km=(
                distances.get(latest_in_zone.event_id) if latest_in_zone else None
            ),
        )
