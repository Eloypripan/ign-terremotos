"""Radio de aviso vinculado con el radio real de la zona HA."""

import asyncio
import pathlib
import sys
import types

root = pathlib.Path(__file__).parents[1] / "custom_components/terremotos_espana"
package = types.ModuleType("terremotos_espana")
package.__path__ = [str(root)]
sys.modules["terremotos_espana"] = package

from terremotos_espana import const, zone_radius  # noqa: E402


class Collection:
    """Stub de DictStorageCollection de zone: fusiona el cambio."""

    def __init__(self, items):
        self.data = {i["id"]: dict(i) for i in items}
        self.updates = []

    async def async_update_item(self, item_id, update):
        self.updates.append((item_id, dict(update)))
        self.data[item_id] = {**self.data[item_id], **update}
        return self.data[item_id]


zone_item = {
    "id": "abc123",
    "name": "Zona de aviso de terremotos",
    "latitude": 37.17,
    "longitude": -3.6,
    "radius": 79780,
    "passive": True,
    "icon": "mdi:earth",
}
collection = Collection([zone_item])
state = types.SimpleNamespace(
    entity_id="zone.zona_de_aviso_de_terremotos",
    attributes={"radius": 79780, "friendly_name": "Zona de aviso de terremotos"},
)
hass = types.SimpleNamespace(
    data={"zone": types.SimpleNamespace(storage_collection=collection)},
    states=types.SimpleNamespace(
        get=lambda e: state if e == state.entity_id else None
    ),
    entity_registry=types.SimpleNamespace(
        async_get=lambda e: types.SimpleNamespace(unique_id="abc123")
    ),
)
entry = types.SimpleNamespace(
    entry_id="e1", data={}, options={const.CONF_ALERT_RADIUS_KM: 80}
)

# Cambiar el radio de aviso modifica solo radius de la zona real.
assert asyncio.run(
    zone_radius.async_set_zone_radius(hass, entry, state.entity_id, 120)
)
assert collection.updates == [("abc123", {"radius": 120000})]
item = collection.data["abc123"]
assert item["radius"] == 120000
assert (item["latitude"], item["longitude"], item["passive"], item["icon"]) == (
    37.17,
    -3.6,
    True,
    "mdi:earth",
)
# Mismo valor: no se escribe otra vez.
assert asyncio.run(
    zone_radius.async_set_zone_radius(hass, entry, state.entity_id, 120)
)
assert len(collection.updates) == 1

# Eco de nuestra escritura: no se trata como cambio externo.
assert zone_radius.external_radius_option(hass, entry, state.entity_id, 120000) is None
# Opción ya igual redondeada: la zona conserva su radio exacto.
entry.options[const.CONF_ALERT_RADIUS_KM] = 80
hass.data[const.DOMAIN] = {}
assert zone_radius.external_radius_option(hass, entry, state.entity_id, 79780) is None
# Cambio externo en Ajustes -> Zonas: se refleja en la opción.
assert zone_radius.external_radius_option(hass, entry, state.entity_id, 150000) == 150

# Sin unique_id en el registro: se encuentra por nombre.
hass.entity_registry = types.SimpleNamespace(async_get=lambda e: None)
assert zone_radius.find_zone_item(hass, state.entity_id)["id"] == "abc123"
# Layout antiguo: hass.data["zone"] es la propia colección.
hass.data["zone"] = collection
assert zone_radius.find_zone_item(hass, state.entity_id)["id"] == "abc123"
# Zona inexistente: no rompe, devuelve False.
assert not asyncio.run(
    zone_radius.async_set_zone_radius(hass, entry, "zone.no_existe", 100)
)
print("test_zone_radius OK")
