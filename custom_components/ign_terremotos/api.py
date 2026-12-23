"""Cliente y parser del GeoRSS de sismología del IGN."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from xml.etree import ElementTree

import aiohttp

from .const import FEED_URL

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
        event_id = id_match.group(1) if id_match else (guid or f"{occurred.isoformat()}-{latitude}-{longitude}")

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
