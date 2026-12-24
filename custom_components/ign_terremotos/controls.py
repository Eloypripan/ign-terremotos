"""Controles del dispositivo sincronizados con las opciones.

Los ajustes de un solo valor (números, interruptores y horas) viven
como entidades en la sección Controles del dispositivo, además de
en Configurar: cada uno guarda en su misma clave de las opciones de
la entrada, así que cambiarlo en un sitio se refleja en el otro y se
aplica al momento, sin reiniciar Home Assistant. Los destinos
notify/TTS y las luces son multiselección y siguen solo en
Configurar.

Hay dos magnitudes mínimas SEPARADAS, cada una en ambos sitios:
«para pintar» (sensores/mapa) y «para avisar» (avisos). No se
sincronizan entre sí.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time

from .const import (
    CONF_ALERT_MIN_MAGNITUDE,
    CONF_ALERT_RADIUS_KM,
    CONF_ALERTS_ENABLED,
    CONF_LIGHT_SECONDS,
    CONF_MIN_MAGNITUDE,
    CONF_PERSISTENT_NOTIFICATION,
    CONF_QUIET_BYPASS_MAGNITUDE,
    CONF_QUIET_ENABLED,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_TTS_REPETITIONS,
    DEFAULT_ALERT_MIN_MAGNITUDE,
    DEFAULT_ALERT_RADIUS_KM,
    DEFAULT_LIGHT_SECONDS,
    DEFAULT_MIN_MAGNITUDE,
    DEFAULT_QUIET_BYPASS_MAGNITUDE,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DEFAULT_TTS_REPETITIONS,
    DOMAIN,
)

# Marca en hass.data para que el listener de opciones sepa que el
# cambio viene de un control y no recargue la entrada: el coordinador
# y los avisos leen las opciones en cada uso, así que basta refrescar.
CONTROL_UPDATE_MARKER = "_control_option_updates"


@dataclass(frozen=True)
class NumberControl:
    """Un número de Controles ligado a una opción."""

    key: str  # clave en options
    translation_key: str
    icon: str
    minimum: float
    maximum: float
    step: float
    default: float
    unit: str | None = None
    slider: bool = False
    integer: bool = False


@dataclass(frozen=True)
class SwitchControl:
    """Un interruptor de Controles ligado a una opción."""

    key: str
    translation_key: str
    icon: str
    default: bool = False


NUMBER_CONTROLS = [
    NumberControl(
        key=CONF_ALERT_RADIUS_KM,
        translation_key="radio_aviso",
        icon="mdi:map-marker-radius",
        minimum=5,
        maximum=500,
        step=1,
        default=DEFAULT_ALERT_RADIUS_KM,
        unit="km",
        slider=True,
        integer=True,
    ),
    NumberControl(
        # Para pintar: filtra sensores y mapa.
        key=CONF_MIN_MAGNITUDE,
        translation_key="magnitud_minima",
        icon="mdi:map-marker-radius-outline",
        minimum=0,
        maximum=10,
        step=0.1,
        default=DEFAULT_MIN_MAGNITUDE,
    ),
    NumberControl(
        # Para avisar: solo decide desde qué magnitud se avisa.
        key=CONF_ALERT_MIN_MAGNITUDE,
        translation_key="magnitud_minima_aviso",
        icon="mdi:bell-alert-outline",
        minimum=0,
        maximum=10,
        step=0.1,
        default=DEFAULT_ALERT_MIN_MAGNITUDE,
    ),
    NumberControl(
        # Por encima de esta magnitud el silencio se ignora (> estricto).
        key=CONF_QUIET_BYPASS_MAGNITUDE,
        translation_key="magnitud_ignora_silencio",
        icon="mdi:bell-alert",
        minimum=0,
        maximum=10,
        step=0.1,
        default=DEFAULT_QUIET_BYPASS_MAGNITUDE,
    ),
    NumberControl(
        key=CONF_TTS_REPETITIONS,
        translation_key="repeticiones_tts",
        icon="mdi:repeat",
        minimum=1,
        maximum=5,
        step=1,
        default=DEFAULT_TTS_REPETITIONS,
        integer=True,
    ),
    NumberControl(
        key=CONF_LIGHT_SECONDS,
        translation_key="segundos_parpadeo_luces",
        icon="mdi:lightbulb-flash",
        minimum=1,
        maximum=120,
        step=1,
        default=DEFAULT_LIGHT_SECONDS,
        unit="s",
        integer=True,
    ),
]

SWITCH_CONTROLS = [
    # Interruptor general: apagado no avisa nadie, ni la prueba.
    # Encendido sin destinos ni luces sigue sin avisar.
    SwitchControl(
        key=CONF_ALERTS_ENABLED,
        translation_key="avisos",
        icon="mdi:bell-ring",
        default=True,
    ),
    SwitchControl(
        key=CONF_PERSISTENT_NOTIFICATION,
        translation_key="aviso_persistente",
        icon="mdi:bell-badge",
    ),
    SwitchControl(
        key=CONF_QUIET_ENABLED,
        translation_key="horario_silencio",
        icon="mdi:bell-sleep",
    ),
]



@dataclass(frozen=True)
class TimeControl:
    """Una hora de Controles ligada a una opción (silencio)."""

    key: str
    translation_key: str
    icon: str
    default: str  # "HH:MM:SS", como lo guarda el TimeSelector


TIME_CONTROLS = [
    TimeControl(
        key=CONF_QUIET_START,
        translation_key="silencio_desde",
        icon="mdi:bell-sleep-outline",
        default=DEFAULT_QUIET_START,
    ),
    TimeControl(
        key=CONF_QUIET_END,
        translation_key="silencio_hasta",
        icon="mdi:bell-ring-outline",
        default=DEFAULT_QUIET_END,
    ),
]


def parse_option_time(value, default: str) -> time:
    """Hora guardada ('HH:MM[:SS]' o time) como datetime.time."""
    for candidate in (value, default):
        if isinstance(candidate, time):
            return candidate
        parts = str(candidate or "").split(":")
        try:
            return time(
                int(parts[0]),
                int(parts[1]),
                int(parts[2]) if len(parts) > 2 else 0,
            )
        except (ValueError, IndexError):
            continue
    return time(0, 0)


def format_option_time(value: time) -> str:
    """Hora como 'HH:MM:SS', el formato de Configurar (TimeSelector)."""
    return value.strftime("%H:%M:%S")


def option_value(entry, key, default):
    """Valor actual de una opción (options manda sobre data).

    Cada clave va por su lado: la magnitud para pintar y la de
    avisar son valores separados, vinculados solo consigo mismas
    entre Controles y Configurar.
    """
    return entry.options.get(key, entry.data.get(key, default))


def updated_options(entry, key, value) -> dict:
    """Opciones completas con un valor cambiado, sin tocar el resto."""
    return {**entry.options, key: value}


def save_option(hass, entry, key, value) -> None:
    """Guarda una opción desde un control, sin recargar la entrada."""
    data = hass.data.setdefault(DOMAIN, {})
    data.setdefault(CONTROL_UPDATE_MARKER, set()).add(entry.entry_id)
    hass.config_entries.async_update_entry(
        entry, options=updated_options(entry, key, value)
    )


def consume_control_update(hass, entry_id: str) -> bool:
    """True si el cambio de opciones venía de un control."""
    data = hass.data.get(DOMAIN, {})
    marker = data.get(CONTROL_UPDATE_MARKER)
    if marker and entry_id in marker:
        marker.discard(entry_id)
        return True
    return False
