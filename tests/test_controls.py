"""Controles del dispositivo vinculados con Configurar (mismas options)."""

import json
import pathlib
import sys
import types

root = pathlib.Path(__file__).parents[1] / "custom_components/terremotos_espana"
package = types.ModuleType("terremotos_espana")
package.__path__ = [str(root)]
sys.modules["terremotos_espana"] = package

from terremotos_espana import const, controls  # noqa: E402

# Controles sobre las mismas claves que Configurar.
assert [c.key for c in controls.NUMBER_CONTROLS] == [
    const.CONF_ALERT_RADIUS_KM,
    const.CONF_SCAN_SECONDS,
    const.CONF_MIN_MAGNITUDE,
    const.CONF_ALERT_MIN_MAGNITUDE,
    const.CONF_QUIET_BYPASS_MAGNITUDE,
    const.CONF_TTS_REPETITIONS,
    const.CONF_LIGHT_SECONDS,
]
assert [c.key for c in controls.SWITCH_CONTROLS] == [
    const.CONF_ALERTS_ENABLED,
    const.CONF_PERSISTENT_NOTIFICATION,
    const.CONF_QUIET_ENABLED,
]
# Horario de silencio: horas inicio/fin también en Controles.
assert [c.key for c in controls.TIME_CONTROLS] == [
    const.CONF_QUIET_START,
    const.CONF_QUIET_END,
]
assert [c.default for c in controls.TIME_CONTROLS] == ["23:00:00", "07:00:00"]
radio = controls.NUMBER_CONTROLS[0]
assert (radio.minimum, radio.maximum, radio.unit, radio.slider) == (5, 500, "km", True)
# Interruptor general encendido por defecto; sin destinos no avisa
# (eso lo garantiza AlertManager.configured).
assert controls.SWITCH_CONTROLS[0].default is True

# Vinculación en ambos sentidos: una sola fuente, entry.options.
entry = types.SimpleNamespace(
    entry_id="abc",
    data={const.CONF_ALERT_RADIUS_KM: 80, const.CONF_QUIET_ENABLED: True},
    options={const.CONF_ALERT_RADIUS_KM: 120, "notify_targets": ["todos"]},
)
# Configurar -> control: options manda sobre data.
assert controls.option_value(entry, const.CONF_ALERT_RADIUS_KM, 80) == 120
assert controls.option_value(entry, const.CONF_QUIET_ENABLED, False) is True
# Control -> Configurar: guardar conserva el resto de opciones.
new = controls.updated_options(entry, const.CONF_ALERT_RADIUS_KM, 200)
assert new[const.CONF_ALERT_RADIUS_KM] == 200
assert new["notify_targets"] == ["todos"]

# Guardar desde un control marca el cambio para no recargar la entrada.
saved = {}
hass = types.SimpleNamespace(
    data={},
    config_entries=types.SimpleNamespace(
        async_update_entry=lambda e, options: saved.update(options)
    ),
)
controls.save_option(hass, entry, const.CONF_QUIET_ENABLED, False)
assert saved[const.CONF_QUIET_ENABLED] is False
assert controls.consume_control_update(hass, "abc") is True
assert controls.consume_control_update(hass, "abc") is False

# Sin entity_category: salen en Controles, no en Configuración.
for name in ("number.py", "switch.py", "time.py", "select.py"):
    assert "_attr_entity_category" not in (root / name).read_text()

# Nombres es/en para todos los controles.
for rel in ("strings.json", "translations/en.json", "translations/es.json"):
    data = json.loads((root / rel).read_text())
    for control in controls.NUMBER_CONTROLS:
        assert data["entity"]["number"][control.translation_key]["name"]
    for control in controls.SWITCH_CONTROLS:
        assert data["entity"]["switch"][control.translation_key]["name"]
    for control in controls.TIME_CONTROLS:
        assert data["entity"]["time"][control.translation_key]["name"]
    assert data["entity"]["select"][controls.ZONE_CONTROL.translation_key]["name"]
    assert data["options"]["step"]["init"]["data"]["alerts_enabled"]

print("test_controls OK")

# Dos magnitudes SEPARADAS, cada una vinculada consigo misma entre
# Controles y Configurar: pintar (sensores/mapa) y avisar.
mag_entry = types.SimpleNamespace(
    entry_id="mag",
    data={const.CONF_MIN_MAGNITUDE: 1.5, const.CONF_ALERT_MIN_MAGNITUDE: 3.0},
    options={},
)
assert controls.option_value(mag_entry, const.CONF_MIN_MAGNITUDE, 2.0) == 1.5
assert controls.option_value(mag_entry, const.CONF_ALERT_MIN_MAGNITUDE, 2.0) == 3.0
# Cambiar una NO toca la otra.
opts = controls.updated_options(mag_entry, const.CONF_MIN_MAGNITUDE, 1.0)
assert opts[const.CONF_MIN_MAGNITUDE] == 1.0
assert const.CONF_ALERT_MIN_MAGNITUDE not in opts
opts = controls.updated_options(mag_entry, const.CONF_ALERT_MIN_MAGNITUDE, 2.5)
assert opts[const.CONF_ALERT_MIN_MAGNITUDE] == 2.5
assert const.CONF_MIN_MAGNITUDE not in opts
saved.clear()
controls.save_option(hass, mag_entry, const.CONF_ALERT_MIN_MAGNITUDE, 4.0)
assert saved == {const.CONF_ALERT_MIN_MAGNITUDE: 4.0}
print("magnitudes separadas OK")

# Silencio desde/hasta: control Time <-> Configurar, mismo formato.
from datetime import time as _time  # noqa: E402

assert controls.parse_option_time("23:00:00", "07:00:00") == _time(23, 0)
assert controls.parse_option_time("06:30", "07:00:00") == _time(6, 30)
assert controls.parse_option_time(_time(22, 15), "07:00:00") == _time(22, 15)
assert controls.parse_option_time(None, "07:00:00") == _time(7, 0)
assert controls.parse_option_time("basura", "23:00:00") == _time(23, 0)
assert controls.format_option_time(_time(6, 30)) == "06:30:00"
quiet_entry = types.SimpleNamespace(
    entry_id="quiet",
    data={const.CONF_QUIET_START: "23:00:00", const.CONF_QUIET_END: "07:00:00"},
    options={const.CONF_QUIET_START: "22:30:00"},
)
# Configurar -> control: options manda.
assert controls.option_value(
    quiet_entry, const.CONF_QUIET_START, "23:00:00") == "22:30:00"
# Control -> Configurar: guarda "HH:MM:SS" sin tocar el resto.
saved.clear()
controls.save_option(hass, quiet_entry, const.CONF_QUIET_END,
                     controls.format_option_time(_time(8, 0)))
assert saved[const.CONF_QUIET_END] == "08:00:00"
assert saved[const.CONF_QUIET_START] == "22:30:00"
print("horario silencio en controles OK")

# Magnitud que ignora el silencio: control vinculado con Configurar.
bypass = next(c for c in controls.NUMBER_CONTROLS
              if c.key == const.CONF_QUIET_BYPASS_MAGNITUDE)
assert bypass.default == 5.1 and bypass.step == 0.1
assert controls.option_value(
    types.SimpleNamespace(data={}, options={const.CONF_QUIET_BYPASS_MAGNITUDE: 4.5}),
    const.CONF_QUIET_BYPASS_MAGNITUDE, bypass.default) == 4.5
saved.clear()
controls.save_option(hass, quiet_entry, const.CONF_QUIET_BYPASS_MAGNITUDE, 6.0)
assert saved[const.CONF_QUIET_BYPASS_MAGNITUDE] == 6.0
print("magnitud ignora silencio en controles OK")

# Zona: Select en Controles vinculado con Configurar, sin romper si
# no hay zonas o la guardada no existe.
assert controls.ZONE_CONTROL.key == const.CONF_ZONE_ENTITY
assert controls.zone_options([], "zone.zona_de_aviso_de_terremotos") == [
    "zone.zona_de_aviso_de_terremotos"]
assert controls.zone_options(
    ["zone.casa", "zone.trabajo"], "zone.casa") == ["zone.casa", "zone.trabajo"]
assert controls.zone_options(["zone.casa"], "zone.borrada") == [
    "zone.casa", "zone.borrada"]
saved.clear()
controls.save_option(hass, quiet_entry, const.CONF_ZONE_ENTITY, "zone.casa")
assert saved[const.CONF_ZONE_ENTITY] == "zone.casa"
print("zona en controles OK")

# Multiselecciones: interruptor por elemento <-> lista de Configurar.
list_entry = types.SimpleNamespace(
    entry_id="lists",
    data={const.CONF_SOURCES: ["ign", "emsc", "usgs"]},
    options={const.CONF_NOTIFY_TARGETS: ["todos"],
             const.CONF_TTS_TARGETS: ["mobile_app_tablet"],
             const.CONF_LIGHTS: ["light.salon"]},
)
# Fuentes: apagar una la quita; la última no se apaga.
opts = controls.updated_list_options(list_entry, const.CONF_SOURCES, "usgs", False)
assert opts[const.CONF_SOURCES] == ["ign", "emsc"]
one = types.SimpleNamespace(entry_id="one", data={}, options={
    const.CONF_SOURCES: ["ign"]})
assert controls.updated_list_options(
    one, const.CONF_SOURCES, "ign", False)[const.CONF_SOURCES] == ["ign"]
# Notify/TTS coherentes: TTS on añade notify; notify off quita TTS.
opts = controls.updated_list_options(
    list_entry, const.CONF_TTS_TARGETS, "mobile_app_tablet", True)
assert "mobile_app_tablet" in opts[const.CONF_NOTIFY_TARGETS]
assert "todos" in opts[const.CONF_NOTIFY_TARGETS]
opts = controls.updated_list_options(
    list_entry, const.CONF_NOTIFY_TARGETS, "mobile_app_tablet", False)
assert opts[const.CONF_TTS_TARGETS] == []
# Luces: toggle sin duplicados y conservando el resto.
opts = controls.updated_list_options(list_entry, const.CONF_LIGHTS, "light.salon", True)
assert opts[const.CONF_LIGHTS] == ["light.salon"]
opts = controls.updated_list_options(list_entry, const.CONF_LIGHTS, "light.salon", False)
assert opts[const.CONF_LIGHTS] == []
assert controls.MANY_ITEMS == 8
assert set(controls.LIST_CONTROLS) == {
    const.CONF_SOURCES, const.CONF_NOTIFY_TARGETS,
    const.CONF_TTS_TARGETS, const.CONF_LIGHTS}
print("multiselecciones en controles OK")
