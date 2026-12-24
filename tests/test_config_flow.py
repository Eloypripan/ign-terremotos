"""Configurar no debe romperse: suggested/defaults JSON-serializables.

Regresión v.18: un set en suggested_value hacía que HA devolviera
500 TypeError: Object of type set is not JSON serializable.
"""

import importlib
import json
import pathlib
import sys
import types

# Stubs mínimos de voluptuous y Home Assistant (sin instalar HA).
vol = types.ModuleType("voluptuous")


class _Marker:
    def __init__(self, key, default=None):
        self.key = key
        self.default = default

    def __hash__(self):
        return hash(self.key)


vol.Required = _Marker
vol.Optional = _Marker
vol.Schema = lambda schema: schema
sys.modules["voluptuous"] = vol

ha = types.ModuleType("homeassistant")
ha.__path__ = []
config_entries = types.ModuleType("homeassistant.config_entries")
class _Flow:
    def __init_subclass__(cls, **kwargs):
        pass


config_entries.ConfigFlow = _Flow
config_entries.OptionsFlow = _Flow
core = types.ModuleType("homeassistant.core")
core.HomeAssistant = object
core.callback = lambda fn: fn
helpers = types.ModuleType("homeassistant.helpers")
helpers.__path__ = []
selector = types.ModuleType("homeassistant.helpers.selector")


class _Any:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs


for _name in (
    "NumberSelector", "EntitySelector", "SelectSelector",
    "BooleanSelector", "TimeSelector",
):
    setattr(selector, _name, _Any)
# Los *Config de HA son TypedDict: dict con las claves pasadas.
for _name in ("NumberSelectorConfig", "EntitySelectorConfig", "SelectSelectorConfig"):
    setattr(selector, _name, lambda **kwargs: dict(kwargs))
selector.SelectOptionDict = lambda **kwargs: kwargs
selector.NumberSelectorMode = types.SimpleNamespace(BOX="box", SLIDER="slider")
selector.SelectSelectorMode = types.SimpleNamespace(LIST="list", DROPDOWN="dropdown")
sys.modules.update({
    "homeassistant": ha,
    "homeassistant.config_entries": config_entries,
    "homeassistant.core": core,
    "homeassistant.helpers": helpers,
    "homeassistant.helpers.selector": selector,
})

root = pathlib.Path(__file__).parents[1] / "custom_components/terremotos_espana"
package = types.ModuleType("terremotos_espana")
package.__path__ = [str(root)]
sys.modules["terremotos_espana"] = package
flow = importlib.import_module("terremotos_espana.config_flow")

# Defaults tal cual podrían venir guardados: sets y tuplas incluidos.
defaults = {
    "sources": {"ign", "emsc", "usgs"},
    "notify_targets": {"todos"},
    "tts_targets": ("mobile_app_tablet",),
    "lights": {"light.salon"},
}
schema = flow._options_schema(None, defaults)
suggested = {marker.key: marker.default for marker in schema}
json.dumps(suggested)  # no debe lanzar TypeError
for key in ("sources", "notify_targets", "tts_targets", "lights"):
    assert isinstance(suggested[key], list), (key, suggested[key])
assert suggested["sources"] == ["emsc", "ign", "usgs"]
assert suggested["tts_targets"] == ["mobile_app_tablet"]

# Sin defaults guardados: DEFAULT_SOURCES también sale como list.
base = flow._base_schema({})
json.dumps({marker.key: marker.default for marker in base})
assert isinstance(
    next(m.default for m in base if m.key == "sources"), list
)

print("config_flow OK", suggested)

# Radio de aviso: presente en Configurar, default 80 km sin zona y
# el radio actual de la zona (79,78 -> 80) cuando HA la conoce.
assert suggested["alert_radius_km"] == 80
class _State:
    attributes = {"radius": 79780}
fake_hass = types.SimpleNamespace(
    states=types.SimpleNamespace(get=lambda entity: _State()),
    services=types.SimpleNamespace(async_services=lambda: {}),
)
schema2 = flow._options_schema(fake_hass, {})
suggested2 = {marker.key: marker.default for marker in schema2}
assert suggested2["alert_radius_km"] == 80, suggested2
json.dumps(suggested2)
print("alert_radius_km OK", suggested2["alert_radius_km"])


# Regresión 400 en Configurar (.13): serializar el schema como HA
# valida cada selector con su CONFIG_SCHEMA; en number,
# unit_of_measurement debe ser str si la clave está presente.
# Pasarlo como None rompía la serialización -> 400 sin traceback.
for marker, sel in schema2.items():
    config = sel.args[0] if getattr(sel, "args", None) else {}
    if isinstance(config, dict) and "unit_of_measurement" in config:
        assert isinstance(config["unit_of_measurement"], str), (marker.key, config)
# Y el radio sí lleva su unidad.
radius_sel = next(sel for m, sel in schema2.items() if m.key == "alert_radius_km")
assert radius_sel.args[0]["unit_of_measurement"] == "km"
print("selector serialize OK (sin unit_of_measurement=None)")

# Dos magnitudes separadas en Configurar: pintar y avisar, cada una
# con su valor (no se igualan entre sí).
schema3 = flow._options_schema(None, {
    "min_magnitude": 1.5, "alert_min_magnitude": 3.0,
    "quiet_start": "22:30:00", "quiet_end": "08:00:00"})
suggested3 = {marker.key: marker.default for marker in schema3}
assert suggested3["min_magnitude"] == 1.5
assert suggested3["alert_min_magnitude"] == 3.0
assert suggested3["quiet_start"] == "22:30:00"
assert suggested3["quiet_end"] == "08:00:00"
print("magnitudes separadas y silencio en Configurar OK")
