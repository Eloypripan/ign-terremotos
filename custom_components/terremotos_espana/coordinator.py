"""Coordinador de datos de Terremotos España."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .alerts import AlertManager
from .api import (
    Earthquake,
    async_fetch_emsc,
    async_fetch_events,
    async_fetch_usgs,
    dedupe_events,
    distance_km,
    same_event,
)
from .const import (
    ALL_SOURCES,
    CONF_ALERT_RADIUS_KM,
    CONF_MIN_MAGNITUDE,
    CONF_SOURCES,
    DEFAULT_SOURCES,
    QUERY_MIN_RADIUS_KM,
    SOURCE_EMSC,
    SOURCE_IGN,
    SOURCE_USGS,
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
class TerremotosEspanaData:
    """Datos calculados para las entidades."""

    events: list[Earthquake]
    latest: Earthquake | None
    latest_in_zone: Earthquake | None
    events_in_zone: list[Earthquake]
    zone_entity: str
    zone_radius_km: float | None
    latest_distance_km: float | None
    latest_in_zone_distance_km: float | None


class TerremotosEspanaCoordinator(DataUpdateCoordinator[TerremotosEspanaData]):
    """Consulta el IGN y calcula qué eventos caen en la zona elegida."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.alerts = AlertManager(hass, entry)
        # Representantes ya vistos en zona (para no repetir el mismo
        # terremoto cuando lo publica otra fuente más tarde).
        self._seen_events: list[Earthquake] = []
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

    def apply_scan_interval(self) -> None:
        """Relee el intervalo (segundos) tras cambiarlo en Controles."""
        seconds = self.entry.options.get(
            CONF_SCAN_SECONDS,
            self.entry.data.get(CONF_SCAN_SECONDS, DEFAULT_SCAN_SECONDS),
        )
        try:
            seconds = int(seconds)
        except (TypeError, ValueError):
            seconds = DEFAULT_SCAN_SECONDS
        self.update_interval = timedelta(seconds=max(30, seconds))

    @property
    def zone_entity(self) -> str:
        return self.entry.options.get(
            CONF_ZONE_ENTITY, self.entry.data.get(CONF_ZONE_ENTITY, DEFAULT_ZONE_ENTITY)
        )

    @property
    def sources(self) -> list[str]:
        chosen = self.entry.options.get(
            CONF_SOURCES, self.entry.data.get(CONF_SOURCES, DEFAULT_SOURCES)
        )
        valid = [source for source in (chosen or []) if source in ALL_SOURCES]
        return valid or [SOURCE_IGN]

    @property
    def min_magnitude(self) -> float:
        # Magnitud mínima PARA PINTAR (sensores/mapa), separada de la
        # de avisar.
        return float(
            self.entry.options.get(
                CONF_MIN_MAGNITUDE,
                self.entry.data.get(CONF_MIN_MAGNITUDE, DEFAULT_MIN_MAGNITUDE),
            )
        )

    @property
    def alert_radius_km(self) -> float | None:
        """Radio de aviso configurado (km), o None si no se ha fijado."""
        value = self.entry.options.get(
            CONF_ALERT_RADIUS_KM, self.entry.data.get(CONF_ALERT_RADIUS_KM)
        )
        try:
            return float(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    def _zone_geometry(self) -> tuple[float, float, float] | None:
        """Centro de la zona + radio de aviso efectivo.

        El radio configurado en Configurar manda sobre el de la zona HA
        (la zona no se modifica); sin configurar, el de la zona.
        """
        state = self.hass.states.get(self.zone_entity)
        if state is None:
            return None
        try:
            latitude = float(state.attributes["latitude"])
            longitude = float(state.attributes["longitude"])
            zone_radius_km = float(state.attributes["radius"]) / 1000
        except (KeyError, TypeError, ValueError):
            return None
        radius_km = self.alert_radius_km or zone_radius_km
        return latitude, longitude, radius_km

    async def _async_fetch_all(self, geometry) -> list[Earthquake]:
        """Consulta las fuentes elegidas; si una falla, siguen las demás."""
        session = async_get_clientsession(self.hass)
        sources = self.sources
        # Sin geometría de zona, EMSC/USGS no tienen centro: solo IGN.
        if geometry is not None:
            zone_lat, zone_lon, radius_km = geometry
            query_radius = max(radius_km, QUERY_MIN_RADIUS_KM)
        jobs: dict[str, object] = {}
        if SOURCE_IGN in sources:
            jobs[SOURCE_IGN] = async_fetch_events(session)
        if geometry is not None and SOURCE_EMSC in sources:
            jobs[SOURCE_EMSC] = async_fetch_emsc(
                session, zone_lat, zone_lon, query_radius, self.min_magnitude
            )
        if geometry is not None and SOURCE_USGS in sources:
            jobs[SOURCE_USGS] = async_fetch_usgs(
                session, zone_lat, zone_lon, query_radius, self.min_magnitude
            )
        results = await asyncio.gather(*jobs.values(), return_exceptions=True)
        merged: list[Earthquake] = []
        errors: dict[str, Exception] = {}
        # Orden de conservación al deduplicar: primero las fuentes en
        # tiempo real (EMSC, USGS) y después el IGN, que publica con
        # más retraso. La primera llegada es la que avisa.
        by_source: dict[str, list[Earthquake]] = {}
        for source, result in zip(jobs, results):
            if isinstance(result, Exception):
                errors[source] = result
                _LOGGER.warning("Fuente %s falló: %s", source, result)
            else:
                by_source[source] = result
        if not by_source:
            raise UpdateFailed(
                "Ninguna fuente respondió: "
                + "; ".join(f"{src}: {err}" for src, err in errors.items())
            )
        for source in (SOURCE_EMSC, SOURCE_USGS, SOURCE_IGN):
            merged.extend(by_source.get(source, []))
        return dedupe_events(merged)

    async def _async_update_data(self) -> TerremotosEspanaData:
        geometry = self._zone_geometry()
        events = await self._async_fetch_all(geometry)
        events = [event for event in events if event.magnitude >= self.min_magnitude]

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
        if not self._first_update:
            for event in in_zone:
                # Nuevo si no es el mismo terremoto ya visto (de esta u
                # otra fuente). Réplicas distintas sí avisan, sin pausa.
                if not any(same_event(event, seen) for seen in self._seen_events):
                    payload = event.as_dict()
                    payload["distance_km"] = round(distances[event.event_id], 1)
                    payload["zone_entity"] = self.zone_entity
                    self.hass.bus.async_fire(EVENT_NEW_EARTHQUAKE, payload)
                    # Aviso integrado (si hay destinos/luces): sin pausa
                    # entre eventos, cada réplica avisa. En segundo plano
                    # para no bloquear la actualización.
                    self.hass.async_create_task(
                        self.alerts.async_alert(event, distances[event.event_id])
                    )
        # Recuerda lo visto en zona (poda >2 días) para deduplicar
        # entre fuentes en consultas siguientes.
        cutoff = datetime.now(timezone.utc) - timedelta(days=2)
        known = [e for e in self._seen_events if e.occurred_at >= cutoff]
        for event in in_zone:
            if not any(same_event(event, other) for other in known):
                known.append(event)
        self._seen_events = known
        self._first_update = False

        return TerremotosEspanaData(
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
