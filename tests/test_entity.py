"""Un solo dispositivo: identifier Marketplace/HACS + propio."""

import importlib
import pathlib
import sys
import types

# Stubs mínimos de Home Assistant (sin instalar HA).
ha = types.ModuleType("homeassistant")
ha.__path__ = []
helpers = types.ModuleType("homeassistant.helpers")
helpers.__path__ = []
device_registry = types.ModuleType("homeassistant.helpers.device_registry")
device_registry.DeviceInfo = lambda **kwargs: dict(kwargs)
device_registry.async_get = lambda hass: hass.registry
update_coordinator = types.ModuleType(
    "homeassistant.helpers.update_coordinator"
)


class _CoordinatorEntity:
    def __init__(self, coordinator):
        self.coordinator = coordinator

    def __class_getitem__(cls, item):
        return cls


update_coordinator.CoordinatorEntity = _CoordinatorEntity
sys.modules.update({
    "homeassistant": ha,
    "homeassistant.helpers": helpers,
    "homeassistant.helpers.device_registry": device_registry,
    "homeassistant.helpers.update_coordinator": update_coordinator,
})

root = pathlib.Path(__file__).parents[1] / "custom_components/terremotos_espana"
package = types.ModuleType("terremotos_espana")
package.__path__ = [str(root)]
sys.modules["terremotos_espana"] = package
# Evitar importar el coordinador real (aiohttp, alertas...).
coordinator_stub = types.ModuleType("terremotos_espana.coordinator")
coordinator_stub.TerremotosEspanaCoordinator = object
sys.modules["terremotos_espana.coordinator"] = coordinator_stub

entity = importlib.import_module("terremotos_espana.entity")


def device(name, identifiers, name_by_user=None):
    return types.SimpleNamespace(
        name=name, name_by_user=name_by_user, identifiers=identifiers
    )


# Caso real de Eloy: dispositivo Marketplace + el propio.
devices = [
    device("Terremotos España", {("marketplace", "1507575764")}),
    device("Terremotos España", {("terremotos_espana", "abc123")}),
    device("Otra cosa", {("marketplace", "999")}),
]
assert entity.store_identifiers(devices) == {("marketplace", "1507575764")}

# HACS clásico también vale; nombre puesto por el usuario también.
assert entity.store_identifiers(
    [device(None, {("hacs", "42")}, name_by_user="Terremotos España")]
) == {("hacs", "42")}

# Nombre anterior de la tienda (sin refrescar) también vale.
assert entity.store_identifiers(
    [device("IGN Terremotos", {("marketplace", "1507575764")})]
) == {("marketplace", "1507575764")}

# Sin dispositivo de tienda: vacío, funciona como hasta ahora.
assert entity.store_identifiers(devices[1:]) == set()
assert entity.store_identifiers([]) == set()

# DeviceInfo completo: ambos identifiers, Seismology manda.
# Como en HA 2026.12: iterar devices da las entradas y usarlo como
# mapping (.values()) está deprecado; si el código vuelve a eso, peta.
class _Devices:
    def __iter__(self):
        return iter(devices)

    def values(self):
        raise AssertionError("devices.values() está deprecado")


registry = types.SimpleNamespace(devices=_Devices())
coordinator = types.SimpleNamespace(
    entry=types.SimpleNamespace(entry_id="abc123"),
    hass=types.SimpleNamespace(registry=registry),
)
info = entity._device_info(coordinator)
assert info["identifiers"] == {
    ("terremotos_espana", "abc123"),
    ("marketplace", "1507575764"),
}, info
assert info["manufacturer"] == "Eloypripan"
assert info["model"] == "Seismology"
assert info["name"] == "Terremotos España"

# Sin registro accesible: solo el identifier propio, sin romper.
coordinator.hass = None
info = entity._device_info(coordinator)
assert info["identifiers"] == {("terremotos_espana", "abc123")}, info

assert entity.entity_name("ultimo_terremoto", "es") == "Terremotos Último terremoto"
assert entity.entity_name("radio_aviso", "es") == "Radio de aviso"
assert "España" not in entity.entity_name("ultimo_terremoto", "es")
assert "IGN" not in entity.entity_name("ultimo_terremoto", "es")
print("entity OK", info)
