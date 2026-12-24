"""Radio de aviso vinculado con el radio real de la zona HA.

No hay API pública en HA para cambiar el radio de una zona: la
interfaz usa la colección interna de almacenamiento del componente
``zone`` (``hass.data["zone"].storage_collection``, un
``DictStorageCollection``; en versiones antiguas ``hass.data["zone"]``
era la propia colección). Es la misma vía que ya usa esta
integración para crear la zona si falta
(``async_create_item``). Aquí se usa ``async_update_item`` con solo
``{"radius": metros}``: la colección fusiona el cambio sobre el
elemento guardado, así centro, nombre, icono y pasiva quedan
intactos, y HA persiste y republica la entidad zone.* él solo.
Nunca se edita ``.storage`` a mano.

Vinculación en ambos sentidos, sin bucles:
- Cambiar «Radio de aviso» en Controles o Configurar actualiza el
  radio real de la zona elegida (y se anota el valor escrito para
  reconocer el eco del cambio de estado).
- Cambiar el radio de la zona en HA (Ajustes → Zonas) se refleja
  en la opción, y por tanto en Controles y Configurar.
- Al arrancar no se fuerza nada: si la opción dice 80 km y la zona
  79,78 km, la zona conserva su radio exacto hasta que se cambie
  uno de los dos.
- Cambiar de zona no redimensiona la nueva: se adopta su radio.
"""

from __future__ import annotations

import logging
import re
import unicodedata

from .const import CONF_ALERT_RADIUS_KM, CONF_ZONE_ENTITY, DEFAULT_ZONE_ENTITY, DOMAIN

_LOGGER = logging.getLogger(__name__)

# Último radio (m) escrito por nosotros por entrada, para no
# tratar el eco state_changed como un cambio externo.
_ECHO_KEY = "_zone_radius_written"


def _collection(hass):
    data = hass.data.get("zone")
    collection = getattr(data, "storage_collection", data)
    if collection is None or not hasattr(collection, "async_update_item"):
        return None
    return collection


def _items(collection) -> list[dict]:
    items = getattr(collection, "data", None)
    if isinstance(items, dict):
        return [dict(item) for item in items.values()]
    async_items = getattr(collection, "async_items", None)
    if async_items is not None:
        try:
            return [dict(item) for item in async_items()]
        except TypeError:
            pass
    return []


def _slug(name: str) -> str:
    text = unicodedata.normalize("NFKD", str(name))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _unique_id(hass, zone_entity: str):
    registry = getattr(hass, "entity_registry", None)
    if registry is None:
        try:
            from homeassistant.helpers import entity_registry as er

            registry = er.async_get(hass)
        except Exception:  # noqa: BLE001 - sin registro se busca por nombre
            return None
    entry = registry.async_get(zone_entity)
    return getattr(entry, "unique_id", None)


def find_zone_item(hass, zone_entity: str) -> dict | None:
    """Elemento guardado de la zona, por unique_id o por nombre."""
    collection = _collection(hass)
    if collection is None:
        return None
    items = _items(collection)
    unique_id = _unique_id(hass, zone_entity)
    if unique_id:
        for item in items:
            if str(item.get("id")) == str(unique_id):
                return item
    state = hass.states.get(zone_entity)
    friendly = (
        state.attributes.get("friendly_name") if state is not None else None
    )
    object_id = zone_entity.split(".", 1)[-1]
    for item in items:
        if friendly and item.get("name") == friendly:
            return item
        if _slug(item.get("name", "")) == object_id:
            return item
    return None


def zone_radius_km(hass, zone_entity: str) -> float | None:
    """Radio actual de la zona en km, desde su estado."""
    state = hass.states.get(zone_entity)
    if state is None:
        return None
    try:
        return float(state.attributes["radius"]) / 1000
    except (KeyError, TypeError, ValueError):
        return None


async def async_set_zone_radius(
    hass, entry, zone_entity: str, radius_km: float
) -> bool:
    """Pone el radio real de la zona; solo cambia ``radius``."""
    collection = _collection(hass)
    item = find_zone_item(hass, zone_entity)
    if collection is None or item is None:
        _LOGGER.warning(
            "No se pudo actualizar el radio de %s: zona no encontrada "
            "en la colección interna de zonas",
            zone_entity,
        )
        return False
    radius_m = int(round(float(radius_km) * 1000))
    if item.get("radius") == radius_m:
        return True
    # Anotar antes de escribir: el state_changed resultante es eco.
    hass.data.setdefault(DOMAIN, {}).setdefault(_ECHO_KEY, {})[
        entry.entry_id
    ] = radius_m
    await collection.async_update_item(item["id"], {"radius": radius_m})
    return True


def is_own_echo(hass, entry_id: str, radius_m: float) -> bool:
    written = hass.data.get(DOMAIN, {}).get(_ECHO_KEY, {})
    return written.get(entry_id) == int(round(radius_m))


def external_radius_option(hass, entry, zone_entity: str, radius_m):
    """Km a guardar si el cambio de zona viene de fuera, o None.

    None si es el eco de nuestra escritura o si la opción ya dice
    ese radio redondeado (la zona conserva su valor exacto).
    """
    try:
        radius_m = float(radius_m)
    except (TypeError, ValueError):
        return None
    if is_own_echo(hass, entry.entry_id, radius_m):
        return None
    radius_km = int(round(radius_m / 1000))
    current = entry.options.get(
        CONF_ALERT_RADIUS_KM, entry.data.get(CONF_ALERT_RADIUS_KM)
    )
    if current is not None and int(round(float(current))) == radius_km:
        return None
    return radius_km


def configured_zone(entry) -> str:
    return str(
        entry.options.get(
            CONF_ZONE_ENTITY, entry.data.get(CONF_ZONE_ENTITY, DEFAULT_ZONE_ENTITY)
        )
    )
