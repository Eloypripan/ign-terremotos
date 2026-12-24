"""Lógica pura de avisos de Terremotos España (sin dependencias de HA).

Reglas pedidas por Eloy:
- Sin pausa entre avisos: cada evento nuevo avisa, las réplicas importan.
- Horario de silencio opcional y desactivado por defecto.
- El silencio se ignora si la magnitud supera el umbral (5.1 por defecto).
"""

from __future__ import annotations

from datetime import time


def parse_time(value: str | time | None) -> time | None:
    """Acepta 'HH:MM' o 'HH:MM:SS' (lo que devuelve TimeSelector)."""
    if value is None or isinstance(value, time):
        return value
    parts = str(value).split(":")
    try:
        return time(int(parts[0]), int(parts[1]), int(parts[2]) if len(parts) > 2 else 0)
    except (ValueError, IndexError):
        return None


def in_quiet_hours(now: time, start: time | None, end: time | None) -> bool:
    """True si `now` cae en [start, end), cruzando medianoche si hace falta."""
    if start is None or end is None or start == end:
        return False
    if start < end:
        return start <= now < end
    return now >= start or now < end


def should_alert(
    magnitude: float,
    *,
    alert_min_magnitude: float,
    now: time,
    quiet_enabled: bool = False,
    quiet_start: time | None = None,
    quiet_end: time | None = None,
    quiet_bypass_magnitude: float = 5.1,
) -> bool:
    """Decide si un evento nuevo genera aviso. Sin pausa entre avisos."""
    if magnitude < alert_min_magnitude:
        return False
    if magnitude > quiet_bypass_magnitude:
        return True
    if quiet_enabled and in_quiet_hours(now, quiet_start, quiet_end):
        return False
    return True


def color_for_magnitude(magnitude: float) -> tuple[int, int, int]:
    """Mismos tramos que la tarjeta de mapa: amarillo/naranjas/rojo."""
    if magnitude <= 2:
        return (255, 193, 7)  # amarillo
    if magnitude <= 3:
        return (255, 152, 0)  # naranja claro
    if magnitude <= 4:
        return (230, 81, 0)  # naranja oscuro
    return (211, 47, 47)  # rojo


def format_magnitude(magnitude: float) -> str:
    return f"{magnitude:.1f}".replace(".", ",")


def build_texts(
    magnitude: float,
    place: str,
    distance_km: float | None = None,
    *,
    test: bool = False,
) -> dict[str, str]:
    """Título, mensaje y TTS con el patrón de la automatización de Eloy."""
    mag = format_magnitude(magnitude)
    prefix = "Prueba: " if test else ""
    title = f"{prefix}⚠️ Terremoto detectado"
    message = f"Magnitud {mag} en {place}."
    if distance_km is not None:
        message += f" Distancia: {distance_km:.0f} km"
    tts = f"{prefix}Atención. Terremoto de magnitud {mag} en {place}."
    return {"title": title, "message": message, "tts_text": tts}


def normalize_targets(targets) -> list[str]:
    """Normaliza destinos a nombres de servicio sin dominio, sin duplicados.

    Acepta 'notify.todos' o 'todos'. Los grupos notify son un servicio
    más (notify.<grupo>), así que entran tal cual.
    """
    seen: list[str] = []
    for target in targets or []:
        name = str(target).strip()
        if name.startswith("notify."):
            name = name[len("notify."):]
        if name and name not in seen:
            seen.append(name)
    return seen
