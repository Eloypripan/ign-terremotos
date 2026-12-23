"""Clientes y parsers multi-fuente: IGN (GeoRSS), EMSC y USGS (FDSN GeoJSON)."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree

import aiohttp

from .const import EMSC_URL, FEED_URL, QUERY_WINDOW_SECONDS, USGS_URL

_DESCRIPTION_RE = re.compile(
    r"magnitud\s+(?P<magnitude>[\d.,]+)\s+en\s+(?P<place>.+?)\s+en la fecha\s+"
    r"(?P<date>\d{2}/\d{2}/\d{4})\s+(?P<time>\d{1,2}:\d{2}:\d{2})",
    re.IGNORECASE,
)
_EVENT_ID_RE = re.compile(r"evid=([A-Za-z0-9_-]+)")


@dataclass(frozen=True)
class Earthquake:
    """Un terremoto del feed del IGN."""

    event_id: str
    magnitude: float
    place: str
    latitude: float
    longitude: float
    occurred_at: datetime
    url: str | None = None
    title: str | None = None
    source: str = "ign"
    depth_km: float | None = None

    def as_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "magnitude": self.magnitude,
            "place": self.place,
            # En español a propósito: con latitude/longitude el panel
            # Mapa pinta estas entidades y duplica cada terremoto.
            "latitud": self.latitude,
            "longitud": self.longitude,
            "occurred_at": self.occurred_at.isoformat(),
            "url": self.url,
            "source": self.source,
            "depth_km": self.depth_km,
        }


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(item: ElementTree.Element, name: str) -> str | None:
    for child in item:
        if _local_name(child.tag) == name and child.text:
            return child.text.strip()
    return None


def parse_feed(xml_text: str) -> list[Earthquake]:
    """Parsea el GeoRSS del IGN. Lanza ValueError si el XML no es válido."""
    try:
        root = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError as err:
        raise ValueError("Respuesta del IGN no válida") from err

    events: list[Earthquake] = []
    for item in root.iter():
        if _local_name(item.tag) != "item":
            continue
        description = _child_text(item, "description") or ""
        link = _child_text(item, "link")
        guid = _child_text(item, "guid")
        title = _child_text(item, "title")
        point = _child_text(item, "point")

        match = _DESCRIPTION_RE.search(description)
        if not match:
            continue
        try:
            magnitude = float(match.group("magnitude").replace(",", "."))
            occurred = datetime.strptime(
                f"{match.group('date')} {match.group('time')}", "%d/%m/%Y %H:%M:%S"
            ).replace(tzinfo=timezone.utc)
        except ValueError:
            continue

        latitude = longitude = None
        if point:
            parts = point.replace(",", " ").split()
            if len(parts) >= 2:
                try:
                    latitude, longitude = float(parts[0]), float(parts[1])
                except ValueError:
                    latitude = longitude = None
        if latitude is None:
            coords = re.search(r"localización:\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)", description)
            if not coords:
                continue
            latitude, longitude = float(coords.group(1)), float(coords.group(2))

        id_match = _EVENT_ID_RE.search(link or guid or "")
        raw_id = id_match.group(1) if id_match else (guid or f"{occurred.isoformat()}-{latitude}-{longitude}")
        event_id = f"ign:{raw_id}"

        events.append(
            Earthquake(
                event_id=event_id,
                magnitude=magnitude,
                place=" ".join(match.group("place").split()),
                latitude=latitude,
                longitude=longitude,
                occurred_at=occurred,
                url=link,
                title=title,
            )
        )

    events.sort(key=lambda event: event.occurred_at, reverse=True)
    return events


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distancia haversine en km."""
    radius = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


async def async_fetch_events(session: aiohttp.ClientSession) -> list[Earthquake]:
    """Descarga y parsea el feed actual del IGN."""
    timeout = aiohttp.ClientTimeout(total=30)
    async with session.get(FEED_URL, timeout=timeout) as response:
        response.raise_for_status()
        text = await response.text()
    return parse_feed(text)


# --- EMSC SeismicPortal y USGS: FDSN GeoJSON -----------------------------

def _parse_time(value) -> datetime | None:
    """ISO-8601 (EMSC) o epoch en ms (USGS) a datetime UTC."""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
        except ValueError:
            return None
    return None


def parse_geojson(data: dict, source: str) -> list[Earthquake]:
    """Normaliza un FeatureCollection FDSN (EMSC o USGS) a Earthquake."""
    events: list[Earthquake] = []
    for feature in (data or {}).get("features") or []:
        props = feature.get("properties") or {}
        coords = (feature.get("geometry") or {}).get("coordinates") or []
        if len(coords) < 2:
            continue
        magnitude = props.get("mag")
        occurred = _parse_time(props.get("time"))
        if magnitude is None or occurred is None:
            continue
        try:
            longitude, latitude = float(coords[0]), float(coords[1])
            magnitude = float(magnitude)
        except (TypeError, ValueError):
            continue
        depth = None
        if len(coords) >= 3 and coords[2] is not None:
            # EMSC da profundidad negativa en geometry y positiva en
            # properties.depth; USGS positiva en geometry.
            depth = abs(float(coords[2]))
        if props.get("depth") is not None:
            depth = abs(float(props["depth"]))
        place = (
            props.get("flynn_region") or props.get("place") or props.get("title") or ""
        ).strip() or "zona desconocida"
        raw_id = feature.get("id") or props.get("unid") or props.get("code") or (
            f"{occurred.isoformat()}-{latitude}-{longitude}"
        )
        url = props.get("url")
        if source == "emsc" and not url:
            url = f"https://www.seismicportal.eu/eventdetails.html?unid={raw_id}"
        events.append(
            Earthquake(
                event_id=f"{source}:{raw_id}",
                magnitude=magnitude,
                place=place,
                latitude=latitude,
                longitude=longitude,
                occurred_at=occurred,
                url=url,
                title=props.get("title"),
                source=source,
                depth_km=depth,
            )
        )
    events.sort(key=lambda event: event.occurred_at, reverse=True)
    return events


# --- Deduplicación entre fuentes ------------------------------------------
# Mismo terremoto visto por varias fuentes: hora parecida, sitio parecido
# y magnitud parecida. Las réplicas reales difieren en hora o sitio y
# pasan como eventos distintos (sin pausa entre avisos).
DEDUP_MAX_SECONDS = 120
DEDUP_MAX_DISTANCE_KM = 50
DEDUP_MAX_MAGNITUDE_DIFF = 0.6


def same_event(a: Earthquake, b: Earthquake) -> bool:
    """True si a y b parecen el mismo terremoto de fuentes distintas."""
    if a.event_id == b.event_id:
        return True
    if abs((a.occurred_at - b.occurred_at).total_seconds()) > DEDUP_MAX_SECONDS:
        return False
    if abs(a.magnitude - b.magnitude) > DEDUP_MAX_MAGNITUDE_DIFF:
        return False
    return (
        distance_km(a.latitude, a.longitude, b.latitude, b.longitude)
        <= DEDUP_MAX_DISTANCE_KM
    )


def dedupe_events(events: list[Earthquake]) -> list[Earthquake]:
    """Quita duplicados entre fuentes conservando la primera llegada.

    El orden de entrada manda: quien llama pone primero la fuente que
    quiere conservar (la más rápida). Resultado ordenado por fecha desc.
    """
    kept: list[Earthquake] = []
    for event in events:
        if not any(same_event(event, other) for other in kept):
            kept.append(event)
    kept.sort(key=lambda event: event.occurred_at, reverse=True)
    return kept


async def _async_fetch_json(session, url, params) -> dict:
    timeout = aiohttp.ClientTimeout(total=30)
    async with session.get(url, params=params, timeout=timeout) as response:
        response.raise_for_status()
        return await response.json(content_type=None)


def _window_start(now: datetime | None = None) -> datetime:
    return (now or datetime.now(timezone.utc)) - timedelta(seconds=QUERY_WINDOW_SECONDS)


async def async_fetch_emsc(session, latitude, longitude, radius_km, min_magnitude):
    """EMSC SeismicPortal: FDSN, radio en grados (maxradius)."""
    params = {
        "format": "json",
        "start": _window_start().strftime("%Y-%m-%dT%H:%M:%S"),
        "minmag": min_magnitude,
        "lat": latitude,
        "lon": longitude,
        # 1 grado ≈ 111 km; un poco de margen, el filtro fino es local.
        "maxradius": max(0.1, radius_km / 111.0),
        "limit": 200,
        "orderby": "time",
    }
    return parse_geojson(await _async_fetch_json(session, EMSC_URL, params), "emsc")


async def async_fetch_usgs(session, latitude, longitude, radius_km, min_magnitude):
    """USGS: FDSN GeoJSON, radio en km (maxradiuskm)."""
    params = {
        "format": "geojson",
        "starttime": _window_start().strftime("%Y-%m-%dT%H:%M:%S"),
        "minmagnitude": min_magnitude,
        "latitude": latitude,
        "longitude": longitude,
        "maxradiuskm": radius_km,
        "limit": 200,
        "orderby": "time",
    }
    return parse_geojson(await _async_fetch_json(session, USGS_URL, params), "usgs")
