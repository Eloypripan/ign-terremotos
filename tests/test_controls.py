"""Controles del dispositivo vinculados con Configurar (mismas options)."""

import json
import pathlib
import sys
import types

root = pathlib.Path(__file__).parents[1] / "custom_components/ign_terremotos"
package = types.ModuleType("ign_terremotos")
package.__path__ = [str(root)]
sys.modules["ign_terremotos"] = package

from ign_terremotos import const, controls  # noqa: E402

# Los 7 controles pedidos, sobre las mismas claves que Configurar.
assert [c.key for c in controls.NUMBER_CONTROLS] == [
    const.CONF_ALERT_RADIUS_KM,
    const.CONF_ALERT_MIN_MAGNITUDE,
    const.CONF_TTS_REPETITIONS,
    const.CONF_LIGHT_SECONDS,
]
assert [c.key for c in controls.SWITCH_CONTROLS] == [
    const.CONF_ALERTS_ENABLED,
    const.CONF_PERSISTENT_NOTIFICATION,
    const.CONF_QUIET_ENABLED,
]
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
for name in ("number.py", "switch.py"):
    assert "_attr_entity_category" not in (root / name).read_text()

# Nombres es/en para todos los controles.
for rel in ("strings.json", "translations/en.json", "translations/es.json"):
    data = json.loads((root / rel).read_text())
    for control in controls.NUMBER_CONTROLS:
        assert data["entity"]["number"][control.translation_key]["name"]
    for control in controls.SWITCH_CONTROLS:
        assert data["entity"]["switch"][control.translation_key]["name"]
    assert data["options"]["step"]["init"]["data"]["alerts_enabled"]

print("test_controls OK")
