"""Tests de la lógica pura de avisos (sin Home Assistant)."""

import importlib.util
import pathlib
from datetime import time

path = (
    pathlib.Path(__file__).parents[1]
    / "custom_components/terremotos_espana/alert_logic.py"
)
spec = importlib.util.spec_from_file_location("alert_logic", path)
logic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(logic)

# Sin silencio (defecto): avisa siempre sobre la magnitud mínima,
# réplicas incluidas (no hay pausa que probar: should_alert es sin estado).
assert logic.should_alert(2.0, alert_min_magnitude=2.0, now=time(3, 0))
assert logic.should_alert(2.1, alert_min_magnitude=2.0, now=time(3, 0))
assert not logic.should_alert(1.9, alert_min_magnitude=2.0, now=time(12, 0))

# Silencio cruzando medianoche 23:00-07:00.
quiet = dict(
    alert_min_magnitude=2.0,
    quiet_enabled=True,
    quiet_start=time(23, 0),
    quiet_end=time(7, 0),
)
assert not logic.should_alert(4.0, now=time(23, 30), **quiet)
assert not logic.should_alert(4.0, now=time(6, 59), **quiet)
assert logic.should_alert(4.0, now=time(7, 0), **quiet)
assert logic.should_alert(4.0, now=time(22, 59), **quiet)

# El silencio se ignora por encima de 5.1 (estricto), configurable.
assert logic.should_alert(5.2, now=time(3, 0), **quiet)
assert not logic.should_alert(5.1, now=time(3, 0), **quiet)
assert logic.should_alert(
    4.5, now=time(3, 0), quiet_bypass_magnitude=4.0, **quiet
)

# Silencio sin cruzar medianoche y rango vacío.
assert logic.in_quiet_hours(time(14, 0), time(13, 0), time(15, 0))
assert not logic.in_quiet_hours(time(15, 0), time(13, 0), time(15, 0))
assert not logic.in_quiet_hours(time(14, 0), time(14, 0), time(14, 0))

# Colores por magnitud, mismos tramos que el mapa.
assert logic.color_for_magnitude(1.5) == (255, 193, 7)
assert logic.color_for_magnitude(2.5) == (255, 152, 0)
assert logic.color_for_magnitude(3.5) == (230, 81, 0)
assert logic.color_for_magnitude(4.6) == (211, 47, 47)

# Textos y destinos.
texts = logic.build_texts(4.6, "S CACÍN.GR", 50.4)
assert texts["title"] == "⚠️ Terremoto detectado"
assert texts["message"] == "Magnitud 4,6 en S CACÍN.GR. Distancia: 50 km"
assert texts["tts_text"] == "Atención. Terremoto de magnitud 4,6 en S CACÍN.GR."
assert logic.build_texts(4.6, "PRUEBA", test=True)["title"].startswith("Prueba:")
assert logic.normalize_targets(["notify.todos", "mobile_app_tablet", "notify.todos", ""]) == [
    "todos",
    "mobile_app_tablet",
]
assert logic.parse_time("23:00:00") == time(23, 0)
assert logic.parse_time("07:30") == time(7, 30)
assert logic.parse_time(None) is None

print("alerts OK")
